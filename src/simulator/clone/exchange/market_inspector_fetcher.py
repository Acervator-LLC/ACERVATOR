"""``fetch_htf_universe`` serves the Market Inspector its daily and weekly OHLC from the venues a press names, and ``_pick_universe`` ranks each venue's bulk tickers by 24 h quote volume.

``weekly_from_daily`` derives the weekly series through the stone tablets'
``_rollup`` when ``served_sizes`` lists no 1w timeframe for the venue.
``fetch_quote_volumes``, ``trading_products`` and ``trading_rules`` read that
venue's 24 h quote volumes, the bases it trades and their published rules off
its own market table. Every reader takes ``{venue: reads}``, the venue's
signed-in connector or its public reads.
"""

from __future__ import annotations

import asyncio
import logging
from src.simulator.clone.bubble import clock_time as time
from dataclasses import dataclass
from typing import Any, Iterable, Optional
from urllib.error import HTTPError

from ..trading.stone_tablets.ra_fetcher import RATE_LIMIT_HTTP_CODE
from ..trading.stone_tablets.registry import _rollup
from .api_logger import get_api_log
from .ccxt_connector import is_listed_market
from .market_pairs_scout import row_quote_volume_24h

logger = logging.getLogger("acervator.market_inspector_fetcher")


DEFAULT_TOP_N = 100
DEFAULT_MIN_REFRESH_S = 15 * 60
"""Default for the min_refresh_s argument of fetch_htf_universe, in seconds."""

DAILY_TIMEFRAME = "1d"
WEEKLY_TIMEFRAME = "1w"
DAYS_PER_WEEK = 7
DAY_MS = 86_400_000
WEEK_MS = DAYS_PER_WEEK * DAY_MS
#: 1970-01-01 is a Thursday; the first Monday, 1970-01-05, is four days on.
MONDAY_OFFSET_MS = 4 * DAY_MS

#: The public route waits this long between calls, the connector's own interval.
PUBLIC_MIN_INTERVAL_S = 0.1
FETCH_OHLCV_ACTION = "FETCH_OHLCV"
FETCH_MARKETS_ACTION = "FETCH_MARKETS"
SCAN_REASON_FORMAT = "ATA-SPM scan: {bars} candles ({timeframe}) for {symbol}"
PRODUCTS_REASON = "ATA-SPM scan: which products the venue trades"
CANDLES_RESULT_FORMAT = "{count} candles received"
NO_CANDLES_RESULT = "No data"
PRODUCTS_RESULT_FORMAT = "{trading} trading, {dead} not trading"
API_LEVEL_SUCCESS = "success"
API_LEVEL_WARNING = "warning"
API_LEVEL_ERROR = "error"
SCAN_DATA_USAGE = "Fed into the ATA-SPM voters and the live trade gates"
#: What a read names when the venue could not be reached, and when it answered.
VENUE_UNREACHABLE_FORMAT = "{venue} unreachable: {error}"
VENUE_REFUSED_FORMAT = "{venue} refused: {error}"
#: What ``fetch_htf_universe`` and the readers answer where the press named no venue.
NO_VENUE_TEXT = "no venue named"
#: What ``_read_pairs`` answers where ``history_span`` knows no candle length for the read.
UNTIMED_HISTORY_FORMAT = "{venue} has no candle length for {timeframe} history"
NO_VENUE_META_SOURCE = "no-venue"
#: The ``meta`` source a venue's own read answers, beside ``"cache"``.
VENUE_META_SOURCE = "exchange"
#: The ``meta`` key holding each fetched base symbol's venue.
SYMBOL_VENUES_KEY = "venues"
#: ccxt's transport failures, matched by class name so ccxt is not imported here.
UNREACHABLE_ERROR_NAMES = frozenset(
    {"NetworkError", "RequestTimeout", "ExchangeNotAvailable", "DDoSProtection"}
)
#: ccxt's answer to a 429, matched the same way.
RATE_LIMIT_ERROR_NAMES = frozenset({"RateLimitExceeded"})

_LAST_RESULTS: dict[str, tuple] = {}
"""Each venue's last network FetchResult and the time.monotonic() reading it landed at."""

_LAST_VOLUMES: dict[str, dict] = {}
_LAST_VOLUMES_MONO: dict[str, float] = {}
"""Each venue's 24 h quote volumes by base symbol and the time.monotonic() they landed at."""
NO_VOLUME_AGE = float("inf")
DAILY_BARS = 365
WEEKLY_BARS = 200

STABLECOIN_DENYLIST = {
    "USD",
    "USDT",
    "USDC",
    "DAI",
    "BUSD",
    "TUSD",
    "USDP",
    "USDD",
    "FRAX",
    "GUSD",
    "LUSD",
    "USDE",
    "USDS",
    "PYUSD",
    "FDUSD",
    "EURC",
    "EUR",
    "GBP",
    "JPY",
    "CAD",
    "AUD",
    "CHF",
    # Eight codes bitstamp's own /api/v2/currencies/ names as a currency or as
    # the token of one, each of which bases a market the scan would otherwise
    # pick as a crypto: SGD "Singapore dollar" carries type fiat, and XSGD
    # "StraitsX Singapore Dollar", EURCV "EUR CoinVertible", RLUSD "Ripple
    # USD", USDG "Global Dollar", VEUR "VNX Euro", VCHF "VNX Swiss Franc" and
    # UST "TerraUSD" each name their currency in the venue's own words.
    # Measured over the dollar-quoted spot markets of ten venues: 8 markets
    # leave bitstamp's universe, 6 kraken's, 3 gemini's, 2 each on gateio,
    # bitget, okx and okxus, 1 each on coinbase and kucoin, and none bitfinex's.
    # GYEN and ZUSD stay out: bitstamp names each only by its own ticker.
    "SGD",
    "XSGD",
    "EURCV",
    "RLUSD",
    "USDG",
    "VEUR",
    "VCHF",
    "UST",
}
DEFAULT_QUOTES = ("USD", "USDC", "USDT")  # accept these as USD-equivalent


@dataclass
class _Candle:
    """One OHLC bar built by _ohlcv_to_candles, with timestamp in seconds."""

    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


def _pick_universe(
    tickers: dict,
    top_n: int,
    active_symbols: set,
    accepted_quotes: Iterable[str] = DEFAULT_QUOTES,
) -> list[str]:
    """Rank tickers by 24 h quote volume and return the top_n CCXT symbols
    whose quote is in accepted_quotes.

    A base in active_symbols is appended even when it falls outside top_n,
    and a base in STABLECOIN_DENYLIST is dropped.
    """
    quotes = tuple(accepted_quotes)
    scored: list[tuple[float, str, str]] = []
    for sym, tk in (tickers or {}).items():
        if not isinstance(sym, str) or "/" not in sym:
            continue
        base, quote = sym.split("/", 1)
        base_u = base.upper()
        quote_u = quote.upper()
        if quote_u not in quotes:
            continue
        if base_u in STABLECOIN_DENYLIST:
            continue
        scored.append((row_quote_volume_24h(tk), base_u, sym))
    scored.sort(key=lambda t: -t[0])
    top = [sym for _v, _b, sym in scored[:top_n]]
    seen_bases = {sym.split("/", 1)[0].upper() for sym in top}
    for _v, base_u, sym in scored:
        if base_u in active_symbols and base_u not in seen_bases:
            top.append(sym)
            seen_bases.add(base_u)
    return top


def _quote_volumes(
    tickers: dict, accepted_quotes: Iterable[str] = DEFAULT_QUOTES
) -> dict[str, float]:
    """Each base symbol's largest 24 h quote volume across accepted_quotes.

    Reads the same rows and the same row_quote_volume_24h as _pick_universe,
    and drops a base in STABLECOIN_DENYLIST the same way.
    """
    quotes = tuple(accepted_quotes)
    found: dict[str, float] = {}
    for sym, tk in (tickers or {}).items():
        if not isinstance(sym, str) or "/" not in sym:
            continue
        base, quote = sym.split("/", 1)
        base_u = base.upper()
        if quote.upper() not in quotes or base_u in STABLECOIN_DENYLIST:
            continue
        volume = row_quote_volume_24h(tk)
        if volume > found.get(base_u, 0.0):
            found[base_u] = volume
    return found


def _record_quote_volumes(venue: str, volumes: dict) -> None:
    """Keep ``volumes`` as ``venue``'s ``_LAST_VOLUMES`` entry, stamped now."""
    _LAST_VOLUMES[str(venue)] = dict(volumes)
    _LAST_VOLUMES_MONO[str(venue)] = time.monotonic()


def quote_volume_age_s(venue: Any) -> float:
    """Seconds since ``venue``'s volumes landed, else NO_VOLUME_AGE."""
    named = str(venue or "")
    if not _LAST_VOLUMES.get(named):
        return NO_VOLUME_AGE
    return max(0.0, time.monotonic() - _LAST_VOLUMES_MONO.get(named, 0.0))


def cached_quote_volumes(venue: Any) -> dict[str, float]:
    """A copy of ``venue``'s ``_LAST_VOLUMES`` entry, whatever its age."""
    return dict(_LAST_VOLUMES.get(str(venue or "")) or {})


async def fetch_quote_volumes(
    reads: dict,
    min_refresh_s: float = DEFAULT_MIN_REFRESH_S,
) -> dict[str, float]:
    """The 24 h quote volume per base symbol each venue in ``reads`` answers.

    Serves a venue's ``_LAST_VOLUMES`` entry while younger than min_refresh_s,
    else asks its get_all_tickers.
    """
    volumes: dict[str, float] = {}
    for venue, source in (reads or {}).items():
        if quote_volume_age_s(venue) < float(min_refresh_s):
            found = cached_quote_volumes(venue)
        else:
            try:
                tickers = await source.get_all_tickers()
            except Exception as _tex:
                logger.warning("tickers fetch failed on %s: %s", venue, _tex)
                continue
            found = _quote_volumes(tickers)
            if found:
                _record_quote_volumes(venue, found)
        for base_u, volume in found.items():
            if volume > volumes.get(base_u, 0.0):
                volumes[base_u] = volume
    return volumes


def _ohlcv_to_candles(rows: list) -> list[_Candle]:
    out: list[_Candle] = []
    for r in rows or []:
        if not (isinstance(r, (list, tuple)) and len(r) >= 5):
            continue
        try:
            out.append(
                _Candle(
                    timestamp=int(r[0]) // 1000,
                    open=float(r[1]),
                    high=float(r[2]),
                    low=float(r[3]),
                    close=float(r[4]),
                    volume=float(r[5]) if len(r) > 5 else 0.0,
                )
            )
        except (TypeError, ValueError):
            continue
    return out


def weekly_rows_from_daily(rows: list) -> list:
    """One weekly OHLCV row per calendar week of daily rows, through the
    tablets' _rollup; each row is [ts_ms, open, high, low, close, volume].

    Each timestamp is moved back by MONDAY_OFFSET_MS before _rollup and forward
    after it, so every bucket starts on a Monday 00:00 UTC.
    """
    shifted = [[int(row[0]) - MONDAY_OFFSET_MS, *row[1:6]] for row in rows]
    return [
        [int(row[0]) + MONDAY_OFFSET_MS, *row[1:]]
        for row in _rollup(shifted, DAYS_PER_WEEK, WEEK_MS)
    ]


def weekly_from_daily(daily: list[_Candle]) -> list[_Candle]:
    """One weekly _Candle per calendar week of daily, through weekly_rows_from_daily."""
    rows = [
        [one.timestamp * 1000, one.open, one.high, one.low, one.close, one.volume]
        for one in daily
    ]
    return [
        _Candle(
            timestamp=int(row[0]) // 1000,
            open=float(row[1]),
            high=float(row[2]),
            low=float(row[3]),
            close=float(row[4]),
            volume=float(row[5]),
        )
        for row in weekly_rows_from_daily(rows)
    ]


def served_sizes(source: Any, venue: Any) -> tuple[str, ...]:
    """The candle sizes ``source`` reads for ``venue``: none where it publishes no candle read, its own ``timeframes`` table, else ``available_timeframes``."""
    from .timeframes import available_timeframes

    if not getattr(source, "PUBLISHES_CANDLES", True):
        return ()
    table = getattr(source, "timeframes", None)
    if not isinstance(table, dict):
        table = getattr(getattr(source, "_ex", None), "timeframes", None)
    if isinstance(table, dict) and table:
        return tuple(str(one) for one in table)
    return available_timeframes(str(venue or ""))


def exchange_timeframes(reads: Any) -> tuple[str, ...]:
    """Every size ``served_sizes`` answers for a venue in ``reads``, plus
    WEEKLY_TIMEFRAME while DAILY_TIMEFRAME is served, the key weekly_from_daily
    serves; no venue answers no size."""
    found: list[str] = []
    for venue, source in (reads or {}).items():
        for key in served_sizes(source, venue):
            if key not in found:
                found.append(key)
    if DAILY_TIMEFRAME in found and WEEKLY_TIMEFRAME not in found:
        found.append(WEEKLY_TIMEFRAME)
    return tuple(found)


def market_table(source: Any, load: bool = False) -> dict:
    """``source``'s ccxt market records: a public reader's ``market_table``, which reads them only where ``load`` is set, else a connector's ``_ex.markets``."""
    reader = getattr(source, "market_table", None)
    if callable(reader):
        return dict(reader(load) or {})
    return dict(getattr(getattr(source, "_ex", None), "markets", None) or {})


def asset_infos(source: Any) -> list:
    """The ``AssetInfo`` rows a connector holding no ccxt market table answers from ``get_markets``."""
    getter = getattr(source, "get_markets", None)
    if not callable(getter) or getattr(source, "_ex", None) is not None:
        return []
    return list(asyncio.run(getter()) or [])


def contract_markets(source: Any) -> list:
    """The listed, trading, unexpired contract records ``source`` reads, options
    left out, from ``contract_table``, ``market_table`` or ``asset_infos``."""
    from .ccxt_connector import is_contract_market, is_option_market

    reader = getattr(source, "contract_table", None)
    held = (
        list((reader() or {}).values())
        if callable(reader)
        else [
            one
            for one in market_table(source, load=True).values()
            if is_contract_market(one)
        ]
    )
    now_ms = time.time() * 1000.0
    found = [
        one
        for one in held
        if not is_option_market(one)
        and is_listed_market(one)
        and one.get("active") is not False
        and not (one.get("expiry") and float(one["expiry"]) <= now_ms)
    ]
    for info in asset_infos(source):
        rules = getattr(info, "rules", None)
        expiry = getattr(rules, "expiry_ms", None)
        if expiry is None and getattr(rules, "contract_size", None) is None:
            continue
        found.append(
            {
                "symbol": str(getattr(info, "symbol", "")),
                "base": str(getattr(info, "base", "")),
                "quote": str(getattr(info, "quote", "")),
                "contract": True,
                "future": True,
                "expiry": expiry,
                "active": bool(getattr(info, "active", True)),
                "info": {},
                "rules": rules,
            }
        )
    return found


def _product_trades(
    status: Any, trading_disabled: Any, active: Any, online: str
) -> bool:
    """True while ``status`` is ``online`` and ``trading_disabled`` is unset,
    ``active`` where the row carries neither."""
    if status is None and trading_disabled is None:
        return bool(active)
    listed = status is None or str(status).lower() == str(online).lower()
    return listed and not bool(trading_disabled)


def trading_products(
    reads: Any, accepted_quotes: Iterable[str] = DEFAULT_QUOTES
) -> dict[str, bool]:
    """Each base the venues in ``reads`` list against one of ``accepted_quotes``,
    True while ``_product_trades`` answers so on any such pair.

    A public reader's ``market_table`` loads on this call, and a connector
    holding none answers ``asset_infos``.
    """
    from .ccxt_connector import market_record_keys

    quotes = tuple(accepted_quotes)
    found: dict[str, bool] = {}
    for venue, source in (reads or {}).items():
        keys = market_record_keys(str(venue))
        for symbol, market in market_table(source, load=True).items():
            if not isinstance(symbol, str) or "/" not in symbol:
                continue
            base, quote = symbol.split("/", 1)
            if quote.upper() not in quotes:
                continue
            info = market.get("info") or {}
            if not isinstance(info, dict):
                info = {}
            trades = _product_trades(
                info.get(keys.trading_status) if keys.trading_status else None,
                info.get(keys.trading_disabled) if keys.trading_disabled else None,
                is_listed_market(market),
                keys.trading_value,
            )
            base_u = base.upper()
            found[base_u] = found.get(base_u, False) or trades
        for one in asset_infos(source):
            if str(getattr(one, "quote", "")).upper() not in quotes:
                continue
            base_u = str(getattr(one, "base", "")).upper()
            found[base_u] = found.get(base_u, False) or bool(
                getattr(one, "active", True)
            )
    return found


def trading_rules(
    reads: Any, accepted_quotes: Iterable[str] = DEFAULT_QUOTES
) -> dict[str, tuple]:
    """Each base's rules, the venue's last price and the symbol, off the
    ``market_table`` each venue in ``reads`` holds, as
    ``(MarketRules, price or None, symbol)``.

    ``market_table`` loads nothing here, so an empty answer says no venue
    holds a table yet.
    """
    from .ccxt_connector import CCXT_DECIMAL_PLACES, market_rules, record_price

    quotes = tuple(accepted_quotes)
    found: dict[str, tuple] = {}
    for venue, source in (reads or {}).items():
        holder = getattr(source, "_ex", None)
        mode = getattr(holder, "precisionMode", CCXT_DECIMAL_PLACES)
        for symbol, market in market_table(source).items():
            if not isinstance(symbol, str) or "/" not in symbol:
                continue
            base, quote = symbol.split("/", 1)
            if quote.upper() not in quotes:
                continue
            base_u = base.upper()
            if base_u in found:
                continue
            found[base_u] = (
                market_rules(market, mode, exchange_id=str(venue)),
                record_price(market),
                symbol,
            )
    return found


def record_api(
    exchange: str,
    action: str,
    reason: str,
    endpoint: str,
    params: dict,
    result: str,
    elapsed_ms: float,
    level: str,
) -> None:
    """One get_api_log record for a public read, with SCAN_DATA_USAGE and the cause why_now adds to reason."""
    from .api_logger import why_now

    get_api_log().record(
        exchange=exchange,
        action=action,
        reason=why_now(reason),
        endpoint=endpoint,
        params=params,
        result=result,
        elapsed_ms=elapsed_ms,
        level=level,
        data_usage=SCAN_DATA_USAGE,
    )


def rate_limited(exc: BaseException) -> bool:
    """True when ``exc`` is the venue's 429: an ``HTTPError`` with that code, or
    the ``RateLimitExceeded`` ccxt raises. The refusal such an answer leaves
    carries the code or the name, which ``ata_spm.is_rate_limited`` reads."""
    if isinstance(exc, HTTPError):
        return exc.code == RATE_LIMIT_HTTP_CODE
    names = {one.__name__ for one in type(exc).__mro__}
    return bool(names & RATE_LIMIT_ERROR_NAMES)


def venue_refusal(venue: str, exc: BaseException) -> str:
    """VENUE_UNREACHABLE_FORMAT for a transport failure, VENUE_REFUSED_FORMAT
    for an answer the venue gave; HTTPError is an answer."""
    error = f"{type(exc).__name__}: {exc}"
    if isinstance(exc, HTTPError):
        return VENUE_REFUSED_FORMAT.format(venue=venue, error=error)
    names = {one.__name__ for one in type(exc).__mro__}
    if names & RATE_LIMIT_ERROR_NAMES:
        return VENUE_REFUSED_FORMAT.format(venue=venue, error=error)
    if isinstance(exc, (OSError, TimeoutError)) or names & UNREACHABLE_ERROR_NAMES:
        return VENUE_UNREACHABLE_FORMAT.format(venue=venue, error=error)
    return VENUE_REFUSED_FORMAT.format(venue=venue, error=error)


async def _fetch_one_symbol(
    connector,
    symbol: str,
    weekly_native: bool,
) -> Optional[dict]:
    """Fetch DAILY_BARS daily candles for symbol, and WEEKLY_BARS weekly
    ones when weekly_native is set.

    Returns a map holding "1d", carrying "1w" only with 20 or more weekly
    bars, or None with under 20 daily bars.
    """
    try:
        daily_raw = await connector.get_ohlcv(symbol, "1d", DAILY_BARS)
    except Exception as _exc:  # noqa: BLE001 - per-symbol best-effort
        logger.debug("daily OHLCV fetch failed for %s: %s", symbol, _exc)
        return None
    daily = _ohlcv_to_candles(daily_raw)
    if len(daily) < 20:
        return None
    tf_map: dict = {"1d": daily}
    if weekly_native:
        try:
            weekly_raw = await connector.get_ohlcv(symbol, "1w", WEEKLY_BARS)
            weekly = _ohlcv_to_candles(weekly_raw)
            if len(weekly) >= 20:
                tf_map["1w"] = weekly
        except Exception as _wexc:  # noqa: BLE001 - fallback to resample
            logger.debug(
                "weekly OHLCV fetch failed for %s (fallback resample): %s",
                symbol,
                _wexc,
            )
    if "1w" not in tf_map:
        weekly = weekly_from_daily(daily)
        if len(weekly) >= 20:
            tf_map["1w"] = weekly
    return tf_map


def unserved_refusal(venue: Any, timeframe: Any, served: Any) -> str:
    """The ``refuse_unserved`` wording for ``timeframe`` on ``venue``, empty where ``served`` holds it."""
    from .timeframes import UnservedCandle, refuse_unserved

    try:
        refuse_unserved(str(venue), str(timeframe), served)
    except UnservedCandle as exc:
        return str(exc)
    return ""


def _listed_pairs(source: Any, base: str) -> list:
    """The ``DEFAULT_QUOTES`` pairs of ``base`` the source's ``market_table`` lists, every pair where it holds no table."""
    pairs = [f"{base}/{quote}" for quote in DEFAULT_QUOTES]
    markets = market_table(source, load=True)
    if not markets:
        return pairs
    return [one for one in pairs if one in markets]


async def fetch_symbol_timeframe_read(
    reads: dict,
    symbol: str,
    timeframe: str,
    bars: int = DAILY_BARS,
    before_s: Optional[float] = None,
) -> tuple[list, str]:
    """``bars`` candles for one base on ``timeframe`` from the first
    ``DEFAULT_QUOTES`` pair the venue in ``reads`` lists, through ``_read_pairs``.

    No base answers no candle and no refusal, and ``before_s`` reads the ``bars`` candles opening before that second.
    """
    base = str(symbol).strip().upper()
    if not base:
        return [], ""
    return await _read_pairs(
        reads, lambda source: _listed_pairs(source, base), timeframe, bars, before_s
    )


async def fetch_market_timeframe_read(
    reads: dict,
    market: str,
    timeframe: str,
    bars: int = DAILY_BARS,
    before_s: Optional[float] = None,
) -> tuple[list, str]:
    """``bars`` candles of the one ``market`` symbol on ``timeframe`` from the venue in ``reads``, through ``_read_pairs``."""
    named = str(market or "").strip()
    if not named:
        return [], ""
    return await _read_pairs(reads, lambda _source: [named], timeframe, bars, before_s)


def history_span(
    timeframe: str, venue_timeframe: str, bars: int, before_s: float
) -> Optional[tuple[int, int]]:
    """The ``venue_timeframe`` candle count and start millisecond covering ``bars`` ``timeframe`` candles before ``before_s``."""
    from ..trading.band_touch import MS_PER_S
    from .data_pool import TF_SECONDS

    asked_s = int(TF_SECONDS.get(str(timeframe), 0))
    venue_s = int(TF_SECONDS.get(str(venue_timeframe), 0))
    if asked_s <= 0 or venue_s <= 0:
        return None
    venue_bars = -(-int(bars) * asked_s // venue_s)
    return venue_bars, int((float(before_s) - venue_bars * venue_s) * MS_PER_S)


async def _read_pairs(
    reads: dict,
    pairs_of: Any,
    timeframe: str,
    bars: int,
    before_s: Optional[float] = None,
) -> tuple[list, str]:
    """The first candles a ``pairs_of`` pair answers on the venue in ``reads``,
    else the ``venue_refusal`` its last failed call left.

    With ``before_s`` the read starts at ``history_span`` and answers that pair's newest ``bars`` candles opening before ``before_s``.
    """
    asked = str(timeframe)
    if not reads:
        return [], NO_VENUE_TEXT
    refusal = ""
    for venue, source in reads.items():
        served = served_sizes(source, venue)
        weekly = asked == WEEKLY_TIMEFRAME and asked not in served
        venue_timeframe = DAILY_TIMEFRAME if weekly else asked
        unserved = unserved_refusal(venue, venue_timeframe, served)
        if unserved:
            refusal = unserved
            continue
        span = (
            (int(bars), None)
            if before_s is None
            else history_span(asked, venue_timeframe, bars, before_s)
        )
        if span is None:
            refusal = UNTIMED_HISTORY_FORMAT.format(venue=venue, timeframe=asked)
            continue
        try:
            pairs = pairs_of(source)
        except Exception as _mexc:
            refusal = venue_refusal(str(venue), _mexc)
            if rate_limited(_mexc):
                return [], refusal
            continue
        for pair in pairs:
            try:
                rows = await source.get_ohlcv(pair, venue_timeframe, *span)
            except Exception as _exc:  # noqa: BLE001 - per-pair best-effort
                logger.debug("OHLCV fetch failed on %s %s: %s", venue, pair, _exc)
                refusal = venue_refusal(str(venue), _exc)
                if rate_limited(_exc):
                    return [], refusal
                continue
            candles = _ohlcv_to_candles(rows)
            if not candles:
                continue
            held = weekly_from_daily(candles) if weekly else candles
            if before_s is None:
                return held, ""
            return [one for one in held if one.timestamp < before_s][-int(bars) :], ""
    return [], refusal


async def fetch_symbol_timeframe(
    reads: dict,
    symbol: str,
    timeframe: str,
    bars: int = DAILY_BARS,
) -> list:
    """The candles fetch_symbol_timeframe_read answers."""
    candles, _refusal = await fetch_symbol_timeframe_read(
        reads, symbol, timeframe, bars
    )
    return candles


@dataclass
class FetchResult:
    candles_by_symbol_by_tf: dict  # {base_sym: {"1d": [_Candle], "1w": [_Candle]}}
    closes_by_symbol: dict  # {base_sym: [daily close float, ...]}
    universe: list  # full CCXT symbols scanned
    # source, venue, age_seconds, error, symbol_count, plus elapsed_seconds once
    # a scan has run
    meta: dict


def _cached_result(venue: str, min_refresh_s: float) -> Optional[FetchResult]:
    """``venue``'s ``_LAST_RESULTS`` entry while younger than ``min_refresh_s``, carrying source "cache" and its age."""
    held = _LAST_RESULTS.get(venue)
    if held is None:
        return None
    result, landed = held
    age = time.monotonic() - landed
    if not 0.0 <= age < float(min_refresh_s):
        return None
    return FetchResult(
        candles_by_symbol_by_tf=result.candles_by_symbol_by_tf,
        closes_by_symbol=result.closes_by_symbol,
        universe=result.universe,
        meta={
            **dict(result.meta or {}),
            "source": "cache",
            "age_seconds": round(age, 3),
        },
    )


async def fetch_htf_universe(
    reads: dict,
    active_symbols: Optional[set] = None,
    top_n: int = DEFAULT_TOP_N,
    progress_cb=None,
    force_network: bool = False,
    min_refresh_s: float = DEFAULT_MIN_REFRESH_S,
) -> FetchResult:
    """Fetch daily and weekly OHLC for the top_n markets plus active_symbols on
    each venue in ``reads``, a base taken from the first venue serving it.

    ``meta`` names the first venue and, under ``SYMBOL_VENUES_KEY``, each base's
    venue. Serves the first venue's ``_cached_result`` unless force_network is
    set, and no venue named answers ``NO_VENUE_TEXT``.
    """
    active = set(active_symbols or set())
    venues = list((reads or {}).keys())
    if not venues:
        return FetchResult(
            candles_by_symbol_by_tf={},
            closes_by_symbol={},
            universe=[],
            meta={
                "source": NO_VENUE_META_SOURCE,
                "venue": "",
                "age_seconds": 0.0,
                "error": NO_VENUE_TEXT,
                "symbol_count": 0,
            },
        )
    named = str(venues[0])
    cached = None if force_network else _cached_result(named, min_refresh_s)
    if cached is not None:
        if progress_cb:
            progress_cb(
                f"Using cached scan ({int(cached.meta['age_seconds'])}s old; "
                f"refresh forces a new fetch)"
            )
        return cached

    candles_by_symbol_by_tf: dict = {}
    closes_by_symbol: dict = {}
    universe: list = []
    symbol_venues: dict[str, str] = {}
    fetch_start = time.time()
    combined_error: Optional[str] = None

    for eid, connector in reads.items():
        try:
            tickers = await connector.get_all_tickers()
        except Exception as _tex:
            logger.warning("tickers fetch failed on %s: %s", eid, _tex)
            combined_error = venue_refusal(str(eid), _tex)
            continue
        volumes = _quote_volumes(tickers)
        if volumes:
            _record_quote_volumes(str(eid), volumes)
        sub_universe = _pick_universe(tickers, top_n, active)
        if not sub_universe:
            continue
        weekly_native = WEEKLY_TIMEFRAME in served_sizes(connector, eid)
        for i, symbol in enumerate(sub_universe):
            base_u = symbol.split("/", 1)[0].upper()
            if base_u in candles_by_symbol_by_tf:
                continue
            tf_map = await _fetch_one_symbol(connector, symbol, weekly_native)
            if tf_map is None:
                continue
            candles_by_symbol_by_tf[base_u] = tf_map
            closes_by_symbol[base_u] = [c.close for c in tf_map["1d"]]
            symbol_venues[base_u] = str(eid)
            universe.append(symbol)
            if progress_cb is not None:
                try:
                    progress_cb(
                        f"[{eid}] fetched {i + 1}/{len(sub_universe)}: " f"{base_u}"
                    )
                except Exception as _cb_exc:  # noqa: BLE001
                    logger.debug(
                        "market inspector progress callback failed: %s", _cb_exc
                    )

    elapsed = time.time() - fetch_start
    # An empty scan returns here, so _LAST_RESULTS only ever holds data.
    if not candles_by_symbol_by_tf:
        return FetchResult(
            candles_by_symbol_by_tf={},
            closes_by_symbol={},
            universe=[],
            meta={
                "source": VENUE_META_SOURCE,
                "venue": named,
                "age_seconds": 0.0,
                "error": combined_error or "no OHLCV data returned",
                "symbol_count": 0,
                "elapsed_seconds": elapsed,
            },
        )

    result = FetchResult(
        candles_by_symbol_by_tf=candles_by_symbol_by_tf,
        closes_by_symbol=closes_by_symbol,
        universe=universe,
        meta={
            "source": VENUE_META_SOURCE,
            "venue": named,
            SYMBOL_VENUES_KEY: symbol_venues,
            "age_seconds": 0.0,
            "error": combined_error,
            "symbol_count": len(candles_by_symbol_by_tf),
            "elapsed_seconds": elapsed,
        },
    )
    _LAST_RESULTS[named] = (result, time.monotonic())
    return result
