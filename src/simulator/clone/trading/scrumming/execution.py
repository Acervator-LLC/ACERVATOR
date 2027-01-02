"""Order execution for ScrummingBot: places venue orders and settles fills.

Holds the sell, buy, detonation and manual-rebalance paths, plus the
venue-fee records a settled fill produces on either side.
"""

from __future__ import annotations

import asyncio
import logging
import math
from src.simulator.clone.bubble import clock_time as time
from dataclasses import dataclass
from typing import Any, Callable, Optional

from ...core.emit_contracts import FILL_BUY, FILL_SELL
from ...exchange.base import OrderSide, OrderType, order_turn
from ...exchange.idempotency import decision_purpose, get_idempotency_layer
from ..container.config import NO_ORDER_BACK, target_growth_pct
from ..container.order_watch import OrderWatch
from ..otd_math import (
    ROUND_TRIP_FEES,
    DistanceSettings,
    DistanceSettingUnreadable,
    distance_settings,
)
from ..stack_math import is_shadow
from ..target_bands import manual_fire_dust_band
from ..ta_engine import VotingSummary
from ..wallet_reservations import (
    get_wallet_reservations,
    wallet_currency,
    wallet_key,
)
from .shadow import SHADOW_BOOKER
from .sizing import (
    DETONATION_SALE,
    EXCESS_SALE,
    FRACTIONAL_UNITS,
    REBALANCE_REFUSED,
    REBALANCE_SENT,
    REBALANCE_UNFUNDED,
    SHORTFALL_BUY,
    SIDE_BUY,
    SIDE_SELL,
    SLIPPAGE_TOLERANCE_PCT,
    answer_fits_plan,
    answer_is_send,
    decision_tranche_events,
    fold_tranche_records,
    fold_units,
    free_cash_spend_usd,
    held_wire_usd,
    lost_fold_tranches,
    market_unit_rule,
    narrower_shadow_exit,
    opposing_event_id,
    order_spent_credit,
    priced_usd,
    queued_by,
    rezero_buy_decision,
    routed_share_pct,
    sale_proceeds_usd,
    scale_wire_credits,
    shadow_exit_decision,
    standing_shadow_exit,
    target_delta_usd,
    tranche_event_names,
    tranche_rebuy_price,
    tranche_restore_price,
    units_at_scrum,
)

logger = logging.getLogger("acervator.scrumming")

# A fraction of the price a refusal was taken at, not a percent.
REFUSAL_HOLD_MOVE_FRACTION: float = 0.001

#: The ``_execute_buy`` paths whose ``cost`` is a Fold Tranche's own sale dollars, in the quote currency.
OWN_TRANCHE_PATHS = ("fold_rebuy", "manual_tranche_fire")

#: The ``_execute_buy`` paths whose repeated decision's earlier order books through ``_book_earlier_order``.
EARLIER_ORDER_PATHS = (*OWN_TRANCHE_PATHS, "calibrating_fold")

#: The ``_execute_buy`` paths and ``_book_manual_purchase`` labels whose filled units open a Stack ladder.
LADDER_OPENING_BUYS = (
    "fold_rebuy",
    "manual_tranche_fire",
    "zero_balance_initial_entry",
    "hedge_replenish",
    "calibrating_fold",
    "MANUAL_FOLD",
    "FOLD",
)

#: The buy paths held to the venue's coin count, which refuse an omitted coin and
#: answer ``_unbooked_coin_refusal``.
BOOK_COMPARED_PATHS = ("zero_balance_initial_entry", "calibrating_fold")

#: The booker of an order a repeated decision got back that no plan sized.
EARLIER_ORDER_BOOKER = "_book_earlier_order"

#: Why a checked sale whose venue answered no book spread sends nothing.
SPREAD_UNREAD_REFUSAL = (
    "the venue answered no book, so the slippage check read no spread"
)

#: Why an order whose venue book spread is past its asset class's tolerance sends nothing.
SPREAD_PAST_TOLERANCE_FORMAT = (
    "the venue book spread {spread_pct:.4f}% is past the {asset_class} class "
    "tolerance of {tolerance_pct:.2f}%"
)

#: The line a sale the slippage check read no spread for writes.
SELL_HELD_UNREAD_FORMAT = (
    "SELL HELD (no book spread): {refusal} for {symbol} @ ${price:.8f}. Nothing is "
    "sold until a read returns a spread."
)

#: The head a refused Manual Fire press's line opens with.
MANUAL_REFUSAL_HEAD = "MANUAL FIRE WILL NOT ACT"

#: The head a refused Stack Tranche Fire's line opens with.
STACK_FIRE_REFUSAL_HEAD = "MANUAL STACK FIRE REFUSED"

#: The line a refused Manual Fire press writes, keyed by the side it would trade.
MANUAL_REFUSAL_FORMATS: dict[str, str] = {
    SIDE_SELL: (
        "{head}: {reason}. {units:.8f} units stand above the Target "
        "at ${price:.8f} past the {open_units:.8f} units in open sales this bot sent. "
        "Nothing is sold."
    ),
    SIDE_BUY: (
        "{head}: {reason}. {units:.8f} units stand under the Target "
        "at ${price:.8f} past the {open_units:.8f} units in open buys this bot sent. "
        "Nothing is bought."
    ),
}

#: The line an exit writes for its venue book spread before it sells.
EXIT_SPREAD_FORMAT = "{exit} SPREAD: {reading}. The exit sells all the same."

#: An exit's reading of the spread its venue book answered.
EXIT_SPREAD_READ_FORMAT = (
    "venue book spread {spread_pct:.4f}% against the {asset_class} class "
    "tolerance of {tolerance_pct:.2f}%"
)


@dataclass(frozen=True)
class SpreadVerdict:
    """``_judged_book_spread``'s kept ``price``, ``status`` and ``spread_pct``, with the ``asset_class`` and ``tolerance`` judging it."""

    price: Optional[float]
    status: str
    spread_pct: Optional[float]
    asset_class: str
    tolerance: float


def spread_refusal(judged: SpreadVerdict) -> str:
    """``SPREAD_PAST_TOLERANCE_FORMAT`` of the spread, asset class and tolerance ``judged`` holds."""
    return SPREAD_PAST_TOLERANCE_FORMAT.format(
        spread_pct=100.0 * (judged.spread_pct or 0.0),
        asset_class=judged.asset_class,
        tolerance_pct=100.0 * judged.tolerance,
    )


@dataclass(frozen=True)
class SettledFillFee:
    """The fee the venue reported for one settled fill, on either side.

    ``units`` and ``price`` identify the fill, ``reported`` is False when the
    venue gave no fee, and ``fee_amount`` is never derived from
    ``config.trading_fee_pct``.
    """

    units: float
    price: float
    fee_amount: float
    currency: str
    reported: bool


@dataclass(frozen=True)
class QueuePayment:
    """What one buy paid of the queue: ``event_ids``, ``units_at_scrum``, ``fee_pct``, ``paid`` pairs, ``standing_usd`` and each pair's ``names``."""

    event_ids: tuple[str, ...]
    units_at_scrum: float
    fee_pct: Optional[float]
    paid: tuple[tuple[Optional[float], float], ...] = ()
    standing_usd: float = 0.0
    names: tuple[str, ...] = ()


NO_QUEUE_PAYMENT = QueuePayment((), 0.0, None)
"""The ``QueuePayment`` ``_report_fold_by_units`` reads where no ``_pay_queue_by_units`` call preceded it."""


@dataclass(frozen=True)
class SaleCheck:
    """``_checked_sale``'s answer: the check's ``status``, the ``spread`` it read, and its ``refusal``, empty when it passes."""

    status: str
    spread: Optional[float]
    refusal: str


@dataclass(frozen=True)
class FillBooker:
    """The words a fill line names its booker in: ``head`` opens it, ``booker`` follows its price, ``mark`` its queue and ``override`` its unfloored payment."""

    head: str
    booker: str
    mark: str
    override: str


PRESS_BOOKER = FillBooker(
    "MANUAL FIRE", "", " (operator_initiated)", " (operator override)"
)
"""The ``FillBooker`` of a fill a Manual Fire press books."""

AUDIT_BOOKER = FillBooker("LOST ORDER", ", booked by the holdings audit", "", "")
"""The ``FillBooker`` of a lost order ``_settle_lost_order`` books."""


def fill_booker(operator_initiated: bool) -> FillBooker:
    """``PRESS_BOOKER`` for a fill whose tranches are ``operator_initiated``, else ``AUDIT_BOOKER``."""
    return PRESS_BOOKER if operator_initiated else AUDIT_BOOKER


def venue_fee_record(order: Any, units: Any, price: Any) -> Optional[SettledFillFee]:
    """Build a ``SettledFillFee`` from ``order.fee`` and ``order.fee_currency``.

    Returns None when ``units`` or ``price`` is not a number, and computes no fee of
    its own.
    """
    try:
        _units = float(units)
        _price = float(price)
    except (TypeError, ValueError):
        return None
    try:
        _amount = float(getattr(order, "fee", 0) or 0)
        _currency = str(getattr(order, "fee_currency", "") or "")
    except (TypeError, ValueError):
        _amount = 0.0
        _currency = ""
    return SettledFillFee(
        units=_units,
        price=_price,
        fee_amount=_amount,
        currency=_currency.strip().upper(),
        reported=_amount > 0.0,
    )


def fill_fee_fields(
    record: Optional[SettledFillFee], fill_price: Any, quote: str, rate: Any
) -> dict:
    """The fee field of one ``SettledFill``: ``fee_usd`` for a fee ``record`` charged in
    ``quote`` at ``fill_price``, priced at ``rate`` dollars a unit, otherwise
    ``fee_refusal`` naming why.
    """
    try:
        _price = float(fill_price)
    except (TypeError, ValueError):
        return {"fee_refusal": "the fill price is not a number"}
    if record is None:
        return {"fee_refusal": "no settled order was held for this fill"}
    if not record.reported:
        return {"fee_refusal": "the venue reported no fee"}
    if not math.isclose(record.price, _price, rel_tol=1e-9, abs_tol=1e-12):
        return {"fee_refusal": "the reported fee belongs to a different fill"}
    if not record.currency:
        return {"fee_refusal": "the venue named no fee currency"}
    if quote and record.currency != quote:
        return {
            "fee_refusal": (
                f"the venue charged the fee in {record.currency}, not the "
                f"{quote} this fill is priced in"
            )
        }
    _rate = float(rate or 0.0)
    if _rate <= 0.0:
        return {"fee_refusal": f"no {quote or 'quote'}-to-USD rate is cached"}
    _fee_usd = record.fee_amount * _rate
    if not math.isfinite(_fee_usd) or _fee_usd <= 0.0:
        return {"fee_refusal": "the reported fee converts to nothing in USD"}
    return {"fee_usd": _fee_usd}


def venue_fee_pct(
    record: Optional[SettledFillFee], fill_price: Any, quote: str, base: str = ""
) -> Optional[float]:
    """The fee ``record`` reports as a percentage of its fill, charged in ``quote`` or ``base``, else None."""
    if record is None or not record.reported or not record.currency:
        return None
    try:
        _price = float(fill_price)
    except (TypeError, ValueError):
        return None
    if not math.isclose(record.price, _price, rel_tol=1e-9, abs_tol=1e-12):
        return None
    if quote and record.currency == quote:
        _charged_on = record.units * record.price
    elif base and record.currency == base:
        _charged_on = record.units
    else:
        return None
    if not math.isfinite(_charged_on) or _charged_on <= 0.0:
        return None
    _pct = record.fee_amount / _charged_on * 100.0
    if not math.isfinite(_pct) or not 0.0 < _pct < 100.0:
        return None
    return _pct


class ExecutionEngineMixin:
    """Place orders at the venue and book what the venue reports back.

    ``_execute_sell``, ``_execute_buy``, ``_execute_detonation`` and
    ``_execute_manual_rebalance`` each run after a tick has chosen the trade.
    """

    # ScrummingBot supplies these at runtime; the annotations create no attributes.
    _anchor_target_balance: float
    _announce_fill: Callable[..., None]
    _apply_surplus_growth: Callable[..., Any]
    _asset_class: Callable[..., str]
    _bound_new_fold_tranches: Callable[..., Any]
    _bus: Any
    _cb_last_candle_ts: float
    _combine_fold_tranches_within_distance: Callable[..., Any]
    _count_trade_volume: Callable[..., float]
    _crr: Callable[..., Any]
    _claimable_exchange_units: Callable[..., tuple]
    _current_holdings: float
    _emit_gate_decision_at_fire: Callable[..., None]
    _emit_trade_notification: Callable[..., None]
    _emit_voting_panel_snapshot_at_fire: Callable[..., None]
    _farthest_open_order: Callable[..., Optional[dict]]
    _fold_discharge_order: Callable[..., list[dict]]
    _fold_threshold: Callable[..., Optional[float]]
    _fold_preview_unreadable_refs: int
    _fold_preview_unreadable_units: int
    _fold_tranches: list[dict]
    _get_balance: Callable[..., Any]
    _get_market_rules: Callable[..., Any]
    _held_units: Callable[..., float]
    _hold_fill_sends: Callable[..., Any]
    _hold_resting_order: Callable[..., Any]
    _hyst_armed_fold_side: bool
    _hyst_armed_scrum_side: bool
    _hyst_ref_fold_side: float
    _hyst_ref_scrum_side: float
    _initialised: Any
    _invisible: bool
    _land_pending_wire_credits: Callable[..., float]
    _last_settled_order: Any
    _last_trade_price: float
    _last_trade_side: Optional[str]
    _main_lots: list[dict]
    _fill_reaches: Callable[..., bool]
    _manual_fire_pending: bool
    _press_passed_rule_one: bool
    _mark_shadow_rows: Callable[..., int]
    _mark_standing_tranches: Callable[..., int]
    _fund_standing_tranches: Callable[..., float]
    _trades_whole_units: Callable[..., Any]
    _market_rules_cache: dict
    _minimum_waits: set[str]
    _note_fold_left: Callable[..., None]
    _note_listing: Callable[..., None]
    _note_sale_left: Callable[..., None]
    _note_unread_listing: Callable[..., None]
    _open_order_units: Callable[..., float]
    _open_orders_of: Callable[..., list[dict]]
    _order_asked_units: Callable[..., float]
    _pay_reached_tranches: Callable[..., tuple]
    _preview_fold_growth: Callable[..., Any]
    _queue_sale_tranches: Callable[..., list]
    _quote_to_usd: float
    _reached_fold_plan: Callable[..., list[dict]]
    _read_resting_orders: Callable[..., Any]
    _read_settled_order: Callable[..., Any]
    _reconcile_holdings: Callable[..., Any]
    _record_audited_venue_units: Callable[..., float]
    _record_venue_units_after_fill: Callable[..., float]
    _refresh_quote_to_usd: Callable[..., Any]
    _reset_opposing_hysteresis_after_fill: Callable[..., None]
    _resting_order_for: Callable[..., Any]
    _resting_orders: list[dict]
    _return_wire_credits_to_pool: Callable[..., float]
    _route_scrum_proceeds_via_wires: Callable[..., Any]
    _rule_one_refusal: Callable[..., str]
    _run_booker: Callable[..., Any]
    _send_held_fills: Callable[..., None]
    _settle_dist_set: Callable[..., None]
    _shadow_exit_plan: Callable[..., tuple]
    _shadow_held_units: Callable[..., float]
    _spawn_stack_from_fold: Callable[..., Any]
    _spend_fired_rung: Callable[..., tuple]
    _stack_tranches: list[dict]
    _surplus_past_cap_usd: float
    _target_balance: Any
    _note_filled_part: Callable[..., None]
    _trade_room_units: Callable[..., float]
    _tranches_closed_lifetime: int
    _tranches_created_lifetime: int
    _tranches_discarded_lifetime: Any
    _venue_claimable_units: Callable[..., Any]
    bot_id: Any
    config: Any
    exchange: Any
    guarded_place_order: Callable[..., Any]
    held_by_age: Callable[..., bool]
    hold_press: Callable[..., str]
    note_press: Callable[..., None]
    note_scrum_retention_usd: Callable[..., None]
    order_watch: Callable[..., OrderWatch]
    press_covering_order: Callable[..., Optional[dict]]
    refresh_priced_figures_after_fill: Callable[..., Any]
    reset_swos_cycle: Callable[..., None]
    stats: Any

    # Class-level defaults; every write lands on the instance, never on the class.
    _last_sell_venue_fee: Optional["SettledFillFee"] = None
    _last_fill_venue_fee: Optional["SettledFillFee"] = None
    # _pay_queue_by_units and _book_manual_purchase write it; _report_fold_by_units reads it.
    _queue_payment: QueuePayment = NO_QUEUE_PAYMENT
    # _spawn_stack_noting_events writes the stack event ids a piece opened; _take_opened_stack_events reads them.
    _opened_stack_events: tuple[str, ...] = ()

    # The highest venue_fee_pct any of this bot's fills reported; _note_venue_fee_pct writes it.
    highest_venue_fee_pct: float = 0.0

    # The units the venue reported sold on the last _execute_sell, for the
    # callers that take those units off _main_lots.
    _last_sell_filled_units: float = 0.0

    # The units the venue reported bought on the last _execute_buy, for the
    # callers that add those units to _main_lots.
    _last_buy_filled_units: float = 0.0

    # One get_order per fill whose placed order reported no fee, and none otherwise.
    _VENUE_FEE_REREADS = 1
    _VENUE_FEE_REREAD_DELAY_S = 0.2

    # One entry per refusal reason, each holding the candle and price it was taken at.
    _refusal_holds: Optional[dict] = None

    _SETTLED_FILL_DEFAULT_LABEL = "MANUAL FIRE"
    _SETTLED_FILL_LABELS = frozenset(
        (
            "MANUAL FIRE",
            "SCRUM",
            "DIST",
            "STACK",
            "FOLD",
            "DETONATION",
            "SELF-DESTRUCT",
            "EXPIRY CLOSE",
        )
    )

    def _refusal_is_new(self, reason: str, price: float) -> bool:
        """Record a refusal under ``reason`` and say whether it is a new decision.

        Every refusal site in the trade path and in ``tick``'s verdict chain
        calls this to decide whether to announce itself. The refusal itself
        always stands and only the announcement is held. A refusal is new on
        the first call for ``reason``, on a different candle from
        ``_cb_last_candle_ts``, when no candle is known, and once ``price``
        differs by ``REFUSAL_HOLD_MOVE_FRACTION`` from the price the previous
        call for ``reason`` carried. ``_refusal_holds`` takes the new
        ``price`` on every call, whichever answer it gives.
        """
        try:
            px = float(price)
        except (TypeError, ValueError):
            return True

        try:
            bar = float(getattr(self, "_cb_last_candle_ts", 0.0) or 0.0)
        except (TypeError, ValueError):
            bar = 0.0

        holds = self._refusal_holds
        if holds is None:
            holds = {}
            self._refusal_holds = holds

        held = holds.get(reason)
        holds[reason] = (bar, px)

        if held is None or bar <= 0.0:
            return True
        held_bar, held_px = held
        if held_bar != bar or held_px <= 0.0 or px <= 0.0:
            return True
        return abs(px - held_px) / held_px >= REFUSAL_HOLD_MOVE_FRACTION

    @classmethod
    def _settled_fill_label(cls, label: object) -> str:
        """Resolve ``label`` against ``_SETTLED_FILL_LABELS``, never raising.

        ``None`` and ``""`` return ``_SETTLED_FILL_DEFAULT_LABEL`` silently, and
        any other unrecognised value returns it after a warning.
        """
        if isinstance(label, str) and label in cls._SETTLED_FILL_LABELS:
            return label
        if label is not None and label != "":
            logger.warning(
                "settled-fill label %r is not one of %s; the operator "
                "log will read %s",
                label,
                sorted(cls._SETTLED_FILL_LABELS),
                cls._SETTLED_FILL_DEFAULT_LABEL,
            )
        return cls._SETTLED_FILL_DEFAULT_LABEL

    async def _settled_fill(
        self,
        order,
        symbol: str,
        requested_amount: float,
        quoted_price: float,
        label: str | None = None,
    ):
        """Re-read a just-placed ``order`` until the venue reports a fill, and
        answer ``(fill_amount, fill_price, is_real)`` where ``fill_amount`` is
        the venue's own filled count, zero when it reported none.

        Calls ``_record_venue_fee`` on whichever order object settled, clears
        both venue-fee records when it books an estimate, and falls back to
        ``quoted_price`` for the price alone.
        """
        self._last_sell_venue_fee = None
        self._last_fill_venue_fee = None

        amt, px, settled, _last = await self._read_settled_order(order, symbol)
        if settled is not None:
            self._record_venue_fee(settled, amt, px)
            await self._settle_venue_fee(settled, amt, px)
            return amt, px, True

        order_id = str(getattr(order, "id", "") or "")
        est_amt = amt
        est_px = px if px > 0 else float(quoted_price or 0.0)
        self._last_sell_venue_fee = None
        self._last_fill_venue_fee = None
        _label = self._settled_fill_label(label)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"{_label}: exchange reported no settled fill for "
                f"order {order_id or '?'}; booking the ESTIMATE "
                f"({est_amt:.6f} @ ${est_px:.8f}) instead of a "
                f"confirmed fill. Position accounting may drift from "
                f"the exchange until the next reconcile. The unit count is "
                f"the exchange's own, out of "
                f"{float(requested_amount or 0.0):.6f} asked, so a zero "
                f"books nothing against the position."
            ),
        )
        return est_amt, est_px, False

    def _note_resting_fee(
        self,
        record: dict,
        units: float,
        price: float,
        fee: float,
        fee_currency: str,
    ) -> None:
        """Hold the fee the venue reported for one later piece on
        ``_last_fill_venue_fee``, and on ``_last_sell_venue_fee`` for a sell.
        """
        self._last_fill_venue_fee = SettledFillFee(
            units=float(units),
            price=float(price),
            fee_amount=float(fee),
            currency=str(fee_currency or "").strip().upper(),
            reported=float(fee) > 0.0,
        )
        self._last_sell_venue_fee = (
            self._last_fill_venue_fee if record.get("side") == "sell" else None
        )

    def _book_sale(
        self,
        units: float,
        fill_price: float,
        asked_units: float,
        intended: float,
        confidence: float,
    ) -> float:
        """Take one settled piece of a sale off ``_current_holdings`` and ``_audited_venue_units``, and return its fill price."""
        self._last_sell_filled_units = units
        self._current_holdings = max(0.0, self._current_holdings - units)
        self._record_venue_units_after_fill(-units)

        if not fill_price or fill_price <= 0:
            fill_price = intended
        slippage_pct = (
            ((fill_price - intended) / intended * 100.0) if intended > 0 else 0.0
        )

        self._count_trade_volume(units, fill_price)

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"SELL FILLED: {units:.6f} "
            f"{self.config.target_asset} of {asked_units:.6f} asked "
            f"@ ${fill_price:.8f} "
            f"(intended ${intended:.8f}, slip {slippage_pct:+.3f}%)",
        )
        self._emit_trade_notification(
            "SCRUM", "FILLED", f"{units:.6f} @ ${fill_price:.8f}"
        )
        logger.info(
            "Bot %s sold %.6f at %.4f (intended %.4f, slip %+.3f%%, confidence=%.2f)",
            self.bot_id,
            units,
            fill_price,
            intended,
            slippage_pct,
            confidence,
        )
        return fill_price

    async def _read_venue_after_sale(self, label: str) -> None:
        """Await ``refresh_priced_figures_after_fill`` once a sale's booking is done, and log what it raises."""
        try:
            await self.refresh_priced_figures_after_fill(reason=label.lower())
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_read_venue_after_sale",
                type(_sup).__name__,
                _sup,
            )

    async def _book_sale_fill(
        self,
        units: float,
        fill_price: float,
        asked: float,
        first: bool,
        *,
        label: str,
        intended: float,
        asked_units: float,
        confidence: float,
        path_booker: str = "",
        path_context: Optional[dict] = None,
        sources: Optional[list] = None,
    ) -> float:
        """Book one later piece of a held sale through ``_book_sale`` and ``path_booker``, then
        ``_read_venue_after_sale``."""
        fill_price = self._book_sale(
            units, fill_price, asked_units, intended, confidence
        )
        await self._run_booker(
            path_booker, units, fill_price, asked, first, path_context, sources
        )
        await self._read_venue_after_sale(label)
        return fill_price

    def _book_purchase_units(
        self,
        units: float,
        fill_price: float,
        asked_units: float,
        intended: float,
        venue_before: Optional[float],
    ) -> float:
        """Add one settled piece of a buy to ``_current_holdings``, and return its fill
        price.

        ``venue_before`` is the venue reading taken before the order, None for a later
        piece, which moves ``_audited_venue_units`` by ``units``.
        """
        if not fill_price or fill_price <= 0:
            fill_price = intended

        self._last_buy_filled_units = units
        self._current_holdings += units
        # _fresh_units is the pre-fill venue reading _verify_buy_safe_or_refuse
        # already took, so the row's venue figure moves with no second fetch.
        if venue_before is not None:
            self._record_audited_venue_units(venue_before + units)
        else:
            self._record_venue_units_after_fill(units)

        slippage_pct = (
            ((fill_price - intended) / intended * 100.0) if intended > 0 else 0.0
        )

        self._count_trade_volume(units, fill_price)

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"BUY FILLED: {units:.6f} "
            f"{self.config.target_asset} of {asked_units:.6f} asked "
            f"@ ${fill_price:.8f} "
            f"(intended ${intended:.8f}, slip {slippage_pct:+.3f}%, "
            f"holdings now {self._current_holdings:.6f})",
        )
        self._emit_trade_notification(
            "FOLD", "FILLED", f"{units:.6f} @ ${fill_price:.8f}"
        )
        return fill_price

    async def _book_then_ladder(self, book: Callable[[], Any], ladder: dict) -> None:
        """Run ``book`` between ``_hold_fill_sends`` and ``_send_held_fills``, then open ``ladder`` less the units ``book`` added to ``_shadow_held_units``."""
        outer = self._hold_fill_sends()
        try:
            shadow_before = self._shadow_held_units()
            booked = book()
            if asyncio.iscoroutine(booked):
                await booked
            await self._spawn_stack_noting_events(
                **ladder,
                shadow_units=max(0.0, self._shadow_held_units() - shadow_before),
            )
        finally:
            self._settle_dist_set()
            self._send_held_fills(outer, self._take_opened_stack_events())

    async def _spawn_stack_noting_events(self, **spawn: Any) -> None:
        """Run ``_spawn_stack_from_fold`` with ``spawn``, and keep the stack event ids it
        opened on ``_opened_stack_events``."""
        from .sizing import record_event_ids

        known = set(record_event_ids(self._stack_tranches))
        await self._spawn_stack_from_fold(**spawn)
        self._opened_stack_events = tuple(
            name for name in record_event_ids(self._stack_tranches) if name not in known
        )

    def _take_opened_stack_events(self) -> tuple[str, ...]:
        """The stack event ids ``_spawn_stack_noting_events`` saw its last spawn open, emptied once read."""
        opened = self._opened_stack_events
        self._opened_stack_events = ()
        return opened

    async def _book_purchase_fill(
        self,
        units: float,
        fill_price: float,
        asked: float,
        first: bool,
        *,
        path: str,
        intended: float,
        asked_units: float,
        confidence: float,
        net_score: float,
        path_booker: str = "",
        path_context: Optional[dict] = None,
        sources: Optional[list] = None,
    ) -> float:
        """Book one later piece of a held buy through ``_book_purchase_units``, then
        ``path_booker`` and the piece's ladder through ``_book_then_ladder``.
        """
        fill_price = self._book_purchase_units(
            units, fill_price, asked_units, intended, None
        )
        await self._book_then_ladder(
            lambda: self._run_booker(
                path_booker, units, fill_price, asked, first, path_context, sources
            ),
            {
                "fold_price": fill_price,
                "fold_size": units,
                "summary": VotingSummary(
                    net_score=net_score, consensus_confidence=confidence
                ),
                "path": path,
            },
        )
        return fill_price

    async def _book_spread_pct(self, symbol: str) -> Optional[float]:
        """Read ``symbol``'s book off the venue and return its bid-ask gap.

        Returns None when ``get_orderbook`` raises, exceeds
        ``SYNC_CALL_TIMEOUT_SEC`` or serves an empty side, so a slow or
        refusing venue leaves the order on the path it takes today.
        """
        try:
            from ...core.execution_discipline import book_spread_pct
            from ...exchange.api_logger import asked_because
            from ...exchange.ccxt_connector import SYNC_CALL_TIMEOUT_SEC

            with asked_because(
                f"the spread check of an order on {symbol}",
                "the order passed every check on the figures in hand",
            ):
                book = await asyncio.wait_for(
                    self.exchange.get_orderbook(symbol),
                    timeout=SYNC_CALL_TIMEOUT_SEC,
                )
            bids = list(getattr(book, "bids", None) or [])
            asks = list(getattr(book, "asks", None) or [])
            if not bids or not asks:
                return None
            return book_spread_pct(bids[0][0], asks[0][0])
        except Exception as _book_exc:  # noqa: BLE001
            logger.debug(
                "Bot %s book read for %s failed: %s: %s",
                self.bot_id,
                symbol,
                type(_book_exc).__name__,
                _book_exc,
            )
            return None

    async def _judged_book_spread(self, price: float) -> SpreadVerdict:
        """``verify_book_spread`` of ``_book_spread_pct`` at ``price`` against ``class_tolerance`` of ``_asset_class``, kept on ``_last_book_spread_pct`` and ``_last_slippage_status``."""
        from ...core.execution_discipline import verify_book_spread
        from .sizing import class_tolerance

        symbol = self.config.symbol
        asset_class = self._asset_class(symbol)
        tolerance = class_tolerance(asset_class)
        kept, status, spread = verify_book_spread(
            price, await self._book_spread_pct(symbol), tolerance
        )
        self._last_book_spread_pct = spread
        self._last_slippage_status = status
        judged = SpreadVerdict(kept, status, spread, asset_class, tolerance)
        if kept is None:
            from ...core.notifications import send_spread_detected

            send_spread_detected(symbol, spread_refusal(judged))
        return judged

    async def _counted_book_spread(self, price: float) -> SpreadVerdict:
        """``_judged_book_spread`` at ``price``, counted on ``stats`` once a spread is read."""
        judged = await self._judged_book_spread(price)
        if judged.spread_pct is None:
            return judged
        self.stats.verify_samples += 1
        if judged.price is None:
            self.stats.verify_canceled += 1
        elif judged.status == "clean":
            self.stats.verify_clean += 1
        elif judged.status == "adjusted":
            self.stats.verify_adjusted += 1
        return judged

    async def _checked_sale(self, price: float) -> SaleCheck:
        """A sale's ``_counted_book_spread`` at ``price``, refusing a spread past tolerance or none read."""
        judged = await self._counted_book_spread(price)
        if judged.spread_pct is None:
            return SaleCheck(judged.status, None, SPREAD_UNREAD_REFUSAL)
        if judged.price is None:
            return SaleCheck(judged.status, judged.spread_pct, spread_refusal(judged))
        return SaleCheck(judged.status, judged.spread_pct, "")

    def _refuse_checked_sale(
        self, check: SaleCheck, price: float, amount: float
    ) -> None:
        """Write ``check``'s refusal of ``amount`` at ``price`` once per ``_refusal_is_new`` stretch."""
        if check.spread is None:
            if self._refusal_is_new("sell_spread_unread", price):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=SELL_HELD_UNREAD_FORMAT.format(
                        refusal=check.refusal, symbol=self.config.symbol, price=price
                    ),
                )
            return
        if self._refusal_is_new("sell_slippage", price):
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"SELL CANCELED (VH): {check.refusal} @ ${price:.8f}",
            )
            logger.info(
                "Bot %s VH-canceled sell of %.6f at %.4f",
                self.bot_id,
                amount,
                price,
            )

    async def _exit_spread_note(self, price: float, exit_name: str) -> None:
        """Write ``exit_name``'s venue book spread at ``price`` to the bot log; the exit is never held."""
        judged = await self._judged_book_spread(price)
        reading = SPREAD_UNREAD_REFUSAL
        if judged.spread_pct is not None:
            reading = EXIT_SPREAD_READ_FORMAT.format(
                spread_pct=judged.spread_pct * 100.0,
                asset_class=judged.asset_class,
                tolerance_pct=judged.tolerance * 100.0,
            )
        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=EXIT_SPREAD_FORMAT.format(exit=exit_name, reading=reading),
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_exit_spread_note",
                type(_sup).__name__,
                _sup,
            )

    def _venue_quote_currency(self) -> str:
        """The currency a sale is credited in, read off the symbol through
        ``market_rules_store.quote_currency``.

        A contract symbol joins the leg it settles on and its expiry date to
        that currency, and the venue reports its fee in the currency alone.
        """
        from ...exchange.market_rules_store import quote_currency

        _sym = str(getattr(self.config, "symbol", "") or "")
        return quote_currency(_sym).strip().upper()

    def _record_venue_fee(self, order, units: float, price: float) -> None:
        """Store the fee the venue reported for a just-settled fill.

        Writes ``_last_fill_venue_fee`` on either side, writes
        ``_last_sell_venue_fee`` for a sell only, reads ``order.fee`` and
        ``order.fee_currency`` only, and never raises.
        """
        self._last_fill_venue_fee = venue_fee_record(order, units, price)
        _side = getattr(order, "side", None)
        _side_txt = str(getattr(_side, "value", _side) or "").lower()
        if _side_txt != "sell":
            self._last_sell_venue_fee = None
            return
        self._last_sell_venue_fee = self._last_fill_venue_fee

    @order_turn
    async def _settle_venue_fee(self, order, units: float, price: float) -> None:
        """Re-reads ``order`` by its id and takes the settled venue fee from that body.

        Writes ``_last_fill_venue_fee`` only, and leaves it unchanged when
        ``get_order`` reports no fee.
        """
        _held = self._last_fill_venue_fee
        if _held is not None and _held.reported:
            return
        _order_id = str(getattr(order, "id", "") or "")
        _symbol = str(getattr(self.config, "symbol", "") or "")
        if not _order_id or not _symbol:
            return
        from ...exchange.api_logger import asked_because

        for _attempt in range(self._VENUE_FEE_REREADS):
            try:
                await asyncio.sleep(self._VENUE_FEE_REREAD_DELAY_S)
                with asked_because(
                    f"the venue fee of order {_order_id}",
                    f"{self._VENUE_FEE_REREAD_DELAY_S:g}s passed since an answer that "
                    "named no fee",
                ):
                    _settled = await self.exchange.get_order(_order_id, _symbol)
            except Exception as exc:
                logger.debug("venue-fee re-read failed for %s: %s", _order_id, exc)
                return
            _probe = venue_fee_record(_settled, units, price)
            if _probe is not None and _probe.reported:
                self._last_fill_venue_fee = _probe
                return

    def _take_venue_fee(self, units: float, price: float) -> Optional[SettledFillFee]:
        """Consume the stored fee, and only for the fill it belongs to.

        ``_last_sell_venue_fee`` is cleared on every call, and a record whose
        ``units`` or ``price`` disagree with this fill returns None.
        """
        _rec = self._last_sell_venue_fee
        self._last_sell_venue_fee = None
        if _rec is None:
            return None
        try:
            _units = float(units)
            _price = float(price)
        except (TypeError, ValueError):
            return None
        if not math.isclose(_rec.units, _units, rel_tol=1e-9, abs_tol=1e-12):
            return None
        if not math.isclose(_rec.price, _price, rel_tol=1e-9, abs_tol=1e-12):
            return None
        return _rec

    def _charged_fee_pct(
        self, record: Optional[SettledFillFee], fill_price: float
    ) -> Optional[float]:
        """``venue_fee_pct`` of ``record`` at ``fill_price``, charged in
        ``_venue_quote_currency`` or ``config.target_asset``."""
        return venue_fee_pct(
            record,
            fill_price,
            self._venue_quote_currency(),
            str(getattr(self.config, "target_asset", "") or "").strip().upper(),
        )

    def _buy_fee_pct(
        self, fill_price: float, fee_pct: Optional[float]
    ) -> Optional[float]:
        """The ``_charged_fee_pct`` of ``_last_fill_venue_fee`` at ``fill_price``, else
        ``fee_pct``."""
        charged = self._charged_fee_pct(self._last_fill_venue_fee, fill_price)
        return fee_pct if charged is None else charged

    def _fold_fee_pct(self, fill_price: float) -> Optional[float]:
        """``_buy_fee_pct`` of ``_fee_pct_read`` at ``fill_price``, the fee ``tranche_surplus_usd`` prices a fold's buy at."""
        return self._buy_fee_pct(fill_price, self._fee_pct_read())

    def _note_venue_fee_pct(
        self, record: Optional[SettledFillFee], fill_price: float
    ) -> None:
        """Raise ``highest_venue_fee_pct`` to the ``venue_fee_pct`` of ``record`` and log each rise."""
        charged = self._charged_fee_pct(record, fill_price)
        if charged is None:
            return
        held = self.highest_venue_fee_pct
        self.highest_venue_fee_pct = max(held, charged)
        if self.highest_venue_fee_pct == held:
            return
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"VENUE FEE: the venue charged {charged:.4f}% on this fill, the "
                f"highest it has reported for this bot. The Minimum Opposing "
                f"Trade Distance reads the larger of this fee and the Trading "
                f"Fee setting."
            ),
        )

    def opposing_distance_settings(self) -> DistanceSettings:
        """``distance_settings`` of ``config`` at ``highest_venue_fee_pct``, the one reading every distance check takes."""
        return distance_settings(self.config, self.highest_venue_fee_pct)

    def opposing_trade_distance_pct(self, band: Any = None) -> float:
        """The Minimum Opposing Trade Distance at ``band``, a percentage, read through ``opposing_distance_settings``."""
        return self.opposing_distance_settings().distance_at_band(band)

    def _unanswered_decisions(self, side: str) -> list:
        """The decisions ``get_idempotency_layer`` holds an unanswered id for on this
        bot, ``config.symbol`` and ``side``."""
        return get_idempotency_layer().unanswered_decisions(
            self.bot_id, self.config.symbol, side
        )

    def _unanswered_sends(self, side: str) -> list:
        """The sends ``get_idempotency_layer`` holds an unanswered id for on this bot,
        ``config.symbol`` and ``side``."""
        return get_idempotency_layer().unanswered_sends(
            self.bot_id, self.config.symbol, side
        )

    def _answers_this_send(
        self,
        order: Any,
        decision: str,
        answered: tuple,
        cost: float,
        sources: Optional[list],
        booking: Optional[dict],
    ) -> bool:
        """True where ``answered``, the ``(asked, sent, filled, price)`` of a repeat of
        ``decision``, is this send's own order: ``answer_is_send``, or a plan of only the
        decision's tranches that ``answer_fits_plan`` passes."""
        asked, sent, filled, price = answered
        queued = sources or []
        if answer_is_send(
            asked, sent, filled > 0 or self._last_settled_order is not order
        ):
            return True
        return len(lost_fold_tranches(decision, queued)) == len(
            queued
        ) and answer_fits_plan(
            asked,
            filled,
            price,
            cost,
            math.fsum(
                units_at_scrum(one) for one in (booking or {}).get("eligible") or queued
            ),
            SLIPPAGE_TOLERANCE_PCT,
        )

    def _lost_buy(self, decision: str) -> Any:
        """The ``_unanswered_sends`` buy ``decision`` names, None where it stands answered."""
        for send in self._unanswered_sends(SIDE_BUY):
            if send.intent.decision == decision:
                return send
        return None

    def _wallet_currency(self) -> str:
        """``wallet_currency`` of ``config.symbol`` and ``config.base_currency``."""
        return wallet_currency(self.config.symbol, self.config.base_currency)

    def _earlier_order_booking(self, send: Any, price: float) -> dict:
        """The ``_pay_queue_by_units`` keywords for the earlier order ``send`` names, at
        ``price``: a fold pays the tranches it named, and a shortfall buy keeps the floor
        and pays tranches queued before it."""
        paid_events = decision_tranche_events(send.intent.decision)
        floor = None
        if not paid_events:
            try:
                held = self.opposing_distance_settings()
                floor = [held.interval_pct, held.fee_pct, held.band_travel_pct]
            except DistanceSettingUnreadable:
                floor = None
        return {
            "price": float(price),
            "fee_pct": self._fee_pct_read(),
            "floor_distance": floor,
            "queued_before": None if paid_events else send.issued_at,
            "paid_events": paid_events,
        }

    async def _free_cash(self) -> Any:
        """``FreeCash`` of this bot's wallet: the venue's free balance, ``get_wallet_reservations`` in flight, and ``unsettled_usd`` of ``_sale_settlements``; None where no balance reads."""
        from .sizing import FreeCash, unsettled_usd

        quote = self._wallet_currency()
        free: Optional[float] = None
        try:
            free = float(getattr(await self._get_balance(quote), "free", 0) or 0)
        except Exception as balance_exc:
            try:
                found = (await self.exchange.get_balances()).get(quote)
                if found is not None:
                    free = float(getattr(found, "free", 0) or 0)
            except Exception as balances_exc:
                logger.warning(
                    "Bot %s could not read its %s balance: %s; %s",
                    self.bot_id,
                    quote,
                    balance_exc,
                    balances_exc,
                )
        if free is None:
            return None
        rate = float(self._quote_to_usd or 1.0)
        try:
            rules = await self._get_market_rules(self.config.symbol)
            settlement = getattr(rules, "settlement_days", None)
        except Exception:
            settlement = None
        unsettled = unsettled_usd(
            getattr(self, "_sale_settlements", ()), time.time(), settlement
        )
        return FreeCash(
            free_usd=free * rate,
            in_flight_usd=get_wallet_reservations().reserved(
                wallet_key(self.config.exchange_id, quote)
            ),
            unsettled_usd=unsettled * rate,
        )

    async def _buy_exceeds_free_cash(
        self, cost_usd: float, price: float, watch: OrderWatch
    ) -> bool:
        """True where ``cost_usd`` and its fee do not fit ``_free_cash``; each new ``_cash_waited`` figure logs once and calls ``send_low_balance``."""
        from ...core.notifications import send_low_balance
        from .sizing import FREE_CASH_UNREAD, free_cash_shortfall

        cash = await self._free_cash()
        fee_pct = self._fee_pct_read() or 0.0
        reason = (
            FREE_CASH_UNREAD
            if cash is None
            else free_cash_shortfall(cost_usd, fee_pct, cash)
        )
        if not reason:
            self._cash_waited: Optional[tuple] = None
            return False
        watch.cash = watch.refusal = reason
        held = (
            None
            if cash is None
            else tuple(
                round(figure, 2)
                for figure in (cash.free_usd, cash.in_flight_usd, cash.unsettled_usd)
            )
        )
        if watch.press or held != getattr(self, "_cash_waited", ()):
            self._cash_waited = held
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"BUY REFUSED (free cash) at ${price:.8f}: {reason}. It waits for "
                    f"the venue's free cash to move, and no read is asked for it "
                    f"until then."
                ),
            )
            self._emit_trade_notification("FOLD", "REFUSED", reason)
            if cash is not None:
                send_low_balance(self.config.symbol, reason)
        return True

    def _fee_pct_read(self) -> Optional[float]:
        """The ``fee_pct`` of ``opposing_distance_settings``, None where a setting holds
        no number."""
        try:
            return self.opposing_distance_settings().fee_pct
        except DistanceSettingUnreadable:
            return None

    def _pivot_distance_text(self) -> str:
        """``opposing_trade_distance_pct`` as a pivot line prints it, or the ``DistanceSettingUnreadable`` it raised."""
        try:
            return f"{self.opposing_trade_distance_pct():.2f}%"
        except DistanceSettingUnreadable as unread:
            return f"a distance that cannot be read ({unread})"

    def _refuse_unreadable_distance(
        self, unread: DistanceSettingUnreadable, side: str, price: float
    ) -> None:
        """Log ``unread`` once per held refusal: ``side`` refuses while a distance setting holds no number."""
        if not self._refusal_is_new(f"distance_unreadable_{side.lower()}", price):
            return
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"{side} REFUSED (opposing distance unreadable): {unread}, so "
                f"the Minimum Opposing Trade Distance cannot be read. Nothing "
                f"trades on it until the setting holds a number."
            ),
        )
        self._emit_trade_notification(
            side, "REFUSED", f"{unread.setting} {unread.reason}"
        )

    def _fill_fee_fields(self, fill_price: float) -> dict:
        """The ``SettledFill`` fee field for the fill that settled at ``fill_price``,
        read by ``fill_fee_fields`` off ``_last_fill_venue_fee``, which this consumes.

        It never reads ``config.trading_fee_pct``.
        """
        _rec = self._last_fill_venue_fee
        self._last_fill_venue_fee = None
        self._note_venue_fee_pct(_rec, fill_price)
        return fill_fee_fields(
            _rec,
            fill_price,
            self._venue_quote_currency(),
            getattr(self, "_quote_to_usd", 0.0),
        )

    def _settled_sale_proceeds(
        self, units: float, price: float, *, label: str
    ) -> float:
        """Value a settled sell at ``units`` times ``price`` minus the venue fee.

        ``_take_venue_fee`` supplying no usable fee books the gross and emits
        the reason to ``bot.log``, and ``config.trading_fee_pct`` is never
        substituted.
        """
        _units = float(units)
        _price = float(price)
        _gross = priced_usd(_units, _price)
        _fee = self._take_venue_fee(_units, _price)
        _refusal = ""
        if _fee is None or not _fee.reported:
            _refusal = "the venue reported no fee"
        elif not _fee.currency:
            _refusal = "the venue named no fee currency"
        elif self._venue_quote_currency() and _fee.currency != (
            self._venue_quote_currency()
        ):
            _refusal = (
                f"the venue charged the fee in {_fee.currency}, not the "
                f"{self._venue_quote_currency()} this sale is credited in"
            )
        elif _fee.fee_amount >= _gross:
            _refusal = (
                f"the reported fee ${_fee.fee_amount:.5f} is not smaller "
                f"than the gross ${_gross:.5f}"
            )
        if _refusal:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"{label} PROCEEDS BOOKED GROSS ${_gross:.5f} for "
                    f"{_units:.6f} @ ${_price:.8f}: {_refusal}. No fee "
                    f"was subtracted and none was estimated. Tranches "
                    f"read richer than the wallet if the venue did "
                    f"charge one."
                ),
            )
            return _gross
        _net = sale_proceeds_usd(_gross, _fee.fee_amount)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"{label} PROCEEDS BOOKED NET ${_net:.5f} for "
                f"{_units:.6f} @ ${_price:.8f}: gross ${_gross:.5f} "
                f"minus the ${_fee.fee_amount:.5f} {_fee.currency} fee "
                f"the venue reported."
            ),
        )
        return _net

    def _unit_rule(self, rules: Any, side: str) -> Optional[str]:
        """The ``market_unit_rule`` ``guarded_place_order`` reads for an order on ``side`` now."""
        return market_unit_rule(
            rules,
            self._asset_class(self.config.symbol),
            self.config.exchange_id,
            time.time(),
            side,
        )

    def _under_venue_minimum(
        self, units: float, price: float, rules: Any, side: str = SIDE_BUY
    ) -> bool:
        """True where ``minimum_reading`` reads an order on ``side`` of ``units`` at ``price`` under the minimum ``rules`` publish."""
        from .sizing import minimum_reading

        if rules is None:
            return False
        rule = self._unit_rule(rules, side)
        return minimum_reading(units, price, rule, rules).under_minimum

    async def _waits_for_minimum(
        self, trade: str, side: str, units: float, price: float, delta: float
    ) -> bool:
        """True while ``minimum_reading`` reads ``trade``'s order under the minimum; a wait's first read writes ``minimum_wait_line`` at ``delta``, and a read at or over it ends the wait."""
        from ...exchange.market_rules_store import quote_currency
        from .sizing import minimum_reading, minimum_wait_line

        rules = await self._get_market_rules(self.config.symbol)
        reading = minimum_reading(units, price, self._unit_rule(rules, side), rules)
        if not reading.under_minimum:
            self._minimum_waits.discard(trade)
            return False
        if trade not in self._minimum_waits:
            self._minimum_waits.add(trade)
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=minimum_wait_line(
                    trade, side, reading, quote_currency(self.config.symbol), delta
                ),
            )
        return True

    def _open_order_holder(
        self, side: str, units: float, price: float
    ) -> Optional[dict]:
        """``_farthest_open_order`` on ``side`` where ``units``, what this bot's open
        orders there leave a trade at ``price``, is none or under the venue minimum."""
        holder = self._farthest_open_order(side)
        if holder is None:
            return None
        rules = self._market_rules_cache.get(self.config.symbol)
        if units <= 0.0 or self._under_venue_minimum(units, price, rules, side):
            return holder
        return None

    def _note_unfilled_send(
        self, watch: OrderWatch, held: Optional[dict], order: Any, role: str
    ) -> None:
        """Name ``role``'s send the venue reported no fill for: ``open_order_hold`` of
        ``held``, the record it keeps open, on ``watch`` with a ``PLACED`` trade line,
        else the venue filling none of ``order`` on ``watch.refusal`` with a
        ``REFUSED`` one."""
        from ..gate_vocabulary import open_order_hold

        if held is not None:
            watch.open_order_hold = open_order_hold(held)
            self._emit_trade_notification(
                role, "PLACED", f"{watch.open_order_hold} has no fill yet"
            )
            return
        watch.refusal = (
            f"the venue filled none of order {getattr(order, 'id', '') or '?'}"
        )
        self._emit_trade_notification(role, "REFUSED", watch.refusal)

    def _refused_no_order(
        self, tag: str, role: str, watch: OrderWatch, pressed: bool = False
    ) -> str:
        """Write ``tag``'s line and, unless ``pressed``, ``role``'s ``REFUSED`` trade line for
        a send that answered None; return ``words``."""
        reason = watch.refusal or NO_ORDER_BACK
        words = reason
        if pressed and watch.held_by_age:
            words = f"{reason}. {watch.press_again()}"
        self._bus.emit("bot.log", bot_id=self.bot_id, message=f"{tag}: {words}.")
        if not pressed:
            self._emit_trade_notification(role, "REFUSED", reason)
        return words

    def _refused_rebalance(
        self, side: str, role: str, watch: OrderWatch, price: float, pressed: bool
    ) -> None:
        """``_refused_no_order`` for a rebalance ``side``: every press, kept as its
        ``PRESS_REFUSED`` outcome with ``watch``, and an unpressed refusal once a stretch
        ``_refusal_is_new`` opens."""
        if pressed:
            from ..container.press_outcome import PRESS_REFUSED

            words = self._refused_no_order(
                f"MANUAL FIRE {side}", role, watch, pressed=True
            )
            self.note_press(PRESS_REFUSED, words, watch)
        elif self._refusal_is_new("manual_no_order", price):
            self._refused_no_order(f"MANUAL FIRE {side}", role, watch)

    def _manual_sale_plan(
        self, price: float, rules: Any, cap_units: Optional[float] = None
    ) -> tuple[float, str]:
        """The ``_trade_room_units`` at ``price``, held to ``cap_units``, a Manual Fire sale sends, and why it sends none."""
        from ..gate_vocabulary import open_order_hold
        from .sizing import NO_UNITS_ABOVE_TARGET, UNDER_VENUE_MINIMUM

        units = self._trade_room_units(price)
        if cap_units is not None:
            units = min(units, max(0.0, cap_units))
        holder = self._open_order_holder(SIDE_SELL, units, price)
        if holder is not None:
            return max(0.0, units), open_order_hold(holder)
        if units <= 0.0:
            return 0.0, NO_UNITS_ABOVE_TARGET
        if self._under_venue_minimum(units, price, rules, SIDE_SELL):
            return units, UNDER_VENUE_MINIMUM
        return units, ""

    def _refuse_manual_fire(
        self,
        side: str,
        reason: str,
        units: float,
        price: float,
        head: str = MANUAL_REFUSAL_HEAD,
    ) -> None:
        """Write ``reason`` as a ``PRESS_REFUSED`` outcome, then ``MANUAL_REFUSAL_FORMATS[side]`` under ``head`` with ``units`` and the open orders."""
        from ..container.press_outcome import PRESS_REFUSED

        self.note_press(PRESS_REFUSED, reason)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=MANUAL_REFUSAL_FORMATS[side].format(
                head=head,
                reason=reason,
                units=units,
                price=price,
                open_units=self._open_order_units(side),
            ),
        )

    def _note_press_fill(
        self, watch: OrderWatch, filled: float, price: float, asked: float, booker: str
    ) -> None:
        """Keep the press's ``PRESS_FILLED`` outcome, or ``PRESS_SENT`` while nothing
        ``filled``, naming ``watch.sent`` and what of ``asked`` stays open under
        ``booker``."""
        from ..bot_container import FILL_DUST_UNITS
        from ..container.press_outcome import PRESS_FILLED, PRESS_SENT, count_text

        if filled > 0.0:
            kind = PRESS_FILLED
            words = (
                f"{watch.sent}; the venue filled {count_text(filled)} "
                f"at ${count_text(price)}"
            )
        else:
            kind = PRESS_SENT
            words = f"{watch.sent}; the venue reported no fill"
        record = self._resting_order_for(booker)
        if record is not None:
            open_units = float(record["asked"]) - float(record["booked"])
            words += f", and {count_text(open_units)} stay open at the venue"
        elif filled <= 0.0:
            words += ", and no part of it stays open"
        elif asked - filled > FILL_DUST_UNITS:
            words += f", and the other {count_text(asked - filled)} did not fill"
        self.note_press(kind, words)

    def _note_later_press_fill(self, units: float, fill_price: float) -> None:
        """Keep the ``PRESS_FILLED`` outcome of a later piece of an earlier press's
        order: ``units`` more at ``fill_price``."""
        from ..container.press_outcome import PRESS_FILLED, count_text

        self.note_press(
            PRESS_FILLED,
            f"the earlier press's order filled {count_text(units)} more at "
            f"${count_text(fill_price)}",
        )

    async def _press_venue_units(
        self, price: float, intended: str, announce: bool
    ) -> Optional[float]:
        """The venue's ``target_asset`` units a press reads first, or None once an unread, omitted or disputed balance refuses it."""
        from ..container.press_outcome import PRESS_REFUSED, count_text

        _qrate = float(self._quote_to_usd or 1.0)
        current_value = priced_usd(self._current_holdings, price, _qrate)
        dust = manual_fire_dust_band(self._target_balance)
        try:
            _xbal = await self._get_balance(self.config.target_asset)
            _xunits = float(
                getattr(_xbal, "total", 0) or getattr(_xbal, "free", 0) or 0.0
            )
            _absent = bool(getattr(_xbal, "absent", False))
        except Exception as _xb_exc:  # noqa: BLE001
            self.note_press(
                PRESS_REFUSED,
                f"the venue's {self.config.target_asset} balance could not be read "
                f"({_xb_exc}), so the position is not verified",
            )
            if announce or self._refusal_is_new("manual_balance_unreadable", price):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"{MANUAL_REFUSAL_HEAD}: could not read "
                        f"{self.config.target_asset} balance to verify the "
                        f"position ({_xb_exc}). Gates are bypassed on this "
                        f"path, so an unverified position is not traded."
                    ),
                )
            return None
        if _absent:
            self.note_press(
                PRESS_REFUSED,
                f"the venue left {self.config.target_asset} out of its balance "
                f"answer, so the position is not verified",
            )
            if announce or self._refusal_is_new("manual_balance_omitted", price):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"{MANUAL_REFUSAL_HEAD}: exchange OMITTED "
                        f"{self.config.target_asset} from its balance "
                        f"response, so the position cannot be verified."
                    ),
                )
            return None
        venue_units = _xunits
        _own_units, _sibling_units = self._claimable_exchange_units(_xunits)
        _xunits = min(_xunits, _own_units)
        _xvalue = _xunits * price * _qrate
        if not math.isfinite(_xvalue) or abs(_xvalue - current_value) > dust:
            self.note_press(
                PRESS_REFUSED,
                f"this bot holds {count_text(self._current_holdings)} "
                f"{self.config.target_asset} and the venue reports "
                f"{count_text(_xunits)} past the {count_text(_sibling_units)} other "
                f"bots on this venue hold, so a disputed position is not traded",
            )
            if announce or self._refusal_is_new("manual_position_mismatch", price):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"{MANUAL_REFUSAL_HEAD} (position mismatch): this "
                        f"bot has {self._current_holdings:.6f} "
                        f"{self.config.target_asset} (${current_value:.2f}) "
                        f"but the exchange reports {_xunits:.6f} "
                        f"(${_xvalue:.2f}) past the {_sibling_units:.6f} other "
                        f"bots on this venue hold. Gates are bypassed on this path, "
                        f"so it will not trade on a disputed position. "
                        f"Intended {intended} withheld."
                    ),
                )
                logger.warning(
                    "Bot %s %s refused: internal %.8f vs exchange %.8f %s",
                    self.bot_id,
                    "manual fire",
                    self._current_holdings,
                    _xunits,
                    self.config.target_asset,
                )
            return None
        return venue_units

    @order_turn
    async def _send_manual_sale(
        self,
        price: float,
        sell_amount: float,
        watch: OrderWatch,
        venue_units: Optional[float],
        lead: str,
        announce: bool = True,
        on_order: Optional[Callable[[], None]] = None,
        stack_rung: Optional[list] = None,
        label: str = "MANUAL_SCRUM",
        operator_initiated: bool = True,
    ) -> str:
        """Sell ``sell_amount`` at market as a Manual Fire sale, booked by ``_book_manual_sale`` with ``stack_rung``."""
        _scrum_label = label
        _operator_initiated = operator_initiated
        _tag = "SCRUM" if stack_rung is None else "STACK TRANCHE"
        _head = MANUAL_REFUSAL_HEAD if stack_rung is None else STACK_FIRE_REFUSAL_HEAD
        if self.held_by_age(watch, "SELL"):
            self._refused_rebalance(_tag, _scrum_label, watch, price, announce)
            return REBALANCE_REFUSED

        _spread_check = await self._checked_sale(price)
        if _spread_check.refusal:
            self._refuse_manual_fire(
                SIDE_SELL, _spread_check.refusal, sell_amount, price, _head
            )
            return REBALANCE_REFUSED

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"{lead} → selling {sell_amount:.6f} "
                f"{self.config.symbol.split('/')[0]} "
                f"(~${price:.8f}), the units above the Target past the "
                f"{self._open_order_units(SIDE_SELL):.6f} in open sales this "
                f"bot sent."
            ),
        )

        order = await self.guarded_place_order(
            symbol=self.config.symbol,
            side=OrderSide.SELL,
            order_type=OrderType.MARKET,
            amount=sell_amount,
            price=None,
            purpose=decision_purpose(EXCESS_SALE),
            watch=watch,
        )

        if order is None:
            self._refused_rebalance(_tag, _scrum_label, watch, price, announce)
            return REBALANCE_REFUSED

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"MANUAL FIRE {_tag} SENT: {watch.sent}.",
        )
        if on_order is not None:
            on_order()
        fill_amount, fill_price, _fill_is_real = await self._settled_fill(
            order, self.config.symbol, sell_amount, price
        )
        _manual_sale: dict = {
            "label": _scrum_label,
            "operator_initiated": _operator_initiated,
            "price": float(price),
        }
        if stack_rung is not None:
            _manual_sale["stack_rung"] = list(stack_rung)
        self._hold_resting_order(
            order,
            "_book_manual_sale",
            "sell",
            fill_amount,
            fill_price,
            _manual_sale,
        )
        _sale_asked = self._order_asked_units(
            self._last_settled_order or order, sell_amount
        )
        if fill_amount <= 0:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"MANUAL FIRE {_tag}: order placed but no "
                    f"filled amount reported (order.filled="
                    f"{getattr(order, 'filled', 'missing')}, "
                    f"order.amount={getattr(order, 'amount', 'missing')}). "
                    f"Aborting post-fill accounting; check exchange for actual state."
                ),
            )
            self._note_press_fill(watch, 0.0, price, _sale_asked, "_book_manual_sale")
            return REBALANCE_SENT
        await self._book_manual_sale(
            fill_amount,
            fill_price,
            _sale_asked,
            True,
            venue_units=venue_units,
            **_manual_sale,
        )
        self._note_press_fill(
            watch,
            fill_amount,
            fill_price or price,
            _sale_asked,
            "_book_manual_sale",
        )
        return REBALANCE_SENT

    @order_turn
    async def _execute_manual_rebalance(
        self,
        ticker,
        caller_intent: str = "manual_button",
        on_order: Optional[Callable[[], None]] = None,
    ) -> str:
        """Move holdings back to ``_target_balance`` with one order that fills at once,
        and answer ``REBALANCE_SENT``, ``REBALANCE_REFUSED`` or ``REBALANCE_UNFUNDED``.

        ``caller_intent`` picks the trade labels and the
        ``operator_initiated`` flag out of ``_INTENT_MAP`` and raises
        ``ValueError`` when unknown, and a delta inside
        ``manual_fire_dust_band`` is a logged no-op. Every intent, the Manual
        Fire button included, reads the venue's own ``target_asset`` balance,
        less the other bots' units ``_claimable_exchange_units`` names,
        before the size is decided and refuses a position the venue disputes
        by more than that band. A sale sends ``_manual_sale_plan``'s units.
        ``on_order`` runs once an order comes back.
        """

        _INTENT_MAP = {
            "manual_button": ("MANUAL_SCRUM", "MANUAL_FOLD", True),
        }
        if caller_intent not in _INTENT_MAP:
            raise ValueError(
                f"_execute_manual_rebalance: unknown caller_intent "
                f"{caller_intent!r}; expected one of "
                f"{sorted(_INTENT_MAP)}"
            )
        _scrum_label, _fold_label, _operator_initiated = _INTENT_MAP[caller_intent]

        self._manual_fire_pending = False
        _passed_rule_one = self._press_passed_rule_one
        self._press_passed_rule_one = False
        # The hold rate-limits a repeating tick; one deliberate press always answers.
        _announce_every_refusal = caller_intent == "manual_button"

        from ..container.press_outcome import PRESS_BOOKERS, PRESS_REFUSED

        _held = self._resting_order_for(*PRESS_BOOKERS)
        if _held is not None:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"MANUAL FIRE HELD: {self.hold_press(_held)}.",
            )
            return REBALANCE_REFUSED

        price = ticker.last
        if not price or price <= 0:
            self.note_press(PRESS_REFUSED, "the bot holds no valid price")
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message="MANUAL FIRE: no valid price; aborting.",
            )
            return REBALANCE_REFUSED

        try:
            await self._refresh_quote_to_usd()
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_execute_manual_rebalance",
                type(_sup).__name__,
                _sup,
            )
        _qrate = float(self._quote_to_usd or 1.0)
        _watch = self.order_watch(ticker)

        current_value = priced_usd(self._current_holdings, price, _qrate)
        delta_usd = target_delta_usd(current_value, self._target_balance)
        dust = manual_fire_dust_band(self._target_balance)

        # The pre-fill venue reading every intent takes, the button included.
        _venue_units = await self._press_venue_units(
            price,
            f"{'SELL' if delta_usd > 0 else 'BUY'} of ${abs(delta_usd):.2f}",
            _announce_every_refusal,
        )
        if _venue_units is None:
            return REBALANCE_REFUSED

        # A refused press carries the words the Fire button itself shows.
        _refusal_prefix = MANUAL_REFUSAL_HEAD

        if abs(delta_usd) <= dust:
            self.note_press(
                PRESS_REFUSED,
                f"the position sits within ${dust:.2f} of its Target, so no order "
                f"goes out",
            )
            if _announce_every_refusal or self._refusal_is_new("manual_dust", price):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"MANUAL FIRE: already within dust band "
                        f"(|delta|=${abs(delta_usd):.4f} <= "
                        f"${dust:.2f}). No-op."
                    ),
                )
            return REBALANCE_REFUSED

        from ..gate_vocabulary import RULE_ONE_PRESS_AGAIN
        from ..vote_boost import FOLD_SIDE, SCRUM_SIDE

        _rule_one = (
            ""
            if _passed_rule_one
            else self._rule_one_refusal(
                SCRUM_SIDE if delta_usd > 0 else FOLD_SIDE, price
            )
        )
        if _rule_one:
            _held = f"{_rule_one}. {RULE_ONE_PRESS_AGAIN}"
            self.note_press(PRESS_REFUSED, _held)
            if _announce_every_refusal or self._refusal_is_new(
                "manual_rule_one", price
            ):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"{_refusal_prefix}: {_held}.",
                )
            return REBALANCE_REFUSED

        if delta_usd > 0:
            _rules = await self._get_market_rules(self.config.symbol)
            _covering = self.press_covering_order(False, price)
            if _covering is not None:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"MANUAL FIRE HELD: {self.hold_press(_covering)}.",
                )
                return REBALANCE_REFUSED
            sell_amount, _sale_refusal = self._manual_sale_plan(price, _rules)
            if _sale_refusal:
                self._refuse_manual_fire(SIDE_SELL, _sale_refusal, sell_amount, price)
                return REBALANCE_REFUSED

            return await self._send_manual_sale(
                price,
                sell_amount,
                _watch,
                _venue_units,
                f"MANUAL FIRE SCRUM: delta=+${delta_usd:.4f} over target",
                _announce_every_refusal,
                on_order,
                label=_scrum_label,
                operator_initiated=_operator_initiated,
            )

        else:
            _covering = self.press_covering_order(True, price)
            if _covering is not None:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"MANUAL FIRE HELD: {self.hold_press(_covering)}.",
                )
                return REBALANCE_REFUSED
            _stacked = await self._open_order_refusal(
                SIDE_BUY, price, _watch, _announce_every_refusal
            )
            if _stacked:
                self.note_press(PRESS_REFUSED, _stacked)
                return REBALANCE_REFUSED
            if self.held_by_age(_watch, "BUY"):
                self._refused_rebalance(
                    "FOLD", _fold_label, _watch, price, _announce_every_refusal
                )
                return REBALANCE_REFUSED

            _fee: Optional[float] = None
            try:
                _fee = self.opposing_distance_settings().fee_pct
            except DistanceSettingUnreadable:
                _fee = None

            _denom_pre = price * _qrate
            _open_buy_units = self._open_order_units(SIDE_BUY)
            _room_usd = max(0.0, -delta_usd - _open_buy_units * _denom_pre)
            _room_units = _room_usd / _denom_pre if _denom_pre > 0 else 0.0
            _plan = self._reached_fold_plan(ticker, with_marked=True)
            _growth_preview = self._preview_fold_growth(
                _plan,
                _room_units,
                price,
                _fee,
            )
            _preview_unreadable = int(
                getattr(self, "_fold_preview_unreadable_refs", 0) or 0
            )
            if _preview_unreadable:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD SIZING REF UNREADABLE: {_preview_unreadable} of "
                        f"{len(self._fold_tranches)} queued tranche(s) hold a "
                        f"ref that is not a finite number (nan or inf). Those "
                        f"set no discharge order and add no prospective "
                        f"growth, so this buy is sized on the "
                        f"{len(self._fold_tranches) - _preview_unreadable} "
                        f"readable one(s). The ladder is NOT altered here. "
                        f"Repair the row in bot state to bring those tranches "
                        f"back into the sizing."
                    ),
                )
                logger.warning(
                    "Bot %s fold sizing ref unreadable on %d of %d " "tranche(s)",
                    self.bot_id,
                    _preview_unreadable,
                    len(self._fold_tranches),
                )
            _preview_unsizable = int(
                getattr(self, "_fold_preview_unreadable_units", 0) or 0
            )
            if _preview_unsizable:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD SIZING UNITS UNREADABLE: {_preview_unsizable} of "
                        f"{len(self._fold_tranches)} queued tranche(s) hold "
                        f"units that are not a finite number (nan or inf). "
                        f"Those discharge nothing and add no prospective "
                        f"growth, so this buy is sized on the remaining "
                        f"readable one(s). The ladder is NOT altered here. "
                        f"Repair the row in bot state to bring those tranches "
                        f"back into the sizing."
                    ),
                )
                logger.warning(
                    "Bot %s fold sizing units unreadable on %d of %d " "tranche(s)",
                    self.bot_id,
                    _preview_unsizable,
                    len(self._fold_tranches),
                )
            buy_usd_target = _room_usd + _growth_preview
            quote_currency = self._wallet_currency()
            _wallet_key = wallet_key(self.config.exchange_id, quote_currency)
            _reservations = get_wallet_reservations()
            _cash = await self._free_cash()
            buy_usd = (
                0.0
                if _cash is None
                else free_cash_spend_usd(
                    buy_usd_target, _cash.spendable_usd, _fee or 0.0
                )
            )
            denom = price * _qrate
            buy_amount = (
                fold_units(buy_usd, denom, FRACTIONAL_UNITS) if denom > 0 else 0.0
            )
            if buy_usd <= 0:
                from ...core.notifications import send_low_balance
                from .sizing import FREE_CASH_UNREAD, free_cash_shortfall

                _why = (
                    FREE_CASH_UNREAD
                    if _cash is None
                    else free_cash_shortfall(buy_usd_target, _fee or 0.0, _cash)
                )
                self.note_press(PRESS_REFUSED, _why)
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"MANUAL FIRE FOLD REFUSED: {_why}. Cannot rebalance.",
                )
                if _cash is not None:
                    send_low_balance(self.config.symbol, _why)
                return REBALANCE_UNFUNDED
            if self.held_by_age(_watch, "BUY"):
                self._refused_rebalance(
                    "FOLD", _fold_label, _watch, price, _announce_every_refusal
                )
                return REBALANCE_REFUSED
            _judged = await self._counted_book_spread(price)
            if _judged.price is None:
                self._refuse_manual_fire(
                    SIDE_BUY, spread_refusal(_judged), _room_units, price
                )
                return REBALANCE_REFUSED
            if _growth_preview > 1e-9:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"MANUAL FIRE FOLD: sizing against the "
                        f"POST-growth target — base deficit "
                        f"${_room_usd:.4f} + prospective compound "
                        f"growth ${_growth_preview:.4f} = "
                        f"${buy_usd_target:.4f}. Without this the "
                        f"fold would land ${_growth_preview:.4f} "
                        f"short and could not compound."
                    ),
                )
            clipped = buy_usd < buy_usd_target
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"MANUAL FIRE FOLD: delta=-${buy_usd_target:.4f} "
                    f"under target → buying {buy_amount:.6f} "
                    f"{self.config.symbol.split('/')[0]} "
                    f"(~${price:.8f}) with ${buy_usd:.4f}"
                    f"{f' (CLIPPED by {quote_currency})' if clipped else ''}, "
                    f"past the {_open_buy_units:.6f} units in open buys this bot "
                    f"sent."
                ),
            )

            _decision = rezero_buy_decision(
                self._unanswered_decisions(SIDE_BUY), self._fold_tranches, SHORTFALL_BUY
            )
            _lost = self._lost_buy(_decision)
            _reservations.reserve(_wallet_key, buy_usd)
            try:
                order = await self.guarded_place_order(
                    symbol=self.config.symbol,
                    side=OrderSide.BUY,
                    order_type=OrderType.MARKET,
                    amount=buy_amount,
                    price=None,
                    purpose=decision_purpose(_decision),
                    watch=_watch,
                )
            finally:
                _reservations.release(_wallet_key, buy_usd)

            if order is None:
                self._refused_rebalance(
                    "FOLD", _fold_label, _watch, price, _announce_every_refusal
                )
                return REBALANCE_REFUSED

            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"MANUAL FIRE FOLD SENT: {_watch.sent}.",
            )
            if on_order is not None:
                on_order()
            fill_amount, fill_price, _fill_is_real = await self._settled_fill(
                order, self.config.symbol, buy_amount, price
            )
            _manual_purchase = {
                "label": _fold_label,
                "operator_initiated": _operator_initiated,
                "price": float(price),
                "floor_distance": None,
                "fee_pct": _fee,
                "plan": _plan,
                "rezero_share": (
                    _room_usd / buy_usd_target if buy_usd_target > 0 else 1.0
                ),
            }
            _asked = self._order_asked_units(
                self._last_settled_order or order, buy_amount
            )
            if (
                _lost is not None
                and not answer_is_send(_asked, _lost.intent.amount, True)
                and not answer_fits_plan(
                    _asked,
                    fill_amount,
                    fill_price or price,
                    buy_usd / _qrate,
                    0.0,
                    SLIPPAGE_TOLERANCE_PCT,
                )
            ):
                _manual_purchase.pop("plan")
                _manual_purchase.pop("rezero_share")
                _manual_purchase.update(self._earlier_order_booking(_lost, price))
                _manual_purchase["floor_distance"] = None
            self._hold_resting_order(
                order,
                "_book_manual_purchase",
                "buy",
                fill_amount,
                fill_price,
                _manual_purchase,
            )
            if fill_amount <= 0:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"MANUAL FIRE FOLD: order placed but no "
                        f"filled amount reported (order.filled="
                        f"{getattr(order, 'filled', 'missing')}, "
                        f"order.amount={getattr(order, 'amount', 'missing')}). "
                        f"Aborting post-fill accounting; check exchange for actual state."
                    ),
                )
                self._note_press_fill(
                    _watch, 0.0, price, _asked, "_book_manual_purchase"
                )
                return REBALANCE_SENT
            await self._book_manual_purchase(
                fill_amount,
                fill_price,
                self._order_asked_units(self._last_settled_order or order, buy_amount),
                True,
                venue_units=_venue_units,
                **_manual_purchase,
            )
            self._note_press_fill(
                _watch,
                fill_amount,
                fill_price or price,
                _asked,
                "_book_manual_purchase",
            )
        return REBALANCE_SENT

    async def _book_manual_sale(
        self,
        units: float,
        fill_price: float,
        asked: float,
        _first: bool,
        *,
        label: str,
        operator_initiated: bool,
        price: float,
        venue_units: Optional[float] = None,
        stack_rung: Optional[list] = None,
    ) -> None:
        """Book one settled piece of a Manual Fire sale, or of a lost order
        ``_settle_lost_order`` books, as fold tranches, and announce it in the words
        ``fill_booker`` gives ``operator_initiated``.

        ``venue_units`` is the venue reading taken before the order, None for a later
        piece, which moves ``_audited_venue_units`` by ``units``. A Stack Tranche
        Fire names its tranche in ``stack_rung``, which ``_spend_fired_rung`` spends.
        """
        fill_amount = units
        if fill_price <= 0:
            fill_price = price
        if venue_units is None and operator_initiated:
            self._note_later_press_fill(fill_amount, fill_price)
        _rung_events: tuple = ()
        if stack_rung is not None:
            _rung_events = self._spend_fired_rung(stack_rung, fill_amount, fill_price)

        fill_usd = self._settled_sale_proceeds(fill_amount, fill_price, label=label)
        self._current_holdings = max(0.0, self._current_holdings - fill_amount)
        if venue_units is not None:
            self._record_audited_venue_units(venue_units - fill_amount)
        else:
            self._record_venue_units_after_fill(-fill_amount)

        _manual_routed_total = self._route_scrum_proceeds_via_wires(
            scrum_usd=fill_usd,
            sold_units=fill_amount,
            sell_fill=fill_price,
            label="manual_scrum",
        )
        _manual_wire_share = routed_share_pct(fill_usd, _manual_routed_total)
        fill_usd = max(0.0, fill_usd - _manual_routed_total)
        self._note_sale_left(fill_amount, fill_usd)

        self._main_lots.sort(key=lambda l: l["initial_buy_price"], reverse=True)
        _manual_tranche_count_before = len(self._fold_tranches)
        _manual_event_ts = time.time()
        _manual_records, _manual_unqueued = fold_tranche_records(
            self._main_lots,
            fill_price,
            fill_amount,
            fill_usd,
            opposing_event_id(label, _manual_event_ts),
            _manual_event_ts,
            _manual_wire_share,
        )
        for _record in _manual_records:
            _record["operator_initiated"] = operator_initiated
        _manual_records = self._queue_sale_tranches(
            _manual_records, fill_usd, fill_amount, fill_price
        )
        self._tranches_created_lifetime += len(_manual_records)
        new_tranches_count = len(_manual_records)
        if _manual_unqueued > 1e-12:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD ALIGNMENT SHORT: this sale sold "
                    f"{fill_amount:.8f} units and the lot book covered "
                    f"only {fill_amount - _manual_unqueued:.8f}. "
                    f"{_manual_unqueued:.8f} units are queued against no "
                    f"tranche and will not be bought back."
                ),
            )

        # Returns how many tranches the merge removed.
        new_tranches_count -= self._bound_new_fold_tranches(
            _manual_tranche_count_before
        )
        from ..bot_variants import STANDING_TRANCHES

        if not operator_initiated:
            self._mark_shadow_rows(_manual_tranche_count_before)
        if await self._trades_whole_units(SIDE_BUY, STANDING_TRANCHES):
            self._mark_standing_tranches(_manual_tranche_count_before)

        _combined_n, _ = self._combine_fold_tranches_within_distance()
        new_tranches_count = max(0, new_tranches_count - _combined_n)

        self._fund_standing_tranches()
        self._land_pending_wire_credits()

        self._count_trade_volume(fill_amount, fill_price)

        _book = fill_booker(operator_initiated)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"{_book.head} SCRUM FILLED: {fill_amount:.6f} "
                f"@ ${fill_price:.8f} = ${fill_usd:.4f}{_book.booker}. "
                f"{new_tranches_count} tranche(s) queued{_book.mark}. Holdings now "
                f"{self._current_holdings:.6f} "
                f"(~${priced_usd(self._current_holdings, price, float(self._quote_to_usd or 1.0)):.2f})."
            ),
        )
        self._emit_voting_panel_snapshot_at_fire(
            side="SELL", trade_action=str(label or "MANUAL_SCRUM")
        )
        self._emit_gate_decision_at_fire(
            side="SELL", trade_action=str(label or "MANUAL_SCRUM")
        )
        try:
            self._bus.emit(
                "pnl.event",
                bot_id=self.bot_id,
                data={
                    "kind": "SCRUM",
                    "asset": self.config.target_asset,
                    "symbol": self.config.symbol,
                    "units": float(fill_amount),
                    "fill_price": float(fill_price),
                    "usd_captured": float(fill_usd) * float(self._quote_to_usd or 1.0),
                    "operator_initiated": operator_initiated,
                    "manual_kind": label,
                },
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_book_manual_sale",
                type(_sup).__name__,
                _sup,
            )
        _fill_usd_true = float(fill_usd) * float(self._quote_to_usd or 1.0)
        self.stats.total_scrummed_usd += _fill_usd_true
        self.note_scrum_retention_usd(_fill_usd_true)
        self._last_trade_side = "SCRUM"
        self._last_trade_price = fill_price
        self._reset_opposing_hysteresis_after_fill()
        from .sizing import record_event_ids

        self._announce_fill(
            kind=label,
            side=FILL_SELL,
            units=fill_amount,
            price=fill_price,
            usd=fill_usd,
            profit=0.0,
            operator_initiated=operator_initiated,
            fee=self._fill_fee_fields(fill_price),
            spent_event_ids=_rung_events,
            opened_event_ids=record_event_ids(_manual_records),
        )

    async def _book_manual_purchase(
        self,
        units: float,
        fill_price: float,
        asked: float,
        _first: bool,
        *,
        label: str,
        operator_initiated: bool,
        price: float,
        venue_units: Optional[float] = None,
        floor_distance: Optional[list] = None,
        fee_pct: Optional[float] = None,
        queued_before: Optional[float] = None,
        paid_events: Optional[list] = None,
        plan: Optional[list] = None,
        rezero_share: float = 1.0,
    ) -> None:
        """Book one settled piece of a Manual Fire or lost buy against the queue, grow by ``_apply_surplus_growth``, then announce it."""
        from .sizing import MANUAL_FIRE_SOURCE, tranche_surplus_usd

        fill_amount = units
        if fill_price <= 0:
            fill_price = price
        if venue_units is None and operator_initiated:
            self._note_later_press_fill(fill_amount, fill_price)
        _floor = DistanceSettings(*floor_distance) if floor_distance else None

        _had_queue = bool(self._fold_tranches)
        _lots_before = len(self._main_lots)
        if plan is None:
            _paid_usd, _discharged = self._pay_queue_by_units(
                fill_amount,
                fill_price,
                _floor,
                fee_pct,
                operator_initiated,
                queued_before,
                paid_events,
            )
            _rezero_units = fill_amount
        else:
            self._main_lots.append(
                {
                    "units": fill_amount,
                    "initial_buy_price": fill_price,
                    "operator_initiated": operator_initiated,
                }
            )
            _share = min(1.0, fill_amount / asked) if asked > 0 else 1.0
            _plan_fee_pct = self._buy_fee_pct(fill_price, fee_pct)
            (
                _paid_usd,
                _paid_units,
                _paid_ids,
                _discharged,
                _paid,
                _standing,
                _names,
            ) = self._pay_reached_tranches(plan, _share, fill_price, _plan_fee_pct)
            self._queue_payment = QueuePayment(
                _paid_ids,
                _paid_units,
                _plan_fee_pct,
                tuple(_paid),
                _standing,
                tuple(_names),
            )
            _rezero_units = fill_amount * rezero_share
        _gain_usd = tranche_surplus_usd(
            _paid_usd, _rezero_units, fill_price, self._queue_payment.fee_pct
        )
        for _lot in self._main_lots[_lots_before:]:
            _lot["read_price"] = price
        _book = fill_booker(operator_initiated)
        _head = (
            f"{_book.head} FOLD FILLED: {fill_amount:.6f} @ "
            f"${fill_price:.8f}{_book.booker}."
        )
        if not _had_queue:
            msg = f"{_head} No tranches queued; opened new lot{_book.mark}."
        elif plan is not None:
            msg = (
                f"{_head} Paid ${_paid_usd:.4f} of {_discharged} queued "
                f"Fold Tranche(s) its price reaches; their dollars past re-zeroing "
                f"the Target Delta are Surplus ${_gain_usd:.4f}."
            )
        elif _floor is None:
            msg = (
                f"{_head} Discharged {_discharged} tranche(s) bypassing price-floor "
                f"gates{_book.override}."
            )
        else:
            _held_above = sum(
                1
                for t in self._fold_tranches
                if fill_price > tranche_rebuy_price(t, _floor)
            )
            msg = (
                f"{_head} Discharged {_discharged} tranche(s), "
                f"each at or under its own sale price less the distance; "
                f"{_held_above} above that stay queued unpaid."
            )

        self._current_holdings += fill_amount
        if venue_units is not None:
            self._record_audited_venue_units(venue_units + fill_amount)
        else:
            self._record_venue_units_after_fill(fill_amount)
        self._count_trade_volume(fill_amount, fill_price)
        await self._book_then_ladder(
            lambda: self._report_fold_by_units(
                fill_amount,
                fill_price,
                price,
                label,
                operator_initiated,
                _gain_usd,
                msg,
                source=MANUAL_FIRE_SOURCE,
            ),
            {"fold_price": fill_price, "fold_size": fill_amount, "path": label},
        )

    async def _book_earlier_order(
        self,
        units: float,
        fill_price: float,
        _asked: float,
        _first: bool,
        *,
        price: float,
        fee_pct: Optional[float] = None,
        floor_distance: Optional[list] = None,
        queued_before: Optional[float] = None,
        paid_events: Optional[list] = None,
    ) -> None:
        """Book one settled piece of the earlier order a repeated decision's send got
        back, which no plan sized: ``_pay_queue_by_units`` pays the queue, the rest
        joins ``_main_lots``, and it grows by ``tranche_surplus_usd`` of what it paid.
        ``_book_purchase_units`` already added its units.
        """
        from .sizing import EARLIER_ORDER_SOURCE, tranche_surplus_usd

        fill_amount = float(units)
        if fill_price <= 0:
            fill_price = price
        _paid_usd, _discharged = self._pay_queue_by_units(
            fill_amount,
            fill_price,
            DistanceSettings(*floor_distance) if floor_distance else None,
            fee_pct,
            False,
            queued_before,
            paid_events,
        )
        self._report_fold_by_units(
            fill_amount,
            fill_price,
            price,
            "FOLD",
            False,
            tranche_surplus_usd(
                _paid_usd, fill_amount, fill_price, self._queue_payment.fee_pct
            ),
            (
                f"EARLIER ORDER BOOKED: the venue answered this repeat with an earlier "
                f"order, {fill_amount:.6f} @ ${fill_price:.8f}. Its units paid "
                f"{_discharged} queued tranche(s) whole and the rest joined the lots, "
                f"so no second order went out."
            ),
            source=EARLIER_ORDER_SOURCE,
        )

    def _pay_queue_by_units(
        self,
        fill_amount: float,
        fill_price: float,
        floor: Optional[DistanceSettings],
        fee_pct: Optional[float],
        operator_initiated: bool,
        queued_before: Optional[float] = None,
        paid_events: Optional[list] = None,
    ) -> tuple[float, int]:
        """Pay ``fill_amount`` units down ``_fold_discharge_order`` tranches ``fill_price`` reaches; answer dollars paid and tranches ended."""
        from ..stack_math import is_standing
        from .sizing import held_cycle_profit, record_event_ids, scale_cycle_profit

        buy_fee_pct = self._buy_fee_pct(fill_price, fee_pct)
        if not self._fold_tranches:
            self._queue_payment = QueuePayment((), 0.0, buy_fee_pct)
            self._main_lots.append(
                {
                    "units": fill_amount,
                    "initial_buy_price": fill_price,
                    "operator_initiated": operator_initiated,
                }
            )
            return 0.0, 0
        paid_usd = 0.0
        remaining = fill_amount
        consumed = []
        paid: list[dict] = []
        paid_pairs: list[tuple[Optional[float], float]] = []
        paid_names: list[str] = []
        standing_usd = 0.0
        restored_units = 0.0
        named = set(paid_events or ())
        credit_spent = order_spent_credit(
            fill_amount * fill_price,
            [t for t in self._fold_tranches if tranche_event_names(t) & named],
        )
        for t in self._fold_discharge_order():
            if remaining <= 1e-12:
                break
            if floor is not None and fill_price > tranche_rebuy_price(t, floor):
                continue
            if floor is None and not self._fill_reaches(t, fill_price):
                continue
            if queued_before is not None and not queued_by(t, queued_before):
                continue
            if named and not tranche_event_names(t) & named:
                continue
            # _fold_discharge_order yields finite units.
            t_units = float(t.get("units", 0.0) or 0.0)
            take = min(t_units, remaining)
            if take <= 1e-12:
                continue
            restore_usd = take * (tranche_restore_price(t) or 0.0)
            piece_usd = restore_usd + held_cycle_profit(t) * take / t_units
            paid_usd += piece_usd
            if is_standing(t):
                standing_usd += piece_usd
            else:
                paid_pairs.append((self._fold_threshold(t), piece_usd))
                paid_names.append("+".join(record_event_ids([t])))
            paid.append(t)
            restored_units += take
            self._main_lots.append(
                {
                    "units": take,
                    "initial_buy_price": t.get("initial_buy_price", fill_price),
                    "operator_initiated": operator_initiated,
                }
            )
            _credit = 0.0 if credit_spent else held_wire_usd(t)
            _t_usd = float(t.get("usd", 0.0) or 0.0)
            t["units"] = t_units - take
            if t_units > 0:
                t["usd"] = _credit + (_t_usd - _credit) * (t["units"] / t_units)
                scale_cycle_profit(t, t["units"] / t_units)
                if credit_spent:
                    scale_wire_credits(t, t["units"] / t_units)
            remaining -= take
            if t["units"] <= 1e-12:
                consumed.append(t)
            else:
                self._note_filled_part(t, restore_usd, take, fill_price, buy_fee_pct)

        for t in consumed:
            self._return_wire_credits_to_pool(t)
            self._fold_tranches.remove(t)
        if consumed:
            try:
                self._tranches_closed_lifetime = int(
                    getattr(self, "_tranches_closed_lifetime", 0) or 0
                ) + len(consumed)
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "_pay_queue_by_units",
                    type(_sup).__name__,
                    _sup,
                )

        if remaining > 1e-12:
            self._main_lots.append(
                {
                    "units": remaining,
                    "initial_buy_price": fill_price,
                    "operator_initiated": operator_initiated,
                }
            )

        self._queue_payment = QueuePayment(
            record_event_ids(paid),
            restored_units,
            buy_fee_pct,
            tuple(paid_pairs),
            standing_usd,
            tuple(paid_names),
        )
        return paid_usd, len(consumed)

    def _report_fold_by_units(
        self,
        fill_amount: float,
        fill_price: float,
        price: float,
        label: str,
        operator_initiated: bool,
        gain_usd: float,
        msg: str,
        source: str = "",
    ) -> None:
        """``_apply_surplus_growth`` of ``gain_usd`` over ``_queue_payment.paid``, then log ``msg`` and announce one settled piece."""
        payment = self._queue_payment
        self._queue_payment = NO_QUEUE_PAYMENT
        self._note_fold_left(fill_amount, fill_price)
        _growth_applied = self._apply_surplus_growth(
            gain_usd,
            payment.paid,
            str(source or label),
            standing_usd=payment.standing_usd,
            units_bought=fill_amount,
            units_at_scrum=payment.units_at_scrum,
            fill_price=fill_price,
            fee_pct=payment.fee_pct,
            names=payment.names,
        )

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                msg + f" Holdings now "
                f"{self._current_holdings:.6f} "
                f"(~${priced_usd(self._current_holdings, price, float(self._quote_to_usd or 1.0)):.2f})."
            ),
        )
        self.stats.total_folded_usd += float(
            fill_amount * fill_price * float(self._quote_to_usd or 1.0)
        )
        self.reset_swos_cycle()
        self._last_trade_side = "FOLD"
        self._reset_opposing_hysteresis_after_fill()
        self._emit_voting_panel_snapshot_at_fire(
            side="BUY", trade_action=str(label or "MANUAL_FOLD")
        )
        self._emit_gate_decision_at_fire(
            side="BUY", trade_action=str(label or "MANUAL_FOLD")
        )
        try:
            self._bus.emit(
                "pnl.event",
                bot_id=self.bot_id,
                data={
                    "kind": "FOLD",
                    "asset": self.config.target_asset,
                    "symbol": self.config.symbol,
                    "units_rebought": float(fill_amount),
                    "fill_price": float(fill_price),
                    "usd_spent": float(fill_amount * fill_price)
                    * float(self._quote_to_usd or 1.0),
                    "operator_initiated": operator_initiated,
                    "manual_kind": label,
                },
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_book_manual_purchase",
                type(_sup).__name__,
                _sup,
            )
        self._last_trade_price = fill_price
        self._announce_fill(
            kind=label,
            side=FILL_BUY,
            units=fill_amount,
            price=fill_price,
            usd=fill_amount * fill_price,
            profit=_growth_applied,
            operator_initiated=operator_initiated,
            fee=self._fill_fee_fields(fill_price),
            spent_event_ids=payment.event_ids,
            opened_event_ids=self._take_opened_stack_events(),
            growth=_growth_applied.record,
        )

    def _route_unfoldable_proceeds(
        self, units: float, fill_price: float, label: str
    ) -> float:
        """Send each wire its share of a sale that queues no buy-back: every dollar
        ``_settled_sale_proceeds`` leaves is Profit to
        ``_route_scrum_proceeds_via_wires``. Answers the USD routed."""
        proceeds = self._settled_sale_proceeds(units, fill_price, label=label.upper())
        return self._route_scrum_proceeds_via_wires(
            scrum_usd=proceeds,
            sold_units=units,
            sell_fill=fill_price,
            label=label,
            profit_usd=proceeds,
        )

    @order_turn
    async def _execute_detonation(
        self,
        ticker,
        shadow_rows: Optional[list] = None,
        watch: Optional[OrderWatch] = None,
    ) -> bool:
        """Sell everything above ``_anchor_target_balance`` and reset to it, or with
        ``shadow_rows`` what those rows stand above their own cost.

        Sizes the sale from ``_venue_claimable_units``, so the amount comes
        from the exchange balance rather than from the attributed
        ``_current_holdings``. Clears ``_fold_tranches`` and
        ``_surplus_past_cap_usd``, reseeds ``_main_lots`` at the fill price,
        and announces an ``AUTO_DETONATION`` fill through ``_announce_fill``.
        Returns True once the venue figure decided the harvest, and False on
        every refusal, which ``_tick_detonation`` reads as no fire.
        ``shadow_rows`` sizes from ``_shadow_exit_plan`` and leaves the parent's
        queue, lots and target to ``_book_shadow_detonation``.
        """
        price = getattr(ticker, "last", None)
        if not price or price <= 0:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message="DETONATION: no valid price; aborting.",
            )
            return False
        _watch = watch or self.order_watch(ticker)
        if self.held_by_age(_watch, "SELL"):
            return False

        if shadow_rows is not None:
            sell_amount, _booking = self._shadow_exit_plan(shadow_rows, price)
            if sell_amount <= 0:
                return False
            _lost_exit = standing_shadow_exit(
                self._unanswered_decisions(SIDE_SELL), shadow_rows
            )
            if narrower_shadow_exit(_lost_exit, shadow_rows, self._shadow_tranches):
                if self._refusal_is_new("shadow_lost_order", price):
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"SHADOW HELD (lost order): {len(shadow_rows)} row(s) clear "
                            f"at ${price:.8f}, and an earlier exit named more rows and "
                            f"has no answer from the venue. Nothing is sent until those "
                            f"rows clear together."
                        ),
                    )
                return False
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"SHADOW DETONATION: {len(shadow_rows)} row(s) hold "
                    f"{self._shadow_held_units():.8f} units, selling "
                    f"{sell_amount:.8f} (~${price:.8f}), what they stand "
                    f"above their cost."
                ),
            )
            return await self._sell_detonation(
                sell_amount,
                price,
                SHADOW_BOOKER,
                _booking,
                decision=_lost_exit or shadow_exit_decision(shadow_rows),
                watch=_watch,
            )

        from ...exchange.api_logger import asked_because

        with asked_because(
            f"the units a detonation of bot {self.bot_id} sells",
            "the detonation decision fired",
        ):
            venue_units, refusal = await self._venue_claimable_units()
        if venue_units is None:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"DETONATION REFUSED: {refusal}. The sale is sized from "
                    f"the exchange balance, not from the "
                    f"{self._current_holdings:.8f} units attributed to this "
                    f"bot, so nothing was sold."
                ),
            )
            logger.warning(
                "Bot %s detonation refused — %s (attributed %.8f units)",
                self.bot_id,
                refusal,
                self._current_holdings,
            )
            return False
        if self.held_by_age(_watch, "SELL"):
            return False

        _qrate = float(self._quote_to_usd or 1.0)
        current_value = priced_usd(venue_units, price, _qrate)
        excess_usd = target_delta_usd(current_value, self._anchor_target_balance)
        if excess_usd <= 0:
            return True

        from .sizing import sized_units, units_above_target

        _open_units = self._open_order_units(SIDE_SELL)
        sell_amount = sized_units(
            units_above_target(
                venue_units - _open_units, self._anchor_target_balance, price, _qrate
            ),
            FRACTIONAL_UNITS,
        )
        sell_amount = min(sell_amount, venue_units)
        _holder = self._open_order_holder(SIDE_SELL, sell_amount, price)
        if _holder is not None:
            from ..gate_vocabulary import open_order_hold

            if self._refusal_is_new("detonation_open_order", price):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"DETONATION HELD: {open_order_hold(_holder)}. The "
                        f"{_open_units:.8f} units in open sales this bot sent cover "
                        f"the units above the anchor, so nothing is sold."
                    ),
                )
            return False
        if sell_amount <= 0:
            return True

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"DETONATION HARVEST: exchange holds {venue_units:.8f} "
                f"{self.config.symbol.split('/')[0]} for this bot "
                f"(value=${current_value:.2f}), "
                f"anchor=${self._anchor_target_balance:.2f}, "
                f"selling {sell_amount:.6f} "
                f"{self.config.symbol.split('/')[0]} "
                f"(~${price:.8f}) to lock in "
                f"${excess_usd:.2f} gains."
            ),
        )

        return await self._sell_detonation(
            sell_amount,
            price,
            "_book_detonation",
            {"excess_usd": float(excess_usd)},
            {"venue_units": venue_units},
            watch=_watch,
        )

    async def _sell_detonation(
        self,
        sell_amount: float,
        price: float,
        booker: str,
        booking: dict,
        first_piece: Optional[dict] = None,
        decision: str = DETONATION_SALE,
        *,
        watch: OrderWatch,
    ) -> bool:
        """Send one market sale of ``sell_amount`` under ``decision`` and book its fill
        through ``booker`` with ``booking``, plus ``first_piece`` for the piece settled
        here.

        False is a venue that returned no order; True is a sent order, a filled or
        unreported one alike. A repeated ``decision`` books an earlier order as its
        share of ``sell_amount``.
        """
        _repeats = decision in self._unanswered_decisions(SIDE_SELL)
        await self._exit_spread_note(price, "DETONATION")
        order = await self.guarded_place_order(
            symbol=self.config.symbol,
            side=OrderSide.SELL,
            order_type=OrderType.MARKET,
            amount=sell_amount,
            price=None,
            purpose=decision_purpose(decision),
            watch=watch,
            below_target="Detonation",
        )

        if order is None:
            self._refused_no_order("DETONATION", "DETONATION", watch)
            return False

        fill_amount, fill_price, _ = await self._settled_fill(
            order, self.config.symbol, sell_amount, price, label="DETONATION"
        )
        self._hold_resting_order(
            order, booker, "sell", fill_amount, fill_price, booking
        )
        if fill_amount <= 0:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    "DETONATION: order placed but no filled "
                    "amount reported. Check exchange for actual "
                    "state. The bullish edge stays spent, because a sale the "
                    "venue has not reported must not be sent twice."
                ),
            )
            return True
        _asked = self._order_asked_units(self._last_settled_order or order, sell_amount)
        await self._run_booker(
            booker,
            fill_amount,
            fill_price or price,
            max(_asked, sell_amount) if _repeats else _asked,
            True,
            {**booking, **(first_piece or {})},
        )
        return True

    async def _book_detonation(
        self,
        units: float,
        fill_price: float,
        asked: float,
        _first: bool,
        *,
        excess_usd: float,
        venue_units: Optional[float] = None,
    ) -> None:
        """Book one settled piece of a detonation: send each wire its share of the
        proceeds, reset ``_target_balance`` to the anchor, clear the fold queue and
        reseed ``_main_lots``.

        ``venue_units`` is the venue reading taken before the order, None for a later
        piece, which takes ``units`` off ``_current_holdings``.
        """
        fill_amount = units
        held_before = (
            float(venue_units) if venue_units is not None else self._current_holdings
        )
        fill_usd = fill_price * fill_amount

        self._current_holdings = max(0.0, held_before - fill_amount)
        self._record_venue_units_after_fill(-fill_amount)

        _kept_usd = fill_usd - self._route_unfoldable_proceeds(
            fill_amount, fill_price, "detonation"
        )
        try:
            self._bus.emit(
                "pnl.event",
                bot_id=self.bot_id,
                data={
                    "kind": "SCRUM",
                    "asset": self.config.target_asset,
                    "symbol": self.config.symbol,
                    "units": float(fill_amount),
                    "fill_price": float(fill_price),
                    "usd_captured": float(_kept_usd) * float(self._quote_to_usd or 1.0),
                    "operator_initiated": False,
                    "manual_kind": "DETONATION",
                },
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_book_detonation",
                type(_sup).__name__,
                _sup,
            )

        prior_target = self._target_balance
        self._target_balance = self._anchor_target_balance
        _discarded = [t for t in self._fold_tranches if not is_shadow(t)]
        _detonated_tranches = len(_discarded)
        if _detonated_tranches:
            self._tranches_discarded_lifetime = (
                int(getattr(self, "_tranches_discarded_lifetime", 0) or 0)
                + _detonated_tranches
            )
        for _cleared in _discarded:
            self._return_wire_credits_to_pool(_cleared)
        self._fold_tranches[:] = [t for t in self._fold_tranches if is_shadow(t)]
        _discharged_surplus = float(getattr(self, "_surplus_past_cap_usd", 0.0) or 0.0)
        self._surplus_past_cap_usd = 0.0
        try:
            self.stats.surplus_past_cap_usd = 0.0
        except Exception as _sp_exc:  # noqa: BLE001
            logger.debug("detonation surplus mirror failed: %s", _sp_exc)

        self._main_lots.clear()
        if self._current_holdings > 0:
            self._main_lots.append(
                {
                    "units": self._current_holdings,
                    "initial_buy_price": fill_price,
                    "auto_detonated_reset": True,
                }
            )

        self._count_trade_volume(fill_amount, fill_price)
        self._last_trade_price = fill_price

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"DETONATION COMPLETE: filled {fill_amount:.6f} @ "
                f"${fill_price:.8f} = ${fill_usd:.2f}. "
                f"target_balance reset ${prior_target:.2f} → "
                f"${self._anchor_target_balance:.2f} (anchor). "
                f"Fold queue cleared. Surplus past the Cap Room "
                f"${_discharged_surplus:.4f} cleared. "
                f"{self._current_holdings:.8f} units remain of the "
                f"{held_before:.8f} the exchange held for this bot. "
                f"Bot will re-accumulate from scratch on next dip."
            ),
        )

        self._emit_voting_panel_snapshot_at_fire(
            side="SELL", trade_action="AUTO_DETONATION"
        )
        self._emit_gate_decision_at_fire(side="SELL", trade_action="AUTO_DETONATION")
        from .sizing import record_event_ids

        self._announce_fill(
            kind="AUTO_DETONATION",
            side=FILL_SELL,
            units=fill_amount,
            price=fill_price,
            usd=_kept_usd,
            profit=excess_usd,
            operator_initiated=False,
            fee=self._fill_fee_fields(fill_price),
            spent_event_ids=record_event_ids(_discarded),
            opened_event_ids=(),
        )

    @order_turn
    async def _execute_sell(
        self,
        amount: float,
        price: float,
        summary: VotingSummary,
        label: str = "SCRUM",
        booker: str = "",
        booking: Optional[dict] = None,
        decision: str = "",
        watch: Optional[OrderWatch] = None,
    ) -> Optional[float]:
        """Place a market sell and return the fill price, or None when refused.

        ``_settled_fill`` supplies the units the venue reported sold, under
        ``label``, and those units are what leaves ``_current_holdings``;
        ``amount`` is only what was asked for, so a partial fill no longer
        takes units off the ledger the venue never sold. A venue reporting no
        filled amount leaves ``_current_holdings`` and ``_main_lots`` untouched
        and answers None, which every caller already reads as no sale. The
        figure is left on ``_last_sell_filled_units`` for the callers that take
        the same units off ``_main_lots``. Both venue-fee records are cleared on
        entry and written by ``_settled_fill`` off whichever order object
        settled. ``decision`` names the order, so a retry keeps its id at any
        size or price. ``watch`` names the prices it stands on, the bot's own last
        price where it is None, and one past the age limit ends it after any wait.
        """
        self._last_sell_venue_fee = None
        self._last_fill_venue_fee = None
        self._last_sell_filled_units = 0.0
        _watch = watch or self.order_watch()

        if self.held_by_age(_watch, "SELL"):
            return None

        if self._hyst_armed_scrum_side and self._hyst_ref_scrum_side > 0:
            try:
                _px_check = float(price)
            except (TypeError, ValueError):
                _px_check = 0.0
            try:
                _held = self.opposing_distance_settings()
            except DistanceSettingUnreadable as _unread:
                _watch.refusal = f"{_unread.setting} {_unread.reason}"
                self._refuse_unreadable_distance(_unread, "SCRUM", _px_check)
                return None
            _eff_pct = _held.rezero_pct()
            _interval_frac = _eff_pct / 100.0
            _required_min = self._hyst_ref_scrum_side * (1.0 + _interval_frac)
            if _px_check > 0 and _px_check < _required_min:
                _watch.refusal = (
                    f"the opposing distance needs a {_eff_pct:.2f}% rise from "
                    f"${self._hyst_ref_scrum_side:.8f}"
                )
                _rise_pct = (
                    (_px_check - self._hyst_ref_scrum_side)
                    / self._hyst_ref_scrum_side
                    * 100.0
                )
                if self._refusal_is_new("scrum_hysteresis", _px_check):
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"SCRUM REFUSED (opposing hysteresis): "
                            f"pivot ref ${self._hyst_ref_scrum_side:.8f} "
                            f"(captured when Δ crossed positive after recent "
                            f"FOLD), current ${_px_check:.8f} "
                            f"(only {_rise_pct:+.2f}% from pivot). "
                            f"Need ≥ {_eff_pct:.2f}% rise "
                            f"(interval {_held.interval_pct:.2f}% + fee "
                            f"{_held.fee_pct:.2f}%, at least {ROUND_TRIP_FEES} "
                            f"fees; price ≥ ${_required_min:.8f}) before "
                            f"SCRUM can fire."
                        ),
                    )
                    self._emit_trade_notification(
                        "SCRUM",
                        "REFUSED",
                        f"hysteresis (need ≥ {_eff_pct:.2f}% rise)",
                    )
                return None

        try:
            _crr_reg = self._crr()
            if _crr_reg is None:
                raise RuntimeError("no capital registry")
            _crr_effective = _crr_reg.effective_available(
                asset=self.config.target_asset,
                bot_id=self.bot_id,
                total_holdings=float(self._current_holdings or 0),
            )
            if amount > _crr_effective + 1e-12:
                try:
                    _crr_holders = ", ".join(
                        f"{r.bot_id} holds {r.qty:.6f}"
                        for r in _crr_reg.reservations_for(
                            asset=self.config.target_asset,
                            excluding_bot_id=self.bot_id,
                        )
                    )
                except Exception as _crr_who:  # noqa: BLE001
                    # Must not raise: the outer except turns a refusal into a sell.
                    # The outer except refuses the sell, so a raise here costs
                    # only _crr_holders.
                    _crr_holders = ""
                    logger.debug(
                        "Bot %s could not list claim holders on %s: %s",
                        self.bot_id,
                        self.config.target_asset,
                        _crr_who,
                    )
                _watch.refusal = (
                    f"other bots claim the units: {_crr_effective:.6f} of "
                    f"{amount:.6f} are free to this bot"
                )
                _crr_msg = (
                    f"SELL REFUSED (capital reservation): "
                    f"requested {amount:.6f} {self.config.target_asset} but "
                    f"only {_crr_effective:.6f} available to this bot — "
                    f"_current_holdings={float(self._current_holdings or 0):.6f}; "
                    f"claimed by "
                    f"{_crr_holders or 'a bot the registry cannot name'}. "
                    f"Stopping a named bot releases its claim."
                )
                if self._refusal_is_new("sell_reservation", price):
                    self._bus.emit("bot.log", bot_id=self.bot_id, message=_crr_msg)
                    self._emit_trade_notification(
                        "SCRUM",
                        "REFUSED",
                        f"capital reservation (avail {_crr_effective:.6f})",
                    )
                    logger.info(
                        "Bot %s sell refused by capital reservation: "
                        "amount=%.6f effective=%.6f asset=%s",
                        self.bot_id,
                        amount,
                        _crr_effective,
                        self.config.target_asset,
                    )
                return None
        except Exception as _crr_exc:
            # The only reader of another bot's claim; without it this sell is
            # bounded by _current_holdings alone.
            # A raised pre-check has not answered, so this sell stops instead
            # of running on _current_holdings alone.
            _watch.refusal = "no other bot's claim on these units could be read"
            if self._refusal_is_new("sell_reservation_unreadable", price):
                logger.warning(
                    "Bot %s sell of %.6f %s is NOT bounded by any other bot's "
                    "capital reservation: the pre-check raised %s: %s. A sibling "
                    "bot's claim on this asset is invisible to this sell.",
                    self.bot_id,
                    amount,
                    self.config.target_asset,
                    type(_crr_exc).__name__,
                    _crr_exc,
                )
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SELL REFUSED (capital reservation unreadable): the "
                        f"pre-check raised {type(_crr_exc).__name__}: "
                        f"{_crr_exc}. No sibling bot's claim on "
                        f"{self.config.target_asset} could be read, so this sell "
                        f"of {amount:.6f} is refused instead of placed unbounded. "
                        f"The next tick asks the claim table again."
                    ),
                )
                self._emit_trade_notification(
                    "SCRUM", "REFUSED", "capital reservation unreadable"
                )
            return None

        if await self._open_order_refusal(SIDE_SELL, price, _watch):
            return None
        if self.held_by_age(_watch, "SELL"):
            return None

        try:
            check = await self._checked_sale(price)
            if check.refusal:
                _watch.refusal = check.refusal
                self._refuse_checked_sale(check, price, amount)
                return None
            if self.held_by_age(_watch, "SELL"):
                return None

            if self._invisible:
                ot = OrderType.MARKET
                exec_price = None
            else:
                ot = OrderType.LIMIT
                # The limit price is the figure this bot decided.
                exec_price = float(price)

            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"SELL signal: {amount:.6f} @ ${price:.8f} "
                f"(VH:{check.status}, confidence="
                f"{summary.consensus_confidence:.2f}, "
                f"{'MARKET' if self._invisible else 'LIMIT'})",
            )
            self._emit_trade_notification(
                "SCRUM", "SENT", f"{amount:.6f} @ ${price:.8f}"
            )

            order = await self.guarded_place_order(
                symbol=self.config.symbol,
                side=OrderSide.SELL,
                order_type=ot,
                amount=amount,
                price=exec_price,
                purpose=decision_purpose(decision),
                watch=_watch,
            )

            if order is None:
                self._emit_trade_notification(
                    "SCRUM", "REFUSED", _watch.refusal or NO_ORDER_BACK
                )
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SELL ABORTED: exchange/guard returned no order for "
                        f"{amount:.6f} {self.config.target_asset} @ "
                        f"${price:.8f}. No state update. Caller must not "
                        f"treat this as success."
                    ),
                )
                logger.warning(
                    "Bot %s sell aborted (order None) for %.6f at %.4f",
                    self.bot_id,
                    amount,
                    price,
                )
                try:
                    await self._reconcile_holdings(reason="post_failure")
                except Exception as _sup:
                    logger.debug(
                        "suppressed in %s: %s: %s",
                        "_execute_sell",
                        type(_sup).__name__,
                        _sup,
                    )
                return None

            # The only point on the SCRUM, DIST and STACK paths holding the
            # settled order; _settled_fill records the venue fee off it.
            filled_units, actual_fill, _ = await self._settled_fill(
                order, self.config.symbol, amount, price, label=label
            )
            asked = self._order_asked_units(self._last_settled_order or order, amount)
            held = self._hold_resting_order(
                order,
                "_book_sale_fill",
                "sell",
                filled_units,
                actual_fill,
                {
                    "label": label,
                    "intended": float(price),
                    "asked_units": float(amount),
                    "confidence": float(summary.consensus_confidence),
                    "path_booker": booker,
                    "path_context": dict(booking or {}),
                },
            )
            if filled_units <= 0:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SELL SENT, NO FILL REPORTED: {amount:.6f} "
                        f"{self.config.target_asset} @ ${price:.8f} was "
                        f"accepted and the exchange reported no filled "
                        f"amount. Holdings and the lot book are unchanged and "
                        f"no fold tranche is queued. A LIMIT order open on "
                        f"the book reports this until it trades, and the next "
                        f"sale counts its units meanwhile."
                    ),
                )
                self._note_unfilled_send(_watch, held, order, "SCRUM")
                try:
                    await self._reconcile_holdings(reason="post_failure")
                except Exception as _sup:
                    logger.debug(
                        "suppressed in %s: %s: %s",
                        "_execute_sell",
                        type(_sup).__name__,
                        _sup,
                    )
                return None
            actual_fill = self._book_sale(
                filled_units,
                actual_fill,
                amount,
                price,
                summary.consensus_confidence,
            )
        except Exception as exc:
            _watch.refusal = _watch.refusal or (
                f"the sale raised {type(exc).__name__}: {exc}"
            )
            self._bus.emit("bot.log", bot_id=self.bot_id, message=f"SELL FAILED: {exc}")
            logger.error("Bot %s sell failed: %s", self.bot_id, exc)
            try:
                await self._reconcile_holdings(reason="post_failure")
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "_execute_sell",
                    type(_sup).__name__,
                    _sup,
                )
            return None
        await self._run_booker(booker, filled_units, actual_fill, asked, True, booking)
        await self._read_venue_after_sale(label)
        return actual_fill

    async def _open_order_refusal(
        self,
        side: str,
        price: Any,
        watch: Optional[OrderWatch] = None,
        announce_every: bool = False,
        own_orders_hold: bool = False,
    ) -> str:
        """Why no order on ``side`` goes out: ``get_open_orders`` raised, or it lists one
        ``_open_orders_of`` does not count, or any one where ``own_orders_hold``.

        The farthest such order's ``open_order_hold`` is the answer and lands on
        ``watch``, an unread list's words on ``watch.refusal``; the list or its error
        reaches ``_note_listing`` or ``_note_unread_listing``. ``_refusal_is_new``
        admits each P0b line, every one with ``announce_every``."""
        from ...exchange.api_logger import asked_because
        from ..container.config import as_finite_float
        from ..gate_vocabulary import open_order_hold

        symbol = self.config.symbol
        noun = "sale" if side == SIDE_SELL else "buy"
        loud = side.upper()
        reader = f"the open-order check of a {noun}"
        counted = (
            set()
            if own_orders_hold
            else {str(one.get("order_id")) for one in self._open_orders_of(side)}
        )
        try:
            with asked_because(
                f"the open-order check of a {noun} on {symbol}",
                f"the {noun} passed every check on the figures in hand",
            ):
                listed = await self.exchange.get_open_orders(symbol)
            self._note_listing(symbol, listed, reader)
            holders = [
                {
                    "order_id": str(getattr(o, "id", "?")),
                    "side": side,
                    "asked": getattr(o, "amount", 0.0),
                    "booked": getattr(o, "filled", 0.0),
                    "price": getattr(o, "price", None),
                }
                for o in (listed or [])
                if getattr(o, "side", None) == OrderSide(side)
                and getattr(o, "symbol", None) == symbol
                and str(getattr(o, "id", "")) not in counted
            ]
        except Exception as exc:
            if announce_every or self._refusal_is_new(
                f"{side}_open_orders_unreadable", price
            ):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"P0b {loud} REFUSED (fail-closed): "
                        f"get_open_orders raised {type(exc).__name__}: "
                        f"{exc}. Cannot verify absence of stacked "
                        f"orders. Refusing."
                    ),
                )
            self._note_unread_listing(symbol, reader, exc)
            unread = (
                f"the venue's open orders on {symbol} could not be read "
                f"({type(exc).__name__}: {exc}), so no {noun} goes out"
            )
            if watch is not None:
                watch.refusal = unread
            return unread
        if not holders:
            return ""

        def priced(one: dict) -> float:
            return as_finite_float(one.get("price")) or 0.0

        named = (
            max(holders, key=priced) if side == SIDE_SELL else min(holders, key=priced)
        )
        hold = open_order_hold(named)
        if watch is not None:
            watch.open_order_hold = hold
        if announce_every or self._refusal_is_new(f"{side}_stacked", price):
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"P0b STACKED {loud} REFUSED: {len(holders)} open {loud} "
                    f"order(s) on {symbol} hold this {noun}; the farthest is {hold}. "
                    f"No second {loud} goes on top until a fill or a cancel at the "
                    f"venue clears it."
                ),
            )
        return hold

    def _unbooked_coin_refusal(
        self, held: float, booked: float, *, path: str, price: float
    ) -> str:
        """The refusal for ``path`` while ``held`` units beyond siblings top ``booked`` by more
        than ``manual_fire_dust_band``, or an empty string.

        An unreadable sibling total counts as none, and a refusal leaves the
        ``_reconcile_holdings`` count alone. ``_refusal_is_new`` writes each answer
        once a stretch, the refusal under ``buy_unbooked`` and a clear under
        ``buy_unbooked_clear``.
        """
        claimable, siblings = self._claimable_exchange_units(held)
        if not math.isfinite(siblings):
            claimable = held
        booked = max(booked, self._current_holdings)
        unbooked_usd = priced_usd(
            claimable - booked, price, float(self._quote_to_usd or 1.0)
        )
        band_usd = manual_fire_dust_band(self._target_balance)
        counts = (
            f"Path={path}. The exchange holds {claimable:.8f} "
            f"{self.config.target_asset} past other bots and this bot's book shows "
            f"{booked:.8f}, unbooked=${unbooked_usd:+.2f} band=${band_usd:.2f}."
        )
        if unbooked_usd <= band_usd:
            if self._refusal_is_new("buy_unbooked_clear", price):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"VENUE COMPARE CLEAR: {counts}",
                )
            return ""
        refusal = (
            f"FAIL-CLOSED — buy REFUSED. {counts} No buy goes on top of coins the book "
            f"does not show; the next holdings audit reads them first."
        )
        if self._refusal_is_new("buy_unbooked", price):
            self._bus.emit("bot.log", bot_id=self.bot_id, message=refusal)
            logger.warning("Bot %s %s", self.bot_id, refusal)
        return refusal

    async def _verify_buy_safe_or_refuse(
        self,
        *,
        path: str,
        price: float,
    ) -> tuple[Optional[float], str]:
        """Check the position through ``verify_buy_safe_or_refuse``.

        Returns ``(verified_units, refuse_reason)`` for ``path``, the verified units
        as ``_held_units`` reads them and the expected units summed from
        ``_main_lots``, and a non-empty ``refuse_reason`` obliges the caller to refuse
        the buy. A path in
        ``BOOK_COMPARED_PATHS`` also answers ``_unbooked_coin_refusal`` at ``price``.
        An unverified position writes its refusal once a stretch under ``buy_safety``.
        """
        from ..buy_safety import verify_buy_safe_or_refuse

        expected_units = sum(
            float(lot.get("units", 0.0)) for lot in getattr(self, "_main_lots", [])
        )
        verified, refusal = await verify_buy_safe_or_refuse(
            self.exchange,
            self.config.target_asset,
            expected_units,
            path=path,
            refuse_absent=path in BOOK_COMPARED_PATHS,
        )
        if verified is None:
            if self._refusal_is_new("buy_safety", price):
                self._bus.emit("bot.log", bot_id=self.bot_id, message=refusal)
                logger.warning("Bot %s %s", self.bot_id, refusal)
            return verified, refusal
        held = self._held_units(verified)
        if path in BOOK_COMPARED_PATHS:
            refusal = self._unbooked_coin_refusal(
                held, expected_units, path=path, price=price
            )
        return held, refusal

    def _buy_amount(
        self, cost: float, price: float, own_tranche: bool = False
    ) -> float:
        """The units ``_execute_buy`` asks for ``cost`` at ``price``: ``fold_units``, then dollars through ``_quote_to_usd`` unless ``own_tranche``."""
        amount = fold_units(cost, price, FRACTIONAL_UNITS)
        rate = float(self._quote_to_usd or 1.0)
        if not own_tranche and rate > 0 and abs(rate - 1.0) > 1e-9:
            amount = amount / rate
        return amount

    @order_turn
    async def _execute_buy(
        self,
        cost: float,
        price: float,
        summary: VotingSummary,
        trace_context: Optional[dict] = None,
        booker: str = "",
        booking: Optional[dict] = None,
        sources: Optional[list] = None,
        decision: str = "",
        watch: Optional[OrderWatch] = None,
    ) -> Optional[float]:
        """Place a market buy and return the fill price, or None when refused.

        ``trace_context`` supplies the ``path`` named in the buy trace this
        emits to ``bot.log``. ``_settled_fill`` supplies the units the venue
        reported bought, and those units are what reaches
        ``_current_holdings`` and ``_audited_venue_units``; ``cost`` is only
        what was asked for, so a resting or partly filled order adds no units
        the venue never bought. A venue reporting no filled amount leaves both
        figures untouched and answers None, which every caller already reads as
        no buy. The figure is left on ``_last_buy_filled_units`` for the
        callers that add the same units to ``_main_lots``. ``decision`` names the
        order, so a retry keeps its id at any size or price, and an answer to it that
        ``_answers_this_send`` refuses books through ``_book_earlier_order``. A path
        outside ``OWN_TRANCHE_PATHS`` reads ``cost`` in USD and one inside reads it in
        the quote currency, and every path refuses through ``_buy_exceeds_free_cash``.
        """
        self._last_fill_venue_fee = None
        self._last_buy_filled_units = 0.0
        _watch = watch or self.order_watch()

        try:
            _ctx = dict(trace_context or {})
            _path = _ctx.get("path", "unspecified")
            _holdings = self._current_holdings
            _value = priced_usd(_holdings, price, float(self._quote_to_usd or 1.0))
            _delta = target_delta_usd(_value, self._target_balance)
            _tranches_n = len(self._fold_tranches)
            _main_lots_n = len(self._main_lots)
            _ctx_extras = ", ".join(f"{k}={v}" for k, v in _ctx.items() if k != "path")
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"BUY TRACE: path={_path} "
                    f"value=${_value:.4f} target=${self._target_balance:.2f} "
                    f"delta=${_delta:+.4f} cost=${cost:.4f} price=${price:.8f} "
                    f"holdings={_holdings:.6f} "
                    f"main_lots={_main_lots_n} fold_tranches={_tranches_n} "
                    f"initialised={self._initialised} "
                    f"conf={summary.consensus_confidence:.2f}"
                    + (f" | {_ctx_extras}" if _ctx_extras else "")
                ),
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "_execute_buy", type(_sup).__name__, _sup
            )

        if self._hyst_armed_fold_side and self._hyst_ref_fold_side > 0:
            try:
                _px_check = float(price)
            except (TypeError, ValueError):
                _px_check = 0.0
            try:
                _held = self.opposing_distance_settings()
            except DistanceSettingUnreadable as _unread:
                _watch.refusal = f"{_unread.setting} {_unread.reason}"
                self._refuse_unreadable_distance(_unread, "FOLD", _px_check)
                return None
            _eff_pct = _held.rezero_pct()
            _interval_frac = _eff_pct / 100.0
            _required_max = self._hyst_ref_fold_side * (1.0 - _interval_frac)
            if _px_check > 0 and _px_check > _required_max:
                _watch.refusal = (
                    f"the opposing distance needs a {_eff_pct:.2f}% drop from "
                    f"${self._hyst_ref_fold_side:.8f}"
                )
                _drop_pct = (
                    (self._hyst_ref_fold_side - _px_check)
                    / self._hyst_ref_fold_side
                    * 100.0
                )
                if self._refusal_is_new("fold_hysteresis", _px_check):
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"FOLD REFUSED (opposing hysteresis): "
                            f"pivot ref ${self._hyst_ref_fold_side:.8f} "
                            f"(captured when Δ crossed negative after recent "
                            f"SCRUM), current ${_px_check:.8f} "
                            f"(only {_drop_pct:+.2f}% from pivot). "
                            f"Need ≥ {_eff_pct:.2f}% drop "
                            f"(interval {_held.interval_pct:.2f}% + fee "
                            f"{_held.fee_pct:.2f}%, at least {ROUND_TRIP_FEES} "
                            f"fees; price ≤ ${_required_max:.8f}) before "
                            f"FOLD can fire."
                        ),
                    )
                    self._emit_trade_notification(
                        "FOLD",
                        "REFUSED",
                        f"hysteresis (need ≥ {_eff_pct:.2f}% drop)",
                    )
                return None

        _max_ep = getattr(self.config, "max_entry_price", None)
        _min_ep = getattr(self.config, "min_entry_price", None)
        try:
            _px = float(price) if price is not None else 0.0
        except (TypeError, ValueError):
            _px = 0.0
        if _max_ep is not None and _px > 0 and _px > float(_max_ep):
            _watch.refusal = (
                f"the price ${_px:.8f} is above the max entry price "
                f"${float(_max_ep):.8f}"
            )
            if self._refusal_is_new("buy_above_max_entry", _px):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"BUY REFUSED (max_entry_price gate): current "
                        f"price ${_px:.8f} > max_entry_price "
                        f"${float(_max_ep):.8f}. Operator-set ceiling. "
                        f"Bot stands down until price drops below."
                    ),
                )
            return None
        if _min_ep is not None and _px > 0 and _px < float(_min_ep):
            _watch.refusal = (
                f"the price ${_px:.8f} is below the min entry price "
                f"${float(_min_ep):.8f}"
            )
            if self._refusal_is_new("buy_below_min_entry", _px):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"BUY REFUSED (min_entry_price gate): current "
                        f"price ${_px:.8f} < min_entry_price "
                        f"${float(_min_ep):.8f}. Operator-set floor. "
                        f"Bot stands down until price rises above."
                    ),
                )
            return None

        if self.held_by_age(_watch, "BUY"):
            return None

        _ctx = trace_context or {}
        _path = _ctx.get("path", "unspecified")
        _cap_pct = float(target_growth_pct(self.config))
        _anchor = float(getattr(self, "_anchor_target_balance", self._target_balance))
        _per_cycle_growth_budget = _anchor * (_cap_pct / 100.0)

        _qrate_buy = float(self._quote_to_usd or 1.0)
        _ceiling_units = sum(float(lot.get("units", 0) or 0) for lot in self._main_lots)
        _current_position_usd = _ceiling_units * price * _qrate_buy
        _own_tranche = _path in OWN_TRANCHE_PATHS
        _cost_usd = cost * _qrate_buy if _own_tranche else cost
        _projected_position_usd = _current_position_usd + _cost_usd
        _in_flight_usd = _cost_usd * (1.0 + (self._fee_pct_read() or 0.0) / 100.0)

        _target_delta_usd = float(self._target_balance) - _current_position_usd
        _slippage_tol_pct = SLIPPAGE_TOLERANCE_PCT
        if _path == "zero_balance_initial_entry":
            _path_budget = float(self._target_balance)
        elif _path == "calibrating_fold":
            _path_budget = max(0.0, _target_delta_usd)
        elif _path in ("fold_rebuy", "manual_tranche_fire"):
            _path_budget = float(cost)
        elif _path == "hedge_replenish":
            try:
                _hedge_limit = float(getattr(self, "_hedge_bal", 0.0) or 0.0)
            except (TypeError, ValueError):
                _hedge_limit = 0.0
            _path_budget = _hedge_limit
        else:
            _path_budget = max(0.0, _target_delta_usd) + _per_cycle_growth_budget
            logger.warning(
                "Bot %s _execute_buy: unspecified path used the conservative "
                "fold_rebuy-equivalent budget (cost=$%.2f, budget=$%.2f). "
                "If this is a new legitimate path, enumerate it in the "
                "Layer 1 dispatch.",
                self.bot_id,
                cost,
                _path_budget,
            )

        _budget_with_tol = _path_budget * (1.0 + _slippage_tol_pct / 100.0)
        if cost > _budget_with_tol:
            _watch.refusal = (
                f"the ${cost:.2f} buy is past its path budget of "
                f"${_budget_with_tol:.2f}"
            )
            _reason = (
                f"LAYER 1 BREACH — buy REFUSED. "
                f"Path={_path}. Current position=${_current_position_usd:.2f} "
                f"({_ceiling_units:.8f} {self.config.target_asset} @ "
                f"${price:.8f}). Target=${self._target_balance:.2f}, "
                f"Target Delta=${_target_delta_usd:+.2f}. "
                f"Path budget=${_path_budget:.2f} (+{_slippage_tol_pct:.2f}% "
                f"tol → ${_budget_with_tol:.2f}). Proposed cost ${cost:.2f} "
                f"exceeds budget. No buy may exceed its path's Target-Delta "
                f"+ per-cycle-growth allowance."
            )
            if self._refusal_is_new("buy_layer1_budget", price):
                self._bus.emit("bot.log", bot_id=self.bot_id, message=_reason)
                logger.warning("Bot %s %s", self.bot_id, _reason)
            return None

        if getattr(self.config, "position_ceiling_enabled", False):
            try:
                _smart_ceiling_usd = self.position_ceiling_usd
            except Exception:
                _smart_ceiling_usd = None
            if _smart_ceiling_usd is not None and _smart_ceiling_usd > 0:
                if _projected_position_usd > _smart_ceiling_usd:
                    _watch.refusal = (
                        f"the buy takes the position to ${_projected_position_usd:.2f}, "
                        f"past the ${_smart_ceiling_usd:.2f} Position Ceiling"
                    )
                    _reason = (
                        f"LAYER 2 (POSITION CEILING) BREACH — "
                        f"buy REFUSED. Path={_path}. Projected position "
                        f"${_projected_position_usd:.2f} > Position Ceiling "
                        f"${_smart_ceiling_usd:.2f} (anchor "
                        f"${_anchor:.2f} × Ceiling Multiple "
                        f"{self.config.position_ceiling_multiple}). "
                        f"Bot has reached configured maturity — no further "
                        f"acquisition until detonation harvests grown "
                        f"position on next bullish higher-TF vote."
                    )
                    if self._refusal_is_new("buy_layer2_ceiling", price):
                        self._bus.emit("bot.log", bot_id=self.bot_id, message=_reason)
                        logger.warning("Bot %s %s", self.bot_id, _reason)
                    return None

        try:
            amount = self._buy_amount(cost, price, _own_tranche)

            if await self._buy_exceeds_free_cash(_cost_usd, price, _watch):
                return None
            if self.held_by_age(_watch, "BUY") or await self._open_order_refusal(
                SIDE_BUY, price, _watch, own_orders_hold=_own_tranche
            ):
                return None
            _fresh_units, _refuse_reason_msg = await self._verify_buy_safe_or_refuse(
                path=_path, price=price
            )
            if _refuse_reason_msg:
                _watch.refusal = (
                    "the venue's holding of this coin could not be verified"
                    if _fresh_units is None
                    else "the venue holds coins this bot's book does not show"
                )
                return None
            if self.held_by_age(_watch, "BUY"):
                return None

            judged = await self._counted_book_spread(price)
            if judged.price is None:
                _watch.refusal = spread_refusal(judged)
                if self._refusal_is_new("buy_slippage", price):
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=f"BUY CANCELED (VH): {spread_refusal(judged)} "
                        f"@ ${price:.8f}",
                    )
                    logger.info(
                        "Bot %s VH-canceled buy of %.6f at %.4f",
                        self.bot_id,
                        amount,
                        price,
                    )
                return

            if self.held_by_age(_watch, "BUY"):
                return None
            _wallet = wallet_key(self.config.exchange_id, self._wallet_currency())
            _reservations = get_wallet_reservations()
            _reservations.reserve(_wallet, _in_flight_usd)
            try:
                if self._invisible:
                    ot = OrderType.MARKET
                    exec_price = None
                else:
                    ot = OrderType.LIMIT
                    # The limit price is the figure this bot decided.
                    exec_price = float(price)

                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"BUY signal: {amount:.6f} @ ${price:.8f} "
                    f"(VH:{judged.status}, confidence="
                    f"{summary.consensus_confidence:.2f}, "
                    f"{'MARKET' if self._invisible else 'LIMIT'})",
                )
                self._emit_trade_notification(
                    "FOLD", "SENT", f"{amount:.6f} @ ${price:.8f}"
                )

                _lost = self._lost_buy(decision)
                order = await self.guarded_place_order(
                    symbol=self.config.symbol,
                    side=OrderSide.BUY,
                    order_type=ot,
                    amount=amount,
                    price=exec_price,
                    purpose=decision_purpose(decision),
                    watch=_watch,
                )
            finally:
                _reservations.release(_wallet, _in_flight_usd)

            if order is None:
                self._emit_trade_notification(
                    "FOLD", "REFUSED", _watch.refusal or NO_ORDER_BACK
                )
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"BUY ABORTED: exchange/guard returned no order for "
                        f"{amount:.6f} {self.config.target_asset} @ "
                        f"${price:.8f}. No state update. Caller must not "
                        f"treat this as success."
                    ),
                )
                logger.warning(
                    "Bot %s buy aborted (order None) for %.6f at %.4f",
                    self.bot_id,
                    amount,
                    price,
                )
                try:
                    await self._reconcile_holdings(reason="post_failure")
                except Exception as _sup:
                    logger.debug(
                        "suppressed in %s: %s: %s",
                        "_execute_buy",
                        type(_sup).__name__,
                        _sup,
                    )
                return None

            # The only point on the FOLD and ENTRY paths holding the settled
            # order; _settled_fill records the venue fee off it.
            filled_units, actual_fill, _ = await self._settled_fill(
                order, self.config.symbol, amount, price, label="FOLD"
            )
            asked = self._order_asked_units(self._last_settled_order or order, amount)
            if (
                _lost is not None
                and _path in EARLIER_ORDER_PATHS
                and not self._answers_this_send(
                    order,
                    decision,
                    (asked, _lost.intent.amount, filled_units, actual_fill or price),
                    cost if _own_tranche else cost / _qrate_buy,
                    sources,
                    booking,
                )
            ):
                booker = EARLIER_ORDER_BOOKER
                booking = self._earlier_order_booking(_lost, price)
                sources = None
            held = self._hold_resting_order(
                order,
                "_book_purchase_fill",
                "buy",
                filled_units,
                actual_fill,
                {
                    "path": _path,
                    "intended": float(price),
                    "asked_units": float(amount),
                    "confidence": float(summary.consensus_confidence),
                    "net_score": float(getattr(summary, "net_score", 0.0) or 0.0),
                    "path_booker": booker,
                    "path_context": dict(booking or {}),
                },
                sources,
            )
            if filled_units <= 0:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"BUY SENT, NO FILL REPORTED: {amount:.6f} "
                        f"{self.config.target_asset} @ ${price:.8f} was "
                        f"accepted and the exchange reported no filled "
                        f"amount. Holdings and the lot book are unchanged. An "
                        f"open LIMIT order on the book reports this until it "
                        f"trades."
                    ),
                )
                self._note_unfilled_send(_watch, held, order, "FOLD")
                try:
                    await self._reconcile_holdings(reason="post_failure")
                except Exception as _sup:
                    logger.debug(
                        "suppressed in %s: %s: %s",
                        "_execute_buy",
                        type(_sup).__name__,
                        _sup,
                    )
                return None
            actual_fill = self._book_purchase_units(
                filled_units, actual_fill, amount, price, _fresh_units
            )
            _ladder = {
                "fold_price": actual_fill,
                "fold_size": filled_units,
                "summary": summary,
                "path": _path,
            }
        except Exception as exc:
            _watch.refusal = _watch.refusal or (
                f"the buy raised {type(exc).__name__}: {exc}"
            )
            self._bus.emit("bot.log", bot_id=self.bot_id, message=f"BUY FAILED: {exc}")
            logger.error("Bot %s buy failed: %s", self.bot_id, exc)
            try:
                await self._reconcile_holdings(reason="post_failure")
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "_execute_buy",
                    type(_sup).__name__,
                    _sup,
                )
            return None
        await self._book_then_ladder(
            lambda: self._run_booker(
                booker, filled_units, actual_fill, asked, True, booking, sources
            ),
            _ladder,
        )
        return actual_fill
