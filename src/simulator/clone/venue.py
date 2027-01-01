"""The Simulator's venue: Stone Tablet candles served at ``RunClock``, a ``path_price`` inside each forming candle, fills at it or at a ``RecordFill``'s price, and ``RunLoop``."""

from __future__ import annotations

import asyncio
import math
from bisect import bisect_left, bisect_right
from concurrent.futures import Executor
from dataclasses import dataclass, field, replace
from itertools import accumulate
from pathlib import Path
from typing import Any, Callable, Optional, Sequence, TypeVar, TypeVarTuple, Unpack

from .bubble import RunClock, held_clock
from .core.event_bus import get_event_bus
from .core.logging_engine import LogManager
from .core.price_age import ReadMoment
from .exchange.base import (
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
from .exchange.fleet_clock import BLOCK_S as PRICE_STEP_S
from .exchange.market_rules_store import base_currency, quote_currency, recorded_rules
from .exchange.timeframes import available_timeframes, refuse_unserved
from .trading.container.config import BotMode
from .trading.extractor_bot import ExtractorBot
from .trading.otd_math import trading_fee_pct_from_config
from .trading.scrumming.sizing import (
    amount_on_increment,
    estimated_fee_usd,
    rule_published,
)
from .trading.scrumming_bot import ScrummingBot
from .trading.stone_tablets.registry import NATIVE_TIMEFRAME, _rollup, stored_timeframe
from .trading.stone_tablets.registry import step_ms as candle_ms
from .trading.stone_tablets.storage import read_tablet, tablet_path

_T = TypeVar("_T")
_Ts = TypeVarTuple("_Ts")

MS_PER_S = 1000
DAY_S = 86_400
PRICE_STEP_MS = int(PRICE_STEP_S * MS_PER_S)
#: Legs of ``candle_path`` between a candle's open, its two extremes and its close.
PATH_LEGS = 3
STEP_TOLERANCE = 1e-9
ORDER_ID_PREFIX = "sim-"
#: Seconds the run's clock moves between two reads of ``run_window``'s ``stop`` and ``progress``.
BLOCK_S = 300.0

OFF_STEP = "the amount is off the venue's size step"
UNDER_MINIMUM = "the amount is under the venue's minimum"
UNDER_MINIMUM_COST = "the order's cost is under the venue's minimum"
NOT_AN_AMOUNT = "the amount is not a positive number"
SHORT_OF_UNITS = "the account holds too few units"
SHORT_OF_CASH = "the account holds too little cash"
NO_CANDLE_YET = "no candle has closed at the run's clock"
STALLED = "every task of the run waits, and no timer of the run's clock is set"
NO_RULES_FORMAT = "no market rules are recorded for {symbol} on {venue}"
NO_TABLET_FORMAT = "no {timeframe} Stone Tablet of {asset} for {year} on {venue}"
NO_MARKET_FORMAT = "the Simulator's venue holds no market {symbol}"
RELOADED_FORMAT = (
    "the candles of {symbol} loaded to open it differ from the candles its listing read"
)
NO_ORDER_FORMAT = "the Simulator's venue holds no order {order_id}"
UNBUILT_SIZE_FORMAT = "the Stone Tablet's {native} candles build no {timeframe} candle"
NO_RECORDED_FILL = (
    "the History data holds no fill of this bot on this side in this candle"
)
NO_TARGET_TEXT = (
    "an overlaid handle books a recorded fill only after run_window sets target_of"
)
FILLED_AT_RECORD_FORMAT = "filled at the recorded price {price:.8g}"
RECORD_ORDER_PREFIX = "record-"
BUY_SIDE = "BUY"
SELL_SIDE = "SELL"


def marketable(side: OrderSide, price: Optional[float], market_price: float) -> bool:
    """True where a limit at ``price`` meets ``market_price``: a buy at or above it, a sale at or below it."""
    if price is None:
        return True
    if side == OrderSide.BUY:
        return float(price) >= market_price
    return float(price) <= market_price


def candle_path(row: Sequence[float]) -> tuple[float, float, float, float]:
    """``row``'s open, the extreme nearer it, the other extreme and close; a tie goes high first when ``close`` falls."""
    open_, high, low, close = (float(value) for value in row[1:5])
    rise, fall = high - open_, open_ - low
    if rise < fall or (rise == fall and close < open_):
        return open_, high, low, close
    return open_, low, high, close


def path_price(row: Sequence[float], step: int, steps: int) -> float:
    """The price at ``step`` of ``steps``: ``candle_path``'s four prices at even steps, joined by straight lines."""
    points = candle_path(row)
    last = steps - 1
    marks = [round(last * leg / PATH_LEGS) for leg in range(PATH_LEGS + 1)]
    for leg in range(PATH_LEGS):
        if step == marks[leg]:
            return points[leg]
        if step < marks[leg + 1]:
            share = (step - marks[leg]) / (marks[leg + 1] - marks[leg])
            return points[leg] + (points[leg + 1] - points[leg]) * share
    return points[PATH_LEGS]


def side_name(side: OrderSide) -> str:
    """``BUY_SIDE`` for ``OrderSide.BUY``, ``SELL_SIDE`` otherwise, as the History data names a side."""
    return BUY_SIDE if side == OrderSide.BUY else SELL_SIDE


@dataclass(frozen=True)
class RecordFill:
    """One fill the History data books to a seat's bot: its time, its candle's start, side, units, price and fee."""

    ts_ms: int
    candle_ms: int
    side: str
    units: float
    price: float
    fee: float


@dataclass
class OrderAsk:
    """One order a bot sent an overlaid ``TabletVenue``: the run's clock, side, units and limit price, and the venue's answer."""

    at_ms: int
    side: str
    units: float
    price: Optional[float]
    answer: str = ""


def tablet_rows(
    root: Path,
    asset: str,
    year: int,
    exchange_id: str,
    timeframe: str = NATIVE_TIMEFRAME,
) -> list:
    """Every candle of one Stone Tablet under ``root``, read by the copy's ``read_tablet``."""
    held = read_tablet(
        tablet_path(asset, timeframe, year, root, exchange_id=exchange_id)
    )
    if held is None:
        raise ValueError(
            NO_TABLET_FORMAT.format(
                timeframe=timeframe, asset=asset, year=year, venue=exchange_id
            )
        )
    return [list(map(float, row)) for row in held.candles]


def day_volume(
    starts: Sequence[int], volume_sums: Sequence[float], index: int, step_ms: int
) -> float:
    """The volume of the rows of ``starts`` that closed in the ``DAY_S`` ending at row ``index``'s close."""
    first = bisect_left(starts, starts[index] - DAY_S * MS_PER_S + step_ms)
    return volume_sums[index + 1] - volume_sums[first]


@dataclass(frozen=True)
class Listing:
    """One further market a seat's account lists: its ``symbol`` and ``load``, which reads its rows."""

    symbol: str
    load: Callable[[], list]


class ListedMarket:
    """One listed market before its first candle ask: ``ticker`` reads each row's close and ``day_volume``."""

    def __init__(
        self,
        *,
        listing: Listing,
        clock: RunClock,
        rules: MarketRules,
        asset_class: str,
        record: Optional[Path],
    ) -> None:
        """Keep each row's start, close and summed volume of ``listing.load()``, and drop the rows."""
        from array import array

        rows = listing.load()
        self.listing = listing
        self.symbol = str(listing.symbol)
        self.rules = rules
        self.asset_class = str(asset_class)
        self.record = record
        self.base = base_currency(self.symbol).upper()
        self.quote = quote_currency(self.symbol).upper()
        self.step_ms = candle_ms(NATIVE_TIMEFRAME)
        self._clock = clock
        self._starts = array("q", (int(row[0]) for row in rows))
        self._closes = array("d", (float(row[4]) for row in rows))
        self._volume_sums = array(
            "d", accumulate((float(row[5]) for row in rows), initial=0.0)
        )
        #: The index of the newest row ``ticker`` read, -1 before the first.
        self.read_index = -1

    @property
    def starts(self) -> Sequence[int]:
        """Each kept row's start, in epoch milliseconds."""
        return self._starts

    @property
    def closes(self) -> Sequence[float]:
        """Each kept row's close, the prices ``ticker`` reads."""
        return self._closes

    def holds(self, rows: list) -> bool:
        """True where ``rows`` hold the starts, closes and summed volumes this listing kept."""
        from array import array

        return (
            array("q", (int(row[0]) for row in rows)) == self._starts
            and array("d", (float(row[4]) for row in rows)) == self._closes
            and array("d", accumulate((float(row[5]) for row in rows), initial=0.0))
            == self._volume_sums
        )

    def ticker(self) -> Ticker:
        """The newest closed row's close as bid, ask and last, with its ``day_volume``; ``ValueError`` of ``NO_CANDLE_YET`` before the first close."""
        now_s = self._clock.now_s
        now_ms = int(round(now_s * MS_PER_S))
        index = bisect_right(self._starts, now_ms - self.step_ms) - 1
        if index < 0:
            raise ValueError(NO_CANDLE_YET)
        self.read_index = max(self.read_index, index)
        price = self._closes[index]
        return Ticker(
            symbol=self.symbol,
            bid=price,
            ask=price,
            last=price,
            volume_24h=day_volume(self._starts, self._volume_sums, index, self.step_ms),
            timestamp=now_s,
            read_at=ReadMoment(now_s, now_s),
        )


class TabletMarket:
    """One market's ``rows`` at ``timeframe``, read at ``clock``, and the ``rules`` recorded for it."""

    def __init__(
        self,
        *,
        symbol: str,
        rows: list,
        timeframe: str,
        clock: RunClock,
        rules: MarketRules,
    ) -> None:
        """``rows`` are the tablet's candles as ``tablet_rows`` reads them; ``rules`` are what ``recorded_rules`` read."""
        self.symbol = str(symbol)
        self.timeframe = str(timeframe)
        self.rules = rules
        self.base = base_currency(self.symbol).upper()
        self.quote = quote_currency(self.symbol).upper()
        self.step_ms = candle_ms(self.timeframe)
        self._clock = clock
        self._rows = rows
        self._ts = [int(row[0]) for row in self._rows]
        self._volume_sums = list(
            accumulate((row[5] for row in self._rows), initial=0.0)
        )
        self._rolled: dict[str, tuple[list, list]] = {}
        self._moved_ms = self.now_ms()
        #: The index of the newest row ``closed_rows`` served, -1 before the first.
        self.read_index = -1

    @property
    def rows(self) -> list:
        """The candles every read of this market takes: its ticker, order book, fills and ``closed_rows``."""
        return self._rows

    def now_ms(self) -> int:
        """``clock`` in epoch milliseconds."""
        return int(round(self._clock.now_s * MS_PER_S))

    def closed_index(self) -> int:
        """The index of the newest row closed at ``clock``, -1 before the first."""
        return bisect_right(self._ts, self.now_ms() - self.step_ms) - 1

    def _step_price(self, index: int, at_ms: int) -> float:
        """Row ``index``'s ``path_price`` at ``at_ms`` while it forms, its close after it closes."""
        row = self._rows[index]
        offset_ms = at_ms - self._ts[index]
        if offset_ms >= self.step_ms:
            return row[4]
        steps = self.step_ms // PRICE_STEP_MS
        return path_price(row, offset_ms // PRICE_STEP_MS, steps)

    def price(self) -> float:
        """``_step_price`` of the newest row opened at ``clock``; ``ValueError`` of ``NO_CANDLE_YET`` before the first close."""
        if self.closed_index() < 0:
            raise ValueError(NO_CANDLE_YET)
        now_ms = self.now_ms()
        return self._step_price(bisect_right(self._ts, now_ms) - 1, now_ms)

    def moves(self) -> list[tuple[float, float]]:
        """Each step's price begun after the last call and by ``clock``, with its start in epoch seconds."""
        since_ms, now_ms = self._moved_ms, self.now_ms()
        self._moved_ms = max(since_ms, now_ms)
        moved: list[tuple[float, float]] = []
        index = bisect_right(self._ts, since_ms - self.step_ms)
        while index < len(self._ts) and self._ts[index] <= now_ms:
            start_ms = self._ts[index]
            skipped = max(since_ms - start_ms, -1) // PRICE_STEP_MS + 1
            first_ms = start_ms + skipped * PRICE_STEP_MS
            end_ms = min(start_ms + self.step_ms, now_ms + 1)
            moved.extend(
                (self._step_price(index, at_ms), at_ms / MS_PER_S)
                for at_ms in range(first_ms, end_ms, PRICE_STEP_MS)
            )
            index += 1
        return moved

    def ticker(self) -> Ticker:
        """``price`` as bid, ask and last, with ``DAY_S`` of the closed rows' volume."""
        price = self.price()
        index = self.closed_index()
        now_s = self._clock.now_s
        return Ticker(
            symbol=self.symbol,
            bid=price,
            ask=price,
            last=price,
            volume_24h=day_volume(self._ts, self._volume_sums, index, self.step_ms),
            timestamp=now_s,
            read_at=ReadMoment(now_s, now_s),
        )

    def orderbook(self) -> OrderBook:
        """One level each side at ``price``, sized at the newest closed row's volume."""
        level = [(self.price(), self._rows[self.closed_index()][5])]
        return OrderBook(
            symbol=self.symbol,
            bids=list(level),
            asks=list(level),
            timestamp=self._clock.now_s,
        )

    def _rolled_rows(self, timeframe: str) -> tuple[list, list]:
        """Every ``timeframe`` bucket of the rows, rolled by ``_rollup``, with its start times."""
        held = self._rolled.get(timeframe)
        if held is None:
            bucket_ms = candle_ms(timeframe)
            rows = _rollup(self._rows, bucket_ms // self.step_ms, bucket_ms)
            held = (rows, [int(row[0]) for row in rows])
            self._rolled[timeframe] = held
        return held

    def closed_rows(self, timeframe: str) -> list:
        """The ``timeframe`` candles ``clock`` has reached: whole buckets, then the forming one."""
        index = self.closed_index()
        if index < 0:
            return []
        self.read_index = max(self.read_index, index)
        if timeframe == self.timeframe:
            return self._rows[: index + 1]
        bucket_ms = candle_ms(timeframe)
        if bucket_ms % self.step_ms or bucket_ms < self.step_ms:
            raise ValueError(
                UNBUILT_SIZE_FORMAT.format(native=self.timeframe, timeframe=timeframe)
            )
        forming_ms = (self._ts[index] // bucket_ms) * bucket_ms
        rows, starts = self._rolled_rows(timeframe)
        whole = rows[: bisect_left(starts, forming_ms)]
        first = bisect_left(self._ts, forming_ms)
        forming = _rollup(
            self._rows[first : index + 1], bucket_ms // self.step_ms, bucket_ms
        )
        return whole + forming


class TabletAccount:
    """One venue account a run's bots share: its markets, one balance per currency, and each order and fill."""

    def __init__(self, *, exchange_id: str, clock: RunClock) -> None:
        """``exchange_id`` names the venue; ``clock`` is the run's ``RunClock``."""
        self.exchange_id = str(exchange_id)
        self.clock = clock
        self._markets: dict[str, TabletMarket] = {}
        self._totals: dict[str, float] = {}
        self._held: dict[str, float] = {}
        self._orders: dict[str, Order] = {}
        self._order_markets: dict[str, TabletMarket] = {}
        self._owners: dict[str, TabletVenue] = {}
        self._client_ids: dict[str, str] = {}
        self._trades: list[Trade] = []
        self._listed: dict[str, ListedMarket] = {}

    def list_market(
        self, listing: Listing, asset_class: str = "", record: Optional[Path] = None
    ) -> bool:
        """Keep ``listing`` as a ``ListedMarket`` where ``recorded_rules`` read its rules; answer whether it is listed or open."""
        symbol = str(listing.symbol)
        if symbol in self._markets or symbol in self._listed:
            return True
        rules = recorded_rules(self.exchange_id, symbol, asset_class, record)
        if not rules.read:
            return False
        self._listed[symbol] = ListedMarket(
            listing=listing,
            clock=self.clock,
            rules=rules,
            asset_class=asset_class,
            record=record,
        )
        return True

    def listed(self) -> list[ListedMarket]:
        """Each ``ListedMarket`` no ask has opened yet, by symbol."""
        return [self._listed[symbol] for symbol in sorted(self._listed)]

    def ticker_of(self, symbol: str) -> Ticker:
        """The ``ticker`` of ``symbol``'s ``ListedMarket``, else of ``market_of``."""
        held = self._listed.get(str(symbol))
        if held is not None:
            return held.ticker()
        return self.market_of(symbol).ticker()

    def open_market(
        self,
        symbol: str,
        rows: list,
        timeframe: str,
        asset_class: str = "",
        record: Optional[Path] = None,
    ) -> TabletMarket:
        """The market of ``symbol``, opened at its first ask with the rules ``recorded_rules`` reads from ``record``."""
        held = self._markets.get(str(symbol))
        if held is not None:
            return held
        rules = recorded_rules(self.exchange_id, symbol, asset_class, record)
        if not rules.read:
            raise ValueError(
                NO_RULES_FORMAT.format(symbol=symbol, venue=self.exchange_id)
            )
        held = TabletMarket(
            symbol=symbol, rows=rows, timeframe=timeframe, clock=self.clock, rules=rules
        )
        self._markets[held.symbol] = held
        for code in (held.base, held.quote):
            self._totals.setdefault(code, 0.0)
            self._held.setdefault(code, 0.0)
        return held

    def market_of(self, symbol: str) -> TabletMarket:
        """The open market of ``symbol``, opened from its ``ListedMarket`` on the rows it ``holds``; ``ValueError`` of ``NO_MARKET_FORMAT`` or ``RELOADED_FORMAT`` otherwise."""
        held = self._markets.get(str(symbol))
        if held is not None:
            return held
        listed = self._listed.pop(str(symbol), None)
        if listed is None:
            raise ValueError(NO_MARKET_FORMAT.format(symbol=symbol))
        rows = listed.listing.load()
        if not listed.holds(rows):
            raise ValueError(RELOADED_FORMAT.format(symbol=symbol))
        return self.open_market(
            listed.symbol,
            rows,
            NATIVE_TIMEFRAME,
            listed.asset_class,
            listed.record,
        )

    def markets(self) -> list[TabletMarket]:
        """Each open market, by symbol."""
        return [self._markets[symbol] for symbol in sorted(self._markets)]

    def deposit(self, currency: str, amount: float) -> None:
        """Add ``amount`` of ``currency`` to the account."""
        code = str(currency).upper()
        self._totals[code] = self._totals.get(code, 0.0) + float(amount)
        self._held.setdefault(code, 0.0)

    def free(self, currency: str) -> float:
        """What ``currency`` holds less what open orders hold of it."""
        return self._totals.get(currency, 0.0) - self._held.get(currency, 0.0)

    def balance(self, currency: str) -> Balance:
        """The ``Balance`` of ``currency``, ``absent`` where the account never held it."""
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
        owner: TabletVenue,
        release: bool = False,
    ) -> None:
        """Hold, or with ``release`` free, what a resting ``order`` needs at ``owner``'s fee."""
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
        owner: TabletVenue,
        price: float,
        at_s: float,
    ) -> Order:
        """Move the account by one whole fill of ``order`` at ``price`` and ``owner``'s fee, and answer the filled order."""
        units = order.amount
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
        owner.take_fill(trade)
        return filled

    def book_record(
        self, fill: RecordFill, market: TabletMarket, target_usd: float
    ) -> Trade:
        """Re-zero ``market``'s holding to ``target_usd`` at the recorded ``fill``'s price, paying its fee, and keep the move as a trade of the account."""
        held_after = target_usd / fill.price
        bought = held_after - self._totals[market.base]
        self._totals[market.base] = held_after
        self._totals[market.quote] -= bought * fill.price + fill.fee
        trade = Trade(
            id=f"{RECORD_ORDER_PREFIX}{len(self._trades) + 1}",
            symbol=market.symbol,
            side=OrderSide.BUY if bought >= 0.0 else OrderSide.SELL,
            amount=abs(bought),
            price=fill.price,
            fee=fill.fee,
            fee_currency=market.quote,
            timestamp=fill.ts_ms / MS_PER_S,
        )
        self._trades.append(trade)
        return trade

    def take(
        self,
        order: Order,
        market: TabletMarket,
        owner: TabletVenue,
        client_order_id: Optional[str],
    ) -> None:
        """Hold ``order`` with its market and owner, under ``client_order_id`` where one is given."""
        self._orders[order.id] = order
        self._order_markets[order.id] = market
        self._owners[order.id] = owner
        if client_order_id:
            self._client_ids[str(client_order_id)] = order.id

    def settle(self) -> int:
        """Fill each resting order a price of ``moves`` traded through, at its own price; answer how many filled."""
        filled = 0
        for market in self.markets():
            moved = market.moves()
            resting = [
                order_id
                for order_id, order in self._orders.items()
                if order.status == OrderStatus.OPEN
                and self._order_markets.get(order_id) is market
            ]
            for price, at_s in moved if resting else ():
                for order_id in resting:
                    order = self._orders[order_id]
                    if order.status != OrderStatus.OPEN:
                        continue
                    if order.side == OrderSide.SELL:
                        crossed = price > order.price
                    else:
                        crossed = price < order.price
                    if crossed:
                        owner = self._owners[order_id]
                        self.hold(order, market, owner, release=True)
                        self.book(order, market, owner, order.price, at_s)
                        filled += 1
        return filled

    def order(self, order_id: str) -> Order:
        """The held order ``order_id``; ``ValueError`` of ``NO_ORDER_FORMAT`` where none is held."""
        held = self._orders.get(str(order_id))
        if held is None:
            raise ValueError(NO_ORDER_FORMAT.format(order_id=order_id))
        return held

    def order_by_client(self, client_order_id: str) -> Order:
        """The held order sent under ``client_order_id``."""
        return self.order(self._client_ids.get(str(client_order_id), ""))

    def cancel(self, order_id: str) -> Order:
        """Cancel ``order_id`` where it rests, freeing what it held, and answer it."""
        order = self.order(order_id)
        if order.status == OrderStatus.OPEN:
            self.hold(
                order, self._order_markets[order.id], self._owners[order.id], True
            )
            order = replace(order, status=OrderStatus.CANCELLED)
            self._orders[order.id] = order
        return order

    def open_orders(self, symbol: Optional[str] = None) -> list[Order]:
        """Each resting order of the account, of ``symbol`` where one is named."""
        return [
            one
            for one in self._orders.values()
            if one.status == OrderStatus.OPEN and symbol in (None, one.symbol)
        ]

    def trades(self, symbol: str) -> list[Trade]:
        """Each fill of ``symbol`` the account made, in time order."""
        return [one for one in self._trades if one.symbol == str(symbol)]


class TabletVenue(ExchangeInterface):
    """One bot's handle on ``account``: its fills, refusals, and ``record`` answered through ``_place_on_record`` and ``_book_closed_record``."""

    def __init__(
        self,
        *,
        account: TabletAccount,
        fee_pct: float,
        record: Sequence[RecordFill] = (),
        record_symbol: str = "",
        fills_beyond_record: bool = False,
    ) -> None:
        """``fee_pct`` is the percentage of each fill's cost ``estimated_fee_usd`` charges; ``record`` holds ``record_symbol``'s recorded fills."""
        self._account = account
        self._fee_pct = float(fee_pct)
        self.fills: list[Trade] = []
        self.refusals: dict[str, int] = {}
        self.record = tuple(record)
        self.record_symbol = str(record_symbol)
        self.fills_beyond_record = bool(fills_beyond_record)
        self.asks: list[OrderAsk] = []
        self.booked: list[RecordFill] = []
        self.beyond: list[Trade] = []
        self.target_of: Optional[Callable[[], float]] = None
        #: The units ``SeatRun.fund`` deposited for this handle's bot: its asset, or an Extractor's base currency.
        self.opened_units = 0.0
        self._taken: set[int] = set()
        self._beyond_ids: set[str] = set()

    def _settled(self) -> None:
        """``settle`` the account, then ``_book_closed_record``."""
        self._account.settle()
        self._book_closed_record()

    def _book_closed_record(self) -> None:
        """Book each recorded fill whose candle has closed at the run's clock and no order took, re-zeroing the holding to ``target_of`` through ``book_record``."""
        if not self.record:
            return
        if self.target_of is None:
            raise ValueError(NO_TARGET_TEXT)
        market = self._account.market_of(self.record_symbol)
        now_ms = market.now_ms()
        for index, fill in enumerate(self.record):
            if index in self._taken or fill.candle_ms + market.step_ms > now_ms:
                continue
            self._taken.add(index)
            self._account.book_record(fill, market, float(self.target_of()))
            self.booked.append(fill)

    def _record_match(self, ask: OrderAsk, step_ms: int) -> Optional[int]:
        """The index of the first recorded fill no order took, on ``ask``'s side, whose ``step_ms`` candle holds ``ask``; None with none."""
        for index, fill in enumerate(self.record):
            if index in self._taken or fill.side != ask.side:
                continue
            if fill.candle_ms <= ask.at_ms < fill.candle_ms + step_ms:
                return index
        return None

    def _answers_from_record(self, market: TabletMarket) -> bool:
        """True where ``record`` holds fills and, with ``fills_beyond_record``, one whose candle holds ``market``'s clock."""
        if not self.fills_beyond_record:
            return bool(self.record)
        now_ms = market.now_ms()
        return any(
            fill.candle_ms <= now_ms < fill.candle_ms + market.step_ms
            for fill in self.record
        )

    @property
    def account(self) -> TabletAccount:
        """The ``TabletAccount`` this handle trades on."""
        return self._account

    def account_trades(self) -> list[Trade]:
        """``record_symbol``'s fills on the account, in time order, each recorded fill ``book_record`` booked among them."""
        return self._account.trades(self.record_symbol)

    def units_held(self) -> tuple[float, float]:
        """The units of ``record_symbol``'s base the account held before ``account_trades``, and holds now."""
        market = self._account.market_of(self.record_symbol)
        now = self._account.balance(market.base).total
        moved = sum(
            one.amount if one.side == OrderSide.BUY else -one.amount
            for one in self.account_trades()
        )
        return now - moved, now

    @property
    def exchange_id(self) -> str:
        """The account's ``exchange_id``."""
        return self._account.exchange_id

    @property
    def display_name(self) -> str:
        """The account's ``exchange_id``, capitalised."""
        return self._account.exchange_id.capitalize()

    async def connect(
        self, api_key: str, api_secret: str, passphrase: str = ""
    ) -> None:
        """Take no key: the venue reaches no exchange."""
        del api_key, api_secret, passphrase

    async def disconnect(self) -> None:
        """Close nothing: the venue holds no session."""
        return None

    @property
    def is_connected(self) -> bool:
        """True: the account answers every call."""
        return True

    def fee(self, units: float, price: float) -> float:
        """The fee of one fill of ``units`` at ``price``: ``estimated_fee_usd`` at ``fee_pct``."""
        return estimated_fee_usd(units * price, self._fee_pct)

    def take_fill(self, trade: Trade) -> None:
        """Keep ``trade``, a fill of this handle's order, in ``beyond`` too where ``_beyond_ids`` holds its ``order_id``."""
        self.fills.append(trade)
        order_id = str(trade.id)
        if order_id in self._beyond_ids:
            self.beyond.append(trade)

    def _market(self, symbol: str) -> TabletMarket:
        """The market of ``symbol``, after ``_settled`` fills each resting order a price of ``moves`` reached."""
        self._settled()
        return self._account.market_of(symbol)

    async def get_ticker(self, symbol: str) -> Ticker:
        """The account's ``ticker_of`` ``symbol``, after ``_settled``; a ``ListedMarket`` stays unopened."""
        self._settled()
        return self._account.ticker_of(symbol)

    async def get_orderbook(self, symbol: str, limit: int = 20) -> OrderBook:
        """The ``orderbook`` of ``symbol``'s market."""
        del limit
        return self._market(symbol).orderbook()

    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list[list[float]]:
        """The ``closed_rows`` of ``timeframe``, the newest ``limit`` or ``limit`` from ``since``."""
        refuse_unserved(
            self.exchange_id, timeframe, available_timeframes(self.exchange_id)
        )
        market = self._market(symbol)
        if stored_timeframe(timeframe) != market.timeframe:
            raise ValueError(
                UNBUILT_SIZE_FORMAT.format(native=market.timeframe, timeframe=timeframe)
            )
        rows = market.closed_rows(timeframe)
        count = max(int(limit), 0)
        if since is not None:
            starts = [int(row[0]) for row in rows]
            chosen = rows[bisect_left(starts, int(since)) :][:count]
            return [list(row) for row in chosen]
        return [list(row) for row in rows[-count:]] if count else []

    async def get_balances(self) -> dict[str, Balance]:
        """The account's ``balances``."""
        self._settled()
        return self._account.balances()

    async def get_balance(self, currency: str) -> Balance:
        """The account's ``balance`` of ``currency``."""
        self._settled()
        return self._account.balance(currency)

    def _refuse(self, reason: str) -> None:
        """Count ``reason`` in ``refusals`` and raise it as ``OrderRefused``."""
        self.refusals[reason] = self.refusals.get(reason, 0) + 1
        raise OrderRefused(reason)

    @staticmethod
    def size_refusal(units: float, price: float, rules: MarketRules) -> str:
        """Why ``rules`` refuse ``units`` at ``price``, empty where they take it."""
        if not math.isfinite(units) or units <= 0.0:
            return NOT_AN_AMOUNT
        step = rules.amount_increment
        if rule_published(step) and float(step or 0.0) > 0.0:
            stepped = amount_on_increment(units, step)
            if abs(units - stepped) > float(step or 0.0) * STEP_TOLERANCE:
                return OFF_STEP
        if rules.steps_below_minimum(units):
            return UNDER_MINIMUM
        if rule_published(rules.min_cost) and units * price < float(
            rules.min_cost or 0.0
        ):
            return UNDER_MINIMUM_COST
        return ""

    def _place_on_record(
        self,
        market: TabletMarket,
        side: OrderSide,
        order_type: OrderType,
        amount: float,
        price: Optional[float],
        client_order_id: Optional[str],
    ) -> Order:
        """Keep the order as an ``OrderAsk``, then fill ``amount`` at the price of the recorded fill ``_record_match`` names, or refuse it with ``OrderRefused``."""
        account = self._account
        units = float(amount)
        ask = OrderAsk(
            market.now_ms(),
            side_name(side),
            units,
            None if price is None else float(price),
        )
        self.asks.append(ask)
        index = self._record_match(ask, market.step_ms)
        fill_price = self.record[index].price if index is not None else market.price()
        reason = (
            self.size_refusal(units, fill_price, market.rules)
            if index is not None
            else NO_RECORDED_FILL
        )
        need = units * fill_price + self.fee(units, fill_price)
        if not reason and side == OrderSide.BUY and need > account.free(market.quote):
            reason = SHORT_OF_CASH
        if not reason and side == OrderSide.SELL and units > account.free(market.base):
            reason = SHORT_OF_UNITS
        ask.answer = reason
        if reason:
            self._refuse(reason)
        if index is not None:
            self._taken.add(index)
        now_s = account.clock.now_s
        order = Order(
            id=account.next_order_id(),
            symbol=market.symbol,
            side=side,
            type=order_type,
            amount=units,
            price=fill_price,
            remaining=units,
            timestamp=now_s,
            raw={"client_order_id": client_order_id or ""},
        )
        order = account.book(order, market, self, fill_price, now_s)
        account.take(order, market, self, client_order_id)
        ask.answer = FILLED_AT_RECORD_FORMAT.format(price=fill_price)
        return replace(order)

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
        """Fill ``amount`` at ``market.price()``, rest an unmet limit, refuse, or answer through ``_place_on_record`` where ``_answers_from_record``."""
        del hold_reason, margin
        account = self._account
        market = self._market(symbol)
        if self._answers_from_record(market):
            return self._place_on_record(
                market, side, order_type, amount, price, client_order_id
            )
        market_price = market.price()
        units = float(amount)
        meets = marketable(side, price, market_price)
        rests = order_type == OrderType.LIMIT and not meets
        reason = self.size_refusal(
            units, float(price or 0.0) if rests else market_price, market.rules
        )
        if reason:
            self._refuse(reason)
        now_s = account.clock.now_s
        order = Order(
            id=account.next_order_id(),
            symbol=market.symbol,
            side=side,
            type=order_type,
            amount=units,
            price=float(price) if rests and price is not None else market_price,
            remaining=units,
            timestamp=now_s,
            raw={"client_order_id": client_order_id or ""},
        )
        need = units * order.price + self.fee(units, order.price)
        if side == OrderSide.BUY and need > account.free(market.quote):
            self._refuse(SHORT_OF_CASH)
        if side == OrderSide.SELL and units > account.free(market.base):
            self._refuse(SHORT_OF_UNITS)
        if self.fills_beyond_record:
            self._beyond_ids.add(order.id)
        if order_type == OrderType.IOC_LIMIT and not meets:
            order = replace(order, status=OrderStatus.CANCELLED)
        elif rests:
            account.hold(order, market, self)
        else:
            order = account.book(order, market, self, market_price, now_s)
        account.take(order, market, self, client_order_id)
        return replace(order)

    async def get_order(self, order_id: str, symbol: str) -> Order:
        """The account's order ``order_id``."""
        del symbol
        self._settled()
        return replace(self._account.order(order_id))

    async def get_order_by_client_id(
        self, client_order_id: str, symbol: str, sent_at: float
    ) -> Order:
        """The account's order sent under ``client_order_id``."""
        del symbol, sent_at
        self._settled()
        return replace(self._account.order_by_client(client_order_id))

    async def cancel_order(self, order_id: str, symbol: str) -> Order:
        """The account's ``cancel`` of ``order_id``."""
        del symbol
        return replace(self._account.cancel(order_id))

    async def get_open_orders(self, symbol: Optional[str] = None) -> list[Order]:
        """The account's ``open_orders``."""
        self._settled()
        return [replace(one) for one in self._account.open_orders(symbol)]

    async def get_my_trades(
        self,
        symbol: str,
        since: Optional[float] = None,
        limit: Optional[int] = None,
        params: Optional[dict] = None,
    ) -> list:
        """The account's fills of ``symbol`` from ``since`` seconds, before the ``until`` milliseconds ``params`` names."""
        self._settled()
        until_ms = (params or {}).get("until")
        trades = [
            one
            for one in self._account.trades(symbol)
            if (since is None or one.timestamp >= float(since))
            and (until_ms is None or one.timestamp * MS_PER_S < float(until_ms))
        ]
        return trades[:limit] if limit else trades

    async def get_markets(self) -> list[AssetInfo]:
        """One ``AssetInfo`` for each open market and each ``ListedMarket``, its fees at ``fee_pct``."""
        fee = self._fee_pct / 100.0
        shown: list[TabletMarket | ListedMarket] = [
            *self._account.markets(),
            *self._account.listed(),
        ]
        return [
            AssetInfo(
                symbol=one.symbol,
                base=one.base,
                quote=one.quote,
                rules=one.rules,
                maker_fee=fee,
                taker_fee=fee,
            )
            for one in shown
        ]

    async def get_asset_logo_url(self, currency: str) -> str:
        """No logo: the venue reaches no exchange."""
        del currency
        return ""


class RunWaits:
    """The selector ``RunLoop`` reads: each wait moves ``clock`` forward and waits on no wall clock."""

    def __init__(self, clock: RunClock) -> None:
        """``clock`` is the run's ``RunClock``."""
        self._clock = clock

    def select(self, timeout: Optional[float] = None) -> list:
        """Move ``clock`` by ``timeout``; ``RuntimeError`` of ``STALLED`` where no timer is set."""
        if timeout is None:
            raise RuntimeError(STALLED)
        self._clock.advance(timeout)
        return []


class RunLoop(asyncio.BaseEventLoop):
    """An event loop on ``clock``: ``time`` reads it, ``RunWaits`` moves it, and executor work runs inline."""

    def __init__(self, clock: RunClock) -> None:
        """``clock`` is the run's ``RunClock``; ``time`` counts from its ``now_s`` at this call."""
        super().__init__()
        self._run_clock = clock
        self._origin_s = clock.now_s
        self._selector = RunWaits(clock)

    def time(self) -> float:
        """Seconds the run's clock has moved since this loop was made."""
        return self._run_clock.now_s - self._origin_s

    def _process_events(self, event_list: list) -> None:
        """Take no events: ``RunWaits`` answers none."""
        del event_list

    def _write_to_self(self) -> None:
        """Wake nothing: no other thread runs in a run."""
        return None

    def run_in_executor(
        self,
        executor: Optional[Executor],
        func: Callable[[Unpack[_Ts]], _T],
        *args: Unpack[_Ts],
    ) -> asyncio.Future[_T]:
        """Run ``func`` of ``args`` now, on the run's clock, and answer its done future."""
        del executor
        future: asyncio.Future[_T] = self.create_future()
        try:
            future.set_result(func(*args))
        except Exception as exc:
            future.set_exception(exc)
        return future


@dataclass(frozen=True)
class Seat:
    """One bot ``run_window`` runs: its ``bot_id``, the copy's ``config``, its market's ``rows``, its constructor ``kwargs``, the ``record`` laid over its venue from ``open_ms``, at ``open_price``, to ``close_ms``, and the ``budget_usd`` it holds in cash."""

    bot_id: str
    config: Any
    rows: list
    kwargs: dict = field(default_factory=dict)
    record: tuple[RecordFill, ...] = ()
    open_ms: int = 0
    close_ms: int = 0
    open_price: float = 0.0
    budget_usd: float = 0.0
    #: True where the seat's ``TabletVenue`` fills an order in a candle ``record`` holds no fill in.
    fills_beyond_record: bool = False
    #: Each ``ytd_snapshot.RecordedValue`` the seat's bot takes once the run's clock reaches its moment.
    points: tuple = ()
    #: The cash the seat opens with where set; else ``budget_usd``, else its Target Balance.
    cash_usd: Optional[float] = None
    #: Each ``Listing`` the seat's account lists; a seat with no ``rows`` trades only these.
    listings: tuple = ()

    @property
    def start_ms(self) -> int:
        """``open_ms`` where set, else the epoch millisecond the first of ``rows`` closes, when the bot starts."""
        return self.open_ms or int(self.rows[0][0]) + candle_ms(NATIVE_TIMEFRAME)

    @property
    def end_ms(self) -> int:
        """``close_ms`` where set, else the epoch millisecond the last of ``rows`` closes."""
        return self.close_ms or int(self.rows[-1][0]) + candle_ms(NATIVE_TIMEFRAME)


#: The copy's ``ScrummingBot`` attributes each seated value writes, in the order its value lists them.
TARGET_ATTRIBUTES = (
    "_target_balance",
    "_anchor_target_balance",
    "_fold_cycle_cap_consumed",
)
TRANCHE_ATTRIBUTES = ("_fold_tranches", "_stack_tranches")
WIRE_ATTRIBUTES = ("_pending_wire_credits", "_pending_wire_ledger")
#: The prefix of the copy's ``ScrummingBot`` attribute each seated ledger field names.
LEDGER_ATTRIBUTE_PREFIX = "_"

#: The saved setting whose absence leaves a bot's phantom switch as it is, and the keyword it reaches.
PHANTOM_SWITCH = "phantoms_enabled"
PHANTOM_SWITCH_KEYWORD = "enable_phantoms"

#: The ``MarketRules`` field marking rules that were read.
READ_FIELD = "read"


def held_states() -> tuple[str, ...]:
    """The run states in which Live's bot sent nothing, so the copy's bot is paused."""
    from .trading.container.config import BotState
    from .trading.container.fleet_changes import REMOVED_STATE

    return (
        BotState.IDLE.value,
        BotState.PAUSED.value,
        BotState.STOPPED.value,
        REMOVED_STATE,
    )


def line_rules(held: Any) -> Optional[MarketRules]:
    """One rules line's map as ``MarketRules`` through the store's reader of each rules group; None where unread."""
    from dataclasses import fields

    from .exchange.market_rules_store import (
        FLAG_RULE_FIELDS,
        SHAPE_RULE_FIELDS,
        TEXT_RULE_FIELDS,
        TIER_RULE_FIELDS,
        recorded_shapes,
        recorded_tiers,
        rule_flag,
        rule_text,
        rule_value,
    )

    if not isinstance(held, dict) or rule_flag(held.get(READ_FIELD)) is False:
        return None
    readers: dict[str, Callable[[Any], Any]] = {
        **dict.fromkeys(TEXT_RULE_FIELDS, rule_text),
        **dict.fromkeys(FLAG_RULE_FIELDS, rule_flag),
        **dict.fromkeys(SHAPE_RULE_FIELDS, recorded_shapes),
        **dict.fromkeys(TIER_RULE_FIELDS, recorded_tiers),
    }
    return MarketRules(
        **{
            one.name: readers.get(one.name, rule_value)(held.get(one.name))
            for one in fields(MarketRules)
            if one.name != READ_FIELD
        }
    )


def seat_phantoms(bot: Any, settings: dict) -> None:
    """Give ``bot.update_phantom_config`` each phantom value ``settings`` holds, leaving each one it lacks."""
    from .trading.container.config import phantom_restore_kwargs

    kwargs = phantom_restore_kwargs(settings, str(getattr(bot, "bot_id", "")))
    if PHANTOM_SWITCH not in settings:
        kwargs.pop(PHANTOM_SWITCH_KEYWORD, None)
    held = {name: value for name, value in kwargs.items() if value is not None}
    if held:
        bot.update_phantom_config(**held)


def seat_value(bot: Any, point: Any) -> None:
    """Write one ``ytd_snapshot.RecordedValue`` onto ``bot``: settings onto its config, the rest onto a ``ScrummingBot``."""
    from src.simulator.ytd_snapshot import (
        LEDGER_VALUE,
        SETTINGS_VALUE,
        TARGET_VALUE,
        TRANCHES_VALUE,
        UNSEATED_LEDGER,
        WEIGHTS_VALUE,
        WIRE_VALUE,
    )
    from src.simulator.ytd_trade_source import ANCHOR_SETTING

    from .trading.stack_math import holds_live_order

    if point.kind == SETTINGS_VALUE:
        for name, value in point.value.items():
            if hasattr(bot.config, name):
                setattr(bot.config, name, value)
        if isinstance(bot, ScrummingBot):
            seat_phantoms(bot, point.value)
        return
    if not isinstance(bot, ScrummingBot):
        return
    written: Sequence[tuple[str, Any]] = ()
    if point.kind == LEDGER_VALUE:
        written = [
            (LEDGER_ATTRIBUTE_PREFIX + name, value)
            for name, value in point.value.items()
            if name not in UNSEATED_LEDGER
            and hasattr(bot, LEDGER_ATTRIBUTE_PREFIX + name)
        ]
    elif point.kind == WEIGHTS_VALUE:
        bot.set_ta_weights(dict(point.value))
    elif point.kind == TARGET_VALUE:
        written = [
            (name, float(value))
            for name, value in zip(TARGET_ATTRIBUTES, point.value)
            if value is not None
        ]
        setattr(bot.config, ANCHOR_SETTING, float(point.value[1]))
    elif point.kind == TRANCHES_VALUE:
        fold, stack = point.value
        kept = [dict(one) for one in stack if not holds_live_order(one)]
        written = list(zip(TRANCHE_ATTRIBUTES, ([dict(one) for one in fold], kept)))
    elif point.kind == WIRE_VALUE:
        credits, ledger = point.value
        values = (float(credits), [dict(one) for one in ledger])
        written = list(zip(WIRE_ATTRIBUTES, values))
    for name, value in written:
        setattr(bot, name, value)


def opening_cash(seat: Seat, target_usd: float) -> float:
    """``seat.cash_usd`` where set, else ``seat.budget_usd``, else ``target_usd``."""
    if seat.cash_usd is not None:
        return float(seat.cash_usd)
    return seat.budget_usd or target_usd


def pool_units(config: Any, account: TabletAccount) -> float:
    """``config.extractor_chunk_size_usd`` in units of ``config.base_currency``, at ``account``'s dollar ticker of a base outside ``DOLLAR_PEGGED_CURRENCIES``."""
    from .trading.bot_container import DOLLAR_PEGGED_CURRENCIES

    base = str(config.base_currency or "").upper()
    pool_usd = float(config.extractor_chunk_size_usd)
    if base in DOLLAR_PEGGED_CURRENCIES:
        return pool_usd
    return pool_usd / account.ticker_of(f"{base}/USD").last


@dataclass(eq=False)
class SeatRun:
    """One opened ``seat``: its ``account``, its own ``market`` or None, venue ``handle``, the copy's ``bot``, and how many points ``seated``."""

    seat: Seat
    account: TabletAccount
    market: Optional[TabletMarket]
    handle: TabletVenue
    bot: Any
    seated: int = 0
    #: The run state of Live's bot the seat last took, and whether the seat paused the copy's ``bot``.
    run_state: str = ""
    paused_by_seat: bool = False

    def fund(self) -> None:
        """Deposit ``target_usd`` in units at ``open_price``, else the market's price, and ``opening_cash``, or ``pool_units`` with no ``market``; keep ``opened_units``."""
        if self.market is None:
            currency = str(self.seat.config.base_currency or "").upper()
            self.handle.opened_units = pool_units(self.seat.config, self.account)
            self.account.deposit(currency, self.handle.opened_units)
            return
        target_usd = self.target_usd()
        price = self.seat.open_price or self.market.price()
        self.handle.opened_units = target_usd / price
        self.account.deposit(self.market.base, self.handle.opened_units)
        self.account.deposit(self.market.quote, opening_cash(self.seat, target_usd))

    def target_usd(self) -> float:
        """The Target Balance the copy's ``bot`` trades to now, its seat's where the bot holds none."""
        held = getattr(self.bot, "_target_balance", None)
        return float(self.seat.config.target_balance if held is None else held)

    def seat_due(self) -> None:
        """``seat_point`` each of the seat's ``points`` the run's clock has reached, in order."""
        points = self.seat.points
        while self.seated < len(points) and reached(
            self.account.clock, points[self.seated].at_ms
        ):
            self.seat_point(points[self.seated])
            self.seated += 1

    def seat_point(self, point: Any) -> None:
        """Rules onto ``market`` and the bot's cache, a run state into ``run_state``, else ``seat_value``."""
        from src.simulator.ytd_snapshot import RULES_VALUE, RUN_STATE_VALUE

        if point.kind == RUN_STATE_VALUE:
            self.run_state = str(point.value)
            return
        if point.kind != RULES_VALUE:
            seat_value(self.bot, point)
            return
        rules = line_rules(point.value)
        if rules is None or self.market is None:
            return
        self.market.rules = rules
        cache = getattr(self.bot, "_market_rules_cache", None)
        if isinstance(cache, dict):
            cache[str(self.seat.config.symbol)] = rules

    async def hold_state(self) -> None:
        """Pause the copy's ``bot`` while ``run_state`` is one of ``held_states``, and resume it when the seat's pause ends."""
        held = self.run_state in held_states()
        if held and not self.paused_by_seat:
            await self.bot.pause()
            self.paused_by_seat = True
        elif not held and self.paused_by_seat:
            await self.bot.resume()
            self.paused_by_seat = False

    def next_seat_ms(self) -> int:
        """The moment of the seat's next point to seat, zero with none left."""
        points = self.seat.points
        return int(points[self.seated].at_ms) if self.seated < len(points) else 0


def reached(clock: RunClock, moment_ms: int) -> bool:
    """True once ``clock``, rounded to milliseconds as ``TabletMarket.now_ms`` rounds it, reaches ``moment_ms``."""
    return int(round(clock.now_s * MS_PER_S)) >= moment_ms


def wake_ms(waiting: Sequence[SeatRun], started: Sequence[SeatRun], end_ms: int) -> int:
    """The next moment ``_ticked`` acts at: ``end_ms``, ``waiting``'s next start, or a ``started`` run's ``next_seat_ms``."""
    moments = [end_ms, *(one.next_seat_ms() for one in started)]
    if waiting:
        moments.append(waiting[0].seat.start_ms)
    return min(moment for moment in moments if moment > 0)


async def _ticked(
    runs: Sequence[SeatRun],
    clock: RunClock,
    end_ms: int,
    stop: Callable[[], bool],
    progress: Callable[[float, int], None],
) -> None:
    """Seat, fund and start each of ``runs`` at its ``start_ms``, seat each later point, and stop each at its ``end_ms``."""
    waiting = sorted(runs, key=lambda one: one.seat.start_ms)
    started: list[SeatRun] = []
    ended: list[SeatRun] = []
    while not stop():
        while waiting and reached(clock, waiting[0].seat.start_ms):
            run = waiting.pop(0)
            run.seat_due()
            run.fund()
            await run.bot.start()
            started.append(run)
        for run in started:
            run.seat_due()
            await run.hold_state()
        for run in [one for one in started if reached(clock, one.seat.end_ms)]:
            await run.bot.stop()
            started.remove(run)
            ended.append(run)
        if reached(clock, end_ms):
            break
        next_ms = wake_ms(waiting, started, end_ms)
        await asyncio.sleep(min(BLOCK_S, next_ms / MS_PER_S - clock.now_s))
        progress(clock.now_s, sum(len(one.handle.fills) for one in (*started, *ended)))
    for run in started:
        await run.bot.stop()


def tick_window(
    runs: Sequence[SeatRun],
    clock: RunClock,
    end_ms: int,
    stop: Callable[[], bool],
    progress: Callable[[float, int], None],
) -> None:
    """Run ``_ticked`` over ``runs`` on a ``RunLoop`` over ``clock`` until ``end_ms`` or ``stop``."""
    loop = RunLoop(clock)
    try:
        loop.run_until_complete(_ticked(runs, clock, end_ms, stop, progress))
        loop.run_until_complete(loop.shutdown_asyncgens())
    finally:
        loop.close()


def copy_bot(seat: Seat, handle: TabletVenue) -> Any:
    """The copy's ``ExtractorBot`` or ``ScrummingBot`` of ``seat.config`` on ``handle``, with ``seat.kwargs``, under ``seat.bot_id``."""
    kind = ExtractorBot if seat.config.mode == BotMode.EXTRACTOR else ScrummingBot
    bot = kind(seat.config, handle, **seat.kwargs)
    bot.bot_id = seat.bot_id
    return bot


def seat_markets(seat: Seat) -> list[tuple[str, str, str]]:
    """The venue, symbol and asset class of ``seat``'s own market, where it holds ``rows``, and of each of its ``listings``."""
    own = [seat.config.symbol] if seat.rows else []
    listed = [one.symbol for one in seat.listings]
    return [
        (seat.config.exchange_id, symbol, seat.config.asset_class)
        for symbol in (*own, *listed)
    ]


def run_window(
    seats: Sequence[Seat],
    record: Optional[Path] = None,
    *,
    line: Callable[[str], None],
    stop: Callable[[], bool],
    progress: Callable[[float, int], None],
    on_bots: Optional[Callable[[list], None]] = None,
) -> list:
    """Tick each seat's copy bot over its own ``rows`` whose market ``fill_record`` leaves readable, until the newest close or ``stop``; ``line`` takes each unread market's line."""
    from src.simulator.market_rules_reader import fill_record

    if not seats:
        return []
    unread = fill_record(
        [market for seat in seats for market in seat_markets(seat)], record
    )
    opened = [
        seat
        for seat in seats
        if not seat.rows or (seat.config.exchange_id, seat.config.symbol) not in unread
    ]
    clock = RunClock(min(seat.start_ms for seat in seats) / MS_PER_S)
    end_ms = max((seat.end_ms for seat in opened), default=0)
    symbols = {seat.bot_id: str(seat.config.symbol) for seat in seats}
    with held_clock(clock):
        logs = LogManager()
        logs.set_symbol_resolver(lambda bot_id: symbols.get(str(bot_id), ""))
        logs.attach_to_bus(get_event_bus())
        for text in unread.values():
            logs.warning("%s", text)
            line(text)
        accounts: dict[str, TabletAccount] = {}
        runs = []
        for seat in opened:
            account = accounts.setdefault(
                seat.config.exchange_id,
                TabletAccount(exchange_id=seat.config.exchange_id, clock=clock),
            )
            market = None
            if seat.rows:
                market = account.open_market(
                    seat.config.symbol,
                    seat.rows,
                    NATIVE_TIMEFRAME,
                    seat.config.asset_class,
                    record,
                )
            for listing in seat.listings:
                account.list_market(listing, seat.config.asset_class, record)
            handle = TabletVenue(
                account=account,
                fee_pct=trading_fee_pct_from_config(seat.config),
                record=seat.record,
                record_symbol=str(seat.config.symbol),
                fills_beyond_record=seat.fills_beyond_record,
            )
            run = SeatRun(seat, account, market, handle, copy_bot(seat, handle))
            handle.target_of = run.target_usd
            runs.append(run)
        if on_bots is not None:
            on_bots([one.bot for one in runs])
        tick_window(runs, clock, end_ms, stop, progress)
    return [one.bot for one in runs]
