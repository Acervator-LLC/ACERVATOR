"""The keyless last-trade read a locked window's rate strip takes, and ``SendRefused``, the Paper Trader's refusal of every write.

``LiveFeedSource`` answers ``venue`` and ``ticker`` through ``public_market`` of one venue, ``PUBLIC_EXCHANGE`` where none is named.
It holds no credential and defines no write, and ``__getattr__`` raises ``SendRefused`` for every other name.
Each ask writes one API log entry whose reason ``why_now`` writes.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Optional

logger = logging.getLogger("acervator.paper.feed")

#: Every name ``LiveFeedSource`` answers. ``__getattr__`` refuses the rest.
READ_NAMES = (
    "venue",
    "ticker",
)

#: The action words Live's connector records for the same reads, and the API
#: log's levels and results for one answered or refused ask.
FETCH_TICKER_ACTION = "FETCH_TICKER"
FETCH_OHLCV_ACTION = "FETCH_OHLCV"
LOG_LEVEL_SUCCESS = "success"
LOG_LEVEL_ERROR = "error"
ANSWERED_RESULT = "answered"
REFUSED_RESULT_FORMAT = "HTTP {status}: {message}"


class SendRefused(AttributeError):
    """Raised when a name outside an adapter's read names is asked of it."""


class LiveFeedSource:
    """One venue's last public trade price through ``public_market``, the read a locked window's rate strip takes."""

    def __init__(self, venue: str = "", market: Any = None) -> None:
        """Read ``venue``, ``PUBLIC_EXCHANGE`` where none is named, through ``market`` or ``public_market`` of it."""
        from ..exchange.market_inspector_fetcher import PUBLIC_EXCHANGE
        from ..exchange.public_market import public_market

        self._venue = str(venue or PUBLIC_EXCHANGE)
        self._market = market if market is not None else public_market(self._venue)

    def venue(self) -> str:
        """The exchange id every price here comes from."""
        return self._venue

    def ticker(self, symbol: str) -> Optional[float]:
        """``symbol``'s last public trade price, None when none is answered; each ask writes one ``get_api_log`` entry."""
        from ..exchange.api_logger import get_api_log, why_now
        from ..exchange.public_market import VenueRefused

        read = self._market.ticker_read(symbol)
        reason = why_now(f"Get current price for {symbol}")
        started = time.monotonic()
        try:
            answered = read.run()
        except VenueRefused as exc:
            logger.warning("paper feed: %s refused the ask: %s", read.endpoint, exc)
            get_api_log().record(
                exchange=self._venue,
                action=FETCH_TICKER_ACTION,
                reason=reason,
                endpoint=read.endpoint,
                result=REFUSED_RESULT_FORMAT.format(status=exc.status, message=exc),
                elapsed_ms=(time.monotonic() - started) * 1000,
                level=LOG_LEVEL_ERROR,
            )
            return None
        get_api_log().record(
            exchange=self._venue,
            action=FETCH_TICKER_ACTION,
            reason=reason,
            endpoint=read.endpoint,
            result=ANSWERED_RESULT,
            elapsed_ms=(time.monotonic() - started) * 1000,
            level=LOG_LEVEL_SUCCESS,
        )
        return float(answered.last) or None

    def __getattr__(self, name: str):
        """Refuse every name outside ``READ_NAMES``."""
        raise SendRefused(
            f"LiveFeedSource answers {READ_NAMES} and cannot {name!r}. "
            "The Paper Trader receives and asks; it sends nothing."
        )


__all__ = [
    "ANSWERED_RESULT",
    "FETCH_OHLCV_ACTION",
    "FETCH_TICKER_ACTION",
    "READ_NAMES",
    "REFUSED_RESULT_FORMAT",
    "LiveFeedSource",
    "SendRefused",
]
