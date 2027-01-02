"""
# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.

CCXT-backed :class:`ExchangeInterface` for the venues in ``SUPPORTED_EXCHANGES``.
"""

from __future__ import annotations

from ..core.encryption import unescape_pem_newlines
from ..core.fmt import fmt_price_coerced
from ..core.retry import exponential_delay, linear_delay, retry_async, retry_sync
from ..core.safe_url import SafeRequest, safe_urlopen
from ..trading.ta_engine import DEFAULT_WEIGHTS
from .api_load_monitor import DEFAULT_WINDOW_SECONDS
import asyncio
import functools
import json
import logging
import math
import re
import threading
import time
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from collections.abc import Awaitable, Callable, Iterator, Mapping
from functools import lru_cache
from urllib.error import HTTPError, URLError
from concurrent.futures import Future, ThreadPoolExecutor

from src.core.trade_historian import HistoryAnalysis, scan_on_connect
from typing import Any, Optional
from urllib.parse import urlencode

# The historian thread calls it as cb(symbol, analysis) and discards the result.
HistoryCallback = Callable[[str, HistoryAnalysis], object]


#: The URI length RFC 9110 section 4.1 recommends every recipient to support.
REQUEST_URI_OCTETS: int = 8000

#: The ``_every_ticker_at`` that makes the next read ask for every market.
EVERY_TICKER_DUE: float = float("-inf")


def json_ids(ids: list[str]) -> str:
    """``ids`` as one compact JSON list, the form Binance's ``symbols`` takes."""
    return json.dumps(list(ids), separators=(",", ":"))


def comma_ids(ids: list[str]) -> str:
    """``ids`` joined by commas, the form Bitfinex's ``symbols`` takes."""
    return ",".join(ids)


@dataclass(frozen=True)
class NamedTickers:
    """The request one venue's ``fetch_tickers`` names its markets in."""

    address: str
    ids_param: str
    joined: Callable[[list[str]], Any]
    id_separator: Optional[str] = None
    most_ids: Optional[int] = None

    def unloaded_id(self, symbol: str) -> str:
        """The id of a ``symbol`` no loaded market holds, empty without ``id_separator`` or two upper-case alphanumeric legs."""
        if self.id_separator is None:
            return ""
        base, _, quote = str(symbol).partition("/")
        plain = all(
            leg.isascii() and leg.isalnum() and leg == leg.upper()
            for leg in (base, quote)
        )
        return f"{base}{self.id_separator}{quote}" if plain else ""

    def params(self, ids: list[str]) -> dict[str, Any]:
        """The ``fetch_tickers`` params naming ``ids`` under ``ids_param``."""
        return {self.ids_param: self.joined(ids)}

    def fits(self, ids: list[str]) -> bool:
        """True where ``ids`` fit ``most_ids`` and their URI fits ``REQUEST_URI_OCTETS``."""
        if self.most_ids is not None and len(ids) > self.most_ids:
            return False
        query = urlencode(self.params(ids), doseq=True)
        return len(f"{self.address}?{query}") <= REQUEST_URI_OCTETS


#: Venues whose own ticker page documents one read naming several markets, in that page's form.
NAMED_TICKERS: dict[str, NamedTickers] = {
    "coinbase": NamedTickers(
        address="https://api.coinbase.com/api/v3/brokerage/market/products",
        ids_param="product_ids",
        joined=list,
        id_separator="-",
    ),
    "binance": NamedTickers(
        address="https://api.binance.com/api/v3/ticker/24hr",
        ids_param="symbols",
        joined=json_ids,
        most_ids=100,
    ),
    "bitfinex": NamedTickers(
        address="https://api-pub.bitfinex.com/v2/tickers",
        ids_param="symbols",
        joined=comma_ids,
    ),
}


#: Pages ccxt reads at most for one call carrying ``paginate``, its ``paginationCalls``.
CCXT_PAGINATION_CALLS: int = 10


@dataclass(frozen=True)
class OpenOrdersPage:
    """The ``rows`` one ``fetch_open_orders`` naming no market answers at most, per
    market where ``per_market``, ``CCXT_PAGINATION_CALLS`` pages where ``paginate``."""

    rows: Optional[int] = None
    per_market: bool = False
    paginate: bool = False

    @property
    def params(self) -> dict:
        """The ccxt parameters of the call naming no market."""
        return {"paginate": True} if self.paginate else {}

    def cut_short(self, answer: list, symbol: str) -> bool:
        """True where ``answer`` or ``symbol``'s rows in it reach a page, so its open orders
        may run past it."""
        if self.rows is None:
            return False
        counted = [row for row in answer if row.get("symbol") == symbol]
        if self.per_market:
            return len(counted) >= self.rows
        if self.paginate:
            pages = self.rows * CCXT_PAGINATION_CALLS
            return len(counted) >= self.rows or len(answer) >= pages
        return len(answer) >= self.rows


#: Venues whose documentation says one ``fetch_open_orders`` naming no market answers
#: every market's open orders.
EVERY_MARKET_OPEN_ORDERS: dict[str, OpenOrdersPage] = {
    "coinbase": OpenOrdersPage(rows=100, paginate=True),
    "kraken": OpenOrdersPage(),
    "okx": OpenOrdersPage(rows=100, paginate=True),
    "okxus": OpenOrdersPage(rows=100, paginate=True),
    "gateio": OpenOrdersPage(rows=100, per_market=True),
    "bitfinex": OpenOrdersPage(),
    "gemini": OpenOrdersPage(),
    "poloniex": OpenOrdersPage(rows=500),
    "cryptocom": OpenOrdersPage(),
}


@dataclass(frozen=True)
class FillsPage:
    """The ``rows`` one ``fetch_my_trades`` request naming no market answers while its
    venue holds more, sent as its limit where ``asks_rows``; ``splits`` where ccxt
    sends its ``until``, so a span cut short is read again in halves."""

    rows: int
    paginate: bool = False
    asks_rows: bool = False
    splits: bool = False

    @property
    def limit(self) -> Optional[int]:
        """The limit the call naming no market sends."""
        return self.rows if self.asks_rows else None

    def held(self, sent: dict) -> int:
        """Rows an answer to ``sent`` holds at which its venue may hold more, over
        ``CCXT_PAGINATION_CALLS`` requests where ``paginate`` and ``sent`` page."""
        pages = CCXT_PAGINATION_CALLS if self.paginate and sent.get("paginate") else 1
        return self.rows * pages


#: Venues whose documentation says one ``fetch_my_trades`` naming no market answers
#: every market's fills.
EVERY_MARKET_FILLS: dict[str, FillsPage] = {
    "coinbase": FillsPage(rows=100, paginate=True, splits=True),
    "kraken": FillsPage(rows=50, splits=True),
    "bitfinex": FillsPage(rows=1000, asks_rows=True),
}


@dataclass(frozen=True)
class FillsWindow:
    """One venue's fills request: the widest span in hours, ``widest_h``, naming both its
    ends, None for any span; the most fills it returns, ``rows``, None where unstated;
    ``reach_h`` hours back it serves fills, None where unstated; ``end_param`` names
    the end."""

    widest_h: Optional[float]
    rows: Optional[int]
    reach_h: Optional[float] = None
    end_param: str = "until"

    @property
    def widest_ms(self) -> Optional[int]:
        """``widest_h`` in milliseconds."""
        return None if self.widest_h is None else int(self.widest_h * 3600 * 1000)


#: Venues whose ccxt fills read misses fills of a span: a request naming its end alone
#: answers a fixed span, or one request answers a capped page with no pager behind it.
WINDOWED_FILLS: dict[str, FillsWindow] = {
    "bitfinex": FillsWindow(widest_h=None, rows=1000, end_param="end"),
    "bybit": FillsWindow(widest_h=7 * 24, rows=100),
    "cryptocom": FillsWindow(widest_h=24, rows=100),
    "gateio": FillsWindow(widest_h=30 * 24, rows=1000),
    "huobi": FillsWindow(widest_h=48, rows=500, reach_h=120 * 24),
    "kraken": FillsWindow(widest_h=None, rows=50),
    "kucoin": FillsWindow(widest_h=7 * 24, rows=None),
    "mexc": FillsWindow(widest_h=None, rows=100, reach_h=30 * 24),
    "okx": FillsWindow(widest_h=None, rows=100, reach_h=90 * 24),
    "okxus": FillsWindow(widest_h=None, rows=100, reach_h=90 * 24),
    "poloniex": FillsWindow(widest_h=180 * 24, rows=1000),
}

#: Seconds a fill history's first span starts inside its venue's reach: a span walk of
#: 60 requests at 60 s each still asks its oldest span before it leaves that reach.
FILLS_REACH_MARGIN_S: float = 3600.0


# Counted calls past this depth are refused; SyncCall.counted is False for an order's.
SYNC_QUEUE_CAP: int = 8

#: The ccxt call name prefix of a send, whose lines ``place_order`` writes; ``_record_call`` writes each other call's.
SEND_CALL_PREFIX: str = "create_"


# The name CCXTConnector.latest_run keeps this task's runs under, empty for none.
_RUN_LABEL: ContextVar[str] = ContextVar("run_label", default="")


@contextmanager
def run_timed_as(label: str) -> Iterator[None]:
    """Keep the seconds of each shared read this task makes inside the block under
    ``label``."""
    token = _RUN_LABEL.set(label)
    try:
        yield
    finally:
        _RUN_LABEL.reset(token)


# True inside a caller that writes the log line of its own answered venue call.
_CALLER_RECORDS: ContextVar[bool] = ContextVar("caller_records", default=False)


@contextmanager
def caller_records() -> Iterator[None]:
    """Leave the log line of each venue call answered inside the block to its caller;
    ``CCXTConnector._call_sync_timed`` still writes the line of a call that fails."""
    token = _CALLER_RECORDS.set(True)
    try:
        yield
    finally:
        _CALLER_RECORDS.reset(token)


# The task inside one _with_retry call, and when the turn of its attempts ends.
_READ_TURN: ContextVar[tuple[Optional[asyncio.Task], float]] = ContextVar(
    "read_turn", default=(None, math.inf)
)


def read_turn_left_sec() -> float:
    """Seconds left of the turn this task's ``_with_retry`` call opened, else
    ``READ_TURN_WAIT_SEC``."""
    task, ends_at = _READ_TURN.get()
    if task is None or task is not asyncio.current_task():
        return READ_TURN_WAIT_SEC
    return max(0.0, ends_at - time.monotonic())


# Calls one connector runs at once. One worker serves them all, so
# SYNC_QUEUE_CAP bounds the queue in front of that worker and not concurrency.
SYNC_CALL_CONCURRENCY: int = 1

# Slots of SYNC_QUEUE_CAP a bulk read leaves free: one for its own call and one
# for the next reader, so its submission is never the one that fills the queue.
BULK_READ_RESERVE_SLOTS: int = 2

# Resident sync calls a bulk read submits at or below.
BULK_READ_ADMIT_DEPTH: int = SYNC_QUEUE_CAP - BULK_READ_RESERVE_SLOTS

# Longest await_bulk_read_slot waits before it submits regardless of depth.
BULK_READ_WAIT_BUDGET_SEC: float = 60.0

# Gap between two reads of _sync_queue_depth while a bulk read waits.
BULK_READ_WAIT_SLICE_SEC: float = 0.05

# Gap between two looks disconnect takes at the calls it waits for.
CLOSE_WAIT_SLICE_SEC: float = 0.05

# sync_connect market-load budget: 3 tries, waiting 2s then 4s.
CONNECT_ATTEMPTS: int = 3
CONNECT_BACKOFF_STEP_S: float = 2.0

# Longest one sync call runs, counted from the moment the worker starts it.
SYNC_CALL_TIMEOUT_SEC: float = 25.0

# Gap between ccxt abandoning a request and the outer wait firing. It only has
# to cover the hand-off from the worker thread back to the loop, measured at
# 90ms, so a wider gap would refuse slow reads that still return a price.
CCXT_TIMEOUT_HEADROOM_SEC: float = 1.0

# ccxt's limit on one connection and on each wait for data, not on a whole call.
CCXT_REQUEST_TIMEOUT_MS: int = int(
    (SYNC_CALL_TIMEOUT_SEC - CCXT_TIMEOUT_HEADROOM_SEC) * 1000
)

# ccxt names every read with this prefix.
READ_CALL_PREFIX: str = "fetch_"

# Slowest call to the venue's time endpoint measured on a saturated link.
SATURATED_CALL_SEC: float = 12.8

# Longest a read waits for its turn: SYNC_QUEUE_CAP calls of SATURATED_CALL_SEC each.
READ_TURN_WAIT_SEC: float = SYNC_QUEUE_CAP * SATURATED_CALL_SEC

# Longest a SyncCall.goes_first call waits for its turn.
ORDER_TURN_WAIT_SEC: float = SYNC_CALL_TIMEOUT_SEC

# Longest sync_connect runs on the worker: CONNECT_ATTEMPTS of READ_TURN_WAIT_SEC.
CONNECT_LIMIT_SEC: float = CONNECT_ATTEMPTS * READ_TURN_WAIT_SEC

# How long a history scan waits on `_history_scan_lock` before it asks whether
# the holding scan has landed a symbol. `APILoadMonitor`'s rate window, the span
# `fetch_stall.STALL_THRESHOLD_SECONDS` reports a stop over.
HISTORY_SCAN_WAIT_BUDGET_SECONDS: float = DEFAULT_WINDOW_SECONDS

# Budgets a waiter gives a holder that has landed no symbol. Two budgets is
# 120 s, above the 75.3 s one symbol can legitimately hold: three
# `HISTORY_FETCH_ATTEMPTS` bounded by `CCXT_REQUEST_TIMEOUT_MS`, with
# `HISTORY_RETRY_BASE_DELAY_S` doubling between them and
# `HISTORY_FETCH_INTERVAL_S` in front of each.
HISTORY_SCAN_WAIT_BUDGETS_BEFORE_CLEAR: int = 2


# ccxt caps a coinbase fetch_ohlcv page at this many candles.
EFFECTIVE_OHLCV_PAGE_SIZE = 300

# get_spot_positions answers from _spot_positions_cache within this many seconds.
SPOT_POSITIONS_CACHE_SEC: float = 60.0


class CCXTQueueFullError(RuntimeError):
    """Raised by ``_call_sync`` when the connector's queue is at capacity."""


class CCXTFillsCutError(RuntimeError):
    """Raised by ``_window_span_rows`` when an answer of ``FillsWindow.rows`` fills leaves no smaller span to read."""


class ConnectorClosed(RuntimeError):
    """Raised by ``_ensure_connected`` and ``_queue_sync_call`` on a closed connector,
    before any request."""


class TurnMissed(asyncio.TimeoutError):
    """Raised for a read unstarted at its ``turn_wait_sec``, which ``answer_can_change`` does not retry."""


@dataclass
class SyncCallTiming:
    """How long one sync call waited for the worker, and how long the venue took.

    ``SyncWorker._serve`` fills it on the worker thread, and every caller writing an
    API log entry reports ``served_ms`` as the venue's answer with ``queued_ms`` beside
    it. ``released_at`` is when ``CCXTConnector._replace_stuck_worker`` took the worker.
    """

    started_at: float = 0.0
    finished_at: float = 0.0
    queued_ms: float = 0.0
    served_ms: float = 0.0
    released_at: float = 0.0

    def held_until(self, now: float) -> float:
        """The first of ``finished_at`` and ``released_at`` that is set, else ``now``."""
        ends = [at for at in (self.finished_at, self.released_at) if at > 0.0]
        return min(ends) if ends else now

    def resolve(self, submitted_at: float) -> None:
        """Set ``queued_ms`` and ``served_ms`` from the worker's own timestamps."""
        if self.started_at <= 0.0:
            return
        self.queued_ms = max(0.0, (self.started_at - submitted_at) * 1000.0)
        if self.finished_at > 0.0:
            self.served_ms = max(0.0, (self.finished_at - self.started_at) * 1000.0)

    @property
    def total_ms(self) -> float:
        """``queued_ms`` plus ``served_ms``."""
        return self.queued_ms + self.served_ms

    @property
    def worker_held(self) -> bool:
        """True while the worker thread has entered the venue call and not left it.

        Both timestamps are written on the worker thread itself, so an
        abandoned call reads True exactly while its thread is unavailable to
        the next caller.
        """
        return self.started_at > 0.0 and self.finished_at <= 0.0


class WorkerRuns:
    """The ``SyncCallTiming`` of each call one connector's workers start, kept while it
    held a worker inside the longest window ``in_window`` was asked for."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._kept_s = DEFAULT_WINDOW_SECONDS
        self._timings: list[SyncCallTiming] = []

    def note(self, timing: SyncCallTiming) -> None:
        """Keep ``timing`` of a call a worker has started."""
        now = time.monotonic()
        with self._guard:
            self._timings = [
                kept
                for kept in self._timings
                if kept.held_until(now) > now - self._kept_s
            ]
            self._timings.append(timing)

    def in_window(self, window_s: float) -> list[dict[str, float]]:
        """``elapsed_ms``, ``queued_ms`` and ``held_ms`` of each call that held a worker
        in the last ``window_s``, a call still running counted to now."""
        now = time.monotonic()
        since = now - window_s
        with self._guard:
            self._kept_s = max(self._kept_s, window_s)
            timings = list(self._timings)
        runs = []
        for timing in timings:
            held_until = timing.held_until(now)
            if held_until <= since:
                continue
            answered = timing.finished_at or now
            runs.append(
                {
                    "elapsed_ms": (answered - timing.started_at) * 1000.0,
                    "queued_ms": timing.queued_ms,
                    "held_ms": (held_until - max(timing.started_at, since)) * 1000.0,
                }
            )
        return runs


@dataclass(eq=False)
class SyncCall:
    """One call on a ``SyncWorker``, its turn bounded by ``turn_wait_sec`` and its run
    by ``limit_sec``. ``SyncWorker`` starts a ``goes_first`` call ahead of every other,
    and a ``counted`` call takes a place of ``SYNC_QUEUE_CAP``.
    """

    name: str
    run: Callable[[], Any]
    turn_wait_sec: float
    limit_sec: float = SYNC_CALL_TIMEOUT_SEC
    missed: type[asyncio.TimeoutError] = asyncio.TimeoutError
    timing: SyncCallTiming = field(default_factory=SyncCallTiming)
    submitted_at: float = field(default_factory=time.monotonic)
    job: Future[Any] = field(default_factory=Future)
    worker: Optional[SyncWorker] = None
    goes_first: bool = False
    counted: bool = True
    dropped: bool = False

    @classmethod
    def to_venue(cls, name: str, fn: Callable, args: tuple, kwargs: dict) -> SyncCall:
        """``fn`` on its arguments, a read where ``name`` opens with ``READ_CALL_PREFIX``;
        a read ``in_order_turn`` and each other call ``goes_first``, not ``counted``."""
        run = functools.partial(fn, *args, **kwargs)
        if name.startswith(READ_CALL_PREFIX) and not in_order_turn():
            return cls(name, run, read_turn_left_sec(), missed=TurnMissed)
        return cls(name, run, ORDER_TURN_WAIT_SEC, goes_first=True, counted=False)

    def turn_left_sec(self) -> float:
        """Seconds left of ``turn_wait_sec``."""
        return self.submitted_at + self.turn_wait_sec - time.monotonic()

    def run_left_sec(self) -> float:
        """Seconds left of ``limit_sec`` for a started call."""
        return self.timing.started_at + self.limit_sec - time.monotonic()

    def missed_turn(self, exchange_id: str) -> asyncio.TimeoutError:
        """The ``missed`` error of a call unstarted at the end of ``turn_wait_sec``."""
        return self.missed(
            f"{self.name} on {exchange_id} waited {self.turn_wait_sec:.0f}s for its "
            f"turn; it never reached the venue"
        )


class SyncWorker:
    """One connector's single call thread, the calls that wait for it, the ``SyncCall``
    it is inside, and the connector's ``WorkerRuns`` each start is noted in."""

    def __init__(self, exchange_id: str, runs: WorkerRuns) -> None:
        self._exchange_id = exchange_id
        self._runs = runs
        self.pool = ThreadPoolExecutor(
            max_workers=SYNC_CALL_CONCURRENCY,
            thread_name_prefix=f"ccxt-{exchange_id}",
        )
        self.running: Optional[SyncCall] = None
        self._goes_first: list[tuple[Future[Any], SyncCall]] = []
        self._gives_way: list[tuple[Future[Any], SyncCall]] = []

    def take(self, call: SyncCall) -> None:
        """Queue ``call`` behind each call this worker holds that ``goes_first`` as it
        does, every other behind those."""
        call.worker = self
        call.job = Future()
        line = self._goes_first if call.goes_first else self._gives_way
        line.append((call.job, call))
        self.pool.submit(self._serve_next)

    def _serve_next(self) -> None:
        """Answer the ``job`` of the first waiting call, run by ``_serve`` unless
        cancelled."""
        job, call = (self._goes_first or self._gives_way).pop(0)
        if not job.set_running_or_notify_cancel():
            return
        try:
            answer = self._serve(call)
        except BaseException as raised:
            job.set_exception(raised)
        else:
            job.set_result(answer)

    def _serve(self, call: SyncCall) -> Any:
        """Run ``call`` on the worker thread with its timing noted in ``WorkerRuns``, or
        raise its ``missed_turn`` unrun."""
        if call.turn_left_sec() <= 0.0:
            raise call.missed_turn(self._exchange_id)
        call.timing.started_at = time.monotonic()
        call.timing.resolve(call.submitted_at)
        self.running = call
        self._runs.note(call.timing)
        try:
            return call.run()
        finally:
            call.timing.finished_at = time.monotonic()
            call.timing.resolve(call.submitted_at)
            self.running = None

    def stuck_call(self) -> Optional[SyncCall]:
        """The running call, None while it is inside its ``limit_sec``."""
        call = self.running
        return call if call is not None and call.run_left_sec() <= 0.0 else None


from ..core.price_age import ReadMoment
from .base import (
    CONSERVATIVE_LEVERAGE,
    MARGIN_CROSS,
    AssetInfo,
    Balance,
    ContractMargin,
    ExchangeInterface,
    MarketRules,
    Order,
    OrderBook,
    OrderHeld,
    OrderRefused,
    OrderSide,
    OrderStatus,
    OrderType,
    Ticker,
    TickerRows,
    VenueDollars,
    in_order_turn,
    no_order_hold,
    refuse_held_order,
)
from .api_logger import get_api_log
from .idempotency import refuses_used_id
from .lazy_singleton import ThrottledFault
from .market_pairs_scout import row_quote_volume_24h
from .market_rules_store import base_currency, quote_currency

logger = logging.getLogger("acervator.exchange")

#: Venues whose List Transactions entries state each fill's ``native_amount`` dollars.
FILL_DOLLAR_VENUES = frozenset({"coinbase"})

#: Coinbase's List Transactions page size, the most its pagination page accepts.
FILL_DOLLAR_PAGE_LIMIT = 100

#: The transaction type Coinbase gives one fill of an advanced trade order.
ADVANCED_TRADE_FILL = "advanced_trade_fill"

#: The ``native_amount`` currency ``ledger_fill_dollars`` reads as dollars.
FILL_DOLLAR_CURRENCY = "USD"


def _fill_amounts(entry: Any, order_id: str) -> Optional[tuple[float, float]]:
    """The ``native_amount`` dollars and ``amount`` units of one ``ADVANCED_TRADE_FILL`` ledger ``entry`` of ``order_id``, else None."""
    info = entry.get("info") if isinstance(entry, dict) else None
    if not isinstance(info, dict) or info.get("type") != ADVANCED_TRADE_FILL:
        return None
    fill = info.get(ADVANCED_TRADE_FILL)
    if not isinstance(fill, dict) or str(fill.get("order_id") or "") != order_id:
        return None
    native, amount = info.get("native_amount"), info.get("amount")
    if not isinstance(native, dict) or not isinstance(amount, dict):
        return None
    if str(native.get("currency") or "").upper() != FILL_DOLLAR_CURRENCY:
        return None
    try:
        return abs(float(native.get("amount"))), abs(float(amount.get("amount")))
    except (TypeError, ValueError):
        return None


def ledger_fill_dollars(entries: Any, order_id: str) -> Optional[VenueDollars]:
    """``VenueDollars`` adding ``_fill_amounts`` over ``entries``, or None where no finite dollars and units above 0 read."""
    read = [_fill_amounts(entry, order_id) for entry in entries or []]
    usd = sum(one[0] for one in read if one is not None)
    units = sum(one[1] for one in read if one is not None)
    if not (math.isfinite(usd) and math.isfinite(units)) or usd <= 0 or units <= 0:
        return None
    return VenueDollars(usd, units)


#: The only leverage a contract order takes on a market that publishes no leverage maximum.
UNPUBLISHED_CEILING_LEVERAGE = CONSERVATIVE_LEVERAGE

#: The library's unified call that sets a contract market's margin mode.
SET_MARGIN_MODE = "set_margin_mode"

#: The library's unified call that sets a contract market's leverage.
SET_LEVERAGE = "set_leverage"

#: Bybit's answer code for a set-leverage call whose leverage the venue already holds.
BYBIT_LEVERAGE_UNCHANGED = "110043"

#: Poloniex's posSide for a one-way position, named on its order and its set-leverage call.
POLONIEX_ONE_WAY_SIDE = "BOTH"

#: The library's uta option off: KuCoin's classic futures route, whose Add Order page names marginMode and leverage.
KUCOIN_CLASSIC_ROUTE = ("uta", False)

#: Crypto.com's create-order instruction that opens an isolated-margin position.
CRYPTOCOM_ISOLATED_INSTRUCTION = "ISOLATED_MARGIN"

#: Why a cross-margin Crypto.com contract order is refused before it is sent.
CRYPTOCOM_CROSS_REFUSAL = (
    "Crypto.com sets a cross position's leverage only through "
    "private/change-account-leverage, one maximum every market on the account shares"
)


@dataclass(frozen=True)
class MarginCall:
    """One unified library call: ``method`` on ``value`` and the market, with ``params``."""

    method: str
    value: Any
    params: tuple[tuple[str, Any], ...] = ()


@dataclass(frozen=True)
class MarginRequests:
    """The calls, order fields and unchanged answer codes one venue names for a ``ContractMargin``."""

    calls: tuple[MarginCall, ...] = ()
    fields: tuple[tuple[str, Any], ...] = ()
    unchanged_codes: tuple[str, ...] = ()
    refusal: str = ""


def binance_margin(margin: ContractMargin) -> MarginRequests:
    """Binance's Change Margin Type call, then its Change Initial Leverage call."""
    return MarginRequests(
        calls=(
            MarginCall(SET_MARGIN_MODE, margin.mode),
            MarginCall(SET_LEVERAGE, margin.leverage),
        )
    )


def bybit_margin(margin: ContractMargin) -> MarginRequests:
    """Bybit's set-margin-mode call, then its set-leverage call, which ``BYBIT_LEVERAGE_UNCHANGED`` answers when held."""
    return MarginRequests(
        calls=(
            MarginCall(SET_MARGIN_MODE, margin.mode, (("leverage", margin.leverage),)),
            MarginCall(SET_LEVERAGE, margin.leverage),
        ),
        unchanged_codes=(BYBIT_LEVERAGE_UNCHANGED,),
    )


def okx_margin(margin: ContractMargin) -> MarginRequests:
    """OKX's set-leverage call naming ``margin.mode`` as mgnMode, and the order's tdMode naming it too."""
    named = (("marginMode", margin.mode),)
    return MarginRequests(
        calls=(MarginCall(SET_LEVERAGE, margin.leverage, named),), fields=named
    )


def bitget_margin(margin: ContractMargin) -> MarginRequests:
    """Bitget's set-leverage call, and the marginMode its place-order page requires on every order."""
    return MarginRequests(
        calls=(MarginCall(SET_LEVERAGE, margin.leverage),),
        fields=(("marginMode", margin.mode),),
    )


def gate_margin(margin: ContractMargin) -> MarginRequests:
    """Gate's update-position-leverage call: the leverage for isolated, 0 with cross_leverage_limit for cross."""
    named = (
        (("cross_leverage_limit", str(margin.leverage)),)
        if margin.mode == MARGIN_CROSS
        else ()
    )
    return MarginRequests(calls=(MarginCall(SET_LEVERAGE, margin.leverage, named),))


def htx_margin(margin: ContractMargin) -> MarginRequests:
    """HTX's switch-leverage call for ``margin.mode``, and the order's route and lever_rate matching it."""
    named = (("marginMode", margin.mode),)
    return MarginRequests(
        calls=(MarginCall(SET_LEVERAGE, margin.leverage, named),),
        fields=(*named, ("leverRate", margin.leverage)),
    )


def poloniex_margin(margin: ContractMargin) -> MarginRequests:
    """Poloniex's set-leverage call and the order's mgnMode, each with posSide ``POLONIEX_ONE_WAY_SIDE``."""
    named = (("marginMode", margin.mode), ("posSide", POLONIEX_ONE_WAY_SIDE))
    return MarginRequests(
        calls=(MarginCall(SET_LEVERAGE, margin.leverage, named),), fields=named
    )


def bitstamp_margin(margin: ContractMargin) -> MarginRequests:
    """Bitstamp's margin_mode and leverage fields, which its order page requires on a derivatives order."""
    return MarginRequests(
        fields=(
            ("margin_mode", margin.mode.upper()),
            ("leverage", str(margin.leverage)),
        )
    )


def coinbase_margin(margin: ContractMargin) -> MarginRequests:
    """Coinbase's Create Order leverage and margin_type, which the library fills from leverage and marginMode."""
    return MarginRequests(
        fields=(("marginMode", margin.mode), ("leverage", str(margin.leverage)))
    )


def kucoin_margin(margin: ContractMargin) -> MarginRequests:
    """KuCoin's classic futures order marginMode and leverage, after its cross-leverage call for a cross order."""
    named = (("marginMode", margin.mode), KUCOIN_CLASSIC_ROUTE)
    calls = (
        (MarginCall(SET_LEVERAGE, margin.leverage, named),)
        if margin.mode == MARGIN_CROSS
        else ()
    )
    return MarginRequests(calls=calls, fields=(*named, ("leverage", margin.leverage)))


def cryptocom_margin(margin: ContractMargin) -> MarginRequests:
    """Crypto.com's ``CRYPTOCOM_ISOLATED_INSTRUCTION`` and leverage order fields, and ``CRYPTOCOM_CROSS_REFUSAL`` for cross."""
    if margin.mode == MARGIN_CROSS:
        return MarginRequests(refusal=CRYPTOCOM_CROSS_REFUSAL)
    return MarginRequests(
        fields=(
            ("exec_inst", [CRYPTOCOM_ISOLATED_INSTRUCTION]),
            ("leverage", str(margin.leverage)),
        )
    )


def answers_unchanged(said: BaseException, codes: tuple[str, ...]) -> bool:
    """True where ``said`` names one of ``codes`` as a whole number: the venue already holds the value."""
    text = str(said)
    return any(re.search(rf"(?<!\d){re.escape(code)}(?!\d)", text) for code in codes)


def answered_at(timing: SyncCallTiming) -> ReadMoment:
    """The moment the venue answered the call ``timing`` was stamped on the worker for."""
    return ReadMoment.at_monotonic(timing.finished_at)


def stamped_rows(rows: Any, timing: SyncCallTiming) -> Any:
    """``rows`` as ``TickerRows`` read at ``answered_at``, unchanged where they are no
    dict."""
    return TickerRows(rows, answered_at(timing)) if isinstance(rows, dict) else rows


# Supported exchanges — maps exchange_id to the CCXT class name
SUPPORTED_EXCHANGES: dict[str, str] = {
    "binance": "binance",
    "coinbase": "coinbase",
    "kraken": "kraken",
    "kucoin": "kucoin",
    "bybit": "bybit",
    "okx": "okx",
    # OKX INC., a Delaware corporation, trading at us.okx.com. Clause 3.1 of
    # OKX's Terms routes a United States resident to it, and its own Terms 1.1
    # define the Services as "a platform for spot trading digital assets".
    "okxus": "okxus",
    "gateio": "gateio",
    "bitget": "bitget",
    "huobi": "huobi",  # Renamed to 'htx' in newer CCXT — see CCXT_CLASS_ALIASES
    "mexc": "mexc",
    "bitfinex": "bitfinex",
    "gemini": "gemini",
    "poloniex": "poloniex",
    "bitstamp": "bitstamp",
    "cryptocom": "cryptocom",
}

# Historical registry ids mapped to the class names newer CCXT uses.
CCXT_CLASS_ALIASES: dict[str, str] = {
    "gateio": "gate",
    "huobi": "htx",
}


VENUE_LOST = "lost_connection"
VENUE_RATE_LIMITED = "rate_limited"
VENUE_CREDENTIAL_REJECTED = "credential_rejected"
VENUE_ANSWERED = "answered"


#: The ``hold_reason`` of the order this thread sends, until its POST reads it.
_POST_READ = threading.local()


def reads_hold_at_post(backend: Any) -> None:
    """Wrap ``backend.fetch`` in one read of the ``hold_reason`` its own thread left on
    ``_POST_READ``, past ccxt's ``throttle`` at the route's own cost, and a request on
    any other thread passes unread."""
    fetch = getattr(backend, "fetch", None)
    if fetch is None:
        return

    def fetch_after_read(url, method="GET", headers=None, body=None):
        """``fetch``, behind that read at the first request that is not a GET."""
        hold_reason = getattr(_POST_READ, "hold_reason", None)
        if hold_reason is not None and method != "GET":
            _POST_READ.hold_reason = None
            refuse_held_order(hold_reason)
        return fetch(url, method, headers, body)

    backend.fetch = fetch_after_read


def _ccxt_error_types(names: tuple[str, ...]) -> tuple[type[BaseException], ...]:
    try:
        from ccxt.base import errors
    except ImportError:
        return ()
    found = []
    for name in names:
        held = getattr(errors, name, None)
        if isinstance(held, type) and issubclass(held, BaseException):
            found.append(held)
    return tuple(found)


@lru_cache(maxsize=1)
def _refusal_order() -> tuple[tuple[str, tuple[type[BaseException], ...]], ...]:
    """The four refusal classes with their ccxt types, in the order they are tested.

    The order is load-bearing. ccxt files every rate limit under ``NetworkError``
    in ``ccxt/base/errors.py``, so the classes its ``order_router`` names as the
    venue answering are matched before the transport class. That leaves
    ``RequestTimeout`` and a bare ``NetworkError`` as the only ccxt types meaning
    the call came back without an answer. The connect pre-flight runs on urllib
    rather than ccxt, so ``URLError`` joins the transport class and the
    ``HTTPError`` it parents joins the answering class, ahead of it.
    """
    return (
        (VENUE_CREDENTIAL_REJECTED, _ccxt_error_types(("AuthenticationError",))),
        (
            VENUE_RATE_LIMITED,
            _ccxt_error_types(("RateLimitExceeded", "DDoSProtection")),
        ),
        (
            VENUE_ANSWERED,
            _ccxt_error_types(("ExchangeNotAvailable", "InvalidNonce")) + (HTTPError,),
        ),
        (
            VENUE_LOST,
            _ccxt_error_types(("NetworkError",)) + (TimeoutError, URLError),
        ),
    )


def classify_venue_refusal(exc: BaseException) -> str:
    """Name which of the four refusal classes one venue's failure belongs to.

    The Exchange Status panel colours a venue from what this records, so a rate
    limit and a rejected credential must not read as a lost connection.
    """
    for label, types in _refusal_order():
        if types and isinstance(exc, types):
            return label
    return VENUE_ANSWERED


def answer_can_change(exc: BaseException) -> bool:
    """True where a later attempt can change the answer ``exc`` gave: ccxt's ``OperationFailed``
    family, which its Manual files as temporary, or a call past its limit; a ``TurnMissed``
    read never started, and an ``ExchangeError`` answers the same request the same way.
    """
    if isinstance(exc, TurnMissed):
        return False
    return isinstance(
        exc, _ccxt_error_types(("OperationFailed", "NetworkError")) + (TimeoutError,)
    )


def send_unanswered(exc: BaseException) -> bool:
    """True where ``exc`` carries no answer from the venue: a cancelled or timed-out
    call, a dropped connection, or ccxt's ``NetworkError`` family."""
    return isinstance(
        exc,
        (asyncio.CancelledError, TimeoutError, ConnectionError)
        + _ccxt_error_types(("NetworkError",)),
    )


def order_stayed_home(exc: BaseException) -> bool:
    """True where ``exc`` proves no order reached the venue's book: ``OrderRefused``,
    a full queue, an open breaker, ``ConnectorClosed``, or a ccxt error raised before
    sending or as the venue's own no. A ``refuses_used_id`` error is False: that id
    may hold an order."""
    from .circuit_breaker import CircuitBreakerOpenError

    return not refuses_used_id(exc) and isinstance(
        exc,
        (OrderRefused, CCXTQueueFullError, CircuitBreakerOpenError, ConnectorClosed)
        + _ccxt_error_types(
            (
                "InvalidOrder",
                "InsufficientFunds",
                "BadRequest",
                "AuthenticationError",
                "OperationRejected",
                "NotSupported",
                "ArgumentsRequired",
                "ExchangeClosedByUser",
                "InvalidProxySettings",
                "RateLimitExceeded",
                "DDoSProtection",
                "InvalidNonce",
            )
        ),
    )


def quote_short_of_spend(free: float, quote: str, spend: float) -> str:
    """The ``OrderRefused`` text for a buy spending ``spend`` of ``quote`` against
    ``free``, empty where ``free`` covers it."""
    if not free < spend:
        return ""
    return (
        f"the venue holds {free:.8f} {quote} free and this buy spends "
        f"{spend:.8f} {quote}"
    )


def _alert_venue(event_name: str, title: str, message: str) -> None:
    """Send the ``AlertEvent`` named ``event_name``, whose channels ``NotificationManager.send`` runs off this thread."""
    try:
        from ..core.notifications import AlertEvent, get_notification_manager

        event = getattr(AlertEvent, event_name, None)
        if event is not None:
            get_notification_manager().send(event, title, message)
    except Exception as exc:  # an alert channel must not fail a venue call
        logger.warning("Venue alert %s not sent: %s", event_name, exc)


#: What the API error alert says each refusal class other than ``VENUE_LOST`` means.
VENUE_REFUSAL_WORDS: dict[str, str] = {
    VENUE_RATE_LIMITED: "The venue refused it for its rate limit.",
    VENUE_CREDENTIAL_REJECTED: "The venue rejected the credential.",
    VENUE_ANSWERED: "The venue answered with an error.",
}


def note_venue_refusal(exchange_id: str, exc: BaseException) -> str:
    """Record one ``exchange_id`` refusal in ``credential_state``, send its ``CONNECTION_LOST`` or ``send_api_error`` alert, and name its class."""
    from ..core.notifications import send_api_error
    from .credential_state import (
        CONNECTION_LOST,
        forget,
        record_connection_lost,
        recorded_state,
    )

    kind = classify_venue_refusal(exc)
    if kind == VENUE_LOST:
        if recorded_state(exchange_id) != CONNECTION_LOST:
            record_connection_lost(exchange_id)
            _alert_venue(
                "CONNECTION_LOST",
                f"{exchange_id.capitalize()} connection lost",
                f"{type(exc).__name__} on an exchange call. "
                "The venue did not answer.",
            )
        return kind
    if kind == VENUE_CREDENTIAL_REJECTED:
        forget(exchange_id)
    send_api_error(
        exchange_id,
        f"{type(exc).__name__} on an exchange call. {VENUE_REFUSAL_WORDS[kind]}",
    )
    return kind


def note_venue_answered(exchange_id: str) -> bool:
    """Record that one venue answered an authenticated call, and say whether it changed.

    Every call records validated and restamps the time, so a red left by a
    dropped connection clears once the venue answers again and an explicit check
    refreshes the stamp. The restored alert is sent only where the record being
    replaced was a lost connection.
    """
    from .credential_state import (
        CONNECTION_LOST,
        VALIDATED,
        record_validated,
        recorded_state,
    )

    was = recorded_state(exchange_id)
    record_validated(exchange_id)
    if was == CONNECTION_LOST:
        _alert_venue(
            "CONNECTION_RESTORED",
            f"{exchange_id.capitalize()} connection restored",
            "The venue answered an authenticated call again.",
        )
    return was != VALIDATED


def resolve_ccxt_class(ccxt_module: Any, ccxt_id: str) -> Any:
    """Return the CCXT class for ``ccxt_id``, trying its alias, or ``None``."""
    cls = getattr(ccxt_module, ccxt_id, None)
    if cls is None:
        alias = CCXT_CLASS_ALIASES.get(ccxt_id)
        if alias:
            cls = getattr(ccxt_module, alias, None)
    return cls


# Exchanges needing an API passphrase, passed to CCXT as 'password'.
PASSPHRASE_EXCHANGES: set[str] = {
    "kucoin",
    "okx",
    "okxus",
    "bitget",
}

# Exchanges whose stored secret is a PEM key, unescaped again in sync_connect.
PEM_SECRET_EXCHANGES: set[str] = {
    "coinbase",
}


def venue_record_key(exchange_id: str) -> str:
    """The whole venue id every venue record in this module is matched on.

    ``pem_secret_exchange`` and ``client_order_id_field`` read their records
    through this key, so one venue id cannot answer two records two ways.
    """
    return (exchange_id or "").strip().lower()


def pem_secret_exchange(exchange_id: str) -> bool:
    """True while ``PEM_SECRET_EXCHANGES`` names *exchange_id* itself.

    ``sync_connect`` reads this to decide whether to unescape the stored secret
    again, and an id that merely contains a listed one is not a match.
    """
    return venue_record_key(exchange_id) in PEM_SECRET_EXCHANGES


# Each venue's API key name form, as its own page gives it, where its keys are names.
KEY_NAME_FORMS: dict[str, str] = {
    "coinbase": "organizations/.../apiKeys/...",
}

# The words each credential part goes by in a prompt, a diagnosis and the Add form.
API_KEY_PART: str = "API key"
KEY_NAME_PART: str = "API key name"
SIGNING_KEY_PART: str = "API secret"
PEM_KEY_PART: str = "PEM private key"
PHRASE_PART: str = "API passphrase"

# The Add form's API Key and API Secret mouse-overs and named-key words, by part.
KEY_TIP: str = "The API key the venue issued."
KEY_NAME_PROMPT_FORMAT: str = KEY_NAME_PART + ": {form}"
KEY_NAME_TIP_FORMAT: str = "Paste the API key name, in the form {form}, in full."
SIGNING_KEY_TIP: str = "The API secret the venue issued with the key."
PEM_PROMPT: str = PEM_KEY_PART + " (\\n escapes are OK)"
PEM_TIP: str = (
    "Paste the whole PEM key with its BEGIN and END lines. Literal newline "
    "escapes are converted."
)


def credential_parts(exchange_id: str) -> tuple[str, ...]:
    """The parts ``KEY_NAME_FORMS``, ``PEM_SECRET_EXCHANGES`` and ``PASSPHRASE_EXCHANGES`` ask *exchange_id* for, in entry order."""
    venue = venue_record_key(exchange_id)
    key = KEY_NAME_PART if venue in KEY_NAME_FORMS else API_KEY_PART
    signing = PEM_KEY_PART if venue in PEM_SECRET_EXCHANGES else SIGNING_KEY_PART
    phrase = (PHRASE_PART,) if venue in PASSPHRASE_EXCHANGES else ()
    return (key, signing, *phrase)


def credential_parts_text(exchange_id: str) -> str:
    """``credential_parts`` for *exchange_id* joined with commas and a final "and"."""
    *leading, last = credential_parts(exchange_id)
    return f"{', '.join(leading)} and {last}"


def credential_hints(exchange_id: str) -> dict[str, str]:
    """The Add form's API Key and API Secret words and mouse-overs that *exchange_id*'s records ask for."""
    venue = venue_record_key(exchange_id)
    form = KEY_NAME_FORMS.get(venue, "")
    pem = venue in PEM_SECRET_EXCHANGES
    return {
        "key_placeholder": (
            KEY_NAME_PROMPT_FORMAT.format(form=form) if form else API_KEY_PART
        ),
        "key_tip": KEY_NAME_TIP_FORMAT.format(form=form) if form else KEY_TIP,
        "secret_placeholder": PEM_PROMPT if pem else SIGNING_KEY_PART,
        "secret_tip": PEM_TIP if pem else SIGNING_KEY_TIP,
    }


def apply_candle_words(exchange_id: str, instance: Any) -> None:
    """Set ``instance.timeframes`` to the ``VENUE_CANDLE_WORDS`` record of ``exchange_id``, where one holds words."""
    from .timeframes import VENUE_CANDLE_WORDS

    words = VENUE_CANDLE_WORDS.get(venue_record_key(exchange_id))
    if words:
        instance.timeframes = dict(words)


# Date the venue facts below were last measured.
VENUE_MEASUREMENT_DATE: str = "2026-08-28"

# Venues whose public endpoints refused a US IP at VENUE_MEASUREMENT_DATE.
US_IP_BLOCKED_EXCHANGES: set[str] = {
    "binance",
    "bybit",
}

# Venues reachable from a US IP whose terms refuse a US account. Gate.io's own
# user agreement clause 2.10 states it does not intend to provide services to
# "U.S. persons" and "expressly prohibit the same from using any of our
# Services", and its restricted-locations page names the United States first.
# Bitget's Terms of Use define "Prohibited Countries" in section 1 as a list
# "including ... the United States (including the following U.S. Territories:
# Puerto Rico, Guam, U.S. Virgin Islands, American Samoa and the Northern
# Mariana Islands ...)", section 2.8 requires the account holder to be "not a
# Restricted Person", which section 1 defines as one who "resides or is
# established, or has operations in any of the Prohibited Countries", and
# section 11.1(xvii) forbids anyone to "access, use, or attempt to access or
# use, Services directly or indirectly with (1) jurisdictions Bitget has deemed
# high risk, including but not limited to, the Prohibited Countries".
# Bitfinex's own U.S. Person FAQ states "According to the Bitfinex Terms of
# Service, if you are a United States Citizen or United States Resident, you
# will not be able to use the Bitfinex platform" and "No U.S. Person may
# directly or indirectly use any of the Services or the Site. If you are a U.S.
# Person, you are strictly prohibited from opening an account on Bitfinex." Its
# Securities arm refuses the same person separately: the Prohibited Person List
# opens with "Any U.S. Person". Every public bitfinex endpoint answered 200 from
# a United States address, so the refusal is on the account and not the address.
# KuCoin's own Terms of Use article 17(5) requires that "the User (whether as an
# individual or legal entity) is not a resident of or registered in, any of the
# Restricted Locations", and defines "'Restricted Locations' shall include the
# United States (including its territories such as Puerto Rico, Guam, the
# Northern Mariana Islands, American Samoa, etc)". Its article 102 adds "The
# Platform does not offer its services outside the Turks and Caicos Islands."
# All eight kucoin public endpoints answered 200 from a United States address,
# so this refusal sits on the account as well.
US_ACCOUNT_RESTRICTED_EXCHANGES: set[str] = {
    "bitfinex",
    "bitget",
    "gateio",
    "kucoin",
    "poloniex",
    "huobi",
}

# Union of both refusals — the set the connect path warns on.
US_RESTRICTED_EXCHANGES: set[str] = (
    US_IP_BLOCKED_EXCHANGES | US_ACCOUNT_RESTRICTED_EXCHANGES
)

# Venues Acervator has actually traded on.
VERIFIED_EXCHANGES: set[str] = {
    "coinbase",
}

# The words exchange_label shows and sync_connect logs for each refusal.
US_IP_BLOCKED_NOTE: str = "US address refused"
US_ACCOUNT_RESTRICTED_NOTE: str = "US account restricted"

# Pre-flight test URLs — public endpoints requiring no auth
PREFLIGHT_URLS: dict[str, str] = {
    "binance": "https://api.binance.com/api/v3/ping",
    "coinbase": "https://api.coinbase.com/api/v3/brokerage/market/products?limit=1",
    "kraken": "https://api.kraken.com/0/public/SystemStatus",
    "kucoin": "https://api.kucoin.com/api/v1/timestamp",
    "bybit": "https://api.bybit.com/v5/market/time",
    "okx": "https://openapi.okx.com/api/v5/public/time",
    "okxus": "https://us.okx.com/api/v5/public/time",
    "gateio": "https://api.gateio.ws/api/v4/spot/currencies",
    "bitget": "https://api.bitget.com/api/v2/public/time",
    "huobi": "https://api.huobi.pro/v1/common/timestamp",
    "mexc": "https://api.mexc.com/api/v3/ping",
    "bitfinex": "https://api-pub.bitfinex.com/v2/platform/status",
    "gemini": "https://api.gemini.com/v1/symbols",
    "poloniex": "https://api.poloniex.com/markets",
    "bitstamp": "https://www.bitstamp.net/api/v2/ticker/btcusd/",
    "cryptocom": "https://api.crypto.com/exchange/v1/public/get-instruments",
}

# The status address the API tester's status check reads for each venue.
STATUS_PAGE_URLS: dict[str, str] = {
    "coinbase": "https://status.coinbase.com/api/v2/status.json",
    "binance": "https://api.binance.com/sapi/v1/system/status",
    "kraken": "https://status.kraken.com/api/v2/status.json",
}

# The indicator word each status code maps to, where a venue's status answer is a code.
STATUS_CODE_INDICATORS: dict[str, dict[int, str]] = {
    "binance": {0: "none", 1: "maintenance"},
}

# The keys a status answer holds, and the word given where it names no indicator or description.
STATUS_KEY: str = "status"
INDICATOR_KEY: str = "indicator"
DESCRIPTION_KEY: str = "description"
UNKNOWN_INDICATOR: str = "unknown"


def status_words(exchange_id: str, answer: Any) -> Optional[tuple[str, str]]:
    """The indicator and description pair *exchange_id*'s status answer carries, None where ``answer`` holds no status."""
    if not isinstance(answer, dict) or STATUS_KEY not in answer:
        return None
    held = answer[STATUS_KEY]
    if isinstance(held, dict):
        return (
            str(held.get(INDICATOR_KEY, UNKNOWN_INDICATOR)),
            str(held.get(DESCRIPTION_KEY, UNKNOWN_INDICATOR)),
        )
    codes = STATUS_CODE_INDICATORS.get(venue_record_key(exchange_id), {})
    indicator = (
        codes.get(held, UNKNOWN_INDICATOR) if type(held) is int else UNKNOWN_INDICATOR
    )
    return indicator, str(answer.get("msg", UNKNOWN_INDICATOR))


def preflight_host(exchange_id: str) -> str:
    """The host of ``exchange_id``'s ``PREFLIGHT_URLS`` entry, empty where it holds none."""
    from urllib.parse import urlsplit

    return urlsplit(PREFLIGHT_URLS.get(exchange_id, "")).hostname or ""


# How a connect diagnosis names the venue's own host, and its words with no host.
HOST_CHECK_FORMAT: str = "Open https://{host} in a browser to verify connectivity."
NO_HOST_FORMAT: str = "No host is recorded for {venue}."


def host_check(exchange_id: str) -> str:
    """The sentence a connect diagnosis gives to check ``preflight_host`` of *exchange_id*."""
    host = preflight_host(exchange_id)
    if host:
        return HOST_CHECK_FORMAT.format(host=host)
    return NO_HOST_FORMAT.format(venue=exchange_id)


# Exchange-specific CCXT options applied during sync_connect
#
# ccxt's gemini parser splits a market id against its own quote list rather than
# reading the venue's ``quote_currency`` field, and that list omits ``RLUSD``.
# Gemini publishes ``RLUSD`` as the quote on 77 of the 348 rows its own
# ``/v1/symbols/details/all`` serves, so ``2ZRLUSD`` read as base ``2ZRL`` and
# ``PAXGRLUSD`` as base ``PAXGRL``, codes the venue publishes on no row. The
# quote list below is ccxt's own with ``RLUSD`` ahead of ``USD``, so the longer
# quote matches first. ``brokenPairs`` is ccxt's own list without ``eurusd`` and
# ``eurusdc``, which gemini serves as ``"status":"open"``; the entries kept are
# the ones a renamed currency code would duplicate a symbol for, ``MATIC``
# reading as ``POL`` and ``EFIL`` as ``FIL``.
GEMINI_QUOTE_CURRENCIES: tuple[str, ...] = (
    "RLUSD",
    "USDT",
    "GUSD",
    "USD",
    "DAI",
    "EUR",
    "GBP",
    "SGD",
    "BTC",
    "ETH",
    "LTC",
    "BCH",
    "SOL",
    "USDC",
)

GEMINI_BROKEN_PAIRS: tuple[str, ...] = (
    "efilusd",
    "efilfil",
    "maticusd",
    "maticusdc",
    "maticgusd",
    "maticrlusd",
)

EXCHANGE_OPTIONS: dict[str, dict] = {
    "coinbase": {
        "advanced": True,
        "fetchMarkets": "fetchMarketsV3",
        "fetchTicker": "fetchTickerV3",
        "fetchTickers": "fetchTickersV3",
        "fetchAccounts": "fetchAccountsV3",
        "fetchBalance": "v3PrivateGetBrokerageAccounts",
    },
    "gemini": {
        "fetchMarketsFromAPI": {
            "fetchDetailsForAllSymbols": False,
            "quoteCurrencies": list(GEMINI_QUOTE_CURRENCIES),
        },
        "brokenPairs": list(GEMINI_BROKEN_PAIRS),
    },
    # KuCoin's spot Add Order reference names ``POST /api/v1/hf/orders``, ccxt's ``hf`` route.
    "kucoin": {"hf": True},
}

# Each venue's REST host as its own API page names it, where ccxt's hostname differs.
VENUE_HOSTNAMES: dict[str, str] = {
    "okx": "openapi.okx.com",
}

# Default to ccxt canonical; CCXT translates per-exchange.
CLIENT_ORDER_ID_FIELD_DEFAULT: str = "clientOrderId"

#: OKX's clOrdId holds at most this many letters and digits.
CLORDID_CHARS: int = 32

#: Kraken's free-text cl_ord_id holds at most this many characters.
FREE_TEXT_ID_CHARS: int = 18

#: The hex characters of a hash ``integer_id`` reads, 44 bits under Bitfinex's int45 cid.
CID_HEX_CHARS: int = 11


def same_id(client_order_id: str) -> str:
    """``client_order_id`` as ``IdempotencyLayer.derive_coid`` issued it."""
    return client_order_id


def letters_and_digits_id(client_order_id: str) -> str:
    """The letters and digits of ``client_order_id``, cut to ``CLORDID_CHARS``."""
    import re

    return re.sub(r"[^A-Za-z0-9]", "", client_order_id)[:CLORDID_CHARS]


def free_text_id(client_order_id: str) -> str:
    """The first ``FREE_TEXT_ID_CHARS`` characters of ``client_order_id``."""
    return client_order_id[:FREE_TEXT_ID_CHARS]


def integer_id(client_order_id: str) -> int:
    """The first ``CID_HEX_CHARS`` hex characters of the SHA-256 of ``client_order_id``, read as one integer."""
    import hashlib

    digest = hashlib.sha256(client_order_id.encode("utf-8")).hexdigest()
    return int(digest[:CID_HEX_CHARS], 16)


#: The shortest client id Binance's Place Equity Order page takes: ``^[a-zA-Z0-9-_]{32,36}$``.
EQUITY_ID_CHARS: int = 32


def equity_client_id(client_order_id: str) -> str:
    """``client_order_id`` and the hex SHA-256 of it, cut to ``EQUITY_ID_CHARS`` characters."""
    import hashlib

    digest = hashlib.sha256(client_order_id.encode("utf-8")).hexdigest()
    return f"{client_order_id}-{digest}"[:EQUITY_ID_CHARS]


#: The ``tradingSession`` words Binance's Place Equity Order page names for a limit order.
EQUITY_SESSION_ALL_DAY = "24H"
EQUITY_SESSION_EXTENDED = "EXTENDED"
EQUITY_SESSION_REGULAR = "RTH"


def binance_stock_fields(market: Any, order_type: OrderType, amount: float) -> dict:
    """The ``tradingSession`` and ``timeInForce`` one Binance equity order takes, off its record's session flags."""
    if order_type == OrderType.MARKET:
        return {}
    info = (market or {}).get("info") or {}
    session = EQUITY_SESSION_REGULAR
    if info.get("extendedSession") is True:
        session = EQUITY_SESSION_EXTENDED
    if info.get("overnightSupported") is True:
        session = EQUITY_SESSION_ALL_DAY
    whole = float(amount).is_integer()
    rests = order_type == OrderType.LIMIT and (
        whole or session != EQUITY_SESSION_REGULAR
    )
    return {"tradingSession": session, "timeInForce": "GTC" if rests else "DAY"}


#: Why an OKX US bot sends no order into a tokenised stock.
UNIFIED_TOKENIZED_STOCK_REFUSAL = (
    "OKX's Unified Tokenized Stock Trading Terms take a holder who is not a U.S. "
    "Person under Reg S and not resident in the United States, and OKX US serves "
    "United States residents"
)

#: Why every MEXC contract order is refused before it is sent.
MEXC_CONTRACT_REFUSAL = (
    "MEXC's contract Place Order page takes side 4 to close a long, an order type "
    "from 1 to 5 and a leverage on an opening order, and the order the library "
    "builds carries side 3 for a sale, type 6 for a market order and no leverage"
)

#: The leverage setting Gemini holds on the account, which its New Order request does not name.
GEMINI_LEVERAGE_SETTING = (
    "Gemini's account leverage, set under Manage accounts in Account Settings"
)

#: The margin Gemini's Get Account Margin page funds a position from.
GEMINI_MARGIN_SETTING = (
    "Gemini's account margin: the trading account's assets fund every position"
)

#: The margin mode Bitfinex's Derivative Wallet or Derivative Cross-Margining Wallet fixes.
BITFINEX_MARGIN_SETTING = "The margin mode of the Bitfinex wallet that holds the money"

#: The highest lev Bitfinex's Submit Order page takes: "between 1 and 100 inclusive".
BITFINEX_LEVERAGE_MAX = 100.0


def bitfinex_margin(margin: ContractMargin) -> MarginRequests:
    """Bitfinex's lev on every derivative order, which its Submit Order page defaults to 10 when omitted."""
    return MarginRequests(fields=(("lev", margin.leverage),))


def account_margin(_margin: ContractMargin) -> MarginRequests:
    """No call and no field, for a venue whose account holds the leverage and margin mode."""
    return MarginRequests()


@dataclass(frozen=True)
class StockOrderForm:
    """One venue's stock token order rules, which ``CCXTConnector.place_order`` reads for an ``is_stock_market`` record."""

    id_form: Optional[Callable[[str], Any]] = None
    params: tuple[tuple[str, Any], ...] = ()
    fields: Optional[Callable[[Any, OrderType, float], dict]] = None
    route: tuple[str, ...] = ()
    buy_names_cost: bool = False
    book_depth: bool = True
    refusal: str = ""


@dataclass(frozen=True)
class VenueOrderForm:
    """One venue's documented order rules, which ``CCXTConnector.place_order`` reads."""

    id_field: str = CLIENT_ORDER_ID_FIELD_DEFAULT
    id_form: Callable[[str], Any] = same_id
    ioc_fields: tuple[tuple[str, Any], ...] = (("timeInForce", "IOC"),)
    equity_orders: tuple[tuple[str, str, str], ...] = ()
    stock: StockOrderForm = StockOrderForm()
    contract_refusal: str = ""
    margin: Optional[Callable[[ContractMargin], MarginRequests]] = None
    #: The venue's own leverage setting, named where no order field or call carries the bot's.
    venue_leverage_setting: str = ""
    #: The venue's own margin mode setting, named where no order field or call carries the bot's.
    venue_margin_setting: str = ""
    #: The highest leverage the venue's order page documents, read where a contract record publishes none.
    leverage_max: Optional[float] = None
    #: True where the order's amount counts base units, whatever contract size the library parses.
    amount_counts_base_units: bool = False


#: The create-order field Coinbase's own page names for an equity order's session and display.
EQUITY_METADATA_FIELD = "equity_order_metadata"

#: The session Coinbase's page names as the default; ``outside_session`` holds equity orders outside it.
EQUITY_SESSION_NORMAL = "EQUITY_TRADING_SESSION_NORMAL"

#: Each ``OrderType`` value, the ccxt type and the ``displayed_order_config`` Coinbase's create-order page pairs, read 2026-12-24.
COINBASE_EQUITY_ORDERS: tuple[tuple[str, str, str], ...] = (
    (OrderType.MARKET.value, "market", "MARKET_GFD"),
    (OrderType.LIMIT.value, "limit", "LIMIT_GTC"),
    # The page names no immediate-or-cancel limit for an equity; market_market_ioc names whole shares.
    (OrderType.IOC_LIMIT.value, "market", "MARKET_GFD"),
)

#: Each venue's documented order form, keyed on the whole venue id as ``PEM_SECRET_EXCHANGES`` is.
VENUE_ORDER_FORMS: dict[str, VenueOrderForm] = {
    "coinbase": VenueOrderForm(
        id_field="client_order_id",
        equity_orders=COINBASE_EQUITY_ORDERS,
        margin=coinbase_margin,
    ),
    "binance": VenueOrderForm(
        id_field="newClientOrderId",
        stock=StockOrderForm(id_form=equity_client_id, fields=binance_stock_fields),
        margin=binance_margin,
    ),
    "binanceus": VenueOrderForm(id_field="newClientOrderId"),
    "bitget": VenueOrderForm(
        stock=StockOrderForm(
            route=(
                "create_uta_order_request",
                "privateUtaPostV3TradePlaceOrder",
                "parse_order_response",
            ),
            buy_names_cost=True,
            book_depth=False,
        ),
        margin=bitget_margin,
    ),
    "bybit": VenueOrderForm(margin=bybit_margin),
    "cryptocom": VenueOrderForm(id_field="client_oid", margin=cryptocom_margin),
    "gateio": VenueOrderForm(margin=gate_margin),
    "gemini": VenueOrderForm(
        margin=account_margin,
        venue_leverage_setting=GEMINI_LEVERAGE_SETTING,
        venue_margin_setting=GEMINI_MARGIN_SETTING,
        amount_counts_base_units=True,
    ),
    "huobi": VenueOrderForm(margin=htx_margin),
    "okx": VenueOrderForm(id_form=letters_and_digits_id, margin=okx_margin),
    "okxus": VenueOrderForm(
        id_form=letters_and_digits_id,
        stock=StockOrderForm(refusal=UNIFIED_TOKENIZED_STOCK_REFUSAL),
    ),
    "kraken": VenueOrderForm(
        id_form=free_text_id,
        stock=StockOrderForm(params=(("asset_class", "tokenized_asset"),)),
    ),
    "kucoin": VenueOrderForm(margin=kucoin_margin),
    "mexc": VenueOrderForm(contract_refusal=MEXC_CONTRACT_REFUSAL),
    "bitfinex": VenueOrderForm(
        id_form=integer_id,
        margin=bitfinex_margin,
        venue_margin_setting=BITFINEX_MARGIN_SETTING,
        leverage_max=BITFINEX_LEVERAGE_MAX,
    ),
    "bitstamp": VenueOrderForm(
        ioc_fields=(("ioc_order", True),), margin=bitstamp_margin
    ),
    "poloniex": VenueOrderForm(margin=poloniex_margin),
}

#: The order form of a venue ``VENUE_ORDER_FORMS`` holds no entry for.
DEFAULT_ORDER_FORM = VenueOrderForm()


def venue_order_form(exchange_id: str) -> VenueOrderForm:
    """The ``VENUE_ORDER_FORMS`` entry of ``exchange_id``, or ``DEFAULT_ORDER_FORM``."""
    return VENUE_ORDER_FORMS.get(venue_record_key(exchange_id), DEFAULT_ORDER_FORM)


#: What a contract order carrying no ``ContractMargin`` is refused with.
NO_CONTRACT_MARGIN = (
    "no leverage and margin mode reached this contract order, so it is not sent"
)

#: What a contract order is refused with on a venue whose ``VenueOrderForm.margin`` is unset.
NO_MARGIN_CALLS = (
    "no documented call or order field that sets this venue's leverage and margin "
    "mode is recorded"
)

#: What a leverage above ``UNPUBLISHED_CEILING_LEVERAGE`` is refused with where no maximum is published.
LEVERAGE_MAX_UNPUBLISHED_FORMAT = (
    "this bot asks {leverage}x, and the market publishes no leverage maximum, so "
    "only {floor}x goes"
)

#: What a leverage above the market's published maximum is refused with.
LEVERAGE_OVER_MAX_FORMAT = (
    "this bot asks {leverage}x, above the {ceiling:g}x maximum the market publishes"
)


def venue_margin_requests(exchange_id: str, margin: ContractMargin) -> MarginRequests:
    """The ``VenueOrderForm.margin`` requests of ``exchange_id`` for ``margin``, else a ``NO_MARGIN_CALLS`` refusal."""
    built = venue_order_form(exchange_id).margin
    return MarginRequests(refusal=NO_MARGIN_CALLS) if built is None else built(margin)


def contract_margin_refusal(
    exchange_id: str, market: Any, margin: Optional[ContractMargin]
) -> str:
    """Why a contract order on ``market`` carrying ``margin`` is not sent on ``exchange_id``, empty where it is."""
    if margin is None:
        return NO_CONTRACT_MARGIN
    if venue_order_form(exchange_id).venue_leverage_setting:
        return venue_margin_requests(exchange_id, margin).refusal
    ceiling = venue_leverage_max(exchange_id, market)
    if ceiling is None and margin.leverage > UNPUBLISHED_CEILING_LEVERAGE:
        return LEVERAGE_MAX_UNPUBLISHED_FORMAT.format(
            leverage=margin.leverage, floor=UNPUBLISHED_CEILING_LEVERAGE
        )
    if ceiling is not None and margin.leverage > ceiling:
        return LEVERAGE_OVER_MAX_FORMAT.format(
            leverage=margin.leverage, ceiling=ceiling
        )
    return venue_margin_requests(exchange_id, margin).refusal


def order_refusal(
    exchange_id: str,
    market: Any,
    *,
    stock: bool,
    margin: Optional[ContractMargin] = None,
) -> str:
    """The stock refusal, ``VenueOrderForm.contract_refusal`` or ``contract_margin_refusal`` holding ``market`` back, else empty."""
    form = venue_order_form(exchange_id)
    if stock and form.stock.refusal:
        return form.stock.refusal
    if not is_contract_market(market):
        return ""
    return form.contract_refusal or contract_margin_refusal(exchange_id, market, margin)


def equity_order(exchange_id: str, order_type: OrderType) -> Optional[tuple[str, dict]]:
    """The ccxt type and ``EQUITY_METADATA_FIELD`` params ``venue_order_form`` names for ``order_type``, else None."""
    for named, ccxt_type, shown in venue_order_form(exchange_id).equity_orders:
        if named == order_type.value:
            metadata = {
                "equity_trading_session": EQUITY_SESSION_NORMAL,
                "displayed_order_config": shown,
            }
            return ccxt_type, {EQUITY_METADATA_FIELD: metadata}
    return None


def stock_route_order(
    instance: Any, route: tuple[str, ...], market: Any, *order: Any
) -> Any:
    """The ``StockOrderForm.route`` builder, sender and parser of ``instance``, called on ``order`` in turn."""
    build, send, parse = (getattr(instance, name) for name in route)
    return parse(send(build(*order)), market)


def venue_client_id(exchange_id: str, client_order_id: str, stock: bool = False) -> Any:
    """``client_order_id`` in the ``venue_order_form`` form for ``exchange_id`` and ``stock``."""
    form = venue_order_form(exchange_id)
    named = form.stock.id_form if stock and form.stock.id_form else form.id_form
    return named(client_order_id)


def client_order_id_field(exchange_id: str) -> str:
    """Name the field one venue takes a client order id under, ``VenueOrderForm.id_field``."""
    return venue_order_form(exchange_id).id_field


def client_order_read(
    exchange_id: str, client_order_id: str, stock: bool = False
) -> tuple[str, dict]:
    """The ``fetch_order`` id and params that read ``client_order_id`` on one venue.

    ccxt takes ``CLIENT_ORDER_ID_FIELD_DEFAULT`` on most venues, Crypto.com reads
    ``client_oid``, and Poloniex takes ``cid:`` on the id itself.
    """
    venue = venue_record_key(exchange_id)
    held = str(venue_client_id(exchange_id, client_order_id, stock))
    if venue == "poloniex":
        return f"cid:{held}", {}
    if venue == "cryptocom":
        return "", {"client_oid": held}
    return "", {CLIENT_ORDER_ID_FIELD_DEFAULT: held}


def client_order_lists(
    exchange_id: str, client_order_id: str, market_id: str
) -> tuple[tuple[str, dict], ...]:
    """The ccxt list methods and params that find ``client_order_id`` on market
    ``market_id`` where ``fetch_order`` reads only the venue's own id, else empty.

    Coinbase pages ``fetch_orders`` under ``product_ids``, Kraken and Bybit filter
    both lists by client id, Bitfinex pages closed orders, and Gemini lists open
    orders only.
    """
    venue = venue_record_key(exchange_id)
    if venue == "coinbase":
        return (("fetch_orders", {"paginate": True, "product_ids": [market_id]}),)
    if venue == "kraken":
        held = venue_client_id(exchange_id, client_order_id)
        return (
            ("fetch_closed_orders", {CLIENT_ORDER_ID_FIELD_DEFAULT: held}),
            ("fetch_open_orders", {CLIENT_ORDER_ID_FIELD_DEFAULT: held}),
        )
    if venue == "bybit":
        held = venue_client_id(exchange_id, client_order_id)
        return (
            ("fetch_open_orders", {"orderLinkId": held}),
            ("fetch_canceled_and_closed_orders", {"orderLinkId": held}),
        )
    if venue == "bitfinex":
        return (("fetch_closed_orders", {"paginate": True}), ("fetch_open_orders", {}))
    if venue == "gemini":
        return (("fetch_open_orders", {}),)
    return ()


def echoed_client_order_id(
    exchange_id: str, client_order_id: str, stock: bool = False
) -> str:
    """The ``clientOrderId`` ccxt parses from an order sent under ``client_order_id``:
    gate's ``create_order`` puts ``t-`` before an id not opening with ``t``."""
    held = str(venue_client_id(exchange_id, client_order_id, stock))
    if venue_record_key(exchange_id) == "gateio" and not held.startswith("t"):
        return f"t-{held}"
    return held


def names_client_order_id(
    exchange_id: str, row: Any, client_order_id: str, stock: bool = False
) -> bool:
    """True where the ccxt order ``row`` carries ``echoed_client_order_id``."""
    return isinstance(row, dict) and str(
        row.get("clientOrderId") or ""
    ) == echoed_client_order_id(exchange_id, client_order_id, stock)


# Exchanges where fetchCurrencies must be disabled (deprecated v2 endpoints)
#
# mexc's entry is a private endpoint rather than a deprecated one. ccxt's own
# ``mexc.fetch_currencies`` calls ``spotPrivateGetCapitalConfigGetall`` and
# carries the comment "this endpoint requires authentication while
# fetchCurrencies is a public API method by design ... and fallback to
# generating the currencies from the markets", so ``load_markets`` asks the
# wallet scope for a list the connector reads nothing out of. Driven against a
# credential mexc refuses that endpoint for, ``load_markets`` raised
# ``BadRequest: {"code":10072,"msg":"Api key info invalid"}`` and recorded no
# market at all; with the flag off it loads 3087.
DISABLE_FETCH_CURRENCIES: set[str] = {
    "coinbase",  # v2/currencies deprecated for CDP keys
    "mexc",  # capital/config/getall is signed and needs the wallet scope
}

#: The products method each venue answers an extra asset class's products on,
#: and the method ``_sector_products`` calls. ccxt exposes it as an implicit
#: endpoint method on the exchange instance.
VENUE_PRODUCTS_METHOD: dict[str, str] = {
    "coinbase": "v3PublicGetBrokerageMarketProducts",
}

#: The ``product_type`` each venue serves one asset class under. ccxt's
#: ``fetch_markets_v3`` asks for the default set and for FUTURE twice, so a
#: type named here is one ``load_markets`` never requests.
VENUE_CLASS_PRODUCT_TYPES: dict[str, dict[str, str]] = {
    "coinbase": {"stocks": "EQUITY"},
}


@dataclass(frozen=True)
class StockMarketRead:
    """One venue's call listing the stock token markets ccxt's own market load leaves out."""

    method: str
    request: Mapping[str, Any] = MappingProxyType({})
    rows_key: str = ""
    kept_options: tuple[str, ...] = ()
    price_step: Optional[float] = None


#: Binance's Place Equity Order page gives ``price`` "Maximum 2 decimal places".
BINANCE_EQUITY_PRICE_STEP = 0.01

#: Each venue's stock token list: Binance's equity exchange information, and Kraken's pairs "i.e. xStocks".
VENUE_STOCK_MARKET_READS: dict[str, StockMarketRead] = {
    "binance": StockMarketRead(
        method="sapiGetEquityMarketExchangeInfo",
        rows_key="symbols",
        price_step=BINANCE_EQUITY_PRICE_STEP,
    ),
    "kraken": StockMarketRead(
        method="fetch_markets",
        request=MappingProxyType({"aclass_base": "tokenized_asset"}),
        kept_options=("marketsByAltname",),
    ),
}


def fetch_stock_markets(exchange_id: str, instance: Any) -> list[dict]:
    """Each record ``VENUE_STOCK_MARKET_READS`` lists for ``exchange_id``, marked ``STOCK_MARKET_KEY``, empty where it raised."""
    read = VENUE_STOCK_MARKET_READS.get(venue_record_key(exchange_id))
    if read is None:
        return []
    options = getattr(instance, "options", None)
    if not isinstance(options, dict):
        options = {}
    kept = {key: dict(options.get(key) or {}) for key in read.kept_options}
    try:
        answer = getattr(instance, read.method)(dict(read.request))
    except Exception as exc:
        logger.warning("%s served no stock token markets: %s", exchange_id, exc)
        return []
    finally:
        for key, held in kept.items():
            options[key] = {**held, **(options.get(key) or {})}
    rows = answer.get(read.rows_key) if read.rows_key else answer
    found: list[dict] = []
    for row in rows if isinstance(rows, list) else []:
        record = instance.parse_market(row) if read.rows_key else row
        if not isinstance(record, dict) or not record.get("symbol"):
            continue
        record[STOCK_MARKET_KEY] = True
        precision = record.setdefault("precision", {})
        if read.price_step is not None and precision.get("price") is None:
            precision["price"] = read.price_step
        found.append(record)
    return found


#: The field an asset-category row names its code under.
ASSET_CODE_KEY = "currency"

#: The field an asset-category row names its sector list under.
ASSET_CATEGORY_KEY = "category"

#: The key an asset-sector response carries its rows under where the response
#: is a mapping rather than the row list itself.
ASSET_SECTOR_ROWS_KEY = "data"

#: The key an asset-sector response carries its payload under where that payload
#: holds ``ASSET_SECTOR_ROWS_KEY`` rather than the rows themselves. cryptocom
#: wraps every response as ``{"id", "method", "code", "result"}`` and puts the
#: rows one level deeper, so ``_asset_sector_rows`` descends through this key
#: once before reading the rows key.
ASSET_SECTOR_PAYLOAD_KEY = "result"

#: The separator an instrument id puts between its base asset and the rest of
#: the id. A record naming it as its ``code_leg`` has ``_read_asset_sector_rows``
#: take the asset code off the text before the first one, which is the only
#: place a venue publishing no base-code field names the code.
ASSET_CODE_LEG = "-"


@dataclass(frozen=True)
class AssetSectorRecord:
    """How one venue publishes its own asset sectors.

    ``_published_asset_sectors`` calls ``method`` once per entry in
    ``requests``, takes the rows out from under ``rows_key`` where the response
    is a mapping, reads each row's ``code_key`` as the asset code and its
    ``sector_key`` as the sector, narrowed by ``code_leg``, and translates that
    sector through ``words`` before ``asset_class_named`` resolves it.
    """

    method: str
    requests: tuple[dict[str, str], ...] = ()
    code_key: str = ASSET_CODE_KEY
    code_leg: str = ""
    sector_key: str = ASSET_CATEGORY_KEY
    rows_key: str = ASSET_SECTOR_ROWS_KEY
    words: Mapping[str, str] = MappingProxyType({})


#: What a ``words`` row maps a venue's own category word onto where that word
#: names no family outside crypto. ``market_asset_class`` then reads the sector
#: as published and empty, which leaves ``is_contract_market`` to tell a spot
#: pair from a perpetual, exactly as a venue omitting the word is read.
NO_PUBLISHED_FAMILY = ""


#: The public, credential-free asset-sector record each venue publishes, and
#: the record ``_published_asset_sectors`` reads. Gate.io's ``/spot/currencies``
#: carries a ``category`` list per asset code naming ``stocks``, ``indices``,
#: ``metals``, ``commodities`` or ``forex``, which is the platform's own
#: vocabulary with ``metals`` retired onto commodities. Bitget's
#: ``/v3/market/instruments`` carries a ``symbolType`` per market naming
#: ``crypto``, ``stock``, ``metal`` or ``commodity``, refuses a call with no
#: ``category``, and publishes no currency and no index family. Its ``crypto``
#: word names what Gate.io's empty list names, so it maps onto
#: ``NO_PUBLISHED_FAMILY`` and a crypto-underlying perpetual keeps the sector
#: ``is_contract_market`` gives it. OKX's ``/public/instruments`` carries an
#: ``instCategory`` per instrument, which its own documentation calls "the asset
#: category of the instrument's base asset (the first segment of the instrument
#: ID)" and numbers "1: Crypto 3: Stocks 4: Commodities 5: Forex 6: Bonds"
#: against "": Not available. It refuses a call with no ``instType``, publishes
#: no index value in the vocabulary at all, and publishes ``5`` on none of its
#: instruments. ``1`` names what Gate.io's empty list names, and ``6`` names a
#: sector ``ASSET_CLASSES`` does not draw, so both map onto
#: ``NO_PUBLISHED_FAMILY``. OKX US publishes the same ``instCategory`` field
#: with the same five numbers, on its own ``us.okx.com`` host and in its own
#: ``app.okx.com`` reference, so the vocabulary is shared and the requests are
#: not: ccxt's ``okxus`` sets ``options['fetchMarkets']['types'] = ['spot']``
#: and declares ``swap``, ``future`` and ``option`` all False, so the record
#: asks for ``SPOT`` alone, which is every product type the connector loads.
#: Its spot rows publish ``baseCcy`` on all 1152 and its contract rows on none,
#: so the US record reads that field and names no ``code_leg``. bitfinex has no
#: row and gains none: its own configuration reference documents fifteen keys
#: and no asset category among them, ``pub:map:currency:cat``,
#: ``pub:map:currency:type``, ``pub:list:currency:index``,
#: ``pub:list:pair:index`` and ``pub:info:pair:securities`` each answered zero
#: rows, and a record costs the venue no sector, because ``market_asset_class``
#: reads ``redemption_sector`` wherever ``published`` names none. Its one
#: product-type list, ``pub:list:pair:securities``, holds 28 pairs its own
#: pages place on a separate platform: "This token is only available on the
#: Bitfinex Securities platform and not the Bitfinex exchange."
#: ``CITED_VENUE_BASE_SECTORS`` carries the sectors that venue publishes as
#: product names instead.
#:
#: Each venue holds a tuple, because kucoin publishes its categories on two
#: hosts under two field names and one record carries one ``sector_key``. Its
#: futures host serves ``assetClass`` on all 691 contract rows — ``CRYPTO`` 527,
#: ``STOCK`` 155, ``METAL`` 6, ``COMMODITY`` 3 — beside a ``marketType`` of
#: ``NASDAQ`` on the 155 and a ``subMarketType`` of ``US.STOCK``, ``HK.STOCK``,
#: ``KR.STOCK`` or ``JP.STOCK``. Its spot host serves ``market`` on all 968
#: rows, a trading-area grouping whose eight words name one family: ``Stocks``
#: holds the five xStock pairs. ``FIAT`` names the quote and not the base, so it
#: maps onto ``NO_PUBLISHED_FAMILY`` — its four rows are ``BTC-EUR``,
#: ``ETH-EUR``, ``USDC-EUR`` and ``USDT-EUR``, and a base-keyed forex reading
#: would make every bitcoin pair a currency pair. ``CRYPTO`` and ``Stocks`` both
#: resolve through ``asset_class_named`` on their own, so every word of both
#: vocabularies is named here and none resolves by accident. The spot record
#: runs first and the futures record second: ``_read_asset_sector_rows`` leaves
#: only a code already holding a non-empty sector untouched, so ``PAXG`` and
#: ``XAUT`` take the ``METAL`` row over the empty spot grouping. KuCoin
#: publishes ``baseCurrency`` on every row of both hosts, so neither record
#: names a ``code_leg``.
#:
#: bitstamp publishes a category and still has no row. Its ``publicGetMarkets``
#: carries an ``asset_class`` on the 20 ``PERPETUAL`` rows and on none of the
#: 251 ``SPOT`` rows — ``CRYPTO`` 13, ``COMMODITIES`` 4, ``ETF`` 2, ``FX`` 1 —
#: so a record on that endpoint names a sector for 7 of the venue's 123 base
#: codes. Driven over all 271 markets, it gained six and cost four: BRENT, GOLD,
#: SILVER and WTI reach commodities and QQQ and EWY reach indices, while
#: ``GBP/USD`` and ``SGD/USD`` fell from forex to crypto and ``PAXG/USD`` and
#: ``PAXG/EUR`` fell from commodities to crypto. The four cost nothing now,
#: because ``market_asset_class`` reads ``redemption_sector`` wherever
#: ``published`` names no sector and no bitstamp spot row carries a category.
#: ``CITED_VENUE_BASE_SECTORS`` and ``CITED_VENUE_MARKET_SECTORS`` carry the six
#: gains at the grain the venue publishes them on and cost nothing. Its second
#: list, ``publicGetCurrencies``, serves 170 rows whose ``type`` holds two words
#: — ``crypto`` 166 and ``fiat`` 4 — which names the leg and not the family, so
#: a record there would read every bitcoin pair quoted in euro as a currency
#: pair. Its ``name`` field is what those two tables cite instead. bitstamp
#: publishes ``base_currency`` on all 271 market rows and ``currency`` on all
#: 170 currency rows, each a bare code, and its ``market_symbol`` concatenates
#: the legs as ``eurusd`` and ``btcusd-perp``, so no ``code_leg`` reading
#: reaches a base code on this venue.
#:
#: cryptocom is the first venue to name a sector on every market it lists and to
#: pay nothing for the record. Its ``publicGetPublicGetInstruments`` serves 988
#: rows and its own reference page publishes the whole vocabulary: "product_type
#: — Product type of the instrument. Possible values: COMMODITIES, EQUITY_IND,
#: CURRENCIES, DIGITAL_CURRENCIES, EVENTS, EQUITY, PRE_IPO. Only returned if
#: applicable." Six of the seven words sit on a live row — ``DIGITAL_CURRENCIES``
#: 812, ``EQUITY`` 131, ``EQUITY_IND`` 28, ``COMMODITIES`` 8, ``PRE_IPO`` 3,
#: ``CURRENCIES`` 1 — and ``EVENTS``, the venue's prediction markets, sits on
#: none; five rows carry no field at all, which is the "only if applicable"
#: clause. ``EVENTS`` names a sector ``ASSET_CLASSES`` does not draw and
#: ``DIGITAL_CURRENCIES`` names what Gate.io's empty list names, so both map onto
#: ``NO_PUBLISHED_FAMILY``. ``EQUITY_IND`` records under indices because the
#: venue's own help page calls the family "Equity Index ETFs" and every one of
#: the 28 tracks an index or a sector fund. ``PRE_IPO`` records under stocks
#: because the same page states "Pre-IPO Perpetuals on Crypto.com Exchange let
#: you take a position on a private company's value before it goes public".
#: Driven over all 988 markets the record moves 178: 164 reach a sector no
#: reading gave them, two correct a wrong one — ``AMD/USD:USD`` and
#: ``NOK/USD:USD`` leave forex for stocks, because the venue's own word makes AMD
#: Advanced Micro Devices and NOK Nokia rather than two national currencies —
#: and nine fell off a true sector, which three ``CITED_VENUE_BASE_SECTORS``
#: rows take back. ``USD1/USD``, ``USDS/USD`` and ``USDT/USD`` keep forex, since
#: ``DIGITAL_CURRENCIES`` maps onto ``NO_PUBLISHED_FAMILY`` and
#: ``market_asset_class`` then reads ``redemption_sector``, which is the sector
#: coinbase's own copy of each pair records.
#: cryptocom publishes ``base_ccy`` on all 988 rows and no public currency
#: list with a name or a type field, so the record names no ``code_leg``: its
#: ``symbol`` concatenates the legs as ``1INCH_USD``, ``1INCHUSD-PERP`` and
#: ``BTCUSD-261127``, and a split on either separator reads the wrong code.
#:
#: mexc publishes its own trade-zone list on both of its hosts and holds three
#: records, because the venue writes the generic zone ahead of the specific one
#: inside a single row's list and ``_read_asset_sector_rows`` takes the first
#: word that resolves. Its spot ``spotPublicGetExchangeInfo`` serves 1890 rows
#: under ``symbols``, which ``rows_key`` names, and carries ``conceptPlates`` on
#: every one — ``Tokenized Stocks`` 165 markets, ``Stock Meme Tokens`` 51,
#: ``Robinhood Ecosystem`` 62, ``Precious Metals`` 10, ``Defense & Energy`` 10,
#: ``Prediction Market`` 7, ``Pre-IPO`` 2, ``Metals`` 1, ``Crude Oil`` 1 beside
#: 33 crypto-theme words. Its contract ``contractPublicGetDetail`` serves 1197
#: rows under ``data`` and carries ``conceptPlate`` on 1028 — ``Stock`` 469,
#: ``stockindex`` 66, ``ETF`` 61, ``Commodities`` 19, ``metalsfutures`` 17,
#: ``metals`` 13, ``Forex`` 8, ``preipo`` 6, ``OIL`` 4 beside 46 more — and the
#: venue's own contract reference documents the field on the instrument record.
#: ``mc-trade-zone-Stock`` precedes ``mc-trade-zone-stockindex`` and
#: ``mc-trade-zone-ETF`` on every one of the 66 rows carrying either, so the
#: second record maps the stock zone onto ``NO_PUBLISHED_FAMILY`` and names the
#: specific families, and the third names the stock zone alone; a code the
#: second already named is left untouched. ``Stock Meme Tokens``,
#: ``mc-trade-zone-stockmeme``, ``mc-trade-zone-robinhood`` and
#: ``mc-trade-zone-Chinese`` read as no family because their markets are meme
#: tokens — "Boner Coin", "Send Nudes", "哈基米" — and not equities, and
#: ``mc-trade-zone-tradfi`` reads as none because its 500 rows span four
#: sectors. ``mc-trade-zone-japanstock`` records under stocks on the venue's own
#: names, Toyota, Sony and SoftBank among them, and ``mc-trade-zone-preipo``
#: under stocks on OpenAI, Anthropic and Polymarket, the reading cryptocom's
#: ``PRE_IPO`` took. ``Metals`` is the one word of the 97 that
#: ``asset_class_named`` resolves with no row, through ``RETIRED_CLASSES``, and
#: it is named here so no word of either vocabulary resolves by accident. mexc
#: publishes ``baseAsset`` on all 1890 spot rows and ``baseCoin`` on all 1197
#: contract rows, so neither record names a ``code_leg``, and the two code sets
#: share no code either record names.
VENUE_ASSET_SECTOR_RECORDS: dict[str, tuple[AssetSectorRecord, ...]] = {
    "cryptocom": (
        AssetSectorRecord(
            method="v1PublicGetPublicGetInstruments",
            code_key="base_ccy",
            sector_key="product_type",
            words=MappingProxyType(
                {
                    "COMMODITIES": "commodities",
                    "CURRENCIES": "forex",
                    "DIGITAL_CURRENCIES": NO_PUBLISHED_FAMILY,
                    "EQUITY": "stocks",
                    "EQUITY_IND": "indices",
                    "EVENTS": NO_PUBLISHED_FAMILY,
                    "PRE_IPO": "stocks",
                }
            ),
        ),
    ),
    "gateio": (AssetSectorRecord(method="publicSpotGetCurrencies"),),
    "mexc": (
        AssetSectorRecord(
            method="spotPublicGetExchangeInfo",
            code_key="baseAsset",
            sector_key="conceptPlates",
            rows_key="symbols",
            words=MappingProxyType(
                {
                    "Crude Oil": "commodities",
                    "Defense & Energy": NO_PUBLISHED_FAMILY,
                    "Metals": "metals",
                    "Pre-IPO": "stocks",
                    "Precious Metals": "commodities",
                    "Prediction Market": NO_PUBLISHED_FAMILY,
                    "Robinhood Ecosystem": NO_PUBLISHED_FAMILY,
                    "Stock Meme Tokens": NO_PUBLISHED_FAMILY,
                    "Tokenized Stocks": "stocks",
                }
            ),
        ),
        AssetSectorRecord(
            method="contractPublicGetDetail",
            code_key="baseCoin",
            sector_key="conceptPlate",
            words=MappingProxyType(
                {
                    "mc-trade-zone-Chinese": NO_PUBLISHED_FAMILY,
                    "mc-trade-zone-Commodities": "commodities",
                    "mc-trade-zone-ETF": "indices",
                    "mc-trade-zone-Forex": "forex",
                    "mc-trade-zone-OIL": "commodities",
                    "mc-trade-zone-Prediction": NO_PUBLISHED_FAMILY,
                    "mc-trade-zone-Stock": NO_PUBLISHED_FAMILY,
                    "mc-trade-zone-japanstock": "stocks",
                    "mc-trade-zone-metals": "metals",
                    "mc-trade-zone-metalsfutures": "commodities",
                    "mc-trade-zone-preipo": "stocks",
                    "mc-trade-zone-robinhood": NO_PUBLISHED_FAMILY,
                    "mc-trade-zone-stockindex": "indices",
                    "mc-trade-zone-stockmeme": NO_PUBLISHED_FAMILY,
                    "mc-trade-zone-tradfi": NO_PUBLISHED_FAMILY,
                }
            ),
        ),
        AssetSectorRecord(
            method="contractPublicGetDetail",
            code_key="baseCoin",
            sector_key="conceptPlate",
            words=MappingProxyType({"mc-trade-zone-Stock": "stocks"}),
        ),
    ),
    "kucoin": (
        AssetSectorRecord(
            method="publicGetSymbols",
            code_key="baseCurrency",
            sector_key="market",
            words=MappingProxyType(
                {
                    "ALTS": NO_PUBLISHED_FAMILY,
                    "BTC": NO_PUBLISHED_FAMILY,
                    "DeFi": NO_PUBLISHED_FAMILY,
                    "FIAT": NO_PUBLISHED_FAMILY,
                    "KCS": NO_PUBLISHED_FAMILY,
                    "Meme": NO_PUBLISHED_FAMILY,
                    "Stocks": "stocks",
                    "USDS": NO_PUBLISHED_FAMILY,
                }
            ),
        ),
        AssetSectorRecord(
            method="futuresPublicGetContractsActive",
            code_key="baseCurrency",
            sector_key="assetClass",
            words=MappingProxyType(
                {
                    "COMMODITY": "commodities",
                    "CRYPTO": NO_PUBLISHED_FAMILY,
                    "METAL": "metals",
                    "STOCK": "stocks",
                }
            ),
        ),
    ),
    "okx": (
        AssetSectorRecord(
            method="publicGetPublicInstruments",
            requests=(
                {"instType": "SPOT"},
                {"instType": "MARGIN"},
                {"instType": "SWAP"},
                {"instType": "FUTURES"},
            ),
            code_key="instId",
            code_leg=ASSET_CODE_LEG,
            sector_key="instCategory",
            words=MappingProxyType(
                {
                    "1": NO_PUBLISHED_FAMILY,
                    "3": "stocks",
                    "4": "commodities",
                    "5": "forex",
                    "6": NO_PUBLISHED_FAMILY,
                }
            ),
        ),
    ),
    "okxus": (
        AssetSectorRecord(
            method="publicGetPublicInstruments",
            requests=({"instType": "SPOT"},),
            code_key="baseCcy",
            sector_key="instCategory",
            words=MappingProxyType(
                {
                    "1": NO_PUBLISHED_FAMILY,
                    "3": "stocks",
                    "4": "commodities",
                    "5": "forex",
                    "6": NO_PUBLISHED_FAMILY,
                }
            ),
        ),
    ),
    "bitget": (
        AssetSectorRecord(
            method="publicUtaGetV3MarketInstruments",
            requests=(
                {"category": "SPOT"},
                {"category": "USDT-FUTURES"},
                {"category": "COIN-FUTURES"},
                {"category": "USDC-FUTURES"},
                {"category": "MARGIN"},
            ),
            code_key="baseCoin",
            sector_key="symbolType",
            words=MappingProxyType(
                {
                    "stock": "stocks",
                    "metal": "metals",
                    "commodity": "commodities",
                    "crypto": NO_PUBLISHED_FAMILY,
                }
            ),
        ),
    ),
}

#: The key a products response carries its rows under.
PRODUCTS_KEY = "products"

#: Rows one products call asks for, the most one Coinbase products page answers.
PRODUCTS_PAGE_LIMIT = 1000

#: The query name a products call carries the cursor of the page it asks for under.
PRODUCTS_CURSOR_KEY = "cursor"

#: The key a products response carries its paging under.
PRODUCTS_PAGING_KEY = "pagination"

#: The paging key naming whether a next page exists.
PRODUCTS_HAS_NEXT_KEY = "has_next"

#: The paging key carrying the cursor of the next page.
PRODUCTS_NEXT_CURSOR_KEY = "next_cursor"

#: Pages one product walk asks before it ends early; the longest of nine measured Coinbase equity walks read 40.
PRODUCTS_PAGES_MAX = 100

#: Walks one product read makes while each finds new products; eight measured Coinbase equity walks added none after six.
PRODUCTS_WALKS_MAX = 8

#: The key a parsed product record carries the venue's own product id under.
PRODUCT_ID_KEY = "id"

#: The record a futures product carries its venue labels under.
FUTURES_DETAILS_KEY = "future_product_details"

#: The key ``FUTURES_DETAILS_KEY`` carries the base units one contract stands
#: for under. ccxt's own ``parse_contract_market`` reads it into
#: ``CONTRACT_SIZE_FIELD``, and ``parse_spot_market`` reads nothing into it.
CONTRACT_SIZE_KEY = "contract_size"

#: The ccxt market field a parsed contract record carries its contract size
#: under.
CONTRACT_SIZE_FIELD = "contractSize"

#: The key a Coinbase product record carries its 24h quote volume under.
QUOTE_VOLUME_KEY = "approximate_quote_24h_volume"

#: The RFC3339 fields a Coinbase session record names its window's open, close and maintenance under.
SESSION_OPEN_KEY = "open_time"
SESSION_CLOSE_KEY = "close_time"
SESSION_MAINTENANCE_KEY = "maintenance"
MAINTENANCE_START_KEY = "start_time"
MAINTENANCE_END_KEY = "end_time"


@dataclass(frozen=True)
class QuoteStepKey:
    """The ``path`` to one market record's quote step, published as the step or as decimal ``places``."""

    path: tuple[str, ...]
    places: bool = False


@dataclass(frozen=True)
class MarketRecordKeys:
    """The keys one venue's own market record publishes its fields under, each empty where it publishes none."""

    quote_step: Optional[QuoteStepKey] = None
    session: str = ""
    stock_sessions: tuple[str, ...] = ()
    clearing_venue: str = ""
    view_only: str = ""
    trading_status: str = ""
    trading_value: str = ""
    trading_disabled: str = ""
    order_types: str = ""
    market_orders: str = ""
    stock_category: tuple[str, ...] = ()
    leverage_max: tuple[str, ...] = ()


#: The ``instCategory`` field and the number OKX's instruments page gives stocks: "3: Stocks".
OKX_STOCK_CATEGORY = ("instCategory", "3")

#: Each venue's own market-record keys, as its page or ccxt's documented row names them.
MARKET_RECORD_KEYS: dict[str, MarketRecordKeys] = {
    "okx": MarketRecordKeys(stock_category=OKX_STOCK_CATEGORY),
    "okxus": MarketRecordKeys(stock_category=OKX_STOCK_CATEGORY),
    "coinbase": MarketRecordKeys(
        quote_step=QuoteStepKey(("quote_increment",)),
        session="fcm_trading_session_details",
        clearing_venue="product_venue",
        view_only="view_only",
        trading_status="status",
        trading_value="online",
        trading_disabled="trading_disabled",
        leverage_max=("future_product_details", "perpetual_details", "max_leverage"),
    ),
    "kraken": MarketRecordKeys(
        quote_step=QuoteStepKey(("cost_decimals",), places=True),
        clearing_venue="execution_venue",
    ),
    "binance": MarketRecordKeys(
        stock_sessions=("extendedSession", "overnightSupported"),
        order_types="orderTypes",
    ),
    "mexc": MarketRecordKeys(order_types="orderTypes"),
    "bitstamp": MarketRecordKeys(
        market_orders="instant_and_market_orders", leverage_max=("max_leverage",)
    ),
    "bybit": MarketRecordKeys(
        quote_step=QuoteStepKey(("lotSizeFilter", "quotePrecision")),
    ),
    "huobi": MarketRecordKeys(
        quote_step=QuoteStepKey(("value-precision",), places=True),
    ),
    "poloniex": MarketRecordKeys(
        quote_step=QuoteStepKey(("symbolTradeLimit", "amountScale"), places=True),
    ),
    "kucoin": MarketRecordKeys(
        quote_step=QuoteStepKey(("quoteIncrement",)),
    ),
}

#: The keys of a venue ``MARKET_RECORD_KEYS`` holds no entry for.
NO_RECORD_KEYS = MarketRecordKeys()


def market_record_keys(exchange_id: str) -> MarketRecordKeys:
    """The ``MARKET_RECORD_KEYS`` entry of ``exchange_id``, or ``NO_RECORD_KEYS``."""
    return MARKET_RECORD_KEYS.get(venue_record_key(exchange_id), NO_RECORD_KEYS)


#: The record an equity product carries its own trading permissions under. ccxt's
#: ``parse_spot_market`` reads nothing out of it and keeps the whole raw product
#: row under ``info``, so the record survives the parse.
EQUITY_DETAILS_KEY = "equity_product_details"

#: The key ``EQUITY_DETAILS_KEY`` carries one permission flag per side and per
#: size shape under.
EQUITY_FLAGS_KEY = "equity_trading_flags"

#: The flag naming whether any buy or sell flow is enabled on the product.
EQUITY_TRADABLE_FLAG = "tradable"

#: The field Coinbase's List Public Products page, read 2026-12-24, gives as "Whether the product supports fractional-share trading".
EQUITY_FRACTIONABLE_FLAG = "fractionable"

#: The size step of an equity product whose own ``EQUITY_FRACTIONABLE_FLAG`` reads False: one whole share.
WHOLE_SHARE_STEP = 1.0

#: The flag each buy shape is published under, read in ``equity_size_shapes``.
EQUITY_BUY_FLAGS = (
    "buy_whole_shares",
    "buy_fractional_shares",
    "buy_notional",
)

#: The flag each sell shape is published under, in the same shape order.
EQUITY_SELL_FLAGS = (
    "sell_whole_shares",
    "sell_fractional_shares",
    "sell_notional",
)

#: The ccxt market field set True on a tokenised equity record, which parses as
#: a spot market and carries no ``EQUITY_MARKET_TYPE`` type.
STOCK_MARKET_KEY = "stock"

#: The key a tokenised equity row names its permitted sides under. Binance
#: publishes ``BUY_SELL``, ``BUY``, ``SELL`` or ``NONE`` on
#: ``/sapi/v1/equity/market/exchangeInfo``.
TRADABILITY_KEY = "tradability"

#: The ``TRADABILITY_KEY`` value permitting each side.
TRADABILITY_BUY = frozenset({"BUY_SELL", "BUY"})
TRADABILITY_SELL = frozenset({"BUY_SELL", "SELL"})

#: The keys a tokenised equity row names fractional support under, one for the
#: regular session and one for extended hours.
FRACTIONABLE_KEY = "fractionable"
FRACTIONABLE_EXTENDED_KEY = "fractionableEh"

#: The ccxt market field set True on a contract settled in its own base asset.
#: Binance publishes that contract's size in the quote currency, so no base-unit
#: contract size is read off such a record.
INVERSE_MARKET_KEY = "inverse"

#: The venue's own label for what a futures contract is written on.
FUTURES_ASSET_TYPE_KEY = "futures_asset_type"

#: The venue's own label list for what a futures contract is written on, held
#: beside the singular ``FUTURES_ASSET_TYPE_KEY``.
FUTURES_ASSET_TYPES_KEY = "futures_asset_types"

#: The ``futures_asset_type`` values naming a commodity underlying. Measured on
#: Coinbase's own product list: 12 metals, 5 energy and 4 commodities.
COMMODITY_FUTURES_ASSET_TYPES: frozenset = frozenset(
    {
        "FUTURES_ASSET_TYPE_COMMODITIES",
        "FUTURES_ASSET_TYPE_ENERGY",
        "FUTURES_ASSET_TYPE_METALS",
    }
)

#: The ``futures_asset_type`` values naming an index underlying.
INDEX_FUTURES_ASSET_TYPES: frozenset = frozenset({"FUTURES_ASSET_TYPE_INDICES"})

#: The ``futures_asset_type`` values naming an equity underlying.
EQUITY_FUTURES_ASSET_TYPES: frozenset = frozenset({"FUTURES_ASSET_TYPE_STOCKS"})

#: The ccxt market type an equity product parses as, off its own
#: ``product_type``.
EQUITY_MARKET_TYPE = "equity"

#: The ccxt market types a contract product parses as, a dated contract and a
#: perpetual.
CONTRACT_MARKET_TYPES: frozenset = frozenset({"future", "swap"})

#: The ccxt market type an option contract parses as, beside the ``option``
#: flag the same record sets.
OPTION_MARKET_TYPE = "option"

#: The ccxt market field set True on every option record.
OPTION_MARKET_KEY = "option"

#: The ccxt market field set True on every contract record.
CONTRACT_MARKET_KEY = "contract"

#: The ccxt market field carrying the venue's own listing answer.
LISTED_MARKET_KEY = "active"

#: The codes Coinbase's own public currency list answers for a currency, held
#: here so the classifier reads a label and calls no venue.
FIAT_CURRENCY_CODES: frozenset = frozenset("""
    AED AFN ALL AMD ANG AOA ARS ARSMEP AUD AWG AZN BAM BBD BDT
    BGN BHD BIF BMD BND BOB BRL BSD BTN BWP BYN BYR BZD CAD
    CDF CHF CLF CLP CNH CNY COP CRC CUC CUP CVE CZK DJF DKK
    DOP DZD EGP ETB EUR FJD FKP GBP GEL GGP GHS GIP GMD GNF
    GTQ GYD HKD HNL HRK HTG HUF IDR ILS IMP INR IQD IRR ISK
    JEP JMD JOD JPY KES KGS KHR KMF KRW KWD KYD KZT LAK LBP
    LKR LRD LSL LTL LVL LYD MAD MDL MGA MKD MMK MNT MOP MRO
    MRU MUR MVR MWK MXN MYR MZN NAD NGN NIO NOK NPR NZD OMR
    PAB PEN PGK PHP PKR PLN PYG QAR RON RSD RUB RWF SAR SBD
    SCR SDG SEK SGD SHP SKK SLL SOS SRD SSP STD SVC SYP SZL
    THB TJS TMM TMT TND TOP TRY TTD TWD TZS UAH UGX USD UYU
    UZS VEF VES VND VUV WST XAF XCD XDR XOF XPF YER ZAR ZMK
    ZMW ZWD
    """.split())

#: The codes that same list answers for a precious metal by the troy ounce.
PRECIOUS_METAL_CODES: frozenset = frozenset({"XAG", "XAU", "XPD", "XPT"})

#: The code each tokenised asset redeems for. A product record carries no
#: asset-level label, so each entry names the issuer's redemption.
TOKEN_UNDERLYING_CODES: dict[str, str] = {
    "AUDD": "AUD",
    "EURC": "EUR",
    "PAXG": "XAU",
    "TGBP": "GBP",
    "USD1": "USD",
    "USDC": "USD",
    "USDS": "USD",
    "USDT": "USD",
    "XAUT": "XAU",
    "XSGD": "SGD",
}

# CCXT precisionMode values — precision means a different thing under each.
CCXT_DECIMAL_PLACES: int = 2
CCXT_SIGNIFICANT_DIGITS: int = 3
CCXT_TICK_SIZE: int = 4

DEFAULT_PRECISION_DECIMALS: int = 8


def precision_to_decimals(
    value: Any,
    precision_mode: int,
    default: int = DEFAULT_PRECISION_DECIMALS,
) -> int:
    """Convert one CCXT market ``precision`` entry to a count of decimal places.

    Returns ``default`` when the value is missing, unparseable, or in
    ``SIGNIFICANT_DIGITS`` mode, where no decimal-place count exists.
    """
    if value is None:
        return default
    if precision_mode == CCXT_SIGNIFICANT_DIGITS:
        return default
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return default
    if not dec.is_finite():
        return default
    if precision_mode == CCXT_DECIMAL_PLACES:
        return max(0, int(dec))
    if precision_mode != CCXT_TICK_SIZE:
        return default
    if dec <= 0:
        return default
    return max(0, -dec.normalize().as_tuple().exponent)


def precision_to_increment(value: Any, precision_mode: int) -> Optional[float]:
    """One CCXT market ``precision`` entry as the step a value moves by, None
    where the venue published none and under ``SIGNIFICANT_DIGITS``, which names
    no step."""
    if value is None:
        return None
    if precision_mode == CCXT_SIGNIFICANT_DIGITS:
        return None
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if not dec.is_finite() or dec <= 0:
        return None
    if precision_mode == CCXT_TICK_SIZE:
        return float(dec)
    if precision_mode == CCXT_DECIMAL_PLACES:
        return float(Decimal(1).scaleb(-int(dec)))
    return None


def limit_to_float(value: Any) -> Optional[float]:
    """One CCXT market ``limits`` bound as a float, None where the venue
    published none."""
    if value is None:
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(parsed):
        return None
    return parsed


def declared_order_types(exchange: Any) -> Optional[str]:
    """The order types one CCXT exchange's own ``has`` map declares, None where
    ``createMarketOrder`` or ``createLimitOrder`` is no bool."""
    from ..trading.scrumming.sizing import (
        ORDER_TYPES_LIMIT_ONLY,
        ORDER_TYPES_WITH_MARKET,
    )

    has = getattr(exchange, "has", None)
    if not isinstance(has, dict):
        return None
    if has.get("createLimitOrder") is not True:
        return None
    # Across the 104 installed classes both keys carry only True or False, so
    # any other value is a map this reader does not recognise.
    if has.get("createMarketOrder") is True:
        return ORDER_TYPES_WITH_MARKET
    if has.get("createMarketOrder") is False:
        return ORDER_TYPES_LIMIT_ONLY
    return None


def places_step(value: Any) -> Optional[float]:
    """The step ``value`` decimal places name, None for anything but a whole count from 0 up."""
    try:
        places = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if not places.is_finite() or places < 0 or places != places.to_integral_value():
        return None
    step = float(Decimal(1).scaleb(-int(places)))
    return step if step > 0.0 else None


def record_value(raw: Any, path: tuple[str, ...]) -> Any:
    """The value ``path`` names inside one raw market record, None where a step holds no mapping."""
    held = raw
    for key in path:
        if not isinstance(held, dict):
            return None
        held = held.get(key)
    return held


def quote_step(market: Any, keys: MarketRecordKeys) -> Optional[float]:
    """The step a cash amount moves by on one loaded market record, read at ``keys.quote_step``."""
    if keys.quote_step is None:
        return None
    held = record_value((market or {}).get("info"), keys.quote_step.path)
    return places_step(held) if keys.quote_step.places else limit_to_float(held)


def contract_units(market: Any) -> Optional[float]:
    """The base units one contract stands for on one loaded market record.

    ccxt's own ``CONTRACT_SIZE_FIELD`` answers first, and ``FUTURES_DETAILS_KEY``
    answers where the record came through ``parse_spot_market``, which sets no
    contract size. None for a product carrying no contract size and None for an
    ``INVERSE_MARKET_KEY`` record, whose size is a quote-currency amount.
    """
    held = market or {}
    if held.get(INVERSE_MARKET_KEY):
        return None
    parsed = limit_to_float(held.get(CONTRACT_SIZE_FIELD))
    if parsed is not None:
        return parsed
    raw = held.get("info") or {}
    if not isinstance(raw, dict):
        return None
    detail = raw.get(FUTURES_DETAILS_KEY) or {}
    if not isinstance(detail, dict):
        return None
    return limit_to_float(detail.get(CONTRACT_SIZE_KEY))


def market_leverage_max(market: Any, keys: MarketRecordKeys) -> Optional[float]:
    """The highest leverage one record publishes: ccxt's ``limits`` first, else the raw value at ``keys.leverage_max``."""
    held = market or {}
    limits = held.get("limits") or {}
    published = limit_to_float((limits.get("leverage") or {}).get("max"))
    if published is not None or not keys.leverage_max:
        return published
    return limit_to_float(record_value(held.get("info"), keys.leverage_max))


def equity_trades_outside_regular(market: Any, keys: MarketRecordKeys) -> bool:
    """Whether one tokenised equity record sets any of ``keys.stock_sessions`` True."""
    raw = (market or {}).get("info") or {}
    if not isinstance(raw, dict):
        return False
    return any(raw.get(key) is True for key in keys.stock_sessions)


def market_session(market: Any, keys: MarketRecordKeys) -> Optional[str]:
    """The session ``keys`` let one loaded market record name, and None where it names no hours."""
    from ..trading.scrumming.sizing import SESSION_CONTINUOUS, SESSION_US_EQUITY

    held = market or {}
    if held.get(STOCK_MARKET_KEY):
        if not keys.stock_sessions or equity_trades_outside_regular(held, keys):
            return None
        return SESSION_US_EQUITY
    if is_equity_market(held):
        return SESSION_US_EQUITY
    raw = held.get("info") or {}
    if not keys.session or not isinstance(raw, dict) or keys.session not in raw:
        return None
    if isinstance(raw.get(keys.session), dict):
        return None
    return SESSION_CONTINUOUS


def rfc3339_seconds(raw: Any) -> Optional[float]:
    """Epoch seconds of one RFC3339 timestamp string carrying its offset, and
    None for any other value."""
    from datetime import datetime

    if type(raw) is not str or not raw.strip():
        return None
    try:
        parsed = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    try:
        return parsed.timestamp()
    except (OverflowError, OSError, ValueError):
        return None


def market_session_window(market: Any, keys: MarketRecordKeys) -> Any:
    """The ``sizing.SessionWindow`` one dated contract's ``keys.session`` record publishes, None where ``session_window`` refuses."""
    from ..trading.scrumming.sizing import session_window

    raw = (market or {}).get("info") or {}
    if not keys.session or not isinstance(raw, dict):
        return None
    details = raw.get(keys.session)
    if not isinstance(details, dict):
        return None
    pause = details.get(SESSION_MAINTENANCE_KEY)
    if not isinstance(pause, dict):
        pause = {}
    return session_window(
        rfc3339_seconds(details.get(SESSION_OPEN_KEY)),
        rfc3339_seconds(details.get(SESSION_CLOSE_KEY)),
        rfc3339_seconds(pause.get(MAINTENANCE_START_KEY)),
        rfc3339_seconds(pause.get(MAINTENANCE_END_KEY)),
    )


def market_clearing_venue(market: Any, keys: MarketRecordKeys) -> Optional[str]:
    """The clearing venue one loaded market record publishes at ``keys.clearing_venue``, None where it publishes none."""
    if not keys.clearing_venue:
        return None
    held = record_value((market or {}).get("info"), (keys.clearing_venue,))
    if type(held) is str and held.strip():
        return held.strip()
    return None


def market_view_only(market: Any, keys: MarketRecordKeys) -> Optional[bool]:
    """The venue's own view-only mark at ``keys.view_only``, None where the venue publishes none."""
    if not keys.view_only:
        return None
    held = record_value((market or {}).get("info"), (keys.view_only,))
    return held if type(held) is bool else None


def equity_size_step(market: Any, published_step: Optional[float]) -> Optional[float]:
    """``WHOLE_SHARE_STEP`` where an equity record's ``EQUITY_FRACTIONABLE_FLAG`` reads False, else ``published_step``."""
    raw = (market or {}).get("info") or {}
    detail = raw.get(EQUITY_DETAILS_KEY) if isinstance(raw, dict) else None
    if isinstance(detail, dict) and detail.get(EQUITY_FRACTIONABLE_FLAG) is False:
        return WHOLE_SHARE_STEP
    return published_step


def equity_size_shapes(market: Any) -> tuple:
    """The size shapes one loaded market record permits on a buy and on a sell,
    off ``EQUITY_FLAGS_KEY`` under ``EQUITY_DETAILS_KEY``.

    Two Nones where the record carries no permission set, and two empty
    frozensets where ``EQUITY_TRADABLE_FLAG`` reads False.
    """
    from ..trading.scrumming.sizing import (
        SHAPE_CASH_AMOUNT,
        SHAPE_FRACTIONAL_UNITS,
        SHAPE_WHOLE_UNITS,
    )

    raw = (market or {}).get("info") or {}
    if not isinstance(raw, dict):
        return (None, None)
    detail = raw.get(EQUITY_DETAILS_KEY) or {}
    if not isinstance(detail, dict):
        return (None, None)
    flags = detail.get(EQUITY_FLAGS_KEY)
    if not isinstance(flags, dict):
        return (None, None)
    if flags.get(EQUITY_TRADABLE_FLAG) is False:
        return (frozenset(), frozenset())
    shapes = (SHAPE_WHOLE_UNITS, SHAPE_FRACTIONAL_UNITS, SHAPE_CASH_AMOUNT)
    # Each flag carries only a bool, so any other value is a record this reader
    # does not recognise and names no shape.
    return tuple(
        frozenset(
            shape for flag, shape in zip(side_flags, shapes) if flags.get(flag) is True
        )
        for side_flags in (EQUITY_BUY_FLAGS, EQUITY_SELL_FLAGS)
    )


def stock_size_shapes(market: Any) -> tuple:
    """The size shapes one tokenised equity record permits on a buy and on a
    sell, off ``TRADABILITY_KEY``, ``FRACTIONABLE_KEY`` and
    ``FRACTIONABLE_EXTENDED_KEY``.

    Two Nones for a record carrying no ``TRADABILITY_KEY``, and an empty
    frozenset on a side ``TRADABILITY_KEY`` does not name.
    """
    from ..trading.scrumming.sizing import (
        SHAPE_CASH_AMOUNT,
        SHAPE_FRACTIONAL_UNITS,
        SHAPE_WHOLE_UNITS,
    )

    raw = (market or {}).get("info") or {}
    if not isinstance(raw, dict):
        return (None, None)
    tradability = str(raw.get(TRADABILITY_KEY) or "").strip().upper()
    if not tradability:
        return (None, None)
    counted = {SHAPE_WHOLE_UNITS}
    if raw.get(FRACTIONABLE_KEY) is True or raw.get(FRACTIONABLE_EXTENDED_KEY) is True:
        counted.add(SHAPE_FRACTIONAL_UNITS)
    # A market buy names a notional and a market sell names a quantity, so the
    # cash amount is a buy shape alone.
    buy = frozenset(counted | {SHAPE_CASH_AMOUNT})
    sell = frozenset(counted)
    return (
        buy if tradability in TRADABILITY_BUY else frozenset(),
        sell if tradability in TRADABILITY_SELL else frozenset(),
    )


def quote_contract_size_shapes(market: Any) -> tuple:
    """``SHAPE_CASH_AMOUNT`` on both sides of an ``INVERSE_MARKET_KEY`` record,
    whose size field counts fixed quote-currency amounts.

    Two Nones for every other record.
    """
    from ..trading.scrumming.sizing import SHAPE_CASH_AMOUNT

    if not (market or {}).get(INVERSE_MARKET_KEY):
        return (None, None)
    cash = frozenset({SHAPE_CASH_AMOUNT})
    return (cash, cash)


def size_shapes_published(market: Any) -> tuple:
    """The size shapes one loaded market record publishes per side, reading
    ``equity_size_shapes``, then ``stock_size_shapes``, then
    ``quote_contract_size_shapes``.

    Two Nones where no reader answers, which ``permits_size_shapes`` tells from
    a set naming no shape.
    """
    for reader in (
        equity_size_shapes,
        stock_size_shapes,
        quote_contract_size_shapes,
    ):
        buy, sell = reader(market)
        if buy is not None or sell is not None:
            return (buy, sell)
    return (None, None)


#: The words a market record's own order-type list names a market and a limit order by.
MARKET_ORDER_WORD = "MARKET"
LIMIT_ORDER_WORD = "LIMIT"

#: The two words a market record's own market-order flag reads.
MARKET_ORDERS_ON = "Enabled"
MARKET_ORDERS_OFF = "Disabled"


def market_order_types(market: Any, keys: MarketRecordKeys) -> Optional[str]:
    """The order types one market's own record names under ``keys``, None where it names neither."""
    from ..trading.scrumming.sizing import (
        ORDER_TYPES_LIMIT_ONLY,
        ORDER_TYPES_WITH_MARKET,
    )

    info = (market or {}).get("info")
    named = record_value(info, (keys.order_types,)) if keys.order_types else None
    if isinstance(named, list) and LIMIT_ORDER_WORD in named:
        if MARKET_ORDER_WORD in named:
            return ORDER_TYPES_WITH_MARKET
        return ORDER_TYPES_LIMIT_ONLY
    flag = record_value(info, (keys.market_orders,)) if keys.market_orders else None
    if flag == MARKET_ORDERS_ON:
        return ORDER_TYPES_WITH_MARKET
    if flag == MARKET_ORDERS_OFF:
        return ORDER_TYPES_LIMIT_ONLY
    return None


def venue_leverage_max(exchange_id: str, market: Any) -> Optional[float]:
    """``market_leverage_max``, else the ``VenueOrderForm.leverage_max`` the venue documents for a contract ``market``."""
    published = market_leverage_max(market, market_record_keys(exchange_id))
    if published is not None or not is_contract_market(market):
        return published
    return venue_order_form(exchange_id).leverage_max


def market_rules(
    market: Any,
    precision_mode: int,
    order_types: Optional[str] = None,
    *,
    exchange_id: str,
) -> MarketRules:
    """The ``MarketRules`` one loaded CCXT market record publishes under ``exchange_id``'s keys, ``order_types`` where it names none."""
    keys = market_record_keys(exchange_id)
    limits = (market or {}).get("limits") or {}
    precision = (market or {}).get("precision") or {}
    buy_shapes, sell_shapes = size_shapes_published(market)
    base_amount = venue_order_form(exchange_id).amount_counts_base_units
    return MarketRules(
        order_types=market_order_types(market, keys) or order_types,
        min_amount=limit_to_float((limits.get("amount") or {}).get("min")),
        min_cost=limit_to_float((limits.get("cost") or {}).get("min")),
        amount_increment=equity_size_step(
            market, precision_to_increment(precision.get("amount"), precision_mode)
        ),
        # CCXT maps Coinbase's price_increment, else its quote_increment, here.
        price_increment=precision_to_increment(precision.get("price"), precision_mode),
        quote_increment=quote_step(market, keys),
        contract_size=None if base_amount else contract_units(market),
        leverage_max=venue_leverage_max(exchange_id, market),
        session=market_session(market, keys),
        clearing_venue=market_clearing_venue(market, keys),
        view_only=market_view_only(market, keys),
        buy_size_shapes=buy_shapes,
        sell_size_shapes=sell_shapes,
        # CCXT parses Coinbase's future_product_details.contract_expiry here; a
        # spot record and a perpetual both carry None.
        expiry_ms=limit_to_float((market or {}).get("expiry")),
    )


def futures_asset_type(market: Any) -> str:
    """The venue's own ``futures_asset_type`` label off one loaded market record.

    Empty for a record carrying no ``future_product_details``, which every spot
    and equity product is, and for a record whose ``info`` is not a mapping,
    which bitfinex and gemini both serve.
    """
    raw = (market or {}).get("info") or {}
    if not isinstance(raw, dict):
        return ""
    detail = raw.get(FUTURES_DETAILS_KEY) or {}
    if not isinstance(detail, dict):
        return ""
    return str(detail.get(FUTURES_ASSET_TYPE_KEY) or "").strip().upper()


def futures_asset_types(market: Any) -> frozenset:
    """Every ``futures_asset_type`` label one loaded market record carries.

    ``FUTURES_ASSET_TYPES_KEY`` is read before ``FUTURES_ASSET_TYPE_KEY``, and
    a record carrying no ``FUTURES_DETAILS_KEY`` answers an empty frozenset, as
    does one whose ``info`` is not a mapping.
    """
    raw = (market or {}).get("info") or {}
    if not isinstance(raw, dict):
        return frozenset()
    detail = raw.get(FUTURES_DETAILS_KEY) or {}
    if not isinstance(detail, dict):
        return frozenset()
    listed = detail.get(FUTURES_ASSET_TYPES_KEY)
    if isinstance(listed, (list, tuple, set, frozenset)):
        held = {str(name or "").strip().upper() for name in listed}
        held.discard("")
        if held:
            return frozenset(held)
    single = futures_asset_type(market)
    return frozenset({single}) if single else frozenset()


def is_contract_market(market: Any) -> bool:
    """Whether one loaded market record sets ``CONTRACT_MARKET_KEY`` or carries
    a type ``CONTRACT_MARKET_TYPES`` holds."""
    held = market or {}
    if held.get(CONTRACT_MARKET_KEY):
        return True
    return str(held.get("type") or "").lower() in CONTRACT_MARKET_TYPES


def is_equity_market(market: Any) -> bool:
    """Whether one loaded market record carries the ``EQUITY_MARKET_TYPE`` type."""
    return str((market or {}).get("type") or "").lower() == EQUITY_MARKET_TYPE


def is_stock_market(market: Any, exchange_id: str) -> bool:
    """Whether one record sets ``STOCK_MARKET_KEY`` or carries its venue's ``stock_category`` word."""
    held = market or {}
    if held.get(STOCK_MARKET_KEY) is True:
        return True
    category = market_record_keys(exchange_id).stock_category
    info = held.get("info")
    if not category or not isinstance(info, dict):
        return False
    return str(info.get(category[0])) == category[1]


def is_listed_market(market: Any) -> bool:
    """Whether the venue still lists one loaded market record, False only where
    its own ``LISTED_MARKET_KEY`` reads False.

    ``get_markets`` skips a market this refuses, so a venue naming a delisted
    market keeps it out while a venue publishing no answer — no key, or the
    None ccxt writes where its market parser reads no status — keeps every
    market it lists.
    """
    return (market or {}).get(LISTED_MARKET_KEY, True) is not False


def underlying_code(code: Any) -> str:
    """The ``FIAT_CURRENCY_CODES`` or ``PRECIOUS_METAL_CODES`` code one asset
    code stands for, upper case.

    ``TOKEN_UNDERLYING_CODES`` answers for a tokenised asset, and a code
    neither holds answers an empty string.
    """
    held = str(code or "").strip().upper()
    if held in FIAT_CURRENCY_CODES or held in PRECIOUS_METAL_CODES:
        return held
    return TOKEN_UNDERLYING_CODES.get(held, "")


def redemption_sector(symbol: Any) -> str:
    """Commodities where the symbol's asset leg redeems for a
    ``PRECIOUS_METAL_CODES`` metal by the troy ounce, forex where its asset leg
    and its money leg both redeem for a ``FIAT_CURRENCY_CODES`` currency, and
    empty where neither leg redeems.

    ``underlying_code`` answers each leg's redemption and ``base_currency`` and
    ``quote_currency`` take the legs off the symbol, so ``market_asset_class``
    and a reader holding one recorded row apply this rule to the same symbol.
    """
    from ..trading.ata_spm import CLASS_COMMODITIES, CLASS_FOREX

    base_redemption = underlying_code(base_currency(symbol))
    if base_redemption in PRECIOUS_METAL_CODES:
        return CLASS_COMMODITIES
    if base_redemption and underlying_code(quote_currency(symbol)):
        return CLASS_FOREX
    return ""


def is_option_market(market: Any) -> bool:
    """Whether one loaded market record sets ``OPTION_MARKET_KEY`` or carries
    ``OPTION_MARKET_TYPE``."""
    held = market or {}
    if held.get(OPTION_MARKET_KEY):
        return True
    return str(held.get("type") or "").lower() == OPTION_MARKET_TYPE


def _published_sector(published: Any, market: Any) -> Any:
    """The sector ``published`` names for one market's base code, None where
    ``published`` is None.

    ``market_asset_class`` reads None as the venue publishing no sector list
    and an empty string as that list naming no sector for this base.
    """
    if not isinstance(published, dict):
        return None
    return published.get(str((market or {}).get("base") or "").strip().upper(), "")


def market_asset_class(market: Any, published: Any = None, venue: Any = "") -> str:
    """The asset class ``record_venue`` writes for one loaded market record:
    ``record_class``, which ``contract_class`` files while ``is_contract_market``
    holds."""
    from ..trading.ata_spm import contract_class

    named = record_class(market, published, venue)
    return contract_class(named) if is_contract_market(market) else named


def record_class(market: Any, published: Any = None, venue: Any = "") -> str:
    """The asset class one loaded market record belongs to, read off
    ``futures_asset_types`` first, off ``venue_market_sector`` then
    ``venue_base_sector`` second, off ``published`` third, and off
    ``redemption_sector`` wherever ``published`` names no sector.

    ``_published_asset_sectors`` supplies ``published`` as the sector the
    venue's own asset record names, and ``venue`` names the venue
    ``CITED_VENUE_MARKET_SECTORS`` and ``CITED_VENUE_BASE_SECTORS`` key by.
    """
    from ..trading.ata_spm import (
        CLASS_COMMODITIES,
        CLASS_CRYPTO,
        CLASS_FUTURES_PERPS,
        CLASS_INDICES,
        CLASS_OPTIONS,
        CLASS_STOCKS,
    )
    from ..trading.scrumming.sizing import venue_base_sector, venue_market_sector

    labels = futures_asset_types(market)
    if labels & COMMODITY_FUTURES_ASSET_TYPES:
        return CLASS_COMMODITIES
    if labels & INDEX_FUTURES_ASSET_TYPES:
        return CLASS_INDICES
    if labels & EQUITY_FUTURES_ASSET_TYPES:
        return CLASS_STOCKS
    if is_equity_market(market):
        return CLASS_STOCKS
    if (market or {}).get(STOCK_MARKET_KEY):
        return CLASS_STOCKS
    if is_option_market(market):
        return CLASS_OPTIONS
    named = venue_market_sector(venue, (market or {}).get("symbol"))
    if named:
        return str(named)
    cited = venue_base_sector(venue, (market or {}).get("base"))
    if cited:
        return str(cited)
    if str(published or ""):
        return str(published)
    redeemed = redemption_sector((market or {}).get("symbol"))
    if redeemed:
        return redeemed
    if is_contract_market(market):
        return CLASS_FUTURES_PERPS
    return CLASS_CRYPTO


def asset_info(
    symbol: Any,
    market: Any,
    precision_mode: int,
    order_types: Optional[str] = None,
    *,
    exchange_id: str,
) -> AssetInfo:
    """One ``AssetInfo`` from a loaded CCXT market record.

    ``get_markets`` builds every market it answers through this, so a spot
    pair, a futures contract and an equity product carry one record shape.
    """
    held = market or {}
    return AssetInfo(
        symbol=str(symbol),
        base=held.get("base", ""),
        quote=held.get("quote", ""),
        rules=market_rules(
            held, precision_mode, order_types=order_types, exchange_id=exchange_id
        ),
        maker_fee=float(held.get("maker", 0.001) or 0.001),
        taker_fee=float(held.get("taker", 0.001) or 0.001),
        active=is_listed_market(held),
    )


def record_price(market: Any) -> Optional[float]:
    """The last price the venue's own product record carries under ``info``,
    None where the record carries none or its ``info`` is not a mapping; no
    venue is asked."""
    raw = (market or {}).get("info") or {}
    if not isinstance(raw, dict):
        return None
    parsed = limit_to_float(raw.get("price"))
    if parsed is None or parsed <= 0.0:
        return None
    return parsed


def record_quote_volume(market: Any) -> float:
    """The 24h quote volume one spot record carries under ``QUOTE_VOLUME_KEY``, 0.0 for
    a contract and where it carries none; no venue is asked."""
    raw = (market or {}).get("info")
    if is_contract_market(market) or not isinstance(raw, dict):
        return 0.0
    return row_quote_volume_24h({"quoteVolume": raw.get(QUOTE_VOLUME_KEY)})


def listed_records(table: Any, products: Any) -> dict[str, dict]:
    """Every ``table`` record ``is_listed_market`` holds, plus each ``products``
    record under a symbol those records lack."""
    found = {
        str(symbol): info
        for symbol, info in (table or {}).items()
        if is_listed_market(info)
    }
    for symbol, info in (products or {}).items():
        found.setdefault(str(symbol), info)
    return found


def market_infos(exchange_id: str, instance: Any, records: dict) -> list[AssetInfo]:
    """One ``asset_info`` per record of ``records``, read under ``instance``'s
    ``precisionMode`` and ``declared_order_types``."""
    precision_mode = getattr(instance, "precisionMode", CCXT_DECIMAL_PLACES)
    declared = declared_order_types(instance)
    return [
        asset_info(
            symbol, info, precision_mode, order_types=declared, exchange_id=exchange_id
        )
        for symbol, info in records.items()
    ]


def market_classes(exchange_id: str, records: dict, published: Any) -> dict[str, str]:
    """Each symbol of ``records`` mapped to the class ``market_asset_class`` files
    it under, with ``published`` naming the venue's own asset sectors."""
    return {
        symbol: market_asset_class(
            info, _published_sector(published, info), exchange_id
        )
        for symbol, info in records.items()
    }


def markets_and_classes(
    exchange_id: str, instance: Any, records: dict, published: Any
) -> tuple[list[AssetInfo], dict[str, str]]:
    """``market_infos`` and ``market_classes`` of ``records``, built in one call."""
    return (
        market_infos(exchange_id, instance, records),
        market_classes(exchange_id, records, published),
    )


def _asset_sector_rows(
    exchange_id: str, method: Any, request: Any, rows_key: str = ASSET_SECTOR_ROWS_KEY
) -> Optional[list]:
    """The rows one asset-sector call serves, taking the response itself where
    it is a list, ``rows_key`` where it is a mapping, and that key under
    ``ASSET_SECTOR_PAYLOAD_KEY`` where the mapping wraps its payload.

    None where the call raised or served none of the three shapes, which
    ``_published_asset_sectors`` reads as the venue publishing no record.
    """
    try:
        served = method(request) if request else method()
    except Exception as exc:
        logger.warning(
            "%s served no asset sector list for %s: %s",
            exchange_id,
            request or "no request",
            exc,
        )
        return None
    if isinstance(served, dict):
        held = served.get(rows_key)
        if held is None:
            held = served.get(ASSET_SECTOR_PAYLOAD_KEY)
        served = held
    if isinstance(served, dict):
        served = served.get(rows_key)
    if not isinstance(served, list):
        logger.warning(
            "%s served an asset sector list of %s, so no sector is read",
            exchange_id,
            type(served).__name__,
        )
        return None
    return served


def _read_asset_sector_rows(
    rows: Any, record: AssetSectorRecord, found: dict[str, str]
) -> None:
    """Each row's own sector written into ``found`` under its asset code,
    leaving a code a previous row already named untouched.

    A venue naming one code over several product types therefore answers the
    first sector it published for it, which ``record.requests`` orders.
    """
    from ..trading.ata_spm import asset_class_named

    for row in rows:
        if not isinstance(row, dict):
            continue
        published_code = str(row.get(record.code_key) or "")
        if record.code_leg:
            published_code = published_code.split(record.code_leg)[0]
        code = published_code.strip().upper()
        if not code or found.get(code):
            continue
        named = row.get(record.sector_key)
        listed = named if isinstance(named, (list, tuple)) else [named]
        found[code] = ""
        for one in listed:
            word = record.words.get(str(one), str(one or ""))
            held = asset_class_named(word)
            if held:
                found[code] = held
                break


def _published_asset_sectors(
    exchange_id: str, instance: Any
) -> Optional[dict[str, str]]:
    """Every asset code ``exchange_id`` publishes a sector for through
    ``instance``, mapped onto the platform's own class name, and None where the
    venue publishes none.

    ``VENUE_ASSET_SECTOR_RECORDS`` names one record per endpoint, read in the
    order given, so an earlier record's non-empty sector for a code stands.
    """
    records = VENUE_ASSET_SECTOR_RECORDS.get(exchange_id) or ()
    if not records:
        return None
    found: dict[str, str] = {}
    served = 0
    for record in records:
        method = getattr(instance, record.method, None)
        if not callable(method):
            return None
        for request in record.requests or ({},):
            rows = _asset_sector_rows(exchange_id, method, request, record.rows_key)
            if rows is None:
                return None
            served += len(rows)
            _read_asset_sector_rows(rows, record, found)
    logger.info(
        "%s published a sector for %d of its %d asset codes, over %d rows",
        exchange_id,
        sum(1 for one in found.values() if one),
        len(found),
        served,
    )
    return found


def fetch_market_table(instance: Any) -> dict:
    """Every market record ``instance`` loads from its venue, read afresh."""
    return instance.load_markets(True) or {}


def fetch_asset_sectors(exchange_id: str, instance: Any) -> Optional[dict[str, str]]:
    """``_published_asset_sectors`` of ``instance``, under a name
    ``READ_CALL_PREFIX`` opens."""
    return _published_asset_sectors(exchange_id, instance)


def products_call(exchange_id: str, instance: Any) -> tuple[Any, Any]:
    """The ``VENUE_PRODUCTS_METHOD`` method of ``instance`` and its spot parser, ``ValueError`` where either is absent."""
    method_name = VENUE_PRODUCTS_METHOD.get(exchange_id, "")
    method = getattr(instance, method_name, None) if method_name else None
    parse = getattr(instance, "parse_spot_market", None)
    if not callable(method) or not callable(parse):
        raise ValueError(f"{exchange_id} names no products method with a spot parser")
    return method, parse


def parsed_products(parse: Any, rows: Any) -> list[dict]:
    """Each of ``rows`` read by the spot parser ``parse``, keeping every record that names a symbol."""
    found: list[dict] = []
    for row in rows or []:
        record = parse(row, {})
        if str((record or {}).get("symbol") or ""):
            found.append(record)
    return found


def fetch_product_page(
    exchange_id: str, instance: Any, product_type: str, cursor: str = ""
) -> tuple[list[dict], str]:
    """One ``product_type`` page at ``cursor``: its parsed records and the next cursor, empty after the last page."""
    method, parse = products_call(exchange_id, instance)
    asked: dict[str, Any] = {"product_type": product_type, "limit": PRODUCTS_PAGE_LIMIT}
    if cursor:
        asked[PRODUCTS_CURSOR_KEY] = cursor
    body = method(asked) or {}
    records = parsed_products(parse, body.get(PRODUCTS_KEY))
    paging = body.get(PRODUCTS_PAGING_KEY) or {}
    following = ""
    if paging.get(PRODUCTS_HAS_NEXT_KEY):
        following = str(paging.get(PRODUCTS_NEXT_CURSOR_KEY) or "")
    logger.info(
        "%s served %d %s products, %d active",
        exchange_id,
        len(records),
        product_type,
        sum(1 for record in records if is_listed_market(record)),
    )
    return records, following


def product_ids_query(exchange_id: str, product_type: str, ids: list[str]) -> dict:
    """The products call query asking ``ids`` of ``product_type`` under the ``NAMED_TICKERS`` id key."""
    named = NAMED_TICKERS[exchange_id]
    return {
        "product_type": product_type,
        "limit": PRODUCTS_PAGE_LIMIT,
        **named.params(list(ids)),
    }


def product_id_batches(
    exchange_id: str, product_type: str, ids: list[str]
) -> list[list[str]]:
    """``ids`` cut into runs whose products call keeps its address within ``REQUEST_URI_OCTETS``, one id a run at least."""
    named = NAMED_TICKERS[exchange_id]
    bare = urlencode(product_ids_query(exchange_id, product_type, []), doseq=True)
    room = REQUEST_URI_OCTETS - len(f"{named.address}?{bare}")
    batches: list[list[str]] = []
    used = room
    for one in ids:
        cost = len("&" + urlencode({named.ids_param: one}))
        if batches and used + cost <= room:
            batches[-1].append(one)
            used += cost
        else:
            batches.append([one])
            used = cost
    return batches


def fetch_products_by_id(
    exchange_id: str, instance: Any, product_type: str, ids: list[str]
) -> list[dict]:
    """The parsed ``product_type`` records the venue answers for the product ``ids``."""
    method, parse = products_call(exchange_id, instance)
    body = method(product_ids_query(exchange_id, product_type, ids)) or {}
    return parsed_products(parse, body.get(PRODUCTS_KEY))


def product_record_id(record: Any) -> str:
    """The venue's own product id one parsed record carries under ``PRODUCT_ID_KEY``."""
    return str((record or {}).get(PRODUCT_ID_KEY) or "")


@dataclass(frozen=True)
class VenueMarkets:
    """One venue's markets, their classes, each paged product's list and id, and whether every call answered."""

    markets: list[AssetInfo]
    classes: dict[str, str]
    product_ids: dict[str, tuple[str, str]]
    complete: bool


async def venue_markets(
    exchange_id: str,
    instance: Any,
    step: Callable[..., Awaitable[Any]],
    known: Mapping[str, list[str]] = MappingProxyType({}),
) -> VenueMarkets:
    """Every market ``instance`` lists for ``exchange_id``, each call through ``step``, each paged list through ``read_list``."""
    from .market_rules_store import row_key
    from .product_pages import read_list

    table = await step(fetch_market_table, instance)
    published = await step(fetch_asset_sectors, exchange_id, instance)
    products: dict[str, dict] = {}
    listed: dict[str, tuple[str, str]] = {}
    complete = True
    for product_type in sorted(
        set((VENUE_CLASS_PRODUCT_TYPES.get(exchange_id) or {}).values())
    ):

        async def ask_page(cursor: str, product_type: str = product_type) -> Any:
            return await step(
                fetch_product_page, exchange_id, instance, product_type, cursor
            )

        async def ask_ids(ids: list[str], product_type: str = product_type) -> Any:
            return await step(
                fetch_products_by_id, exchange_id, instance, product_type, ids
            )

        read = await read_list(
            f"market record: {exchange_id} {product_type}",
            ask_page,
            product_record_id,
            known.get(product_type, ()),
            ask_ids,
            functools.partial(product_id_batches, exchange_id, product_type),
            PRODUCTS_PAGES_MAX,
            PRODUCTS_WALKS_MAX,
            is_listed_market,
        )
        complete = complete and read.complete
        for named, record in read.products.items():
            symbol = str(record.get("symbol") or "")
            if is_listed_market(record) and symbol not in products:
                products[symbol] = record
                listed[symbol] = (product_type, named)
    stock_records = await step(fetch_stock_markets, exchange_id, instance)
    records = listed_records(table, products)
    for record in stock_records:
        if is_listed_market(record):
            records.setdefault(str(record["symbol"]), record)
    held: dict[str, tuple[str, str]] = {}
    for symbol, record in products.items():
        standing = records[symbol]
        if standing is record:
            held[symbol] = listed[symbol]
            continue
        product_class = market_asset_class(
            record, _published_sector(published, record), exchange_id
        )
        if product_class != market_asset_class(
            standing, _published_sector(published, standing), exchange_id
        ):
            records[row_key(symbol, product_class)] = record
            held[row_key(symbol, product_class)] = listed[symbol]
    markets, classes = await asyncio.to_thread(
        markets_and_classes, exchange_id, instance, records, published
    )
    return VenueMarkets(markets, classes, held, complete)


def ohlcv_data_usage() -> str:
    """The Data usage line a candle fetch writes, naming every voter
    ``DEFAULT_WEIGHTS`` declares."""
    voters = ", ".join(DEFAULT_WEIGHTS)
    return f"Fed into {len(DEFAULT_WEIGHTS)}-indicator TA engine ({voters}) for voting"


#: The one icon address this connector answers, keyed on the ticker alone. A
#: CoinGecko address needs a per-coin image id, which no connector holds, so
#: none is built here.
_LOGO_FALLBACK = "https://www.cryptocompare.com/media/img/cc_icons/{symbol}.png"


def _with_retry(max_retries: int = 3, base_delay: float = 1.0):
    """Ask a call again where ``answer_can_change`` reads its refusal, ``base_delay * 2 **
    attempt`` seconds later, every attempt inside one ``READ_TURN_WAIT_SEC`` and each
    retry under ``asked_again``."""

    def decorator(method):
        @functools.wraps(method)
        async def in_one_turn(self, *args, **kwargs):
            from .api_logger import asked_again

            refused: list[BaseException] = []

            async def attempt() -> Any:
                if not refused:
                    return await method(self, *args, **kwargs)
                with asked_again(refused[-1]):
                    return await method(self, *args, **kwargs)

            def note(
                exc: BaseException, attempt_index: int, will_retry: bool, delay: float
            ) -> None:
                refused.append(exc)
                if will_retry:
                    logger.warning(
                        "%s on %s (attempt %d/%d), asked again in %.1fs",
                        type(exc).__name__,
                        method.__name__,
                        attempt_index + 1,
                        max_retries,
                        delay,
                    )

            ends_at = time.monotonic() + READ_TURN_WAIT_SEC
            token = _READ_TURN.set((asyncio.current_task(), ends_at))
            try:
                return await retry_async(
                    attempt,
                    attempts=max_retries,
                    delay_for=exponential_delay(base_delay),
                    is_retryable=answer_can_change,
                    on_failure=note,
                )
            finally:
                _READ_TURN.reset(token)

        return in_one_turn

    return decorator


class CCXTConnector(ExchangeInterface):
    """Exchange connector for live trading on ``ccxt.async_support``.

    Usage::

        conn = CCXTConnector("coinbase")
        await conn.connect(api_key="...", api_secret="...")
        ticker = await conn.get_ticker("BTC/USD")
        await conn.disconnect()
    """

    def __init__(self, exchange_id: str) -> None:
        if exchange_id not in SUPPORTED_EXCHANGES:
            raise ValueError(
                f"Unsupported exchange '{exchange_id}'. "
                f"Supported: {list(SUPPORTED_EXCHANGES.keys())}"
            )
        self._exchange_id = exchange_id
        self._ccxt_id = SUPPORTED_EXCHANGES[exchange_id]
        self._ccxt: Any = None  # ccxt.async_support exchange instance
        self._ccxt_sync: Any = None  # ccxt (sync) exchange instance
        self._connected = False
        from .base import SharedCall

        self._markets_cache: list[AssetInfo] | None = None
        self._sector_records: dict[str, dict] = {}
        self._spot_positions_cache: tuple[float, dict] | None = None
        self._portfolio_ids: list[str] | None = None
        self._open_orders_call = SharedCall()
        self._last_request_time: float = 0.0
        self._min_request_interval: float = 0.1

        # fetch_ticker serves no volume on coinbase; get_all_tickers fills this.
        self._quote_volumes: dict[str, float] = {}
        # time.monotonic() at the last read of every market.
        self._every_ticker_at: float = time.monotonic()
        # The last answer that held every market, read at 0.0 before one.
        self._every_ticker_answer = TickerRows({}, ReadMoment(0.0))
        # time.monotonic() up to which a read of every market can still land.
        self._every_ticker_until: float = 0.0

        # When the newest run of each run_timed_as label began, and its seconds.
        self._latest_runs: dict[str, tuple[float, float]] = {}

        self._scan_symbols: set[str] = set()
        self._history_analyses: dict = {}
        self._on_history_ready: Optional[HistoryCallback] = None

        # One worker serialises every sync CCXT call on this connector.
        self._worker_runs = WorkerRuns()
        self._sync_worker: Optional[SyncWorker] = SyncWorker(
            exchange_id, self._worker_runs
        )
        # Every call whose caller still waits, in the order it was queued.
        self._sync_calls: list[SyncCall] = []
        self._leaked_worker_fault = ThrottledFault(
            f"the {exchange_id} call path and its one worker thread",
            f"Every price, balance and candle from {exchange_id} had stopped "
            f"updating. A fresh worker is in place and the abandoned call is "
            f"not sent again.",
        )
        # Deepest the queue has been, and every call the cap has refused.
        self._sync_queue_depth_peak: int = 0
        self._sync_queue_refusals: int = 0
        self._sync_queue_refusals_by_call: Counter[str] = Counter()
        # The one task await_bulk_read_slot admitted, until its call finishes.
        self._bulk_read_admitted: Optional[asyncio.Task] = None
        # Set once this connector has recorded the venue as validated, so a
        # steady stream of balance fetches reads the store no further.
        self._venue_answer_noted: bool = False
        # The ContractMargin each contract symbol last took through its venue's calls.
        self._contract_margins: dict[str, ContractMargin] = {}
        # Held across each change to _sync_worker and _sync_calls, on any thread.
        self._sync_executor_lock = threading.Lock()
        # Serialises history scans; add_scan_symbol spawns one thread per symbol.
        self._history_scan_lock = threading.Lock()
        # Held only across a history lock replacement, so two waiters that time
        # out together cannot both start a scan.
        self._history_lock_swap = threading.Lock()
        # When the holding scan last landed a symbol. `_history_scan_stalled_s`
        # reads it; a waiter past its budget treats a stale one as blocked.
        self._history_scan_progress_at: float = 0.0
        self._history_scan_fault = ThrottledFault(
            f"the {exchange_id} trade history scan",
            f"Trade history for {exchange_id} had stopped updating. The "
            f"blocked scan keeps its own turn and is not driven again.",
        )

    @property
    def _sync_queue_depth(self) -> int:
        """Running and queued ``SyncCall.counted`` calls whose callers wait."""
        with self._sync_executor_lock:
            return sum(
                call.counted and not call.job.done() for call in self._sync_calls
            )

    @property
    def exchange_id(self) -> str:
        return self._exchange_id

    @property
    def display_name(self) -> str:
        return self._exchange_id.capitalize()

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def connect(
        self, api_key: str, api_secret: str, passphrase: str = ""
    ) -> None:
        """Run ``sync_connect`` on the single worker, off the caller's thread, inside
        ``CONNECT_LIMIT_SEC`` and outside ``_sync_queue_depth``, in a copy of the
        caller's context so its log lines carry the caller's ``asked_because``."""
        from contextvars import copy_context

        call = SyncCall(
            "connect",
            functools.partial(
                copy_context().run, self.sync_connect, api_key, api_secret, passphrase
            ),
            turn_wait_sec=math.inf,
            limit_sec=CONNECT_LIMIT_SEC,
            counted=False,
        )
        self._queue_sync_call(call)
        await self._sync_call_answer(call)

    def sync_connect(
        self,
        api_key: str,
        api_secret: str,
        passphrase: Optional[str] = None,
    ) -> None:
        """Connect with synchronous CCXT, which uses requests rather than aiohttp."""
        try:
            import ccxt as ccxt_sync
        except ImportError:
            raise ImportError(
                "The 'ccxt' package is required. Install via: "
                "pip install ccxt --break-system-packages"
            )

        exchange_class = resolve_ccxt_class(ccxt_sync, self._ccxt_id)
        if exchange_class is None:
            raise ValueError(f"CCXT does not have class '{self._ccxt_id}'")

        config = {
            "apiKey": api_key,
            "secret": api_secret,
            "enableRateLimit": True,
            "timeout": CCXT_REQUEST_TIMEOUT_MS,
            "options": {"defaultType": "spot"},
        }

        _log = get_api_log()

        # --- Coinbase CDP key PEM newline fix ---
        # A secret stored before the dialog converted on the way in still
        # arrives escaped, so this repeats the conversion and changes nothing
        # when the stored secret already carries real newlines.
        if pem_secret_exchange(self._exchange_id) and api_secret:
            api_secret = unescape_pem_newlines(api_secret)
            config["secret"] = api_secret

            is_cdp = api_key.startswith("organizations/")
            # Log the last four characters only, never the key prefix.
            _key_tail = api_key[-4:] if len(api_key) >= 4 else "****"
            _log.record(
                exchange=self._exchange_id,
                action="KEY_TYPE_DETECTED",
                reason=f"{'CDP (JWT/ECDSA)' if is_cdp else 'Legacy (HMAC)'} API key format",
                result=f"Key ...{_key_tail} (prefix redacted per TD-013)",
                level="info",
                data_usage="CDP keys use JWT auth with EC signing. Legacy keys use HMAC-SHA256.",
            )

        exch_opts = EXCHANGE_OPTIONS.get(self._exchange_id)
        if exch_opts:
            config["options"].update(exch_opts)

        hostname = VENUE_HOSTNAMES.get(venue_record_key(self._exchange_id))
        if hostname:
            config["hostname"] = hostname

        if self._exchange_id in PASSPHRASE_EXCHANGES:
            if not passphrase:
                raise ValueError(
                    f"{self.display_name} requires an API passphrase. "
                    f"This is set when you create the API key on the exchange."
                )
            config["password"] = passphrase

        if self._exchange_id in US_RESTRICTED_EXCHANGES:
            _log.record(
                exchange=self._exchange_id,
                action="US_RESTRICTION_WARNING",
                reason=f"{self.display_name}: {restriction_note(self._exchange_id)}",
                result="Proceeding with connection attempt. A 403 or Forbidden from "
                "the venue confirms it. This reading was taken on "
                f"{VENUE_MEASUREMENT_DATE}, quotes no page the venue publishes, and "
                "the venue's own answer decides.",
                level="warning",
                data_usage="Check exchange terms of service for your region.",
            )

        from .api_logger import why_now

        preflight_url = PREFLIGHT_URLS.get(self._exchange_id)
        if preflight_url:
            _log.record(
                exchange=self._exchange_id,
                action="PREFLIGHT_CHECK",
                reason=why_now(f"Test connectivity to {preflight_url}"),
                result="Checking...",
                level="info",
                data_usage="Direct HTTP request to verify endpoint is reachable",
            )
            import ssl as _ssl

            try:
                ssl_ctx = _ssl.create_default_context()
                try:
                    import certifi

                    ssl_ctx = _ssl.create_default_context(cafile=certifi.where())
                except ImportError:
                    pass
                req = SafeRequest(preflight_url)
                req.add_header("User-Agent", "Acervator/1.8")
                req.add_header("Accept", "application/json")
                start = time.monotonic()
                with safe_urlopen(req, timeout=15, context=ssl_ctx) as resp:
                    elapsed = (time.monotonic() - start) * 1000
                    _log.record(
                        exchange=self._exchange_id,
                        action="PREFLIGHT_OK",
                        reason=f"HTTP {resp.status} from {preflight_url}",
                        result=f"Endpoint reachable ({elapsed:.0f}ms)",
                        elapsed_ms=elapsed,
                        level="success",
                        data_usage="Pre-flight passed. Proceeding with CCXT.",
                    )
            except Exception as pf_exc:
                _log.record(
                    exchange=self._exchange_id,
                    action="PREFLIGHT_FAILED",
                    reason=f"Cannot reach {preflight_url}",
                    result=f"{type(pf_exc).__name__}: {pf_exc}",
                    level="error",
                    data_usage="Network/SSL issue. Check firewall and internet connection.",
                )
                # Classified here because this exit never reaches the
                # load-markets path below.
                self._note_venue_refusal(pf_exc)
                raise ConnectionError(
                    f"Cannot reach {self._exchange_id} API. "
                    f"Pre-flight check failed: {type(pf_exc).__name__}: {pf_exc} | "
                    f"URL: {preflight_url}"
                )

        _log.record(
            exchange=self._exchange_id,
            action="CONNECTING",
            reason=why_now(f"Load the {self.display_name} markets"),
            endpoint="load_markets",
            params={"exchange": self._exchange_id},
            result="Connecting...",
            level="info",
            data_usage="Sync CCXT (requests library, not aiohttp)",
        )

        sync_exchange = exchange_class(config)
        apply_candle_words(self._exchange_id, sync_exchange)

        # Disable fetchCurrencies for exchanges with deprecated endpoints
        if self._exchange_id in DISABLE_FETCH_CURRENCIES:
            sync_exchange.has["fetchCurrencies"] = False

        attempt_count = 0

        def _load_markets_once() -> None:
            nonlocal attempt_count
            attempt_count += 1
            start = time.monotonic()
            sync_exchange.load_markets()
            elapsed = (time.monotonic() - start) * 1000
            market_count = len(sync_exchange.markets) if sync_exchange.markets else 0
            self._connected = True
            reads_hold_at_post(sync_exchange)
            self._ccxt_sync = sync_exchange

            # Prepare async exchange for trading loop (shares loaded markets)
            try:
                import ccxt.async_support as ccxt_async

                async_class = resolve_ccxt_class(ccxt_async, self._ccxt_id)
                if async_class is None:
                    raise RuntimeError(f"CCXT async has no class for '{self._ccxt_id}'")
                self._ccxt = async_class(config)
                apply_candle_words(self._exchange_id, self._ccxt)
                if self._exchange_id in DISABLE_FETCH_CURRENCIES:
                    self._ccxt.has["fetchCurrencies"] = False
                self._ccxt.markets = sync_exchange.markets
                self._ccxt.markets_by_id = sync_exchange.markets_by_id
                self._ccxt.currencies = sync_exchange.currencies
                self._ccxt.symbols = sync_exchange.symbols
            except Exception:  # Fall back to the sync exchange when async fails
                self._ccxt = sync_exchange

            _log.record(
                exchange=self._exchange_id,
                action="CONNECTED",
                reason="Markets loaded successfully",
                endpoint="load_markets",
                params={"attempt": attempt_count},
                result=f"Connected to {self.display_name}. {market_count} trading pairs.",
                elapsed_ms=elapsed,
                level="success",
                data_usage="Market metadata cached for trading.",
            )
            logger.info("Connected to %s (%d markets)", self.display_name, market_count)

            # Background thread so the scan never delays startup.
            import threading

            threading.Thread(
                target=self._scan_trade_history,
                kwargs={
                    "because": f"{self.display_name} connected, and fills made "
                    "while this connector was closed are unread"
                },
                daemon=True,
                name="trade-historian",
            ).start()

        def _note_load_failure(
            exc: BaseException, attempt: int, will_retry: bool, delay: float
        ) -> None:
            failed = type(exc).__name__
            if will_retry:
                next_step = (
                    f"asked again in {delay:.0f}s: a later attempt can clear {failed}"
                )
            elif answer_can_change(exc):
                next_step = "all attempts exhausted"
            else:
                next_step = f"not asked again: the venue answers this request with {failed} each time"
            _log.record(
                exchange=self._exchange_id,
                action="CONNECT_RETRY",
                reason=f"Attempt {attempt + 1}/{CONNECT_ATTEMPTS} failed; {next_step}",
                endpoint="load_markets",
                params={"attempt": attempt + 1},
                result=self._format_exchange_error(exc, self._exchange_id),
                level="warning" if will_retry else "error",
            )

        try:
            retry_sync(
                _load_markets_once,
                attempts=CONNECT_ATTEMPTS,
                delay_for=linear_delay(CONNECT_BACKOFF_STEP_S),
                is_retryable=answer_can_change,
                on_failure=_note_load_failure,
            )
        except Exception as exc:
            # Classified here because the wrap below drops the ccxt type.
            self._note_venue_refusal(exc)
            # `from None` keeps the traceback single-frame.
            raise ConnectionError(
                self._format_exchange_error(exc, self._exchange_id)
            ) from None

    def _note_venue_refusal(self, exc: BaseException) -> str:
        """Record one refusal of this connector's venue and name its class."""
        kind = note_venue_refusal(self._exchange_id, exc)
        if kind in (VENUE_LOST, VENUE_CREDENTIAL_REJECTED):
            self._venue_answer_noted = False
        return kind

    def _note_venue_answer(self) -> None:
        """Record that this connector's venue answered an authenticated call."""
        if self._venue_answer_noted:
            return
        note_venue_answered(self._exchange_id)
        self._venue_answer_noted = True

    async def await_bulk_read_slot(
        self, budget_sec: float = BULK_READ_WAIT_BUDGET_SEC
    ) -> float:
        """Yield until the call queue has room for a bulk read, then answer seconds waited.

        A bulk read awaits this before each of its venue calls, so a 39-symbol
        History refresh cannot hold the connector's single worker against the
        balance, ticker, portfolio and OHLCV calls that share
        ``SYNC_QUEUE_CAP``. One bulk read holds admission at a time and the
        depth it waits on is ``BULK_READ_ADMIT_DEPTH``, so 39 bots walking at
        once add one call to the queue rather than 39. Past ``budget_sec`` it
        submits regardless and takes the queue cap's own answer.
        """
        asking = asyncio.current_task()
        start = time.monotonic()
        while True:
            held = self._bulk_read_admitted
            free = held is None or held.done() or held is asking
            if free and self._sync_queue_depth <= BULK_READ_ADMIT_DEPTH:
                break
            if time.monotonic() - start >= budget_sec:
                break
            await asyncio.sleep(BULK_READ_WAIT_SLICE_SEC)
        if asking is not None:
            self._bulk_read_admitted = asking
        return time.monotonic() - start

    def sync_queue_load(self) -> dict:
        """This connector's queue depth, its peak, and every call the cap refused.

        ``APILoadMonitor.sample`` reads it so a refused call is counted where a
        refusal never reaches the API log and so reads as idleness.
        """
        return {
            "workers": SYNC_CALL_CONCURRENCY,
            "cap": SYNC_QUEUE_CAP,
            "depth": self._sync_queue_depth,
            "depth_peak": self._sync_queue_depth_peak,
            "refusals": self._sync_queue_refusals,
            "refusals_by_call": dict(self._sync_queue_refusals_by_call),
        }

    def worker_runs(self, window_s: float) -> list[dict[str, float]]:
        """Each call this connector's workers ran inside the last ``window_s``, as
        ``WorkerRuns.in_window`` answers it; ``APILoadMonitor.sample`` reads it."""
        return self._worker_runs.in_window(window_s)

    def latest_run(self, label: str) -> tuple[float, float]:
        """When the newest ended run inside ``run_timed_as`` of ``label`` began on the
        worker, and its seconds."""
        return self._latest_runs.get(label, (0.0, 0.0))

    def _run_timed(self, fn):
        """``fn``, inside ``run_timed_as`` with each run noted in ``_latest_runs``."""
        label = _RUN_LABEL.get()
        if not label:
            return fn

        @functools.wraps(fn)
        def run(*args, **kwargs):
            began = time.monotonic()
            try:
                return fn(*args, **kwargs)
            finally:
                if began >= self.latest_run(label)[0]:
                    self._latest_runs[label] = (began, time.monotonic() - began)

        return run

    def _release_bulk_read_slot(self) -> None:
        """Clear ``_bulk_read_admitted`` when this task is the one holding it."""
        held = self._bulk_read_admitted
        if held is not None and held is asyncio.current_task():
            self._bulk_read_admitted = None

    def _replace_stuck_worker(self, worker: Optional[SyncWorker]) -> None:
        """Put a fresh worker in place of one ``stuck_call`` names, each queued call on
        it with every ``goes_first`` call ahead and each class in order, or ``dropped``
        with no fresh worker; a call ``Future.cancel`` finds started stays where it
        runs."""
        with self._sync_executor_lock:
            stuck = worker.stuck_call() if worker is not None else None
            if worker is None or stuck is None:
                return
            if stuck.timing.released_at <= 0.0:
                stuck.timing.released_at = time.monotonic()
            fresh = None
            if worker is self._sync_worker:
                fresh = self._sync_worker = SyncWorker(
                    self._exchange_id, self._worker_runs
                )
            for call in sorted(self._sync_calls, key=lambda held: not held.goes_first):
                if call.worker is not worker or not call.job.cancel():
                    continue
                if fresh is not None:
                    fresh.take(call)
                else:
                    call.dropped = True
        worker.pool.shutdown(wait=False, cancel_futures=True)
        if fresh is not None:
            self._leaked_worker_fault.note_cleared(
                f"{stuck.name} on {self._exchange_id}",
                max(0.0, time.monotonic() - stuck.timing.started_at),
            )

    def _queue_sync_call(self, call: SyncCall) -> None:
        """Queue ``call`` on the worker, past any stuck one, or raise ``ConnectorClosed``
        once ``disconnect`` or ``release`` has taken the worker."""
        self._replace_stuck_worker(self._sync_worker)
        with self._sync_executor_lock:
            worker = self._sync_worker
            if worker is None:
                raise ConnectorClosed(
                    f"CCXTConnector({self._exchange_id}) has been disconnected; "
                    f"cannot submit new sync calls."
                )
            worker.take(call)
            live = [held for held in self._sync_calls if not held.job.done()]
            self._sync_calls = [*live, call]

    def _withdraw_sync_call(self, call: SyncCall) -> bool:
        """Cancel ``call`` where it has not started, and answer whether it never will."""
        with self._sync_executor_lock:
            unsent = call.job.cancel()
            if unsent and call in self._sync_calls:
                self._sync_calls.remove(call)
        return unsent

    def _sync_call_watch_sec(self, call: SyncCall) -> float:
        """Seconds until ``call`` needs another look, at most ``SYNC_CALL_TIMEOUT_SEC``,
        or the ``TimeoutError`` of a run past ``limit_sec`` or a turn that never came.
        """
        self._replace_stuck_worker(call.worker)
        if call.timing.worker_held:
            left = call.run_left_sec()
            if left > 0.0:
                return min(left, SYNC_CALL_TIMEOUT_SEC)
            logger.warning(
                "sync CCXT call exceeded the outer wait (%ss from its start) for %s on "
                "%s; ccxt's own %sms timeout did not return, so the worker thread is "
                "left behind",
                call.limit_sec,
                call.name,
                self._exchange_id,
                CCXT_REQUEST_TIMEOUT_MS,
            )
            raise asyncio.TimeoutError(
                f"{call.name} on {self._exchange_id} gave no answer in "
                f"{call.limit_sec:g}s"
            )
        left = call.turn_left_sec()
        if call.timing.started_at > 0.0:
            return SYNC_CALL_TIMEOUT_SEC
        if left <= 0.0 and self._withdraw_sync_call(call):
            logger.warning(
                "sync CCXT call exceeded the outer wait (%ss) for %s on %s while "
                "still queued behind another call; it never reached the venue",
                call.turn_wait_sec,
                call.name,
                self._exchange_id,
            )
            raise call.missed_turn(self._exchange_id)
        ahead = call.worker.running if call.worker is not None else None
        if ahead is not None:
            left = min(left, ahead.run_left_sec())
        return max(0.0, min(left, SYNC_CALL_TIMEOUT_SEC))

    async def _sync_call_answer(self, call: SyncCall) -> Any:
        """What ``call`` returns, from whichever worker ran it, or the ``TimeoutError`` of
        ``_sync_call_watch_sec`` or of a ``dropped`` call."""
        job = call.job
        answer = asyncio.wrap_future(job)
        try:
            while True:
                if not answer.done():
                    await asyncio.wait(
                        {answer}, timeout=self._sync_call_watch_sec(call)
                    )
                elif not answer.cancelled():
                    return answer.result()
                else:
                    with self._sync_executor_lock:
                        moved = call.job is not job
                    if not moved:
                        raise asyncio.TimeoutError(
                            f"{call.name} on {self._exchange_id} was dropped with the "
                            f"queue of a wedged worker; it never reached the venue"
                        )
                    job = call.job
                    answer = asyncio.wrap_future(job)
        finally:
            with self._sync_executor_lock:
                call.job.cancel()
                if call in self._sync_calls:
                    self._sync_calls.remove(call)
            answer.cancel()

    async def _call_sync(self, fn, *args, **kwargs):
        """Run one sync CCXT call on the single worker and answer its result.

        ``_call_sync_timed`` carries the same contract and also answers how long
        the call waited for the worker.
        """
        result, _timing = await self._call_sync_timed(fn, *args, **kwargs)
        return result

    async def _call_sync_timed(self, fn, *args, **kwargs):
        """Run one sync CCXT call and answer ``(result, SyncCallTiming)``.

        ``SyncCallTiming.served_ms`` is the venue's own answer, timed on the worker
        thread around ``fn`` alone, and ``queued_ms`` is the wait for that worker.

        Raises:
            CCXTQueueFullError: queue depth is at ``SYNC_QUEUE_CAP`` and the call is
                ``SyncCall.counted``.
            TimeoutError: ``fn`` ran past ``SYNC_CALL_TIMEOUT_SEC``, its turn never came
                inside ``SyncCall.turn_wait_sec``, or it was ``SyncCall.dropped``.
            asyncio.CancelledError: this awaiter itself was cancelled; a queued call
                never starts, and a started one keeps its worker up to its limit.
            Any CCXT exception: propagated unchanged.
        """
        call_name = getattr(fn, "__name__", repr(fn))
        call = SyncCall.to_venue(call_name, fn, args, kwargs)
        if call.counted and self._sync_queue_depth >= SYNC_QUEUE_CAP:
            self._release_bulk_read_slot()
            self._sync_queue_refusals += 1
            self._sync_queue_refusals_by_call[call_name] += 1
            raise CCXTQueueFullError(
                f"CCXT call queue at capacity ({self._sync_queue_depth}/"
                f"{SYNC_QUEUE_CAP}) for {self._exchange_id}; "
                f"{SYNC_CALL_CONCURRENCY} worker serves this connector, so the "
                f"queue is the platform's own backlog and not a venue refusal. "
                f"Call: {call_name}"
            )

        try:
            self._queue_sync_call(call)
        except RuntimeError:
            self._release_bulk_read_slot()
            raise

        self._sync_queue_depth_peak = max(
            self._sync_queue_depth_peak, self._sync_queue_depth
        )
        try:
            result = await self._sync_call_answer(call)
            if not _CALLER_RECORDS.get():
                self._record_call(call, args, None)
            return result, call.timing
        except Exception as refused:
            if not call.dropped:
                self._note_venue_refusal(refused)
                self._record_call(call, args, refused)
            raise
        finally:
            self._release_bulk_read_slot()

    def _record_call(
        self, call: SyncCall, args: tuple, failure: Optional[BaseException]
    ) -> None:
        """One API log line for ``call`` made with ``args``, its reason ``why_now`` writes
        and its error ``failure`` where one is held; a ``SEND_CALL_PREFIX`` call writes none.
        """
        from .api_logger import why_now

        if call.name.startswith(SEND_CALL_PREFIX):
            return
        named = [one for one in args if isinstance(one, str)]
        get_api_log().record(
            exchange=self._exchange_id,
            action=call.name.upper(),
            reason=why_now(" ".join([call.name, *named])),
            endpoint=call.name,
            params={"args": named} if named else {},
            result=(
                "answered"
                if failure is None
                else f"{type(failure).__name__}: {failure}"
            ),
            elapsed_ms=call.timing.served_ms,
            queued_ms=call.timing.queued_ms,
            level="success" if failure is None else "error",
        )

    def set_history_callback(self, callback: HistoryCallback) -> None:
        """Register a callback the historian thread calls as ``(symbol, analysis)``."""
        self._on_history_ready = callback

    def _note_history_progress(self) -> None:
        """Stamp the moment this connector's history scan last made progress."""
        self._history_scan_progress_at = time.monotonic()

    def _history_scan_stalled_s(self) -> float:
        """Seconds since the holding history scan last landed a symbol."""
        return time.monotonic() - self._history_scan_progress_at

    def _acquire_history_scan_lock(self) -> threading.Lock:
        """Return the held history scan lock. Never waits without a bound.

        Concurrent scans on one connector still queue on one lock. A waiter
        that reaches ``HISTORY_SCAN_WAIT_BUDGET_SECONDS`` while the holder has
        landed no symbol for ``HISTORY_SCAN_WAIT_BUDGETS_BEFORE_CLEAR``
        budgets treats it as blocked and takes a fresh lock, so a stop
        recovers on the next scan instead of on a restart. A holder that keeps
        landing symbols keeps its lock however long its run takes.
        """
        budget_s = float(HISTORY_SCAN_WAIT_BUDGET_SECONDS)
        ceiling_s = budget_s * HISTORY_SCAN_WAIT_BUDGETS_BEFORE_CLEAR
        while True:
            lock = self._history_scan_lock
            if lock.acquire(timeout=budget_s):
                self._note_history_progress()
                return lock
            fresh = self._clear_wedged_history_lock(lock, ceiling_s)
            if fresh is not None:
                return fresh

    def _clear_wedged_history_lock(
        self, waited_on: threading.Lock, ceiling_s: float
    ) -> Optional[threading.Lock]:
        """Replace ``waited_on`` with a lock this caller holds, else answer None.

        None means wait again: the holder is still landing symbols, or another
        waiter has already replaced the lock. The blocked scan keeps
        ``waited_on`` and is never driven again, so no symbol it was part way
        through reaches the venue twice. Reporting carries ``ThrottledFault``'s
        window, so a venue that stays blocked costs one Console line per
        widening window.
        """
        with self._history_lock_swap:
            if waited_on is not self._history_scan_lock:
                return None
            stalled_s = self._history_scan_stalled_s()
            if stalled_s < ceiling_s:
                return None
            fresh = threading.Lock()
            fresh.acquire()
            self._history_scan_lock = fresh
            self._note_history_progress()
        self._history_scan_fault.note_cleared(
            f"the {self._exchange_id} trade history scan", stalled_s
        )
        return fresh

    def _scan_trade_history(self, because: str, symbols=None) -> None:
        """Scan trade history for *symbols*, or for the registered set when None, each
        read naming the History tab and the stored fills it feeds and ``because``."""
        if not self._ccxt_sync:
            return
        from .api_logger import asked_because

        symbols = (
            [str(x) for x in symbols]
            if symbols is not None
            else (list(self._scan_symbols) if self._scan_symbols else [])
        )
        if not symbols:
            logger.info("TradeHistorian: no symbols registered — skipping auto-scan")
            return

        logger.info(
            "TradeHistorian: starting post-connect history scan "
            "for %d symbol(s): %s",
            len(symbols),
            symbols,
        )
        # The lock queues concurrent scans and is replaced when its holder stops
        # landing symbols; pace_s is this connector's own interval.
        lock = self._acquire_history_scan_lock()
        try:
            try:
                # Timed inside the lock so the duration excludes waiting for a turn.
                _dur_t0 = time.monotonic()
                with asked_because(
                    f"the History tab and the stored fills of {len(symbols)} market(s)",
                    because,
                ):
                    results = scan_on_connect(
                        exchange=self._ccxt_sync,
                        symbols=symbols,
                        on_result=self._on_history_result,
                        pace_s=float(
                            getattr(self, "_min_request_interval", 0.1) or 0.0
                        ),
                    )
                _dur_elapsed = time.monotonic() - _dur_t0
                self._history_analyses.update(results)
                logger.info(
                    "TradeHistorian: scan complete — %d symbol(s) analysed",
                    len(results),
                )
                try:
                    from src.core.signal_contract import emit as _hs_emit

                    _hs_emit(
                        "history.05.001.postcondition.scan_complete",
                        actual=len(results),
                        expected=len(symbols),
                        duration=_dur_elapsed,
                        context={"symbols": len(symbols)},
                    )
                except OSError as exc:
                    logger.warning(
                        "TradeHistorian: the scan_complete signal was not "
                        "written: %s",
                        exc,
                    )
            except Exception as e:
                logger.error("TradeHistorian: scan failed: %s", e)
        finally:
            lock.release()

    def _on_history_result(
        self,
        symbol: str,
        analysis: HistoryAnalysis,
    ) -> None:
        """Called by scan_on_connect for each symbol as it completes; ``_store_history_scan`` keeps its fills."""
        self._note_history_progress()
        self._history_analyses[symbol] = analysis
        self._store_history_scan(symbol, analysis)
        if self._on_history_ready:
            try:
                self._on_history_ready(symbol, analysis)
            except Exception as e:
                logger.warning("history callback error: %s", e)

    def _store_history_scan(self, symbol: str, analysis: HistoryAnalysis) -> None:
        """Store ``analysis.raw_trades`` under ``_exchange_id`` and ``symbol``, claiming no span read whole; a refusal is logged."""
        from .history_helpers import store_reads

        try:
            store_reads(self._exchange_id, symbol, analysis.raw_trades)
        except (OSError, ValueError, TypeError) as exc:
            logger.warning(
                "TradeHistorian: %s fills were not stored in the trade record: %s",
                symbol,
                exc,
            )

    def add_scan_symbol(self, symbol: str):
        """Register *symbol* for history scans, scanning it now if already connected."""
        if symbol in self._scan_symbols:
            return  # idempotent — already registered
        self._scan_symbols.add(symbol)
        # Scan now rather than waiting for the next connect.
        if self._ccxt_sync is not None:
            try:
                import threading

                threading.Thread(
                    target=self._scan_trade_history,
                    kwargs={
                        "because": f"a bot registered {symbol} after "
                        f"{self.display_name} connected",
                        "symbols": [symbol],
                    },
                    daemon=True,
                    name=f"trade-historian-late-{symbol}",
                ).start()
                logger.info(
                    "TradeHistorian: late registration for %s — "
                    "spawning targeted scan in background",
                    symbol,
                )
            except Exception as exc:
                logger.warning(
                    "TradeHistorian: late-scan spawn failed for %s: %s", symbol, exc
                )

    def remove_scan_symbol(self, symbol: str):
        self._scan_symbols.discard(symbol)

    def get_history(self, symbol: str) -> HistoryAnalysis | None:
        """Return the most recent history analysis for a symbol."""
        return self._history_analyses.get(symbol)

    def refresh_history(self, symbol: str | None = None):
        """Re-scan *symbol*, or every registered symbol when None."""
        because = f"a rescan of {symbol or 'every registered market'} was asked for"
        if symbol:
            self._scan_trade_history(because, symbols=[symbol])
        else:
            self._scan_trade_history(because)

    @staticmethod
    def _format_exchange_error(exc: BaseException, exchange_id: str) -> str:
        """Every detail a CCXT exception carries, its advice naming ``exchange_id``'s test host and credential parts."""
        parts = [f"{type(exc).__name__}: {exc}"]

        # CCXT puts HTTP details under different attribute names per version.
        http_code = None
        for attr in ("http_status", "http_code", "status_code", "code"):
            val = getattr(exc, attr, None)
            if val is not None:
                http_code = val
                parts.append(f"HTTP Status: {val}")
                break

        url = getattr(exc, "url", None)
        if url:
            parts.append(f"URL: {url}")

        method = getattr(exc, "method", None)
        if method:
            parts.append(f"Method: {method}")

        # Raw response body - the actual server reply
        body = None
        for attr in ("http_response", "body", "response_body", "message"):
            val = getattr(exc, attr, None)
            if val and isinstance(val, str) and val != str(exc):
                body = val[:500]
                break

        # Parsed JSON response
        parsed = getattr(exc, "response", None)
        if parsed and isinstance(parsed, dict):
            import json

            body = json.dumps(parsed, indent=2)[:500]

        if body:
            parts.append(f"Response Body: {body}")

        # Build diagnosis from actual data
        exc_name = type(exc).__name__
        exc_str = str(exc)
        code = http_code or ""
        code_str = str(code)

        if "ExchangeNotAvailable" in exc_name:
            if (
                code_str.startswith("5")
                or "503" in exc_str
                or "502" in exc_str
                or "500" in exc_str
            ):
                parts.append(
                    f"DIAGNOSIS: Server error (HTTP {code or '5xx'}). Exchange is likely under maintenance."
                )
            elif code_str == "403" or "403" in exc_str:
                parts.append(
                    "DIAGNOSIS: HTTP 403 Forbidden. Your API key may lack permissions, or your IP may be blocked by the exchange."
                )
            elif code_str == "429" or "429" in exc_str:
                parts.append(
                    "DIAGNOSIS: HTTP 429 Rate Limited. Too many requests. Wait 60 seconds."
                )
            elif code_str == "401" or "401" in exc_str:
                parts.append(
                    "DIAGNOSIS: HTTP 401 Unauthorized. API credentials are invalid or expired."
                )
            elif "cloudflare" in exc_str.lower() or "ddos" in exc_str.lower():
                parts.append(
                    "DIAGNOSIS: DDoS protection triggered. Wait 30 seconds and retry."
                )
            elif not code:
                parts.append(
                    "DIAGNOSIS: No HTTP status received. Likely causes: "
                    "DNS resolution failure, network timeout, firewall blocking outbound HTTPS, "
                    "or the exchange domain is unreachable from your network. "
                    f"Try: 1) {host_check(exchange_id)} "
                    "2) Check if a VPN or corporate firewall is active. "
                    "3) Try again in 60 seconds (transient outage)."
                )
            else:
                parts.append(
                    f"DIAGNOSIS: HTTP {code}. Unexpected status. Check Response Body above for details."
                )
        elif "AuthenticationError" in exc_name:
            parts.append(
                f"DIAGNOSIS: API credentials rejected. Verify the {credential_parts_text(exchange_id)}. "
                "Ensure trading permissions are enabled on the exchange website."
            )
        elif "RateLimitExceeded" in exc_name or "429" in exc_str:
            parts.append("DIAGNOSIS: Rate limited. Application will retry after delay.")
        elif "NetworkError" in exc_name or "Timeout" in exc_name:
            parts.append(
                "DIAGNOSIS: Network connectivity issue. Check internet connection and firewall. "
                + host_check(exchange_id)
            )
        elif "PermissionDenied" in exc_name or "403" in exc_str:
            parts.append("DIAGNOSIS: API key lacks required permissions.")
        elif "BadRequest" in exc_name or "400" in exc_str:
            parts.append(
                "DIAGNOSIS: Malformed request. May indicate CCXT version mismatch. Try: pip install ccxt --upgrade"
            )

        return " | ".join(parts)

    async def disconnect(self) -> None:
        if self._ccxt:
            await self._ccxt.close()
            self._ccxt = None
        self._connected = False
        self._markets_cache = None

        with self._sync_executor_lock:
            worker = self._sync_worker
            self._sync_worker = None
            waiting = list(self._sync_calls)
        if worker is not None:
            worker.pool.shutdown(wait=False)
        # Each call in waiting ends at its own limits while this loop keeps running.
        ends_at = time.monotonic() + sum(call.limit_sec for call in waiting)
        while time.monotonic() < ends_at and any(
            call in self._sync_calls and not call.job.done() for call in waiting
        ):
            await asyncio.sleep(CLOSE_WAIT_SLICE_SEC)
        logger.info("Disconnected from %s", self.display_name)

    def release(self) -> int:
        """Clear the scan set, drop both ccxt handles and shut the sync executor.

        Returns the number of scan symbols cleared; `_scan_trade_history` reads
        `_ccxt_sync`, so a scan already running returns at its next guard.
        """
        cleared = len(self._scan_symbols)
        self._scan_symbols.clear()
        self._ccxt_sync = None
        self._ccxt = None
        self._connected = False
        self._markets_cache = None
        with self._sync_executor_lock:
            worker = self._sync_worker
            self._sync_worker = None
        if worker is not None:
            worker.pool.shutdown(wait=False)
        logger.info(
            "Released %s connector — %d scan symbol(s) dropped",
            self.display_name,
            cleared,
        )
        return cleared

    def _ensure_connected(self) -> None:
        if not self._connected:
            raise ConnectorClosed(f"Not connected to {self.display_name}")
        if self._ex is None:
            raise ConnectorClosed(f"No exchange instance for {self.display_name}")

    @property
    def _ex(self):
        """Return the sync CCXT instance, else the async one."""
        return getattr(self, "_ccxt_sync", None) or self._ccxt

    async def _rate_limit(self) -> None:
        """Enforce minimum interval between requests."""
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < self._min_request_interval:
            await asyncio.sleep(self._min_request_interval - elapsed)
        self._last_request_time = time.monotonic()

    # -- Market data (all methods use sync CCXT via self._call_sync) ----
    def _quote_volume_for(self, symbol: str, raw: dict) -> float:
        """Return ``symbol``'s 24h quote volume from ``raw``, else the recorded one.

        Coinbase's ``fetch_ticker`` serves neither ``quoteVolume`` nor
        ``baseVolume``, so ``get_ticker`` falls back to what ``get_all_tickers``
        recorded for that symbol, then to its loaded market's ``record_quote_volume``.
        """
        served = row_quote_volume_24h(raw)
        if served > 0:
            return served
        recorded = self._quote_volumes.get(symbol)
        if recorded is not None:
            return float(recorded)
        markets = getattr(self._ex, "markets", None) or {}
        return record_quote_volume(markets.get(symbol))

    @_with_retry()
    async def get_ticker(self, symbol: str) -> Ticker:
        """``symbol``'s ticker from one ``fetch_ticker``, its log line naming the cause ``why_now`` holds."""
        from .api_logger import why_now

        self._ensure_connected()
        await self._rate_limit()
        _log = get_api_log()
        with caller_records():
            raw, timing = await self._call_sync_timed(
                self._ex.fetch_ticker, symbol, self._stock_params(symbol)
            )
        ticker = Ticker(
            symbol=symbol,
            bid=float(raw.get("bid", 0) or 0),
            ask=float(raw.get("ask", 0) or 0),
            last=float(raw.get("last", 0) or 0),
            volume_24h=self._quote_volume_for(symbol, raw),
            timestamp=float(raw.get("timestamp", 0) or 0) / 1000,
            read_at=answered_at(timing),
        )
        _log.record(
            exchange=self._exchange_id,
            action="FETCH_TICKER",
            reason=why_now(f"Get current price for {symbol}"),
            endpoint="fetch_ticker",
            params={"symbol": symbol},
            result=f"last={fmt_price_coerced(ticker.last)} bid={fmt_price_coerced(ticker.bid)} ask={fmt_price_coerced(ticker.ask)} vol24h={ticker.volume_24h:.0f}",
            elapsed_ms=timing.served_ms,
            queued_ms=timing.queued_ms,
            level="success",
            data_usage="Used by bots for delta calculation and P/L computation",
        )
        return ticker

    def _ticker_ids(self, symbols: list[str], named: NamedTickers) -> list[str]:
        """The venue id of each of ``symbols`` once, contracts left out."""
        markets = getattr(self._ex, "markets", None) or {}
        ids: dict[str, None] = {}
        for symbol in symbols:
            market = markets.get(symbol) or {}
            asked = str(market.get("id") or named.unloaded_id(symbol))
            if asked and not is_contract_market(market):
                ids[asked] = None
        return list(ids)

    def _every_ticker_due(self) -> bool:
        """True ``DEFAULT_MIN_REFRESH_S`` after ``_every_ticker_at``, with no such read
        on its way."""
        from .market_inspector_fetcher import DEFAULT_MIN_REFRESH_S

        rested = time.monotonic() - self._every_ticker_at >= DEFAULT_MIN_REFRESH_S
        return rested and not self.every_ticker_on_way

    def _named_ticker_params(
        self, symbols: Optional[list[str]]
    ) -> Optional[dict[str, Any]]:
        """The ``fetch_tickers`` params asking for ``symbols`` alone, empty where every
        one is a contract, None where the read asks for every market."""
        named = NAMED_TICKERS.get(venue_record_key(self._exchange_id))
        if symbols is None or named is None or self._every_ticker_due():
            return None
        ids = self._ticker_ids(symbols, named)
        if not named.fits(ids):
            return None
        return named.params(ids) if ids else {}

    async def _every_ticker(self) -> dict:
        """Every market's raw ticker, stamping ``_every_ticker_at`` unless the queue
        refused the call or its caller cancelled it."""
        sent = True
        longest_s = READ_TURN_WAIT_SEC + SYNC_CALL_TIMEOUT_SEC
        self._every_ticker_until = time.monotonic() + longest_s
        try:
            fetch = self._run_timed(self._ex.fetch_tickers)
            raw, timing = await self._call_sync_timed(fetch)
        except (CCXTQueueFullError, asyncio.CancelledError):
            sent = False
            raise
        finally:
            self._every_ticker_until = 0.0
            if sent:
                self._every_ticker_at = time.monotonic()
        rows = stamped_rows(raw, timing)
        if rows and isinstance(rows, TickerRows):
            self._every_ticker_answer = rows
        return rows

    @property
    def every_ticker_on_way(self) -> bool:
        """True while a read of every market can still land."""
        return time.monotonic() < self._every_ticker_until

    def every_ticker_answer(self) -> tuple[float, dict]:
        """``time.time()`` at the last answer that held every market, and its rows; 0.0
        and none before one."""
        rows = self._every_ticker_answer
        return rows.read_at.wall_s, rows

    async def _named_tickers(self, params: dict[str, Any]) -> dict:
        """The raw tickers ``params`` names; an empty answer or a venue refusal sets
        ``_every_ticker_at`` to ``EVERY_TICKER_DUE``."""
        try:
            fetch = self._run_timed(self._ex.fetch_tickers)
            rows, timing = await self._call_sync_timed(fetch, None, params)
        except _ccxt_error_types(("ExchangeError",)):
            self._every_ticker_at = EVERY_TICKER_DUE
            raise
        if not rows:
            self._every_ticker_at = EVERY_TICKER_DUE
        return stamped_rows(rows, timing)

    async def get_all_tickers(self, symbols: Optional[list[str]] = None) -> dict:
        """Return the raw CCXT tickers of every market in one call as ``TickerRows``, or
        of ``symbols`` alone where ``_named_ticker_params`` names them.

        Each row's quote volume is recorded for ``get_ticker``, whose own call serves
        none on coinbase.
        """
        self._ensure_connected()
        await self._rate_limit()
        params = self._named_ticker_params(symbols)
        if params is None:
            rows = await self._every_ticker()
        elif params:
            rows = await self._named_tickers(params)
        else:
            rows = {}
        for symbol, row in (rows or {}).items():
            volume = row_quote_volume_24h(row)
            if volume > 0:
                self._quote_volumes[symbol] = volume
        return rows

    @_with_retry()
    async def get_orderbook(self, symbol: str, limit: int = 20) -> OrderBook:
        self._ensure_connected()
        await self._rate_limit()
        depth: Optional[int] = limit
        stock = is_stock_market(self._order_market(symbol), self._exchange_id)
        if stock and not venue_order_form(self._exchange_id).stock.book_depth:
            depth = None
        raw = await self._call_sync(
            self._ex.fetch_order_book, symbol, depth, self._stock_params(symbol)
        )
        return OrderBook(
            symbol=symbol,
            bids=[(float(p), float(a)) for p, a in raw.get("bids", [])],
            asks=[(float(p), float(a)) for p, a in raw.get("asks", [])],
            timestamp=float(raw.get("timestamp", 0) or 0) / 1000,
        )

    @_with_retry()
    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list[list[float]]:
        """Fetch ``limit`` OHLCV candles ending at the newest bar, or starting
        at ``since`` epoch milliseconds; the log line names the cause ``why_now`` holds.
        """
        from .api_logger import why_now
        from .timeframes import refuse_unserved

        self._ensure_connected()
        refuse_unserved(
            self._exchange_id, timeframe, getattr(self._ex, "timeframes", None) or {}
        )
        await self._rate_limit()
        _log = get_api_log()
        with caller_records():
            data, timing = await self._call_sync_timed(
                self._ex.fetch_ohlcv,
                symbol,
                timeframe,
                None if since is None else int(since),
                int(limit),
                self._stock_params(symbol),
            )
        _log.record(
            exchange=self._exchange_id,
            action="FETCH_OHLCV",
            reason=why_now(f"Get {limit} candles ({timeframe}) for {symbol}"),
            endpoint="fetch_ohlcv",
            params={"symbol": symbol, "timeframe": timeframe, "limit": limit},
            result=(
                f"{len(data)} candles received, latest close={fmt_price_coerced(data[-1][4])}"
                if data
                else "No data"
            ),
            elapsed_ms=timing.served_ms,
            queued_ms=timing.queued_ms,
            level="success",
            data_usage=ohlcv_data_usage(),
        )
        return data

    @_with_retry()
    async def get_account_balances(self) -> dict[str, Balance]:
        """``get_account_balances_once``, under ``_with_retry``."""
        return await self.get_account_balances_once()

    async def get_account_balances_once(self) -> dict[str, Balance]:
        """Every currency one ``fetch_balance`` reports, zero totals included.

        A zero total carries ``absent=False``, so a caller can tell "the venue
        said zero" from "the venue did not list it" without a second read.
        """
        from .api_logger import why_now

        self._ensure_connected()
        await self._rate_limit()
        _log = get_api_log()
        fetch = self._run_timed(self._ex.fetch_balance)
        with caller_records():
            raw, timing = await self._call_sync_timed(fetch)
        self._note_venue_answer()
        result: dict[str, Balance] = {}
        for currency, info in (raw.get("total") or {}).items():
            result[currency] = Balance(
                currency=currency,
                free=float((raw.get("free") or {}).get(currency, 0) or 0),
                used=float((raw.get("used") or {}).get(currency, 0) or 0),
                total=float(info or 0),
                absent=False,
            )
        funded = {c: b for c, b in result.items() if b.total > 0}
        bal_summary = ", ".join(
            f"{c}: {b.total:.6g}" for c, b in list(funded.items())[:8]
        )
        _log.record(
            exchange=self._exchange_id,
            action="FETCH_BALANCES",
            reason=why_now("Retrieve account balances"),
            endpoint="fetch_balance",
            params={},
            result=(
                f"{len(funded)} assets with balance of {len(result)} reported. "
                f"{bal_summary}"
            ),
            elapsed_ms=timing.served_ms,
            queued_ms=timing.queued_ms,
            level="success",
            data_usage="Compared against bot target balances to determine available resources and P/L",
        )
        return result

    async def get_balances(self) -> dict[str, Balance]:
        """The funded currencies only, from one ``get_account_balances`` read."""
        return {
            currency: balance
            for currency, balance in (await self.get_account_balances()).items()
            if balance.total > 0
        }

    async def get_balance(self, currency: str) -> Balance:
        """One currency's balance from a single account read.

        ``get_account_balances`` reports every currency the venue lists, zeros
        included, so one read tells a zero from an unlisted currency.
        """
        reported = await self.get_account_balances()
        held = reported.get(currency)
        if held is not None:
            return held

        # The exchange did not report this currency at all.
        return Balance(currency=currency, free=0.0, used=0.0, total=0.0, absent=True)

    def _order_breaker(self, symbol: str) -> Any:
        """The per-(exchange, symbol) breaker every order on ``symbol`` reports to."""
        from .circuit_breaker import get_breaker_registry

        return get_breaker_registry().get(f"{self._exchange_id}:{symbol}")

    async def prepare_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        amount: float,
        price: Optional[float] = None,
    ) -> Optional[float]:
        """Wait out ``_rate_limit``, read the price a MARKET BUY needs, and answer the
        price ``place_order`` sends."""
        self._ensure_connected()
        await self._rate_limit()

        # Per-(exchange, symbol) breaker short-circuits while a venue is failing.
        from .circuit_breaker import CircuitBreakerOpenError

        _breaker = self._order_breaker(symbol)
        if not _breaker.is_call_allowed():
            _breaker.record_short_circuit()
            raise CircuitBreakerOpenError(_breaker.key, _breaker.cooldown_remaining())
        _log = get_api_log()

        self._order_market(symbol)
        amount = self._ex.amount_to_precision(symbol, amount)

        # Coinbase needs a price on a spot market BUY to compute total cost.
        exec_price = price
        if (
            order_type == OrderType.MARKET
            and side == OrderSide.BUY
            and exec_price is None
        ):
            from .api_logger import asked_because

            no_price_cause = ""
            try:
                async with asyncio.timeout(ORDER_TURN_WAIT_SEC):
                    with asked_because(
                        f"the price of a MARKET BUY on {symbol}",
                        "the venue prices a MARKET BUY as amount times price, "
                        "and this order names no price",
                    ):
                        ticker = await self._call_sync(
                            self._ex.fetch_ticker, symbol, self._stock_params(symbol)
                        )
                exec_price = float(ticker.get("last", 0) or ticker.get("ask", 0) or 0)
                if exec_price <= 0:
                    exec_price = None
                    no_price_cause = "fetch_ticker served no last and no ask price"
            except Exception as exc:
                exec_price = None
                no_price_cause = f"fetch_ticker raised {type(exc).__name__}: {exc}"
            # create_order raises InvalidOrder on a MARKET BUY priced None.
            if exec_price is None:
                from ccxt.base.errors import InvalidOrder

                refusal = (
                    f"{self._exchange_id} refuses a MARKET BUY on {symbol} with "
                    f"no price: {no_price_cause}"
                )
                _log.record(
                    exchange=self._exchange_id,
                    action="ORDER_REFUSED",
                    reason=refusal,
                    endpoint="create_order",
                    params={
                        "symbol": symbol,
                        "side": side.value,
                        "type": order_type.value,
                        "amount": float(amount),
                        "price": None,
                    },
                    result="Not sent. The venue prices a MARKET BUY as amount * price.",
                    level="error",
                    data_usage="No order reaches the venue and no fill is booked.",
                )
                refusal_error = InvalidOrder(refusal)
                _breaker.record_failure(refusal_error)
                raise refusal_error
        return exec_price

    async def _refuse_unheld_quote(
        self,
        symbol: str,
        market: Mapping[str, Any],
        order_type: OrderType,
        amount: float,
        price: Optional[float],
    ) -> None:
        """Raise ``OrderRefused`` where ``quote_short_of_spend`` refuses a spot buy
        against one ``get_balance`` read; an unread balance raises nothing."""
        quote = str(market.get("quote") or quote_currency(symbol) or "")
        if (
            price is None
            or not quote
            or is_contract_market(market)
            or is_option_market(market)
        ):
            return
        from .api_logger import asked_because

        try:
            async with asyncio.timeout(ORDER_TURN_WAIT_SEC):
                with asked_because(
                    f"the free {quote} a buy on {symbol} spends",
                    f"a buy reached its send, and the venue's free {quote} decides "
                    "whether it goes",
                ):
                    held = await self.get_balance(quote)
        except Exception as unread:
            logger.warning(
                "%s %s balance unread before a %s buy, sent unread: %s",
                self._exchange_id,
                quote,
                symbol,
                unread,
            )
            return
        refusal = quote_short_of_spend(held.free, quote, amount * price)
        if not refusal:
            return
        get_api_log().record(
            exchange=self._exchange_id,
            action="ORDER_REFUSED",
            reason=f"{self._exchange_id} order not sent for {symbol}: {refusal}",
            endpoint="create_order",
            params={
                "symbol": symbol,
                "side": OrderSide.BUY.value,
                "type": order_type.value,
                "amount": amount,
                "price": price,
            },
            result="Not sent.",
            level="warning",
            data_usage="No order reaches the venue and no fill is booked.",
        )
        from ..core.notifications import send_low_balance

        send_low_balance(symbol, refusal)
        raise OrderRefused(refusal)

    def _run_contract_margin(
        self,
        symbol: str,
        margin: ContractMargin,
        requests: MarginRequests,
        ran: list,
    ) -> None:
        """Run ``requests.calls`` on the worker unless ``_contract_margins`` holds ``margin``, naming each in ``ran``."""
        if self._contract_margins.get(symbol) == margin:
            return
        held = _ccxt_error_types(("NoChange",))
        for call in requests.calls:
            try:
                getattr(self._ex, call.method)(call.value, symbol, dict(call.params))
            except OrderHeld:
                raise
            except Exception as said:
                if not isinstance(said, held) and not answers_unchanged(
                    said, requests.unchanged_codes
                ):
                    raise OrderRefused(
                        f"the venue did not take {margin.leverage}x {margin.mode} on "
                        f"{symbol}: {type(said).__name__}: {said}"
                    ) from said
            ran.append(f"{call.method} {call.value} {dict(call.params)}")
        self._contract_margins[symbol] = margin

    # Submission is never retried: create_order is not idempotent without a
    # client_order_id.
    async def place_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        amount: float,
        price: Optional[float] = None,
        client_order_id: Optional[str] = None,
        hold_reason: Callable[[], str] = no_order_hold,
        margin: Optional[ContractMargin] = None,
    ) -> Order:
        """Send one order through ``create_order`` on the worker.

        The worker reads ``hold_reason`` the moment the call starts and again through
        ``reads_hold_at_post``, so a hold that lands behind other calls or in ccxt's
        ``throttle`` raises ``OrderHeld``.
        """
        self._ensure_connected()
        _breaker = self._order_breaker(symbol)
        _log = get_api_log()

        _market = self._order_market(symbol)
        _stock = is_stock_market(_market, self._exchange_id)
        _stock_form = venue_order_form(self._exchange_id).stock
        if _refusal := order_refusal(
            self._exchange_id, _market, stock=_stock, margin=margin
        ):
            _log.record(
                exchange=self._exchange_id,
                action="ORDER_REFUSED",
                reason=f"{self._exchange_id} order not sent for {symbol}: {_refusal}",
                endpoint="create_order",
                result="Not sent.",
                level="warning",
                data_usage="No order reaches the venue and no fill is booked.",
            )
            raise OrderRefused(_refusal)
        amount = self._ex.amount_to_precision(symbol, amount)

        exec_price = price
        if exec_price is not None:
            exec_price = float(self._ex.price_to_precision(symbol, exec_price))

        if side == OrderSide.BUY:
            await self._refuse_unheld_quote(
                symbol, _market, order_type, float(amount), exec_price
            )

        from .api_logger import why_now

        _log.record(
            exchange=self._exchange_id,
            action="PLACE_ORDER",
            reason=why_now(
                f"Execute {side.value.upper()} {order_type.value} order for {symbol}"
            ),
            endpoint="create_order",
            params={
                "symbol": symbol,
                "side": side.value,
                "type": order_type.value,
                "amount": float(amount),
                "price": exec_price,
            },
            result="Sending to exchange...",
            elapsed_ms=0,
            level="info",
            data_usage="Order will be tracked for fill status; fills trigger profit folding or the next scrum/fold cycle",
        )

        extra_params: dict = {}
        if client_order_id:
            extra_params[client_order_id_field(self._exchange_id)] = venue_client_id(
                self._exchange_id, client_order_id, _stock
            )

        _ccxt_type = order_type.value
        _equity = (
            equity_order(self._exchange_id, order_type)
            if is_equity_market(_market)
            else None
        )
        if _equity is not None:
            _ccxt_type, _equity_params = _equity
            extra_params.update(_equity_params)
            if _ccxt_type != order_type.value:
                logger.info(
                    "%s equity %s takes no %s order; sending %s",
                    self._exchange_id,
                    symbol,
                    order_type.value,
                    _ccxt_type,
                )
        elif _stock and _stock_form.fields is not None:
            # The venue's equity page names its own time in force, so ``fields`` replaces ``ioc_fields``.
            if order_type == OrderType.IOC_LIMIT:
                _ccxt_type = "limit"
            extra_params.update(_stock_form.fields(_market, order_type, float(amount)))
        elif order_type == OrderType.IOC_LIMIT:
            # ccxt has no ioc_limit type: send limit with the venue's own ``ioc_fields``.
            _ccxt_type = "limit"
            extra_params.update(venue_order_form(self._exchange_id).ioc_fields)
        if _stock:
            extra_params.update(_stock_form.params)
        _margin_requests = (
            venue_margin_requests(self._exchange_id, margin)
            if is_contract_market(_market) and margin is not None
            else None
        )
        _margin_ran: list = []
        if _margin_requests is not None:
            extra_params.update(_margin_requests.fields)

        _sent_amount = float(amount)
        if (
            _stock
            and _stock_form.buy_names_cost
            and side == OrderSide.BUY
            and order_type == OrderType.MARKET
            and exec_price
        ):
            _sent_amount = float(amount) * exec_price
        _order: list = [symbol, _ccxt_type, side.value, _sent_amount, exec_price]
        if extra_params:
            _order.append(extra_params)
        _send: Callable[..., Any] = self._ex.create_order
        if _stock and _stock_form.route:
            _send = functools.partial(
                stock_route_order, self._ex, _stock_form.route, _market
            )

        def create_order(*order: Any) -> Any:
            """``_send`` after ``_run_contract_margin``, or the ``OrderHeld`` ``hold_reason`` names."""
            _POST_READ.hold_reason = hold_reason
            try:
                refuse_held_order(hold_reason)
                if _margin_requests is not None and margin is not None:
                    self._run_contract_margin(
                        symbol, margin, _margin_requests, _margin_ran
                    )
                    _POST_READ.hold_reason = hold_reason
                    refuse_held_order(hold_reason)
                return _send(*order)
            except OrderHeld as refused:
                return refused
            finally:
                _POST_READ.hold_reason = None

        start = time.monotonic()
        try:
            raw = await self._call_sync(create_order, *_order)
        except Exception as _exc:
            if client_order_id and refuses_used_id(_exc):
                _earlier = await self._earlier_order(client_order_id, symbol)
                if _earlier is not None:
                    _breaker.record_success()
                    _log.record(
                        exchange=self._exchange_id,
                        action="ORDER_ANSWERED",
                        reason=f"{client_order_id} is a used id; its order answers",
                        endpoint="fetch_order",
                        params={"order_id": _earlier.id},
                        result=f"ID={_earlier.id} filled={_earlier.filled}",
                        level="success",
                        data_usage="The earlier order books as this send's answer.",
                    )
                    return _earlier
            _venue_said = f"{type(_exc).__name__}: {_exc}"
            _log.record(
                exchange=self._exchange_id,
                action="ORDER_REFUSED",
                reason=(
                    f"{self._exchange_id} refused {side.value.upper()} "
                    f"{order_type.value} on {symbol}: {_venue_said}"
                ),
                endpoint="create_order",
                params={
                    "symbol": symbol,
                    "side": side.value,
                    "type": order_type.value,
                    "amount": float(amount),
                    "price": exec_price,
                },
                result=f"ERROR: {_venue_said}",
                elapsed_ms=(time.monotonic() - start) * 1000,
                level="error",
                data_usage="No fill is booked. The breaker counts this failure.",
            )
            # The breaker opens after enough consecutive failures.
            _breaker.record_failure(_exc)
            raise
        if isinstance(raw, OrderHeld):
            _log.record(
                exchange=self._exchange_id,
                action="ORDER_REFUSED",
                reason=f"{self._exchange_id} order not sent for {symbol}: {raw}",
                endpoint="create_order",
                result="Not sent.",
                level="warning",
            )
            raise raw
        elapsed = (time.monotonic() - start) * 1000
        _breaker.record_success()  # Successful round-trip → reset failure run
        order = self._parse_order(raw)
        if _margin_ran and margin is not None:
            _log.record(
                exchange=self._exchange_id,
                action="CONTRACT_MARGIN_SET",
                reason=(
                    f"{symbol} took {margin.leverage}x {margin.mode} before this "
                    "bot's order"
                ),
                endpoint=SET_LEVERAGE,
                params={"calls": list(_margin_ran)},
                result="Set before the order.",
                level="info",
                data_usage="The order went out at this leverage and margin mode.",
            )

        _log.record(
            exchange=self._exchange_id,
            action="ORDER_PLACED",
            reason=f"{side.value.upper()} order accepted by exchange",
            endpoint="create_order",
            params={"order_id": order.id},
            result=f"ID={order.id} status={order.status.value} filled={order.filled}/{float(amount)}",
            elapsed_ms=elapsed,
            level="success",
            data_usage="Order ID stored for fill monitoring. Bot will check status each tick cycle.",
        )
        return order

    @_with_retry()
    async def cancel_order(self, order_id: str, symbol: str) -> Order:
        self._ensure_connected()
        await self._rate_limit()
        raw = await self._call_sync(self._ex.cancel_order, order_id, symbol)
        return self._parse_order(raw)

    @_with_retry()
    async def get_order(self, order_id: str, symbol: str) -> Order:
        self._ensure_connected()
        await self._rate_limit()
        raw = await self._call_sync(self._ex.fetch_order, order_id, symbol)
        return self._parse_order(raw)

    @_with_retry()
    async def get_order_by_client_id(
        self, client_order_id: str, symbol: str, sent_at: float
    ) -> Order:
        """The order ``client_order_id`` names on ``symbol``, from each
        ``client_order_lists`` call since ``sent_at`` epoch seconds, else ``fetch_order``
        through ``client_order_read``.

        A listed order ``names_client_order_id`` refuses, an answer naming another id,
        or no listed order raises ccxt's ``OrderNotFound``.
        """
        from ccxt.base.errors import OrderNotFound

        self._ensure_connected()
        market = self._ex.market(symbol)
        stock = is_stock_market(market, self._exchange_id)
        lists = client_order_lists(self._exchange_id, client_order_id, market["id"])
        for method, params in lists:
            await self._rate_limit()
            listed = await self._call_sync(
                getattr(self._ex, method), symbol, int(sent_at * 1000), None, params
            )
            for row in listed or []:
                if names_client_order_id(
                    self._exchange_id, row, client_order_id, stock
                ):
                    return self._parse_order(row)
        if lists:
            raise OrderNotFound(
                f"{self._exchange_id} lists no {symbol} order under {client_order_id} "
                f"since the send"
            )
        await self._rate_limit()
        order_id, params = client_order_read(self._exchange_id, client_order_id, stock)
        raw = await self._call_sync(self._ex.fetch_order, order_id, symbol, params)
        named = str((raw if isinstance(raw, dict) else {}).get("clientOrderId") or "")
        if named and not names_client_order_id(
            self._exchange_id, raw, client_order_id, stock
        ):
            raise OrderNotFound(
                f"{self._exchange_id} answered {client_order_id} with the order "
                f"under {named}"
            )
        return self._parse_order(raw)

    async def _earlier_order(
        self, client_order_id: str, symbol: str
    ) -> Optional[Order]:
        """``get_order_by_client_id`` of a used ``client_order_id`` since
        ``IdempotencyLayer.issued_at``, None where it raised."""
        from .api_logger import asked_because
        from .idempotency import get_idempotency_layer

        try:
            with asked_because(
                f"the answer of the send under {client_order_id}",
                "the venue refused the send as a used id, so an earlier order holds it",
            ):
                return await self.get_order_by_client_id(
                    client_order_id,
                    symbol,
                    get_idempotency_layer().issued_at(client_order_id),
                )
        except Exception as exc:
            logger.warning(
                "%s refused used id %s on %s and the earlier order could not be read: "
                "%s: %s",
                self._exchange_id,
                client_order_id,
                symbol,
                type(exc).__name__,
                exc,
            )
            return None

    @_with_retry()
    async def get_open_orders(self, symbol: Optional[str] = None) -> list[Order]:
        """Open orders of ``symbol``, or of every market, from the call its asks share.

        A market ``_every_market_page`` answers rides the call naming no market, and
        takes its own call where ``OpenOrdersPage.cut_short`` reads True.
        """
        self._ensure_connected()
        page = self._every_market_page(symbol)
        if page is None:
            raw_list = await self._open_orders(symbol)
        else:
            raw_list = await self._open_orders(None, page.params)
            if page.cut_short(raw_list, str(symbol)):
                raw_list = await self._open_orders(symbol)
            else:
                raw_list = [row for row in raw_list if row.get("symbol") == symbol]
        return [self._parse_order(dict(row)) for row in raw_list]

    def _every_market_page(self, symbol: Optional[str]) -> Optional[OpenOrdersPage]:
        """The ``EVERY_MARKET_OPEN_ORDERS`` page answering a loaded ``symbol``, None where
        ``symbol`` takes its own call."""
        page = EVERY_MARKET_OPEN_ORDERS.get(venue_record_key(self._exchange_id))
        has = getattr(self._ex, "has", None) or {}
        markets = getattr(self._ex, "markets", None) or {}
        if page is None or not has.get("fetchOpenOrders") or symbol not in markets:
            return None
        return page

    async def _open_orders(
        self, symbol: Optional[str], params: Optional[dict] = None
    ) -> list:
        """The raw open orders of ``symbol``, of every market at None, under ``params``, from
        the call ``_open_orders_call`` shares until the worker starts it."""
        sent = dict(params or {})

        async def start(went_out: Callable[[], None]) -> Any:
            await self._rate_limit()

            def fetch_open_orders() -> Any:
                went_out()
                if sent:
                    return self._ex.fetch_open_orders(symbol, None, None, sent)
                return self._ex.fetch_open_orders(symbol)

            return await self._call_sync(fetch_open_orders)

        key = (symbol, tuple(sorted(sent)))
        return list(await self._open_orders_call.ask(key, start) or [])

    async def get_my_trades(
        self,
        symbol: str,
        since: Optional[float] = None,
        limit: Optional[int] = None,
        params: Optional[dict] = None,
    ) -> list:
        """Fetch executed trades; ``params`` forwards per-exchange overrides to ccxt.

        A paged read from ``since`` on a ``WINDOWED_FILLS`` venue is ``_windowed_rows``
        to the ``until`` of ``params``, else now, cut to its oldest ``limit`` fills as
        ccxt cuts a paged read; it sends no other ``params``.
        """
        window = WINDOWED_FILLS.get(venue_record_key(self._exchange_id))
        _params = params if params is not None else {}
        if window is None or not _params.get("paginate") or not since:
            return await self._my_trades(symbol, since, limit, _params)
        self._ensure_connected()
        since_ms = int(since * 1000)
        until = _params.get("until")
        end_ms = int(until) if until is not None else int(time.time() * 1000)
        rows = await self._windowed_rows(window, symbol, since_ms, end_ms)
        return self._trades_of(self._oldest_rows(rows, since_ms, limit), symbol)

    @_with_retry()
    async def _my_trades(
        self, symbol: str, since: Optional[float], limit: Optional[int], params: dict
    ) -> list:
        """One ccxt ``fetch_my_trades`` call for ``symbol`` from ``since``, as ``Trade`` rows."""
        self._ensure_connected()
        await self._rate_limit()
        # ccxt's `since` is millisecond unix; convert from seconds
        _since_ms = int(since * 1000) if since else None
        raw_list = await self._call_sync(
            self._ex.fetch_my_trades, symbol, _since_ms, limit, params
        )
        return self._trades_of(raw_list, symbol)

    def fills_span_start(self, since_s: float, now_s: float) -> Optional[float]:
        """``since_s``, or ``FILLS_REACH_MARGIN_S`` past the earliest moment a
        ``WINDOWED_FILLS`` venue serves at ``now_s`` where later; None on any other
        venue."""
        window = WINDOWED_FILLS.get(venue_record_key(self._exchange_id))
        if window is None:
            return None
        if window.reach_h is None:
            return since_s
        return max(since_s, now_s - window.reach_h * 3600 + FILLS_REACH_MARGIN_S)

    async def _windowed_rows(
        self, window: FillsWindow, symbol: str, since_ms: int, end_ms: int
    ) -> list:
        """``symbol``'s fill rows from ``since_ms`` to ``end_ms``, newest span first, in
        ``_window_span_rows`` spans no wider than ``FillsWindow.widest_ms``."""
        width_ms = window.widest_ms
        rows: list = []
        high = end_ms
        while high > since_ms:
            low = since_ms if width_ms is None else max(since_ms, high - width_ms)
            rows.extend(await self._window_span_rows(window, symbol, low, high))
            high = low
        return rows

    async def _window_span_rows(
        self, window: FillsWindow, symbol: str, low: int, high: int
    ) -> list:
        """``symbol``'s fill rows from ``low`` to ``high`` by ``_fills_span``; an answer
        holding ``window.rows`` leaves the spans before its oldest fill and after its
        newest to read."""
        rows: list = []
        spans = [(low, high)]
        while spans:
            start, end = spans.pop()
            page = await self._fills_span(symbol, start, end, window)
            rows.extend(page)
            if window.rows is None or len(page) < window.rows:
                continue
            times = [row.get("timestamp") or 0 for row in page]
            oldest, newest = min(times), max(times)
            left = [(start, oldest)] if start < oldest < end else []
            left += [(newest, end)] if start < newest < end else []
            if not left:
                raise CCXTFillsCutError(
                    f"{self._exchange_id}: {len(page)} fills of {symbol} from {start} "
                    f"to {end} ms answer a full request with no smaller span left"
                )
            spans.extend(left)
        return rows

    @_with_retry()
    async def _fills_span(
        self, symbol: str, low: int, high: int, window: FillsWindow
    ) -> list:
        """One ccxt ``fetch_my_trades`` request for ``window.rows`` of ``symbol``'s fill rows
        from ``low`` to ``high`` ms, the end sent as ``window.end_param``."""
        self._ensure_connected()
        await self._rate_limit()
        return list(
            await self._call_sync(
                self._ex.fetch_my_trades,
                symbol,
                low,
                window.rows,
                {window.end_param: high},
            )
            or []
        )

    @classmethod
    def _oldest_rows(cls, rows: list, since_ms: int, limit: Optional[int]) -> list:
        """``rows`` once each by ``_row_key``, oldest first from ``since_ms``, the first
        ``limit`` of them."""
        kept: dict = {}
        for row in rows:
            if (row.get("timestamp") or 0) >= since_ms:
                kept.setdefault(cls._row_key(row), row)
        ordered = sorted(kept.values(), key=lambda row: row.get("timestamp") or 0)
        return ordered if limit is None else ordered[: int(limit)]

    def shares_fill_calls(self) -> bool:
        """True where ``_every_market_fills`` names a page for this venue."""
        return self._every_market_fills() is not None

    def _every_market_fills(self) -> Optional[FillsPage]:
        """The ``EVERY_MARKET_FILLS`` page of this venue, None where its ``has`` map
        lacks ``fetchMyTrades`` or no page is named."""
        page = EVERY_MARKET_FILLS.get(venue_record_key(self._exchange_id))
        has = getattr(self._ex, "has", None) or {}
        return page if page is not None and has.get("fetchMyTrades") else None

    async def get_fills(
        self,
        symbols: list[str],
        since: float,
        limit: Optional[int] = None,
        params: Optional[dict] = None,
    ) -> dict[str, list]:
        """Each loaded one of ``symbols``'s ``get_my_trades`` answer, split from the
        ``fetch_my_trades`` calls naming no market ``_every_market_rows`` makes, where
        ``FillsPage.held`` and ``limit`` show its part whole.

        A symbol left out takes its own call, and a call that raises serves none.
        """
        page = self._every_market_fills()
        markets = getattr(self._ex, "markets", None) or {}
        asked = [one for one in dict.fromkeys(symbols) if one in markets]
        if page is None or not since or len(asked) < 2:
            return {}
        sent = dict(params or {})
        try:
            self._ensure_connected()
            raw_list, _spent = await self._every_market_rows(
                page, int(since * 1000), sent, len(asked) - 1
            )
        except Exception as exc:
            logger.warning(
                "%s: one fills call for %d markets failed, so each reads its own: "
                "%s: %s",
                self._exchange_id,
                len(asked),
                type(exc).__name__,
                exc,
            )
            return {}
        if raw_list is None:
            return {}
        held = page.held(sent)
        parts: dict[str, list] = {one: [] for one in asked}
        for row in raw_list:
            part = parts.get(row.get("symbol")) if isinstance(row, dict) else None
            if part is not None:
                part.append(row)
        whole = held if limit is None else min(int(limit), held)
        return {
            one: self._trades_of(part, one)
            for one, part in parts.items()
            if len(part) < whole
        }

    async def _every_market_rows(
        self, page: FillsPage, since_ms: int, sent: dict, budget: int
    ) -> tuple[Optional[list], int]:
        """Every market's fill rows of ``sent`` from ``since_ms``, and the calls spent.

        A span whose answer reaches ``FillsPage.held`` is read again as two halves
        where ``FillsPage.splits`` and ``sent`` carries ``until``, the newer reaching
        ``FILL_PAGE_OVERLAP_S`` back; None where settling it needs ``budget`` calls.
        """
        from .fill_history import FILL_PAGE_OVERLAP_S

        if budget < 1:
            return None, 0
        await self._rate_limit()
        rows = list(
            await self._call_sync(
                self._ex.fetch_my_trades, None, since_ms, page.limit, dict(sent)
            )
            or []
        )
        if len(rows) < page.held(sent):
            return rows, 1
        until = sent.get("until")
        reach_ms = int(FILL_PAGE_OVERLAP_S * 1000)
        ascending = self._rows_ascending(rows)
        if (
            not page.splits
            or until is None
            or ascending is None
            or budget < 3
            or int(until) - since_ms <= 2 * reach_ms
        ):
            return None, 1
        middle = (since_ms + int(until)) // 2
        newer, spent = await self._every_market_rows(
            page, middle - reach_ms, sent, budget - 1
        )
        if newer is None:
            return None, 1 + spent
        older, more = await self._every_market_rows(
            page, since_ms, {**sent, "until": middle}, budget - 1 - spent
        )
        if older is None:
            return None, 1 + spent + more
        seen = {self._row_key(row) for row in newer}
        kept = [row for row in older if self._row_key(row) not in seen]
        merged = kept + newer if ascending else newer + kept
        return merged, 1 + spent + more

    @staticmethod
    def _rows_ascending(rows: list) -> Optional[bool]:
        """True where ``rows`` run oldest first, False newest first, None where their
        first and last ``timestamp`` agree."""
        first = rows[0].get("timestamp") or 0
        last = rows[-1].get("timestamp") or 0
        if first == last:
            return None
        return last > first

    @staticmethod
    def _row_key(row: dict) -> Any:
        """A ccxt fill row's ``id``, or its time, market, side, amount and price where
        the venue gave no id."""
        return row.get("id") or (
            row.get("timestamp"),
            row.get("symbol"),
            row.get("side"),
            row.get("amount"),
            row.get("price"),
        )

    @staticmethod
    def _trades_of(raw_list: Any, symbol: Optional[str]) -> list:
        """Each ccxt fill row of ``raw_list`` as a ``Trade``, naming ``symbol`` where the
        row names none; a malformed row is logged and left out."""
        from .base import Trade, OrderSide

        result: list = []
        for r in raw_list or []:
            try:
                _side_str = str(r.get("side", "buy")).lower()
                _side = OrderSide.BUY if _side_str == "buy" else OrderSide.SELL
                _ts = float(r.get("timestamp", 0) or 0) / 1000.0
                _fee_dict = r.get("fee") or {}
                _fee_amt = float(_fee_dict.get("cost", 0) or 0)
                _fee_cur = str(_fee_dict.get("currency", "") or "")
                result.append(
                    Trade(
                        id=str(r.get("id", "") or ""),
                        symbol=str(r.get("symbol", symbol) or symbol),
                        side=_side,
                        amount=float(r.get("amount", 0) or 0),
                        price=float(r.get("price", 0) or 0),
                        fee=_fee_amt,
                        fee_currency=_fee_cur,
                        timestamp=_ts,
                        raw=r,
                    )
                )
            except (TypeError, ValueError, KeyError) as _exc:
                logger.warning(
                    "_trades_of: skipping malformed trade %s: %s",
                    r.get("id", "?"),
                    _exc,
                )
                continue
        return result

    async def _portfolio_uuids(self) -> list[str]:
        """Each portfolio id ``fetch_portfolios`` answers, asked until a list holds one, then held in ``_portfolio_ids``."""
        if not self._portfolio_ids:
            await self._rate_limit()
            portfolios = await self._call_sync(self._ex.fetch_portfolios)
            self._portfolio_ids = [
                str(entry.get("id")) for entry in portfolios or [] if entry.get("id")
            ]
        return self._portfolio_ids

    @staticmethod
    def _add_spot_row(rows_by_asset: dict, asset: str, row: dict) -> None:
        """Hold one breakdown ``row`` under ``asset`` in ``rows_by_asset`` as a ``SpotPosition``, adding to the row a second portfolio already holds."""
        from .base import SpotPosition

        basis = float(row.get("cost_basis", 0) or 0)
        balance = float(row.get("total_balance_crypto", 0) or 0)
        value = float(row.get("total_balance_fiat", 0) or 0)
        unrealized = float(row.get("unrealized_pnl", 0) or 0)
        avg = float(row.get("average_entry_price", 0) or 0)
        held = rows_by_asset.get(asset)
        if held is None:
            rows_by_asset[asset] = SpotPosition(
                asset=asset,
                cost_basis_usd=basis,
                avg_entry_price=avg,
                unrealized_pnl_usd=unrealized,
                balance=balance,
                value_usd=value,
                raw=dict(row),
            )
            return
        held.cost_basis_usd += basis
        held.unrealized_pnl_usd += unrealized
        held.balance += balance
        held.value_usd += value
        if held.balance > 0:
            held.avg_entry_price = held.cost_basis_usd / held.balance

    def _offers_breakdown(self) -> bool:
        """Whether this venue's ccxt instance serves ``fetch_portfolios`` and ``fetch_portfolio_details``."""
        return hasattr(self._ex, "fetch_portfolios") and hasattr(
            self._ex, "fetch_portfolio_details"
        )

    async def get_spot_positions(self) -> Optional[dict]:
        """``SpotPositions`` from each portfolio's ``fetch_portfolio_details``, held ``SPOT_POSITIONS_CACHE_SEC``; None on a raise or no answer.

        ``cash`` holds each ``FIAT_CURRENCY_CODES`` cash row, and ``total_usd`` adds every row's ``total_balance_fiat``.
        """
        from .base import SpotPositions

        self._ensure_connected()
        if not self._offers_breakdown():
            return None
        cached = self._spot_positions_cache
        if cached is not None and time.time() - cached[0] < SPOT_POSITIONS_CACHE_SEC:
            return cached[1]
        try:
            positions: dict = {}
            cash: dict = {}
            total_usd = 0.0
            answered = 0
            for uuid in await self._portfolio_uuids():
                await self._rate_limit()
                rows = await self._call_sync(self._ex.fetch_portfolio_details, uuid)
                answered += 1
                for row in rows or []:
                    asset = str(row.get("currency", "") or "")
                    if not asset:
                        continue
                    total_usd += float(row.get("total_balance_fiat", 0) or 0)
                    if not row.get("is_cash"):
                        self._add_spot_row(positions, asset, row)
                    elif asset.upper() in FIAT_CURRENCY_CODES:
                        self._add_spot_row(cash, asset.upper(), row)
        except Exception as exc:
            self._portfolio_ids = None
            logger.warning(
                "get_spot_positions: %s portfolio breakdown failed: %s",
                self._exchange_id,
                exc,
            )
            return None
        if answered == 0:
            return None
        answer = SpotPositions(positions, time.time(), cash, total_usd)
        self._spot_positions_cache = (answer.read_s, answer)
        return answer

    async def get_total_value(self) -> Optional[Any]:
        """This venue's ``VenueTotal`` from its breakdown's ``total_usd``, its ``VENUE_TOTAL_CALLS`` field, or else ``balances_value``."""
        from .venue_totals import (
            BALANCES_SOURCE,
            BREAKDOWN_SOURCE,
            VENUE_TOTAL_CALLS,
            VenueTotal,
            balances_value,
            called_total,
        )

        if self._offers_breakdown():
            positions = await self.get_spot_positions()
            total = getattr(positions, "total_usd", None)
            read_s = float(getattr(positions, "read_s", 0.0) or time.time())
            return VenueTotal(total, read_s, BREAKDOWN_SOURCE)
        call = VENUE_TOTAL_CALLS.get(self._exchange_id)
        try:
            if call is not None:
                self._ensure_connected()
                await self._rate_limit()
                raw = await self._call_sync(getattr(self._ex, call.method), call.params)
                return VenueTotal(called_total(raw, call), time.time(), call.method)
            balances = await self.get_account_balances()
            total, unpriced = balances_value(balances, await self._dollar_tickers())
        except Exception as exc:
            logger.warning(
                "get_total_value: %s total value not read: %s", self._exchange_id, exc
            )
            return VenueTotal(None, time.time(), "no answer")
        return VenueTotal(total, time.time(), BALANCES_SOURCE, unpriced)

    async def get_fill_dollars(
        self, order_id: str, currency: str
    ) -> Optional[VenueDollars]:
        """``ledger_fill_dollars`` of ``currency``'s newest ``FILL_DOLLAR_PAGE_LIMIT`` ``fetch_ledger`` entries on a ``FILL_DOLLAR_VENUES`` venue.

        None elsewhere, and None where the read raises, which the warning names.
        """
        if self._exchange_id not in FILL_DOLLAR_VENUES or not order_id or not currency:
            return None
        try:
            self._ensure_connected()
            await self._rate_limit()
            entries = await self._call_sync(
                self._ex.fetch_ledger, currency, None, FILL_DOLLAR_PAGE_LIMIT
            )
        except Exception as exc:
            logger.warning(
                "get_fill_dollars: %s List Transactions of %s not read: %s",
                self._exchange_id,
                currency,
                exc,
            )
            return None
        return ledger_fill_dollars(entries, order_id)

    async def _dollar_tickers(self) -> dict:
        """The last every-market ticker answer within ``SPOT_POSITIONS_CACHE_SEC``, else ``get_all_tickers``."""
        read_s, rows = self.every_ticker_answer()
        if rows and time.time() - read_s < SPOT_POSITIONS_CACHE_SEC:
            return rows
        return await self.get_all_tickers()

    def _join_sector_records(self) -> None:
        """Swap ccxt's loaded market table for one also holding each ``_sector_records`` record it lacks."""
        markets = getattr(self._ex, "markets", None)
        if not markets:
            return
        missing = [
            record
            for symbol, record in self._sector_records.items()
            if symbol not in markets
        ]
        if missing:
            currencies = getattr(self._ex, "currencies", None) or None
            self._ex.set_markets([*markets.values(), *missing], currencies)

    def _order_market(self, symbol: str) -> Any:
        """``symbol``'s ccxt market, read after ``_join_sector_records`` so a held equity record resolves."""
        self._join_sector_records()
        return self._ex.market(symbol)

    def _stock_params(self, symbol: str) -> dict:
        """``StockOrderForm.params`` where ``symbol`` names an ``is_stock_market`` record, else empty."""
        try:
            market = self._order_market(symbol)
        except Exception:
            return {}
        if not is_stock_market(market, self._exchange_id):
            return {}
        return dict(venue_order_form(self._exchange_id).stock.params)

    def _sector_products(self) -> dict[str, dict]:
        """The first page of each ``VENUE_CLASS_PRODUCT_TYPES`` list this venue
        serves, read through ``fetch_product_page`` with no credential."""
        asked = VENUE_CLASS_PRODUCT_TYPES.get(self._exchange_id) or {}
        found: dict[str, dict] = {}
        for product_type in sorted(set(asked.values())):
            try:
                records, _following = fetch_product_page(
                    self._exchange_id, self._ex, product_type
                )
            except Exception as exc:
                logger.warning(
                    "%s served no %s products: %s", self._exchange_id, product_type, exc
                )
                continue
            for record in records:
                if is_listed_market(record):
                    found[str(record["symbol"])] = record
        for record in fetch_stock_markets(self._exchange_id, self._ex):
            if is_listed_market(record):
                found.setdefault(str(record["symbol"]), record)
        return found

    async def queue_read(
        self, step: Callable[..., Any], *args: Any
    ) -> tuple[Any, float]:
        """The answer of ``step`` on ``args``, asked behind every queued order once
        ``await_bulk_read_slot`` admits it, and the worker's seconds."""
        name = str(getattr(step, "__name__", "") or "")
        if not name.startswith(READ_CALL_PREFIX):
            raise ValueError(
                f"{name or step!r} does not open with {READ_CALL_PREFIX!r}, so it "
                "would go ahead of every queued order"
            )
        await self.await_bulk_read_slot()
        answer, timing = await self._call_sync_timed(step, *args)
        return answer, timing.served_ms / 1000.0

    @_with_retry()
    async def get_markets(self) -> list[AssetInfo]:
        self._ensure_connected()
        if self._markets_cache is not None:
            return self._markets_cache
        self._sector_records = self._sector_products()
        self._join_sector_records()
        records = listed_records(self._ex.markets, self._sector_records)
        markets = market_infos(self._exchange_id, self._ex, records)
        self._markets_cache = markets
        if not markets:
            # The count tells an empty market map from one whose every market
            # is inactive.
            logger.warning(
                "%s served no active market out of %d market records",
                self._exchange_id,
                len(getattr(self._ex, "markets", None) or {}),
            )
        return markets

    async def get_asset_logo_url(self, currency: str) -> str:
        """Return a CDN URL for the asset's logo."""
        return _LOGO_FALLBACK.format(symbol=currency.upper())

    @staticmethod
    def _parse_order(raw: dict) -> Order:
        """Convert a CCXT order dict to an :class:`Order`.

        Side, type and status use ``or`` rather than a ``get`` default: CCXT
        returns an explicit ``None`` for them, which a default never replaces.
        """
        status_map = {
            "open": OrderStatus.OPEN,
            "closed": OrderStatus.FILLED,
            "canceled": OrderStatus.CANCELLED,
            "cancelled": OrderStatus.CANCELLED,
            "expired": OrderStatus.CANCELLED,
            "rejected": OrderStatus.FAILED,
        }
        # HTX answers ``ioc`` for its buy-ioc and sell-ioc immediate-or-cancel limit orders.
        type_map = {"ioc": OrderType.IOC_LIMIT}
        fee_info = raw.get("fee") or {}
        _type_word = str(raw.get("type") or "limit")
        # CCXT omits `average` on some venues; derive it from cost / filled.
        _avg = raw.get("average")
        _filled = float(raw.get("filled", 0) or 0)
        if _avg in (None, "", 0) and _filled > 0:
            _cost = float(raw.get("cost", 0) or 0)
            _avg = (_cost / _filled) if _cost > 0 else 0.0
        return Order(
            id=str(raw.get("id") or ""),
            symbol=str(raw.get("symbol") or ""),
            side=OrderSide(raw.get("side") or "buy"),
            type=type_map.get(_type_word) or OrderType(_type_word),
            amount=float(raw.get("amount", 0) or 0),
            price=float(raw.get("price", 0) or 0),
            filled=_filled,
            remaining=float(raw.get("remaining", 0) or 0),
            status=status_map.get(raw.get("status") or "", OrderStatus.OPEN),
            timestamp=float(raw.get("timestamp", 0) or 0) / 1000,
            fee=float(fee_info.get("cost", 0) or 0),
            fee_currency=str(fee_info.get("currency") or ""),
            average=float(_avg or 0),
            raw=raw,
        )


def create_connector(exchange_id: str) -> CCXTConnector:
    """Return a connector for *exchange_id*."""
    return CCXTConnector(exchange_id)


def list_supported_exchanges() -> list[dict[str, str | bool]]:
    """Return every registry entry with its name, credential shape and status."""
    return [
        {
            "id": eid,
            "name": eid.capitalize(),
            "requires_passphrase": eid in PASSPHRASE_EXCHANGES,
            "verified": eid in VERIFIED_EXCHANGES,
            "us_ip_blocked": eid in US_IP_BLOCKED_EXCHANGES,
            "label": exchange_label(eid),
        }
        for eid in SUPPORTED_EXCHANGES
    ]


def restriction_note(exchange_id: str) -> str:
    """Name the refusal *exchange_id* carries, which exchange_label and sync_connect read."""
    if exchange_id in US_IP_BLOCKED_EXCHANGES:
        return US_IP_BLOCKED_NOTE
    if exchange_id in US_ACCOUNT_RESTRICTED_EXCHANGES:
        return US_ACCOUNT_RESTRICTED_NOTE
    return ""


def exchange_label(exchange_id: str) -> str:
    """Return the picker label for *exchange_id*, carrying its status notes."""
    label = exchange_id.capitalize()
    notes: list[str] = []
    refusal = restriction_note(exchange_id)
    if refusal:
        notes.append(refusal)
    elif exchange_id not in VERIFIED_EXCHANGES:
        notes.append("untested")
    if exchange_id in PASSPHRASE_EXCHANGES:
        notes.append("passphrase required")
    if notes:
        label += f" ({', '.join(notes)})"
    return label


def requires_passphrase(exchange_id: str) -> bool:
    """Return True if the exchange requires an API passphrase."""
    return exchange_id in PASSPHRASE_EXCHANGES
