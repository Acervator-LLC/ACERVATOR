"""``FillHistory`` holds every ``Trade`` the exchange has for one symbol.

``FillHistory.refresh`` pages ``get_my_trades`` newest to oldest with ``until``
until a page is short or reaches a fill already held, so a second call fetches
one page. Where the exchange's ``fills_span_start`` names a start, it makes one
paged ``get_my_trades`` read from the end of its last whole read, else from
``DEFAULT_START_DATE``. ``ReconciliationEngineMixin.refresh_exchange_position_health``
feeds ``FillHistory.trades`` to ``compute_position_health``.
"""

from __future__ import annotations

import logging
from src.simulator.clone.bubble import clock_time as time
from datetime import timezone
from src.simulator.clone.bubble import ClockDatetime as datetime
from typing import Any, Optional

from .base import Trade

logger = logging.getLogger("acervator.exchange.fill_history")

DEFAULT_START_DATE = datetime(2026, 4, 1, 0, 0, 0, tzinfo=timezone.utc)
"""Where ``FillHistory._span_since`` starts a span read before any whole read."""

FILL_PAGE_LIMIT = 500
"""``limit`` of every ``get_my_trades`` page ``FillHistory._page`` asks for."""

FILL_PAGE_OVERLAP_S = 60.0
"""Seconds an older page's ``until`` sits above the previous page's oldest fill, and a span read starts before ``read_to_s``."""

FILL_PAGE_MAX = 200
"""Pages one ``FillHistory.refresh`` page walk reads before it stops with ``complete`` False."""


def fill_key(trade: Trade) -> Any:
    """``trade.id``, or the (timestamp, side, amount, price) tuple when the id is empty."""
    if trade.id:
        return trade.id
    return (trade.timestamp, trade.side, trade.amount, trade.price)


class FillHistory:
    """Every ``Trade`` for ``symbol`` in ``trades``, oldest first.

    ``complete`` is False until a ``refresh`` walk ends on a short page or a span read
    answers, and False again when a page walk ends before a short page or a held fill.
    """

    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        self.trades: list[Trade] = []
        self.complete = False
        self.read_to_s: Optional[float] = None
        self._keys: set = set()

    async def _page(self, exchange: Any, until_s: Optional[float]) -> Optional[list]:
        """One ``get_my_trades`` call; None when the exchange answers None or refuses ``params``."""
        if until_s is None:
            return await exchange.get_my_trades(self.symbol, limit=FILL_PAGE_LIMIT)
        try:
            return await exchange.get_my_trades(
                self.symbol,
                limit=FILL_PAGE_LIMIT,
                params={"until": int(until_s * 1000)},
            )
        except TypeError:
            logger.warning(
                "FillHistory %s: %s takes no params, history stops at %d fills",
                self.symbol,
                type(exchange).__name__,
                len(self.trades),
            )
            return None

    def _span_since(self) -> float:
        """``read_to_s`` less ``FILL_PAGE_OVERLAP_S`` after a whole read, else ``DEFAULT_START_DATE``."""
        if self.complete and self.read_to_s is not None:
            return self.read_to_s - FILL_PAGE_OVERLAP_S
        return DEFAULT_START_DATE.timestamp()

    def _merge(self, fills: list) -> int:
        """Add each ``Trade`` of ``fills`` that ``fill_key`` has not seen; answers how many were added."""
        added = 0
        for t in fills:
            if not isinstance(t, Trade):
                continue
            key = fill_key(t)
            if key in self._keys:
                continue
            self._keys.add(key)
            self.trades.append(t)
            added += 1
        return added

    async def _span_refresh(
        self, exchange: Any, start_s: float, now_s: float
    ) -> Optional[list[Trade]]:
        """Merge ``symbol``'s fills from ``start_s`` in one paged ``get_my_trades`` read, setting ``read_to_s`` to ``now_s``; None when it answers None."""
        fills = await exchange.get_my_trades(
            self.symbol, since=start_s, params={"paginate": True}
        )
        if fills is None:
            return None
        self._merge(list(fills))
        self.complete = True
        self.read_to_s = now_s
        self.trades.sort(key=lambda t: (t.timestamp, t.id))
        return self.trades

    async def refresh(self, exchange: Any) -> Optional[list[Trade]]:
        """Merge the fills the exchange serves beyond ``trades``, by pages or from ``fills_span_start``; None when the first answer is None."""
        now_s = time.time()
        span_start = getattr(exchange, "fills_span_start", None)
        start_s = None if span_start is None else span_start(self._span_since(), now_s)
        if start_s is not None:
            return await self._span_refresh(exchange, start_s, now_s)
        known = set(self._keys)
        until_s: Optional[float] = None
        pages = 0
        ended_short = False
        joined = False
        while pages < FILL_PAGE_MAX:
            page = await self._page(exchange, until_s)
            if page is None:
                if pages == 0:
                    return None
                break
            pages += 1
            fills = [t for t in page if isinstance(t, Trade)]
            joined = joined or any(fill_key(t) in known for t in fills)
            added = self._merge(fills)
            if len(fills) < FILL_PAGE_LIMIT:
                ended_short = True
                break
            if joined:
                break
            if added == 0:
                logger.warning(
                    "FillHistory %s: page %d added no fill, history stops at %d fills",
                    self.symbol,
                    pages,
                    len(self.trades),
                )
                break
            until_s = min(t.timestamp for t in fills) + FILL_PAGE_OVERLAP_S
        if ended_short:
            self.complete = True
        elif not joined:
            self.complete = False
        self.trades.sort(key=lambda t: (t.timestamp, t.id))
        if not self.complete:
            logger.warning(
                "FillHistory %s: %d fills after %d pages, history incomplete",
                self.symbol,
                len(self.trades),
                pages,
            )
        return self.trades
