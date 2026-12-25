"""Bollinger's W-bottom, read against his bands from the candles alone."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from .helpers import _sma_tail, _stdev_tail
from .types import Candle

#: Bollinger's band window, in closes.
BAND_PERIOD = 20

#: Bollinger's band width each side of the middle, in population deviations.
BAND_DEVIATIONS = 2.0

#: The newest candles a W-bottom stands in.
LOOKBACK = 30


def _bands(candles: Sequence[Candle]) -> list[Optional[tuple[float, float]]]:
    """``(middle, lower)`` of each candle over ``BAND_PERIOD`` closes, ``None`` before that window fills."""
    closes = [one.close for one in candles]
    middles = _sma_tail(closes, BAND_PERIOD, tail=None)
    widths = _stdev_tail(closes, BAND_PERIOD, tail=None)
    return [
        (
            (middles[at], middles[at] - BAND_DEVIATIONS * widths[at])
            if at >= BAND_PERIOD - 1
            else None
        )
        for at in range(len(closes))
    ]


def _stands_from(held: list[Candle], bands: list, first: int, bounce: int) -> bool:
    """True where a W-bottom with its bounce high at ``bounce`` stands confirmed in ``held[first:]``."""
    if held[bounce].high < bands[bounce][0]:
        return False
    low_1 = min(range(first, bounce), key=lambda at: held[at].low)
    if not held[low_1].low < bands[low_1][1]:
        return False
    low_2 = min(range(bounce + 1, len(held)), key=lambda at: held[at].low)
    if not bands[low_2][1] < held[low_2].low < held[low_1].low:
        return False
    neckline = max(one.high for one in held[low_1 + 1 : low_2])
    return any(one.close > neckline for one in held[low_2 + 1 :])


def detect_w_bottom(candles: Sequence[Candle], lookback: int = LOOKBACK) -> bool:
    """True while a W-bottom, confirmed by a close over its middle high, stands in the newest ``lookback`` candles."""
    held = list(candles[-(lookback + BAND_PERIOD - 1) :])
    bands = _bands(held)
    first = max(BAND_PERIOD - 1, len(held) - lookback)
    return any(
        _stands_from(held, bands, first, bounce)
        for bounce in range(first + 1, len(held) - 2)
    )
