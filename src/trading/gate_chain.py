"""GateChain evaluation for the SCRUM and FOLD trigger gates.

Each Gate returns a GateResult from ``evaluate(ctx)``, and GateContext
carries every input a gate reads. GateChain evaluates every gate with no
short-circuit; ChainResult.blocked names each gate that failed, and an
override gate force-passes the gates listed in its ``overrides``, as a rule
``GateChain.releases`` names force-passes its own.
ScrummingBot.tick calls evaluate on ``self._scrum_chain`` and
``self._fold_chain``, and ChainResult.should_fire decides whether that
tick's trade executes.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal, Optional

from .otd_math import minimum_opposing_trade_distance_pct

if TYPE_CHECKING:
    from .band_touch import FormingOpen

OVERRIDE_APPLIED_FORMAT = "{gate} overridden by {override}: {refusal}"
"""One ``ChainResult.overrides_applied`` entry, naming the override."""

OVERRIDE_NOT_APPLIED_FORMAT = "{message} [override not applied: {overrides}]"
"""One ``ChainResult.blocked`` message from a gate an override covers."""

OVERRIDES_APPLIED_KEY = "overrides_applied"
"""The gate record key every ``overrides_applied`` entry is written under."""

TREND_HOLD_OVERRIDE = "trend_hold_override"
"""The override ScrummingBot.tick applies when the delta reaches twice the
scrumming interval or band travel fires."""

RULE_ONE = "New Trading Rule 1"
"""The operator's name for the rule ``CandleColourGate`` and ``candle_colour_refusal`` hold."""

# The four answers candle_colour gives.
CANDLE_GREEN = "green"
CANDLE_RED = "red"
CANDLE_AT_OPEN = "at its open"
CANDLE_NO_PRICE = "no price"

RULE_ONE_HELD_COLOUR: dict[str, str] = {"scrum": CANDLE_RED, "fold": CANDLE_GREEN}
"""The ``candle_colour`` on which ``RULE_ONE`` holds each side."""

RULE_ONE_HOLD_FORMATS: dict[str, str] = {
    "scrum": (
        "candle-colour(red: px ${price:.8f} < open ${candle_open:.8f}; "
        + RULE_ONE
        + ", no sale on a red candle)"
    ),
    "fold": (
        "candle-colour(green: px ${price:.8f} > open ${candle_open:.8f}; "
        + RULE_ONE
        + ", no buy on a green candle)"
    ),
}
"""The blocker ``candle_colour_refusal`` writes for each side on its ``RULE_ONE_HELD_COLOUR``."""

CANDLE_NO_PRICE_HOLD = (
    "candle-colour(no price: px ${price:.8f}; " + RULE_ONE + " reads no colour)"
)
"""The blocker ``candle_colour_refusal`` writes for either side while ``candle_colour`` reads ``CANDLE_NO_PRICE``."""


def forming_candle_open(
    candles: Sequence[Any],
    price: float,
    now_ms: float,
    timeframe_ms: float,
    opened_at: Optional[FormingOpen],
) -> float:
    """The open of the forming candle ``live_candles`` builds at ``now_ms``; ``opened_at`` or ``price`` with no ``candles``."""
    from .band_touch import live_candles

    rows = live_candles(candles, price, now_ms, timeframe_ms, opened_at)
    if rows:
        return float(rows[-1].open)
    if opened_at is not None and 0.0 <= now_ms - opened_at.start_ms < timeframe_ms:
        return opened_at.price
    return float(price)


def candle_colour(price: float, candle_open: float) -> str:
    """The colour ``price`` gives the candle opened at ``candle_open``; ``CANDLE_NO_PRICE`` unless both are finite and above 0.0."""
    if not (math.isfinite(price) and math.isfinite(candle_open)):
        return CANDLE_NO_PRICE
    if price <= 0.0 or candle_open <= 0.0:
        return CANDLE_NO_PRICE
    if price > candle_open:
        return CANDLE_GREEN
    if price < candle_open:
        return CANDLE_RED
    return CANDLE_AT_OPEN


def candle_colour_refusal(side: str, price: float, candle_open: float) -> str:
    """The blocker ``RULE_ONE`` writes for ``side`` at ``price`` against ``candle_open``, empty where that side trades."""
    colour = candle_colour(price, candle_open)
    if colour == CANDLE_NO_PRICE:
        return CANDLE_NO_PRICE_HOLD.format(price=price)
    if colour != RULE_ONE_HELD_COLOUR[side]:
        return ""
    return RULE_ONE_HOLD_FORMATS[side].format(price=price, candle_open=candle_open)


@dataclass
class GateContext:
    """Inputs every Gate reads, built once per tick by ScrummingBot.tick.

    Field names mirror that method's locals: ``_eff_is_bullish`` becomes
    ``eff_is_bullish``.
    """

    symbol: str
    ticker_last: float
    bb_pos: float
    # Detect thresholds in bb_pos terms (0.0 lower band, 1.0 upper), never prices.
    bb_upper_dt: float
    bb_lower_dt: float

    delta: float  # current_value - target_balance
    delta_pct: float  # |delta| / target_balance × 100
    below_interval: bool  # |delta| < sizing.trade_trigger_usd

    is_bullish: bool
    is_bearish: bool
    trend_hold: bool
    trend_strength: float
    eff_direction_name: str  # "BULLISH"/"BEARISH"/"NEUTRAL"

    eff_is_bullish: bool
    eff_is_bearish: bool
    eff_trend_hold: bool
    eff_htf_blocks_scrum: bool
    eff_htf_blocks_fold: bool

    flag_require_ta_bullish: bool
    flag_hold_in_uptrend: bool
    flag_defer_to_htf: bool
    flag_fold_require_ta_bearish: bool
    flag_fold_defer_to_htf: bool

    bb_above_upper_dt: bool
    bb_below_lower_dt: bool
    # Both combine the midline with the phantom lock; bb_pos alone may not
    # explain either.
    scrum_ok: bool
    fold_ok_midline: bool
    target_fires: bool

    cb_blocks_scrum: bool
    cb_blocks_fold: bool
    hyst_ok_scrum_side: bool  # OTD = Minimum Opposing Trade Distance
    hyst_ok_fold_side: bool
    hyst_armed_scrum_side: bool
    hyst_armed_fold_side: bool
    hyst_ref_scrum_side: float  # pivot price captured at arming
    hyst_ref_fold_side: float
    mem253_at_ceiling: bool
    mem253_smart_ceiling_usd: float
    mem253_current_pos: float

    htf_bias_name: Optional[str]  # "BULLISH"/"BEARISH"/"NEUTRAL"/None
    htf_blocks_scrum: bool  # raw, before flag_defer_to_htf
    htf_blocks_fold: bool

    scrumming_interval_pct: float
    trading_fee_pct: float

    # 0.0 is the not-populated sentinel; ADXTrendSuppressionGate passes on it.
    adx: float = 0.0

    # 0.0 is the not-populated sentinel; EfficiencyRatioRegimeGate passes on it.
    efficiency_ratio: float = 0.0

    # 0.0 reads as not-populated or exactly at mean; ZScoreExtremityGate passes.
    z_score: float = 0.0

    # The collated vote confidence and each side's floor; TADirectionGate names its own side's.
    eff_confidence: float = 0.0
    scrum_conf_floor: float = 0.0
    fold_conf_floor: float = 0.0

    # Price inside BB Tolerance of the band the delta points to, as band_zone answers.
    bb_upper_zone: bool = False
    bb_lower_zone: bool = False

    # zone_timing read price going deeper into this side's zone: its vote's
    # direction and confidence against zone_bar, as timing_fields gives them.
    zone_deeper: bool = False
    zone_bar: float = 0.0
    zone_direction_name: str = ""
    zone_confidence: float = 0.0

    # The read price at or past this side's live band, as touch_read answers.
    band_touch: bool = False
    band_racing: bool = False
    band_pace: float = 0.0
    # band_walk of the candles touching this side's band, as touch_read answers.
    band_walk: bool = False

    # sizing.single_unit_tolerance_usd at the tick's price; 0.0 on a fractional market.
    single_unit_tolerance_usd: float = 0.0

    # The forming candle's open as forming_candle_open reads it; None is the
    # not-populated sentinel, and CandleColourGate passes on it.
    candle_open: Optional[float] = None

    # Each reversal detector standing at the read, by name, as standing_reversals answers.
    reversals: frozenset[str] = frozenset()


@dataclass(frozen=True)
class EffectiveGateFlags:
    """The five GateContext ``eff_`` values the Strategy Gate Flags produce."""

    eff_is_bullish: bool
    eff_is_bearish: bool
    eff_trend_hold: bool
    eff_htf_blocks_scrum: bool
    eff_htf_blocks_fold: bool


def effective_gate_flags(
    settings: Any,
    *,
    is_bullish: bool,
    is_bearish: bool,
    trend_hold: bool,
    htf_blocks_scrum: bool,
    htf_blocks_fold: bool,
) -> EffectiveGateFlags:
    """Apply the five Strategy Gate Flags on ``settings`` to five raw readings.

    A cleared require flag passes its direction outright; a cleared hold or
    defer flag drops its block. ScrummingBot.tick, ata_gate_scan.gate_context,
    back_test.tape_context and paper_run.tape_context all read this one
    mapping, and each flag defaults to True when ``settings`` omits it.
    """
    require_bullish = bool(getattr(settings, "scrum_require_ta_bullish", True))
    hold_in_uptrend = bool(getattr(settings, "scrum_hold_in_uptrend", True))
    defer_scrum = bool(getattr(settings, "scrum_defer_to_htf", True))
    require_bearish = bool(getattr(settings, "fold_require_ta_bearish", True))
    defer_fold = bool(getattr(settings, "fold_defer_to_htf", True))
    return EffectiveGateFlags(
        eff_is_bullish=bool(is_bullish) if require_bullish else True,
        eff_is_bearish=bool(is_bearish) if require_bearish else True,
        eff_trend_hold=bool(trend_hold) if hold_in_uptrend else False,
        eff_htf_blocks_scrum=bool(htf_blocks_scrum) if defer_scrum else False,
        eff_htf_blocks_fold=bool(htf_blocks_fold) if defer_fold else False,
    )


@dataclass
class GateResult:
    """One gate's verdict on the current GateContext."""

    passed: bool
    blocker_message: str = ""
    # Gate names GateChain force-passes in its second pass.
    override_gates: tuple[str, ...] = field(default_factory=tuple)


@dataclass
class ChainResult:
    """Verdict from evaluating a GateChain on one GateContext.

    ``should_fire`` is True when ``blocked`` is empty after overrides are
    applied. A refusal that stood is a ``blocked`` entry carrying
    ``OVERRIDE_NOT_APPLIED_FORMAT`` when an override covers that gate, and a
    refusal an override replaced is an ``overrides_applied`` entry in
    ``OVERRIDE_APPLIED_FORMAT``.
    """

    should_fire: bool
    passed: list[str] = field(default_factory=list)
    blocked: list[tuple[str, str]] = field(default_factory=list)
    overrides_applied: list[str] = field(default_factory=list)


class Gate(ABC):
    """Abstract gate; a subclass sets ``name`` and ``side`` and defines evaluate."""

    name: str = "<unnamed>"
    side: Literal["scrum", "fold", "both"] = "both"
    # Non-empty names the gates GateChain force-passes when this one passes.
    overrides: tuple[str, ...] = ()

    @abstractmethod
    def evaluate(self, ctx: GateContext) -> GateResult: ...


class DeltaPositiveGate(Gate):
    """SCRUM-only: delta must be positive (surplus above target)."""

    name = "delta_positive"
    side = "scrum"

    def evaluate(self, ctx: GateContext) -> GateResult:
        if ctx.delta > 0:
            return GateResult(passed=True)
        return GateResult(passed=False, blocker_message="delta≤0")


class IntervalGate(Gate):
    """SCRUM-only: |Δ%| must be ≥ scrumming_interval_pct and |Δ| ≥ single_unit_tolerance_usd."""

    name = "interval"
    side = "scrum"
    # No FOLD twin; ScrummingBot.tick returns early on below_interval while its
    # distribution accumulator is empty.

    def evaluate(self, ctx: GateContext) -> GateResult:
        if not ctx.below_interval:
            return GateResult(passed=True)
        if ctx.single_unit_tolerance_usd > 0.0:
            return GateResult(
                passed=False,
                blocker_message=(
                    f"below_interval(Δ%<{ctx.scrumming_interval_pct}, Single Unit "
                    f"Tolerance ${ctx.single_unit_tolerance_usd:,.2f})"
                ),
            )
        return GateResult(
            passed=False,
            blocker_message=f"below_interval(Δ%<{ctx.scrumming_interval_pct})",
        )


class TADirectionGate(Gate):
    """Passes on ``ctx.eff_is_bullish`` for scrum, ``ctx.eff_is_bearish`` for fold.

    ScrummingBot.tick sets each to True outright when
    ``flag_require_ta_bullish`` or ``flag_fold_require_ta_bearish`` is off.
    """

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = f"ta_{('bullish' if side == 'scrum' else 'bearish')}"

    def _refusal(self, ctx: GateContext) -> str:
        """The refusal text, naming ``scrum_conf_floor`` or ``fold_conf_floor`` by side when the direction cleared it."""
        wanted = "BULLISH" if self.side == "scrum" else "BEARISH"
        floor = ctx.scrum_conf_floor if self.side == "scrum" else ctx.fold_conf_floor
        direction_ok = ctx.eff_direction_name in (wanted, "NEUTRAL")
        if direction_ok and (ctx.eff_confidence or floor):
            return (
                f"TA-conf-below-floor(dir={ctx.eff_direction_name},"
                f"conf={ctx.eff_confidence:.4f}<{floor:.4f})"
            )
        return f"TA-not-{wanted.lower()}(dir={ctx.eff_direction_name})"

    def evaluate(self, ctx: GateContext) -> GateResult:
        passed = ctx.eff_is_bullish if self.side == "scrum" else ctx.eff_is_bearish
        if passed:
            return GateResult(passed=True)
        return GateResult(passed=False, blocker_message=self._refusal(ctx))


class TrendHoldGate(Gate):
    """SCRUM-only: trend-hold blocks scrum (sustained uptrend)."""

    name = "trend_hold"
    side = "scrum"

    def evaluate(self, ctx: GateContext) -> GateResult:
        if not ctx.eff_trend_hold:
            return GateResult(passed=True)
        return GateResult(
            passed=False, blocker_message=f"trend_hold({ctx.trend_strength:.0%})"
        )


class MidlineGate(Gate):
    """Passes on ``ctx.scrum_ok`` for scrum, ``ctx.fold_ok_midline`` for fold.

    Both terms combine the midline with ScrummingBot's phantom lock, and
    ``blocker_message`` reports ``ctx.bb_pos`` for either cause.
    """

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = f"midline_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        ok = ctx.scrum_ok if self.side == "scrum" else ctx.fold_ok_midline
        if ok:
            return GateResult(passed=True)
        label = "scrum_ok" if self.side == "scrum" else "fold_ok_midline"
        return GateResult(
            passed=False, blocker_message=f"{label}=False(bb_pos={ctx.bb_pos:.2f})"
        )


class TargetFiresGate(Gate):
    """SCRUM-only: detect/fire state machine must be in FIRE."""

    name = "target_fires"
    side = "scrum"

    def evaluate(self, ctx: GateContext) -> GateResult:
        if ctx.target_fires:
            return GateResult(passed=True)
        return GateResult(
            passed=False, blocker_message="target_fires=False(detect/fire)"
        )


class BBProximityGate(Gate):
    """Passes on ``ctx.bb_above_upper_dt`` or ``ctx.bb_upper_zone`` for scrum,
    ``ctx.bb_below_lower_dt`` or ``ctx.bb_lower_zone`` for fold.

    ``blocker_message`` compares ``ctx.bb_pos`` against ``ctx.bb_upper_dt`` or
    ``ctx.bb_lower_dt``, all three in bb_pos terms.
    """

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = f"bb_proximity_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        if self.side == "scrum":
            if ctx.bb_above_upper_dt or ctx.bb_upper_zone:
                return GateResult(passed=True)
            return GateResult(
                passed=False,
                blocker_message=(
                    f"BB-below-upper-detect(bb_pos={ctx.bb_pos:.2f}"
                    f"<{ctx.bb_upper_dt:.2f})"
                ),
            )
        else:
            if ctx.bb_below_lower_dt or ctx.bb_lower_zone:
                return GateResult(passed=True)
            return GateResult(
                passed=False,
                blocker_message=(
                    f"BB-above-lower-detect(bb_pos={ctx.bb_pos:.2f}"
                    f">{ctx.bb_lower_dt:.2f})"
                ),
            )


class CircuitBreakerGate(Gate):
    """Passes unless ``ctx.cb_blocks_scrum`` or ``ctx.cb_blocks_fold`` is set."""

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = f"circuit_breaker_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        blocks = ctx.cb_blocks_scrum if self.side == "scrum" else ctx.cb_blocks_fold
        if not blocks:
            return GateResult(passed=True)
        return GateResult(passed=False, blocker_message="CB-soft-trip")


class HTFDeferGate(Gate):
    """Blocks on ``ctx.eff_htf_blocks_scrum`` or ``ctx.eff_htf_blocks_fold``.

    ``ctx.htf_bias_name`` BULLISH sets the scrum flag; BEARISH sets the fold flag.
    """

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = f"htf_defer_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        blocks = (
            ctx.eff_htf_blocks_scrum
            if self.side == "scrum"
            else ctx.eff_htf_blocks_fold
        )
        if not blocks:
            return GateResult(passed=True)
        label = "HTF-bullish" if self.side == "scrum" else "HTF-bearish"
        return GateResult(passed=False, blocker_message=label)


class HysteresisGate(Gate):
    """Passes on ``ctx.hyst_ok_scrum_side`` or ``ctx.hyst_ok_fold_side``.

    ``blocker_message`` rebuilds the required price from ``hyst_ref_scrum_side``
    or ``hyst_ref_fold_side`` plus the
    ``minimum_opposing_trade_distance_pct`` of the context's interval and fee.
    """

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = f"hysteresis_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        ok = ctx.hyst_ok_scrum_side if self.side == "scrum" else ctx.hyst_ok_fold_side
        if ok:
            return GateResult(passed=True)
        ref = (
            ctx.hyst_ref_scrum_side if self.side == "scrum" else ctx.hyst_ref_fold_side
        )
        eff_pct = minimum_opposing_trade_distance_pct(
            ctx.scrumming_interval_pct, ctx.trading_fee_pct
        )
        if self.side == "scrum":
            required = ref * (1.0 + eff_pct / 100.0)
            return GateResult(
                passed=False,
                blocker_message=(
                    f"OTD-hyst(px ${ctx.ticker_last:.8f} < "
                    f"${required:.8f}; pivot ${ref:.8f} "
                    f"+ {eff_pct:.2f}%)"
                ),
            )
        else:
            required = ref * (1.0 - eff_pct / 100.0)
            return GateResult(
                passed=False,
                blocker_message=(
                    f"OTD-hyst(px ${ctx.ticker_last:.8f} > "
                    f"${required:.8f}; pivot ${ref:.8f} "
                    f"- {eff_pct:.2f}%)"
                ),
            )


class SmartCeilingGate(Gate):
    """Blocks FOLD when ``ctx.mem253_at_ceiling`` is set.

    ScrummingBot.tick sets it once ``ctx.mem253_current_pos`` reaches
    ``ctx.mem253_smart_ceiling_usd``.
    """

    name = "smart_ceiling"
    side = "fold"

    def evaluate(self, ctx: GateContext) -> GateResult:
        if not ctx.mem253_at_ceiling:
            return GateResult(passed=True)
        return GateResult(passed=False, blocker_message="position-ceiling")


class ADXTrendSuppressionGate(Gate):
    """Blocks ``side`` when ``ctx.adx`` reaches ``adx_threshold``, default 30.0.

    ``ctx.adx <= 0.0`` is the not-populated sentinel and passes;
    ScrummingBot.tick fills the field from the VotingSummary ADX signal detail.
    """

    name = "adx_trend_suppression"

    def __init__(
        self, side: Literal["scrum", "fold"], adx_threshold: float = 30.0
    ) -> None:
        self.side = side
        self.adx_threshold = adx_threshold

    def evaluate(self, ctx: GateContext) -> GateResult:
        if ctx.adx <= 0.0:
            return GateResult(passed=True)
        if ctx.adx < self.adx_threshold:
            return GateResult(passed=True)
        return GateResult(
            passed=False,
            blocker_message=(
                f"adx_trend_suppression(ADX={ctx.adx:.1f}≥"
                f"{self.adx_threshold:.1f}; strong-trend MR suppression)"
            ),
        )


class EfficiencyRatioRegimeGate(Gate):
    """Blocks ``side`` at either extreme of ``ctx.efficiency_ratio``.

    Blocks at or above ``upper_threshold`` (0.70) and at or below
    ``lower_threshold`` (0.05); ``ctx.efficiency_ratio <= 0.0`` is the
    not-populated sentinel and passes.
    """

    name = "efficiency_ratio_regime"

    def __init__(
        self,
        side: Literal["scrum", "fold"],
        upper_threshold: float = 0.70,
        lower_threshold: float = 0.05,
    ) -> None:
        self.side = side
        self.upper_threshold = upper_threshold
        self.lower_threshold = lower_threshold

    def evaluate(self, ctx: GateContext) -> GateResult:
        if ctx.efficiency_ratio <= 0.0:
            return GateResult(passed=True)
        if ctx.efficiency_ratio >= self.upper_threshold:
            return GateResult(
                passed=False,
                blocker_message=(
                    f"efficiency_ratio_regime(ER="
                    f"{ctx.efficiency_ratio:.3f}≥"
                    f"{self.upper_threshold:.2f}; strong-trend MR "
                    f"suppression)"
                ),
            )
        if ctx.efficiency_ratio <= self.lower_threshold:
            return GateResult(
                passed=False,
                blocker_message=(
                    f"efficiency_ratio_regime(ER="
                    f"{ctx.efficiency_ratio:.3f}≤"
                    f"{self.lower_threshold:.2f}; no-edge market "
                    f"suppression)"
                ),
            )
        return GateResult(passed=True)


class ZScoreExtremityGate(Gate):
    """Blocks on an extreme ``ctx.z_score`` opposite the side it is built for.

    Scrum blocks below ``-lower_threshold`` and fold above
    ``upper_threshold``, both 2.0 by default; ``ctx.z_score`` of 0.0 passes.
    """

    name = "zscore_extremity"

    def __init__(
        self,
        side: str = "scrum",
        upper_threshold: float = 2.0,
        lower_threshold: float = 2.0,
    ) -> None:
        if side not in ("scrum", "fold"):
            raise ValueError(
                f"ZScoreExtremityGate side must be 'scrum' or 'fold', " f"got {side!r}"
            )
        self.side = side
        self.upper_threshold = float(upper_threshold)
        self.lower_threshold = float(lower_threshold)

    def evaluate(self, ctx: GateContext) -> GateResult:
        z = ctx.z_score
        if self.side == "scrum":
            if z < -self.lower_threshold:
                return GateResult(
                    passed=False,
                    blocker_message=(
                        f"zscore_extremity(z={z:+.2f}<"
                        f"-{self.lower_threshold:.1f}; extreme-low "
                        f"contrarian filter — mean-reversion pending)"
                    ),
                )
            return GateResult(passed=True)
        if z > self.upper_threshold:
            return GateResult(
                passed=False,
                blocker_message=(
                    f"zscore_extremity(z={z:+.2f}>"
                    f"+{self.upper_threshold:.1f}; extreme-high "
                    f"contrarian filter — mean-reversion pending)"
                ),
            )
        return GateResult(passed=True)


class ZoneTimingGate(Gate):
    """Holds while ``ctx.zone_deeper`` inside its side's zone: the vote reads price going deeper, so the bot waits."""

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = f"zone_timing_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        in_zone = ctx.bb_upper_zone if self.side == "scrum" else ctx.bb_lower_zone
        if not (ctx.zone_deeper and in_zone):
            return GateResult(passed=True)
        return GateResult(
            passed=False,
            blocker_message=(
                f"zone-timing(deeper: dir={ctx.zone_direction_name},"
                f"conf={ctx.zone_confidence:.4f}>={ctx.zone_bar:.4f}; the bot waits)"
            ),
        )


class BandPaceGate(Gate):
    """Holds a ``ctx.band_touch`` while ``ctx.band_racing``: the band moves past ``BAND_PACE_MULTIPLE`` normal moves."""

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = self.name_for(side)

    @staticmethod
    def name_for(side: str) -> str:
        """The ``name`` a ``BandPaceGate`` on ``side`` carries."""
        return f"band_pace_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        if not (ctx.band_touch and ctx.band_racing):
            return GateResult(passed=True)
        return GateResult(
            passed=False,
            blocker_message=(
                f"band-pace(x{ctx.band_pace:.2f} its normal move; a large candle "
                f"forms, the bot waits for the band to steady)"
            ),
        )


class ContinuingTrendGate(Gate):
    """Holds a ``ctx.band_touch`` while ``ctx.band_walk``: the two newest closed candles touched this side's band, the newer with a body larger than the older's."""

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = f"continuing_trend_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        if not (ctx.band_touch and ctx.band_walk):
            return GateResult(passed=True)
        band = "upper" if self.side == "scrum" else "lower"
        return GateResult(
            passed=False,
            blocker_message=(
                f"continuing-trend(the two newest closed candles touched the {band} "
                f"band, the newer with a body larger than the older's; the re-zero "
                f"waits for a touching candle that loses momentum)"
            ),
        )


class CandleColourGate(Gate):
    """Holds on ``candle_colour_refusal`` of ``ctx.ticker_last`` against ``ctx.candle_open``, and passes a None ``ctx.candle_open``."""

    def __init__(self, side: Literal["scrum", "fold"]):
        self.side = side
        self.name = f"candle_colour_{side}"

    def evaluate(self, ctx: GateContext) -> GateResult:
        if ctx.candle_open is None:
            return GateResult(passed=True)
        refusal = candle_colour_refusal(self.side, ctx.ticker_last, ctx.candle_open)
        if not refusal:
            return GateResult(passed=True)
        return GateResult(passed=False, blocker_message=refusal)


CANDLE_COLOUR_GATE_NAMES: tuple[str, ...] = (
    CandleColourGate("scrum").name,
    CandleColourGate("fold").name,
)
"""The ``Gate.name`` of each side's ``CandleColourGate``."""


def rule_one_hold(result: ChainResult) -> str:
    """The blocker of ``result`` where a ``CandleColourGate`` alone holds it, else empty."""
    if len(result.blocked) != 1:
        return ""
    name, message = result.blocked[0]
    return message if name in CANDLE_COLOUR_GATE_NAMES else ""


BAND_ZONE_RELEASE = "band_zone"
"""The rule ``GateChain.releases`` names while price sits inside BB Tolerance on the Target Delta's side."""

ZONE_RELEASED_GATES: dict[str, tuple[str, ...]] = {
    "scrum": (
        TADirectionGate("scrum").name,
        TrendHoldGate.name,
        ADXTrendSuppressionGate.name,
        EfficiencyRatioRegimeGate.name,
        ZScoreExtremityGate.name,
    ),
    "fold": (
        TADirectionGate("fold").name,
        ADXTrendSuppressionGate.name,
        EfficiencyRatioRegimeGate.name,
        ZScoreExtremityGate.name,
    ),
}
"""The gates ``BAND_ZONE_RELEASE`` passes on each side; ``ZoneTimingGate`` sets the timing there."""

BAND_TOUCH_RELEASE = "band_touch"
"""The rule ``GateChain.releases`` names at a ``ctx.band_touch``, withheld while ``ctx.band_racing`` on a chain holding ``BandPaceGate``."""

TOUCH_RELEASED_GATES: dict[str, tuple[str, ...]] = {
    side: ZONE_RELEASED_GATES[side]
    + (ZoneTimingGate(side).name, HTFDeferGate(side).name)
    for side in ("scrum", "fold")
}
"""The gates ``BAND_TOUCH_RELEASE`` passes: the zone's, ``ZoneTimingGate`` and ``HTFDeferGate``, so at a touch only ``ContinuingTrendGate`` reads the trend."""


class ReversalReleaseGate(Gate):
    """Force-passes ``TOUCH_RELEASED_GATES`` of its side while ``ctx.reversals`` holds ``detector``."""

    def __init__(self, side: Literal["scrum", "fold"], detector: str) -> None:
        self.side = side
        self.detector = detector
        self.name = f"reversal_release_{detector}"
        self.overrides = TOUCH_RELEASED_GATES[side]

    def evaluate(self, ctx: GateContext) -> GateResult:
        if self.detector in ctx.reversals:
            return GateResult(passed=True, override_gates=self.overrides)
        return GateResult(passed=False, blocker_message=f"no {self.detector} stands")


class GateChain:
    """Evaluates every Gate for one side and returns a ChainResult.

    A rule ``releases`` puts in force, then a Gate declaring ``overrides``,
    moves each gate it names from ``blocked`` into ``overrides_applied``.
    """

    def __init__(self, gates: list[Gate], side: Literal["scrum", "fold"]) -> None:
        self._side = side
        self._gates = [g for g in gates if g.side in (side, "both")]
        self._gates_by_name = {g.name: g for g in self._gates}
        self._has_band_pace = any(isinstance(g, BandPaceGate) for g in self._gates)
        self._override_gates = [g for g in self._gates if g.overrides]
        self._regular_gates = [g for g in self._gates if not g.overrides]
        covered: dict[str, list[str]] = {}
        for gate in self._override_gates:
            for target_name in gate.overrides:
                covered.setdefault(target_name, []).append(gate.name)
        self._covered_by = {name: tuple(names) for name, names in covered.items()}

    def covering_overrides(self, gate_name: str) -> tuple[str, ...]:
        """Return the override gates whose ``overrides`` names ``gate_name``."""
        return self._covered_by.get(gate_name, ())

    def releases(self, ctx: GateContext) -> tuple[tuple[str, tuple[str, ...]], ...]:
        """Each rule ``ctx`` puts in force on this side, with the gate names it passes."""
        in_zone = ctx.bb_upper_zone if self._side == "scrum" else ctx.bb_lower_zone
        rules: list[tuple[str, tuple[str, ...]]] = []
        if in_zone:
            rules.append((BAND_ZONE_RELEASE, ZONE_RELEASED_GATES[self._side]))
        if ctx.band_touch and not (ctx.band_racing and self._has_band_pace):
            rules.append((BAND_TOUCH_RELEASE, TOUCH_RELEASED_GATES[self._side]))
        return tuple(rules)

    def evaluate(self, ctx: GateContext) -> ChainResult:
        passed: list[str] = []
        blocked: list[tuple[str, str]] = []
        blocked_index: dict[str, int] = {}  # name → index into blocked
        for gate in self._regular_gates:
            result = gate.evaluate(ctx)
            if result.passed:
                passed.append(gate.name)
            else:
                blocked_index[gate.name] = len(blocked)
                blocked.append((gate.name, result.blocker_message))

        overrides_applied: list[str] = []

        def replace(target_name: str, by: str) -> None:
            if target_name not in blocked_index:
                return
            idx = blocked_index.pop(target_name)
            _name, _msg = blocked[idx]
            blocked[idx] = (_name, f"OVERRIDDEN_BY:{by}({_msg})")
            overrides_applied.append(
                OVERRIDE_APPLIED_FORMAT.format(
                    gate=target_name, override=by, refusal=_msg
                )
            )

        for rule, names in self.releases(ctx):
            for target_name in names:
                replace(target_name, rule)

        # An override gate's own verdict never reaches passed or blocked.
        for gate in self._override_gates:
            result = gate.evaluate(ctx)
            if not result.passed:
                continue
            for target_name in result.override_gates:
                replace(target_name, gate.name)

        final_blocked: list[tuple[str, str]] = []
        for name, msg in blocked:
            if msg.startswith("OVERRIDDEN_BY:"):
                passed.append(name)
                continue
            covering = self.covering_overrides(name)
            if covering:
                msg = OVERRIDE_NOT_APPLIED_FORMAT.format(
                    message=msg, overrides=", ".join(covering)
                )
            final_blocked.append((name, msg))

        return ChainResult(
            should_fire=(not final_blocked),
            passed=passed,
            blocked=final_blocked,
            overrides_applied=overrides_applied,
        )

    @property
    def side(self) -> str:
        return self._side

    def gate_names(self) -> list[str]:
        """Return the ``name`` of every Gate this chain kept for its side."""
        return [g.name for g in self._gates]

    @property
    def gates(self) -> tuple[Gate, ...]:
        """Every Gate this chain kept for its side, in order."""
        return tuple(self._gates)


def build_scrumming_scrum_chain() -> GateChain:
    """Build the chain ScrummingBot.tick holds as ``self._scrum_chain``.

    Gate order fixes where each blocked gate appears in ChainResult.blocked.
    """
    return GateChain(
        gates=[
            DeltaPositiveGate(),
            IntervalGate(),
            TADirectionGate(side="scrum"),
            TrendHoldGate(),
            MidlineGate(side="scrum"),
            TargetFiresGate(),
            BBProximityGate(side="scrum"),
            CircuitBreakerGate(side="scrum"),
            HTFDeferGate(side="scrum"),
            HysteresisGate(side="scrum"),
            ADXTrendSuppressionGate(side="scrum"),
            EfficiencyRatioRegimeGate(side="scrum"),
            ZScoreExtremityGate(side="scrum"),
            ZoneTimingGate(side="scrum"),
            ContinuingTrendGate(side="scrum"),
            CandleColourGate(side="scrum"),
        ],
        side="scrum",
    )


def build_scrumming_fold_chain() -> GateChain:
    """Build the chain ScrummingBot.tick holds as ``self._fold_chain``, the one chain holding ``BandPaceGate``."""
    return GateChain(
        gates=[
            TADirectionGate(side="fold"),
            MidlineGate(side="fold"),
            SmartCeilingGate(),
            BBProximityGate(side="fold"),
            CircuitBreakerGate(side="fold"),
            HTFDeferGate(side="fold"),
            HysteresisGate(side="fold"),
            ADXTrendSuppressionGate(side="fold"),
            EfficiencyRatioRegimeGate(side="fold"),
            ZScoreExtremityGate(side="fold"),
            ZoneTimingGate(side="fold"),
            BandPaceGate(side="fold"),
            ContinuingTrendGate(side="fold"),
            CandleColourGate(side="fold"),
        ],
        side="fold",
    )
