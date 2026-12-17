"""
broker_exchange.py — one broker published under the exchange contract.

``BrokerExchange`` holds a ``BrokerBase`` and answers ``ExchangeInterface``, so
``BotContainer`` takes a broker venue's connector through the one order path
every venue uses. ``MainWindow._connect_broker_for_bot`` builds one per broker
and hands it to the bot. The two classes publish six members under one name
with different contracts — ``connect``, ``place_order``, ``get_order``,
``get_order_by_client_id``, ``get_open_orders`` and ``cancel_order`` — so one
object cannot publish both and a holder is what reconciles them.
"""

from __future__ import annotations

import logging
import math
import time
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from ..exchange.base import (
    AssetInfo,
    Balance,
    ExchangeInterface,
    Order,
    OrderBook,
    OrderSide,
    OrderStatus,
    OrderType,
    SpotPosition,
    SpotPositions,
    Ticker,
    Trade,
    no_order_hold,
    refuse_held_order,
)
from .broker_base import (
    BrokerBase,
    OrderSide as BrokerOrderSide,
    OrderType as BrokerOrderType,
    TimeInForce,
    broker_paper_route,
    published_figure,
)

logger = logging.getLogger("acervator.stocks")

#: The broker side each exchange side names, mapped by member and not by
#: spelling: the two vocabularies are separate enums.
BROKER_SIDES = {
    OrderSide.BUY: BrokerOrderSide.BUY,
    OrderSide.SELL: BrokerOrderSide.SELL,
}

#: The broker order type and time in force each exchange order type names.
#: ``IOC_LIMIT`` is the limit order a venue cancels on the spot, which is what
#: ``ExchangeInterface.place_order`` declares it to be. A plain limit order
#: names ``TimeInForce.GTC``, so a resting ladder rung does not die at a session
#: close, and a market order names ``TimeInForce.DAY``, the default
#: ``BrokerBase.place_order`` already carries.
BROKER_ORDER_TYPES = {
    OrderType.MARKET: (BrokerOrderType.MARKET, TimeInForce.DAY),
    OrderType.LIMIT: (BrokerOrderType.LIMIT, TimeInForce.GTC),
    OrderType.IOC_LIMIT: (BrokerOrderType.LIMIT, TimeInForce.IOC),
}

#: The exchange order type a broker's own reply reads back as. The three broker
#: types with no exchange member are absent, and ``exchange_order_type`` reads
#: those from whether the reply named a limit price.
EXCHANGE_ORDER_TYPES = {
    BrokerOrderType.MARKET: OrderType.MARKET,
    BrokerOrderType.LIMIT: OrderType.LIMIT,
}

#: The exchange status each status word a broker publishes reads as. A word no
#: row holds reads ``OrderStatus.OPEN``, so an unrecognised state is still
#: waited on and no fill is booked that the venue never reported.
ORDER_STATUSES = {
    "new": OrderStatus.OPEN,
    "open": OrderStatus.OPEN,
    "accepted": OrderStatus.OPEN,
    "pending_new": OrderStatus.OPEN,
    "queued": OrderStatus.OPEN,
    "confirmed": OrderStatus.OPEN,
    "held": OrderStatus.OPEN,
    "partially_filled": OrderStatus.PARTIALLY_FILLED,
    "partial": OrderStatus.PARTIALLY_FILLED,
    "filled": OrderStatus.FILLED,
    "canceled": OrderStatus.CANCELLED,
    "cancelled": OrderStatus.CANCELLED,
    "rejected": OrderStatus.FAILED,
    "expired": OrderStatus.FAILED,
    "failed": OrderStatus.FAILED,
}

#: Why an order was not sent. Each names the venue and what it could not shape,
#: and each reads the way ``BotContainer.guarded_place_order``'s own refusals do.
NO_ORDER_TYPE = (
    "{venue} publishes no order type for {order_type!r}, so no order is sent"
)
NO_ORDER_SIDE = "{venue} publishes no order side for {side!r}, so no order is sent"
NO_ORDER_SIZE = (
    "{venue} {side} {symbol} size is not a finite positive number: {amount!r}, "
    "so no order is sent"
)
NO_LIMIT_PRICE = (
    "{venue} {side} {symbol} is a limit order and no finite positive price was "
    "named, so no order is sent"
)
PREPARE_REFUSED = "{venue} stopped the order before its order request: {said}"

#: Why a read by client order id refused the broker's answer.
WRONG_CLIENT_ORDER = (
    "{venue} answered client order id {asked} with the order under {named}"
)

#: The log line ``spot_rows`` writes for an asset more than one position row names.
SHARED_ASSET = "%s positions: %d rows name %s, so its figures read absent"

#: Why a reading an exchange takes has no broker answer at all. Each is raised
#: and never answered, so nothing reads a figure the venue never published.
NO_FILL_HISTORY = "{venue} publishes no filled-trade history"

#: The size of a quote's one book level: a broker quote names a best bid and
#: ask and no size.
QUOTE_LEVEL_QUANTITY = 0.0

#: Why a session did not open, carrying the broker's own refusal word for word.
SESSION_REFUSED = "{venue} session did not open: {refusal}"

#: The field one broker fill record names its execution moment under, which
#: ``broker_trade`` reads through ``bar_epoch_ms`` as an ISO 8601 moment.
FILL_MOMENT_FIELD = "transaction_time"

#: The fields one broker fill record names its own fee under. Interactive
#: Brokers publishes a ``commission`` on every one of the 28 fields its own
#: execution record carries, "Commissions incurred by the execution", and
#: ``ibkr_connector.fill_record`` maps it onto these two names. A broker naming
#: neither keeps the zero fee Alpaca's and Robinhood's own records leave.
FILL_FEE_FIELD = "fee"
FILL_FEE_CURRENCY_FIELD = "fee_currency"


def finite_number(value: Any) -> float:
    """``value`` as a float when it is a finite int or float, else 0.0.

    Every figure a broker reply carries passes through here, and a missing or
    unreadable one answers 0.0.
    """
    if type(value) not in (int, float):
        return 0.0
    held = float(value)
    return held if math.isfinite(held) else 0.0


def quote_levels(price: Any) -> list[tuple[float, float]]:
    """One ``(price, QUOTE_LEVEL_QUANTITY)`` book level for a quote ``price`` above zero, else none."""
    level = finite_number(price)
    return [(level, QUOTE_LEVEL_QUANTITY)] if level > 0.0 else []


def decimal_number(value: Any) -> float:
    """``value`` as a float when it is a finite number or a decimal string, else
    0.0.

    A broker writes a fill's size and price as decimal strings, so a string is a
    published figure and ``finite_number`` alone would read every one as zero.
    """
    if type(value) is str:
        try:
            held = float(value)
        except ValueError:
            return 0.0
        return held if math.isfinite(held) else 0.0
    return finite_number(value)


def order_size(value: Any) -> Optional[float]:
    """``value`` as a finite positive float, and None for anything else.

    ``BrokerExchange.place_order`` refuses on None and sends no order.
    """
    if type(value) not in (int, float):
        return None
    held = float(value)
    if not math.isfinite(held) or held <= 0.0:
        return None
    return held


def bar_epoch_ms(stamp: Any) -> Optional[float]:
    """One broker bar's ISO 8601 moment as epoch milliseconds, and None where
    ``stamp`` cannot be read.

    A moment carrying no offset is read as UTC, which keeps every candle off
    this machine's own zone.
    """
    if isinstance(stamp, str) and stamp:
        try:
            read = datetime.fromisoformat(stamp)
        except ValueError:
            return None
        if read.tzinfo is None:
            read = read.replace(tzinfo=timezone.utc)
        return read.timestamp() * 1000.0
    return None


def candle_rows(bars: Any) -> list[list[Any]]:
    """Every bar of ``bars`` as one ``[timestamp_ms, open, high, low, close,
    volume]`` row, in the order the broker answered them.

    A bar whose moment ``bar_epoch_ms`` cannot read is dropped, and the dropped
    count is logged.
    """
    rows: list[list[Any]] = []
    dropped = 0
    for bar in bars or []:
        if not isinstance(bar, dict):
            dropped += 1
            continue
        moment = bar_epoch_ms(bar.get("timestamp"))
        if moment is None:
            dropped += 1
            continue
        rows.append(
            [
                moment,
                published_figure(bar.get("open")),
                published_figure(bar.get("high")),
                published_figure(bar.get("low")),
                published_figure(bar.get("close")),
                published_figure(bar.get("volume")),
            ]
        )
    if dropped:
        logger.warning(
            "dropped %d of %d broker bar(s) whose moment could not be read",
            dropped,
            dropped + len(rows),
        )
    return rows


def exchange_order_type(order_type: Any, limit_price: Any) -> OrderType:
    """The ``OrderType`` one broker order reply reads back as, from
    ``EXCHANGE_ORDER_TYPES``.

    A stop, stop-limit or trailing-stop reply holds no ``OrderType`` member and
    reads as ``OrderType.LIMIT`` where it named a limit price and
    ``OrderType.MARKET`` where it named none.
    """
    held = EXCHANGE_ORDER_TYPES.get(order_type)
    if held is not None:
        return held
    return OrderType.LIMIT if finite_number(limit_price) > 0.0 else OrderType.MARKET


def exchange_order_status(status: Any) -> OrderStatus:
    """The ``OrderStatus`` one broker status word reads as, and
    ``OrderStatus.OPEN`` for a word ``ORDER_STATUSES`` does not hold."""
    return ORDER_STATUSES.get(str(status or "").strip().lower(), OrderStatus.OPEN)


def exchange_order(placed: Any, symbol: str = "") -> Order:
    """One broker ``StockOrder`` as an ``Order``, with ``symbol`` naming the
    market where the reply named none.

    A broker publishes no fee on an order, so ``fee`` is 0.0 and
    ``fee_currency`` is empty, and the reply's own fields ride in ``raw``,
    ``client_order_id`` among them.
    """
    quantity = finite_number(getattr(placed, "quantity", 0.0))
    filled = finite_number(getattr(placed, "filled_qty", 0.0))
    remaining = quantity - filled
    side_word = (
        str(getattr(getattr(placed, "side", None), "value", "")) or OrderSide.BUY.value
    )
    return Order(
        id=str(getattr(placed, "order_id", "") or ""),
        symbol=str(getattr(placed, "symbol", "") or symbol),
        side=OrderSide(side_word),
        type=exchange_order_type(
            getattr(placed, "order_type", None), getattr(placed, "limit_price", 0.0)
        ),
        amount=quantity,
        price=finite_number(getattr(placed, "limit_price", 0.0)),
        filled=filled,
        remaining=remaining if remaining > 0.0 else 0.0,
        status=exchange_order_status(getattr(placed, "status", "")),
        timestamp=finite_number(getattr(placed, "submitted_at", 0.0)),
        average=finite_number(getattr(placed, "avg_fill_price", 0.0)),
        raw={
            "order_type": str(
                getattr(getattr(placed, "order_type", None), "value", "")
            ),
            "time_in_force": str(
                getattr(getattr(placed, "time_in_force", None), "value", "")
            ),
            "status": str(getattr(placed, "status", "") or ""),
            "stop_price": finite_number(getattr(placed, "stop_price", 0.0)),
            "filled_at": finite_number(getattr(placed, "filled_at", 0.0)),
            "client_order_id": str(getattr(placed, "client_order_id", "") or ""),
        },
    )


def broker_trade(fill: Any, symbol: str = "") -> Trade:
    """One broker fill record as a ``Trade``, with ``symbol`` naming the market
    where the record named none.

    A broker publishes its size, price and moment as decimal strings, ``fee``
    and ``fee_currency`` come off ``FILL_FEE_FIELD`` and
    ``FILL_FEE_CURRENCY_FIELD``, the record's own fields ride in ``raw``, and a
    moment ``bar_epoch_ms`` cannot read gives 0.0.
    """
    held = fill if isinstance(fill, dict) else {}
    side_word = str(held.get("side") or "").strip().lower()
    moment = bar_epoch_ms(held.get(FILL_MOMENT_FIELD))
    fee = decimal_number(held.get(FILL_FEE_FIELD))
    return Trade(
        id=str(held.get("id") or ""),
        symbol=str(held.get("symbol") or symbol),
        side=OrderSide.SELL if side_word == OrderSide.SELL.value else OrderSide.BUY,
        amount=decimal_number(held.get("qty")),
        price=decimal_number(held.get("price")),
        fee=fee,
        fee_currency=(
            str(held.get(FILL_FEE_CURRENCY_FIELD) or "") if fee > 0.0 else ""
        ),
        timestamp=0.0 if moment is None else moment / 1000.0,
        raw=dict(held),
    )


def position_asset(symbol: Any) -> str:
    """The asset one broker position names: the base leg of a pair, or the whole symbol."""
    return str(symbol or "").strip().partition("/")[0]


def spot_row(asset: str, position: Any) -> SpotPosition:
    """One broker ``StockPosition`` as the ``SpotPosition`` of ``asset``, each figure the broker's own or None."""
    return SpotPosition(
        asset=asset,
        cost_basis_usd=published_figure(getattr(position, "cost_basis", None)),
        avg_entry_price=published_figure(getattr(position, "avg_entry_price", None)),
        unrealized_pnl_usd=published_figure(getattr(position, "unrealized_pnl", None)),
        balance=published_figure(getattr(position, "quantity", None)),
        value_usd=published_figure(getattr(position, "market_value", None)),
    )


def spot_rows(positions: Any, venue: str) -> dict[str, SpotPosition]:
    """Each of ``positions`` as its ``spot_row``, keyed by ``position_asset``; an asset two rows name reads every figure None."""
    named: dict[str, list] = {}
    for position in positions or []:
        asset = position_asset(getattr(position, "symbol", ""))
        if asset:
            named.setdefault(asset, []).append(position)
    rows: dict[str, SpotPosition] = {}
    for asset, held in named.items():
        if len(held) == 1:
            rows[asset] = spot_row(asset, held[0])
            continue
        logger.warning(SHARED_ASSET, venue, len(held), asset)
        rows[asset] = SpotPosition(asset, None, None, None, None, None)
    return rows


class BrokerExchange(ExchangeInterface):
    """One ``BrokerBase`` answering ``ExchangeInterface``.

    ``broker`` is the held connector, which keeps the members no exchange
    publishes — ``open_session``, ``list_assets``, ``record_markets`` and
    ``session_mode`` — so ``MainWindow`` opens the session on the broker and the
    bot trades through this object.
    """

    def __init__(self, broker: BrokerBase) -> None:
        from ..exchange.base import SharedCall

        self._broker = broker
        self._open_orders_call = SharedCall()
        self._spot_positions: Optional[SpotPositions] = None

    @property
    def broker(self) -> BrokerBase:
        """The held ``BrokerBase``, which the window opens the session on."""
        return self._broker

    @property
    def exchange_id(self) -> str:
        """The broker's own venue id, which ``BotManager.set_connector`` reads
        to skip a bot on another venue."""
        return self._broker.exchange_id

    @property
    def display_name(self) -> str:
        """The broker's own readable venue name."""
        return self._broker.display_name

    @property
    def is_connected(self) -> bool:
        """Whether the broker's session is open, which
        ``MainWindow._live_connector`` reads."""
        return self._broker.is_connected

    @property
    def scan_symbols(self) -> set:
        """Every symbol the broker holds for scanning."""
        return self._broker.scan_symbols

    def add_scan_symbol(self, symbol: str) -> None:
        """Hold ``symbol`` on the broker."""
        self._broker.add_scan_symbol(symbol)

    def remove_scan_symbol(self, symbol: str) -> None:
        """Drop ``symbol`` from the broker."""
        self._broker.remove_scan_symbol(symbol)

    def set_history_callback(self, callback: Any) -> None:
        """Hold ``callback`` on the broker for the trade history pane."""
        self._broker.set_history_callback(callback)

    def release(self) -> int:
        """Release the broker and answer how many scan symbols it cleared."""
        return self._broker.release()

    def held_assets(self) -> list[dict]:
        """Every asset record the broker last read."""
        return self._broker.held_assets()

    async def connect(
        self, api_key: str, api_secret: str, passphrase: str = ""
    ) -> None:
        """Open the broker's session through ``BrokerBase.open_session`` on the
        route ``broker_paper_route`` names, making ``is_connected`` True.

        ``passphrase`` is accepted and not sent, and a refused session raises
        ``ConnectionError`` carrying ``BrokerBase.session_refusal``.
        """
        del passphrase
        opened = await self._broker.open_session(
            api_key, api_secret, broker_paper_route(self._broker)
        )
        if not opened:
            raise ConnectionError(
                SESSION_REFUSED.format(
                    venue=self.display_name,
                    refusal=self._broker.session_refusal or "refused",
                )
            )

    async def disconnect(self) -> None:
        """Close the broker's session, making ``is_connected`` False."""
        await self._broker.disconnect()

    async def get_ticker(self, symbol: str) -> Ticker:
        """The broker's ``get_quote`` reading for ``symbol`` as a ``Ticker``.

        A broker publishes no 24-hour figure on a quote, so ``volume_24h``
        carries the quote's own volume.
        """
        quote = await self._broker.get_quote(str(symbol))
        return Ticker(
            symbol=str(getattr(quote, "symbol", "") or symbol),
            bid=finite_number(getattr(quote, "bid", 0.0)),
            ask=finite_number(getattr(quote, "ask", 0.0)),
            last=finite_number(getattr(quote, "last", 0.0)),
            volume_24h=finite_number(getattr(quote, "volume", 0.0)),
            timestamp=finite_number(getattr(quote, "timestamp", 0.0)),
        )

    async def get_orderbook(self, symbol: str, limit: int = 20) -> OrderBook:
        """The one-level ``OrderBook`` of the best bid and ask ``get_quote`` answers for ``symbol``; ``limit`` is unread."""
        del limit
        quote = await self._broker.get_quote(str(symbol))
        return OrderBook(
            symbol=str(getattr(quote, "symbol", "") or symbol),
            bids=quote_levels(getattr(quote, "bid", 0.0)),
            asks=quote_levels(getattr(quote, "ask", 0.0)),
            timestamp=finite_number(getattr(quote, "timestamp", 0.0)),
        )

    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list[list[float]]:
        """The broker's ``get_bars`` candles for ``symbol`` as
        ``[timestamp_ms, open, high, low, close, volume]`` rows.

        ``BrokerBase.get_bars`` takes no floor, so ``since`` narrows the rows it
        answered.
        """
        from ..exchange.timeframes import available_timeframes, refuse_unserved

        venue = self.exchange_id
        refuse_unserved(venue, str(timeframe), available_timeframes(venue))
        bars = await self._broker.get_bars(str(symbol), str(timeframe), int(limit))
        rows = candle_rows(bars)
        if since is None:
            return rows
        floor = finite_number(since)
        return [row for row in rows if row[0] >= floor]

    async def get_total_value(self) -> Optional[Any]:
        """The broker's ``AccountInfo.equity`` from ``get_account`` as a ``VenueTotal``, its ``usd`` None unless above zero."""
        from ..exchange.venue_totals import ACCOUNT_SOURCE, VenueTotal

        read_s = datetime.now(timezone.utc).timestamp()
        try:
            account = await self._broker.get_account()
        except Exception as exc:
            logger.warning(
                "get_total_value: %s account total not read: %s", self.exchange_id, exc
            )
            return VenueTotal(None, read_s, "no answer")
        equity = float(getattr(account, "equity", 0) or 0)
        if not math.isfinite(equity) or equity <= 0:
            return VenueTotal(None, read_s, ACCOUNT_SOURCE)
        return VenueTotal(equity, read_s, ACCOUNT_SOURCE)

    async def get_spot_positions(self) -> Optional[SpotPositions]:
        """``SpotPositions`` of ``spot_rows`` from the broker's ``get_positions``, held ``SPOT_POSITIONS_CACHE_SEC``; None with no session open or on a raise.

        An empty list from an open session answers an empty mapping, and the
        account's cash, which ``get_balance`` reads, adds no row.
        """
        from ..exchange.ccxt_connector import SPOT_POSITIONS_CACHE_SEC

        if not self._broker.is_connected:
            return None
        held = self._spot_positions
        if held is not None and time.time() - held.read_s < SPOT_POSITIONS_CACHE_SEC:
            return held
        try:
            positions = await self._broker.get_positions()
        except Exception as exc:
            logger.warning(
                "get_spot_positions: %s positions read failed: %s",
                self.exchange_id,
                exc,
            )
            return None
        answer = SpotPositions(spot_rows(positions, self.exchange_id), time.time())
        self._spot_positions = answer
        return answer

    async def get_balances(self) -> dict[str, Balance]:
        """One ``Balance`` per position the broker holds, plus the account's
        cash under ``BrokerBase.CASH_CURRENCY``."""
        found: dict[str, Balance] = {}
        for position in await self._broker.get_positions() or []:
            name = str(getattr(position, "symbol", "") or "")
            if not name:
                continue
            found[name] = self._position_balance(name, position)
        cash_name = str(getattr(self._broker, "CASH_CURRENCY", "") or "")
        if cash_name:
            found[cash_name] = await self._cash_balance(cash_name)
        return found

    async def get_balance(self, currency: str) -> Balance:
        """The broker's figure for ``currency``: ``BrokerBase.CASH_CURRENCY``
        answers from ``get_account``'s cash, and every other name from the
        quantity of the position held under it.

        A currency the broker reports neither for gives a zeroed ``Balance``
        with ``absent`` True.
        """
        name = str(currency or "")
        if name and name == str(getattr(self._broker, "CASH_CURRENCY", "") or ""):
            return await self._cash_balance(name)
        position = await self._broker.get_position(name)
        if position is None:
            return Balance(currency=name, free=0.0, used=0.0, total=0.0, absent=True)
        return self._position_balance(name, position)

    async def _cash_balance(self, currency: str) -> Balance:
        """The account's cash as a ``Balance`` for ``currency``.

        A broker publishes no held-against-orders figure on an account, so
        ``used`` is 0.0 and ``free`` carries the whole cash figure.
        """
        account = await self._broker.get_account()
        cash = finite_number(getattr(account, "cash", 0.0))
        return Balance(currency=currency, free=cash, used=0.0, total=cash)

    @staticmethod
    def _position_balance(currency: str, position: Any) -> Balance:
        """One ``StockPosition`` as a ``Balance`` for ``currency``.

        A broker publishes no locked figure on a position, so ``used`` is 0.0
        and ``free`` carries the whole quantity.
        """
        held = finite_number(getattr(position, "quantity", 0.0))
        return Balance(currency=currency, free=held, used=0.0, total=held)

    async def place_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        amount: float,
        price: Optional[float] = None,
        client_order_id: Optional[str] = None,
        hold_reason: Callable[[], str] = no_order_hold,
    ) -> Order:
        """Submit one order through ``BrokerBase.place_order``, shaped by
        ``BROKER_ORDER_TYPES``, carrying ``client_order_id``, and answer the
        resulting ``Order``.

        A side or order type no table row holds, a size that is not a finite
        positive number, a limit order naming no finite positive price, and any
        error ``BrokerBase.prepare_order`` raises each raise ``OrderRefused``
        before the broker's order request goes out; ``hold_reason`` is read after
        ``BrokerBase.prepare_order`` and raises ``OrderHeld`` with nothing sent.
        """
        from ..exchange.base import OrderRefused

        platform_id = str(client_order_id or "")
        shape = BROKER_ORDER_TYPES.get(order_type)
        if shape is None:
            raise OrderRefused(
                NO_ORDER_TYPE.format(venue=self.display_name, order_type=order_type)
            )
        broker_side = BROKER_SIDES.get(side)
        if broker_side is None:
            raise OrderRefused(NO_ORDER_SIDE.format(venue=self.display_name, side=side))
        broker_type, time_in_force = shape
        size = order_size(amount)
        if size is None:
            raise OrderRefused(
                NO_ORDER_SIZE.format(
                    venue=self.display_name,
                    side=broker_side.value,
                    symbol=symbol,
                    amount=amount,
                )
            )
        limit_price = 0.0
        if broker_type is BrokerOrderType.LIMIT:
            limit_price = finite_number(price)
            if limit_price <= 0.0:
                raise OrderRefused(
                    NO_LIMIT_PRICE.format(
                        venue=self.display_name,
                        side=broker_side.value,
                        symbol=symbol,
                    )
                )
        try:
            prepared = await self._broker.prepare_order(
                str(symbol),
                broker_side,
                size,
                broker_type,
                limit_price=limit_price,
                time_in_force=time_in_force,
                client_order_id=platform_id,
            )
        except Exception as exc:
            raise OrderRefused(
                PREPARE_REFUSED.format(
                    venue=self.display_name, said=f"{type(exc).__name__}: {exc}"
                )
            ) from exc
        refuse_held_order(hold_reason)
        placed = await self._broker.place_order(
            str(symbol),
            broker_side,
            size,
            broker_type,
            limit_price=limit_price,
            time_in_force=time_in_force,
            client_order_id=platform_id,
            **prepared,
        )
        return exchange_order(placed, symbol=str(symbol))

    async def get_order_by_client_id(
        self, client_order_id: str, symbol: str, sent_at: float
    ) -> Order:
        """The order ``BrokerBase.get_order_by_client_id`` reads under ``client_order_id``, as an ``Order``, with ``sent_at`` unread.

        An answer naming another id raises ``LookupError`` carrying
        ``WRONG_CLIENT_ORDER``.
        """
        del sent_at
        asked = str(client_order_id)
        placed = await self._broker.get_order_by_client_id(asked)
        order = exchange_order(placed, symbol=str(symbol))
        named = str(order.raw.get("client_order_id") or "")
        if named != asked:
            raise LookupError(
                WRONG_CLIENT_ORDER.format(
                    venue=self.display_name, asked=asked, named=named or "no id"
                )
            )
        return order

    async def cancel_order(self, order_id: str, symbol: str) -> Order:
        """Cancel ``order_id`` through the broker and answer the result as an
        ``Order``.

        ``BrokerBase.cancel_order`` answers a boolean alone, so the ``Order``
        carries the id, the market and the status; ``side``, ``type``,
        ``amount`` and ``price`` are placeholders the reply named none of, and
        ``raw`` carries the boolean.
        """
        accepted = bool(await self._broker.cancel_order(str(order_id)))
        return Order(
            id=str(order_id),
            symbol=str(symbol),
            side=OrderSide.BUY,
            type=OrderType.LIMIT,
            amount=0.0,
            price=0.0,
            status=OrderStatus.CANCELLED if accepted else OrderStatus.FAILED,
            raw={"cancelled": accepted},
        )

    async def get_order(self, order_id: str, symbol: str) -> Order:
        """The broker's own record of ``order_id`` as an ``Order``.

        ``BrokerBase.get_order`` takes no market, so ``symbol`` names the market
        only where the reply named none.
        """
        placed = await self._broker.get_order(str(order_id))
        return exchange_order(placed, symbol=str(symbol))

    async def get_open_orders(self, symbol: Optional[str] = None) -> list[Order]:
        """Every open order the broker holds as an ``Order``, narrowed to
        ``symbol``.

        ``BrokerBase.get_open_orders`` takes no market and answers the whole
        book, so the narrowing happens here, and every ask shares one read through
        ``_open_orders_call``.
        """

        async def start(went_out: Callable[[], None]) -> Any:
            import asyncio

            await asyncio.sleep(0)
            went_out()
            return await self._broker.get_open_orders()

        placed = await self._open_orders_call.ask(None, start)
        held = [exchange_order(one) for one in placed or []]
        if symbol is None:
            return held
        name = str(symbol)
        return [one for one in held if one.symbol == name]

    async def get_my_trades(
        self,
        symbol: str,
        since: Optional[float] = None,
        limit: Optional[int] = None,
        params: Optional[dict] = None,
    ) -> list:
        """Every fill the broker publishes for ``symbol`` as a ``Trade``, read
        through ``BrokerBase.list_fills``.

        A broker whose ``PUBLISHES_FILL_HISTORY`` is False raises
        ``NotImplementedError`` carrying ``NO_FILL_HISTORY``, which is that
        venue's own absence; ``since`` is a unix-seconds floor and ``params``
        carries ``FillHistory``'s own ``until`` in epoch milliseconds.
        """
        if not bool(getattr(self._broker, "PUBLISHES_FILL_HISTORY", False)):
            raise NotImplementedError(NO_FILL_HISTORY.format(venue=self.display_name))
        held = params if isinstance(params, dict) else {}
        fills = await self._broker.list_fills(
            symbol=str(symbol),
            since_ms=None if since is None else finite_number(since) * 1000.0,
            until_ms=held.get("until"),
            limit=limit,
        )
        return [broker_trade(one, symbol=str(symbol)) for one in fills or []]

    def shares_fill_calls(self) -> bool:
        """True where the broker's ``PUBLISHES_FILL_HISTORY`` and ``FILLS_NAME_NO_MARKET``
        both read True."""
        return bool(getattr(self._broker, "PUBLISHES_FILL_HISTORY", False)) and bool(
            getattr(self._broker, "FILLS_NAME_NO_MARKET", False)
        )

    async def get_fills(
        self,
        symbols: list[str],
        since: float,
        limit: Optional[int] = None,
        params: Optional[dict] = None,
    ) -> dict[str, list]:
        """Each of ``symbols``'s ``get_my_trades`` answer, split from one
        ``BrokerBase.list_fills`` walk naming no market that answers fewer than ``limit``
        records.

        A symbol left out takes its own call, and a walk that raises serves none.
        """
        asked = list(dict.fromkeys(str(one) for one in symbols))
        if (
            not self.shares_fill_calls()
            or not since
            or type(limit) is not int
            or len(asked) < 2
        ):
            return {}
        held = params if isinstance(params, dict) else {}
        try:
            fills = list(
                await self._broker.list_fills(
                    symbol="",
                    since_ms=finite_number(since) * 1000.0,
                    until_ms=held.get("until"),
                    limit=limit,
                )
                or []
            )
        except Exception as exc:
            logger.warning(
                "%s: one fills walk for %d markets failed, so each reads its own: "
                "%s: %s",
                self.display_name,
                len(asked),
                type(exc).__name__,
                exc,
            )
            return {}
        if len(fills) >= limit:
            return {}
        parts: dict[str, list] = {one: [] for one in asked}
        for one in fills:
            part = (
                parts.get(str(one.get("symbol") or ""))
                if isinstance(one, dict)
                else None
            )
            if part is not None:
                part.append(one)
        return {
            name: [broker_trade(one, symbol=name) for one in part]
            for name, part in parts.items()
        }

    async def get_markets(self) -> list[AssetInfo]:
        """Every market the broker's held asset list publishes, as
        ``AssetInfo``, read through ``BrokerBase.asset_infos``.

        No broker is contacted and the recording is not rewritten; an empty held
        list answers no market.
        """
        return self._broker.asset_infos(self._broker.held_assets())

    async def get_asset_logo_url(self, currency: str) -> str:
        """An empty string: a broker publishes no logo path for ``currency``."""
        del currency
        return ""


__all__ = [
    "BROKER_ORDER_TYPES",
    "BROKER_SIDES",
    "EXCHANGE_ORDER_TYPES",
    "FILL_FEE_CURRENCY_FIELD",
    "FILL_FEE_FIELD",
    "FILL_MOMENT_FIELD",
    "NO_FILL_HISTORY",
    "NO_LIMIT_PRICE",
    "NO_ORDER_SIDE",
    "NO_ORDER_SIZE",
    "NO_ORDER_TYPE",
    "ORDER_STATUSES",
    "QUOTE_LEVEL_QUANTITY",
    "SESSION_REFUSED",
    "SHARED_ASSET",
    "WRONG_CLIENT_ORDER",
    "BrokerExchange",
    "bar_epoch_ms",
    "broker_trade",
    "candle_rows",
    "decimal_number",
    "exchange_order",
    "exchange_order_status",
    "exchange_order_type",
    "finite_number",
    "order_size",
    "position_asset",
    "quote_levels",
    "spot_row",
    "spot_rows",
]
