"""The run modes' walk: the shipped gate chains over Stone Tablet candles, each
trade sized by ``src.trading.scrumming.sizing``.

``new_bot`` makes one operator-defined ``SimBot`` and ``fleet_source.live_fleet``
supplies the imported clone. ``tape_context`` builds a ``GateContext`` from a
tablet window, the simulated position's grown target and the higher-timeframe
bias ``weigh_higher_tf_bias`` reads over ``phantom_tapes`` (the walk's own
candles rolled up to each phantom timeframe through the registry's
``_rollup``), ``latch`` evaluates the same scrum and fold chains
live runs, ``apply_scrum`` forms one fold tranche per lot it sells from and
``apply_fold`` rebuys the eligible tranches, books the bought lots and grows
the target by the surplus under ``cycle_growth_cap_usd`` with
``growth_cycle_side`` resetting the cycle, each sized with the Live bot's own
functions, and ``run`` walks each bot's tablet keeping units, lots, cash and
fold tranches under one ``funding`` (Back Test from each bot's own scrum
proceeds, Validation and Portfolio Battery from ``run_budget_usd``, the sum of
the held Target Balances), emitting a ``BotStatsSnapshot`` on the run's bus
under ``STATS_TOPIC`` every tick and every fill. Each bot walks every bar of
every year file the store holds for its asset on its venue, joined in time
order and rolled up to its ``ta_timeframe`` through ``bot_tape``, with no
stepping; ``fleet_cost`` states the candles and the minutes before the walk,
``progress`` carries one line at each walk's start, every
``PROGRESS_EVERY_BARS`` bars and at its end, and ``BOT_WALKED_SIGNAL`` is
emitted once per bot. ``cited_rule_for`` names the unit rule a bot's class
trades under on its venue, every fill is sized under it, and a bot with no
cited rule is ``UNCITED_RULE`` and walks nothing. ``missing_pairs`` names the
tablets a run needs and ``download_missing`` fills them through the shipped
``GapFiller``.

OVERTAKEN: "``cited_rule_for`` names the unit rule a bot's class trades under on
its venue, every fill is sized under it".
``venue_rules_for`` reads the ``MarketRules`` recorded for the bot's market on
the venue that would execute the order, and ``sized_order`` sizes every fill on
those rules where they were recorded and on the cited rule where they were not.
``rule_source_line`` names which of the two sized the bot's orders, and every
``SimTrade`` carries that source.
"""

from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Optional, Sequence

from ..core.signal_contract import emit as pin_emit
from ..exchange.base import MarketRules
from ..exchange.market_rules_store import recorded_rules
from ..trading.container.config import BotState
from ..trading.candle_feed import VOTE_CANDLES
from ..trading.gate_chain import (
    GateContext,
    build_scrumming_fold_chain,
    build_scrumming_scrum_chain,
    effective_gate_flags,
)
from ..trading.otd_math import (
    BAND_TRAVEL_OFF_PCT,
    DEFAULT_TRADING_FEE_PCT,
    DistanceSettings,
)
from ..trading.scrumming.sizing import (
    BELOW_ONE_UNIT,
    BELOW_POSITION_MINIMUM,
    GROWTH_SIDE_LOWER,
    HELD_OUTSIDE_SESSION,
    HELD_UNSETTLED_CASH,
    booked_price,
    cycle_growth_cap_usd,
    delta_below_interval,
    eligible_fold_tranches,
    estimated_fee_usd,
    fold_cap_remaining_usd,
    fold_size_taper,
    growth_cycle_side,
    market_unit_rule,
    REFERENCE_SCRUM_EXCESS_USD,
    QuoteRate,
    bot_scrum_excess_usd,
    plan_source_price,
    position_ceiling,
    position_minimum_refusal,
    priced_usd,
    quote_rate,
    ratio_to_ceiling,
    recorded_size_rules,
    sale_profit_usd,
    sale_proceeds_usd,
    sale_settlement,
    scrumming_interval_usd,
    order_types_for,
    outside_session,
    settle_fold_plan,
    sized_order,
    spend_less_unsettled_usd,
    target_delta_pct,
    target_delta_usd,
    target_growth_applied,
    tranche_short_at_fill,
    tranche_surplus_usd,
    unit_rule,
    units_at_scrum,
    unsettled_usd,
    untradeable_reason,
    variant_holds_market,
    variant_refuses_sale,
    venue_session,
    venue_settlement_days,
    venue_variant,
    wallet_capped_spend_usd,
)
from ..trading.scrumming.sizing import estimated_fee_usd as fee_usd
from ..trading.stone_tablets.registry import (
    _TF_SECONDS,
    NATIVE_TIMEFRAME,
    READ_TIMEFRAMES,
    StoneTabletsRegistry,
    _rollup,
)
from ..trading.ta_engine import (
    MIN_CANDLES_FOR_TA,
    vote_sides,
)
from ..trading.vote_floor import (
    HungerCount,
    SidePair,
    hunger_skew,
    next_hunger,
    side_boosts,
    side_floors,
)
from .fleet_source import NEW_ORIGIN, SimBot
from .portfolios import asset_class, trading_venue
from .sim_bus import (
    FOLD_ACTION,
    FOLD_SIDE,
    SCRUM_ACTION,
    SCRUM_SIDE,
    RunEmitter,
    fill_line,
)
from .validation import candle_interval_ms, iso_stamp

logger = logging.getLogger("acervator.simulator.back_test")

SCRUM = "scrum"
FOLD = "fold"

TABLET_SUFFIX = ".json"

#: The candle window every tick reads, ``VOTE_CANDLES``, and the least a window may hold.
WINDOW_CANDLES = VOTE_CANDLES
MIN_CANDLES = MIN_CANDLES_FOR_TA


def bb_reading(candles: Sequence[Any], bot: SimBot):
    """``bb_tolerance_reading`` over ``candles``, called as ``ScrummingBot.tick`` calls it."""
    from ..trading.indicators.bb_proximity import bb_tolerance_reading

    return bb_tolerance_reading(
        list(candles), bot.bb_tolerance_pct, bot.bb_landing_strip_candles
    )


def latch(context: GateContext) -> dict:
    """The shipped scrum and fold chains evaluated on ``context``, with each
    refusal an override replaced named per side, and each blocked gate's name."""
    scrum = build_scrumming_scrum_chain().evaluate(context)
    fold = build_scrumming_fold_chain().evaluate(context)
    return {
        "scrum_armed": bool(scrum.should_fire),
        "fold_armed": bool(fold.should_fire),
        "scrum_blockers": [message for _name, message in scrum.blocked],
        "fold_blockers": [message for _name, message in fold.blocked],
        "scrum_held_by": [name for name, _message in scrum.blocked],
        "fold_held_by": [name for name, _message in fold.blocked],
        "scrum_overrides_applied": [str(one) for one in scrum.overrides_applied],
        "fold_overrides_applied": [str(one) for one in fold.overrides_applied],
    }


#: ``ta_timeframe`` when a stored config names none. Every live tablet is 5m.
DEFAULT_TIMEFRAME = "5m"

#: How many candles the trend reading covers, and how many of them must close
#: up to call it a trend.
TREND_CANDLES = 20
TREND_MIN_BULL_CANDLES = 13

#: ``_STRONG_TREND_MIN_BULL_SHARE`` in ``scrumming_bot``, a share compared
#: against the up-close share of ``TREND_CANDLES``.
TREND_MIN_BULL_SHARE = TREND_MIN_BULL_CANDLES / TREND_CANDLES

BULLISH = "BULLISH"
BEARISH = "BEARISH"
NEUTRAL = "NEUTRAL"

NO_TABLET = "no_tablet"
SHORT_TABLET = "short_tablet"
BACK_TESTED = "back_tested"

#: The bot's class on its venue has no row in ``sizing.CITED_UNIT_RULES``, so
#: ``run`` walks nothing for it.
UNCITED_RULE = "uncited_rule"

BOT_OUTCOMES = (NO_TABLET, SHORT_TABLET, BACK_TESTED, UNCITED_RULE)

#: Why a whole-unit scrum or fold fills nothing: its dollars buy under one unit.
#: OVERTAKEN: the reason now comes from ``sizing.BELOW_ONE_UNIT`` and covers a
#: recorded size step as well as a whole-unit rule.

#: Back Test: each bot's fold spends its own scrum proceeds and no more.
FUNDED_BY_PROCEEDS = "proceeds"

#: Validation and Portfolio Battery: the run's budget is ``run_budget_usd`` and
#: no fold is capped for cash.
FUNDED_BY_TARGETS = "targets"

FUNDINGS = (FUNDED_BY_PROCEEDS, FUNDED_BY_TARGETS)

#: How many bars a walk covers between two progress lines. At the measured
#: rate a line lands about every 27 seconds on a 5m walk, and a daily walk
#: ends before its first one.
PROGRESS_EVERY_BARS = 5_000

#: The seconds one thousand gate-chain evaluations take on the Qt build with
#: the sim bus live and phantoms on, read off the walked lines (5.49 and 5.27
#: over two 6,000-bar walks); ``fleet_cost`` states the expected minutes at
#: this rate before a walk.
WALK_SECONDS_PER_THOUSAND = 5.4

#: The signal one bot's whole walk emits through ``signal_contract``.
BOT_WALKED_SIGNAL = "sim.backtest.bot_walked"

#: The Trading Gate Activity line ``run`` writes once, naming the weighting the Back
#: Test votes at. No gate record carries the weighting its decision was made under,
#: so this reading is today's figures over past candles.
WEIGHTING_LINE_FORMAT = (
    "Indicator weighting: this Back Test votes at the {names} weights its TA "
    "Weights hold now, {changed} of them away from the built-in figures. No "
    "recorded gate decision carries the weighting it was made under, so a "
    "weight you have changed since then moves this reading."
)

#: The Trading Gate Activity lines one bot's Back Test walk writes through ``progress``.
WALK_STARTED_LINE_FORMAT = (
    "Walking {bot_id} ({symbol}) at {timeframe} on {exchange_id}: {files} "
    "file(s), {bars:,} bar(s), {evaluations:,} evaluation(s) to make."
)
WALK_PROGRESS_LINE_FORMAT = (
    "{bot_id}: bar {bar:,} of {bars:,}, {evaluations:,} evaluation(s), "
    "{scrums} scrum sell(s), {folds} fold buy(s), {seconds:.1f} s."
)
WALK_ENDED_LINE_FORMAT = (
    "{bot_id} walked: {evaluations:,} evaluation(s) over {bars:,} bar(s) in "
    "{files} file(s), {seconds:.1f} s ({per_thousand:.2f} s per 1,000); "
    "{scrums} scrum sell(s), {folds} fold buy(s)."
)
WALK_STOPPED_LINE_FORMAT = (
    "{bot_id} stopped at bar {bar:,} of {bars:,} ({candle_at}): "
    "{evaluations:,} evaluation(s) made."
)
RATE_LINE_FORMAT = (
    "{evaluations:,} evaluation(s) of {expected:,} expected in {seconds:.1f} s, "
    "{per_thousand:.2f} s per 1,000."
)


def evaluations_expected(bars: int) -> int:
    """How many gate-chain evaluations a walk over ``bars`` makes: one per bar
    from the ``MIN_CANDLES``th on, none under ``MIN_CANDLES``."""
    return max(0, int(bars) - (MIN_CANDLES - 1))


def seconds_per_thousand(seconds: float, evaluations: int) -> float:
    """``seconds`` scaled to 1,000 evaluations; zero when none were made."""
    if int(evaluations) <= 0:
        return 0.0
    return float(seconds) * 1000.0 / float(evaluations)


#: The bus topic every walk emits its ``BotStatsSnapshot`` on through the run
#: emitter's bus; each host subscribes to it and writes the held record.
STATS_TOPIC = "bot.stats"

#: The ``scrumming_state`` key ``stats_snapshot`` writes a run's ``vwap`` under.
RUN_VWAP_KEY = "vwap"

#: The signals the walk emits through ``signal_contract``: the record's stats
#: written on a fill and at the walk's end, and the higher-timeframe bias per
#: candle, the latter admitted once per ``HTF_BIAS_PIN_EVERY_S`` per bot and on
#: every fill.
STATS_WRITTEN_SIGNAL = "sim.bot.stats_written"
HTF_BIAS_SIGNAL = "sim.bot.htf_bias"
HTF_BIAS_PIN_EVERY_S = 5.0

#: The candles every phantom voter but the Z-Score reads, ``PhantomBot._tick``'s
#: ``VOTE_CANDLES``, and the fewest it sets a summary from,
#: ``phantom_balance.MIN_TICK_CANDLES``.
PHANTOM_WINDOW_CANDLES = WINDOW_CANDLES
PHANTOM_MIN_CANDLES = MIN_CANDLES_FOR_TA

#: The four snapshot events: the walk's opening, a tick, a fill, the walk's end.
SNAPSHOT_START = "start"
SNAPSHOT_TICK = "tick"
SNAPSHOT_FILL = "fill"
SNAPSHOT_END = "end"

#: Why a phantom timeframe the bot names reads no summary on a walk.
PHANTOMS_OFF = "phantoms off"
BELOW_PARENT = "at or below the walk's timeframe"
UNROLLED = "cannot roll up from the walk's timeframe"

SCRUM_SIDE_WORD = "SCRUM"
FOLD_SIDE_WORD = "FOLD"

#: The marks a walk's opening and closing snapshots carry, ``BotState``'s
#: ``running`` and ``stopped`` values, unit 31's end state.
RUNNING_STATE = BotState.RUNNING.value
STOPPED_STATE = BotState.STOPPED.value


@dataclass(frozen=True)
class SimTrade:
    """One scrum sell or fold buy the tape produced, with ``scrum_price`` the
    scrum's own ``price`` on a scrum and ``plan_source_price`` over the
    tranches consumed on a fold, zero naming no scrum. ``timeframe`` is the
    ``ta_timeframe`` the walk ran at, empty when unknown; ``htf_bias`` is the
    higher-timeframe bias name the fill's gates read, empty for none;
    ``target_usd_after`` the position's target after the fill and
    ``growth_applied_usd`` what the fill added to it.

    ``rule_source`` is the ``sizing.RULE_SOURCE`` that sized ``units``: the
    market's own recorded rules, or the cited unit rule for its class and venue.
    """

    bot_id: str
    symbol: str
    side: str
    ts_ms: int
    price: float
    units: float
    usd: float
    fee_usd: float
    scrum_price: float = 0.0
    timeframe: str = ""
    htf_bias: str = ""
    target_usd_after: float = 0.0
    growth_applied_usd: float = 0.0
    rule_source: str = ""


#: The seam ``walk`` hands each ``SimTrade`` to as it fills, as ``run_battery``
#: hands ``progress`` each portfolio's line.
TradeSink = Callable[[SimTrade], None]


@dataclass
class SimPosition:
    """What a simulated bot holds as the tape advances: its units and the
    ``main_lots`` they sit in, the cash its scrums left, the fold tranches
    those scrums queued in the shape ``_tick_execute_scrum`` builds them, the
    target its folds grew from ``anchor_target_usd``, the growth cycle's
    consumed cap, Surplus past the Cap Room and side, ``standing_profits_usd``, and the
    counters ``BotStats`` carries on a live bot."""

    units: float = 0.0
    cash_usd: float = 0.0
    fold_tranches: list = field(default_factory=list)
    sale_settlements: list = field(default_factory=list)
    opening_price: float = 0.0
    last_trade_price: float = 0.0
    cycle_cap_consumed_usd: float = 0.0
    main_lots: list = field(default_factory=list)
    target_usd: float = 0.0
    anchor_target_usd: float = 0.0
    surplus_past_cap_usd: float = 0.0
    standing_profits_usd: float = 0.0
    growth_side: Optional[str] = None
    last_trade_side: str = ""
    total_trades: int = 0
    total_buys: int = 0
    total_sells: int = 0
    total_scrummed_usd: float = 0.0
    total_folded_usd: float = 0.0
    trade_volume: float = 0.0
    tranches_created: int = 0
    tranches_closed: int = 0
    scrum_sells: int = 0
    growth_applied_usd: float = 0.0
    target_path: list = field(default_factory=list)
    vwap_units: float = 0.0
    vwap: float = 0.0
    fold_distance: Optional[DistanceSettings] = None

    @property
    def tranches(self) -> int:
        """How many fold tranches are queued."""
        return len(self.fold_tranches)

    def value_usd(self, price: float) -> float:
        """``units`` at ``price``, ignoring cash held from an earlier scrum."""
        return priced_usd(self.units, float(price))

    def cost_basis_usd(self) -> float:
        """Each lot's units at its ``initial_buy_price``, summed: the cost basis
        ``ScrummingBot.tick`` reads ``unrealised_pnl`` against."""
        return sum(
            float(lot.get("units", 0) or 0)
            * float(lot.get("initial_buy_price", 0) or 0)
            for lot in self.main_lots
        )

    def unrealised_pnl_usd(self, price: float) -> float:
        """``value_usd`` at ``price`` less ``cost_basis_usd``."""
        return self.value_usd(price) - self.cost_basis_usd()


@dataclass(frozen=True)
class BotStatsSnapshot:
    """What one walk wrote at one moment, in the two shapes the held record
    holds: ``stats`` in ``BotStats``'s keys and ``scrumming_state`` in the
    keys ``SimBotView`` reads; ``state`` is the mark the walk's start and end
    carry, empty on a tick or a fill, ``zone_count`` the step's
    ``zone_phase.ZoneCount`` and ``zone_state`` its ``vote_boost.ZoneState``."""

    bot_id: str
    symbol: str
    timeframe: str
    ts_ms: int
    tick: int
    event: str
    state: str
    stats: dict
    scrumming_state: dict
    zone_count: Any = None
    zone_state: Any = None


#: The seam a walk's ``BotStatsSnapshot`` reaches a host through.
StatsSink = Callable[[BotStatsSnapshot], None]


def stats_snapshot(
    bot: SimBot,
    position: SimPosition,
    price: float,
    ts_ms: int,
    tick: int,
    event: str,
    state: str = "",
    zone_count: Any = None,
    zone_state: Any = None,
) -> BotStatsSnapshot:
    """The ``BotStatsSnapshot`` of ``position`` at ``price``: the tick figures
    Live's tick writes (``current_price``, ``position_value``,
    ``unrealised_pnl``), the fill figures Live's fills write (the trade
    counts, the scrummed and folded sums, ``trade_volume``), the
    ``scrumming_state`` keys the record holds, the lists copied,
    ``zone_count`` and ``zone_state``."""
    stats = {
        "current_price": float(price),
        "position_value": position.value_usd(price),
        "unrealised_pnl": position.unrealised_pnl_usd(price),
        "total_trades": int(position.total_trades),
        "total_buys": int(position.total_buys),
        "total_sells": int(position.total_sells),
        "total_scrummed_usd": float(position.total_scrummed_usd),
        "total_folded_usd": float(position.total_folded_usd),
        "trade_volume": float(position.trade_volume),
        "surplus_past_cap_usd": float(position.surplus_past_cap_usd),
    }
    from ..trading.stack_math import saved_standing_profits
    from ..trading.tranche_budget import fold_tranche_dollars

    scrumming_state = {
        "target_balance": float(position.target_usd),
        "anchor_target_balance": float(position.anchor_target_usd),
        "quote_to_usd": 1.0,
        "main_lots": [dict(lot) for lot in position.main_lots],
        "fold_tranches": [dict(one) for one in position.fold_tranches],
        "stack_tranches": [],
        "fold_queue_usd": fold_tranche_dollars(position.fold_tranches),
        "fold_cycle_cap_consumed": float(position.cycle_cap_consumed_usd),
        "surplus_past_cap_usd": float(position.surplus_past_cap_usd),
        **saved_standing_profits(position.standing_profits_usd),
        RUN_VWAP_KEY: float(position.vwap),
        "target_grow_last_side": position.growth_side,
        "last_trade_price": float(position.last_trade_price),
        "last_trade_side": position.last_trade_side,
        "fold_accumulator": float(position.growth_applied_usd),
        "tranches_created_lifetime": int(position.tranches_created),
        "tranches_closed_lifetime": int(position.tranches_closed),
        "scrum_sells_lifetime": int(position.scrum_sells),
    }
    return BotStatsSnapshot(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        timeframe=str(bot.ta_timeframe or ""),
        ts_ms=int(ts_ms),
        tick=int(tick),
        event=str(event),
        state=str(state),
        stats=stats,
        scrumming_state=scrumming_state,
        zone_count=zone_count,
        zone_state=zone_state,
    )


def emit_stats(emitter: Optional[RunEmitter], snapshot: BotStatsSnapshot) -> bool:
    """Emit ``snapshot`` on ``emitter``'s bus under ``STATS_TOPIC`` with the
    run's stamp; answers whether it was emitted."""
    if emitter is None or not emitter.live:
        return False
    emitter.bus.emit(STATS_TOPIC, snapshot=snapshot, **emitter.stamp(snapshot.ts_ms))
    return True


class PhantomTape:
    """One phantom timeframe's candles, rolled from the walk's own rows
    through the registry's ``_rollup``: the completed buckets rolled once, the
    bucket holding the walk's candle rolled from its rows up to that candle on
    each read, so no later row reaches a window; ``turns`` holds the Z-Score
    turns its reads remember."""

    def __init__(self, rows: Sequence[Sequence[float]], timeframe: str, factor: int):
        from ..trading.indicators.zscore import ChartTurns

        self.turns = ChartTurns()
        self.timeframe = str(timeframe)
        self.factor = int(factor)
        self.bucket_ms = _TF_SECONDS[self.timeframe] * 1000
        self.rows = [list(row) for row in rows]
        self.keys = [
            (int(row[0]) // self.bucket_ms) * self.bucket_ms for row in self.rows
        ]
        self.complete = _rollup(self.rows, self.factor, self.bucket_ms)
        self.complete_index = {int(row[0]): n for n, row in enumerate(self.complete)}
        self.starts: dict[int, int] = {}
        for n, key in enumerate(self.keys):
            self.starts.setdefault(key, n)

    @property
    def rank(self) -> int:
        """``tf_rank`` of ``timeframe``."""
        from ..trading.phantom_balance import tf_rank

        return tf_rank(self.timeframe)

    def window(
        self, index: int, count: int = PHANTOM_WINDOW_CANDLES
    ) -> list[list[float]]:
        """The last ``count`` rolled candles up to and including the walk's
        candle at ``index``."""
        key = self.keys[index]
        partial = _rollup(
            self.rows[self.starts[key] : index + 1], self.factor, self.bucket_ms
        )
        earlier_count = self.complete_index[key]
        earlier = self.complete[
            max(0, earlier_count - (count - len(partial))) : earlier_count
        ]
        return (earlier + partial)[-count:]

    def summary(self, index: int, engine: Any) -> Any:
        """``engine.compute_all`` over ``window`` at ``index`` on
        ``timeframe``, as ``PhantomBot._tick`` computes it; None under
        ``PHANTOM_MIN_CANDLES`` rolled candles."""
        from ..trading.candle_feed import READ_CANDLES, history_candles
        from ..trading.indicators.types import candles_from_raw

        window = self.window(index)
        if len(window) < PHANTOM_MIN_CANDLES:
            return None
        return engine.compute_all(
            candles_from_raw(window),
            self.timeframe,
            history=history_candles(self.window(index, READ_CANDLES)),
            turns=self.turns,
        )


def phantom_timeframes_for(bot: SimBot, walk_timeframe: str) -> list[str]:
    """The one phantom timeframe Live's bot would run for ``bot`` at
    ``walk_timeframe``: the record's own through
    ``one_active_phantom_timeframe``, or ``default_phantom_timeframes``
    above the walk's timeframe when it names none."""
    from ..trading.phantom_balance import (
        default_phantom_timeframes,
        one_active_phantom_timeframe,
    )

    named = [str(one) for one in (bot.phantom_timeframes or ()) if str(one)]
    if named:
        active, _set_aside = one_active_phantom_timeframe(named)
        return active
    return list(default_phantom_timeframes(str(walk_timeframe)))


def phantom_tapes(
    bot: SimBot, rows: Sequence[Sequence[float]], walk_timeframe: str
) -> tuple[list[PhantomTape], dict[str, str]]:
    """One ``PhantomTape`` per phantom timeframe of ``bot`` the walk's ``rows``
    at ``walk_timeframe`` can roll up to, and the timeframes refused by name:
    every one under ``PHANTOMS_OFF`` when the record's phantoms are off,
    ``BELOW_PARENT`` for one ranked at or under the walk's own, ``UNROLLED``
    for one outside the registry's table or not a whole multiple of it."""
    from ..trading.phantom_balance import tf_rank

    refused: dict[str, str] = {}
    tapes: list[PhantomTape] = []
    wanted = phantom_timeframes_for(bot, walk_timeframe)
    if not bot.phantoms_enabled:
        return [], {one: PHANTOMS_OFF for one in wanted}
    walk_rank = tf_rank(str(walk_timeframe))
    walk_seconds = _TF_SECONDS.get(str(walk_timeframe))
    for timeframe in wanted:
        if tf_rank(timeframe) <= walk_rank:
            refused[timeframe] = BELOW_PARENT
            continue
        seconds = _TF_SECONDS.get(timeframe)
        if (
            walk_seconds is None
            or seconds is None
            or seconds % walk_seconds
            or seconds // walk_seconds <= 1
        ):
            refused[timeframe] = UNROLLED
            continue
        tapes.append(PhantomTape(rows, timeframe, seconds // walk_seconds))
    return tapes, refused


def higher_tf_bias(
    tapes: Sequence[PhantomTape], index: int, engine: Any
) -> tuple[Optional[str], dict]:
    """The bias name the tick's gates read at ``index`` and the per-timeframe
    detail: each tape's ``summary``, weighed through
    ``weigh_higher_tf_bias`` as ``get_higher_tf_bias`` weighs the registered
    phantoms; None with no summary, as Live reads with no phantom."""
    from ..trading.phantom_balance import weigh_higher_tf_bias

    phantoms: dict[str, Any] = {}
    higher = []
    for tape in tapes:
        summary = tape.summary(index, engine)
        if summary is None:
            phantoms[tape.timeframe] = "no summary"
            continue
        phantoms[tape.timeframe] = {
            "direction": summary.consensus_direction.name,
            "conf": round(float(summary.consensus_confidence), 4),
        }
        higher.append((tape.timeframe, tape.rank, summary))
    direction, detail = weigh_higher_tf_bias(higher, [])
    return (None if direction is None else str(direction.name)), {
        "phantoms": phantoms,
        "weighing": detail,
    }


@dataclass(frozen=True)
class BotResult:
    """One bot's whole pass over its tablet."""

    bot_id: str
    symbol: str
    tablet_key: str
    outcome: str
    candles_read: int = 0
    ticks: int = 0
    scrum_latched: int = 0
    fold_latched: int = 0
    trades: tuple[SimTrade, ...] = ()
    start_units: float = 0.0
    end_units: float = 0.0
    start_price: float = 0.0
    end_price: float = 0.0
    cash_usd: float = 0.0
    fees_usd: float = 0.0
    first_ts_ms: int = 0
    last_ts_ms: int = 0
    asset_class: str = ""
    venue: str = ""
    unit_rule: str = ""
    #: True when ``stop`` ended the walk before the tape's last bar.
    stopped: bool = False
    #: The position's target at the walk's end, grown from the bot's own.
    end_target_usd: float = 0.0
    #: The ``stats`` of the walk's last ``BotStatsSnapshot``.
    stats: dict = field(default_factory=dict)
    #: One entry per fold that grew the target: the step's figures.
    target_path: tuple = ()
    #: The phantom timeframes evaluated, those refused by name, and the bias
    #: counts over the ticks.
    htf: dict = field(default_factory=dict)
    #: The tablet files the walk read, by year, without their suffix.
    tablet_files: tuple[str, ...] = ()
    #: How many latched orders ``sized_order`` refused, by its refusal reason.
    order_refusals: dict = field(default_factory=dict)
    #: The timeframe the bars were read at, the bot's own.
    timeframe: str = ""
    #: The bars in the tape at ``timeframe``; ``candles_read`` is how many the
    #: walk reached.
    bars: int = 0
    #: ``evaluations_expected`` over ``bars``.
    evaluations_expected: int = 0
    #: The seconds ``walk`` alone took.
    walk_seconds: float = 0.0

    @property
    def seconds_per_thousand(self) -> float:
        """``seconds_per_thousand`` over ``walk_seconds`` and ``ticks``."""
        return seconds_per_thousand(self.walk_seconds, self.ticks)

    @property
    def stopped_at(self) -> str:
        """``WALK_STOPPED_LINE_FORMAT`` when ``stopped``, else empty."""
        if not self.stopped:
            return ""
        return WALK_STOPPED_LINE_FORMAT.format(
            bot_id=self.bot_id,
            bar=self.candles_read,
            bars=self.bars,
            candle_at=iso_stamp(self.last_ts_ms) or "none",
            evaluations=self.ticks,
        )

    @property
    def units_gained(self) -> float:
        """``end_units`` less ``start_units``."""
        return self.end_units - self.start_units

    @property
    def scrum_trades(self) -> int:
        """How many trades in ``trades`` are a scrum sell."""
        return sum(1 for one in self.trades if one.side == SCRUM)

    @property
    def fold_trades(self) -> int:
        """How many trades in ``trades`` are a fold buy."""
        return sum(1 for one in self.trades if one.side == FOLD)


def cited_rule_for(asset: str, exchange_id: str) -> tuple[str, str, Optional[str]]:
    """``asset``'s class, the venue it trades that class on, and the rule
    ``unit_rule`` cites for the pair, None when the pair has no row."""
    class_name = asset_class(asset, exchange_id) or ""
    venue = trading_venue(class_name, exchange_id)
    return class_name, venue, unit_rule(class_name, venue)


def venue_rules_for(asset: str, exchange_id: str, symbol: str) -> MarketRules:
    """The ``MarketRules`` recorded for ``symbol`` on the venue
    ``trading_venue`` names for ``asset``'s class, which is the venue that would
    execute the order and never the tablet's bar source.

    ``read`` is False when nothing was recorded for the pair.
    """
    class_name = asset_class(asset, exchange_id) or ""
    venue = trading_venue(class_name, exchange_id)
    recorded = recorded_rules(venue, symbol, class_name)
    return replace(
        recorded,
        session=venue_session(class_name, venue),
        order_types=order_types_for(recorded, class_name, venue),
        settlement_days=venue_settlement_days(class_name, venue),
    )


def rule_source_line(
    bot_id: str, symbol: str, venue: str, rules: Any, rule: str
) -> str:
    """The Trading Gate Activity line naming which rule will size ``bot_id``'s orders.

    A ``rules`` carrying a recorded size step or minimum names both figures and
    the ``venue`` they came from; anything else names ``rule`` from the cited
    table.
    """
    if recorded_size_rules(rules):
        return (
            f"{bot_id}: {symbol} sizes on {venue}'s recorded rules, "
            f"minimum {rules.min_amount} on a size step of "
            f"{rules.amount_increment}."
        )
    return (
        f"{bot_id}: {symbol} has no recorded rules on venue "
        f"{venue or 'none'}; sizing on the cited {rule} unit rule."
    )


def sim_scrum_excess_usd(bot: Any, position: Any = None) -> float:
    """``bot_scrum_excess_usd`` over the bot's own target and
    ``scrumming_interval_pct``, the excess ``variant_refuses_sale`` and
    ``variant_holds_market`` measure this bot's market against.

    ``position.target_usd`` is the grown target ``tape_context`` reads, with
    ``bot.target_usd`` answering where the position carries none.
    """
    grown = getattr(position, "target_usd", 0.0) or getattr(bot, "target_usd", 0.0)
    return bot_scrum_excess_usd(
        float(grown or 0.0), getattr(bot, "scrumming_interval_pct", None)
    )


def variant_owns(
    item: str,
    rules: Optional[MarketRules],
    class_name: str,
    price: float,
    excess_usd: float,
    rate: QuoteRate,
) -> bool:
    """``bot_variants.owns`` of ``item`` for the ``sector_variant`` that ``class_name``, ``rules``, ``price``, ``excess_usd`` and ``rate`` name."""
    from ..trading.bot_variants import owns
    from ..trading.scrumming.sizing import sector_variant

    return owns(sector_variant(class_name, rules, price, excess_usd, rate=rate), item)


def variant_line(
    bot_id: str,
    symbol: str,
    rules: Any,
    price: Any,
    asset_class: str = "",
    venue: str = "",
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> str:
    """The Trading Gate Activity line naming the variant ``symbol``'s own rules select
    at ``price``, and naming ``untradeable_reason`` for a variant the program does
    not hold for ``asset_class`` on ``venue``.

    ``excess_usd`` is the asking bot's own scrum excess, which
    ``sim_scrum_excess_usd`` answers.
    """
    reference: Optional[float] = float(price) if type(price) in (int, float) else None
    if reference is not None and not math.isfinite(reference):
        reference = None
    variant = venue_variant(rules, reference, excess_usd, rate=rate)
    if variant_holds_market(
        rules, asset_class, venue, reference, excess_usd, rate=rate
    ):
        return f"{bot_id}: {symbol} trades under bot variant {variant}."
    return (
        f"{bot_id}: {symbol} is read and not traded: "
        f"{untradeable_reason(rules, reference, excess_usd, rate=rate)}."
    )


def order_refusal_line(bot_id: str, symbol: str, refusals: dict) -> str:
    """The Trading Gate Activity line naming how many of ``bot_id``'s latched orders
    were refused on ``symbol``, and the count behind each reason."""
    named = ", ".join(f"{count} {reason}" for reason, count in sorted(refusals.items()))
    return f"{bot_id}: {symbol} refused {sum(refusals.values())} order(s): {named}."


def uncited_rule_line(result: Any) -> str:
    """The Trading Gate Activity line for one ``UNCITED_RULE`` result, named by its
    ``bot_id`` for a ``BotResult`` and by its ``asset`` for a ``SymbolRun``."""
    name = getattr(result, "bot_id", "") or getattr(result, "asset", "")
    return (
        f"{name}: {result.symbol} is class {result.asset_class or 'none'} "
        f"on venue {result.venue or 'none'}, which has no cited unit rule; "
        "not simulated."
    )


def unserved_text(bot: SimBot) -> str:
    """The ``refuse_unserved`` text where ``bot``'s venue documents no candle at
    ``bot_timeframe``, empty where it does."""
    from ..exchange.timeframes import (
        UnservedCandle,
        available_timeframes,
        refuse_unserved,
    )

    try:
        refuse_unserved(
            bot.exchange_id, bot_timeframe(bot), available_timeframes(bot.exchange_id)
        )
    except UnservedCandle as exc:
        return str(exc)
    return ""


def no_tablet_line(bot: SimBot, timeframe: str = "") -> str:
    """One ``NO_TABLET`` bot's line: ``unserved_text``, no venue, or no
    ``timeframe`` tablet."""
    unserved = unserved_text(bot)
    if unserved:
        return f"{bot.bot_id}: {unserved}; nothing walked."
    if not bot.exchange_id:
        return (
            f"{bot.bot_id}: names no venue, so no Stone Tablet is read; nothing walked."
        )
    at = f" at {timeframe}" if timeframe else ""
    return (
        f"{bot.bot_id}: no Stone Tablet for {bot.asset} on {bot.exchange_id}{at}; "
        "nothing walked."
    )


def short_tablet_line(bot: SimBot, candles: int) -> str:
    """The diagnostics line for one ``SHORT_TABLET`` bot over ``candles``
    bars, under ``MIN_CANDLES``."""
    return (
        f"{bot.bot_id}: the Stone Tablet holds {candles} candles, under "
        f"{MIN_CANDLES}; nothing walked."
    )


def bot_timeframe(bot: SimBot) -> str:
    """``bot.ta_timeframe``, or ``DEFAULT_TIMEFRAME`` when it names none."""
    return str(bot.ta_timeframe or DEFAULT_TIMEFRAME)


def stored_entries(
    entries: Sequence[Any],
    asset: str,
    exchange_id: str,
    timeframe: str = NATIVE_TIMEFRAME,
) -> list:
    """Every entry in ``entries`` for ``asset`` on ``exchange_id`` at the size
    ``stored_timeframe`` reads ``timeframe`` from, by year."""
    from ..trading.stone_tablets.registry import stored_timeframe

    stored = stored_timeframe(timeframe)
    return sorted(
        (
            one
            for one in entries
            if one.asset == asset
            and one.exchange_id == exchange_id
            and one.timeframe == stored
        ),
        key=lambda one: int(one.year),
    )


def rolled_bars(stored_candles: int, timeframe: str) -> int:
    """About how many ``timeframe`` bars ``stored_candles`` of the size ``stored_timeframe``
    names make; zero for a timeframe outside ``READ_TIMEFRAMES``."""
    from ..trading.stone_tablets.registry import stored_timeframe

    stored = stored_timeframe(timeframe)
    if not stored:
        return 0
    if stored == timeframe:
        return int(stored_candles)
    factor = _TF_SECONDS[timeframe] // _TF_SECONDS[NATIVE_TIMEFRAME]
    return int(math.ceil(int(stored_candles) / float(max(factor, 1))))


def bot_tape(registry: StoneTabletsRegistry, files: Sequence[Any], bot: SimBot) -> list:
    """Every bar across ``files`` at ``bot_timeframe`` for ``bot``'s asset on its venue,
    in time order, through ``registry.get_candles``; none without files, outside
    ``READ_TIMEFRAMES`` or where ``unserved_text`` refuses."""
    timeframe = bot_timeframe(bot)
    if not files or timeframe not in READ_TIMEFRAMES or unserved_text(bot):
        return []
    since = min(int(one.first_ts_ms) for one in files)
    until = max(int(one.last_ts_ms) for one in files)
    return registry.get_candles(
        bot.asset, since, until, timeframe=timeframe, exchange_id=bot.exchange_id
    )


@dataclass(frozen=True)
class BotCost:
    """What one bot's walk covers, read off the MANIFEST before it runs."""

    bot_id: str
    symbol: str
    timeframe: str
    files: tuple[str, ...]
    candles: int
    bars: int

    @property
    def evaluations(self) -> int:
        """``evaluations_expected`` over ``bars``."""
        return evaluations_expected(self.bars)

    @property
    def absent(self) -> bool:
        """True when the bot has no bar to walk at ``timeframe``."""
        return self.bars <= 0


@dataclass(frozen=True)
class FleetCost:
    """What a Back Test over a fleet covers and about how long it takes."""

    bots: tuple[BotCost, ...]
    per_thousand: float = WALK_SECONDS_PER_THOUSAND

    @property
    def walking(self) -> list[BotCost]:
        """Every bot with a bar to walk."""
        return [one for one in self.bots if not one.absent]

    @property
    def absent(self) -> list[str]:
        """The ids of every bot with no bar to walk at its timeframe."""
        return [one.bot_id for one in self.bots if one.absent]

    @property
    def files(self) -> int:
        """The files the walking bots read, summed."""
        return sum(len(one.files) for one in self.walking)

    @property
    def candles(self) -> int:
        """The native candles the walking bots read, summed."""
        return sum(one.candles for one in self.walking)

    @property
    def evaluations(self) -> int:
        """The evaluations the walking bots make, summed."""
        return sum(one.evaluations for one in self.walking)

    @property
    def minutes(self) -> float:
        """``evaluations`` at ``per_thousand``, in minutes."""
        return self.evaluations * self.per_thousand / 1000.0 / 60.0


def fleet_cost(bots: Sequence[SimBot], tablets: Any) -> FleetCost:
    """One ``BotCost`` per bot off ``tablets.entries()``: its ``stored_entries`` files,
    their candles summed, and ``rolled_bars`` at its timeframe unless ``unserved_text``
    refuses; no body is read."""
    entries = tablets.entries()
    out = []
    for bot in bots:
        timeframe = bot_timeframe(bot)
        files = stored_entries(entries, bot.asset, bot.exchange_id, timeframe)
        candles = sum(int(one.candle_count) for one in files)
        out.append(
            BotCost(
                bot_id=bot.bot_id,
                symbol=bot.symbol,
                timeframe=timeframe,
                files=tuple(tablet_key_of(one) for one in files),
                candles=candles,
                bars=(
                    rolled_bars(candles, timeframe)
                    if files and not unserved_text(bot)
                    else 0
                ),
            )
        )
    return FleetCost(bots=tuple(out))


def tablet_key_of(entry: Any) -> str:
    """``entry.file`` without ``TABLET_SUFFIX``."""
    key = str(entry.file)
    return key[: -len(TABLET_SUFFIX)] if key.endswith(TABLET_SUFFIX) else key


def fill_action(filled: Optional[SimTrade]) -> str:
    """``SCRUM_ACTION`` or ``FOLD_ACTION`` for ``filled``, empty for None."""
    if filled is None:
        return ""
    return SCRUM_ACTION if filled.side == SCRUM else FOLD_ACTION


def fill_side(filled: Optional[SimTrade]) -> str:
    """``SCRUM_SIDE`` or ``FOLD_SIDE`` for ``filled``, empty for None."""
    if filled is None:
        return ""
    return SCRUM_SIDE if filled.side == SCRUM else FOLD_SIDE


def new_bot(
    symbol: str,
    exchange_id: str,
    target_usd: float,
    ta_timeframe: str = "",
    scrumming_interval_pct: float = 0.0,
    bot_id: str = "",
) -> SimBot:
    """One operator-defined ``SimBot``, its ``bot_id`` built from the pair when
    unnamed."""
    pair = str(symbol or "")
    venue = str(exchange_id or "")
    return SimBot(
        bot_id=str(bot_id or f"{pair}@{venue}"),
        symbol=pair,
        exchange_id=venue,
        base_currency=pair.split("/")[-1] if pair else "",
        origin=NEW_ORIGIN,
        target_usd=float(target_usd),
        ta_timeframe=str(ta_timeframe or ""),
        scrumming_interval_pct=float(scrumming_interval_pct),
        trading_fee_pct=DEFAULT_TRADING_FEE_PCT,
    )


def new_bots(specs: Sequence[dict]) -> list[SimBot]:
    """One ``SimBot`` per spec in ``specs``, dropping any that names no
    symbol."""
    out: list[SimBot] = []
    for spec in specs:
        if not isinstance(spec, dict):
            continue
        symbol = str(spec.get("symbol") or "")
        if not symbol:
            continue
        out.append(
            new_bot(
                symbol,
                str(spec.get("exchange_id") or ""),
                float(spec.get("target_usd") or 0.0),
                str(spec.get("ta_timeframe") or ""),
                float(spec.get("scrumming_interval_pct") or 0.0),
                str(spec.get("bot_id") or ""),
            )
        )
    return out


def trend_reading(window: Sequence[Any]) -> tuple[bool, float]:
    """``(trend_hold, trend_strength)`` from the share of up closes in the last
    20."""
    if len(window) < TREND_CANDLES:
        return False, 0.5
    recent = window[-TREND_CANDLES:]
    bull = sum(1 for one in recent if one.close > one.open)
    strength = bull / len(recent)
    return strength > TREND_MIN_BULL_SHARE, strength


def signal_detail(summary: Any, indicator: str, key: str) -> float:
    """One indicator's ``key`` detail from ``summary``, zero when it names
    none."""
    if summary is None:
        return 0.0
    for signal in summary.signals:
        if signal.indicator == indicator:
            try:
                return float(signal.details.get(key, 0.0) or 0.0)
            except (TypeError, ValueError):
                return 0.0
    return 0.0


def ta_direction(
    summary: Any,
    band_position: float,
    window: Sequence[Any],
    hunger: float = 0.0,
    upper_zone: bool = False,
    lower_zone: bool = False,
) -> tuple[bool, bool, str, float, SidePair]:
    """``(is_bullish, is_bearish, direction_name, confidence, floors)`` at ``side_floors`` with ``hunger``; True on the side ``upper_zone`` or ``lower_zone`` names."""
    if summary is None:
        return False, False, NEUTRAL, 0.0, SidePair(0.0, 0.0)
    direction = summary.consensus_direction
    confidence = float(summary.consensus_confidence)
    floors = side_floors(
        summary.signals, side_boosts(summary.signals, band_position, window), hunger
    )
    is_bullish, is_bearish = vote_sides(
        direction, confidence, floors.scrum, floors.fold, None, summary.signals
    )
    return (
        is_bullish or upper_zone,
        is_bearish or lower_zone,
        direction.name,
        confidence,
        floors,
    )


def tape_zone_read(
    bot: SimBot, position: Any, window: Sequence[Any], summary: Any
) -> Any:
    """``vote_boost.read_zone`` over ``window`` and ``summary``, with the Target Delta of ``position`` at the last close."""
    from ..trading.vote_boost import boost_figures, read_zone

    close = float(window[-1].close)
    target_usd = float(getattr(position, "target_usd", 0.0) or bot.target_usd or 0.0)
    return read_zone(
        summary.signals if summary is not None else [],
        summary.consensus_direction if summary is not None else None,
        float(summary.consensus_confidence) if summary is not None else 0.0,
        target_delta_usd(position.value_usd(close), target_usd),
        window,
        tolerance_pct=float(bot.bb_tolerance_pct),
        taper_minimum=int(bot.bb_landing_strip_candles),
        figures=boost_figures(bot),
    )


def tape_band_touch(bot: Any, window: Sequence[Any], price: float, delta: float) -> Any:
    """``tape_touch`` of ``window`` at ``price`` and Target Delta ``delta`` on ``bot``'s timeframe, the band contact Live's ``touch_read`` gives."""
    from ..trading.band_touch import tape_touch
    from ..trading.phantom_balance import TIMEFRAME_SECONDS

    timeframe = str(getattr(bot, "ta_timeframe", "") or DEFAULT_TIMEFRAME)
    seconds = float(TIMEFRAME_SECONDS.get(timeframe, TIMEFRAME_SECONDS["1h"]))
    return tape_touch(window, delta, seconds, price)


def tape_meter(bot: Any, holder: Any, context: GateContext, zone: Any) -> Any:
    """``meter_anchor`` of ``context`` from ``holder``'s previous trade, ``bot``'s distances and ``zone``'s band, as Live's tick builds it."""
    from ..trading.otd_math import DistanceSettingUnreadable, distance_settings
    from ..trading.zone_phase import meter_anchor

    try:
        distance: Any = distance_settings(bot)
    except (DistanceSettingUnreadable, ValueError):
        distance = None
    band = zone.band
    target_usd = float(getattr(holder, "target_usd", 0.0) or bot.target_usd or 0.0)
    return meter_anchor(
        context.delta,
        float(getattr(holder, "last_trade_price", 0.0) or 0.0),
        getattr(holder, "last_trade_side", ""),
        distance,
        (band.upper, band.lower) if band is not None else (0.0, 0.0),
        interval_usd=scrumming_interval_usd(
            target_usd, float(bot.scrumming_interval_pct)
        ),
        distance_met=not context.below_interval,
        touched=context.band_touch,
    )


def tape_delta(bot: Any, position: Any, price: float) -> tuple[float, float, bool]:
    """``(target_usd, delta, below_interval)`` of ``position`` at ``price``, against its grown target or ``bot``'s."""
    target_usd = float(getattr(position, "target_usd", 0.0) or bot.target_usd or 0.0)
    delta = target_delta_usd(position.value_usd(price), target_usd)
    interval_usd = scrumming_interval_usd(target_usd, float(bot.scrumming_interval_pct))
    return target_usd, delta, delta_below_interval(delta, interval_usd)


def tape_hunger(
    bot: Any,
    position: Any,
    window: Sequence[Any],
    reading: Any,
    price: float,
    held: HungerCount,
) -> HungerCount:
    """``next_hunger`` of ``held`` for ``position`` at ``price``, its dead zone past the interval and inside ``reading``."""
    target_usd, delta, below_interval = tape_delta(bot, position, price)
    return next_hunger(
        held,
        window,
        delta,
        price,
        reading,
        distance_clear=not below_interval,
        target_usd=target_usd,
    )


def tape_context(
    bot: SimBot,
    position: Any,
    window: Sequence[Any],
    reading: Any,
    summary: Any,
    htf_bias_name: Optional[str] = None,
    zone: Any = None,
    hunger: float = 0.0,
) -> GateContext:
    """A ``GateContext`` for the last candle of ``window`` and the ``position``
    holding it, ``zone`` the ``tape_zone_read`` the caller holds or read here.

    The tape drives ``ticker_last``, ``bb_pos``, ``tape_band_touch`` and every
    indicator; ``position`` drives ``delta`` (against its own grown
    ``target_usd``, the bot's when it holds none); ``htf_bias_name`` sets
    the higher-timeframe fields as ``ScrummingBot.tick`` sets them off the
    coordinator's bias, blocking a scrum on ``BULLISH`` and a fold on
    ``BEARISH`` under the two defer flags; the circuit breaker and hysteresis
    fields read as not populated.
    """
    from ..trading.vote_boost import FOLD_SIDE, SCRUM_SIDE, timing_fields

    close = float(window[-1].close)
    bb_pos = float(reading.bb_position) if reading is not None else 0.0
    upper_dt = reading.upper_line if reading is not None else 1.0
    lower_dt = reading.lower_line if reading is not None else 0.0
    target_usd, delta, below_interval = tape_delta(bot, position, close)
    if zone is None:
        zone = tape_zone_read(bot, position, window, summary)
    touch = tape_band_touch(bot, window, close, delta)
    upper_zone = zone.upper or touch.side == SCRUM_SIDE
    lower_zone = zone.lower or touch.side == FOLD_SIDE
    htf_blocks_scrum = htf_bias_name == BULLISH
    htf_blocks_fold = htf_bias_name == BEARISH
    is_bullish, is_bearish, direction_name, confidence, floors = ta_direction(
        summary, bb_pos, window, hunger, upper_zone, lower_zone
    )
    trend_hold, trend_strength = trend_reading(window)
    effective = effective_gate_flags(
        bot,
        is_bullish=is_bullish,
        is_bearish=is_bearish,
        trend_hold=trend_hold,
        htf_blocks_scrum=htf_blocks_scrum,
        htf_blocks_fold=htf_blocks_fold,
    )
    return GateContext(
        symbol=bot.symbol,
        ticker_last=close,
        bb_pos=bb_pos,
        bb_upper_dt=upper_dt,
        bb_lower_dt=lower_dt,
        delta=delta,
        delta_pct=target_delta_pct(delta, target_usd),
        below_interval=below_interval,
        is_bullish=is_bullish,
        is_bearish=is_bearish,
        trend_hold=trend_hold,
        trend_strength=trend_strength,
        eff_direction_name=direction_name,
        eff_is_bullish=effective.eff_is_bullish,
        eff_is_bearish=effective.eff_is_bearish,
        eff_trend_hold=effective.eff_trend_hold,
        eff_htf_blocks_scrum=effective.eff_htf_blocks_scrum,
        eff_htf_blocks_fold=effective.eff_htf_blocks_fold,
        flag_require_ta_bullish=bot.scrum_require_ta_bullish,
        flag_hold_in_uptrend=bot.scrum_hold_in_uptrend,
        flag_defer_to_htf=bot.scrum_defer_to_htf,
        flag_fold_require_ta_bearish=bot.fold_require_ta_bearish,
        flag_fold_defer_to_htf=bot.fold_defer_to_htf,
        bb_above_upper_dt=upper_zone,
        bb_below_lower_dt=lower_zone,
        scrum_ok=True,
        fold_ok_midline=True,
        target_fires=True,
        cb_blocks_scrum=False,
        cb_blocks_fold=False,
        hyst_ok_scrum_side=True,
        hyst_ok_fold_side=True,
        hyst_armed_scrum_side=False,
        hyst_armed_fold_side=False,
        hyst_ref_scrum_side=0.0,
        hyst_ref_fold_side=0.0,
        mem253_at_ceiling=False,
        mem253_smart_ceiling_usd=0.0,
        mem253_current_pos=position.value_usd(close),
        htf_bias_name=htf_bias_name,
        htf_blocks_scrum=htf_blocks_scrum,
        htf_blocks_fold=htf_blocks_fold,
        scrumming_interval_pct=float(bot.scrumming_interval_pct),
        trading_fee_pct=float(bot.trading_fee_pct or DEFAULT_TRADING_FEE_PCT),
        adx=signal_detail(summary, "adx", "adx"),
        efficiency_ratio=signal_detail(summary, "kaufman_er", "er"),
        z_score=signal_detail(summary, "zscore", "z"),
        eff_confidence=confidence,
        scrum_conf_floor=floors.scrum,
        fold_conf_floor=floors.fold,
        bb_upper_zone=upper_zone,
        bb_lower_zone=lower_zone,
        zone_deeper=zone.scrum_deeper or zone.fold_deeper,
        **timing_fields(zone.scrum if upper_zone else zone.fold),
        band_touch=bool(touch.side),
        band_racing=bool(touch.racing),
        band_pace=float(touch.pace),
        band_walk=bool(touch.walk),
    )


# OVERTAKEN: "Sell ``scrum_units`` of ``delta`` at ``price`` under ``rule``".
# ``sized_order`` sizes the sale: ``rules`` floors it onto the venue's recorded
# size step and refuses it under the venue's recorded minimum, and ``rule``
# sizes it only where ``rules`` holds no recorded size rule.
# OVERTAKEN: "when a whole-unit ``delta`` buys under one unit, which is logged".
# Every zero-unit sale is logged, carrying the reason ``sized_order`` named.
# ``variant_refuses_sale`` replaces ``variant_trades_market`` here, so a sale out
# of a market ``MarketRules.expires`` names still fills where a fold refuses.
def route_sale_profit(
    wires: Any,
    bot: SimBot,
    proceeds_usd: float,
    units: float,
    price: float,
) -> float:
    """Hand one sale's Profit to ``wires.distribute_sale_profit``, as a live sale routes it, and answer the USD that left the sale, booked and carried.

    A ``wires`` call that raises answers 0.0, leaving every dollar with the sale.
    """
    profit = sale_profit_usd(
        proceeds_usd,
        units,
        price,
        DistanceSettings(
            bot.scrumming_interval_pct,
            bot.trading_fee_pct or DEFAULT_TRADING_FEE_PCT,
            BAND_TRAVEL_OFF_PCT,
        ),
    )
    try:
        rows = wires.distribute_sale_profit(
            source_id=str(bot.bot_id),
            profit_usd=profit,
            ref=f"scrum@{float(price):.8f}",
        )
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        logger.warning(
            "%s: sim wire sale route raised: %s; the sale keeps its dollars",
            bot.bot_id,
            exc,
        )
        return 0.0
    return sum(float(row["share"]) for row in rows if row.get("applied"))


def land_wire_credits(wires: Any, bot_id: str, position: SimPosition) -> float:
    """Hand ``position`` to ``wires.land_parked_credits`` and answer the USD
    that landed in ``position.fold_tranches``.

    A manager that raises is logged and answers 0.0, leaving the pool parked.
    """
    try:
        return float(wires.land_parked_credits(str(bot_id), position))
    except Exception as exc:  # noqa: BLE001 - the pool stays parked
        logger.warning(
            "%s: sim wire credit landing raised: %s; the pool stays parked",
            bot_id,
            exc,
        )
        return 0.0


def apply_scrum(
    bot: SimBot,
    position: SimPosition,
    price: float,
    ts_ms: int,
    delta: float,
    rule: str,
    rules: Optional[MarketRules] = None,
    on_refusal: Optional[Callable[[str], None]] = None,
    wires: Any = None,
) -> Optional[SimTrade]:
    """Sell ``scrum_units`` at ``price``, queue Fold Tranches, mark and fund Standing ones, then ``land_wire_credits``."""
    price = booked_price(rules, price)
    if outside_session(getattr(rules, "session", None), float(ts_ms) / 1000.0):
        logger.info(
            "%s: a scrum of $%.2f is %s; nothing fills and nothing changes",
            bot.bot_id,
            abs(float(delta)),
            HELD_OUTSIDE_SESSION,
        )
        if on_refusal is not None:
            on_refusal(HELD_OUTSIDE_SESSION)
        return None
    # A sale out of a market the venue expires still fills, because a position
    # that cannot be sold cannot close before its expiry.
    class_name, venue, _cited = cited_rule_for(bot.asset, bot.exchange_id)
    _excess = sim_scrum_excess_usd(bot, position)
    _rate = quote_rate(bot.symbol, bot.quote_to_usd)
    if variant_refuses_sale(
        rules, class_name, venue, float(price), _excess, rate=_rate
    ):
        held = untradeable_reason(rules, float(price), _excess, rate=_rate)
        logger.info(
            "%s: a scrum of $%.2f is read and not traded: %s",
            bot.bot_id,
            abs(float(delta)),
            held,
        )
        if on_refusal is not None:
            on_refusal(held)
        return None
    order = sized_order(abs(float(delta)) / float(price), rule, rules)
    units = order.units
    if units <= 0.0:
        logger.info(
            "%s: a scrum of $%.2f at %.8f is %s; nothing fills",
            bot.bot_id,
            abs(float(delta)),
            float(price),
            order.refusal,
        )
        if on_refusal is not None:
            on_refusal(order.refusal)
        return None
    if units > position.units:
        return None
    notional = priced_usd(units, float(price))
    fee = estimated_fee_usd(notional, bot.trading_fee_pct or DEFAULT_TRADING_FEE_PCT)
    proceeds = sale_proceeds_usd(notional, fee)
    if wires is not None:
        proceeds -= route_sale_profit(wires, bot, proceeds, units, float(price))
    position.units -= units
    book_vwap_fill(position, units, float(price), bought=False)
    position.cash_usd += proceeds
    settled = sale_settlement(proceeds, float(ts_ms) / 1000.0)
    if settled is not None:
        position.sale_settlements.append(settled)
    position.last_trade_price = float(price)
    position.last_trade_side = SCRUM_SIDE_WORD
    position.main_lots.sort(
        key=lambda lot: float(lot.get("initial_buy_price", 0) or 0), reverse=True
    )
    remaining = units
    queued_before = len(position.fold_tranches)
    for lot in list(position.main_lots):
        if remaining <= 1e-12:
            break
        take = min(float(lot.get("units", 0) or 0), remaining)
        if take <= 1e-12:
            continue
        position.fold_tranches.append(
            {
                "usd": (take / units) * proceeds,
                "units": take,
                "ref": float(price),
                "initial_buy_price": float(lot.get("initial_buy_price", 0) or 0),
                "created_ts": float(ts_ms) / 1000.0,
            }
        )
        position.tranches_created += 1
        lot["units"] = float(lot.get("units", 0) or 0) - take
        remaining -= take
        if lot["units"] <= 1e-12:
            position.main_lots.remove(lot)
    from ..trading.bot_variants import STANDING_TRANCHES
    from ..trading.scrumming.sizing import WHOLE_UNITS

    if market_unit_rule(rules, class_name, venue) == WHOLE_UNITS and variant_owns(
        STANDING_TRANCHES, rules, class_name, float(price), _excess, _rate
    ):
        distance = sim_fold_distance(bot)
        fee_pct = bot.trading_fee_pct or DEFAULT_TRADING_FEE_PCT
        mark_standing_tranches(
            position.fold_tranches[queued_before:], distance, fee_pct
        )
        fund_standing_tranches(position, distance, fee_pct)
    position.total_trades += 1
    position.total_sells += 1
    position.scrum_sells += 1
    position.total_scrummed_usd += notional
    position.trade_volume += notional
    if wires is not None:
        land_wire_credits(wires, bot.bot_id, position)
    return SimTrade(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        side=SCRUM,
        ts_ms=int(ts_ms),
        price=float(price),
        units=units,
        usd=notional,
        fee_usd=fee,
        scrum_price=float(price),
        timeframe=str(bot.ta_timeframe or ""),
        rule_source=order.source,
    )


def fold_taper(bot: SimBot, position: SimPosition) -> float:
    """``fold_size_taper`` over the position's ``ratio_to_ceiling`` at its
    ``last_trade_price`` when the bot's ceiling is on and a trade has filled,
    one otherwise, as ``ScrummingBot.fold_size_taper`` reads ``ceiling_ratio``
    with the anchor at the bot's target."""
    if not bot.position_ceiling_enabled:
        return 1.0
    ceiling = position_ceiling(
        float(bot.target_usd or 0.0), bot.position_ceiling_multiple
    )
    if ceiling <= 0.0 or position.last_trade_price <= 0.0:
        return 1.0
    value = position.value_usd(position.last_trade_price)
    return fold_size_taper(ratio_to_ceiling(value, ceiling))


def sim_fold_distance(bot: SimBot) -> DistanceSettings:
    """The ``DistanceSettings`` a Simulator fold reaches a Fold Tranche at: no band travel."""
    return DistanceSettings(
        bot.scrumming_interval_pct,
        bot.trading_fee_pct or DEFAULT_TRADING_FEE_PCT,
        BAND_TRAVEL_OFF_PCT,
    )


def book_vwap_fill(position: Any, units: float, price: float, bought: bool) -> None:
    """Move ``position.vwap_units`` and ``position.vwap`` by ``avg_entry_after`` of one fill, a buy where ``bought``."""
    from ..exchange.base import OrderSide
    from ..exchange.position_health import avg_entry_after

    side = OrderSide.BUY if bought else OrderSide.SELL
    position.vwap_units, position.vwap = avg_entry_after(
        position.vwap_units, position.vwap, side, float(units), float(price)
    )


def paid_fold_plan(tranches: list, price: float, distance: DistanceSettings) -> list:
    """``(tranche, usd, units_at_scrum)`` for each Fold Tranche of ``tranches`` that ``eligible_fold_tranches`` reaches at ``price``, as ``TickPhaseMixin._reached_fold_plan`` names them."""
    return [
        (one, float(one.get("usd", 0) or 0), units_at_scrum(one))
        for one in eligible_fold_tranches(tranches, float(price), distance)
        if not tranche_short_at_fill(one, distance, float(price))
        and units_at_scrum(one) > 0.0
        and float(one.get("usd", 0) or 0) > 0.0
    ]


def paid_thresholds(plan: list, distance: DistanceSettings) -> list:
    """``(tranche_rebuy_price, usd)`` of each ``paid_fold_plan`` entry, read before ``settle_fold_plan`` moves it."""
    from ..trading.scrumming.sizing import tranche_rebuy_price

    return [(tranche_rebuy_price(one, distance), float(usd)) for one, usd, _u in plan]


def paid_split(plan: list, distance: DistanceSettings) -> tuple[list, float]:
    """``paid_thresholds`` of each ``paid_fold_plan`` entry ``is_standing`` leaves out, and the dollars of those it reads."""
    from ..trading.stack_math import is_standing

    active = [entry for entry in plan if not is_standing(entry[0])]
    standing = math.fsum(float(usd) for one, usd, _u in plan if is_standing(one))
    return paid_thresholds(active, distance), standing


def mark_standing_tranches(
    records: list, distance: DistanceSettings, fee_pct: float
) -> int:
    """Mark each unmarked one of ``records`` that ``short_of_whole_unit`` reads at its ``tranche_rebuy_price`` with ``STANDING_KIND``; answer how many."""
    from ..trading.scrumming.sizing import short_of_whole_unit, tranche_rebuy_price
    from ..trading.stack_math import STANDING_KIND, TRANCHE_KIND_KEY

    marked = 0
    for record in records:
        if TRANCHE_KIND_KEY in record:
            continue
        if short_of_whole_unit(record, tranche_rebuy_price(record, distance), fee_pct):
            record[TRANCHE_KIND_KEY] = STANDING_KIND
            marked += 1
    return marked


def fund_standing_tranches(
    position: Any, distance: DistanceSettings, fee_pct: float
) -> float:
    """Move one whole unit of ``standing_profits_usd`` onto each Standing Tranche ``standing_funding`` picks; answer the dollars moved."""
    from ..trading.scrumming.sizing import (
        CYCLE_PROFIT_KEY,
        held_cycle_profit,
        standing_funding,
        tranche_rebuy_price,
    )
    from ..trading.stack_math import TRANCHE_KIND_KEY, is_standing

    standing = [
        (one, tranche_rebuy_price(one, distance))
        for one in position.fold_tranches
        if is_standing(one)
    ]
    if not standing:
        return 0.0
    funded, left = standing_funding(standing, position.standing_profits_usd, fee_pct)
    for record, unit_usd in funded:
        record["usd"] = float(record.get("usd", 0.0) or 0.0) + unit_usd
        record[CYCLE_PROFIT_KEY] = held_cycle_profit(record) + unit_usd
        record.pop(TRANCHE_KIND_KEY, None)
    position.standing_profits_usd = left
    return math.fsum(unit_usd for _record, unit_usd in funded)


def apply_fold(
    bot: SimBot,
    position: SimPosition,
    price: float,
    ts_ms: int,
    delta: float,
    funding: str = FUNDED_BY_PROCEEDS,
    *,
    rule: str,
    rules: Optional[MarketRules] = None,
    on_refusal: Optional[Callable[[str], None]] = None,
    below_interval: bool = False,
) -> Optional[SimTrade]:
    """Buy the Target Delta ``delta`` times ``fold_taper`` at ``price``, as ``TickPhaseMixin._tick_calibrating_fold`` buys, and pay each Fold Tranche ``paid_fold_plan`` names.

    ``FUNDED_BY_PROCEEDS`` holds the spend to ``position.cash_usd``, and ``unsettled_usd`` of ``position.sale_settlements`` holds it to settled cash.
    """
    price = booked_price(rules, price)
    if not delta < 0.0 or below_interval:
        return None
    if outside_session(getattr(rules, "session", None), float(ts_ms) / 1000.0):
        logger.info("%s: a fold is %s; nothing fills", bot.bot_id, HELD_OUTSIDE_SESSION)
        if on_refusal is not None:
            on_refusal(HELD_OUTSIDE_SESSION)
        return None
    class_name, venue, _cited = cited_rule_for(bot.asset, bot.exchange_id)
    _excess = sim_scrum_excess_usd(bot, position)
    _rate = quote_rate(bot.symbol, bot.quote_to_usd)
    if not variant_holds_market(
        rules, class_name, venue, float(price), _excess, rate=_rate
    ):
        held = untradeable_reason(rules, float(price), _excess, rate=_rate)
        logger.info("%s: a fold is read and not traded: %s", bot.bot_id, held)
        if on_refusal is not None:
            on_refusal(held)
        return None
    taper = fold_taper(bot, position)
    if taper <= 0.0:
        return None
    fee_pct = bot.trading_fee_pct or DEFAULT_TRADING_FEE_PCT
    spend = abs(float(delta)) * taper
    if funding == FUNDED_BY_PROCEEDS:
        spend = wallet_capped_spend_usd(spend, position.cash_usd)
    # The bar's own moment, never a real clock. A sale the venue has not settled
    # has not returned its cash, so the fold may not spend it yet.
    unsettled = unsettled_usd(
        position.sale_settlements,
        float(ts_ms) / 1000.0,
        getattr(rules, "settlement_days", None),
    )
    spend = spend_less_unsettled_usd(spend, position.cash_usd, unsettled)
    if spend <= 0.0:
        if unsettled > 0.0:
            logger.info(
                "%s: a fold finds $%.4f of $%.4f cash unsettled at %s day(s); "
                "nothing fills",
                bot.bot_id,
                unsettled,
                position.cash_usd,
                getattr(rules, "settlement_days", None),
            )
            if on_refusal is not None:
                on_refusal(HELD_UNSETTLED_CASH)
        return None
    order = sized_order(spend / float(price), rule, rules)
    units = order.units
    if units <= 0.0:
        logger.info(
            "%s: a fold of $%.2f at %.8f is %s; nothing fills",
            bot.bot_id,
            spend,
            float(price),
            order.refusal,
        )
        if on_refusal is not None:
            on_refusal(order.refusal)
        return None
    from ..trading.bot_variants import OPENING_MINIMUM

    whole = variant_owns(
        OPENING_MINIMUM, rules, class_name, float(price), _excess, _rate
    )
    opening = position_minimum_refusal(
        bot.symbol,
        units,
        float(price),
        market_unit_rule(rules, class_name, venue) if whole else None,
        position.value_usd(float(price)),
    )
    if opening:
        logger.info("%s: a fold is refused: %s", bot.bot_id, opening)
        if on_refusal is not None:
            on_refusal(BELOW_POSITION_MINIMUM)
        return None
    spend = min(spend, priced_usd(units, float(price)))
    fee = estimated_fee_usd(spend, fee_pct)
    position.units += units
    position.cash_usd -= spend
    position.last_trade_price = float(price)
    position.last_trade_side = FOLD_SIDE_WORD
    position.main_lots.append({"units": units, "initial_buy_price": float(price)})
    distance = sim_fold_distance(bot)
    plan = paid_fold_plan(position.fold_tranches, float(price), distance)
    scrum_price = plan_source_price(plan)
    paid_usd = sum(take_usd for _one, take_usd, _units in plan)
    paid, standing_usd = paid_split(plan, distance)
    position.fold_tranches, removed, _spent = settle_fold_plan(
        position.fold_tranches, plan
    )
    position.tranches_closed += int(removed)
    position.total_trades += 1
    position.total_buys += 1
    position.total_folded_usd += spend
    position.trade_volume += spend
    growth = (
        grow_target(
            bot,
            position,
            tranche_surplus_usd(paid_usd, units, float(price), fee_pct),
            int(ts_ms),
            paid=paid,
            standing_usd=standing_usd,
        )
        if plan
        else 0.0
    )
    fund_standing_tranches(position, distance, fee_pct)
    book_vwap_fill(position, units, float(price), bought=True)
    return SimTrade(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        side=FOLD,
        ts_ms=int(ts_ms),
        price=float(price),
        units=units,
        usd=spend,
        fee_usd=fee,
        scrum_price=scrum_price,
        timeframe=str(bot.ta_timeframe or ""),
        target_usd_after=float(position.target_usd),
        growth_applied_usd=growth,
        rule_source=order.source,
    )


def fit_fold_budget(
    positions: dict, spendable_usd: Any, quote_rates: dict, now_s: float
) -> dict:
    """Remove each position's Fold Tranches ``oldest_over_spendable`` names; answer ``over_spendable_line`` by bot id."""
    from ..trading.tranche_budget import (
        held_folds,
        oldest_over_spendable,
        over_spendable_line,
    )

    held = [
        one
        for owner, position in positions.items()
        for one in held_folds(
            owner, position.fold_tranches, quote_rates.get(owner, 1.0)
        )
    ]
    gone = oldest_over_spendable(held, spendable_usd)
    if not gone:
        return {}
    budget = math.fsum(float(one.usd or 0.0) for one in held)
    removed: dict = {}
    for one in gone:
        removed.setdefault(one.owner, []).append(one.record)
    lines = {}
    for owner, records in removed.items():
        position = positions[owner]
        ids = {id(one) for one in records}
        position.fold_tranches = [
            one for one in position.fold_tranches if id(one) not in ids
        ]
        lines[owner] = over_spendable_line(
            budget, float(spendable_usd), records, len(position.fold_tranches), now_s
        )
    return lines


def walk_spendable_usd(
    position: SimPosition, funding: str, budget_usd: Optional[float]
) -> Optional[float]:
    """``position.cash_usd`` under ``FUNDED_BY_PROCEEDS``, else ``budget_usd``: the Spendable a walk's Fold Tranches fit."""
    return position.cash_usd if funding == FUNDED_BY_PROCEEDS else budget_usd


def grow_target(
    bot: SimBot,
    position: SimPosition,
    surplus: float,
    ts_ms: int,
    *,
    paid: list,
    standing_usd: float = 0.0,
) -> float:
    """Add ``standing_profit_share`` of ``surplus`` to ``standing_profits_usd``; grow ``position.target_usd`` by the rest's ``surplus_share_below_vwap``."""
    from ..trading.scrumming.sizing import (
        standing_profit_share,
        surplus_share_below_vwap,
    )

    standing_part = surplus * standing_profit_share(paid, standing_usd)
    if standing_part > 0.0:
        position.standing_profits_usd = (
            float(position.standing_profits_usd) + standing_part
        )
        logger.info(
            "%s: STANDING PROFITS: %.4f of this fold's Surplus, the share its "
            "Standing Tranches hold, grows no Target; Standing Profits now %.4f",
            bot.bot_id,
            standing_part,
            float(position.standing_profits_usd),
        )
    surplus -= standing_part
    if not paid and standing_usd > 0.0:
        return 0.0
    if not bot.profit_folding_active:
        return 0.0
    share = surplus_share_below_vwap(paid, position.vwap)
    if share <= 0.0:
        if surplus > 1e-9:
            logger.info(
                "%s: TARGET GROWTH HELD: no Fold Tranche this fold paid sits below "
                "the position's VWAP %.8f, so the %.4f Surplus grows no Target",
                bot.bot_id,
                float(position.vwap),
                float(surplus),
            )
        return 0.0
    surplus = surplus * share
    if surplus <= 1e-9:
        return 0.0
    target_before = float(position.target_usd)
    consumed_before = float(position.cycle_cap_consumed_usd)
    cap = cycle_growth_cap_usd(
        target_before, consumed_before, bot.max_target_growth_pct
    )
    cap_remaining = fold_cap_remaining_usd(cap, consumed_before)
    applied, past_cap = target_growth_applied(surplus, cap_remaining)
    position.surplus_past_cap_usd = float(position.surplus_past_cap_usd) + past_cap
    if applied <= 0.0:
        return 0.0
    position.target_usd = target_before + applied
    position.cycle_cap_consumed_usd = consumed_before + applied
    position.growth_side = GROWTH_SIDE_LOWER
    position.growth_applied_usd += applied
    position.target_path.append(
        {
            "ts_ms": int(ts_ms),
            "candle_at": iso_stamp(ts_ms),
            "surplus_usd": surplus,
            "growth_pct": float(bot.max_target_growth_pct),
            "cap_usd": cap,
            "consumed_before": consumed_before,
            "cap_remaining": cap_remaining,
            "applied_usd": applied,
            "past_cap_usd": past_cap,
            "target_before": target_before,
            "target_after": float(position.target_usd),
            "held_past_cap_usd": float(position.surplus_past_cap_usd),
        }
    )
    return applied


def reset_growth_cycle(position: SimPosition, reading: Any) -> bool:
    """The tick's growth-cycle check over ``reading.bb_position`` through
    ``growth_cycle_side``: the side moves as Live's tick moves it and the
    consumed cap zeroes when the opposite extreme is reached; answers whether
    it reset. Nothing moves with no ``reading``."""
    if reading is None:
        return False
    side, reset = growth_cycle_side(position.growth_side, float(reading.bb_position))
    position.growth_side = side
    if reset and position.cycle_cap_consumed_usd > 1e-9:
        position.cycle_cap_consumed_usd = 0.0
    return reset


# OVERTAKEN: "the ``fold_units`` the initial entry's buy of the target books".
# ``sized_order`` sizes the opening entry, on ``rules`` where the venue's step
# was recorded and on ``rule`` where it was not.
def opening_position(
    bot: SimBot, price: float, rule: str, rules: Optional[MarketRules] = None
) -> SimPosition:
    """A ``SimPosition`` worth ``bot.target_usd`` at ``price`` under ``rule``,
    the ``fold_units`` the initial entry's buy of the target books as one lot
    at ``price``, its target and anchor the bot's own."""
    target_usd = float(bot.target_usd or 0.0)
    units = (
        sized_order(target_usd / float(price), rule, rules).units
        if price > 0.0
        else 0.0
    )
    lots = [{"units": units, "initial_buy_price": float(price)}] if units > 0 else []
    position = SimPosition(
        units=units,
        cash_usd=0.0,
        opening_price=float(price),
        main_lots=lots,
        target_usd=target_usd,
        anchor_target_usd=target_usd,
        fold_distance=sim_fold_distance(bot),
    )
    if units > 0:
        book_vwap_fill(position, units, float(price), bought=True)
    return position


def run_weights(key: Optional[str] = None) -> dict[str, float]:
    """The Simulator's twelve weights under ``key``, else ``BACK_TEST_WEIGHTS_KEY``, seeded once from Live's ``weights_in_force``."""
    from ..trading.ta_engine import weights_in_force
    from .sim_options import BACK_TEST_WEIGHTS_KEY, ta_weights

    return ta_weights(key or BACK_TEST_WEIGHTS_KEY, weights_in_force)


def weighting_line() -> str:
    """``WEIGHTING_LINE_FORMAT`` over the twelve weights ``run_weights``
    holds and the count ``weights_away_from_default`` answers."""
    from ..trading.ta_engine import weights_away_from_default

    held = run_weights()
    return WEIGHTING_LINE_FORMAT.format(
        names=len(held), changed=weights_away_from_default(held)
    )


def run_budget_usd(bots: Sequence[SimBot]) -> float:
    """The sum of every held bot's ``target_usd``; a bot with no target adds
    nothing."""
    return sum(float(bot.target_usd) for bot in bots if bot.target_usd is not None)


# OVERTAKEN: "every fill sized under ``rule``".
# Every fill is sized by ``sized_order``, on ``rules`` where the venue's step was
# recorded for this market and on ``rule`` where it was not.
def walk(
    bot: SimBot,
    candles: Sequence[Any],
    step: int = 1,
    funding: str = FUNDED_BY_PROCEEDS,
    *,
    rule: str,
    rules: Optional[MarketRules] = None,
    on_trade: Optional[TradeSink] = None,
    stop: Optional[Callable[[], bool]] = None,
    emitter: Optional[RunEmitter] = None,
    on_tick: Optional[Callable[[int, int, int], None]] = None,
    wires: Any = None,
    weights: Optional[dict] = None,
    budget_usd: Optional[float] = None,
) -> BotResult:
    """Run ``bot`` over ``candles``, one gate-chain evaluation every ``step``
    bars, each fold funded as ``funding`` says, each fill followed by
    ``fit_fold_budget`` against ``walk_spendable_usd`` of ``budget_usd``, and every fill sized under
    ``rule``; ``on_trade`` is handed each ``SimTrade`` the moment it fills,
    ``emitter`` emits ``trade_filled``, ``bot_line``, ``voting_snapshot`` and
    ``gate_decision`` on every tick in Live's fire order and a
    ``BotStatsSnapshot`` under ``STATS_TOPIC`` at the walk's start, on every
    tick, on every fill and at its end, ``on_tick`` is handed the bar reached,
    the bars in the tape and the ticks so far after each tick, and ``stop``
    answering True before a tick ends the walk at the last bar ticked with
    ``stopped`` set. Each tick reads the higher-timeframe bias over
    ``phantom_tapes`` and the growth cycle over the tick's Bollinger reading
    before its gates, as ``ScrummingBot.tick`` orders them. A ``wires`` manager
    holds ``position`` through ``attach_bot`` for the length of the walk and
    gives it back through ``release_bot``, and ``land_wire_credits`` runs once
    before the first tick. Both voters are built on ``weights``, or on the
    Back Test's ``run_weights`` when it is None."""
    from ..trading.ta_engine import VotingEngine
    from ..trading.vote_boost import zone_state

    if len(candles) < MIN_CANDLES:
        if emitter is not None:
            emitter.bot_line(bot.bot_id, short_tablet_line(bot, len(candles)))
        return BotResult(
            bot_id=bot.bot_id,
            symbol=bot.symbol,
            tablet_key="",
            outcome=SHORT_TABLET,
            candles_read=len(candles),
            unit_rule=rule,
        )
    voting_weights = run_weights() if weights is None else dict(weights)
    engine = VotingEngine(weights=voting_weights)
    phantom_engine = VotingEngine(weights=voting_weights)
    timeframe = bot.ta_timeframe or DEFAULT_TIMEFRAME
    rows = [
        [one.timestamp, one.open, one.high, one.low, one.close, one.volume]
        for one in candles
    ]
    tapes, refused = phantom_tapes(bot, rows, timeframe)
    for name, reason in refused.items():
        logger.info("%s: phantom %s reads no summary: %s", bot.bot_id, name, reason)
    bias_counts: dict[str, int] = {}
    order_refusals: dict[str, int] = {}

    def note_refusal(reason: str) -> None:
        order_refusals[reason] = order_refusals.get(reason, 0) + 1

    position = opening_position(bot, float(candles[MIN_CANDLES - 1].close), rule, rules)
    if wires is not None:
        wires.attach_bot(bot.bot_id, position)
        land_wire_credits(wires, bot.bot_id, position)
    start_units = position.units
    trades: list[SimTrade] = []
    scrum_latched = 0
    fold_latched = 0
    ticks = 0
    fees = 0.0
    halted = False
    last_index = MIN_CANDLES - 1
    last_state = None
    opening = stats_snapshot(
        bot,
        position,
        position.opening_price,
        int(candles[MIN_CANDLES - 1].timestamp),
        0,
        SNAPSHOT_START,
        state=RUNNING_STATE,
    )
    emit_stats(emitter, opening)
    run_id = emitter.run_id if emitter is not None else ""
    from ..trading.candle_feed import READ_CANDLES
    from ..trading.indicators.zscore import ChartTurns
    from ..trading.zone_phase import (
        ZoneCount,
        fill_sent_side,
        next_zone_count,
        state_zone_phase,
    )

    turns = ChartTurns()
    zone_count = ZoneCount()
    hunger = HungerCount()
    for index in range(MIN_CANDLES - 1, len(candles), max(int(step), 1)):
        if stop is not None and stop():
            halted = True
            break
        last_index = index
        window = list(candles[max(0, index + 1 - WINDOW_CANDLES) : index + 1])
        reading = bb_reading(window, bot)
        summary = engine.compute_all(
            window,
            timeframe,
            symbol=bot.symbol,
            history=list(candles[max(0, index + 1 - READ_CANDLES) : index + 1]),
            turns=turns,
        )
        htf_name, htf_detail = higher_tf_bias(tapes, index, phantom_engine)
        bias_counts[str(htf_name)] = bias_counts.get(str(htf_name), 0) + 1
        reset_growth_cycle(position, reading)
        price = float(window[-1].close)
        hunger = tape_hunger(bot, position, window, reading, price, hunger)
        zone = tape_zone_read(bot, position, window, summary)
        context = tape_context(
            bot,
            position,
            window,
            reading,
            summary,
            htf_name,
            zone=zone,
            hunger=hunger_skew(bot, hunger.candles),
        )
        armed = latch(context)
        last_state = zone_state(
            zone,
            past_interval=not context.below_interval,
            late_side="",
            scrum=(bool(armed["scrum_armed"]), armed["scrum_held_by"]),
            fold=(bool(armed["fold_armed"]), armed["fold_held_by"]),
            meter=tape_meter(bot, position, context, zone),
        )
        ticks += 1
        stamp = int(window[-1].timestamp)
        filled = None
        if armed["scrum_armed"]:
            scrum_latched += 1
            filled = apply_scrum(
                bot,
                position,
                price,
                stamp,
                context.delta,
                rule,
                rules,
                note_refusal,
                wires,
            )
        elif armed["fold_armed"]:
            fold_latched += 1
            filled = apply_fold(
                bot,
                position,
                price,
                stamp,
                context.delta,
                funding,
                rule=rule,
                rules=rules,
                on_refusal=note_refusal,
                below_interval=context.below_interval,
            )
            if filled is not None and wires is not None:
                land_wire_credits(wires, bot.bot_id, position)
        if filled is not None:
            hunger = HungerCount()
            filled = replace(
                filled,
                htf_bias=str(htf_name or ""),
                target_usd_after=float(position.target_usd),
            )
            trades.append(filled)
            fees += filled.fee_usd
            if on_trade is not None:
                on_trade(filled)
        if emitter is not None:
            action = fill_action(filled)
            if filled is not None:
                emitter.trade_filled(filled, bot.exchange_id)
                emitter.bot_line(bot.bot_id, fill_line(filled), stamp)
                if filled.side == FOLD and bot.stack_mode:
                    emitter.bot_line(
                        bot.bot_id,
                        f"FOLD STACK NOT OPENED: the Simulator opens no Stack Tranche. "
                        f"The fold at ${filled.price:.8f} (size {filled.units:.6f}) "
                        f"stands.",
                        stamp,
                    )
            emitter.voting_snapshot(bot, summary, stamp, action, fill_side(filled))
            emitter.gate_decision(
                bot,
                context,
                armed,
                stamp,
                reading=reading,
                position=position,
                tick=ticks,
                trade_action=action,
                side=fill_side(filled),
            )
        spendable = walk_spendable_usd(position, funding, budget_usd)
        if filled is not None and spendable is not None:
            fitted = fit_fold_budget(
                {bot.bot_id: position},
                spendable,
                {bot.bot_id: float(bot.quote_to_usd or 1.0)},
                stamp / 1000.0,
            )
            for line in fitted.values():
                logger.info("%s: %s", bot.bot_id, line)
                if emitter is not None:
                    emitter.bot_line(bot.bot_id, line, stamp)
        zone_count = next_zone_count(
            zone_count, last_state, fill_sent_side(filled), state_zone_phase(last_state)
        )
        snapshot = stats_snapshot(
            bot,
            position,
            price,
            stamp,
            ticks,
            SNAPSHOT_FILL if filled is not None else SNAPSHOT_TICK,
            zone_count=zone_count,
            zone_state=last_state,
        )
        emit_stats(emitter, snapshot)
        pin_htf_bias(
            bot, stamp, htf_name, context, htf_detail, refused, filled is not None
        )
        if filled is not None:
            pin_stats_written(snapshot, len(trades), run_id)
        if on_tick is not None:
            on_tick(index + 1, len(candles), ticks)
    end_index = last_index if halted else len(candles) - 1
    end_price = float(candles[end_index].close)
    closing = stats_snapshot(
        bot,
        position,
        end_price,
        int(candles[end_index].timestamp),
        ticks,
        SNAPSHOT_END,
        state=STOPPED_STATE,
    )
    emit_stats(emitter, closing)
    pin_stats_written(closing, len(trades), run_id)
    if order_refusals and emitter is not None:
        emitter.bot_line(
            bot.bot_id, order_refusal_line(bot.bot_id, bot.symbol, order_refusals)
        )
    if wires is not None:
        wires.release_bot(bot.bot_id)
    return BotResult(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        tablet_key="",
        outcome=BACK_TESTED,
        order_refusals=dict(order_refusals),
        candles_read=end_index + 1,
        ticks=ticks,
        scrum_latched=scrum_latched,
        fold_latched=fold_latched,
        trades=tuple(trades),
        start_units=start_units,
        end_units=position.units,
        start_price=float(candles[MIN_CANDLES - 1].close),
        end_price=end_price,
        cash_usd=position.cash_usd,
        fees_usd=fees,
        first_ts_ms=int(candles[0].timestamp),
        last_ts_ms=int(candles[end_index].timestamp),
        unit_rule=rule,
        stopped=halted,
        end_target_usd=float(position.target_usd),
        stats=dict(closing.stats),
        target_path=tuple(dict(one) for one in position.target_path),
        htf={
            "phantoms_enabled": bool(bot.phantoms_enabled),
            "named": phantom_timeframes_for(bot, timeframe),
            "evaluated": [one.timeframe for one in tapes],
            "refused": dict(refused),
            "bias_counts": bias_counts,
        },
    )


def pin_htf_bias(
    bot: SimBot,
    stamp: int,
    htf_name: Optional[str],
    context: GateContext,
    detail: dict,
    refused: dict,
    on_fill: bool,
) -> None:
    """Emit ``HTF_BIAS_SIGNAL`` for one tick: the bias and the two block flags
    the gates read, each phantom's reading or refusal, against the timeframes
    the bot names; ``ok`` when every named timeframe was evaluated or refused
    by name. A fill's tick lands unthrottled; the rest once per
    ``HTF_BIAS_PIN_EVERY_S`` per bot."""
    phantoms = dict(detail.get("phantoms") or {})
    named = list(bot.phantom_timeframes or ()) or list(phantoms) + list(refused)
    covered = set(phantoms) | set(refused)
    pin_emit(
        HTF_BIAS_SIGNAL,
        actual={
            "bot": bot.bot_id,
            "candle": iso_stamp(stamp),
            "bias": htf_name,
            "blocks_scrum": bool(context.htf_blocks_scrum),
            "blocks_fold": bool(context.htf_blocks_fold),
            "eff_blocks_scrum": bool(context.eff_htf_blocks_scrum),
            "eff_blocks_fold": bool(context.eff_htf_blocks_fold),
            "phantoms": phantoms,
            "refused": dict(refused),
        },
        expected={"timeframes": named},
        ok=all(one in covered for one in named),
        context={"bot_id": bot.bot_id, "on_fill": bool(on_fill)},
        every=0.0 if on_fill else HTF_BIAS_PIN_EVERY_S,
        instance=bot.bot_id,
    )


def pin_stats_written(snapshot: BotStatsSnapshot, fills: int, run_id: str) -> None:
    """Emit ``STATS_WRITTEN_SIGNAL`` for ``snapshot``: the bot, the tick, the
    fills and the fields moved, against the fill count off the trades;
    ``ok`` when the snapshot's trade count equals it."""
    stats = snapshot.stats
    pin_emit(
        STATS_WRITTEN_SIGNAL,
        actual={
            "bot": snapshot.bot_id,
            "tick": snapshot.tick,
            "event": snapshot.event,
            "fills": int(stats.get("total_trades", 0)),
            "fields": {
                "current_price": stats.get("current_price"),
                "position_value": stats.get("position_value"),
                "unrealised_pnl": stats.get("unrealised_pnl"),
                "total_scrummed_usd": stats.get("total_scrummed_usd"),
                "total_folded_usd": stats.get("total_folded_usd"),
                "target_balance": snapshot.scrumming_state.get("target_balance"),
                "fold_tranches": len(
                    snapshot.scrumming_state.get("fold_tranches") or []
                ),
            },
        },
        expected={"fills": int(fills)},
        ok=int(stats.get("total_trades", 0)) == int(fills),
        context={"bot_id": snapshot.bot_id, "run_id": run_id, "state": snapshot.state},
    )


@dataclass(frozen=True)
class BackTestRun:
    """One pass of a run mode: its fleet, its tablets, what the tape produced,
    the ``funding`` its folds ran under and, for ``FUNDED_BY_TARGETS``, the
    ``budget_usd`` of ``run_budget_usd``."""

    exchange_id: str
    bots: tuple[SimBot, ...]
    results: tuple[BotResult, ...]
    missing: tuple[tuple[str, str], ...] = ()
    bot_outcomes: dict[str, int] = field(default_factory=dict)
    interval_ms: int = 0
    funding: str = FUNDED_BY_PROCEEDS
    budget_usd: Optional[float] = None
    #: The ``ParityReport`` ``run`` wrote for this pass; None until it has.
    report: Any = None
    #: True when ``stop`` ended the pass before every bot was walked to its end.
    stopped: bool = False
    #: The id every row of this pass carries in ``data.run_id``; empty when
    #: ``run`` was handed no bus.
    run_id: str = ""
    #: What ``RunEmitter.close`` answered: the rows emitted per topic and the
    #: ``EmitObserver`` reading; empty when ``run`` was handed no bus.
    emitted: dict = field(default_factory=dict)

    @property
    def ran(self) -> list[BotResult]:
        """Every result whose ``outcome`` reads ``BACK_TESTED``."""
        return [one for one in self.results if one.outcome == BACK_TESTED]

    @property
    def summary(self) -> dict:
        """The counts the Back Test pane reports."""
        ran = self.ran
        return {
            "bots": len(self.bots),
            "bots_run": len(ran),
            "candles_read": sum(one.candles_read for one in ran),
            "ticks": sum(one.ticks for one in ran),
            "scrum_latched": sum(one.scrum_latched for one in ran),
            "fold_latched": sum(one.fold_latched for one in ran),
            "scrum_trades": sum(one.scrum_trades for one in ran),
            "fold_trades": sum(one.fold_trades for one in ran),
            "fees_usd": sum(one.fees_usd for one in ran),
            "missing_tablets": len(self.missing),
            "uncited_rule": len(self.uncited),
            "files_walked": sum(len(one.tablet_files) for one in ran),
            "bars": sum(one.bars for one in ran),
            "evaluations_expected": sum(one.evaluations_expected for one in ran),
            "walk_seconds": sum(one.walk_seconds for one in ran),
            "seconds_per_thousand": seconds_per_thousand(
                sum(one.walk_seconds for one in ran), sum(one.ticks for one in ran)
            ),
        }

    @property
    def uncited(self) -> list[BotResult]:
        """Every result whose ``outcome`` reads ``UNCITED_RULE``."""
        return [one for one in self.results if one.outcome == UNCITED_RULE]

    @property
    def unreached(self) -> list[str]:
        """The bot ids the pass never reached: those with no result."""
        seen = {one.bot_id for one in self.results}
        return [one.bot_id for one in self.bots if one.bot_id not in seen]

    @property
    def stopped_line(self) -> str:
        """What the pass says when ``stopped``: the bots walked, the one cut
        short and the bots not reached; empty otherwise."""
        if not self.stopped:
            return ""
        missed = self.unreached
        cut = [one.bot_id for one in self.results if one.stopped]
        return (
            f"Stopped by the operator: {len(self.results)} of {len(self.bots)} "
            f"bots walked, {len(cut)} cut short at its last bar ticked; "
            f"{len(missed)} bot(s) not reached: "
            f"{', '.join(missed) if missed else 'none'}."
        )

    @property
    def lines(self) -> list[str]:
        """The stop line when ``stopped``, the fleet, the tape span, what
        latched and each bot refused for an uncited rule, in the pane's own
        order."""
        read = self.summary
        refused = [uncited_rule_line(one) for one in self.uncited]
        opening = [self.stopped_line] if self.stopped else []
        if not read["bots_run"]:
            return (
                opening
                + ["No bot reached a Stone Tablet with enough candles."]
                + refused
            )
        first = min(one.first_ts_ms for one in self.ran if one.first_ts_ms)
        last = max(one.last_ts_ms for one in self.ran if one.last_ts_ms)
        out = [
            f"{read['bots_run']} of {read['bots']} bots ran over "
            f"{read['candles_read']} tablet candles in {read['files_walked']} "
            "file(s).",
            f"{iso_stamp(first)} to {iso_stamp(last)}, "
            f"{read['ticks']} gate-chain evaluations.",
            RATE_LINE_FORMAT.format(
                evaluations=read["ticks"],
                expected=read["evaluations_expected"],
                seconds=read["walk_seconds"],
                per_thousand=read["seconds_per_thousand"],
            ),
            f"{read['scrum_latched']} scrum latches and "
            f"{read['fold_latched']} fold latches.",
            f"{read['scrum_trades']} scrum sells and {read['fold_trades']} "
            f"fold buys filled, ${read['fees_usd']:,.2f} in fees.",
        ]
        if self.missing:
            out.append(
                f"{len(self.missing)} tablet(s) missing: "
                + ", ".join(f"{asset} on {venue}" for asset, venue in self.missing)
            )
        return opening + out + refused


def adapter_for(exchange_id: str, connector: Any) -> Any:
    """The ``adapter_builder`` adapter of ``exchange_id`` over ``connector.venue``, None
    where none is offered."""
    from ..trading.stone_tablets.fetcher import adapter_builder

    build = adapter_builder(str(exchange_id))
    if build is None:
        return None
    return build(connector.venue(str(exchange_id)) if connector is not None else None)


def missing_pairs(
    bots: Sequence[SimBot], entries: Sequence[Any]
) -> list[tuple[str, str]]:
    """Each ``(asset, exchange_id)`` a bot names with no ``stored_entries`` row at its
    ``bot_timeframe``."""
    out: list[tuple[str, str]] = []
    for bot in bots:
        if not stored_entries(entries, bot.asset, bot.exchange_id, bot_timeframe(bot)):
            key = (bot.asset, bot.exchange_id)
            if key not in out:
                out.append(key)
    return sorted(out)


def run(
    bots: Sequence[SimBot],
    tablets: Any,
    exchange_id: str = "",
    funding: str = FUNDED_BY_PROCEEDS,
    on_trade: Optional[TradeSink] = None,
    stop: Optional[Callable[[], bool]] = None,
    bus: Any = None,
    progress: Optional[Callable[[str], None]] = None,
    wires: Any = None,
) -> BackTestRun:
    """Walk every bot over every bar of its whole tablet through
    ``_walk_fleet`` and write the pass through ``write_report`` onto
    ``BackTestRun.report``.

    ``funding``, ``on_trade``, ``stop``, ``progress`` and ``wires`` reach
    ``_walk_fleet`` unchanged; ``bus`` becomes the ``RunEmitter`` every row of
    the pass goes through, under ``new_run_id``; a ``_walk_fleet`` that raises
    reaches ``write_partial`` with the exception and re-raises.
    """
    from .parity_report import BACK_TEST, new_run_id, write_partial, write_report

    emitter = RunEmitter(bus, new_run_id(BACK_TEST), BACK_TEST)
    try:
        outcome = _walk_fleet(
            bots,
            tablets,
            exchange_id,
            funding,
            on_trade,
            stop,
            emitter,
            progress,
            wires,
        )
    except Exception as exc:
        emitter.close()
        write_partial(
            BACK_TEST,
            exc,
            bots=bots,
            exchange_id=exchange_id,
            tablets=tablets,
            funding=funding,
            run_id=emitter.run_id,
        )
        raise
    outcome = replace(outcome, run_id=emitter.run_id, emitted=emitter.close())
    return replace(outcome, report=write_report(BACK_TEST, outcome, tablets))


def _walk_bot(
    bot: SimBot,
    files: Sequence[Any],
    bars: Sequence[Sequence[float]],
    funding: str,
    rule: str,
    on_trade: Optional[TradeSink],
    stop: Optional[Callable[[], bool]],
    emitter: Optional[RunEmitter],
    say: Callable[[str], None],
    rules: Optional[MarketRules] = None,
    wires: Any = None,
    budget_usd: Optional[float] = None,
) -> BotResult:
    """``walk`` over every bar of ``bars`` for ``bot``, timed around the walk
    alone, with ``WALK_STARTED_LINE_FORMAT`` before it,
    ``WALK_PROGRESS_LINE_FORMAT`` every ``PROGRESS_EVERY_BARS`` bars and
    ``WALK_ENDED_LINE_FORMAT`` or ``stopped_at`` after it through ``say``, and
    ``BOT_WALKED_SIGNAL`` emitted once. ``wires`` and ``budget_usd`` reach
    ``walk`` unchanged."""
    from ..trading.indicators.types import candles_from_raw

    keys = tuple(tablet_key_of(one) for one in files)
    timeframe = bot_timeframe(bot)
    expected = evaluations_expected(len(bars))
    say(
        WALK_STARTED_LINE_FORMAT.format(
            bot_id=bot.bot_id,
            symbol=bot.symbol,
            timeframe=timeframe,
            exchange_id=bot.exchange_id,
            files=len(keys),
            bars=len(bars),
            evaluations=expected,
        )
    )
    filled: list[SimTrade] = []

    def took(trade: SimTrade) -> None:
        filled.append(trade)
        if on_trade is not None:
            on_trade(trade)

    started = time.perf_counter()

    def on_tick(bar: int, bar_count: int, ticks: int) -> None:
        if bar % PROGRESS_EVERY_BARS != 0 or bar >= bar_count:
            return
        say(
            WALK_PROGRESS_LINE_FORMAT.format(
                bot_id=bot.bot_id,
                bar=bar,
                bars=bar_count,
                evaluations=ticks,
                scrums=sum(1 for one in filled if one.side == SCRUM),
                folds=sum(1 for one in filled if one.side == FOLD),
                seconds=time.perf_counter() - started,
            )
        )

    walked = walk(
        bot,
        candles_from_raw(bars),
        funding=funding,
        rule=rule,
        rules=rules,
        on_trade=took,
        stop=stop,
        emitter=emitter,
        on_tick=on_tick,
        wires=wires,
        budget_usd=budget_usd,
    )
    seconds = time.perf_counter() - started
    result = replace(
        walked,
        tablet_key=", ".join(keys),
        tablet_files=keys,
        timeframe=timeframe,
        bars=len(bars),
        evaluations_expected=expected,
        walk_seconds=seconds,
    )
    if result.order_refusals:
        say(order_refusal_line(bot.bot_id, bot.symbol, result.order_refusals))
    if result.stopped:
        say(result.stopped_at)
    else:
        say(
            WALK_ENDED_LINE_FORMAT.format(
                bot_id=bot.bot_id,
                evaluations=result.ticks,
                bars=result.bars,
                files=len(keys),
                seconds=seconds,
                per_thousand=result.seconds_per_thousand,
                scrums=result.scrum_trades,
                folds=result.fold_trades,
            )
        )
    pin_emit(
        BOT_WALKED_SIGNAL,
        actual={
            "bot": bot.bot_id,
            "files": list(keys),
            "bars": result.bars,
            "evaluations": result.ticks,
            "fills": len(result.trades),
            "seconds": round(seconds, 3),
            "stopped": bool(result.stopped),
        },
        expected={"evaluations": expected, "stopped": False},
        ok=result.ticks == expected and not result.stopped,
        context={
            "symbol": bot.symbol,
            "timeframe": timeframe,
            "exchange_id": bot.exchange_id,
            "run_id": emitter.run_id if emitter is not None else "",
        },
    )
    return result


def _walk_fleet(
    bots: Sequence[SimBot],
    tablets: Any,
    exchange_id: str,
    funding: str,
    on_trade: Optional[TradeSink] = None,
    stop: Optional[Callable[[], bool]] = None,
    emitter: Optional[RunEmitter] = None,
    progress: Optional[Callable[[str], None]] = None,
    wires: Any = None,
) -> BackTestRun:
    """Walk every bot over every bar of every year file the store holds for
    its asset on its venue and report what the gates latched.

    A ``StoneTabletsRegistry`` on ``tablets.root()`` reads each bot's tape
    through ``bot_tape`` at the bot's own timeframe; ``funding`` of
    ``FUNDED_BY_TARGETS`` reads ``run_budget_usd`` once here and caps no fold;
    ``on_trade``, ``stop`` and ``emitter`` reach every ``walk`` and ``stop`` is
    read before each bot as well; ``progress`` is handed each bot's lines; a
    bot whose ``cited_rule_for`` answers no rule is ``UNCITED_RULE`` and a bot
    with no bar at its timeframe is ``NO_TABLET``, each named through
    ``emitter.bot_line`` and ``progress`` and walking nothing. ``wires`` reaches
    every ``_walk_bot`` unchanged, so one manager holds the whole fleet's
    ledgers for the pass.
    """
    budget = run_budget_usd(bots) if funding == FUNDED_BY_TARGETS else None

    def say(line: str) -> None:
        if progress is not None:
            progress(line)

    say(weighting_line())
    entries = tablets.entries()
    registry = StoneTabletsRegistry(tablets.root())
    outcomes: dict[str, int] = {name: 0 for name in BOT_OUTCOMES}
    results: list[BotResult] = []
    interval_ms = 0
    halted = False
    for bot in bots:
        if stop is not None and stop():
            halted = True
            break
        class_name, venue, rule = cited_rule_for(bot.asset, bot.exchange_id)
        if rule is None:
            outcomes[UNCITED_RULE] += 1
            results.append(
                BotResult(
                    bot_id=bot.bot_id,
                    symbol=bot.symbol,
                    tablet_key="",
                    outcome=UNCITED_RULE,
                    asset_class=class_name,
                    venue=venue,
                )
            )
            if emitter is not None:
                emitter.bot_line(bot.bot_id, uncited_rule_line(results[-1]))
            say(uncited_rule_line(results[-1]))
            continue
        files = stored_entries(entries, bot.asset, bot.exchange_id, bot_timeframe(bot))
        raw = bot_tape(registry, files, bot)
        if not raw:
            outcomes[NO_TABLET] += 1
            results.append(
                BotResult(
                    bot_id=bot.bot_id,
                    symbol=bot.symbol,
                    tablet_key="",
                    outcome=NO_TABLET,
                    asset_class=class_name,
                    venue=venue,
                    unit_rule=rule,
                    timeframe=bot_timeframe(bot),
                )
            )
            line = no_tablet_line(bot, bot_timeframe(bot))
            if emitter is not None:
                emitter.bot_line(bot.bot_id, line)
            say(line)
            continue
        if not interval_ms and len(raw) > 1:
            interval_ms = candle_interval_ms([int(one[0]) for one in raw])
        market = venue_rules_for(bot.asset, bot.exchange_id, bot.symbol)
        line = rule_source_line(bot.bot_id, bot.symbol, venue, market, rule)
        if emitter is not None:
            emitter.bot_line(bot.bot_id, line)
        say(line)
        # The last close is the price the variant's smallest order is measured at.
        line = variant_line(
            bot.bot_id,
            bot.symbol,
            market,
            raw[-1][4] if raw else None,
            class_name,
            venue,
            sim_scrum_excess_usd(bot),
            rate=quote_rate(bot.symbol, bot.quote_to_usd),
        )
        if emitter is not None:
            emitter.bot_line(bot.bot_id, line)
        say(line)
        walked = _walk_bot(
            bot,
            files,
            raw,
            funding,
            rule,
            on_trade,
            stop,
            emitter,
            say,
            market,
            wires,
            budget_usd=budget,
        )
        halted = halted or walked.stopped
        results.append(replace(walked, asset_class=class_name, venue=venue))
        outcomes[walked.outcome] += 1
    return BackTestRun(
        exchange_id=exchange_id,
        bots=tuple(bots),
        results=tuple(results),
        missing=tuple(missing_pairs(bots, entries)),
        bot_outcomes=outcomes,
        interval_ms=interval_ms,
        funding=funding,
        budget_usd=budget,
        stopped=halted,
    )


async def download_missing(
    pairs: Sequence[tuple[str, str]],
    connector: Any,
    since_ms: int,
    until_ms: Optional[int] = None,
    quote_currency: str = "USD",
    registry: Any = None,
    timeframe: str = NATIVE_TIMEFRAME,
) -> list[Any]:
    """Fill each ``(asset, exchange_id)`` in ``pairs`` at ``timeframe`` through
    ``GapFiller``.

    ``registry`` names the tablet root written into and a None ``connector``
    fills nothing.
    """
    from ..trading.stone_tablets.fetcher import GapFiller
    from ..trading.stone_tablets.registry import get_registry

    if connector is None:
        logger.warning("back_test: no connector, %d tablet(s) unfetched", len(pairs))
        return []
    store = registry if registry is not None else get_registry()
    until = int(until_ms if until_ms is not None else since_ms)
    reports: list[Any] = []
    for asset, exchange_id in pairs:
        adapter = adapter_for(exchange_id, connector)
        if adapter is None:
            logger.warning("back_test: no adapter for exchange %s", exchange_id)
            continue
        filler = GapFiller(store, adapter, quote_currency=quote_currency)
        reports.append(await filler.fill_asset(asset, int(since_ms), until, timeframe))
    return reports


__all__ = [
    "BACK_TESTED",
    "BELOW_ONE_UNIT",
    "BELOW_PARENT",
    "BOT_OUTCOMES",
    "BOT_WALKED_SIGNAL",
    "BackTestRun",
    "BotCost",
    "BotResult",
    "BotStatsSnapshot",
    "DEFAULT_TIMEFRAME",
    "DEFAULT_TRADING_FEE_PCT",
    "FOLD",
    "FUNDED_BY_PROCEEDS",
    "FUNDED_BY_TARGETS",
    "FUNDINGS",
    "FleetCost",
    "HTF_BIAS_PIN_EVERY_S",
    "HTF_BIAS_SIGNAL",
    "MIN_CANDLES",
    "NEW_ORIGIN",
    "NO_TABLET",
    "PHANTOMS_OFF",
    "PHANTOM_MIN_CANDLES",
    "PHANTOM_WINDOW_CANDLES",
    "PROGRESS_EVERY_BARS",
    "PhantomTape",
    "RATE_LINE_FORMAT",
    "RUNNING_STATE",
    "RUN_VWAP_KEY",
    "SCRUM",
    "SHORT_TABLET",
    "SNAPSHOT_END",
    "SNAPSHOT_FILL",
    "SNAPSHOT_START",
    "SNAPSHOT_TICK",
    "STATS_TOPIC",
    "STATS_WRITTEN_SIGNAL",
    "STOPPED_STATE",
    "StatsSink",
    "UNCITED_RULE",
    "UNROLLED",
    "WALK_ENDED_LINE_FORMAT",
    "WALK_PROGRESS_LINE_FORMAT",
    "WALK_SECONDS_PER_THOUSAND",
    "WALK_STARTED_LINE_FORMAT",
    "WALK_STOPPED_LINE_FORMAT",
    "WINDOW_CANDLES",
    "SimPosition",
    "SimTrade",
    "TradeSink",
    "apply_fold",
    "apply_scrum",
    "bb_reading",
    "book_vwap_fill",
    "bot_tape",
    "bot_timeframe",
    "cited_rule_for",
    "download_missing",
    "emit_stats",
    "evaluations_expected",
    "fee_usd",
    "fill_action",
    "fill_side",
    "fleet_cost",
    "fold_taper",
    "grow_target",
    "higher_tf_bias",
    "land_wire_credits",
    "latch",
    "missing_pairs",
    "stored_entries",
    "new_bot",
    "new_bots",
    "no_tablet_line",
    "opening_position",
    "order_refusal_line",
    "paid_thresholds",
    "phantom_tapes",
    "phantom_timeframes_for",
    "pin_htf_bias",
    "pin_stats_written",
    "reset_growth_cycle",
    "rolled_bars",
    "route_sale_profit",
    "rule_source_line",
    "run",
    "run_budget_usd",
    "seconds_per_thousand",
    "short_tablet_line",
    "signal_detail",
    "sim_fold_distance",
    "sim_scrum_excess_usd",
    "stats_snapshot",
    "ta_direction",
    "tape_delta",
    "tape_hunger",
    "tablet_key_of",
    "tape_context",
    "trend_reading",
    "uncited_rule_line",
    "variant_line",
    "venue_rules_for",
    "walk",
]
