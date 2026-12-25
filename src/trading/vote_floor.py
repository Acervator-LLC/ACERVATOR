"""``position_boost``, ``count_hunger_candle`` and ``side_floors`` give every caller the floor each side's TA vote must clear."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from .container.config import (
    HUNGER_SKEW_MAX_DEFAULT,
    as_finite_float,
    hunger_gain_per_candle,
)
from .indicators.bb_proximity import BBProximityResult
from .indicators.types import Signal, SignalDirection
from .ta_engine import three_indicator_floor
from .target_bands import at_target_dust_band
from .vote_boost import DEEPER_WAY, FOLD_SIDE, SCRUM_SIDE, TURN_WAY

#: The floor ``confidence_floor`` eases by the boost and the hunger skew.
TA_CONFIDENCE_FLOOR = 0.25

#: The band positions ``side_frame`` reads as the upper band, its reflection the lower band, and the middle.
UPPER_ZONE_FLOOR = 0.75
LOWER_ZONE_CEILING = 1.0 - UPPER_ZONE_FLOOR
MIDDLE_ZONE = (0.35, 0.65)

#: The voter favours ``position_boost`` sums, each read on one side's band and directions.
VORTEX_BAND_FAVOUR = 0.12
VORTEX_MIDDLE_FAVOUR = -0.05
VORTEX_MIN_CONFIDENCE = 0.5
MACD_BAND_FAVOUR = 0.08
MACD_MIDDLE_FAVOUR = -0.03
MACD_MIN_CONFIDENCE = 0.3
ICHIMOKU_BULL_FAVOUR = 0.05
ICHIMOKU_BEAR_FAVOUR = -0.05
STOCH_MIN_CONFIDENCE = 0.7
STOCH_TURN_FAVOUR = 0.10
STOCH_DEEPER_FAVOUR = -0.08

#: The swing favours ``position_boost`` adds after the voter favours.
SWING_DEEPER_BAND_FAVOUR = 0.05
SWING_DEEPER_MIDDLE_FAVOUR = -0.08
SWING_TURN_FAVOUR = 0.05
SWING_WINDOW = 20
SWING_CANDLES = SWING_WINDOW * 3

NO_FAVOUR = 0.0


@dataclass(frozen=True)
class SideFrame:
    """One side's read: ``at_band`` on its own band, ``in_middle``, and its ``deeper`` and ``turn`` directions."""

    at_band: bool
    in_middle: bool
    deeper: SignalDirection
    turn: SignalDirection


def side_frame(band_position: float, side: str) -> SideFrame:
    """``side``'s frame at ``band_position``: ``SCRUM_SIDE`` over ``UPPER_ZONE_FLOOR``, ``FOLD_SIDE`` under ``LOWER_ZONE_CEILING``."""
    deeper, turn = DEEPER_WAY[side], TURN_WAY[side]
    position = float(band_position)
    if side == SCRUM_SIDE:
        at_band = position > UPPER_ZONE_FLOOR
    else:
        at_band = position < LOWER_ZONE_CEILING
    in_middle = MIDDLE_ZONE[0] <= position <= MIDDLE_ZONE[1]
    return SideFrame(at_band, in_middle, deeper, turn)


def swing_trend(candles: Any) -> Optional[SignalDirection]:
    """``BULLISH`` when the newest ``SWING_WINDOW`` candles top the window before in high and low, ``BEARISH`` when both fall."""
    held = list(candles or [])
    if len(held) < SWING_CANDLES:
        return None
    highs = [float(one.high) for one in held[-SWING_CANDLES:]]
    lows = [float(one.low) for one in held[-SWING_CANDLES:]]
    recent_high = max(highs[-SWING_WINDOW:])
    prior_high = max(highs[-SWING_WINDOW * 2 : -SWING_WINDOW])
    recent_low = min(lows[-SWING_WINDOW:])
    prior_low = min(lows[-SWING_WINDOW * 2 : -SWING_WINDOW])
    if recent_high > prior_high and recent_low > prior_low:
        return SignalDirection.BULLISH
    if recent_high < prior_high and recent_low < prior_low:
        return SignalDirection.BEARISH
    return None


def swing_favour(candles: Any, frame: SideFrame) -> float:
    """The ``swing_trend`` favour: a ``frame.deeper`` trend at the band or in the middle, a ``frame.turn`` trend anywhere."""
    trend = swing_trend(candles)
    if trend == frame.deeper:
        if frame.at_band:
            return SWING_DEEPER_BAND_FAVOUR
        return SWING_DEEPER_MIDDLE_FAVOUR if frame.in_middle else NO_FAVOUR
    if trend == frame.turn:
        return SWING_TURN_FAVOUR
    return NO_FAVOUR


def vortex_favour(signal: Signal, frame: SideFrame) -> float:
    """The vortex favour, on a ``frame.deeper`` vote, over ``VORTEX_MIN_CONFIDENCE`` at the band."""
    if signal.direction != frame.deeper:
        return NO_FAVOUR
    if frame.at_band and signal.confidence > VORTEX_MIN_CONFIDENCE:
        return VORTEX_BAND_FAVOUR
    return VORTEX_MIDDLE_FAVOUR if frame.in_middle else NO_FAVOUR


def macd_favour(signal: Signal, frame: SideFrame) -> float:
    """The macd favour, on a ``frame.deeper`` vote, over ``MACD_MIN_CONFIDENCE`` at the band."""
    if signal.direction != frame.deeper:
        return NO_FAVOUR
    if frame.at_band and signal.confidence > MACD_MIN_CONFIDENCE:
        return MACD_BAND_FAVOUR
    return MACD_MIDDLE_FAVOUR if frame.in_middle else NO_FAVOUR


def ichimoku_favour(signal: Signal, frame: SideFrame) -> float:
    """The ichimoku favour, one value per direction on either side and no band zone."""
    del frame
    if signal.direction == SignalDirection.BULLISH:
        return ICHIMOKU_BULL_FAVOUR
    if signal.direction == SignalDirection.BEARISH:
        return ICHIMOKU_BEAR_FAVOUR
    return NO_FAVOUR


def stochastic_favour(signal: Signal, frame: SideFrame) -> float:
    """The stochastic_rsi favour over ``STOCH_MIN_CONFIDENCE``: a ``frame.turn`` vote eases, a ``frame.deeper`` vote tightens."""
    if signal.confidence <= STOCH_MIN_CONFIDENCE:
        return NO_FAVOUR
    if signal.direction == frame.turn:
        return STOCH_TURN_FAVOUR
    return STOCH_DEEPER_FAVOUR if signal.direction == frame.deeper else NO_FAVOUR


#: The four voters ``position_boost`` reads, by indicator name.
VOTER_FAVOURS: dict[str, Callable[[Signal, SideFrame], float]] = {
    "vortex": vortex_favour,
    "macd": macd_favour,
    "ichimoku": ichimoku_favour,
    "stochastic_rsi": stochastic_favour,
}


def position_boost(
    signals: Sequence[Signal], band_position: float, candles: Any, side: str
) -> float:
    """``side``'s ``VOTER_FAVOURS`` readings of ``signals`` at ``band_position``, then its ``swing_favour`` of ``candles``, summed."""
    frame = side_frame(band_position, side)
    boost = NO_FAVOUR
    for one in signals:
        favour = VOTER_FAVOURS.get(one.indicator)
        if favour is not None:
            boost += favour(one, frame)
    return boost + swing_favour(candles, frame)


@dataclass(frozen=True)
class SidePair:
    """One figure per side: ``scrum`` for the bullish read a sale needs, ``fold`` for the bearish read a buy needs."""

    scrum: float
    fold: float


def side_boosts(
    signals: Sequence[Signal], band_position: float, candles: Any
) -> SidePair:
    """``position_boost`` of ``signals`` at ``band_position`` for ``SCRUM_SIDE`` and for ``FOLD_SIDE``."""
    return SidePair(
        position_boost(signals, band_position, candles, SCRUM_SIDE),
        position_boost(signals, band_position, candles, FOLD_SIDE),
    )


@dataclass(frozen=True)
class HungerCount:
    """The idle ``candles`` counted in the dead zone, and the ``stamp`` of the newest one."""

    candles: int = 0
    stamp: float = 0.0


def in_hunger_zone(
    delta: float,
    price: float,
    band: Optional[BBProximityResult],
    *,
    distance_clear: bool,
) -> bool:
    """Report whether ``distance_clear`` holds and ``price`` sits inside ``band`` on
    the side ``delta`` needs: under ``upper``, over ``lower``."""
    if not distance_clear or band is None:
        return False
    if delta > 0:
        return price < band.upper
    if delta < 0:
        return price > band.lower
    return False


def count_hunger_candle(
    held: HungerCount, candles: Sequence[Any], *, in_zone: bool
) -> HungerCount:
    """``held`` plus one candle for each newer ``candles[-1]`` stamp ``in_zone``; the first stamp only anchors."""
    if not in_zone:
        return held
    try:
        stamp = float(getattr(candles[-1], "timestamp", 0) or 0) if candles else 0.0
    except (TypeError, ValueError):
        return held
    if not math.isfinite(stamp) or stamp <= held.stamp:
        return held
    if held.stamp > 0.0:
        return HungerCount(held.candles + 1, stamp)
    return HungerCount(held.candles, stamp)


def next_hunger(
    held: HungerCount,
    candles: Sequence[Any],
    delta: float,
    price: float,
    band: Optional[BBProximityResult],
    *,
    distance_clear: bool,
    target_usd: float,
) -> HungerCount:
    """``HungerCount()`` inside ``at_target_dust_band`` of ``target_usd``, else ``count_hunger_candle`` by ``in_hunger_zone``."""
    if abs(delta) <= at_target_dust_band(target_usd):
        return HungerCount()
    zone = in_hunger_zone(delta, price, band, distance_clear=distance_clear)
    return count_hunger_candle(held, candles, in_zone=zone)


def hunger_skew(config: Any, idle_candles: int) -> float:
    """``idle_candles`` times ``hunger_gain_per_candle`` of ``config``, capped at its ``hunger_skew_max``; else 0.0."""
    gain = as_finite_float(hunger_gain_per_candle(config))
    ceiling = as_finite_float(
        getattr(config, "hunger_skew_max", HUNGER_SKEW_MAX_DEFAULT)
    )
    if gain is None or ceiling is None or gain <= 0.0 or ceiling <= 0.0:
        return 0.0
    return min(ceiling, idle_candles * gain)


def confidence_floor(
    signals: Sequence[Signal], boost: float, hunger: float = 0.0
) -> float:
    """``three_indicator_floor`` of ``TA_CONFIDENCE_FLOOR`` over one plus ``boost`` and ``hunger``; infinity at -1 or below."""
    denominator = 1.0 + (boost + hunger)
    if denominator <= 0.0:
        return math.inf
    eased = (
        TA_CONFIDENCE_FLOOR
        if math.isnan(denominator)
        else TA_CONFIDENCE_FLOOR / denominator
    )
    return three_indicator_floor(eased, signals)


def side_floors(
    signals: Sequence[Signal], boosts: SidePair, hunger: float = 0.0
) -> SidePair:
    """``confidence_floor`` of each side of ``boosts`` with ``hunger``, the floors ``vote_sides`` reads."""
    return SidePair(
        confidence_floor(signals, boosts.scrum, hunger),
        confidence_floor(signals, boosts.fold, hunger),
    )
