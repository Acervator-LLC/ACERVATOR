"""Phase methods behind ScrummingBot.tick: one concern per pass."""

from __future__ import annotations

import asyncio
import logging
import math
import time
from dataclasses import dataclass
from typing import Any, Callable, Optional

from ...core.emit_contracts import FILL_BUY, FILL_SELL
from ...exchange.base import OrderSide, OrderType, order_turn
from ..container.config import (
    CEILING_MULTIPLE_MAX,
    CEILING_MULTIPLE_MIN,
    EXPIRY_CLOSE_SELL_ALL,
    NO_ORDER_BACK,
    SMART_CARTRIDGE_CEILING_OFF,
    SMART_CARTRIDGE_CEILING_OFF_TEXT,
    as_finite_float,
    ceiling_multiple,
    expiry_close_decision,
    smart_cartridge_ceiling_pct,
    target_growth_pct,
)
from ..container.order_watch import PRESS_AGAIN_FRESH
from ..otd_math import (
    DistanceSettings,
    DistanceSettingUnreadable,
    fold_rebuy_factor_from_pct,
)
from ..stack_math import LADDER_STOPPED, rung_is_pending
from ..target_bands import at_target_dust_band
from ..ta_engine import (
    MIN_CANDLES_FOR_TA,
    VotingEngine,
    candles_from_raw,
)
from ..vote_boost import ZoneRead, boost_figures, cartridge_scale, read_zone
from .distribution import (
    DIST_FOLD_PRICE_KEY,
    DIST_LADDER_TRIED_KEY,
    DIST_UNITS_KEY,
    dist_floor_price,
    dist_set,
    dist_sets_clearing,
    dist_units,
    take_off_dist_sets,
)
from .sizing import (
    DIST_SALE,
    ENTRY_BUY,
    EVENT_ID_KEY,
    EXCESS_SALE,
    SIDE_BUY,
    WHOLE_UNITS,
    cartridge_reached,
    cartridge_threshold_usd,
    fold_cap_remaining_usd,
    fold_decision,
    fold_spend_usd,
    fold_tranche_records,
    market_unit_rule,
    opposing_event_id,
    priced_usd,
    repeated_fold_decision,
    tranche_short_at_fill,
    routed_share_pct,
    spend_leaving_held_usd,
    target_delta_usd,
    tranche_rebuy_price,
    units_at_scrum,
    units_for_contracts,
)
from .snapshots import yes_no as _yes_no
from .target_ramp import (
    RAMP_FIRE,
    RAMP_SEARCH,
    RAMP_TRACK,
)

logger = logging.getLogger("acervator.scrumming")

#: The blocker and the tick exit of a tick that waits for a fresh price.
PRICE_BLOCKER = "price-too-old"

#: The blocker the Fire button's mouse-over names, with why the tick waits.
PRICE_BLOCKER_FORMAT = PRICE_BLOCKER + "({wait})"

#: The line of a Manual Fire the tick drops over an old price.
AGED_FIRE_FORMAT = "MANUAL FIRE REFUSED: {wait}. " + PRESS_AGAIN_FRESH + "."

#: The line a run of waiting ticks writes once.
PRICE_WAIT_FORMAT = (
    "PRICE WAIT: {wait}. Nothing is sent and nothing is booked on it. The next tick "
    "reads the price again."
)

#: The line of a boot handshake that adopts nothing over an old price.
INIT_WAIT_FORMAT = (
    "INIT HANDSHAKE WAITS: {wait}. No unit is adopted and none is claimed at it. "
    "Retrying next tick."
)

#: The ``_tick_initial_entry`` exit of a tick whose order may have reached the venue.
ENTRY_NO_FILL_EXIT = "initial-entry(no-fill)"

#: The ``_first_buy_line_is_new`` key of a ``_first_buy_read`` that cleared.
FIRST_BUY_CLEARED = "first-buy(cleared)"


@dataclass(frozen=True)
class FirstBuyRead:
    """What ``TickPhaseMixin._first_buy_read`` found; an empty ``refusal`` clears."""

    refusal: str = ""
    tick_exit: str = ""
    standing: bool = False
    summary: Any = None
    bb_pos: float = 0.0
    dist_down: float = 0.0
    timing: Any = None


class TickPhaseMixin:
    """One method per phase of the trade loop, called in order by tick."""

    # Bare annotations: ScrummingBot supplies these at runtime, and
    # no attribute is created here.
    _absorb_pending_wire_credits_into: Callable[..., None]
    _aggressive: bool
    _anchor_target_balance: float
    _announce_fill: Callable[..., None]
    _apply_fold_target_growth: Callable[..., Any]
    _below_min_fold_log_ts: float
    _below_min_scrum_log_ts: float
    _book_shadow_take: Callable[..., None]
    _bound_new_fold_tranches: Callable[..., Any]
    _asset_class: Callable[..., str]
    _bus: Any
    _cartridge_last_smart_pct: float
    _cartridge_reached: bool
    _cb_last_candle_ts: float
    _check_detonation_trigger: Callable[..., Any]
    _combine_fold_tranches_within_distance: Callable[..., Any]
    _count_trade_volume: Callable[..., float]
    _current_holdings: float
    _detonation_last_check_ts: float
    _detonation_last_signal_bullish: bool
    _dist_sets: list[dict]
    _drop_malformed_fold_tranches: Callable[..., int]
    _emit_gate_decision_at_fire: Callable[..., None]
    _emit_gate_decision_at_quiet_tick: Callable[..., None]
    _emit_trade_fire_snapshot: Callable[..., None]
    _emit_trade_notification: Callable[..., None]
    _emit_voting_panel_snapshot_at_fire: Callable[..., None]
    _execute_buy: Callable[..., Any]
    _execute_detonation: Callable[..., Any]
    _execute_manual_rebalance: Callable[..., Any]
    _execute_sell: Callable[..., Any]
    _expiry_close_sent_units: float
    _expiry_start_s: float
    _first_buy_held_exit: str
    _first_buy_hold_at_entry: bool
    _first_buy_hold_exit: str
    _first_buy_made: bool
    _fold_cycle_cap_consumed: float
    _fold_diag_last_blocker_set: str
    _fold_diag_tick: int
    _fold_eligible_tranches: Callable[..., list[dict]]
    _fee_pct_read: Callable[..., Optional[float]]
    _fold_fee_pct: Callable[..., Optional[float]]
    _fold_gain_usd: Callable[..., float]
    _fold_piece_laddered: bool
    _offered_dist_set: Optional[dict] = None
    _fold_queue_ref_price: float
    _fill_fee_fields: Callable[..., dict]
    _fold_queue_usd: float
    _fold_tranches: list[dict]
    _get_balance: Callable[..., Any]
    _get_market_rules: Callable[..., Any]
    _get_ohlcv: Callable[..., Any]
    _get_ticker: Callable[..., Any]
    exit_watch: Callable[..., Any]
    guarded_place_order: Callable[..., Any]
    market_read: Callable[..., Any]
    order_watch: Callable[..., Any]
    _hedge_bal: float
    _hedge_trades: int
    _hold_resting_order: Callable[..., Any]
    _initialised: Any
    _invisible: bool
    _land_pending_wire_credits: Callable[..., float]
    _last_bb: Any
    _last_gate_state: dict
    _last_price: float
    _last_summary: Any
    _last_trade_price: float
    _last_trade_side: Optional[str]
    _main_lots: list[dict]
    _manual_fire_pending: bool
    _clear_room_for_sale: Callable[..., Any]
    _open_fold_stack: Callable[..., Any]
    _pending_wire_credits: float
    _phantom_gate_logged: bool
    _phantom_mgr: Any
    _phantom_tf_dropped_note: Optional[str]
    _phantom_tf_set_aside_note: Optional[str]
    _phantom_timeframes: list[str]
    _phantoms_enabled: bool
    _phantoms_started: bool
    _plan_fold_consumption: Callable[..., Any]
    _quote_to_usd: float
    _reconcile_resting_orders: Callable[..., Any]
    _record_venue_units_after_fill: Callable[..., float]
    _refresh_quote_to_usd: Callable[..., Any]
    _refusal_is_new: Callable[..., bool]
    _refuse_unreadable_distance: Callable[..., None]
    _reset_opposing_hysteresis_after_fill: Callable[..., None]
    _resting_order_for: Callable[..., Any]
    _resting_sales: Callable[..., list]
    _resting_units_under: Callable[..., float]
    _route_scrum_proceeds_via_wires: Callable[..., float]
    _sale_room_units: Callable[..., float]
    _scrum_target_mode: str
    _scrum_target_side: Optional[str]
    _settle_fold_plan: Callable[..., Any]
    _settled_fill: Callable[..., Any]
    _settled_sale_proceeds: Callable[..., float]
    _spend_rungs_by_sale: Callable[..., tuple]
    _unanswered_sends: Callable[..., list]
    _stack_tranches: list[dict]
    _standing_surplus_usd: float
    _sum_sibling_base_currency_claims: Callable[..., Optional[float]]
    _ta_weights: Any
    _take_filled_units_off_lots: Callable[..., int]
    _take_opened_stack_events: Callable[..., tuple]
    _target_balance: Any
    _target_grow_last_side: Optional[str]
    _mark_shadow_rows: Callable[..., int]
    _return_shadows_to_lots: Callable[..., float]
    _shadow_take: Callable[..., float]
    _top_up_remnant_fold_tranches: Callable[..., Any]
    _tranches_closed_lifetime: int
    _tranches_created_lifetime: int
    _underfunded_log_counter: int
    _verify_buy_safe_or_refuse: Callable[..., Any]
    _voting_engine: VotingEngine
    _zone_state: Any
    bot_id: Any
    opposing_distance_settings: Callable[..., Any]
    config: Any
    exchange: Any
    note_scrum_retention_usd: Callable[..., None]
    opposing_trade_distance_pct: Callable[..., float]
    reset_swos_cycle: Callable[..., None]
    stats: Any

    #: True once a run of ticks that wait for a fresh price has written its line.
    _price_wait_named: bool = False

    @property
    def _hedge_balance_initial(self) -> float:
        """Return the hedge ceiling off config.hedge_balance, and zero while
        hedge_rebalance_active is off."""
        if not self.config.hedge_rebalance_active:
            return 0.0
        return float(self.config.hedge_balance)

    @_hedge_balance_initial.setter
    def _hedge_balance_initial(self, value: float) -> None:
        """Write the ceiling onto config.hedge_balance, the one place it is
        stored."""
        self.config.hedge_balance = float(value)

    @property
    def _dist_accumulator(self) -> float:
        """The extra units ``_dist_sets`` hold, summed by ``dist_units``."""
        return dist_units(self._dist_sets)

    async def _tick_initialise(self, symbol: str) -> None:
        """Run the boot handshake after ``_reconcile_resting_orders``; the tick ends whatever this decides."""
        from ..bot_container import HeldOrderUnread

        try:
            await self._reconcile_resting_orders()
        except HeldOrderUnread as _unread:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"INIT HANDSHAKE HELD: {_unread}, so a fill it holds may not be "
                    f"booked yet. Bot NOT marked initialised. Retrying next tick."
                ),
            )
            return
        ticker = await self._get_ticker(symbol)
        if not self.market_read(ticker).wait():
            self._last_price = ticker.last
        try:
            await self._refresh_quote_to_usd()
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)

        try:
            _bal1 = await self._get_balance(self.config.target_asset)
            _h1 = float(getattr(_bal1, "total", 0) or _bal1.free or 0)
            await asyncio.sleep(0.25)
            _bal2 = await self._get_balance(self.config.target_asset)
            _h2 = float(getattr(_bal2, "total", 0) or _bal2.free or 0)
        except Exception as _hs_exc:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"INIT HANDSHAKE FAILED: exchange balance fetch "
                    f"raised ({_hs_exc}). Bot NOT marked initialised. "
                    f"Outer loop will retry on next tick. Refusing to "
                    f"proceed with unknown holdings."
                ),
            )
            logger.warning(
                "Bot %s init handshake raised: %s; will retry", self.bot_id, _hs_exc
            )
            raise

        _max_h = max(_h1, _h2)
        _abs_diff = abs(_h1 - _h2)
        _rel_diff = _abs_diff / _max_h if _max_h > 0 else 0.0
        if _max_h > 0 and _rel_diff > 0.001:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"INIT HANDSHAKE MISMATCH: two successive "
                    f"get_balance reads returned "
                    f"{_h1:.6f} vs {_h2:.6f} ({_rel_diff*100:.2f}% "
                    f"diff). Refusing to initialise on an uncertain "
                    f"read. Retrying next tick."
                ),
            )
            logger.warning(
                "Bot %s init handshake mismatch: %.6f vs %.6f",
                self.bot_id,
                _h1,
                _h2,
            )
            return

        if getattr(_bal1, "absent", False) or getattr(_bal2, "absent", False):
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"INIT HANDSHAKE REFUSED (absent-sentinel): "
                    f"exchange OMITTED "
                    f"{self.config.target_asset} from "
                    f"fetch_balance response "
                    f"(bal1.absent={getattr(_bal1, 'absent', '?')}, "
                    f"bal2.absent={getattr(_bal2, 'absent', '?')}). "
                    f"Cannot verify holdings. Will NOT initialise bot "
                    f"on a structurally-zeroed read. Retrying next tick."
                ),
            )
            logger.warning(
                "Bot %s init handshake refused — %s absent from exchange response",
                self.bot_id,
                self.config.target_asset,
            )
            return

        _lots_units = sum(float(lot.get("units", 0) or 0) for lot in self._main_lots)
        if _h2 == 0.0 and _lots_units > 0.0:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"INIT HANDSHAKE REFUSED (lots-cross-check): "
                    f"exchange reports 0 {self.config.target_asset} "
                    f"but restored state shows {_lots_units:.6f} "
                    f"units in _main_lots. Refusing to overwrite "
                    f"persisted holdings with a suspicious zero. If "
                    f"the position was genuinely liquidated "
                    f"off-platform, operator must clear _main_lots "
                    f"via state reset tool. Retrying next tick."
                ),
            )
            logger.warning(
                "Bot %s init handshake refused — exchange=0 vs " "restored lots=%.6f",
                self.bot_id,
                _lots_units,
            )
            return

        _never_scrummed = (
            int(getattr(self, "_tranches_created_lifetime", 0) or 0) == 0
            and float(getattr(self, "_tranches_counters_reset_ts", 0.0) or 0.0) <= 0.0
        )
        if _never_scrummed and _h2 > 0:
            _wait = self.market_read(ticker).wait()
            if _wait:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=INIT_WAIT_FORMAT.format(wait=_wait),
                )
                return
            _sib_units = 0.0
            _mgr = getattr(self, "_bot_manager", None)
            if _mgr is not None:
                try:
                    if _mgr.has_sibling_target_bots(
                        self.bot_id, self.config.target_asset
                    ):
                        _sib_units = float(
                            _mgr.sum_sibling_tracked_units(
                                self.bot_id, self.config.target_asset
                            )
                            or 0.0
                        )
                except Exception as _sib_exc:  # noqa: BLE001
                    _sib_units = float(_h2)
                    logger.warning(
                        "Bot %s adoption: sibling query raised (%s); "
                        "claiming nothing",
                        self.bot_id,
                        _sib_exc,
                    )
            _own = max(0.0, float(_h2) - _sib_units)

            _px_cap = float(getattr(ticker, "last", 0.0) or 0.0)
            _cap_usd = float(self._target_balance or 0.0)
            _uncapped = _own
            _was_capped = False
            if _cap_usd > 0 and _px_cap > 0 and _own * _px_cap > _cap_usd:
                _own = _cap_usd / _px_cap
                _was_capped = True
            if _was_capped:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"ADOPTION CAPPED: exchange holds "
                        f"{_uncapped:.6f} {self.config.target_asset} but "
                        f"this bot may adopt at most ${_cap_usd:.2f} "
                        f"({_own:.6f} units @ ${_px_cap:.8f}). The "
                        f"remaining {_uncapped - _own:.6f} units stay "
                        f"unmanaged. Raise this bot's Target Balance to "
                        f"change this."
                    ),
                )
                try:
                    from src.core.signal_contract import emit as _cap_emit

                    _cap_emit(
                        "bot.01.003.postcondition.adoption_capped",
                        actual=round(_own, 10),
                        expected=round(_uncapped, 10),
                        context={
                            "bot_id": str(self.bot_id),
                            "asset": str(self.config.target_asset),
                            "cap_usd": _cap_usd,
                            "withheld_units": round(_uncapped - _own, 10),
                        },
                    )
                except Exception as _sup:  # noqa: BLE001
                    logger.debug(
                        "suppressed in %s: %s: %s",
                        "tick",
                        type(_sup).__name__,
                        _sup,
                    )

            _held = sum(float(lot.get("units", 0) or 0) for lot in self._main_lots)
            if _own > 0.0 and abs(_own - _held) > 1e-12:
                _px = float(getattr(ticker, "last", 0.0) or 0.0)
                _basis_src = "ticker"
                _basis = _px
                try:
                    _cb = float(
                        getattr(self.stats, "cost_basis_total_exchange", 0.0) or 0.0
                    )
                    if _cb > 0:
                        _basis = _cb / _own
                        _basis_src = "exchange cost basis"
                except (TypeError, ValueError, ZeroDivisionError) as _sup:
                    logger.debug(
                        "suppressed in %s: %s: %s",
                        "tick",
                        type(_sup).__name__,
                        _sup,
                    )
                if _basis > 0:
                    self._main_lots = [
                        {
                            "units": _own,
                            "initial_buy_price": _basis,
                            "read_price": _px,
                        }
                    ]
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"OPENING POSITION ADOPTED: {_own:.6f} "
                            f"{self.config.target_asset} held on the exchange "
                            f"(${_own * _px:.2f} @ ${_px:.8f}) is this bot's "
                            f"opening position; cost basis ${_basis:.8f} from "
                            f"{_basis_src}. This bot has never scrummed, so "
                            f"it has no earned history to protect"
                            + (
                                f"; {_sib_units:.6f} units excluded as sibling"
                                f"-tracked"
                                if _sib_units > 0
                                else ""
                            )
                            + f". Previously tracked {_held:.6f}."
                        ),
                    )
                    logger.info(
                        "Bot %s adopted opening position: %.8f %s @ %.8f "
                        "(was %.8f, sibling-tracked %.8f)",
                        self.bot_id,
                        _own,
                        self.config.target_asset,
                        _basis,
                        _held,
                        _sib_units,
                    )

        self._current_holdings = sum(
            float(lot.get("units", 0) or 0) for lot in self._main_lots
        )
        self._initialised = True
        _qrate = float(self._quote_to_usd or 1.0)
        _init_usd = priced_usd(self._current_holdings, ticker.last, _qrate)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"INIT HANDSHAKE OK: position=${_init_usd:.2f} "
                f"verified across 2 reads within tolerance. "
                f"(forensic: {self._current_holdings:.6f} "
                f"{self.config.target_asset} @ ${ticker.last:.8f}"
                f'{chr(44)+chr(32)+f"quote-USD={_qrate:.4f}" if abs(_qrate - 1.0) > 1e-9 else ""})'
            ),
        )

        _init_usd = priced_usd(
            self._current_holdings, ticker.last, float(self._quote_to_usd or 1.0)
        )
        _init_delta = target_delta_usd(_init_usd, self._target_balance)
        _init_region = (
            "on-target"
            if abs(_init_delta) < at_target_dust_band(self._target_balance)
            else (
                "above target by " + f"${_init_delta:+.2f}"
                if _init_delta > 0
                else "below target by " + f"${_init_delta:+.2f}"
            )
        )
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"Scrumming init: {symbol} position=${_init_usd:.2f} "
                f"vs target=${self._target_balance:.2f} ({_init_region}). "
                f"(forensic: {self._current_holdings:.6f} "
                f"{self.config.target_asset} @ ${ticker.last:.8f})"
            ),
        )
        vis = "INVISIBLE" if self._invisible else "ORDER BOOK"
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"  Mode: {vis}" f"{' + AGGRESSIVE' if self._aggressive else ''}",
        )

        if not getattr(self, "_phantom_gate_logged", False):
            logger.info(
                "P0g-DIAG | bot=%s tick-gate _phantoms_enabled=%s "
                "_phantoms_started=%s timeframes=%s",
                self.bot_id[:8],
                self._phantoms_enabled,
                self._phantoms_started,
                self._phantom_timeframes,
            )
            self._phantom_gate_logged = True
        await self._start_phantom_set(symbol)

    async def _start_phantom_set(self, symbol: str) -> None:
        """Build and start the phantom set while ``_phantoms_enabled`` asks for one and
        ``_phantoms_started`` reads False, as it does after ``ScrummingBot.stop``."""
        if self._phantoms_enabled and not self._phantoms_started:
            self._phantom_mgr.create_phantom_set(
                parent_bot_id=self.bot_id,
                timeframes=self._phantom_timeframes,
                target_balance=self._target_balance,
                read_candles=self._get_ohlcv,
                symbol=symbol,
                ta_weights=self._ta_weights,
                settings=self.config,
            )
            await self._phantom_mgr.start_all(self.bot_id)
            self._phantoms_started = True
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"  Phantoms: {len(self._phantom_timeframes)} TFs active "
                f"({', '.join(self._phantom_timeframes)})",
            )
            if self._phantom_tf_dropped_note:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=self._phantom_tf_dropped_note,
                )
            if self._phantom_tf_set_aside_note:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=self._phantom_tf_set_aside_note,
                )

    def _tick_waits_for_price(self, watch: Any) -> bool:
        """True where a price ``watch`` stands on is past the age limit, which ends the
        tick with nothing decided, booked or counted as an error.

        A pending Manual Fire is dropped in words, ``PRICE_WAIT_FORMAT`` is written once a
        run of such ticks, and both sides of the gate record name ``PRICE_BLOCKER``.
        """
        wait = watch.price_wait()
        if not wait:
            self._price_wait_named = False
            return False
        lines = []
        if self._manual_fire_pending:
            self._manual_fire_pending = False
            lines.append(AGED_FIRE_FORMAT.format(wait=wait))
        if not self._price_wait_named:
            self._price_wait_named = True
            lines.append(PRICE_WAIT_FORMAT.format(wait=wait))
        for line in lines:
            self._bus.emit("bot.log", bot_id=self.bot_id, message=line)
        blockers = [PRICE_BLOCKER_FORMAT.format(wait=wait)]
        self._last_gate_state.update(
            scrum_armed=False,
            fold_armed=False,
            scrum_blockers=list(blockers),
            fold_blockers=list(blockers),
        )
        self._emit_gate_decision_at_quiet_tick(PRICE_BLOCKER)
        return True

    async def _tick_manual_fire(self, ticker: Any) -> None:
        """Run the operator-invoked rebalance for this tick."""
        _mf_usd = priced_usd(
            self._current_holdings, ticker.last, float(self._quote_to_usd or 1.0)
        )
        _mf_delta = target_delta_usd(_mf_usd, self._target_balance)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"MANUAL FIRE: tick reached rebalance entry. "
                f"position=${_mf_usd:.2f} vs target=${self._target_balance:.2f} "
                f"(delta=${_mf_delta:+.2f}). Executing rebalance... "
                f"(forensic: holdings={self._current_holdings:.6f} "
                f"price=${ticker.last:.8f} target=${self._target_balance:.2f})"
            ),
        )
        try:
            await self._execute_manual_rebalance(ticker, caller_intent="manual_button")
        except Exception as exc:
            self._manual_fire_pending = False
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"MANUAL FIRE: exception during rebalance: {exc}",
            )
            logger.exception("Manual fire rebalance failed")

    def _tick_smart_cartridge_pct(self, _cartridge_pct: float) -> float:
        """Return the cartridge threshold percent, BB-calibrated when enabled."""
        _smart_bb = getattr(self, "_last_bb", None)
        if (
            getattr(self.config, "max_cartridge_smart", False)
            and _smart_bb is not None
            and getattr(_smart_bb, "upper", 0) > 0
            and getattr(_smart_bb, "lower", 0) > 0
        ):
            try:
                _bb_mid = (
                    getattr(_smart_bb, "bb_middle", 0)
                    or getattr(_smart_bb, "middle", 0)
                    or ((_smart_bb.upper + _smart_bb.lower) / 2.0)
                )
                if _bb_mid > 0:
                    _bb_range_pct = (
                        (_smart_bb.upper - _smart_bb.lower) / _bb_mid * 100.0
                    )
                    _interval_floor = float(self.config.scrumming_interval_pct or 0)
                    _cartridge_cap_pct = smart_cartridge_ceiling_pct(self.config)
                    if _cartridge_cap_pct == SMART_CARTRIDGE_CEILING_OFF:
                        _cap_text = SMART_CARTRIDGE_CEILING_OFF_TEXT
                        _smart_pct = max(_interval_floor, _bb_range_pct)
                    else:
                        _cap_text = f"{_cartridge_cap_pct:.2f}%"
                        _smart_pct = max(
                            _interval_floor, min(_cartridge_cap_pct, _bb_range_pct)
                        )
                    _last_smart = float(
                        getattr(self, "_cartridge_last_smart_pct", 0.0) or 0.0
                    )
                    if abs(_smart_pct - _last_smart) >= 1.0:
                        try:
                            self._bus.emit(
                                "bot.log",
                                bot_id=self.bot_id,
                                message=(
                                    f"SMART CARTRIDGE calibrated to "
                                    f"{_smart_pct:.2f}% "
                                    f"(BB range {_bb_range_pct:.2f}%, "
                                    f"floor={_interval_floor:.2f}%, "
                                    f"cartridge cap={_cap_text}). "
                                    f"Effective threshold = "
                                    f"${self._target_balance * _smart_pct / 100.0:.2f}."
                                ),
                            )
                        except Exception as _sup:
                            logger.debug(
                                "suppressed in %s: %s: %s",
                                "tick",
                                type(_sup).__name__,
                                _sup,
                            )
                        self._cartridge_last_smart_pct = _smart_pct
                    _cartridge_pct = _smart_pct
            except (TypeError, ValueError, ZeroDivisionError) as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup
                )
        return _cartridge_pct

    def _note_cartridge_reach(self, current_value: float, cartridge_pct: float) -> None:
        """Set ``_cartridge_reached`` from ``cartridge_reached`` and write one log line each time it turns."""
        reached = cartridge_reached(current_value, self._target_balance, cartridge_pct)
        if reached == self._cartridge_reached:
            return
        self._cartridge_reached = reached
        threshold = cartridge_threshold_usd(self._target_balance, cartridge_pct)
        delta = target_delta_usd(current_value, self._target_balance)
        if reached:
            message = (
                f"MAX CARTRIDGE REACHED: Target Delta ${delta:+.2f} is at or past "
                f"${threshold:.2f} ({cartridge_pct:.2f}% of target). The bot reads at "
                f"the TRACK rate, and the gate chain still decides every trade."
            )
        else:
            message = (
                f"MAX CARTRIDGE CLEARED: Target Delta ${delta:+.2f} is under "
                f"${threshold:.2f} ({cartridge_pct:.2f}% of target). The bot reads at "
                f"the rate its ramp mode sets."
            )
        self._bus.emit("bot.log", bot_id=self.bot_id, message=message)

    async def _tick_detonation(self, ticker: Any) -> bool:
        """Return True when a detonation fired and the tick must stop.

        ``_check_detonation_trigger`` spends the bullish edge as it reads it,
        so an executor that refused — most often because the venue balance it
        sizes the sale from could not be read — re-arms
        ``_detonation_last_signal_bullish``, leaving the next check free to
        fire the same bull run. One an old price held gives back its check as
        well, so the next tick reads it again. An executor that raised does not
        re-arm, because an order may already be at the venue.
        """
        if getattr(self.config, "detonation_enabled", False):
            watch = self.order_watch(ticker)
            checked_ts = self._detonation_last_check_ts
            try:
                fired = await self._check_detonation_trigger(ticker)
                if fired:
                    if await self._execute_detonation(ticker, watch=watch):
                        return True
                    self._detonation_last_signal_bullish = False
                    if watch.held_by_age:
                        self._detonation_last_check_ts = checked_ts
            except Exception as exc:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"DETONATION: check/execute raised: " f"{exc}. Continuing tick."
                    ),
                )
                logger.exception("Detonation raised")
        return False

    async def _tick_expiry_close(self, ticker: Any) -> bool:
        """Return True when this bot's expiry close placed a sale and the tick stops.

        Reads ``expiry_close_decision`` against the market's recorded expiry each
        tick and sells the held count under ``EXPIRY_CLOSE_SELL_ALL``.
        """
        symbol = self.config.symbol
        try:
            rules = await self._get_market_rules(symbol)
        except Exception as exc:
            logger.debug("Bot %s expiry rules read raised: %s", self.bot_id, exc)
            return False

        decision = expiry_close_decision(
            self.config, rules, time.time(), getattr(self, "_expiry_start_s", 0.0)
        )
        if not decision["acts"]:
            return False
        if decision["action"] != EXPIRY_CLOSE_SELL_ALL:
            return False

        self._return_shadows_to_lots("expiry close")
        held = self._current_holdings
        if type(held) not in (int, float):
            return False
        held = float(held)
        if not math.isfinite(held) or held <= 0.0:
            return False

        _resting_close = self._resting_order_for("_book_expiry_close")
        if _resting_close is not None:
            _unfilled = float(_resting_close["asked"]) - float(_resting_close["booked"])
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"EXPIRY CLOSE HELD: order {_resting_close['order_id']} from "
                    f"the last expiry close still rests at the venue with "
                    f"{_unfilled:.10f} "
                    f"of {symbol} unfilled, so nothing more is sent while it rests. "
                    f"{decision['days_left']:.2f} days to expiry."
                ),
            )
            return False

        # A send whose fill the venue did not report leaves the count unchanged,
        # and selling it twice would sell units the bot no longer holds.
        if float(getattr(self, "_expiry_close_sent_units", 0.0) or 0.0) == held:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"EXPIRY CLOSE HELD: SELL {symbol} {held:.10f} is not sent "
                    f"again, because the previous expiry close sent the same "
                    f"count and the venue reported no fill. "
                    f"{decision['days_left']:.2f} days to expiry. Check the "
                    f"venue for the order's state."
                ),
            )
            return False

        price = getattr(ticker, "last", None)
        try:
            mark = float(price) if price is not None else 0.0
        except (TypeError, ValueError):
            mark = 0.0
        value_usd = priced_usd(held, mark, float(self._quote_to_usd or 1.0))

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"EXPIRY CLOSE FIRING: market-sell {held:.10f} "
                f"{self.config.target_asset} (~${value_usd:.2f}) on {symbol}, "
                f"{decision['days_left']:.2f} days before the venue expires "
                f"this contract and inside this bot's lead time of "
                f"{decision['lead_days']:.2f} days ({decision['mode']} mode, "
                f"horizon {decision['horizon_days']:.2f} days). One order for "
                f"the whole position, not a ladder rung. Nothing rebuys it."
            ),
        )

        self._expiry_close_sent_units = held
        _watch = self.exit_watch()
        try:
            order = await self.guarded_place_order(
                symbol=symbol,
                side=OrderSide.SELL,
                order_type=OrderType.MARKET,
                amount=held,
                price=None,
                watch=_watch,
                below_target="expiry close",
            )
        except Exception as exc:
            self._expiry_close_sent_units = 0.0
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"EXPIRY CLOSE REFUSED: SELL {symbol} {held:.10f} raised "
                    f"{type(exc).__name__}: {exc}. The position is still held "
                    f"and the next tick tries again."
                ),
            )
            return True

        if order is None:
            self._expiry_close_sent_units = 0.0
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"EXPIRY CLOSE FAILED: {_watch.refusal or NO_ORDER_BACK}. The "
                    f"position is still held and the next tick tries again."
                ),
            )
            return True

        filled, fill_price, _ = await self._settled_fill(
            order, symbol, held, mark, label="EXPIRY CLOSE"
        )
        _close = {"held": held, "days_left": float(decision["days_left"])}
        self._hold_resting_order(
            order, "_book_expiry_close", "sell", filled, fill_price, _close
        )
        if not math.isfinite(filled) or filled <= 0.0:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"EXPIRY CLOSE SENT, NO FILL REPORTED: {symbol} "
                    f"{held:.10f} was accepted and the venue reported no "
                    f"filled amount. The held count is unchanged and the next "
                    f"tick sends nothing. Check the venue."
                ),
            )
            return True

        await self._book_expiry_close(filled, fill_price or mark, held, True, **_close)
        return True

    async def _book_expiry_close(
        self,
        units: float,
        fill_price: float,
        _asked: float,
        _first: bool,
        *,
        held: float,
        days_left: float,
    ) -> None:
        """Take one settled piece of an expiry close off ``_main_lots``,
        ``_current_holdings`` and the venue count, and announce it as an
        ``EXPIRY_CLOSE`` fill.
        """
        filled = float(units)
        self._take_filled_units_off_lots(filled)
        self._current_holdings = max(0.0, self._current_holdings - filled)
        self._record_venue_units_after_fill(-filled)
        self._count_trade_volume(filled, fill_price)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"EXPIRY CLOSE FILLED: {self.config.symbol} sold {filled:.10f} of "
                f"{held:.10f}, leaving {self._current_holdings:.10f} held, "
                f"{days_left:.2f} days before expiry."
            ),
        )
        self._announce_fill(
            kind="EXPIRY_CLOSE",
            side=FILL_SELL,
            units=filled,
            price=fill_price,
            usd=priced_usd(filled, fill_price, float(self._quote_to_usd or 1.0)),
            profit=0.0,
            operator_initiated=False,
            fee=self._fill_fee_fields(fill_price),
            spent_event_ids=(),
            opened_event_ids=(),
        )

    def _entry_buy_word(self) -> str:
        """``first buy`` while one is owed, ``buy`` once ``_first_buy_made`` is set."""
        return "buy" if self._first_buy_made else "first buy"

    async def _first_buy_standing(
        self, ticker: Any, symbol: str
    ) -> Optional[FirstBuyRead]:
        """The refusal no tape lifts: no price, a contract ``expiry_close_decision``
        closes, or every ``indicator_weights`` figure at zero."""
        from ..gate_vocabulary import (
            FIRST_BUY_CONTRACT_CLOSING,
            FIRST_BUY_NO_PRICE,
            FIRST_BUY_NO_WEIGHTS,
        )

        if not ticker.last or ticker.last <= 0:
            return FirstBuyRead(
                f"INITIAL ENTRY BLOCKED: the ticker holds no price, so no "
                f"{self._entry_buy_word()} is read. Retrying next tick.",
                FIRST_BUY_NO_PRICE,
                standing=True,
            )
        try:
            rules = await self._get_market_rules(symbol)
            closing = expiry_close_decision(
                self.config, rules, time.time(), self._expiry_start_s
            )
        except Exception as exc:
            logger.debug("Bot %s expiry rules read raised: %s", self.bot_id, exc)
            closing = {"acts": False}
        if closing["acts"]:
            return FirstBuyRead(
                f"INITIAL ENTRY BLOCKED: {symbol} closes for this bot in "
                f"{closing['days_left']:.2f} days, so nothing buys this contract.",
                FIRST_BUY_CONTRACT_CLOSING,
                standing=True,
            )
        weights = self._voting_engine.indicator_weights
        if not any(weight > 0.0 for weight in weights):
            return FirstBuyRead(
                f"INITIAL ENTRY BLOCKED: TA=NEUTRAL (0%). All "
                f"{len(weights)} TA Indicator weights on this bot are zero, so it "
                f"has no vote and makes no {self._entry_buy_word()}. Press Save on "
                f"the TA Indicators page of Settings to give it your weights.",
                FIRST_BUY_NO_WEIGHTS,
                standing=True,
            )
        return None

    def _zone_read(
        self, summary: Any, candles: list, delta: float, cartridge_pct: float
    ) -> ZoneRead:
        """``read_zone`` of ``summary`` on ``candles`` at Target Delta ``delta``, with
        this bot's BB Tolerance, boosts and ``cartridge_pct``."""
        return read_zone(
            summary.signals,
            summary.consensus_direction,
            summary.consensus_confidence,
            delta,
            candles,
            tolerance_pct=float(self.config.bb_tolerance_pct),
            taper_minimum=int(self.config.bb_landing_strip_candles),
            figures=boost_figures(self.config),
            cartridge=cartridge_scale(
                delta, cartridge_threshold_usd(self._target_balance, cartridge_pct)
            ),
            bullseye=bool(getattr(self.config, "bb_bullseye_check", True)),
        )

    @staticmethod
    def _zone_vote_text(timing: Any) -> str:
        """The vote a ``ZoneTiming`` ``timing`` read, its direction and confidence against its ``bar``."""
        if timing is None:
            return "vote not read"
        direction = timing.direction.name if timing.direction is not None else "NONE"
        return (
            f"vote {direction} at confidence "
            f"{timing.confidence:.4f} against {timing.bar:.4f}"
        )

    async def _first_buy_read(
        self, ticker: Any, symbol: str, current_value: float, cartridge_pct: float
    ) -> FirstBuyRead:
        """The band and the fold side of ``_zone_read`` a buy at ``current_value``
        clears, read by ``_first_buy_clears`` and ``_tick_initial_entry`` alike."""
        from ..gate_vocabulary import (
            FIRST_BUY_BAND_UNREAD,
            FIRST_BUY_CANDLES_UNREAD,
            FIRST_BUY_DISTANCE,
            FIRST_BUY_SHORT_CANDLES,
            FIRST_BUY_ZONE_TIMING,
        )

        standing = await self._first_buy_standing(ticker, symbol)
        if standing is not None:
            return standing
        try:
            candles = await self._get_ohlcv(symbol, self.config.ta_timeframe, limit=100)
            if not candles or len(candles) < MIN_CANDLES_FOR_TA:
                return FirstBuyRead(
                    f"INITIAL ENTRY BLOCKED: {len(candles or [])} candles on "
                    f"{self.config.ta_timeframe}, and the vote needs "
                    f"{MIN_CANDLES_FOR_TA}. No {self._entry_buy_word()} until it "
                    f"can vote.",
                    FIRST_BUY_SHORT_CANDLES,
                    standing=True,
                )
            parsed = candles_from_raw(candles)
            summary = self._voting_engine.compute_all(
                parsed, self.config.ta_timeframe, symbol=self.config.symbol
            )
        except Exception as exc:
            return FirstBuyRead(
                f"INITIAL ENTRY BLOCKED: candles could not be read "
                f"({type(exc).__name__}: {exc}). Retrying next tick.",
                FIRST_BUY_CANDLES_UNREAD,
                standing=True,
            )
        self._last_summary = summary
        zone = self._zone_read(
            summary,
            parsed,
            target_delta_usd(current_value, self._target_balance),
            cartridge_pct,
        )
        from dataclasses import replace

        from ..vote_boost import zone_state

        self._zone_state = zone_state(
            replace(zone, upper=False),
            past_interval=True,
            late_side="",
            scrum=(False, ()),
            fold=(zone.lower and not zone.fold_deeper, ()),
        )
        band = zone.band
        if band is None or band.lower <= 0:
            return FirstBuyRead(
                f"INITIAL ENTRY BLOCKED: BB data not yet "
                f"computable — need proper band formation "
                f"before entry. Price=${ticker.last:.8f}",
                FIRST_BUY_BAND_UNREAD,
            )

        price = ticker.last
        bb_pos = (price - band.lower) / max(band.upper - band.lower, 1e-12)
        mid = (band.upper + band.lower) / 2.0
        dist_down = (mid - price) / max(mid - band.lower, 1e-12)
        tolerance = float(self.config.bb_tolerance_pct)

        if not zone.lower:
            return FirstBuyRead(
                f"INITIAL ENTRY BLOCKED: price is not within "
                f"{tolerance:g}% of price of the "
                f"lower band. Price=${price:.8f} "
                f"(lower=${band.lower:.8f}, "
                f"mid=${mid:.8f})",
                FIRST_BUY_DISTANCE,
            )

        if zone.fold_deeper:
            return FirstBuyRead(
                f"INITIAL ENTRY BLOCKED: zone timing reads price going deeper "
                f"within {tolerance:g}% of price of the lower band, "
                f"{self._zone_vote_text(zone.fold)}, so the "
                f"{self._entry_buy_word()} waits for the turn. "
                f"BB OK (pos={bb_pos:.2f}, dist={dist_down:.0%}).",
                FIRST_BUY_ZONE_TIMING,
                summary=summary,
            )

        return FirstBuyRead(
            summary=summary, bb_pos=bb_pos, dist_down=dist_down, timing=zone.fold
        )

    def _first_buy_terms(self, read: FirstBuyRead, cartridge_pct: float) -> str:
        """``cartridge_pct`` and the weights above zero ``read.summary`` voted at."""
        size = f"Max Cartridge Size {cartridge_pct:g}%."
        if read.summary is None:
            return size
        weights = ", ".join(
            f"{sig.indicator} {sig.weight:g}"
            for sig in read.summary.signals
            if sig.weight > 0.0
        )
        return f"{size} The vote ran at this bot's own weights: {weights}."

    async def _book_reaches_target(self, symbol: str) -> bool:
        """True while a weight sits above zero and ``_main_lots`` at cost reach target less
        the largest of the dust band, one size step and the fee share."""
        if not any(weight > 0.0 for weight in self._voting_engine.indicator_weights):
            return False
        units = sum(float(lot.get("units", 0.0) or 0.0) for lot in self._main_lots)
        if units <= 0.0:
            return False
        cost_usd = sum(
            float(lot.get("units", 0.0) or 0.0)
            * float(lot.get("read_price", lot.get("initial_buy_price")) or 0.0)
            for lot in self._main_lots
        ) * float(self._quote_to_usd or 1.0)
        rules = await self._get_market_rules(symbol)
        step = as_finite_float(getattr(rules, "amount_increment", None)) or 0.0
        if WHOLE_UNITS == market_unit_rule(
            rules,
            self._asset_class(symbol),
            self.config.exchange_id,
            None,
            SIDE_BUY,
        ):
            step = max(step, 1.0)
        step = units_for_contracts(step, rules.contract_size)
        try:
            fee_pct = self.opposing_distance_settings().fee_pct
        except DistanceSettingUnreadable:
            fee_pct = 0.0
        step_usd = step * cost_usd / units
        fee_usd = self._target_balance * fee_pct / 100.0
        reach_usd = max(at_target_dust_band(self._target_balance), step_usd, fee_usd)
        least_usd = self._target_balance - reach_usd
        return cost_usd >= least_usd or math.isclose(cost_usd, least_usd)

    def _first_buy_line_is_new(self, tick_exit: str, price: float) -> bool:
        """``_refusal_is_new`` for ``tick_exit``, or one line a stretch where no candle
        or no price gives that hold a figure to read."""
        fresh = self._refusal_is_new(tick_exit, price)
        repeat = tick_exit == self._first_buy_held_exit
        self._first_buy_held_exit = tick_exit
        if price and price > 0 and self._cb_last_candle_ts > 0:
            return fresh
        return not repeat

    def first_buy_hold(self) -> str:
        """``first_buy_hold_words`` of ``_first_buy_hold_exit``, empty once ``_first_buy_made`` is set."""
        from ..gate_vocabulary import first_buy_hold_words

        if self._first_buy_made:
            return ""
        return first_buy_hold_words(self._first_buy_hold_exit)

    def _keep_first_buy_hold(self, tick_exit: str, at_entry: bool) -> None:
        """Keep ``tick_exit`` as ``_first_buy_hold_exit``, empty for ``ENTRY_NO_FILL_EXIT``; ``at_entry`` marks ``_tick_initial_entry``'s."""
        self._first_buy_hold_exit = "" if tick_exit == ENTRY_NO_FILL_EXIT else tick_exit
        self._first_buy_hold_at_entry = at_entry

    def _leave_first_buy_entry(self) -> None:
        """Drop the hold ``_tick_initial_entry`` kept, at a tick whose position reads not empty."""
        if self._first_buy_hold_at_entry:
            self._keep_first_buy_hold("", at_entry=False)

    async def _first_buy_clears(
        self, ticker: Any, symbol: str, current_value: float, cartridge_pct: float
    ) -> bool:
        """True once ``_first_buy_made`` is set or ``_first_buy_read`` clears; each
        read writes its line ending in ``_first_buy_terms``.
        """
        if self._first_buy_made:
            return True
        read = await self._first_buy_read(ticker, symbol, current_value, cartridge_pct)
        self._keep_first_buy_hold(read.tick_exit, at_entry=False)
        terms = self._first_buy_terms(read, cartridge_pct)
        if not read.refusal:
            if self._first_buy_line_is_new(FIRST_BUY_CLEARED, ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FIRST BUY READ CLEARED: zone timing reads price slipping, "
                        f"{self._zone_vote_text(read.timing)}. BB OK "
                        f"(pos={read.bb_pos:.2f}, dist={read.dist_down:.0%}). {terms}"
                    ),
                )
            return True
        if ticker.last and ticker.last > 0:
            self.stats.position_value = current_value
        self._last_gate_state.update(fold_armed=False, fold_blockers=[read.tick_exit])
        if self._first_buy_line_is_new(read.tick_exit, ticker.last):
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"{read.refusal} {terms}",
            )
        self._emit_gate_decision_at_quiet_tick(read.tick_exit)
        return False

    async def _tick_initial_entry(
        self, ticker: Any, symbol: str, current_value: float, cartridge_pct: float
    ) -> str:
        """Decide and place the structural entry buy for an empty position, and
        answer the gate-record exit of a tick that sent nothing."""
        read = await self._first_buy_read(ticker, symbol, current_value, cartridge_pct)
        terms = self._first_buy_terms(read, cartridge_pct)
        if read.standing:
            if self._first_buy_line_is_new(read.tick_exit, ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"{read.refusal} {terms}",
                )
            return read.tick_exit

        try:
            _fresh_bal = await self._get_balance(self.config.target_asset)
            _fresh_units = float(_fresh_bal.free or 0)
        except Exception as _fb_exc:
            _fresh_units = None
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"INITIAL ENTRY: fresh balance fetch raised "
                    f"({type(_fb_exc).__name__}: {_fb_exc}). "
                    f"Falling back to internal state. If phantom-"
                    f"buy appears, check exchange UI directly."
                ),
            )

        from ..gate_vocabulary import (
            FIRST_BUY_CLAIMS_UNREAD,
            FIRST_BUY_GUARD_A,
            FIRST_BUY_GUARD_B,
            FIRST_BUY_OVER_ALLOCATION,
            FIRST_BUY_POSITION_CEILING,
            FIRST_BUY_WALLET_SHORT,
            FIRST_BUY_WALLET_UNREAD,
        )

        if _fresh_units is not None:
            _qrate = float(self._quote_to_usd or 1.0)
            _attributed_units = sum(
                float(lot.get("units", 0) or 0) for lot in self._main_lots
            )
            _fresh_units_eff = _attributed_units
            _fresh_usd = priced_usd(_attributed_units, ticker.last, _qrate)

            if self._current_holdings > 0 and _fresh_units_eff == 0:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"INITIAL ENTRY BLOCKED (Phase-B guard a): "
                        f"attributed units 0 but saved state "
                        f"holds {self._current_holdings:.6f} "
                        f"units "
                        f"(~${priced_usd(self._current_holdings, ticker.last, _qrate):.2f}). "
                        f"Refusing buy on top of existing position. "
                        f"Clear saved state manually before restart."
                    ),
                )
                return FIRST_BUY_GUARD_A

            _value_threshold = max(
                self._target_balance * 0.25, max(self._target_balance * 0.01, 1.0)
            )
            if _fresh_usd >= _value_threshold:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"INITIAL ENTRY BLOCKED (Phase-B guard b): "
                        f"fresh USD value ${_fresh_usd:.2f} "
                        f"({_fresh_units_eff:.6f} {self.config.target_asset} "
                        f"@ ${ticker.last:.8f}) ≥ threshold "
                        f"${_value_threshold:.2f}. Not empty — let "
                        f"the regular scrum/fold cycle handle this "
                        f"position instead of initial entry."
                    ),
                )
                return FIRST_BUY_GUARD_B

            if getattr(self.config, "position_ceiling_enabled", False):
                try:
                    _smart_mult = ceiling_multiple(self.config)
                    _smart_mult = max(
                        CEILING_MULTIPLE_MIN, min(CEILING_MULTIPLE_MAX, _smart_mult)
                    )
                    _smart_ceiling_usd = self._anchor_target_balance * _smart_mult
                    _prospective = _fresh_usd + self._target_balance
                    if _prospective > _smart_ceiling_usd:
                        self._bus.emit(
                            "bot.log",
                            bot_id=self.bot_id,
                            message=(
                                f"INITIAL ENTRY BLOCKED "
                                f"(Position Ceiling): prospective "
                                f"position ${_prospective:.2f} "
                                f"(existing ${_fresh_usd:.2f} + "
                                f"buy ${self._target_balance:.2f}) "
                                f"would exceed Position Ceiling "
                                f"${_smart_ceiling_usd:.2f} "
                                f"(anchor "
                                f"${self._anchor_target_balance:.2f} "
                                f"× Ceiling Multiple {_smart_mult:.1f}x). "
                                f"Refusing buy."
                            ),
                        )
                        return FIRST_BUY_POSITION_CEILING
                except (TypeError, ValueError, AttributeError) as _sup:
                    logger.debug(
                        "suppressed in %s: %s: %s",
                        "tick",
                        type(_sup).__name__,
                        _sup,
                    )

        try:
            _quote_bal = await self._get_balance(self.config.base_currency)
            _quote_free_raw = float(_quote_bal.free or 0)
        except Exception as _qb_exc:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"INITIAL ENTRY BLOCKED: quote-currency balance "
                    f"fetch raised ({_qb_exc}). Retrying next tick."
                ),
            )
            return FIRST_BUY_WALLET_UNREAD

        _sibling_claims = self._sum_sibling_base_currency_claims()
        if _sibling_claims is None:
            self._underfunded_log_counter = (
                getattr(self, "_underfunded_log_counter", 0) + 1
            )
            if self._underfunded_log_counter % 60 == 1:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"INITIAL ENTRY BLOCKED: what the other bots have "
                        f"claimed of the {self.config.base_currency} pool "
                        f"could not be read in full, so the free balance "
                        f"cannot be trusted. Refusing to buy rather than "
                        f"spend {self.config.base_currency} another bot has "
                        f"already claimed. Retrying next tick."
                    ),
                )
            return FIRST_BUY_CLAIMS_UNREAD

        _quote_free = _quote_free_raw - _sibling_claims
        if _quote_free < 0:
            self._underfunded_log_counter = (
                getattr(self, "_underfunded_log_counter", 0) + 1
            )
            if self._underfunded_log_counter % 60 == 1:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"INITIAL ENTRY BLOCKED (over-allocation): "
                        f"raw {self.config.base_currency} free "
                        f"${_quote_free_raw:.2f} − sibling claims "
                        f"${_sibling_claims:.2f} = "
                        f"${_quote_free:.2f} (negative). Operator has "
                        f"over-allocated capital across bots on this "
                        f"exchange. Refusing to fire until allocations "
                        f"are rebalanced. Reduce another bot's "
                        f"target_balance OR add base-currency funds OR "
                        f"pause a sibling bot to release its claim."
                    ),
                )
            return FIRST_BUY_OVER_ALLOCATION

        buy_cost = max(0.0, -target_delta_usd(current_value, self._target_balance))
        fee_pct = self._fee_pct_read() or 0.0
        if spend_leaving_held_usd(buy_cost, _quote_free, fee_pct) < buy_cost:
            self._underfunded_log_counter = (
                getattr(self, "_underfunded_log_counter", 0) + 1
            )
            if self._underfunded_log_counter % 60 == 1:
                _have_str = (
                    f"${_quote_free:.2f} after sibling claims "
                    f"${_sibling_claims:.2f} (raw ${_quote_free_raw:.2f})"
                    if _sibling_claims > 0
                    else f"${_quote_free:.2f}"
                )
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"INITIAL ENTRY BLOCKED: insufficient "
                        f"{self.config.base_currency} — have "
                        f"{_have_str}, need "
                        f"${buy_cost * (1.0 + fee_pct / 100.0):.2f}, the "
                        f"${buy_cost:.2f} Target Delta and its {fee_pct:g}% fee. "
                        f"({self.config.target_asset} position: "
                        f"{self._current_holdings:.6f} @ "
                        f"${ticker.last:.8f} = "
                        f"${current_value:.2f})"
                    ),
                )
            return FIRST_BUY_WALLET_SHORT
        self._underfunded_log_counter = 0

        if read.refusal:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"{read.refusal} {terms} [{self.config.base_currency}: "
                    f"${_quote_free:.2f} · {self.config.target_asset}: "
                    f"{self._current_holdings:.6f} = ${current_value:.2f}]"
                ),
            )
            return read.tick_exit

        self._first_buy_held_exit = FIRST_BUY_CLEARED
        price = ticker.last
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"INITIAL ENTRY: zone timing reads price slipping — "
            f"BB OK, bb_pos={read.bb_pos:.2f}, "
            f"dist_down={read.dist_down:.0%}, "
            f"{self._zone_vote_text(read.timing)}. "
            f"{terms} Acquiring the Target Delta ${buy_cost:.2f} of "
            f"{self.config.target_asset} @ ${price:.8f}",
        )
        entry_fill = await self._execute_buy(
            buy_cost,
            price,
            read.summary,
            trace_context={
                "path": "zero_balance_initial_entry",
                "bb_pos": f"{read.bb_pos:.3f}",
                "dist_down": f"{read.dist_down:.1%}",
                "gate_current_value": f"${current_value:.6f}",
                "gate_threshold": f"${self._target_balance * 0.01:.6f}",
            },
            booker="_book_entry_fill",
            booking={"buy_cost": float(buy_cost), "intended": float(price)},
            decision=ENTRY_BUY,
            watch=self.order_watch(ticker),
        )
        if entry_fill is not None and entry_fill > 0:
            return ""
        if self._refusal_is_new("initial_entry_refused", price):
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"INITIAL ENTRY ABORTED: buy failed at "
                    f"${price:.8f}; no main_lots entry added. "
                    f"Bot will retry on next tick if gates "
                    f"still pass."
                ),
            )
        return ENTRY_NO_FILL_EXIT

    async def _book_entry_fill(
        self,
        units: float,
        fill_price: float,
        asked: float,
        _first: bool,
        *,
        buy_cost: float,
        intended: float,
    ) -> None:
        """Book one settled piece of an initial entry as a lot at ``fill_price``, and
        announce it as an ``ENTRY`` fill priced at its share of ``buy_cost``.
        """
        entry_fill = fill_price
        bought_units = float(units)
        _share_filled = min(1.0, bought_units / asked) if asked > 0 else 1.0
        self._main_lots.append(
            {
                "units": bought_units,
                "initial_buy_price": entry_fill,
                "read_price": intended,
            }
        )
        _entry_usd = priced_usd(self._current_holdings, entry_fill)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"INITIAL ENTRY COMPLETE: position=${_entry_usd:.2f} "
                f"vs target=${self._target_balance:.2f}. "
                f"(forensic: {self._current_holdings:.6f} "
                f"{self.config.target_asset} filled @ ${entry_fill:.8f}, "
                f"intended ${intended:.8f})"
            ),
        )
        if not self._first_buy_made:
            self._last_trade_side = "FOLD"
            self._last_trade_price = entry_fill
            self._reset_opposing_hysteresis_after_fill()
        self._emit_voting_panel_snapshot_at_fire(side="BUY", trade_action="ENTRY")
        self._emit_gate_decision_at_fire(side="BUY", trade_action="ENTRY")
        self._announce_fill(
            kind="ENTRY",
            side=FILL_BUY,
            units=bought_units,
            price=entry_fill,
            usd=float(buy_cost) * _share_filled,
            profit=0.0,
            operator_initiated=False,
            fee=self._fill_fee_fields(entry_fill),
            spent_event_ids=(),
            opened_event_ids=self._take_opened_stack_events(),
        )

    def _tick_target_ramp(self, upper: bool, lower: bool) -> bool:
        """Set ``_scrum_target_mode`` to ``zone_ramp_mode`` of the ``upper`` or ``lower`` zone; True when it reads ``RAMP_FIRE``."""
        from .target_ramp import zone_ramp_mode

        mode = zone_ramp_mode(upper or lower, self._cartridge_reached)
        if upper or lower:
            self._scrum_target_side = "upper" if upper else "lower"
        if mode != self._scrum_target_mode:
            tolerance = f"{float(self.config.bb_tolerance_pct):g}% of price"
            why = {
                RAMP_FIRE: (
                    f"price is within {tolerance} of the {self._scrum_target_side} "
                    f"band, on the Target Delta's side"
                ),
                RAMP_TRACK: (
                    f"the Target Delta is at or past Max Cartridge Size and price "
                    f"is not within {tolerance} of its band"
                ),
                RAMP_SEARCH: (
                    f"price is not within {tolerance} of the band on the Target "
                    f"Delta's side, and the Target Delta is under Max Cartridge Size"
                ),
            }[mode]
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"TARGET: {self._scrum_target_mode.upper()}→{mode.upper()} — "
                    f"{why}."
                ),
            )
        self._scrum_target_mode = mode
        return mode == RAMP_FIRE

    def _tick_bullseye_notices(self, band: Any, candles: list, ticker: Any) -> None:
        """Log each ``band_touch`` on the panel's ``band``, which ``zone_side_boost`` reads as the band edge."""
        from ..vote_boost import FOLD_SIDE, SCRUM_SIDE, band_touch

        if not self.config.bb_bullseye_check or band is None or not candles:
            return
        for side, edge, name in (
            (SCRUM_SIDE, band.upper, "UPPER"),
            (FOLD_SIDE, band.lower, "LOWER"),
        ):
            touch = band_touch(band, side, candles[-1].high, candles[-1].low)
            if touch and self._refusal_is_new(
                f"state_bullseye_{name.lower()}_{touch}", ticker.last
            ):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"BULLSEYE {name} ({touch}): close ${band.close:.8f} at BB "
                        f"{name.lower()} ${edge:.8f}. BB Proximity reads it as the "
                        f"band edge."
                    ),
                )

    async def _tick_execute_scrum(
        self,
        ticker: Any,
        summary: Any,
        bb_result: Any,
        delta: float,
        delta_pct: float,
        current_value: float,
        bb_pos: float,
        eff_direction: Any,
        eff_confidence: float,
        _eff_conf_floor: float,
        position_boost: float,
        _scrum_chain_result: Any,
    ) -> None:
        """Sell ``_sale_room_units`` at ``ticker.last`` as one sale that re-zeroes the Target Delta and opens no Stack Tranche."""
        from .sizing import units_above_target

        price = float(ticker.last)
        scrum_asset = units_above_target(
            self._current_holdings,
            self._target_balance,
            price,
            float(self._quote_to_usd or 1.0),
        )
        try:
            self._emit_trade_fire_snapshot(
                "scrum",
                summary,
                float(ticker.last),
                decision_extra={
                    "delta": round(float(delta), 6),
                    "scrum_asset": round(float(scrum_asset), 8),
                    "overrides_applied": list(
                        getattr(_scrum_chain_result, "overrides_applied", []) or []
                    ),
                },
            )
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)

        resting = self._resting_units_under(price)
        unrested = self._sale_room_units(price)
        if resting > 0.0 and unrested <= 0.0:
            if self._refusal_is_new("scrum_rungs_resting", ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SCRUM RESTING: sales resting at or under "
                        f"${price:.8f} hold {resting:.8f} units against the "
                        f"{scrum_asset:.8f} units above the Target. No sale is "
                        f"added; a fill or a cancel moves them."
                    ),
                )
            return

        _scrum_skipped_below_min = False
        try:
            _qrate_for_cost = float(self._quote_to_usd or 1.0)
            _scrum_notional_usd = priced_usd(
                unrested, float(ticker.last), _qrate_for_cost
            )
            _rules_sc = await self._get_market_rules(self.config.symbol)
            _min_amt_sc = _rules_sc.min_amount
            _min_cost_sc = _rules_sc.min_cost
            _below_min_cost_sc = (
                _min_cost_sc is not None and _scrum_notional_usd < _min_cost_sc
            )
            _below_min_amt_sc = _min_amt_sc is not None and _scrum_notional_usd < (
                _min_amt_sc * float(ticker.last)
            )
            if _below_min_cost_sc or _below_min_amt_sc:
                _scrum_skipped_below_min = True
                import time as _t_sc

                _now_ts = _t_sc.time()
                if (_now_ts - self._below_min_scrum_log_ts) >= 300.0:
                    self._below_min_scrum_log_ts = _now_ts
                    _reason_parts = []
                    if _below_min_cost_sc:
                        _reason_parts.append(
                            f"notional ${_scrum_notional_usd:.4f} < "
                            f"min_cost ${_min_cost_sc:.2f}"
                        )
                    if _below_min_amt_sc:
                        _reason_parts.append(
                            f"amount {unrested:.8f} < min_amount {_min_amt_sc:.8f}"
                        )
                    _rested_note = (
                        f" {resting:.8f} of them already rest in sales at or "
                        f"under this price, so {unrested:.8f} remain to sell."
                        if resting > 0.0
                        else ""
                    )
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"SCRUM HELD (below min trade size): "
                            f"Target Delta ${abs(delta):.4f} = "
                            f"{scrum_asset:.8f} units × "
                            f"${float(ticker.last):.8f}.{_rested_note} "
                            f"{self.config.symbol} blockers: "
                            f"{'; '.join(_reason_parts)}. "
                            f"Bot intentionally idle until "
                            f"conditions allow a tradeable "
                            f"size. (Throttled: next emit "
                            f"~5 min.)"
                        ),
                    )
        except Exception as _mc_exc:
            logger.debug(
                "Bot %s SCRUM min_cost pre-check raised: %s "
                "(falling through to normal _execute_sell)",
                self.bot_id,
                _mc_exc,
            )

        if _scrum_skipped_below_min:
            sell_fill = None
        elif not await self._clear_room_for_sale(price, unrested):
            if self._refusal_is_new("scrum_cancel_refused", ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SCRUM HELD (cancel refused): a resting sale whose fill "
                        f"after this sale of {unrested:.8f} units would take the "
                        f"held units below the Target could not be cancelled. "
                        f"Nothing is sold until the next read books what the "
                        f"venue reports."
                    ),
                )
            return
        else:
            sell_fill = await self._execute_sell(
                unrested,
                ticker.last,
                summary,
                label="SCRUM",
                decision=EXCESS_SALE,
                watch=self.order_watch(ticker),
                booker="_book_scrum_fill",
                booking={
                    "scrum_asset": float(unrested),
                    "current_value": float(current_value),
                    "delta_pct": float(delta_pct),
                    "direction": str(eff_direction.name),
                    "confidence": float(eff_confidence),
                    "conf_floor": float(_eff_conf_floor),
                    "position_boost": float(position_boost),
                    "bb_pos": float(bb_pos),
                    "bb_lower": float(getattr(bb_result, "lower", 0.0) or 0.0),
                    "bb_upper": float(getattr(bb_result, "upper", 0.0) or 0.0),
                },
            )
        if sell_fill is None or sell_fill <= 0:
            if not _scrum_skipped_below_min and self._refusal_is_new(
                "scrum_sell_refused", ticker.last
            ):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SCRUM ABORTED: sell failed for "
                        f"{unrested:.6f} units @ ${ticker.last:.8f}. "
                        f"No tranches queued; main_lots unchanged; "
                        f"no fold profit claimed. Retry next tick."
                    ),
                )

    async def _book_scrum_fill(
        self,
        units: float,
        fill_price: float,
        _asked: float,
        _first: bool,
        *,
        scrum_asset: float,
        current_value: float,
        delta_pct: float,
        direction: str,
        confidence: float,
        conf_floor: float,
        position_boost: float,
        bb_pos: float,
        bb_lower: float,
        bb_upper: float,
    ) -> None:
        """Queue one settled piece of a scrum sale as fold tranches and announce it as a
        ``SCRUM`` fill.

        ``_execute_sell`` calls it inside the re-reads and ``_reconcile_resting_orders``
        for each later piece.
        """
        sell_fill = fill_price
        _sold_units = float(units)
        _rung_events = self._spend_rungs_by_sale(_sold_units, sell_fill)
        # _settled_sale_proceeds nets the venue's reported fee out
        # of the gross _sold_units * sell_fill.
        scrum_usd = self._settled_sale_proceeds(_sold_units, sell_fill, label="SCRUM")

        if self._fold_cycle_cap_consumed > 1e-9:
            _prev_cap_consumed = self._fold_cycle_cap_consumed
            self._fold_cycle_cap_consumed = 0.0
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD CYCLE RESET (SCRUM fired): "
                    f"Target Delta swung positive, sell "
                    f"event ends fold cycle. Growth Rate "
                    f"Cap consumed ${_prev_cap_consumed:.4f} "
                    f"this cycle — reset to $0.00. Next "
                    f"fold burst gets fresh cap budget."
                ),
            )

        _scrum_routed_total = self._route_scrum_proceeds_via_wires(
            scrum_usd=scrum_usd,
            sold_units=_sold_units,
            sell_fill=sell_fill,
            label="scrum",
        )
        _scrum_wire_share = routed_share_pct(scrum_usd, _scrum_routed_total)

        scrum_usd = scrum_usd - _scrum_routed_total

        self._main_lots.sort(key=lambda l: l["initial_buy_price"], reverse=True)
        _tranche_count_before = len(self._fold_tranches)
        _scrum_event_ts = time.time()
        _scrum_records, _scrum_unqueued = fold_tranche_records(
            self._main_lots,
            sell_fill,
            _sold_units,
            scrum_usd,
            opposing_event_id("SCRUM", _scrum_event_ts),
            _scrum_event_ts,
            _scrum_wire_share,
        )
        self._fold_tranches.extend(_scrum_records)
        self._tranches_created_lifetime += len(_scrum_records)
        _first_new_tranche = _scrum_records[0] if _scrum_records else None
        if _scrum_unqueued > 1e-12:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD ALIGNMENT SHORT: this SCRUM sold "
                    f"{_sold_units:.8f} units and the lot book covered "
                    f"only {_sold_units - _scrum_unqueued:.8f}. "
                    f"{_scrum_unqueued:.8f} units are queued against no "
                    f"tranche and will not be bought back."
                ),
            )

        # _bound_new_fold_tranches merges and replaces the tranche
        # object, so _first_new_tranche is re-read from the list.
        if self._bound_new_fold_tranches(_tranche_count_before):
            _first_new_tranche = self._fold_tranches[_tranche_count_before]
        self._mark_shadow_rows(_tranche_count_before)

        if (
            _first_new_tranche is not None
            and _tranche_count_before == 0
            and self._pending_wire_credits > 0
        ):
            self._absorb_pending_wire_credits_into(_first_new_tranche)

        self._top_up_remnant_fold_tranches(_tranche_count_before, bb_lower, bb_upper)
        self._combine_fold_tranches_within_distance()

        # Ordered after the top-up because wire USD carries no units.
        self._land_pending_wire_credits()

        self._fold_queue_usd = sum(t["usd"] for t in self._fold_tranches)
        self._fold_queue_ref_price = sell_fill

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"SCRUM: Target=${self._target_balance:.2f}, "
            f"Value=${current_value:.2f} (+{delta_pct:.1f}%), "
            f"sold {_sold_units:.6f} of {scrum_asset:.6f} asked "
            f"(${scrum_usd:.4f}) on "
            f"{direction} (conf={confidence:.2f}"
            f"≥floor {conf_floor:.2f}, "
            f"pos_skew={position_boost:+.2f}, bb={bb_pos:.0%}). "
            f"Fill=${sell_fill:.8f}, queued ${scrum_usd:.4f} for fold.",
        )
        self._emit_voting_panel_snapshot_at_fire(side="SELL", trade_action="SCRUM")
        self._emit_gate_decision_at_fire(side="SELL", trade_action="SCRUM")
        try:
            _avg_entry_for_pnl = 0.0
            if self._main_lots:
                _tu = sum(float(l.get("units", 0) or 0) for l in self._main_lots)
                if _tu > 0:
                    _avg_entry_for_pnl = (
                        sum(
                            float(l.get("units", 0) or 0)
                            * float(l.get("initial_buy_price", 0) or 0)
                            for l in self._main_lots
                        )
                        / _tu
                    )
            _pct_vs_entry = 0.0
            if _avg_entry_for_pnl > 0:
                _pct_vs_entry = (
                    (sell_fill - _avg_entry_for_pnl) / _avg_entry_for_pnl * 100.0
                )
            self._bus.emit(
                "pnl.event",
                bot_id=self.bot_id,
                data={
                    "kind": "SCRUM",
                    "asset": self.config.target_asset,
                    "symbol": self.config.symbol,
                    "units": float(_sold_units),
                    "fill_price": float(sell_fill),
                    "usd_captured": float(scrum_usd) * float(self._quote_to_usd or 1.0),
                    "avg_entry": float(_avg_entry_for_pnl),
                    "pct_vs_avg_entry": float(_pct_vs_entry),
                },
            )
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)
        _scrum_usd_true = float(scrum_usd) * float(self._quote_to_usd or 1.0)
        self.stats.total_scrummed_usd += _scrum_usd_true
        self.note_scrum_retention_usd(_scrum_usd_true)
        self._last_trade_side = "SCRUM"
        self._reset_opposing_hysteresis_after_fill()

        self._scrum_target_mode = "search"
        self._scrum_target_side = None
        self._last_trade_price = sell_fill
        from .sizing import record_event_ids

        self._announce_fill(
            kind="SCRUM",
            side=FILL_SELL,
            units=_sold_units,
            price=sell_fill,
            usd=scrum_usd,
            profit=0.0,
            operator_initiated=False,
            fee=self._fill_fee_fields(sell_fill),
            spent_event_ids=_rung_events,
            opened_event_ids=record_event_ids(_scrum_records),
        )

    def _tick_fold_diagnostics(
        self,
        ticker: Any,
        bb_pos: float,
        is_bearish: bool,
        fold_ok_midline: bool,
        _bb_below_lower_dt: bool,
        _fold_blockers: list,
        distance: DistanceSettings,
        band: Any,
    ) -> None:
        """Emit the fold-queue diagnostics for this tick's gate outcome, each
        tranche read at ``distance`` and ``band`` through ``tranche_rebuy_price``."""
        try:
            self._fold_diag_tick += 1
            if self._fold_tranches:
                _per_tranche_eligible = len(
                    self._fold_eligible_tranches(ticker.last, distance, band)
                )
                _patent_only_eligible = sum(
                    1
                    for _t in self._fold_tranches
                    if ticker.last
                    <= float(_t.get("initial_buy_price", _t.get("ref", 0)))
                )
                _gate_armed_now = len(_fold_blockers) == 0

                if _per_tranche_eligible > 0 and not _gate_armed_now:
                    # The blocker names, not their rendered numbers: a
                    # confidence moving one decimal is not a new blocker.
                    _blocker_key = "|".join(
                        sorted(one.split("(")[0] for one in _fold_blockers)
                    )
                    if _blocker_key != self._fold_diag_last_blocker_set:
                        self._bus.emit(
                            "bot.log",
                            bot_id=self.bot_id,
                            message=(
                                f"FOLD DIAG blocked: "
                                f"{_per_tranche_eligible} of "
                                f"{len(self._fold_tranches)} tranche(s) "
                                f"eligible at ${ticker.last:.8f}, and the "
                                f"fold gate refused. "
                                f"Blocked by {', '.join(_fold_blockers)}. "
                                f"BB position {bb_pos:.1%}, TA bearish "
                                f"{_yes_no(is_bearish)}, phantom lock clear "
                                f"{_yes_no(fold_ok_midline)}, inside the "
                                f"lower BB Tolerance zone "
                                f"{_yes_no(_bb_below_lower_dt)}. "
                                f"Cycle cap used "
                                f"${self._fold_cycle_cap_consumed:.4f}. "
                                f"Target ${self._target_balance:.4f} from "
                                f"anchor ${self._anchor_target_balance:.4f}, "
                                f"last grown on the "
                                f"{self._target_grow_last_side} side. "
                                f"Profit folding "
                                f"{_yes_no(self.config.profit_folding_active)}."
                            ),
                        )
                        self._fold_diag_last_blocker_set = _blocker_key

                if self._fold_diag_tick % 100 == 0:
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"FOLD DIAG state (tick "
                            f"{self._fold_diag_tick}): "
                            f"{len(self._fold_tranches)} tranche(s) queued, "
                            f"{_per_tranche_eligible} eligible, "
                            f"{_patent_only_eligible} eligible on the "
                            f"patent gate alone. "
                            f"Price ${ticker.last:.8f}, BB position "
                            f"{bb_pos:.1%}, TA bearish "
                            f"{_yes_no(is_bearish)}. "
                            f"Cycle cap used "
                            f"${self._fold_cycle_cap_consumed:.4f}. "
                            f"Target ${self._target_balance:.4f} from "
                            f"anchor ${self._anchor_target_balance:.4f}, "
                            f"last grown on the "
                            f"{self._target_grow_last_side} side. "
                            f"{self._tranches_created_lifetime} created and "
                            f"{self._tranches_closed_lifetime} closed for "
                            f"the life of this bot."
                        ),
                    )

                if _per_tranche_eligible == 0 and self._fold_diag_tick % 500 == 0:
                    _lowest = min(
                        self._fold_tranches, key=lambda _t: float(_t.get("ref", 0))
                    )
                    _min_ref = float(_lowest.get("ref", 0))
                    _otd_diag = distance.distance_at_band(band)
                    _activation = tranche_rebuy_price(_lowest, distance, band)
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"FOLD DIAG waiting: "
                            f"{len(self._fold_tranches)} tranche(s) queued "
                            f"and none eligible at "
                            f"${ticker.last:.8f}. "
                            f"Lowest tranche reference ${_min_ref:.8f}. "
                            f"The {_otd_diag:.2f}% opposing-trade-distance "
                            f"gate opens the fold at or below "
                            f"${_activation:.8f}, a further "
                            f"{max(0.0, (ticker.last / _activation - 1.0) * 100.0):.2f}% "
                            f"fall."
                            if _activation > 0
                            else f"FOLD DIAG waiting: "
                            f"{len(self._fold_tranches)} tranche(s) queued "
                            f"and none eligible at ${ticker.last:.8f}. "
                            f"Lowest tranche reference ${_min_ref:.8f}."
                        ),
                    )
        except Exception as _diag_exc:
            logger.debug("FOLD DIAG emission failed: %s", _diag_exc)

    async def _tick_execute_fold(
        self,
        ticker: Any,
        summary: Any,
        delta: float,
        distance: DistanceSettings,
        band: Any,
        _fold_chain_result: Any,
    ) -> bool:
        """Rebuy the tranches ``_fold_eligible_tranches`` names at ``distance`` and
        ``band``, or ``_tick_calibrating_fold`` with none queued; True means the tick must stop.
        """
        if not self._fold_tranches:
            return await self._tick_calibrating_fold(ticker, summary, delta)
        _otd_factor = fold_rebuy_factor_from_pct(distance.distance_at_band(band))
        try:
            self._emit_trade_fire_snapshot(
                "fold",
                summary,
                float(ticker.last),
                decision_extra={
                    "delta": round(float(delta), 6),
                    "n_fold_tranches": len(self._fold_tranches or []),
                    "overrides_applied": list(
                        getattr(_fold_chain_result, "overrides_applied", []) or []
                    ),
                },
            )
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)
        self._drop_malformed_fold_tranches()
        _ask = float(getattr(ticker, "ask", 0.0) or ticker.last)
        _eligible = [
            one
            for one in self._fold_eligible_tranches(ticker.last, distance, band)
            if not tranche_short_at_fill(one, distance, _ask)
        ]
        _repeated = repeated_fold_decision(_eligible, self._unanswered_sends(SIDE_BUY))
        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD DIAG passed: the fold gate cleared at "
                    f"${ticker.last:.8f}. "
                    f"{len(_eligible)} of {len(self._fold_tranches)} "
                    f"tranche(s) eligible. "
                    f"Cycle cap used "
                    f"${self._fold_cycle_cap_consumed:.4f}. "
                    f"Profit folding "
                    f"{_yes_no(self.config.profit_folding_active)}."
                ),
            )
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)
        _excluded = 0
        _partial_count = 0
        _taper = 0.0
        _fold_plan: list[tuple[dict, float, float]] = []
        if _eligible:
            # cycle_growth_cap_usd is the bound _plan_fold_consumption
            # applies; _max_growth_pct only feeds the emit below.
            _max_growth_pct = float(target_growth_pct(self.config))
            _cycle_cap_usd = self.cycle_growth_cap_usd
            # _cycle_open_target only feeds the emit below.
            _cycle_open_target = max(
                0.0,
                float(self._target_balance) - float(self._fold_cycle_cap_consumed),
            )
            _cap_remaining_for_queue = fold_cap_remaining_usd(
                _cycle_cap_usd, self._fold_cycle_cap_consumed
            )
            _elig_sorted = sorted(
                _eligible,
                key=lambda _t: -float(_t.get("initial_buy_price", _t.get("ref", 0))),
            )
            _fold_plan, _elig_capped, _partial_count = self._plan_fold_consumption(
                _elig_sorted,
                _cap_remaining_for_queue / float(self._quote_to_usd or 1.0),
            )
            _running_usd = sum(_take for _, _take, _ in _fold_plan)
            _excluded = len(_eligible) - len(_elig_capped)
            if _excluded > 0 or _partial_count > 0:
                _excluded_usd = (
                    sum(float(t.get("usd", 0) or 0) for t in _eligible) - _running_usd
                )
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD CYCLE-CAP: deploying "
                        f"${_running_usd:.2f} of "
                        f"${(sum(float(t.get('usd',0) or 0) for t in _eligible)):.2f} "
                        f"eligible, bounded by the per-cycle growth "
                        f"cap ${_cycle_cap_usd:.2f} "
                        f"(${_cap_remaining_for_queue:.2f} remaining "
                        f"after ${self._fold_cycle_cap_consumed:.2f} "
                        f"consumed this cycle, "
                        f"{_max_growth_pct}% of cycle-open target "
                        f"${_cycle_open_target:.2f}, "
                        f"anchor ${self._anchor_target_balance:.2f}). "
                        f"{_partial_count} tranche(s) part-consumed "
                        f"— each keeps its remaining balance and "
                        f"stays queued. {_excluded} of "
                        f"{len(_eligible)} left untouched. "
                        f"${_excluded_usd:.2f} stays queued in "
                        f"total for the next TA-validated fold "
                        f"opportunity."
                    ),
                )
            _eligible = _elig_capped
        if _eligible:
            _taper = self.fold_size_taper
            if _taper <= 0.0:
                _ratio = self.ceiling_ratio or 0.0
                _ceiling_pos_usd = priced_usd(
                    self._current_holdings,
                    ticker.last,
                    float(self._quote_to_usd or 1.0),
                )
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD BLOCKED by position ceiling: "
                        f"current ${_ceiling_pos_usd:.2f} "
                        f">= ceiling ${self.position_ceiling_usd:.2f} "
                        f"({_ratio*100:.1f}% of ceiling)."
                    ),
                )
                _eligible = []

        if _eligible:
            _fusd = sum(t["usd"] for t in _eligible)
            sum(t["units"] for t in _eligible)
            buy_cost = fold_spend_usd(_fusd, _taper)
            if _taper < 1.0:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD TAPER: ratio "
                        f"{(self.ceiling_ratio or 0)*100:.1f}% of "
                        f"ceiling → fold sized at {_taper*100:.0f}% "
                        f"of eligible (${_fusd:.4f} → "
                        f"${buy_cost:.4f})."
                    ),
                )

            _fold_skipped_below_min = False
            try:
                _qrate_fc = float(self._quote_to_usd or 1.0)
                _fold_notional_usd = buy_cost * _qrate_fc
                _rules_fc = await self._get_market_rules(self.config.symbol)
                _min_amt_fc = _rules_fc.min_amount
                _min_cost_fc = _rules_fc.min_cost
                _below_min_cost_fc = (
                    _min_cost_fc is not None and _fold_notional_usd < _min_cost_fc
                )
                _below_min_amt_fc = _min_amt_fc is not None and buy_cost < (
                    _min_amt_fc * float(ticker.last)
                )
                if _below_min_cost_fc or _below_min_amt_fc:
                    _fold_skipped_below_min = True
                    import time as _t_fc

                    _now_ts_fc = _t_fc.time()
                    if (_now_ts_fc - self._below_min_fold_log_ts) >= 300.0:
                        self._below_min_fold_log_ts = _now_ts_fc
                        self._bus.emit(
                            "bot.log",
                            bot_id=self.bot_id,
                            message=(
                                f"FOLD HELD (below min trade size): "
                                f"{len(_eligible)} eligible tranche(s) "
                                f"totaling ${_fusd:.4f} (tapered to "
                                f"${buy_cost:.4f}) is below "
                                f"{self.config.symbol} min_cost "
                                f"${_min_cost_fc:.2f}. Bot intentionally "
                                f"holding; tranches stay queued until "
                                f"more accumulate or price moves "
                                f"enough. (Throttled: next emit ~5 min.)"
                            ),
                        )
            except Exception as _mc_fold_exc:
                logger.debug(
                    "Bot %s FOLD min_cost pre-check raised: %s "
                    "(falling through to normal _execute_buy)",
                    self.bot_id,
                    _mc_fold_exc,
                )

            min_ref = min(t["ref"] for t in _eligible)
            pct_cheaper = (1 - ticker.last / min_ref) * 100

            _intended_min_ref = min(t["ref"] for t in _eligible)

            if _fold_skipped_below_min:
                buy_fill = None
            else:
                buy_fill = await self._execute_buy(
                    buy_cost,
                    ticker.last,
                    summary,
                    trace_context={
                        "path": "fold_rebuy",
                        "eligible_tranches": len(_eligible),
                        "min_ref": f"${min_ref:.8f}",
                        "pct_cheaper": f"{pct_cheaper:.2f}%",
                    },
                    booker="_book_fold_fill",
                    booking={
                        "buy_cost": float(buy_cost),
                        "intended": float(ticker.last),
                        "min_ref": float(min_ref),
                        "intended_min_ref": float(_intended_min_ref),
                        "otd_factor": float(_otd_factor),
                        "excluded": int(_excluded),
                        "partial_count": int(_partial_count),
                        "eligible": [dict(t) for t in _eligible],
                        "plan": [
                            {
                                "usd": float(take_usd),
                                "units": float(take_units),
                                EVENT_ID_KEY: str(src.get(EVENT_ID_KEY, "") or ""),
                                "ref": float(src.get("ref", 0.0) or 0.0),
                                "initial_buy_price": float(
                                    src.get("initial_buy_price", 0.0) or 0.0
                                ),
                            }
                            for src, take_usd, take_units in _fold_plan
                        ],
                    },
                    sources=[src for src, _take_usd, _take_units in _fold_plan],
                    decision=_repeated
                    or fold_decision(
                        [src for src, _take_usd, _take_units in _fold_plan]
                    ),
                    watch=self.order_watch(ticker),
                )
            if buy_fill is None or buy_fill <= 0:
                if not _fold_skipped_below_min and self._refusal_is_new(
                    "fold_rebuy_refused", ticker.last
                ):
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"FOLD ABORTED: rebuy failed at "
                            f"${ticker.last:.8f} for "
                            f"{len(_eligible)} eligible tranches. "
                            f"Tranches stay queued; no profit booked; "
                            f"no hedge replenish. Will retry next "
                            f"tick."
                        ),
                    )
                return True

        else:
            _min_ref = min(t["ref"] for t in self._fold_tranches)
            _min_ibp = min(
                t.get("initial_buy_price", t["ref"]) for t in self._fold_tranches
            )
            _binding = (
                "the price it was first bought at"
                if ticker.last > _min_ibp
                else "the price its scrum sold at"
            )
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"HOLD FOLD: TA is bearish and all "
                f"{len(self._fold_tranches)} tranche(s) are gated. "
                f"Price ${ticker.last:.8f} is above {_binding}. "
                f"Lowest sell reference ${_min_ref:.8f}, lowest buy "
                f"price ${_min_ibp:.8f}.",
            )
        return False

    async def _tick_fold_target_delta(
        self,
        ticker: Any,
        summary: Any,
        delta: float,
        distance: DistanceSettings,
        chain_result: Any,
    ) -> bool:
        """Buy the whole Target Delta ``delta`` past the interval of ``distance``, whatever Fold Tranches are queued; True stops the tick."""
        from ..gate_vocabulary import (
            FOLD_AT_CEILING,
            FOLD_NO_DEFICIT,
            FOLD_UNDER_INTERVAL,
        )
        from .sizing import delta_below_interval, scrumming_interval_usd

        if not delta < 0.0:
            self._record_fold_hold(FOLD_NO_DEFICIT)
            return False
        interval_usd = scrumming_interval_usd(
            self._target_balance, distance.interval_pct
        )
        if delta_below_interval(delta, interval_usd):
            self._record_fold_hold(FOLD_UNDER_INTERVAL)
            return False
        taper = self.fold_size_taper
        if not taper > 0.0:
            self._record_fold_hold(FOLD_AT_CEILING)
            return False
        try:
            self._emit_trade_fire_snapshot(
                "fold",
                summary,
                float(ticker.last),
                decision_extra={
                    "delta": round(float(delta), 6),
                    "n_fold_tranches": len(self._fold_tranches or []),
                    "overrides_applied": list(
                        getattr(chain_result, "overrides_applied", []) or []
                    ),
                },
            )
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)
        return await self._tick_calibrating_fold(ticker, summary, delta, taper)

    def _record_fold_hold(self, hold: str) -> None:
        """Write ``hold`` as the fold bank's one blocker on a gate row, for a fold chain that armed and sent no order."""
        from .snapshots import GATE_CHAIN_EXIT

        self._last_gate_state.update(fold_armed=False, fold_blockers=[hold])
        self._emit_gate_decision_at_quiet_tick(GATE_CHAIN_EXIT)

    def _reached_fold_plan(self, ticker: Any) -> list[dict]:
        """A plan entry for each queued Fold Tranche whose ``tranche_rebuy_price`` at ``_last_bb`` reaches ``ticker``, highest ``ref`` first."""
        try:
            distance = self.opposing_distance_settings()
        except DistanceSettingUnreadable:
            return []
        price = float(ticker.last)
        ask = float(getattr(ticker, "ask", 0.0) or price)
        reached = [
            one
            for one in self._fold_eligible_tranches(price, distance, self._last_bb)
            if not tranche_short_at_fill(one, distance, ask)
        ]
        reached.sort(key=lambda one: -(as_finite_float(one.get("ref")) or 0.0))
        return [
            {
                "usd": as_finite_float(one.get("usd")) or 0.0,
                "units": units_at_scrum(one),
                EVENT_ID_KEY: str(one.get(EVENT_ID_KEY, "") or ""),
                "ref": one.get("ref"),
                "initial_buy_price": one.get("initial_buy_price"),
            }
            for one in reached
        ]

    def _pay_reached_tranches(self, plan: list, share: float) -> tuple:
        """Settle ``share`` of each ``plan`` Fold Tranche still queued; answer the dollars, units, event ids and count settled."""
        from .sizing import record_event_ids

        found = self._planned_fold_sources(plan, None)
        settle = [
            (src, float(entry["usd"]) * share, float(entry["units"]) * share)
            for src, entry in zip(found, plan, strict=True)
            if src is not None
        ]
        events = record_event_ids([src for src, _usd, _units in settle])
        removed, _drained = self._settle_fold_plan(settle)
        self._tranches_closed_lifetime += removed
        self._fold_queue_usd = math.fsum(t["usd"] for t in self._fold_tranches)
        if not self._fold_tranches:
            self._fold_queue_ref_price = 0.0
        paid_usd = math.fsum(usd for _src, usd, _units in settle)
        paid_units = math.fsum(units for _src, _usd, units in settle)
        return paid_usd, paid_units, events, len(settle)

    async def _tick_calibrating_fold(
        self, ticker: Any, summary: Any, delta: float, taper: float = 1.0
    ) -> bool:
        """Buy Target Delta ``delta`` times the Position Ceiling ``taper``, whatever Fold Tranches are queued; True means the tick must stop."""
        from ..gate_vocabulary import FOLD_BUY_REFUSED
        from .sizing import CALIBRATING_BUY

        buy_cost = abs(float(delta)) * float(taper)
        booking: dict[str, Any] = {
            "buy_cost": float(buy_cost),
            "intended": float(ticker.last),
        }
        plan = self._reached_fold_plan(ticker)
        if plan:
            booking["plan"] = plan
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"CALIBRATING FOLD: Target Delta ${delta:+.2f}, price is within "
                f"{float(self.config.bb_tolerance_pct):g}% of price of the lower "
                f"band and reads as slipping out. Buying ${buy_cost:.2f}, the "
                f"Target Delta at a Position Ceiling taper of {float(taper):.0%}, "
                f"under every gate the fold chain keeps. It pays the {len(plan)} "
                f"queued Fold Tranche(s) its price reaches; the rest stay queued."
            ),
        )
        buy_fill = await self._execute_buy(
            buy_cost,
            ticker.last,
            summary,
            trace_context={"path": "calibrating_fold", "delta": f"${delta:+.4f}"},
            booker="_book_calibrating_fill",
            booking=booking,
            decision=CALIBRATING_BUY,
            watch=self.order_watch(ticker),
        )
        if buy_fill is not None and buy_fill > 0:
            return False
        if self._refusal_is_new("calibrating_fold_refused", ticker.last):
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"CALIBRATING FOLD ABORTED: the buy of ${buy_cost:.2f} failed at "
                    f"${ticker.last:.8f}. No lot is booked, and the next tick tries "
                    f"again while the gates still pass."
                ),
            )
        self._record_fold_hold(FOLD_BUY_REFUSED)
        return True

    async def _book_calibrating_fill(
        self,
        units: float,
        fill_price: float,
        asked: float,
        _first: bool,
        *,
        buy_cost: float,
        intended: float,
        plan: Optional[list] = None,
    ) -> None:
        """Book an armed fold's settled piece as a lot, settle its share of ``plan``, and grow by its Surplus."""
        from .sizing import ARMED_FOLD_SOURCE, tranche_surplus_usd

        bought_units = float(units)
        share = min(1.0, bought_units / asked) if asked > 0 else 1.0
        spent_usd = float(buy_cost) * share
        self._main_lots.append(
            {
                "units": bought_units,
                "initial_buy_price": fill_price,
                "read_price": intended,
            }
        )
        paid_usd, paid_units, paid_events, paid_count = self._pay_reached_tranches(
            plan or [], share
        )
        growth = None
        if paid_count:
            fee_pct = self._fold_fee_pct(fill_price)
            growth = self._apply_fold_target_growth(
                tranche_surplus_usd(paid_usd, bought_units, fill_price, fee_pct),
                source=ARMED_FOLD_SOURCE,
                units_bought=bought_units,
                units_at_scrum=paid_units,
                fill_price=fill_price,
                fee_pct=fee_pct,
            )
        position_usd = priced_usd(
            self._current_holdings, fill_price, float(self._quote_to_usd or 1.0)
        )
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"CALIBRATING FOLD FILLED: {bought_units:.8f} "
                f"{self.config.target_asset} @ ${fill_price:.8f} (intended "
                f"${intended:.8f}). Position ${position_usd:.2f} against target "
                f"${self._target_balance:.2f}. It paid ${paid_usd:.4f} of "
                f"{paid_count} queued Fold Tranche(s)."
            ),
        )
        self._emit_voting_panel_snapshot_at_fire(side="BUY", trade_action="FOLD")
        self._emit_gate_decision_at_fire(side="BUY", trade_action="FOLD")
        self.stats.total_folded_usd += spent_usd
        self._last_trade_side = "FOLD"
        self._last_trade_price = fill_price
        self._reset_opposing_hysteresis_after_fill()
        self._announce_fill(
            kind="FOLD",
            side=FILL_BUY,
            units=bought_units,
            price=fill_price,
            usd=spent_usd,
            profit=0.0 if growth is None else growth,
            operator_initiated=False,
            fee=self._fill_fee_fields(fill_price),
            spent_event_ids=paid_events,
            opened_event_ids=self._take_opened_stack_events(),
            growth=None if growth is None else growth.record,
        )

    def _planned_fold_sources(self, plan: list, sources: Optional[list]) -> list:
        """The queued tranche each ``plan`` entry settles, None where it left
        ``_fold_tranches``.

        The object in ``sources`` answers while it is still queued, else the tranche
        whose ``EVENT_ID_KEY`` names the entry's, else one carrying its ``ref`` and
        ``initial_buy_price``.
        """
        found: list = []
        for index, entry in enumerate(plan):
            held = (
                sources[index] if sources is not None and index < len(sources) else None
            )
            if held is not None and any(t is held for t in self._fold_tranches):
                found.append(held)
                continue
            wanted = set(str(entry.get(EVENT_ID_KEY, "") or "").split("+")) - {""}
            match = None
            for tranche in self._fold_tranches:
                named = set(str(tranche.get(EVENT_ID_KEY, "") or "").split("+"))
                if wanted and wanted <= named:
                    match = tranche
                    break
                if (
                    not wanted
                    and tranche.get("ref") == entry.get("ref")
                    and tranche.get("initial_buy_price")
                    == entry.get("initial_buy_price")
                ):
                    match = tranche
                    break
            found.append(match)
        return found

    async def _book_fold_fill(
        self,
        units: float,
        fill_price: float,
        asked: float,
        _first: bool,
        *,
        buy_cost: float,
        intended: float,
        min_ref: float,
        intended_min_ref: float,
        otd_factor: float,
        excluded: int,
        partial_count: int,
        eligible: list,
        plan: list,
        sources: Optional[list] = None,
    ) -> None:
        """Book one settled piece of a fold rebuy: a lot per ``eligible`` tranche,
        ``plan`` settled by the share of ``asked`` filled, and the growth
        ``tranche_surplus_usd`` gives of the dollars it settled.

        ``sources`` holds the queued tranche objects the plan named when the order went
        out; ``_planned_fold_sources`` finds each again for a piece that settles later.
        ``_shadow_take`` of the fill leaves the parent's books for a Shadow Tranche, and
        every figure below ``buy_asset`` reads what stays.
        """
        from .sizing import ARMED_FOLD_SOURCE, tranche_surplus_usd

        buy_fill = fill_price
        _shadow_units = self._shadow_take(units, asked, {"eligible": eligible})
        self._book_shadow_take(_shadow_units, buy_fill)
        buy_asset = float(units) - _shadow_units
        _share_filled = min(1.0, float(units) / asked) if asked > 0 else 1.0
        _cost = float(buy_cost) * _share_filled
        asset_at_scrum = sum(units_at_scrum(t) for t in eligible) * _share_filled
        extra_asset = buy_asset - asset_at_scrum
        pct_cheaper = (1 - buy_fill / intended_min_ref) * 100

        _total_elig_units = sum(t["units"] for t in eligible) + 1e-12
        for _t in eligible:
            _share = _t["units"] / _total_elig_units
            self._main_lots.append(
                {
                    "units": buy_asset * _share,
                    "initial_buy_price": _t["initial_buy_price"],
                }
            )

        _found = self._planned_fold_sources(plan, sources)
        _fold_plan = [
            (
                src,
                float(entry["usd"]) * _share_filled,
                float(entry["units"]) * _share_filled,
            )
            for src, entry in zip(_found, plan, strict=True)
            if src is not None
        ]
        accum_profit = tranche_surplus_usd(
            math.fsum(usd for _src, usd, _units in _fold_plan),
            float(units),
            buy_fill,
            self._fold_fee_pct(buy_fill),
        )
        _left_queue = len(plan) - len(_fold_plan)
        from .sizing import record_event_ids

        _spent_events = record_event_ids([src for src, _usd, _units in _fold_plan])
        if _left_queue:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD SETTLED SHORT: {_left_queue} of {len(plan)} planned "
                    f"tranche(s) left the fold queue before this fill landed, so "
                    f"their share settles nothing."
                ),
            )
        _pre_remove = len(self._fold_tranches)
        _removed, _n_spent = self._settle_fold_plan(_fold_plan)
        if _removed > 0:
            self._tranches_closed_lifetime += _removed
        if _removed != _n_spent:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD DEQUEUE MISMATCH: {_n_spent} "
                    f"tranche(s) were drained to nothing but "
                    f"{_removed} left the queue. Likely "
                    f"concurrent mutation — investigate."
                ),
            )
        self._fold_queue_usd = sum(t["usd"] for t in self._fold_tranches)
        if not self._fold_tranches:
            self._fold_queue_ref_price = 0.0

        _new_surplus_usd = max(0.0, accum_profit * float(self._quote_to_usd or 1.0))

        # These three feed only the FOLD DIAG surplus emit;
        # _apply_fold_target_growth reads the cap itself.
        _cap_pct_growth = float(target_growth_pct(self.config))
        _cycle_cap_growth = self.cycle_growth_cap_usd
        _cycle_open_target_d = max(
            0.0,
            float(self._target_balance) - float(self._fold_cycle_cap_consumed),
        )

        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD DIAG surplus: bought at "
                    f"${buy_fill:.8f}, holdings "
                    f"{self._current_holdings:.6f}. "
                    f"Surplus "
                    f"${float(accum_profit):.6f} against target "
                    f"${self._target_balance:.4f} gives new surplus "
                    f"${_new_surplus_usd:+.4f} on standing surplus "
                    f"${self._standing_surplus_usd:.4f}. "
                    f"Cycle budget ${_cycle_cap_growth:.4f}, "
                    f"{_cap_pct_growth}% of the cycle-open target "
                    f"${_cycle_open_target_d:.4f} at anchor "
                    f"${self._anchor_target_balance:.4f}. "
                    f"Profit folding "
                    f"{_yes_no(self.config.profit_folding_active)}."
                ),
            )
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)

        _growth_applied = self._apply_fold_target_growth(
            accum_profit,
            source=ARMED_FOLD_SOURCE,
            units_bought=buy_asset,
            units_at_scrum=asset_at_scrum,
            fill_price=buy_fill,
            fee_pct=self._fold_fee_pct(buy_fill),
        )

        if (
            self.config.hedge_rebalance_active
            and self._hedge_balance_initial > 0
            and self._hedge_bal < self._hedge_balance_initial
            and _growth_applied > 0
        ):
            _prev = self._hedge_bal
            self._hedge_bal = min(
                self._hedge_balance_initial,
                self._hedge_bal + _growth_applied * 0.08,
            )
            _added = self._hedge_bal - _prev
            if _added > 1e-9:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"HEDGE REPLENISH: +${_added:.4f} from compound growth "
                    f"→ reserve now ${self._hedge_bal:.2f} "
                    f"(cap ${self._hedge_balance_initial:.2f})",
                )

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"FOLD: Bought ${_cost:.4f} @ ${buy_fill:.8f} "
            f"(intended ${intended:.8f}, "
            f"{pct_cheaper:.1f}% below min tranche ref ${intended_min_ref:.8f}). "
            f"Accumulated +{extra_asset:.6f} extra asset. "
            f"Surplus: ${accum_profit:.4f}. "
            f"Rebought {_n_spent} tranche(s) whole and "
            f"part-consumed {partial_count}, out of "
            f"{_pre_remove} queued "
            f"(others held by the OTD price gate: needs "
            f"price <= ref x {otd_factor:.4f}"
            + (
                f"; {excluded} more were price-eligible "
                f"but skipped by the per-cycle cap"
                if excluded
                else ""
            )
            + ")",
        )
        self._emit_voting_panel_snapshot_at_fire(side="BUY", trade_action="FOLD")
        self._emit_gate_decision_at_fire(side="BUY", trade_action="FOLD")
        try:
            _pct_token_gain = 0.0
            if asset_at_scrum > 1e-12:
                _pct_token_gain = extra_asset / asset_at_scrum * 100.0
            self._bus.emit(
                "pnl.event",
                bot_id=self.bot_id,
                data={
                    "kind": "FOLD",
                    "asset": self.config.target_asset,
                    "symbol": self.config.symbol,
                    "units_rebought": float(buy_asset),
                    "units_at_scrum_refs": float(asset_at_scrum),
                    "extra_asset": float(extra_asset),
                    "pct_token_gain": float(_pct_token_gain),
                    "fill_price": float(buy_fill),
                    "min_ref": float(min_ref),
                    "pct_cheaper_vs_ref": float(pct_cheaper),
                    "usd_spent": float(_cost) * float(self._quote_to_usd or 1.0),
                    "growth_applied_usd": float(_growth_applied),
                },
            )
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)
        self.stats.total_folded_usd += float(_cost) * float(self._quote_to_usd or 1.0)
        self.reset_swos_cycle()
        self._last_trade_side = "FOLD"
        self._last_trade_price = buy_fill
        self._reset_opposing_hysteresis_after_fill()

        self._offer_dist_set(extra_asset, buy_fill)
        self._announce_fill(
            kind="FOLD",
            side=FILL_BUY,
            units=float(units),
            price=buy_fill,
            usd=_cost,
            profit=_growth_applied,
            operator_initiated=False,
            fee=self._fill_fee_fields(buy_fill),
            spent_event_ids=_spent_events,
            opened_event_ids=self._take_opened_stack_events(),
            growth=_growth_applied.record,
        )

    def _offer_dist_set(self, extra_units: float, fold_price: float) -> None:
        """Hold the ``dist_set`` of ``extra_units`` at ``fold_price`` on ``_offered_dist_set`` for ``_settle_dist_set``."""
        self._offered_dist_set = dist_set(extra_units, fold_price)

    def _settle_dist_set(self) -> None:
        """Queue ``_offered_dist_set`` on ``_dist_sets`` unless ``_fold_piece_laddered`` says the fold's ladder holds it."""
        record, self._offered_dist_set = self._offered_dist_set, None
        laddered, self._fold_piece_laddered = self._fold_piece_laddered, False
        if record is None:
            return
        if laddered:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"DIST: the stack ladder this fold opened already offers its "
                    f"{record[DIST_UNITS_KEY]:.8f} extra units, so no distribution "
                    f"ladders them a second time."
                ),
            )
            return
        self._dist_sets.append(record)

    async def _tick_distribute(
        self, ticker: Any, summary: Any, bb_result: Any, is_bullish: bool
    ) -> None:
        """Sell each set of ``_dist_sets`` at or above its ``dist_floor_price``, and
        re-queue the proceeds for fold."""
        if not self._dist_sets or not is_bullish:
            return
        price = float(ticker.last)
        try:
            otd_pct = self.opposing_trade_distance_pct()
        except DistanceSettingUnreadable as unread:
            self._refuse_unreadable_distance(unread, "DIST", price)
            return
        watch = self.order_watch(ticker)
        if getattr(self.config, "stack_mode", False):
            stopped = await self._ladder_dist_sets(price, summary, watch)
            if stopped or not self._dist_sets:
                return
        clearing = dist_sets_clearing(self._dist_sets, price, otd_pct)
        if not clearing:
            self._hold_dist_sets(price, otd_pct)
            return
        dist_asset = await self._dist_balance_cap(dist_units(clearing))
        dist_asset = min(dist_asset, self._sale_room_units(price))
        if dist_asset > 0 and not await self._clear_room_for_sale(price, dist_asset):
            return
        if dist_asset > 0:
            dist_fill = await self._execute_sell(
                dist_asset,
                ticker.last,
                summary,
                label="DIST",
                decision=DIST_SALE,
                watch=watch,
                booker="_book_dist_fill",
                booking={
                    "dist_asset": float(dist_asset),
                    "intended": float(ticker.last),
                    "bb_lower": float(getattr(bb_result, "lower", 0.0) or 0.0),
                    "bb_upper": float(getattr(bb_result, "upper", 0.0) or 0.0),
                    "fold_price_cap": max(
                        float(one[DIST_FOLD_PRICE_KEY]) for one in clearing
                    ),
                },
            )
            if (dist_fill is None or dist_fill <= 0) and self._refusal_is_new(
                "dist_sell_refused", ticker.last
            ):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"DIST ABORTED: sell failed for "
                        f"{dist_asset:.6f} excess @ ${ticker.last:.8f}. "
                        f"Accumulator kept; no re-fold tranches "
                        f"created. Retry next tick."
                    ),
                )

    async def _ladder_dist_sets(self, price: float, summary: Any, watch: Any) -> bool:
        """Open one ``_open_fold_stack`` ladder per untried set, anchored no
        lower than its fold price, and drop each set a rung now holds. True where
        ``LADDER_STOPPED`` ended the walk, which leaves that set untried."""
        laddered: set[int] = set()
        stopped = False
        for record in list(self._dist_sets):
            if record.get(DIST_LADDER_TRIED_KEY):
                continue
            fold_price = float(record[DIST_FOLD_PRICE_KEY])
            before = len(self._stack_tranches)
            opened = await self._open_fold_stack(
                base_price=max(price, fold_price),
                units=float(record[DIST_UNITS_KEY]),
                origin="dist",
                floor_ref_price=fold_price,
                summary=summary,
                watch=watch,
            )
            if opened == LADDER_STOPPED:
                stopped = True
                break
            appended = self._stack_tranches[before:]
            if opened > len(appended) or any(rung_is_pending(r) for r in appended):
                laddered.add(id(record))
            else:
                record[DIST_LADDER_TRIED_KEY] = True
        self._dist_sets = [one for one in self._dist_sets if id(one) not in laddered]
        return stopped

    def _hold_dist_sets(self, price: float, otd_pct: float) -> None:
        """Log, once per held refusal, the lowest ``dist_floor_price`` among
        ``_dist_sets`` that ``price`` has not reached."""
        if not self._refusal_is_new("dist_floor", price):
            return
        lowest = min(self._dist_sets, key=lambda one: one[DIST_FOLD_PRICE_KEY])
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"DIST HELD (opposing distance): {len(self._dist_sets)} set(s) "
                f"holding {dist_units(self._dist_sets):.8f} extra units wait. "
                f"The lowest may sell at ${dist_floor_price(lowest, otd_pct):.8f}, "
                f"its fold's buy price ${lowest[DIST_FOLD_PRICE_KEY]:.8f} plus the "
                f"{otd_pct:.2f}% opposing trade distance. Price ${price:.8f}."
            ),
        )

    @order_turn
    async def _dist_balance_cap(self, units: float) -> float:
        """``units`` held to the venue's free balance of the base asset, unchanged
        where that balance cannot be read."""
        try:
            balance = await self._get_balance(self.config.symbol.split("/")[0])
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)
            return units
        free = as_finite_float(getattr(balance, "free", None))
        if free is None:
            return units
        return min(units, free)

    async def _book_dist_fill(
        self,
        units: float,
        fill_price: float,
        _asked: float,
        _first: bool,
        *,
        dist_asset: float,
        intended: float,
        bb_lower: float,
        bb_upper: float,
        fold_price_cap: float = 0.0,
    ) -> None:
        """Book one settled piece of a distribution sale, queueing its proceeds for
        re-fold while ``profit_folding_active`` is on, and announce it as a ``DIST``
        fill.

        ``take_off_dist_sets`` takes the sold units off the sets priced at or under
        ``fold_price_cap``. The announced profit is the change in ``_target_balance``
        across this booking.
        """
        _target_before = float(self._target_balance)
        dist_fill = fill_price
        _sold_units = float(units)
        # _settled_sale_proceeds nets the venue's reported
        # fee out of _sold_units * dist_fill.
        dist_usd = self._settled_sale_proceeds(_sold_units, dist_fill, label="DIST")

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"DIST: Sold {_sold_units:.6f} of "
            f"{dist_asset:.6f} asked @ ${dist_fill:.8f} "
            f"(intended ${intended:.8f}) = ${dist_usd:.4f}",
        )
        self._emit_voting_panel_snapshot_at_fire(side="SELL", trade_action="DIST")
        self._emit_gate_decision_at_fire(side="SELL", trade_action="DIST")
        self._last_trade_price = dist_fill

        _venue_rules = await self._get_market_rules(self.config.symbol)
        take_off_dist_sets(
            self._dist_sets,
            _sold_units,
            fold_price_cap,
            float(_venue_rules.smallest_amount or 0.0),
        )

        from .sizing import record_event_ids

        _dist_opened: tuple[str, ...] = ()
        if self.config.profit_folding_active:
            self._main_lots.sort(key=lambda l: l["initial_buy_price"], reverse=True)
            _dist_tranche_count_before = len(self._fold_tranches)
            _dist_event_ts = time.time()
            _dist_records, _dist_unqueued = fold_tranche_records(
                self._main_lots,
                dist_fill,
                _sold_units,
                dist_usd,
                opposing_event_id("DIST", _dist_event_ts),
                _dist_event_ts,
            )
            self._fold_tranches.extend(_dist_records)
            self._tranches_created_lifetime += len(_dist_records)
            _dist_opened = record_event_ids(_dist_records)
            if _dist_unqueued > 1e-12:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD ALIGNMENT SHORT: this DIST sold "
                        f"{_sold_units:.8f} units and the lot "
                        f"book covered only "
                        f"{_sold_units - _dist_unqueued:.8f}. "
                        f"{_dist_unqueued:.8f} units are queued "
                        f"against no tranche and will not be "
                        f"bought back."
                    ),
                )
            self._bound_new_fold_tranches(_dist_tranche_count_before)
            self._top_up_remnant_fold_tranches(
                _dist_tranche_count_before, bb_lower, bb_upper
            )
            self._combine_fold_tranches_within_distance()
            # Ordered after the top-up because wire USD carries no units.
            self._land_pending_wire_credits()
            self._fold_queue_usd = sum(t["usd"] for t in self._fold_tranches)
            self._fold_queue_ref_price = dist_fill
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"DIST proceeds ${dist_usd:.4f} queued for re-fold "
                f"(tranche-provenance preserved, fill=${dist_fill:.8f})",
            )
        self._announce_fill(
            kind="DIST",
            side=FILL_SELL,
            units=_sold_units,
            price=dist_fill,
            usd=dist_usd,
            profit=float(self._target_balance) - _target_before,
            operator_initiated=False,
            fee=self._fill_fee_fields(dist_fill),
            spent_event_ids=(),
            opened_event_ids=_dist_opened,
        )
