"""The Back Test's venue: one account a run's bots share, its Stone Tablet candles closed at the run's clock, and fills at those candles."""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from dataclasses import replace
from itertools import accumulate
from typing import Any, Callable, Iterator, Optional

from ..core.price_age import ReadMoment
from ..exchange.base import (
    AssetInfo,
    Balance,
    ContractMargin,
    ExchangeInterface,
    MarketRules,
    Order,
    OrderBook,
    OrderRefused,
    OrderSide,
    OrderStatus,
    OrderType,
    Ticker,
    Trade,
    no_order_hold,
)
from ..exchange.market_rules_store import base_currency, quote_currency
from ..exchange.timeframes import available_timeframes, refuse_unserved
from ..trading.scrumming.sizing import amount_on_increment, rule_published
from ..trading.stone_tablets.registry import _rollup, stored_timeframe
from ..trading.stone_tablets.registry import step_ms as candle_ms

MS_PER_S = 1000

#: Seconds of closed candles ``Ticker.volume_24h`` sums.
DAY_S = 86_400

#: The relative gap an amount may sit off its size step and still read as on it.
STEP_TOLERANCE = 1e-9

#: Why the venue refuses an order, each counted in ``refusals``.
OFF_STEP = "the amount is off the venue's size step"
UNDER_MINIMUM = "the amount is under the venue's minimum"
UNDER_MINIMUM_COST = "the order's cost is under the venue's minimum"
NOT_AN_AMOUNT = "the amount is not a positive number"
SHORT_OF_UNITS = "the account holds too few units"
SHORT_OF_CASH = "the account holds too little cash"
NO_CANDLE_YET = "no candle has closed at the run's clock"

#: The prefix of each order id the venue issues.
ORDER_ID_PREFIX = "tablet-"


def marketable(side: OrderSide, price: Optional[float], close: float) -> bool:
    """True where a limit at ``price`` meets ``close``: a buy at or above it, a sale at or below it."""
    if price is None:
        return True
    return float(price) >= close if side == OrderSide.BUY else float(price) <= close


class TabletMarket:
    """One market's ``rows`` stored at ``timeframe``, read at ``clock``, and the ``rules`` its orders obey."""

    def __init__(
        self,
        *,
        symbol: str,
        rows: list,
        timeframe: str,
        clock: Any,
        rules: MarketRules,
    ) -> None:
        self.symbol = str(symbol)
        self.timeframe = str(timeframe)
        self.rules = rules
        self.base = base_currency(self.symbol).upper()
        self.quote = quote_currency(self.symbol).upper()
        self.step_ms = candle_ms(self.timeframe)
        self._clock = clock
        self._rows = [list(map(float, row)) for row in rows]
        self._ts = [int(row[0]) for row in self._rows]
        self._volume_sums = list(
            accumulate((row[5] for row in self._rows), initial=0.0)
        )
        self._rolled: dict[str, tuple[list, list]] = {}
        self._settled_index = self.closed_index()

    def now_ms(self) -> int:
        """The run's clock in epoch milliseconds."""
        return int(round(float(self._clock.now_s) * MS_PER_S))

    def closed_index(self) -> int:
        """The index of the newest row whose candle closed at the run's clock, -1 before the first."""
        return bisect_right(self._ts, self.now_ms() - self.step_ms) - 1

    def close(self) -> float:
        """The newest closed candle's close; ``NO_CANDLE_YET`` raises before the first."""
        index = self.closed_index()
        if index < 0:
            raise ValueError(NO_CANDLE_YET)
        return self._rows[index][4]

    def ticker(self) -> Ticker:
        """The newest closed candle as a ``Ticker``: its close as bid, ask and last, and a day's volume."""
        index = self.closed_index()
        close = self.close()
        first = bisect_left(self._ts, self._ts[index] - DAY_S * MS_PER_S + self.step_ms)
        now_s = float(self._clock.now_s)
        return Ticker(
            symbol=self.symbol,
            bid=close,
            ask=close,
            last=close,
            volume_24h=self._volume_sums[index + 1] - self._volume_sums[first],
            timestamp=now_s,
            read_at=ReadMoment(now_s, None),
        )

    def orderbook(self) -> OrderBook:
        """One level on each side at the newest close, sized at that candle's volume."""
        level = [(self.close(), self._rows[self.closed_index()][5])]
        return OrderBook(
            symbol=self.symbol,
            bids=list(level),
            asks=list(level),
            timestamp=float(self._clock.now_s),
        )

    def _rolled_rows(self, timeframe: str) -> tuple[list, list]:
        """Every bucket of ``timeframe`` over the rows, rolled by ``_rollup``, with its start times."""
        held = self._rolled.get(timeframe)
        if held is None:
            bucket_ms = candle_ms(timeframe)
            rows = _rollup(self._rows, bucket_ms // self.step_ms, bucket_ms)
            held = (rows, [int(row[0]) for row in rows])
            self._rolled[timeframe] = held
        return held

    def closed_rows(self, timeframe: str) -> list:
        """The candles of ``timeframe`` the clock has reached: whole buckets, then the forming one from closed rows."""
        index = self.closed_index()
        if index < 0:
            return []
        if timeframe == self.timeframe:
            return self._rows[: index + 1]
        bucket_ms = candle_ms(timeframe)
        if bucket_ms % self.step_ms or bucket_ms < self.step_ms:
            raise ValueError(
                f"the Stone Tablet's {self.timeframe} candles build no {timeframe} candle"
            )
        forming_ms = (self._ts[index] // bucket_ms) * bucket_ms
        rows, starts = self._rolled_rows(timeframe)
        whole = rows[: bisect_left(starts, forming_ms)]
        first = bisect_left(self._ts, forming_ms)
        forming = _rollup(
            self._rows[first : index + 1], bucket_ms // self.step_ms, bucket_ms
        )
        return whole + forming

    def newly_closed(self) -> Iterator[tuple[list, float]]:
        """Each row closed since the last call, with its close in epoch seconds."""
        index = self.closed_index()
        for row_index in range(self._settled_index + 1, index + 1):
            row = self._rows[row_index]
            yield row, (row[0] + self.step_ms) / MS_PER_S
        self._settled_index = max(self._settled_index, index)


class TabletAccount:
    """One venue account a run's bots share: its markets, one balance per currency, and every order and fill."""

    def __init__(self, *, exchange_id: str, clock: Any) -> None:
        self.exchange_id = str(exchange_id)
        self.clock = clock
        self._markets: dict[tuple[str, str], TabletMarket] = {}
        self._totals: dict[str, float] = {}
        self._held: dict[str, float] = {}
        self._orders: dict[str, Order] = {}
        self._order_markets: dict[str, TabletMarket] = {}
        self._owners: dict[str, "TabletVenue"] = {}
        self._client_ids: dict[str, str] = {}
        self._trades: list[Trade] = []

    def market(
        self, symbol: str, rows: list, timeframe: str, rules: MarketRules
    ) -> TabletMarket:
        """The held market of ``symbol`` stored at ``timeframe``, made from ``rows`` and ``rules`` at the first ask."""
        key = (str(symbol), str(timeframe))
        held = self._markets.get(key)
        if held is None:
            held = TabletMarket(
                symbol=symbol,
                rows=rows,
                timeframe=timeframe,
                clock=self.clock,
                rules=rules,
            )
            self._markets[key] = held
            for code in (held.base, held.quote):
                self._totals.setdefault(code, 0.0)
                self._held.setdefault(code, 0.0)
        return held

    def market_at(self, symbol: str, timeframe: str) -> Optional[TabletMarket]:
        """The held market of ``symbol`` stored at ``timeframe``, None where the account holds none."""
        return self._markets.get((str(symbol), str(timeframe)))

    def market_of(self, symbol: str, timeframe: str = "") -> TabletMarket:
        """The market of ``symbol`` stored at ``timeframe``, else its finest; ``ValueError`` where none is held."""
        exact = self.market_at(symbol, timeframe)
        if exact is not None:
            return exact
        held = [one for key, one in self._markets.items() if key[0] == str(symbol)]
        if not held:
            raise ValueError(f"the Back Test venue holds no tablet for {symbol}")
        return min(held, key=lambda one: one.step_ms)

    def priced_markets(self) -> list[TabletMarket]:
        """The finest held market of each symbol, by symbol."""
        return [
            self.market_of(symbol)
            for symbol in sorted({key[0] for key in self._markets})
        ]

    def deposit(self, currency: str, amount: float) -> None:
        """Add ``amount`` of ``currency`` to the account."""
        code = str(currency).upper()
        self._totals[code] = self._totals.get(code, 0.0) + float(amount)
        self._held.setdefault(code, 0.0)

    def free(self, currency: str) -> float:
        """What ``currency`` holds less what open orders hold of it."""
        return self._totals.get(currency, 0.0) - self._held.get(currency, 0.0)

    def balance(self, currency: str) -> Balance:
        """The account's ``Balance`` of ``currency``, absent where it never held one."""
        code = str(currency or "").upper()
        if code not in self._totals:
            return Balance(currency=code, free=0.0, used=0.0, total=0.0, absent=True)
        held = self._held.get(code, 0.0)
        total = self._totals[code]
        return Balance(currency=code, free=total - held, used=held, total=total)

    def balances(self) -> dict[str, Balance]:
        """Each currency's ``Balance``."""
        return {code: self.balance(code) for code in self._totals}

    def next_order_id(self) -> str:
        """The id the next order the account takes carries."""
        return f"{ORDER_ID_PREFIX}{len(self._orders) + 1}"

    def hold(
        self,
        order: Order,
        market: TabletMarket,
        owner: "TabletVenue",
        release: bool = False,
    ) -> None:
        """Hold, or with ``release`` free, what a resting ``order`` needs of the account at ``owner``'s fee."""
        sign = -1.0 if release else 1.0
        if order.side == OrderSide.BUY:
            need = order.amount * order.price + owner.fee(order.amount, order.price)
            self._held[market.quote] += sign * need
        else:
            self._held[market.base] += sign * order.amount

    def book(
        self,
        order: Order,
        market: TabletMarket,
        owner: "TabletVenue",
        units: float,
        price: float,
        at_s: float,
    ) -> Order:
        """Move the account by one whole fill of ``order`` at ``owner``'s fee, hand ``owner`` the fill, and answer the filled order."""
        fee = owner.fee(units, price)
        if order.side == OrderSide.BUY:
            moved = -(units * price + fee)
            self._totals[market.base] += units
        else:
            moved = units * price - fee
            self._totals[market.base] -= units
        self._totals[market.quote] += moved
        filled = replace(
            order,
            filled=units,
            remaining=0.0,
            status=OrderStatus.FILLED,
            fee=fee,
            fee_currency=market.quote,
            average=price,
        )
        self._orders[order.id] = filled
        trade = Trade(
            id=order.id,
            symbol=market.symbol,
            side=order.side,
            amount=units,
            price=price,
            fee=fee,
            fee_currency=market.quote,
            timestamp=at_s,
        )
        self._trades.append(trade)
        owner.take_fill(trade, moved)
        return filled

    def take(
        self,
        order: Order,
        market: TabletMarket,
        owner: "TabletVenue",
        client_order_id: Optional[str],
    ) -> None:
        """Hold ``order`` with its market and owner, under ``client_order_id`` where one is given."""
        self._orders[order.id] = order
        self._order_markets[order.id] = market
        self._owners[order.id] = owner
        if client_order_id:
            self._client_ids[str(client_order_id)] = order.id

    def settle(self) -> int:
        """Fill each resting order a newly closed candle of its market traded past, at its own price; answers how many filled."""
        filled = 0
        for market in self._markets.values():
            for row, at_s in market.newly_closed():
                for order_id, order in list(self._orders.items()):
                    if (
                        order.status != OrderStatus.OPEN
                        or self._order_markets.get(order_id) is not market
                    ):
                        continue
                    crossed = (
                        row[2] > order.price
                        if order.side == OrderSide.SELL
                        else row[3] < order.price
                    )
                    if crossed:
                        owner = self._owners[order_id]
                        self.hold(order, market, owner, release=True)
                        self.book(order, market, owner, order.amount, order.price, at_s)
                        filled += 1
        return filled

    def order(self, order_id: str) -> Order:
        """The held order ``order_id``; ``ValueError`` where the account holds none."""
        held = self._orders.get(str(order_id))
        if held is None:
            raise ValueError(f"the Back Test venue holds no order {order_id}")
        return held

    def order_by_client(self, client_order_id: str) -> Order:
        """The held order sent under ``client_order_id``."""
        return self.order(self._client_ids.get(str(client_order_id), ""))

    def cancel(self, order_id: str) -> Order:
        """Cancel ``order_id`` where it rests, freeing what it held, and answer it."""
        order = self.order(order_id)
        if order.status == OrderStatus.OPEN:
            self.hold(
                order,
                self._order_markets[order.id],
                self._owners[order.id],
                release=True,
            )
            order = replace(order, status=OrderStatus.CANCELLED)
            self._orders[order.id] = order
        return order

    def open_orders(self, symbol: Optional[str] = None) -> list[Order]:
        """Every resting order of the account, of ``symbol`` where one is named."""
        return [
            one
            for one in self._orders.values()
            if one.status == OrderStatus.OPEN and symbol in (None, one.symbol)
        ]

    def trades(self, symbol: str) -> list[Trade]:
        """Every fill of ``symbol`` the account made, in time order."""
        return [one for one in self._trades if one.symbol == str(symbol)]


class TabletVenue(ExchangeInterface):
    """One bot's handle on ``account``: each call answers the account at ``fee_pct``, and its own fills and refusals stay here."""

    def __init__(
        self,
        *,
        account: TabletAccount,
        symbol: str,
        timeframe: str,
        fee_pct: float,
    ) -> None:
        self._account = account
        self._symbol = str(symbol)
        self._timeframe = str(timeframe)
        self._fee_pct = float(fee_pct)
        self._cash = 0.0
        self.fills: list[Trade] = []
        self.refusals: dict[str, int] = {}

    @property
    def exchange_id(self) -> str:
        return self._account.exchange_id

    @property
    def display_name(self) -> str:
        return self._account.exchange_id.capitalize()

    async def connect(
        self, api_key: str, api_secret: str, passphrase: str = ""
    ) -> None:
        del api_key, api_secret, passphrase

    async def disconnect(self) -> None:
        return None

    @property
    def is_connected(self) -> bool:
        return True

    def _home(self) -> TabletMarket:
        """The market of this bot's own symbol at its own tablet's size."""
        return self._account.market_of(self._symbol, self._timeframe)

    @property
    def base(self) -> str:
        """The currency this bot's market trades."""
        return self._home().base

    @property
    def quote(self) -> str:
        """The currency this bot's market is priced in."""
        return self._home().quote

    def now_ms(self) -> int:
        """The run's clock in epoch milliseconds."""
        return int(round(float(self._account.clock.now_s) * MS_PER_S))

    def closed_index(self) -> int:
        """The index of the newest row of this bot's own tablet whose candle closed, -1 before the first."""
        return self._home().closed_index()

    def cash_total(self) -> float:
        """The quote currency this bot's own fills moved, sales in and buys out, fees included."""
        return self._cash

    def fee(self, units: float, price: float) -> float:
        """The fee one fill of ``units`` at ``price`` is charged, in the quote currency."""
        return units * price * self._fee_pct / 100.0

    def take_fill(self, trade: Trade, moved: float) -> None:
        """Keep ``trade``, a fill of this bot's order, and the ``moved`` quote currency it booked."""
        self.fills.append(trade)
        self._cash += moved

    def _read_market(self, symbol: str, timeframe: str) -> TabletMarket:
        """The market a ``timeframe`` read of ``symbol`` takes: the one stored at that size, else this bot's own."""
        exact = self._account.market_at(symbol, stored_timeframe(timeframe))
        if exact is not None:
            return exact
        if str(symbol) == self._symbol:
            return self._home()
        return self._account.market_of(symbol)

    async def get_ticker(self, symbol: str) -> Ticker:
        return self._account.market_of(symbol).ticker()

    async def get_orderbook(self, symbol: str, limit: int = 20) -> OrderBook:
        del limit
        return self._account.market_of(symbol).orderbook()

    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list[list[float]]:
        market = self._read_market(symbol, timeframe)
        refuse_unserved(
            self.exchange_id, timeframe, available_timeframes(self.exchange_id)
        )
        rows = market.closed_rows(timeframe)
        count = max(int(limit), 0)
        if since is not None:
            starts = [int(row[0]) for row in rows]
            return [
                list(row) for row in rows[bisect_left(starts, int(since)) :][:count]
            ]
        return [list(row) for row in rows[-count:]] if count else []

    async def get_balances(self) -> dict[str, Balance]:
        return self._account.balances()

    async def get_balance(self, currency: str) -> Balance:
        return self._account.balance(currency)

    def _refuse(self, reason: str) -> None:
        """Count ``reason`` in ``refusals`` and raise it as ``OrderRefused``."""
        self.refusals[reason] = self.refusals.get(reason, 0) + 1
        raise OrderRefused(reason)

    @staticmethod
    def _size_refusal(units: float, price: float, rules: MarketRules) -> str:
        """Why ``rules`` refuses ``units`` at ``price``, empty where they take it."""
        if not math.isfinite(units) or units <= 0.0:
            return NOT_AN_AMOUNT
        if not getattr(rules, "read", False):
            return ""
        step = rules.amount_increment
        if rule_published(step) and float(step or 0.0) > 0.0:
            stepped = amount_on_increment(units, step)
            if abs(units - stepped) > float(step or 0.0) * STEP_TOLERANCE + 1e-15:
                return OFF_STEP
        if rules.steps_below_minimum(units):
            return UNDER_MINIMUM
        if rule_published(rules.min_cost) and units * price < float(
            rules.min_cost or 0.0
        ):
            return UNDER_MINIMUM_COST
        return ""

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
        del hold_reason, margin
        account = self._account
        market = account.market_of(symbol)
        close = market.close()
        units = float(amount)
        rests = order_type == OrderType.LIMIT and not marketable(side, price, close)
        reason = self._size_refusal(
            units, float(price) if rests else close, market.rules
        )
        if reason:
            self._refuse(reason)
        now_s = float(account.clock.now_s)
        order = Order(
            id=account.next_order_id(),
            symbol=market.symbol,
            side=side,
            type=order_type,
            amount=units,
            price=float(price) if price is not None else close,
            remaining=units,
            timestamp=now_s,
            raw={"client_order_id": client_order_id or ""},
        )
        if order_type == OrderType.IOC_LIMIT and not marketable(side, price, close):
            order = replace(order, status=OrderStatus.CANCELLED)
        elif rests:
            need = units * order.price + self.fee(units, order.price)
            if side == OrderSide.BUY and need > account.free(market.quote) + 1e-9:
                self._refuse(SHORT_OF_CASH)
            if side == OrderSide.SELL and units > account.free(market.base) + 1e-12:
                self._refuse(SHORT_OF_UNITS)
            account.hold(order, market, self)
        else:
            cost = units * close + self.fee(units, close)
            if side == OrderSide.BUY and cost > account.free(market.quote) + 1e-9:
                self._refuse(SHORT_OF_CASH)
            if side == OrderSide.SELL and units > account.free(market.base) + 1e-12:
                self._refuse(SHORT_OF_UNITS)
            order = account.book(order, market, self, units, close, now_s)
        account.take(order, market, self, client_order_id)
        return replace(order)

    async def get_order(self, order_id: str, symbol: str) -> Order:
        del symbol
        return replace(self._account.order(order_id))

    async def get_order_by_client_id(
        self, client_order_id: str, symbol: str, sent_at: float
    ) -> Order:
        del symbol, sent_at
        return replace(self._account.order_by_client(client_order_id))

    async def cancel_order(self, order_id: str, symbol: str) -> Order:
        del symbol
        return replace(self._account.cancel(order_id))

    async def get_open_orders(self, symbol: Optional[str] = None) -> list[Order]:
        return [replace(one) for one in self._account.open_orders(symbol)]

    async def get_my_trades(
        self,
        symbol: str,
        since: Optional[float] = None,
        limit: Optional[int] = None,
        params: Optional[dict] = None,
    ) -> list:
        """The account's fills of ``symbol`` from ``since`` seconds, before the ``until`` milliseconds ``params`` names."""
        until_ms = (params or {}).get("until")
        trades = [
            one
            for one in self._account.trades(symbol)
            if (since is None or one.timestamp >= float(since))
            and (until_ms is None or self._ms_of(one.timestamp) < int(until_ms))
        ]
        return trades[:limit] if limit else trades

    @staticmethod
    def _ms_of(seconds: float) -> int:
        """``seconds`` in whole milliseconds."""
        return int(round(float(seconds) * MS_PER_S))

    async def get_markets(self) -> list[AssetInfo]:
        fee = self._fee_pct / 100.0
        return [
            AssetInfo(
                symbol=one.symbol,
                base=one.base,
                quote=one.quote,
                rules=one.rules,
                maker_fee=fee,
                taker_fee=fee,
            )
            for one in self._account.priced_markets()
        ]

    async def get_asset_logo_url(self, currency: str) -> str:
        del currency
        return ""
