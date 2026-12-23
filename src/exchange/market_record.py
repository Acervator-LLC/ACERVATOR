"""``VenueRead`` reads every market one stored venue offers into the record ``market_rules_store`` keeps.

A ccxt venue is read through ``public_exchange`` with no key, its calls queued
on the window's connector where one is held; Robinhood and a broker are read
through the window's signed-in connector alone. ``due_venues`` and
``next_read_s`` answer which venue's part is ``REFRESH_S`` old, and when the
next one will be.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Optional

from .api_logger import asked_because
from .ccxt_connector import (
    SUPPORTED_EXCHANGES,
    VENUE_CLASS_PRODUCT_TYPES,
    venue_markets,
)
from .market_pairs_scout import REST_PER_ANSWER
from .market_rules_store import load_document, record_venue

logger = logging.getLogger("acervator.market_record")

#: Seconds between two reads of one venue's markets.
REFRESH_S: float = 24 * 60 * 60

#: Why a read runs, named on its venue calls' API log lines and on its own log line.
START_UP = "the platform started"
FLEET_STARTED = "the fleet started"
DAY_OLD = "the venue's market list was read 24 hours ago"
VENUE_ADDED = "the venue was added"

#: What every venue call of a read feeds, named on its API log line.
FEEDS = "the market record +Bot lists each sector's markets from"

#: The refusal of a venue whose markets only a signed-in connector reads, while the window holds none.
SIGN_IN_NEEDED_FORMAT = (
    "{venue} lists its markets only to a signed-in connector, and none is held"
)

#: The refusal of a venue id no reader serves.
UNREAD_VENUE_FORMAT = "{venue} names no venue the platform reads"


def wall_clock() -> float:
    """The epoch seconds ``due_venues`` and ``next_read_s`` are asked at."""
    return time.time()


def last_read_s(
    venue: str, written: Mapping[str, float], asked: Mapping[str, float]
) -> float:
    """The later of ``venue``'s write time in ``written`` and its last ask in ``asked``, 0.0 for neither."""
    return max(float(written.get(venue, 0.0)), float(asked.get(venue, 0.0)))


def due_venues(
    venues: Iterable[str],
    written: Mapping[str, float],
    asked: Mapping[str, float],
    now_s: float,
) -> list[str]:
    """Each of ``venues`` whose ``last_read_s`` is ``REFRESH_S`` or more before ``now_s``, in order."""
    return [
        venue
        for venue in venues
        if now_s - last_read_s(venue, written, asked) >= REFRESH_S
    ]


def next_read_s(
    venues: Iterable[str],
    written: Mapping[str, float],
    asked: Mapping[str, float],
    now_s: float,
) -> Optional[float]:
    """Seconds from ``now_s`` until the first of ``venues`` is due, 0.0 for one due now, None for no venue."""
    reads = [last_read_s(venue, written, asked) for venue in venues]
    if not reads:
        return None
    return max(0.0, min(reads) + REFRESH_S - now_s)


def paged_classes(venue: str) -> frozenset[str]:
    """The classes ``venue`` serves through a ``VENUE_CLASS_PRODUCT_TYPES`` list, which ``record_venue`` keeps a missed row of."""
    return frozenset(VENUE_CLASS_PRODUCT_TYPES.get(venue) or {})


class VenueUnread(RuntimeError):
    """A venue ``VenueRead`` cannot read: no signed-in connector is held, or no reader serves the id."""


class VenueRead:
    """One read of ``venue``'s markets into the record, each venue call it made counted in ``answered``."""

    def __init__(self, venue: str, connector: Any = None, because: str = "") -> None:
        self.venue = str(venue)
        self.connector = connector
        self.because = str(because)
        self.answered = 0

    def progress(self) -> float:
        """``answered`` as the mark ``ReadSlot`` watches move."""
        return float(self.answered)

    async def run(self) -> int:
        """Read ``venue`` and write its part of the record, answering the markets the part holds, 0 where the read failed."""
        began = time.monotonic()
        try:
            held = await self._read()
        except Exception as exc:
            logger.warning(
                "market record: %s not read for %s: %s: %s",
                self.venue,
                self.because,
                type(exc).__name__,
                exc,
            )
            return 0
        logger.info(
            "market record: %s holds %d markets, read for %s in %.1fs over %d venue calls",
            self.venue,
            held,
            self.because,
            time.monotonic() - began,
            self.answered,
        )
        return held

    async def _read(self) -> int:
        """The read ``venue``'s kind names: ``_read_ccxt``, ``_read_robinhood`` or ``_read_broker``."""
        from ..stocks.alpaca_connector import broker_connector_class
        from .robinhood_connector import crypto_connector_class

        if self.venue in SUPPORTED_EXCHANGES:
            return await self._read_ccxt()
        if crypto_connector_class(self.venue) is not None:
            return await self._read_robinhood()
        if broker_connector_class(self.venue) is not None:
            return await self._read_broker()
        raise VenueUnread(UNREAD_VENUE_FORMAT.format(venue=self.venue))

    async def _step(self, step: Callable[..., Any], *args: Any) -> Any:
        """``step`` on ``args``: queued on ``connector`` behind every order, then rested ``REST_PER_ANSWER`` times the worker's seconds on it, else on a thread."""
        queue = getattr(self.connector, "queue_read", None)
        with asked_because(FEEDS, self.because):
            if not callable(queue):
                answer = await asyncio.to_thread(step, *args)
                self.answered += 1
                return answer
            answer, answer_s = await queue(step, *args)
        self.answered += 1
        await asyncio.sleep(REST_PER_ANSWER * answer_s)
        return answer

    async def _read_ccxt(self) -> int:
        """Every market a keyless ``public_exchange`` lists for ``venue``, through ``venue_markets``, into ``record_venue``."""
        from .public_market import public_exchange

        instance = public_exchange(self.venue)
        markets, classes = await venue_markets(self.venue, instance, self._step)
        return await asyncio.to_thread(
            record_venue,
            self.venue,
            markets,
            None,
            classes,
            paged_classes(self.venue),
        )

    def _signed_in(self) -> Any:
        """``connector`` where it is connected, else ``VenueUnread``."""
        if self.connector is None or not getattr(self.connector, "is_connected", False):
            raise VenueUnread(SIGN_IN_NEEDED_FORMAT.format(venue=self.venue))
        return self.connector

    async def _read_robinhood(self) -> int:
        """Every trading pair the signed-in connector reads again, which ``RobinhoodCryptoConnector.record_pairs`` records."""
        connector = self._signed_in()
        with asked_because(FEEDS, self.because):
            await connector.refresh_markets()
        self.answered += 1
        return len(load_document().get(self.venue) or {})

    async def _read_broker(self) -> int:
        """The signed-in broker's asset list read again and recorded through ``BrokerBase.record_markets``."""
        connector = self._signed_in()
        with asked_because(FEEDS, self.because):
            await connector.list_assets()
        self.answered += 1
        return len(connector.record_markets(connector.held_assets()))


__all__ = [
    "DAY_OLD",
    "FEEDS",
    "FLEET_STARTED",
    "REFRESH_S",
    "START_UP",
    "VENUE_ADDED",
    "VenueRead",
    "VenueUnread",
    "due_venues",
    "last_read_s",
    "next_read_s",
    "paged_classes",
    "wall_clock",
]
