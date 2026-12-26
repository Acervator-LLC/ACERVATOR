"""Each bot's scrum and fold chains replayed at every candle close with a ``Holding``, for ``validation.run`` and ``main``."""

from __future__ import annotations

import argparse
import bisect
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass, field, fields, replace
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from typing import Any, Callable, Literal, Optional, Sequence

from ..core.log_paths import resolve_log_root
from ..trading.gate_chain import (
    ADXTrendSuppressionGate,
    BandPaceGate,
    EfficiencyRatioRegimeGate,
    Gate,
    GateChain,
    GateContext,
    GateResult,
    IntervalGate,
    build_scrumming_fold_chain,
    build_scrumming_scrum_chain,
)
from ..trading.indicators.bb_proximity import band_zone_at, panel_band
from ..trading.indicators.types import (
    Candle,
    SignalDirection,
    VotingSummary,
    candles_from_raw,
)
from ..trading.otd_math import distance_settings, minimum_opposing_trade_distance_pct
from ..trading.scrumming.sizing import (
    delta_below_interval,
    scrumming_interval_usd,
    target_delta_usd,
)
from ..trading.scrumming.target_ramp import RAMP_FIRE, zone_ramp_mode
from ..trading.stone_tablets.storage import STONE_TABLETS_DIR
from ..trading.ta_engine import DEFAULT_WEIGHTS, VotingEngine, collate
from ..trading.trade_calculator import trade_line, trade_log_files
from .back_test import (
    DEFAULT_TIMEFRAME,
    FOLD,
    SCRUM,
    higher_tf_bias,
    phantom_tapes,
    phantom_timeframes_for,
    tape_context,
    tape_zone_read,
)
from ..trading.vote_floor import HungerCount, hunger_skew, next_hunger
from .fleet_source import LIVE_ORIGIN, SimBot
from .gate_log_source import TRADE_DIR_NAME, GateLogSource, parse_ts_ms
from .tablet_source import TabletSource
from .validation import (
    MIN_RERUN_CANDLES,
    RERUN_WINDOW_CANDLES,
    bb_reading,
    candle_interval_ms,
    snap_index,
    tablet_for,
)

SIDES = (SCRUM, FOLD)

#: Each chain on its own side, the interval and opposing distance passed: the TA report's read.
STOOD_DOWN = "stood down"
#: The holding re-zeroed at each recorded fill, the replay's verdicts moving nothing.
FOLLOWING = "following the record"
#: The holding re-zeroed at each fill the replay makes.
OWN_FILLS = "its own fills"
MODES = (STOOD_DOWN, FOLLOWING, OWN_FILLS)

#: The ``trade.log`` actions of a sale and a buy the chains fired.
AUTOMATIC_ACTIONS: dict[str, str] = {
    "SCRUM": SCRUM,
    "CARTRIDGE_SCRUM": SCRUM,
    "FOLD": FOLD,
    "CARTRIDGE_FOLD": FOLD,
}

#: Every action that sets ``ScrummingBot._last_trade_side``, automatic or manual.
OPENING_ACTIONS: dict[str, str] = {
    **AUTOMATIC_ACTIONS,
    "MANUAL_SCRUM": SCRUM,
    "MANUAL_FOLD": FOLD,
}

#: The ``trade.log`` sides, as the chain each one belongs to.
LOGGED_SIDES = {"SELL": SCRUM, "BUY": FOLD}

#: The ``IntervalGate`` name, which the fold side's below-interval exit also carries.
INTERVAL_HOLD = IntervalGate.name

#: The reads ``tab_replays`` takes off each tablet's end: one day of 5m candles.
TAB_REPLAY_READS = 288

#: A recorded trade's own candle and this many reads either side.
NEAR_READS = 1

#: The Target Delta a stood-down read takes on each side: its sign alone.
STOOD_DOWN_DELTA_USD = {SCRUM: 1.0, FOLD: -1.0}

#: Each verdict bit ``BotReplay.verdicts`` holds per read.
FIRED_BITS = {SCRUM: 1, FOLD: 2}

NO_READ = "no read"
FIRED_EARLIER = "fired this side earlier"
DELTA_OTHER_WAY = "Target Delta the other way"
UNDER_INTERVAL = "under the interval"
TRANCHE_BUY_BACK = "a Fold Tranche buy-back"
SMALLER_THAN_INTERVAL = "the recorded trade was under the interval"
OPPOSING_DISTANCE = "opposing trade distance"
INSIDE_CANDLE = "price inside the candle"

#: ``logged_fleet`` reads the interval off ``IntervalGate`` and below-interval exit texts.
INTERVAL_TEXT = re.compile(
    r"below_interval\(Δ%<([0-9.]+)|below-interval\([0-9.]+% of target < ([0-9.]+)%"
)

#: ``logged_fleet`` reads the opposing distance off ``HysteresisGate`` texts.
OPPOSING_TEXT = re.compile(r"pivot \$[0-9.]+ [+-] ([0-9.]+)%\)")

#: The gate classes both chains hold that read the market regime, not its direction.
REGIME_GATES = (ADXTrendSuppressionGate, EfficiencyRatioRegimeGate)

#: The suffix ``unreleased`` adds to a gate's name, a name no release rule passes.
UNRELEASED = " outside the zone release"

#: The four ``DEFAULT_WEIGHTS`` voters the TA report names as trend indicators.
TREND_READERS = ("vortex", "ichimoku", "adx", "supertrend")

#: More than half of ``TREND_READERS``.
TREND_MAJORITY = len(TREND_READERS) // 2 + 1

#: Ichimoku's ``price_vs_cloud`` detail as the side its trend points: above up, below down.
CLOUD_SIDES = {"above": 1, "below": -1}

#: The ``SignalDirection`` name that runs against each side's trade.
AGAINST = {SCRUM: SignalDirection.BULLISH.name, FOLD: SignalDirection.BEARISH.name}

#: The ``SignalDirection`` name each side's trade runs with.
WITH = {SCRUM: SignalDirection.BEARISH.name, FOLD: SignalDirection.BULLISH.name}

#: The ``HoldContext`` field ``trend_majority`` a ``ReadingHold`` reads.
TREND_MAJORITY_FIELD = "trend_majority"

#: The ``HoldContext`` field ``tide`` a ``ReadingHold`` reads.
TIDE_FIELD = "tide"

#: Each ``GateContext`` field name, which ``read_context`` copies into a ``HoldContext``.
CONTEXT_FIELDS = tuple(one.name for one in fields(GateContext))

#: The file ``LogManager.log_voting_panel_snapshot`` writes, one panel per fill.
VOTING_LOG_NAME = "voting.log"

#: A panel or a row this many milliseconds or nearer a fill belongs to that fill.
VOTE_PAIR_MS = 60_000

#: The first UTC day ``trade_readings`` reads.
READINGS_FROM = "2026-11-26"

#: The hour after a fill ``moved_further`` reads.
FURTHER_MS = 3_600_000

#: The classes ``reading_counts`` sorts a trade into, against its side.
READING_CLASSES = ("against", "with", "neither")


@dataclass
class Holding:
    """One bot's replayed ``units`` against ``target_usd``, and the opposing distance state ``ScrummingBot`` keeps."""

    units: float
    target_usd: float
    last_side: str = ""
    pivot_price: float = 0.0
    armed_scrum: bool = False
    armed_fold: bool = False
    ref_scrum: float = 0.0
    ref_fold: float = 0.0
    hunger: HungerCount = field(default_factory=HungerCount)

    def value_usd(self, price: float) -> float:
        """``units`` at ``price``."""
        return self.units * float(price)

    def arm(self, delta: float, price: float) -> None:
        """Arm or disarm each side as ``ScrummingBot._update_opposing_hysteresis_state`` does at ``delta``."""
        pivot = self.pivot_price if self.pivot_price > 0.0 else float(price)
        if self.last_side == SCRUM:
            if delta < 0 and not self.armed_fold:
                self.armed_fold, self.ref_fold = True, pivot
            elif delta >= 0:
                self.armed_fold, self.ref_fold = False, 0.0
            self.armed_scrum, self.ref_scrum = False, 0.0
        elif self.last_side == FOLD:
            if delta > 0 and not self.armed_scrum:
                self.armed_scrum, self.ref_scrum = True, pivot
            elif delta <= 0:
                self.armed_scrum, self.ref_scrum = False, 0.0
            self.armed_fold, self.ref_fold = False, 0.0
        else:
            self.armed_scrum = self.armed_fold = False
            self.ref_scrum = self.ref_fold = 0.0

    def opposing_fields(self, price: float, distance_pct: float) -> dict:
        """The six ``GateContext`` opposing distance fields at ``price``, as ``ScrummingBot.tick`` sets them."""
        share = float(distance_pct) / 100.0
        scrum_ok = not (self.armed_scrum and self.ref_scrum > 0) or (
            price >= self.ref_scrum * (1.0 + share)
        )
        fold_ok = not (self.armed_fold and self.ref_fold > 0) or (
            price <= self.ref_fold * (1.0 - share)
        )
        return {
            "hyst_ok_scrum_side": bool(scrum_ok),
            "hyst_ok_fold_side": bool(fold_ok),
            "hyst_armed_scrum_side": self.armed_scrum,
            "hyst_armed_fold_side": self.armed_fold,
            "hyst_ref_scrum_side": self.ref_scrum,
            "hyst_ref_fold_side": self.ref_fold,
        }

    def fill(self, side: str, price: float) -> None:
        """Re-zero ``units`` to ``target_usd`` at ``price``, the new pivot, with both sides disarmed."""
        self.units = self.target_usd / float(price)
        self.last_side, self.pivot_price = side, float(price)
        self.armed_scrum = self.armed_fold = False
        self.ref_scrum = self.ref_fold = 0.0
        self.hunger = HungerCount()


@dataclass(frozen=True)
class RecordedTrade:
    """One ``trade.log`` fill, with its panel's ``vote`` and ``band_width`` once ``voted_trade`` reads them."""

    bot_id: str
    symbol: str
    side: str
    ts_ms: int
    price: float
    units: float
    action: str
    usd: float = 0.0
    tranches_spent: int = 0
    vote: Optional[str] = None
    band_width: float = 0.0

    @property
    def automatic(self) -> bool:
        """True while ``action`` is one of ``AUTOMATIC_ACTIONS``."""
        return self.action in AUTOMATIC_ACTIONS

    @property
    def opens(self) -> bool:
        """True while ``action`` is one of ``OPENING_ACTIONS``, a fill that re-zeroes."""
        return self.action in OPENING_ACTIONS


@dataclass(frozen=True)
class Change:
    """One setting a replay moves: BB Tolerance as a percent or band share, weights, boost, deadband or chains."""

    name: str
    tolerance_pct: Optional[float] = None
    band_share: Optional[float] = None
    weights: Optional[dict] = None
    proximity_boost_pct: Optional[float] = None
    deadband: Optional[float] = None
    build_chains: Optional[Callable[[], dict]] = None
    moved_gates: tuple[tuple[str, str], ...] = ()

    @property
    def moves_context(self) -> bool:
        """True while a setting this change moves reaches each read's ``GateContext``."""
        settings = (
            self.tolerance_pct,
            self.band_share,
            self.weights,
            self.proximity_boost_pct,
            self.deadband,
        )
        return any(one is not None for one in settings)


@dataclass
class HoldContext(GateContext):
    """A ``GateContext`` carrying the ``trend_majority`` and ``tide`` each ``ReadingHold`` reads."""

    trend_majority: str = ""
    tide: str = ""


class ReadingHold(Gate):
    """Refuses its side while the ``HoldContext`` field ``reading`` names ``AGAINST`` that side."""

    def __init__(self, side: Literal["scrum", "fold"], reading: str) -> None:
        self.side = side
        self.reading = reading
        self.name = f"{reading}_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        held = getattr(ctx, self.reading, "") if isinstance(ctx, HoldContext) else ""
        if held != AGAINST[self.side]:
            return GateResult(passed=True)
        return GateResult(passed=False, blocker_message=f"{self.reading}={held}")


def reading_chains(reading: str) -> dict:
    """``shipped_chains`` with a ``ReadingHold`` on ``reading`` ending each side's chain."""
    scrum = [*build_scrumming_scrum_chain().gates, ReadingHold("scrum", reading)]
    fold = [*build_scrumming_fold_chain().gates, ReadingHold("fold", reading)]
    return {SCRUM: GateChain(scrum, "scrum"), FOLD: GateChain(fold, "fold")}


def reading_moved(reading: str) -> tuple[tuple[str, str], ...]:
    """The ``(side, name)`` of each ``ReadingHold`` that ``reading_chains`` adds for ``reading``."""
    return tuple((side, f"{reading}_{side}") for side in SIDES)


BASELINE = Change("Baseline")
NULL_CHANGE = Change("The same weights in a new mapping", weights=dict(DEFAULT_WEIGHTS))
CHANGES = (
    Change("BB Tolerance a quarter of the band width", band_share=0.25),
    Change("BB Tolerance a tenth of the band width", band_share=0.10),
    Change("BB Tolerance 0.5%", tolerance_pct=0.5),
    Change("BB Tolerance 1.5%", tolerance_pct=1.5),
    Change("All twelve weights at 0", weights=dict.fromkeys(DEFAULT_WEIGHTS, 0.0)),
    Change("BB Proximity boost 100%", proximity_boost_pct=100.0),
    Change("Vote deadband 0.20", deadband=0.20),
    Change(
        "The trend readers' majority holds a trade against it",
        build_chains=partial(reading_chains, TREND_MAJORITY_FIELD),
        moved_gates=reading_moved(TREND_MAJORITY_FIELD),
    ),
    Change(
        "The higher timeframe holds a trade against it",
        build_chains=partial(reading_chains, TIDE_FIELD),
        moved_gates=reading_moved(TIDE_FIELD),
    ),
)


def shipped_chains() -> dict:
    """The two chains ``ScrummingBot.tick`` builds, by side."""
    return {SCRUM: build_scrumming_scrum_chain(), FOLD: build_scrumming_fold_chain()}


def fold_regime_chains(regime: Sequence[Gate]) -> dict:
    """``shipped_chains`` with the fold chain's ``REGIME_GATES`` replaced by ``regime``."""
    fold = [
        one
        for one in build_scrumming_fold_chain().gates
        if not isinstance(one, REGIME_GATES)
    ]
    return {
        SCRUM: build_scrumming_scrum_chain(),
        FOLD: GateChain(fold + list(regime), "fold"),
    }


def unreleased(gate: Gate) -> Gate:
    """``gate`` renamed with ``UNRELEASED``, so neither release rule passes it."""
    gate.name = gate.name + UNRELEASED
    return gate


def without_fold_regime() -> dict:
    """``fold_regime_chains`` with no regime gate on the fold side."""
    return fold_regime_chains(())


def fold_regime_unreleased() -> dict:
    """``fold_regime_chains`` holding both fold regime gates ``unreleased``."""
    return fold_regime_chains(
        (
            unreleased(ADXTrendSuppressionGate(side="fold")),
            unreleased(EfficiencyRatioRegimeGate(side="fold")),
        )
    )


def reversed_chains() -> dict:
    """``shipped_chains`` with each chain's gates in reverse order."""
    return {
        SCRUM: GateChain(list(reversed(build_scrumming_scrum_chain().gates)), "scrum"),
        FOLD: GateChain(list(reversed(build_scrumming_fold_chain().gates)), "fold"),
    }


def scrum_band_pace() -> dict:
    """``shipped_chains`` with a ``BandPaceGate`` on the scrum side."""
    scrum = list(build_scrumming_scrum_chain().gates) + [BandPaceGate("scrum")]
    return {SCRUM: GateChain(scrum, "scrum"), FOLD: build_scrumming_fold_chain()}


FOLD_REGIME = tuple((FOLD, one.name) for one in REGIME_GATES)
TWIN_CHANGES = (
    Change(
        "Without the fold regime gates",
        build_chains=without_fold_regime,
        moved_gates=FOLD_REGIME,
    ),
    Change(
        "The shipped gates in reverse order, the null change",
        build_chains=reversed_chains,
    ),
    Change(
        "The fold regime gates outside the zone release",
        build_chains=fold_regime_unreleased,
        moved_gates=FOLD_REGIME
        + tuple((side, name + UNRELEASED) for side, name in FOLD_REGIME),
    ),
    Change(
        "Band pace on the scrum side",
        build_chains=scrum_band_pace,
        moved_gates=((SCRUM, BandPaceGate.name_for("scrum")),),
    ),
)


@dataclass
class DeadbandSummary(VotingSummary):
    """A ``VotingSummary`` whose ``consensus_direction`` reads ``net_score`` against ``deadband``."""

    deadband: float = 0.1

    @property
    def consensus_direction(self) -> Any:
        """``SignalDirection`` of ``net_score`` past ``deadband`` either way, else neutral."""
        if self.net_score > self.deadband:
            return SignalDirection.BULLISH
        if self.net_score < -self.deadband:
            return SignalDirection.BEARISH
        return SignalDirection.NEUTRAL


@dataclass(frozen=True)
class TapeRead:
    """One candle close a replay reads: its ``index``, ``summary``, ``reading``, ``htf`` bias and ``tide``."""

    index: int
    summary: Any
    reading: Any
    htf: Optional[str] = None
    tide: Optional[str] = None


@dataclass(frozen=True)
class ReplayFill:
    """One fill a replay makes: ``ts_ms``, ``side``, ``price`` and its ``distance`` from its band in band widths."""

    ts_ms: int
    side: str
    price: float
    distance: float


@dataclass(frozen=True)
class TradeCheck:
    """One recorded automatic trade beside the replay: ``hit`` within ``NEAR_READS``, else its ``cause`` and ``holds``."""

    trade: RecordedTrade
    hit: bool
    cause: str = ""
    holds: tuple[str, ...] = ()


@dataclass(frozen=True)
class TradeReading:
    """One automatic ``trade`` with the replay's ``tide``, the ``live_tide`` its row records, and ``further``."""

    trade: RecordedTrade
    tide: Optional[str]
    live_tide: Optional[str]
    further: Optional[bool]


@dataclass
class BotReplay:
    """One bot's replay under ``change`` in ``mode``: opening ``Holding``, verdicts, fills, holds and ``readings``."""

    bot_id: str
    symbol: str
    change: str
    mode: str
    target_usd: float = 0.0
    interval_usd: float = 0.0
    start_units: float = 0.0
    start_price: float = 0.0
    opening: Optional[RecordedTrade] = None
    stamps: list[int] = field(default_factory=list)
    verdicts: bytearray = field(default_factory=bytearray)
    holds: list[dict] = field(default_factory=list)
    fills: list[ReplayFill] = field(default_factory=list)
    checks: list[TradeCheck] = field(default_factory=list)
    alone: Counter = field(default_factory=Counter)
    refused: Counter = field(default_factory=Counter)
    alone_reads: dict = field(default_factory=dict)
    end_units: float = 0.0
    end_price: float = 0.0
    cash_usd: float = 0.0
    other_holds_changed: int = 0
    readings: list[TradeReading] = field(default_factory=list)

    def fired(self, side: str) -> int:
        """How many reads fired ``side``."""
        bit = FIRED_BITS[side]
        return sum(1 for one in self.verdicts if one & bit)

    def hits(self, side: str) -> tuple[int, int]:
        """``(hits, recorded)`` over the ``checks`` of ``side``."""
        held = [one for one in self.checks if one.trade.side == side]
        return sum(1 for one in held if one.hit), len(held)


def side_of(delta: float) -> str:
    """``SCRUM`` above target, ``FOLD`` below it, empty at it."""
    if delta > 0:
        return SCRUM
    return FOLD if delta < 0 else ""


def changed_summary(summary: Any, change: Change) -> Any:
    """``summary`` re-tallied through ``collate`` at ``change.weights``, read at ``change.deadband``."""
    if summary is None or (change.weights is None and change.deadband is None):
        return summary
    signals = list(summary.signals)
    if change.weights is not None:
        signals = [
            replace(one, weight=float(change.weights.get(one.indicator, one.weight)))
            for one in signals
        ]
    tally = collate(signals)
    if change.deadband is None:
        return tally
    held = {one.name: getattr(tally, one.name) for one in fields(VotingSummary)}
    return DeadbandSummary(**held, deadband=float(change.deadband))


def changed_bot(bot: SimBot, change: Change, summary: Any) -> SimBot:
    """``bot`` at ``change``'s BB Tolerance, a band share read off ``panel_band``, or its BB Proximity boost."""
    if change.tolerance_pct is not None:
        return replace(bot, bb_tolerance_pct=float(change.tolerance_pct))
    if change.band_share is not None:
        band = panel_band(summary.signals) if summary is not None else None
        if band is None:
            return bot
        reach = change.band_share * (band.upper - band.lower) / band.close * 100.0
        return replace(bot, bb_tolerance_pct=reach)
    if change.proximity_boost_pct is not None:
        return replace(bot, proximity_boost_pct=float(change.proximity_boost_pct))
    return bot


def band_distance(summary: Any, side: str, price: float) -> float:
    """``price`` from ``side``'s band in band widths, past the band negative; NaN without ``panel_band``."""
    band = panel_band(summary.signals) if summary is not None else None
    if band is None:
        return math.nan
    gap = band.upper - price if side == SCRUM else price - band.lower
    return gap / (band.upper - band.lower)


def signal_parts(one: Any) -> tuple[str, Any, Any, bool]:
    """``one``'s indicator, direction, details and abstained flag, from a ``Signal`` or its ``asdict`` form."""
    if isinstance(one, dict):
        return (
            str(one.get("indicator") or ""),
            one.get("direction"),
            one.get("details") or {},
            bool(one.get("abstained")),
        )
    return (str(one.indicator), one.direction, one.details or {}, bool(one.abstained))


def trend_side(indicator: str, direction: Any, details: Any) -> int:
    """1 where ``indicator`` reads its trend up, -1 down, else 0; Ichimoku through ``CLOUD_SIDES``."""
    if indicator == "ichimoku":
        cloud = details.get("price_vs_cloud") if isinstance(details, dict) else None
        return CLOUD_SIDES.get(str(cloud), 0)
    if isinstance(direction, SignalDirection):
        direction = direction.value
    if isinstance(direction, str):
        named = SignalDirection.__members__.get(direction)
        direction = named.value if named is not None else 0
    if type(direction) is not int:
        return 0
    return 1 if direction > 0 else -1 if direction < 0 else 0


def trend_majority(signals: Sequence[Any]) -> str:
    """``BULLISH`` or ``BEARISH`` where ``TREND_MAJORITY`` of ``TREND_READERS`` in ``signals`` agree, else empty."""
    sides = [
        trend_side(indicator, direction, details)
        for indicator, direction, details, abstained in map(signal_parts, signals)
        if indicator in TREND_READERS and not abstained
    ]
    if sides.count(1) >= TREND_MAJORITY:
        return SignalDirection.BULLISH.name
    if sides.count(-1) >= TREND_MAJORITY:
        return SignalDirection.BEARISH.name
    return ""


def read_context(
    bot: SimBot,
    holding: Holding,
    window: Sequence[Candle],
    read: TapeRead,
    summary: Any,
    opposing: dict,
    hunger: float = 0.0,
) -> GateContext:
    """``tape_context`` at ``holding`` as a ``HoldContext``, with fire, open, ``opposing`` and readings."""
    zone = tape_zone_read(bot, holding, window, summary)
    context = tape_context(
        bot,
        holding,
        window,
        read.reading,
        summary,
        read.htf,
        zone=zone,
        hunger=hunger,
    )
    in_zone = context.bb_upper_zone or context.bb_lower_zone
    held = replace(
        context,
        target_fires=zone_ramp_mode(in_zone, False) == RAMP_FIRE,
        candle_open=float(window[-1].open),
        **opposing,
    )
    return HoldContext(
        **{name: getattr(held, name) for name in CONTEXT_FIELDS},
        trend_majority=trend_majority(summary.signals if summary is not None else ()),
        tide=read.tide or "",
    )


def shared_context(
    shared: Optional[dict], key: tuple, build: Callable[[], GateContext]
) -> GateContext:
    """``build()``, kept in ``shared`` under ``key`` for the next change that reads the same context."""
    if shared is None:
        return build()
    if key not in shared:
        shared[key] = build()
    return shared[key]


def tape_reads(
    bot: SimBot,
    candles: Sequence[Candle],
    rows: Sequence[Sequence[float]],
    start_ms: float,
    end_ms: float,
    weights: dict,
    tide: bool = False,
) -> list[TapeRead]:
    """One ``TapeRead`` per candle stamped from ``start_ms`` up to ``end_ms``, voted in order with ``ChartTurns`` seeded."""
    from ..trading.candle_feed import READ_CANDLES, history_candles
    from ..trading.indicators.zscore import ChartTurns, ZScoreIndicator

    timeframe = bot.ta_timeframe or DEFAULT_TIMEFRAME
    first = next(
        (at for at, one in enumerate(candles) if one.timestamp >= start_ms),
        len(candles),
    )
    first = max(first, MIN_RERUN_CANDLES - 1)
    turns = ChartTurns()
    if first > 0:
        ZScoreIndicator().compute(history_candles(rows[:first]), timeframe, turns)
    engine = VotingEngine(weights=dict(weights))
    phantom_engine = VotingEngine(weights=dict(weights))
    tide_engine = VotingEngine(weights=dict(weights))
    tapes, _refused = phantom_tapes(bot, rows, timeframe)
    tide_tapes = (
        phantom_tapes(replace(bot, phantoms_enabled=True), rows, timeframe)[0]
        if tide
        else []
    )
    reads: list[TapeRead] = []
    for index in range(first, len(candles)):
        if candles[index].timestamp >= end_ms:
            break
        window = list(candles[max(0, index + 1 - RERUN_WINDOW_CANDLES) : index + 1])
        summary = engine.compute_all(
            window,
            timeframe,
            symbol=bot.symbol,
            history=list(candles[max(0, index + 1 - READ_CANDLES) : index + 1]),
            turns=turns,
        )
        htf = higher_tf_bias(tapes, index, phantom_engine)[0] if tapes else None
        tide_name = (
            higher_tf_bias(tide_tapes, index, tide_engine)[0] if tide_tapes else None
        )
        reads.append(TapeRead(index, summary, bb_reading(window, bot), htf, tide_name))
    return reads


def bot_trades(bot: SimBot, trades: Sequence[RecordedTrade]) -> list[RecordedTrade]:
    """``trades`` of ``bot``: by ``bot_id`` for a ``LIVE_ORIGIN`` bot, else by ``symbol``, oldest first."""
    if bot.origin == LIVE_ORIGIN:
        held = [one for one in trades if one.bot_id == bot.bot_id]
    else:
        held = [one for one in trades if one.symbol == bot.symbol]
    return sorted(held, key=lambda one: one.ts_ms)


def opening_trade(
    bot: SimBot, trades: Sequence[RecordedTrade], start_ms: float
) -> Optional[RecordedTrade]:
    """The newest of ``bot``'s ``OPENING_ACTIONS`` fills before ``start_ms``."""
    held = [
        one for one in bot_trades(bot, trades) if one.ts_ms < start_ms and one.opens
    ]
    return held[-1] if held else None


def opening_holding(
    bot: SimBot, price: float, opening: Optional[RecordedTrade]
) -> Holding:
    """A ``Holding`` worth ``bot.target_usd`` at ``price``, pivoted on ``opening``'s side and price."""
    target = float(bot.target_usd or 0.0)
    held = Holding(units=target / float(price), target_usd=target)
    if opening is not None:
        held.last_side, held.pivot_price = opening.side, float(opening.price)
    return held


def follow_record(
    holding: Holding, record: Sequence[RecordedTrade], upto_ms: int, cursor: int
) -> int:
    """Apply each ``record`` fill from ``cursor`` stamped before ``upto_ms``, an opening one by ``Holding.fill``; answers the next cursor."""
    while cursor < len(record) and record[cursor].ts_ms < upto_ms:
        one = record[cursor]
        if one.opens:
            holding.fill(one.side, one.price)
        else:
            holding.units += one.units if one.side == FOLD else -one.units
            holding.hunger = HungerCount()
        cursor += 1
    return cursor


def replay_bot(
    bot: SimBot,
    candles: Sequence[Candle],
    reads: Sequence[TapeRead],
    record: Sequence[RecordedTrade],
    change: Change = BASELINE,
    mode: str = OWN_FILLS,
    keep_holds: bool = True,
    shared: Optional[dict] = None,
) -> BotReplay:
    """``bot`` over ``reads`` under ``change`` in ``mode``, its holding opened by ``opening_holding`` at the first read."""
    result = BotReplay(bot.bot_id, bot.symbol, change.name, mode)
    if not reads or not float(bot.target_usd or 0.0) > 0.0:
        return result
    first_ms = float(candles[reads[0].index].timestamp)
    opening = opening_trade(bot, record, first_ms)
    start_price = float(candles[reads[0].index].close)
    holding = opening_holding(bot, start_price, opening)
    result.target_usd, result.opening = holding.target_usd, opening
    result.start_units, result.start_price = holding.units, start_price
    result.interval_usd = scrumming_interval_usd(
        holding.target_usd, float(bot.scrumming_interval_pct)
    )
    figures = (distance_settings(bot).rezero_pct(), result.interval_usd, keep_holds)
    chains = (change.build_chains or shipped_chains)()
    record = [one for one in record if one.ts_ms >= first_ms]
    cursor = 0
    for read in reads:
        window = candles[max(0, read.index + 1 - RERUN_WINDOW_CANDLES) : read.index + 1]
        stamp = int(window[-1].timestamp)
        if mode == FOLLOWING:
            cursor = follow_record(holding, record, stamp, cursor)
        summary = changed_summary(read.summary, change)
        held_bot = changed_bot(bot, change, summary)
        units_before = holding.units
        if mode == STOOD_DOWN:
            verdict, holds = stood_down_read(
                held_bot, holding, window, read, summary, chains, shared
            )
        else:
            verdict, holds = holding_read(
                held_bot, holding, window, read, summary, chains, figures, mode, shared
            )
        result.stamps.append(stamp)
        result.verdicts.append(verdict)
        if keep_holds:
            result.holds.append(holds)
            note_alone(result, holds, stamp)
        if mode == OWN_FILLS and verdict:
            side = SCRUM if verdict & FIRED_BITS[SCRUM] else FOLD
            price = float(window[-1].close)
            result.cash_usd += (units_before - holding.units) * price
            result.fills.append(
                ReplayFill(stamp, side, price, band_distance(summary, side, price))
            )
    result.end_units = holding.units
    result.end_price = float(candles[reads[-1].index].close)
    return result


def stood_down_read(
    bot: SimBot,
    holding: Holding,
    window: Sequence[Candle],
    read: TapeRead,
    summary: Any,
    chains: dict,
    shared: Optional[dict] = None,
) -> tuple[int, dict]:
    """Each chain at ``STOOD_DOWN_DELTA_USD``, past the interval and the opposing distance."""
    price = float(window[-1].close)
    verdict = 0
    holds: dict = {}
    for side, chain in chains.items():
        at_delta = Holding(
            units=(holding.target_usd + STOOD_DOWN_DELTA_USD[side]) / price,
            target_usd=holding.target_usd,
        )
        built = shared_context(
            shared,
            (read.index, side, STOOD_DOWN),
            partial(read_context, bot, at_delta, window, read, summary, {}),
        )
        context = replace(
            built,
            below_interval=False,
            hyst_ok_scrum_side=True,
            hyst_ok_fold_side=True,
        )
        outcome = chain.evaluate(context)
        holds[side] = tuple(name for name, _message in outcome.blocked)
        if outcome.should_fire:
            verdict |= FIRED_BITS[side]
    return verdict, holds


def holding_read(
    bot: SimBot,
    holding: Holding,
    window: Sequence[Candle],
    read: TapeRead,
    summary: Any,
    chains: dict,
    figures: tuple[float, float, bool],
    mode: str,
    shared: Optional[dict] = None,
) -> tuple[int, dict]:
    """The Target Delta's own chain at ``holding``; below the interval neither side fires, and ``OWN_FILLS`` re-zeroes on a fire."""
    distance_pct, interval_usd, keep_holds = figures
    price = float(window[-1].close)
    delta = target_delta_usd(holding.value_usd(price), holding.target_usd)
    holding.arm(delta, price)
    side = side_of(delta)
    below = delta_below_interval(delta, interval_usd)
    opposing = holding.opposing_fields(price, distance_pct)
    clear = opposing["hyst_ok_scrum_side" if delta > 0 else "hyst_ok_fold_side"]
    holding.hunger = next_hunger(
        holding.hunger,
        window,
        delta,
        price,
        read.reading,
        distance_clear=clear and not below,
        target_usd=holding.target_usd,
    )
    if not side or (below and not keep_holds):
        return 0, {}
    hunger = hunger_skew(bot, holding.hunger.candles)
    context = shared_context(
        shared,
        (read.index, side, holding.units, hunger, *opposing.values()),
        partial(read_context, bot, holding, window, read, summary, opposing, hunger),
    )
    outcome = chains[side].evaluate(context)
    names = tuple(name for name, _message in outcome.blocked)
    if below and INTERVAL_HOLD not in names:
        names += (INTERVAL_HOLD,)
    if below or not outcome.should_fire:
        return 0, {side: names}
    if mode == OWN_FILLS:
        holding.fill(side, price)
    return FIRED_BITS[side], {side: ()}


def note_alone(result: BotReplay, holds: dict, ts_ms: int) -> None:
    """Count each hold in ``holds`` under ``refused``, and a lone hold under ``alone`` with its read."""
    for side, names in holds.items():
        for name in names:
            result.refused[(name, side)] += 1
        if len(names) == 1:
            result.alone[(names[0], side)] += 1
            result.alone_reads.setdefault(f"{names[0]}|{side}", []).append(ts_ms)


def other_holds_changed(
    one: BotReplay, base: BotReplay, moved: Sequence[tuple[str, str]]
) -> int:
    """The reads where a hold outside ``moved``, each ``(side, name)``, differs between ``one`` and ``base``."""

    def kept(holds: dict) -> dict:
        return {
            side: frozenset(name for name in names if (side, name) not in moved)
            for side, names in holds.items()
        }

    return sum(
        1
        for mine, theirs in zip(one.holds, base.holds, strict=False)
        if kept(mine) != kept(theirs)
    )


def checks_for(
    replay: BotReplay,
    bot: SimBot,
    trades: Sequence[RecordedTrade],
    candles: Sequence[Candle],
    reads: Sequence[TapeRead],
) -> list[TradeCheck]:
    """Each automatic trade of ``bot`` inside ``replay``'s reads: a hit, or a miss ``miss_check`` traces where ``replay.holds`` is kept."""
    if not replay.stamps:
        return []
    interval_ms = candle_interval_ms(replay.stamps)
    start, end = replay.stamps[0], replay.stamps[-1] + interval_ms
    found: list[TradeCheck] = []
    previous_ms = 0
    for trade in bot_trades(bot, trades):
        if trade.automatic and start <= trade.ts_ms < end:
            found.append(trade_check(replay, bot, trade, previous_ms, candles, reads))
        if trade.opens:
            previous_ms = trade.ts_ms
    return found


def trade_check(
    replay: BotReplay,
    bot: SimBot,
    trade: RecordedTrade,
    previous_ms: int,
    candles: Sequence[Candle],
    reads: Sequence[TapeRead],
) -> TradeCheck:
    """``trade`` against ``replay``: a hit where its side fired within ``NEAR_READS`` of the trade's candle."""
    at, outcome = snap_index(
        replay.stamps, trade.ts_ms, candle_interval_ms(replay.stamps)
    )
    if at < 0:
        return TradeCheck(trade, False, f"{NO_READ}: {outcome}")
    bit = FIRED_BITS[trade.side]
    near = range(
        max(0, at - NEAR_READS), min(len(replay.verdicts), at + NEAR_READS + 1)
    )
    if any(replay.verdicts[one] & bit for one in near):
        return TradeCheck(trade, True)
    if at >= len(replay.holds):
        return TradeCheck(trade, False)
    return miss_check(replay, bot, trade, (at, previous_ms), candles, reads)


def miss_cause(
    replay: BotReplay,
    trade: RecordedTrade,
    at: int,
    previous_ms: int,
    inside: bool,
) -> tuple[str, tuple[str, ...]]:
    """The cause the replay names for missing ``trade`` at read ``at``, and the holds there."""
    holds = replay.holds[at]
    names = tuple(holds.get(trade.side, ()))
    bit = FIRED_BITS[trade.side]
    early = [
        one
        for one, stamp in enumerate(replay.stamps[: max(0, at - NEAR_READS)])
        if stamp > previous_ms and replay.verdicts[one] & bit
    ]
    if early and replay.mode != STOOD_DOWN:
        return FIRED_EARLIER, names
    if replay.mode != STOOD_DOWN and trade.side not in holds:
        return DELTA_OTHER_WAY, tuple(n for held in holds.values() for n in held)
    if INTERVAL_HOLD in names and trade.tranches_spent:
        return TRANCHE_BUY_BACK, names
    if INTERVAL_HOLD in names and trade.usd < replay.interval_usd:
        return SMALLER_THAN_INTERVAL, names
    if INTERVAL_HOLD in names:
        return UNDER_INTERVAL, names
    if any(one.startswith("hysteresis") for one in names):
        return OPPOSING_DISTANCE, names
    if inside and any(one.startswith("bb_proximity") for one in names):
        return INSIDE_CANDLE, names
    return ", ".join(names), names


def miss_check(
    replay: BotReplay,
    bot: SimBot,
    trade: RecordedTrade,
    place: tuple[int, int],
    candles: Sequence[Candle],
    reads: Sequence[TapeRead],
) -> TradeCheck:
    """A missed ``trade`` at ``place``, read ``at`` after ``previous_ms``: ``miss_cause``, ``band_zone_at`` read at the trade's price."""
    at, previous_ms = place
    summary = reads[at].summary
    band = panel_band(summary.signals) if summary is not None else None
    delta = STOOD_DOWN_DELTA_USD[trade.side]
    tolerance = float(bot.bb_tolerance_pct)
    at_trade = band_zone_at(band, trade.price, delta, tolerance)
    close = float(candles[reads[at].index].close)
    at_close = band_zone_at(band, close, delta, tolerance)
    inside = any(at_trade) and not any(at_close)
    cause, holds = miss_cause(replay, trade, at, previous_ms, inside)
    return TradeCheck(trade, False, cause, holds)


def recorded_trades(log_root: Path) -> list[RecordedTrade]:
    """Every ``trade.log`` fill under ``log_root`` with a ``LOGGED_SIDES`` side, oldest first."""
    found: list[RecordedTrade] = []
    for path in trade_log_files(Path(log_root) / TRADE_DIR_NAME):
        with open(path, encoding="utf-8", errors="replace") as handle:
            for text in handle:
                try:
                    line = trade_line(json.loads(text))
                except ValueError:
                    continue
                if line is None or line.side not in LOGGED_SIDES:
                    continue
                found.append(
                    RecordedTrade(
                        bot_id=line.bot_id,
                        symbol=line.symbol,
                        side=LOGGED_SIDES[line.side],
                        ts_ms=int(line.epoch * 1000),
                        price=float(line.price),
                        units=float(line.amount),
                        action=line.action,
                        usd=float(line.usd or 0.0),
                        tranches_spent=len(line.ids.spent),
                    )
                )
    return sorted(found, key=lambda one: one.ts_ms)


def finite_number(value: Any) -> Optional[float]:
    """``value`` as a float when it is a finite ``int`` or ``float``, else None."""
    if type(value) not in (int, float) or not math.isfinite(value):
        return None
    return float(value)


def panel_width(signals: Sequence[Any]) -> float:
    """The ``bollinger_bands`` upper less lower in ``signals``, or 0.0 without two finite numbers."""
    for one in signals:
        indicator, _direction, details, _abstained = signal_parts(one)
        if indicator != "bollinger_bands" or not isinstance(details, dict):
            continue
        upper = finite_number(details.get("upper"))
        lower = finite_number(details.get("lower"))
        if upper is not None and lower is not None:
            return upper - lower
    return 0.0


def voting_entry(text: str) -> Optional[tuple[tuple[str, str], int, list]]:
    """One ``VOTING_LOG_NAME`` line as its bot and side, stamp and signals, or None off an automatic fill."""
    try:
        entry = json.loads(text)
    except ValueError:
        return None
    data = entry.get("data") if isinstance(entry, dict) else None
    if not isinstance(data, dict):
        return None
    if str(data.get("trade_action") or "") not in AUTOMATIC_ACTIONS:
        return None
    side = LOGGED_SIDES.get(str(data.get("side") or ""))
    panel = data.get("panel")
    stamp = parse_ts_ms(str(entry.get("timestamp") or ""))
    if side is None or not isinstance(panel, dict) or stamp <= 0:
        return None
    key = (str(entry.get("bot_id") or ""), side)
    return key, stamp, list(panel.get("signals") or [])


def voting_panels(log_root: Path) -> dict[tuple[str, str], tuple[list[int], list]]:
    """Each automatic fill's signals in ``VOTING_LOG_NAME`` and its numbered copies, by bot and side, oldest first."""
    trade_dir = Path(log_root) / TRADE_DIR_NAME
    paths = [trade_dir / VOTING_LOG_NAME] + [
        one
        for one in trade_dir.glob(f"{VOTING_LOG_NAME}.*")
        if one.suffix.lstrip(".").isdigit()
    ]
    found: dict[tuple[str, str], list[tuple[int, list]]] = {}
    for path in paths:
        if not path.is_file():
            continue
        with open(path, encoding="utf-8", errors="replace") as handle:
            for text in handle:
                entry = voting_entry(text)
                if entry is not None:
                    key, stamp, signals = entry
                    found.setdefault(key, []).append((stamp, signals))
    ordered: dict[tuple[str, str], tuple[list[int], list]] = {}
    for key, held in found.items():
        held.sort(key=lambda one: one[0])
        ordered[key] = ([one[0] for one in held], [one[1] for one in held])
    return ordered


def nearest_within(stamps: Sequence[int], ts_ms: int) -> int:
    """The index of the sorted ``stamps`` entry nearest ``ts_ms`` within ``VOTE_PAIR_MS``, else -1."""
    at = bisect.bisect_left(stamps, ts_ms)
    near = [
        one
        for one in (at - 1, at)
        if 0 <= one < len(stamps) and abs(stamps[one] - ts_ms) <= VOTE_PAIR_MS
    ]
    return min(near, key=lambda one: abs(stamps[one] - ts_ms)) if near else -1


def voted_trade(trade: RecordedTrade, panels: dict) -> RecordedTrade:
    """``trade`` with the ``trend_majority`` and ``panel_width`` of its ``voting_panels`` entry, else unchanged."""
    stamps, signals = panels.get((trade.bot_id, trade.side), ([], []))
    at = nearest_within(stamps, trade.ts_ms)
    if at < 0:
        return trade
    return replace(
        trade, vote=trend_majority(signals[at]), band_width=panel_width(signals[at])
    )


def voted_trades(trades: Sequence[RecordedTrade], panels: dict) -> list[RecordedTrade]:
    """Each of ``trades``, an automatic one through ``voted_trade``."""
    return [voted_trade(one, panels) if one.automatic else one for one in trades]


def recorded_biases(gates: GateLogSource) -> dict[str, tuple[list[int], list[str]]]:
    """Each bot's ``GateLogSource`` row stamps beside the ``htf_bias_dir`` each records, empty for none."""
    found: dict[str, list[tuple[int, str]]] = {}
    for row in gates.rows(validate=False):
        if "htf_bias_dir" in row.scrum_fixture:
            bias = str(row.scrum_fixture.get("htf_bias_dir") or "")
            found.setdefault(row.bot_id, []).append((row.ts_ms, bias))
    ordered: dict[str, tuple[list[int], list[str]]] = {}
    for bot_id, held in found.items():
        held.sort(key=lambda one: one[0])
        ordered[bot_id] = ([one[0] for one in held], [one[1] for one in held])
    return ordered


def nearest_bias(biases: dict, trade: RecordedTrade) -> Optional[str]:
    """The ``recorded_biases`` entry of ``trade``'s bot nearest its fill within ``VOTE_PAIR_MS``, else None."""
    stamps, held = biases.get(trade.bot_id, ([], []))
    at = nearest_within(stamps, trade.ts_ms)
    return held[at] if at >= 0 else None


def tide_before(
    reads: Sequence[TapeRead], stamps: Sequence[int], interval_ms: int, ts_ms: int
) -> Optional[str]:
    """The ``tide`` of the last of ``reads`` whose candle closed at or before ``ts_ms``."""
    at = bisect.bisect_right(stamps, ts_ms - interval_ms) - 1
    return reads[at].tide if at >= 0 else None


def moved_further(
    candles: Sequence[Candle], closes: Sequence[int], trade: RecordedTrade
) -> Optional[bool]:
    """Whether a close within ``FURTHER_MS`` of ``trade`` passed its price by ``band_width`` against it; None unread."""
    if not trade.band_width > 0.0 or not closes:
        return None
    if closes[-1] < trade.ts_ms + FURTHER_MS:
        return None
    first = bisect.bisect_right(closes, trade.ts_ms)
    last = bisect.bisect_right(closes, trade.ts_ms + FURTHER_MS)
    window = [float(one.close) for one in candles[first:last]]
    if trade.side == FOLD:
        return any(close <= trade.price - trade.band_width for close in window)
    return any(close >= trade.price + trade.band_width for close in window)


def trade_readings(
    bot: SimBot,
    trades: Sequence[RecordedTrade],
    candles: Sequence[Candle],
    reads: Sequence[TapeRead],
    biases: dict,
) -> list[TradeReading]:
    """Each automatic trade of ``bot`` inside ``reads`` from ``READINGS_FROM``, as a ``TradeReading``."""
    if not reads:
        return []
    stamps = [int(candles[one.index].timestamp) for one in reads]
    interval_ms = candle_interval_ms(stamps)
    start = max(stamps[0], day_ms(READINGS_FROM))
    end = stamps[-1] + interval_ms
    closes = [int(one.timestamp) + interval_ms for one in candles]
    return [
        TradeReading(
            one,
            tide_before(reads, stamps, interval_ms, one.ts_ms),
            nearest_bias(biases, one),
            moved_further(candles, closes, one),
        )
        for one in bot_trades(bot, trades)
        if one.automatic and start <= one.ts_ms < end
    ]


def reading_counts(
    readings: Sequence[TradeReading], values: Sequence[Optional[str]], side: str
) -> dict[str, Any]:
    """Each class of ``READING_CLASSES`` for ``side``: trades, those ``further``, those unread; and those with no value."""
    counts: dict[str, Any] = {
        name: {"trades": 0, "further": 0, "unread": 0} for name in READING_CLASSES
    }
    counts["no_reading"] = 0
    for one, value in zip(readings, values, strict=True):
        if value is None:
            counts["no_reading"] += 1
            continue
        if value == AGAINST[side]:
            name = "against"
        elif value == WITH[side]:
            name = "with"
        else:
            name = "neither"
        counts[name]["trades"] += 1
        if one.further is None:
            counts[name]["unread"] += 1
        elif one.further:
            counts[name]["further"] += 1
    return counts


def live_agreement(readings: Sequence[TradeReading]) -> dict[str, int]:
    """Of ``readings``, those with a ``live_tide``, those naming a bias, and those whose ``tide`` equals it."""
    recorded = [one for one in readings if one.live_tide is not None]
    return {
        "recorded": len(recorded),
        "biased": sum(1 for one in recorded if one.live_tide),
        "agree": sum(
            1 for one in recorded if one.live_tide and one.live_tide == one.tide
        ),
    }


def readings_summary(readings: Sequence[TradeReading]) -> dict[str, Any]:
    """Each side's ``reading_counts`` for the trend majority and the tide, and the tide's ``live_agreement``."""
    out: dict[str, Any] = {TREND_MAJORITY_FIELD: {}, TIDE_FIELD: {}}
    for side in SIDES:
        held = [one for one in readings if one.trade.side == side]
        votes = [one.trade.vote for one in held]
        out[TREND_MAJORITY_FIELD][side] = reading_counts(held, votes, side)
        tides = reading_counts(held, [one.tide for one in held], side)
        out[TIDE_FIELD][side] = {**tides, "live": live_agreement(held)}
    return out


def count_text(count: int, noun: str) -> str:
    """``count`` beside ``noun``, with an ``s`` on ``noun`` unless ``count`` is 1."""
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def replay_line(one: BotReplay) -> str:
    """What a Validation run writes for ``one``: the holding it opened with, its fills and its hits."""
    opening = (
        f"after its last trade, a {one.opening.side} at ${one.opening.price:.8g}"
        if one.opening is not None
        else "with no recorded trade before it"
    )
    sales, recorded_sales = one.hits(SCRUM)
    buys, recorded_buys = one.hits(FOLD)
    made = f"{count_text(one.fired(SCRUM), 'sale')} and {count_text(one.fired(FOLD), 'buy')}"
    return (
        f"{one.bot_id} ({one.symbol}): the replay's holding opened at its Target "
        f"Balance, ${one.target_usd:,.2f}, {one.start_units:.8g} units at "
        f"${one.start_price:.8g}, {opening}. Over {len(one.stamps)} reads it made "
        f"{made}, and fired within one candle of {sales} of {recorded_sales} recorded "
        f"sales and {buys} of {recorded_buys} recorded buys."
    )


def tab_replays(
    bots: Sequence[SimBot],
    tablets: TabletSource,
    log_root: Path,
    stop: Optional[Callable[[], bool]] = None,
) -> tuple[tuple[BotReplay, ...], bool]:
    """Each bot's ``tape_rows`` over its last ``TAB_REPLAY_READS`` reads; True beside them when ``stop`` ended the pass."""
    from ..trading.ta_engine import weights_in_force

    trades = recorded_trades(log_root)
    weights = weights_in_force()
    found: list[BotReplay] = []
    for bot in bots:
        if stop is not None and stop():
            return tuple(found), True
        rows = tape_rows(tablets, bot, None)
        if len(rows) < MIN_RERUN_CANDLES or not float(bot.target_usd or 0.0) > 0.0:
            continue
        candles = candles_from_raw(rows)
        start_ms = float(candles[max(0, len(candles) - TAB_REPLAY_READS)].timestamp)
        reads = tape_reads(bot, candles, rows, start_ms, math.inf, weights)
        record = bot_trades(bot, trades)
        replay = replay_bot(bot, candles, reads, record)
        replay.checks = checks_for(replay, bot, trades, candles, reads)
        found.append(replay)
    return tuple(found), False


def logged_fleet(gates: GateLogSource, near_ms: float) -> list[SimBot]:
    """One ``SimBot`` per bot the gate logs name, its Target Balance the reading nearest ``near_ms``."""
    seen: dict[str, dict] = {}
    for row in gates.rows(validate=False):
        one = seen.setdefault(
            row.bot_id,
            {"symbol": row.symbol, "exchange": row.exchange_id, "targets": []},
        )
        for text in list(row.scrum_blockers) + list(row.fold_blockers):
            for pattern, key in ((INTERVAL_TEXT, "interval"), (OPPOSING_TEXT, "otd")):
                found = pattern.search(text)
                if found:
                    one[key] = float(next(part for part in found.groups() if part))
        position = row.fold_fixture.get("mem253_current_pos")
        if "delta" in row.scrum_fixture and position:
            target = float(position) - float(row.scrum_fixture["delta"])
            one["targets"].append((abs(row.ts_ms - near_ms), target))
    return [
        logged_bot(bot_id, one)
        for bot_id, one in sorted(seen.items())
        if one["targets"] and "interval" in one and "otd" in one
    ]


def logged_bot(bot_id: str, one: dict) -> SimBot:
    """The ``SimBot`` ``logged_fleet`` holds for one bot: its interval, the fee its opposing distance leaves, no phantoms."""
    interval = float(one["interval"])
    fee = max(0.0, float(one["otd"]) - interval)
    if round(minimum_opposing_trade_distance_pct(interval, fee), 2) != one["otd"]:
        fee = 0.0
    symbol = str(one["symbol"])
    return SimBot(
        bot_id=bot_id,
        symbol=symbol,
        exchange_id=str(one["exchange"]),
        base_currency=symbol.partition("/")[2],
        origin=LIVE_ORIGIN,
        target_usd=min(one["targets"])[1],
        ta_timeframe=DEFAULT_TIMEFRAME,
        scrumming_interval_pct=interval,
        trading_fee_pct=fee,
        phantoms_enabled=False,
    )


def tape_rows(tablets: TabletSource, bot: SimBot, extra: Optional[Path]) -> list:
    """``bot``'s tablet rows, then each row of the same file name under ``extra`` stamped after them."""
    entry = tablet_for(tablets.entries(), bot.asset, bot.exchange_id)
    if entry is None:
        return []
    rows = [list(one) for one in tablets.candles(entry)]
    if extra is None or not (Path(extra) / entry.file).is_file():
        return rows
    newest = rows[-1][0] if rows else -math.inf
    held = json.loads((Path(extra) / entry.file).read_text(encoding="utf-8"))
    later = [list(one) for one in held.get("candles", []) if one[0] > newest]
    return rows + sorted(later, key=lambda one: one[0])


def day_ms(text: str) -> int:
    """``text``, a ``YYYY-MM-DD`` UTC day, as milliseconds."""
    moment = datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return int(moment.timestamp() * 1000)


def changed_decisions(one: BotReplay, base: BotReplay, side: str) -> int:
    """The reads whose ``side`` verdict differs between ``one`` and ``base``."""
    bit = FIRED_BITS[side]
    return sum(
        1
        for mine, theirs in zip(one.verdicts, base.verdicts, strict=False)
        if (mine & bit) != (theirs & bit)
    )


def variant_summary(
    replays: Sequence[BotReplay], baseline: Sequence[BotReplay]
) -> dict:
    """The totals a variant's ``replays`` print: fills, distances, hits, causes, lone holds, changed decisions, readings."""
    out: dict = {"reads": sum(len(one.stamps) for one in replays)}
    by_id = {one.bot_id: one for one in baseline}
    for side in SIDES:
        fills = [f for one in replays for f in one.fills if f.side == side]
        distances = [f.distance for f in fills if math.isfinite(f.distance)]
        checks = [c for one in replays for c in one.checks if c.trade.side == side]
        out[side] = {
            "reads_fired": sum(one.fired(side) for one in replays),
            "fills": len(fills),
            "mean_distance": sum(distances) / len(distances) if distances else None,
            "recorded": len(checks),
            "hits": sum(1 for c in checks if c.hit),
            "causes": dict(Counter(c.cause for c in checks if not c.hit)),
            "decisions_changed": sum(
                changed_decisions(one, by_id[one.bot_id], side)
                for one in replays
                if one.bot_id in by_id
            ),
        }
    alone: Counter = Counter()
    refused: Counter = Counter()
    for one in replays:
        alone.update(one.alone)
        refused.update(one.refused)
    out["alone"] = {f"{name}|{side}": count for (name, side), count in alone.items()}
    out["refused"] = {f"{name}|{side}": n for (name, side), n in refused.items()}
    out["other_holds_changed"] = sum(one.other_holds_changed for one in replays)
    out["end_value_usd"] = sum(one.end_units * one.end_price for one in replays)
    out["cash_usd"] = sum(one.cash_usd for one in replays)
    paired = [(one, by_id[one.bot_id]) for one in replays if one.bot_id in by_id]
    out["bots_fewer_units"] = sum(
        1 for one, base in paired if one.end_units < base.end_units
    )
    out["bots_more_units"] = sum(
        1 for one, base in paired if one.end_units > base.end_units
    )
    readings = [reading for one in replays for reading in one.readings]
    if readings:
        out["readings"] = readings_summary(readings)
    return out


def alone_reads(replays: Sequence[BotReplay]) -> dict:
    """Each lone hold's reads across ``replays``, as ``[bot_id, ts_ms]`` pairs under ``hold|side``."""
    found: dict = {}
    for one in replays:
        for key, stamps in one.alone_reads.items():
            found.setdefault(key, []).extend([one.bot_id, ts] for ts in stamps)
    return found


def misses(replays: Sequence[BotReplay]) -> list[dict]:
    """Each missed check across ``replays``: bot, side, time, cause and holds."""
    return [
        {
            "bot_id": c.trade.bot_id,
            "side": c.trade.side,
            "ts_ms": c.trade.ts_ms,
            "cause": c.cause,
            "holds": list(c.holds),
        }
        for one in replays
        for c in one.checks
        if not c.hit
    ]


def window_trades(
    trades: Sequence[RecordedTrade], bots: Sequence[SimBot], start_ms: int, end_ms: int
) -> dict:
    """Each side's automatic ``trades`` from ``start_ms`` to ``end_ms``, all and those ``bot_trades`` gives ``bots``."""
    inside = [one for one in trades if one.automatic and start_ms <= one.ts_ms < end_ms]
    logged = [one for bot in bots for one in bot_trades(bot, inside)]
    return {
        side: {
            "all": sum(1 for one in inside if one.side == side),
            "logged": sum(1 for one in logged if one.side == side),
        }
        for side in SIDES
    }


def variants_for(
    stood_down: bool, changes: bool, twins: bool = False
) -> list[tuple[Change, str]]:
    """The ``(change, mode)`` pairs ``main`` runs: ``FOLLOWING``, ``OWN_FILLS``, then ``STOOD_DOWN``, ``CHANGES``, ``TWIN_CHANGES`` when asked."""
    found = [(BASELINE, FOLLOWING), (BASELINE, OWN_FILLS)]
    if stood_down or twins:
        found.insert(0, (BASELINE, STOOD_DOWN))
    if changes:
        found += [(one, OWN_FILLS) for one in (NULL_CHANGE, *CHANGES)]
    if twins:
        found += [(one, mode) for one in TWIN_CHANGES for mode in MODES]
    return found


def bot_variants(
    bot: SimBot,
    tape: tuple[Sequence[Candle], Sequence[TapeRead]],
    trades: Sequence[RecordedTrade],
    variants: Sequence[tuple[Change, str]],
) -> list[BotReplay]:
    """``bot``'s replay under each of ``variants``, chain-only changes sharing contexts, each beside its mode's ``BASELINE``."""
    candles, reads = tape
    record = bot_trades(bot, trades)
    shared: dict = {}
    done: dict[tuple[str, str], BotReplay] = {}
    for change, mode in variants:
        keep = change is BASELINE or change.build_chains is not None
        replay = replay_bot(
            bot,
            candles,
            reads,
            record,
            change,
            mode,
            keep,
            None if change.moves_context else shared,
        )
        replay.checks = checks_for(replay, bot, trades, candles, reads)
        base = done.get((BASELINE.name, mode))
        if base is not None and change.build_chains is not None:
            replay.other_holds_changed = other_holds_changed(
                replay, base, change.moved_gates
            )
        done[(change.name, mode)] = replay
    for replay in done.values():
        replay.holds = []
    return list(done.values())


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Replay every bot the gate logs name from ``--start`` to ``--end``, print each variant's totals and write ``--out``."""
    parser = argparse.ArgumentParser(prog="python -m src.simulator.holding_replay")
    parser.add_argument("--start", required=True, help="first day, YYYY-MM-DD UTC")
    parser.add_argument("--end", required=True, help="the day after the last")
    parser.add_argument("--logs", type=Path, default=None, help="the log root")
    parser.add_argument("--tablets", type=Path, default=STONE_TABLETS_DIR)
    parser.add_argument("--candles", type=Path, default=None, help="later 5m rows")
    parser.add_argument("--stood-down", action="store_true")
    parser.add_argument("--changes", action="store_true")
    parser.add_argument("--twins", action="store_true", help="the gate twins' changes")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    log_root = args.logs if args.logs is not None else resolve_log_root()
    start_ms, end_ms = day_ms(args.start), day_ms(args.end)
    gates = GateLogSource(log_root)
    bots = logged_fleet(gates, start_ms)
    trades = voted_trades(recorded_trades(log_root), voting_panels(log_root))
    biases = recorded_biases(gates)
    tablets = TabletSource(args.tablets)
    variants = variants_for(args.stood_down, args.changes, args.twins)
    runs: dict[str, list[BotReplay]] = {f"{c.name}, {m}": [] for c, m in variants}
    for bot in bots:
        rows = tape_rows(tablets, bot, args.candles)
        candles = candles_from_raw(rows)
        reads = tape_reads(
            bot, candles, rows, start_ms, end_ms, DEFAULT_WEIGHTS, tide=True
        )
        readings = trade_readings(bot, trades, candles, reads, biases)
        for replay in bot_variants(bot, (candles, reads), trades, variants):
            if replay.change == BASELINE.name and replay.mode == OWN_FILLS:
                replay.readings = readings
            runs[f"{replay.change}, {replay.mode}"].append(replay)
        print(f"{bot.bot_id}: {len(reads)} reads", file=sys.stderr, flush=True)
    tide_bots = [replace(bot, phantoms_enabled=True) for bot in bots]
    report = {
        "start": args.start,
        "end": args.end,
        "bots": len(bots),
        "tide_timeframes": sorted(
            {
                one
                for bot in tide_bots
                for one in phantom_timeframes_for(bot, DEFAULT_TIMEFRAME)
            }
        ),
        "window_trades": window_trades(trades, bots, start_ms, end_ms),
        "variants": {
            f"{c.name}, {m}": variant_summary(
                runs[f"{c.name}, {m}"], runs[f"{BASELINE.name}, {m}"]
            )
            for c, m in variants
        },
        "misses": {
            name: misses(replays)
            for name, replays in runs.items()
            if name.startswith(BASELINE.name)
        },
        "alone_reads": alone_reads(runs[f"{BASELINE.name}, {FOLLOWING}"]),
    }
    print(json.dumps(report["variants"], indent=1, sort_keys=True))
    if args.out is not None:
        args.out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
