"""ScrummingBot compounding-state serialization.

``StateSerializerMixin.export_scrumming_state`` returns a JSON-serializable
dict of cost-basis lots, fold tranches, set-points and counters.
``import_scrumming_state`` restores one, and neither carries the unit
holdings the exchange reports.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from ..bot_container import BotState, as_finite_float
from ..container.config import (
    CEILING_MULTIPLE_MAX,
    CEILING_MULTIPLE_MIN,
    as_whole_count,
    ceiling_multiple,
)
from ..target_bands import EMPTY_POSITION_SHARE, empty_position
from .distribution import dist_sets_from_saved, dist_units
from .shadow import shadow_rows_from_saved
from .target_ramp import RAMP_MODES, RAMP_SEARCH

if TYPE_CHECKING:
    from collections.abc import Callable

    from .sizing import QuoteRate

logger = logging.getLogger("acervator.scrumming")

#: ``BotStats`` fields only this bot's own fills move.
OWN_FILL_STATS = (
    "total_buys",
    "total_sells",
    "last_trade_time",
    "total_scrummed_usd",
    "total_folded_usd",
)


def admitted_counter(stored: Any, field: str, bot_id: Any) -> int:
    """Return one stored lifetime counter as a whole count, or zero.

    ``as_whole_count`` is the one admission every lifetime counter in
    ``export_scrumming_state`` and ``import_scrumming_state`` reads: a stored
    flag, a text number, a not-a-number, an endless number and a whole number
    too large for a float each answer zero, raise nothing, and name ``field``
    and ``bot_id`` in the log.
    """
    counted = as_whole_count(stored)
    if counted is None:
        logger.warning(
            "Bot %s stored an unusable %s (%s); it reads as 0",
            bot_id,
            field,
            type(stored).__name__,
        )
        return 0
    return counted


def first_buy_restore_line(made: bool, from_save: bool) -> str:
    """The ``bot.log`` text for ``made``, decided by the saved flag when ``from_save``, else by
    ``_shows_past_trading``."""
    if from_save:
        ground = "the saved record says so"
    elif made:
        ground = (
            "the record saves no first-buy field, and a fill, a tranche or a holding "
            "of this bot's shows past trading"
        )
    else:
        ground = (
            f"the record saves no first-buy field, and shows no fill, no tranche and "
            f"no holding of {EMPTY_POSITION_SHARE:.0%} of target with a weight above zero"
        )
    if made:
        return f"FIRST BUY MADE on restore: {ground}."
    return (
        f"FIRST BUY OWED on restore: {ground}. Its hedge top-up and fold wait "
        f"for one read."
    )


#: The ``opposing_event_id`` labels a Scrum's Fold Tranches carry.
SCRUM_EVENT_LABELS = ("SCRUM", "MANUAL_SCRUM")


def saved_records(saved: dict, key: str) -> list:
    """The dict records ``saved`` lists under ``key``, none where it lists none."""
    held = saved.get(key)
    return (
        [one for one in held if isinstance(one, dict)] if isinstance(held, list) else []
    )


def event_label(record: dict) -> str:
    """The trade label before the ``:`` of ``record``'s ``EVENT_ID_KEY``, empty where it holds none."""
    from .sizing import EVENT_ID_KEY

    event = record.get(EVENT_ID_KEY)
    return event.split(":", 1)[0] if isinstance(event, str) and ":" in event else ""


def later_fill_at(saved: dict, price: float) -> str:
    """The hedge, DIST sale or detonation ``saved`` shows filling at ``price``, empty where it shows none."""
    lots = saved_records(saved, "main_lots")
    if any(
        lot.get("auto_detonated_reset")
        and as_finite_float(lot.get("initial_buy_price")) == price
        for lot in lots
    ):
        return "detonation"
    if any(
        event_label(one) == "DIST" and as_finite_float(one.get("ref")) == price
        for one in saved_records(saved, "fold_tranches")
    ):
        return "DIST sale"
    if (as_whole_count(saved.get("hedge_trades")) or 0) > 0 and any(
        set(lot) == {"units", "initial_buy_price"}
        and as_finite_float(lot.get("initial_buy_price")) == price
        for lot in lots
    ):
        return "hedge"
    return ""


def named_fill(saved: dict, side: str) -> float:
    """The fill price of the newest ``side`` trade a record in ``saved`` names, 0.0 where none does."""
    from .sizing import LEFT_BY_KEY

    tranches = saved_records(saved, "fold_tranches")
    if side == "SCRUM":
        timed = [
            (as_finite_float(one.get("created_ts")), as_finite_float(one.get("ref")))
            for one in tranches
            if event_label(one) in SCRUM_EVENT_LABELS
        ]
    else:
        timed = [
            (
                as_finite_float(tranche.get("opened_ts")),
                as_finite_float(tranche.get("opened_at_scrum_price")),
            )
            for tranche in saved_records(saved, "stack_tranches")
            if tranche.get("origin") == "fold"
        ]
    priced = [
        (moment, price)
        for moment, price in timed
        if moment is not None and price is not None and price > 0.0
    ]
    if priced:
        return max(priced, key=lambda pair: pair[0])[1]
    if side == "FOLD":
        for one in tranches:
            note = one.get(LEFT_BY_KEY)
            if isinstance(note, dict) and note.get("closed_by") is None:
                units = as_finite_float(note.get("units")) or 0.0
                usd = as_finite_float(note.get("usd")) or 0.0
                if units > 0.0 and usd > 0.0:
                    return usd / units
    return 0.0


def restored_opposing_fill(saved: dict) -> tuple[float, str]:
    """The fill price of the last Scrum or Fold ``saved`` names, and why none is named where the price is 0.0."""
    side = saved.get("last_trade_side")
    last = as_finite_float(saved.get("last_trade_price")) or 0.0
    if side not in ("SCRUM", "FOLD") or last <= 0.0:
        return 0.0, "the save names no Scrum or Fold"
    moved = later_fill_at(saved, last)
    if not moved:
        return last, ""
    named = named_fill(saved, side)
    if named > 0.0:
        return named, ""
    return 0.0, (
        f"its last saved price is a {moved} fill, and no record in the save names "
        f"its last {side.title()}"
    )


class StateSerializerMixin:
    """Persist and restore the bot's compounding state as a plain dict.

    ``export_scrumming_state`` omits unit holdings; ``import_scrumming_state``
    writes back ``_main_lots``, ``_fold_tranches``, the set-points and the
    lifetime counters, joins the market's ``zscore_turns``, then clears
    ``_initialised``.
    """

    # Supplied by ScrummingBot at runtime; annotations only, no attribute
    # is created.
    _anchor_target_balance: float
    _bus: Any
    close_spent_tranches: Callable[..., float]
    _compact_wire_credits: Callable[..., int]
    _current_holdings: float
    _dist_sets: list[dict]
    _export_resting_orders: Callable[..., list]
    _first_buy_made: bool
    _fold_tranches: list[dict]
    _shadow_tranches: list[dict]
    _hedge_bal: float
    _entry_price: float
    _hedge_trades: int
    _hyst_armed_fold_side: bool
    _hyst_armed_scrum_side: bool
    _hyst_ref_fold_side: float
    _hyst_ref_scrum_side: float
    _import_resting_orders: Callable[..., None]
    _initialised: bool
    _last_trade_price: float
    _last_trade_side: str | None
    _main_lots: list[dict]
    _park_wire_credits: Callable[..., float]
    _quote_to_usd: float
    quote_rate: Callable[[], QuoteRate]
    _scrum_sells_lifetime: int
    _scrum_target_mode: str
    _scrum_target_side: str | None
    _stack_tranches: list[dict]
    _target_balance: float
    _tranches_closed_lifetime: int
    _tranches_created_lifetime: int
    _voting_engine: Any
    _zone_reentries: dict[str, int]
    bot_id: Any
    config: Any
    retire_tranches_above_held: Callable[..., dict]
    retire_unaligned_tranches: Callable[..., dict]
    state: Any
    stats: Any

    def export_scrumming_state(self) -> dict:
        """Export compounding state as a JSON-serializable dict.

        ``BotContainer.get_full_state`` stores the result under the
        ``scrumming_state`` key.
        """
        from ..indicators.zscore import saved_market_turns
        from ..tranche_budget import fold_tranche_dollars
        from .restart_restore import RESTORE_DONE_ATTRIBUTE, RESTORE_DONE_KEY

        return {
            RESTORE_DONE_KEY: getattr(self, RESTORE_DONE_ATTRIBUTE, False) is True,
            "target_balance": float(self._target_balance),
            "anchor_target_balance": float(self._anchor_target_balance),
            "zscore_turns": saved_market_turns(
                self.config.exchange_id, self.config.symbol
            ),
            "standing_surplus_usd": float(
                getattr(self, "_standing_surplus_usd", 0.0) or 0.0
            ),
            "standing_profits_usd": float(
                as_finite_float(getattr(self, "_standing_profits_usd", 0.0)) or 0.0
            ),
            "fold_cycle_cap_consumed": float(
                getattr(self, "_fold_cycle_cap_consumed", 0.0) or 0.0
            ),
            "pending_wire_credits": float(
                getattr(self, "_pending_wire_credits", 0.0) or 0.0
            ),
            "last_trade_price": float(self._last_trade_price),
            "last_trade_side": self._last_trade_side,
            "first_buy_made": bool(self._first_buy_made),
            "quote_to_usd": self.quote_rate().usd,
            "highest_venue_fee_pct": float(
                as_finite_float(getattr(self, "highest_venue_fee_pct", 0.0)) or 0.0
            ),
            # Written verbatim; _check_detonation_trigger retires the latch.
            "detonation_last_signal_bullish": bool(
                getattr(self, "_detonation_last_signal_bullish", False)
            ),
            "detonation_last_check_ts": float(
                as_finite_float(getattr(self, "_detonation_last_check_ts", 0.0)) or 0.0
            ),
            "cb_hard_tripped": bool(getattr(self, "_cb_hard_tripped", False)),
            "cb_hard_tripped_at": float(
                getattr(self, "_cb_hard_tripped_at", 0.0) or 0.0
            ),
            "cb_hard_trip_pct": float(getattr(self, "_cb_hard_trip_pct", 0.0) or 0.0),
            "cb_soft_active_side": getattr(self, "_cb_soft_active_side", None),
            "cb_soft_cooldown_remaining": admitted_counter(
                getattr(self, "_cb_soft_cooldown_remaining", 0),
                "_cb_soft_cooldown_remaining",
                self.bot_id,
            ),
            "cb_soft_trip_pct": float(getattr(self, "_cb_soft_trip_pct", 0.0) or 0.0),
            "fold_queue_usd": fold_tranche_dollars(self._fold_tranches),
            "dist_accumulator": dist_units(self._dist_sets),
            "dist_sets": [dict(one) for one in self._dist_sets],
            "hedge_bal": float(self._hedge_bal),
            "entry_price": float(self._entry_price),
            "hedge_trades": admitted_counter(
                self._hedge_trades, "_hedge_trades", self.bot_id
            ),
            "scrum_target_mode": str(self._scrum_target_mode),
            "scrum_target_side": self._scrum_target_side,
            "main_lots": [dict(lot) for lot in self._main_lots],
            "fold_tranches": [dict(t) for t in self._fold_tranches],
            **self._shadow_state(),
            "hyst_armed_fold_side": bool(getattr(self, "_hyst_armed_fold_side", False)),
            "hyst_armed_scrum_side": bool(
                getattr(self, "_hyst_armed_scrum_side", False)
            ),
            "hyst_ref_fold_side": float(
                getattr(self, "_hyst_ref_fold_side", 0.0) or 0.0
            ),
            "hyst_ref_scrum_side": float(
                getattr(self, "_hyst_ref_scrum_side", 0.0) or 0.0
            ),
            "opposing_fill_price": float(
                as_finite_float(getattr(self, "_opposing_fill_price", 0.0)) or 0.0
            ),
            "opposing_anchor_due": bool(getattr(self, "_opposing_anchor_due", False)),
            "zone_reentries": dict(self._zone_reentries),
            "tranches_created_lifetime": admitted_counter(
                getattr(self, "_tranches_created_lifetime", 0),
                "_tranches_created_lifetime",
                self.bot_id,
            ),
            "tranches_closed_lifetime": admitted_counter(
                getattr(self, "_tranches_closed_lifetime", 0),
                "_tranches_closed_lifetime",
                self.bot_id,
            ),
            "scrum_sells_lifetime": admitted_counter(
                getattr(self, "_scrum_sells_lifetime", 0),
                "_scrum_sells_lifetime",
                self.bot_id,
            ),
            "tranches_discarded_lifetime": admitted_counter(
                getattr(self, "_tranches_discarded_lifetime", 0),
                "_tranches_discarded_lifetime",
                self.bot_id,
            ),
            "wire_credits_discarded_lifetime": float(
                getattr(self, "_wire_credits_discarded_lifetime", 0.0) or 0.0
            ),
            "pending_wire_ledger": [
                dict(_e)
                for _e in (getattr(self, "_pending_wire_ledger", []) or [])
                if isinstance(_e, dict)
            ],
            "sale_settlements": [
                dict(_e)
                for _e in (getattr(self, "_sale_settlements", []) or [])
                if isinstance(_e, dict)
            ],
            "uncounted_fills": [
                dict(_e)
                for _e in (getattr(self, "_uncounted_fills", []) or [])
                if isinstance(_e, dict)
            ],
            "fold_accumulator": float(getattr(self, "_fold_accumulator", 0.0) or 0.0),
            "tranches_malformed_dropped": admitted_counter(
                getattr(self, "_tranches_malformed_dropped", 0),
                "_tranches_malformed_dropped",
                self.bot_id,
            ),
            "tranches_counters_reset_ts": float(
                getattr(self, "_tranches_counters_reset_ts", 0.0) or 0.0
            ),
            "stack_tranches": [
                dict(_t)
                for _t in (getattr(self, "_stack_tranches", []) or [])
                if isinstance(_t, dict)
            ],
            "stack_created": admitted_counter(
                getattr(self, "_stack_created", 0),
                "_stack_created",
                self.bot_id,
            ),
            "stack_discarded": admitted_counter(
                getattr(self, "_stack_discarded", 0),
                "_stack_discarded",
                self.bot_id,
            ),
            "stack_counters_reset_ts": float(
                as_finite_float(getattr(self, "_stack_counters_reset_ts", 0.0)) or 0.0
            ),
            "resting_orders": self._export_resting_orders(),
            "target_grow_last_side": (
                str(getattr(self, "_target_grow_last_side", None))
                if getattr(self, "_target_grow_last_side", None) in ("lower", "upper")
                else None
            ),
            "_format_version": 8,
        }

    def _shadow_state(self) -> dict:
        """``shadow_tranches`` while a row stands, nothing for a bot with none."""
        if not self._shadow_tranches:
            return {}
        return {"shadow_tranches": [dict(row) for row in self._shadow_tranches]}

    def _release_unpriced_dist(self, data: dict) -> None:
        """Log the ``dist_accumulator`` units a save holds with no ``dist_sets``
        beside it, which no distribution sells."""
        if "dist_sets" in data:
            return
        unpriced = as_finite_float(data.get("dist_accumulator"))
        if unpriced is None or unpriced <= 0.0:
            return
        message = (
            f"DIST RELEASED: the saved state holds {unpriced:.8f} extra units and "
            f"names no fold price, so no distribution can keep the opposing trade "
            f"distance from one. They stay in the position, and no distribution "
            f"sells them."
        )
        logger.warning("Bot %s %s", self.bot_id, message)
        self._bus.emit("bot.log", bot_id=self.bot_id, message=message)

    def _restored_position_usd(self) -> float:
        """The larger of ``stats.position_value`` and ``_main_lots`` priced at each lot's
        cost or ``stats.current_price``, whichever is higher, in USD."""
        market = as_finite_float(self.stats.current_price) or 0.0
        lots_usd = sum(
            (as_finite_float(lot.get("units")) or 0.0)
            * max(as_finite_float(lot.get("initial_buy_price")) or 0.0, market)
            for lot in self._main_lots
        ) * float(self._quote_to_usd or 1.0)
        return max(lots_usd, as_finite_float(self.stats.position_value) or 0.0)

    def _shows_past_trading(self) -> bool:
        """True when restored tranches, counters or ``OWN_FILL_STATS`` show a trade of this
        bot's, or a weighted bot's ``_restored_position_usd`` passes ``empty_position``.
        """
        return (
            any(
                (
                    self._fold_tranches,
                    self._shadow_tranches,
                    self._stack_tranches,
                    self._last_trade_side,
                    self._last_trade_price > 0,
                    self._tranches_created_lifetime,
                    self._tranches_closed_lifetime,
                    self._scrum_sells_lifetime,
                    self._hedge_trades,
                )
            )
            or any(getattr(self.stats, name, 0) for name in OWN_FILL_STATS)
            or (
                any(weight > 0.0 for weight in self._voting_engine.indicator_weights)
                and not empty_position(
                    self._restored_position_usd(), self._target_balance
                )
            )
        )

    def restore_first_buy_made(self, saved: Any = None) -> None:
        """Set ``_first_buy_made`` to a saved flag, or to ``_shows_past_trading`` on a
        record that holds none, and emit ``first_buy_restore_line``."""
        from_save = isinstance(saved, bool)
        self._first_buy_made = saved if from_save else self._shows_past_trading()
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=first_buy_restore_line(self._first_buy_made, from_save),
        )

    def _restore_opposing_fill(self, data: dict) -> None:
        """Hold ``restored_opposing_fill`` of ``data`` as ``_opposing_fill_price`` and each armed pivot, else write one ``bot.log`` line naming why."""
        price, why = restored_opposing_fill(data)
        if price > 0.0:
            self._opposing_fill_price = price
            if self._hyst_armed_fold_side:
                self._hyst_ref_fold_side = price
            if self._hyst_armed_scrum_side:
                self._hyst_ref_scrum_side = price
            return
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"RESTORED DISTANCE: {why}, so the Minimum Opposing Trade Distance "
                f"measures from the price where it arms, and the Timing row draws no "
                f"MOTD + BBEx bar, until the next Scrum or Fold."
            ),
        )

    def import_scrumming_state(self, data: dict) -> None:
        """Restore compounding state from an ``export_scrumming_state`` dict.

        ``StateRestoreMixin.restore_bots_from_state`` calls this after
        construction and before registration; a missing key takes its default.
        """
        if not isinstance(data, dict):
            return

        from ..indicators.zscore import restore_market_turns

        restore_market_turns(
            self.config.exchange_id, self.config.symbol, data.get("zscore_turns")
        )
        self._shadow_tranches = shadow_rows_from_saved(data.get("shadow_tranches"))

        # _anchor_target_balance is restored first; the ceiling check below
        # reads it.
        self._anchor_target_balance = float(
            data.get("anchor_target_balance", self._anchor_target_balance)
        )
        _restored_target = float(data.get("target_balance", self._target_balance))

        # A persisted target above position_ceiling_multiple x anchor is
        # stale; snap it to the ceiling.
        if getattr(self.config, "position_ceiling_enabled", False):
            try:
                _smart_mult = ceiling_multiple(self.config)
                _smart_mult = max(
                    CEILING_MULTIPLE_MIN, min(CEILING_MULTIPLE_MAX, _smart_mult)
                )
                _smart_ceiling_target = self._anchor_target_balance * _smart_mult
                if _restored_target > _smart_ceiling_target:
                    logger.warning(
                        "restore: persisted target_balance $%.2f "
                        "exceeds Position Ceiling $%.2f (anchor $%.2f × "
                        "Ceiling Multiple %.1fx). "
                        "Snapping to Position Ceiling — likely stale "
                        "pre-detonation state.",
                        _restored_target,
                        _smart_ceiling_target,
                        self._anchor_target_balance,
                        _smart_mult,
                    )
                    _restored_target = _smart_ceiling_target
            except (TypeError, ValueError, AttributeError) as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "import_scrumming_state",
                    type(_sup).__name__,
                    _sup,
                )
        self._target_balance = _restored_target

        try:
            self._standing_surplus_usd = float(
                data.get(
                    "standing_surplus_usd", getattr(self, "_standing_surplus_usd", 0.0)
                )
                or 0.0
            )
            if self._standing_surplus_usd < 0.0:
                self._standing_surplus_usd = 0.0
        except (TypeError, ValueError):
            self._standing_surplus_usd = 0.0
        self._standing_profits_usd = max(
            0.0, as_finite_float(data.get("standing_profits_usd", 0.0)) or 0.0
        )
        try:
            self._fold_cycle_cap_consumed = float(
                data.get(
                    "fold_cycle_cap_consumed",
                    getattr(self, "_fold_cycle_cap_consumed", 0.0),
                )
                or 0.0
            )
            if self._fold_cycle_cap_consumed < 0.0:
                self._fold_cycle_cap_consumed = 0.0
        except (TypeError, ValueError):
            self._fold_cycle_cap_consumed = 0.0
        try:
            self._pending_wire_credits = float(
                data.get(
                    "pending_wire_credits", getattr(self, "_pending_wire_credits", 0.0)
                )
                or 0.0
            )
            if self._pending_wire_credits < 0.0:
                self._pending_wire_credits = 0.0
        except (TypeError, ValueError):
            self._pending_wire_credits = 0.0
        # _current_holdings is not restored here; the exchange supplies it on
        # the next tick.
        self._last_trade_price = float(
            data.get("last_trade_price", self._last_trade_price)
        )
        _lts = data.get("last_trade_side", self._last_trade_side)
        if _lts in ("SCRUM", "FOLD"):
            self._last_trade_side = _lts
        else:
            self._last_trade_side = None
        _qrate_saved = data.get("quote_to_usd", None)
        try:
            _qrate_saved = float(_qrate_saved) if _qrate_saved is not None else 0.0
        except (TypeError, ValueError):
            _qrate_saved = 0.0
        if _qrate_saved > 0:
            self._quote_to_usd = _qrate_saved
        _venue_fee_saved = as_finite_float(data.get("highest_venue_fee_pct"))
        self.highest_venue_fee_pct = (
            _venue_fee_saved
            if _venue_fee_saved is not None and 0.0 < _venue_fee_saved < 100.0
            else 0.0
        )
        self._hyst_armed_fold_side = bool(data.get("hyst_armed_fold_side", False))
        self._hyst_armed_scrum_side = bool(data.get("hyst_armed_scrum_side", False))
        try:
            self._hyst_ref_fold_side = float(data.get("hyst_ref_fold_side", 0.0) or 0.0)
        except (TypeError, ValueError):
            self._hyst_ref_fold_side = 0.0
        try:
            self._hyst_ref_scrum_side = float(
                data.get("hyst_ref_scrum_side", 0.0) or 0.0
            )
        except (TypeError, ValueError):
            self._hyst_ref_scrum_side = 0.0
        # Armed with no reference price is incoherent; force disarm.
        if self._hyst_armed_fold_side and self._hyst_ref_fold_side <= 0:
            self._hyst_armed_fold_side = False
        if self._hyst_armed_scrum_side and self._hyst_ref_scrum_side <= 0:
            self._hyst_armed_scrum_side = False
        _fill_saved = as_finite_float(data.get("opposing_fill_price", 0.0))
        self._opposing_fill_price = (
            float(_fill_saved) if _fill_saved is not None and _fill_saved > 0.0 else 0.0
        )
        self._opposing_anchor_due = bool(data.get("opposing_anchor_due", False))
        saved_reentries = data.get("zone_reentries")
        if not isinstance(saved_reentries, dict):
            saved_reentries = {}
        self._zone_reentries = {
            side: admitted_counter(
                saved_reentries.get(side, 0), "zone_reentries", self.bot_id
            )
            for side in self._zone_reentries
        }
        if self._opposing_fill_price <= 0.0 and not self._opposing_anchor_due:
            self._restore_opposing_fill(data)
        # as_finite_float: a non-finite or negative detonation_last_check_ts
        # is not a check that happened.
        self._detonation_last_signal_bullish = bool(
            data.get("detonation_last_signal_bullish", False)
        )
        _det_ts = as_finite_float(data.get("detonation_last_check_ts", 0.0))
        self._detonation_last_check_ts = (
            float(_det_ts) if _det_ts is not None and _det_ts > 0.0 else 0.0
        )
        # A hard-tripped breaker must persist across restart.
        self._cb_hard_tripped = bool(data.get("cb_hard_tripped", False))
        try:
            self._cb_hard_tripped_at = float(data.get("cb_hard_tripped_at", 0.0) or 0.0)
            self._cb_hard_trip_pct = float(data.get("cb_hard_trip_pct", 0.0) or 0.0)
        except (TypeError, ValueError) as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "import_scrumming_state",
                type(_sup).__name__,
                _sup,
            )
        _cb_side = data.get("cb_soft_active_side", None)
        self._cb_soft_active_side = _cb_side if _cb_side in ("scrum", "fold") else None
        try:
            self._cb_soft_cooldown_remaining = admitted_counter(
                data.get("cb_soft_cooldown_remaining", 0),
                "cb_soft_cooldown_remaining",
                self.bot_id,
            )
            self._cb_soft_trip_pct = float(data.get("cb_soft_trip_pct", 0.0) or 0.0)
        except (TypeError, ValueError) as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "import_scrumming_state",
                type(_sup).__name__,
                _sup,
            )
        # A persisted hard trip forces PAUSED; operator must reset to resume.
        if self._cb_hard_tripped:
            try:
                self.state = BotState.PAUSED
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "import_scrumming_state",
                    type(_sup).__name__,
                    _sup,
                )
        self._dist_sets = dist_sets_from_saved(data.get("dist_sets"))
        self._release_unpriced_dist(data)
        self._hedge_bal = min(
            float(data.get("hedge_bal", self._hedge_bal)),
            float(self.config.hedge_balance),
        )
        self._hedge_trades = admitted_counter(
            data.get("hedge_trades", self._hedge_trades), "hedge_trades", self.bot_id
        )
        _mode = str(data.get("scrum_target_mode", RAMP_SEARCH))
        if _mode not in RAMP_MODES:
            logger.warning(
                "Bot %s stored an unusable scrum_target_mode (%r); it reads as %s",
                self.bot_id,
                _mode,
                RAMP_SEARCH,
            )
            _mode = RAMP_SEARCH
        self._scrum_target_mode = _mode
        _side = data.get("scrum_target_side", None)
        self._scrum_target_side = _side if _side in ("upper", "lower", None) else None

        lots_raw = data.get("main_lots", [])
        if isinstance(lots_raw, list):
            self._main_lots = [dict(lot) for lot in lots_raw if isinstance(lot, dict)]
        from .sizing import average_entry_price

        _entry_saved = as_finite_float(data.get("entry_price"))
        self._entry_price = (
            float(_entry_saved)
            if _entry_saved is not None and _entry_saved > 0.0
            else average_entry_price(self._main_lots)
        )
        tranches_raw = data.get("fold_tranches", [])
        # Counted here, applied below once _tranches_malformed_dropped has
        # been read out of data.
        _unreadable_tranches = 0
        if isinstance(tranches_raw, list):
            self._fold_tranches = [dict(t) for t in tranches_raw if isinstance(t, dict)]
            _unreadable_tranches = len(tranches_raw) - len(self._fold_tranches)
            # _compact_wire_credits rolls oversized wire-credit detail into
            # the aggregate on restored tranches.
            _rolled = self._compact_wire_credits()
            if _rolled:
                logger.info(
                    "Bot %s: rolled %d wire-credit detail entries into "
                    "aggregate on restore",
                    self.bot_id,
                    _rolled,
                )

        _created = admitted_counter(
            data.get("tranches_created_lifetime", 0),
            "tranches_created_lifetime",
            self.bot_id,
        )
        _closed = admitted_counter(
            data.get("tranches_closed_lifetime", 0),
            "tranches_closed_lifetime",
            self.bot_id,
        )
        self._tranches_discarded_lifetime = admitted_counter(
            data.get("tranches_discarded_lifetime", 0),
            "tranches_discarded_lifetime",
            self.bot_id,
        )
        self._wire_credits_discarded_lifetime = float(
            data.get("wire_credits_discarded_lifetime", 0.0) or 0.0
        )
        self._pending_wire_ledger = [
            dict(_e)
            for _e in (data.get("pending_wire_ledger", []) or [])
            if isinstance(_e, dict)
        ]
        from src.simulator.clone.bubble import clock_time as _clock

        from .reconciliation import kept_uncounted_fills
        from .sizing import kept_sale_settlements

        self._sale_settlements = kept_sale_settlements(
            data.get("sale_settlements", []) or [], _clock.time()
        )
        self._uncounted_fills = kept_uncounted_fills(
            data.get("uncounted_fills", []) or [], _clock.time()
        )
        self._fold_accumulator = float(data.get("fold_accumulator", 0.0) or 0.0)
        self._tranches_malformed_dropped = admitted_counter(
            data.get("tranches_malformed_dropped", 0),
            "tranches_malformed_dropped",
            self.bot_id,
        )
        # as_finite_float: the reset timestamp comes straight off JSON, where
        # NaN and Infinity are both representable.
        self._tranches_counters_reset_ts = float(
            as_finite_float(data.get("tranches_counters_reset_ts", 0.0)) or 0.0
        )
        # _tranches_malformed_dropped is a sub-count of
        # _tranches_discarded_lifetime, so one dropped record moves both.
        if _unreadable_tranches:
            self._tranches_malformed_dropped += _unreadable_tranches
            self._tranches_discarded_lifetime += _unreadable_tranches
            logger.warning(
                "Bot %s: %d stored fold tranche(s) were not readable "
                "records and were dropped on restore. Counted as "
                "discarded, so the tranche ledger still reconciles.",
                self.bot_id,
                _unreadable_tranches,
            )
        self._stack_tranches = [
            dict(_t)
            for _t in (data.get("stack_tranches", []) or [])
            if isinstance(_t, dict)
        ]
        from .restart_restore import RESTORE_DONE_ATTRIBUTE, RESTORE_DONE_KEY

        setattr(self, RESTORE_DONE_ATTRIBUTE, data.get(RESTORE_DONE_KEY) is True)
        self._stack_created = admitted_counter(
            data.get("stack_created", 0), "stack_created", self.bot_id
        )
        self._stack_discarded = admitted_counter(
            data.get("stack_discarded", 0), "stack_discarded", self.bot_id
        )
        self._stack_counters_reset_ts = float(
            as_finite_float(data.get("stack_counters_reset_ts", 0.0)) or 0.0
        )
        self._import_resting_orders(data.get("resting_orders"))
        # closed > created is structurally impossible; clamp and surface it.
        if _closed > _created:
            try:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"TRANCHE COUNTER REPAIR: persisted closed="
                        f"{_closed} > created={_created}; clamping "
                        f"closed to {_created}. Historical drift "
                        f"surfaced — investigate if recurring."
                    ),
                )
            except Exception:
                logger.warning(
                    "Bot %s tranche counter repair: persisted closed=%d > "
                    "created=%d; clamping closed to %d.",
                    self.bot_id,
                    _closed,
                    _created,
                    _created,
                )
            _closed = _created
        self._tranches_created_lifetime = _created
        self._tranches_closed_lifetime = _closed
        # Defaults to 0 on a save written before the key existed; never
        # back-filled from _created.
        self._scrum_sells_lifetime = admitted_counter(
            data.get("scrum_sells_lifetime", 0), "scrum_sells_lifetime", self.bot_id
        )
        self.restore_first_buy_made(data.get("first_buy_made"))

        try:
            _saved_side = data.get("target_grow_last_side", None)
            if _saved_side in ("lower", "upper"):
                self._target_grow_last_side = _saved_side
            else:
                self._target_grow_last_side = None
        except Exception:
            self._target_grow_last_side = None

        # A saved pending_stack_buy_usd joins _pending_wire_credits.
        _stack_usd = as_finite_float(data.get("pending_stack_buy_usd"))
        if _stack_usd is not None and _stack_usd > 0.0:
            self._park_wire_credits(
                _stack_usd,
                [
                    {
                        "ts": None,
                        "source": "pending_stack_buy_usd",
                        "usd": _stack_usd,
                        "ref": "restore",
                    }
                ],
            )
        self.close_spent_tranches()

        # Runs once per bot: every record queued after it is handed out of one
        # sale's own figures by fold_tranche_records.
        self.retire_unaligned_tranches("load")

        # Ordered after the alignment sweep so the held ceiling judges only what
        # that sweep left standing. _main_lots above is the held total;
        # _current_holdings is still zero here.
        self.retire_tranches_above_held("load")

        # Drift between _main_lots and _current_holdings warns only; the
        # exchange settles it on the next tick.
        lots_sum = sum(float(lot.get("units", 0.0)) for lot in self._main_lots)
        if self._current_holdings > 0 and lots_sum > 0:
            drift = abs(lots_sum - self._current_holdings) / max(
                self._current_holdings, 1e-9
            )
            if drift > 0.001:
                try:
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"STATE RESTORE WARNING: main_lots "
                            f"total {lots_sum:.6f} drifts "
                            f"{drift*100:.2f}% from saved holdings "
                            f"{self._current_holdings:.6f}. "
                            f"Init handshake will reconcile "
                            f"against exchange on next start."
                        ),
                    )
                except Exception:
                    logger.warning(
                        "Bot %s state restore drift: lots=%.6f holdings=%.6f",
                        self.bot_id,
                        lots_sum,
                        self._current_holdings,
                    )

        # _initialised False routes the next tick into _tick_initialise.
        self._initialised = False
