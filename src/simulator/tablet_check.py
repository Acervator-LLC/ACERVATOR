"""``bring_current`` brings each tablet a Validation run reads current with the History data, under ``STONE_TABLETS_DIR``."""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
import time
import urllib.request
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.error import HTTPError

from .clone.bubble import RunClock, held_clock
from .clone.core.safe_url import SafeRequest
from .clone.exchange.ccxt_connector import NAMED_TICKERS
from .clone.exchange.market_inspector_fetcher import PUBLIC_MIN_INTERVAL_S
from .clone.exchange.timeframes import (
    VENUE_CANDLE_WORDS,
    UnservedCandle,
    available_timeframes,
    refuse_unserved,
)
from .clone.trading.stone_tablets.catch_up import TABLET_QUOTES, PublicCandleAdapter
from .clone.trading.stone_tablets.fetcher import (
    YTD_START_MS,
    CoinbaseAdapter,
    FetchAttempt,
    GapFiller,
    closed_until_ms,
)
from .clone.trading.stone_tablets.registry import (
    NATIVE_TIMEFRAME,
    StoneTabletsRegistry,
    step_ms,
)
from .clone.trading.stone_tablets.storage import (
    STONE_TABLETS_DIR,
    TabletEntry,
    ensure_root,
    read_manifest,
    read_tablet,
    write_manifest,
)

logger = logging.getLogger("acervator.simulator.tablet_check")

#: Coinbase Advanced Trade's public products root; ``/{product}/candles`` under it takes no key.
MARKET_ROOT = NAMED_TICKERS[CoinbaseAdapter.exchange_id].address
REQUEST_TIMEOUT_S = 15.0
STOPPED_TEXT = "the run was stopped"
NO_ANSWER_TEXT = "the venue answered no candle past it"
NO_READER_FORMAT = "the Simulator reads public candles from {venue} only"

INFO = "info"
WARNING = "warning"
SUCCESS = "success"

START_FORMAT = (
    "Stone Tablets: checking {count} tablet(s) against the History data before the "
    "run, in {root}."
)
CURRENT_FORMAT = (
    "{market}: current, last candle {last} UTC reaches the last fill's candle "
    "{fill} UTC; no request."
)
BROUGHT_FORMAT = (
    "{market}: brought current, {copied} file(s) copied and {taken} candle(s) "
    "taken from the program's tablets, {added} candle(s) added over {requests} "
    "request(s); last candle {last} UTC."
)
SHORT_FORMAT = (
    "{market}: not brought current, last candle {last} UTC is before the last "
    "fill's candle {fill} UTC; {error}."
)
UNFILLED_FORMAT = "{market}: no fill in the History data, so not checked."
END_FORMAT = (
    "Stone Tablets checked: {count} tablet(s), {current} already current, "
    "{brought} brought current with {added} candle(s) over {requests} request(s), "
    "{short} not brought current{named}."
)


class WallClock(RunClock):
    """A ``RunClock`` whose ``now_s`` is the wall clock, held by ``bring_current`` while it reads the venue."""

    @property
    def now_s(self) -> float:
        """The wall clock in epoch seconds."""
        return time.time()

    @now_s.setter
    def now_s(self, seconds: float) -> None:
        """Keep the wall clock: ``RunClock.advance`` moves no ``WallClock``."""
        del seconds


def iso_minute(ts_ms: int) -> str:
    """``ts_ms`` as ``YYYY-MM-DD HH:MM`` in UTC, or ``no candle`` for zero."""
    if not ts_ms:
        return "no candle"
    moment = datetime.fromtimestamp(int(ts_ms) / 1000.0, tz=timezone.utc)
    return moment.strftime("%Y-%m-%d %H:%M")


def candle_row(raw: Any) -> Optional[list[float]]:
    """One Coinbase candle as ``[ts_ms, open, high, low, close, volume]``, None where a field is missing."""
    try:
        return [
            float(int(raw["start"]) * 1000),
            float(raw["open"]),
            float(raw["high"]),
            float(raw["low"]),
            float(raw["close"]),
            float(raw["volume"]),
        ]
    except (KeyError, TypeError, ValueError):
        return None


def public_opener() -> urllib.request.OpenerDirector:
    """An opener of https alone, with no redirect handler, so no other scheme or host opens."""
    opener = urllib.request.OpenerDirector()
    opener.add_handler(urllib.request.ProxyHandler())
    opener.add_handler(urllib.request.HTTPSHandler())
    opener.add_handler(urllib.request.HTTPDefaultErrorHandler())
    opener.add_handler(urllib.request.HTTPErrorProcessor())
    opener.add_handler(urllib.request.UnknownHandler())
    return opener


class CoinbasePublicCandles(CoinbaseAdapter):
    """``CoinbaseAdapter`` whose ``fetch_chunk`` reads one page of ``MARKET_ROOT`` candles with no key."""

    page_rows = CoinbaseAdapter.chunk_limit
    chunk_sleep_s = PUBLIC_MIN_INTERVAL_S
    retry_max = 1

    def __init__(self, stopped: Callable[[], bool]) -> None:
        """``stopped`` answering True refuses each later ``fetch_chunk`` before it sends."""
        super().__init__(connector=None)
        self._stopped = stopped
        self._opener = public_opener()

    def candles_url(
        self, asset: str, quote: str, start_s: int, timeframe: str, limit: int
    ) -> str:
        """The address of ``limit`` candles of ``timeframe`` for ``asset``-``quote`` from ``start_s``."""
        end_s = start_s + limit * (step_ms(timeframe) // 1000)
        granularity = VENUE_CANDLE_WORDS[self.exchange_id][timeframe]
        product = f"{asset.upper()}-{quote.upper()}"
        return (
            f"{MARKET_ROOT}/{product}/candles?start={start_s}&end={end_s}"
            f"&granularity={granularity}&limit={limit}"
        )

    def read_page(self, url: str) -> list[list[float]]:
        """The candle rows ``url`` answers, oldest first."""
        request = SafeRequest(url)
        request.add_header("Accept", "application/json")
        with self._opener.open(request, timeout=REQUEST_TIMEOUT_S) as answer:
            body = json.loads(answer.read().decode("utf-8"))
        held = body.get("candles") if isinstance(body, dict) else None
        rows = [row for row in map(candle_row, held or []) if row is not None]
        return sorted(rows, key=lambda row: row[0])

    async def fetch_chunk(
        self,
        asset: str,
        quote: str,
        since_ms: int,
        until_ms: int,
        timeframe: str = NATIVE_TIMEFRAME,
    ) -> FetchAttempt:
        """One ``read_page`` of ``page_rows`` candles from ``since_ms``, keeping those opening by ``until_ms``."""
        if self._stopped():
            return FetchAttempt(since_ms, until_ms, error=STOPPED_TEXT)
        try:
            refuse_unserved(
                self.exchange_id, timeframe, available_timeframes(self.exchange_id)
            )
        except UnservedCandle as exc:
            return FetchAttempt(since_ms, until_ms, error=str(exc))
        url = self.candles_url(
            asset, quote, int(since_ms) // 1000, timeframe, self.page_rows
        )
        try:
            rows = await asyncio.to_thread(self.read_page, url)
        except HTTPError as exc:
            return FetchAttempt(
                since_ms, until_ms, error=f"HTTP {exc.code}", status=int(exc.code)
            )
        except (OSError, ValueError) as exc:
            return FetchAttempt(
                since_ms, until_ms, error=f"{type(exc).__name__}: {exc}"
            )
        kept = [row for row in rows if row[0] <= until_ms]
        return FetchAttempt(since_ms, until_ms, candles=kept)


@dataclass
class TabletCheck:
    """One market's 5-minute tablets before and after ``bring_current``, and what reached them."""

    asset: str
    exchange_id: str
    fill_ms: int
    last_before_ms: int
    last_after_ms: int = 0
    copied: int = 0
    taken: int = 0
    added: int = 0
    requests: int = 0
    error: str = ""

    @property
    def market(self) -> str:
        """``asset@exchange_id``, the name each line gives the tablet."""
        return f"{self.asset}@{self.exchange_id}"

    @property
    def is_current(self) -> bool:
        """True when ``fill_ms`` is set and ``last_after_ms`` reaches it."""
        return bool(self.fill_ms) and self.last_after_ms >= self.fill_ms

    @property
    def changed(self) -> bool:
        """True when ``bring_current`` copied, took, added or asked anything for this market."""
        return bool(self.copied or self.taken or self.added or self.requests)

    def line(self) -> tuple[str, str]:
        """This tablet's line in the run's log, and its level."""
        last, fill = iso_minute(self.last_after_ms), iso_minute(self.fill_ms)
        if not self.fill_ms:
            return UNFILLED_FORMAT.format(market=self.market), INFO
        if self.is_current and not self.changed:
            return CURRENT_FORMAT.format(market=self.market, last=last, fill=fill), INFO
        if self.is_current:
            text = BROUGHT_FORMAT.format(
                market=self.market,
                copied=self.copied,
                taken=self.taken,
                added=self.added,
                requests=self.requests,
                last=last,
            )
            return text, INFO
        error = self.error or NO_ANSWER_TEXT
        text = SHORT_FORMAT.format(
            market=self.market, last=last, fill=fill, error=error
        )
        return text, WARNING


@dataclass
class CheckedTablets:
    """What ``bring_current`` did: the ``root`` the run reads and each market's ``TabletCheck``."""

    root: Path
    checks: list[TabletCheck] = field(default_factory=list)

    def end_line(self) -> tuple[str, str]:
        """The check's closing line in the run's log, and its level."""
        filled = [one for one in self.checks if one.fill_ms]
        short = [one for one in filled if not one.is_current]
        named = ": " + ", ".join(one.market for one in short) if short else ""
        text = END_FORMAT.format(
            count=len(self.checks),
            current=sum(1 for one in filled if one.is_current and not one.changed),
            brought=sum(1 for one in filled if one.is_current and one.changed),
            added=sum(one.added for one in self.checks),
            requests=sum(one.requests for one in self.checks),
            short=len(short),
            named=named,
        )
        return text, WARNING if short else SUCCESS


def run_markets(bots: Iterable[Any]) -> dict[tuple[str, str], set[str]]:
    """Each ``(exchange_id, asset)`` whose tablet the run's ``bots`` read, and the symbols on it."""
    markets: dict[tuple[str, str], set[str]] = {}
    for bot in bots:
        asset = str(bot.asset).upper()
        if asset and bot.exchange_id:
            markets.setdefault((str(bot.exchange_id), asset), set()).add(
                str(bot.symbol)
            )
    return markets


def last_fills(
    history: Any, markets: dict[tuple[str, str], set[str]]
) -> dict[tuple[str, str], int]:
    """The newest History fill time of each market in ``markets``, over its symbols."""
    wanted = {
        (exchange_id, symbol): (exchange_id, asset)
        for (exchange_id, asset), symbols in markets.items()
        for symbol in symbols
    }
    newest: dict[tuple[str, str], int] = {}
    for entry in history.entries():
        market = wanted.get((entry.exchange_id, entry.symbol))
        fills = history.trades(entry) if market is not None else []
        if market is not None and fills:
            newest[market] = max(newest.get(market, 0), int(fills[-1].ts_ms))
    return newest


def native_entries(
    entries: Sequence[TabletEntry], exchange_id: str, asset: str
) -> list[TabletEntry]:
    """The ``NATIVE_TIMEFRAME`` entries of ``asset`` on ``exchange_id``, by year."""
    held = [
        one
        for one in entries
        if one.exchange_id == exchange_id
        and one.asset.upper() == asset
        and one.timeframe == NATIVE_TIMEFRAME
    ]
    return sorted(held, key=lambda one: one.year)


def held_lasts(
    root: Path, markets: Iterable[tuple[str, str]]
) -> dict[tuple[str, str], int]:
    """The last 5-minute candle ``root``'s MANIFEST names for each of ``markets`` that it holds."""
    entries = read_manifest(root)
    lasts: dict[tuple[str, str], int] = {}
    for exchange_id, asset in markets:
        held = native_entries(entries, exchange_id, asset)
        if held:
            lasts[(exchange_id, asset)] = max(int(one.last_ts_ms) for one in held)
    return lasts


def copy_missing(
    program: Sequence[TabletEntry],
    program_root: Path,
    root: Path,
    markets: Iterable[tuple[str, str]],
) -> dict[tuple[str, str], int]:
    """Copy each tablet of ``markets`` in ``program`` that ``root`` lacks, byte for byte, with its MANIFEST row."""
    rows = {one.file: one for one in read_manifest(root)}
    copied: dict[tuple[str, str], int] = {}
    for exchange_id, asset in markets:
        for entry in native_entries(program, exchange_id, asset):
            source = program_root / entry.file
            if (root / entry.file).exists() or not source.is_file():
                continue
            shutil.copyfile(source, root / entry.file)
            rows[entry.file] = entry
            copied[(exchange_id, asset)] = copied.get((exchange_id, asset), 0) + 1
    if copied:
        ordered = sorted(
            rows.values(), key=lambda one: (one.asset, one.timeframe, one.year)
        )
        write_manifest(ordered, root=root)
    return copied


def market_last(registry: StoneTabletsRegistry, exchange_id: str, asset: str) -> int:
    """The last 5-minute candle ``registry`` holds of ``asset`` on ``exchange_id``, zero for none."""
    for row in registry.coverage_summary():
        if (row.asset, row.exchange_id) == (asset, exchange_id):
            return int(row.last_ts_ms)
    return 0


def take_newer(
    program: Sequence[TabletEntry],
    program_root: Path,
    registry: StoneTabletsRegistry,
    exchange_id: str,
    asset: str,
) -> int:
    """Add each row of the market's ``program`` tablets past ``registry``'s last candle; answer the rows added."""
    last = market_last(registry, exchange_id, asset)
    taken = 0
    for entry in native_entries(program, exchange_id, asset):
        tablet = (
            read_tablet(program_root / entry.file) if entry.last_ts_ms > last else None
        )
        rows = [list(row) for row in tablet.candles if row[0] > last] if tablet else []
        if tablet is not None and rows:
            taken += registry.ingest_candles(
                asset=asset,
                timeframe=NATIVE_TIMEFRAME,
                rows=rows,
                source=tablet.source,
                exchange_id=exchange_id,
            )
    return taken


def fill_candle_ms(fill_ms: int, closed_ms: int) -> int:
    """The open time of the 5-minute candle holding ``fill_ms``, at most ``closed_ms``."""
    step = step_ms(NATIVE_TIMEFRAME)
    return min((int(fill_ms) // step) * step, int(closed_ms))


def fill_from_venue(
    check: TabletCheck,
    registry: StoneTabletsRegistry,
    adapter: Any,
    since_ms: int,
    closed_ms: int,
) -> None:
    """Ask ``adapter`` for every candle from ``since_ms`` to ``closed_ms`` and count it on ``check``."""
    filler = GapFiller(registry, adapter, quote_currency=TABLET_QUOTES[0], log=logger)
    report = asyncio.run(filler.fill_asset(check.asset, since_ms, closed_ms))
    check.requests += report.chunks_attempted
    check.added += report.candles_appended
    if report.errors:
        check.error = report.errors[0]


def bring_current(
    bots: Sequence[Any],
    program_root: Path,
    history: Any,
    report: Callable[[str, str], None],
    stop: Callable[[], bool],
) -> CheckedTablets:
    """``check_tablets`` inside ``held_clock`` over a ``WallClock``, the clock the copy's tablet code reads."""
    with held_clock(WallClock(time.time())):
        return check_tablets(bots, Path(program_root), history, report, stop)


def check_tablets(
    bots: Sequence[Any],
    program_root: Path,
    history: Any,
    report: Callable[[str, str], None],
    stop: Callable[[], bool],
) -> CheckedTablets:
    """Bring each tablet ``bots`` read current with ``history`` under ``STONE_TABLETS_DIR``; ``report`` takes each line."""
    root = ensure_root(STONE_TABLETS_DIR)
    markets = sorted(run_markets(bots).items())
    result = CheckedTablets(root)
    report(START_FORMAT.format(count=len(markets), root=root), INFO)
    program = read_manifest(program_root)
    before = held_lasts(root, (market for market, _symbols in markets))
    copied = copy_missing(program, program_root, root, (one for one, _ in markets))
    registry = StoneTabletsRegistry(root)
    fills = last_fills(history, dict(markets))
    closed_ms = closed_until_ms()
    reads = PublicCandleAdapter(CoinbasePublicCandles(stop))
    step = step_ms(NATIVE_TIMEFRAME)
    for (exchange_id, asset), _symbols in markets:
        if stop():
            break
        taken = take_newer(program, program_root, registry, exchange_id, asset)
        fill = fills.get((exchange_id, asset), 0)
        check = TabletCheck(
            asset,
            exchange_id,
            fill_candle_ms(fill, closed_ms) if fill else 0,
            before.get((exchange_id, asset), 0),
            copied=copied.get((exchange_id, asset), 0),
            taken=taken,
        )
        seeded = market_last(registry, exchange_id, asset)
        if check.fill_ms and seeded < check.fill_ms:
            if exchange_id != reads.exchange_id:
                check.error = NO_READER_FORMAT.format(venue=reads.exchange_id)
            else:
                since = seeded + step if seeded else min(YTD_START_MS, check.fill_ms)
                fill_from_venue(check, registry, reads, since, closed_ms)
        check.last_after_ms = market_last(registry, exchange_id, asset)
        result.checks.append(check)
        text, level = check.line()
        logger.log(logging.WARNING if level == WARNING else logging.INFO, "%s", text)
        report(text, level)
    text, level = result.end_line()
    logger.info("%s", text)
    report(text, level)
    return result


__all__ = [
    "MARKET_ROOT",
    "CheckedTablets",
    "CoinbasePublicCandles",
    "TabletCheck",
    "WallClock",
    "bring_current",
    "candle_row",
    "check_tablets",
    "copy_missing",
    "fill_candle_ms",
    "last_fills",
    "run_markets",
    "take_newer",
]
