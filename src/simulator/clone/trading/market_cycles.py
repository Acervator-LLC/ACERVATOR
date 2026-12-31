"""``CycleReader`` counts each bot's cycles from tablet candles of its TA Timeframe in ``BAND``'s zone, and writes missed cycles."""

from __future__ import annotations

import asyncio
import bisect
import json
import logging
import math
import os
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import timezone
from src.simulator.clone.bubble import ClockDatetime as datetime
from pathlib import Path
from typing import Any, Optional

from ..core.event_bus import get_event_bus
from ..exchange.history_store import TradeCounts, get_store, trade_counts
from .candle_feed import no_trade_candle
from .indicators.bb_proximity import candle_band
from .indicators.bollinger import BollingerBands
from .indicators.helpers import _window_has_no_range
from .indicators.types import Candle
from .stone_tablets.catch_up import TABLET_QUOTES
from .stone_tablets.fetcher import YTD_START_MS
from .stone_tablets.registry import (
    NATIVE_TIMEFRAME,
    READ_TIMEFRAMES,
    _rollup,
    root_lock,
    step_ms,
    stored_timeframe,
)
from .stone_tablets.storage import (
    STONE_TABLETS_DIR,
    read_tablet_file,
    row_stamp,
    tablet_path,
)

logger = logging.getLogger("acervator.market_cycles")

#: The Bollinger band every bot's Voting panel and trade engine read.
BAND = BollingerBands()

#: The zig-zag points one cycle spans: Fold, Scrum, Fold or Scrum, Fold, Scrum.
POINTS_PER_CYCLE = 3

#: Points from one cycle's first point to the next cycle's first, which is its own third point.
CYCLE_STEP = POINTS_PER_CYCLE - 1

#: Milliseconds in one second, the unit a cycle's ends count in.
MS_PER_S = 1000

#: Seconds ``CycleReader.run`` waits between two reads of the fleet's tablets.
READ_INTERVAL_S = 60.0

#: The line ``write_missed`` sends on ``bot.log`` for one cycle that holds no fill.
MISSED_LINE = "MISSED CYCLE {symbol}: {start} to {end}"

#: The one Trading Gate Activity line for the missed cycles of a bot's first judgement in a run.
MISSED_COUNT_LINE = "MISSED CYCLES {symbol}: {count} held no trade, {start} to {end}"

#: The local time ``MISSED_LINE`` names a cycle's start and end in.
MISSED_TIME_FORMAT = "%Y-%m-%d %H:%M"

#: The ``bot.log`` key whose False keeps a line out of the Trading Gate Activity, not ``diagnostics.log``.
GATE_ACTIVITY_KEY = "gate_activity"

#: The system log line ``count_line`` writes after each read of a new candle.
COUNT_LINE = (
    "CYCLE COUNT {symbol} {timeframe}: {points} points, {cycles} cycles, "
    "{trades} trades, {fills} fills, {start} to {end}"
)

#: The system log line ``CycleReader.read_bot`` writes once a run for a bot no tablet serves.
UNREAD_LINE = (
    "CYCLE COUNT {symbol} {timeframe}: no Stone Tablet holds candles of this "
    "timeframe, so no cycle is counted"
)


def default_zone_pct() -> float:
    """``BotConfig.bb_tolerance_pct``'s default, the zone a market read without a bot takes."""
    from .container.config import BotConfig

    return float(BotConfig.bb_tolerance_pct)


def contact(
    candle: Any,
    band: Optional[Sequence[float]],
    closes: Sequence[float],
    tolerance_pct: float,
) -> str:
    """``candle_band`` of ``candle`` against ``band``; empty for no band, a crossed band, or ``closes`` with no range."""
    if band is None or band[0] <= band[2] or _window_has_no_range(list(closes)):
        return ""
    return candle_band(band[0], band[2], candle.high, candle.low, tolerance_pct)


def zone_contacts(
    candles: Sequence[Any], tolerance_pct: float, first: int = 0
) -> list[tuple[int, str]]:
    """Each index of ``candles`` from ``first`` whose candle ``contact`` places at a ``BAND`` band, with that band."""
    bands = BAND.bands(list(candles))
    closes = [one.close for one in candles]
    found: list[tuple[int, str]] = []
    for index in range(max(first, 0), len(candles)):
        window = closes[max(0, index + 1 - BAND.period) : index + 1]
        side = contact(candles[index], bands[index], window, tolerance_pct)
        if side:
            found.append((index, side))
    return found


def zigzag_points(touches: Iterable[tuple[int, str]]) -> tuple[tuple[int, str], ...]:
    """Each zig-zag point of ``touches``, consecutive touches of one band making one point at the first."""
    points: list[tuple[int, str]] = []
    for at_ms, band in touches:
        if not points or points[-1][1] != band:
            points.append((int(at_ms), band))
    return tuple(points)


def window_points(
    candles: Sequence[Any], tolerance_pct: float, first: int
) -> tuple[tuple[int, str], ...]:
    """``zigzag_points`` of ``zone_contacts`` from index ``first`` of ``candles``, each index counted from ``first``."""
    return zigzag_points(
        (index - first, side)
        for index, side in zone_contacts(candles, tolerance_pct, first)
    )


def cycle_ends(points: Sequence[Sequence]) -> tuple[tuple[Any, Any], ...]:
    """Each cycle of ``points`` as its first and third point; each third point is the next cycle's first."""
    return tuple(
        (points[last - CYCLE_STEP], points[last])
        for last in range(CYCLE_STEP, len(points), CYCLE_STEP)
    )


def cycle_spans(points: Sequence[Sequence], step: int) -> tuple[tuple[int, int], ...]:
    """Each of ``cycle_ends`` as (start ms, end ms), ending as its third point's ``step`` millisecond candle closes."""
    return tuple(
        (int(first[0]), int(last[0]) + step) for first, last in cycle_ends(points)
    )


def cycle_figures(
    spans: Iterable[Sequence[int]], day_start_s: float
) -> tuple[int, int]:
    """How many ``spans`` ended at or after ``day_start_s``, and how many ``spans`` there are."""
    start_ms = float(day_start_s) * MS_PER_S
    ends_ms = [int(span[1]) for span in spans]
    return len([end_ms for end_ms in ends_ms if end_ms >= start_ms]), len(ends_ms)


def cycle_lengths(spans: Iterable[Sequence[int]]) -> tuple[float, int]:
    """The seconds ``spans`` last, summed, and how many ``spans`` there are."""
    seconds_each = [(int(span[1]) - int(span[0])) / MS_PER_S for span in spans]
    return sum(seconds_each), len(seconds_each)


def mean_cycle_s(lengths: Iterable[Any]) -> Optional[float]:
    """Summed seconds over summed count of each ``cycle_lengths`` pair in ``lengths``, or None with no cycle."""
    total = 0.0
    count = 0
    for pair in lengths:
        try:
            seconds, many = float(pair[0]), int(pair[1])
        except (TypeError, ValueError, IndexError):
            continue
        if math.isfinite(seconds) and many > 0:
            total += seconds
            count += many
    return total / count if count else None


def missed_spans(
    spans: Iterable[Sequence[int]], fill_times_s: Iterable[float]
) -> list[tuple[int, int]]:
    """Each of ``spans`` no time of ``fill_times_s`` falls inside, from its start up to its end."""
    stamps_ms = sorted(float(at) * MS_PER_S for at in fill_times_s)
    missed: list[tuple[int, int]] = []
    for span in spans:
        start_ms, end_ms = int(span[0]), int(span[1])
        first = bisect.bisect_left(stamps_ms, start_ms)
        if first == len(stamps_ms) or stamps_ms[first] >= end_ms:
            missed.append((start_ms, end_ms))
    return missed


def span_trades(
    exchange_id: str, symbol: str, start_s: float, end_s: float
) -> TradeCounts:
    """``trade_counts`` of the History store's rows of one market from ``start_s`` up to ``end_s``."""
    rows = get_store().market_history(exchange_id, symbol, start_s)
    return trade_counts(row for row in rows if row["timestamp"] < end_s)


def count_start_ms(created_s: float, step: int) -> int:
    """The open of the first ``step`` millisecond candle at or after ``created_s``, 0 with no creation time."""
    stamped = float(created_s or 0.0)
    if not (math.isfinite(stamped) and stamped > 0.0):
        return 0
    created_ms = math.ceil(stamped * MS_PER_S)
    return -(-created_ms // step) * step


def tablet_market(bot: Any) -> Optional[tuple[str, str]]:
    """``bot``'s exchange id and base asset, the tablet ``TABLET_QUOTES`` names its market by, else None."""
    config = getattr(bot, "config", None)
    base, _, quote = str(getattr(config, "symbol", "") or "").partition("/")
    exchange_id = str(getattr(config, "exchange_id", "") or "")
    if not base or not exchange_id or quote.upper() not in TABLET_QUOTES:
        return None
    return exchange_id, base.upper()


def cycle_timeframe(config: Any) -> str:
    """``config.ta_timeframe`` where it is one of ``READ_TIMEFRAMES``, else empty."""
    timeframe = str(getattr(config, "ta_timeframe", "") or "")
    return timeframe if timeframe in READ_TIMEFRAMES else ""


@dataclass(frozen=True)
class MarketCycles:
    """One market's ``points`` and ``spans`` of ``timeframe`` candles from ``count_from_ms`` through ``last_ms``."""

    count_from_ms: int = 0
    tolerance_pct: float = 0.0
    last_ms: int = 0
    closes: tuple[float, ...] = ()
    rows_read: int = 0
    file_marks: tuple = ()
    points: tuple[tuple[int, str], ...] = ()
    spans: tuple[tuple[int, int], ...] = ()
    timeframe: str = NATIVE_TIMEFRAME


def advance(state: MarketCycles, rows: Sequence[Sequence[float]]) -> MarketCycles:
    """``state`` with each row of ``rows`` after ``last_ms`` read, each empty ``timeframe`` interval taking ``no_trade_candle``."""
    step = step_ms(state.timeframe)
    window = [Candle(0.0, close, close, close, close, 0.0) for close in state.closes]
    fresh: list[Candle] = []
    last_ms = state.last_ms
    prior = window[-1] if window else None
    for row in rows:
        opened_ms = int(row[0])
        if opened_ms <= last_ms:
            continue
        if prior is not None and last_ms:
            fresh.extend(
                no_trade_candle(prior, float(empty_ms))
                for empty_ms in range(last_ms + step, opened_ms, step)
            )
        prior = Candle(
            timestamp=float(opened_ms),
            open=float(row[1]),
            high=float(row[2]),
            low=float(row[3]),
            close=float(row[4]),
            volume=float(row[5]),
        )
        fresh.append(prior)
        last_ms = opened_ms
    if not fresh:
        return state
    series = window + fresh
    touches = [
        (int(series[index].timestamp), side)
        for index, side in zone_contacts(series, state.tolerance_pct, len(window))
        if int(series[index].timestamp) >= state.count_from_ms
    ]
    points = zigzag_points((*state.points, *touches))
    return replace(
        state,
        last_ms=last_ms,
        closes=tuple(one.close for one in series[1 - BAND.period :]),
        points=points,
        spans=cycle_spans(points, step),
    )


def tablet_paths(
    root: Path, market: tuple[str, str], now_s: float, timeframe: str
) -> list[Path]:
    """Each ``stored_timeframe`` tablet file of ``market`` for ``timeframe`` under ``root``, from ``YTD_START_MS``'s year to ``now_s``."""
    stored = stored_timeframe(timeframe)
    if not stored:
        return []
    exchange_id, asset = market
    first_year = datetime.fromtimestamp(YTD_START_MS // MS_PER_S, tz=timezone.utc).year
    last_year = datetime.fromtimestamp(now_s, tz=timezone.utc).year
    return [
        tablet_path(asset, stored, year, root=root, exchange_id=exchange_id)
        for year in range(first_year, last_year + 1)
    ]


def tablet_marks(paths: Iterable[Path]) -> tuple:
    """Each of ``paths`` that exists with its change time and size, read without opening it."""
    marks = []
    for path in paths:
        try:
            found = os.stat(path)
        except OSError:
            continue
        marks.append((path.name, found.st_mtime_ns, found.st_size))
    return tuple(marks)


def timeframe_rows(rows: list, timeframe: str) -> list:
    """``rows`` joined into ``timeframe`` candles by ``_rollup``, keeping the newest once its last stored row is held."""
    stored = stored_timeframe(timeframe)
    if not rows or stored == timeframe:
        return rows
    size_ms = step_ms(timeframe)
    stored_ms = step_ms(stored)
    factor = size_ms // stored_ms
    joined = _rollup(rows, factor, size_ms)
    if int(rows[-1][0]) + stored_ms < int(joined[-1][0]) + size_ms:
        joined.pop()
    return joined


def read_market(
    root: Path, market: tuple[str, str], state: MarketCycles, now_s: float
) -> MarketCycles:
    """``state`` advanced over ``market``'s new ``timeframe`` candles, counted again from its start when an older row arrived."""
    step = step_ms(state.timeframe)
    paths = tablet_paths(root, market, now_s, state.timeframe)
    marks_now = tablet_marks(paths)
    if marks_now == state.file_marks:
        return state
    with root_lock(root):
        files = [read_tablet_file(path) for path in paths if path.exists()]
    stored = [row for one in files if one is not None for row in one.rows]
    opens_ms = [row_stamp(row) for row in stored]
    if (
        state.last_ms
        and bisect.bisect_left(opens_ms, state.last_ms + step) != state.rows_read
    ):
        state = MarketCycles(
            count_from_ms=state.count_from_ms,
            tolerance_pct=state.tolerance_pct,
            timeframe=state.timeframe,
        )
    if state.last_ms:
        start = bisect.bisect_left(opens_ms, state.last_ms + step)
    else:
        warm_ms = state.count_from_ms - (BAND.period - 1) * step
        start = bisect.bisect_left(opens_ms, warm_ms)
    rows = json.loads(b"[" + b",".join(stored[start:]) + b"]")
    advanced = advance(state, timeframe_rows(rows, state.timeframe))
    return replace(
        advanced,
        rows_read=bisect.bisect_left(opens_ms, advanced.last_ms + step),
        file_marks=marks_now,
    )


def local_minute(at_ms: float) -> str:
    """``at_ms`` as local time in ``MISSED_TIME_FORMAT``."""
    return datetime.fromtimestamp(int(at_ms) // MS_PER_S).strftime(MISSED_TIME_FORMAT)


def count_line(exchange_id: str, symbol: str, state: MarketCycles) -> str:
    """``COUNT_LINE`` of ``state``'s points and cycles, with ``span_trades`` from its count start to its newest close."""
    start_ms = max(state.count_from_ms, YTD_START_MS)
    end_ms = state.last_ms + step_ms(state.timeframe)
    counts = span_trades(exchange_id, symbol, start_ms / MS_PER_S, end_ms / MS_PER_S)
    return COUNT_LINE.format(
        symbol=symbol,
        timeframe=state.timeframe,
        points=len(state.points),
        cycles=len(state.spans),
        trades=counts.orders,
        fills=counts.fills,
        start=local_minute(start_ms),
        end=local_minute(end_ms),
    )


def missed_line(symbol: str, span: Sequence[int]) -> str:
    """``MISSED_LINE`` for ``symbol`` naming ``span``'s start and end in local time."""
    return MISSED_LINE.format(
        symbol=symbol, start=local_minute(span[0]), end=local_minute(span[1])
    )


def missed_count_line(symbol: str, spans: Sequence[Sequence[int]]) -> str:
    """``MISSED_COUNT_LINE`` for ``symbol`` naming how many ``spans``, from the first start to the last end."""
    return MISSED_COUNT_LINE.format(
        symbol=symbol,
        count=len(spans),
        start=local_minute(spans[0][0]),
        end=local_minute(spans[-1][1]),
    )


def write_missed(bot: Any, backlog: bool = False) -> Optional[list[tuple[int, int]]]:
    """Send one ``missed_line`` per cycle past ``missed_cycles_through_ms`` holding no fill, None before ``cycle_fill_times`` answers.

    With ``backlog`` each line carries ``GATE_ACTIVITY_KEY`` False and one ``missed_count_line`` follows.
    """
    reader = getattr(bot, "cycle_fill_times", None)
    times = reader() if callable(reader) else None
    if times is None:
        return None
    through_ms = float(getattr(bot.stats, "missed_cycles_through_ms", 0.0) or 0.0)
    fresh = [span for span in bot.market_cycles.spans if span[1] > through_ms]
    if not fresh:
        return []
    missed = missed_spans(fresh, times)
    symbol = str(bot.config.symbol)
    bus = get_event_bus()
    for span in missed:
        bus.emit(
            "bot.log",
            bot_id=bot.bot_id,
            message=missed_line(symbol, span),
            **{GATE_ACTIVITY_KEY: not backlog},
        )
    if backlog and missed:
        bus.emit(
            "bot.log", bot_id=bot.bot_id, message=missed_count_line(symbol, missed)
        )
    bot.stats.missed_cycles_through_ms = float(fresh[-1][1])
    return missed


class CycleReader:
    """Reads each bot's ``MarketCycles`` from its tablet under ``root`` and calls ``write_missed``."""

    def __init__(self, root: Optional[Path] = None) -> None:
        self._root = Path(root) if root is not None else STONE_TABLETS_DIR
        self._stopping = False
        self._judged_ids: set[str] = set()
        self._unread_ids: set[str] = set()

    def stop(self) -> None:
        """End ``run`` before its next read."""
        self._stopping = True

    def _note_unread(self, bot: Any) -> None:
        """Log ``UNREAD_LINE`` for ``bot`` once a run."""
        if bot.bot_id in self._unread_ids:
            return
        self._unread_ids.add(bot.bot_id)
        logger.info(
            UNREAD_LINE.format(
                symbol=bot.config.symbol, timeframe=bot.config.ta_timeframe
            )
        )

    async def read_bot(self, bot: Any) -> list[tuple[int, int]]:
        """Advance ``bot.market_cycles`` at ``cycle_timeframe`` through ``read_market``, log ``count_line``, then answer ``write_missed``.

        A bot's first judgement in this run sends its missed cycles as a backlog.
        """
        market = tablet_market(bot)
        if market is None:
            return []
        timeframe = cycle_timeframe(bot.config)
        if not timeframe:
            bot.market_cycles = MarketCycles()
            self._note_unread(bot)
            return []
        count_from_ms = count_start_ms(
            getattr(bot.stats, "created_s", 0.0), step_ms(timeframe)
        )
        tolerance_pct = float(bot.config.bb_tolerance_pct)
        state = bot.market_cycles
        if (state.count_from_ms, state.tolerance_pct, state.timeframe) != (
            count_from_ms,
            tolerance_pct,
            timeframe,
        ):
            state = MarketCycles(
                count_from_ms=count_from_ms,
                tolerance_pct=tolerance_pct,
                timeframe=timeframe,
            )
        read = await asyncio.to_thread(
            read_market,
            self._root,
            market,
            state,
            datetime.now(timezone.utc).timestamp(),
        )
        bot.market_cycles = read
        if not read.file_marks:
            self._note_unread(bot)
        elif read.last_ms != state.last_ms:
            line = await asyncio.to_thread(
                count_line, market[0], str(bot.config.symbol), read
            )
            logger.info(line)
        missed = write_missed(bot, backlog=bot.bot_id not in self._judged_ids)
        if missed is None:
            return []
        self._judged_ids.add(bot.bot_id)
        return missed

    async def run(
        self, bots: Callable[[], Iterable[Any]], interval_s: float = READ_INTERVAL_S
    ) -> None:
        """``read_bot`` over every bot ``bots`` names, each ``interval_s``, until ``stop``."""
        logger.info("Market cycle reader started (every %.0fs)", interval_s)
        while not self._stopping:
            for bot in list(bots()):
                try:
                    await self.read_bot(bot)
                except (OSError, ValueError, TypeError, AttributeError) as exc:
                    logger.warning(
                        "Market cycles of bot %s not read: %s",
                        getattr(bot, "bot_id", "?"),
                        exc,
                    )
            await asyncio.sleep(interval_s)
        logger.info("Market cycle reader stopped.")
