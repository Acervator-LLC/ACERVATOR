"""Fold-tranche accounting for ScrummingBot: create, bound, consume, clear.

Owns the queued fold-tranche records, the discharge order the buy path
reads, and the lifetime counters that summarise them. Places no orders.
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any, Callable, Optional

from ..bot_container import as_finite_float, despawn_threshold_days
from ..container.config import (
    TRANCHE_HELD_SECONDS_KEY,
    despawn_age_seconds,
)
from ..otd_math import DistanceSettings
from ..stack_math import (
    STACK_ORDER_ID_KEY,
    STACK_PRICE_KEY,
    STACK_SIZE_KEY,
    STACK_STATUS_KEY,
    STACK_STATUS_PENDING,
    is_shadow,
    rung_is_pending,
    unproduced_stack_amount,
)
from .sizing import (
    FOLD_AGE_KEY,
    STACK_AGE_KEY,
    combined_event_reference,
    combined_wire_share,
    eligible_fold_tranches,
    held_wire_usd,
    merge_fold_tranches_within_distance,
    merge_wire_credit_records,
    scale_wire_credits,
    settle_fold_plan,
    tranche_sale_rate,
    tranche_sale_usd,
    tranche_wire_usd,
    tranches_beyond_held_total,
    unaligned_fold_tranches,
)

logger = logging.getLogger("acervator.scrumming")


_STRONG_TREND_CANDLES = 20
"""Candle count TREND-HOLD reads; ``ScrummingBot.tick`` slices exactly this many."""

_STRONG_TREND_MIN_BULL_CANDLES = 13
"""How many of them must close up before the reading is a strong trend."""


def clearable_fold_tranches(tranches: Any) -> list:
    """The ``tranches`` entries ``clear_fold_tranches`` discards: every one but an ``is_shadow`` one."""
    return [one for one in (tranches or []) if not is_shadow(one)]


class FoldTrancheAccountingMixin:
    """Open, bound, top up, discharge, remove and count fold tranches.

    Every write here lands on the tranche book or a counter derived from
    it; nothing on this mixin reaches the exchange.
    """

    # Annotation only: ScrummingBot supplies each name at runtime and no
    # attribute is created here.
    _bus: Any
    _fold_tranches: list[dict]
    _last_trend_bull_candles: int
    _main_lots: list[dict]
    _return_wire_credits_to_pool: Callable[..., float]
    _scrum_sells_lifetime: int
    _settled_order_id: Callable[[], str]
    _stack_discarded: int
    _stack_tranches: list[dict]
    _tranches_closed_lifetime: int
    _tranches_counters_reset_ts: float
    _tranches_created_lifetime: int
    _tranches_discarded_lifetime: Any
    _tranches_malformed_dropped: int
    bot_id: Any
    config: Any
    order_hold_reason: Callable[[], str]
    stats: Any

    def _note_fold_left(
        self, units: float, price: float, fee_pct: Optional[float]
    ) -> None:
        """Write ``note_left_by`` of this fold piece's ``units`` at ``price`` and ``fee_pct`` on each unmarked Fold Tranche still queued."""
        from .sizing import note_left_by

        order = self._settled_order_id()
        for one in self._fold_tranches:
            if not is_shadow(one):
                note_left_by(one, order, units, units * price, fee_pct)

    def _note_sale_left(self, units: float, proceeds_usd: float) -> None:
        """Write ``note_left_by`` of this sale piece's ``units`` and ``proceeds_usd`` on each Stack Tranche ``tranche_stands`` reads standing."""
        from .sizing import note_left_by, tranche_stands

        order = self._settled_order_id()
        for rung in self._stack_tranches:
            if tranche_stands(rung):
                note_left_by(rung, order, units, proceeds_usd)

    def _queue_sale_tranches(
        self, records: list, proceeds_usd: float, sold_units: float
    ) -> list:
        """Queue ``records``, or, where ``open_left_by`` reads a fold that left Fold Tranches, grow the highest-``ref`` one by ``left_cycle_profit_usd``; answer the records queued."""
        from .sizing import (
            CYCLE_PROFIT_KEY,
            held_cycle_profit,
            left_by_price,
            left_cycle_profit_usd,
            open_left_by,
        )

        order = self._settled_order_id()
        left = [
            (one, held)
            for one in self._fold_tranches
            if not is_shadow(one) and (held := open_left_by(one, order)) is not None
        ]
        if not left:
            self._fold_tranches.extend(records)
            return list(records)
        grown, mark = max(
            left, key=lambda pair: as_finite_float(pair[0].get("ref")) or 0.0
        )
        profit = left_cycle_profit_usd(proceeds_usd, sold_units, mark)
        grown["usd"] = (as_finite_float(grown.get("usd")) or 0.0) + profit
        grown[CYCLE_PROFIT_KEY] = held_cycle_profit(grown) + profit
        for _one, held in left:
            held["closed_by"] = order
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"CYCLE SPAWNING PROTECTION: this sale queues no Fold Tranche, because "
                f"a fold left {len(left)} Fold Tranche(s) unfilled or part filled. The "
                f"one at ${as_finite_float(grown.get('ref')) or 0.0:.8f} grows by "
                f"${profit:.4f}, this sale's profit against that fold's "
                f"${left_by_price(mark):.8f}. The sale's other dollars stay out of the "
                f"queue."
            ),
        )
        return []

    def _fold_eligible_tranches(
        self, ticker_last: float, distance: DistanceSettings, band: Any = None
    ) -> list:
        """Fold-queue tranches eligible for fold-back at ``ticker_last``.

        ``eligible_fold_tranches`` reads each tranche at ``distance`` and
        ``band``. The FOLD_DIAG diagnostic and the fold-back executor in
        ``tick_phases`` both call this, so the two cannot report different
        sets.
        """
        return eligible_fold_tranches(self._fold_tranches, ticker_last, distance, band)

    def _drop_malformed_fold_tranches(self) -> int:
        """Remove every queued tranche whose ``ref`` is not above zero.

        ``ref`` is the price the scrum sold at and the fold distance is
        measured from it, so a record whose ``ref`` is missing, zero,
        negative or ``nan`` is never eligible to fold back. ``nan``
        fails ``t.get("ref", 0) > 0`` because every comparison against
        ``nan`` is False.

        Each removal raises ``_tranches_discarded_lifetime``, which is a
        term of the reconciliation the Fold-Tranche panel prints,
        ``created - closed - discarded == standing``. It also raises
        ``_tranches_malformed_dropped``, a sub-count of the discards
        behind the panel row "Tranches dropped as malformed". The closed
        counter stays still: a closed tranche is one that folded back,
        and ``ref <= 0`` means this record never held a price to fold
        against.

        Returns the number removed.
        """
        _malformed = [t for t in self._fold_tranches if not (t.get("ref", 0) > 0)]
        if not _malformed:
            return 0
        _dropped = len(_malformed)
        self._tranches_malformed_dropped = (
            int(getattr(self, "_tranches_malformed_dropped", 0) or 0) + _dropped
        )
        self._tranches_discarded_lifetime = (
            int(getattr(self, "_tranches_discarded_lifetime", 0) or 0) + _dropped
        )
        try:
            self.stats.tranches_discarded_lifetime = self._tranches_discarded_lifetime
        except AttributeError as exc:
            logger.debug("_drop_malformed_fold_tranches: stats mirror failed: %s", exc)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"FOLD GUARD: dropping {_dropped} malformed "
                f"tranche(s) with ref<=0. Operator visibility: "
                f"{_malformed}. Malformed-dropped now "
                f"{self._tranches_malformed_dropped}, and these "
                f"are counted as DISCARDED, never as closed."
            ),
        )
        self._fold_tranches = [t for t in self._fold_tranches if (t.get("ref", 0) > 0)]
        return _dropped

    def _settle_fold_plan(self, plan: list) -> tuple[int, int]:
        """Take from each source tranche what the plan says.

        Each source gives up the USD and units the plan took from it. A
        source drained to nothing is removed BY IDENTITY, so two records
        holding identical numbers cannot retire together. A source
        with a balance left stays, keeping the ``initial_buy_price`` and
        ``ref`` it came in with, and is tagged ``fold_partial_spent``.

        The fold-back path in ``tick_phases`` adds what this removes to
        ``_tranches_closed_lifetime``. A source that left the queue returns
        the wire credit the plan did not spend to the pool.

        Args:
          plan: ``(source tranche, usd taken, units taken)`` triples,
            as ``_pay_reached_tranches`` builds them.

        Returns:
          (records removed from the queue, records drained to nothing).
        """
        self._fold_tranches, removed, spent = settle_fold_plan(
            self._fold_tranches, plan
        )
        for source, _usd, _units in plan:
            if any(one is source for one in self._fold_tranches):
                continue
            recorded = tranche_wire_usd(source)
            left = float(source.get("usd", 0.0) or 0.0)
            if recorded > 0.0 and left > recorded:
                scale_wire_credits(source, left / recorded)
            self._return_wire_credits_to_pool(source)
        return removed, spent

    def _top_up_remnant_fold_tranches(
        self, first_new_index: int, bb_lower: float, bb_upper: float
    ) -> tuple[int, float]:
        """Move a sell's new tranche money into a part-spent tranche.

        A candidate must match on ``initial_buy_price`` and sit inside
        this tick's Bollinger band; ``ref`` is a fill price, so requiring
        a ``ref`` match too would make this dead code. The survivor keeps
        the ``ref`` its own scrum sold at, the one price its fold
        distance is measured from, and takes a ``blend_rate`` holding the
        usd-weighted rate across both sales for ``tranche_sale_rate``; a
        top-up at the survivor's own rate sets no ``blend_rate``.

        Args:
          first_new_index: index in ``_fold_tranches`` where this
            sell's own tranches start. Records before it are the
            candidates; records from it on are the new money.
          bb_lower: lower Bollinger band this tick. 0.0 when the tick
            had no BB reading.
          bb_upper: upper Bollinger band this tick.

        Returns:
          (tranches merged away, USD moved).
        """
        if not (bb_upper > bb_lower > 0.0):
            return 0, 0.0
        if first_new_index <= 0:
            return 0, 0.0
        _candidates = [
            _t for _t in self._fold_tranches[:first_new_index] if not is_shadow(_t)
        ]
        _fresh = [
            _t for _t in self._fold_tranches[first_new_index:] if not is_shadow(_t)
        ]
        _merged_away: set[int] = set()
        _merged_n = 0
        _merged_usd = 0.0
        for _new_t in _fresh:
            _new_usd = float(_new_t.get("usd", 0) or 0)
            _new_units = float(_new_t.get("units", 0) or 0)
            _new_ref = float(_new_t.get("ref", 0) or 0)
            if _new_usd <= 0.0 or _new_units <= 0.0 or _new_ref <= 0.0:
                continue
            _new_ibp = float(_new_t.get("initial_buy_price", 0.0) or 0.0)
            _best = None
            _best_ref = 0.0
            for _cand in _candidates:
                if not _cand.get("fold_partial_spent"):
                    continue
                if float(_cand.get("usd", 0) or 0) <= 0.0:
                    continue
                if float(_cand.get("initial_buy_price", 0.0) or 0.0) != _new_ibp:
                    continue
                _c_ref = float(_cand.get("ref", 0) or 0)
                if not (bb_lower <= _c_ref <= bb_upper):
                    continue
                if _best is None or _c_ref < _best_ref:
                    _best = _cand
                    _best_ref = _c_ref
            if _best is None:
                continue
            _b_usd = float(_best.get("usd", 0) or 0)
            _b_rate = tranche_sale_rate(_best)
            _new_rate = tranche_sale_rate(_new_t)
            _best.update(combined_wire_share(_best, _new_t))
            merge_wire_credit_records(_best, _new_t)
            _best["usd"] = _b_usd + _new_usd
            _best["units"] = float(_best.get("units", 0) or 0) + _new_units
            if _new_rate != _b_rate:
                # Re-deriving an unchanged rate lands an ULP away and moves
                # the `ticker.last <= ref x factor` comparison at its bound.
                _units_at_sale = (_b_usd / _b_rate) + (_new_usd / _new_rate)
                _best["blend_rate"] = _best["usd"] / _units_at_sale
            # The survivor now holds two sales' money and names both events.
            _best.update(combined_event_reference(_best, _new_t))
            _merged_away.add(id(_new_t))
            _merged_n += 1
            _merged_usd += _new_usd
        if not _merged_away:
            return 0, 0.0
        self._fold_tranches = [
            t for t in self._fold_tranches if id(t) not in _merged_away
        ]
        self._tranches_created_lifetime = max(
            0, int(self._tranches_created_lifetime) - _merged_n
        )
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"FOLD TOP-UP: ${_merged_usd:.4f} from this sell "
                f"went INTO {_merged_n} part-spent tranche(s) "
                f"instead of opening new ones — same "
                f"initial_buy_price, lowest ref inside the BB "
                f"range ${bb_lower:.8f}..${bb_upper:.8f}. "
                f"{len(self._fold_tranches)} tranche(s) open."
            ),
        )
        return _merged_n, _merged_usd

    def _combine_fold_tranches_within_distance(self) -> tuple[int, float]:
        """Combine every standing pair whose ``ref`` prices sit inside the
        merge distance, and report how many combined away with the USD moved.

        ``merge_fold_tranches_within_distance`` holds the arithmetic and the
        0.1 per cent figure, and each combine lowers
        ``_tranches_created_lifetime`` so ``created - closed - discarded ==
        standing`` holds.
        """
        _kept, _merged_n, _merged_usd = merge_fold_tranches_within_distance(
            self._fold_tranches
        )
        if not _merged_n:
            return 0, 0.0
        self._fold_tranches = _kept
        self._tranches_created_lifetime = max(
            0, int(self._tranches_created_lifetime) - _merged_n
        )
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"FOLD TRANCHE COMBINED: {_merged_n} tranche(s) holding "
                f"${_merged_usd:.4f} sat within 0.1% of another in price and "
                f"were combined into it. {len(self._fold_tranches)} "
                f"tranche(s) open."
            ),
        )
        return _merged_n, _merged_usd

    def _strong_trend_now(self) -> bool:
        """Is the market in a strong trend, on the TREND-HOLD reading.

        Reads ``_last_trend_bull_candles``, which ``ScrummingBot.tick``
        writes as the number of the last ``_STRONG_TREND_CANDLES``
        candles that closed up.

        TREND-HOLD compares the share against
        ``_STRONG_TREND_MIN_BULL_SHARE``; this compares the count against
        ``_STRONG_TREND_MIN_BULL_CANDLES``. Over the closed integer
        domain [0, 20] the two answer identically.

        A bot that has not measured the market holds 0, and an
        unreadable count reads False as well, because the exception this
        answers loosens a bound.
        """
        _n = as_finite_float(getattr(self, "_last_trend_bull_candles", 0))
        return _n is not None and _n > _STRONG_TREND_MIN_BULL_CANDLES

    def _drop_empty_fresh_tranches(self, first_new_index: int) -> int:
        """Remove this sell's records that carry neither units nor USD.

        ``_bound_new_fold_tranches`` calls this before it reads its
        slice, and a build loop consuming a ``_main_lots`` entry with no
        units is what puts such a record there.

        Args:
          first_new_index: index in ``_fold_tranches`` where this
            sell's own records start.

        Returns:
          The number of records removed from that slice.
          ``_tranches_created_lifetime`` comes down by the same amount.
        """
        _fresh = self._fold_tranches[first_new_index:] if first_new_index >= 0 else []
        _empty = {
            id(_t)
            for _t in _fresh
            if (as_finite_float(_t.get("units", 0.0)) or 0.0) <= 0.0
            and (as_finite_float(_t.get("usd", 0.0)) or 0.0) <= 0.0
        }
        if not _empty:
            return 0
        self._fold_tranches = [_t for _t in self._fold_tranches if id(_t) not in _empty]
        _created = int(getattr(self, "_tranches_created_lifetime", 0) or 0)
        self._tranches_created_lifetime = max(0, _created - len(_empty))
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"FOLD TRANCHE EMPTY DROPPED: {len(_empty)} record(s) "
                f"from this sell held no units and no USD and were "
                f"removed before the bound. "
                f"{len(self._fold_tranches)} tranche(s) open."
            ),
        )
        return len(_empty)

    def _bound_new_fold_tranches(self, first_new_index: int) -> int:
        """One sell opens one fold tranche, unless the trend is strong.

        All three build loops -- the SCRUM, the DIST sell and
        ``_execute_manual_rebalance`` -- append one tranche per
        ``_main_lots`` entry they consume, so one sell that walks twelve
        lots opens twelve records. This merges that slice back to one.

        Called once per sell, directly after its build loop, and it
        carries ``_scrum_sells_lifetime``, so a caller cannot take the
        strong-trend exception and forget to count the sell.

        Every record in the slice came from ONE sale, so all carry that
        sale's fill as ``ref`` and the same USD-per-unit rate.
        ``initial_buy_price`` is the one field that differs, and the
        survivor takes it units-weighted, conserving
        ``units x initial_buy_price`` -- the cost basis behind unrealised
        P/L. Taking the minimum instead understates that basis by up to
        91.6% on a 20,000-sale sweep, and ``initial_buy_price`` is not a term of
        fold eligibility, which is ``ticker.last <= ref x (1 - OTD/100)``.

        Args:
          first_new_index: index in ``_fold_tranches`` where this sell's
            own records start. Everything before it belongs to earlier
            sells and is not touched.

        Returns:
          The number of records removed. 0 when this sell opened fewer
          than two, and 0 under the strong-trend exception.
        """
        _fresh = self._fold_tranches[first_new_index:] if first_new_index >= 0 else []
        if not _fresh:
            return 0
        _dropped = self._drop_empty_fresh_tranches(first_new_index)
        _fresh = self._fold_tranches[first_new_index:]
        if not _fresh:
            return _dropped
        # Only a sell that appended a tranche is counted; one that found
        # no lot to consume is not a scrum this rule answers for.
        _sells = int(getattr(self, "_scrum_sells_lifetime", 0) or 0)
        self._scrum_sells_lifetime = _sells + 1
        if len(_fresh) < 2:
            return _dropped
        if self._strong_trend_now():
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD TRANCHE BOUND LIFTED: "
                    f"{self._last_trend_bull_candles} of the last "
                    f"{_STRONG_TREND_CANDLES} candles closed up, over "
                    f"the {_STRONG_TREND_MIN_BULL_CANDLES} that make a "
                    f"strong trend, so this sell keeps its "
                    f"{len(_fresh)} per-lot tranche(s)."
                ),
            )
            return _dropped

        # `_row_*` and not `_t_*`: `ta_archetype` reads provenance per
        # module, and `tick_phases` already binds `_t_usd` to a rate.
        _read = []
        for _t in _fresh:
            _row_units = as_finite_float(_t.get("units", 0.0))
            _row_usd = as_finite_float(_t.get("usd", 0.0))
            _row_ref = as_finite_float(_t.get("ref", 0.0))
            _row_basis = as_finite_float(_t.get("initial_buy_price", 0.0))
            _row = (_row_units, _row_usd, _row_ref, _row_basis)
            if any(_v is None for _v in _row):
                # Leaving the slice alone keeps the unreadable row where
                # `_drop_malformed_fold_tranches` can remove it.
                return _dropped
            if _row_units <= 0.0 or _row_ref <= 0.0:
                return _dropped
            _read.append(_row)

        # `math.fsum` is exactly rounded, so accumulation order cannot
        # decide the survivor's totals; a running `+=` drifts 2.8e-14.
        _usd = math.fsum(_r[1] for _r in _read)
        _units = math.fsum(_r[0] for _r in _read)
        _cost = math.fsum(_r[0] * _r[3] for _r in _read)
        _at_sale = math.fsum(_r[1] / _r[2] for _r in _read)
        _refs = {_r[2] for _r in _read}
        if _units <= 0.0 or _at_sale <= 0.0:
            return _dropped

        # Kept verbatim: re-deriving lands an ULP away and moves the
        # `ticker.last <= ref x factor` comparison at its boundary.
        _ref = _refs.pop() if len(_refs) == 1 else (_usd / _at_sale)
        _merged = dict(_fresh[0])
        _merged["usd"] = _usd
        _merged["units"] = _units
        _merged["ref"] = _ref
        _merged["initial_buy_price"] = _cost / _units
        if any(bool(_t.get("operator_initiated")) for _t in _fresh):
            # Only the Fold Tranches table reads this tag; no order or
            # amount does.
            _merged["operator_initiated"] = True
        self._fold_tranches = self._fold_tranches[:first_new_index] + [_merged]

        _removed = len(_fresh) - 1
        # Never separately opened, so `created` comes back down; leaving
        # it up breaks `created - closed - discarded == standing`.
        _created = int(getattr(self, "_tranches_created_lifetime", 0) or 0)
        self._tranches_created_lifetime = max(0, _created - _removed)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"FOLD TRANCHE BOUND: this sell's {len(_fresh)} per-lot "
                f"tranche(s) opened as ONE record -- ${_usd:.4f} over "
                f"{_units:.6f} units at ref ${_ref:.8f}, cost basis "
                f"${_merged['initial_buy_price']:.8f}. "
                f"{self._scrum_sells_lifetime} sell(s) have opened "
                f"tranches; {len(self._fold_tranches)} open."
            ),
        )
        return _dropped + _removed

    def _fold_discharge_order(self) -> list[dict]:
        """Queued tranches in discharge order; unreadable rows omitted.

        Sorts ``_fold_tranches`` in place by ``ref`` descending, rows
        whose ``ref`` is not a finite number last. Returns only the rows
        whose ``ref`` and ``units`` are both finite numbers, in the
        ref-descending order ``_reached_fold_plan`` builds its plan in.
        Returns an empty list when no row is readable.
        """

        def _rank(t) -> float:
            # A row that cannot yield a finite ref sorts last.
            if not isinstance(t, dict):
                return float("-inf")
            try:
                _ref = float(t.get("ref", 0.0) or 0.0)
            except (TypeError, ValueError, OverflowError):
                return float("-inf")
            return _ref if math.isfinite(_ref) else float("-inf")

        self._fold_tranches.sort(key=_rank, reverse=True)

        _readable: list[dict] = []
        for _t in self._fold_tranches:
            if not isinstance(_t, dict):
                continue
            try:
                _ref = float(_t.get("ref", 0.0) or 0.0)
                _units = float(_t.get("units", 0.0) or 0.0)
            except (TypeError, ValueError, OverflowError):
                continue
            if math.isfinite(_ref) and math.isfinite(_units):
                _readable.append(_t)
        return _readable

    def clear_fold_tranches(self, reason: str = "operator") -> dict:
        """Discard each ``clearable_fold_tranches`` entry of the queue. Trades nothing.

        Leaves holdings, `_main_lots`, `_target_balance`,
        `_anchor_target_balance` and `_pending_wire_credits` alone.
        Parked wire credits are routed income rather than tranches, so
        the emitted message warns when any remain.

        Returns a report of what was discarded, with ``shadow_kept`` where a row
        stayed.
        """
        from ..tranche_budget import bot_fold_budget, budget_text

        tranches = clearable_fold_tranches(self._fold_tranches)
        kept = [t for t in (self._fold_tranches or []) if is_shadow(t)]
        report = {
            "bot_id": self.bot_id,
            "symbol": getattr(self.config, "symbol", ""),
            "count": len(tranches),
            "usd": bot_fold_budget(self, tranches),
            "units": round(sum(float(t.get("units", 0) or 0) for t in tranches), 8),
            "pending_wire_credits": round(
                float(getattr(self, "_pending_wire_credits", 0.0) or 0.0), 8
            ),
            "reason": str(reason),
        }
        if kept:
            report["shadow_kept"] = len(kept)
        if not tranches:
            return report

        self._fold_tranches = kept
        self._tranches_discarded_lifetime = (
            int(getattr(self, "_tranches_discarded_lifetime", 0) or 0) + report["count"]
        )

        try:
            self.stats.tranches_discarded_lifetime = self._tranches_discarded_lifetime
        except Exception as exc:  # noqa: BLE001
            logger.debug("clear_fold_tranches: stats mirror failed: %s", exc)

        try:
            _warn = ""
            if report["pending_wire_credits"] > 1e-9:
                _warn = (
                    f" WARNING: ${report['pending_wire_credits']:.4f} "
                    f"of pending wire credits remain parked, and "
                    f"clearing has OPENED the absorb window — the "
                    f"next scrum will dump all of it into a single "
                    f"tranche."
                )
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD TRANCHES CLEARED ({reason}): discarded "
                    f"{report['count']} tranche(s) of "
                    f"{budget_text(report['usd'])} against "
                    f"{report['units']:.8f} units. No trade was "
                    f"placed; holdings and target balance are "
                    f"unchanged.{_warn}"
                    + (
                        f" {len(kept)} tranche(s) marked for a shadow stay queued."
                        if kept
                        else ""
                    )
                ),
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("clear_fold_tranches: log emit failed: %s", exc)

        logger.info(
            "Bot %s: cleared %d fold tranche(s) (%s, %.8f units) "
            "reason=%s pending_wire_credits=$%.4f",
            self.bot_id,
            report["count"],
            budget_text(report["usd"]),
            report["units"],
            reason,
            report["pending_wire_credits"],
        )
        return report

    def clear_lifetime_tranche_counters(self, reason: str = "operator") -> dict:
        """Reset the four fold-tranche lifetime counters to zero.

        Opened, closed, discarded and malformed-dropped are the four
        stored counters and are cleared together; malformed is a
        sub-count of discarded, so clearing one without the other would
        publish a sub-count larger than its total. The panel's cycle
        close ratio, `closed / (created - discarded)`, is computed from
        three of them and follows the reset.

        `stats.tranches_discarded_lifetime` is a second copy serialised
        into its own section of the state file, so it is cleared too.

        `_tranches_counters_reset_ts` is stamped because the init
        handshake in `tick_phases` reads `_tranches_created_lifetime ==
        0` with no stamp as a bot that has never scrummed, and adopts
        the exchange balance as its opening position, replacing
        `_main_lots` with one lot at a single derived basis. A bot whose
        four counters are already zero is left alone, stamp included,
        because on that bot the zero is its real history.

        Untouched: the standing `_fold_tranches`,
        `_pending_wire_credits` and its ledger, `_wire_credits_discarded_lifetime`, the stack-side
        `_stack_created` and `_stack_discarded`, and every holding, lot,
        cost basis and target.

        Returns a report of the four values destroyed. Never raises.
        """
        _before = {
            "created": int(
                as_finite_float(getattr(self, "_tranches_created_lifetime", 0)) or 0.0
            ),
            "closed": int(
                as_finite_float(getattr(self, "_tranches_closed_lifetime", 0)) or 0.0
            ),
            "discarded": int(
                as_finite_float(getattr(self, "_tranches_discarded_lifetime", 0)) or 0.0
            ),
            "malformed": int(
                as_finite_float(getattr(self, "_tranches_malformed_dropped", 0)) or 0.0
            ),
        }
        report = {
            "bot_id": self.bot_id,
            "symbol": getattr(self.config, "symbol", ""),
            "before": dict(_before),
            "cleared": sum(_before.values()),
            "open_tranches": len([t for t in (self._fold_tranches or [])]),
            "reset_ts": float(getattr(self, "_tranches_counters_reset_ts", 0.0) or 0.0),
            "reason": str(reason),
        }
        if report["cleared"] <= 0:
            return report

        self._tranches_created_lifetime = 0
        self._tranches_closed_lifetime = 0
        self._tranches_discarded_lifetime = 0
        self._tranches_malformed_dropped = 0
        self._tranches_counters_reset_ts = float(time.time())
        report["reset_ts"] = self._tranches_counters_reset_ts

        try:
            self.stats.tranches_discarded_lifetime = 0
        except Exception as exc:  # noqa: BLE001 - telemetry mirror only
            logger.debug(
                "clear_lifetime_tranche_counters: stats mirror failed: %s", exc
            )

        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"LIFETIME TRANCHE COUNTERS CLEARED ({reason}): "
                    f"opened {_before['created']}, closed "
                    f"{_before['closed']}, discarded "
                    f"{_before['discarded']}, malformed-dropped "
                    f"{_before['malformed']} are now zero. No tranche, "
                    f"no parked credit and no holding was touched; "
                    f"{report['open_tranches']} tranche(s) remain in "
                    f"the queue."
                ),
            )
        except Exception as exc:  # noqa: BLE001 - diagnostic best-effort
            logger.debug("clear_lifetime_tranche_counters: log emit failed: %s", exc)

        logger.info(
            "Bot %s: cleared lifetime tranche counters "
            "(opened=%d closed=%d discarded=%d malformed=%d) reason=%s "
            "open_tranches=%d",
            self.bot_id,
            _before["created"],
            _before["closed"],
            _before["discarded"],
            _before["malformed"],
            reason,
            report["open_tranches"],
        )
        return report

    @staticmethod
    def _tranche_age_seconds(tranche: dict, field: str, now: float) -> Optional[float]:
        """Age of one tranche in seconds, or None when it has no age.

        None is the answer for a record with no usable timestamp, and
        the despawn sweep leaves such a record alone rather than reading
        it as zero or as infinity.

        `as_finite_float` admits exactly int or exactly float, and
        finite. `bool` is a subclass of `int`, so a stored `True` would
        otherwise read as 1.0 and date the record to the epoch. A
        numeric string, a Decimal, None, an object with `__float__`,
        `nan` and the infinities all take the no-timestamp path.

        Args:
          tranche: one fold or stack tranche record.
          field: ``created_ts`` on the fold side, ``opened_ts`` on the
            stack side. Each ledger ages on its own field.
          now: the wall-clock second to measure against.

        Returns:
          Age in seconds, which may be negative for a future-dated
          stamp, or None when there is no usable timestamp.
        """
        return despawn_age_seconds(tranche, field, now)

    def _credit_held_age(self, held_from: float, now: float) -> None:
        """Add to each tranche's ``TRANCHE_HELD_SECONDS_KEY`` the seconds it stood through
        from ``held_from`` to ``now``; a ``held_from`` of 0 adds nothing."""
        _from = as_finite_float(held_from)
        if _from is None or _from <= 0.0:
            return
        for _rows, _field in (
            (self._fold_tranches, FOLD_AGE_KEY),
            (self._stack_tranches, STACK_AGE_KEY),
        ):
            for _t in _rows or []:
                _stamp = (
                    as_finite_float(_t.get(_field)) if isinstance(_t, dict) else None
                )
                if _stamp is None or _stamp <= 0 or now <= max(_stamp, _from):
                    continue
                _t[TRANCHE_HELD_SECONDS_KEY] = (
                    as_finite_float(_t.get(TRANCHE_HELD_SECONDS_KEY)) or 0.0
                ) + (now - max(_stamp, _from))

    def _despawn_threshold_days(self) -> int:
        """This bot's despawn threshold in whole days; 0 means off.

        Reads the shared ``despawn_threshold_days`` in ``bot_container``,
        which the live-settings spinbox also reads, so the sweep and the
        spinbox cannot disagree about what a stored value means.
        """
        return despawn_threshold_days(self.config)

    def _despawn_aged_tranches(self, now: Optional[float] = None) -> dict:
        """Remove tranches older than ``config.tranche_despawn_days``, and remove
        nothing while ``order_hold_reason`` names a hold.

        Removing a fold tranche counts the record in
        ``_tranches_discarded_lifetime``, never in
        ``_tranches_closed_lifetime``, because a closed tranche is one
        that FOLDED. That split keeps
        ``created - closed - discarded == standing`` true.

        This is the only age-driven site that removes a stack tranche;
        ``ScrummingBot.clear_stack_tranches`` is the other remover, and
        both move ``_stack_discarded`` beside ``_stack_created``, which
        holds the Stack panel's ``filled / created`` readout to the same
        invariant. On that ledger the ``closed`` term is structurally
        zero: filling a stack tranche sets its ``status`` and leaves the
        record listed.

        An aged stack tranche that ``holds_live_order`` reads holds a
        resting LIMIT order on the exchange, its own or one joined to it.
        It is kept and counted, because removing it would leave that order
        on the book with nothing tracking it. Invisible-mode tranches carry
        ``order_id=None``, and a record whose every order is filled or
        cancelled is already terminal, so those records go.

        The call site sits outside every ``try`` in ``tick``, so an
        exception here would end the tick. Every number read goes
        through ``as_finite_float`` or ``despawn_threshold_days``, which
        refuse `nan`, the infinities and out-of-range ints rather than
        converting them.

        Args:
          now: wall-clock seconds to age against. Defaults to
            ``time.time()``; injected by the tests. A non-numeric or
            non-finite value makes every age unmeasurable, so the sweep
            removes nothing and says so.

        Returns:
          A report of what the sweep did, keyed ``fold_removed``,
          ``stack_removed``, ``stack_kept_live_order``, ``ageless_kept``
          and ``usd_removed``, with ``shadow_kept`` where an ``is_shadow`` row
          stayed at any age. Despawn removes rather than delists, so the count
          keys match ``despawn_preview`` in ``bot_container``.
        """
        _days = self._despawn_threshold_days()
        report = {
            "threshold_days": _days,
            "fold_removed": 0,
            "stack_removed": 0,
            "stack_kept_live_order": 0,
            "ageless_kept": 0,
            "usd_removed": 0.0,
        }
        if _days <= 0 or self.order_hold_reason():
            return report

        _now = time.time() if now is None else as_finite_float(now)
        if _now is None:
            logger.warning(
                "Bot %s: despawn sweep removed nothing — `now` was %r, "
                "which is not a finite number, so no age is measurable",
                self.bot_id,
                now,
            )
            return report
        _cutoff = _days * 86400.0

        _fold_keep = []
        for _t in self._fold_tranches or []:
            if is_shadow(_t):
                report["shadow_kept"] = report.get("shadow_kept", 0) + 1
                _fold_keep.append(_t)
                continue
            _age = self._tranche_age_seconds(_t, FOLD_AGE_KEY, _now)
            if _age is None:
                report["ageless_kept"] += 1
                _fold_keep.append(_t)
            elif _age >= _cutoff:
                report["fold_removed"] += 1
                _usd = as_finite_float(_t.get("usd", 0))
                if _usd is not None:
                    report["usd_removed"] += _usd
            else:
                _fold_keep.append(_t)

        from ..stack_math import holds_live_order

        _stack_keep = []
        for _t in self._stack_tranches or []:
            _age = self._tranche_age_seconds(_t, STACK_AGE_KEY, _now)
            if _age is None:
                report["ageless_kept"] += 1
                _stack_keep.append(_t)
            elif _age < _cutoff:
                _stack_keep.append(_t)
            elif holds_live_order(_t):
                report["stack_kept_live_order"] += 1
                _stack_keep.append(_t)
            else:
                report["stack_removed"] += 1

        if not (report["fold_removed"] or report["stack_removed"]):
            return report

        if report["fold_removed"]:
            self._fold_tranches = _fold_keep
            self._tranches_discarded_lifetime = (
                int(
                    as_finite_float(getattr(self, "_tranches_discarded_lifetime", 0))
                    or 0.0
                )
                + report["fold_removed"]
            )
            try:
                self.stats.tranches_discarded_lifetime = (
                    self._tranches_discarded_lifetime
                )
            except AttributeError as exc:
                logger.debug("despawn: stats mirror failed: %s", exc)
        if report["stack_removed"]:
            self._stack_tranches = _stack_keep
            self._stack_discarded = (
                int(as_finite_float(getattr(self, "_stack_discarded", 0)) or 0.0)
                + report["stack_removed"]
            )

        _parked = as_finite_float(getattr(self, "_pending_wire_credits", 0.0)) or 0.0
        _warn = ""
        if not self._fold_tranches and _parked > 1e-9:
            _warn = (
                f" WARNING: ${_parked:.4f} of pending wire credits "
                f"remain parked and the fold queue is now empty, "
                f"which has OPENED the absorb window — the next "
                f"scrum will dump all of it into a single tranche."
            )
        _skipped = ""
        if report["stack_kept_live_order"]:
            _skipped = (
                f" {report['stack_kept_live_order']} aged stack "
                f"tranche(s) KEPT: they hold resting exchange "
                f"orders, and removing a record that owns a "
                f"live order would strand it."
            )
        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"TRANCHES DESPAWNED (>= {_days}d): removed "
                    f"{report['fold_removed']} fold tranche(s) "
                    f"holding ${report['usd_removed']:.4f} and "
                    f"{report['stack_removed']} stack tranche(s). "
                    f"No order was placed or cancelled; holdings, "
                    f"cost basis and target balance are "
                    f"unchanged.{_skipped}{_warn}"
                ),
            )
        except AttributeError as exc:
            logger.debug("despawn: log emit failed: %s", exc)

        logger.info(
            "Bot %s: despawned %d fold + %d stack tranche(s) at >= %d "
            "days (kept %d ageless, %d with live orders)",
            self.bot_id,
            report["fold_removed"],
            report["stack_removed"],
            _days,
            report["ageless_kept"],
            report["stack_kept_live_order"],
        )
        return report

    def close_spent_tranches(self) -> float:
        """Remove each standing tranche whose ``tranche_sale_usd`` is not above zero
        while its ``held_wire_usd`` is, through ``_return_wire_credits_to_pool``.

        Each counts as closed in ``_tranches_closed_lifetime``, and the dollars
        moved to the pool are returned.
        """
        returned = 0.0
        kept: list[dict] = []
        closed = 0
        for _t in self._fold_tranches or []:
            if (
                isinstance(_t, dict)
                and held_wire_usd(_t) > 0.0
                and tranche_sale_usd(_t) <= 0.0
            ):
                returned += self._return_wire_credits_to_pool(_t)
                closed += 1
                continue
            kept.append(_t)
        if closed:
            self._fold_tranches = kept
            self._tranches_closed_lifetime = (
                int(getattr(self, "_tranches_closed_lifetime", 0) or 0) + closed
            )
        return returned

    def retire_unaligned_tranches(self, reason: str = "load") -> dict:
        """Drop the standing tranches whose amount no sale produced, keep the
        aligned ones, and name every drop in ``bot.log`` with its price, its
        units and why it went.

        ``unaligned_fold_tranches`` reads a fold record's own figures against
        the bot's Trading Fee % and spares the records a changed fee setting
        explains, ``unproduced_stack_amount`` reads a rung's size and price, a
        rung holding a venue order is kept so that order is never stranded, and
        every drop counts in ``_tranches_discarded_lifetime`` or
        ``_stack_discarded`` and never in ``_tranches_closed_lifetime``.

        Args:
          reason: what ran the sweep, carried into the log line.

        Returns:
          A report keyed ``fold_removed``, ``fold_kept``, ``stack_removed``,
          ``stack_kept``, ``stack_kept_live_order``, ``usd_removed``,
          ``fee_pct``, ``fee_spared`` and ``refused``. ``fee_spared`` counts the
          records the fee window condemned and the shared-fee reading kept, and
          ``refused`` is True where that count is above zero.
        """
        _fee = as_finite_float(getattr(self.config, "trading_fee_pct", None))
        report = {
            "fold_removed": 0,
            "fold_kept": len(self._fold_tranches or []),
            "stack_removed": 0,
            "stack_kept": len(self._stack_tranches or []),
            "stack_kept_live_order": 0,
            "usd_removed": 0.0,
            "fee_pct": _fee,
            "fee_spared": 0,
            "refused": False,
        }
        _condemned, _spared = unaligned_fold_tranches(self._fold_tranches, _fee)
        report["fee_spared"] = _spared
        report["refused"] = bool(_spared)

        _stack_keep: list[dict] = []
        _stack_dropped: list[tuple[dict, str]] = []
        for _t in self._stack_tranches or []:
            _why = unproduced_stack_amount(_t)
            if not _why:
                _stack_keep.append(_t)
            elif _t.get(STACK_STATUS_KEY) == STACK_STATUS_PENDING and _t.get(
                STACK_ORDER_ID_KEY
            ):
                report["stack_kept_live_order"] += 1
                _stack_keep.append(_t)
            else:
                _stack_dropped.append((_t, _why))

        if not _condemned and not _stack_dropped:
            if report["refused"]:
                self._announce_retirement(reason, report, [], [])
            return report

        _drop_ids = {id(_t) for _t, _why in _condemned}
        self._fold_tranches = [
            _t for _t in self._fold_tranches or [] if id(_t) not in _drop_ids
        ]
        report["fold_removed"] = len(_condemned)
        report["fold_kept"] = len(self._fold_tranches)
        report["usd_removed"] = sum(
            (as_finite_float(_t.get("usd", 0.0)) or 0.0) for _t, _why in _condemned
        )
        self._stack_tranches = _stack_keep
        report["stack_removed"] = len(_stack_dropped)
        report["stack_kept"] = len(_stack_keep)
        if report["fold_removed"]:
            self._tranches_discarded_lifetime = (
                int(as_finite_float(self._tranches_discarded_lifetime) or 0.0)
                + report["fold_removed"]
            )
            try:
                self.stats.tranches_discarded_lifetime = (
                    self._tranches_discarded_lifetime
                )
            except AttributeError as exc:
                logger.debug("retire_unaligned_tranches: stats mirror failed: %s", exc)
        if report["stack_removed"]:
            self._stack_discarded = (
                int(as_finite_float(getattr(self, "_stack_discarded", 0)) or 0.0)
                + report["stack_removed"]
            )
        self._announce_retirement(reason, report, _condemned, _stack_dropped)
        return report

    def _announce_retirement(
        self, reason: str, report: dict, fold: list, stack: list
    ) -> None:
        """Write what ``retire_unaligned_tranches`` dropped to ``bot.log``, each
        record with its price, its units and the reason it went.

        A ``fee_spared`` count above zero names the Trading Fee % and how many
        records it condemned, so the operator reads why those were kept.
        """
        _fold_detail = "; ".join(
            f"ref ${as_finite_float(_t.get('ref', 0.0)) or 0.0:.8f}, "
            f"{as_finite_float(_t.get('units', 0.0)) or 0.0:.8f} units, "
            f"${as_finite_float(_t.get('usd', 0.0)) or 0.0:.4f} — {_why}"
            for _t, _why in fold
        )
        _stack_detail = "; ".join(
            f"${as_finite_float(_t.get(STACK_PRICE_KEY, 0.0)) or 0.0:.8f}, "
            f"{as_finite_float(_t.get(STACK_SIZE_KEY, 0.0)) or 0.0:.8f} units "
            f"— {_why}"
            for _t, _why in stack
        )
        _refusal = ""
        if report["refused"]:
            _refusal = (
                f" {report['fee_spared']} tranche(s) the fee window condemned "
                f"were KEPT: each shares its implied fee with another standing "
                f"tranche, or none passed the window at all, so the reading "
                f"measures a Trading Fee % of {report['fee_pct']} and not the "
                f"records. Lower that setting after a sale and every tranche "
                f"it queued reads short at once."
            )
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"TRANCHES RETIRED ({reason}): dropped "
                f"{report['fold_removed']} fold tranche(s) holding "
                f"${report['usd_removed']:.4f} and {report['stack_removed']} "
                f"stack rung(s) whose amount no sale produced. "
                f"Fold: [{_fold_detail}]. Stack: [{_stack_detail}]. "
                f"{report['fold_kept']} fold tranche(s) and "
                f"{report['stack_kept']} rung(s) kept, "
                f"{report['stack_kept_live_order']} of them holding a venue "
                f"order. These are counted as DISCARDED, never as closed. No "
                f"order was placed or cancelled; holdings, cost basis and "
                f"target balance are unchanged.{_refusal}"
            ),
        )
        logger.info(
            "Bot %s retired %d fold + %d stack record(s) as unaligned "
            "(%s), refused=%s",
            self.bot_id,
            report["fold_removed"],
            report["stack_removed"],
            reason,
            report["refused"],
        )

    def _held_units_now(self) -> tuple[float, int]:
        """The units this bot's restored lots record, and how many lots held no
        readable figure.

        ``_main_lots`` is the held figure on load: ``import_scrumming_state``
        does not restore ``_current_holdings``, which the exchange supplies on
        the next tick, and an unreadable lot is counted beside the total rather
        than added as zero.
        """
        total = 0.0
        unreadable = 0
        for _lot in self._main_lots or []:
            _one = (
                as_finite_float(_lot.get("units")) if isinstance(_lot, dict) else None
            )
            if _one is None or _one < 0.0:
                unreadable += 1
            else:
                total += _one
        return total, unreadable

    def retire_tranches_above_held(self, reason: str = "load") -> dict:
        """Drop the oldest standing tranches until the units they mark no longer
        exceed the units this bot holds, and name every drop in ``bot.log``.

        ``tranches_beyond_held_total`` makes the selection against
        ``_held_units_now``, the fold queue on ``FOLD_AGE_KEY`` and the stack
        orders of ``order_records`` that ``rung_is_pending`` admits on
        ``STACK_AGE_KEY``, each measured
        against that one held total and never summed together; a filled or
        cancelled rung marks no units and is never dropped here, a rung holding
        a resting venue order is kept whatever the arithmetic says, and every
        drop counts in ``_tranches_discarded_lifetime`` or ``_stack_discarded``.

        Args:
          reason: what ran the sweep, carried into the log line.

        Returns:
          A report keyed ``fold_removed``, ``fold_kept``, ``stack_removed``,
          ``stack_kept``, ``stack_not_pending``, ``stack_kept_live_order``,
          ``units_removed``, ``usd_removed``, ``held``, ``held_unreadable``,
          ``fold_marked``, ``stack_marked``, ``ageless``, ``unreadable``,
          ``refused`` and ``breached``. ``stack_not_pending`` counts the rungs
          left out of ``stack_marked``, ``refused`` is True where no held total
          above zero was readable, and ``breached`` is True where the rungs that
          had to be kept still mark more than the held total.
        """
        from ..stack_math import order_records

        _held, _held_unreadable = self._held_units_now()
        _stack = list(self._stack_tranches or [])
        _orders = [
            _one for _t in _stack if isinstance(_t, dict) for _one in order_records(_t)
        ]
        _pending = [_one for _one in _orders if rung_is_pending(_one)]
        _pinned = frozenset(id(_t) for _t in _pending if _t.get(STACK_ORDER_ID_KEY))
        _fold_drop, _fold_read = tranches_beyond_held_total(
            self._fold_tranches, "units", FOLD_AGE_KEY, _held
        )
        _stack_drop, _stack_read = tranches_beyond_held_total(
            _pending, STACK_SIZE_KEY, STACK_AGE_KEY, _held, _pinned
        )
        report = {
            "fold_removed": 0,
            "fold_kept": len(self._fold_tranches or []),
            "stack_removed": 0,
            "stack_kept": len(_stack),
            "stack_not_pending": len(_orders) - len(_pending),
            "stack_kept_live_order": len(_pinned),
            "units_removed": 0.0,
            "usd_removed": 0.0,
            "held": _held,
            "held_unreadable": _held_unreadable,
            "fold_marked": _fold_read["marked"],
            "stack_marked": _stack_read["marked"],
            "ageless": _fold_read["ageless"] + _stack_read["ageless"],
            "unreadable": _fold_read["unreadable"] + _stack_read["unreadable"],
            "refused": bool(_fold_read["refused"] or _stack_read["refused"]),
            "breached": bool(_fold_read["breached"] or _stack_read["breached"]),
        }
        if not _fold_drop and not _stack_drop:
            if report["refused"] and (self._fold_tranches or self._stack_tranches):
                self._announce_held_ceiling(reason, report, [], [])
            return report

        _fold_ids = {id(_t) for _t, _why in _fold_drop}
        self._fold_tranches = [
            _t for _t in self._fold_tranches or [] if id(_t) not in _fold_ids
        ]
        _stack_ids = {id(_t) for _t, _why in _stack_drop}
        self._stack_tranches = [
            _t for _t in self._stack_tranches or [] if id(_t) not in _stack_ids
        ]
        report["fold_removed"] = len(_fold_drop)
        report["fold_kept"] = len(self._fold_tranches)
        report["stack_removed"] = len(_stack_drop)
        report["stack_kept"] = len(self._stack_tranches)
        report["units_removed"] = sum(
            (as_finite_float(_t.get("units")) or 0.0) for _t, _why in _fold_drop
        ) + sum(
            (as_finite_float(_t.get(STACK_SIZE_KEY)) or 0.0) for _t, _why in _stack_drop
        )
        report["usd_removed"] = sum(
            (as_finite_float(_t.get("usd")) or 0.0) for _t, _why in _fold_drop
        )
        if report["fold_removed"]:
            self._tranches_discarded_lifetime = (
                int(as_finite_float(self._tranches_discarded_lifetime) or 0.0)
                + report["fold_removed"]
            )
            try:
                self.stats.tranches_discarded_lifetime = (
                    self._tranches_discarded_lifetime
                )
            except AttributeError as exc:
                logger.debug("retire_tranches_above_held: stats mirror failed: %s", exc)
        if report["stack_removed"]:
            self._stack_discarded = (
                int(as_finite_float(getattr(self, "_stack_discarded", 0)) or 0.0)
                + report["stack_removed"]
            )
        self._announce_held_ceiling(reason, report, _fold_drop, _stack_drop)
        return report

    def retire_tranches_over_spendable(
        self,
        records: list,
        budget_usd: float,
        spendable_usd: float,
        left_out: int = 0,
    ) -> int:
        """Remove ``records``, count them in ``_tranches_discarded_lifetime``, write ``over_spendable_line`` with ``left_out`` to ``bot.log``, and answer how many went."""
        from ..tranche_budget import over_spendable_line

        ids = {id(one) for one in records}
        gone = [one for one in self._fold_tranches if id(one) in ids]
        if not gone:
            return 0
        discarded = int(
            as_finite_float(getattr(self, "_tranches_discarded_lifetime", 0)) or 0.0
        )
        self._fold_tranches = [one for one in self._fold_tranches if id(one) not in ids]
        self._tranches_discarded_lifetime = discarded + len(gone)
        try:
            self.stats.tranches_discarded_lifetime = self._tranches_discarded_lifetime
        except AttributeError as exc:
            logger.debug("retire_tranches_over_spendable: stats mirror failed: %s", exc)
        line = over_spendable_line(
            budget_usd,
            spendable_usd,
            gone,
            len(self._fold_tranches),
            time.time(),
            left_out,
        )
        self._bus.emit("bot.log", bot_id=self.bot_id, message=line)
        logger.info("Bot %s %s", self.bot_id, line)
        return len(gone)

    def _announce_held_ceiling(
        self, reason: str, report: dict, fold: list, stack: list
    ) -> None:
        """Write what ``retire_tranches_above_held`` dropped to ``bot.log``, each
        record with its price, its units, its dollars, its age and why it went.

        An ``ageless`` count above zero names how many records carried no
        readable stamp, so the operator reads that the oldest-first ordering was
        undetermined for that many, a ``stack_not_pending`` count above zero
        names the rungs left out of the stack total, and a ``refused`` or
        ``breached`` reading states that the held total gave the sweep no
        ceiling or that the kept rungs still exceed it.
        """
        from ..tranche_budget import age_text

        _now = time.time()
        _fold_detail = "; ".join(
            f"ref ${as_finite_float(_t.get('ref')) or 0.0:.8f}, "
            f"{as_finite_float(_t.get('units')) or 0.0:.8f} units, "
            f"${as_finite_float(_t.get('usd')) or 0.0:.4f}, "
            f"{age_text(_t, FOLD_AGE_KEY, _now)} — {_why}"
            for _t, _why in fold
        )
        _stack_detail = "; ".join(
            f"${as_finite_float(_t.get(STACK_PRICE_KEY)) or 0.0:.8f}, "
            f"{as_finite_float(_t.get(STACK_SIZE_KEY)) or 0.0:.8f} units, "
            f"{age_text(_t, STACK_AGE_KEY, _now)} — {_why}"
            for _t, _why in stack
        )
        _held_text = f"{report['held']:.8f} units held"
        _notes = ""
        if report["held_unreadable"]:
            _notes += (
                f" {report['held_unreadable']} lot(s) held no readable units "
                f"figure and are not in the held total."
            )
        if report["ageless"]:
            _notes += (
                f" {report['ageless']} record(s) carried no readable date "
                f"stamp. The oldest-first ordering could not place them and "
                f"they were treated as the oldest."
            )
        if report["unreadable"]:
            _notes += (
                f" {report['unreadable']} record(s) held no readable units "
                f"figure and are not in the marked total."
            )
        if report["stack_not_pending"]:
            _notes += (
                f" {report['stack_not_pending']} rung(s) whose status is not "
                f"pending mark no units, are not in the stack total and were "
                f"kept."
            )
        if report["breached"]:
            _notes += (
                " The rungs holding a resting venue order still mark more "
                "units than the bot holds. Those orders were left on the book."
            )
        if report["refused"]:
            _message = (
                f"TRANCHES OVER HELD TOTAL ({reason}): REFUSED, and every "
                f"tranche kept. The bot's restored lots gave {_held_text}, so "
                f"the sweep has no ceiling to measure against. The queue marks "
                f"{report['fold_marked']:.8f} fold units and "
                f"{report['stack_marked']:.8f} stack units across "
                f"{report['fold_kept']} fold tranche(s) and "
                f"{report['stack_kept']} rung(s), every one of them left "
                f"standing. The exchange supplies this bot's holdings on the "
                f"next tick.{_notes}"
            )
        else:
            _message = (
                f"TRANCHES OVER HELD TOTAL ({reason}): dropped "
                f"{report['fold_removed']} fold tranche(s) and "
                f"{report['stack_removed']} stack rung(s) marking "
                f"{report['units_removed']:.8f} units and holding "
                f"${report['usd_removed']:.4f}, the oldest beyond "
                f"{_held_text}. The queue marked "
                f"{report['fold_marked']:.8f} fold units and "
                f"{report['stack_marked']:.8f} stack units before. "
                f"Fold: [{_fold_detail}]. Stack: [{_stack_detail}]. "
                f"{report['fold_kept']} fold tranche(s) and "
                f"{report['stack_kept']} rung(s) kept, "
                f"{report['stack_kept_live_order']} of them holding a venue "
                f"order. Each dropped fold tranche is units this bot sold and "
                f"will not buy back at that price, and each dropped rung is "
                f"units it holds and will not sell at that price. These are "
                f"counted as DISCARDED, never as closed. No order was placed or "
                f"cancelled; holdings, cost basis and target balance are "
                f"unchanged.{_notes}"
            )
        self._bus.emit("bot.log", bot_id=self.bot_id, message=_message)
        logger.info(
            "Bot %s retired %d fold + %d stack record(s) above the held "
            "total (%s), held=%s, refused=%s, breached=%s",
            self.bot_id,
            report["fold_removed"],
            report["stack_removed"],
            reason,
            report["held"],
            report["refused"],
            report["breached"],
        )
