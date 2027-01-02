"""Accumulation Trading Bot — the live Scrum/Fold engine.

Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All
rights reserved.

The core cycle:
  1. delta = (holdings × price) - target
  2. delta > 0 and delta_pct >= interval → SCRUM (sell the excess;
     Fold Tranches spawn at the sale's price)
  3. delta < 0 past the trade trigger, released by the fold chain →
     FOLD (buy the Target Delta, accumulating extra asset)
  4. after a fold: target += the Surplus of the Fold Tranches it paid
     (compound growth)

"""

from __future__ import annotations

import logging
import math
from src.simulator.clone.bubble import clock_time as time
from typing import Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ..exchange.base import ExchangeInterface

from ..core.emit_contracts import FILL_BUY, FILL_SELL, SettledFill, TargetGrowth
from ..core.price_age import PriceRead, ReadMoment
from ..exchange.base import OrderSide, OrderType, order_turn
from ..exchange.ccxt_connector import order_stayed_home
from ..exchange.data_pool import TICKER_TTL_SECONDS
from ..exchange.idempotency import decision_purpose
from .target_bands import at_target_dust_band, empty_position
from .bot_container import (
    BotContainer,
    BotConfig,
    BotMode,
    BotState,
    as_finite_float,
)
from .ta_engine import (
    MIN_CANDLES_FOR_TA,
    Signal,
    VotingEngine,
    VotingSummary,
    SignalDirection,
    candles_from_raw,
    BBProximityResult,
    three_agree,
    two_indicator_ceiling,
    vote_sides,
    weights_from_settings,
)
from .container.config import (
    DETONATION_CONFIDENCE_MIN_DEFAULT,
    PRESS_AGAIN,
    TICK_STOPPED,
    ceiling_multiple,
    target_growth_pct,
)
from .container.order_watch import OrderWatch
from .otd_math import (
    WIRE_ABSENT_PCT,
    DistanceSettingUnreadable,
)
from .stack_math import LADDER_STOPPED, rung_floor_ref
from .indicators.bb_proximity import bb_tolerance_reading
from ..core.settings import DEFAULT_ENABLE_PHANTOMS
from .phantom_balance import (
    TIMEFRAME_SECONDS,
    PhantomBalanceManager,
    TimeframeCoordinator,
    default_phantom_timeframes,
    one_active_phantom_timeframe,
    set_aside_note,
)

from .gate_chain import (
    OVERRIDE_APPLIED_FORMAT,
    TREND_HOLD_OVERRIDE,
    GateContext,
    TrendHoldGate,
    build_scrumming_scrum_chain,
    build_scrumming_fold_chain,
    effective_gate_flags,
)
from .scrumming import (
    CapitalReservationMixin,
    CircuitBreakerMixin,
    ExecutionEngineMixin,
    FoldTrancheAccountingMixin,
    ReconciliationEngineMixin,
    ShadowTrancheMixin,
    SnapshotEmitterMixin,
    StateSerializerMixin,
    TickPhaseMixin,
    WireRoutingMixin,
)
from .scrumming.execution import SettledFillFee
from .scrumming.shadow import REGIME_NONE, regime_of, shadow_units
from .scrumming.sizing import (
    SELF_DESTRUCT_SALE,
    rate_quote,
    rate_symbol,
    rung_floor_units,
)
from .scrumming.snapshots import GATE_CHAIN_EXIT
from .scrumming.snapshots import yes_no as _yes_no
from .scrumming.tick_phases import ENTRY_NO_FILL_EXIT
from .scrumming.fold_tranches import (
    _STRONG_TREND_CANDLES,
    _STRONG_TREND_MIN_BULL_CANDLES,
)
from .scrumming.sizing import (
    EVENT_ID_KEY,
    GROWTH_DUST_USD,
    HEDGE_BUY,
    SIDE_BUY,
    cycle_growth_cap_usd,
    delta_below_interval,
    fold_decision,
    fold_size_taper,
    position_ceiling,
    priced_usd,
    ratio_to_ceiling,
    repeated_fold_decision,
    scrumming_interval_usd,
    target_delta_pct,
    target_delta_usd,
    tranche_sale_usd,
    tranche_wire_share_pct,
)

logger = logging.getLogger("acervator.scrumming")


def vwap_growth_line(
    paid: Sequence[tuple[Optional[float], float]],
    vwap: Optional[float],
    surplus_usd: float,
) -> str:
    """The ``bot.log`` line of what ``paid`` pairs ``below_vwap`` grow of ``surplus_usd``, empty while nothing is held."""
    from .scrumming.sizing import below_vwap

    below = sorted(
        (float(threshold), float(usd))
        for threshold, usd in paid
        if threshold is not None and below_vwap(threshold, vwap)
    )
    if paid and len(below) == len(paid):
        return ""
    if surplus_usd <= GROWTH_DUST_USD:
        return ""
    held = f"the ${surplus_usd:.4f} Surplus grows no Target"
    if not paid:
        return f"TARGET GROWTH HELD: this fill paid no Fold Tranche, so {held}."
    if vwap is None:
        return (
            f"TARGET GROWTH HELD: no venue VWAP is read in this run, so for the "
            f"{len(paid)} Fold Tranche(s) this fill paid {held}."
        )
    others = ", ".join(
        "unread" if threshold is None else f"${float(threshold):.8f}"
        for threshold, _usd in paid
        if threshold is None or not below_vwap(threshold, vwap)
    )
    if not below:
        return (
            f"TARGET GROWTH HELD: none of the {len(paid)} Fold Tranche(s) this fill "
            f"paid sits below the venue VWAP ${vwap:.8f} (Min rebuy {others}), "
            f"so {held}."
        )
    paid_usd = math.fsum(max(0.0, float(usd)) for _threshold, usd in paid)
    below_usd = math.fsum(usd for _threshold, usd in below)
    return (
        f"TARGET GROWTH BELOW VWAP: {len(below)} of the {len(paid)} Fold Tranche(s) "
        f"this fill paid sit below the venue VWAP ${vwap:.8f} (Min rebuy "
        f"{', '.join(f'${one:.8f}' for one, _usd in below)}, lowest first). Their "
        f"${below_usd:.4f} of the ${paid_usd:.4f} paid hold "
        f"${surplus_usd * below_usd / paid_usd if paid_usd > 0.0 else 0.0:.4f} of "
        f"the ${surplus_usd:.4f} Surplus, and the other {len(paid) - len(below)} "
        f"grow nothing (Min rebuy {others})."
    )


class GrowthApplied(float):
    """The USD one ``_apply_fold_target_growth`` call applied, holding its ``TargetGrowth`` as ``record``."""

    record: Optional[TargetGrowth]

    def __new__(cls, applied: float, record: Optional[TargetGrowth]) -> "GrowthApplied":
        value = super().__new__(cls, applied)
        value.record = record
        return value


def surplus_shares(payers: Sequence[tuple[str, float]], surplus_usd: float) -> str:
    """Each ``(event id, usd)`` of ``payers`` with its dollars' share of ``surplus_usd``, for ``target_growth_line``."""
    total = math.fsum(max(0.0, float(usd)) for _name, usd in payers)
    if total <= 0.0:
        return "no Fold Tranche"
    return "; ".join(
        f"the Fold Tranche of {name or 'an unnamed sale'} paid ${float(usd):.4f}, "
        f"share ${surplus_usd * max(0.0, float(usd)) / total:.4f}"
        for name, usd in payers
    )


def target_growth_line(
    growth: TargetGrowth,
    order_id: str,
    consumed_usd: float,
    payers: Sequence[tuple[str, float]] = (),
) -> str:
    """The ``bot.log`` line of one ``TargetGrowth``, naming ``order_id``, ``consumed_usd`` after it and ``surplus_shares`` of ``payers``."""
    head = f"({growth.source}, order {order_id or 'unnamed'})"
    shares = surplus_shares(payers, growth.surplus_usd)
    held = (
        f"${growth.past_cap_usd:.4f} of this fold's Surplus sits past the Cap Room; "
        f"held past the Cap Room now ${growth.held_past_cap_usd:.4f}."
    )
    if growth.applied_usd > 0.0:
        return (
            f"TARGET GROWN {head}: Surplus ${growth.surplus_usd:.4f}, from {shares}. "
            f"Applied ${growth.applied_usd:.4f} (Cap Room ${growth.cap_room_usd:.4f} "
            f"of ${growth.cycle_cap_usd:.4f}). New target ${growth.target_usd:.4f}, "
            f"cycle consumed ${consumed_usd:.4f}. {held}"
        )
    if growth.past_cap_usd > GROWTH_DUST_USD:
        return (
            f"TARGET-GROW HELD {head}: Surplus ${growth.surplus_usd:.4f}, from "
            f"{shares}. The cycle's ${growth.cycle_cap_usd:.4f} cap leaves no Cap "
            f"Room, so no target bump. {held}"
        )
    return (
        f"[COMPOUND SKIPPED] {head}: accum_profit ${growth.gain:.4f} × quote "
        f"{growth.quote_to_usd:.4f} = ${growth.surplus_usd:.4f} — fold produced no "
        f"surplus. No target bump. (This is expected when a fold buys back at cost "
        f"basis or when scrum→fold spread is eaten by fees.)"
    )


#: The gate log key carrying each refusal an override replaced on one side.
OVERRIDES_APPLIED_KEY = "overrides_applied"

#: The gate name the trend-hold override's record entry is written against,
#: read off the gate class so it matches ``ChainResult.overrides_applied``.
_GATE_TREND_HOLD = TrendHoldGate.name

#: Seconds between detonation trigger checks.
_DETONATION_CHECK_INTERVAL_S: float = 3600.0

#: Minimum seconds the detonation bullish latch survives without a check.
_DETONATION_LATCH_MIN_TTL_S: float = 2.0 * _DETONATION_CHECK_INTERVAL_S


def rate_is_fresh(read_at: Optional[ReadMoment]) -> bool:
    """True while a rate read at ``read_at`` is inside the lifetime of a stored price."""
    return read_at is not None and read_at.age_s() <= TICKER_TTL_SECONDS


def market_and_rate(
    market: PriceRead, quote: str, rate_at: Optional[ReadMoment]
) -> tuple[PriceRead, ...]:
    """``market``, and the read of the dollar rate of ``quote`` where it names one."""
    if not quote:
        return (market,)
    return (market, PriceRead(f"the {rate_symbol(quote)} rate", rate_at))


def ladder_held(watch: OrderWatch, hold: str) -> bool:
    """True where ``hold`` is the old price ``watch.aged`` names, the one hold that stops a ladder before it opens."""
    return bool(hold) and hold == watch.aged


def buy_ladder_refusal(
    buy: str,
    stack_mode: bool,
    fold_price: float,
    bought_units: float,
    shadow_units: float,
) -> str:
    """Why a filled ``buy`` opens no Stack ladder, empty where ``_spawn_stack_from_fold``
    opens one."""
    from .scrumming.execution import LADDER_OPENING_BUYS

    if buy not in LADDER_OPENING_BUYS:
        return f"the {buy or 'unnamed'} buy is not one that opens a Stack ladder"
    if not stack_mode:
        return "Stack Mode is off"
    if not fold_price > 0:
        return f"the fill reported no price (${fold_price})"
    if not bought_units > 0:
        return f"the fill reported no units ({bought_units})"
    if not bought_units - shadow_units > 0:
        return (
            f"the Shadow Tranche took all {shadow_units:.8f} of the "
            f"{bought_units:.8f} units this piece bought"
        )
    return ""


_STRONG_TREND_MIN_BULL_SHARE = _STRONG_TREND_MIN_BULL_CANDLES / _STRONG_TREND_CANDLES
"""Share of the last 20 candles that must close up to call it a trend.

WRITTEN AS ITS TWO COUNTS, not as 0.65. The quantity it is compared
against is ``bull_count / len(recent)``, a share, and a threshold on a
share has to be a share too. 13 / 20 is bit-identical to the 0.65 this
line used to hold -- both are 0x1.4cccccccccccdp-1 -- so the comparison
answers exactly as it did, and it now says which 20 candles and how
many of them.

TWO READERS, ONE NUMBER. ``tick`` sets TREND-HOLD from it, and
``_strong_trend_now`` answers the fold-tranche count bound with it. The
literal used to sit in the TREND-HOLD line alone; a second copy inside
the bound would be a second definition of the same phrase.

WHY THIS READING AND NOT ADX, since the file carries both.
``ADXIndicator`` names a ``strong_trend`` detail at ADX >= 35 and
``ADXTrendSuppressionGate`` refuses a SCRUM at ADX >= 30. Neither can
serve as the count bound's exception: the gate refuses the very sell
that would open the extra tranches, and outside the BB Tolerance zone
nothing lifts it.
TREND-HOLD IS lifted: ``tick`` clears it on band travel or on a delta of
twice the interval, and the comment at that arm says it exists to catch
harvests "during strong trends". That is the sell the operator's
exception is about, so that is the reading the exception uses.
"""


#: What ``ScrummingBot._reconcile_stack_tranches_visible`` names its open-order read.
STACK_ORDER_READER = "the read of the Stack Tranche orders"


def _extract_signal_detail(
    summary: Optional["VotingSummary"],
    indicator_name: str,
    detail_key: str,
    default: float = 0.0,
) -> float:
    """Return an indicator's ``detail_key`` from ``summary``, else ``default``."""
    if summary is None:
        return default
    for sig in summary.signals:
        if sig.indicator == indicator_name:
            val = sig.details.get(detail_key, default)
            try:
                return float(val) if val is not None else default
            except (TypeError, ValueError):
                return default
    return default


class ScrummingBot(
    CapitalReservationMixin,
    CircuitBreakerMixin,
    ExecutionEngineMixin,
    FoldTrancheAccountingMixin,
    ReconciliationEngineMixin,
    ShadowTrancheMixin,
    SnapshotEmitterMixin,
    StateSerializerMixin,
    TickPhaseMixin,
    WireRoutingMixin,
    BotContainer,
):
    """Speculative Scrumming auto-trader."""

    #: When the venue answered ``_quote_to_usd``, None before this run read it.
    _quote_rate_read_at: Optional[ReadMoment] = None

    def __init__(
        self,
        config: BotConfig,
        exchange: ExchangeInterface,
        coordinator: Optional[TimeframeCoordinator] = None,
        ta_weights: Optional[dict[str, float]] = None,
        phantom_timeframes: Optional[list[str]] = None,
        enable_phantoms: bool = DEFAULT_ENABLE_PHANTOMS,
        lock_candle_count: Optional[int] = None,
        sim_mode: bool = False,
        capital_registry: Optional[Any] = None,
    ) -> None:
        if config.mode != BotMode.SCRUMMING:
            raise ValueError(
                f"ScrummingBot requires BotMode.SCRUMMING; " f"got {config.mode!r}"
            )
        super().__init__(config, exchange)

        self._target_balance = config.target_balance
        self._current_holdings: float = 0.0
        self._last_price: float = 0.0
        self._initialised = False
        self._invisible = config.visibility == "internal"
        self._sim_mode = bool(sim_mode)
        self._capital_registry = capital_registry
        if self._sim_mode:
            try:
                from ..core.event_bus import EventBus

                self._bus = EventBus()
            except Exception as _bus_exc:
                logger.error(
                    "sim_mode: could not isolate the event bus (%s) — "
                    "refusing to construct the bot rather than emit "
                    "onto the live bus",
                    _bus_exc,
                )
                raise RuntimeError(
                    f"sim bus isolation failed: {_bus_exc}. Refusing to "
                    f"build a sim bot that would emit on the "
                    f"process-wide EventBus."
                ) from _bus_exc

        own_weights = config.own_ta_weights
        if isinstance(own_weights, dict) and own_weights:
            ta_weights = weights_from_settings(own_weights)
        elif own_weights:
            logger.warning(
                "Bot own_ta_weights %r is not a mapping; the stored weights stand",
                own_weights,
            )
        self._ta_weights = ta_weights
        self._voting_engine = VotingEngine(weights=ta_weights)
        self._last_summary: Optional[VotingSummary] = None
        self._reading_key: tuple = ()
        self._vote_candles: list = []
        self.ta_feed: Optional[Any] = None
        from .band_touch import FormingOpen, FormingReach
        from .candle_feed import CandleRepairs

        self._candle_repairs = CandleRepairs()
        self._tick_candles: list = []
        self._forming_open: Optional[FormingOpen] = None
        self._forming_reach: Optional[FormingReach] = None
        self._last_bb: Optional[BBProximityResult] = None
        self._last_gate_state: dict = {
            "scrum_armed": False,
            "fold_armed": False,
            "scrum_blockers": ["pre-tick"],
            "fold_blockers": ["pre-tick"],
            "evaluated_at_tick": 0,
        }
        self._last_gate_light_key: str = ""
        # The refusals this quiet stretch has already written, and the ticks
        # since the last gate row.
        self._gate_row_keys_seen: set = set()
        self._ticks_since_gate_row: int = 0

        self._scrum_chain = build_scrumming_scrum_chain()
        self._fold_chain = build_scrumming_fold_chain()

        # An absent lock_candle_count keeps TimeframeCoordinator's own count.
        _coord_kwargs: dict = {"bus": self._bus}
        if lock_candle_count is not None:
            _coord_kwargs["lock_candle_count"] = max(1, int(lock_candle_count))
        self._coordinator = coordinator or TimeframeCoordinator(**_coord_kwargs)
        self._phantom_mgr = PhantomBalanceManager(self._coordinator)

        try:
            from ..exchange.timeframes import available_timeframes as _avail_tfs

            _offered: Optional[list[str]] = list(_avail_tfs(config.exchange_id))
        except Exception:
            _offered = None
        # No stored selection: one timeframe straight above the bot's own,
        # so a phantom the Comp field could never weigh is never built.
        self._phantom_timeframes = list(
            phantom_timeframes
            or default_phantom_timeframes(config.ta_timeframe, _offered)
        )
        self._phantom_tf_dropped: list[str] = []
        self._phantom_tf_dropped_note: Optional[str] = None
        if _offered is not None:
            _allowed = set(_offered)
            _original = list(self._phantom_timeframes)
            self._phantom_timeframes = [
                tf for tf in self._phantom_timeframes if tf in _allowed
            ]
            self._phantom_tf_dropped = [tf for tf in _original if tf not in _allowed]
            if self._phantom_tf_dropped:
                self._phantom_tf_dropped_note = (
                    f"Phantom timeframes dropped: "
                    f"{', '.join(self._phantom_tf_dropped)} — "
                    f"'{config.exchange_id}' does not serve them. "
                    f"Remaining: {self._phantom_timeframes}."
                )

        _active, _set_aside = one_active_phantom_timeframe(self._phantom_timeframes)
        self._phantom_timeframes = _active
        self._phantom_tf_set_aside: list[str] = _set_aside
        self._phantom_tf_set_aside_note: Optional[str] = (
            set_aside_note(_active[0] if _active else "", _set_aside) or None
        )

        self._phantoms_enabled = enable_phantoms
        self._phantoms_started = False

        self._fold_accumulator: float = 0.0
        self._dist_sets: list[dict] = []
        self._shadow_tranches: list[dict] = []
        self._shadow_regime: str = REGIME_NONE
        self._shadow_regime_ts: float = 0.0
        self._fold_piece_laddered: bool = False
        self._fold_queue_ref_price: float = 0.0

        self._surplus_past_cap_usd: float = 0.0
        self._standing_profits_usd: float = 0.0

        self._hold_tick_counter: int = 0

        self._reconcile_tick_counter: int = 0
        self._reconcile_interval: int = 20
        self._fill_history = None

        self._fold_tranches: list[dict] = []
        self._main_lots: list[dict] = []

        self._last_sell_venue_fee: Optional[SettledFillFee] = None
        self._last_fill_venue_fee: Optional[SettledFillFee] = None
        self.highest_venue_fee_pct: float = 0.0

        self._stack_tranches: list[dict] = []
        self._stack_created: int = 0
        self._stack_discarded: int = 0
        # Epoch second an operator cleared the two counters above, 0.0 when never.
        self._stack_counters_reset_ts: float = 0.0

        self._tranches_created_lifetime: int = 0
        self._tranches_closed_lifetime: int = 0
        self._tranches_malformed_dropped: int = 0
        # Epoch second an operator cleared the three counters above, 0.0 when never.
        self._tranches_counters_reset_ts: float = 0.0
        # Count of SELLS that have opened fold tranches.
        self._scrum_sells_lifetime: int = 0
        # How many of the last 20 candles closed up, 0 until a tick measures it.
        self._last_trend_bull_candles: int = 0

        self._scrum_target_mode: str = "search"
        self._scrum_target_side: Optional[str] = None

        self._manual_fire_pending: bool = False
        self._manual_fire_cancels_resting: bool = False
        self._press_passed_rule_one: bool = False

        self._anchor_target_balance: float = float(config.target_balance)

        # Never-checked defaults for a bot with no saved detonation state.
        self._detonation_last_check_ts: float = 0.0
        self._detonation_last_signal_bullish: bool = False

        # _hedge_balance_initial reads config.hedge_balance, so the seed cannot
        # drift from the ceiling a restart rebuilds.
        self._hedge_bal: float = self._hedge_balance_initial
        self._entry_price: float = 0.0
        self._hedge_trades: int = 0

        self._last_trade_price: float = 0.0
        self._last_trade_side: Optional[str] = None
        self._first_buy_made: bool = False
        self._first_buy_held_exit: str = ""
        self._first_buy_hold_exit: str = ""
        self._first_buy_hold_at_entry: bool = False

        self._hyst_armed_fold_side: bool = False
        self._hyst_armed_scrum_side: bool = False
        self._hyst_ref_fold_side: float = 0.0
        self._hyst_ref_scrum_side: float = 0.0
        self._opposing_fill_price: float = 0.0
        self._opposing_anchor_due: bool = False

        self._quote_to_usd: float = 1.0
        self._quote_to_usd_warned: bool = False

        # The block of the last full check.
        self._full_block_s: float = 0.0
        self._cartridge_reached: bool = False
        # The side whose zone visit is open, as zone_visit answers; "" for none.
        self._zone_visit_side: str = ""
        # stats.total_sells and stats.total_buys at the last zone_visit read.
        self._zone_visit_fills: tuple[int, int] = (0, 0)
        # The vote_boost.ZoneState the last worked tick acted on; None before one.
        self._zone_state: Any = None
        # The zone_phase.ZoneCount the zone_count property last decided; None before one.
        self._zone_count: Any = None
        # The band_touch.BandRead of the last worked read, and this read's BandTouch.
        self._band_read: Any = None
        self._band_touch_now: Any = None

        self._fold_diag_tick: int = 0
        self._fold_diag_last_blocker_set: str = ""

        self._phantom_locked: bool = False
        self._phantom_lock_timeframe: str = ""

        self._smart_wire_mgr = None
        self._retained_this_cycle_usd: float = 0.0
        self._market_pairs_scout = None

        self._crr_token: Optional[str] = None
        self._crr_last_reserved_qty: float = 0.0
        self._exchange_balance_cache: dict[str, tuple[float, float]] = {}
        self._bot_manager = None
        self._boost_fold_q: float = 0.0
        self._boost_fold_ref: float = 0.0
        self._boost_fold_sma: float = 0.0
        self._boost_scrums: int = 0
        self._boost_folds: int = 0

        self._pending_wire_credits: float = 0.0
        self._pending_wire_ledger: list[dict] = []

        self._target_grow_last_side: Optional[str] = None

        self._fold_cycle_cap_consumed: float = 0.0

        self._fold_preview_unreadable_refs: int = 0

        self._fold_preview_unreadable_units: int = 0

        self._below_min_scrum_log_ts: float = 0.0
        self._below_min_fold_log_ts: float = 0.0

        self._cb_hard_tripped: bool = False
        self._cb_hard_tripped_at: float = 0.0
        self._cb_hard_trip_pct: float = 0.0
        self._cb_soft_active_side: Optional[str] = None
        self._cb_soft_cooldown_remaining: int = 0
        self._cb_soft_tripped_at: float = 0.0
        self._cb_soft_trip_pct: float = 0.0
        self._cb_last_candle_ts: float = 0.0
        self._cb_feed_out: bool = False
        self._cb_unreadable_named: tuple = ()

        self._hunger_candles: int = 0
        self._hunger_candle_ts: float = 0.0
        from .scrumming.reentry import REZERO_CONTEXT

        self._zone_reentries: dict[str, int] = dict.fromkeys(REZERO_CONTEXT, 0)

    def note_scrum_retention_usd(self, retained_usd: float) -> None:
        """Increment the per-cycle retained counter used by SWOS."""
        try:
            self._retained_this_cycle_usd += max(0.0, float(retained_usd))
        except Exception as _sup:  # noqa: BLE001
            logger.debug(
                "suppressed in %s: %s: %s",
                "note_scrum_retention_usd",
                type(_sup).__name__,
                _sup,
            )

    def reset_swos_cycle(self) -> None:
        """Reset ``_retained_this_cycle_usd`` to 0, called at Fold execution."""
        self._retained_this_cycle_usd = 0.0

    def set_market_pairs_scout(self, scout) -> None:
        """Attach the process-wide MarketPairsScout; a falsy ``scout`` is a no-op."""
        if not scout:
            return
        self._market_pairs_scout = scout

    def get_target_asset_pairs(self):
        """Return PairSnapshots for this bot's target asset, empty when no scout."""
        _scout = getattr(self, "_market_pairs_scout", None)
        if _scout is None:
            return []
        try:
            _asset = str(getattr(self.config, "target_asset", "") or "").upper()
            _eid = str(getattr(self.config, "exchange_id", "") or "")
            if not _asset:
                return []
            return _scout.pairs_for(_asset, exchange_id=(_eid or None))
        except Exception as _pairs_exc:  # noqa: BLE001
            logger.debug("Bot %s scout query raised: %s", self.bot_id, _pairs_exc)
            return []

    async def _get_cached_exchange_balance(
        self, asset: str, max_age_s: float = 60.0
    ) -> Optional[float]:
        """Return this bot's exchange free-balance for ``asset``.

        A read that raises answers None and warns, naming the venue, the asset
        and the error, because ``_ensure_capital_reservation`` places no claim
        on None.
        """
        _asset = (asset or "").upper()
        if not _asset:
            return None
        _now = time.time()
        _cached = self._exchange_balance_cache.get(_asset)
        if _cached is not None:
            _val, _ts = _cached
            if (_now - _ts) <= max_age_s:
                return _val
        try:
            _bal = await self._get_balance(_asset)
            _free = float(getattr(_bal, "free", 0) or 0)
            self._exchange_balance_cache[_asset] = (_free, _now)
            return _free
        except Exception as _bal_exc:  # noqa: BLE001
            logger.warning(
                "Bot %s could not read its %s balance on %s (%s: %s). "
                "No holdings figure bounds a claim, so no new claim is "
                "placed and no standing one is resized. Retrying next call.",
                self.bot_id,
                _asset,
                str(getattr(self.config, "exchange_id", "") or "an unnamed venue"),
                type(_bal_exc).__name__,
                _bal_exc,
            )
            return None

    def set_bot_manager(self, manager) -> None:
        """Attach the BotManager for cross-bot registry coordination."""
        self._bot_manager = manager

    def fleet_spendable_usd(self) -> Optional[float]:
        """SPENDABLE as ``_bot_manager.spendable_usd`` answers it, None while no manager is attached."""
        reader = getattr(getattr(self, "_bot_manager", None), "spendable_usd", None)
        return as_finite_float(reader()) if callable(reader) else None

    def _sum_sibling_base_currency_claims(self) -> Optional[float]:
        """What the other bots on this exchange have claimed of this bot's
        base-currency pool, asked of the attached BotManager.

        Only the manager holds the fleet, so the figure cannot be computed here.
        None when no manager is attached or the manager could not read every
        sibling; the initial-entry phase refuses on None rather than reading a
        short total as money that is free.
        """
        reader = getattr(
            getattr(self, "_bot_manager", None),
            "sum_sibling_base_currency_claims",
            None,
        )
        if not callable(reader):
            logger.warning(
                "Bot %s has no fleet to ask what the other bots have claimed "
                "of the %s pool, so its free balance cannot be trusted",
                self.bot_id,
                self.config.base_currency,
            )
            return None
        try:
            claimed = reader(
                self.bot_id,
                self.config.exchange_id,
                self.config.base_currency,
            )
        except Exception as _claims_exc:
            logger.warning(
                "Bot %s could not read sibling claims on the %s pool: %s: %s",
                self.bot_id,
                self.config.base_currency,
                type(_claims_exc).__name__,
                _claims_exc,
            )
            return None
        return None if claimed is None else float(claimed)

    def set_target_balance_live(self, new_target: float) -> dict:
        """Apply an operator-initiated Target Balance change, comparing ``new_target``
        against ``_anchor_target_balance`` rather than the grown target.

        Returns:
          {"applied", "old_target", "old_anchor", "new_target",
           "new_anchor", "delta_usd"}

        """
        try:
            nt = float(new_target)
        except (TypeError, ValueError):
            try:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"TARGET BALANCE CHANGE REFUSED: invalid "
                        f"value {new_target!r} — could not coerce "
                        f"to float. Target unchanged at "
                        f"${self._target_balance:.2f}."
                    ),
                )
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "set_target_balance_live",
                    type(_sup).__name__,
                    _sup,
                )
            return {"applied": False, "reason": f"invalid value: {new_target!r}"}
        if nt <= 0:
            try:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"TARGET BALANCE CHANGE REFUSED: must be "
                        f"> 0, got {nt}. Target unchanged at "
                        f"${self._target_balance:.2f}."
                    ),
                )
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "set_target_balance_live",
                    type(_sup).__name__,
                    _sup,
                )
            return {"applied": False, "reason": f"target must be > 0, got {nt}"}

        old_t = float(self._target_balance)
        old_a = float(getattr(self, "_anchor_target_balance", old_t))

        accrued = max(0.0, old_t - old_a)
        if nt > old_a and accrued > 1e-9:
            # Top-up: fresh anchor plus the growth accrued so far.
            self._anchor_target_balance = nt
            self._target_balance = nt + accrued
        else:
            # At or below anchor: target and anchor move together.
            self._target_balance = nt
            self._anchor_target_balance = nt
        try:
            self.config.target_balance = nt
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_set_target_balance",
                type(_sup).__name__,
                _sup,
            )

        try:
            _px = float(getattr(self.stats, "current_price", 0) or 0)
        except Exception:
            _px = 0.0
        pos_val = float(self._current_holdings) * _px if _px > 0 else 0.0
        new_t = float(self._target_balance)
        new_a = float(self._anchor_target_balance)
        delta = new_t - pos_val

        preserved_note = ""
        if new_t != nt:
            preserved_note = (
                f" [top-up preserved ${new_t - new_a:.4f} "
                f"accrued growth: target=${new_t:.4f}]"
            )

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"TARGET BALANCE LIVE UPDATE: ${old_t:.2f} -> "
                f"${new_t:.2f} (anchor ${old_a:.2f} -> "
                f"${new_a:.2f}). Position ${pos_val:.2f} -> "
                f"delta ${delta:+.2f}.{preserved_note} "
                f"Ceiling guards recompute on next tick."
            ),
        )
        logger.info(
            "Bot %s target_balance live-update: target %.2f -> %.2f, "
            "anchor %.2f -> %.2f",
            self.bot_id,
            old_t,
            new_t,
            old_a,
            new_a,
        )

        return {
            "applied": True,
            "old_target": old_t,
            "old_anchor": old_a,
            "new_target": new_t,
            "new_anchor": new_a,
            "delta_usd": delta,
            "preserved_growth": max(0.0, new_t - new_a),
        }

    @property
    def cycle_growth_cap_usd(self) -> float:
        """The per-cycle Growth Rate Cap in USD, based on the cycle-open target.

        Returns:
          The whole cycle's cap in USD, not the remaining headroom. The base is
          ``_target_balance`` minus ``_fold_cycle_cap_consumed``, so the cap cannot
          grow as the cycle consumes it. Unreadable input returns 0.0.

        """
        try:
            _pct = float(target_growth_pct(self.config) or 0.0)
            _target = float(getattr(self, "_target_balance", 0.0) or 0.0)
            _consumed = float(getattr(self, "_fold_cycle_cap_consumed", 0.0) or 0.0)
        except (TypeError, ValueError):
            return 0.0
        if not (
            math.isfinite(_pct) and math.isfinite(_target) and math.isfinite(_consumed)
        ):
            return 0.0
        if _pct <= 0.0:
            return 0.0
        # Never negative: consumption can exceed the target until the next reset.
        return cycle_growth_cap_usd(_target, _consumed, _pct)

    def _apply_fold_target_growth(
        self,
        accum_profit: float,
        source: str,
        *,
        units_bought: float = 0.0,
        units_at_scrum: float = 0.0,
        fill_price: float = 0.0,
        fee_pct: Optional[float] = None,
        wire_share_pct: float = WIRE_ABSENT_PCT,
        payers: Sequence[tuple[str, float]] = (),
    ) -> GrowthApplied:
        """Grow ``_target_balance`` by ``target_growth_applied`` of ``accum_profit`` at
        ``_quote_to_usd``, under ``fold_cap_remaining_usd`` of ``cycle_growth_cap_usd``.

        Answers the USD applied as ``GrowthApplied``, whose ``record`` is the
        ``TargetGrowth`` of ``source`` and the fill's figures, None while
        ``profit_folding_active`` is off.
        """
        from .scrumming.sizing import (
            fold_cap_remaining_usd,
            growth_surplus_usd,
            target_growth_applied,
        )

        order_id = self._settled_order_id()
        if not self.config.profit_folding_active:
            self._emit_growth_line(
                f"[COMPOUND SKIPPED] ({source}, order {order_id or 'unnamed'}): "
                f"profit_folding_active=False — the compound-growth feature is off "
                f"for this bot. No target bump."
            )
            return GrowthApplied(0.0, None)
        quote = float(self._quote_to_usd or 1.0)
        surplus_usd = growth_surplus_usd(accum_profit, quote)
        consumed = float(self._fold_cycle_cap_consumed)
        cycle_cap = self.cycle_growth_cap_usd
        cap_room = fold_cap_remaining_usd(cycle_cap, consumed)
        applied, past_cap = target_growth_applied(surplus_usd, cap_room)
        self._target_balance = float(self._target_balance) + applied
        self._fold_cycle_cap_consumed += applied
        self._fold_accumulator += applied
        self._surplus_past_cap_usd = (
            float(getattr(self, "_surplus_past_cap_usd", 0.0) or 0.0) + past_cap
        )
        if applied > 0.0:
            self._target_grow_last_side = "lower"
        growth = TargetGrowth(
            source=str(source),
            units_bought=float(units_bought),
            units_at_scrum=float(units_at_scrum),
            fill_price=float(fill_price),
            fee_pct=fee_pct,
            wire_share_pct=float(wire_share_pct),
            gain=float(accum_profit),
            quote_to_usd=quote,
            surplus_usd=surplus_usd,
            past_cap_usd=past_cap,
            cycle_cap_usd=float(cycle_cap),
            consumed_usd=consumed,
            cap_room_usd=float(cap_room),
            applied_usd=applied,
            held_past_cap_usd=self._surplus_past_cap_usd,
            target_usd=float(self._target_balance),
        )
        self._emit_growth_line(
            target_growth_line(
                growth, order_id, float(self._fold_cycle_cap_consumed), payers
            )
        )
        try:
            self.stats.surplus_past_cap_usd = self._surplus_past_cap_usd
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_apply_fold_target_growth",
                type(_sup).__name__,
                _sup,
            )
        return GrowthApplied(applied, growth)

    def _fold_threshold(self, tranche: Optional[dict]) -> Optional[float]:
        """``tranche_rebuy_price`` of ``tranche`` at ``opposing_distance_settings`` and ``_last_bb``; None for no tranche or an unreadable distance setting."""
        from .scrumming.sizing import tranche_rebuy_price

        if tranche is None:
            return None
        try:
            distance = self.opposing_distance_settings()
        except DistanceSettingUnreadable:
            return None
        return tranche_rebuy_price(tranche, distance, self._last_bb)

    def _apply_surplus_growth(
        self,
        surplus: float,
        paid: Sequence[tuple[Optional[float], float]],
        source: str,
        *,
        standing_usd: float = 0.0,
        units_bought: float = 0.0,
        units_at_scrum: float = 0.0,
        fill_price: float = 0.0,
        fee_pct: Optional[float] = None,
        wire_share_pct: float = WIRE_ABSENT_PCT,
        names: Sequence[str] = (),
    ) -> GrowthApplied:
        """``_credit_standing_profits`` of the ``standing_profit_share`` of ``surplus``, then ``_apply_fold_target_growth`` of the rest's ``surplus_share_below_vwap``, after ``vwap_growth_line``."""
        from .scrumming.sizing import (
            below_vwap,
            standing_profit_share,
            surplus_share_below_vwap,
        )

        standing_part = surplus * standing_profit_share(paid, standing_usd)
        self._credit_standing_profits(standing_part)
        surplus -= standing_part
        if not paid and standing_usd > 0.0:
            return GrowthApplied(0.0, None)
        vwap = self.venue_vwap()
        line = vwap_growth_line(paid, vwap, surplus * float(self._quote_to_usd or 1.0))
        if line:
            self._emit_growth_line(line)
        share = surplus_share_below_vwap(paid, vwap)
        if share <= 0.0:
            return GrowthApplied(0.0, None)
        payers = [
            (names[at] if at < len(names) else "", float(usd))
            for at, (threshold, usd) in enumerate(paid)
            if below_vwap(threshold, vwap)
        ]
        return self._apply_fold_target_growth(
            surplus * share,
            source,
            units_bought=units_bought,
            units_at_scrum=units_at_scrum,
            fill_price=fill_price,
            fee_pct=fee_pct,
            wire_share_pct=wire_share_pct,
            payers=payers,
        )

    def _emit_growth_line(self, message: str) -> None:
        """Send ``message`` on ``bot.log`` for this bot, and log a bus that raises."""
        try:
            self._bus.emit("bot.log", bot_id=self.bot_id, message=message)
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_apply_fold_target_growth",
                type(_sup).__name__,
                _sup,
            )

    def _preview_fold_growth(
        self,
        plan: list,
        rezero_units: float,
        price: float,
        fee_pct: Optional[float] = None,
    ) -> float:
        """What ``_apply_surplus_growth`` would add for ``tranche_surplus_usd`` of ``plan`` past ``rezero_units`` at ``price``, moving no money."""
        from .scrumming.sizing import (
            fold_cap_remaining_usd,
            standing_profit_share,
            surplus_share_below_vwap,
            target_growth_applied,
            tranche_surplus_usd,
        )
        from .stack_math import is_standing

        _unreadable_refs = 0
        _unreadable_units = 0
        for _t in self._fold_tranches or []:
            if not isinstance(_t, dict):
                continue
            if not math.isfinite(float(_t.get("ref", 0.0) or 0.0)):
                _unreadable_refs += 1
            elif not math.isfinite(float(_t.get("units", 0.0) or 0.0)):
                _unreadable_units += 1
        self._fold_preview_unreadable_refs = _unreadable_refs
        self._fold_preview_unreadable_units = _unreadable_units
        if not self.config.profit_folding_active or not plan:
            return 0.0
        if price <= 0 or rezero_units <= 0:
            return 0.0
        _sources = list(zip(self._planned_fold_sources(plan, None), plan, strict=True))
        _pairs = [
            (self._fold_threshold(source), float(entry["usd"]))
            for source, entry in _sources
            if not is_standing(source)
        ]
        _standing = math.fsum(
            float(entry["usd"]) for source, entry in _sources if is_standing(source)
        )
        _share = surplus_share_below_vwap(_pairs, self.venue_vwap()) * (
            1.0 - standing_profit_share(_pairs, _standing)
        )
        if _share <= 0.0:
            return 0.0
        _surplus = _share * tranche_surplus_usd(
            math.fsum(float(entry["usd"]) for entry in plan),
            rezero_units,
            price,
            fee_pct,
        )
        _applied, _ = target_growth_applied(
            _surplus * float(self._quote_to_usd or 1.0),
            fold_cap_remaining_usd(
                self.cycle_growth_cap_usd, self._fold_cycle_cap_consumed
            ),
        )
        return _applied

    def set_visibility_live(self, new_visibility: str) -> dict:
        """Apply live visibility change (internal ↔ orderbook)."""
        nv = str(new_visibility or "").lower()
        if nv not in ("internal", "orderbook"):
            return {
                "applied": False,
                "reason": f"visibility must be 'internal' or "
                f"'orderbook'; got {new_visibility!r}",
            }
        old_inv = bool(self._invisible)
        self._invisible = nv == "internal"
        try:
            self.config.visibility = nv
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "set_visibility_live",
                type(_sup).__name__,
                _sup,
            )
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"VISIBILITY LIVE UPDATE: {'INVISIBLE' if old_inv else 'ORDERBOOK'}"
                f" -> {'INVISIBLE' if self._invisible else 'ORDERBOOK'}. "
                f"Next order placement uses the new mode."
            ),
        )
        logger.info(
            "Bot %s visibility live: %s -> %s",
            self.bot_id,
            "internal" if old_inv else "orderbook",
            nv,
        )
        return {
            "applied": True,
            "old_invisible": old_inv,
            "new_invisible": self._invisible,
        }

    def set_hedge_rebalance_active_live(self, active: bool) -> dict:
        """Set hedge_rebalance_active on a running bot and arm _hedge_bal.

        Ticking on raises _hedge_bal to _hedge_balance_initial and never lowers
        it; unticking leaves _hedge_bal alone because the arm gate and the
        refill gate both read hedge_rebalance_active first.
        """
        if not isinstance(active, bool):
            return {
                "applied": False,
                "reason": (
                    f"hedge_rebalance_active must be true or false; " f"got {active!r}"
                ),
            }
        old = bool(self.config.hedge_rebalance_active)
        old_reserve = float(getattr(self, "_hedge_bal", 0.0) or 0.0)
        self.config.hedge_rebalance_active = active
        cap = float(self._hedge_balance_initial)
        if active and old_reserve < cap:
            self._hedge_bal = cap
        new_reserve = float(self._hedge_bal)
        if not active:
            note = (
                f"Reserve ${new_reserve:.2f} is kept and frozen; every hedge "
                f"buy and every refill is refused while the box is unticked."
            )
        elif cap <= 0.0:
            note = (
                "Hedge Balance is $0.00, so the hedge budget stays empty and no "
                "fold or hedge buy of this bot's own goes out. Type a Hedge "
                "Balance above zero to arm it."
            )
        else:
            note = (
                f"Reserve armed at ${new_reserve:.2f} against a " f"${cap:.2f} ceiling."
            )
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"HEDGE REBALANCE ACTIVE LIVE UPDATE: {old} -> {active}. "
                f"Reserve ${old_reserve:.2f} -> ${new_reserve:.2f}. {note}"
            ),
        )
        logger.info(
            "Bot %s hedge_rebalance_active live: %s -> %s (reserve %.2f -> %.2f)",
            self.bot_id,
            old,
            active,
            old_reserve,
            new_reserve,
        )
        return {
            "applied": True,
            "old": old,
            "new": active,
            "old_reserve": old_reserve,
            "reserve": new_reserve,
            "cap": cap,
        }

    def set_hedge_balance_live(self, new_hedge_balance: float) -> dict:
        """Store ``new_hedge_balance`` through ``_hedge_balance_initial`` and lower ``_hedge_bal`` to it where the budget sits above it."""
        try:
            nv = float(new_hedge_balance)
        except (TypeError, ValueError):
            return {
                "applied": False,
                "reason": f"hedge_balance must be numeric; "
                f"got {new_hedge_balance!r}",
            }
        if nv < 0:
            return {"applied": False, "reason": f"hedge_balance must be ≥ 0; got {nv}"}
        old_cap = float(getattr(self, "_hedge_balance_initial", 0.0) or 0.0)
        old_reserve = float(getattr(self, "_hedge_bal", 0.0) or 0.0)
        try:
            self._hedge_balance_initial = nv
        except Exception as _wr:
            return {
                "applied": False,
                "reason": (
                    f"hedge_balance is not writable on this config: "
                    f"{type(_wr).__name__}: {_wr}"
                ),
            }
        new_cap = float(self._hedge_balance_initial)
        self._hedge_bal = min(old_reserve, nv)
        new_reserve = float(self._hedge_bal)
        if not self.config.hedge_rebalance_active:
            note = (
                f"${nv:.2f} is stored, and the ceiling stays $0.00 until "
                f"Hedge Rebalance Active is ticked. The hedge budget reads "
                f"${new_reserve:.2f}."
            )
        elif nv == 0.0:
            note = (
                "A $0.00 Hedge Balance is an empty hedge budget, not an off "
                "switch: no fold or hedge buy of this bot's own goes out. "
                "Untick Hedge Rebalance Active to turn the hedge off."
            )
        else:
            note = (
                f"The hedge budget moves from ${old_reserve:.2f} to "
                f"${new_reserve:.2f}, and each sale refills it up to the new "
                f"Hedge Balance."
            )
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"HEDGE BALANCE CAP LIVE UPDATE: ${old_cap:.2f} -> "
                f"${new_cap:.2f}. {note}"
            ),
        )
        logger.info(
            "Bot %s hedge_balance cap live: %.2f -> %.2f",
            self.bot_id,
            old_cap,
            new_cap,
        )
        return {
            "applied": True,
            "old_cap": old_cap,
            "new_cap": new_cap,
            "current_reserve": new_reserve,
        }

    _ARRIVAL_ATOMIC_TOL_USD: float = 1e-6

    @staticmethod
    def _positive_observed_quantity(
        value: Any, label: str
    ) -> tuple[float | None, str | None]:
        """Parse one observed money-path quantity, refusing anything that is not a
        strictly positive finite int or float.

        Returns:
          (number, None) when usable, (None, reason) when refused.

        """
        if type(value) is not int and type(value) is not float:
            return None, (
                f"{label} must be exactly an int or a float, "
                f"not a {type(value).__name__}; got {value!r}"
            )
        try:
            x = float(value)
        except (TypeError, ValueError, OverflowError):
            return None, f"{label} must be numeric; got {value!r}"
        if not math.isfinite(x):
            return None, f"{label} must be finite; got {x!r}"
        if x <= 0:
            return None, f"{label} must be > 0; got {x}"
        return x, None

    @staticmethod
    def _finite_state_number(value: Any, label: str) -> tuple[float | None, str | None]:
        """Coerce one piece of the bot's own state, checking numeric-and-finite only
        so that 0.0 is accepted.

        Returns:
          (number, None) when usable, (None, reason) when refused.

        """
        if type(value) is not int and type(value) is not float:
            return None, (
                f"{label} must be exactly an int or a float, "
                f"not a {type(value).__name__}; got {value!r}"
            )
        try:
            x = float(value)
        except (TypeError, ValueError, OverflowError):
            return None, f"{label} is not numeric; got {value!r}"
        if not math.isfinite(x):
            return None, f"{label} must be finite; got {x!r}"
        return x, None

    @staticmethod
    def _sum_lot_units(lots: Any) -> tuple[float | None, str | None]:
        """Total units the lot ledger holds, refusing instead of raising.

        Returns:
          (total_units, None) when readable, (None, reason) when not.

        """
        total = 0.0
        for _index, _lot in enumerate(lots):
            if type(_lot) is not dict:  # noqa: E721
                return None, (
                    f"_main_lots[{_index}] must be a lot dict; "
                    f"got a {type(_lot).__name__}"
                )
            if "units" not in _lot:
                return None, (f"_main_lots[{_index}] has no usable " f"'units' entry")
            try:
                _units = float(_lot["units"])
            except Exception:  # noqa: BLE001
                return None, (f"_main_lots[{_index}] has no usable " f"'units' entry")
            if not math.isfinite(_units):
                return None, (
                    f"_main_lots[{_index}]['units'] must be " f"finite; got {_units!r}"
                )
            total += _units
        return total, None

    def _credit_stack_tranches(self, units: float, usd: float) -> str:
        """Add each pending ``_stack_tranches`` entry's ``spread_extractor_credit`` share of ``units`` and ``usd`` to its credit keys.

        The mode and end are this bot's ``extractor_credit_spread`` and ``extractor_credit_log_toward``, and the answer names each share for the log line.
        """
        from .extractor_credits import (
            CREDIT_UNITS_KEY,
            CREDIT_USD_KEY,
            SPREAD_LOG,
            log_direction,
            positive_figure,
            spread_extractor_credit,
            spread_mode,
        )
        from .stack_math import STACK_PRICE_KEY, rung_is_pending

        mode = spread_mode(getattr(self.config, "extractor_credit_spread", None))
        toward = log_direction(
            getattr(self.config, "extractor_credit_log_toward", None)
        )
        way = f"log toward {toward}" if mode == SPREAD_LOG else mode
        rungs = [
            rung
            for rung in (getattr(self, "_stack_tranches", None) or [])
            if isinstance(rung, dict)
            and rung_is_pending(rung)
            and positive_figure(rung.get(STACK_PRICE_KEY)) is not None
        ]
        if not rungs:
            return f"No pending Stack Tranche takes an Extractor Credit ({way})"
        prices = [positive_figure(rung.get(STACK_PRICE_KEY)) or 0.0 for rung in rungs]
        named = []
        for rung, price, share in zip(
            rungs, prices, spread_extractor_credit(units, prices, mode, toward)
        ):
            if share <= 0.0:
                continue
            dollars = usd * share / units
            rung[CREDIT_UNITS_KEY] = (
                positive_figure(rung.get(CREDIT_UNITS_KEY)) or 0.0
            ) + share
            rung[CREDIT_USD_KEY] = (
                positive_figure(rung.get(CREDIT_USD_KEY)) or 0.0
            ) + dollars
            named.append(f"${price:.8f} +${dollars:.4f}")
        return (
            f"Extractor Credits spread {way} across {len(named)} Stack "
            f"Tranche(s): {', '.join(named)}"
        )

    def apply_extractor_tranche_return(
        self,
        usd_value: Any,
        source: str,
        base_units: Any,
        ref: str = "",
        value_source: str = "",
    ) -> dict:
        """Book a child Extractor Tranche's profit, lifting holdings, target and anchor
        atomically, then spread it across pending Stack Tranches as Extractor Credits.

        Args:
          usd_value: the profit's dollars, the ``ProfitRaise.usd`` of ``profit_raise``.
          source: short tag naming the child, for the log line.
          base_units: the profit's base units, net of every fee the child paid.
          ref: optional reference recorded on the arrival lot.
          value_source: the ``ProfitRaise.source`` words naming where ``usd_value`` came from.

        Returns:
          {"applied": bool, ...}. On refusal nothing is mutated. The arrival
          adds no delta of its own and no growth cap applies.

        """
        u, _why = self._positive_observed_quantity(usd_value, "usd_value")
        if u is None:
            return {"applied": False, "reason": _why or "usd_value refused"}
        b, _why = self._positive_observed_quantity(base_units, "base_units")
        if b is None:
            return {"applied": False, "reason": _why or "base_units refused"}

        try:
            src = str(source or "?")
        except Exception as _src_exc:  # noqa: BLE001
            return {
                "applied": False,
                "reason": (
                    f"source is not renderable: "
                    f"{type(_src_exc).__name__}: {_src_exc}"
                ),
            }

        try:
            _bot_id = str(getattr(self, "bot_id", "?"))
        except Exception:  # noqa: BLE001
            _bot_id = "?"

        try:

            qrate = float(getattr(self, "_quote_to_usd", 1.0) or 1.0)
        except (TypeError, ValueError, OverflowError):
            return {
                "applied": False,
                "reason": "quote_to_usd is not numeric; cannot price " "the arrival",
            }
        if not math.isfinite(qrate) or qrate <= 0:
            return {
                "applied": False,
                "reason": f"quote_to_usd must be finite and > 0; " f"got {qrate!r}",
            }

        lots = getattr(self, "_main_lots", None)
        if type(lots) is not list:  # noqa: E721
            return {
                "applied": False,
                "reason": (
                    f"_main_lots must be exactly a list, not a "
                    f"{type(lots).__name__}; refusing to book "
                    f"an unattributable arrival"
                ),
            }

        _price_divisor = b * qrate
        if not math.isfinite(_price_divisor) or _price_divisor <= 0.0:
            return {
                "applied": False,
                "reason": (
                    f"base_units x quote_to_usd is not a usable "
                    f"divisor; {b!r} x {qrate!r} = "
                    f"{_price_divisor!r}"
                ),
            }
        arrival_price = u / _price_divisor
        if not math.isfinite(arrival_price) or arrival_price <= 0:
            return {
                "applied": False,
                "reason": f"arrival price not usable; got " f"{arrival_price!r}",
            }

        _t_before, _why = self._finite_state_number(
            getattr(self, "_target_balance", None), "_target_balance"
        )
        if _t_before is None:
            return {"applied": False, "reason": _why or "_target_balance refused"}
        _h_before, _why = self._finite_state_number(
            getattr(self, "_current_holdings", None), "_current_holdings"
        )
        if _h_before is None:
            return {"applied": False, "reason": _why or "_current_holdings refused"}
        _a_before, _why = self._finite_state_number(
            getattr(self, "_anchor_target_balance", None), "_anchor_target_balance"
        )
        if _a_before is None:
            return {
                "applied": False,
                "reason": _why or "_anchor_target_balance refused",
            }

        _tol, _why = self._finite_state_number(
            getattr(self, "_ARRIVAL_ATOMIC_TOL_USD", None), "_ARRIVAL_ATOMIC_TOL_USD"
        )
        if _tol is None or _tol < 0.0:
            return {
                "applied": False,
                "reason": (
                    _why
                    or f"_ARRIVAL_ATOMIC_TOL_USD must be "
                    f"finite and >= 0; got {_tol!r}"
                ),
            }

        _units_before, _why = self._sum_lot_units(lots)
        if _units_before is None:
            return {"applied": False, "reason": _why or "_main_lots is unreadable"}
        _lots_before = len(lots)

        _h_after = _h_before + b
        _t_after = _t_before + u
        _a_after = _a_before + u
        for _field, _value in (
            ("_current_holdings", _h_after),
            ("_target_balance", _t_after),
            ("_anchor_target_balance", _a_after),
        ):
            if not math.isfinite(_value):
                return {
                    "applied": False,
                    "reason": (
                        f"{_field} would become {_value!r}; "
                        f"refusing to write a non-finite "
                        f"balance"
                    ),
                }
        _arrival_lot = {
            "units": b,
            "initial_buy_price": arrival_price,
            "operator_initiated": False,
        }

        # ATOMIC ARRIVAL: four writes, nothing suspends between them.
        lots.append(_arrival_lot)
        self._current_holdings = _h_after
        self._target_balance = _t_after
        self._anchor_target_balance = _a_after
        # END ATOMIC ARRIVAL

        # The child traded on this same venue account, and one pool is shared.
        self._invalidate_symbol_balances(self.config.symbol)
        self._record_venue_units_after_fill(b)
        self._note_uncounted_fill(b)

        try:
            self.config.target_balance = self._target_balance
        except Exception as _mirror_exc:
            logger.debug(
                "Bot %s could not mirror target_balance to config: %s",
                _bot_id,
                _mirror_exc,
            )

        _units_after, _read_why = self._sum_lot_units(lots)
        _ledger_readable = _units_after is not None
        _units_seen = _units_before if _units_after is None else _units_after

        _h_seen, _h_why = self._finite_state_number(
            getattr(self, "_current_holdings", None), "_current_holdings"
        )
        _t_seen, _t_why = self._finite_state_number(
            getattr(self, "_target_balance", None), "_target_balance"
        )
        _a_seen, _a_why = self._finite_state_number(
            getattr(self, "_anchor_target_balance", None), "_anchor_target_balance"
        )
        _state_readable = None not in (_h_seen, _t_seen, _a_seen)
        _state_read_why = _h_why or _t_why or _a_why
        _h_seen = _h_before if _h_seen is None else _h_seen
        _t_seen = _t_before if _t_seen is None else _t_seen
        _a_seen = _a_before if _a_seen is None else _a_seen

        _lot_units_booked = _units_seen - _units_before
        _lot_usd_booked = _lot_units_booked * arrival_price * qrate

        _holdings_usd_added = (_h_seen - _h_before) * arrival_price * qrate
        _target_usd_added = _t_seen - _t_before
        _anchor_usd_added = _a_seen - _a_before

        _lot_gap_usd = _lot_usd_booked - u
        _holdings_gap_usd = _holdings_usd_added - u
        _target_gap_usd = _target_usd_added - u
        _anchor_gap_usd = _anchor_usd_added - u

        _atomic_ok = bool(
            _ledger_readable
            and _state_readable
            and abs(_lot_gap_usd) <= _tol
            and abs(_holdings_gap_usd) <= _tol
            and abs(_target_gap_usd) <= _tol
            and abs(_anchor_gap_usd) <= _tol
        )

        _delta_shift_usd = _holdings_usd_added - _target_usd_added
        _ledger_gap_units = (_units_seen - _h_seen) - (_units_before - _h_before)
        _ledger_gap_usd = _ledger_gap_units * arrival_price * qrate

        _measured = (
            f"lot {_lot_units_booked:.10g} of {b:.10g} units, "
            f"holdings ${_holdings_usd_added:+.6f}, target "
            f"${_target_usd_added:+.6f}, anchor "
            f"${_anchor_usd_added:+.6f}, each against an arrival "
            f"of ${u:.6f}; ledger gap ${_ledger_gap_usd:+.6f}; "
            f"tol ${_tol:g}"
        )
        if not _ledger_readable:
            _measured = f"{_measured}; ledger unreadable: {_read_why}"
        if not _state_readable:
            _measured = f"{_measured}; state unreadable: {_state_read_why}"
        _verdict = (
            f"CHECKED [{_measured}] — both halves booked "
            f"together, so the arrival is neither scrummed nor "
            f"chased"
            if _atomic_ok
            else f"ARRIVAL NOT ATOMIC [{_measured}]"
        )
        try:
            _credit_words = self._credit_stack_tranches(b, u)
        except Exception as _credit_exc:
            _credit_words = (
                f"Extractor Credits not spread: "
                f"{type(_credit_exc).__name__}: {_credit_exc}"
            )
        try:
            self._bus.emit(
                "bot.log",
                bot_id=_bot_id,
                message=(
                    f"EXTRACTOR TRANCHE CONTAINED: profit {b:.10g} "
                    f"{getattr(self.config, 'target_asset', '')} worth "
                    f"+${u:.4f}, {value_source or 'dollars the caller gave'}, "
                    f"from {src} @ ${arrival_price:.8f}. Target "
                    f"${_t_before:.2f} -> ${_t_seen:.2f}, uncapped. "
                    f"Holdings {_h_before:.8f} -> "
                    f"{_h_seen:.8f}. {_credit_words}. Delta shift "
                    f"${_delta_shift_usd:+.6f} — {_verdict}. "
                    f"ref={ref}"
                ),
            )
        except Exception as _log_exc:
            logger.debug("Bot %s containment log line failed: %s", _bot_id, _log_exc)

        try:
            from ..core.signal_contract import emit as _et_emit

            # The target moved by exactly the arrival.
            _et_emit(
                "extractor.02.001.postcondition.tranche_contained",
                actual=_target_usd_added,
                expected=u,
                context={
                    "bot_id": _bot_id,
                    "source": src,
                    "base_units": b,
                    "target_before": _t_before,
                    "target_after": _t_seen,
                    "ref": ref,
                },
            )
            # ``ok`` carries the four per-write terms, so a missing write fails it.
            _et_emit(
                "extractor.02.002.invariant.arrival_atomic",
                actual=_delta_shift_usd,
                expected=0.0,
                ok=_atomic_ok,
                context={
                    "bot_id": _bot_id,
                    "source": src,
                    "lot_units_booked": _lot_units_booked,
                    "lot_units_expected": b,
                    "ledger_units_before": _units_before,
                    "ledger_units_after": _units_seen,
                    "ledger_readable": _ledger_readable,
                    "ledger_read_error": _read_why,
                    "state_readable": _state_readable,
                    "state_read_error": _state_read_why,
                    "arrival_usd": u,
                    "lot_gap_usd": _lot_gap_usd,
                    "holdings_gap_usd": _holdings_gap_usd,
                    "target_gap_usd": _target_gap_usd,
                    "anchor_gap_usd": _anchor_gap_usd,
                    "ledger_gap_usd": _ledger_gap_usd,
                    "tolerance_usd": _tol,
                    "lot_usd_booked": _lot_usd_booked,
                    "holdings_usd_added": _holdings_usd_added,
                    "target_usd_added": _target_usd_added,
                    "anchor_usd_added": _anchor_usd_added,
                    "holdings_before": _h_before,
                    "holdings_after": _h_seen,
                    "arrival_price": arrival_price,
                    "quote_to_usd": qrate,
                    "ref": ref,
                },
            )
        except Exception as _sup:  # noqa: BLE001,S110
            logger.debug(
                "suppressed in %s: %s: %s",
                "apply_extractor_tranche_return",
                type(_sup).__name__,
                _sup,
            )

        # Reported balances are read back from the object, not the values written.
        return {
            "applied": True,
            "mode": "contained",
            "contained_usd": u,
            "base_units": b,
            "arrival_price": arrival_price,
            "new_target_balance": _t_seen,
            "new_anchor_target_balance": _a_seen,
            "new_holdings": _h_seen,
            "main_lots_added": len(lots) - _lots_before,
            "lot_units_booked": _lot_units_booked,
            "lot_gap_usd": _lot_gap_usd,
            "holdings_gap_usd": _holdings_gap_usd,
            "target_gap_usd": _target_gap_usd,
            "anchor_gap_usd": _anchor_gap_usd,
            "ledger_gap_usd": _ledger_gap_usd,
            "ledger_readable": _ledger_readable,
            "state_readable": _state_readable,
            "delta_shift_usd": _delta_shift_usd,
            "atomic": _atomic_ok,
        }

    @order_turn
    async def manual_fire_tranche(self, tranche_index: int) -> dict:
        """Operator-initiated fold-back of a specific tranche, on a price inside the age
        limit.

        Args:
          tranche_index: 0-based index into self._fold_tranches.

        Returns:
          {"applied": True|False, "placed"?: True, "reason"?: str, ...}

        """
        _watch = self.exit_watch(press=True)
        _hold = self.order_refusal(_watch)
        if _hold:
            return self._refuse_tranche_fire(_watch, _hold)
        if not isinstance(tranche_index, int):
            try:
                tranche_index = int(tranche_index)
            except (TypeError, ValueError):
                return {
                    "applied": False,
                    "reason": f"tranche_index must be int; got {tranche_index!r}",
                }
        try:
            ticker = await self._get_ticker(self.config.symbol)
        except Exception as exc:
            return {
                "applied": False,
                "reason": f"ticker fetch failed: {type(exc).__name__}: {exc}",
            }
        price = getattr(ticker, "last", 0) or 0
        if not price or price <= 0:
            return {"applied": False, "reason": "no valid price"}
        await self._refresh_quote_to_usd()
        _watch.reads = self.price_reads(ticker)
        _hold = self.order_refusal(_watch)
        if _hold:
            return self._refuse_tranche_fire(_watch, _hold)

        from .gate_vocabulary import RULE_ONE_PRESS_AGAIN
        from .scrumming.sizing import TRANCHE_REACH_PRESS_AGAIN
        from .vote_boost import FOLD_SIDE

        _rule_one = self._rule_one_refusal(FOLD_SIDE, price)
        if _rule_one:
            _held = f"{_rule_one}. {RULE_ONE_PRESS_AGAIN}"
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"MANUAL TRANCHE FIRE HELD: {_held}.",
            )
            return {"applied": False, "reason": _held}

        if not (0 <= tranche_index < len(self._fold_tranches)):
            return {
                "applied": False,
                "reason": (
                    f"invalid tranche_index {tranche_index} "
                    f"(have {len(self._fold_tranches)} tranches)"
                ),
            }

        tranche = self._fold_tranches[tranche_index]
        cost = tranche_sale_usd(tranche)
        ibp = float(tranche.get("initial_buy_price", tranche.get("ref", 0)) or 0)
        if cost <= 0:
            return {
                "applied": False,
                "reason": f"tranche #{tranche_index+1} has zero USD of its own sale",
            }
        if not self._fill_reaches(tranche, price):
            threshold = self._fold_threshold(tranche)
            reach = (
                "cannot be read"
                if threshold is None
                else f"is ${threshold:.8f} and price ${price:.8f} has not reached it"
            )
            return self._refuse_tranche_fire(
                _watch,
                f"tranche #{tranche_index+1}'s rebuy price {reach}, so a fill now "
                f"would not use it",
                TRANCHE_REACH_PRESS_AGAIN,
            )
        try:
            _wire_share = tranche_wire_share_pct(
                tranche, self.opposing_distance_settings().fee_pct
            )
        except DistanceSettingUnreadable:
            _wire_share = WIRE_ABSENT_PCT

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"MANUAL TRANCHE FIRE: operator requested fold-back "
                f"of tranche #{tranche_index+1} "
                f"(usd ${cost:.4f}, ref ${tranche.get('ref', 0):.8f}, "
                f"IBP ${ibp:.8f}) at current "
                f"${price:.8f}. Bypasses TA/OTD/Target-Delta gates; "
                f"Position Ceiling + fail-closed buy safety still apply."
            ),
        )

        class _ManualTrancheSummary:
            consensus_direction = "manual"
            consensus_confidence = 1.0

            def __repr__(self):
                return "<ManualTrancheFireSummary operator_initiated=True>"

        summary = _ManualTrancheSummary()

        fill_price = await self._execute_buy(
            cost=cost,
            price=price,
            summary=summary,
            trace_context={
                "path": "manual_tranche_fire",
                "tranche_index": tranche_index,
                "tranche_ref": str(tranche.get("ref", "")),
                "tranche_ibp": str(ibp),
            },
            booker="_book_manual_tranche_fill",
            booking={
                "tranche_index": int(tranche_index),
                "cost": float(cost),
                "ibp": float(ibp),
                "ref": float(tranche.get("ref", 0.0) or 0.0),
                "tranche_units": float(tranche.get("units", 0.0) or 0.0),
                "wire_share_pct": float(_wire_share),
                EVENT_ID_KEY: str(tranche.get(EVENT_ID_KEY, "") or ""),
            },
            sources=[tranche],
            decision=repeated_fold_decision([tranche], self._unanswered_sends(SIDE_BUY))
            or fold_decision([tranche]),
            watch=_watch,
        )
        if _watch.refusal:
            return {
                "applied": False,
                "reason": f"{_watch.refusal}. {_watch.press_again()}",
            }
        if _watch.sent and _watch.open_order_hold:
            return {
                "applied": False,
                "placed": True,
                "reason": (
                    f"{_watch.open_order_hold} has no fill yet. "
                    f"It books when the venue reports a fill"
                ),
            }
        if _watch.open_order_hold:
            return {
                "applied": False,
                "reason": f"{_watch.open_order_hold} holds the buy. Nothing is sent",
            }
        if fill_price is None or fill_price <= 0:
            return {
                "applied": False,
                "reason": (
                    "_execute_buy refused or failed (Smart "
                    "Ceiling / fail-closed buy safety / P0b guard, or "
                    "exchange rejection); the Trading Gate Activity names the outcome"
                ),
            }
        return {
            "applied": True,
            "tranche_index": tranche_index,
            "cost_usd": cost,
            "fill_price": float(fill_price),
            "units_returned": float(self._last_buy_filled_units or 0.0),
            "remaining_tranches": len(self._fold_tranches),
        }

    def _refuse_tranche_fire(
        self, watch: OrderWatch, hold: str, tail: str = ""
    ) -> dict:
        """Write one ``MANUAL TRANCHE FIRE REFUSED`` line naming ``hold`` and ``tail``, else
        ``OrderWatch.press_again``, and return ``applied`` False."""
        watch.refusal = hold
        tail = tail or watch.press_again()
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"MANUAL TRANCHE FIRE REFUSED: {hold}. Tranche unchanged. {tail}.",
        )
        return {"applied": False, "reason": f"{hold}. {tail}"}

    async def manual_fire_stack_tranche(self, tranche_index: int) -> dict:
        """Sell Stack Tranche ``tranche_index``'s open units through ``_send_manual_sale``, held to ``_trade_room_units``."""
        from .container.press_outcome import PRESS_BOOKERS, PRESS_FILLED, PRESS_SENT
        from .gate_vocabulary import RULE_ONE_PRESS_AGAIN
        from .scrumming.execution import STACK_FIRE_REFUSAL_HEAD
        from .scrumming.sizing import SIDE_SELL, TRANCHE_REACH_PRESS_AGAIN
        from .stack_math import holds_live_order, rung_open_units
        from .vote_boost import SCRUM_SIDE

        _watch = self.exit_watch(press=True)
        _hold = self.order_refusal(_watch)
        if _hold:
            return self._refuse_stack_fire(_watch, _hold)
        if not isinstance(tranche_index, int):
            try:
                tranche_index = int(tranche_index)
            except (TypeError, ValueError):
                return {
                    "applied": False,
                    "reason": f"tranche_index must be int; got {tranche_index!r}",
                }
        try:
            ticker = await self._get_ticker(self.config.symbol)
        except Exception as exc:
            return {
                "applied": False,
                "reason": f"ticker fetch failed: {type(exc).__name__}: {exc}",
            }
        price = getattr(ticker, "last", 0) or 0
        if not price or price <= 0:
            return {"applied": False, "reason": "no valid price"}
        await self._refresh_quote_to_usd()
        _watch.reads = self.price_reads(ticker)
        _hold = self.order_refusal(_watch)
        if _hold:
            return self._refuse_stack_fire(_watch, _hold)

        _rule_one = self._rule_one_refusal(SCRUM_SIDE, price)
        if _rule_one:
            _held = f"{_rule_one}. {RULE_ONE_PRESS_AGAIN}"
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"MANUAL STACK FIRE HELD: {_held}.",
            )
            return {"applied": False, "reason": _held}

        if not (0 <= tranche_index < len(self._stack_tranches)):
            return {
                "applied": False,
                "reason": (
                    f"invalid tranche_index {tranche_index} "
                    f"(have {len(self._stack_tranches)} Stack Tranches)"
                ),
            }
        rung = self._stack_tranches[tranche_index]
        number = tranche_index + 1
        if holds_live_order(rung):
            return self._refuse_stack_fire(
                _watch,
                f"Stack Tranche #{number} holds a venue order, which a read cancels "
                f"before any sale spends it",
            )
        units = rung_open_units(rung)
        if units <= 0.0:
            return self._refuse_stack_fire(
                _watch,
                f"Stack Tranche #{number} reads {rung.get('status', 'unknown')} and "
                f"holds no open units",
            )
        rung_price = as_finite_float(rung.get("price"))
        if rung_price is None or rung_price <= 0.0 or price < rung_price:
            reach = (
                "cannot be read"
                if rung_price is None or rung_price <= 0.0
                else f"is ${rung_price:.8f} and price ${price:.8f} has not reached it"
            )
            return self._refuse_stack_fire(
                _watch,
                f"Stack Tranche #{number}'s price {reach}, so a sale now would not "
                f"spend it",
                TRANCHE_REACH_PRESS_AGAIN,
            )
        _resting = self._resting_order_for(*PRESS_BOOKERS)
        if _resting is not None:
            return self._refuse_stack_fire(_watch, self.hold_press(_resting))
        _covering = self.press_covering_order(False, price)
        if _covering is not None:
            return self._refuse_stack_fire(_watch, self.hold_press(_covering))

        venue_units = await self._press_venue_units(
            price, f"SELL of Stack Tranche #{number}", True
        )
        if venue_units is None:
            return {"applied": False, "reason": self._press_words()}
        rules = await self._get_market_rules(self.config.symbol)
        sell_amount, refusal = self._manual_sale_plan(price, rules, units)
        if refusal:
            self._refuse_manual_fire(
                SIDE_SELL, refusal, sell_amount, price, STACK_FIRE_REFUSAL_HEAD
            )
            return {"applied": False, "reason": refusal}

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"MANUAL STACK FIRE: operator requested the sale of Stack Tranche "
                f"#{number} ({units:.8f} open units at ${rung_price:.8f}) at current "
                f"${price:.8f}. Bypasses the TA and Target Delta gates; the units "
                f"above the Target bound it."
            ),
        )
        before = getattr(self, "_press_outcome", None)
        await self._send_manual_sale(
            price,
            sell_amount,
            _watch,
            venue_units,
            f"MANUAL STACK FIRE: Stack Tranche #{number}",
            stack_rung=[rung.get("index"), rung.get("opened_ts")],
        )
        outcome = getattr(self, "_press_outcome", None)
        if outcome is None or outcome is before:
            return {"applied": False, "reason": "the sale recorded no outcome"}
        return {
            "applied": outcome.kind == PRESS_FILLED,
            "placed": outcome.kind == PRESS_SENT,
            "reason": outcome.words,
        }

    def _press_words(self) -> str:
        """The newest ``_press_outcome``'s words, else an empty string."""
        outcome = getattr(self, "_press_outcome", None)
        return "" if outcome is None else str(outcome.words)

    def _refuse_stack_fire(self, watch: OrderWatch, hold: str, tail: str = "") -> dict:
        """Write one ``STACK_FIRE_REFUSAL_HEAD`` line naming ``hold`` and ``tail`` and return ``applied`` False."""
        from .scrumming.execution import STACK_FIRE_REFUSAL_HEAD

        watch.refusal = hold
        tail = tail or watch.press_again()
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"{STACK_FIRE_REFUSAL_HEAD}: {hold}. Stack Tranche unchanged. {tail}."
            ),
        )
        return {"applied": False, "reason": f"{hold}. {tail}"}

    def _audit_next_tick(self) -> None:
        """Bring ``tick``'s periodic ``_reconcile_holdings`` to the next tick, ahead of
        every decision that tick takes."""
        self._reconcile_tick_counter = self._reconcile_interval

    async def _book_manual_tranche_fill(
        self,
        units: float,
        fill_price: float,
        asked: float,
        _first: bool,
        *,
        tranche_index: int,
        cost: float,
        ibp: float,
        ref: float,
        tranche_units: float,
        sources: Optional[list] = None,
        wire_share_pct: float = WIRE_ABSENT_PCT,
        **fingerprint: Any,
    ) -> None:
        """Book one settled piece of a manual tranche fire: a lot at ``ibp``, the tranche ``_planned_fold_sources`` finds settled by the share of ``asked`` filled, and growth from ``tranche_surplus_usd`` of that share of ``cost`` and ``held_cycle_profit``.

        A tranche that stays writes ``_note_filled_part``, and one that ends returns its wire credit through ``_return_wire_credits_to_pool``.
        """
        from .scrumming.sizing import (
            TRANCHE_FIRE_SOURCE,
            held_cycle_profit,
            scale_cycle_profit,
            tranche_surplus_usd,
        )
        from .stack_math import is_standing

        rebought_units = float(units)
        _share_filled = min(1.0, rebought_units / asked) if asked > 0 else 1.0
        _cost = float(cost) * _share_filled
        _mf_units = float(tranche_units) * _share_filled
        _mf_fee = self._fold_fee_pct(float(fill_price))
        tranche = self._planned_fold_sources(
            [dict(fingerprint, ref=ref, initial_buy_price=ibp)], sources
        )[0]
        _unreached = tranche is not None and not self._fill_reaches(
            tranche, float(fill_price)
        )
        if _unreached:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"MANUAL TRANCHE FIRE NOT REACHED: the fill at ${fill_price:.8f} "
                    f"sits above tranche #{tranche_index+1}'s rebuy price, so it stays "
                    f"queued as it was, its Wire Credits unspent, and grows nothing."
                ),
            )
            tranche = None
            ibp = float(fill_price)
        _held_units = (
            float(tranche.get("units", 0.0) or 0.0) if tranche is not None else 0.0
        )
        _taken = min(1.0, _mf_units / _held_units) if _held_units > 0.0 else 0.0
        _mf_routed = held_cycle_profit(tranche) * _taken if tranche is not None else 0.0
        _mf_profit = tranche_surplus_usd(
            _cost + _mf_routed, rebought_units, float(fill_price), _mf_fee
        )
        _mf_standing = is_standing(tranche)
        _mf_paid = (
            [(self._fold_threshold(tranche), _cost + _mf_routed)]
            if tranche is not None and not _mf_standing
            else []
        )
        _mf_names = (
            [str(tranche.get(EVENT_ID_KEY, "") or "")]
            if tranche is not None and not _mf_standing
            else []
        )
        try:
            _mf_growth = self._apply_surplus_growth(
                _mf_profit,
                _mf_paid,
                TRANCHE_FIRE_SOURCE,
                standing_usd=_cost + _mf_routed if _mf_standing else 0.0,
                units_bought=rebought_units,
                units_at_scrum=_mf_units,
                fill_price=float(fill_price),
                fee_pct=_mf_fee,
                wire_share_pct=wire_share_pct,
                names=_mf_names,
            )
        except Exception as _mf_exc:  # noqa: BLE001
            _mf_growth = GrowthApplied(0.0, None)
            logger.error(
                "manual tranche fold: target-growth booking FAILED after a "
                "filled buy on %s (%s); the fill stands, the growth was "
                "not applied",
                self.bot_id,
                _mf_exc,
            )
        self._main_lots.append(
            {
                "units": rebought_units,
                "initial_buy_price": ibp,
                "operator_initiated": True,
            }
        )
        _removed_ok = False
        if tranche is None:
            if not _unreached:
                logger.warning(
                    "Bot %s manual_fire_tranche: tranche disappeared "
                    "between dispatch and post-fill; lots updated, "
                    "tranche cleanup skipped; closed-counter NOT bumped.",
                    self.bot_id,
                )
        elif _share_filled >= 1.0:
            tranche["usd"] = max(
                0.0, float(tranche.get("usd", 0.0) or 0.0) - _cost - _mf_routed
            )
            self._return_wire_credits_to_pool(tranche)
            self._fold_tranches = [t for t in self._fold_tranches if t is not tranche]
            _removed_ok = True
        else:
            tranche["usd"] = max(
                0.0, float(tranche.get("usd", 0.0) or 0.0) - _cost - _mf_routed
            )
            scale_cycle_profit(tranche, 1.0 - _taken)
            tranche["units"] = max(
                0.0, float(tranche.get("units", 0.0) or 0.0) - _mf_units
            )
            if tranche["usd"] <= 1e-9 or tranche["units"] <= 1e-12:
                self._return_wire_credits_to_pool(tranche)
                self._fold_tranches = [
                    t for t in self._fold_tranches if t is not tranche
                ]
                _removed_ok = True
            else:
                self._note_filled_part(
                    tranche, _cost, _mf_units, float(fill_price), _mf_fee
                )
        if _removed_ok:
            try:
                self._tranches_closed_lifetime = (
                    int(getattr(self, "_tranches_closed_lifetime", 0) or 0) + 1
                )
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "manual_fire_tranche",
                    type(_sup).__name__,
                    _sup,
                )

        from .tranche_budget import bot_tranche_budget, budget_text

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"MANUAL TRANCHE FIRE COMPLETE: tranche "
                f"#{tranche_index+1} {'stays queued' if _unreached else 'consumed'}. "
                f"${_cost:.4f} → {rebought_units:.6f} units @ "
                f"${fill_price:.8f}, returned to main_lots with "
                f"IBP ${ibp:.8f}. Fold Tranche Budget now "
                f"{budget_text(bot_tranche_budget(self).fold_usd)} across "
                f"{len(self._fold_tranches)} tranche(s)."
            ),
        )
        try:
            self._bus.emit(
                "pnl.event",
                bot_id=self.bot_id,
                data={
                    "kind": "FOLD",
                    "asset": self.config.target_asset,
                    "symbol": self.config.symbol,
                    "units_rebought": float(rebought_units),
                    "fill_price": float(fill_price),
                    "usd_spent": float(_cost) * float(self._quote_to_usd or 1.0),
                    "operator_initiated": True,
                    "manual_kind": "MANUAL_TRANCHE_FOLD",
                    "tranche_ibp": float(ibp),
                    "accum_profit": float(_mf_profit),
                    "growth_applied": float(_mf_growth),
                },
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "manual_fire_tranche",
                type(_sup).__name__,
                _sup,
            )
        self._emit_voting_panel_snapshot_at_fire(
            side="BUY", trade_action="MANUAL_TRANCHE_FOLD"
        )
        self._emit_gate_decision_at_fire(side="BUY", trade_action="MANUAL_TRANCHE_FOLD")
        from .scrumming.sizing import record_event_ids

        self._announce_fill(
            kind="MANUAL_TRANCHE_FOLD",
            side=FILL_BUY,
            units=rebought_units,
            price=fill_price,
            usd=_cost,
            profit=_mf_growth,
            operator_initiated=True,
            fee=self._fill_fee_fields(fill_price),
            spent_event_ids=record_event_ids([] if tranche is None else [tranche]),
            opened_event_ids=self._take_opened_stack_events(),
            growth=_mf_growth.record,
        )

    def update_phantom_config(
        self,
        enable_phantoms: Optional[bool] = None,
        phantom_timeframes: Optional[list[str]] = None,
        lock_candle_count: Optional[int] = None,
    ) -> dict:
        """Live-update phantom configuration.

        Semantics:
          - enable_phantoms: toggles ``_phantoms_enabled``; turning it OFF
            leaves running phantoms alive and only stops new ones spawning.
          - phantom_timeframes: used by the next phantom create pass;
            already started phantoms keep running.
          - lock_candle_count: applied to the TimeframeCoordinator
            immediately.

        Returns:
          A dict of what was applied plus any caveats.

        """
        applied: dict = {}
        caveats: list[str] = []

        if enable_phantoms is not None and enable_phantoms != self._phantoms_enabled:
            was_enabled = self._phantoms_enabled
            self._phantoms_enabled = bool(enable_phantoms)
            applied["enable_phantoms"] = self._phantoms_enabled
            if was_enabled and not self._phantoms_enabled and self._phantoms_started:
                caveats.append(
                    "Phantoms already started; disabled flag prevents "
                    "new phantoms but existing ones continue until bot "
                    "restart."
                )
            if (
                not was_enabled
                and self._phantoms_enabled
                and not self._phantoms_started
            ):
                caveats.append("Phantoms will start on next tick.")

        if phantom_timeframes is not None:
            from ..exchange.timeframes import available_timeframes

            _offered = set(available_timeframes(self.config.exchange_id))
            served = [tf for tf in phantom_timeframes if tf in _offered]
            dropped = [tf for tf in phantom_timeframes if tf not in _offered]
            filtered, set_aside = one_active_phantom_timeframe(served)
            _note = set_aside_note(filtered[0] if filtered else "", set_aside)
            # The set-aside row follows the request even where the active name
            # does not move, so a name he cleared leaves the page.
            self._phantom_tf_set_aside = list(set_aside)
            self._phantom_tf_set_aside_note = _note or None
            if set_aside:
                caveats.append(_note)
            if list(filtered) != list(self._phantom_timeframes):
                self._phantom_timeframes = list(filtered)
                self._phantom_tf_dropped = list(dropped)
                applied["phantom_timeframes"] = list(filtered)
                if self._phantoms_started:
                    caveats.append(
                        "TF set updated; already-started phantoms keep "
                        "their original TFs until bot restart."
                    )
                if dropped:
                    caveats.append(
                        f"Dropped unsupported TFs for "
                        f"{self.config.exchange_id}: {dropped}."
                    )

        if lock_candle_count is not None and self._coordinator is not None:
            new_lc = max(1, int(lock_candle_count))
            if new_lc != getattr(self._coordinator, "lock_candle_count", None):
                self._coordinator.lock_candle_count = new_lc
                applied["lock_candle_count"] = new_lc

        return {"applied": applied, "caveats": caveats}

    @property
    def coordinator(self) -> TimeframeCoordinator:
        return self._coordinator

    @property
    def last_voting_summary(self) -> Optional[VotingSummary]:
        return self._last_summary

    @property
    def scrum_target_mode(self) -> str:
        return self._scrum_target_mode

    async def _get_ticker(self, symbol: Optional[str] = None):
        """Fetch a ticker through ``_data_pool``, else direct from the exchange, and
        ``note_price`` the one of this bot's own market."""
        if symbol is None:
            symbol = self.config.symbol
        if self._data_pool is not None:
            ticker = await self._data_pool.get_or_fetch_ticker(
                self.exchange, self.config.exchange_id, symbol
            )
        else:
            ticker = await self.exchange.get_ticker(symbol)
        if symbol == self.config.symbol:
            self.note_price(ticker)
        return ticker

    def _refresh_phantom_lock(self) -> None:
        """Write ``_phantom_locked`` and ``_phantom_lock_timeframe`` from the
        coordinator's active locks, and clear both where ``_phantoms_enabled``
        is off.

        ``tick`` calls this above the ``scrum_ok`` and ``fold_ok_midline``
        composition, so both gate terms, the hold-summary line and the Phantom
        Bots pages all read one state.
        """
        if not self._phantoms_enabled:
            self._phantom_locked = False
            self._phantom_lock_timeframe = ""
            return
        timeframe = ""
        coordinator = self._coordinator
        if coordinator is not None:
            try:
                timeframe = str(coordinator.active_lock_timeframe() or "")
            except Exception as _lock_exc:
                logger.debug(
                    "Bot %s lock read raised %s: %s",
                    self.bot_id,
                    type(_lock_exc).__name__,
                    _lock_exc,
                )
                timeframe = ""
        self._phantom_locked = bool(timeframe)
        self._phantom_lock_timeframe = timeframe

    def _read_pool_candles(self, raw: Any, timeframe: str) -> list:
        """``CandleRepairs.read`` of the pool rows ``raw``, writing one ``BadCandle.line`` per candle it finds bad."""
        candles, found = self._candle_repairs.read(list(raw or []))
        for bad in found:
            self._bus.emit("bot.log", bot_id=self.bot_id, message=bad.line(timeframe))
        return candles

    async def _refresh_market_reading(
        self,
        symbol: str,
        price: float = 0.0,
        read_at: Optional[ReadMoment] = None,
    ) -> bool:
        """Write ``ta_feed``, ``_forming_open``, ``_vote_candles``, ``_last_summary`` and
        ``_last_bb`` from the pooled candles for ``symbol`` at ``price``, and answer
        whether this read votes.

        ``tick`` calls this above every early return, so the TA-IVP draws this
        read's vote, or the cause ``ta_feed`` names. ``held_open`` keeps the first
        ``price`` read at ``read_at`` inside a candle the pool does not hold yet,
        and the venue's open once it does. ``vote_candles`` fills the intervals
        with no trade and builds the forming candle from that open and ``price``,
        so the vote, the zone, the band touch and New Trading Rule 1 read one candle.
        ``_reading_key`` skips the compute while the copy and the price stand,
        and ``_tick_candles`` keeps the fetched candles for ``_tick_breaker_holds``.
        """
        from .band_touch import MS_PER_S, held_open, held_reach, vote_candles
        from .candle_feed import (
            READ_CANDLES,
            VOTE_CANDLES,
            FeedRead,
            fill_empty_intervals,
            history_candles,
            stop_history,
        )
        from .indicators.zscore import chart_turns

        ta_tf = self.config.ta_timeframe or "1h"
        timeframe_ms = TIMEFRAME_SECONDS.get(ta_tf, TIMEFRAME_SECONDS["1h"]) * MS_PER_S
        read_ms = (time.time() if read_at is None else read_at.wall_s) * MS_PER_S
        self._tick_candles = []
        self._vote_candles = []
        failed: Optional[FeedRead] = None
        raw: list = []
        candles: list = []
        try:
            raw = list(
                await self._get_ohlcv(symbol, timeframe=ta_tf, limit=READ_CANDLES) or []
            )
            candles = self._read_pool_candles(raw[-VOTE_CANDLES:], ta_tf)
        except Exception as exc:
            failed = FeedRead.failed(ta_tf, VOTE_CANDLES, exc)
        self._forming_open = held_open(
            candles, float(price), read_ms, timeframe_ms, self._forming_open
        )
        self._forming_reach = held_reach(
            candles, float(price), self._forming_open, self._forming_reach
        )
        if failed is not None:
            self.ta_feed = failed
            self._last_summary = None
            return False
        self._tick_candles = candles
        intervals = len(fill_empty_intervals(candles, timeframe_ms, VOTE_CANDLES))
        self.ta_feed = FeedRead(ta_tf, VOTE_CANDLES, len(candles), intervals)
        if not self.ta_feed.votes:
            self._last_summary = None
            return False
        now_ms = time.time() * MS_PER_S
        read = vote_candles(
            candles,
            float(price),
            now_ms,
            timeframe_ms,
            VOTE_CANDLES,
            self._forming_open,
        )
        history = vote_candles(
            history_candles(raw),
            float(price),
            now_ms,
            timeframe_ms,
            READ_CANDLES,
            self._forming_open,
        )
        self._vote_candles = read
        self._last_bb = bb_tolerance_reading(
            read,
            self.config.bb_tolerance_pct,
            self.config.bb_landing_strip_candles,
        )
        key = (
            read[0].timestamp,
            read[-1].timestamp,
            read[-1].open,
            read[-1].close,
            read[-1].high,
            read[-1].low,
            len(read),
        )
        if self._last_summary is not None and key == self._reading_key:
            return True
        self._reading_key = key
        try:
            turns = chart_turns(self.config.exchange_id, self.config.symbol, ta_tf)
            history = await stop_history(self._get_ohlcv, symbol, ta_tf, history, turns)
            self._last_summary = self._voting_engine.compute_all(
                read,
                ta_tf,
                symbol=self.config.symbol,
                history=history,
                turns=turns,
            )
        except Exception as exc:
            logger.warning(
                "Bot %s stop_history or voting compute raised %s: %s",
                self.bot_id,
                type(exc).__name__,
                exc,
            )
            self._last_summary = None
            return False
        return True

    async def _get_balance(self, currency: str):
        """Fetch a balance through ``_data_pool``, else a direct exchange call, as
        ``_held_balance`` reads it."""
        if self._data_pool is not None:
            balance = await self._data_pool.get_or_fetch_balance(
                self.exchange, self.config.exchange_id, currency
            )
        else:
            balance = await self.exchange.get_balance(currency)
        return self._held_balance(currency, balance)

    def price_reads(self, ticker: Any = None) -> tuple[PriceRead, ...]:
        """``market_and_rate`` of ``ticker`` and ``_quote_to_usd``, the two figures every
        decision of this bot is sized with."""
        return market_and_rate(
            self.market_read(ticker),
            rate_quote(self.config.symbol),
            self._quote_rate_read_at,
        )

    async def _refresh_quote_to_usd(self) -> Optional[float]:
        """Refresh the cached quote→USD rate unless ``rate_is_fresh``, and hold it at 1.0
        where ``rate_quote`` names none.

        Returns:
          The resolved rate, or ``None`` when the fetch failed and no cached
          rate exists. On failure the cached rate and ``_quote_rate_read_at``
          are preserved and one bot.log warning is emitted.

        """
        quote = rate_quote(self.config.symbol)
        if not quote:
            self._quote_to_usd = 1.0
            return 1.0
        if rate_is_fresh(self._quote_rate_read_at) and self._quote_to_usd > 0:
            return self._quote_to_usd
        try:
            usd_ticker = await self._get_ticker(rate_symbol(quote))
            rate = float(getattr(usd_ticker, "last", 0) or 0)
            if rate > 0:
                self._quote_to_usd = rate
                self._quote_rate_read_at = usd_ticker.read_at
                self._quote_to_usd_warned = False
                return rate
        except Exception as exc:
            if not self._quote_to_usd_warned:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"QUOTE→USD: failed to fetch {rate_symbol(quote)} rate "
                        f"({type(exc).__name__}: {exc}). Falling back to "
                        f"cached rate {self._quote_to_usd:.4f}. Target "
                        f"Balance evaluation may be off until a successful "
                        f"refresh."
                    ),
                )
                self._quote_to_usd_warned = True
        return self._quote_to_usd if self._quote_to_usd > 0 else None

    def _to_usd(self, quote_amount: float) -> float:
        """Convert a quote-currency amount to USD using ``_quote_to_usd``."""
        try:
            return float(quote_amount) * float(self._quote_to_usd or 1.0)
        except (TypeError, ValueError):
            return 0.0

    def _from_usd(self, usd_amount: float) -> float:
        """Convert a USD amount into quote-currency units, 0.0 when the rate is
        unusable and the caller must check.
        """
        try:
            rate = float(self._quote_to_usd or 0)
            if rate <= 0:
                return 0.0
            return float(usd_amount) / rate
        except (TypeError, ValueError, ZeroDivisionError):
            return 0.0

    @order_turn
    async def self_destruct(
        self,
        confirmation_token: str = "",
        keep_running: bool = False,
    ) -> dict:
        """Aggressive full-position exit.

        Returns dict:
            {"ok": bool, "reason": str, "sold_qty": float,
             "sold_usd": float, "fill_price": float}

        """
        if confirmation_token != "SELF-DESTRUCT":  # noqa: S105  # nosec B105
            try:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        "SELF-DESTRUCT REFUSED (entry guard): "
                        "confirmation_token must equal "
                        "'SELF-DESTRUCT' (case-sensitive). "
                        "No state changed."
                    ),
                )
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "self_destruct",
                    type(_sup).__name__,
                    _sup,
                )
            return {
                "ok": False,
                "reason": (
                    "self_destruct refused: confirmation_token "
                    "must equal 'SELF-DESTRUCT' (case-sensitive)"
                ),
                "sold_qty": 0.0,
                "sold_usd": 0.0,
                "fill_price": 0.0,
            }

        _watch = self.exit_watch(press=True)
        _hold = self.order_refusal(_watch)
        if _hold:
            return self._refuse_self_destruct(_hold)

        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    "SELF-DESTRUCT armed. Querying exchange for "
                    "current holdings before market-sell..."
                ),
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "self_destruct", type(_sup).__name__, _sup
            )

        from ..exchange.api_logger import asked_because

        try:
            with asked_because(
                f"the units Self-Destruct sells of bot {self.bot_id}",
                "Self-Destruct was confirmed",
            ):
                bal = await self._get_balance(self.config.target_asset)
            units = float(getattr(bal, "total", 0) or bal.free or 0)
        except Exception as exc:
            try:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SELF-DESTRUCT REFUSED (balance fetch): "
                        f"exchange.get_balance("
                        f"{self.config.target_asset!r}) raised "
                        f"{type(exc).__name__}: {exc}. State "
                        f"unchanged. Retry when exchange is "
                        f"reachable."
                    ),
                )
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "self_destruct",
                    type(_sup).__name__,
                    _sup,
                )
            return {
                "ok": False,
                "reason": (
                    f"self_destruct refused: balance fetch "
                    f"raised {type(exc).__name__}: {exc}"
                ),
                "sold_qty": 0.0,
                "sold_usd": 0.0,
                "fill_price": 0.0,
            }

        from .gate_vocabulary import open_order_hold
        from .scrumming.sizing import SIDE_SELL

        units += shadow_units(self._shadow_tranches)
        _open_units = self._open_order_units(SIDE_SELL)
        _holder = self._farthest_open_order(SIDE_SELL)
        if _holder is not None and units - _open_units <= 0:
            _held = (
                f"the {_open_units:.8f} units in open sales this bot sent, the "
                f"farthest {open_order_hold(_holder)}, hold all {units:.8f} units, "
                f"so nothing more is sold"
            )
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"SELF-DESTRUCT HELD: {_held}. State NOT cleared.",
            )
            self._emit_trade_notification("SELF_DESTRUCT", "REFUSED", _held)
            return {
                "ok": False,
                "reason": _held,
                "sold_qty": 0.0,
                "sold_usd": 0.0,
                "fill_price": 0.0,
            }
        _venue_total = units
        units -= _open_units
        if units <= 0:
            self._main_lots = []
            try:
                self._tranches_closed_lifetime = int(
                    getattr(self, "_tranches_closed_lifetime", 0) or 0
                ) + len(self._fold_tranches)
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "self_destruct",
                    type(_sup).__name__,
                    _sup,
                )
            for _cleared in self._fold_tranches:
                self._return_wire_credits_to_pool(_cleared)
            self._fold_tranches = []
            self._current_holdings = 0.0
            try:
                if not keep_running:
                    await self.pause()
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "self_destruct",
                    type(_sup).__name__,
                    _sup,
                )
            try:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        "SELF-DESTRUCT: exchange holdings already 0. "
                        "State cleared; bot "
                        + ("PAUSED" if not keep_running else "kept RUNNING")
                        + "."
                    ),
                )
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "self_destruct",
                    type(_sup).__name__,
                    _sup,
                )
            return {
                "ok": True,
                "reason": "no holdings to sell",
                "sold_qty": 0.0,
                "sold_usd": 0.0,
                "fill_price": 0.0,
            }

        try:
            ticker = await self._get_ticker(self.config.symbol)
            ref_price = float(ticker.last)
        except Exception:
            ref_price = float(self._last_trade_price or 0)

        from ..exchange.base import OrderSide, OrderType

        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"SELF-DESTRUCT FIRING: market-sell {units:.8f} "
                    f"{self.config.target_asset} (~${units * ref_price:.2f}) "
                    f"on {self.config.symbol}. All auto gates bypassed."
                    + (
                        ""
                        if _holder is None
                        else f" The {_open_units:.8f} units in open sales this bot "
                        f"sent stay at the venue, the farthest "
                        f"{open_order_hold(_holder)}."
                    )
                ),
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "self_destruct", type(_sup).__name__, _sup
            )
        try:
            self._emit_trade_notification(
                "SELF_DESTRUCT", "SENT", f"{units:.6f} {self.config.target_asset}"
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "self_destruct", type(_sup).__name__, _sup
            )
        await self._exit_spread_note(ref_price, "SELF-DESTRUCT")

        try:
            order = await self.guarded_place_order(
                symbol=self.config.symbol,
                side=OrderSide.SELL,
                order_type=OrderType.MARKET,
                amount=units,
                price=None,
                purpose=decision_purpose(SELF_DESTRUCT_SALE),
                watch=_watch,
                below_target="Self Destruct",
            )
        except Exception as exc:
            _home = order_stayed_home(exc)
            if not _home:
                self._audit_next_tick()
            if not _home and not keep_running:
                await self.pause()
            try:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SELF-DESTRUCT FAILED: order raised "
                        f"{type(exc).__name__}: {exc}. State "
                        f"NOT cleared — operator must investigate. "
                        + (
                            "Nothing was sold and the bot is left as it was."
                            if _home
                            else "The sale may be at the venue, so the bot stays "
                            "paused until Start."
                        )
                    ),
                )
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "self_destruct",
                    type(_sup).__name__,
                    _sup,
                )
            return {
                "ok": False,
                "reason": f"order raised: {type(exc).__name__}: {exc}",
                "sold_qty": 0.0,
                "sold_usd": 0.0,
                "fill_price": 0.0,
            }

        if order is None:
            if _watch.refusal:
                return self._refuse_self_destruct(_watch.refusal)
            try:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        "SELF-DESTRUCT FAILED: exchange returned no "
                        "order. State NOT cleared."
                    ),
                )
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "self_destruct",
                    type(_sup).__name__,
                    _sup,
                )
            return {
                "ok": False,
                "reason": "exchange returned no order",
                "sold_qty": 0.0,
                "sold_usd": 0.0,
                "fill_price": 0.0,
            }

        if not keep_running:
            await self.pause()
        self._return_shadows_to_lots("self-destruct")
        fill_amount, fill_price, _ = await self._settled_fill(
            order, self.config.symbol, units, ref_price, label="SELF-DESTRUCT"
        )
        _destruct = {"keep_running": bool(keep_running)}
        self._hold_resting_order(
            order, "_book_self_destruct", "sell", fill_amount, fill_price, _destruct
        )
        if fill_amount <= 0:
            try:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SELF-DESTRUCT SENT, NO FILL REPORTED: market-sell "
                        f"{units:.8f} {self.config.target_asset} was accepted and "
                        f"the exchange reported no filled amount. Nothing was "
                        f"cleared or counted. Any fill books at the next worked "
                        f"tick, and a paused bot works none until Start."
                    ),
                )
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "self_destruct",
                    type(_sup).__name__,
                    _sup,
                )
            return {
                "ok": False,
                "reason": "the exchange reported no filled amount; "
                "any fill books at the next worked tick",
                "sold_qty": 0.0,
                "sold_usd": 0.0,
                "fill_price": 0.0,
            }
        return await self._book_self_destruct(
            fill_amount,
            fill_price or ref_price,
            self._order_asked_units(self._last_settled_order or order, units),
            True,
            venue_units=_venue_total,
            **_destruct,
        )

    def tick_stop_reason(self) -> str:
        """``TICK_STOPPED`` while ``_pause_event`` is shut or ``_stop_event`` is set,
        and empty while a tick may send."""
        shut = self._stop_event.is_set() or not self._pause_event.is_set()
        return TICK_STOPPED if shut else ""

    def _refuse_self_destruct(self, hold: str) -> dict:
        """Write one ``SELF-DESTRUCT FAILED`` line and one ``REFUSED`` trade line naming
        ``hold``, and answer the result ``self_destruct`` returns for a refused press.
        """
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"SELF-DESTRUCT FAILED: refused: {hold}. State NOT cleared. "
                f"{PRESS_AGAIN}."
            ),
        )
        self._emit_trade_notification("SELF_DESTRUCT", "REFUSED", hold)
        return {
            "ok": False,
            "reason": f"{hold}. {PRESS_AGAIN}",
            "sold_qty": 0.0,
            "sold_usd": 0.0,
            "fill_price": 0.0,
        }

    async def _book_self_destruct(
        self,
        units: float,
        fill_price: float,
        _asked: float,
        _first: bool,
        *,
        keep_running: bool,
        venue_units: Optional[float] = None,
    ) -> dict:
        """Book one settled piece of a self-destruct sale: lots off highest price first,
        the fold queue cleared; ``self_destruct`` pauses the bot and no piece does.

        ``venue_units`` is the venue reading taken before the order, None for a later
        piece, which moves ``_audited_venue_units`` by ``units``.
        """
        fill_amount = float(units)
        fill_usd = fill_amount * fill_price * float(self._quote_to_usd or 1.0)

        self._take_filled_units_off_lots(fill_amount)
        try:
            self._tranches_closed_lifetime = int(
                getattr(self, "_tranches_closed_lifetime", 0) or 0
            ) + len(self._fold_tranches)
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "self_destruct", type(_sup).__name__, _sup
            )
        from .scrumming.sizing import record_event_ids

        _cleared_events = record_event_ids(self._fold_tranches)
        for _cleared in self._fold_tranches:
            self._return_wire_credits_to_pool(_cleared)
        self._fold_tranches = []
        self._current_holdings = max(0.0, self._current_holdings - fill_amount)
        if venue_units is not None:
            self._record_audited_venue_units(venue_units - fill_amount)
        else:
            self._record_venue_units_after_fill(-fill_amount)
        # The exchange holds units the surviving lots do not account for, so the
        # shortfall is added at the fill price.
        _sd_book_units = sum(
            float(_lot.get("units", 0.0) or 0.0)
            for _lot in self._main_lots
            if isinstance(_lot, dict)
        )
        if self._current_holdings - _sd_book_units > 1e-12:
            self._main_lots.append(
                {
                    "units": self._current_holdings - _sd_book_units,
                    "initial_buy_price": fill_price,
                    "self_destruct_remnant": True,
                }
            )
        self._last_trade_side = "SCRUM"
        self._last_trade_price = fill_price
        self._reset_opposing_hysteresis_after_fill()
        try:
            self.stats.total_scrummed_usd += fill_usd
            self.note_scrum_retention_usd(fill_usd)
            self._count_trade_volume(fill_amount, fill_price)
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "self_destruct", type(_sup).__name__, _sup
            )

        try:
            self._emit_voting_panel_snapshot_at_fire(
                side="SELL", trade_action="SELF_DESTRUCT"
            )
            self._emit_gate_decision_at_fire(side="SELL", trade_action="SELF_DESTRUCT")
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "self_destruct", type(_sup).__name__, _sup
            )
        try:
            self._announce_fill(
                kind="SELF_DESTRUCT",
                side=FILL_SELL,
                units=fill_amount,
                price=fill_price,
                usd=fill_usd,
                profit=0.0,
                operator_initiated=True,
                fee=self._fill_fee_fields(fill_price),
                spent_event_ids=_cleared_events,
                opened_event_ids=(),
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "self_destruct", type(_sup).__name__, _sup
            )
        try:
            self._emit_trade_notification(
                "SELF_DESTRUCT",
                "FILLED",
                f"{fill_amount:.6f} @ ${fill_price:.8f} = ${fill_usd:.2f}",
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "self_destruct", type(_sup).__name__, _sup
            )
        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"SELF-DESTRUCT COMPLETE: sold {fill_amount:.8f} "
                    f"@ ${fill_price:.8f} = ${fill_usd:.2f}. "
                    f"Internal state cleared. Bot "
                    + (
                        "kept RUNNING"
                        if keep_running or self._pause_event.is_set()
                        else "PAUSED"
                    )
                    + "."
                    + (
                        f" {self._current_holdings:.8f} "
                        f"{self.config.target_asset} the exchange did not sell "
                        f"are kept as one lot at the fill price."
                        if self._current_holdings > 0
                        else ""
                    )
                ),
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s", "self_destruct", type(_sup).__name__, _sup
            )

        return {
            "ok": True,
            "reason": "self-destruct complete",
            "sold_qty": fill_amount,
            "sold_usd": fill_usd,
            "fill_price": fill_price,
        }

    def _hunger_floor_skew(self) -> float:
        """Return ``hunger_skew`` for ``_hunger_candles`` at this bot's two figures."""
        from .vote_floor import hunger_skew

        return hunger_skew(self.config, self._hunger_candles)

    def _count_hunger_candle(
        self, candles: list, signals: Sequence[Signal], *, in_zone: bool
    ) -> None:
        """Add one to ``_hunger_candles`` for each newer candle ``candles`` ends on
        while ``in_zone``; ``_hunger_candle_ts`` holds the last one."""
        from .vote_floor import HungerCount, confidence_floor, count_hunger_candle

        before = self._hunger_floor_skew()
        counted = count_hunger_candle(
            HungerCount(self._hunger_candles, self._hunger_candle_ts),
            candles,
            in_zone=in_zone,
        )
        self._hunger_candles, self._hunger_candle_ts = counted.candles, counted.stamp
        after = self._hunger_floor_skew()
        if after != before:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"HUNGER: {self._hunger_candles} candle(s) past the "
                    f"opposing trade distance and inside the band, with no "
                    f"fill. Hunger adds {after:+.2f} to the floor skew, which "
                    f"alone puts the confidence floor at "
                    f"{confidence_floor(signals, 0.0, after):.4f}."
                ),
            )

    def _sate_hunger(self, cause: str) -> None:
        """Zero ``_hunger_candles`` and ``_hunger_candle_ts``.

        A SATIETY line names ``cause`` when ``_hunger_floor_skew`` was above zero.
        """
        held = self._hunger_floor_skew()
        if held > 0.0:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"SATIETY: {cause}. Hunger returns to zero after "
                    f"{self._hunger_candles} idle candle(s), and its "
                    f"{held:+.2f} floor skew ends."
                ),
            )
        self._hunger_candles = 0
        self._hunger_candle_ts = 0.0

    def _write_clock_figures(
        self, fill: SettledFill, order_id: str, filled: float, rests: bool
    ) -> None:
        """Run ``_sate_hunger`` for ``fill``, then write the mixin's clock figures."""
        self._sate_hunger(f"a {fill.type} fill")
        super()._write_clock_figures(fill, order_id, filled, rests)

    def _update_opposing_hysteresis_state(
        self, delta: float, current_price: float
    ) -> None:
        """Per-tick arm and disarm of the opposing-direction hysteresis state.

        Behavior:
          • After a SCRUM: the FOLD side arms when ``delta`` crosses
            negative and disarms when it returns non-negative.
          • After a FOLD: the SCRUM side arms when ``delta`` crosses
            positive and disarms when it returns non-positive.

        ``_hyst_ref_*_side`` is ``_opposing_pivot``, the previous scrum or fold
        fill price the opposing price distance is measured from.

        """
        try:
            _px = float(current_price)
        except (TypeError, ValueError):
            return
        if _px <= 0:
            return
        self._settle_opposing_anchor()

        if self._last_trade_side == "SCRUM":
            if delta < 0:
                if not self._hyst_armed_fold_side:
                    self._hyst_armed_fold_side = True
                    self._hyst_ref_fold_side = self._opposing_pivot(_px)
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"FOLD-side hysteresis ARMED: target delta "
                            f"crossed negative after recent SCRUM. "
                            f"Pivot ref = ${self._hyst_ref_fold_side:.8f}. "
                            f"FOLD now requires a price drop of "
                            f"{self._pivot_distance_text()} from this pivot."
                        ),
                    )
            else:
                if self._hyst_armed_fold_side:
                    self._hyst_armed_fold_side = False
                    self._hyst_ref_fold_side = 0.0
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            "FOLD-side hysteresis DISARMED: target "
                            "delta returned non-negative. Gate cleared "
                            "until delta drifts negative again."
                        ),
                    )
            if self._hyst_armed_scrum_side:
                self._hyst_armed_scrum_side = False
                self._hyst_ref_scrum_side = 0.0
        elif self._last_trade_side == "FOLD":
            if delta > 0:
                if not self._hyst_armed_scrum_side:
                    self._hyst_armed_scrum_side = True
                    self._hyst_ref_scrum_side = self._opposing_pivot(_px)
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            f"SCRUM-side hysteresis ARMED: target delta "
                            f"crossed positive after recent FOLD. "
                            f"Pivot ref = ${self._hyst_ref_scrum_side:.8f}. "
                            f"SCRUM now requires a price rise of "
                            f"{self._pivot_distance_text()} from this pivot."
                        ),
                    )
            else:
                if self._hyst_armed_scrum_side:
                    self._hyst_armed_scrum_side = False
                    self._hyst_ref_scrum_side = 0.0
                    self._bus.emit(
                        "bot.log",
                        bot_id=self.bot_id,
                        message=(
                            "SCRUM-side hysteresis DISARMED: target "
                            "delta returned non-positive. Gate cleared "
                            "until delta drifts positive again."
                        ),
                    )
            if self._hyst_armed_fold_side:
                self._hyst_armed_fold_side = False
                self._hyst_ref_fold_side = 0.0
        else:
            self._hyst_armed_fold_side = False
            self._hyst_armed_scrum_side = False
            self._hyst_ref_fold_side = 0.0
            self._hyst_ref_scrum_side = 0.0

    def _opposing_pivot(self, price: float) -> float:
        """``_opposing_fill_price`` while it holds a fill price, else ``price``."""
        held = float(getattr(self, "_opposing_fill_price", 0.0) or 0.0)
        return held if math.isfinite(held) and held > 0.0 else float(price)

    def _settle_opposing_anchor(self) -> None:
        """Copy ``_last_trade_price`` into ``_opposing_fill_price`` once per reset.

        ``_reset_opposing_hysteresis_after_fill`` sets ``_opposing_anchor_due``.
        """
        if not getattr(self, "_opposing_anchor_due", False):
            return
        self._opposing_anchor_due = False
        fill = float(getattr(self, "_last_trade_price", 0.0) or 0.0)
        if math.isfinite(fill) and fill > 0.0:
            self._opposing_fill_price = fill

    def _announce_fill(self, **fill: Any) -> None:
        """Hand the fill's signed units to ``_note_uncounted_fill``, run ``_settle_opposing_anchor``, the container's ``_announce_fill``, then ``_book_hedge_budget``.

        A booking that sets ``_last_trade_price`` sets it before it calls
        ``_announce_fill``. The fill's side ends its count in ``_zone_reentries``.
        """
        from .scrumming.sizing import SIDE_SELL

        bought = fill.get("side") == FILL_BUY
        self._zone_reentries[SIDE_BUY if bought else SIDE_SELL] = 0
        units = as_finite_float(fill.get("units")) or 0.0
        self._note_uncounted_fill(units if bought else -units)
        self._settle_opposing_anchor()
        super()._announce_fill(**fill)
        self._book_hedge_budget(
            str(fill["kind"]),
            fill["side"] != FILL_BUY,
            float(fill["units"]),
            float(fill["price"]),
        )

    def _book_hedge_budget(
        self, kind: str, sold: bool, units: float, price: float
    ) -> None:
        """Move ``_hedge_bal`` by ``hedge_budget_after`` while hedging is on, then read ``_entry_price`` again off ``_main_lots``."""
        from .scrumming.sizing import average_entry_price, hedge_budget_after

        entry_before = self._entry_price
        entry_after = average_entry_price(self._main_lots)
        if self.config.hedge_rebalance_active and kind != "ENTRY":
            budget_before = self._hedge_bal
            value_usd = priced_usd(units, price, float(self._quote_to_usd or 1.0))
            self._hedge_bal = hedge_budget_after(
                budget_before,
                self._hedge_balance_initial,
                sold,
                value_usd,
                price,
                entry_before,
            )
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"HEDGE BUDGET: the {kind} {'sale' if sold else 'buy'} of "
                    f"${value_usd:.2f} at ${price:.8f} moves the hedge budget from "
                    f"${budget_before:.2f} to ${self._hedge_bal:.2f} of the "
                    f"${self._hedge_balance_initial:.2f} Hedge Balance. This bot's "
                    f"average entry price moves from ${entry_before:.8f} to "
                    f"${entry_after:.8f}."
                ),
            )
        self._entry_price = entry_after

    def _reset_opposing_hysteresis_after_fill(self) -> None:
        """Disarm both opposing-direction hysteresis states and clear their pivots.

        Also drops every held refusal, because a fill moves the pivots every
        refusal was measured against.
        """
        self._hyst_armed_fold_side = False
        self._hyst_armed_scrum_side = False
        self._hyst_ref_fold_side = 0.0
        self._hyst_ref_scrum_side = 0.0
        self._opposing_anchor_due = True
        self._refusal_holds = None

    @property
    def position_value_usd(self) -> float:
        """USD-equivalent of current holdings via the cached quote→USD rate, 0.0
        without a price.
        """
        price = getattr(self, "_last_trade_price", 0.0) or self.stats.current_price
        if not price or price <= 0:
            return 0.0
        return priced_usd(
            float(self._current_holdings),
            float(price),
            float(self._quote_to_usd or 1.0),
        )

    @property
    def armed_action(self) -> Optional[str]:
        """What action Manual Fire will take if pressed now.

        Returns:
            'scrum' — above target, Manual Fire sells to rebalance unless
                      ``manual_press_refusal`` names why it sends nothing
            'fold'  — below target, Manual Fire buys to rebalance unless
                      ``manual_press_refusal`` names why it sends nothing
            None    — within the dust band (|delta| < 1% of target), or
                      price/holdings unavailable; Manual Fire is a no-op.

        """
        from .target_bands import manual_fire_dust_band

        try:
            tgt = float(self._target_balance)
            if tgt <= 0:
                return None
            if not getattr(self, "_initialised", False):
                return None
            try:
                price = float(getattr(self.stats, "current_price", 0) or 0)
            except Exception:
                return None
            if price <= 0:
                return None
            holdings = float(self._current_holdings)
            _qrate = float(getattr(self, "_quote_to_usd", 1.0) or 1.0)
            value = priced_usd(holdings, price, _qrate)
            delta = target_delta_usd(value, tgt)
            dust = manual_fire_dust_band(tgt)
            if delta > dust:
                return "scrum"
            if delta < -dust:
                return "fold"
            return None
        except Exception:
            return None

    def _press_side(self) -> str:
        """``SCRUM_SIDE`` or ``FOLD_SIDE`` for a Fire press past ``manual_fire_dust_band`` of the Target, empty inside it."""
        from .scrumming.sizing import target_delta_usd
        from .target_bands import manual_fire_dust_band
        from .vote_boost import FOLD_SIDE, SCRUM_SIDE

        target = float(self._target_balance or 0.0)
        delta = target_delta_usd(float(self.stats.position_value or 0.0), target)
        if abs(delta) <= manual_fire_dust_band(target):
            return ""
        return FOLD_SIDE if delta < 0.0 else SCRUM_SIDE

    def manual_sale_refusal(self) -> str:
        """``_manual_sale_plan``'s refusal at ``stats.current_price`` while ``_press_side`` sells and no ``press_covering_order`` offers its cancel, from ``_market_rules_cache``."""
        from .vote_boost import SCRUM_SIDE

        if self._press_side() != SCRUM_SIDE or self.press_covering_order(False):
            return ""
        price = as_finite_float(self.stats.current_price) or 0.0
        rules = self._market_rules_cache.get(self.config.symbol)
        return self._manual_sale_plan(price, rules)[1]

    def press_covering_order(
        self, buys: bool, price: Optional[float] = None
    ) -> Optional[dict]:
        """The ``BotContainer._open_orders_of`` record ``farthest_from_market`` on the side a press that ``buys`` trades, while a ``_target_trade_holder`` there leaves the press nothing at ``price``, ``stats.current_price`` where it is None."""
        from .bot_container import farthest_from_market
        from .scrumming.sizing import SIDE_SELL

        side = SIDE_BUY if buys else SIDE_SELL
        at = as_finite_float(self.stats.current_price if price is None else price)
        if self._target_trade_holder(buys, at or 0.0) is None:
            return None
        return farthest_from_market(super()._open_orders_of(side), side)

    def _target_trade_holder(self, buys: bool, price: float) -> Optional[dict]:
        """The ``_open_order_holder`` that leaves a trade to the Target at ``price`` nothing, on the side a trade that ``buys`` takes."""
        from .scrumming.sizing import SIDE_SELL

        side = SIDE_BUY if buys else SIDE_SELL
        room = self._buy_room_units(price) if buys else self._trade_room_units(price)
        return self._open_order_holder(side, room, price)

    def _bank_blockers(
        self, blocked: list, buys: bool, delta: float, price: float
    ) -> list:
        """A gate chain's ``blocked`` refusals, then ``open_order_hold`` of the ``_target_trade_holder`` at ``price`` where ``blocked`` holds one and ``delta`` lies on the side a trade that ``buys`` takes."""
        from .gate_vocabulary import open_order_hold

        on_side = delta < 0.0 if buys else delta > 0.0
        holder = self._target_trade_holder(buys, price) if blocked and on_side else None
        return list(blocked) + ([] if holder is None else [open_order_hold(holder)])

    def manual_press_refusal(self) -> str:
        """Why a Fire press at ``stats.current_price`` sends nothing: ``_rule_one_refusal`` on the ``_press_side``, else ``manual_sale_refusal``."""
        side = self._press_side()
        if not side:
            return ""
        price = as_finite_float(self.stats.current_price) or 0.0
        return self._rule_one_refusal(side, price) or self.manual_sale_refusal()

    def get_status(self) -> dict:
        """``BotContainer.get_status`` with ``manual_press_refusal`` under ``MANUAL_PRESS_REFUSAL_FIELD``."""
        from .container.config import MANUAL_PRESS_REFUSAL_FIELD

        status = super().get_status()
        status[MANUAL_PRESS_REFUSAL_FIELD] = self.manual_press_refusal()
        return status

    @property
    def position_ceiling_usd(self) -> Optional[float]:
        """Ceiling in USD when enabled; None when disabled.

        = anchor_target_balance * position_ceiling_multiple
        """
        if not getattr(self.config, "position_ceiling_enabled", False):
            return None
        try:
            mult = float(self.config.position_ceiling_multiple)
            return position_ceiling(self._anchor_target_balance, mult)
        except Exception:
            return None

    @property
    def ceiling_ratio(self) -> Optional[float]:
        """``current_holdings_value / ceiling``, None when the ceiling is disabled
        or no price is available.

        Values:
            < 0.5  → plenty of runway, no taper
            0.5-1.0 → approaching ceiling, fold taper active
            >= 1.0 → at/above ceiling, fold hard-stopped

        """
        ceiling = self.position_ceiling_usd
        if ceiling is None or ceiling <= 0:
            return None
        price = getattr(self, "_last_trade_price", None)
        if not price or price <= 0:
            return None
        value = priced_usd(
            self._current_holdings,
            price,
            float(getattr(self, "_quote_to_usd", 1.0) or 1.0),
        )
        return ratio_to_ceiling(value, ceiling)

    @property
    def fold_size_taper(self) -> float:
        """Multiplier on the fold's USD size in [0.0, 1.0], 1.0 when the ceiling
        is disabled.

        ``_tick_calibrating_fold`` buys the Target Delta times this, so it
        shrinks the buy, not the interval between buys.

        Taper schedule:
            ratio < 0.5   → 1.0 (full size)
            ratio 0.5-1.0 → linear 1.0 → 0.1
            ratio >= 1.0  → 0.0 (hard stop)

        """
        ratio = self.ceiling_ratio
        if ratio is None:
            return 1.0
        return fold_size_taper(ratio)

    def force_fire(
        self, aggressive: bool = False, cancel_resting: bool = False
    ) -> None:
        """Manual Fire from the dashboard; ``cancel_resting`` has the next tick run
        ``cancel_resting_press`` before the press."""
        from .gate_chain import RULE_ONE

        if aggressive:
            from .container.press_outcome import (
                PRESS_QUEUED,
                PRESS_QUEUED_CANCEL_WORDS,
                PRESS_QUEUED_WORDS,
            )

            self._manual_fire_pending = True
            self._manual_fire_cancels_resting = cancel_resting
            self._press_passed_rule_one = True
            self.note_press(
                PRESS_QUEUED,
                PRESS_QUEUED_CANCEL_WORDS if cancel_resting else PRESS_QUEUED_WORDS,
            )
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    "MANUAL FIRE (aggressive): operator requested "
                    "immediate rebalance-to-target. Next tick sends one "
                    "order that fills at once: a sale of the units above the "
                    "Target past the open sales this bot sent, or a buy of the "
                    "Target Delta past the open buys this bot sent. Bypasses "
                    f"TA/BB/fold gates; {RULE_ONE} passed it at the press."
                    + (
                        " It cancels the earlier open order first."
                        if cancel_resting
                        else ""
                    )
                ),
            )
        else:
            self._full_block_s = 0.0
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    "MANUAL FIRE: operator requested immediate "
                    "evaluation. The next 5-second block runs the full scrum/fold "
                    "gate checks. This does NOT bypass gate conditions."
                ),
            )

    @property
    def zone_state(self) -> Any:
        """The ``vote_boost.ZoneState`` the last worked tick stored, which the TA-IVP Timing row draws."""
        return self._zone_state

    @property
    def zone_count(self) -> Any:
        """``zone_phase.bot_zone_count`` of this bot, kept between reads, through ``running_count``; the header, the bot list and the Timing row read it."""
        from .zone_phase import ZoneCount, bot_zone_count, running_count

        self._zone_count = bot_zone_count(self._zone_count or ZoneCount(), self)
        return running_count(self.state, self._zone_count)

    def _zone_visit_open_side(self) -> str:
        """``_zone_visit_side``, or "" once a sell fill closes a scrum visit or a buy fill a fold visit since the last read."""
        from .vote_boost import FOLD_SIDE, SCRUM_SIDE

        fills = (int(self.stats.total_sells), int(self.stats.total_buys))
        seen, self._zone_visit_fills = self._zone_visit_fills, fills
        if self._zone_visit_side == SCRUM_SIDE and fills[0] > seen[0]:
            return ""
        if self._zone_visit_side == FOLD_SIDE and fills[1] > seen[1]:
            return ""
        return self._zone_visit_side

    def _price_zone(self, ticker: Any) -> bool:
        """True where ``ticker``'s price sits in the band zone of the bands in hand at its Target Delta; it sets the
        ramp mode, so a switch up or down lands on the block where price crosses the zone's edge.
        """
        from .indicators.bb_proximity import band_zone_at, panel_band

        summary = self._last_summary
        band = panel_band(summary.signals) if summary is not None else None
        price = float(getattr(ticker, "last", 0) or 0.0)
        if band is None or not price > 0.0:
            return False
        value = priced_usd(
            self._current_holdings, price, float(self._quote_to_usd or 1.0)
        )
        upper, lower = band_zone_at(
            band,
            price,
            target_delta_usd(value, self._target_balance),
            float(self.config.bb_tolerance_pct),
        )
        self._tick_target_ramp(upper, lower)
        return upper or lower

    def _candle_reads_resume(self, symbol: str) -> bool:
        """True where ``ta_feed`` failed and ``MarketDataPool.candles_resumed`` names this bot's candle slot."""
        pool = self._data_pool
        if pool is None or not getattr(self.ta_feed, "error", ""):
            return False
        ta_tf = self.config.ta_timeframe or "1h"
        return pool.candles_resumed(self.config.exchange_id, symbol, ta_tf)

    async def _block_check_runs_full(self, symbol: str) -> bool:
        """The 5-second check on the shared price and bands in hand; True where the block runs the full check: a first
        or Manual Fire check, price in the zone, resumed candle reads, or a new Read Rate boundary.
        """
        from ..exchange.fleet_clock import block_runs_full, block_start
        from .container.config import bot_read_timeframe

        block_s = self._fleet_block_s or block_start(time.time())
        read_tf = bot_read_timeframe(self.config)
        first = (
            self._manual_fire_pending
            or not self._initialised
            or self._candle_reads_resume(symbol)
        )
        in_zone = False if first else self._price_zone(await self._get_ticker(symbol))
        full = block_runs_full(
            first,
            in_zone,
            self._full_block_s,
            block_s,
            float(TIMEFRAME_SECONDS[read_tf]),
        )
        try:
            from ..core.signal_contract import emit as _block_signal

            _block_signal(
                "tick.08.002.event.worked" if full else "tick.08.001.event.throttled",
                actual=True,
                context={
                    "bot_id": self.bot_id,
                    "block_s": block_s,
                    "read_timeframe": read_tf,
                },
            )
        except Exception as _sup:
            logger.debug("block signal of %s raised: %s", self.bot_id, _sup)
        if full:
            self._full_block_s = block_s
        return full

    async def tick(self) -> None:
        symbol = self.config.symbol
        if self._cb_hard_tripped:
            self.state = BotState.PAUSED

        try:
            await self._ensure_capital_reservation(
                float(getattr(self, "_last_price", 0) or 0)
            )
        except Exception as _crr_tick_exc:  # noqa: BLE001
            logger.debug(
                "Bot %s reservation ensure at tick top raised: %s",
                self.bot_id,
                _crr_tick_exc,
            )

        if not await self._block_check_runs_full(symbol):
            return

        from ..exchange.api_logger import asked_because

        try:
            with asked_because(
                f"the P/L, cost basis, cash and open-order counts of bot {self.bot_id}",
                f"{self.EXCHANGE_HEALTH_REFRESH_COOLDOWN_SEC:g}s passed since the "
                "last health refresh",
            ):
                await self.refresh_exchange_position_health()
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)

        if not self._initialised:
            await self._tick_initialise(symbol)
            return

        from . import vote_boost as _zone_rule

        self._zone_state = _zone_rule.ZoneState()
        self.zone_reads += 1
        self._band_touch_now = None

        await self._start_phantom_set(symbol)

        try:
            await self._reconcile_resting_orders()
        except Exception as _rest_exc:
            logger.warning(
                "Bot %s held-order reconcile raised: %s", self.bot_id, _rest_exc
            )

        self._reconcile_tick_counter += 1
        if (
            self._reconcile_tick_counter >= self._reconcile_interval
            and self._reconcile_interval > 0
        ):
            self._reconcile_tick_counter = 0
            try:
                await self._reconcile_holdings(reason="periodic")
            except Exception as exc:
                logger.debug("Bot %s periodic reconcile raised: %s", self.bot_id, exc)

        ticker = await self._get_ticker(symbol)
        if await self._refresh_market_reading(
            symbol, float(ticker.last or 0.0), getattr(ticker, "read_at", None)
        ):
            from ..core.notifications import note_consensus_vote

            note_consensus_vote(self.bot_id, symbol, self._last_summary)
        try:
            await self._refresh_quote_to_usd()
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)
        _watch = self.order_watch(ticker)
        # A rung's activation and a pivot are kept figures, so an old price sets neither.
        _keeps_price = not _watch.price_wait()

        self._despawn_aged_tranches()

        if _keeps_price:
            try:
                await self._activate_reached_stack_tranches(
                    current_price=float(ticker.last)
                )
            except Exception as _stack_exc:
                logger.warning(
                    "Bot %s stack reconciler raised: %s", self.bot_id, _stack_exc
                )

        current_value = priced_usd(
            self._current_holdings, ticker.last, float(self._quote_to_usd or 1.0)
        )

        if _keeps_price:
            _delta_early = target_delta_usd(current_value, self._target_balance)
            self._update_opposing_hysteresis_state(_delta_early, ticker.last)
            self._end_reentry_trades(_delta_early)

        if self._tick_breaker_holds(current_value):
            return

        # Ahead of every early return below: a position at target leaves the tick
        # at the dust band, and a dated contract must still close.
        if await self._tick_expiry_close(ticker):
            return

        if self._tick_waits_for_price(_watch):
            return
        self._last_price = self._last_price or ticker.last

        try:
            _cartridge_pct = float(
                getattr(self.config, "max_cartridge_size_pct", 10.0) or 0.0
            )
        except (TypeError, ValueError):
            _cartridge_pct = 0.0
        _cartridge_pct = self._tick_smart_cartridge_pct(_cartridge_pct)
        self._note_cartridge_reach(current_value, _cartridge_pct)

        if await self._tick_shadow(ticker):
            return

        # Within the dust band of target the tick returns; manual fire bypasses it.
        _dust_band_usd = at_target_dust_band(self._target_balance)
        if not self._first_buy_made and await self._book_reaches_target(symbol):
            self._first_buy_made = True
        if (
            not self._manual_fire_pending
            and abs(current_value - self._target_balance) <= _dust_band_usd
        ):
            self._at_target_counter = getattr(self, "_at_target_counter", 0) + 1
            if self._at_target_counter % 60 == 1:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"AT TARGET: position=${current_value:.2f} sits "
                        f"within the dust band (±${_dust_band_usd:.4f}) of "
                        f"target=${self._target_balance:.2f}. The tick "
                        f"exits early. No TA, no signals and no trades "
                        f"until price moves the position off target."
                    ),
                )
            try:
                from ..core.signal_contract import emit as _dz

                _dz(
                    "tick.08.003.event.exit_dust_band",
                    actual=True,
                    context={
                        "bot_id": self.bot_id,
                        "position": round(float(current_value), 6),
                        "target": round(float(self._target_balance), 6),
                        "band": round(float(_dust_band_usd), 6),
                    },
                )
            except Exception as _sup:  # noqa: BLE001,S110
                logger.debug(
                    "suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup
                )
            self._emit_gate_decision_at_quiet_tick(
                f"at-target-dust-band(+/-${_dust_band_usd:.4f})"
            )
            self._sate_hunger("the position is back at target")
            return
        self._at_target_counter = 0

        if self._manual_fire_pending:
            await self._tick_manual_fire(ticker)
            return

        if await self._tick_detonation(ticker):
            return

        if empty_position(current_value, self._target_balance):
            _entry_exit = await self._tick_initial_entry(
                ticker,
                symbol,
                current_value,
                _cartridge_pct,
            )
            self._keep_first_buy_hold(_entry_exit, at_entry=True)
            if _entry_exit:
                if ticker.last > 0 and _entry_exit != ENTRY_NO_FILL_EXIT:
                    self.stats.position_value = current_value
                self._emit_gate_decision_at_quiet_tick(_entry_exit)
            return

        self._leave_first_buy_entry()
        self.stats.position_value = current_value

        try:
            _distance = self.opposing_distance_settings()
        except DistanceSettingUnreadable as _unread:
            self._refuse_unreadable_distance(_unread, "SCRUM AND FOLD", ticker.last)
            self._emit_gate_decision_at_quiet_tick(
                f"distance-unreadable({_unread.setting})"
            )
            self._last_price = ticker.last
            return

        delta = target_delta_usd(current_value, self._target_balance)
        delta_pct = target_delta_pct(delta, self._target_balance)
        _interval_usd = scrumming_interval_usd(
            self._target_balance, _distance.interval_pct
        )
        self._single_unit_tolerance_usd = await self._single_unit_tolerance(
            symbol, float(ticker.last), delta
        )
        from .scrumming.sizing import below_trigger_exit, trigger_words

        _trigger_words = trigger_words(
            self.config.scrumming_interval_pct,
            _interval_usd,
            self._single_unit_tolerance_usd,
        )

        feed = self.ta_feed
        candles = self._vote_candles
        summary = self._last_summary if feed is not None and feed.votes else None
        bb_result = self._last_bb if summary is not None else None

        below_interval = delta_below_interval(delta, self._trade_trigger_usd(_distance))

        if below_interval and self._dist_accumulator == 0:
            if self._refusal_is_new("state_read", ticker.last):
                ta_dir = summary.consensus_direction.name if summary else "N/A"
                ta_conf = f"{summary.consensus_confidence:.0%}" if summary else "—"
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"READ: ${ticker.last:.8f} | delta ${delta:+.4f} "
                    f"({delta_pct:.1f}% of target, under {_trigger_words}) | "
                    f"TA={ta_dir} ({ta_conf}) | holding",
                )
            self._emit_gate_decision_at_quiet_tick(
                below_trigger_exit(
                    delta,
                    delta_pct,
                    self.config.scrumming_interval_pct,
                    _interval_usd,
                    self._single_unit_tolerance_usd,
                )
            )
            self._last_price = ticker.last
            return

        if self._refusal_is_new(
            f"state_delta_{'pos' if delta >= 0 else 'neg'}", ticker.last
        ):
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"DELTA: ${delta:+.4f} ({delta_pct:.1f}% of target) | "
                f"holdings ${current_value:.4f} vs target "
                f"${self._target_balance:.4f}"
                f"{' | under the interval, checking the queues' if below_interval else ''}",
            )

        if not summary:
            fed = feed is not None and not feed.votes
            line = (
                feed.line()
                if fed
                else "TA NOT READ: the vote could not be computed on this read. "
                "No vote and no trade this tick."
            )
            kind = feed.kind() if fed else "compute"
            if self._refusal_is_new(f"ta_feed_{kind}", ticker.last):
                self._bus.emit("bot.log", bot_id=self.bot_id, message=line)
            self._emit_gate_decision_at_quiet_tick(
                feed.tick_exit() if fed else "no-ta-summary(compute failed)"
            )
            self._last_price = ticker.last
            return
        if feed.filled and self._refusal_is_new("ta_feed_filled", ticker.last):
            self._bus.emit("bot.log", bot_id=self.bot_id, message=feed.line())

        if bb_result and bb_result.landing_strip:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"LANDING STRIP ({bb_result.landing_strip_side} BB): "
                f"{bb_result.landing_strip_candles} tight HA candles (avg body "
                f"{bb_result.ha_body_avg}%), "
                f"strength={bb_result.consolidation_strength:.2f}",
            )

        if summary:
            eff_confidence = summary.consensus_confidence
            eff_direction = summary.consensus_direction
        else:
            eff_confidence = 0.0
            eff_direction = None

        bb_pos = bb_result.bb_position if bb_result else 0

        if bb_result is not None:
            _cur = max(0.0, min(1.0, float(bb_pos)))
            _at_upper_extreme = _cur >= 0.75
            _at_lower_extreme = _cur <= 0.25
            _reset_fired = False
            if self._target_grow_last_side == "lower" and _at_upper_extreme:
                _reset_fired = True
            elif self._target_grow_last_side == "upper" and _at_lower_extreme:
                _reset_fired = True
            elif self._target_grow_last_side is None and (
                _at_upper_extreme or _at_lower_extreme
            ):
                self._target_grow_last_side = "lower" if _at_lower_extreme else "upper"
            if _reset_fired and self._fold_cycle_cap_consumed > 1e-9:
                _prev_consumed = self._fold_cycle_cap_consumed
                _prev_side = self._target_grow_last_side
                self._fold_cycle_cap_consumed = 0.0
                self._target_grow_last_side = None
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD CYCLE RESET (D2-b asymmetric): "
                        f"bb_pos {_cur:.2f} reached opposite "
                        f"extreme (last growth fired {_prev_side}-"
                        f"side). Growth Rate Cap consumed "
                        f"${_prev_consumed:.4f} this cycle — "
                        f"reset to $0.00. Next fold-surplus may "
                        f"grow target up to full cap budget."
                    ),
                )
                logger.info(
                    "Bot %s fold cycle reset (D2-b asymmetric, last_side=%s)"
                    " at bb_pos=%.3f (prev consumed $%.4f)",
                    self.bot_id,
                    _prev_side,
                    _cur,
                    _prev_consumed,
                )
            elif _reset_fired:
                self._target_grow_last_side = None

        from . import vote_floor

        boosts = vote_floor.side_boosts(summary.signals, bb_pos, candles)

        trend_hold = False
        trend_strength = 0.5
        if len(candles) >= 20:
            recent = candles[-20:]
            bull_count = sum(1 for c in recent if c.close > c.open)
            trend_strength = bull_count / len(recent)
            if trend_strength > _STRONG_TREND_MIN_BULL_SHARE:
                trend_hold = True
            # The measurement, not TREND-HOLD's verdict the override clears.
            self._last_trend_bull_candles = int(bull_count)
        else:
            self._last_trend_bull_candles = 0

        band_travel_triggered = False
        band_travel_frac = 0.0
        if (
            _distance.band_travel_pct > 0
            and self._last_trade_price > 0
            and bb_result is not None
            and bb_result.upper > 0
            and bb_result.lower > 0
        ):
            _bb_width = max(bb_result.upper - bb_result.lower, 1e-12)
            band_travel_frac = abs(ticker.last - self._last_trade_price) / _bb_width
            if (
                abs(ticker.last - self._last_trade_price)
                >= _distance.band_travel_pct / 100.0 * _bb_width
                and delta > 0
            ):
                band_travel_triggered = True

        trend_override = delta > 0 and (
            delta >= _interval_usd * 2.0 or band_travel_triggered
        )
        _trend_hold_cleared_by = ""
        if trend_hold and trend_override:
            _trend_hold_cleared_by = (
                f"band travel {band_travel_frac:.0%}"
                if band_travel_triggered
                else f"delta 2x interval (${_interval_usd * 2.0:.2f})"
            )
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"TREND-HOLD OVERRIDE: trend {trend_strength:.0%} bullish "
                f"but {_trend_hold_cleared_by} "
                f"— scrum allowed this tick",
            )
            trend_hold = False
        elif trend_hold:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"TREND-HOLD: {trend_strength:.0%} of last 20 candles bullish "
                f"— suppressing scrum",
            )

        bb_near = ""
        if bb_result:
            if bb_result.near_upper:
                bb_near = ", near the upper band"
            elif bb_result.near_lower:
                bb_near = ", near the lower band"

        _eff_hyst_pct = _distance.rezero_pct() / 100.0
        _hyst_ok_scrum_side = True
        if self._hyst_armed_scrum_side and self._hyst_ref_scrum_side > 0:
            _hyst_ok_scrum_side = ticker.last >= self._hyst_ref_scrum_side * (
                1.0 + _eff_hyst_pct
            )
        _hyst_ok_fold_side = True
        if self._hyst_armed_fold_side and self._hyst_ref_fold_side > 0:
            _hyst_ok_fold_side = ticker.last <= self._hyst_ref_fold_side * (
                1.0 - _eff_hyst_pct
            )
        _distance_clear = not below_interval and (
            _hyst_ok_scrum_side if delta > 0 else _hyst_ok_fold_side
        )
        self._count_hunger_candle(
            candles,
            summary.signals,
            in_zone=vote_floor.in_hunger_zone(
                delta, ticker.last, bb_result, distance_clear=_distance_clear
            ),
        )
        hunger_skew = self._hunger_floor_skew()
        # The favours and hunger skew the floor, so the confidence prints alone.
        if self._refusal_is_new(
            f"state_ta_vote_{summary.consensus_direction.name}", ticker.last
        ):
            _skew_note = ""
            if boosts.scrum or boosts.fold or hunger_skew:
                _skew_note = (
                    f", floor skew {boosts.scrum:+.2f} scrum position"
                    f" {boosts.fold:+.2f} fold position"
                ) + ("" if not hunger_skew else f" {hunger_skew:+.2f} hunger")
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"TA VOTE: {summary.consensus_direction.name} at "
                f"confidence {summary.consensus_confidence:.2f}"
                f"{_skew_note} | "
                f"{summary.bullish_count} bullish, "
                f"{summary.neutral_count} neutral, "
                f"{summary.bearish_count} bearish | "
                f"BB position {bb_pos:.1%}{bb_near}",
            )

        self._bus.emit(
            "ta.voting",
            bot_id=self.bot_id,
            symbol=symbol,
            bullish=summary.bullish_count,
            bearish=summary.bearish_count,
            neutral=summary.neutral_count,
            net_score=summary.net_score,
            confidence=summary.consensus_confidence,
            direction=summary.consensus_direction.name,
            bb_position=bb_pos,
            landing_strip=bb_result.landing_strip if bb_result else False,
            signals=[
                {
                    "indicator": s.indicator,
                    "direction": s.direction.name,
                    "confidence": round(s.confidence, 3),
                }
                for s in summary.signals
            ],
        )

        from dataclasses import replace

        from .vote_boost import (
            FOLD_SIDE,
            SCRUM_SIDE,
            ZONE_DEEPER,
            zone_visit,
        )

        _zone = self._zone_read(summary, candles, delta, _cartridge_pct)
        _touch = self._band_touch_read(candles, ticker, delta)
        _touch_scrum = _touch.side == SCRUM_SIDE
        _touch_fold = _touch.side == FOLD_SIDE
        _zone = replace(
            _zone, upper=_zone.upper or _touch_scrum, lower=_zone.lower or _touch_fold
        )
        _bb_upper_zone, _bb_lower_zone = _zone.upper, _zone.lower
        _zone_floor = _zone.line
        _scrum_timing, _fold_timing = _zone.scrum, _zone.fold
        _scrum_deeper, _fold_deeper = _zone.scrum_deeper, _zone.fold_deeper
        self._zone_visit_side, _late_side = zone_visit(
            self._zone_visit_open_side(),
            _bb_upper_zone,
            _bb_lower_zone,
            delta,
            not below_interval,
        )
        if _late_side and self._refusal_is_new(
            f"state_late_turn_{_late_side}", ticker.last
        ):
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"LATE TURN [{_late_side.upper()}]: price left the zone "
                    f"between reads with the Target Delta ${delta:+.2f} past the "
                    f"interval; the bot re-zeroes it now unless a safety hold, the "
                    f"Minimum Opposing Trade Distance among them, holds it."
                ),
            )
        _bb_upper_zone = _bb_upper_zone or _late_side == SCRUM_SIDE
        _bb_lower_zone = _bb_lower_zone or _late_side == FOLD_SIDE
        # _eff_floors carry hunger for both chains; _floors_no_hunger serve the DIST sale and the hedge top-up.
        _eff_floors = vote_floor.side_floors(summary.signals, boosts, hunger_skew)
        _floors_no_hunger = vote_floor.side_floors(summary.signals, boosts)

        is_bullish, is_bearish = vote_sides(
            eff_direction,
            eff_confidence,
            _eff_floors.scrum,
            _eff_floors.fold,
            None,
            summary.signals,
        )
        _bullish_no_hunger, _ = vote_sides(
            eff_direction,
            eff_confidence,
            _floors_no_hunger.scrum,
            _floors_no_hunger.fold,
            None,
            summary.signals,
        )
        for _timing, _side_word, _in_zone, _touched in (
            (_scrum_timing, "SCRUM", _bb_upper_zone, _touch_scrum),
            (_fold_timing, "FOLD", _bb_lower_zone, _touch_fold),
        ):
            if (
                _in_zone
                and not _touched
                and self._refusal_is_new(
                    f"state_zone_timing_{_side_word}_{_timing.reading}", ticker.last
                )
            ):
                _scales = _timing.boost.scales
                _next = (
                    "the bot waits for the turn"
                    if _timing.reading == ZONE_DEEPER
                    else "the bot re-zeroes the Target Delta now"
                )
                _read_way = _timing.direction.name if _timing.direction else "NONE"
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"ZONE TIMING [{_side_word}]: price reads {_timing.reading}; "
                        f"vote {_read_way} "
                        f"{_timing.confidence:.4f} against {_timing.bar:.4f}, the line "
                        f"{_zone_floor:.4f} x{1.0 + _timing.boost.share:.2f}; "
                        f"cartridge {_scales.cartridge:.2f} of full, proximity "
                        f"{_scales.proximity:.2f}, {_scales.taper_steps} tapering "
                        f"candles, {_scales.close_steps} successive-close steps; "
                        f"{_next}."
                    ),
                )
        _scrum_floor = _zone_floor if _bb_upper_zone else _eff_floors.scrum
        _fold_floor = _zone_floor if _bb_lower_zone else _eff_floors.fold
        # Inside the zone zone_timing sets when, so the vote holds nothing there.
        if _bb_upper_zone:
            is_bullish = True
        if _bb_lower_zone:
            is_bearish = True

        self._refresh_phantom_lock()
        scrum_ok = not self._phantom_locked
        fold_ok_midline = not self._phantom_locked

        _bb_upper_dt = bb_result.upper_line if bb_result is not None else 1.0
        _bb_lower_dt = bb_result.lower_line if bb_result is not None else 0.0

        target_fires = self._tick_target_ramp(_bb_upper_zone, _bb_lower_zone)

        if delta > 0 and not (
            not below_interval
            and is_bullish
            and not trend_hold
            and scrum_ok
            and target_fires
        ):
            self._hold_tick_counter += 1
            if self._hold_tick_counter % 50 == 0:
                _blocked = []
                if below_interval:
                    _blocked.append(
                        f"the {delta_pct:.1f}% move is under {_trigger_words}"
                    )
                if not is_bullish:
                    # is_bullish is a conjunction; name the half that failed.
                    if eff_direction not in (
                        SignalDirection.BULLISH,
                        SignalDirection.NEUTRAL,
                    ):
                        _blocked.append(
                            f"TA={eff_direction.name} is not BULLISH or NEUTRAL"
                        )
                    else:
                        _blocked.append(
                            f"TA={eff_direction.name} but confidence "
                            f"{eff_confidence:.4f} < {_scrum_floor:.4f} floor"
                        )
                if trend_hold and not _bb_upper_zone:
                    _blocked.append("trend hold is active")
                if not scrum_ok:
                    _blocked.append(
                        f"the BB gate refused at position {bb_pos:.1%}, "
                        f"phantom lock {_yes_no(self._phantom_locked)}"
                    )
                if not target_fires:
                    _blocked.append("the ramp has not reached FIRE")
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"HOLD SCRUM SUMMARY (tick "
                    f"{self._hold_tick_counter}): delta +{delta_pct:.1f}%, "
                    f"${current_value:.2f} against target "
                    f"${self._target_balance:.2f}. Blocked by "
                    f"{'; '.join(_blocked) or 'a gate the summary does not name'}.",
                )

        _bb_above_upper_dt = _bb_upper_zone
        _bb_below_lower_dt = _bb_lower_zone
        _cb_blocks_scrum = self._cb_soft_active_side == "scrum"
        _htf_bias_dir = None
        try:
            if self._coordinator is not None:
                _htf_bias_dir, _ = self._coordinator.get_higher_tf_bias(
                    self.bot_id,
                    self.config.ta_timeframe or "1h",
                )
        except Exception as _hbexc:
            logger.debug(
                "Bot %s higher-TF bias read raised %s: %s",
                self.bot_id,
                type(_hbexc).__name__,
                _hbexc,
            )
        _htf_blocks_scrum = _htf_bias_dir == SignalDirection.BULLISH
        _htf_blocks_fold = _htf_bias_dir == SignalDirection.BEARISH
        _flag_require_ta_bullish = bool(
            getattr(self.config, "scrum_require_ta_bullish", True)
        )
        _flag_hold_in_uptrend = bool(
            getattr(self.config, "scrum_hold_in_uptrend", True)
        )
        _flag_defer_to_htf = bool(getattr(self.config, "scrum_defer_to_htf", True))
        _flag_fold_require_ta_bearish = bool(
            getattr(self.config, "fold_require_ta_bearish", True)
        )
        _flag_fold_defer_to_htf = bool(getattr(self.config, "fold_defer_to_htf", True))
        _effective = effective_gate_flags(
            self.config,
            is_bullish=is_bullish,
            is_bearish=is_bearish,
            trend_hold=trend_hold,
            htf_blocks_scrum=_htf_blocks_scrum,
            htf_blocks_fold=_htf_blocks_fold,
        )
        _eff_is_bullish = _effective.eff_is_bullish
        _eff_trend_hold = _effective.eff_trend_hold
        _eff_htf_blocks = _effective.eff_htf_blocks_scrum
        _eff_is_bearish = _effective.eff_is_bearish
        _eff_htf_blocks_fold = _effective.eff_htf_blocks_fold
        _candle_open = self._forming_candle_open(float(ticker.last))

        _scrum_ctx = GateContext(
            symbol=str(self.config.symbol),
            ticker_last=float(ticker.last),
            bb_pos=float(bb_pos),
            bb_upper_dt=float(_bb_upper_dt),
            bb_lower_dt=float(_bb_lower_dt),
            delta=float(delta),
            delta_pct=abs(float(delta)),
            below_interval=bool(below_interval),
            is_bullish=bool(is_bullish),
            is_bearish=False,
            trend_hold=bool(trend_hold),
            trend_strength=float(trend_strength),
            eff_direction_name=str(eff_direction.name),
            eff_is_bullish=bool(_eff_is_bullish),
            eff_is_bearish=False,
            eff_trend_hold=bool(_eff_trend_hold),
            eff_htf_blocks_scrum=bool(_eff_htf_blocks),
            eff_htf_blocks_fold=False,
            flag_require_ta_bullish=bool(_flag_require_ta_bullish),
            flag_hold_in_uptrend=bool(_flag_hold_in_uptrend),
            flag_defer_to_htf=bool(_flag_defer_to_htf),
            flag_fold_require_ta_bearish=True,
            flag_fold_defer_to_htf=True,
            bb_above_upper_dt=bool(_bb_above_upper_dt),
            bb_below_lower_dt=False,
            scrum_ok=bool(scrum_ok),
            fold_ok_midline=False,
            target_fires=bool(target_fires),
            cb_blocks_scrum=bool(_cb_blocks_scrum),
            cb_blocks_fold=False,
            hyst_ok_scrum_side=bool(_hyst_ok_scrum_side),
            hyst_ok_fold_side=True,
            hyst_armed_scrum_side=bool(getattr(self, "_hyst_armed_scrum_side", False)),
            hyst_armed_fold_side=False,
            hyst_ref_scrum_side=float(
                getattr(self, "_hyst_ref_scrum_side", 0.0) or 0.0
            ),
            hyst_ref_fold_side=0.0,
            mem253_at_ceiling=False,
            mem253_smart_ceiling_usd=0.0,
            mem253_current_pos=0.0,
            htf_bias_name=(
                str(_htf_bias_dir.name) if _htf_bias_dir is not None else None
            ),
            htf_blocks_scrum=bool(_htf_blocks_scrum),
            htf_blocks_fold=False,
            scrumming_interval_pct=_distance.interval_pct,
            trading_fee_pct=_distance.fee_pct,
            adx=_extract_signal_detail(summary, "adx", "adx", 0.0),
            efficiency_ratio=_extract_signal_detail(summary, "kaufman_er", "er", 0.0),
            z_score=_extract_signal_detail(summary, "zscore", "z", 0.0),
            eff_confidence=float(eff_confidence),
            scrum_conf_floor=float(_scrum_floor),
            fold_conf_floor=float(_fold_floor),
            bb_upper_zone=bool(_bb_upper_zone),
            zone_deeper=bool(_scrum_deeper),
            **_zone_rule.timing_fields(_scrum_timing),
            band_touch=bool(_touch_scrum),
            band_racing=bool(_touch.racing),
            band_pace=float(_touch.pace),
            band_walk=bool(_touch.walk),
            single_unit_tolerance_usd=float(self._single_unit_tolerance_usd),
            candle_open=_candle_open,
        )
        _scrum_chain_result = self._scrum_chain.evaluate(_scrum_ctx)
        self._tick_bullseye_notices(_touch, SCRUM_SIDE, _scrum_chain_result, delta)
        _scrum_rule_one = self._tick_candle_colour_notice(
            _touch, SCRUM_SIDE, _scrum_chain_result, float(ticker.last)
        )
        _scrum_blockers = [message for _name, message in _scrum_chain_result.blocked]
        _scrum_replaced = list(_scrum_chain_result.overrides_applied)
        if _trend_hold_cleared_by and _flag_hold_in_uptrend:
            _scrum_replaced.append(
                OVERRIDE_APPLIED_FORMAT.format(
                    gate=_GATE_TREND_HOLD,
                    override=TREND_HOLD_OVERRIDE,
                    refusal=(
                        f"trend_hold({trend_strength:.0%}) cleared by "
                        f"{_trend_hold_cleared_by}"
                    ),
                )
            )
        try:
            self._last_gate_state["scrum_armed"] = bool(_scrum_chain_result.should_fire)
            self._last_gate_state["scrum_blockers"] = self._bank_blockers(
                _scrum_blockers, False, delta, float(ticker.last)
            )
            self._last_gate_state["evaluated_at_tick"] = (
                self._last_gate_state.get("evaluated_at_tick", 0) + 1
            )
            self._last_gate_state["scrum_fixture"] = {
                OVERRIDES_APPLIED_KEY: list(_scrum_replaced),
                "delta": float(delta),
                "below_interval": bool(below_interval),
                "ticker_last": float(ticker.last),
                "bb_pos": float(bb_pos),
                "landing_strip": bool(bb_result.landing_strip if bb_result else False),
                "landing_strip_side": str(
                    bb_result.landing_strip_side if bb_result else ""
                )
                or "",
                "landing_strip_candles": int(
                    bb_result.landing_strip_candles if bb_result else 0
                ),
                "bb_upper_dt": float(_bb_upper_dt),
                "bb_lower_dt": float(_bb_lower_dt),
                "is_bullish": bool(is_bullish),
                "trend_hold": bool(trend_hold),
                "eff_direction": str(eff_direction.name),
                "trend_strength": float(trend_strength),
                "scrum_ok": bool(scrum_ok),
                "target_fires": bool(target_fires),
                "bb_above_upper_dt": bool(_bb_above_upper_dt),
                "bb_upper_zone": bool(_bb_upper_zone),
                "zone_deeper": bool(_scrum_deeper),
                "cb_blocks_scrum": bool(_cb_blocks_scrum),
                "htf_bias_dir": (
                    str(_htf_bias_dir.name) if _htf_bias_dir is not None else None
                ),
                "htf_blocks_scrum": bool(_htf_blocks_scrum),
                "flag_require_ta_bullish": bool(_flag_require_ta_bullish),
                "flag_hold_in_uptrend": bool(_flag_hold_in_uptrend),
                "flag_defer_to_htf": bool(_flag_defer_to_htf),
                "eff_is_bullish": bool(_eff_is_bullish),
                "eff_trend_hold": bool(_eff_trend_hold),
                "eff_htf_blocks": bool(_eff_htf_blocks),
                "hyst_ok_scrum_side": bool(_hyst_ok_scrum_side),
                "hyst_armed_scrum_side": bool(
                    getattr(self, "_hyst_armed_scrum_side", False)
                ),
                "hyst_ref_scrum_side": float(
                    getattr(self, "_hyst_ref_scrum_side", 0.0) or 0.0
                ),
            }
        except Exception as _sfx_exc:  # noqa: BLE001
            if not getattr(self, "_scrum_fixture_warned", False):
                self._scrum_fixture_warned = True
                logger.warning(
                    "Bot %s scrum_fixture capture failed (%s: %s) — "
                    "gate rows will carry a null scrum_fixture until "
                    "this is fixed",
                    self.bot_id,
                    type(_sfx_exc).__name__,
                    _sfx_exc,
                )

        if _scrum_chain_result.should_fire:
            await self._tick_execute_scrum(
                ticker,
                summary,
                delta,
                delta_pct,
                current_value,
                bb_pos,
                eff_direction,
                eff_confidence,
                _scrum_floor,
                boosts.scrum,
                _scrum_chain_result,
            )

        elif (
            delta > 0
            and not _scrum_rule_one
            and not below_interval
            and trend_hold
            and not _bb_upper_zone
        ):
            if self._refusal_is_new("scrum_trend_hold", ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"HOLD SCRUM: delta +${abs(delta):.4f} — trend hold "
                    f"is active at {trend_strength:.0%} bullish",
                )

        elif (
            delta > 0 and not _scrum_rule_one and not below_interval and not is_bullish
        ):
            # is_bullish is a conjunction, so exactly one half failed here.
            if self._refusal_is_new("scrum_ta_hold", ticker.last):
                if eff_direction not in (
                    SignalDirection.BULLISH,
                    SignalDirection.NEUTRAL,
                ):
                    _scrum_why = f"TA={eff_direction.name} is not BULLISH or NEUTRAL"
                else:
                    _scrum_why = (
                        f"TA={eff_direction.name} but confidence "
                        f"{eff_confidence:.4f} < {_scrum_floor:.4f} floor"
                    )
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"HOLD SCRUM: delta +${abs(delta):.4f} — {_scrum_why}",
                )

        elif (
            delta > 0
            and not _scrum_rule_one
            and not below_interval
            and is_bullish
            and not trend_hold
            and scrum_ok
            and target_fires
            and _bb_above_upper_dt
            and _cb_blocks_scrum
        ):
            if self._refusal_is_new("scrum_soft_breaker", ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SCRUM BLOCKED by SOFT CIRCUIT BREAKER: trip @ "
                        f"{self._cb_soft_trip_pct:.2f}% "
                        f"(threshold "
                        f"{self.config.circuit_breaker_soft_pct:.2f}%); "
                        f"{self._cb_soft_cooldown_remaining} candle(s) of "
                        f"cooldown remaining before SCRUM side re-opens."
                    ),
                )

        _anchor = float(getattr(self, "_anchor_target_balance", self._target_balance))
        _mem253_current_pos = float(self._current_holdings) * float(ticker.last)

        _mem253_at_smart_ceiling = False
        _mem253_smart_ceiling_usd = None
        if getattr(self.config, "position_ceiling_enabled", False):
            try:
                _smart_mult_253 = ceiling_multiple(self.config)
                _mem253_smart_ceiling_usd = position_ceiling(_anchor, _smart_mult_253)
                _mem253_at_smart_ceiling = (
                    _mem253_current_pos >= _mem253_smart_ceiling_usd
                )
            except (TypeError, ValueError, AttributeError) as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup
                )

        _mem253_at_ceiling = _mem253_at_smart_ceiling
        if _mem253_at_smart_ceiling and self._fold_tranches:
            self._fold_ceiling_hold_count = (
                getattr(self, "_fold_ceiling_hold_count", 0) + 1
            )
            if self._fold_ceiling_hold_count % 60 == 1:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD HOLD (Position Ceiling): position "
                        f"${_mem253_current_pos:.2f} ≥ Position Ceiling "
                        f"${_mem253_smart_ceiling_usd:.2f} "
                        f"(anchor ${_anchor:.2f} × Ceiling Multiple). "
                        f"Fold branch skipped — bot at maturity, "
                        f"awaiting detonation harvest on bullish vote."
                    ),
                )
        elif not _mem253_at_smart_ceiling:
            self._fold_ceiling_hold_count = 0

        _cb_blocks_fold = self._cb_soft_active_side == "fold"

        _fold_ctx = GateContext(
            symbol=str(self.config.symbol),
            ticker_last=float(ticker.last),
            bb_pos=float(bb_pos),
            bb_upper_dt=float(_bb_upper_dt),
            bb_lower_dt=float(_bb_lower_dt),
            delta=float(delta),
            delta_pct=abs(float(delta)),
            below_interval=bool(below_interval),
            is_bullish=bool(is_bullish),
            is_bearish=bool(is_bearish),
            trend_hold=bool(trend_hold),
            trend_strength=float(trend_strength),
            eff_direction_name=str(eff_direction.name),
            eff_is_bullish=bool(_eff_is_bullish),
            eff_is_bearish=bool(_eff_is_bearish),
            eff_trend_hold=bool(_eff_trend_hold),
            eff_htf_blocks_scrum=bool(_eff_htf_blocks),
            eff_htf_blocks_fold=bool(_eff_htf_blocks_fold),
            flag_require_ta_bullish=bool(_flag_require_ta_bullish),
            flag_hold_in_uptrend=bool(_flag_hold_in_uptrend),
            flag_defer_to_htf=bool(_flag_defer_to_htf),
            flag_fold_require_ta_bearish=bool(_flag_fold_require_ta_bearish),
            flag_fold_defer_to_htf=bool(_flag_fold_defer_to_htf),
            bb_above_upper_dt=bool(_bb_above_upper_dt),
            bb_below_lower_dt=bool(_bb_below_lower_dt),
            scrum_ok=bool(scrum_ok),
            fold_ok_midline=bool(fold_ok_midline),
            target_fires=bool(target_fires),
            cb_blocks_scrum=bool(_cb_blocks_scrum),
            cb_blocks_fold=bool(_cb_blocks_fold),
            hyst_ok_scrum_side=bool(_hyst_ok_scrum_side),
            hyst_ok_fold_side=bool(_hyst_ok_fold_side),
            hyst_armed_scrum_side=bool(getattr(self, "_hyst_armed_scrum_side", False)),
            hyst_armed_fold_side=bool(getattr(self, "_hyst_armed_fold_side", False)),
            hyst_ref_scrum_side=float(
                getattr(self, "_hyst_ref_scrum_side", 0.0) or 0.0
            ),
            hyst_ref_fold_side=float(getattr(self, "_hyst_ref_fold_side", 0.0) or 0.0),
            mem253_at_ceiling=bool(_mem253_at_ceiling),
            mem253_smart_ceiling_usd=float(
                _mem253_smart_ceiling_usd if _mem253_smart_ceiling_usd else 0.0
            ),
            mem253_current_pos=float(
                _mem253_current_pos if _mem253_current_pos else 0.0
            ),
            htf_bias_name=(
                str(_htf_bias_dir.name) if _htf_bias_dir is not None else None
            ),
            htf_blocks_scrum=bool(_htf_blocks_scrum),
            htf_blocks_fold=bool(_htf_blocks_fold),
            scrumming_interval_pct=_distance.interval_pct,
            trading_fee_pct=_distance.fee_pct,
            adx=_extract_signal_detail(summary, "adx", "adx", 0.0),
            efficiency_ratio=_extract_signal_detail(summary, "kaufman_er", "er", 0.0),
            z_score=_extract_signal_detail(summary, "zscore", "z", 0.0),
            eff_confidence=float(eff_confidence),
            scrum_conf_floor=float(_scrum_floor),
            fold_conf_floor=float(_fold_floor),
            bb_upper_zone=bool(_bb_upper_zone),
            bb_lower_zone=bool(_bb_lower_zone),
            zone_deeper=bool(_fold_deeper),
            **_zone_rule.timing_fields(_fold_timing),
            band_touch=bool(_touch_fold),
            band_racing=bool(_touch.racing),
            band_pace=float(_touch.pace),
            band_walk=bool(_touch.walk),
            single_unit_tolerance_usd=float(self._single_unit_tolerance_usd),
            candle_open=_candle_open,
        )
        _fold_chain_result = self._fold_chain.evaluate(_fold_ctx)
        self._tick_bullseye_notices(_touch, FOLD_SIDE, _fold_chain_result, delta)
        _fold_rule_one = self._tick_candle_colour_notice(
            _touch, FOLD_SIDE, _fold_chain_result, float(ticker.last)
        )
        from .zone_phase import meter_anchor

        _meter_band = _zone.band
        self._zone_state = _zone_rule.zone_state(
            _zone,
            past_interval=not below_interval,
            late_side=_late_side,
            scrum=(
                bool(_scrum_chain_result.should_fire),
                [name for name, _message in _scrum_chain_result.blocked],
            ),
            fold=(
                bool(_fold_chain_result.should_fire),
                [name for name, _message in _fold_chain_result.blocked],
            ),
            meter=meter_anchor(
                delta,
                self._opposing_pivot(0.0),
                self._last_trade_side,
                _distance,
                (
                    (_meter_band.upper, _meter_band.lower)
                    if _meter_band is not None
                    else (0.0, 0.0)
                ),
                interval_usd=_interval_usd,
                distance_met=_distance_clear,
                touched=bool(_touch.side),
            ),
        )
        _fold_blockers = [message for _name, message in _fold_chain_result.blocked]
        _fold_replaced = list(_fold_chain_result.overrides_applied)
        try:
            self._last_gate_state["fold_armed"] = bool(_fold_chain_result.should_fire)
            self._last_gate_state["fold_blockers"] = self._bank_blockers(
                _fold_blockers, True, delta, float(ticker.last)
            )
            self._last_gate_state["fold_fixture"] = {
                OVERRIDES_APPLIED_KEY: list(_fold_replaced),
                "landing_strip": bool(bb_result.landing_strip if bb_result else False),
                "landing_strip_side": str(
                    bb_result.landing_strip_side if bb_result else ""
                )
                or "",
                "landing_strip_candles": int(
                    bb_result.landing_strip_candles if bb_result else 0
                ),
                "is_bearish": bool(is_bearish),
                "eff_direction": str(eff_direction.name),
                "fold_ok_midline": bool(fold_ok_midline),
                "mem253_at_ceiling": bool(_mem253_at_ceiling),
                "mem253_smart_ceiling_usd": float(
                    _mem253_smart_ceiling_usd if _mem253_smart_ceiling_usd else 0.0
                ),
                "mem253_current_pos": float(
                    _mem253_current_pos if _mem253_current_pos else 0.0
                ),
                "bb_below_lower_dt": bool(_bb_below_lower_dt),
                "bb_lower_zone": bool(_bb_lower_zone),
                "zone_deeper": bool(_fold_deeper),
                "cb_blocks_fold": bool(_cb_blocks_fold),
                "htf_blocks_fold": bool(_htf_blocks_fold),
                "flag_fold_require_ta_bearish": bool(_flag_fold_require_ta_bearish),
                "flag_fold_defer_to_htf": bool(_flag_fold_defer_to_htf),
                "eff_is_bearish": bool(_eff_is_bearish),
                "eff_htf_blocks_fold": bool(_eff_htf_blocks_fold),
                "hyst_ok_fold_side": bool(_hyst_ok_fold_side),
                "hyst_armed_fold_side": bool(
                    getattr(self, "_hyst_armed_fold_side", False)
                ),
                "hyst_ref_fold_side": float(
                    getattr(self, "_hyst_ref_fold_side", 0.0) or 0.0
                ),
            }
        except Exception as _sup:
            logger.debug("suppressed in %s: %s: %s", "tick", type(_sup).__name__, _sup)

        self._tick_fold_diagnostics(
            ticker,
            bb_pos,
            is_bearish,
            fold_ok_midline,
            _bb_below_lower_dt,
            _fold_blockers,
            _distance,
            bb_result,
        )

        # Both chains have been evaluated and both banks written, so one line
        # carries the tick.
        self._emit_gate_light_line(
            _scrum_chain_result, _fold_chain_result, summary, float(ticker.last)
        )
        _scrum_sent = bool(self._last_gate_state.get("scrum_armed"))
        if not _scrum_sent and not _fold_chain_result.should_fire:
            self._emit_gate_decision_at_quiet_tick(GATE_CHAIN_EXIT)
        _fold_wanted = delta < 0.0 and not below_interval
        if _fold_chain_result.should_fire:
            if await self._first_buy_clears(
                ticker, symbol, current_value, _cartridge_pct
            ) and await self._tick_fold_target_delta(
                ticker, summary, delta, _distance, _fold_chain_result
            ):
                return

        elif _fold_wanted and not _fold_rule_one and not is_bearish:
            if self._refusal_is_new("fold_ta_hold", ticker.last):
                _dir_ok = eff_direction in (
                    SignalDirection.BEARISH,
                    SignalDirection.NEUTRAL,
                )
                if not _dir_ok:
                    _why = f"TA={eff_direction.name} is not BEARISH or " f"NEUTRAL"
                elif eff_confidence < _fold_floor:
                    _why = (
                        f"TA={eff_direction.name} but confidence "
                        f"{eff_confidence:.4f} < {_fold_floor:.4f} "
                        f"floor"
                    )
                else:
                    _why = (
                        f"TA={eff_direction.name}, confidence "
                        f"{eff_confidence:.2f} — blocked by an override, "
                        f"not by direction or confidence"
                    )
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"HOLD FOLD: Target Delta ${delta:+.4f} — {_why}",
                )

        elif (
            _fold_wanted
            and not _fold_rule_one
            and is_bearish
            and not fold_ok_midline
            and not _bb_lower_zone
        ):
            if self._refusal_is_new("fold_bb_midline", ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=f"HOLD FOLD: BEARISH with Target Delta ${delta:+.4f}, "
                    f"but the "
                    f"{self._phantom_lock_timeframe or 'higher-timeframe'} "
                    f"phantom lock holds the fold outside the BB Tolerance zone.",
                )

        elif (
            _fold_wanted
            and not _fold_rule_one
            and is_bearish
            and fold_ok_midline
            and not _mem253_at_ceiling
            and not _bb_below_lower_dt
            and not _cb_blocks_fold
        ):
            if self._refusal_is_new("fold_bb_lower_detect", ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD REFUSED (BB Tolerance): bb_pos={bb_pos:.3f} > "
                        f"{_bb_lower_dt:.3f}, so price is not within "
                        f"{float(self.config.bb_tolerance_pct):g}% of price of "
                        f"the lower band. A fold waits for the zone."
                    ),
                )
                self._emit_trade_notification(
                    "FOLD",
                    "REFUSED",
                    f"bb_pos {bb_pos:.3f} > zone line {_bb_lower_dt:.3f}",
                )

        elif (
            _fold_wanted
            and not _fold_rule_one
            and is_bearish
            and fold_ok_midline
            and not _mem253_at_ceiling
            and _bb_below_lower_dt
            and _cb_blocks_fold
        ):
            if self._refusal_is_new("fold_soft_breaker", ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"FOLD BLOCKED by SOFT CIRCUIT BREAKER: trip @ "
                        f"{self._cb_soft_trip_pct:.2f}% "
                        f"(threshold "
                        f"{self.config.circuit_breaker_soft_pct:.2f}%); "
                        f"{self._cb_soft_cooldown_remaining} candle(s) of "
                        f"cooldown remaining before FOLD side re-opens."
                    ),
                )

        await self._tick_hedge_replenish(
            ticker,
            summary,
            symbol,
            current_value,
            _cartridge_pct,
            bb_pos,
            _bullish_no_hunger,
        )

        await self._tick_distribute(ticker, summary, _bullish_no_hunger)

        self._last_price = ticker.last

    async def _tick_hedge_replenish(
        self,
        ticker: Any,
        summary: VotingSummary,
        symbol: str,
        current_value: float,
        cartridge_pct: float,
        bb_pos: float,
        bullish_no_hunger: bool,
    ) -> None:
        """Buy into the gap under ``_target_balance`` below ``_entry_price`` from ``_hedge_bal`` through ``_execute_buy``, none while ``_farthest_open_order`` names an open buy."""
        from .container.config import NO_ORDER_BACK
        from .gate_vocabulary import open_order_hold
        from .scrumming.sizing import HEDGE_SPENT_USD
        from .vote_boost import FOLD_SIDE

        _gap = self._target_balance - (
            (self._current_holdings + self._open_order_units(SIDE_BUY))
            * ticker.last
            * float(self._quote_to_usd or 1.0)
        )
        if not (
            self.config.hedge_rebalance_active
            and self._hedge_bal > HEDGE_SPENT_USD
            and 0.0 < ticker.last < self._entry_price
            and _gap > 0
            and not bullish_no_hunger
            and bb_pos < 0.40
            and _gap / max(self._target_balance, 1e-9) >= 0.01
        ):
            return
        _use = min(self._hedge_bal * 0.5, _gap)
        if not (
            _use > 0.01
            and await self._first_buy_clears(
                ticker, symbol, current_value, cartridge_pct
            )
            and not self._rule_one_holds("HEDGE BUY", FOLD_SIDE, ticker.last)
        ):
            return
        _holder = self._farthest_open_order(SIDE_BUY)
        if _holder is not None:
            if self._refusal_is_new("hedge_open_buy", ticker.last):
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"HEDGE HELD: {open_order_hold(_holder)} has no fill yet, "
                        f"so no second buy goes out until it fills or is "
                        f"cancelled (gap=${_gap:.4f}, reserve=${self._hedge_bal:.2f} "
                        f"unchanged)."
                    ),
                )
            return
        _watch = self.order_watch(ticker)
        hedge_fill = await self._execute_buy(
            _use,
            ticker.last,
            summary,
            trace_context={
                "path": "hedge_replenish",
                "hedge_bal": f"${self._hedge_bal:.4f}",
                "gap": f"${_gap:.4f}",
                "use": f"${_use:.4f}",
            },
            booker="_book_hedge_fill",
            booking={
                "use": float(_use),
                "gap": float(_gap),
                "bb_pos": float(bb_pos),
                "intended": float(ticker.last),
            },
            decision=HEDGE_BUY,
            watch=_watch,
        )
        if hedge_fill is not None and hedge_fill > 0:
            return
        if _watch.sent and _watch.open_order_hold:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"HEDGE PLACED: {_watch.open_order_hold} has no fill yet "
                    f"(gap=${_gap:.4f}, use=${_use:.4f}). Each fill "
                    f"books when the venue reports it, and the reserve "
                    f"${self._hedge_bal:.2f} falls by what it costs then."
                ),
            )
            return
        if self._refusal_is_new("hedge_buy_refused", ticker.last):
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"HEDGE ABORTED: buy failed at "
                    f"${ticker.last:.8f} (gap=${_gap:.4f}, "
                    f"reserve=${self._hedge_bal:.2f} unchanged): "
                    f"{_watch.open_order_hold or _watch.refusal or NO_ORDER_BACK}. "
                    f"No state update. Retry next tick if gates still pass."
                ),
            )

    async def _book_hedge_fill(
        self,
        units: float,
        fill_price: float,
        asked: float,
        first: bool,
        *,
        use: float,
        gap: float,
        bb_pos: float,
        intended: float,
    ) -> None:
        """Book one settled piece of a hedge buy as a lot and announce it as a ``HEDGE`` fill for ``_book_hedge_budget``."""
        hedge_fill = fill_price
        _hedge_asset = float(units)
        _use = float(use) * (min(1.0, _hedge_asset / asked) if asked > 0 else 1.0)
        self._main_lots.append(
            {
                "units": _hedge_asset,
                "initial_buy_price": hedge_fill,
            }
        )
        _hedge_spent = min(_use, _hedge_asset * hedge_fill)
        if first:
            self._hedge_trades += 1
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=f"HEDGE REBALANCE: spent ${_hedge_spent:.4f} "
            f"of ${_use:.4f} asked "
            f"→ bought {_hedge_asset:.6f} @ ${hedge_fill:.8f} "
            f"(intended ${intended:.8f}), "
            f"gap=${gap:.4f} ({gap/max(self._target_balance, 1e-9)*100:.1f}%), "
            f"bb={bb_pos:.0%}. Trade #{self._hedge_trades}",
        )
        self._emit_voting_panel_snapshot_at_fire(side="BUY", trade_action="HEDGE")
        self._emit_gate_decision_at_fire(side="BUY", trade_action="HEDGE")
        self._last_trade_price = hedge_fill
        self._announce_fill(
            kind="HEDGE",
            side=FILL_BUY,
            units=_hedge_asset,
            price=hedge_fill,
            usd=_hedge_spent,
            profit=0.0,
            operator_initiated=False,
            fee=self._fill_fee_fields(hedge_fill),
            spent_event_ids=(),
            opened_event_ids=self._take_opened_stack_events(),
        )

    async def _check_detonation_trigger(self, ticker) -> bool:
        """Check the higher-timeframe signal for a detonation trigger, edge-triggered
        and rate-limited to ``_DETONATION_CHECK_INTERVAL_S``.

        Requires:
            ``detonation_enabled``, a current value above the anchor, and
            BULLISH at or above ``detonation_confidence_min`` where
            ``three_agree`` holds on that vote. The latch and
            the rate limit are persisted state that survives a restart.

            The value is taken from the larger of ``_current_holdings`` and
            ``_audited_venue_units``, the last reading an audit recorded, so a
            position the venue holds above the anchor reaches
            ``_execute_detonation`` even while the attributed count sits below
            it. The audited figure is already in memory; this check asks no
            venue for a balance.

        Returns:
            True if the trigger fired this call, False otherwise.

        """
        if not getattr(self.config, "detonation_enabled", False):
            return False

        price = getattr(ticker, "last", None) or 0.0
        if price <= 0:
            return False
        audited_units = (
            as_finite_float(getattr(self, "_audited_venue_units", 0.0)) or 0.0
        )
        current_value = priced_usd(
            max(self._current_holdings, max(0.0, audited_units)),
            price,
            float(self._quote_to_usd or 1.0),
        )
        if current_value <= self._anchor_target_balance:
            return False

        now = time.time()
        elapsed = now - self._detonation_last_check_ts
        if elapsed < _DETONATION_CHECK_INTERVAL_S:
            return False
        self._detonation_last_check_ts = now

        tf = getattr(self.config, "detonation_timeframe", "1d") or "1d"
        # One unobserved detonation candle retires the latch; a shorter gap keeps it.
        latch_ttl = max(
            float(TIMEFRAME_SECONDS.get(tf, TIMEFRAME_SECONDS["1d"])),
            _DETONATION_LATCH_MIN_TTL_S,
        )
        if elapsed >= latch_ttl:
            self._detonation_last_signal_bullish = False

        from .band_touch import MS_PER_S
        from .candle_feed import (
            READ_CANDLES,
            VOTE_CANDLES,
            fill_empty_intervals,
            history_candles,
            stop_history,
        )
        from .indicators.zscore import chart_turns

        try:
            rows = list(
                await self._get_ohlcv(self.config.symbol, tf, limit=READ_CANDLES) or []
            )
        except Exception as exc:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"DETONATION check: failed to fetch {tf} "
                    f"candles: {exc}. Will retry in 1h."
                ),
            )
            return False

        candles = rows[-VOTE_CANDLES:]
        if not candles:
            return False

        try:
            engine = VotingEngine(weights=self._ta_weights)
            seconds = TIMEFRAME_SECONDS.get(tf, TIMEFRAME_SECONDS["1d"])
            parsed = fill_empty_intervals(
                candles_from_raw(candles), seconds * MS_PER_S, VOTE_CANDLES
            )
            if len(parsed) < MIN_CANDLES_FOR_TA:
                return False
            history = fill_empty_intervals(
                history_candles(rows), seconds * MS_PER_S, READ_CANDLES
            )
            turns = chart_turns(self.config.exchange_id, self.config.symbol, tf)
            history = await stop_history(
                self._get_ohlcv, self.config.symbol, tf, history, turns
            )
            summary = engine.compute_all(parsed, tf, history=history, turns=turns)
        except Exception as exc:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"DETONATION check: TA engine failed: {exc}. " f"Will retry in 1h."
                ),
            )
            return False

        conf_min = float(
            getattr(
                self.config,
                "detonation_confidence_min",
                DETONATION_CONFIDENCE_MIN_DEFAULT,
            )
        )
        clears_bar = (
            summary.consensus_direction == SignalDirection.BULLISH
            and summary.consensus_confidence >= conf_min
        )
        is_bullish = clears_bar and three_agree(
            summary.consensus_confidence, summary.signals
        )

        fired = is_bullish and not self._detonation_last_signal_bullish
        self._detonation_last_signal_bullish = is_bullish

        if fired:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"DETONATION TRIGGERED: {tf} BULLISH at "
                    f"confidence {summary.consensus_confidence:.2f} "
                    f"(>={conf_min:.2f}). Harvesting everything "
                    f"above anchor ${self._anchor_target_balance:.2f}."
                ),
            )
        elif is_bullish:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"DETONATION: {tf} still BULLISH conf="
                    f"{summary.consensus_confidence:.2f}; no "
                    f"edge transition, holding."
                ),
            )
        elif clears_bar:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"DETONATION HELD: {tf} BULLISH at confidence "
                    f"{summary.consensus_confidence:.4f} clears the bar "
                    f"{conf_min:.2f}, and two indicators reach "
                    f"{two_indicator_ceiling(summary.signals):.4f} on this "
                    f"vote, so the detonation waits for a third to agree."
                ),
            )

        return fired

    async def _read_shadow_regime(self) -> str:
        """The ``regime_of`` a vote on ``READ_CANDLES`` candles of ``detonation_timeframe``,
        its ``VOTE_CANDLES`` newest for every voter but the Z-Score, read at most once in
        ``_DETONATION_CHECK_INTERVAL_S`` and ``REGIME_NONE`` on a failed read.

        The detonation trigger's own clock and timeframe name both ends of a regime,
        and each change of reading writes one line to ``bot.log``.
        """
        now = time.time()
        if now - self._shadow_regime_ts < _DETONATION_CHECK_INTERVAL_S:
            return self._shadow_regime
        self._shadow_regime_ts = now
        tf = getattr(self.config, "detonation_timeframe", "1d") or "1d"
        regime = REGIME_NONE
        try:
            from .band_touch import MS_PER_S
            from .candle_feed import (
                READ_CANDLES,
                VOTE_CANDLES,
                fill_empty_intervals,
                history_candles,
                stop_history,
            )
            from .indicators.zscore import chart_turns

            rows = list(
                await self._get_ohlcv(self.config.symbol, tf, limit=READ_CANDLES) or []
            )
            candles = rows[-VOTE_CANDLES:]
            seconds = TIMEFRAME_SECONDS.get(tf, TIMEFRAME_SECONDS["1d"])
            parsed = fill_empty_intervals(
                candles_from_raw(candles), seconds * MS_PER_S, VOTE_CANDLES
            )
            if len(parsed) >= MIN_CANDLES_FOR_TA:
                engine = VotingEngine(weights=self._ta_weights)
                history = fill_empty_intervals(
                    history_candles(rows), seconds * MS_PER_S, READ_CANDLES
                )
                turns = chart_turns(self.config.exchange_id, self.config.symbol, tf)
                history = await stop_history(
                    self._get_ohlcv, self.config.symbol, tf, history, turns
                )
                regime = regime_of(
                    engine.compute_all(parsed, tf, history=history, turns=turns)
                )
            else:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"SHADOW REGIME: the venue served {len(candles or [])} {tf} "
                        f"candles over {len(parsed)} intervals and a vote needs "
                        f"{MIN_CANDLES_FOR_TA}, so no regime reads. Will retry in 1h."
                    ),
                )
        except Exception as exc:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=f"SHADOW REGIME: {tf} vote failed: {exc}. Will retry in 1h.",
            )
        if regime != self._shadow_regime:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"SHADOW REGIME: {tf} vote reads {regime or 'no regime'}, "
                    f"was {self._shadow_regime or 'no regime'}."
                ),
            )
        self._shadow_regime = regime
        return regime

    def clear_stack_tranches(self, reason: str = "operator", only: Any = None) -> dict:
        """Discard this bot's pending Stack tranches, or ``only`` alone where named, trading nothing.

        Kept:
            A tranche ``holds_live_order`` reads holds a resting LIMIT SELL,
            its own or one joined to it, so it is kept and counted.

        Untouched:
            Holdings, ``_main_lots``, the fold queue, wire credits, the target
            and the anchor. Every discarded record moves ``_stack_discarded``
            and nothing else, keeping ``created - discarded == open`` true.

        Returns:
            A report of what was discarded. Never raises.

        """
        from .stack_math import holds_live_order

        _all = list(self._stack_tranches or [])
        _keep: list[dict] = []
        _drop: list[dict] = []
        for _t in _all if only is None else [t for t in _all if t is only]:
            if holds_live_order(_t):
                _keep.append(_t)
            else:
                _drop.append(_t)

        # An unreadable size is counted in ``_size_unreadable``, not skipped.
        _size = 0.0
        _size_unreadable = 0
        for _t in _drop:
            _one = as_finite_float(_t.get("size", 0))
            if _one is None:
                _size_unreadable += 1
            else:
                _size += _one

        report = {
            "bot_id": self.bot_id,
            "symbol": getattr(self.config, "symbol", ""),
            "count": len(_drop),
            "kept_live_order": len(_keep),
            "size": round(_size, 8),
            "size_unreadable": _size_unreadable,
            "reason": str(reason),
        }
        if not _drop:
            return report

        self._stack_tranches = [t for t in _all if all(t is not one for one in _drop)]
        self._stack_discarded = (
            int(as_finite_float(getattr(self, "_stack_discarded", 0)) or 0.0)
            + report["count"]
        )

        _kept_note = ""
        if report["kept_live_order"]:
            _kept_note = (
                f" {report['kept_live_order']} tranche(s) KEPT: they "
                f"hold resting exchange orders, and removing a record "
                f"that owns a live order would strand it."
            )
        _unreadable_note = ""
        if _size_unreadable:
            _unreadable_note = (
                f" {_size_unreadable} discarded record(s) carried an "
                f"unreadable size and sit outside that total."
            )
        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"STACK TRANCHES CLEARED ({reason}): discarded "
                    f"{report['count']} tranche(s) covering "
                    f"{report['size']:.8f} base units. No order was "
                    f"placed or cancelled; holdings, cost basis and "
                    f"target balance are "
                    f"unchanged.{_kept_note}{_unreadable_note}"
                ),
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("clear_stack_tranches: log emit failed: %s", exc)

        logger.info(
            "Bot %s: cleared %d stack tranche(s) (%.8f units, %d "
            "unreadable size, %d kept holding live orders) reason=%s",
            self.bot_id,
            report["count"],
            report["size"],
            _size_unreadable,
            report["kept_live_order"],
            reason,
        )
        return report

    def clear_stack_lifetime_counters(self, reason: str = "operator") -> dict:
        """Reset ``_stack_created`` and ``_stack_discarded`` to zero.

        Also sets:
            ``_stack_counters_reset_ts``, so a cleared bot is distinguishable
            from one that never opened a stack. A bot whose two counters
            already read zero is left alone.

        Untouched:
            The open ``_stack_tranches``, the fold counters, wire credits,
            holdings, lots and the target.

        Returns:
            A report of the two values destroyed. Never raises.

        """
        _before = {
            "created": int(as_finite_float(getattr(self, "_stack_created", 0)) or 0.0),
            "discarded": int(
                as_finite_float(getattr(self, "_stack_discarded", 0)) or 0.0
            ),
        }
        report = {
            "bot_id": self.bot_id,
            "symbol": getattr(self.config, "symbol", ""),
            "before": dict(_before),
            "cleared": sum(_before.values()),
            "open_tranches": len(self._stack_tranches or []),
            "reset_ts": float(
                as_finite_float(getattr(self, "_stack_counters_reset_ts", 0.0)) or 0.0
            ),
            "reason": str(reason),
        }
        if report["cleared"] <= 0:
            return report

        self._stack_created = 0
        self._stack_discarded = 0
        self._stack_counters_reset_ts = float(time.time())
        report["reset_ts"] = self._stack_counters_reset_ts

        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"LIFETIME STACK COUNTERS CLEARED ({reason}): opened "
                    f"{_before['created']}, discarded "
                    f"{_before['discarded']} are now zero. No tranche and "
                    f"no holding was touched; {report['open_tranches']} "
                    f"stack tranche(s) remain in the ledger."
                ),
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("clear_stack_lifetime_counters: log emit failed: %s", exc)

        logger.info(
            "Bot %s: cleared lifetime stack counters (opened=%d "
            "discarded=%d) reason=%s open_tranches=%d",
            self.bot_id,
            _before["created"],
            _before["discarded"],
            reason,
            report["open_tranches"],
        )
        return report

    def _ladder_refused(
        self, reasons: Optional[list[str]], why: str, line: str
    ) -> None:
        """Put ``why`` on ``reasons`` where given, else write ``line`` to the bot log where it holds text."""
        if reasons is not None:
            reasons.append(why)
        elif line:
            self._bus.emit("bot.log", bot_id=self.bot_id, message=line)

    async def _open_fold_stack(
        self,
        base_price: float,
        units: float,
        origin: str,
        floor_ref_price: float,
        summary: Optional[VotingSummary] = None,
        watch: Optional[OrderWatch] = None,
        reasons: Optional[list[str]] = None,
    ) -> int:
        """Split the ``units`` a buy at ``base_price`` brought into Stack Tranches above it.

        ``origin`` names the buy, one of ``FOLD_STACK_ORIGINS``. ``floor_ref_price`` is
        written on every rung as ``STACK_FLOOR_REF_KEY``, and a new rung combines only
        with a pending rung holding the same figure. A new rung that
        ``units_above_target`` does not admit beside every resting sale is not placed.
        ``watch`` names the prices the ladder stands on, the bot's own last price where
        it is None. Where none opens, ``_ladder_refused`` puts why on ``reasons``.

        Returns:
            The number of tranches created, 0 when none were, or ``LADDER_STOPPED``
            when an old price stopped it. Populates ``self._stack_tranches`` and
            records ``origin`` on every tranche, none of which sends an order.

        """
        _watch = watch or self.order_watch()
        _hold = self.order_refusal(_watch)
        if ladder_held(_watch, _hold):
            self._report_held_order(_watch, "SELL", self.config.symbol, _hold)
            self._ladder_refused(
                reasons,
                f"an old price stopped the ladder: {_hold}",
                f"STACK STOPPED: the ladder from {origin} for "
                f"{float(units):.6f} units opened no Stack Tranche: {_hold}. Its "
                f"units stay in the position.",
            )
            return LADDER_STOPPED

        from .scrumming.sizing import (
            EVENT_ID_KEY,
            EVENT_UNITS_KEY,
            EVENT_USD_KEY,
            SIDE_SELL,
            opposing_event_id,
        )
        from .stack_math import (
            STACK_FLOOR_REF_KEY,
            STACK_PRICE_KEY,
            merge_into_pending_tranches,
            split_scrum_into_tranches,
        )

        _floor_ref = max(0.0, float(floor_ref_price or 0.0))

        try:
            min_opposing_pct = self.opposing_trade_distance_pct()
        except DistanceSettingUnreadable as _unread:
            self._ladder_refused(
                reasons,
                f"{_unread}, so the opposing trade distance the ladder anchors on "
                f"cannot be read",
                f"STACK OPEN FAILED: {_unread}, so the opposing trade "
                f"distance the ladder anchors on cannot be read. Stack not "
                f"opened.",
            )
            return 0

        n_target = int(getattr(self.config, "stack_tranche_count_target", 3) or 3)
        split_dist = float(getattr(self.config, "split_distance", 1.0) or 1.0)
        spacing = str(getattr(self.config, "stack_spacing_mode", "linear") or "linear")
        _rules = await self._get_market_rules(self.config.symbol)
        if self.held_by_age(_watch, "SELL"):
            self._ladder_refused(
                reasons, f"an old price stopped the ladder: {_watch.aged}", ""
            )
            return LADDER_STOPPED
        from .bot_variants import WHOLE_UNIT_STACK

        _whole = await self._trades_whole_units(SIDE_SELL, WHOLE_UNIT_STACK)
        # Passed through unmasked: None is the venue publishing no size rule,
        # and split_scrum_into_tranches refuses an unknown floor.
        min_order = rung_floor_units(_rules, float(base_price))

        try:
            tranches = split_scrum_into_tranches(
                scrum_price=base_price,
                scrum_size=units,
                n_target=n_target,
                split_distance_pct=split_dist,
                spacing_mode=spacing,
                min_opposing_pct=min_opposing_pct,
                min_order_size=min_order,
            )
        except ValueError as e:
            self._ladder_refused(
                reasons,
                f"the Stack ladder could not be split: {e}",
                f"STACK OPEN FAILED: the Stack ladder could not be split: {e}. "
                f"Stack not opened.",
            )
            logger.warning("Bot %s stack open failed: %s", self.bot_id, e)
            return 0

        from src.simulator.clone.bubble import clock_time as _t

        now = _t.time()
        try:
            _open_conf = float(getattr(summary, "consensus_confidence", 0.0) or 0.0)
        except (TypeError, ValueError):
            _open_conf = 0.0
        _open_dir = str(getattr(summary, "consensus_direction", "stack") or "stack")
        _visible = not self._invisible

        _event_id = opposing_event_id(f"STACK_{origin.upper()}", now)
        _event_usd = float(units) * float(base_price)
        _fresh_rungs = [
            {
                "index": t.index,
                "price": t.price,
                "size": t.size,
                "status": "pending",
                "opened_ts": now,
                "opened_at_scrum_price": base_price,
                "origin": origin,
                "order_id": None,
                "visible": _visible,
                "open_confidence": _open_conf,
                "open_direction": _open_dir,
                "activated": False,
                "activated_ts": 0.0,
                EVENT_ID_KEY: _event_id,
                EVENT_UNITS_KEY: float(units),
                EVENT_USD_KEY: _event_usd,
                **({STACK_FLOOR_REF_KEY: _floor_ref} if _floor_ref > 0.0 else {}),
            }
            for t in tranches
        ]
        _fresh_rungs = self._fresh_tranches_sized_to_target(
            _fresh_rungs, origin, _rules, reasons, whole=_whole
        )
        if not _fresh_rungs:
            return 0
        _fresh_rungs, _combined_n, _combined_size = merge_into_pending_tranches(
            [r for r in self._stack_tranches if rung_floor_ref(r) == _floor_ref],
            _fresh_rungs,
            sum_keys=(EVENT_UNITS_KEY, EVENT_USD_KEY),
            id_key=EVENT_ID_KEY,
        )
        if _combined_n:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"STACK TRANCHE COMBINED: {_combined_n} new rung(s) "
                    f"holding {_combined_size:.8f} units sat within 0.1% of "
                    f"a pending Stack Tranche with no venue order and were "
                    f"combined into it. No order was placed for them."
                ),
            )
        self._stack_tranches.extend(_fresh_rungs)
        self._stack_created += len(_fresh_rungs)
        _mode_label = "VISIBLE" if _visible else "INVISIBLE"
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"STACK OPENED [{_mode_label}] "
                f"({len(_fresh_rungs)} tranches) from {origin} @ "
                f"${base_price:.8f}, size {units:.6f}. No order is sent. "
                f"Prices: "
                f"{[f'${r[STACK_PRICE_KEY]:.8f}' for r in _fresh_rungs[:5]]}"
                f"{'…' if len(_fresh_rungs) > 5 else ''}"
            ),
        )
        # A rung combined into a pending one still holds these units.
        return len(_fresh_rungs) + _combined_n

    def _resting_sales(self) -> list:
        """``_open_stack_sales`` followed by a ``RestingSale`` for each ``_sent_orders`` sale."""
        from .container.press_outcome import unfilled_units
        from .scrumming.sizing import RestingSale

        return self._open_stack_sales() + [
            RestingSale(
                as_finite_float(held.get("price")) or 0.0, unfilled_units(held), held
            )
            for held in self._sent_orders("sell")
        ]

    def _open_orders_of(self, side: str) -> list[dict]:
        """``BotContainer._open_orders_of``, and on a sale each ``_open_stack_sales`` order in the same shape."""
        held = super()._open_orders_of(side)
        if side != "sell":
            return held
        return held + [
            {
                "order_id": sale.record["order_id"],
                "side": "sell",
                "asked": sale.units,
                "booked": 0.0,
                "price": sale.price,
            }
            for sale in self._open_stack_sales()
            if sale.record.get("order_id")
        ]

    def _buy_room_units(self, price: float) -> float:
        """``units_below_target`` at ``price`` after the ``_open_order_units`` of this bot's open buys: the units any buy there takes."""
        from .scrumming.sizing import units_below_target

        return units_below_target(
            self._current_holdings + self._open_order_units("buy"),
            self._target_balance,
            price,
            float(self._quote_to_usd or 1.0),
        )

    def _open_stack_sales(self) -> list:
        """A ``RestingSale`` for each pending Stack Tranche order of ``order_records`` with units left and no cancel sent."""
        from .scrumming.sizing import CANCEL_SENT_KEY, RestingSale
        from .stack_math import order_records, rung_is_pending, rung_open_units

        sales = []
        for one in (
            record
            for rung in self._stack_tranches
            if isinstance(rung, dict)
            for record in order_records(rung)
        ):
            if not rung_is_pending(one):
                continue
            units = rung_open_units(one)
            if units > 0.0 and not one.get(CANCEL_SENT_KEY):
                price = as_finite_float(one.get("price")) or 0.0
                sales.append(RestingSale(price, units, one))
        return sales

    def _held_sales(self) -> list:
        """Each ``_resting_sales`` sale this bot sent whose ``path_booker``, else ``booker``, ``TARGET_HELD_SALE_BOOKERS`` names."""
        from .scrumming.sizing import TARGET_HELD_SALE_BOOKERS

        held = []
        for sale in self._resting_sales():
            context = sale.record.get("context")
            path = context.get("path_booker") if isinstance(context, dict) else None
            if (path or sale.record.get("booker")) in TARGET_HELD_SALE_BOOKERS:
                held.append(sale)
        return held

    def _fresh_tranches_sized_to_target(
        self,
        fresh: list[dict],
        origin: str,
        rules: Any,
        reasons: Optional[list[str]] = None,
        whole: bool = False,
    ) -> list[dict]:
        """The ``fresh`` Stack Tranches at ``booked_price``, laid by ``whole_unit_rungs`` where ``whole``, held to ``sales_within_target``, less those under ``rung_floor_units``; with none left, why goes on ``reasons``."""
        from .bot_variants import WHOLE_UNIT_STACK
        from .scrumming.sizing import (
            WHOLE_UNITS,
            RestingSale,
            booked_price,
            sales_within_target,
            sized_units,
            whole_unit_rungs,
        )

        whole = whole and self.variant_reaches(WHOLE_UNIT_STACK)
        for rung in fresh:
            rung["price"] = booked_price(rules, rung["price"])
        offered = math.fsum(sale.units for sale in self._resting_sales())
        asked = math.fsum(float(r["size"]) for r in fresh)
        if whole:
            ascending = sorted(fresh, key=lambda r: float(r["price"]))
            laid = whole_unit_rungs(
                [float(r["price"]) for r in ascending],
                asked,
                self._current_holdings - offered,
                self._target_balance,
                float(self._quote_to_usd or 1.0),
                getattr(rules, "price_increment", None),
            )
            fresh = [
                dict(rung, price=price, size=size)
                for rung, (price, size) in zip(ascending, laid)
            ]
        kept = list(fresh)
        admitted: list[float] = []
        while kept:
            admitted = sales_within_target(
                [RestingSale(float(r["price"]), float(r["size"]), r) for r in kept],
                self._current_holdings - offered,
                self._target_balance,
                float(self._quote_to_usd or 1.0),
                trim=True,
            )
            if whole:
                admitted = [sized_units(units, WHOLE_UNITS) for units in admitted]
            small = [
                r
                for r, units in zip(kept, admitted)
                if units <= 0.0
                or units < (rung_floor_units(rules, float(r["price"])) or 0.0)
            ]
            if not small:
                break
            lowest = min(small, key=lambda r: float(r["price"]))
            kept = [r for r in kept if r is not lowest]
        for rung, units in zip(kept, admitted):
            rung["size"] = min(float(rung["size"]), units)
        placed = math.fsum(float(r["size"]) for r in kept)
        if not kept and reasons is not None:
            reasons.append(
                f"the units above the Target at the new Stack Tranche prices, after "
                f"the {offered:.8f} units this bot's Stack Tranches and open sale "
                f"orders already offer, leave no Stack Tranche of the venue's minimum "
                f"size"
            )
        elif placed < asked:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"STACK TRANCHES HELD TO THE TARGET: {len(kept)} of {len(fresh)} "
                    f"new Stack Tranche(s) from {origin} go out holding {placed:.8f} "
                    f"of {asked:.8f} units, the units above the Target at their "
                    f"prices after the {offered:.8f} units already resting. The "
                    f"rest stays in the position."
                ),
            )
        return kept

    async def guarded_place_order(
        self,
        symbol: str,
        side: "OrderSide",
        order_type: "OrderType",
        amount: float,
        price: Optional[float] = None,
        purpose: str = "trade",
        watch: Optional[OrderWatch] = None,
        below_target: str = "",
    ) -> Any:
        """``BotContainer.guarded_place_order``, answering None with ``BELOW_TARGET_SALE`` on ``watch``, and through ``refusal_step``, for a sale ``_sale_target_refusal`` refuses at its ``booked_price``, unless ``below_target`` names its event."""
        from .scrumming.sizing import BELOW_TARGET_SALE, booked_price

        if side == OrderSide.SELL and not below_target:
            rules = await self._get_market_rules(symbol)
            refusal = self._sale_target_refusal(
                amount, None if price is None else booked_price(rules, price)
            )
            if refusal:
                self._bus.emit("bot.log", bot_id=self.bot_id, message=refusal)
                if watch is not None:
                    watch.refusal = BELOW_TARGET_SALE
                self.refusal_step("SELL", symbol, BELOW_TARGET_SALE, watch)
                return None
        return await super().guarded_place_order(
            symbol,
            side,
            order_type,
            amount,
            price=price,
            purpose=purpose,
            watch=watch,
        )

    def _trade_room_units(self, price: float) -> float:
        """``units_above_target`` at ``price`` after the ``_open_order_units`` of this bot's open sales: the units any sale there takes."""
        from .scrumming.sizing import units_above_target

        return units_above_target(
            self._current_holdings - self._open_order_units("sell"),
            self._target_balance,
            price,
            float(self._quote_to_usd or 1.0),
        )

    def _sale_target_refusal(self, amount: Any, price: Optional[float]) -> str:
        """The SALE REFUSED line for ``amount`` at ``price`` past ``_trade_room_units``, else empty."""
        from .scrumming.sizing import SALE_ROOM_TOLERANCE_UNITS

        units = as_finite_float(amount)
        if units is None or units <= 0.0:
            return ""
        at = as_finite_float(price) or as_finite_float(self.stats.current_price) or 0.0
        room = self._trade_room_units(at)
        if units <= room + SALE_ROOM_TOLERANCE_UNITS:
            return ""
        return (
            f"SALE REFUSED (Target Balance): SELL {self.config.symbol} {units:.8f} "
            f"at ${at:.8f} would take the held units below the Target. "
            f"{room:.8f} units stand above it at that price after the "
            f"{self._open_order_units('sell'):.8f} units in open sales this bot sent. "
            f"Nothing is sent."
        )

    def _split_stack_sales(self) -> tuple[list, list, list]:
        """``_open_stack_sales`` as venue orders, those a sale opened, and the order-free rest, which ``sales_past_target`` weighs alone."""
        from .scrumming.sizing import FOLD_STACK_ORIGINS

        ordered: list = []
        unanswered: list = []
        weighed: list = []
        for sale in self._open_stack_sales():
            if sale.record.get("order_id"):
                ordered.append(sale)
            elif sale.record.get("origin") not in FOLD_STACK_ORIGINS:
                unanswered.append(sale)
            else:
                weighed.append(sale)
        return ordered, unanswered, weighed

    def _sales_to_cancel(self) -> list:
        """Stack Tranche venue orders, sale-opened Stack Tranches, ``sales_past_target`` names once ``_initialised``, and ``_left_zone`` held sales, with why."""
        from .scrumming.sizing import SIDE_SELL, ZONE_LEFT_CANCEL, sales_past_target

        ordered, unanswered, weighed = self._split_stack_sales()
        held = self._held_sales()
        units = self._current_holdings
        target = self._target_balance
        rate = float(self._quote_to_usd or 1.0)
        past = (
            sales_past_target(weighed, units, target, rate)
            + sales_past_target(held, units, target, rate)
            if self._initialised
            else []
        )
        named = {id(sale) for sale in past}
        left = [
            sale
            for sale in held
            if id(sale) not in named and self._left_zone(sale.record, SIDE_SELL)
        ]
        return (
            [
                (
                    sale,
                    "a Stack Tranche keeps no open order of its own: the gates and the "
                    "Target Delta decide its sale",
                )
                for sale in ordered
            ]
            + [
                (sale, "a sale opened it, and only a buy opens a Stack Tranche")
                for sale in unanswered
            ]
            + [
                (
                    sale,
                    f"its fill at ${sale.price:.8f} would take the held units below the "
                    f"Target",
                )
                for sale in past
            ]
            + [(sale, ZONE_LEFT_CANCEL) for sale in left]
        )

    def _order_zone(self, side: str) -> Optional[bool]:
        """True where ``stats.current_price`` stands in the BB Tolerance zone of ``side``'s band, False outside it, None unread."""
        from .indicators.bb_proximity import band_zone_at, panel_band
        from .scrumming.sizing import SIDE_SELL

        summary = self._last_summary
        band = panel_band(summary.signals) if summary is not None else None
        price = as_finite_float(self.stats.current_price) or 0.0
        if band is None or price <= 0.0:
            return None
        sells = side == SIDE_SELL
        upper, lower = band_zone_at(
            band, price, 1.0 if sells else -1.0, float(self.config.bb_tolerance_pct)
        )
        return upper if sells else lower

    def _left_zone(self, record: dict, side: str) -> bool:
        """True where ``record`` stood in ``side``'s zone at an earlier read and ``_order_zone`` now reads price outside it."""
        from .scrumming.sizing import ZONE_SEEN_KEY

        return bool(record.get(ZONE_SEEN_KEY)) and self._order_zone(side) is False

    def _note_order_zones(self) -> None:
        """Mark ``ZONE_SEEN_KEY`` on each open venue order whose side's zone ``_order_zone`` reads holding the price."""
        from .scrumming.sizing import SIDE_SELL, ZONE_SEEN_KEY

        for side in (SIDE_SELL, SIDE_BUY):
            if self._order_zone(side):
                for record in super()._open_orders_of(side):
                    record[ZONE_SEEN_KEY] = True

    async def _cancel_at_venue(
        self,
        record: dict,
        side: str,
        name: str,
        units: float,
        price: float,
        reason: str,
    ) -> Optional[bool]:
        """Send ``record``'s cancel unless ``zone_cancel_wait`` holds it, write its cancel step, and answer True, False refused, None held."""
        from ..exchange.api_logger import asked_because
        from .container.order_path import STEP_CANCEL_REFUSED, STEP_CANCEL_SENT
        from .scrumming.sizing import CANCEL_SENT_KEY, CANCEL_WAIT_KEY, zone_cancel_wait

        oid = str(record.get("order_id") or "")
        symbol = str(record.get("symbol") or self.config.symbol)
        wait = zone_cancel_wait(self._order_zone(side))
        if wait:
            if record.get(CANCEL_WAIT_KEY) != wait:
                record[CANCEL_WAIT_KEY] = wait
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"{name} STAYS OPEN: {units:.8f} units at ${price:.8f} keep "
                        f"order {oid}, because {wait}; its cancel waits, as {reason}."
                    ),
                )
            return None
        record.pop(CANCEL_WAIT_KEY, None)
        try:
            with asked_because(f"the cancel of {name} order {oid}", reason):
                await self.exchange.cancel_order(oid, symbol)
        except Exception as exc:
            self.order_step(
                STEP_CANCEL_REFUSED,
                side.upper(),
                symbol,
                f"the cancel of {name} at ${price:.8f} raised "
                f"{type(exc).__name__}: {exc}; the next read books what the venue "
                f"reports",
                order_id=oid,
                screen=True,
            )
            return False
        record[CANCEL_SENT_KEY] = reason
        self._note_open_order(oid, side, symbol, False)
        counted = self._count_zone_cancel(record, side, reason)
        self.order_step(
            STEP_CANCEL_SENT,
            side.upper(),
            symbol,
            f"the venue took the cancel of {name}, {units:.8f} units at "
            f"${price:.8f}, because {reason}; the next read books what it "
            f"filled{counted}",
            order_id=oid,
            screen=True,
        )
        return True

    def _count_zone_cancel(self, record: dict, side: str, reason: str) -> str:
        """Add one to ``_zone_reentries`` for a ``ZONE_LEFT_CANCEL`` of a ``rezero_order``; answer ``NEXT_REENTRY_FORMAT`` or empty."""
        from .scrumming.reentry import NEXT_REENTRY_FORMAT, rezero_order
        from .scrumming.sizing import ZONE_LEFT_CANCEL

        if reason != ZONE_LEFT_CANCEL or not rezero_order(record, side):
            return ""
        self._zone_reentries[side] = self._zone_reentries.get(side, 0) + 1
        return NEXT_REENTRY_FORMAT.format(count=self._zone_reentries[side])

    def _end_reentry_trades(self, delta: float) -> None:
        """Set ``_zone_reentries`` to zero on each side the Target Delta ``delta`` no longer points to."""
        from .scrumming.sizing import SIDE_SELL

        if not delta < 0.0:
            self._zone_reentries[SIDE_BUY] = 0
        if not delta > 0.0:
            self._zone_reentries[SIDE_SELL] = 0

    def _reentry_bound(self, side: str, price: float) -> float:
        """``reentry_bound`` of ``side``'s armed pivot and ``_entry_price``; ``price`` where the distance settings hold no number."""
        from .scrumming.reentry import reentry_bound

        try:
            held = self.opposing_distance_settings()
        except DistanceSettingUnreadable:
            return price
        if side == SIDE_BUY:
            pivot = self._hyst_ref_fold_side if self._hyst_armed_fold_side else 0.0
        else:
            pivot = self._hyst_ref_scrum_side if self._hyst_armed_scrum_side else 0.0
        entry = as_finite_float(self._entry_price) or 0.0
        return reentry_bound(side, pivot, held.rezero_pct(), entry, held.fee_pct)

    async def _reentry_price(self, side: str, price: float) -> tuple[float, str]:
        """``reentry_price`` of ``price`` at ``side``'s ``_zone_reentries``, with the SENT step's words, empty at no re-entry."""
        from .scrumming.reentry import (
            NO_PRICE_STEP,
            REENTRY_HELD_FORMAT,
            REENTRY_MOVED_FORMAT,
            STEP_PASSES_LINE,
            reentry_price,
        )

        count = self._zone_reentries.get(side, 0)
        if count <= 0:
            return price, ""
        rules = await self._get_market_rules(self.config.symbol)
        tick = as_finite_float(rules.price_step(price)) or 0.0
        if not tick > 0.0:
            return price, REENTRY_HELD_FORMAT.format(count=count, cause=NO_PRICE_STEP)
        moved = reentry_price(
            price,
            side,
            count,
            getattr(self, "_last_book_spread_pct", None),
            tick,
            self._reentry_bound(side, price),
        )
        steps = round(abs(moved - price) / tick)
        if steps == 0:
            return price, REENTRY_HELD_FORMAT.format(
                count=count, cause=STEP_PASSES_LINE
            )
        return moved, REENTRY_MOVED_FORMAT.format(
            steps=steps, last=f"{price:.8f}", count=count
        )

    @order_turn
    async def _cancel_sales(self, cancels: list) -> int:
        """Cancel each ``(RestingSale, reason)`` of ``cancels``, lowest price first, a venue order through ``_cancel_at_venue``; answer how many the venue refused."""
        from .scrumming.sizing import SIDE_SELL

        refused = 0
        for sale, reason in sorted(cancels, key=lambda pair: pair[0].price):
            record = sale.record
            name = (
                "HELD SALE"
                if "booker" in record
                else f"STACK TRANCHE {record.get('index')}"
            )
            if record.get("order_id"):
                sent = await self._cancel_at_venue(
                    record, SIDE_SELL, name, sale.units, sale.price, reason
                )
                refused += int(sent is False)
                continue
            record["status"] = "cancelled"
            record["cancel_reason"] = reason
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"{name} CANCELLED: {sale.units:.8f} units at "
                    f"${sale.price:.8f}, because {reason}. Its units stay in "
                    f"the position."
                ),
            )
        return refused

    @order_turn
    async def _cancel_buys(self) -> int:
        """Cancel through ``_cancel_at_venue`` each open venue buy ``_left_zone`` names; answer how many the venue refused."""
        from .container.press_outcome import unfilled_units
        from .scrumming.sizing import ZONE_LEFT_CANCEL

        refused = 0
        for record in list(super()._open_orders_of(SIDE_BUY)):
            if not self._left_zone(record, SIDE_BUY):
                continue
            sent = await self._cancel_at_venue(
                record,
                SIDE_BUY,
                "HELD BUY",
                unfilled_units(record),
                as_finite_float(record.get("price")) or 0.0,
                ZONE_LEFT_CANCEL,
            )
            refused += int(sent is False)
        return refused

    async def _reconcile_resting_orders(self) -> int:
        """``BotContainer._reconcile_resting_orders``, ``_reconcile_stack_tranches_visible``, ``_note_order_zones``, ``_cancel_sales``, ``_cancel_buys``, then raise the first ``HeldOrderUnread``."""
        from .bot_container import HeldOrderUnread

        booked = 0
        unread: list[HeldOrderUnread] = []
        for read in (
            super()._reconcile_resting_orders,
            self._reconcile_stack_tranches_visible,
        ):
            try:
                booked += await read()
            except HeldOrderUnread as exc:
                unread.append(exc)
        self._note_order_zones()
        await self._cancel_sales(self._sales_to_cancel())
        await self._cancel_buys()
        if unread:
            raise unread[0]
        return booked

    @order_turn
    async def _reconcile_stack_tranches_visible(self) -> int:
        """Book each new piece of every pending visible order of ``order_records``, close each closed one with ``_close_rung``, and raise ``HeldOrderUnread`` for unread orders."""
        from .bot_container import (
            CLOSED_ORDER_STATUSES,
            HeldOrderUnread,
            order_status_text,
        )

        from .stack_math import order_records

        pending_visible = [
            t
            for rung in self._stack_tranches
            for t in order_records(rung)
            if t.get("status") == "pending" and t.get("visible") and t.get("order_id")
        ]
        if not pending_visible or not hasattr(self.exchange, "get_open_orders"):
            return 0

        from ..exchange.api_logger import asked_because

        symbol = self.config.symbol
        feeds = f"the fills of {len(pending_visible)} open Stack Tranche order(s)"
        cause = "an open order of ours stands on the venue at this full check"
        try:
            with asked_because(feeds, cause):
                open_orders = await self.exchange.get_open_orders(symbol=symbol)
        except Exception as exc:
            logger.warning(
                "Bot %s stack visible reconcile: get_open_orders failed: %s",
                self.bot_id,
                exc,
            )
            self._note_unread_listing(symbol, STACK_ORDER_READER, exc)
            raise HeldOrderUnread(
                f"the open {symbol} orders of {len(pending_visible)} Stack rung(s) "
                f"could not be read ({type(exc).__name__}: {exc})"
            ) from exc

        self._note_listing(symbol, open_orders, STACK_ORDER_READER)
        listed = {str(getattr(o, "id", "") or ""): o for o in (open_orders or [])}
        settled = 0
        unread = 0
        for t in pending_visible:
            oid = str(t["order_id"])
            body = listed.get(oid)
            if body is None:
                try:
                    with asked_because(
                        f"the fill of Stack Tranche order {oid}",
                        "the open-order answer no longer lists it",
                    ):
                        body = await self.exchange.get_order(
                            order_id=oid, symbol=symbol
                        )
                except Exception as exc:
                    logger.warning(
                        "Bot %s stack visible reconcile: get_order(%s) failed: %s",
                        self.bot_id,
                        oid,
                        exc,
                    )
                    unread += 1
                    continue
            t["size"] = self._order_asked_units(
                body, as_finite_float(t.get("size")) or 0.0
            )
            booked = self._book_rung_piece(t, body)
            closed = (
                oid not in listed and order_status_text(body) in CLOSED_ORDER_STATUSES
            )
            if closed:
                self._close_rung(t, body)
            settled += int(booked or closed)
        if unread:
            raise HeldOrderUnread(
                f"{unread} Stack rung order(s) on {symbol} could not be read"
            )
        return settled

    def _book_rung_piece(self, rung: dict, body: object) -> bool:
        """Take the units ``body`` filled past ``rung``'s ``STACK_FILLED_KEY`` off the lots and holdings once, answering whether any were."""
        from .bot_container import finite_reading, resting_piece
        from .scrumming.sizing import record_event_ids
        from .stack_math import STACK_FILLED_FEE_KEY, STACK_FILLED_KEY

        booked = as_finite_float(rung.get(STACK_FILLED_KEY)) or 0.0
        held_fee = as_finite_float(rung.get(STACK_FILLED_FEE_KEY)) or 0.0
        filled, units, price, cost = resting_piece(
            {
                "booked": booked,
                "booked_cost": booked
                * (as_finite_float(rung.get("fill_price")) or 0.0),
                "price": as_finite_float(rung.get("price")) or 0.0,
            },
            body,
        )
        if units <= 0.0:
            return False
        fee_total = finite_reading(getattr(body, "fee", 0))
        rung[STACK_FILLED_KEY] = filled
        rung["fill_price"] = cost / filled
        rung[STACK_FILLED_FEE_KEY] = max(fee_total, held_fee)
        self._last_settled_order = body
        self._take_filled_units_off_lots(units)
        self._current_holdings = max(0.0, self._current_holdings - units)
        self._record_venue_units_after_fill(-units)
        self._count_trade_volume(units, price)
        # A resting order filled with nobody watching, so the window
        # that began before it is already wrong.
        self._invalidate_symbol_balances(self.config.symbol)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"STACK TRANCHE {rung['index']} FILLED [VISIBLE] @ ${price:.8f} "
                f"({units:.6f} of {as_finite_float(rung.get('size')) or 0.0:.6f}, "
                f"{filled:.6f} filled)"
            ),
        )
        self._note_resting_fee(
            {"side": "sell"},
            units,
            price,
            max(0.0, fee_total - held_fee),
            str(getattr(body, "fee_currency", "") or ""),
        )
        self._announce_fill(
            kind="STACK_RUNG",
            side=FILL_SELL,
            units=units,
            price=price,
            usd=priced_usd(units, price, float(self._quote_to_usd or 1.0)),
            profit=0.0,
            operator_initiated=False,
            fee=self._fill_fee_fields(price),
            spent_event_ids=record_event_ids([rung]),
            opened_event_ids=(),
        )
        return True

    def _close_rung(self, rung: dict, body: object) -> None:
        """Once the venue closed ``rung``'s order, mark it filled where it filled whole, else leave its unfilled units on its Stack Tranche with no order."""
        from .bot_container import FILL_DUST_UNITS, order_status_text
        from .scrumming.sizing import CANCEL_SENT_KEY
        from .stack_math import STACK_FILLED_KEY, order_records, rung_is_pending

        filled = as_finite_float(rung.get(STACK_FILLED_KEY)) or 0.0
        size = as_finite_float(rung.get("size")) or 0.0
        oid = rung.get("order_id")
        cause = str(rung.pop(CANCEL_SENT_KEY, "") or "")
        self._note_open_order(str(oid or ""), "sell", self.config.symbol, False)
        left = size - filled
        if left <= FILL_DUST_UNITS:
            rung["status"] = "filled"
            return
        tranche = next(
            (
                one
                for one in self._stack_tranches
                if any(record is rung for record in order_records(one))
            ),
            rung,
        )
        if tranche is rung:
            rung["order_id"] = None
            kept = (
                f"the Stack Tranche keeps its {left:.6f} unfilled units with no order"
            )
        else:
            rung["status"] = "filled" if filled > FILL_DUST_UNITS else "cancelled"
            rung["cancel_reason"] = (
                cause or f"exchange status={order_status_text(body)!r}"
            )
            if rung_is_pending(tranche) and not tranche.get("order_id"):
                rung["size"] = filled
                tranche["size"] = (as_finite_float(tranche.get("size")) or 0.0) + left
                kept = f"its {left:.6f} unfilled units join its Stack Tranche, with no order"
            else:
                kept = f"its {left:.6f} unfilled units stay in the position"
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"STACK TRANCHE {rung.get('index')} ORDER CLOSED: the venue ended order "
                f"{oid} with {filled:.6f} of {size:.6f} filled, and {kept}."
                + (f" This bot cancelled it, because {cause}." if cause else "")
            ),
        )

    async def _activate_reached_stack_tranches(self, current_price: float) -> int:
        """Stage one of the two-stage Stack rule, in either visibility: a crossed price
        threshold ACTIVATES a Stack Tranche holding no order without spending it.

        Returns:
            The number of tranches newly activated this tick. Activation is
            sticky and ``status`` stays "pending", so the ledger's three
            states are unchanged; a scrum spends it through ``_spend_rungs_by_sale``.

        """
        if not getattr(self.config, "stack_mode", False):
            return 0
        if not self._stack_tranches:
            return 0
        if not (current_price and current_price > 0):
            return 0

        from src.simulator.clone.bubble import clock_time as _t

        activated = 0
        for t in self._stack_tranches:
            if t.get("status") != "pending" or t.get("order_id"):
                continue
            if t.get("activated"):
                continue
            if current_price < float(t["price"]):
                continue
            t["activated"] = True
            t["activated_ts"] = _t.time()
            t["activated_price"] = float(current_price)
            activated += 1
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"STACK TRANCHE {t['index']} ACTIVATED @ "
                    f"${float(current_price):.8f} (threshold "
                    f"${float(t['price']):.8f}, size "
                    f"{float(t['size']):.6f}). Candidate only -- it is "
                    f"spent when the SCRUM gate chain authorises a "
                    f"sell, and not before."
                ),
            )
        return activated

    async def _book_stack_spend(
        self,
        units: float,
        fill_price: float,
        asked: float,
        first: bool,
        *,
        rung_index: Any,
        rung_opened_ts: Any,
    ) -> None:
        """Take each settled piece's ``units`` off ``_main_lots``, mark the stack rung
        named by ``rung_index`` and ``rung_opened_ts`` filled at its order's first
        settled piece, and announce each piece as a ``STACK_SPEND`` naming that
        rung's event ids.
        """
        from .scrumming.sizing import record_event_ids
        from .stack_math import STACK_FILLED_KEY, STACK_SIZE_KEY

        self._take_filled_units_off_lots(units)
        rung = next(
            (
                t
                for t in self._stack_tranches
                if t.get("index") == rung_index and t.get("opened_ts") == rung_opened_ts
            ),
            None,
        )
        spent_events = record_event_ids([] if rung is None else [rung])
        if rung is not None:
            rung[STACK_FILLED_KEY] = (
                as_finite_float(rung.get(STACK_FILLED_KEY)) or 0.0
            ) + float(units)
        if first and rung is not None:
            rung["status"] = "filled"
            rung["fill_price"] = float(fill_price)
            rung[STACK_SIZE_KEY] = float(asked)
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"STACK TRANCHE {rung['index']} SPENT @ "
                    f"${float(fill_price):.8f} (threshold "
                    f"${float(rung['price']):.8f}, size "
                    f"{float(rung['size']):.6f}) under an authorised "
                    f"SCRUM gate-chain decision."
                ),
            )
        self._announce_fill(
            kind="STACK_SPEND",
            side=FILL_SELL,
            units=units,
            price=fill_price,
            usd=priced_usd(units, fill_price, float(self._quote_to_usd or 1.0)),
            profit=0.0,
            operator_initiated=False,
            fee=self._fill_fee_fields(fill_price),
            spent_event_ids=spent_events,
            opened_event_ids=(),
        )

    def _spend_rungs_by_sale(
        self,
        units: float,
        price: float,
        rungs: Optional[list] = None,
        spender: str = "THE SCRUM",
    ) -> tuple[str, ...]:
        """Book the ``units`` a sale at ``price`` spends of each ``rungs`` Stack Tranche ``sale_rung_spend`` names; answer their event ids."""
        from .scrumming.sizing import record_event_ids
        from .stack_math import STACK_FILLED_KEY, rung_open_units, sale_rung_spend

        spent = []
        pool = self._stack_tranches if rungs is None else rungs
        for rung, take in sale_rung_spend(pool, units, price):
            if take <= 0.0:
                continue
            held = as_finite_float(rung.get(STACK_FILLED_KEY)) or 0.0
            paid = held * (as_finite_float(rung.get("fill_price")) or 0.0)
            rung[STACK_FILLED_KEY] = held + take
            rung["fill_price"] = (paid + take * float(price)) / (held + take)
            if rung_open_units(rung) <= 1e-12:
                rung["status"] = "filled"
            spent.append(rung)
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"STACK TRANCHE {rung.get('index')} SPENT BY {spender} @ "
                    f"${float(price):.8f}: {take:.6f} of its "
                    f"{as_finite_float(rung.get('size')) or 0.0:.6f} units, "
                    f"{rung[STACK_FILLED_KEY]:.6f} spent, {rung.get('status')}."
                ),
            )
        return record_event_ids(spent)

    def _spend_fired_rung(
        self, identity: Any, units: float, price: float
    ) -> tuple[str, ...]:
        """Spend the Stack Tranche ``identity`` names by the ``units`` its Fire sold at ``price``, through ``_spend_rungs_by_sale``."""
        from .stack_math import STACK_FILLED_KEY

        named = list(identity) if isinstance(identity, (list, tuple)) else []
        rung = next(
            (
                one
                for one in self._stack_tranches
                if isinstance(one, dict)
                and [one.get("index"), one.get("opened_ts")] == named
            ),
            None,
        )
        if rung is None:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    "STACK TRANCHE FIRE FOUND NO TRANCHE: the Stack Tranche this "
                    "Fire named is gone, so the sale spends none."
                ),
            )
            return ()
        held = as_finite_float(rung.get(STACK_FILLED_KEY)) or 0.0
        spent = self._spend_rungs_by_sale(units, price, [rung], "ITS FIRE")
        if (as_finite_float(rung.get(STACK_FILLED_KEY)) or 0.0) <= held:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"STACK TRANCHE FIRE NOT REACHED: the fill at ${float(price):.8f} "
                    f"sits under Stack Tranche {rung.get('index')}'s price, so it "
                    f"stays pending and the sale spends none of it."
                ),
            )
        return spent

    def _take_filled_units_off_lots(self, filled_units: float) -> int:
        """Take ``filled_units`` off ``_main_lots``, highest ``initial_buy_price``
        first, and answer how many lots the sale drained.

        A surviving lot keeps the ``initial_buy_price`` it was bought at, which
        is the figure the fold path prices its tranches off. A filled count of
        nought takes nothing, and a lot whose ``units`` is not a finite number
        is left where it is rather than dropped.
        """
        _remaining = 0.0
        if type(filled_units) in (int, float) and math.isfinite(float(filled_units)):
            _remaining = max(0.0, float(filled_units))
        _ordered = sorted(
            (_lot for _lot in self._main_lots if isinstance(_lot, dict)),
            key=lambda _lot: float(_lot.get("initial_buy_price", 0.0) or 0.0),
            reverse=True,
        )
        for _lot in _ordered:
            if _remaining <= 1e-12:
                break
            _held = float(_lot.get("units", 0.0) or 0.0)
            if not math.isfinite(_held) or _held <= 0.0:
                continue
            _take = min(_held, _remaining)
            _lot["units"] = _held - _take
            _remaining -= _take
        _kept = [
            _lot
            for _lot in self._main_lots
            if not isinstance(_lot, dict)
            or not math.isfinite(float(_lot.get("units", 0.0) or 0.0))
            or float(_lot.get("units", 0.0) or 0.0) > 1e-12
        ]
        _drained = len(self._main_lots) - len(_kept)
        self._main_lots = _kept
        return _drained

    def get_multi_tf_summary(self) -> dict:
        """Return multi-timeframe voting summary from all phantoms."""
        return self._coordinator.get_multi_tf_summary(self.bot_id)

    def get_phantom_statuses(self) -> list[dict]:
        """Return status of all phantom bots."""
        return [p.get_status() for p in self._phantom_mgr.get_phantoms(self.bot_id)]

    async def stop(self) -> None:
        """Stop this bot and all its phantom bots."""
        self._release_capital_reservation()
        await self._phantom_mgr.stop_all(self.bot_id)
        self._phantom_mgr.remove_set(self.bot_id)
        self._phantoms_started = False
        await super().stop()

    def _growth_room_units(self, price: float, units: float) -> float:
        """The part of ``units`` a sale at ``price`` adds that ``growth_within_target`` leaves room for beside every resting sale."""
        from .scrumming.sizing import growth_within_target

        room = growth_within_target(
            self._resting_sales(),
            price,
            self._current_holdings,
            self._target_balance,
            float(self._quote_to_usd or 1.0),
        )
        return max(0.0, min(units, room))

    def _stack_growth(self, price: float) -> tuple[int, Optional[dict], float, str]:
        """Close the ``LEFT_BY_KEY`` marks of the Stack Tranches a sale left unfilled, and answer how many, the lowest-priced one, the units of that sale's ``sale_surplus_usd`` at ``price`` it takes within ``_growth_room_units``, and why it takes none."""
        from .scrumming.sizing import (
            open_left_by,
            sale_surplus_usd,
            tranche_unfilled,
            units_bought_after_fee,
        )

        order = self._settled_order_id()
        left = [
            (rung, held)
            for rung in self._stack_tranches
            if tranche_unfilled(rung)
            and (held := open_left_by(rung, order)) is not None
        ]
        if not left:
            return 0, None, 0.0, ""
        first = all(held.get("closed_by") is None for _rung, held in left)
        for _rung, held in left:
            held["closed_by"] = order
        grown = min(
            (rung for rung, _held in left),
            key=lambda rung: as_finite_float(rung.get("price")) or 0.0,
        )
        fee = self._fold_fee_pct(price)
        if not first:
            return len(left), grown, 0.0, "this order already grew one"
        if fee is None:
            return len(left), grown, 0.0, "the buy fee cannot be read"
        mark = left[0][1]
        profit = sale_surplus_usd(mark.get("usd"), mark.get("units"), price, fee)
        units = self._growth_room_units(
            as_finite_float(grown.get("price")) or 0.0,
            units_bought_after_fee(profit, price, fee),
        )
        why = (
            "the profit is zero"
            if profit <= 0.0
            else "its fill would take the held units below the Target"
        )
        return len(left), grown, units, why

    async def _grow_unfilled_stack(self, price: float) -> bool:
        """Grow the Stack Tranche ``_stack_growth`` names, unless it ``holds_live_order`` or ``_trades_whole_units`` reads; True where a sale left one unfilled."""
        from .bot_variants import GROWTH_HOLD
        from .scrumming.sizing import (
            CYCLE_PROFIT_UNITS_KEY,
            SIDE_SELL,
            held_cycle_profit,
        )
        from .stack_math import holds_live_order

        unfilled, grown, units, why = self._stack_growth(price)
        if grown is None:
            return False
        at = as_finite_float(grown.get("price")) or 0.0
        if units > 0.0 and await self._trades_whole_units(SIDE_SELL, GROWTH_HOLD):
            why = (
                f"the one at ${at:.8f} takes no compounding on a market that trades "
                f"only whole units, so that sale's profit stays in the position"
            )
        elif units > 0.0 and holds_live_order(grown):
            why = (
                f"the one at ${at:.8f} still holds an open order this bot cancels at its "
                f"next read, so it does not grow, and that sale's profit stays in the "
                f"position"
            )
        elif units > 0.0:
            grown["size"] = (as_finite_float(grown.get("size")) or 0.0) + units
            grown[CYCLE_PROFIT_UNITS_KEY] = (
                held_cycle_profit(grown, CYCLE_PROFIT_UNITS_KEY) + units
            )
            why = (
                f"the one at ${at:.8f} grows by {units:.8f} units, "
                f"that sale's profit against this buy"
            )
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"CYCLE SPAWNING PROTECTION: this buy at ${float(price):.8f} opens no "
                f"Stack Tranche, because a sale left {unfilled} Stack Tranche(s) "
                f"unfilled or part filled; {why}."
            ),
        )
        return True

    async def _fold_ladder(
        self,
        fold_price: float,
        fold_size: float,
        summary: Optional[VotingSummary],
        path: str,
        shadow_units: float,
    ) -> tuple[int, str]:
        """The Stack Tranches ``_open_fold_stack`` opens above a filled buy, and why none opened, empty where ``_grow_unfilled_stack`` wrote it."""
        refusal = buy_ladder_refusal(
            path,
            bool(getattr(self.config, "stack_mode", False)),
            float(fold_price),
            float(fold_size),
            float(shadow_units),
        )
        if refusal:
            return 0, refusal
        if await self._grow_unfilled_stack(float(fold_price)):
            return 0, ""
        reasons: list[str] = []
        opened = await self._open_fold_stack(
            base_price=float(fold_price),
            units=float(fold_size) - float(shadow_units),
            origin="fold",
            floor_ref_price=float(fold_price),
            summary=summary,
            watch=self.exit_watch(),
            reasons=reasons,
        )
        if opened > 0:
            return opened, ""
        return 0, "; ".join(reasons) or "the Stack ladder opened no Stack Tranche"

    async def _spawn_stack_from_fold(
        self,
        fold_price: float,
        fold_size: float,
        summary: Optional[VotingSummary] = None,
        path: str = "",
        shadow_units: float = 0.0,
    ) -> int:
        """A filled buy spawns the Stack ladder above it from the ``fold_size`` units it
        bought less ``shadow_units``, through ``_fold_ladder``.

        ``path`` is an ``_execute_buy`` path or a ``_book_manual_purchase`` label. Every
        rung keeps ``fold_price`` as its floor reference, and ``_fold_piece_laddered``
        reads True only when this fill opened a ladder. Each fill writes one line:
        ``FOLD SPAWNED STACK``, ``FOLD STACK NOT OPENED`` naming why, the Cycle
        Spawning Protection line of ``_grow_unfilled_stack``, or ``FOLD STACK SPAWN
        FAILED`` for a raise anywhere in ``_fold_ladder``.

        Returns:
            How many Stack tranches were created, 0 when none were.

        """
        self._fold_piece_laddered = False
        try:
            opened, why = await self._fold_ladder(
                fold_price, fold_size, summary, path, shadow_units
            )
        except Exception as _spawn_exc:
            logger.error(
                "Bot %s fold-spawned stack FAILED after a filled buy "
                "(%s: %s); the fill stands, no tranches were opened",
                self.bot_id,
                type(_spawn_exc).__name__,
                _spawn_exc,
            )
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD STACK SPAWN FAILED: "
                    f"{type(_spawn_exc).__name__}: {_spawn_exc}. "
                    f"The fold fill stands; no Stack tranches were "
                    f"opened above it."
                ),
            )
            return 0
        if opened > 0:
            self._fold_piece_laddered = True
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD SPAWNED STACK: {opened} tranche(s) above "
                    f"a fold filled at ${float(fold_price):.8f} "
                    f"(size {float(fold_size) - float(shadow_units):.6f}, "
                    f"path {path})."
                ),
            )
            return opened
        if why:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"FOLD STACK NOT OPENED: {why}. The fill at "
                    f"${float(fold_price):.8f} (size {float(fold_size):.6f}, "
                    f"path {path}) stands; no Stack tranches were opened above it."
                ),
            )
        return 0

    def open_extractor_tranches(self) -> list[dict]:
        """List the Extractor Tranches held against this bot's asset.

        Returns:
            An empty list when no manager is attached or no child matches; a
            child that raises is logged and skipped.

        """
        manager = getattr(self, "_bot_manager", None)
        if manager is None:
            return []
        lister = getattr(manager, "list_extractor_children_for_parent", None)
        if not callable(lister):
            return []
        try:
            children = lister(self)
        except Exception as _list_exc:
            logger.warning(
                "Bot %s could not list Extractor children: %s: %s",
                self.bot_id,
                type(_list_exc).__name__,
                _list_exc,
            )
            return []
        rows: list[dict] = []
        for child_id, child in children or []:
            reader = getattr(child, "extractor_tranche_rows", None)
            if not callable(reader):
                continue
            try:
                child_rows = reader()
            except Exception as _row_exc:
                logger.warning(
                    "Bot %s: Extractor child %s failed to report its "
                    "tranches: %s: %s — skipped, other children still "
                    "listed.",
                    self.bot_id,
                    child_id,
                    type(_row_exc).__name__,
                    _row_exc,
                )
                continue
            for row in child_rows or []:
                if isinstance(row, dict):
                    rows.append(dict(row))
        rows.sort(key=lambda r: str(r.get("tranche_id", "")))
        return rows

    def set_ta_weights(self, weights: Optional[dict[str, float]] = None) -> None:
        """Vote on ``weights`` from the next tick, without a rebuild.

        ``_ta_weights`` also seeds a phantom set, so a set created after this
        call carries the new figures while one already running keeps its own.
        Nothing calls this on its own: the Settings Save button is the route.
        """
        self._ta_weights = dict(weights) if weights else None
        self._voting_engine.set_weights(self._ta_weights)
        self.config.own_ta_weights = {}
        logger.info(
            "Bot %s: TA weights taken (%d names) — from the next tick",
            self.bot_id,
            0 if not self._ta_weights else len(self._ta_weights),
        )
