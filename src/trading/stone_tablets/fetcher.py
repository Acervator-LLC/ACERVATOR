"""Gap-driven Stone Tablet fetching.

``GapFiller`` asks an ``ExchangeAdapter`` for the ``request_windows`` over the gaps
``missing_ranges`` reports for one asset at one stored size, and ingests what comes back.
``adapter_builder`` answers the adapter of each venue id the platform offers, each reading
that venue's own candles through ``PublicCandles`` or, for Robinhood, its minute record.
``main`` runs ``status`` and ``discover`` offline and ``catch-up`` over each venue's own
candles; ``build-ytd`` and ``universe`` need a live connector.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from typing import Any, Callable, Optional

from src.core.retry import exponential_delay, retry_async
from src.exchange.timeframes import (
    UnservedCandle,
    available_timeframes,
    refuse_unserved,
)

from .registry import (
    NATIVE_TIMEFRAME,
    StoneTabletsRegistry,
    get_registry,
    step_ms,
    stored_timeframe,
)

logger = logging.getLogger("acervator.stone_tablets.fetcher")

YTD_START_MS: int = int(datetime(2026, 4, 1, tzinfo=timezone.utc).timestamp() * 1000)
"""2026-04-01T00:00:00Z in epoch milliseconds, the default ``since_ms`` for
``build_ytd`` and ``build_universe``."""

STEP_5M_MS: int = 300 * 1000

BOT_STATE_PATH: Path = Path(os.path.expanduser("~/.acervator/bot_state.json"))

READ_CANDLES: int = 300
"""Candles one request asks of a venue whose reader declares no ``max_candles``,
``src/trading/candle_feed.py, in READ_CANDLES``."""

NOT_LISTED_STATUS: int = 404
"""The status ``refusal_status`` answers where the venue does not list the market."""

BAD_REQUEST_STATUS: int = 400

NOT_LISTED_REFUSALS: tuple[str, ...] = ("BadSymbol",)
"""The ccxt error names a refusal opens with where the venue does not list the market."""

SOURCE_FORMAT: str = "{exchange_id}_candles_{timeframe}"
"""The ``source`` a ``GapFiller`` writes into a tablet it makes, unless it is given one."""


def closed_until_ms(
    now_ms: Optional[int] = None, timeframe: str = NATIVE_TIMEFRAME
) -> int:
    """The open time, epoch milliseconds, of the newest closed ``timeframe`` candle at
    ``now_ms``; for a size dividing no day, ``now_ms`` less one step, by which any
    candle opened then has closed."""
    now = (
        int(datetime.now(timezone.utc).timestamp() * 1000)
        if now_ms is None
        else int(now_ms)
    )
    step = step_ms(timeframe)
    if step_ms("1d") % step:
        return now - step
    return (now // step) * step - step


def refusal_status(exc: BaseException) -> int:
    """The HTTP status ``exc`` carries, ``NOT_LISTED_STATUS`` for a ccxt refusal
    ``NOT_LISTED_REFUSALS`` names, and zero for any other."""
    status = int(getattr(exc, "status", 0) or 0)
    if status:
        return status
    text = str(getattr(exc, "message", "") or exc)
    return NOT_LISTED_STATUS if text.startswith(NOT_LISTED_REFUSALS) else 0


@dataclass
class FetchAttempt:
    """One chunk result: ``candles`` on success, or ``error`` and the venue's HTTP
    ``status`` on failure.

    ``GapFiller`` counts each into a ``FillReport``.
    """

    since_ms: int
    until_ms: int
    candles: list[list[float]] = field(default_factory=list)
    error: Optional[str] = None
    status: int = 0


class ExchangeAdapter:
    """Base for per-exchange fetching.

    A subclass sets ``chunk_limit``, ``chunk_sleep_s`` and ``page_rows``, the rows one
    venue request answers, and implements ``fetch_chunk``; ``records_answers`` is True
    where every step a ``fetch_chunk`` asks comes back as a candle or as none the venue
    holds.
    """

    exchange_id: str = ""
    chunk_limit: int = 300
    chunk_sleep_s: float = 1.0
    page_rows: int = 0
    retry_max: int = 3
    retry_base_s: float = 2.0
    records_answers: bool = False

    def __init__(self, connector: Any) -> None:
        self._connector = connector

    async def fetch_chunk(
        self,
        asset: str,
        quote: str,
        since_ms: int,
        until_ms: int,
        timeframe: str = NATIVE_TIMEFRAME,
    ) -> FetchAttempt:
        """Fetch one OHLCV chunk between ``since_ms`` and ``until_ms``.

        Raises ``NotImplementedError``; ``CandleAdapter`` overrides it.
        """
        raise NotImplementedError

    def chunk_span_ms(self, timeframe: str = NATIVE_TIMEFRAME) -> int:
        """``chunk_limit`` steps of ``timeframe``, in milliseconds."""
        return self.chunk_limit * step_ms(timeframe)

    @staticmethod
    def is_retryable(exc: BaseException) -> bool:
        """True when a failed ``fetch_chunk`` is worth another attempt: never for
        ``UnservedCandle``, a bad request or a market the venue does not list."""
        if isinstance(exc, UnservedCandle):
            return False
        return refusal_status(exc) not in (BAD_REQUEST_STATUS, NOT_LISTED_STATUS)


class CandleAdapter(ExchangeAdapter):
    """One venue's candles through ``connector.get_ohlcv``, kept as the venue answered them.

    ``fetch_chunk`` asks ``chunk_limit`` candles from ``since_ms`` in epoch milliseconds
    and keeps each row opening at or before ``until_ms``.
    """

    async def fetch_chunk(
        self,
        asset: str,
        quote: str,
        since_ms: int,
        until_ms: int,
        timeframe: str = NATIVE_TIMEFRAME,
    ) -> FetchAttempt:
        symbol = f"{asset.upper()}/{quote.upper()}"

        async def _fetch_once() -> FetchAttempt:
            # until_ms is not sent; rows past it are dropped below.
            rows = await self._connector.get_ohlcv(
                symbol, timeframe, limit=self.chunk_limit, since=int(since_ms)
            )
            # Each row is [ts_ms, open, high, low, close, volume].
            cleaned: list[list[float]] = []
            for r in rows or []:
                try:
                    ts = int(r[0])
                    if ts < 1e12:
                        ts *= 1000
                    if ts > until_ms:
                        continue
                    cleaned.append(
                        [
                            ts,
                            float(r[1]),
                            float(r[2]),
                            float(r[3]),
                            float(r[4]),
                            float(r[5]),
                        ]
                    )
                except (TypeError, ValueError, IndexError):
                    continue
            return FetchAttempt(since_ms=since_ms, until_ms=until_ms, candles=cleaned)

        def _note_fetch_failure(
            exc: BaseException, attempt: int, will_retry: bool, delay: float
        ) -> None:
            tail = (
                f"— sleeping {delay:.1f}s before retry"
                if will_retry
                else "— no attempts left"
            )
            logger.warning(
                "%s fetch %s [%d..%d] attempt %d/%d failed: %s %s",
                self.exchange_id,
                symbol,
                since_ms,
                until_ms,
                attempt + 1,
                self.retry_max,
                f"{type(exc).__name__}: {exc}",
                tail,
            )

        if self.retry_max < 1:
            return FetchAttempt(
                since_ms=since_ms,
                until_ms=until_ms,
                candles=[],
                error="all retries exhausted",
            )
        try:
            return await retry_async(
                _fetch_once,
                attempts=self.retry_max,
                delay_for=exponential_delay(self.retry_base_s),
                is_retryable=self.is_retryable,
                on_failure=_note_fetch_failure,
            )
        except Exception as exc:
            # Reported through FetchAttempt.error, never raised to GapFiller.
            return FetchAttempt(
                since_ms=since_ms,
                until_ms=until_ms,
                candles=[],
                error=f"{type(exc).__name__}: {exc}",
                status=refusal_status(exc),
            )


class CoinbaseAdapter(CandleAdapter):
    """Coinbase's chunk, pace and retry figures, which ``RaCoinbaseAdapter`` carries."""

    exchange_id = "coinbase"
    chunk_limit = 350
    chunk_sleep_s = 1.3
    retry_max = 4
    retry_base_s = 2.0


class PublicCandles:
    """One venue's candles through its ``public_market`` reader, or the signed-in
    connector ``connectors`` holds for a broker, read by ``schedule``."""

    def __init__(
        self,
        venue: str,
        connectors: Optional[Callable[[], dict]] = None,
        schedule: Optional[Callable[[Any], Any]] = None,
    ) -> None:
        from ...exchange.public_market import no_connectors, public_market

        self.venue = str(venue)
        self._reader = public_market(
            self.venue,
            connectors if connectors is not None else no_connectors,
            schedule,
        )

    @property
    def page_rows(self) -> int:
        """Candles one request answers: the reader's ``max_candles``, else
        ``READ_CANDLES``."""
        return int(self._reader.max_candles or READ_CANDLES)

    @property
    def pace_s(self) -> float:
        """Seconds the venue asks between two requests, the reader's ``min_interval_s``."""
        return float(self._reader.min_interval_s or 0.0)

    def candle_read(
        self, symbol: str, timeframe: str, limit: int, since: Optional[int]
    ) -> Any:
        """The reader's ``MarketRead`` of ``limit`` candles from ``since``, the newest
        ``limit`` where ``since`` is None; ``UnservedCandle`` before any request at a size
        ``available_timeframes`` does not name for the venue."""
        refuse_unserved(self.venue, str(timeframe), available_timeframes(self.venue))
        step_s = step_ms(str(timeframe)) // 1000
        start_s = (
            int(since) // 1000
            if since is not None
            else int(datetime.now(timezone.utc).timestamp()) - int(limit) * step_s
        )
        return self._reader.candles_read(
            str(symbol),
            str(timeframe),
            start_s,
            start_s + int(limit) * step_s,
            int(limit),
            newest=since is None,
        )

    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = NATIVE_TIMEFRAME,
        limit: int = READ_CANDLES,
        since: Optional[int] = None,
    ) -> list[list[float]]:
        """``limit`` rows of ``[ts_ms, open, high, low, close, volume]`` from ``since``,
        oldest first, one ``candle_read`` per ``page_rows``."""
        rows: list[list[float]] = []
        cursor = None if since is None else int(since)
        remaining = int(limit)
        while remaining > 0:
            asked = min(remaining, self.page_rows)
            read = self.candle_read(symbol, timeframe, asked, cursor)
            rows.extend(list(row) for row in await asyncio.to_thread(read.run))
            remaining -= asked
            if cursor is None:
                break
            cursor += asked * step_ms(str(timeframe))
        return rows


class VenueAdapter(CandleAdapter):
    """The ``CandleAdapter`` of one venue id, its chunk, page and pace taken from the
    venue's ``PublicCandles``."""

    def __init__(self, connector: Any, exchange_id: str) -> None:
        reads = connector if connector is not None else PublicCandles(exchange_id)
        super().__init__(reads)
        self.exchange_id = str(exchange_id)
        self.page_rows = int(reads.page_rows)
        self.chunk_limit = self.page_rows
        self.chunk_sleep_s = float(reads.pace_s)


class RecordAdapter(ExchangeAdapter):
    """Robinhood's ``minute_record`` as a tablet source: ``fetch_chunk`` reads its closed candles and sends no request."""

    exchange_id = "robinhood"
    chunk_limit = 8640
    chunk_sleep_s = 0.0
    retry_max = 1
    retry_base_s = 0.0
    records_answers = True

    async def fetch_chunk(
        self,
        asset: str,
        quote: str,
        since_ms: int,
        until_ms: int,
        timeframe: str = NATIVE_TIMEFRAME,
    ) -> FetchAttempt:
        """The closed ``timeframe`` candles ``minute_record`` holds from ``since_ms`` to ``until_ms``."""
        import time

        from ...exchange.data_pool import TF_SECONDS
        from ...exchange.price_minutes import minute_record

        step_ms = TF_SECONDS[timeframe] * 1000
        closed_ms = int(time.time() * 1000) // step_ms * step_ms
        spans = max(1, (int(until_ms) - int(since_ms)) // step_ms + 1)
        rows = minute_record(self.exchange_id).candles(
            f"{asset.upper()}/{quote.upper()}", timeframe, spans, since_ms=int(since_ms)
        )
        return FetchAttempt(
            since_ms=since_ms,
            until_ms=until_ms,
            candles=[
                row
                for row in rows
                if row[0] <= int(until_ms) and row[0] + step_ms <= closed_ms
            ],
        )


def adapter_builder(venue: str) -> Optional[Callable[[Any], ExchangeAdapter]]:
    """``RecordAdapter`` for its own ``exchange_id``, a ``VenueAdapter`` for an id that
    ``SUPPORTED_EXCHANGES`` or ``BROKER_CONNECTORS`` names, and None for any other."""
    from ...exchange.ccxt_connector import SUPPORTED_EXCHANGES
    from ...stocks.alpaca_connector import BROKER_CONNECTORS

    if venue == RecordAdapter.exchange_id:
        return RecordAdapter
    if venue in SUPPORTED_EXCHANGES or venue in BROKER_CONNECTORS:
        return partial(VenueAdapter, exchange_id=venue)
    return None


@dataclass
class FillReport:
    """What one ``fill_asset`` asked and wrote; ``status`` is the HTTP code of the error
    that stopped it, and ``gaps_recorded`` the answered steps holding no candle."""

    asset: str
    exchange_id: str
    gaps_requested: int
    chunks_attempted: int
    chunks_ok: int
    chunks_error: int
    candles_appended: int
    errors: list[str] = field(default_factory=list)
    gaps_recorded: int = 0
    status: int = 0


def request_windows(
    gaps: list[tuple[int, int]], chunk_limit: int, step: int = STEP_5M_MS
) -> list[tuple[int, int]]:
    """One ``[start_ms, end_ms]`` window of at most ``chunk_limit`` steps of ``step``
    milliseconds from each missing step no earlier window covers, never past the last
    gap's end."""
    if not gaps or chunk_limit <= 0:
        return []
    last_end = gaps[-1][1]
    span_ms = (chunk_limit - 1) * step
    windows: list[tuple[int, int]] = []
    for gap_start, gap_end in gaps:
        start = gap_start
        if windows and start <= windows[-1][1]:
            start = windows[-1][1] + step
        while start <= gap_end:
            end = min(start + span_ms, last_end)
            windows.append((start, end))
            start = end + step
    return windows


class GapFiller:
    """Fills one asset's gaps from an ``ExchangeAdapter``.

    ``fill_asset`` asks one ``request_windows`` window at a time, stops at the first
    error, and writes what came back through one ``ingest_candles`` call.
    """

    def __init__(
        self,
        registry: StoneTabletsRegistry,
        adapter: ExchangeAdapter,
        quote_currency: str = "USD",
        source: str = "",
        log: logging.Logger = logger,
    ) -> None:
        self._reg = registry
        self._adapter = adapter
        self._quote = quote_currency
        self._source = source
        self._log = log

    async def fill_asset(
        self,
        asset: str,
        since_ms: int,
        until_ms: int,
        timeframe: str = NATIVE_TIMEFRAME,
    ) -> FillReport:
        """Fetch every step ``missing_ranges`` reports in ``[since_ms, until_ms]`` at the
        size ``stored_timeframe`` names for ``timeframe``, and write it; where
        ``records_answers`` holds at ``NATIVE_TIMEFRAME``, ``record_answered`` keeps each
        window.

        Returns the ``FillReport``.
        """
        exchange_id = self._adapter.exchange_id
        stored = stored_timeframe(timeframe) or NATIVE_TIMEFRAME
        report = FillReport(
            asset=asset.upper(),
            exchange_id=exchange_id,
            gaps_requested=0,
            chunks_attempted=0,
            chunks_ok=0,
            chunks_error=0,
            candles_appended=0,
        )
        gaps = self._reg.missing_ranges(
            asset, since_ms, until_ms, stored, exchange_id=exchange_id
        )
        report.gaps_requested = len(gaps)
        if not gaps:
            self._log.info(
                "gap-fill %s@%s: already fully covered " "[%d..%d]",
                asset,
                exchange_id,
                since_ms,
                until_ms,
            )
            return report
        rows: list[list[float]] = []
        answered: list[tuple[int, int]] = []
        windows = request_windows(gaps, self._adapter.chunk_limit, step_ms(stored))
        for start, end in windows:
            report.chunks_attempted += 1
            attempt = await self._adapter.fetch_chunk(
                asset, self._quote, start, end, stored
            )
            if attempt.error:
                report.chunks_error += 1
                report.status = attempt.status
                report.errors.append(f"chunk [{start}..{end}]: {attempt.error}")
                self._log.warning(
                    "gap-fill %s@%s chunk failed: %s",
                    asset,
                    exchange_id,
                    attempt.error,
                )
                break
            report.chunks_ok += 1
            rows.extend(row for row in attempt.candles if start <= int(row[0]) <= end)
            answered.append((start, end))
            await asyncio.sleep(self._adapter.chunk_sleep_s)
        if rows:
            report.candles_appended = self._reg.ingest_candles(
                asset=asset,
                timeframe=stored,
                rows=rows,
                source=self._source
                or SOURCE_FORMAT.format(exchange_id=exchange_id, timeframe=stored),
                exchange_id=exchange_id,
            )
        if answered and self._adapter.records_answers and stored == NATIVE_TIMEFRAME:
            report.gaps_recorded = self._reg.record_answered(
                asset, exchange_id, answered
            )
        self._log.info(
            "gap-fill %s@%s DONE: %d chunks OK, %d errors, " "%d candles appended",
            asset,
            exchange_id,
            report.chunks_ok,
            report.chunks_error,
            report.candles_appended,
        )
        return report


def _parse_bot_state_targets(
    path: Path = BOT_STATE_PATH,
) -> list[tuple[str, str]]:
    """Return sorted ``(asset, exchange_id)`` pairs from the bots in ``path``, an empty
    venue where a bot names none.

    An absent ``path``, an unreadable one and one whose fleet payload is sealed
    each yield an empty list, and the last two say so.
    """
    from ...core.state_manager import FLEET_SEALED_NOTE, fleet_sealed, load_state_file

    if not path.exists():
        return []
    try:
        data = load_state_file(path)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("target discovery: bot_state.json unreadable: %s", exc)
        return []
    if fleet_sealed(data):
        logger.warning("target discovery: %s", FLEET_SEALED_NOTE)
        return []
    bots = data.get("bots") or {}
    seen: set[tuple[str, str]] = set()
    for entry in bots.values():
        if not isinstance(entry, dict):
            continue
        cfg = entry.get("config") or {}
        symbol = str(cfg.get("symbol", "") or "")
        exchange_id = str(cfg.get("exchange_id", "") or "")
        if "/" not in symbol:
            continue
        asset = symbol.split("/", 1)[0].strip().upper()
        if asset:
            seen.add((asset, exchange_id))
    return sorted(seen)


def _parse_bot_manager_targets(
    bot_manager: Any,
) -> list[tuple[str, str]]:
    """Return sorted ``(asset, exchange_id)`` pairs from ``bot_manager._bots``.

    Each bot's ``config.symbol`` supplies the asset and ``config.exchange_id``
    the exchange, an empty venue where the config names none.
    """
    if bot_manager is None:
        return []
    seen: set[tuple[str, str]] = set()
    try:
        bots = list(getattr(bot_manager, "_bots", {}).values())
    except Exception:  # noqa: BLE001 - bot_manager surface
        return []
    for bot in bots:
        try:
            cfg = getattr(bot, "config", None)
            if cfg is None:
                continue
            symbol = str(getattr(cfg, "symbol", "") or "")
            exchange_id = str(getattr(cfg, "exchange_id", "") or "")
            if "/" not in symbol:
                continue
            asset = symbol.split("/", 1)[0].strip().upper()
            if asset:
                seen.add((asset, exchange_id))
        except Exception as _bx:  # noqa: BLE001 - defensive per-bot
            logger.debug("target discovery: bot skipped: %s", _bx)
    return sorted(seen)


class TargetAssetDiscovery:
    """Lists the ``(asset, exchange_id)`` pairs to fill.

    ``enumerate`` returns ``_parse_bot_manager_targets`` when a ``bot_manager``
    is set and yields pairs, and ``_parse_bot_state_targets`` otherwise.
    """

    def __init__(
        self,
        bot_manager: Any = None,
        bot_state_path: Path = BOT_STATE_PATH,
    ) -> None:
        self._bot_manager = bot_manager
        self._state_path = bot_state_path

    def enumerate(self) -> list[tuple[str, str]]:
        if self._bot_manager is not None:
            live = _parse_bot_manager_targets(self._bot_manager)
            if live:
                return live
        return _parse_bot_state_targets(self._state_path)


@dataclass
class BuildReport:
    reports: list[FillReport] = field(default_factory=list)
    started_at_ms: int = 0
    finished_at_ms: int = 0

    @property
    def total_candles(self) -> int:
        return sum(r.candles_appended for r in self.reports)

    @property
    def total_errors(self) -> int:
        return sum(r.chunks_error for r in self.reports)

    @property
    def duration_s(self) -> float:
        if self.started_at_ms and self.finished_at_ms:
            return (self.finished_at_ms - self.started_at_ms) / 1000.0
        return 0.0


async def discover_all_exchange_markets(
    connector: Any,
    quote_filter: tuple = ("USD", "USDC"),
) -> list[tuple[str, str]]:
    """Return sorted ``(base, quote)`` pairs from ``connector.get_markets``.

    A market is kept when it reports ``active`` and its quote is in
    ``quote_filter``; a ``None`` connector returns an empty list.
    """
    if connector is None:
        return []
    try:
        markets = await connector.get_markets()
    except Exception as exc:  # noqa: BLE001 - connector surface
        logger.warning("discover_all_exchange_markets: %s", exc)
        return []
    out: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for m in markets or []:
        base = str(getattr(m, "base", "") or "").upper()
        quote = str(getattr(m, "quote", "") or "").upper()
        active = bool(getattr(m, "active", True))
        if not active or not base or quote not in quote_filter:
            continue
        key = (base, quote)
        if key in seen:
            continue
        seen.add(key)
        out.append(key)
    return sorted(out)


class BuildOrchestrator:
    """Runs ``GapFiller`` over many assets, one at a time.

    ``build_ytd`` fills every pair ``TargetAssetDiscovery.enumerate`` returns;
    ``build_universe`` fills every market on one exchange.
    """

    def __init__(
        self,
        registry: StoneTabletsRegistry,
        adapters_by_exchange: dict[str, ExchangeAdapter],
        discovery: TargetAssetDiscovery,
        quote_currency: str = "USD",
    ) -> None:
        self._reg = registry
        self._adapters = adapters_by_exchange
        self._discovery = discovery
        self._quote = quote_currency

    async def build_universe(
        self,
        exchange_id: str,
        connector: Any,
        since_ms: int = YTD_START_MS,
        until_ms: Optional[int] = None,
        quote_filter: tuple = ("USD", "USDC"),
    ) -> "BuildReport":
        """Fill ``since_ms`` to ``until_ms`` for every market under
        ``quote_filter``.

        Returns an empty ``BuildReport`` when ``_adapters`` holds no adapter
        for ``exchange_id``.
        """
        if until_ms is None:
            until_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        adapter = self._adapters.get(exchange_id)
        if adapter is None:
            logger.warning("build_universe: no adapter for exchange %s", exchange_id)
            return BuildReport()
        pairs = await discover_all_exchange_markets(
            connector, quote_filter=quote_filter
        )
        logger.info(
            "build_universe: %s discovered %d active market(s) " "matching quotes %s",
            exchange_id,
            len(pairs),
            list(quote_filter),
        )
        started = int(datetime.now(timezone.utc).timestamp() * 1000)
        report = BuildReport(started_at_ms=started)
        for base, quote in pairs:
            filler = GapFiller(self._reg, adapter, quote_currency=quote)
            r = await filler.fill_asset(base, since_ms, until_ms)
            report.reports.append(r)
        report.finished_at_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        logger.info(
            "build_universe DONE: %d assets, %d candles appended, "
            "%d chunk errors, %.1fs wall-clock",
            len(report.reports),
            report.total_candles,
            report.total_errors,
            report.duration_s,
        )
        return report

    async def build_ytd(
        self,
        since_ms: int = YTD_START_MS,
        until_ms: Optional[int] = None,
    ) -> BuildReport:
        if until_ms is None:
            until_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        started = int(datetime.now(timezone.utc).timestamp() * 1000)
        targets = self._discovery.enumerate()
        logger.info(
            "build_ytd: %d target (asset, exchange) pair(s) " "discovered", len(targets)
        )
        report = BuildReport(started_at_ms=started)
        for asset, exchange_id in targets:
            adapter = self._adapters.get(exchange_id)
            if adapter is None:
                logger.warning(
                    "build_ytd: no adapter for exchange %s; " "skipping %s",
                    exchange_id,
                    asset,
                )
                continue
            filler = GapFiller(self._reg, adapter, quote_currency=self._quote)
            r = await filler.fill_asset(asset, since_ms, until_ms)
            report.reports.append(r)
        report.finished_at_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        logger.info(
            "build_ytd DONE: %d assets, %d candles appended, "
            "%d chunk errors, %.1fs wall-clock",
            len(report.reports),
            report.total_candles,
            report.total_errors,
            report.duration_s,
        )
        return report


def _cli_status(reg: StoneTabletsRegistry) -> int:
    cov = reg.coverage_summary()
    if not cov:
        print("Stone Tablets: EMPTY. Run `build-ytd` to populate.")
        return 0
    print(f"Stone Tablets coverage — {len(cov)} (asset, exchange) pair(s):")
    print(
        f"  {'asset':<10} {'exch':<10} {'candles':>10}  "
        f"{'first (UTC)':<20} {'last (UTC)':<20}  years"
    )
    for c in cov:
        first = (
            datetime.fromtimestamp(c.first_ts_ms / 1000.0, tz=timezone.utc).isoformat(
                timespec="minutes"
            )
            if c.first_ts_ms
            else "—"
        )
        last = (
            datetime.fromtimestamp(c.last_ts_ms / 1000.0, tz=timezone.utc).isoformat(
                timespec="minutes"
            )
            if c.last_ts_ms
            else "—"
        )
        print(
            f"  {c.asset:<10} {c.exchange_id:<10} "
            f"{c.total_candles:>10}  "
            f"{first:<20} {last:<20}  {c.years}"
        )
    stale = reg.stale_assets(threshold_days=2)
    if stale:
        print(f"\nStale (last candle > 2d old): " f"{', '.join(stale)}")
    return 0


def _cli_discover() -> int:
    targets = TargetAssetDiscovery().enumerate()
    print(f"Active targets discovered from bot_state.json: " f"{len(targets)}")
    for asset, eid in targets:
        print(f"  {asset:<10} {eid}")
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.trading.stone_tablets.fetcher",
        description=__doc__.split("\n\n")[0] if __doc__ else "",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Coverage report")
    sub.add_parser("discover", help="List active targets")

    p_build = sub.add_parser(
        "build-ytd", help="Discover active targets + fill YTD gaps for each"
    )
    p_build.add_argument(
        "--since-ms",
        type=int,
        default=YTD_START_MS,
        help=f"Start of coverage window (default: {YTD_START_MS})",
    )

    p_uni = sub.add_parser(
        "universe",
        help=(
            "Fetch YTD tablets for every active USD/USDC market "
            "on an exchange, not only the assets bots trade today."
        ),
    )
    p_uni.add_argument("--exchange", required=True)
    p_uni.add_argument("--since-ms", type=int, default=YTD_START_MS)
    p_uni.add_argument(
        "--quote-filter",
        nargs="+",
        default=["USD", "USDC"],
        help="Quote currencies to include (default: USD USDC)",
    )

    p_catch_up = sub.add_parser(
        "catch-up",
        help=(
            "Bring every tablet under --root to the newest closed candle from its "
            "venue's own candles, with no key."
        ),
    )
    p_catch_up.add_argument("--root", type=Path, default=None)

    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )

    if args.cmd == "catch-up":
        from .catch_up import run_catch_up

        return run_catch_up(args.root)

    reg = get_registry()

    if args.cmd == "status":
        return _cli_status(reg)
    if args.cmd == "discover":
        return _cli_discover()

    # build-ytd and universe need a connector this CLI cannot build.
    print(
        f"[{args.cmd}] requires a live exchange connector, which this CLI "
        "does not build. Only 'status', 'discover' and 'catch-up' run here."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())


__all__ = [
    "BOT_STATE_PATH",
    "BuildOrchestrator",
    "BuildReport",
    "CandleAdapter",
    "CoinbaseAdapter",
    "ExchangeAdapter",
    "FetchAttempt",
    "FillReport",
    "GapFiller",
    "NOT_LISTED_STATUS",
    "PublicCandles",
    "READ_CANDLES",
    "RecordAdapter",
    "STEP_5M_MS",
    "TargetAssetDiscovery",
    "VenueAdapter",
    "YTD_START_MS",
    "adapter_builder",
    "closed_until_ms",
    "discover_all_exchange_markets",
    "main",
    "refusal_status",
    "request_windows",
]
