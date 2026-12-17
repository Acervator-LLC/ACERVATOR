"""One Stone Tablet retrieved or updated through ``back_test.download_missing``.

``retrieval_span`` names the candles a press asks for at one stored size: from
``YTD_START_MS`` when no tablet holds the market, or from the entry's last candle when one
does, up to ``closed_until_ms``, the newest closed candle. ``retrieve`` walks that span one
adapter chunk at a time over a ``StoneTabletsRegistry`` on the tablet root, and stops at
the first ``FillReport`` carrying an error, so a refusing venue costs one chunk and not the
whole span. ``retrieval_cost`` states, before a press, what one walk would ask the venue
for: the candles ``missing_ranges`` reports, the chunks and venue calls ``call_count``
derives from the venue adapter's ``chunk_limit`` and ``page_rows``, and the bytes at
``BYTES_PER_CANDLE``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from ..trading.stone_tablets.fetcher import YTD_START_MS, closed_until_ms
from ..trading.stone_tablets.registry import (
    NATIVE_TIMEFRAME,
    StoneTabletsRegistry,
    step_ms,
)
from ..trading.stone_tablets.storage import tablet_filename
from .back_test import adapter_for, download_missing

#: Bytes one stored ``NATIVE_TIMEFRAME`` candle takes on disk, measured on
#: ``BTC_5m_2026_coinbase.json``: 3,851,966 bytes over 61,200 candles.
BYTES_PER_CANDLE = 63

NO_ADAPTER_FORMAT = "no adapter for exchange {exchange_id!r}"


@dataclass(frozen=True)
class RetrievalCost:
    """What one walk over ``[since_ms, until_ms]`` at ``timeframe`` would ask the venue
    for: the ``candles`` the registry does not hold, in ``chunks`` of the adapter's
    ``chunk_limit`` and ``calls`` pages of its ``page_rows``."""

    asset: str
    exchange_id: str
    since_ms: int
    until_ms: int
    candles: int
    chunks: int
    calls: int
    timeframe: str = NATIVE_TIMEFRAME

    @property
    def bytes(self) -> int:
        """``candles`` at ``BYTES_PER_CANDLE``."""
        return self.candles * BYTES_PER_CANDLE

    @property
    def needed(self) -> bool:
        """True when the registry lacks at least one candle of the span."""
        return self.candles > 0


def call_tablet(call: Any) -> tuple[str, str]:
    """``(key, file)`` of the tablet one ``VenueCall`` fills: ``tablet_filename`` over the
    call's ``symbol`` base, its ``timeframe``, the UTC year of its ``since_ms`` and its
    ``venue``; ``key`` is ``file`` without its suffix."""
    asset = str(getattr(call, "symbol", "")).split("/")[0].upper()
    year = datetime.fromtimestamp(
        int(getattr(call, "since_ms", 0) or 0) / 1000.0, tz=timezone.utc
    ).year
    file = tablet_filename(
        asset,
        str(getattr(call, "timeframe", NATIVE_TIMEFRAME)),
        year,
        exchange_id=str(getattr(call, "venue", "")),
    )
    return file[: -len(".json")], file


def tablet_on_disk(root: Any, file: str) -> bool:
    """True when ``file`` exists under ``root``; False for an empty root."""
    if not root:
        return False
    return (Path(str(root)) / str(file)).is_file()


def venue_pages(call: Any) -> int:
    """The requests one ``VenueCall`` sent the venue: every page of ``limit`` at its
    ``page_rows`` when it answered, the pages its ``rows`` filled and the one that raised
    when refused, and none for a call refused before it named an ``endpoint``."""
    page = int(getattr(call, "page_rows", 0) or 0)
    if page <= 0 or not getattr(call, "endpoint", ""):
        return 0
    if getattr(call, "error", ""):
        return len(getattr(call, "rows", None) or []) // page + 1
    return -(-int(getattr(call, "limit", 0) or 0) // page)


def call_count(candles: int, chunk_limit: int, page_rows: int) -> tuple[int, int]:
    """``(chunks, calls)`` to fetch ``candles``: chunks of ``chunk_limit`` rows, each
    answered in pages of ``page_rows``, the last chunk partial; no call where
    ``page_rows`` is zero, a chunk the adapter reads with no request."""
    if candles <= 0 or chunk_limit <= 0:
        return 0, 0
    chunks = -(-candles // chunk_limit)
    if page_rows <= 0:
        return chunks, 0
    whole = chunks - 1
    last = candles - whole * chunk_limit
    calls = whole * (-(-chunk_limit // page_rows)) + (-(-last // page_rows))
    return chunks, calls


def retrieval_cost(
    registry: StoneTabletsRegistry,
    asset: str,
    exchange_id: str,
    since_ms: int,
    until_ms: int,
    timeframe: str = NATIVE_TIMEFRAME,
) -> RetrievalCost:
    """The ``RetrievalCost`` of ``asset`` on ``exchange_id`` at ``timeframe`` over
    ``[since_ms, until_ms]``: every step ``registry.missing_ranges`` reports, through
    ``adapter_for``'s ``chunk_limit`` and ``page_rows``; an exchange with no adapter costs
    nothing and is refused at the press."""
    asset_u = str(asset).upper()
    step = step_ms(timeframe)
    candles = 0
    if int(until_ms) >= int(since_ms):
        gaps = registry.missing_ranges(
            asset_u, int(since_ms), int(until_ms), timeframe, exchange_id=exchange_id
        )
        candles = sum((int(end) - int(start)) // step + 1 for start, end in gaps)
    adapter = adapter_for(exchange_id, None)
    chunks, calls = call_count(
        candles,
        int(getattr(adapter, "chunk_limit", 0) or 0),
        int(getattr(adapter, "page_rows", 0) or 0),
    )
    return RetrievalCost(
        asset=asset_u,
        exchange_id=str(exchange_id),
        since_ms=int(since_ms),
        until_ms=int(until_ms),
        candles=candles,
        chunks=chunks,
        calls=calls,
        timeframe=str(timeframe),
    )


@dataclass
class RetrievalOutcome:
    """What one walk did: the span asked at ``timeframe``, the chunks walked, the candles
    the registry appended, and the first venue error when the walk stopped."""

    asset: str
    exchange_id: str
    since_ms: int
    until_ms: int
    chunks: int = 0
    chunks_ok: int = 0
    candles_appended: int = 0
    error: str = ""
    reports: list = field(default_factory=list)
    timeframe: str = NATIVE_TIMEFRAME

    @property
    def refused(self) -> bool:
        """True when the walk stopped on a venue error."""
        return bool(self.error)


def retrieval_span(
    entry: Any, now_ms: Optional[int] = None, timeframe: str = NATIVE_TIMEFRAME
) -> tuple[int, int]:
    """``(since_ms, until_ms)`` for one press at ``timeframe``: ``YTD_START_MS`` with no
    ``entry``, else one step past ``entry.last_ts_ms``; up to ``closed_until_ms``."""
    until = closed_until_ms(now_ms, timeframe)
    if entry is None:
        return int(YTD_START_MS), until
    return int(entry.last_ts_ms) + step_ms(timeframe), until


async def retrieve(
    root: Any,
    connector: Any,
    asset: str,
    exchange_id: str,
    since_ms: int,
    until_ms: int,
    on_report: Optional[Callable[[Any], None]] = None,
    timeframe: str = NATIVE_TIMEFRAME,
) -> RetrievalOutcome:
    """Walk ``since_ms`` to ``until_ms`` for ``asset`` on ``exchange_id`` at ``timeframe``
    in chunks of the adapter's ``chunk_span_ms``, each through ``download_missing`` over a
    registry on ``root``.

    Each chunk's ``FillReport`` reaches ``on_report``; the walk stops at the
    first report carrying an error, and the outcome names it.
    """
    outcome = RetrievalOutcome(
        asset=str(asset).upper(),
        exchange_id=str(exchange_id),
        since_ms=int(since_ms),
        until_ms=int(until_ms),
        timeframe=str(timeframe),
    )
    adapter = adapter_for(exchange_id, connector)
    if adapter is None:
        outcome.error = NO_ADAPTER_FORMAT.format(exchange_id=exchange_id)
        return outcome
    registry = StoneTabletsRegistry(root)
    step = step_ms(timeframe)
    span = int(adapter.chunk_span_ms(timeframe))
    cursor = int(since_ms)
    while cursor <= int(until_ms):
        chunk_end = min(cursor + span - step, int(until_ms))
        reports = await download_missing(
            [(outcome.asset, outcome.exchange_id)],
            connector,
            cursor,
            chunk_end,
            registry=registry,
            timeframe=timeframe,
        )
        outcome.chunks += 1
        for report in reports:
            outcome.reports.append(report)
            outcome.chunks_ok += int(report.chunks_ok)
            outcome.candles_appended += int(report.candles_appended)
            if on_report is not None:
                on_report(report)
            if report.errors:
                outcome.error = str(report.errors[0])
        if outcome.error:
            break
        cursor = chunk_end + step
    return outcome


__all__ = [
    "BYTES_PER_CANDLE",
    "NO_ADAPTER_FORMAT",
    "RetrievalCost",
    "RetrievalOutcome",
    "call_count",
    "call_tablet",
    "closed_until_ms",
    "tablet_on_disk",
    "retrieval_cost",
    "retrieval_span",
    "retrieve",
    "venue_pages",
]
