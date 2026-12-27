"""``fill_empty_intervals`` fills skipped intervals, ``CandleRepairs`` reads past a bad candle, ``FeedRead`` names one fetch's answer, and ``StopRead`` reads a stop's candles."""

from __future__ import annotations

import logging
import math
from src.simulator.clone.bubble import clock_time as time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from .indicators.types import (
    Candle,
    CandleDomainError,
    candle_from_row,
    candle_without_volume,
)
from .indicators.zscore import ChartTurns, ZScoreIndicator
from .ta_engine import MIN_CANDLES_FOR_TA

if TYPE_CHECKING:
    from .bot_container import CandleRead

logger = logging.getLogger("acervator.candle_feed")

VOTE_CANDLES: int = 100
"""Intervals of its TA timeframe every voter but the Z-Score reads, the newest of a read."""

READ_CANDLES: int = 300
"""Intervals of its TA timeframe a read asks for, the most one ccxt Coinbase candle request returns."""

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

STOP_FEEDS_FORMAT: str = "the {timeframe} Z-Score turns of {symbol}"
"""What a ``StopRead`` ask feeds, as ``asked_because`` names it."""

STOP_BECAUSE_FORMAT: str = "no read has judged its candles since {judged} UTC"
"""Why a ``StopRead`` asks now, as ``asked_because`` names it."""

STOP_UNREAD_FORMAT: str = (
    "Z-SCORE TURNS UNREAD: the {timeframe} Z-Score of {symbol} holds no turn of the "
    "candles from {first} to {last} UTC, between its last read and this one, because {cause}."
)
"""The line ``StopRead.finish`` writes where the venue served fewer candles than a stop missed."""

STOP_UNSERVED_FORMAT: str = (
    "the venue served no candle from {since} UTC to {served} UTC"
)
"""The ``STOP_UNREAD_FORMAT`` cause where the venue answered with no candle that old."""

STOP_FAILED_FORMAT: str = (
    "the venue's answer to the ask from {since} UTC raised {error}"
)
"""The ``STOP_UNREAD_FORMAT`` cause where an ask raised."""


def _utc_minute(at_ms: float) -> str:
    """``at_ms`` as the UTC date and minute a log line names."""
    from .band_touch import MS_PER_S

    return time.strftime("%Y-%m-%d %H:%M", time.gmtime(at_ms / MS_PER_S))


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
        at = "an unknown time" if self.at_ms is None else _utc_minute(self.at_ms)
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


class StopRead:
    """The venue asks for the candles ``turns`` has not judged before ``history``, newest block first."""

    def __init__(
        self, turns: ChartTurns, history: Sequence[Candle], frame_ms: float
    ) -> None:
        self.turns = turns
        self.history = list(history)
        self.frame_ms = float(frame_ms)
        self.indicator = ZScoreIndicator()
        span = (
            turns.unread(
                self.history[0].timestamp,
                self.frame_ms,
                self.indicator.first_judged_bar,
            )
            if self.history
            else None
        )
        self.since, self.block_end = span if span is not None else (math.inf, math.inf)
        self.cursor = self._block_start()
        self.ended = span is None
        self.rows: list[list] = []
        self.block_rows: list[list] = []
        self.full = False
        self.error = ""

    def _block_start(self) -> float:
        """Start of the block ending at ``block_end``: ``READ_CANDLES`` intervals back, or ``since``."""
        return max(self.since, self.block_end - READ_CANDLES * self.frame_ms)

    def limit(self) -> int:
        """Intervals from ``cursor`` to ``block_end``, the count the next ask names."""
        return max(1, math.ceil((self.block_end - self.cursor) / self.frame_ms))

    def ask(self) -> Optional[int]:
        """Epoch milliseconds the next ask starts at, None once ``ended``."""
        return None if self.ended else int(self.cursor)

    def cause(self, timeframe: str, symbol: str) -> tuple[str, str]:
        """``STOP_FEEDS_FORMAT`` and ``STOP_BECAUSE_FORMAT`` for ``asked_because`` to name each ask."""
        return (
            STOP_FEEDS_FORMAT.format(timeframe=timeframe, symbol=symbol),
            STOP_BECAUSE_FORMAT.format(judged=_utc_minute(self.turns.judged_to)),
        )

    def answer(self, rows: Sequence[Sequence[object]]) -> None:
        """Keep the ``rows`` inside the block asked, then ask on in it, step one block older, or end."""
        asked_to = self.cursor + self.limit() * self.frame_ms
        stamps = [at for at in map(_row_open_ms, rows) if at is not None]
        held: dict[float, list] = {}
        for row in rows:
            at = _row_open_ms(row)
            if at is not None and self.cursor <= at < self.block_end:
                held[at] = list(row)
        if held:
            self.block_rows.extend(held[at] for at in sorted(held))
            newest = max(held)
            if newest + self.frame_ms < self.block_end:
                self.cursor = newest + self.frame_ms
                return
        elif stamps and min(stamps) > asked_to:
            self._close_block()
            self.ended = True
            return
        self._next_block()

    def fail(self, exc: BaseException) -> None:
        """End on an ask that raised ``exc``, keeping the rows served before it."""
        self._close_block()
        self.error = f"{type(exc).__name__}: {exc}"
        self.ended = True

    def _close_block(self) -> None:
        """Move ``block_rows`` ahead of ``rows``, the block being older than every row kept."""
        self.rows = self.block_rows + self.rows
        self.block_rows = []

    def _next_block(self) -> None:
        """Close the block; end at ``since`` or once ``full``, else step to the block before it."""
        self._close_block()
        start = self._block_start()
        if start <= self.since:
            self.ended = True
            return
        found = self.indicator.settled_turns(self.candles())
        depth = self.turns.depth
        self.full = len(found.peaks) >= depth and len(found.troughs) >= depth
        if self.full:
            self.ended = True
            return
        self.block_end = start
        self.cursor = self._block_start()

    def candles(self) -> list[Candle]:
        """``history`` led by every candle the asks kept, each empty interval between them filled."""
        served = history_candles(self.rows)
        if not served or not self.history:
            return list(self.history)
        first = self.history[0]
        count = int((first.timestamp - served[0].timestamp) // self.frame_ms) + 1
        lead = fill_empty_intervals(served + [first], self.frame_ms, count)[:-1]
        return lead + self.history

    def unread_line(self, timeframe: str, symbol: str) -> str:
        """``STOP_UNREAD_FORMAT`` for the candles after ``turns.judged_to`` no read judges, empty when none."""
        if not math.isfinite(self.since) or self.full:
            return ""
        served = _row_open_ms(self.rows[0]) if self.rows else None
        served_ms = self.history[0].timestamp if served is None else served
        if served_ms <= self.since:
            return ""
        if self.error:
            cause = STOP_FAILED_FORMAT.format(
                since=_utc_minute(self.since), error=self.error
            )
        else:
            cause = STOP_UNSERVED_FORMAT.format(
                since=_utc_minute(self.since), served=_utc_minute(served_ms)
            )
        lead = self.indicator.first_judged_bar
        return STOP_UNREAD_FORMAT.format(
            timeframe=timeframe,
            symbol=symbol,
            first=_utc_minute(self.turns.judged_to + self.frame_ms),
            last=_utc_minute(served_ms + (lead - 1) * self.frame_ms),
            cause=cause,
        )

    def finish(self, timeframe: str, symbol: str) -> list[Candle]:
        """``candles``, once ``unread_line`` has gone to the log where it names a span."""
        line = self.unread_line(timeframe, symbol)
        if line:
            logger.warning(line)
        return self.candles()


async def stop_history(
    read: CandleRead,
    symbol: str,
    timeframe: str,
    history: Sequence[Candle],
    turns: ChartTurns,
) -> list[Candle]:
    """``history`` led by the candles a stop left that ``turns`` has not judged, asked through ``read``."""
    from ..exchange.api_logger import asked_because
    from .band_touch import MS_PER_S
    from .phantom_balance import TIMEFRAME_SECONDS

    stop = StopRead(turns, history, TIMEFRAME_SECONDS.get(timeframe, 0) * MS_PER_S)
    if stop.ask() is None:
        return stop.candles()
    with asked_because(*stop.cause(timeframe, symbol)):
        while (since := stop.ask()) is not None:
            try:
                rows = await read(symbol, timeframe, stop.limit(), since=since)
            except Exception as exc:
                stop.fail(exc)
            else:
                stop.answer(rows or [])
    return stop.finish(timeframe, symbol)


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
        """The read a raised ``exc`` gives: a ``CandleCoolOff``'s words, else its type and message."""
        from ..exchange.data_pool import CandleCoolOff

        if isinstance(exc, CandleCoolOff):
            return cls(timeframe, asked, error=str(exc))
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
                f"TA WAITS: the read holds no {frame} candle for the last "
                f"{self.asked} intervals, and a vote needs {need}."
            )
        if not self.votes:
            return (
                f"TA WAITS: the read holds {self.sent} {frame} candles over "
                f"{self.intervals} intervals, and a vote needs {need}. A market "
                f"listed or recorded fewer than {need} intervals ago waits until "
                f"it has them."
            )
        if self.filled:
            return (
                f"TA FILLED: the read holds {self.sent} {frame} candles over "
                f"{self.intervals} intervals. The {self.filled} intervals with no "
                f"candle read at the close before them, so the vote reads all "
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
