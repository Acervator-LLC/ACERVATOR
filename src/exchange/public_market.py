"""Each venue's public market reads: its ``products``, its ``prices``, one market's ``ticker`` and its ``candles``.

``public_market`` answers the reader ``PUBLIC_MARKETS`` records for a venue, ``CcxtMarket`` for another ccxt venue id, ``ConnectorMarket`` for a broker or Robinhood, and ``UnreadMarket`` for any other id.
Each reader answers one ``MarketRead`` per read, whose ``run`` raises ``VenueRefused`` where the venue refuses or answers nothing.
"""

from __future__ import annotations

import json
import threading
import urllib.parse
from concurrent.futures import Future
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Optional, Sequence
from urllib.error import HTTPError

from ..core.safe_url import SafeRequest, safe_urlopen
from .base import Ticker
from .ccxt_connector import (
    CCXT_REQUEST_TIMEOUT_MS,
    DISABLE_FETCH_CURRENCIES,
    EXCHANGE_OPTIONS,
    SUPPORTED_EXCHANGES,
    SYNC_CALL_TIMEOUT_SEC,
    is_listed_market,
    resolve_ccxt_class,
)
from .market_inspector_fetcher import (
    PUBLIC_MIN_INTERVAL_S,
    RATE_LIMIT_ERROR_NAMES,
    _product_trades,
)

#: Coinbase Advanced Trade's unauthenticated market root. Every path below hangs off it.
MARKET_BASE_URL = "https://api.coinbase.com/api/v3/brokerage/market/products"

REQUEST_TIMEOUT_S = 15.0
REQUEST_HEADERS = (("Accept", "application/json"),)

#: Coinbase's candle granularity for each timeframe, the nine names its candles page lists.
GRANULARITY = {
    "1m": "ONE_MINUTE",
    "5m": "FIVE_MINUTE",
    "15m": "FIFTEEN_MINUTE",
    "30m": "THIRTY_MINUTE",
    "1h": "ONE_HOUR",
    "2h": "TWO_HOUR",
    "4h": "FOUR_HOUR",
    "6h": "SIX_HOUR",
    "1d": "ONE_DAY",
}

#: Coinbase caps one candle response at this many bars.
MAX_CANDLES = 350

TICKER_LIMIT = 1
TOO_MANY_REQUESTS = 429
RETRY_AFTER_HEADER = "Retry-After"

#: The product list's query name for the markets one prices read asks for.
PRICES_PARAM = "product_ids"

#: The status a refusal carries where no answer arrived.
NO_ANSWER = 0

NO_CCXT_CLASS_FORMAT = "ccxt holds no class for the venue id {venue}"
NO_CONNECTOR_FORMAT = (
    "{venue} answers market reads only through its signed-in connector, and none "
    "is signed in"
)
NO_LOOP_TEXT = "no event loop runs the connector's read"
NO_PUBLIC_READ_FORMAT = "{venue!r} offers no public market read"


class VenueRefused(Exception):
    """A read the venue refused: ``status`` its HTTP status, ``NO_ANSWER`` with no answer, and ``retry_after_s`` where it named one."""

    def __init__(
        self, status: int, message: str, retry_after_s: Optional[float] = None
    ) -> None:
        super().__init__(message)
        self.status = int(status)
        self.message = str(message)
        self.retry_after_s = retry_after_s


@dataclass(frozen=True)
class Product:
    """One market a venue lists: ``symbol`` as ``BASE/QUOTE``, ``base``, ``quote``, its ``price`` where answered, and ``trades``."""

    symbol: str
    base: str
    quote: str
    price: Optional[float]
    trades: bool


@dataclass(frozen=True)
class MarketRead:
    """One venue read: the ``endpoint`` and ``params`` an API log entry carries, and ``run``, which performs it."""

    endpoint: str
    params: dict
    run: Callable[[], Any]


def _number(value: Any) -> Optional[float]:
    """``value`` as a positive float, None otherwise."""
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _retry_after_s(headers: Any) -> Optional[float]:
    """The ``RETRY_AFTER_HEADER`` seconds ``headers`` carry, None without one."""
    try:
        raw = headers.get(RETRY_AFTER_HEADER) if headers is not None else None
        return float(raw) if raw is not None else None
    except (TypeError, ValueError, AttributeError):
        return None


def _venue_message(exc: HTTPError) -> str:
    """The ``message`` or ``error`` text in ``exc``'s JSON body, or ``exc.reason``."""
    try:
        body = json.loads(exc.read().decode("utf-8"))
        text = (
            body.get("message") or body.get("error") if isinstance(body, dict) else ""
        )
    except (OSError, ValueError, AttributeError):
        text = ""
    return str(text or exc.reason or "")


def _trade_time_s(raw: Any) -> float:
    """A trade's ``time`` stamp ``raw`` as epoch seconds, zero when unreadable."""
    if not raw:
        return 0.0
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0.0


def product_id_for(symbol: str) -> str:
    """``symbol`` as Coinbase's product id, ``BTC/USD`` giving ``BTC-USD``."""
    return str(symbol or "").replace("/", "-").upper()


def candle_row(raw: dict) -> Optional[list[float]]:
    """One Coinbase candle as ``[ts_ms, open, high, low, close, volume]``, None where a field is missing or not a number."""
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


def product_row(raw: dict) -> Optional[Product]:
    """One Coinbase product ``raw`` as a ``Product``; None when it names no id."""
    product_id = str(raw.get("product_id") or "").upper()
    if not product_id:
        return None
    base, _, quote = product_id.partition("-")
    return Product(
        symbol=product_id.replace("-", "/"),
        base=str(raw.get("base_currency_id") or base).upper(),
        quote=str(raw.get("quote_currency_id") or quote).upper(),
        price=_number(raw.get("price")),
        trades=_product_trades(raw.get("status"), raw.get("trading_disabled"), None),
    )


class CoinbaseMarket:
    """Coinbase Advanced Trade's public market endpoints under ``MARKET_BASE_URL``, which carry no key and no signature."""

    timeframes: tuple[str, ...] = tuple(GRANULARITY)
    max_candles: Optional[int] = MAX_CANDLES
    publishes_candles = True
    min_interval_s = PUBLIC_MIN_INTERVAL_S

    def __init__(
        self,
        venue: str,
        base_url: str = MARKET_BASE_URL,
        timeout_s: float = REQUEST_TIMEOUT_S,
    ) -> None:
        self.venue = str(venue)
        self._base_url = str(base_url).rstrip("/")
        self._root = urllib.parse.urlsplit(self._base_url).path
        self._timeout_s = float(timeout_s)

    def _endpoint(self, path: str) -> str:
        """The venue path an API log entry names for ``path``, its query cut."""
        return f"{self._root}/{path.split('?', 1)[0]}".rstrip("/")

    def _get(self, path: str) -> Any:
        """The JSON body ``path`` under ``MARKET_BASE_URL`` answers; ``VenueRefused`` on any other answer."""
        url = (
            f"{self._base_url}/{path}"
            if path and not path.startswith("?")
            else f"{self._base_url}{path}"
        )
        request = SafeRequest(url)
        for name, value in REQUEST_HEADERS:
            request.add_header(name, value)
        try:
            with safe_urlopen(request, timeout=self._timeout_s) as answer:
                body = json.loads(answer.read().decode("utf-8"))
                status = int(answer.status)
        except HTTPError as exc:
            raise VenueRefused(
                int(exc.code), _venue_message(exc), _retry_after_s(exc.headers)
            ) from None
        except (OSError, ValueError) as exc:
            raise VenueRefused(NO_ANSWER, f"{type(exc).__name__}: {exc}") from None
        if status != 200:
            raise VenueRefused(status, "")
        return body

    def products_read(self) -> MarketRead:
        """One read of the product list, answering every ``Product`` it names."""

        def run() -> list[Product]:
            body = self._get("")
            rows = body.get("products") if isinstance(body, dict) else None
            found = [product_row(one) for one in rows or [] if isinstance(one, dict)]
            return [one for one in found if one is not None]

        return MarketRead(self._endpoint(""), {}, run)

    def prices_read(self, symbols: Sequence[str]) -> MarketRead:
        """One read of the product list for ``symbols`` under ``PRICES_PARAM``, answering each priced symbol's price."""
        wanted = {product_id_for(one): str(one) for one in symbols}
        ids = sorted(wanted)
        path = "?" + urllib.parse.urlencode({PRICES_PARAM: ids}, doseq=True)

        def run() -> dict[str, float]:
            body = self._get(path)
            rows = body.get("products") if isinstance(body, dict) else None
            answered = [product_row(one) for one in rows or [] if isinstance(one, dict)]
            return {
                wanted[product_id_for(one.symbol)]: float(one.price)
                for one in answered
                if one is not None
                and product_id_for(one.symbol) in wanted
                and one.price
            }

        return MarketRead(self._endpoint(path), {PRICES_PARAM: ids}, run)

    def ticker_read(self, symbol: str) -> MarketRead:
        """One read of ``symbol``'s last trade with the book's best bid and best ask."""
        key = product_id_for(symbol)
        path = f"{key}/ticker?limit={TICKER_LIMIT}"

        def run() -> Ticker:
            body = self._get(path)
            held = body if isinstance(body, dict) else {}
            trades = [one for one in held.get("trades") or [] if isinstance(one, dict)]
            first = trades[0] if trades else {}
            return Ticker(
                symbol=str(symbol),
                bid=_number(held.get("best_bid")) or 0.0,
                ask=_number(held.get("best_ask")) or 0.0,
                last=_number(first.get("price")) or 0.0,
                volume_24h=0.0,
                timestamp=_trade_time_s(first.get("time")),
            )

        params = {"symbol": symbol, "limit": TICKER_LIMIT}
        return MarketRead(self._endpoint(path), params, run)

    def candles_read(
        self,
        symbol: str,
        timeframe: str,
        start_s: int,
        end_s: int,
        limit: int,
        newest: bool = True,
    ) -> MarketRead:
        """One read of ``limit`` bars of ``timeframe`` between ``start_s`` and ``end_s``; a timeframe outside ``GRANULARITY`` is sent as spelled."""
        del newest
        granularity = GRANULARITY.get(str(timeframe or ""), str(timeframe or ""))
        path = (
            f"{product_id_for(symbol)}/candles?start={start_s}&end={end_s}"
            f"&granularity={granularity}&limit={limit}"
        )

        def run() -> list[list[float]]:
            body = self._get(path)
            held = body if isinstance(body, dict) else {}
            answered = [
                one for one in held.get("candles") or [] if isinstance(one, dict)
            ]
            rows = [row for row in map(candle_row, answered) if row is not None]
            rows.sort(key=lambda row: row[0])
            return rows[-limit:]

        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "granularity": granularity,
            "start": start_s,
            "end": end_s,
            "limit": limit,
        }
        return MarketRead(self._endpoint(path), params, run)


def public_exchange(venue: str) -> Any:
    """A ccxt instance of ``venue``'s ccxt id built with no key, its ``EXCHANGE_OPTIONS`` applied."""
    import ccxt

    cls = resolve_ccxt_class(ccxt, SUPPORTED_EXCHANGES[venue])
    if cls is None:
        raise VenueRefused(NO_ANSWER, NO_CCXT_CLASS_FORMAT.format(venue=venue))
    options = {"defaultType": "spot", **(EXCHANGE_OPTIONS.get(venue) or {})}
    built = cls(
        {
            "enableRateLimit": True,
            "timeout": CCXT_REQUEST_TIMEOUT_MS,
            "options": options,
        }
    )
    if venue in DISABLE_FETCH_CURRENCIES:
        built.has["fetchCurrencies"] = False
    return built


def ccxt_refusal(exc: BaseException) -> VenueRefused:
    """``exc`` from ccxt as a ``VenueRefused``, ``TOO_MANY_REQUESTS`` for a class ``RATE_LIMIT_ERROR_NAMES`` names."""
    status = (
        TOO_MANY_REQUESTS if type(exc).__name__ in RATE_LIMIT_ERROR_NAMES else NO_ANSWER
    )
    return VenueRefused(status, f"{type(exc).__name__}: {exc}")


def ccxt_ticker(symbol: str, raw: Any) -> Ticker:
    """One ccxt ticker dict ``raw`` as a ``Ticker``, ``close`` standing for an absent ``last``."""
    held = raw if isinstance(raw, dict) else {}
    stamp = _number(held.get("timestamp"))
    return Ticker(
        symbol=str(symbol),
        bid=_number(held.get("bid")) or 0.0,
        ask=_number(held.get("ask")) or 0.0,
        last=_number(held.get("last")) or _number(held.get("close")) or 0.0,
        volume_24h=_number(held.get("baseVolume")) or 0.0,
        timestamp=stamp / 1000.0 if stamp else 0.0,
    )


class CcxtMarket:
    """One ccxt venue id's public reads through the instance ``public_exchange`` builds with no key."""

    def __init__(
        self, venue: str, build: Callable[[str], Any] = public_exchange
    ) -> None:
        self.venue = str(venue)
        self._build = build
        self._held: Any = None
        self._lock = threading.Lock()

    def _exchange(self) -> Any:
        """The ccxt instance, built on first use."""
        with self._lock:
            if self._held is None:
                self._held = self._build(self.venue)
            return self._held

    @property
    def timeframes(self) -> tuple[str, ...]:
        """The candle sizes ccxt declares for this venue id."""
        return tuple((self._exchange().timeframes or {}).keys())

    @property
    def max_candles(self) -> Optional[int]:
        """The most candles one read returns, as ccxt's spot ``fetchOHLCV`` feature declares it; None where it declares none."""
        spot = (getattr(self._exchange(), "features", None) or {}).get("spot") or {}
        declared = (spot.get("fetchOHLCV") or {}).get("limit")
        return int(declared) if declared else None

    @property
    def publishes_candles(self) -> bool:
        """Whether ccxt declares ``fetchOHLCV`` for this venue id."""
        return bool(self._exchange().has.get("fetchOHLCV"))

    @property
    def min_interval_s(self) -> float:
        """This venue id's own pace, ccxt's ``rateLimit`` in seconds."""
        return float(self._exchange().rateLimit or 0.0) / 1000.0

    def _call(self, method: str, *args: Any) -> Any:
        """``method`` of the ccxt instance on ``args``, a ccxt error raised as ``ccxt_refusal``."""
        import ccxt

        try:
            return getattr(self._exchange(), method)(*args)
        except (ccxt.BaseError, OSError) as exc:
            raise ccxt_refusal(exc) from None

    def _listed(self, symbols: Sequence[str]) -> list[str]:
        """Each of ``symbols`` the venue's loaded markets hold."""
        markets = self._call("load_markets") or {}
        return [str(one) for one in symbols if str(one) in markets]

    def products_read(self) -> MarketRead:
        """One ``load_markets`` read, answering a ``Product`` per spot market the venue still lists."""

        def run() -> list[Product]:
            markets = self._call("load_markets") or {}
            return [
                Product(
                    symbol=str(market.get("symbol") or ""),
                    base=str(market.get("base") or "").upper(),
                    quote=str(market.get("quote") or "").upper(),
                    price=None,
                    trades=market.get("active") is not False,
                )
                for market in markets.values()
                if market.get("spot") and is_listed_market(market)
            ]

        return MarketRead("load_markets", {}, run)

    def prices_read(self, symbols: Sequence[str]) -> MarketRead:
        """One ``fetch_tickers`` read of the listed ``symbols``, answering each one's last price."""
        asked = sorted({str(one) for one in symbols})

        def run() -> dict[str, float]:
            listed = self._listed(asked)
            if not listed:
                return {}
            answered = self._call("fetch_tickers", listed) or {}
            found: dict[str, float] = {}
            for one in listed:
                price = ccxt_ticker(one, answered.get(one)).last
                if price > 0:
                    found[one] = price
            return found

        return MarketRead("fetch_tickers", {"symbols": asked}, run)

    def ticker_read(self, symbol: str) -> MarketRead:
        """One ``fetch_ticker`` read of ``symbol``."""

        def run() -> Ticker:
            return ccxt_ticker(symbol, self._call("fetch_ticker", str(symbol)))

        return MarketRead("fetch_ticker", {"symbol": symbol}, run)

    def candles_read(
        self,
        symbol: str,
        timeframe: str,
        start_s: int,
        end_s: int,
        limit: int,
        newest: bool = True,
    ) -> MarketRead:
        """One ``fetch_ohlcv`` read: the newest ``limit`` bars where ``newest``, else ``limit`` bars from ``start_s`` up to ``end_s``."""
        since = None if newest else int(start_s) * 1000

        def run() -> list[list[float]]:
            answered = self._call(
                "fetch_ohlcv", str(symbol), str(timeframe), since, int(limit)
            )
            rows = [
                [float(figure or 0.0) for figure in row[:6]]
                for row in answered or []
                if isinstance(row, (list, tuple)) and len(row) >= 6
            ]
            if not newest:
                rows = [row for row in rows if row[0] <= int(end_s) * 1000]
            rows.sort(key=lambda row: row[0])
            return rows[-limit:]

        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "since": since,
            "limit": limit,
        }
        return MarketRead("fetch_ohlcv", params, run)


class ConnectorMarket:
    """A broker's or Robinhood's reads through the connector ``connectors`` holds signed in for the venue, run by ``schedule``."""

    timeframes: tuple[str, ...] = ()
    max_candles: Optional[int] = None
    min_interval_s = 0.0

    def __init__(
        self,
        venue: str,
        connectors: Callable[[], dict],
        schedule: Optional[Callable[[Any], Optional[Future]]],
        connector_class: Any = None,
    ) -> None:
        self.venue = str(venue)
        self._connectors = connectors
        self._schedule = schedule
        self._connector_class = connector_class

    @property
    def publishes_candles(self) -> bool:
        """``PUBLISHES_CANDLES`` of the connector in reach, else of the venue's connector class."""
        held = (self._connectors() or {}).get(self.venue)
        source = held if held is not None else self._connector_class
        return bool(getattr(source, "PUBLISHES_CANDLES", True))

    def _await(self, read: Callable[[Any], Any]) -> Any:
        """``read`` of the signed-in connector, run by ``schedule`` and waited on for ``SYNC_CALL_TIMEOUT_SEC``."""
        connector = (self._connectors() or {}).get(self.venue)
        if connector is None:
            raise VenueRefused(NO_ANSWER, NO_CONNECTOR_FORMAT.format(venue=self.venue))
        future = self._schedule(read(connector)) if self._schedule is not None else None
        if future is None:
            raise VenueRefused(NO_ANSWER, NO_LOOP_TEXT)
        try:
            return future.result(timeout=SYNC_CALL_TIMEOUT_SEC)
        except FutureTimeout:
            future.cancel()
            raise VenueRefused(
                NO_ANSWER, f"no answer within {SYNC_CALL_TIMEOUT_SEC:.0f}s"
            ) from None
        except Exception as exc:
            raise VenueRefused(NO_ANSWER, f"{type(exc).__name__}: {exc}") from None

    def products_read(self) -> MarketRead:
        """One ``get_markets`` read, answering a ``Product`` per market the connector answers."""

        def run() -> list[Product]:
            markets = self._await(lambda connector: connector.get_markets()) or []
            return [
                Product(
                    symbol=str(getattr(one, "symbol", "") or ""),
                    base=str(getattr(one, "base", "") or "").upper(),
                    quote=str(getattr(one, "quote", "") or "").upper(),
                    price=None,
                    trades=bool(getattr(one, "active", True)),
                )
                for one in markets
            ]

        return MarketRead("get_markets", {}, run)

    def prices_read(self, symbols: Sequence[str]) -> MarketRead:
        """One ``get_ticker`` read per symbol of ``symbols``, the connector holding no read of many markets at once."""
        asked = sorted({str(one) for one in symbols})

        def run() -> dict[str, float]:
            found: dict[str, float] = {}
            for one in asked:
                price = self.ticker_read(one).run().last
                if price > 0:
                    found[one] = price
            return found

        return MarketRead("get_ticker", {"symbols": asked}, run)

    def ticker_read(self, symbol: str) -> MarketRead:
        """One ``get_ticker`` read of ``symbol``."""

        def run() -> Ticker:
            held = self._await(lambda connector: connector.get_ticker(str(symbol)))
            return Ticker(
                symbol=str(symbol),
                bid=_number(getattr(held, "bid", 0.0)) or 0.0,
                ask=_number(getattr(held, "ask", 0.0)) or 0.0,
                last=_number(getattr(held, "last", 0.0)) or 0.0,
                volume_24h=_number(getattr(held, "volume_24h", 0.0)) or 0.0,
                timestamp=_number(getattr(held, "timestamp", 0.0)) or 0.0,
            )

        return MarketRead("get_ticker", {"symbol": symbol}, run)

    def candles_read(
        self,
        symbol: str,
        timeframe: str,
        start_s: int,
        end_s: int,
        limit: int,
        newest: bool = True,
    ) -> MarketRead:
        """One ``get_ohlcv`` read: the newest ``limit`` bars where ``newest``, else ``limit`` bars from ``start_s`` up to ``end_s``."""
        since = None if newest else int(start_s) * 1000

        def run() -> list[list[float]]:
            answered = self._await(
                lambda connector: connector.get_ohlcv(
                    str(symbol), str(timeframe), int(limit), since
                )
            )
            rows = [
                [float(figure or 0.0) for figure in row[:6]]
                for row in answered or []
                if isinstance(row, (list, tuple)) and len(row) >= 6
            ]
            if not newest:
                rows = [row for row in rows if row[0] <= int(end_s) * 1000]
            rows.sort(key=lambda row: row[0])
            return rows[-limit:]

        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "since": since,
            "limit": limit,
        }
        return MarketRead("get_ohlcv", params, run)


class UnreadMarket:
    """A venue id no record serves: every read raises ``VenueRefused`` naming the id, and no other venue answers for it."""

    timeframes: tuple[str, ...] = ()
    max_candles: Optional[int] = None
    publishes_candles = False
    min_interval_s = 0.0

    def __init__(self, venue: str) -> None:
        self.venue = str(venue)

    def _refused(self, endpoint: str) -> MarketRead:
        """A ``MarketRead`` whose ``run`` raises ``NO_PUBLIC_READ_FORMAT`` for the venue."""

        def run() -> Any:
            raise VenueRefused(
                NO_ANSWER, NO_PUBLIC_READ_FORMAT.format(venue=self.venue)
            )

        return MarketRead(endpoint, {}, run)

    def products_read(self) -> MarketRead:
        """A refused product read."""
        return self._refused("products")

    def prices_read(self, symbols: Sequence[str]) -> MarketRead:
        """A refused prices read of ``symbols``."""
        del symbols
        return self._refused("prices")

    def ticker_read(self, symbol: str) -> MarketRead:
        """A refused ticker read of ``symbol``."""
        del symbol
        return self._refused("ticker")

    def candles_read(
        self,
        symbol: str,
        timeframe: str,
        start_s: int,
        end_s: int,
        limit: int,
        newest: bool = True,
    ) -> MarketRead:
        """A refused candle read."""
        del symbol, timeframe, start_s, end_s, limit, newest
        return self._refused("candles")


#: The venues whose public reads have a record of their own; every other ccxt id reads through ``CcxtMarket``.
PUBLIC_MARKETS: dict[str, Callable[[str], Any]] = {"coinbase": CoinbaseMarket}


def no_connectors() -> dict:
    """No signed-in connector, the source a reader holds before a window hands it one."""
    return {}


def public_market(
    venue: str,
    connectors: Callable[[], dict] = no_connectors,
    schedule: Optional[Callable[[Any], Optional[Future]]] = None,
) -> Any:
    """The reader of ``venue``'s public market reads: its ``PUBLIC_MARKETS`` record, ``CcxtMarket``, ``ConnectorMarket`` or ``UnreadMarket``."""
    from ..stocks.alpaca_connector import broker_connector_class
    from .robinhood_connector import crypto_connector_class

    named = str(venue or "")
    record = PUBLIC_MARKETS.get(named)
    if record is not None:
        return record(named)
    if named in SUPPORTED_EXCHANGES:
        return CcxtMarket(named)
    connector_class = crypto_connector_class(named) or broker_connector_class(named)
    if connector_class is not None:
        return ConnectorMarket(named, connectors, schedule, connector_class)
    return UnreadMarket(named)


__all__ = [
    "GRANULARITY",
    "MARKET_BASE_URL",
    "MAX_CANDLES",
    "NO_ANSWER",
    "PUBLIC_MARKETS",
    "TOO_MANY_REQUESTS",
    "CcxtMarket",
    "CoinbaseMarket",
    "ConnectorMarket",
    "MarketRead",
    "Product",
    "UnreadMarket",
    "VenueRefused",
    "candle_row",
    "no_connectors",
    "product_id_for",
    "product_row",
    "public_exchange",
    "public_market",
]
