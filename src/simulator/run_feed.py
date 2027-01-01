"""``RunVotes``, ``CopyFill``, ``CopyStats`` and ``RunCandles``: a run's votes, fills, bot figures and candles, sent to the Sim tab."""

from __future__ import annotations

import math
import numbers
from dataclasses import dataclass, field
from typing import Any, Optional

from .clone.core.emit_contracts import FILL_SELL, FillShapeError, read_settled_fill

#: The message kind that carries one ``RunVotes``.
VOTES = "votes"
#: The message kind that carries one ``CopyFill``.
COPY_FILL = "copy_fill"
#: The message kind that carries one ``RunCandles``.
RUN_CANDLES = "run_candles"
#: The kinds a worker sends that its run's process passes on to the tab unchanged.
FEED_KINDS = (VOTES, COPY_FILL, RUN_CANDLES)
MS_PER_S = 1000
#: The most candles of one market a shown path's worker sends and the Sim tab's Replay chart holds.
CHART_CANDLES = 300


@dataclass(frozen=True)
class RunCandles:
    """One market's ``rows`` closed since its last send, taken from the venue market its copy bots read."""

    exchange_id: str
    asset: str
    symbol: str
    rows: tuple = ()


def candles_key(exchange_id: str, asset: str) -> tuple[str, str]:
    """The key the Sim tab holds one market's run candles under: ``exchange_id`` and ``asset`` in capitals."""
    return str(exchange_id), str(asset).upper()


def held_candles(held: Any, candles: RunCandles) -> list:
    """``held`` with ``candles.rows`` after it, the newest ``CHART_CANDLES`` of them."""
    return [*held, *(list(row) for row in candles.rows)][-CHART_CANDLES:]


@dataclass(frozen=True)
class RunVotes:
    """One bot's newest panel ``rows`` by timeframe, ``timeframe`` its own, at ``at_ms`` on its run's clock."""

    bot_id: str
    symbol: str
    timeframe: str
    at_ms: int
    rows: dict = field(default_factory=dict)


@dataclass(frozen=True)
class CopyFill:
    """One fill the copy's bot made at ``at_ms`` on its run's clock, ``side`` as its fill notice names it."""

    bot_id: str
    symbol: str
    side: str
    at_ms: int
    price: float
    units: float
    usd: float
    fee_usd: float

    @property
    def is_sale(self) -> bool:
        """True when ``side`` is ``FILL_SELL``."""
        return self.side == FILL_SELL


@dataclass(frozen=True)
class CopyStats:
    """One copy bot's ``stats``, ``scrumming_state`` and ``extractor_state`` at ``ts_ms`` on its run's clock, with its ``state`` mark."""

    bot_id: str
    symbol: str
    timeframe: str
    ts_ms: int
    state: str
    stats: dict = field(default_factory=dict)
    scrumming_state: dict = field(default_factory=dict)
    extractor_state: Optional[dict] = None
    zone_count: Any = None
    zone_state: Any = None


def plain(value: Any) -> Any:
    """``value`` with each number a finite float, int or None, each map and list rebuilt, other objects as text."""
    if isinstance(value, dict):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if hasattr(value, "dtype") and hasattr(value, "item"):
        try:
            value = value.item()
        except ValueError:
            return str(value)
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, numbers.Integral):
        return int(value)
    if isinstance(value, numbers.Real):
        read = float(value)
        return read if math.isfinite(read) else None
    return str(value)


def run_votes(
    bot_id: Any, symbol: Any, timeframe: Any, at_s: float, rows: dict
) -> RunVotes:
    """The ``RunVotes`` of ``rows`` at ``at_s`` epoch seconds, every value through ``plain``."""
    return RunVotes(
        bot_id=str(bot_id),
        symbol=str(symbol or ""),
        timeframe=str(timeframe or ""),
        at_ms=int(round(float(at_s) * MS_PER_S)),
        rows=plain(rows),
    )


def fill_of(data: Any, at_s: float) -> Optional[CopyFill]:
    """The ``CopyFill`` one fill notice ``data`` carries at ``at_s`` epoch seconds; None where ``read_settled_fill`` refuses it."""
    try:
        settled = read_settled_fill(data)
    except FillShapeError:
        return None
    return CopyFill(
        bot_id=str(settled.bot_id),
        symbol=str(settled.symbol),
        side=str(settled.side),
        at_ms=int(round(float(at_s) * MS_PER_S)),
        price=float(settled.price),
        units=float(settled.amount),
        usd=float(settled.usd),
        fee_usd=float(settled.fee_usd or 0.0),
    )
