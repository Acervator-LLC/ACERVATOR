"""Abstract exchange interface.

``ExchangeInterface`` declares the methods a connector class implements.
``Ticker``, ``OrderBook``, ``Order``, ``Trade``, ``Balance`` and ``AssetInfo``
are the records those methods return, and ``MarketRules`` carries the order
rules ``AssetInfo`` reports for one market.
"""

from __future__ import annotations

import asyncio
import functools
import math
import threading
from abc import ABC, abstractmethod
from collections.abc import Coroutine, Hashable
from contextvars import ContextVar
from dataclasses import dataclass, field
from decimal import (
    Decimal,
    InvalidOperation,
    ROUND_CEILING,
    ROUND_FLOOR,
    ROUND_HALF_UP,
)
from enum import Enum
from typing import Any, Callable, Optional, TypeVar, cast

from ..core.price_age import ReadMoment

#: Seconds in one day, the grain ``MarketRules.days_to_expiry`` answers in and
#: the grain a venue's ``settlement_days`` is stated in.
SETTLEMENT_DAY_SECONDS = 86400.0

#: An async function ``order_turn`` or ``read_turn`` decorates, its type kept.
Step = TypeVar("Step", bound=Callable[..., Coroutine[Any, Any, Any]])

#: The coroutine function ``SharedCall.ask`` runs, handed the ``went_out`` its request calls.
Start = Callable[[Callable[[], None]], Coroutine[Any, Any, Any]]

# The task inside an ``order_turn`` step, None outside one.
_ORDER_TASK: ContextVar[Optional[asyncio.Task]] = ContextVar("order_task", default=None)


def in_order_turn() -> bool:
    """True where this task is the one inside an ``order_turn`` step, outside any
    ``read_turn`` step of it."""
    task = _ORDER_TASK.get()
    return task is not None and task is asyncio.current_task()


def _marked(run: Step, order: bool) -> Step:
    """``run`` with ``_ORDER_TASK`` held at its own task for an ``order``, else None."""

    @functools.wraps(run)
    async def marked(*args: Any, **kwargs: Any) -> Any:
        token = _ORDER_TASK.set(asyncio.current_task() if order else None)
        try:
            return await run(*args, **kwargs)
        finally:
            _ORDER_TASK.reset(token)

    return cast(Step, marked)


def order_turn(run: Step) -> Step:
    """Decorate one step of an order, whose venue calls a connector's queue starts ahead
    of every read outside a step."""
    return _marked(run, order=True)


def read_turn(run: Step) -> Step:
    """Decorate a read no order waits on, so ``in_order_turn`` is False inside it."""
    return _marked(run, order=False)


class AskAgain(Exception):
    """Raised to a joined ask whose ``SharedCall`` call sent no request, or whose starter stopped waiting."""


@dataclass(eq=False)
class _OpenCall:
    """One ``SharedCall`` call: its ``answer`` and whether its request is ``out``."""

    answer: asyncio.Future
    out: bool = False


class SharedCall:
    """One venue call each ``ask`` of a key shares until ``went_out`` marks its request sent."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._open: dict[tuple[Hashable, bool], _OpenCall] = {}

    async def ask(self, key: Hashable, start: Start) -> Any:
        """What the call of ``key`` answers; ``start`` sends it and calls ``went_out`` as its request goes out."""
        order_line = in_order_turn()
        while True:
            joined = self._joinable(key, order_line)
            if joined is None:
                return await self._send(key, order_line, start)
            await asyncio.wait({joined.answer})
            try:
                return joined.answer.result()
            except AskAgain:
                continue

    def _joinable(self, key: Hashable, order_line: bool) -> Optional[_OpenCall]:
        """The call of ``key`` not yet ``out``: an order step's in the order line, a read's in either."""
        lines = (True,) if order_line else (True, False)
        with self._guard:
            for line in lines:
                held = self._open.get((key, line))
                if held is not None and not held.out:
                    return held
        return None

    async def _send(self, key: Hashable, order_line: bool, start: Start) -> Any:
        """Run ``start`` and hand its answer, or ``AskAgain`` where nothing was sent, to each joined ask."""
        slot = (key, order_line)
        call = _OpenCall(asyncio.get_running_loop().create_future())
        with self._guard:
            self._open[slot] = call

        def went_out() -> None:
            with self._guard:
                call.out = True
                if self._open.get(slot) is call:
                    del self._open[slot]

        try:
            answer = await start(went_out)
        except BaseException as raised:
            with self._guard:
                sent = call.out
            went_out()
            shared = raised if sent and isinstance(raised, Exception) else AskAgain()
            call.answer.set_exception(shared)
            call.answer.exception()
            raise
        went_out()
        call.answer.set_result(answer)
        return answer


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    # CCXTConnector.place_order sends IOC_LIMIT in the shape the venue's VenueOrderForm names.
    IOC_LIMIT = "ioc_limit"


class OrderStatus(str, Enum):
    OPEN = "open"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class Ticker:
    """Price snapshot, as ``get_ticker`` returns it, and ``read_at``, the moment the
    venue answered it."""

    symbol: str
    bid: float
    ask: float
    last: float
    volume_24h: float
    timestamp: float
    read_at: ReadMoment = field(default_factory=ReadMoment.now)


class TickerRows(dict):
    """Raw ticker rows by symbol, as ``get_all_tickers`` returns them, and ``read_at``,
    the moment the venue answered them."""

    def __init__(self, rows: dict, read_at: ReadMoment) -> None:
        super().__init__(rows)
        self.read_at = read_at


@dataclass
class OrderBook:
    """Orderbook levels for ``symbol``."""

    symbol: str
    bids: list[tuple[float, float]]  # [(price, amount), ...]
    asks: list[tuple[float, float]]
    timestamp: float


@dataclass
class Order:
    """A placed or historical order, as ``place_order`` returns it."""

    id: str
    symbol: str
    side: OrderSide
    type: OrderType
    amount: float
    price: float
    filled: float = 0.0
    remaining: float = 0.0
    status: OrderStatus = OrderStatus.OPEN
    timestamp: float = 0.0
    fee: float = 0.0
    fee_currency: str = ""
    # _execute_buy and _execute_sell read average first as the fill price.
    average: float = 0.0
    raw: dict = field(default_factory=dict)  # Original exchange response


@dataclass
class Trade:
    """Historical trade record from the exchange.

    ``ExchangeInterface.get_my_trades`` returns a list of these records.
    """

    id: str
    symbol: str  # e.g., "CHIP/USD"
    side: OrderSide
    amount: float  # base asset units
    price: float  # quote per base
    fee: float = 0.0  # in fee_currency
    fee_currency: str = ""
    timestamp: float = 0.0  # unix seconds
    raw: dict = field(default_factory=dict)


@dataclass
class Balance:
    """Wallet balance for a single currency.

    ``absent`` is True only when the exchange response omitted ``currency``,
    and False when the exchange reported it as zero.
    """

    currency: str
    free: float
    used: float
    total: float
    absent: bool = False


#: The margin mode that keeps a contract position's collateral apart from every other position.
MARGIN_ISOLATED = "isolated"

#: The margin mode that shares one account's collateral across its contract positions.
MARGIN_CROSS = "cross"

#: The margin modes ``ContractMargin.mode`` holds.
MARGIN_MODES: tuple[str, ...] = (MARGIN_ISOLATED, MARGIN_CROSS)

#: The most conservative whole leverage, 1x, the lowest ``ContractMargin.leverage`` holds.
CONSERVATIVE_LEVERAGE: int = 1


@dataclass(frozen=True)
class ContractMargin:
    """The leverage and margin mode ``CCXTConnector.place_order`` sets on a contract market before its order."""

    leverage: int
    mode: str

    def __post_init__(self) -> None:
        """Raise ``ValueError`` unless ``leverage`` is a whole int from 1x and ``mode`` is in ``MARGIN_MODES``."""
        if type(self.leverage) is not int or self.leverage < CONSERVATIVE_LEVERAGE:
            raise ValueError(
                f"a contract leverage is a whole 1x or more: {self.leverage!r}"
            )
        if self.mode not in MARGIN_MODES:
            raise ValueError(f"a margin mode is one of {MARGIN_MODES}: {self.mode!r}")


@dataclass(frozen=True)
class MarketRules:
    """The order rules a venue publishes for one market.

    ``None`` is a rule the venue did not publish, never a rule of zero, and
    ``read`` is False when no market record was obtained at all.
    """

    min_amount: Optional[float] = None  # size units, contracts on a contract market
    min_cost: Optional[float] = None  # quote units
    amount_increment: Optional[float] = None  # size units a size steps by
    price_increment: Optional[float] = None  # quote units a price steps by
    price_tiers: Optional[tuple] = None  # (below, step) pairs before price_increment
    quote_increment: Optional[float] = None  # quote units a cash amount steps by
    contract_size: Optional[float] = None  # base units one contract stands for
    session: Optional[str] = None  # the session name the venue publishes
    buy_size_shapes: Optional[frozenset] = None  # size shapes a buy may name
    sell_size_shapes: Optional[frozenset] = None  # size shapes a sell may name
    order_types: Optional[str] = None  # the order types the venue declares
    clearing_venue: Optional[str] = None  # the venue the product clears on
    view_only: Optional[bool] = None  # the venue publishes it for reading alone
    expiry_ms: Optional[float] = None  # epoch ms the venue closes the contract on
    settlement_days: Optional[float] = None  # days the venue takes to settle a sale
    leverage_max: Optional[float] = None  # the venue's published leverage ceiling
    read: bool = True

    @property
    def expires(self) -> bool:
        """True while ``expiry_ms`` is a finite positive epoch, and False for the
        None a venue publishing no expiry carries."""
        if self.expiry_ms is None:
            return False
        try:
            held = float(self.expiry_ms)
        except (TypeError, ValueError):
            return False
        return math.isfinite(held) and held > 0.0

    def days_to_expiry(self, moment_s: float) -> Optional[float]:
        """Days from ``moment_s`` to ``expiry_ms``, negative once it has passed.

        None while ``expires`` is False or ``moment_s`` is not a finite number.
        """
        held = self.expiry_ms
        if held is None or not self.expires:
            return None
        if type(moment_s) not in (int, float):
            return None
        moment = float(moment_s)
        if not math.isfinite(moment):
            return None
        return (float(held) / 1000.0 - moment) / SETTLEMENT_DAY_SECONDS

    def price_step(self, price: float) -> Optional[float]:
        """The step of the lowest ``price_tiers`` pair whose price lies above ``price``, else ``price_increment``."""
        for below, step in sorted(self.price_tiers or ()):
            if price < below:
                return step
        return self.price_increment

    def price_on_tick(self, price: float) -> Optional[float]:
        """``price`` moved to the nearest ``price_step`` step, and None
        while the venue published no tick or ``price`` is not finite."""
        try:
            if not math.isfinite(price):
                return None
            increment = self.price_step(price)
            if increment is None or not math.isfinite(increment) or increment <= 0.0:
                return None
            step = Decimal(repr(increment))
            steps = (Decimal(repr(price)) / step).to_integral_value(
                rounding=ROUND_HALF_UP
            )
            return float(steps * step)
        except (ArithmeticError, InvalidOperation, TypeError, ValueError):
            return None

    @property
    def smallest_amount(self) -> Optional[float]:
        """The smallest amount the venue accepts: ``min_amount`` ceiled onto
        ``amount_increment``, whichever of the two it published alone, or None
        when it published neither."""
        increment = self.amount_increment
        stepped = increment is not None and math.isfinite(increment) and increment > 0.0
        if self.min_amount is None:
            return increment if stepped else None
        if not stepped:
            return self.min_amount
        try:
            step = Decimal(repr(increment))
            steps = (Decimal(repr(self.min_amount)) / step).to_integral_value(
                rounding=ROUND_CEILING
            )
            return float(steps * step)
        except (ArithmeticError, InvalidOperation, TypeError, ValueError):
            return self.min_amount

    def steps_below_minimum(self, amount: float) -> bool:
        """True when ``amount`` floored onto ``amount_increment`` falls under
        ``min_amount`` ceiled to the same step, and False when the venue
        published no minimum."""
        if self.min_amount is None:
            return False
        increment = self.amount_increment
        if increment is None or not math.isfinite(increment) or increment <= 0.0:
            return amount < self.min_amount
        try:
            step = Decimal(repr(increment))
            amount_steps = (Decimal(repr(amount)) / step).to_integral_value(
                rounding=ROUND_FLOOR
            )
            minimum_steps = (Decimal(repr(self.min_amount)) / step).to_integral_value(
                rounding=ROUND_CEILING
            )
        except (ArithmeticError, InvalidOperation, TypeError, ValueError):
            return amount < self.min_amount
        return amount_steps < minimum_steps


@dataclass
class AssetInfo:
    """Market metadata, as ``get_markets`` returns it."""

    symbol: str  # e.g. "BTC/USDT"
    base: str  # e.g. "BTC"
    quote: str  # e.g. "USDT"
    rules: MarketRules
    maker_fee: float
    taker_fee: float
    active: bool = True
    logo_url: str = ""


@dataclass
class SpotPosition:
    """One open spot position as the venue reports it: each figure is the venue's own, or None."""

    asset: str
    cost_basis_usd: Optional[float]
    avg_entry_price: Optional[float]
    unrealized_pnl_usd: Optional[float]
    balance: Optional[float] = 0.0
    value_usd: Optional[float] = 0.0
    raw: dict = field(default_factory=dict)


@dataclass(frozen=True)
class VenueDollars:
    """The dollars ``usd`` a venue states for ``units`` of the coin one order moved."""

    usd: float
    units: float


class SpotPositions(dict):
    """``SpotPosition`` rows by asset with ``read_s``, fiat ``cash`` rows by code, and ``total_usd``, every row's dollars added."""

    def __init__(
        self,
        rows: dict,
        read_s: float,
        cash: Optional[dict] = None,
        total_usd: Optional[float] = None,
    ) -> None:
        super().__init__(rows)
        self.read_s = read_s
        self.cash = dict(cash or {})
        self.total_usd = total_usd


class OrderHeld(Exception):
    """An order stopped before its venue; the text is what ``hold_reason`` answered."""


class OrderRefused(Exception):
    """An order no venue holds: ``_refuse_order`` or a connector refused it before its
    order request left, or the venue answered it with a status ``answer_error`` reads
    as a refusal."""


class RefusedBeforeSend:
    """A ``with`` block that raises ``OrderRefused`` carrying the text of a
    ``ValueError`` raised inside it, the work before an order request leaves."""

    def __enter__(self) -> "RefusedBeforeSend":
        return self

    def __exit__(self, kind: Any, exc: Any, trace: Any) -> None:
        del kind, trace
        if isinstance(exc, ValueError):
            raise OrderRefused(str(exc)) from exc


def answer_error(
    said: str, status: int, refusals: Any, plain: Callable[[str], Exception]
) -> Exception:
    """``OrderRefused`` of ``said`` where ``status`` is one of ``refusals``, the
    answers a venue's documentation names a refusal, else ``plain`` of ``said``."""
    return OrderRefused(said) if status in refusals else plain(said)


def no_order_hold() -> str:
    """The ``hold_reason`` of a caller no hold applies to."""
    return ""


def refuse_held_order(hold_reason: Callable[[], str]) -> None:
    """Raise ``OrderHeld`` when ``hold_reason`` answers text, and return otherwise."""
    reason = hold_reason()
    if reason:
        raise OrderHeld(reason)


class ExchangeInterface(ABC):
    """The contract a connector class implements.

    Every method is abstract except ``get_my_trades`` and
    ``get_order_by_client_id``, which raise ``NotImplementedError`` unless a subclass
    overrides them, ``get_spot_positions`` and ``get_total_value``, which return None
    unless overridden, ``await_bulk_read_slot`` and ``prepare_order``, which wait for
    nothing until a subclass overrides them, and ``send_order``, which no connector
    overrides.
    """

    @property
    @abstractmethod
    def exchange_id(self) -> str:
        """Short venue id, e.g. ``'binance'``, paired with ``display_name``."""

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Readable venue name for ``exchange_id``, e.g. ``'Binance'``."""

    @abstractmethod
    async def connect(
        self, api_key: str, api_secret: str, passphrase: str = ""
    ) -> None:
        """Open the exchange session and make ``is_connected`` True."""
        del api_key, api_secret, passphrase

    @abstractmethod
    async def disconnect(self) -> None:
        """Close the exchange session and make ``is_connected`` False."""

    @property
    @abstractmethod
    def is_connected(self) -> bool:
        """True after ``connect`` and False after ``disconnect``."""

    @abstractmethod
    async def get_ticker(self, symbol: str) -> Ticker:
        """Return the current ``Ticker`` for ``symbol``."""
        del symbol
        raise NotImplementedError

    @abstractmethod
    async def get_orderbook(self, symbol: str, limit: int = 20) -> OrderBook:
        """Return an ``OrderBook`` for ``symbol`` with ``limit`` levels a side."""
        del symbol, limit
        raise NotImplementedError

    @abstractmethod
    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list[list[float]]:
        """Return rows ``[timestamp_ms, open, high, low, close, volume]``.

        ``timeframe`` names the candle interval, ``limit`` the row count, and
        ``since`` the epoch milliseconds the rows start at.
        """
        del symbol, timeframe, limit, since
        raise NotImplementedError

    @abstractmethod
    async def get_balances(self) -> dict[str, Balance]:
        """Return one ``Balance`` per currency the exchange reports."""

    @abstractmethod
    async def get_balance(self, currency: str) -> Balance:
        """Return the ``Balance`` for ``currency``.

        A currency the exchange does not report gives a zeroed ``Balance``
        with ``absent`` True.
        """
        del currency
        raise NotImplementedError

    async def prepare_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        amount: float,
        price: Optional[float] = None,
    ) -> Optional[float]:
        """Run every wait ``place_order`` needs ahead of its send, and answer the price
        it sends; this body waits for nothing and answers ``price``."""
        del symbol, side, order_type, amount
        return price

    async def send_order(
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
        """Run ``prepare_order``, read ``hold_reason``, then run ``place_order``, the one
        route ``BotContainer.guarded_place_order`` sends by; ``OrderHeld`` means nothing
        was sent."""
        ready_price = await self.prepare_order(symbol, side, order_type, amount, price)
        refuse_held_order(hold_reason)
        return await self.place_order(
            symbol,
            side,
            order_type,
            amount,
            ready_price,
            client_order_id,
            hold_reason,
            margin,
        )

    @abstractmethod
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
        """Submit an order and return the resulting ``Order``.

        ``price`` is required for ``OrderType.LIMIT`` and ``OrderType.IOC_LIMIT``;
        an implementation may ignore ``client_order_id``, ``hold_reason`` and
        ``margin`` but must accept them, and ``hold_reason`` serves a send that waits
        in a queue here.
        """
        del symbol, side, order_type, amount, price, client_order_id, hold_reason
        del margin
        raise NotImplementedError

    async def get_order_by_client_id(
        self, client_order_id: str, symbol: str, sent_at: float
    ) -> Order:
        """The order the venue holds under ``client_order_id``, sent at ``sent_at`` epoch
        seconds; a connector with no such read raises ``NotImplementedError``."""
        del client_order_id, symbol, sent_at
        raise NotImplementedError

    @abstractmethod
    async def cancel_order(self, order_id: str, symbol: str) -> Order:
        """Cancel the order ``order_id`` and return it."""
        del order_id, symbol
        raise NotImplementedError

    @abstractmethod
    async def get_order(self, order_id: str, symbol: str) -> Order:
        """Return the ``Order`` for ``order_id``."""
        del order_id, symbol
        raise NotImplementedError

    @abstractmethod
    async def get_open_orders(self, symbol: Optional[str] = None) -> list[Order]:
        """Return the ``OrderStatus.OPEN`` orders, narrowed by ``symbol``."""
        del symbol
        raise NotImplementedError

    async def get_my_trades(
        self, symbol: str, since: Optional[float] = None, limit: Optional[int] = None
    ) -> list:
        """Return the ``Trade`` fills for ``symbol``.

        ``since`` is a unix-seconds floor and ``limit`` caps the count; this
        body raises ``NotImplementedError`` until a subclass overrides it.
        """
        del symbol, since, limit
        raise NotImplementedError(
            f"{type(self).__name__} does not implement get_my_trades"
        )

    def shares_fill_calls(self) -> bool:
        """True where ``get_fills`` can serve several markets from one venue call; this body answers False."""
        return False

    def fills_span_start(self, since_s: float, now_s: float) -> Optional[float]:
        """Where a paged fills read from ``since_s`` at ``now_s`` starts on a venue read in spans; this body answers None."""
        del since_s, now_s
        return None

    async def get_fills(
        self,
        symbols: list[str],
        since: float,
        limit: Optional[int] = None,
        params: Optional[dict] = None,
    ) -> dict[str, list]:
        """Each of ``symbols``'s ``get_my_trades`` answer that one venue call serves, by symbol; this body serves none."""
        del symbols, since, limit, params
        return {}

    async def await_bulk_read_slot(self, budget_sec: float = 0.0) -> float:
        """Yield until this venue's call queue has room for a bulk read.

        A bulk reader such as ``fetch_all_history_chunked`` awaits this before
        each venue call so its run does not starve the venue's other readers.
        This body waits for nothing and answers 0.0; a connector that
        serialises its calls overrides it.
        """
        del budget_sec
        return 0.0

    @staticmethod
    def credential_refusal(api_key: str, api_secret: str, phrase: str) -> str:
        """Why this venue cannot sign a request with these credentials, empty
        where it can.

        ``api_validator.validate_credentials`` reads this where the venue
        publishes no read path to check a credential against; this body
        refuses nothing until a subclass overrides it.
        """
        del api_key, api_secret, phrase
        return ""

    async def get_spot_positions(self) -> Optional[dict[str, "SpotPosition"]]:
        """Return the venue's open spot positions keyed by asset, or None.

        None means the venue reports no position figures; this body returns
        None until a subclass overrides it.
        """
        return None

    async def get_total_value(self) -> Optional[Any]:
        """The venue's own total value as a ``VenueTotal``, or None where this connector reads none."""
        return None

    async def get_fill_dollars(
        self, order_id: str, currency: str
    ) -> Optional[VenueDollars]:
        """The ``VenueDollars`` this venue states for the ``currency`` order ``order_id`` moved, or None where this connector reads none."""
        del order_id, currency
        return None

    @abstractmethod
    async def get_markets(self) -> list[AssetInfo]:
        """Return one ``AssetInfo`` per tradeable market."""

    @abstractmethod
    async def get_asset_logo_url(self, currency: str) -> str:
        """Return a logo URL for ``currency``, or an empty string."""
        del currency
        raise NotImplementedError
