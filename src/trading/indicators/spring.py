"""Wyckoff's spring, read against a trading range from the candles alone."""

from __future__ import annotations

from collections.abc import Sequence

from .types import Candle

#: The candles of the trading range behind a candle, and the newest candles a spring stands in.
LOOKBACK = 30


def _springs_at(held: list[Candle], at: int, lookback: int) -> bool:
    """True where ``held[at]`` springs under the range of the ``lookback`` candles before it and no later low undercuts it."""
    span = held[at - lookback : at]
    one = held[at]
    if not (one.volume_reported and all(c.volume_reported for c in span)):
        return False
    support = min(c.low for c in span)
    resistance = max(c.high for c in span)
    if not one.low < support < one.close <= resistance:
        return False
    if not one.volume < sum(c.volume for c in span) / lookback:
        return False
    return all(c.low >= one.low for c in held[at + 1 :])


def detect_volume_confirmed_spring(
    candles: Sequence[Candle], lookback: int = LOOKBACK
) -> bool:
    """True while a low-volume spring under its prior ``lookback`` candles' range stands in the newest ``lookback`` candles."""
    held = list(candles[-2 * lookback :])
    return any(
        _springs_at(held, at, lookback)
        for at in range(max(lookback, len(held) - lookback), len(held))
    )
