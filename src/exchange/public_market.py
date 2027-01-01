"""``public_market`` answers one venue's reader of ``products``, ``prices``, ``ticker`` and ``candles``, each read a ``MarketRead``."""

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
from .timeframes import VENUE_CANDLE_WORDS

#: Coinbase Advanced Trade's unauthenticated market root. Every path below hangs off it.
MARKET_BASE_URL = "https://api.coinbase.com/api/v3/brokerage/market/products"

REQUEST_TIMEOUT_S = 15.0
REQUEST_HEADERS = (("Accept", "application/json"),)

#: Coinbase's candle word for each timeframe, the ``coinbase`` row of ``VENUE_CANDLE_WORDS``.
GRANULARITY = VENUE_CANDLE_WORDS["coinbase"]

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

#: The ``route`` each reader class carries: how its reads reach the venue.
PUBLIC_ROUTE = "public"
KEYLESS_ROUTE = "keyless"
CONNECTOR_ROUTE = "connector"
UNREAD_ROUTE = "unread"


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
    from .ccxt_connector import market_record_keys

    product_id = str(raw.get("product_id") or "").upper()
    if not product_id:
        return None
    keys = market_record_keys(PUBLIC_EXCHANGE)
    base, _, quote = product_id.partition("-")
    return Product(
        symbol=product_id.replace("-", "/"),
        base=str(raw.get("base_currency_id") or base).upper(),
        quote=str(raw.get("quote_currency_id") or quote).upper(),
        price=_number(raw.get("price")),
        trades=_product_trades(
            raw.get(keys.trading_status),
            raw.get(keys.trading_disabled),
            None,
            keys.trading_value,
        ),
    )


class CoinbaseMarket:
    """Coinbase Advanced Trade's public market endpoints under ``MARKET_BASE_URL``, which carry no key and no signature."""

    route = PUBLIC_ROUTE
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

    route = KEYLESS_ROUTE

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

    route = CONNECTOR_ROUTE
    timeframes: tuple[str, ...] = ()
    max_candles: Optional[int] = None
    publishes_candles = True
    min_interval_s = 0.0

    def __init__(
        self,
        venue: str,
        connectors: Callable[[], dict],
        schedule: Optional[Callable[[Any], Optional[Future]]],
    ) -> None:
        self.venue = str(venue)
        self._connectors = connectors
        self._schedule = schedule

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

    route = UNREAD_ROUTE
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


#: The venue ``LiveFeedSource`` reads when it is handed none.
PUBLIC_EXCHANGE = "coinbase"

#: The second ccxt id a venue's contract markets load from, where the venue's
#: own ccxt id lists spot markets alone.
CONTRACT_CCXT_IDS: dict[str, str] = {"kraken": "krakenfutures"}

TICKERS_ACTION = "FETCH_TICKERS"
TICKERS_REASON = "ATA-SPM scan: each market's 24 h quote volume"
TICKERS_RESULT_FORMAT = "{count} tickers received"
MARKETS_RESULT_FORMAT = "{count} markets received"
CONTRACT_KINDS = ("swap", "future")


def contract_exchange(ccxt_id: str) -> Any:
    """A keyless ccxt instance of ``ccxt_id``, built as ``public_exchange``
    builds a venue's own, for the contract API ``CONTRACT_CCXT_IDS`` names."""
    import ccxt

    cls = resolve_ccxt_class(ccxt, ccxt_id)
    if cls is None:
        raise VenueRefused(NO_ANSWER, NO_CCXT_CLASS_FORMAT.format(venue=ccxt_id))
    return cls({"enableRateLimit": True, "timeout": CCXT_REQUEST_TIMEOUT_MS})


def declared_candle_limit(instance: Any, market: Any) -> Optional[int]:
    """The most candles one ``fetch_ohlcv`` answers for ``market``, as ccxt's
    ``features`` declares it, else None."""
    features = getattr(instance, "features", None) or {}
    kind = str((market or {}).get("type") or "spot")
    held = features.get(kind) or {}
    if kind in CONTRACT_KINDS and isinstance(held, dict):
        side = "linear" if (market or {}).get("linear") is not False else "inverse"
        held = held.get(side) or {}
    declared = ((held or {}).get("fetchOHLCV") or {}).get("limit")
    try:
        return int(declared) if declared else None
    except (TypeError, ValueError):
        return None


class KeylessReads:
    """One keyless ccxt instance's market, ticker and candle reads for
    ``venue``, each under ``_lock`` and logged through ``record_api``."""

    def __init__(self, venue: str, instance: Any) -> None:
        self.venue = str(venue)
        self.instance = instance
        self._lock = threading.Lock()

    def _logged(
        self,
        action: str,
        params: dict,
        reason: str,
        call: Callable[[], Any],
        result: Callable[[Any], str],
    ) -> Any:
        """``call`` under the lock, its answer or its error recorded through ``record_api``."""
        import time

        from .market_inspector_fetcher import (
            API_LEVEL_ERROR,
            API_LEVEL_SUCCESS,
            API_LEVEL_WARNING,
            record_api,
        )

        endpoint = action.lower()
        started = time.monotonic()
        try:
            with self._lock:
                answered = call()
        except Exception as exc:
            elapsed_ms = (time.monotonic() - started) * 1000
            text = f"{type(exc).__name__}: {exc}"
            record_api(
                self.venue,
                action,
                reason,
                endpoint,
                params,
                text,
                elapsed_ms,
                API_LEVEL_ERROR,
            )
            raise
        elapsed_ms = (time.monotonic() - started) * 1000
        level = API_LEVEL_SUCCESS if answered else API_LEVEL_WARNING
        record_api(
            self.venue,
            action,
            reason,
            endpoint,
            params,
            result(answered),
            elapsed_ms,
            level,
        )
        return answered

    def markets(self) -> dict:
        """``instance``'s market records, loaded by the first call alone."""
        from .market_inspector_fetcher import FETCH_MARKETS_ACTION, PRODUCTS_REASON

        held = getattr(self.instance, "markets", None)
        if held:
            return dict(held)
        loaded = self._logged(
            FETCH_MARKETS_ACTION,
            {},
            PRODUCTS_REASON,
            self.instance.load_markets,
            lambda answered: MARKETS_RESULT_FORMAT.format(count=len(answered or {})),
        )
        return dict(loaded or {})

    def holds(self, symbol: Any) -> bool:
        """True when the loaded markets name ``symbol``."""
        return str(symbol) in (getattr(self.instance, "markets", None) or {})

    def tickers(self, symbols: Optional[Sequence[str]] = None) -> dict:
        """One ``fetch_tickers`` read of ``symbols``, every market where None."""
        asked = list(symbols) if symbols else None
        answered = self._logged(
            TICKERS_ACTION,
            {"symbols": len(asked or [])},
            TICKERS_REASON,
            lambda: self.instance.fetch_tickers(asked),
            lambda held: TICKERS_RESULT_FORMAT.format(count=len(held or {})),
        )
        return dict(answered or {})

    def ohlcv(
        self, symbol: str, timeframe: str, limit: int, since: Optional[int] = None
    ) -> list:
        """``limit`` candles of ``timeframe``, held to ``declared_candle_limit``,
        after ``refuse_unserved`` passes the size."""
        from .market_inspector_fetcher import (
            CANDLES_RESULT_FORMAT,
            FETCH_OHLCV_ACTION,
            NO_CANDLES_RESULT,
            SCAN_REASON_FORMAT,
        )
        from .timeframes import refuse_unserved

        refuse_unserved(
            self.venue, str(timeframe), getattr(self.instance, "timeframes", None) or {}
        )
        market = (getattr(self.instance, "markets", None) or {}).get(str(symbol))
        ceiling = declared_candle_limit(self.instance, market)
        asked = min(int(limit), ceiling) if ceiling else int(limit)
        answered = self._logged(
            FETCH_OHLCV_ACTION,
            {"symbol": symbol, "timeframe": timeframe, "limit": asked},
            SCAN_REASON_FORMAT.format(bars=asked, timeframe=timeframe, symbol=symbol),
            lambda: self.instance.fetch_ohlcv(
                str(symbol), str(timeframe), since, asked
            ),
            lambda held: (
                CANDLES_RESULT_FORMAT.format(count=len(held))
                if held
                else NO_CANDLES_RESULT
            ),
        )
        return list(answered or [])


class PublicVenue:
    """One ccxt venue's keyless reads in a signed-in connector's shape:
    ``timeframes``, ``market_table``, ``get_all_tickers`` and ``get_ohlcv``."""

    PUBLISHES_CANDLES = True

    def __init__(self, venue: str, build: Callable[[str], Any] = public_exchange):
        from .ccxt_connector import apply_candle_words

        self.exchange_id = str(venue)
        self._ex = build(self.exchange_id)
        apply_candle_words(self.exchange_id, self._ex)
        self._reads = KeylessReads(self.exchange_id, self._ex)

    @property
    def timeframes(self) -> dict:
        """The candle sizes the instance declares, after the venue's candle words."""
        return dict(getattr(self._ex, "timeframes", None) or {})

    def market_table(self, load: bool = False) -> dict:
        """The instance's market records, read from the venue only where ``load`` is set."""
        if load:
            return self._reads.markets()
        return dict(getattr(self._ex, "markets", None) or {})

    async def get_all_tickers(self, symbols: Optional[list] = None) -> dict:
        """``KeylessReads.tickers`` on a worker thread."""
        import asyncio

        return await asyncio.to_thread(self._reads.tickers, symbols)

    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list:
        """``KeylessReads.ohlcv`` on a worker thread."""
        import asyncio

        return await asyncio.to_thread(
            self._reads.ohlcv, symbol, timeframe, limit, since
        )


class VenueWithContracts:
    """A venue's own reads, with ``contract_table`` and each contract symbol's
    reads sent to its ``CONTRACT_CCXT_IDS`` id."""

    def __init__(self, own: Any, contracts: KeylessReads) -> None:
        self._own = own
        self._contracts = contracts

    def __getattr__(self, name: str) -> Any:
        return getattr(self._own, name)

    def contract_table(self) -> dict:
        """The second API's market records, loaded once."""
        return self._contracts.markets()

    async def get_all_tickers(self, symbols: Optional[list] = None) -> dict:
        """The second API's tickers for contract ``symbols``, else the venue's own."""
        import asyncio

        if symbols and self._contracts.holds(list(symbols)[0]):
            return await asyncio.to_thread(self._contracts.tickers, symbols)
        return await self._own.get_all_tickers(symbols)

    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list:
        """A contract symbol's candles from the second API, else the venue's own."""
        import asyncio

        if self._contracts.holds(symbol):
            return await asyncio.to_thread(
                self._contracts.ohlcv, symbol, timeframe, limit, since
            )
        return await self._own.get_ohlcv(symbol, timeframe, limit, since)


class UnreachedVenue:
    """A venue the Market Inspector cannot read: each read raises
    ``VenueRefused`` carrying ``text``, and no other venue answers for it."""

    PUBLISHES_CANDLES = True

    def __init__(self, venue: str, text: str) -> None:
        self.exchange_id = str(venue)
        self.text = str(text)
        self.timeframes: dict = {}

    def market_table(self, load: bool = False) -> dict:
        """No records, and ``VenueRefused`` where ``load`` is set."""
        if load:
            raise VenueRefused(NO_ANSWER, self.text)
        return {}

    def contract_table(self) -> dict:
        """Raises the refusal."""
        raise VenueRefused(NO_ANSWER, self.text)

    async def get_all_tickers(self, symbols: Optional[list] = None) -> dict:
        """Raises the refusal for ``symbols``."""
        del symbols
        raise VenueRefused(NO_ANSWER, self.text)

    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list:
        """Raises the refusal for the read asked."""
        del symbol, timeframe, limit, since
        raise VenueRefused(NO_ANSWER, self.text)


_KEPT_READERS: dict[str, Any] = {}
_KEPT_LOCK = threading.Lock()


def _kept(key: str, build: Callable[[], Any]) -> Any:
    """The one reader ``_KEPT_READERS`` holds under ``key``, built on first use."""
    with _KEPT_LOCK:
        found = _KEPT_READERS.get(key)
        if found is None:
            found = build()
            _KEPT_READERS[key] = found
        return found


def venue_reader(venue: str, connectors: Optional[dict] = None) -> Any:
    """The source ``venue`` is read through: its connector in ``connectors``,
    else a kept ``PublicVenue``, else an ``UnreachedVenue``."""
    from ..stocks.alpaca_connector import broker_connector_class
    from .robinhood_connector import crypto_connector_class

    named = str(venue or "")
    own = (connectors or {}).get(named)
    if own is None and named in SUPPORTED_EXCHANGES:
        own = _kept(named, lambda: PublicVenue(named))
    if own is None:
        reached = crypto_connector_class(named) or broker_connector_class(named)
        text = NO_CONNECTOR_FORMAT if reached else NO_PUBLIC_READ_FORMAT
        return UnreachedVenue(named, text.format(venue=named))
    second = CONTRACT_CCXT_IDS.get(named)
    if not second:
        return own
    contracts = _kept(
        f"{named}:{second}", lambda: KeylessReads(named, contract_exchange(second))
    )
    return VenueWithContracts(own, contracts)


def venue_reads(venue: Any, connectors: Any = None) -> dict:
    """The ``{venue: venue_reader}`` reads of one named venue, empty where none
    is named."""
    named = str(venue or "").strip()
    if not named:
        return {}
    return {named: venue_reader(named, dict(connectors or {}))}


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
        return ConnectorMarket(named, connectors, schedule)
    return UnreadMarket(named)


__all__ = [
    "CONNECTOR_ROUTE",
    "CONTRACT_CCXT_IDS",
    "GRANULARITY",
    "KEYLESS_ROUTE",
    "MARKET_BASE_URL",
    "MAX_CANDLES",
    "NO_ANSWER",
    "PUBLIC_EXCHANGE",
    "PUBLIC_MARKETS",
    "PUBLIC_ROUTE",
    "TOO_MANY_REQUESTS",
    "UNREAD_ROUTE",
    "CcxtMarket",
    "CoinbaseMarket",
    "ConnectorMarket",
    "KeylessReads",
    "MarketRead",
    "Product",
    "PublicVenue",
    "UnreachedVenue",
    "UnreadMarket",
    "VenueRefused",
    "VenueWithContracts",
    "candle_row",
    "contract_exchange",
    "declared_candle_limit",
    "no_connectors",
    "product_id_for",
    "product_row",
    "public_exchange",
    "public_market",
    "venue_reader",
    "venue_reads",
]
