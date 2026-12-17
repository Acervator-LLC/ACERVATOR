"""Chart candles of one venue at the size picked: ``minute_record`` where
``recorded_candle_venue`` names the venue, else the ``MarketDataPool`` slot."""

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


@dataclass
class OHLCVCandle:
    time: int  # Unix timestamp (seconds)
    open: float
    high: float
    low: float
    close: float
    volume: float


class ChartDataFetcher:
    """One venue's candles at the size picked, or the line naming why none are drawn."""

    async def fetch(
        self,
        symbol: str,
        timeframe: str = "1h",
        exchange=None,
        limit: int = 100,
        venue: str = "",
    ) -> tuple[list[OHLCVCandle], str]:
        """Fetch candles and their source label, or no candle and the line naming the venue and the cause."""
        from .robinhood_connector import recorded_candle_venue
        from .timeframes import UnservedCandle, available_timeframes, refuse_unserved

        named = str(venue or getattr(exchange, "exchange_id", "") or "")
        if recorded_candle_venue(named):
            return self._fetch_record(named, symbol, timeframe, limit)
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
                exchange, named, symbol, timeframe, limit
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

    @staticmethod
    async def _fetch_exchange(
        exchange, venue: str, symbol: str, timeframe: str, limit: int
    ) -> tuple[list[OHLCVCandle], str]:
        """The candles of ``symbol`` from the ``MarketDataPool`` slot the bots read, which asks the venue once after
        each candle closes, the forming candle closed at the pool's shared price."""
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
        if not raw:
            return [], ""

        candles = []
        for row in raw:
            # CCXT returns [timestamp_ms, open, high, low, close, volume]
            if isinstance(row, (list, tuple)) and len(row) >= 6:
                candles.append(
                    OHLCVCandle(
                        time=int(row[0] / 1000),  # ms → seconds
                        open=float(row[1]),
                        high=float(row[2]),
                        low=float(row[3]),
                        close=float(row[4]),
                        volume=float(row[5]),
                    )
                )
        held = pool.get_ticker(venue, symbol)
        if candles and held is not None and held.is_fresh:
            forming = candles[-1]
            price = float(held.last)
            forming.close = price
            forming.high = max(forming.high, price)
            forming.low = min(forming.low, price)
        return candles, f"{venue.capitalize()} OHLCV"
