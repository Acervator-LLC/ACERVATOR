"""``catch_up`` brings one venue's Stone Tablets of a root to the newest closed candle it holds.

``PublicCandleAdapter`` asks that venue's ``adapter_builder`` adapter at most once
each ``CATCH_UP_SHARE`` turns of the venue's own pace, and only while its ``ready`` answers
True. ``catch_up`` runs ``GapFiller`` over each tablet of the venue: the steps after its last
candle, then, where ``records_answers`` holds, the steps before it from ``YTD_START_MS``.
``TabletKeeper`` runs ``catch_up`` for each venue once after the boot sequence on its own
thread, and appends each closed candle ``note_closed_candles`` hands it from
``MarketDataPool``, a market ``hold_markets`` names gaining a tablet.
"""

from __future__ import annotations

import asyncio
import logging
import math
import queue
import threading
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from .fetcher import (
    BAD_REQUEST_STATUS,
    NOT_LISTED_STATUS,
    STEP_5M_MS,
    YTD_START_MS,
    ExchangeAdapter,
    FetchAttempt,
    GapFiller,
    PublicCandles,
    adapter_builder,
    closed_until_ms,
)
from .registry import NATIVE_TIMEFRAME, StoneTabletsRegistry, step_ms
from .storage import STONE_TABLETS_DIR, valid_row

logger = logging.getLogger("acervator.stone_tablets.catch_up")

FILL_LOG = logging.getLogger("acervator.stone_tablets.catch_up.fills")
"""The ``GapFiller`` log of ``catch_up``, at ``logging.WARNING`` so a fill's own lines stay out."""
FILL_LOG.setLevel(logging.WARNING)

CATCH_UP_SHARE: int = 5
"""A venue's catch-up waits ``CATCH_UP_SHARE`` times the venue's own pace between requests."""

MARGIN_STEPS: int = 1
"""Steps a request asks past each end of its window."""

PASSED_STATUSES: frozenset[int] = frozenset({BAD_REQUEST_STATUS, NOT_LISTED_STATUS})
"""The refusals of one market ``catch_up`` passes to the next tablet."""

WINDOW_ANSWER_VENUES: frozenset[str] = frozenset({"coinbase"})
"""Venues whose candle read takes a start and an end and answers every step between,
so ``catch_up`` keeps their answered spans: Coinbase's Get Public Product Candles."""

TABLET_QUOTES: tuple[str, ...] = ("USD", "USDC")
"""Quote currencies whose candles a tablet named by its base asset holds."""

READY_POLL_S: float = 0.05

IDLE_WINDOW_S: float = READY_POLL_S
"""Seconds ``trading_idle`` looks back for a call a connector's worker ran."""

APPEND_POLL_S: float = 1.0

STOP_WAIT_S: float = 5.0

CONNECTOR_SOURCE_FORMAT: str = "{exchange_id}_connector_candles_FIVE_MINUTE"


class KeeperStopped(RuntimeError):
    """``TabletKeeper.stop`` ended a ``catch_up`` waiting for its turn."""


def _iso(ts_ms: int) -> str:
    """``ts_ms`` as an ISO 8601 UTC time."""
    return datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc).isoformat()


def _no_markets() -> tuple:
    """The ``markets`` of a ``TabletKeeper`` no ``hold_markets`` reached: none."""
    return ()


def _no_connectors() -> dict:
    """The connectors of a ``TabletKeeper`` no ``hold_connector_source`` reached: none."""
    return {}


def _always_ready() -> bool:
    """The ``ready`` of a ``PublicCandleAdapter`` built with none."""
    return True


def window_rows(
    rows: Sequence[Sequence[Any]], since_ms: int, until_ms: int
) -> list[list[float]]:
    """The ``[ts_ms, open, high, low, close, volume]`` rows of ``rows`` inside
    ``[since_ms, until_ms]``, oldest first.

    Raises ``ValueError`` for a row off the ``STEP_5M_MS`` grid or not a candle.
    """
    kept: list[list[float]] = []
    for row in rows:
        stamp_ms = int(row[0])
        if stamp_ms % STEP_5M_MS or not valid_row(row):
            raise ValueError(f"venue row {list(row)!r} is not a 5m candle")
        if since_ms <= stamp_ms <= until_ms:
            kept.append([stamp_ms, *(float(cell) for cell in row[1:6])])
    kept.sort(key=lambda row: row[0])
    return kept


class PublicCandleAdapter(ExchangeAdapter):
    """One venue's adapter ``inner``, asked at most once each ``spacing_s`` and only while
    ``ready`` answers True, each request ``MARGIN_STEPS`` wider than its window at both ends.

    ``records_answers`` holds for a ``WINDOW_ANSWER_VENUES`` venue and where ``inner``
    holds it, so every window step comes back as a candle or as none the venue holds.
    """

    chunk_sleep_s = 0.0

    def __init__(
        self,
        inner: ExchangeAdapter,
        ready: Optional[Callable[[], bool]] = None,
        on_request: Optional[Callable[[str, int, int, float], None]] = None,
    ) -> None:
        super().__init__(connector=None)
        self._inner = inner
        self.exchange_id = inner.exchange_id
        self.page_rows = inner.page_rows
        self.chunk_limit = max(1, inner.chunk_limit - 2 * MARGIN_STEPS)
        self.records_answers = (
            inner.records_answers or inner.exchange_id in WINDOW_ANSWER_VENUES
        )
        self.spacing_s = CATCH_UP_SHARE * float(inner.chunk_sleep_s)
        self._ready = ready if ready is not None else _always_ready
        self._on_request = on_request
        self._last_sent = -math.inf
        self.sent: list[float] = []

    async def _wait_turn(self) -> None:
        """Return once ``spacing_s`` passed since the last request and ``ready`` answers
        True, and note the moment in ``sent``."""
        while True:
            wait_s = self._last_sent + self.spacing_s - time.monotonic()
            if wait_s > 0.0:
                await asyncio.sleep(wait_s)
                continue
            if self._ready():
                break
            await asyncio.sleep(READY_POLL_S)
        self._last_sent = time.monotonic()
        self.sent.append(self._last_sent)

    async def fetch_chunk(
        self,
        asset: str,
        quote: str,
        since_ms: int,
        until_ms: int,
        timeframe: str = NATIVE_TIMEFRAME,
    ) -> FetchAttempt:
        """One ``inner`` read of ``[since_ms, until_ms]`` of ``asset`` against ``quote``,
        with ``FetchAttempt.status`` set to the status of a refusal."""
        await self._wait_turn()
        symbol = f"{asset.upper()}/{quote.upper()}"
        if self._on_request is not None:
            self._on_request(symbol, since_ms, until_ms, self._last_sent)
        from ...exchange.api_logger import get_api_log, why_now

        reason = why_now(
            f"Get the {timeframe} candles of {symbol} from {_iso(since_ms)[:16]} to "
            f"{_iso(until_ms)[:16]}"
        )
        margin_ms = MARGIN_STEPS * step_ms(timeframe)
        started = time.monotonic()
        attempt = await self._inner.fetch_chunk(
            asset, quote, since_ms - margin_ms, until_ms + margin_ms, timeframe
        )
        if self.page_rows:
            refused = f"HTTP {attempt.status}" if attempt.status else attempt.error
            get_api_log().record(
                exchange=self.exchange_id,
                action="FETCH_OHLCV",
                reason=reason,
                endpoint="candles",
                params={"symbol": symbol},
                result=refused or "answered",
                elapsed_ms=(time.monotonic() - started) * 1000,
                level="error" if attempt.error else "success",
            )
        if attempt.error:
            return FetchAttempt(
                since_ms, until_ms, error=attempt.error, status=attempt.status
            )
        try:
            rows = window_rows(attempt.candles, since_ms, until_ms)
        except (TypeError, ValueError, IndexError) as exc:
            return FetchAttempt(
                since_ms, until_ms, error=f"{type(exc).__name__}: {exc}"
            )
        return FetchAttempt(since_ms, until_ms, candles=rows)


def venue_adapter(
    venue: str,
    reads: Any,
    ready: Optional[Callable[[], bool]] = None,
    on_request: Optional[Callable[[str, int, int, float], None]] = None,
) -> Optional[PublicCandleAdapter]:
    """``venue``'s ``adapter_builder`` adapter over ``reads``, one request a window,
    as a ``PublicCandleAdapter``; None for a venue the platform offers no adapter for.
    """
    build = adapter_builder(str(venue))
    if build is None:
        return None
    inner = build(reads)
    inner.retry_max = 1
    return PublicCandleAdapter(inner, ready=ready, on_request=on_request)


@dataclass
class TabletReach:
    """One tablet's figures before and after ``catch_up``, and what the catch-up asked."""

    asset: str
    exchange_id: str
    first_before_ms: int
    last_before_ms: int
    candles_before: int
    last_after_ms: int = 0
    candles_after: int = 0
    requests: int = 0
    appended: int = 0
    gap_steps: int = 0
    error: str = ""
    status: int = 0

    def line(self) -> str:
        """The tablet, its last candle before and now, and what the catch-up did to it."""
        last = _iso(self.last_after_ms)[:16] if self.last_after_ms else "no candle"
        text = (
            f"{self.asset}@{self.exchange_id}: last candle {last} UTC, "
            f"{self.appended} candles added, {self.gap_steps} gap steps, "
            f"{self.requests} requests"
        )
        return f"{text}; {self.error}" if self.error else text


@dataclass
class CatchUp:
    """Every tablet's ``TabletReach`` on ``exchange_id``, and the refusal that stopped it."""

    exchange_id: str = ""
    reaches: list[TabletReach] = field(default_factory=list)
    stopped: str = ""

    @property
    def requests(self) -> int:
        """The requests every tablet took."""
        return sum(reach.requests for reach in self.reaches)

    @property
    def appended(self) -> int:
        """The candles every tablet gained."""
        return sum(reach.appended for reach in self.reaches)

    def line(self) -> str:
        """One sentence naming the venue, its tablets, the candles added, the requests and any stop."""
        ends = [reach.last_after_ms for reach in self.reaches if reach.last_after_ms]
        newest = _iso(max(ends))[:16] if ends else "no candle"
        text = (
            f"Stone Tablets on {self.exchange_id}: {len(self.reaches)} tablets, "
            f"{self.appended} candles added over {self.requests} requests, the newest "
            f"candle {newest} UTC."
        )
        if self.stopped:
            text += f" Stopped at a failed request: {self.stopped}"
        return text


def _read_after(registry: StoneTabletsRegistry, reach: TabletReach) -> None:
    """Set ``reach``'s figures after the catch-up from ``coverage_summary``."""
    for row in registry.coverage_summary():
        if (row.asset, row.exchange_id) == (reach.asset, reach.exchange_id):
            reach.last_after_ms = row.last_ts_ms
            reach.candles_after = row.total_candles
            return


async def _fill(
    filler: GapFiller,
    reach: TabletReach,
    span: tuple[int, int],
    result: CatchUp,
) -> bool:
    """One ``fill_asset`` over ``span`` added into ``reach``; False where a refusal outside
    ``PASSED_STATUSES`` stops ``catch_up``."""
    since_ms, until_ms = span
    if until_ms < since_ms:
        return True
    report = await filler.fill_asset(reach.asset, since_ms, until_ms)
    reach.requests += report.chunks_attempted
    reach.appended += report.candles_appended
    reach.gap_steps += report.gaps_recorded
    if not report.errors:
        return True
    reach.error = report.errors[0]
    reach.status = report.status
    if report.status in PASSED_STATUSES:
        return True
    result.stopped = f"{reach.asset}: {reach.error}"
    return False


async def catch_up(
    registry: StoneTabletsRegistry,
    adapter: ExchangeAdapter,
    closed_ms: int,
    on_reach: Optional[Callable[[TabletReach], None]] = None,
    markets: Iterable[tuple[str, str]] = (),
    assets: Optional[frozenset[str]] = None,
) -> CatchUp:
    """Fill every tablet ``registry`` holds on ``adapter.exchange_id``, and each of ``markets``
    there with none, from its last candle to ``closed_ms``, and where ``adapter`` keeps
    answered spans from ``YTD_START_MS``; where ``assets`` is not None, only its assets.

    Stops at the first refused reply outside ``PASSED_STATUSES``; ``on_reach`` takes each
    tablet as each pass leaves it.
    """
    named = None if assets is None else {asset.upper() for asset in assets}
    rows = [
        row
        for row in registry.coverage_summary()
        if row.exchange_id == adapter.exchange_id
    ]
    result = CatchUp(
        adapter.exchange_id,
        [
            TabletReach(
                row.asset,
                row.exchange_id,
                row.first_ts_ms,
                row.last_ts_ms,
                row.total_candles,
                last_after_ms=row.last_ts_ms,
                candles_after=row.total_candles,
            )
            for row in rows
            if named is None or row.asset in named
        ],
    )
    held = {(row.asset, row.exchange_id) for row in rows}
    for exchange_id, asset in sorted(set(markets)):
        if (
            exchange_id == adapter.exchange_id
            and (asset, exchange_id) not in held
            and (named is None or asset in named)
        ):
            result.reaches.append(TabletReach(asset, exchange_id, 0, 0, 0))
    filler = GapFiller(
        registry,
        adapter,
        quote_currency=TABLET_QUOTES[0],
        log=FILL_LOG,
    )
    passes = [
        lambda reach: (
            (
                reach.last_before_ms + STEP_5M_MS
                if reach.candles_before
                else YTD_START_MS
            ),
            closed_ms,
        ),
    ]
    if adapter.records_answers:
        passes.append(
            lambda reach: (
                (
                    min(reach.first_before_ms, YTD_START_MS)
                    if reach.candles_before
                    else closed_ms + STEP_5M_MS
                ),
                reach.last_before_ms,
            )
        )
    for span_of in passes:
        for reach in result.reaches:
            if reach.error:
                continue
            going = await _fill(filler, reach, span_of(reach), result)
            _read_after(registry, reach)
            if on_reach is not None:
                on_reach(reach)
            if not going:
                return result
    return result


def trading_idle(
    connectors: Callable[[], Iterable[Any]],
) -> Callable[[], bool]:
    """A ``ready`` answering True while no connector ``connectors`` names holds a queued
    call or ran one in the last ``IDLE_WINDOW_S``."""

    def idle() -> bool:
        for connector in {id(held): held for held in connectors()}.values():
            load = getattr(connector, "sync_queue_load", None)
            if load is not None and int(load().get("depth", 0) or 0) > 0:
                return False
            runs = getattr(connector, "worker_runs", None)
            if runs is not None and runs(IDLE_WINDOW_S):
                return False
        return True

    return idle


def closed_rows(rows: Sequence[Any], answered_ms: int) -> list[list[float]]:
    """The ``rows`` whose ``STEP_5M_MS`` period ended by ``answered_ms``."""
    closed: list[list[float]] = []
    for row in rows:
        try:
            ends_ms = int(row[0]) + STEP_5M_MS
        except (TypeError, ValueError, IndexError):
            continue
        if ends_ms <= answered_ms:
            closed.append(list(row))
    return closed


def catch_up_venues(
    registry: StoneTabletsRegistry, markets: Iterable[tuple[str, str]] = ()
) -> list[str]:
    """Each venue a tablet in ``registry`` or a market of ``markets`` names, sorted."""
    named = {row.exchange_id for row in registry.coverage_summary()}
    named.update(str(venue) for venue, _asset in markets)
    return sorted(named)


class TabletKeeper:
    """One thread that appends closed pool candles to their tablets and runs ``catch_up``
    for each venue once after the boot sequence, through one ``StoneTabletsRegistry`` on
    ``root``."""

    def __init__(self, root: Optional[Path] = None) -> None:
        self._root = Path(root) if root is not None else STONE_TABLETS_DIR
        self._closed: queue.SimpleQueue[tuple[str, str, list[list[float]]]] = (
            queue.SimpleQueue()
        )
        self._ready: Callable[[], bool] = _always_ready
        self._markets: Callable[[], Iterable[tuple[str, str]]] = _no_markets
        self._connectors: Callable[[], dict] = _no_connectors
        self._schedule: Optional[Callable[[Any], Any]] = None
        self._catch_up_asked = threading.Event()
        self._catch_up_begun = False
        self._stopping = threading.Event()
        self._guard = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self.caught_up: dict[str, CatchUp] = {}
        self.appended = 0

    def note_closed(
        self, exchange_id: str, asset: str, rows: list[list[float]]
    ) -> None:
        """Queue ``rows`` for ``asset``'s tablet on ``exchange_id``."""
        self._closed.put((exchange_id, asset, rows))
        self._ensure_running()

    def start_catch_up(self, ready: Callable[[], bool]) -> None:
        """Run ``catch_up`` once on this keeper's thread, each request sent while ``ready``
        answers True."""
        self._ready = ready
        self._catch_up_asked.set()
        self._ensure_running()

    def hold_markets(self, markets: Callable[[], Iterable[tuple[str, str]]]) -> None:
        """Take ``markets``, each (exchange id, asset) the fleet trades, which gains a tablet."""
        self._markets = markets

    def hold_connector_source(
        self, connectors: Callable[[], dict], schedule: Callable[[Any], Any]
    ) -> None:
        """Take ``connectors``, the window's signed-in connectors by venue, and ``schedule``,
        which runs a broker's read on the window's loop."""
        self._connectors = connectors
        self._schedule = schedule

    def _fleet_markets(self) -> set:
        """The (exchange id, asset) pairs ``hold_markets`` names now, none where reading them raised."""
        try:
            return {
                (str(venue), str(asset).upper()) for venue, asset in self._markets()
            }
        except (RuntimeError, TypeError, ValueError, AttributeError) as exc:
            logger.warning("Stone Tablets: the fleet's markets were not read: %s", exc)
            return set()

    def stop(self, timeout_s: float = STOP_WAIT_S) -> None:
        """End this keeper's thread, waiting ``timeout_s`` at most."""
        self._stopping.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout_s)

    def _ensure_running(self) -> None:
        """Start the thread unless it runs or ``stop`` was called."""
        with self._guard:
            if self._stopping.is_set():
                return
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(
                    target=self._run, name="stone-tablets-keeper", daemon=True
                )
                self._thread.start()

    def _run(self) -> None:
        """The thread's body: ``_serve`` on its own event loop."""
        try:
            asyncio.run(self._serve())
        except KeeperStopped:
            logger.info("Stone Tablets: the keeper stopped with the program")
        except OSError as exc:
            logger.warning("Stone Tablets: a tablet write failed: %s", exc)

    def _turn_ready(self, registry: StoneTabletsRegistry) -> bool:
        """``_append_closed``, then the ``ready`` ``start_catch_up`` took; raises
        ``KeeperStopped`` once ``stop`` was called."""
        self._append_closed(registry)
        if self._stopping.is_set():
            raise KeeperStopped("the program is closing")
        return self._ready()

    async def _catch_up_each(self, registry: StoneTabletsRegistry) -> None:
        """Run ``catch_up`` for each of ``catch_up_venues`` through its ``venue_adapter``,
        one venue's stop leaving the others to run."""
        from ...exchange.api_logger import asked_because

        fleet = self._fleet_markets()
        for venue in catch_up_venues(registry, fleet):
            adapter = venue_adapter(
                venue,
                PublicCandles(venue, self._connectors, self._schedule),
                ready=lambda: self._turn_ready(registry),
            )
            if adapter is None:
                logger.warning("Stone Tablets: no candle adapter for %r", venue)
                continue
            logger.info(
                "Stone Tablets: catching up the tablets on %s in %s from its own "
                "candles, one request each %.2f s at most, sent while no trading "
                "call waits",
                venue,
                self._root,
                adapter.spacing_s,
            )
            with asked_because(
                "the Stone Tablets of the fleet's markets",
                "the program started, and candles closed since each tablet's "
                "last candle are unread",
            ):
                caught = await catch_up(
                    registry, adapter, closed_until_ms(), markets=fleet
                )
            self.caught_up[venue] = caught
            logger.info("%s", caught.line())

    async def _serve(self) -> None:
        """Append closed candles each ``APPEND_POLL_S``, and run ``_catch_up_each`` once asked."""
        registry = StoneTabletsRegistry(self._root)
        while not self._stopping.is_set():
            self._append_closed(registry)
            if self._catch_up_asked.is_set() and not self._catch_up_begun:
                self._catch_up_begun = True
                await self._catch_up_each(registry)
                continue
            await asyncio.sleep(APPEND_POLL_S)

    def _append_closed(self, registry: StoneTabletsRegistry) -> None:
        """Write every queued closed candle into its tablet, made new for a ``_fleet_markets`` market."""
        fleet: Optional[set] = None
        while True:
            try:
                exchange_id, asset, rows = self._closed.get_nowait()
            except queue.Empty:
                return
            if registry.get_asset_availability(asset, exchange_id) is None:
                if fleet is None:
                    fleet = self._fleet_markets()
                if (exchange_id, asset.upper()) not in fleet:
                    continue
            try:
                self.appended += registry.ingest_candles(
                    asset,
                    NATIVE_TIMEFRAME,
                    rows,
                    CONNECTOR_SOURCE_FORMAT.format(exchange_id=exchange_id),
                    exchange_id=exchange_id,
                )
            except OSError as exc:
                logger.warning("Stone Tablets: %s not written: %s", asset, exc)


_KEEPER: Optional[TabletKeeper] = None
_KEEPER_GUARD = threading.Lock()


def get_keeper() -> TabletKeeper:
    """The program's one ``TabletKeeper``, on ``STONE_TABLETS_DIR``."""
    global _KEEPER
    with _KEEPER_GUARD:
        if _KEEPER is None:
            _KEEPER = TabletKeeper()
        return _KEEPER


def note_closed_candles(
    exchange_id: str,
    symbol: str,
    timeframe: str,
    rows: Sequence[Any],
    answered_s: float,
) -> int:
    """Hand ``get_keeper`` the ``closed_rows`` of one ``NATIVE_TIMEFRAME`` answer for a
    ``TABLET_QUOTES`` market, and return how many it handed."""
    if timeframe != NATIVE_TIMEFRAME:
        return 0
    base, _, quote = str(symbol).partition("/")
    if not base or quote.upper() not in TABLET_QUOTES:
        return 0
    closed = closed_rows(rows, int(answered_s * 1000))
    if closed:
        get_keeper().note_closed(exchange_id, base.upper(), closed)
    return len(closed)


class FleetStartWatch:
    """Watches ``topic`` for the fleet start a splash step begins, and runs ``then`` when
    it reaches one of ``ends``."""

    def __init__(self, bus: Any, topic: str, begins: str, ends: Sequence[str]) -> None:
        self._begins = begins
        self._ends = tuple(ends)
        self._began = False
        self._ended = False
        self._then: Optional[Callable[[], None]] = None
        self._unsubscribe = bus.subscribe(topic, self._on_event)

    def _on_event(self, event: Any) -> None:
        """Note ``begins`` and run ``then`` at one of ``ends``."""
        phase = (getattr(event, "data", None) or {}).get("phase")
        if phase == self._begins:
            self._began = True
        elif phase in self._ends:
            self._ended = True
            self._run_then()

    def _run_then(self) -> None:
        """Run the held ``then`` once and stop watching ``topic``."""
        then = self._then
        if then is None:
            return
        self._then = None
        self._unsubscribe()
        then()

    def when_ended(self, then: Callable[[], None]) -> None:
        """Run ``then`` now where no fleet start began or one already ended, else at its end."""
        self._then = then
        if not self._began or self._ended:
            self._run_then()


def catch_up_after_boot(
    callback: Optional[Callable[[], None]],
    bus: Any,
    topic: str,
    begins: str,
    ends: Sequence[str],
    connectors: Callable[[], Iterable[Any]],
) -> Callable[[], None]:
    """The splash's last step: run ``callback``, then ``start_catch_up`` when the fleet
    start it began reaches one of ``ends``, or at once where it began none."""

    def after_splash() -> None:
        watch = FleetStartWatch(bus, topic, begins, ends)
        try:
            if callback is not None:
                callback()
        finally:
            watch.when_ended(
                lambda: get_keeper().start_catch_up(trading_idle(connectors))
            )

    return after_splash


def run_catch_up(
    root: Optional[Path] = None, assets: Optional[frozenset[str]] = None
) -> int:
    """``catch_up`` over the tablets under ``root`` that ``assets`` names, or every one where
    ``assets`` is None, venue by venue, printing each ``TabletReach``, each outcome and each
    venue's closest two requests.

    Returns 1 where any ``CatchUp.stopped`` holds a refusal, else 0.
    """
    registry = StoneTabletsRegistry(Path(root) if root is not None else None)
    stopped = False
    for venue in catch_up_venues(registry):
        adapter = venue_adapter(
            venue,
            PublicCandles(venue),
            on_request=lambda symbol, since_ms, until_ms, sent_at: print(
                f"request {symbol} [{_iso(since_ms)[:16]}..{_iso(until_ms)[:16]}] "
                f"sent at {sent_at:.3f} s",
                flush=True,
            ),
        )
        if adapter is None:
            print(f"Stone Tablets on {venue}: no candle adapter.", flush=True)
            continue
        result = asyncio.run(
            catch_up(
                registry,
                adapter,
                closed_until_ms(),
                on_reach=lambda reach: print(reach.line(), flush=True),
                assets=assets,
            )
        )
        print(result.line(), flush=True)
        gaps = [
            later - earlier for earlier, later in zip(adapter.sent, adapter.sent[1:])
        ]
        closest = f"{min(gaps):.3f} s" if gaps else "no two requests"
        print(
            f"requests sent to {venue}: {len(adapter.sent)}, the closest two "
            f"{closest} apart",
            flush=True,
        )
        stopped = stopped or bool(result.stopped)
    return 1 if stopped else 0


__all__ = [
    "CATCH_UP_SHARE",
    "MARGIN_STEPS",
    "PASSED_STATUSES",
    "TABLET_QUOTES",
    "WINDOW_ANSWER_VENUES",
    "CatchUp",
    "FleetStartWatch",
    "KeeperStopped",
    "PublicCandleAdapter",
    "TabletKeeper",
    "TabletReach",
    "catch_up",
    "catch_up_after_boot",
    "catch_up_venues",
    "closed_rows",
    "get_keeper",
    "note_closed_candles",
    "run_catch_up",
    "trading_idle",
    "venue_adapter",
    "window_rows",
]
