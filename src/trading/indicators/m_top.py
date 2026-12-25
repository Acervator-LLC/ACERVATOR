"""Bollinger's M-top, read against his bands from the candles alone."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from .helpers import _sma_tail, _stdev_tail
from .types import Candle

#: Bollinger's band window, in closes.
BAND_PERIOD = 20

#: Bollinger's band width each side of the middle, in population deviations.
BAND_DEVIATIONS = 2.0

#: The newest candles an M-top stands in.
LOOKBACK = 30


def _bands(candles: Sequence[Candle]) -> list[Optional[tuple[float, float]]]:
    """``(middle, upper)`` of each candle over ``BAND_PERIOD`` closes, ``None`` before that window fills."""
    closes = [one.close for one in candles]
    middles = _sma_tail(closes, BAND_PERIOD, tail=None)
    widths = _stdev_tail(closes, BAND_PERIOD, tail=None)
    return [
        (
            (middles[at], middles[at] + BAND_DEVIATIONS * widths[at])
            if at >= BAND_PERIOD - 1
            else None
        )
        for at in range(len(closes))
    ]


def _stands_from(held: list[Candle], bands: list, first: int, pullback: int) -> bool:
    """True where an M-top with its pullback low at ``pullback`` stands confirmed in ``held[first:]``."""
    if held[pullback].low > bands[pullback][0]:
        return False
    high_1 = max(range(first, pullback), key=lambda at: held[at].high)
    if not held[high_1].high > bands[high_1][1]:
        return False
    high_2 = max(range(pullback + 1, len(held)), key=lambda at: held[at].high)
    if not bands[high_2][1] > held[high_2].high > held[high_1].high:
        return False
    neckline = min(one.low for one in held[high_1 + 1 : high_2])
    return any(one.close < neckline for one in held[high_2 + 1 :])


def detect_m_top(candles: Sequence[Candle], lookback: int = LOOKBACK) -> bool:
    """True while an M-top, confirmed by a close under its middle low, stands in the newest ``lookback`` candles."""
    held = list(candles[-(lookback + BAND_PERIOD - 1) :])
    bands = _bands(held)
    first = max(BAND_PERIOD - 1, len(held) - lookback)
    return any(
        _stands_from(held, bands, first, pullback)
        for pullback in range(first + 1, len(held) - 2)
    )
