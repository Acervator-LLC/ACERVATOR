"""The Paper Trader's exchange adapter, ``PaperExchange``: every read a paper bot asks of its own venue, and no write.

``PaperExchange`` answers ``READ_NAMES`` alone, and each read names its venue and goes through the ``public_market`` reader of that venue: the venue's own public endpoints where ``PUBLIC_MARKETS`` records them, a ccxt instance holding no key, or the signed-in connector ``set_connector_source`` hands it.
Each venue call waits the reader's ``min_interval_s`` after that venue's last call, is recorded as one ``APIInteractionLog`` entry with Live's fields and the cause ``why_now`` writes, and on a 429 is recorded, waited out once and asked again.
Answers are held per venue in a ``TickerEntry`` until its ``is_stale``, or a ``CacheEntry`` while its ``can_serve`` holds, and ``__getattribute__`` raises ``SendRefused`` for every public name outside ``READ_NAMES``.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Optional, Sequence

from ..core.fmt import fmt_price_coerced
from ..exchange.api_logger import APIInteractionLog
from ..exchange.data_pool import CacheEntry, TickerEntry
from ..exchange.market_inspector_fetcher import (
    API_LEVEL_ERROR,
    API_LEVEL_SUCCESS,
    API_LEVEL_WARNING,
    DAYS_PER_WEEK,
    MONDAY_OFFSET_MS,
    WEEK_MS,
)
from ..exchange.public_market import (
    TOO_MANY_REQUESTS,
    MarketRead,
    Product,
    VenueRefused,
    no_connectors,
    public_market,
)
from ..trading.candle_feed import VOTE_CANDLES
from ..trading.phantom_balance import TIMEFRAME_SECONDS
from ..trading.stone_tablets.registry import _rollup
from .live_feed_source import (
    FETCH_OHLCV_ACTION,
    FETCH_TICKER_ACTION,
    REFUSED_RESULT_FORMAT,
    SendRefused,
)

#: Every name ``PaperExchange`` answers. ``__getattribute__`` refuses the rest.
READ_NAMES = (
    "set_connector_source",
    "route",
    "publishes_candles",
    "products",
    "prices",
    "ticker",
    "candles",
    "calls",
    "calls_per_minute",
    "pull_rate_summary",
)

#: The span ``calls_per_minute`` counts a venue's calls over, in seconds.
CALL_RATE_SPAN_S = 60.0

DAILY_TIMEFRAME = "1d"
WEEKLY_TIMEFRAME = "1w"

#: The timeframe ``candles`` reads when none is named.
DEFAULT_CANDLE_TIMEFRAME = "5m"

#: Bars one candle read covers when none is named, ``VOTE_CANDLES``.
WINDOW_CANDLES = VOTE_CANDLES

#: The ``read`` key ``read_venue`` writes, which ``feed_line`` tells from a ``read_fleet`` summary.
VENUE_READ = "venue"
VENUE_READ_FEEDS = "the Paper tab's line naming what a venue added on +Exchange answers"
VENUE_READ_CAUSE = "a venue was added on +Exchange"

#: The action words Live's connector records for the reads ``live_feed_source`` does not name.
FETCH_TICKERS_ACTION = "FETCH_TICKERS"
FETCH_MARKETS_ACTION = "FETCH_MARKETS"

TICKER_REASON_FORMAT = "Get current price for {symbol}"
PRICES_REASON_FORMAT = "Get the last price of {count} paper market(s)"
CANDLES_REASON_FORMAT = "Get {count} candles ({timeframe}) for {symbol}"
CANDLES_FEEDS_FORMAT = (
    "the {timeframe} TA-IVP vote and bands of the paper bots on {symbol}"
)
PRODUCTS_REASON = "Paper Trader: which products the venue trades"
TICKER_RESULT_FORMAT = "last={last} bid={bid} ask={ask}"
PRICES_RESULT_FORMAT = "{answered} of {asked} market(s) priced"
CANDLES_RESULT_FORMAT = "{count} candles received, latest close={close}"
PRODUCTS_RESULT_FORMAT = "{trading} trading, {dead} not trading"
NO_DATA_RESULT = "No data"
WAIT_RESULT_FORMAT = (
    "HTTP {status}: {message}; waited {waited_ms:.0f}ms, asking once more"
)
TICKER_DATA_USAGE = (
    "Held for the paper bots' price, bid and ask; the Paper Trader sends nothing"
)
PRICES_DATA_USAGE = (
    "Each paper bot's 5-second price, Current Position Value and zone check; "
    "the Paper Trader sends nothing"
)
CANDLES_DATA_USAGE = (
    "Held for the paper bots' voting window; the Paper Trader sends nothing"
)
PRODUCTS_DATA_USAGE = "Held to name the fleet products the venue does not trade"
REFUSED_FORMAT = (
    "PaperExchange answers {read_names} and cannot {name!r}. "
    "The Paper Trader receives and asks; it sends nothing."
)


@dataclass
class _Call:
    """One venue call: ``status``, ``body``, the venue's ``message`` on a
    refusal, ``elapsed_ms``, and ``waited_ms`` on a 429."""

    status: int
    body: Any
    message: str
    elapsed_ms: float
    waited_ms: float = 0.0


def weekly_rows(daily: Sequence[Sequence[float]]) -> list[list[float]]:
    """One weekly row per calendar week of ``daily`` through ``_rollup``, each
    bucket starting on Monday 00:00 UTC by ``MONDAY_OFFSET_MS``."""
    shifted = [[row[0] - MONDAY_OFFSET_MS, *row[1:6]] for row in daily]
    return [
        [float(int(row[0]) + MONDAY_OFFSET_MS), *row[1:6]]
        for row in _rollup(shifted, DAYS_PER_WEEK, WEEK_MS)
    ]


def bar_seconds(timeframe: str) -> int:
    """How many seconds one ``timeframe`` bar covers in ``TIMEFRAME_SECONDS``, 300 when unknown."""
    return TIMEFRAME_SECONDS.get(str(timeframe or ""), TIMEFRAME_SECONDS["5m"])


class PaperExchange:
    """Each venue's market reads, paced by ``_wait``, cached in
    ``TickerEntry`` and ``CacheEntry`` slots, recorded by ``_record``, with
    every write name refused by ``__getattribute__``."""

    def __init__(
        self,
        api_log: Optional[APIInteractionLog] = None,
        markets: Callable[..., Any] = public_market,
    ) -> None:
        """Record each call on ``api_log`` and build each venue's reader through ``markets``."""
        self._api_log = api_log if api_log is not None else APIInteractionLog()
        self._markets = markets
        self._connectors: Callable[[], dict] = no_connectors
        self._schedule: Optional[Callable[[Any], Any]] = None
        self._readers: dict[str, Any] = {}
        self._reader_lock = threading.Lock()
        self._pace_locks: dict[str, threading.Lock] = {}
        self._last_call_mono: dict[str, float] = {}
        self._cache_lock = threading.Lock()
        self._calls = 0
        self._call_times: dict[str, list[float]] = {}
        self._tickers: dict[tuple[str, str], TickerEntry] = {}
        self._candles: dict[tuple[str, str, str], CacheEntry] = {}
        self._hits = {"ticker": 0, "ohlcv": 0}
        self._fetches = {"ticker": 0, "ohlcv": 0}

    def calls_per_minute(self, venue: str) -> float:
        """How many calls ``venue`` took in the last ``CALL_RATE_SPAN_S`` seconds."""
        floor = time.monotonic() - CALL_RATE_SPAN_S
        with self._cache_lock:
            held = [
                one
                for one in self._call_times.get(str(venue or ""), ())
                if one >= floor
            ]
            self._call_times[str(venue or "")] = held
        return float(len(held))

    def pull_rate_summary(self) -> dict:
        """The ``MarketDataPool.pull_rate_summary`` keys over this adapter's own ticker and candle slots."""
        now = time.time()
        with self._cache_lock:
            tickers = list(self._tickers.values())
            candles = list(self._candles.values())
            hits = dict(self._hits)
            fetches = dict(self._fetches)
        ages = [(one.age_seconds, one.is_stale) for one in tickers if one.read_at]
        ages += [
            (now - one.fetch_time, now - one.fetch_time > one.ttl_seconds)
            for one in candles
            if one.fetch_time > 0
        ]
        spans = [age for age, _stale in ages]
        return {
            "wedged_locks_cleared": 0,
            "next_pull_s": None,
            "freshest_age_s": min(spans) if spans else None,
            "oldest_age_s": max(spans) if spans else None,
            "fetched_slots": len(ages),
            "stale_slots": sum(1 for _age, stale in ages if stale),
            "ticker_slots": len(tickers),
            "ohlcv_slots": len(candles),
            "balance_slots": 0,
            "ticker_hits": hits["ticker"],
            "ohlcv_hits": hits["ohlcv"],
            "balance_hits": 0,
            "ticker_fetches": fetches["ticker"],
            "ohlcv_fetches": fetches["ohlcv"],
            "balance_fetches": 0,
            "candle_waits": "",
        }

    def _count(self, bag: dict, kind: str) -> None:
        """Add one to ``bag[kind]`` under ``_cache_lock``."""
        with self._cache_lock:
            bag[kind] += 1

    def set_connector_source(
        self, connectors: Callable[[], dict], schedule: Callable[[Any], Any]
    ) -> None:
        """Read a broker or Robinhood venue through the connector ``connectors`` holds signed in for it, each read run by ``schedule``."""
        with self._reader_lock:
            self._connectors = connectors
            self._schedule = schedule
            self._readers.clear()

    def _reader(self, venue: str) -> Any:
        """The ``public_market`` reader of ``venue``, built on its first read."""
        with self._reader_lock:
            held = self._readers.get(venue)
            if held is None:
                held = self._markets(venue, self._connectors, self._schedule)
                self._readers[venue] = held
                self._pace_locks.setdefault(venue, threading.Lock())
            return held

    def route(self, venue: str) -> str:
        """The ``route`` of ``venue``'s reader: public, keyless, connector or unread."""
        return str(self._reader(str(venue or "")).route)

    def publishes_candles(self, venue: str) -> bool:
        """Whether ``venue``'s reader publishes a candle read of its own."""
        return bool(self._reader(str(venue or "")).publishes_candles)

    def calls(self) -> int:
        """How many venue calls ``_call`` has made; a cache hit adds none."""
        return self._calls

    def products(self, venue: str) -> list[Product]:
        """The products ``venue`` trades, one ``Product`` each, from one
        ``FETCH_MARKETS_ACTION`` call; an empty list on a refusal."""
        from ..exchange.api_logger import why_now

        named = str(venue or "")
        reason = why_now(PRODUCTS_REASON)
        read = self._reader(named).products_read()
        call = self._call(
            named, read, FETCH_MARKETS_ACTION, reason, PRODUCTS_DATA_USAGE
        )
        if call.status != 200:
            self._record(
                named, FETCH_MARKETS_ACTION, reason, read, call, API_LEVEL_ERROR
            )
            return []
        found = list(call.body or [])
        trading = [one for one in found if one.trades]
        self._record(
            named,
            FETCH_MARKETS_ACTION,
            reason,
            read,
            call,
            API_LEVEL_SUCCESS,
            PRODUCTS_RESULT_FORMAT.format(
                trading=len(trading), dead=len(found) - len(trading)
            ),
            PRODUCTS_DATA_USAGE,
        )
        return sorted(trading, key=lambda one: one.symbol)

    def ticker(self, venue: str, symbol: str) -> Optional[dict]:
        """``symbol``'s ``last`` (None when the venue answers no trade),
        ``best_bid``, ``best_ask`` and ``timestamp``, from the held
        ``TickerEntry`` within its window or one ``FETCH_TICKER_ACTION`` call;
        None when the venue answers nothing."""
        named = str(venue or "")
        key = (named, str(symbol))
        with self._cache_lock:
            held = self._tickers.get(key)
        if held is not None and not held.is_stale:
            self._count(self._hits, "ticker")
            return self._ticker_view(symbol, held)
        from ..exchange.api_logger import why_now

        self._count(self._fetches, "ticker")
        reason = why_now(TICKER_REASON_FORMAT.format(symbol=symbol))
        read = self._reader(named).ticker_read(str(symbol))
        call = self._call(named, read, FETCH_TICKER_ACTION, reason, TICKER_DATA_USAGE)
        if call.status != 200:
            self._record(
                named, FETCH_TICKER_ACTION, reason, read, call, API_LEVEL_ERROR
            )
            return None
        answered = call.body
        entry = TickerEntry.answered_now(
            named,
            str(symbol),
            last=float(answered.last or 0.0),
            bid=float(answered.bid or 0.0),
            ask=float(answered.ask or 0.0),
            timestamp=float(answered.timestamp or 0.0),
        )
        if not (entry.last or entry.bid or entry.ask):
            self._record(
                named,
                FETCH_TICKER_ACTION,
                reason,
                read,
                call,
                API_LEVEL_WARNING,
                NO_DATA_RESULT,
            )
            return None
        with self._cache_lock:
            self._tickers[key] = entry
        self._record(
            named,
            FETCH_TICKER_ACTION,
            reason,
            read,
            call,
            API_LEVEL_SUCCESS,
            TICKER_RESULT_FORMAT.format(
                last=fmt_price_coerced(entry.last),
                bid=fmt_price_coerced(entry.bid),
                ask=fmt_price_coerced(entry.ask),
            ),
            TICKER_DATA_USAGE,
        )
        return self._ticker_view(symbol, entry)

    def prices(
        self, markets: Sequence[tuple[str, str]]
    ) -> dict[tuple[str, str], float]:
        """The last trade price of each ``(venue, symbol)`` of ``markets`` its venue
        prices, keyed the same way, from one ``FETCH_TICKERS_ACTION`` call per venue."""
        by_venue: dict[str, list[str]] = {}
        for venue, symbol in markets:
            by_venue.setdefault(str(venue or ""), []).append(str(symbol))
        found: dict[tuple[str, str], float] = {}
        for venue, symbols in sorted(by_venue.items()):
            for symbol, price in self._venue_prices(venue, symbols).items():
                found[(venue, symbol)] = price
        return found

    def _venue_prices(self, venue: str, symbols: Sequence[str]) -> dict[str, float]:
        """The last trade price of each of ``symbols`` ``venue`` prices, by symbol;
        an empty answer on a refusal."""
        from ..exchange.api_logger import why_now

        asked = sorted(set(symbols))
        if not asked:
            return {}
        reason = why_now(PRICES_REASON_FORMAT.format(count=len(asked)))
        read = self._reader(venue).prices_read(asked)
        call = self._call(venue, read, FETCH_TICKERS_ACTION, reason, PRICES_DATA_USAGE)
        if call.status != 200:
            self._record(
                venue, FETCH_TICKERS_ACTION, reason, read, call, API_LEVEL_ERROR
            )
            return {}
        found = {str(one): float(price) for one, price in dict(call.body or {}).items()}
        self._record(
            venue,
            FETCH_TICKERS_ACTION,
            reason,
            read,
            call,
            API_LEVEL_SUCCESS if found else API_LEVEL_WARNING,
            (
                PRICES_RESULT_FORMAT.format(answered=len(found), asked=len(asked))
                if found
                else NO_DATA_RESULT
            ),
            PRICES_DATA_USAGE,
        )
        return found

    def candles(
        self,
        venue: str,
        symbol: str,
        timeframe: str = DEFAULT_CANDLE_TIMEFRAME,
        count: int = WINDOW_CANDLES,
        since_ms: Optional[int] = None,
    ) -> list[list[float]]:
        """The newest ``count`` bars of ``symbol`` at ``timeframe`` as
        ``[ts_ms, open, high, low, close, volume]`` rows oldest first, from the held
        ``CacheEntry`` while ``can_serve`` holds, else ``_newest`` asked for the
        cause ``CacheEntry.why_asked`` names; with ``since_ms``, one uncached
        ``_read_candles``; none where ``publishes_candles`` is False."""
        from ..exchange.api_logger import asked_because

        named = str(venue or "")
        reader = self._reader(named)
        if not reader.publishes_candles:
            return []
        bars = max(1, int(count))
        if since_ms is not None:
            limit = min(bars, reader.max_candles or bars)
            start_s = int(since_ms) // 1000
            end_s = start_s + bar_seconds(timeframe) * (limit - 1)
            return self._read_candles(
                named, reader, symbol, timeframe, start_s, end_s, limit, False
            )
        key = (named, str(symbol), str(timeframe))
        with self._cache_lock:
            held = self._candles.get(key)
        if held is not None and held.can_serve(bars):
            self._count(self._hits, "ohlcv")
            return list(held.candles[-bars:])
        self._count(self._fetches, "ohlcv")
        asked_at = time.time()
        because = (
            held.why_asked(bars, asked_at)
            if held is not None
            else "no candle of this market is held yet"
        )
        feeds = CANDLES_FEEDS_FORMAT.format(timeframe=timeframe, symbol=symbol)
        rolled = (
            timeframe == WEEKLY_TIMEFRAME
            and WEEKLY_TIMEFRAME not in reader.timeframes
            and DAILY_TIMEFRAME in reader.timeframes
        )
        with asked_because(feeds, because):
            if rolled:
                daily = self._newest(
                    named,
                    reader,
                    symbol,
                    DAILY_TIMEFRAME,
                    bars * DAYS_PER_WEEK,
                    int(asked_at),
                )
                rows = weekly_rows(daily)
            else:
                rows = self._newest(
                    named, reader, symbol, timeframe, bars, int(asked_at)
                )
        with self._cache_lock:
            self._candles[key] = CacheEntry(
                exchange_id=named,
                symbol=str(symbol),
                timeframe=timeframe,
                candles=rows,
                fetch_time=time.time(),
                asked_at=asked_at,
            )
        return list(rows[-bars:])

    def _ticker_view(self, symbol: str, entry: TickerEntry) -> dict:
        """The ``ticker`` answer built from ``entry``, zero fields as None."""
        return {
            "symbol": symbol,
            "last": entry.last or None,
            "best_bid": entry.bid or None,
            "best_ask": entry.ask or None,
            "timestamp": entry.timestamp,
        }

    def _newest(
        self,
        venue: str,
        reader: Any,
        symbol: str,
        timeframe: str,
        bars: int,
        end_s: int,
    ) -> list[list[float]]:
        """The newest ``bars`` rows up to ``end_s``, read newest page first in
        pages of at most ``max_candles``."""
        cap = reader.max_candles or bars
        seconds = bar_seconds(timeframe)
        held: dict[float, list[float]] = {}
        newest = True
        while len(held) < bars:
            chunk = min(cap, bars - len(held))
            start_s = end_s - seconds * chunk
            page = self._read_candles(
                venue, reader, symbol, timeframe, start_s, end_s, chunk, newest
            )
            if not page:
                break
            for row in page:
                held[row[0]] = row
            if len(page) < chunk:
                break
            end_s = int(page[0][0] // 1000) - 1
            newest = False
        return [held[ts] for ts in sorted(held)][-bars:]

    def _read_candles(
        self,
        venue: str,
        reader: Any,
        symbol: str,
        timeframe: str,
        start_s: int,
        end_s: int,
        limit: int,
        newest: bool,
    ) -> list[list[float]]:
        """One ``FETCH_OHLCV_ACTION`` call for ``limit`` bars of ``timeframe``
        between ``start_s`` and ``end_s``, the newest where ``newest``."""
        from ..exchange.api_logger import why_now

        reason = why_now(
            CANDLES_REASON_FORMAT.format(
                count=limit, timeframe=timeframe, symbol=symbol
            )
        )
        read: MarketRead = reader.candles_read(
            str(symbol), str(timeframe), int(start_s), int(end_s), int(limit), newest
        )
        call = self._call(venue, read, FETCH_OHLCV_ACTION, reason, CANDLES_DATA_USAGE)
        if call.status != 200:
            self._record(venue, FETCH_OHLCV_ACTION, reason, read, call, API_LEVEL_ERROR)
            return []
        rows = list(call.body or [])
        self._record(
            venue,
            FETCH_OHLCV_ACTION,
            reason,
            read,
            call,
            API_LEVEL_SUCCESS if rows else API_LEVEL_WARNING,
            (
                CANDLES_RESULT_FORMAT.format(
                    count=len(rows), close=fmt_price_coerced(rows[-1][4])
                )
                if rows
                else NO_DATA_RESULT
            ),
            CANDLES_DATA_USAGE,
        )
        return rows[-limit:]

    def _wait(self, venue: str, interval_s: float) -> None:
        """Sleep until ``interval_s`` has passed since ``_last_call_mono[venue]``."""
        gap = interval_s - (time.monotonic() - self._last_call_mono.get(venue, 0.0))
        if gap > 0:
            time.sleep(gap)

    def _run(self, read: MarketRead, interval_s: float) -> _Call:
        """``read.run`` as a ``_Call``: a refusal's ``VenueRefused`` status, and on
        a 429 ``waited_ms`` from ``retry_after_s`` or ``interval_s``."""
        started = time.monotonic()
        try:
            body = read.run()
        except VenueRefused as refused:
            call = _Call(
                refused.status,
                None,
                refused.message,
                (time.monotonic() - started) * 1000,
            )
            if call.status == TOO_MANY_REQUESTS:
                wait_s = (
                    refused.retry_after_s
                    if refused.retry_after_s is not None
                    else interval_s
                )
                call.waited_ms = wait_s * 1000
            return call
        return _Call(200, body, "", (time.monotonic() - started) * 1000)

    def _call(
        self,
        venue: str,
        read: MarketRead,
        action: str,
        reason: str,
        data_usage: str,
    ) -> _Call:
        """One ``_run`` of ``read`` under ``_pace_locks[venue]``, ``_wait`` before
        it and ``_last_call_mono[venue]`` stamped after it; a ``TOO_MANY_REQUESTS``
        answer is recorded through ``_record``, waited out for its ``waited_ms``,
        and asked once more."""
        interval = float(self._reader(venue).min_interval_s or 0.0)
        with self._reader_lock:
            pace = self._pace_locks.setdefault(venue, threading.Lock())
        with pace:
            self._wait(venue, interval)
            self._calls += 1
            with self._cache_lock:
                self._call_times.setdefault(venue, []).append(time.monotonic())
            call = self._run(read, interval)
            self._last_call_mono[venue] = time.monotonic()
            if call.status != TOO_MANY_REQUESTS:
                return call
            self._record(
                venue,
                action,
                reason,
                read,
                call,
                API_LEVEL_WARNING,
                WAIT_RESULT_FORMAT.format(
                    status=call.status, message=call.message, waited_ms=call.waited_ms
                ),
                data_usage,
            )
            time.sleep(call.waited_ms / 1000)
            self._wait(venue, interval)
            self._calls += 1
            with self._cache_lock:
                self._call_times.setdefault(venue, []).append(time.monotonic())
            call = self._run(read, interval)
            self._last_call_mono[venue] = time.monotonic()
            return call

    def _record(
        self,
        venue: str,
        action: str,
        reason: str,
        read: MarketRead,
        call: _Call,
        level: str,
        result: str = "",
        data_usage: str = "",
    ) -> None:
        """One ``APIInteractionLog.record`` entry for ``call`` with Live's fields;
        at ``API_LEVEL_ERROR`` the result is ``REFUSED_RESULT_FORMAT``."""
        self._api_log.record(
            exchange=venue,
            action=action,
            reason=reason,
            endpoint=read.endpoint,
            params=dict(read.params),
            result=(
                result
                if level != API_LEVEL_ERROR
                else REFUSED_RESULT_FORMAT.format(
                    status=call.status, message=call.message
                )
            ),
            elapsed_ms=call.elapsed_ms,
            level=level,
            data_usage=data_usage,
        )

    def __getattribute__(self, name: str):
        """Answer a private name or one of ``READ_NAMES``; refuse the rest."""
        if not name.startswith("_") and name not in READ_NAMES:
            raise SendRefused(REFUSED_FORMAT.format(read_names=READ_NAMES, name=name))
        return object.__getattribute__(self, name)

    def __getattr__(self, name: str):
        """Refuse a name outside ``READ_NAMES`` the class does not define."""
        raise SendRefused(REFUSED_FORMAT.format(read_names=READ_NAMES, name=name))


def read_fleet(exchange: PaperExchange, venue: str, symbols: Sequence[str]) -> dict:
    """One ``products`` read and one ``ticker`` read per symbol in ``symbols``
    through ``exchange``, answering the counts and the symbols the venue's
    trading products do not carry; ``untraded`` stays empty while
    ``products_answered`` is False, an unanswered list naming no product; each
    read names the paper bots just added to the fleet as its cause."""
    from ..exchange.api_logger import asked_because

    named = str(venue or "")
    feeds = (
        f"the Paper tab's count of which of {len(symbols)} added market(s) "
        "the venue trades and prices"
    )
    with asked_because(feeds, "paper bots were added to the fleet"):
        trading = {one.symbol for one in exchange.products(named)}
        products_answered = bool(trading)
        untraded = [
            one
            for one in symbols
            if products_answered and str(one).upper() not in trading
        ]
        answered = sum(1 for one in symbols if exchange.ticker(named, one) is not None)
    return {
        "exchange": named,
        "products": len(trading),
        "products_answered": products_answered,
        "records": len(symbols),
        "traded": len(symbols) - len(untraded) if products_answered else 0,
        "answered": answered,
        "untraded": untraded,
        "calls": exchange.calls(),
    }


def feed_symbol(products: Sequence[Product]) -> str:
    """The first of ``products`` the venue priced, else the first, else ``""``."""
    priced = [one for one in products if one.price]
    chosen = (priced or list(products))[:1]
    return chosen[0].symbol if chosen else ""


def read_venue(exchange: PaperExchange, venue: str) -> dict:
    """One ``products`` read of ``venue``, then one ``ticker`` and one ``candles`` read of its ``feed_symbol``."""
    from ..exchange.api_logger import asked_because

    named = str(venue or "")
    with asked_because(VENUE_READ_FEEDS, VENUE_READ_CAUSE):
        products = exchange.products(named)
        symbol = feed_symbol(products)
        ticker = exchange.ticker(named, symbol) if symbol else None
        rows = exchange.candles(named, symbol) if symbol else []
    return {
        "read": VENUE_READ,
        "exchange": named,
        "products": len(products),
        "symbol": symbol,
        "last": (ticker or {}).get("last"),
        "candles": len(rows),
        "timeframe": DEFAULT_CANDLE_TIMEFRAME,
        "publishes_candles": exchange.publishes_candles(named),
    }


__all__ = [
    "FETCH_MARKETS_ACTION",
    "FETCH_OHLCV_ACTION",
    "FETCH_TICKER_ACTION",
    "FETCH_TICKERS_ACTION",
    "DEFAULT_CANDLE_TIMEFRAME",
    "READ_NAMES",
    "VENUE_READ",
    "WEEKLY_TIMEFRAME",
    "PaperExchange",
    "bar_seconds",
    "feed_symbol",
    "read_fleet",
    "read_venue",
    "weekly_rows",
]
