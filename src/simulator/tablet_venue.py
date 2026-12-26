"""The Back Test's venue: a Stone Tablet's candles closed at the run's clock, and fills at those candles."""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from dataclasses import replace
from itertools import accumulate
from typing import Any, Callable, Optional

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
from ..trading.stone_tablets.registry import _rollup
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


class TabletVenue(ExchangeInterface):
    """One market's candles from ``rows`` at ``clock``; orders fill at the newest closed candle under ``rules``."""

    def __init__(
        self,
        *,
        exchange_id: str,
        symbol: str,
        rows: list,
        timeframe: str,
        clock: Any,
        rules: MarketRules,
        fee_pct: float,
        units: float,
        cash: float,
    ) -> None:
        self._exchange_id = str(exchange_id)
        self._symbol = str(symbol)
        self._rows = [list(map(float, row)) for row in rows]
        self._ts = [int(row[0]) for row in self._rows]
        self._volume_sums = list(
            accumulate((row[5] for row in self._rows), initial=0.0)
        )
        self._timeframe = str(timeframe)
        self._step_ms = candle_ms(self._timeframe)
        self._clock = clock
        self._rules = rules
        self._fee_pct = float(fee_pct)
        self._base = base_currency(self._symbol).upper()
        self._quote = quote_currency(self._symbol).upper()
        self._totals = {self._base: float(units), self._quote: float(cash)}
        self._held = {self._base: 0.0, self._quote: 0.0}
        self._orders: dict[str, Order] = {}
        self._client_ids: dict[str, str] = {}
        self._rolled: dict[str, tuple[list, list]] = {}
        self._settled_index = self.closed_index()
        self.fills: list[Trade] = []
        self.refusals: dict[str, int] = {}

    @property
    def exchange_id(self) -> str:
        return self._exchange_id

    @property
    def display_name(self) -> str:
        return self._exchange_id.capitalize()

    async def connect(
        self, api_key: str, api_secret: str, passphrase: str = ""
    ) -> None:
        del api_key, api_secret, passphrase

    async def disconnect(self) -> None:
        return None

    @property
    def is_connected(self) -> bool:
        return True

    def now_ms(self) -> int:
        """The run's clock in epoch milliseconds."""
        return int(round(float(self._clock.now_s) * MS_PER_S))

    def closed_index(self) -> int:
        """The index of the newest row whose candle closed at the run's clock, -1 before the first."""
        return bisect_right(self._ts, self.now_ms() - self._step_ms) - 1

    def _close(self) -> float:
        """The newest closed candle's close; ``NO_CANDLE_YET`` raises before the first."""
        index = self.closed_index()
        if index < 0:
            raise ValueError(NO_CANDLE_YET)
        return self._rows[index][4]

    def _own(self, symbol: str) -> None:
        """Raise ``ValueError`` for a market this venue holds no tablet for."""
        if str(symbol) != self._symbol:
            raise ValueError(f"the Back Test venue holds no tablet for {symbol}")

    async def get_ticker(self, symbol: str) -> Ticker:
        self._own(symbol)
        index = self.closed_index()
        close = self._close()
        first = bisect_left(
            self._ts, self._ts[index] - DAY_S * MS_PER_S + self._step_ms
        )
        volume = self._volume_sums[index + 1] - self._volume_sums[first]
        now_s = float(self._clock.now_s)
        return Ticker(
            symbol=self._symbol,
            bid=close,
            ask=close,
            last=close,
            volume_24h=volume,
            timestamp=now_s,
            read_at=ReadMoment(now_s, None),
        )

    async def get_orderbook(self, symbol: str, limit: int = 20) -> OrderBook:
        del limit
        self._own(symbol)
        index = self.closed_index()
        close = self._close()
        level = [(close, self._rows[index][5])]
        return OrderBook(
            symbol=self._symbol,
            bids=list(level),
            asks=list(level),
            timestamp=float(self._clock.now_s),
        )

    def _rolled_rows(self, timeframe: str) -> tuple[list, list]:
        """Every bucket of ``timeframe`` over the tablet, rolled by ``_rollup``, with its start times."""
        held = self._rolled.get(timeframe)
        if held is None:
            bucket_ms = candle_ms(timeframe)
            rows = _rollup(self._rows, bucket_ms // self._step_ms, bucket_ms)
            held = (rows, [int(row[0]) for row in rows])
            self._rolled[timeframe] = held
        return held

    def _closed_rows(self, timeframe: str) -> list:
        """The candles of ``timeframe`` the clock has reached: whole buckets, then the forming one from closed rows."""
        index = self.closed_index()
        if index < 0:
            return []
        if timeframe == self._timeframe:
            return self._rows[: index + 1]
        bucket_ms = candle_ms(timeframe)
        if bucket_ms % self._step_ms or bucket_ms < self._step_ms:
            raise ValueError(
                f"the Stone Tablet's {self._timeframe} candles build no {timeframe} candle"
            )
        forming_ms = (self._ts[index] // bucket_ms) * bucket_ms
        rows, starts = self._rolled_rows(timeframe)
        whole = rows[: bisect_left(starts, forming_ms)]
        first = bisect_left(self._ts, forming_ms)
        forming = _rollup(
            self._rows[first : index + 1], bucket_ms // self._step_ms, bucket_ms
        )
        return whole + forming

    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list[list[float]]:
        self._own(symbol)
        refuse_unserved(
            self._exchange_id, timeframe, available_timeframes(self._exchange_id)
        )
        rows = self._closed_rows(timeframe)
        count = max(int(limit), 0)
        if since is not None:
            starts = [int(row[0]) for row in rows]
            return [
                list(row) for row in rows[bisect_left(starts, int(since)) :][:count]
            ]
        return [list(row) for row in rows[-count:]] if count else []

    def _free(self, currency: str) -> float:
        """What ``currency`` holds less what open orders hold of it."""
        return self._totals.get(currency, 0.0) - self._held.get(currency, 0.0)

    def cash_total(self) -> float:
        """The quote currency the account holds, what open orders hold of it included."""
        return self._totals.get(self._quote, 0.0)

    def _balance(self, currency: str) -> Balance:
        held = self._held.get(currency, 0.0)
        total = self._totals.get(currency, 0.0)
        return Balance(currency=currency, free=total - held, used=held, total=total)

    async def get_balances(self) -> dict[str, Balance]:
        return {code: self._balance(code) for code in (self._base, self._quote)}

    async def get_balance(self, currency: str) -> Balance:
        code = str(currency or "").upper()
        if code in self._totals:
            return self._balance(code)
        return Balance(currency=code, free=0.0, used=0.0, total=0.0, absent=True)

    def _refuse(self, reason: str) -> None:
        """Count ``reason`` in ``refusals`` and raise it as ``OrderRefused``."""
        self.refusals[reason] = self.refusals.get(reason, 0) + 1
        raise OrderRefused(reason)

    def _size_refusal(self, units: float, price: float) -> str:
        """Why ``rules`` refuses ``units`` at ``price``, empty where they take it."""
        if not math.isfinite(units) or units <= 0.0:
            return NOT_AN_AMOUNT
        rules = self._rules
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

    def _fee(self, units: float, price: float) -> float:
        """The fee one fill of ``units`` at ``price`` is charged, in the quote currency."""
        return units * price * self._fee_pct / 100.0

    def _book(self, order: Order, units: float, price: float, at_s: float) -> Order:
        """Move the account by one whole fill of ``order`` and answer the filled order."""
        fee = self._fee(units, price)
        if order.side == OrderSide.BUY:
            self._totals[self._base] += units
            self._totals[self._quote] -= units * price + fee
        else:
            self._totals[self._base] -= units
            self._totals[self._quote] += units * price - fee
        filled = replace(
            order,
            filled=units,
            remaining=0.0,
            status=OrderStatus.FILLED,
            fee=fee,
            fee_currency=self._quote,
            average=price,
        )
        self._orders[order.id] = filled
        self.fills.append(
            Trade(
                id=order.id,
                symbol=self._symbol,
                side=order.side,
                amount=units,
                price=price,
                fee=fee,
                fee_currency=self._quote,
                timestamp=at_s,
            )
        )
        return filled

    def _hold(self, order: Order, release: bool = False) -> None:
        """Hold, or with ``release`` free, what a resting ``order`` needs of the account."""
        sign = -1.0 if release else 1.0
        if order.side == OrderSide.BUY:
            need = order.amount * order.price + self._fee(order.amount, order.price)
            self._held[self._quote] += sign * need
        else:
            self._held[self._base] += sign * order.amount

    def _marketable(
        self, side: OrderSide, price: Optional[float], close: float
    ) -> bool:
        """True where a limit at ``price`` meets the close: a buy at or above it, a sale at or below it."""
        if price is None:
            return True
        return float(price) >= close if side == OrderSide.BUY else float(price) <= close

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
        self._own(symbol)
        close = self._close()
        units = float(amount)
        rests = order_type == OrderType.LIMIT and not self._marketable(
            side, price, close
        )
        reason = self._size_refusal(units, float(price) if rests else close)
        if reason:
            self._refuse(reason)
        now_s = float(self._clock.now_s)
        order = Order(
            id=f"{ORDER_ID_PREFIX}{len(self._orders) + 1}",
            symbol=self._symbol,
            side=side,
            type=order_type,
            amount=units,
            price=float(price) if price is not None else close,
            remaining=units,
            timestamp=now_s,
            raw={"client_order_id": client_order_id or ""},
        )
        if order_type == OrderType.IOC_LIMIT and not self._marketable(
            side, price, close
        ):
            order = replace(order, status=OrderStatus.CANCELLED)
        elif rests:
            needs_cash = side == OrderSide.BUY
            need = units * order.price + self._fee(units, order.price)
            if needs_cash and need > self._free(self._quote) + 1e-9:
                self._refuse(SHORT_OF_CASH)
            if not needs_cash and units > self._free(self._base) + 1e-12:
                self._refuse(SHORT_OF_UNITS)
            self._hold(order)
        else:
            if side == OrderSide.BUY and units * close + self._fee(units, close) > (
                self._free(self._quote) + 1e-9
            ):
                self._refuse(SHORT_OF_CASH)
            if side == OrderSide.SELL and units > self._free(self._base) + 1e-12:
                self._refuse(SHORT_OF_UNITS)
            order = self._book(order, units, close, now_s)
        self._orders[order.id] = order
        if client_order_id:
            self._client_ids[str(client_order_id)] = order.id
        return replace(order)

    def settle(self) -> int:
        """Fill each resting order a newly closed candle traded past, at its own price; answers how many filled."""
        index = self.closed_index()
        filled = 0
        for row_index in range(self._settled_index + 1, index + 1):
            row = self._rows[row_index]
            at_s = (row[0] + self._step_ms) / MS_PER_S
            for order in [
                one for one in self._orders.values() if one.status == OrderStatus.OPEN
            ]:
                crossed = (
                    row[2] > order.price
                    if order.side == OrderSide.SELL
                    else row[3] < order.price
                )
                if crossed:
                    self._hold(order, release=True)
                    self._book(order, order.amount, order.price, at_s)
                    filled += 1
        self._settled_index = max(self._settled_index, index)
        return filled

    def _held_order(self, order_id: str) -> Order:
        held = self._orders.get(str(order_id))
        if held is None:
            raise ValueError(f"the Back Test venue holds no order {order_id}")
        return held

    async def get_order(self, order_id: str, symbol: str) -> Order:
        self._own(symbol)
        return replace(self._held_order(order_id))

    async def get_order_by_client_id(
        self, client_order_id: str, symbol: str, sent_at: float
    ) -> Order:
        del sent_at
        self._own(symbol)
        return replace(self._held_order(self._client_ids.get(str(client_order_id), "")))

    async def cancel_order(self, order_id: str, symbol: str) -> Order:
        self._own(symbol)
        order = self._held_order(order_id)
        if order.status == OrderStatus.OPEN:
            self._hold(order, release=True)
            order = replace(order, status=OrderStatus.CANCELLED)
            self._orders[order.id] = order
        return replace(order)

    async def get_open_orders(self, symbol: Optional[str] = None) -> list[Order]:
        return [
            replace(one)
            for one in self._orders.values()
            if one.status == OrderStatus.OPEN and symbol in (None, self._symbol)
        ]

    async def get_my_trades(
        self,
        symbol: str,
        since: Optional[float] = None,
        limit: Optional[int] = None,
        params: Optional[dict] = None,
    ) -> list:
        """The venue's fills of ``symbol`` from ``since`` seconds, before the ``until`` milliseconds ``params`` names."""
        self._own(symbol)
        until_ms = (params or {}).get("until")
        trades = [
            one
            for one in self.fills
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
                symbol=self._symbol,
                base=self._base,
                quote=self._quote,
                rules=self._rules,
                maker_fee=fee,
                taker_fee=fee,
            )
        ]

    async def get_asset_logo_url(self, currency: str) -> str:
        del currency
        return ""
