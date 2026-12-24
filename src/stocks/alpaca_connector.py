"""
alpaca_connector.py — Alpaca Markets broker connector.

Alpaca provides commission-free stock trading with a robust API.
Supports paper trading for testing. REST + WebSocket.
"""

from __future__ import annotations

import logging
import math
import time
from datetime import datetime, timezone
from typing import Any, Optional

from ..exchange.base import MarketRules
from .etrade_connector import VENUE_ID as ETRADE_VENUE_ID
from .etrade_connector import EtradeConnector
from .fidelity_connector import VENUE_ID as FIDELITY_VENUE_ID
from .fidelity_connector import FidelityConnector
from .ibkr_connector import VENUE_ID as IBKR_VENUE_ID
from .ibkr_connector import IbkrConnector
from .robinhood_broker import VENUE_ID as ROBINHOOD_VENUE_ID
from .robinhood_broker import RobinhoodMcpBroker
from .schwab_connector import VENUE_ID as SCHWAB_VENUE_ID
from .schwab_connector import SchwabConnector
from .tastytrade_connector import VENUE_ID as TASTYTRADE_VENUE_ID
from .tastytrade_connector import TastytradeConnector
from .webull_connector import VENUE_ID as WEBULL_VENUE_ID
from .webull_connector import WebullConnector
from .broker_base import (
    BrokerBase,
    AccountInfo,
    StockPosition,
    StockOrder,
    StockQuote,
    OrderType,
    OrderSide,
    TimeInForce,
    PositionSide,
    published_figure,
)

logger = logging.getLogger("acervator.stocks.alpaca")

#: The venue id this broker registers under, which ``BROKER_CONNECTORS`` keys,
#: ``AlpacaConnector.exchange_id`` answers and the two sector tables in
#: ``trading.scrumming.sizing`` are keyed by.
VENUE_ID = "alpaca"

# Alpaca API endpoints
PAPER_BASE = "https://paper-api.alpaca.markets"
LIVE_BASE = "https://api.alpaca.markets"
DATA_BASE = "https://data.alpaca.markets"

#: A crypto pair reads the crypto routes and every other symbol the stock routes.
STOCK_QUOTE_ROUTE = "/v2/stocks/{symbol}/quotes/latest"
STOCK_TRADE_ROUTE = "/v2/stocks/{symbol}/trades/latest"
STOCK_BARS_ROUTE = "/v2/stocks/{symbol}/bars"
CRYPTO_QUOTE_ROUTE = "/v1beta3/crypto/{location}/latest/quotes"
CRYPTO_TRADE_ROUTE = "/v1beta3/crypto/{location}/latest/trades"
CRYPTO_BARS_ROUTE = "/v1beta3/crypto/{location}/bars"

#: The crypto location Alpaca's reference names "Alpaca US".
CRYPTO_LOCATION = "us"

#: The route that reads one order by the id sent under ``client_order_id``.
CLIENT_ORDER_ROUTE = "/v2/orders:by_client_order_id"

#: The Create Order statuses Alpaca's own reference names a refusal: 403 for
#: short buying power or shares, or a crossing order, and 422 for parameters it
#: does not recognise.
ORDER_REFUSALS = frozenset({403, 422})

# Supported brokers registry
SUPPORTED_BROKERS = {
    VENUE_ID: {
        "name": "Alpaca Markets",
        "paper_trading": True,
        "commission_free": True,
        "fractional_shares": True,
        "crypto_available": True,
        "api_docs": "https://docs.alpaca.markets/",
    },
    "tradingview_webhook": {
        "name": "TradingView Webhook",
        "paper_trading": False,
        "commission_free": False,
        "fractional_shares": False,
        "crypto_available": False,
        "api_docs": "Receives alerts from TradingView webhooks",
    },
}

#: The size a market trades in where its asset record reads ``fractionable``
#: False: one whole share, and no smaller amount the broker accepts.
WHOLE_SHARE_INCREMENT = 1.0

#: The sector each word of Alpaca's own ``AssetClass`` enum names, read off the
#: spec its ``/v2/assets`` reference page carries. The enum holds ten words:
#: ``us_equity``, ``us_option``, ``crypto``, ``crypto_perp``, ``treasury``,
#: ``corporate``, ``global_equity``, ``us_index``, ``us_equity_chain`` and
#: ``ipo``. Six are mapped here and four are not. ``us_option`` names a sector
#: the platform does not draw and its contracts are listed by a route of their
#: own; ``treasury`` and ``corporate`` are bonds, which is no sector here; and
#: ``us_equity_chain`` names an equity's option chain rather than a market.
#: ``PAXG`` is the one base code whose class word is wrong for its sector, and
#: ``sizing.CITED_VENUE_BASE_SECTORS`` carries it.
ASSET_CLASS_SECTORS: dict[str, str] = {
    "crypto": "crypto",
    "crypto_perp": "futures_perps",
    "global_equity": "stocks",
    "ipo": "stocks",
    "us_equity": "stocks",
    "us_index": "indices",
}

#: The separator Alpaca's own symbology puts between a crypto pair's two legs.
#: Its crypto reference states the pair "BTC/USD was previously referred to as
#: BTCUSD", and an equity symbol carries no separator at all.
CRYPTO_SYMBOL_SEPARATOR = "/"

#: The class word Alpaca's asset and position records give a crypto asset.
CRYPTO_ASSET_CLASS = "crypto"

#: A crypto asset's quote leg; Alpaca's crypto page reads "the symbol appears with USD".
CRYPTO_ASSET_QUOTE = "USD"

#: The times in force Alpaca publishes for a crypto market. Its own order spec
#: reads "Crypto trading: gtc, ioc", its Crypto Spot Trading page reads "the
#: supported ``time_in_force`` values are ``gtc``, and ``ioc``", and
#: ``TimeInForce.DAY`` is in neither, so a market order composed with the day
#: default would carry a value the venue does not take.
CRYPTO_TIMES_IN_FORCE = (TimeInForce.GTC, TimeInForce.IOC)

#: The time in force a crypto market order takes in place of an unpublished one,
#: the first of ``CRYPTO_TIMES_IN_FORCE``.
CRYPTO_DEFAULT_TIME_IN_FORCE = TimeInForce.GTC

#: The one time in force Alpaca's Create Order reference takes with a fractional equity ``qty``.
FRACTIONAL_TIME_IN_FORCE = TimeInForce.DAY

#: The equity limit price step Alpaca's Orders page states at and above $1.00: two decimals.
EQUITY_PRICE_INCREMENT = 0.01

#: The equity limit price step Alpaca's Orders page states below $1.00: four decimals.
EQUITY_PRICE_TIERS = ((1.0, 0.0001),)

#: The activity type Alpaca's account-activities route lists one filled trade
#: under, first of the 42 words its own ``ActivityType`` enum holds.
FILL_ACTIVITY_TYPE = "FILL"

#: The largest ``page_size`` Alpaca's account-activities route accepts, which
#: its own reference gives as a maximum of 100 and a default of 100.
FILL_PAGE_SIZE_MAX = 100

#: Pages ``list_fills`` walks before it stops and logs a truncation. The route
#: takes no symbol, so one market's fills are found by reading the whole
#: account's activity, and this bounds that walk at 2000 records.
FILL_PAGES_MAX = 20


def rule_number(value: Any) -> Optional[float]:
    """``value`` as a positive finite float where the asset record published a
    number or a decimal string, else None.

    Alpaca writes ``min_order_size``, ``min_trade_increment`` and
    ``price_increment`` as decimal strings, so a string is a published rule.
    """
    if type(value) not in (int, float, str):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(parsed) or parsed <= 0.0:
        return None
    return parsed


def plain_decimal(value: Any) -> str:
    """``value`` as the plain decimal string its shortest repr names, with no
    exponent and no float noise."""
    from decimal import Decimal

    return format(Decimal(repr(float(value))).normalize(), "f")


def size_increment(asset: dict) -> Optional[float]:
    """The size step one asset record publishes: ``min_trade_increment`` where it
    names one, ``WHOLE_SHARE_INCREMENT`` where ``fractionable`` reads False, and
    None where the record published neither.

    ``fractionable`` carries only a bool, so any other value is a record this
    reader does not recognise and publishes no step.
    """
    published = rule_number(asset.get("min_trade_increment"))
    if published is not None:
        return published
    if asset.get("fractionable") is False:
        return WHOLE_SHARE_INCREMENT
    return None


def class_sector(asset: dict) -> Optional[str]:
    """The sector ``ASSET_CLASS_SECTORS`` names for one asset record's own ``class`` word."""
    return ASSET_CLASS_SECTORS.get(str(asset.get("class") or "").strip().lower())


def asset_sector(asset: Any) -> Optional[str]:
    """The sector one Alpaca asset record names, and None where its own class
    word names none.

    ``CITED_VENUE_MARKET_SECTORS`` is read first and ``CITED_VENUE_BASE_SECTORS``
    second, the precedence ``ccxt_connector.market_asset_class`` already takes,
    so one table governs a broker market and a library market alike.
    """
    from ..trading.scrumming.sizing import venue_base_sector, venue_market_sector

    if not isinstance(asset, dict):
        return None
    symbol = str(asset.get("symbol") or "")
    named = venue_market_sector(VENUE_ID, symbol)
    if named:
        return str(named)
    base, _, _ = symbol.partition(CRYPTO_SYMBOL_SEPARATOR)
    cited = venue_base_sector(VENUE_ID, base)
    if cited:
        return str(cited)
    return class_sector(asset)


def crypto_symbol(symbol: Any) -> bool:
    """Whether ``symbol`` names a crypto pair rather than an equity.

    Alpaca spells a crypto pair with ``CRYPTO_SYMBOL_SEPARATOR`` and an equity
    with no separator, so the symbol alone names which order rules apply.
    """
    return CRYPTO_SYMBOL_SEPARATOR in str(symbol or "")


def fractional_quantity(quantity: Any) -> bool:
    """True where ``quantity`` lies farther than ``WHOLE_UNIT_GRAIN`` from a whole share."""
    from ..trading.scrumming.sizing import WHOLE_UNIT_GRAIN

    held = rule_number(quantity)
    return held is not None and abs(held - round(held)) > WHOLE_UNIT_GRAIN


def published_time_in_force(
    symbol: Any, time_in_force: Any, quantity: Any = WHOLE_SHARE_INCREMENT
) -> Any:
    """The time in force Alpaca takes for ``symbol`` at ``quantity``, under its crypto and fractional equity rules."""
    if not crypto_symbol(symbol):
        if fractional_quantity(quantity):
            return FRACTIONAL_TIME_IN_FORCE
        return time_in_force
    if time_in_force in CRYPTO_TIMES_IN_FORCE:
        return time_in_force
    return CRYPTO_DEFAULT_TIME_IN_FORCE


def latest_path(symbol: str, crypto_route: str, stock_route: str) -> str:
    """The route a latest read of ``symbol`` takes: ``crypto_route`` for a ``crypto_symbol``, else ``stock_route``."""
    if crypto_symbol(symbol):
        route = crypto_route.format(location=CRYPTO_LOCATION)
        return f"{route}?symbols={symbol}"
    return stock_route.format(symbol=symbol)


def latest_record(answered: Any, symbol: str, crypto_key: str, stock_key: str) -> dict:
    """The record ``answered`` holds for ``symbol``: its ``crypto_key`` entry on the crypto route, its ``stock_key`` on the stock route."""
    held = answered if isinstance(answered, dict) else {}
    if crypto_symbol(symbol):
        entries = held.get(crypto_key)
        found = entries.get(symbol) if isinstance(entries, dict) else None
    else:
        found = held.get(stock_key)
    return found if isinstance(found, dict) else {}


def bars_path(symbol: str, word: str, limit: int) -> str:
    """The route ``get_bars`` reads ``limit`` bars of ``word`` on: ``CRYPTO_BARS_ROUTE`` for a ``crypto_symbol``, else ``STOCK_BARS_ROUTE``."""
    query = f"timeframe={word}&limit={limit}"
    if crypto_symbol(symbol):
        route = CRYPTO_BARS_ROUTE.format(location=CRYPTO_LOCATION)
        return f"{route}?symbols={symbol}&{query}"
    return f"{STOCK_BARS_ROUTE.format(symbol=symbol)}?{query}"


def bar_records(answered: Any, symbol: str) -> list[dict]:
    """The bars ``answered`` holds for ``symbol``: its ``bars`` entry on the crypto route, its ``bars`` list on the stock route."""
    held = answered if isinstance(answered, dict) else {}
    bars = held.get("bars")
    if crypto_symbol(symbol):
        bars = bars.get(symbol) if isinstance(bars, dict) else None
    if not isinstance(bars, list):
        return []
    return [bar for bar in bars if isinstance(bar, dict)]


def legacy_symbol(pair: str) -> str:
    """``pair`` without ``CRYPTO_SYMBOL_SEPARATOR``, the legacy form Alpaca's crypto page says its API still supports."""
    return str(pair or "").replace(CRYPTO_SYMBOL_SEPARATOR, "")


def position_symbol(asked: str, assets: list) -> str:
    """The symbol ``get_position`` asks for: ``legacy_symbol`` of a crypto pair or of a coin ``assets`` lists as crypto, else ``asked``."""
    name = str(asked or "")
    if crypto_symbol(name):
        return legacy_symbol(name)
    pair = f"{name}{CRYPTO_SYMBOL_SEPARATOR}{CRYPTO_ASSET_QUOTE}"
    for asset in assets:
        held = asset if isinstance(asset, dict) else {}
        listed = str(held.get("class") or "").strip().lower() == CRYPTO_ASSET_CLASS
        if listed and str(held.get("symbol") or "") == pair:
            return legacy_symbol(pair)
    return name


def pair_symbol(symbol: Any, asset_class: Any) -> str:
    """``symbol`` as Alpaca's pair: a crypto row's ``legacy_symbol`` ending in ``CRYPTO_ASSET_QUOTE`` gains ``CRYPTO_SYMBOL_SEPARATOR`` before it."""
    name = str(symbol or "")
    base = name[: -len(CRYPTO_ASSET_QUOTE)]
    crypto = str(asset_class or "").strip().lower() == CRYPTO_ASSET_CLASS
    if (
        crypto
        and base
        and not crypto_symbol(name)
        and name.endswith(CRYPTO_ASSET_QUOTE)
    ):
        return f"{base}{CRYPTO_SYMBOL_SEPARATOR}{CRYPTO_ASSET_QUOTE}"
    return name


def position_record(row: Any) -> StockPosition:
    """One ``/v2/positions`` record as a ``StockPosition``, its symbol read through ``pair_symbol`` and each figure through ``published_figure``."""
    held = row if isinstance(row, dict) else {}
    qty = published_figure(held.get("qty")) or 0.0
    percent = published_figure(held.get("unrealized_plpc"))
    return StockPosition(
        symbol=pair_symbol(held.get("symbol"), held.get("asset_class")),
        quantity=qty,
        avg_entry_price=published_figure(held.get("avg_entry_price")),
        current_price=published_figure(held.get("current_price")) or 0.0,
        market_value=published_figure(held.get("market_value")),
        unrealized_pnl=published_figure(held.get("unrealized_pl")),
        unrealized_pnl_pct=None if percent is None else percent * 100,
        side=PositionSide.LONG if qty > 0 else PositionSide.SHORT,
        cost_basis=published_figure(held.get("cost_basis")),
    )


def activity_moment(moment_ms: Any) -> str:
    """``moment_ms`` as the UTC date-time Alpaca's activity route takes, and ""
    where it is no finite number.

    Alpaca's own reference states both ``YYYY-MM-DD`` and
    ``YYYY-MM-DDTHH:MM:SSZ`` are supported, and ``FillHistory`` pages in epoch
    milliseconds, so the conversion happens here.
    """
    if type(moment_ms) not in (int, float):
        return ""
    held = float(moment_ms)
    if not math.isfinite(held) or held <= 0.0:
        return ""
    return datetime.fromtimestamp(held / 1000.0, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def fill_page_size(limit: Any, ceiling: Optional[int] = FILL_PAGE_SIZE_MAX) -> int:
    """``limit`` clamped to at least 1 and to ``ceiling`` where one is named,
    with ``FILL_PAGE_SIZE_MAX`` answering a ``limit`` that is no number.

    ``list_fills`` passes a ``ceiling`` of None, so the answer is the record
    count a caller asked for across pages.
    """
    if type(limit) not in (int, float):
        return FILL_PAGE_SIZE_MAX if ceiling is None else ceiling
    held = int(limit)
    if held < 1:
        return 1
    return held if ceiling is None else min(held, ceiling)


def asset_rules(asset: Any) -> MarketRules:
    """The ``MarketRules`` one Alpaca asset record publishes.

    ``read`` is False for a non-record, an equity takes the Orders page's price
    steps, and an unnamed rule is None.
    """
    from ..trading.scrumming.sizing import CLASS_STOCKS

    if not isinstance(asset, dict):
        return MarketRules(read=False)
    equity = class_sector(asset) == CLASS_STOCKS
    return MarketRules(
        min_amount=rule_number(asset.get("min_order_size")),
        amount_increment=size_increment(asset),
        price_increment=(
            EQUITY_PRICE_INCREMENT
            if equity
            else rule_number(asset.get("price_increment"))
        ),
        price_tiers=EQUITY_PRICE_TIERS if equity else None,
    )


class AlpacaConnector(BrokerBase):
    """
    Alpaca Markets broker connector.

    Usage:
        connector = AlpacaConnector()
        await connector.connect(api_key, api_secret, paper=True)
        account = await connector.get_account()
        order = await connector.place_order("AAPL", OrderSide.BUY, 10)
    """

    #: The four sectors Alpaca's own ``AssetClass`` words reach through
    #: ``POST /v2/orders``: crypto from ``crypto``, stocks from ``us_equity``,
    #: commodities from its one gold token and indices from ``us_index``. Forex
    #: and futures are absent because the venue publishes no currency class word
    #: and no perpetual order route, so ``broker_serves_sector`` answers False
    #: for both instead of claiming every sector.
    SECTORS_SERVED: tuple = ("crypto", "stocks", "commodities", "indices")

    #: Alpaca publishes its own filled trades, so ``get_my_trades`` reads
    #: ``list_fills`` instead of refusing.
    PUBLISHES_FILL_HISTORY: bool = True

    #: ``GET /v2/account/activities/FILL`` takes no symbol, so ``list_fills`` keeps
    #: one market from the account's whole list.
    FILLS_NAME_NO_MARKET: bool = True

    def __init__(self):
        super().__init__(VENUE_ID)
        self._auth_headers: dict[str, str] = {}
        self._base_url = PAPER_BASE
        self._data_url = DATA_BASE
        self._paper = True
        self._session = None

    async def connect(self, api_key: str, api_secret: str, paper: bool = True) -> bool:
        """Connect to Alpaca API."""
        self._auth_headers = {
            "APCA-API-KEY-ID": api_key,
            "APCA-API-SECRET-KEY": api_secret,
        }
        self._paper = paper
        self._base_url = PAPER_BASE if paper else LIVE_BASE

        try:
            # Test connection by fetching account
            account = await self.get_account()
            if account.account_id:
                self._connected = True
                logger.info(
                    "Connected to Alpaca (%s): equity=$%.2f, buying_power=$%.2f",
                    "paper" if paper else "LIVE",
                    account.equity,
                    account.buying_power,
                )
                return True
        except Exception as e:
            logger.error("Alpaca connection failed: %s", e)

        return False

    async def disconnect(self):
        """Disconnect from Alpaca."""
        self._connected = False
        if self._session:
            try:
                await self._session.close()
            except Exception as exc:
                logger.warning("Alpaca session already closed: %s", exc)
            self._session = None

    async def get_account(self) -> AccountInfo:
        """Get Alpaca account info."""
        data = await self._request("GET", "/v2/account")
        return AccountInfo(
            account_id=data.get("id", ""),
            equity=float(data.get("equity", 0)),
            cash=float(data.get("cash", 0)),
            buying_power=float(data.get("buying_power", 0)),
            portfolio_value=float(data.get("portfolio_value", 0)),
            day_trade_count=int(data.get("daytrade_count", 0)),
            pattern_day_trader=data.get("pattern_day_trader", False),
            account_blocked=data.get("account_blocked", False),
            trading_blocked=data.get("trading_blocked", False),
        )

    async def get_positions(self) -> list[StockPosition]:
        """Get all open positions."""
        data = await self._request("GET", "/v2/positions")
        rows: list[Any] = data if isinstance(data, list) else []
        return [position_record(row) for row in rows]

    async def get_position(self, symbol: str) -> Optional[StockPosition]:
        """Get position for a specific symbol."""
        asked = position_symbol(symbol, self.held_assets())
        try:
            p = await self._request("GET", f"/v2/positions/{asked}")
            return position_record(p)
        except Exception:
            return None

    async def place_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        order_type: OrderType = OrderType.MARKET,
        limit_price: float = 0,
        stop_price: float = 0,
        time_in_force: TimeInForce = TimeInForce.DAY,
        client_order_id: str = "",
    ) -> StockOrder:
        """Place one order via Alpaca, sized as a ``qty`` unit count.

        Alpaca's own order spec offers ``notional`` beside ``qty`` and takes one
        or the other; this body composes ``qty`` alone, so every built variant's
        unit count reaches the venue unchanged. ``published_time_in_force``
        names the time in force the venue takes for the market and quantity. A
        Create Order answer in ``ORDER_REFUSALS`` raises ``OrderRefused``.
        """
        held_tif = published_time_in_force(symbol, time_in_force, quantity)
        if held_tif is not time_in_force:
            logger.info(
                "Alpaca %s takes no %s time in force; sending %s",
                symbol,
                time_in_force.value,
                held_tif.value,
            )
        body = {
            "symbol": symbol,
            "qty": plain_decimal(quantity),
            "side": side.value,
            "type": order_type.value,
            "time_in_force": held_tif.value,
        }
        if order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT) and limit_price > 0:
            body["limit_price"] = plain_decimal(limit_price)
        if order_type in (OrderType.STOP, OrderType.STOP_LIMIT) and stop_price > 0:
            body["stop_price"] = str(stop_price)
        if client_order_id:
            body["client_order_id"] = str(client_order_id)

        data = await self._request("POST", "/v2/orders", body, refusals=ORDER_REFUSALS)
        return self._parse_order(data)

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an open order."""
        try:
            await self._request("DELETE", f"/v2/orders/{order_id}")
            return True
        except Exception:
            return False

    async def get_order(self, order_id: str) -> StockOrder:
        """Get order status."""
        data = await self._request("GET", f"/v2/orders/{order_id}")
        return self._parse_order(data)

    async def get_order_by_client_id(self, client_order_id: str) -> StockOrder:
        """The order ``CLIENT_ORDER_ROUTE`` answers for ``client_order_id``, read through ``_parse_order``."""
        from urllib.parse import quote

        asked = quote(str(client_order_id), safe="")
        data = await self._request(
            "GET", f"{CLIENT_ORDER_ROUTE}?client_order_id={asked}"
        )
        return self._parse_order(data)

    async def get_open_orders(self) -> list[StockOrder]:
        """Get all open orders."""
        data = await self._request("GET", "/v2/orders?status=open")
        return [self._parse_order(o) for o in data]

    async def get_quote(self, symbol: str) -> StockQuote:
        """Get latest quote."""
        quoted = await self._request(
            "GET",
            latest_path(symbol, CRYPTO_QUOTE_ROUTE, STOCK_QUOTE_ROUTE),
            base_url=self._data_url,
        )
        traded = await self._request(
            "GET",
            latest_path(symbol, CRYPTO_TRADE_ROUTE, STOCK_TRADE_ROUTE),
            base_url=self._data_url,
        )
        quote = latest_record(quoted, symbol, "quotes", "quote")
        trade = latest_record(traded, symbol, "trades", "trade")
        return StockQuote(
            symbol=symbol,
            bid=published_figure(quote.get("bp")) or 0.0,
            ask=published_figure(quote.get("ap")) or 0.0,
            last=published_figure(trade.get("p")) or 0.0,
            volume=0,
            timestamp=time.time(),
        )

    async def get_bars(
        self, symbol: str, timeframe: str = "1D", limit: int = 100
    ) -> list[dict]:
        """Get OHLCV bars."""
        from ..exchange.timeframes import candle_word

        alpaca_tf = candle_word(VENUE_ID, timeframe)

        data = await self._request(
            "GET",
            bars_path(symbol, alpaca_tf, limit),
            base_url=self._data_url,
        )

        bars = []
        for bar in bar_records(data, symbol):
            bars.append(
                {
                    "timestamp": bar.get("t", ""),
                    "open": bar.get("o"),
                    "high": bar.get("h"),
                    "low": bar.get("l"),
                    "close": bar.get("c"),
                    "volume": bar.get("v"),
                }
            )
        return bars

    async def get_market_status(self) -> dict:
        """Get current market status."""
        data = await self._request("GET", "/v2/clock")
        return {
            "is_open": data.get("is_open", False),
            "next_open": data.get("next_open", ""),
            "next_close": data.get("next_close", ""),
        }

    async def list_assets(self, status: str = "active") -> list[dict]:
        """Every asset record the broker publishes for ``status``, held for
        ``held_assets`` so ``record_markets`` can write them."""
        answered = await self._request("GET", f"/v2/assets?status={status}")
        rows: list[Any] = answered if isinstance(answered, list) else []
        self._assets = [row for row in rows if isinstance(row, dict)]
        return list(self._assets)

    async def list_fills(
        self,
        symbol: str = "",
        since_ms: Optional[float] = None,
        until_ms: Optional[float] = None,
        limit: Optional[int] = None,
    ) -> list[dict]:
        """Every ``FILL`` activity Alpaca publishes for ``symbol``, newest first,
        within the moments ``since_ms`` and ``until_ms`` bound and up to
        ``limit`` records.

        ``GET /v2/account/activities/FILL`` caps a page at
        ``FILL_PAGE_SIZE_MAX`` and takes no symbol, so this walks ``page_token``
        over the whole account's fills until ``limit`` of them name ``symbol``,
        until a page comes back short, or until ``FILL_PAGES_MAX`` pages have
        been read. A caller reads a short answer as the end of the ledger, so a
        walk that stops on the page ceiling is logged as a truncation.
        """
        query = [f"page_size={FILL_PAGE_SIZE_MAX}"]
        after = activity_moment(since_ms)
        if after:
            query.append(f"after={after}")
        until = activity_moment(until_ms)
        if until:
            query.append(f"until={until}")
        base = f"/v2/account/activities/{FILL_ACTIVITY_TYPE}?" + "&".join(query)
        wanted = fill_page_size(limit, ceiling=None)
        name = str(symbol or "")
        found: list[dict] = []
        next_page = ""
        pages = 0
        while pages < FILL_PAGES_MAX:
            path = base + (f"&page_token={next_page}" if next_page else "")
            answered = await self._request("GET", path)
            rows: list[Any] = answered if isinstance(answered, list) else []
            page = [row for row in rows if isinstance(row, dict)]
            pages += 1
            found.extend(
                row for row in page if not name or str(row.get("symbol") or "") == name
            )
            if len(page) < FILL_PAGE_SIZE_MAX or len(found) >= wanted:
                return found[:wanted]
            next_page = str(page[-1].get("id") or "")
            if not next_page:
                return found[:wanted]
        logger.warning(
            "Alpaca fills for %s stopped at %d pages with %d record(s); the "
            "ledger is longer than this walk read",
            name or "every market",
            pages,
            len(found),
        )
        return found[:wanted]

    def market_rules(self, asset: Any) -> MarketRules:
        """The ``MarketRules`` one of this broker's own asset records publishes,
        read through ``asset_rules`` so no broker is contacted."""
        return asset_rules(asset)

    def asset_sector(self, asset: Any) -> Optional[str]:
        """The sector one of this broker's own asset records names, read through
        ``asset_sector`` so no broker is contacted."""
        return asset_sector(asset)

    def _parse_order(self, data: dict) -> StockOrder:
        """Parse Alpaca order response."""
        return StockOrder(
            order_id=data.get("id", ""),
            symbol=data.get("symbol", ""),
            side=OrderSide(data.get("side", "buy")),
            order_type=OrderType(data.get("type", "market")),
            quantity=float(data.get("qty", 0)),
            limit_price=float(data.get("limit_price", 0) or 0),
            stop_price=float(data.get("stop_price", 0) or 0),
            time_in_force=TimeInForce(data.get("time_in_force", "day")),
            status=data.get("status", "new"),
            filled_qty=float(data.get("filled_qty", 0) or 0),
            avg_fill_price=float(data.get("filled_avg_price", 0) or 0),
            client_order_id=str(data.get("client_order_id") or ""),
        )

    async def _request(
        self,
        method: str,
        path: str,
        body: dict = None,
        base_url: str = None,
        refusals: frozenset = frozenset(),
    ) -> dict:
        """Make authenticated API request to Alpaca; ``record_venue_call`` writes the
        request's reason line, answered or not, and a status in ``refusals`` raises
        ``OrderRefused``."""
        import aiohttp

        from ..exchange.api_logger import record_venue_call
        from ..exchange.base import answer_error

        url = (base_url or self._base_url) + path
        headers = dict(self._auth_headers)

        if not self._session:
            self._session = aiohttp.ClientSession()

        started = time.monotonic()
        status = 0
        try:
            async with self._session.request(
                method, url, headers=headers, json=body
            ) as resp:
                status = resp.status
                if resp.status == 200:
                    return await resp.json()
                elif resp.status == 204:
                    return {}
                else:
                    text = await resp.text()
                    raise answer_error(
                        f"Alpaca API {resp.status}: {text}",
                        resp.status,
                        refusals,
                        Exception,
                    )
        finally:
            elapsed_ms = (time.monotonic() - started) * 1000
            record_venue_call(VENUE_ID, method, path, status, elapsed_ms)


#: Each venue id in ``SUPPORTED_BROKERS`` that has a ``BrokerBase`` subclass.
#: ``tradingview_webhook`` publishes no order interface and holds no class.
# ``interactivebrokers`` holds no row and is the same firm as ``IBKR_VENUE_ID``:
# ``www.ibkr.com`` redirects to ``www.interactivebrokers.com`` and serves the
# same 240,678 bytes. Removing the second id reshapes the Exchanges tab, which
# is its own row, so this registry names the one the rest of the tree reads.
BROKER_CONNECTORS: dict[str, type[BrokerBase]] = {
    VENUE_ID: AlpacaConnector,
    ETRADE_VENUE_ID: EtradeConnector,
    # Fidelity publishes no order route on any host, so this class answers
    # ``broker_connector_class`` with a named refusal in place of the silent
    # nothing a venue with no row gets: ``_connect_exchange_for_bot`` would
    # otherwise take the crypto path, where ccxt 4.5.85 carries no ``fidelity``.
    FIDELITY_VENUE_ID: FidelityConnector,
    IBKR_VENUE_ID: IbkrConnector,
    ROBINHOOD_VENUE_ID: RobinhoodMcpBroker,
    SCHWAB_VENUE_ID: SchwabConnector,
    TASTYTRADE_VENUE_ID: TastytradeConnector,
    WEBULL_VENUE_ID: WebullConnector,
}


def broker_connector_class(venue_id: Any) -> Optional[type[BrokerBase]]:
    """The ``BrokerBase`` subclass ``BROKER_CONNECTORS`` holds for ``venue_id``,
    and None for a venue with no broker connector.

    ``MainWindow._connect_exchange_for_bot`` reads this through
    ``broker_serves_sector``, and a venue id answering None takes a crypto path.
    """
    if not isinstance(venue_id, str):
        return None
    return BROKER_CONNECTORS.get(venue_id.strip().lower())


def broker_sectors(venue_id: Any) -> tuple:
    """The ``BrokerBase.SECTORS_SERVED`` one venue's broker class declares, and
    () for a venue ``broker_connector_class`` answers None for.

    An empty tuple from a venue that does hold a class narrows nothing, which
    ``broker_serves_sector`` reads as every sector.
    """
    held = broker_connector_class(venue_id)
    if held is None:
        return ()
    return tuple(getattr(held, "SECTORS_SERVED", ()) or ())


def broker_serves_sector(venue_id: Any, sector: Any = "") -> bool:
    """Whether one venue's broker route trades ``sector``.

    A venue whose ``broker_sectors`` is empty serves every sector, and a venue
    naming its own answers False outside them.
    """
    if broker_connector_class(venue_id) is None:
        return False
    named = broker_sectors(venue_id)
    held = str(sector or "").strip().lower()
    if not named or not held:
        return True
    return held in named


__all__ = [
    "ASSET_CLASS_SECTORS",
    "BROKER_CONNECTORS",
    "CLIENT_ORDER_ROUTE",
    "CRYPTO_ASSET_CLASS",
    "CRYPTO_ASSET_QUOTE",
    "CRYPTO_BARS_ROUTE",
    "CRYPTO_DEFAULT_TIME_IN_FORCE",
    "CRYPTO_LOCATION",
    "CRYPTO_QUOTE_ROUTE",
    "CRYPTO_SYMBOL_SEPARATOR",
    "CRYPTO_TIMES_IN_FORCE",
    "CRYPTO_TRADE_ROUTE",
    "DATA_BASE",
    "EQUITY_PRICE_INCREMENT",
    "EQUITY_PRICE_TIERS",
    "FILL_ACTIVITY_TYPE",
    "FILL_PAGES_MAX",
    "FILL_PAGE_SIZE_MAX",
    "FRACTIONAL_TIME_IN_FORCE",
    "LIVE_BASE",
    "PAPER_BASE",
    "STOCK_BARS_ROUTE",
    "STOCK_QUOTE_ROUTE",
    "STOCK_TRADE_ROUTE",
    "SUPPORTED_BROKERS",
    "VENUE_ID",
    "WHOLE_SHARE_INCREMENT",
    "AlpacaConnector",
    "activity_moment",
    "asset_rules",
    "asset_sector",
    "bar_records",
    "bars_path",
    "broker_connector_class",
    "broker_sectors",
    "broker_serves_sector",
    "class_sector",
    "crypto_symbol",
    "fill_page_size",
    "fractional_quantity",
    "latest_path",
    "latest_record",
    "legacy_symbol",
    "pair_symbol",
    "plain_decimal",
    "position_record",
    "position_symbol",
    "published_time_in_force",
    "rule_number",
    "size_increment",
]
