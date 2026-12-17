"""``PriceMinutes`` keeps a venue's last price read in each UTC minute, one file per market, and builds candles from it."""

from __future__ import annotations

import bisect
import logging
import math
import threading
import time
from array import array
from pathlib import Path
from typing import Optional

from ..core.io_utils import atomic_write_bytes
from ..core.log_paths import get_price_minutes_dir, path_segment
from ..trading.candle_feed import READ_CANDLES
from .data_pool import TF_SECONDS
from .timeframes import RECORDED_TIMEFRAMES, refuse_unserved

logger = logging.getLogger("acervator.exchange.price_minutes")

MINUTE_S = 60

#: The largest size ``RECORDED_TIMEFRAMES`` holds.
LARGEST_SIZE = RECORDED_TIMEFRAMES[-1]

#: Seconds of recorded minutes one market keeps: ``READ_CANDLES`` candles of ``LARGEST_SIZE``.
RECORD_SPAN_S = READ_CANDLES * TF_SECONDS[LARGEST_SIZE]

#: Seconds past ``RECORD_SPAN_S`` a market's minutes reach before ``PriceMinutes._trim`` rewrites its file.
TRIM_SLACK_S = TF_SECONDS["1d"]

#: Recorded minutes one market keeps, ``RECORD_SPAN_S`` in minutes.
RECORD_MINUTES = RECORD_SPAN_S // MINUTE_S

RECORD_SUFFIX = ".csv"

GAP_FORMAT = (
    "PRICE RECORD GAP: {venue} {symbol} recorded no price {span} UTC. No price "
    "read answered in those {count} minute(s), so their candles stay missing, and "
    "no other venue fills them."
)

UNREAD_LINES_FORMAT = (
    "PRICE RECORD: {path} holds {count} line(s) that are not a minute and a price; "
    "the record leaves them out and goes on from the rest."
)

UNWRITTEN_FORMAT = (
    "PRICE RECORD: {path} was not written ({error}); the minute stays in memory "
    "until the next write."
)


def utc_minute_text(minute_s: int) -> str:
    """``minute_s`` as the UTC date and minute ``GAP_FORMAT`` names."""
    return time.strftime("%Y-%m-%d %H:%M", time.gmtime(minute_s))


def gap_span(first_s: int, last_s: int) -> str:
    """The ``GAP_FORMAT`` span of the missing minutes ``first_s`` to ``last_s``."""
    if first_s == last_s:
        return f"at {utc_minute_text(first_s)}"
    return f"from {utc_minute_text(first_s)} to {utc_minute_text(last_s)}"


def market_key(symbol: str) -> str:
    """``symbol`` as ``BASE/QUOTE`` in capitals, the one form ``PriceMinutes`` keys a market by."""
    return str(symbol or "").strip().upper().replace("-", "/")


def span_start(moment_s: float, size_s: int) -> int:
    """The epoch second the ``size_s`` span holding ``moment_s`` starts at."""
    return int(moment_s // size_s) * size_s


def candle_rows(samples: list, size_s: int) -> list:
    """One ``[ts_ms, open, high, low, close, 0.0]`` row per ``size_s`` span holding ``samples``."""
    rows: list = []
    for minute, price in samples:
        start_ms = float(span_start(minute, size_s) * 1000)
        if rows and rows[-1][0] == start_ms:
            row = rows[-1]
            row[2] = max(row[2], price)
            row[3] = min(row[3], price)
            row[4] = price
        else:
            rows.append([start_ms, price, price, price, price, 0.0])
    return rows


class MarketMinutes:
    """One market's stored ``minutes`` and ``prices``, oldest first, and the open minute ``note`` still updates."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.minutes = array("q")
        self.prices = array("d")
        self.open_minute: Optional[int] = None
        self.open_price = 0.0

    def newest(self) -> Optional[int]:
        """The open minute, else the newest stored minute, else None."""
        if self.open_minute is not None:
            return self.open_minute
        return self.minutes[-1] if self.minutes else None

    def samples(self, start_s: int, end_s: int) -> list:
        """Each ``(minute, price)`` from ``start_s`` up to ``end_s``, the open minute among them."""
        low = bisect.bisect_left(self.minutes, start_s)
        high = bisect.bisect_left(self.minutes, end_s)
        held = list(zip(self.minutes[low:high], self.prices[low:high]))
        if self.open_minute is not None and start_s <= self.open_minute < end_s:
            held.append((self.open_minute, self.open_price))
        return held


def read_minutes(path: Path) -> MarketMinutes:
    """The ``MarketMinutes`` ``path`` holds, its newest ``RECORD_MINUTES`` lines, logging lines it cannot read."""
    market = MarketMinutes(path)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return market
    except OSError as exc:
        logger.warning(UNREAD_LINES_FORMAT.format(path=path, count=f"all ({exc})"))
        return market
    held: dict = {}
    unread = 0
    for line in raw.splitlines():
        parts = line.split(b",")
        try:
            minute, price = int(parts[0]), float(parts[1])
        except (IndexError, ValueError):
            unread += 1
            continue
        if (
            len(parts) != 2
            or minute % MINUTE_S
            or not (math.isfinite(price) and price > 0)
        ):
            unread += 1
            continue
        held[minute] = price
    if unread:
        logger.warning(UNREAD_LINES_FORMAT.format(path=path, count=unread))
    for minute in sorted(held)[-RECORD_MINUTES:]:
        market.minutes.append(minute)
        market.prices.append(held[minute])
    return market


class PriceMinutes:
    """One venue's minute record: ``note`` keeps each market's last read per UTC minute, ``candles`` builds from it."""

    def __init__(self, venue: str, folder: Optional[Path] = None) -> None:
        self.venue = str(venue)
        self._folder = Path(folder) if folder is not None else None
        self._lock = threading.Lock()
        self._markets: dict = {}

    def path(self, symbol: str) -> Path:
        """The ``RECORD_SUFFIX`` file of ``symbol`` under the venue's folder in ``get_price_minutes_dir``."""
        root = self._folder if self._folder is not None else get_price_minutes_dir()
        name = path_segment(market_key(symbol)) + RECORD_SUFFIX
        return root / path_segment(self.venue) / name

    def _market(self, symbol: str) -> MarketMinutes:
        """The ``MarketMinutes`` of ``symbol``'s ``market_key``, read from ``path`` on first use."""
        key = market_key(symbol)
        held = self._markets.get(key)
        if held is None:
            held = read_minutes(self.path(key))
            self._markets[key] = held
        return held

    def note(self, symbol: str, price: float, moment_s: float) -> bool:
        """Keep ``price`` as ``symbol``'s price for the UTC minute of ``moment_s``, a later read that minute replacing it."""
        if not (math.isfinite(price) and price > 0 and math.isfinite(moment_s)):
            return False
        minute = span_start(moment_s, MINUTE_S)
        with self._lock:
            market = self._market(symbol)
            if market.open_minute == minute:
                market.open_price = float(price)
                return True
            newest = market.newest()
            if newest is not None and minute <= newest:
                return False
            if market.open_minute is not None:
                self._store(market)
            if newest is not None and minute - newest > MINUTE_S:
                logger.warning(
                    GAP_FORMAT.format(
                        venue=self.venue,
                        symbol=symbol,
                        span=gap_span(newest + MINUTE_S, minute - MINUTE_S),
                        count=(minute - newest) // MINUTE_S - 1,
                    )
                )
            market.open_minute = minute
            market.open_price = float(price)
            return True

    def flush(self) -> None:
        """Store every market's open minute, so a stop keeps the minute it was in."""
        with self._lock:
            for market in self._markets.values():
                if market.open_minute is not None:
                    self._store(market)

    def _store(self, market: MarketMinutes) -> None:
        """Append ``market``'s open minute to its arrays and its file, then ``_trim`` past the bound."""
        minute, price = int(market.open_minute or 0), market.open_price
        market.open_minute = None
        market.minutes.append(minute)
        market.prices.append(price)
        try:
            market.path.parent.mkdir(parents=True, exist_ok=True)
            with open(market.path, "ab") as handle:
                handle.write(f"{minute},{price!r}\n".encode("ascii"))
        except OSError as exc:
            logger.warning(UNWRITTEN_FORMAT.format(path=market.path, error=exc))
        if len(market.minutes) * MINUTE_S > RECORD_SPAN_S + TRIM_SLACK_S:
            self._trim(market)

    @staticmethod
    def _trim(market: MarketMinutes) -> None:
        """Keep ``market``'s newest ``RECORD_MINUTES`` and replace its file with them through ``atomic_write_bytes``."""
        cut = len(market.minutes) - RECORD_MINUTES
        del market.minutes[:cut]
        del market.prices[:cut]
        body = "".join(
            f"{minute},{price!r}\n"
            for minute, price in zip(market.minutes, market.prices)
        )
        try:
            atomic_write_bytes(market.path, body.encode("ascii"))
        except OSError as exc:
            logger.warning(UNWRITTEN_FORMAT.format(path=market.path, error=exc))

    def candles(
        self,
        symbol: str,
        timeframe: str,
        limit: int,
        since_ms: Optional[int] = None,
        now_s: Optional[float] = None,
    ) -> list:
        """``symbol``'s ``timeframe`` rows over ``limit`` spans, ending at the current span or starting at ``since_ms``."""
        refuse_unserved(self.venue, timeframe, RECORDED_TIMEFRAMES)
        size_s = TF_SECONDS[timeframe]
        count = max(1, int(limit))
        current = span_start(time.time() if now_s is None else now_s, size_s)
        if since_ms is None:
            first = current - (count - 1) * size_s
        else:
            first = math.ceil(int(since_ms) / 1000 / size_s) * size_s
        last = min(current, first + (count - 1) * size_s)
        with self._lock:
            held = self._market(symbol).samples(first, last + size_s)
        return candle_rows(held, size_s)


_RECORDS: dict = {}
_RECORDS_LOCK = threading.Lock()


def minute_record(venue: str) -> PriceMinutes:
    """The one ``PriceMinutes`` this process keeps for ``venue``."""
    key = str(venue or "").strip().lower()
    with _RECORDS_LOCK:
        held = _RECORDS.get(key)
        if held is None:
            held = PriceMinutes(key)
            _RECORDS[key] = held
        return held


__all__ = [
    "GAP_FORMAT",
    "LARGEST_SIZE",
    "MINUTE_S",
    "RECORD_MINUTES",
    "RECORD_SPAN_S",
    "RECORD_SUFFIX",
    "TRIM_SLACK_S",
    "MarketMinutes",
    "PriceMinutes",
    "candle_rows",
    "minute_record",
    "read_minutes",
    "span_start",
]
