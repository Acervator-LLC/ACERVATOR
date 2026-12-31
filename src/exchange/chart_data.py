"""Chart candles: a venue ``recorded_candle_venue`` names reads ``minute_record``; every
other venue reads its ``MarketDataPool`` slot, then
``ChartDataFetcher._earlier_candles``."""

from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger("acervator.chart_data")

#: The source label of candles ``ChartDataFetcher._fetch_record`` answers.
RECORD_SOURCE_FORMAT = "{venue} minute record"

#: The line a chart draws where ``minute_record`` holds no candle at the size picked.
RECORD_WAITS_FORMAT = (
    "WAITING: the {venue} minute record holds no {timeframe} candle of {symbol} "
    "yet. It gains one price in each minute a bot reads the price."
)

#: The line a chart draws for a market whose record names no venue.
NO_VENUE_FORMAT = "{symbol} names no exchange, so this chart reads no candle."

#: The line a chart draws where the window holds no connection to the venue.
NO_CONNECTION_FORMAT = (
    "{venue} has no connection open, so this chart reads no {timeframe} candle "
    "of {symbol}."
)

#: The line a chart draws where the venue's candle read raised.
VENUE_REFUSED_FORMAT = "{venue} answered no {timeframe} candles of {symbol}: {cause}"

#: The line a chart draws where the venue answered no candle.
VENUE_EMPTY_FORMAT = "{venue} answered no {timeframe} candle of {symbol}."

#: What ``ChartDataFetcher._earlier_candles`` names its venue read as feeding.
HISTORY_FEEDS_FORMAT = "the {timeframe} chart's indicator history of {symbol}"

#: Why ``ChartDataFetcher._earlier_candles`` asks the venue now.
HISTORY_CAUSE_FORMAT = "the held candles stop short of the {count} before {opened} UTC"


@dataclass
class OHLCVCandle:
    time: int  # Unix timestamp (seconds)
    open: float
    high: float
    low: float
    close: float
    volume: float


def ohlcv_candles(rows: list) -> list[OHLCVCandle]:
    """One ``OHLCVCandle`` per CCXT ``[timestamp_ms, open, high, low, close, volume]`` row of ``rows``."""
    return [
        OHLCVCandle(
            time=int(row[0] / 1000),
            open=float(row[1]),
            high=float(row[2]),
            low=float(row[3]),
            close=float(row[4]),
            volume=float(row[5]),
        )
        for row in rows or []
        if isinstance(row, (list, tuple)) and len(row) >= 6
    ]


class ChartDataFetcher:
    """One venue's candles, or why none draw."""

    def __init__(self) -> None:
        # Per (venue, symbol, timeframe): candles held by time, the span held, the window refused.
        self._held: dict[tuple, dict[int, OHLCVCandle]] = {}
        self._covered: dict[tuple, tuple[int, int]] = {}
        self._refused_at: dict[tuple, int] = {}

    async def fetch(
        self,
        symbol: str,
        timeframe: str = "1h",
        exchange=None,
        limit: int = 100,
        venue: str = "",
        history: int = 0,
    ) -> tuple[list[OHLCVCandle], str]:
        """The newest ``limit`` candles after up to ``history`` earlier ones, and their source, or none and the cause."""
        from .robinhood_connector import recorded_candle_venue
        from .timeframes import UnservedCandle, available_timeframes, refuse_unserved

        named = str(venue or getattr(exchange, "exchange_id", "") or "")
        earlier = max(0, int(history))
        if recorded_candle_venue(named):
            return self._fetch_record(named, symbol, timeframe, limit + earlier)
        if not named:
            return [], NO_VENUE_FORMAT.format(symbol=symbol)
        try:
            refuse_unserved(named, timeframe, available_timeframes(named))
        except UnservedCandle as refused:
            return [], str(refused)
        if exchange is None:
            return [], NO_CONNECTION_FORMAT.format(
                venue=named, timeframe=timeframe, symbol=symbol
            )
        try:
            candles, source = await self._fetch_exchange(
                exchange, named, symbol, timeframe, limit, earlier
            )
        except Exception as exc:
            logger.debug(
                "%s %s candles of %s refused: %s", named, timeframe, symbol, exc
            )
            return [], VENUE_REFUSED_FORMAT.format(
                venue=named,
                timeframe=timeframe,
                symbol=symbol,
                cause=f"{type(exc).__name__}: {exc}",
            )
        if not candles:
            return [], VENUE_EMPTY_FORMAT.format(
                venue=named, timeframe=timeframe, symbol=symbol
            )
        return candles, source

    @staticmethod
    def _fetch_record(
        venue: str, symbol: str, timeframe: str, limit: int
    ) -> tuple[list[OHLCVCandle], str]:
        """The candles ``minute_record`` of ``venue`` builds now, else none with ``RECORD_WAITS_FORMAT`` or the refusal."""
        from .price_minutes import minute_record
        from .timeframes import UnservedCandle

        try:
            rows = minute_record(venue).candles(symbol, timeframe, limit)
        except UnservedCandle as refused:
            return [], str(refused)
        candles = [
            OHLCVCandle(
                time=int(row[0] / 1000),
                open=row[1],
                high=row[2],
                low=row[3],
                close=row[4],
                volume=row[5],
            )
            for row in rows
        ]
        if not candles:
            return [], RECORD_WAITS_FORMAT.format(
                venue=venue, timeframe=timeframe, symbol=symbol
            )
        return candles, RECORD_SOURCE_FORMAT.format(venue=venue.capitalize())

    async def _fetch_exchange(
        self,
        exchange,
        venue: str,
        symbol: str,
        timeframe: str,
        limit: int,
        history: int = 0,
    ) -> tuple[list[OHLCVCandle], str]:
        """The pool slot's newest ``limit`` candles, the forming one at the shared price, after ``_earlier_candles``."""
        from ..stocks.broker_base import BrokerBase
        from ..stocks.broker_exchange import BrokerExchange
        from .data_pool import get_data_pool

        reader = (
            BrokerExchange(exchange) if isinstance(exchange, BrokerBase) else exchange
        )
        pool = get_data_pool()
        raw = await pool.get_or_fetch_ohlcv(
            reader, venue, symbol, timeframe, limit=limit
        )
        candles = ohlcv_candles(raw)
        if not candles:
            return [], ""
        held = pool.get_ticker(venue, symbol)
        if held is not None and held.is_fresh:
            forming = candles[-1]
            price = float(held.last)
            forming.close = price
            forming.high = max(forming.high, price)
            forming.low = min(forming.low, price)
        if history > 0:
            earlier = await self._earlier_candles(
                pool, reader, (venue, symbol, timeframe), candles, history
            )
            candles = earlier + candles
        return candles, f"{venue.capitalize()} OHLCV"

    async def _earlier_candles(
        self, pool, reader, key: tuple, window: list[OHLCVCandle], history: int
    ) -> list[OHLCVCandle]:
        """Up to ``history`` closed candles before ``window``: those held, and one ``get_ohlcv_since`` for a stretch not held."""
        from ..trading.band_touch import MS_PER_S
        from .api_logger import asked_because
        from .data_pool import TF_SECONDS
        from .fleet_clock import utc_clock

        venue, symbol, timeframe = key
        period_s = int(TF_SECONDS.get(timeframe, 0))
        if period_s <= 0:
            return []
        first_s = window[0].time
        from_s = first_s - history * period_s
        held = self._held.setdefault(key, {})
        covered = self._covered.get(key)
        if covered is None or first_s > covered[1] + period_s:
            held.clear()
            covered = (first_s, first_s)
        covered_from = covered[0]
        for one in window:
            held[one.time] = one
        if covered_from > from_s and self._refused_at.get(key) != first_s:
            try:
                with asked_because(
                    HISTORY_FEEDS_FORMAT.format(timeframe=timeframe, symbol=symbol),
                    HISTORY_CAUSE_FORMAT.format(
                        count=history, opened=utc_clock(float(first_s))
                    ),
                ):
                    rows = await pool.get_ohlcv_since(
                        reader,
                        venue,
                        symbol,
                        timeframe,
                        since=int(from_s * MS_PER_S),
                        limit=history,
                    )
            except Exception as exc:
                logger.debug(
                    "%s %s history of %s refused: %s", venue, timeframe, symbol, exc
                )
                self._refused_at[key] = first_s
            else:
                for one in ohlcv_candles(rows):
                    if from_s <= one.time < first_s:
                        held[one.time] = one
                covered_from = from_s
        for at in [at for at in held if at < from_s]:
            del held[at]
        self._covered[key] = (max(covered_from, from_s), window[-1].time)
        return [held[at] for at in sorted(held) if at < first_s]
