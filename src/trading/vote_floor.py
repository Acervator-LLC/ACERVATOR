"""``position_boost``, ``count_hunger_candle`` and ``confidence_floor`` give every caller the floor its TA vote must clear."""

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

#: The floor ``confidence_floor`` eases by the boost and the hunger skew.
TA_CONFIDENCE_FLOOR = 0.25

#: The band positions ``position_boost`` reads as the upper band and the middle.
UPPER_ZONE_FLOOR = 0.75
MIDDLE_ZONE = (0.35, 0.65)

#: The voter favours ``position_boost`` sums.
VORTEX_UPPER_FAVOUR = 0.12
VORTEX_MIDDLE_FAVOUR = -0.05
VORTEX_MIN_CONFIDENCE = 0.5
MACD_UPPER_FAVOUR = 0.08
MACD_MIDDLE_FAVOUR = -0.03
MACD_MIN_CONFIDENCE = 0.3
ICHIMOKU_BULL_FAVOUR = 0.05
ICHIMOKU_BEAR_FAVOUR = -0.05
STOCH_MIN_CONFIDENCE = 0.7
STOCH_BEAR_FAVOUR = 0.10
STOCH_BULL_FAVOUR = -0.08

#: The swing favours ``position_boost`` adds after the voter favours.
SWING_UPTREND_UPPER_FAVOUR = 0.05
SWING_UPTREND_MIDDLE_FAVOUR = -0.08
SWING_DOWNTREND_FAVOUR = 0.05
SWING_WINDOW = 20
SWING_CANDLES = SWING_WINDOW * 3

NO_FAVOUR = 0.0


def swing_favour(candles: Any, at_upper: bool, in_middle: bool) -> float:
    """The higher-high and higher-low favour over three ``SWING_WINDOW`` windows."""
    held = list(candles or [])
    if len(held) < SWING_CANDLES:
        return NO_FAVOUR
    highs = [float(one.high) for one in held[-SWING_CANDLES:]]
    lows = [float(one.low) for one in held[-SWING_CANDLES:]]
    recent_high = max(highs[-SWING_WINDOW:])
    prior_high = max(highs[-SWING_WINDOW * 2 : -SWING_WINDOW])
    recent_low = min(lows[-SWING_WINDOW:])
    prior_low = min(lows[-SWING_WINDOW * 2 : -SWING_WINDOW])
    if recent_high > prior_high and recent_low > prior_low:
        if at_upper:
            return SWING_UPTREND_UPPER_FAVOUR
        return SWING_UPTREND_MIDDLE_FAVOUR if in_middle else NO_FAVOUR
    if recent_high < prior_high and recent_low < prior_low:
        return SWING_DOWNTREND_FAVOUR
    return NO_FAVOUR


def vortex_favour(signal: Signal, at_upper: bool, in_middle: bool) -> float:
    """The vortex favour, on a bullish vote at ``VORTEX_MIN_CONFIDENCE``."""
    if signal.direction != SignalDirection.BULLISH:
        return NO_FAVOUR
    if at_upper and signal.confidence > VORTEX_MIN_CONFIDENCE:
        return VORTEX_UPPER_FAVOUR
    return VORTEX_MIDDLE_FAVOUR if in_middle else NO_FAVOUR


def macd_favour(signal: Signal, at_upper: bool, in_middle: bool) -> float:
    """The macd favour, on a bullish vote at ``MACD_MIN_CONFIDENCE``."""
    if signal.direction != SignalDirection.BULLISH:
        return NO_FAVOUR
    if at_upper and signal.confidence > MACD_MIN_CONFIDENCE:
        return MACD_UPPER_FAVOUR
    return MACD_MIDDLE_FAVOUR if in_middle else NO_FAVOUR


def ichimoku_favour(signal: Signal, at_upper: bool, in_middle: bool) -> float:
    """The ichimoku favour, one value per direction and no band zone."""
    del at_upper, in_middle
    if signal.direction == SignalDirection.BULLISH:
        return ICHIMOKU_BULL_FAVOUR
    if signal.direction == SignalDirection.BEARISH:
        return ICHIMOKU_BEAR_FAVOUR
    return NO_FAVOUR


def stochastic_favour(signal: Signal, at_upper: bool, in_middle: bool) -> float:
    """The stochastic_rsi favour, above ``STOCH_MIN_CONFIDENCE`` only."""
    del at_upper, in_middle
    if signal.confidence <= STOCH_MIN_CONFIDENCE:
        return NO_FAVOUR
    if signal.direction == SignalDirection.BEARISH:
        return STOCH_BEAR_FAVOUR
    return (
        STOCH_BULL_FAVOUR if signal.direction == SignalDirection.BULLISH else NO_FAVOUR
    )


#: The four voters ``position_boost`` reads, by indicator name.
VOTER_FAVOURS: dict[str, Callable[[Signal, bool, bool], float]] = {
    "vortex": vortex_favour,
    "macd": macd_favour,
    "ichimoku": ichimoku_favour,
    "stochastic_rsi": stochastic_favour,
}


def position_boost(
    signals: Sequence[Signal], band_position: float, candles: Any
) -> float:
    """Each ``VOTER_FAVOURS`` reading of ``signals`` at ``band_position``, then ``swing_favour`` of ``candles``, summed."""
    position = float(band_position)
    at_upper = position > UPPER_ZONE_FLOOR
    in_middle = MIDDLE_ZONE[0] <= position <= MIDDLE_ZONE[1]
    boost = NO_FAVOUR
    for one in signals:
        favour = VOTER_FAVOURS.get(one.indicator)
        if favour is not None:
            boost += favour(one, at_upper, in_middle)
    return boost + swing_favour(candles, at_upper, in_middle)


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
