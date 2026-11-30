"""``fill_empty_intervals`` fills the intervals a candle answer skips, and ``FeedRead`` names what one candle fetch answered."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from .indicators.types import Candle
from .ta_engine import MIN_CANDLES_FOR_TA

VOTE_CANDLES: int = 100
"""Intervals of its TA timeframe a vote asks the venue for and reads."""

FEED_FAILED: str = "fetch_failed"
"""The ``FeedRead.cause`` of a fetch that raised."""

FEED_SHORT: str = "too_few_candles"
"""The ``FeedRead.cause`` of an answer under ``MIN_CANDLES_FOR_TA`` intervals."""


def no_trade_candle(prior: Candle, timestamp: float) -> Candle:
    """The candle at ``timestamp`` with ``prior.close`` as open, high, low and close, and volume 0."""
    close = prior.close
    return Candle(
        timestamp=timestamp, open=close, high=close, low=close, close=close, volume=0.0
    )


def fill_empty_intervals(
    candles: Sequence[Candle], timeframe_ms: float, count: int
) -> list[Candle]:
    """The newest ``count`` intervals of ``candles``, with ``no_trade_candle`` in each interval between two of them."""
    held = list(candles)
    if count <= 0 or not held:
        return []
    if not (math.isfinite(timeframe_ms) and timeframe_ms > 0.0):
        return held[-count:]
    oldest_ms = held[-1].timestamp - timeframe_ms * (count - 1)
    series: list[Candle] = []
    for candle in held:
        if series:
            prior = series[-1]
            steps = int((candle.timestamp - prior.timestamp) // timeframe_ms)
            first = max(1, math.ceil((oldest_ms - prior.timestamp) / timeframe_ms))
            series.extend(
                no_trade_candle(prior, prior.timestamp + timeframe_ms * step)
                for step in range(first, steps)
            )
        series.append(candle)
    return [candle for candle in series if candle.timestamp >= oldest_ms]


@dataclass(frozen=True)
class FeedRead:
    """One candle fetch at ``timeframe``: ``sent`` candles over ``intervals``, or the ``error`` it raised."""

    timeframe: str
    asked: int
    sent: int = 0
    intervals: int = 0
    error: str = ""

    @classmethod
    def failed(cls, timeframe: str, asked: int, exc: BaseException) -> FeedRead:
        """The read of a fetch that raised ``exc``, named by its type and message."""
        return cls(timeframe, asked, error=f"{type(exc).__name__}: {exc}")

    @property
    def votes(self) -> bool:
        """True where the fetch answered ``MIN_CANDLES_FOR_TA`` intervals or more."""
        return not self.error and self.intervals >= MIN_CANDLES_FOR_TA

    @property
    def filled(self) -> int:
        """Intervals ``fill_empty_intervals`` added to the ``sent`` candles."""
        return max(0, self.intervals - self.sent)

    def kind(self) -> str:
        """``FEED_FAILED``, ``FEED_SHORT``, ``filled`` or ``full``: the answer each ``line`` wording covers."""
        if self.error:
            return FEED_FAILED
        if not self.votes:
            return FEED_SHORT
        return "filled" if self.filled else "full"

    def line(self) -> str:
        """The Trading Gate Activity line for this read, empty for a full answer."""
        need = MIN_CANDLES_FOR_TA
        frame = self.timeframe
        if self.error:
            return (
                f"TA NOT READ: the {frame} candle fetch failed ({self.error}). "
                f"No vote and no trade until a fetch answers."
            )
        if self.sent == 0:
            return (
                f"TA WAITS: the venue sent no {frame} candle for the last "
                f"{self.asked} intervals, and a vote needs {need}."
            )
        if not self.votes:
            return (
                f"TA WAITS: the venue sent {self.sent} {frame} candles over "
                f"{self.intervals} intervals, and a vote needs {need}. A market "
                f"listed fewer than {need} intervals ago waits until it has them."
            )
        if self.filled:
            return (
                f"TA FILLED: the venue sent {self.sent} {frame} candles over "
                f"{self.intervals} intervals. The {self.filled} intervals with no "
                f"trade read at the close before them, so the vote reads all "
                f"{self.intervals}."
            )
        return ""

    def tick_exit(self) -> str:
        """The gate record's quiet exit for a read that gives no vote."""
        if self.error:
            return f"no-ta-summary(fetch failed: {self.error.split(':', 1)[0]})"
        return (
            f"no-ta-summary({self.sent} candles over {self.intervals} intervals"
            f"<{MIN_CANDLES_FOR_TA})"
        )

    def cause(self) -> tuple[str, dict]:
        """The TA-IVP's empty-state cause and its figures for this read, empty where it votes."""
        if self.error:
            return FEED_FAILED, {"error": self.error, "timeframe": self.timeframe}
        if not self.votes:
            return FEED_SHORT, {
                "candles": self.intervals,
                "sent": self.sent,
                "timeframe": self.timeframe,
            }
        return "", {}
