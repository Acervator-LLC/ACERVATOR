"""``fill_empty_intervals`` fills the intervals a candle answer skips, ``CandleRepairs`` reads past a bad candle, and ``FeedRead`` names what one candle fetch answered."""

from __future__ import annotations

import math
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

from .indicators.types import (
    Candle,
    CandleDomainError,
    candle_from_row,
    candle_without_volume,
)
from .ta_engine import MIN_CANDLES_FOR_TA

VOTE_CANDLES: int = 100
"""Intervals of its TA timeframe every voter but the Z-Score reads, the newest of a read."""

READ_CANDLES: int = 300
"""Intervals of its TA timeframe a read asks the venue for, the most one ccxt Coinbase candle request returns."""

FEED_FAILED: str = "fetch_failed"
"""The ``FeedRead.cause`` of a fetch that raised."""

FEED_SHORT: str = "too_few_candles"
"""The ``FeedRead.cause`` of an answer under ``MIN_CANDLES_FOR_TA`` intervals."""

BAD_CANDLE_KEPT_FORMAT: str = (
    "TA CANDLE WITHOUT VOLUME: the venue's {frame} candle at {at} UTC came back "
    "with {reason}. The vote reads its prices, and the volume indicators read the "
    "candles after it. No read tries this copy again, and a new copy from the "
    "venue takes its place."
)
"""The line ``BadCandle.line`` writes for a candle whose prices read."""

BAD_CANDLE_LEFT_OUT_FORMAT: str = (
    "TA CANDLE LEFT OUT: the venue's {frame} candle at {at} UTC came back with "
    "{reason}. The vote reads its interval as one with no trade. No read tries "
    "this copy again, and a new copy from the venue takes its place."
)
"""The line ``BadCandle.line`` writes for a candle whose prices do not read."""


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
class BadCandle:
    """One venue candle ``CandleRepairs.read`` could not use: ``at_ms``, the ``reason``, and ``kept`` where its prices read."""

    at_ms: Optional[float]
    reason: str
    kept: bool

    def line(self, frame: str) -> str:
        """The Trading Gate Activity line that names this candle on ``frame`` by its open time."""
        from .band_touch import MS_PER_S

        at = "an unknown time"
        if self.at_ms is not None:
            at = time.strftime("%Y-%m-%d %H:%M", time.gmtime(self.at_ms / MS_PER_S))
        template = BAD_CANDLE_KEPT_FORMAT if self.kept else BAD_CANDLE_LEFT_OUT_FORMAT
        return template.format(frame=frame, at=at, reason=self.reason)


def _candle_key(row: Sequence[object]) -> tuple:
    """``row`` as a hashable key, so ``CandleRepairs`` knows one venue copy of a candle."""
    try:
        key = tuple(row)
        hash(key)
    except TypeError:
        return (repr(row),)
    return key


def _row_open_ms(row: Sequence[object]) -> Optional[float]:
    """The finite ``row[0]`` of a venue row, None where it holds none."""
    try:
        stamp = row[0]
    except (IndexError, KeyError, TypeError):
        return None
    if type(stamp) not in (int, float) or not math.isfinite(float(stamp)):
        return None
    return float(stamp)


def _candle_reason(exc: Exception) -> str:
    """The ``exc`` message with the ``candles_from_raw`` position prefix dropped."""
    text = str(exc)
    head, _, rest = text.partition(": ")
    return rest if head.startswith("row ") and rest else text


def venue_candle(row: Sequence[object], position: int) -> tuple[Optional[Candle], str]:
    """``candle_from_row`` of one venue ``row``, or None and the ``_candle_reason`` text of its fault."""
    try:
        return candle_from_row(row, position), ""
    except (CandleDomainError, IndexError, TypeError) as exc:
        return None, _candle_reason(exc)


class CandleRepairs:
    """The venue copies of candles one bot's reads found unusable, each with the ``Candle`` its reads take instead."""

    def __init__(self) -> None:
        self._known: dict[tuple, Optional[Candle]] = {}

    def read(
        self, raw: Sequence[Sequence[object]]
    ) -> tuple[list[Candle], tuple[BadCandle, ...]]:
        """Every usable candle of ``raw``, and a ``BadCandle`` for each copy this read finds bad for the first time.

        A known copy reads its kept ``Candle`` or nothing, and a copy the venue no longer sends is forgotten.
        """
        candles: list[Candle] = []
        found: list[BadCandle] = []
        sent: set[tuple] = set()
        for position, row in enumerate(raw):
            key = _candle_key(row)
            sent.add(key)
            if key in self._known:
                kept = self._known[key]
                if kept is not None:
                    candles.append(kept)
                continue
            whole, reason = venue_candle(row, position)
            if whole is not None:
                candles.append(whole)
                continue
            try:
                kept = candle_without_volume(row, position)
            except (CandleDomainError, IndexError, TypeError):
                kept = None
            self._known[key] = kept
            if kept is not None:
                candles.append(kept)
            found.append(BadCandle(_row_open_ms(row), reason, kept is not None))
        for key in [one for one in self._known if one not in sent]:
            del self._known[key]
        return candles, tuple(found)


def history_candles(raw: Sequence[Sequence[object]]) -> list[Candle]:
    """Every usable candle of ``raw`` as a fresh ``CandleRepairs`` reads it, writing no line, for a ``reads_history`` voter."""
    return CandleRepairs().read(list(raw or []))[0]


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
