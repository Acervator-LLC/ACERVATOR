"""The Simulator's one venue path: each venue's own candles, read only.

``ReadOnlyConnector.venue`` answers one venue's ``VenueCandles``, whose ``get_ohlcv`` asks
that venue's ``PublicCandles`` and reports every call through ``on_call`` as a
``VenueCall`` the tab records on its API log. ``READ_NAMES`` holds the names it answers and
``__getattr__`` raises ``SendRefused`` for every other, so an order, a cancellation, a
balance read or a venue write cannot be expressed through it.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from ..trading.stone_tablets.fetcher import READ_CANDLES, PublicCandles
from ..trading.stone_tablets.registry import NATIVE_TIMEFRAME

#: Every name ``ReadOnlyConnector`` answers. ``__getattr__`` refuses the rest.
READ_NAMES = ("venue", "set_connector_source")


class SendRefused(AttributeError):
    """Raised when a name outside ``READ_NAMES`` is asked of ``ReadOnlyConnector``."""


@dataclass
class VenueCall:
    """One ``get_ohlcv`` call as ``on_call`` reports it: the venue, what was asked, the
    rows one page holds, what came back, how long it took, and the refusal."""

    venue: str
    symbol: str
    timeframe: str
    limit: int
    since_ms: int
    endpoint: str
    page_rows: int = 0
    rows: list = field(default_factory=list)
    elapsed_ms: float = 0.0
    error: str = ""


def error_text(exc: BaseException) -> str:
    """``exc`` as one line: its class and its ``reason`` where a URL error
    carries one, else its own text."""
    reason = getattr(exc, "reason", None)
    return f"{type(exc).__name__}: {reason if reason is not None else exc}"


class VenueCandles:
    """One venue's ``PublicCandles``, each ``get_ohlcv`` reported through ``on_call``."""

    def __init__(
        self, reads: PublicCandles, on_call: Optional[Callable[[VenueCall], None]]
    ) -> None:
        self._reads = reads
        self._on_call = on_call

    @property
    def venue(self) -> str:
        """The venue id every read here asks."""
        return self._reads.venue

    @property
    def page_rows(self) -> int:
        """Candles one request to the venue answers."""
        return self._reads.page_rows

    @property
    def pace_s(self) -> float:
        """Seconds the venue asks between two requests."""
        return self._reads.pace_s

    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str = NATIVE_TIMEFRAME,
        limit: int = READ_CANDLES,
        since: Optional[int] = None,
    ) -> list[list[float]]:
        """``limit`` rows of ``[ts_ms, open, high, low, close, volume]`` from ``since`` in
        epoch milliseconds, oldest first, paged by ``page_rows``.

        A refusal, one before any request among them, is reported through ``on_call`` and
        then raised.
        """
        call = VenueCall(
            venue=self.venue,
            symbol=str(symbol),
            timeframe=str(timeframe),
            limit=int(limit),
            since_ms=int(since or 0),
            endpoint="",
            page_rows=self.page_rows,
        )
        started = time.monotonic()
        try:
            call.endpoint = self._reads.candle_read(
                symbol, timeframe, min(int(limit), self.page_rows), since
            ).endpoint
            call.rows = await self._reads.get_ohlcv(symbol, timeframe, limit, since)
        except Exception as exc:
            call.elapsed_ms = (time.monotonic() - started) * 1000.0
            call.error = error_text(exc)
            self._report(call)
            raise
        call.elapsed_ms = (time.monotonic() - started) * 1000.0
        self._report(call)
        return call.rows

    def _report(self, call: VenueCall) -> None:
        if self._on_call is not None:
            self._on_call(call)


class ReadOnlyConnector:
    """Each venue's ``VenueCandles``, and nothing else."""

    def __init__(
        self,
        on_call: Optional[Callable[[VenueCall], None]] = None,
        connectors: Optional[Callable[[], dict]] = None,
        schedule: Optional[Callable[[Any], Any]] = None,
    ) -> None:
        """Report every call to ``on_call`` when one is given; read a broker through the
        signed-in connector ``connectors`` holds, run by ``schedule``."""
        self._on_call = on_call
        self._connectors = connectors
        self._schedule = schedule
        self._venues: dict[str, VenueCandles] = {}

    def set_connector_source(
        self, connectors: Callable[[], dict], schedule: Callable[[Any], Any]
    ) -> None:
        """Read a broker through the window's signed-in ``connectors``, run by ``schedule``."""
        self._connectors = connectors
        self._schedule = schedule
        self._venues.clear()

    def venue(self, venue_id: str) -> VenueCandles:
        """The ``VenueCandles`` of ``venue_id``, built on its first read."""
        named = str(venue_id)
        held = self._venues.get(named)
        if held is None:
            held = VenueCandles(
                PublicCandles(named, self._connectors, self._schedule), self._on_call
            )
            self._venues[named] = held
        return held

    def __getattr__(self, name: str) -> Any:
        """Refuse every name outside ``READ_NAMES``."""
        raise SendRefused(
            f"ReadOnlyConnector answers {READ_NAMES} and cannot {name!r}. "
            "The Simulator receives and asks; it sends nothing."
        )


__all__ = [
    "READ_NAMES",
    "ReadOnlyConnector",
    "SendRefused",
    "VenueCall",
    "VenueCandles",
    "error_text",
]
