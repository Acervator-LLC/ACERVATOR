"""The zone's trading logic: one boost from four readings, and ``zone_timing``.

Inside the BB Tolerance zone ``zone_timing`` reads the panel's vote to wait while price
goes deeper, or to re-zero the Target Delta now as it slips out. ``zone_side_boost`` raises
the bar for waiting by Max Cartridge Size, BB Proximity, the Landing Strip and successive closes;
``ScrummingBot.tick``, ``tape_context`` and ``paper_tape_context`` call both. ``VotingEngine.compute_all`` tallies
``colour_turn_signals`` on every vote, so a ``COLOUR_TURNS`` reversal votes its way outside the zone too.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Optional

from .indicators import adx, macd, stochastic_rsi, vortex
from .indicators.bb_proximity import PanelBand, panel_band
from .indicators.types import Signal, SignalDirection

SCRUM_SIDE: str = "scrum"
FOLD_SIDE: str = "fold"

DEEPER_WAY: dict[str, SignalDirection] = {
    SCRUM_SIDE: SignalDirection.BULLISH,
    FOLD_SIDE: SignalDirection.BEARISH,
}
"""The vote direction that carries price deeper into each side's zone."""

TURN_WAY: dict[str, SignalDirection] = {
    SCRUM_SIDE: SignalDirection.BEARISH,
    FOLD_SIDE: SignalDirection.BULLISH,
}
"""The vote direction of price turning back out of each side's zone."""

REVERSAL_READINGS: dict[str, Callable[[Mapping[str, Any], bool], bool]] = {
    "vortex": vortex.reversal_reading,
    "macd": macd.reversal_reading,
    "stochastic_rsi": stochastic_rsi.reversal_reading,
    "adx": adx.reversal_reading,
}
"""Each indicator's own early reversal reading of its details, at the lower band when its flag is True."""

COLOUR_TURNS: dict[str, Callable[[Mapping[str, Any]], Optional[SignalDirection]]] = {
    "macd": macd.colour_turn,
}
"""Each indicator's own colour-change reversal of its details, read on every vote."""

ZONE_DEEPER: str = "deeper"
ZONE_SLIPPING: str = "slipping"

BULLSEYE_TOUCH_SHARE: float = 0.005
"""A close within this share of the band counts as a BB Bullseye touch."""

BULLSEYE_WICK_SHARE: float = 0.002
"""A wick within this share of the band counts as a BB Bullseye touch."""

TOUCH_CLOSE: str = "close"
TOUCH_WICK: str = "wick"

CLOSES_TO_GO: int = 2
"""The successive closes at which ``close_steps`` counts its first step."""


@dataclass(frozen=True)
class BoostFigures:
    """The three Settings figures, each a percent: at a full cartridge, at the band edge, per tapering candle."""

    cartridge_pct: float = 0.0
    proximity_pct: float = 0.0
    landing_strip_pct: float = 0.0


@dataclass(frozen=True)
class BoostScales:
    """One side's scales: the Target Delta's share of Max Cartridge Size, band closeness, tapering candles and close steps."""

    cartridge: float = 0.0
    proximity: float = 0.0
    taper_steps: int = 0
    close_steps: int = 0


@dataclass(frozen=True)
class SideBoost:
    """``side_boost``'s answer: the voters the deeper way, the summed share and its scales."""

    voters: int
    share: float
    scales: BoostScales = BoostScales()


@dataclass(frozen=True)
class ZoneTiming:
    """``zone_timing``'s answer: ``ZONE_DEEPER`` or ``ZONE_SLIPPING``, the bar, the boost, and the vote it read."""

    reading: str
    bar: float
    boost: SideBoost
    direction: Optional[SignalDirection] = None
    confidence: float = 0.0


def _share_of(pct: Any) -> float:
    """``pct`` percent as a share; 0.0 for a negative, non-finite or unreadable figure."""
    try:
        value = float(pct)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(value) or value < 0.0:
        return 0.0
    return value / 100.0


def boost_figures(config: Any) -> BoostFigures:
    """The ``cartridge_boost_pct``, ``proximity_boost_pct`` and ``landing_strip_boost_pct`` ``config`` holds."""
    return BoostFigures(
        cartridge_pct=_share_of(getattr(config, "cartridge_boost_pct", 0.0)) * 100.0,
        proximity_pct=_share_of(getattr(config, "proximity_boost_pct", 0.0)) * 100.0,
        landing_strip_pct=_share_of(getattr(config, "landing_strip_boost_pct", 0.0))
        * 100.0,
    )


def voters_the_deeper_way(signals: Sequence[Signal], side: str) -> int:
    """Unabstained ``signals`` voting ``DEEPER_WAY[side]``."""
    way = DEEPER_WAY[side]
    return sum(
        1 for signal in signals if not signal.abstained and signal.direction == way
    )


def cartridge_scale(delta: float, threshold_usd: float) -> float:
    """The Target Delta ``delta`` as a share of ``threshold_usd``, 1.0 there and more past it; 0.0 with no threshold."""
    if not (math.isfinite(delta) and math.isfinite(threshold_usd)):
        return 0.0
    if threshold_usd <= 0.0:
        return 0.0
    return abs(delta) / threshold_usd


def band_touch(band: PanelBand | None, side: str, high: float, low: float) -> str:
    """BB Bullseye: ``TOUCH_CLOSE`` for ``band.close`` within ``BULLSEYE_TOUCH_SHARE`` of the ``side`` band, ``TOUCH_WICK`` for the wick within ``BULLSEYE_WICK_SHARE``, else empty."""
    if band is None:
        return ""
    edge = band.upper if side == SCRUM_SIDE else band.lower
    if edge <= 0.0:
        return ""
    if abs(band.close - edge) / edge < BULLSEYE_TOUCH_SHARE:
        return TOUCH_CLOSE
    if side == SCRUM_SIDE:
        wick = high >= edge * (1.0 - BULLSEYE_WICK_SHARE)
    else:
        wick = low <= edge * (1.0 + BULLSEYE_WICK_SHARE)
    return TOUCH_WICK if wick else ""


def proximity_scale(
    band: PanelBand | None, side: str, tolerance_pct: float, touching: bool
) -> float:
    """How close ``band.close`` sits to the ``side`` band in ``tolerance_pct`` of price: 1.0 at the edge or ``touching``, more past it."""
    if band is None or not math.isfinite(tolerance_pct) or tolerance_pct <= 0.0:
        return 0.0
    if side == SCRUM_SIDE:
        gap = band.upper - band.close
    else:
        gap = band.close - band.lower
    gap_pct = gap / band.close * 100.0
    closeness = max(0.0, 1.0 - gap_pct / tolerance_pct)
    return max(closeness, 1.0) if touching else closeness


def landing_strip_steps(run: int, minimum: int) -> int:
    """``run`` tapering candles as Landing Strip steps; 0 under Landing Strip Candles ``minimum``."""
    return int(run) if int(run) >= max(1, int(minimum)) else 0


def close_steps(run: int) -> int:
    """``run`` successive closes as steps: one at ``CLOSES_TO_GO``, one more for each close past it, else 0."""
    return max(0, int(run) - CLOSES_TO_GO + 1)


def close_step_share() -> float:
    """The share one ``close_steps`` step adds: ``BOOST_PCT_MAX``, past which the bar tops confidence 1.0 at the lowest line."""
    from .container.config import BOOST_PCT_MAX

    return _share_of(BOOST_PCT_MAX)


def boost_share(scales: BoostScales, figures: BoostFigures) -> float:
    """Each figure times its scale, and ``close_step_share`` per close step, summed, as a share."""
    return (
        _share_of(figures.cartridge_pct) * scales.cartridge
        + _share_of(figures.proximity_pct) * scales.proximity
        + _share_of(figures.landing_strip_pct) * scales.taper_steps
        + close_step_share() * scales.close_steps
    )


def side_boost(
    side: str, signals: Sequence[Signal], scales: BoostScales, figures: BoostFigures
) -> SideBoost:
    """``boost_share`` of ``scales`` at ``figures``, with the ``signals`` voting ``side``'s deeper way."""
    return SideBoost(
        voters=voters_the_deeper_way(signals, side),
        share=boost_share(scales, figures),
        scales=scales,
    )


def zone_side_boost(
    side: str,
    signals: Sequence[Signal],
    *,
    band: PanelBand | None,
    tolerance_pct: float,
    high: float,
    low: float,
    cartridge: float,
    taper_run: int,
    taper_minimum: int,
    close_run: int,
    figures: BoostFigures,
) -> SideBoost:
    """``side_boost`` over the scales ``side`` reads off ``band``, the newest ``high`` and ``low``, ``cartridge``, ``taper_run`` and ``close_run``."""
    touching = bool(band_touch(band, side, high, low))
    scales = BoostScales(
        cartridge=cartridge,
        proximity=proximity_scale(band, side, tolerance_pct, touching),
        taper_steps=landing_strip_steps(taper_run, taper_minimum),
        close_steps=close_steps(close_run),
    )
    return side_boost(side, signals, scales, figures)


def zone_timing(
    side: str,
    direction: Optional[SignalDirection],
    confidence: float,
    line: float,
    boost: SideBoost,
) -> ZoneTiming:
    """``ZONE_DEEPER`` while the vote points ``DEEPER_WAY[side]`` at ``line`` times one plus ``boost.share`` or more, else ``ZONE_SLIPPING``."""
    bar = line * (1.0 + boost.share)
    finite = math.isfinite(confidence) and math.isfinite(bar)
    deeper = finite and direction == DEEPER_WAY[side] and confidence >= bar
    return ZoneTiming(
        reading=ZONE_DEEPER if deeper else ZONE_SLIPPING,
        bar=bar,
        boost=boost,
        direction=direction,
        confidence=confidence,
    )


def timing_fields(timing: ZoneTiming) -> dict[str, Any]:
    """The ``GateContext`` fields ``ZoneTimingGate`` reads off ``timing``: its bar, and its vote's direction and confidence."""
    return {
        "zone_bar": float(timing.bar),
        "zone_direction_name": (
            timing.direction.name if timing.direction is not None else ""
        ),
        "zone_confidence": float(timing.confidence),
    }


def radar_signals(signals: Sequence[Signal], side: str) -> list[Signal]:
    """``signals``, each voting ``DEEPER_WAY[side]`` whose ``REVERSAL_READINGS`` entry reads a reversal turned to ``TURN_WAY[side]``."""
    at_low = side == FOLD_SIDE
    read: list[Signal] = []
    for signal in signals:
        reading = REVERSAL_READINGS.get(signal.indicator)
        turns = (
            reading is not None
            and not signal.abstained
            and signal.direction == DEEPER_WAY[side]
            and reading(signal.details or {}, at_low)
        )
        read.append(replace(signal, direction=TURN_WAY[side]) if turns else signal)
    return read


def turn_proximity(band: PanelBand, way: SignalDirection) -> float:
    """``band.close`` as %B toward the band a ``way`` turn leaves: 1.0 at or past it, 0.0 at the far band."""
    position = (band.close - band.lower) / (band.upper - band.lower)
    near = 1.0 - position if way == SignalDirection.BULLISH else position
    return min(1.0, max(0.0, near))


def colour_turn_signals(signals: Sequence[Signal]) -> list[Signal]:
    """``signals``, each ``COLOUR_TURNS`` reversal voting its way at ``turn_proximity`` or its own confidence, the larger."""
    band = panel_band(signals)
    if band is None:
        return list(signals)
    read: list[Signal] = []
    for signal in signals:
        reading = COLOUR_TURNS.get(signal.indicator)
        way = None
        if reading is not None and not signal.abstained:
            way = reading(signal.details or {})
        if way is None:
            read.append(signal)
            continue
        own = signal.confidence if signal.direction == way else 0.0
        if not math.isfinite(own):
            own = 0.0
        weighed = max(own, turn_proximity(band, way))
        read.append(replace(signal, direction=way, confidence=weighed))
    return read


def zone_visit(
    open_side: str, upper: bool, lower: bool, delta: float, past_interval: bool
) -> tuple[str, str]:
    """``(open, late)``: the side whose zone visit stays open after this read, and the side taking a late turn now.

    A visit opens inside a side's zone with ``past_interval``; the first read after price leaves it, with ``open_side`` still the Target Delta's side, is that side's late turn.
    """
    if not past_interval:
        return ("", "")
    if upper and delta > 0:
        return (SCRUM_SIDE, "")
    if lower and delta < 0:
        return (FOLD_SIDE, "")
    if open_side == SCRUM_SIDE and delta > 0:
        return ("", SCRUM_SIDE)
    if open_side == FOLD_SIDE and delta < 0:
        return ("", FOLD_SIDE)
    return ("", "")


@dataclass(frozen=True)
class ZoneRead:
    """``read_zone``'s answer: each side's zone flag and ``zone_timing``, the panel band, the vote's line, ``delta`` and ``tolerance_pct``."""

    upper: bool
    lower: bool
    scrum: ZoneTiming
    fold: ZoneTiming
    band: PanelBand | None
    line: float
    delta: float = 0.0
    tolerance_pct: float = 0.0

    @property
    def scrum_deeper(self) -> bool:
        """True inside the upper zone while ``scrum`` reads ``ZONE_DEEPER``."""
        return self.upper and self.scrum.reading == ZONE_DEEPER

    @property
    def fold_deeper(self) -> bool:
        """True inside the lower zone while ``fold`` reads ``ZONE_DEEPER``."""
        return self.lower and self.fold.reading == ZONE_DEEPER


def read_zone(
    signals: Sequence[Signal],
    direction: Optional[SignalDirection],
    confidence: float,
    delta: float,
    candles: Sequence[Any],
    *,
    tolerance_pct: float,
    taper_minimum: int,
    figures: BoostFigures,
    cartridge: float = 0.0,
) -> ZoneRead:
    """The BB Tolerance zone off ``panel_band``, and each side's ``zone_timing`` of ``radar_signals`` at ``direction`` where none turns, with ``successive_closes`` over the candles before the newest, the forming one."""
    from .band_touch import successive_closes
    from .indicators.bb_proximity import band_zone
    from .indicators.bollinger import BollingerBands
    from .indicators.landing_strip import tapering_run
    from .ta_engine import collate, three_indicator_floor

    band = panel_band(signals)
    upper, lower = band_zone(band, delta, tolerance_pct)
    line = three_indicator_floor(0.0, signals)
    held = list(candles)
    closed = held[:-1]
    bands = BollingerBands().bands(closed)
    run = tapering_run(held) if held else 0
    high = float(held[-1].high) if held else 0.0
    low = float(held[-1].low) if held else 0.0

    def timing(side: str) -> ZoneTiming:
        radar = radar_signals(signals, side)
        boost = zone_side_boost(
            side,
            radar,
            band=band,
            tolerance_pct=tolerance_pct,
            high=high,
            low=low,
            cartridge=cartridge,
            taper_run=run,
            taper_minimum=taper_minimum,
            close_run=successive_closes(closed, bands, side, tolerance_pct),
            figures=figures,
        )
        if all(read is one for read, one in zip(radar, signals)):
            return zone_timing(side, direction, confidence, line, boost)
        tally = collate(radar)
        return zone_timing(
            side, tally.consensus_direction, tally.consensus_confidence, line, boost
        )

    return ZoneRead(
        upper=upper,
        lower=lower,
        scrum=timing(SCRUM_SIDE),
        fold=timing(FOLD_SIDE),
        band=band,
        line=line,
        delta=float(delta),
        tolerance_pct=float(tolerance_pct),
    )


ZONE_OUTSIDE: str = "outside"
ZONE_WAITING: str = "waiting"
ZONE_TRADE_NOW: str = "trade now"
ZONE_FIRED: str = "fired"
ZONE_LATE_TURN: str = "late turn"
ZONE_HELD: str = "held"

ZONE_NOT_READ: str = "not read"
ZONE_OFF_SIDE: str = "off the zone"
ZONE_UNDER_INTERVAL: str = "under the interval"


@dataclass(frozen=True)
class MeterAnchor:
    """The previous trade the Timing row measures from: its fill ``price``, whether the next re-zero ``opposes`` it, the two distances, the Target Delta's ``interval_share``, the distance holds' verdict and the band contact."""

    price: float = 0.0
    opposes: bool = False
    motd_pct: float = 0.0
    extended_pct: float = 0.0
    interval_share: float = 0.0
    distance_met: bool = True
    touched: bool = False


@dataclass(frozen=True)
class ZoneState:
    """``zone_state``'s answer: the state, its reason or side, the vote, the gap, the holding gate, ``zone_figures`` of the read and its ``meter`` anchor."""

    state: str = ZONE_OUTSIDE
    reason: str = ZONE_NOT_READ
    side: str = ""
    direction: str = ""
    confidence: float = 0.0
    bar: float = 0.0
    line: float = 0.0
    boost: float = 0.0
    gap: float = 0.0
    hold: str = ""
    delta: float = 0.0
    price: float = 0.0
    upper: float = 0.0
    lower: float = 0.0
    tolerance_pct: float = 0.0
    in_zone: bool = False
    meter: MeterAnchor = MeterAnchor()


def zone_figures(zone: ZoneRead) -> dict[str, Any]:
    """The ``delta``, the panel band's ``close``, ``upper`` and ``lower``, ``tolerance_pct`` and the zone test ``zone`` read."""
    band = zone.band
    return {
        "delta": float(zone.delta),
        "price": band.close if band is not None else 0.0,
        "upper": band.upper if band is not None else 0.0,
        "lower": band.lower if band is not None else 0.0,
        "tolerance_pct": float(zone.tolerance_pct),
        "in_zone": bool(zone.upper or zone.lower),
    }


def zone_state(
    zone: ZoneRead,
    *,
    past_interval: bool,
    late_side: str,
    scrum: tuple[bool, Sequence[str]],
    fold: tuple[bool, Sequence[str]],
    meter: MeterAnchor = MeterAnchor(),
) -> ZoneState:
    """One read's ``ZoneState`` from ``zone``, its side's timing vote, ``late_side``, each chain's ``(should_fire, blocked gate names)`` and the ``meter`` anchor."""
    from .gate_chain import ZoneTimingGate

    figures = {**zone_figures(zone), "meter": meter}
    if late_side in DEEPER_WAY:
        side = late_side
    elif zone.upper:
        side = SCRUM_SIDE
    elif zone.lower:
        side = FOLD_SIDE
    else:
        return ZoneState(reason=ZONE_OFF_SIDE, line=zone.line, **figures)
    timing = zone.scrum if side == SCRUM_SIDE else zone.fold
    read = ZoneState(
        reason=ZONE_UNDER_INTERVAL,
        side=side,
        direction=timing.direction.name if timing.direction is not None else "",
        confidence=float(timing.confidence),
        bar=timing.bar,
        line=zone.line,
        boost=timing.boost.share,
        **figures,
    )
    if not past_interval:
        return read
    fired, blocked = scrum if side == SCRUM_SIDE else fold
    if fired:
        state = ZONE_LATE_TURN if side == late_side else ZONE_FIRED
        return replace(read, state=state, reason="")
    deeper = zone.scrum_deeper if side == SCRUM_SIDE else zone.fold_deeper
    gap = max(0.0, read.confidence - timing.bar) if deeper else 0.0
    waiting_gate = {
        SCRUM_SIDE: ZoneTimingGate("scrum").name,
        FOLD_SIDE: ZoneTimingGate("fold").name,
    }[side]
    holds = [name for name in blocked if name != waiting_gate]
    if deeper and not holds:
        return replace(read, state=ZONE_WAITING, reason="", gap=gap)
    named = holds or list(blocked)
    return replace(
        read, state=ZONE_HELD, reason="", gap=gap, hold=named[0] if named else ""
    )
