"""Exact decimal readings of venue-quoted prices, the one source every indicator's tie between two values reads."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from contextlib import AbstractContextManager
from decimal import MAX_EMAX, MAX_PREC, MIN_EMIN, Context, Decimal, localcontext
from typing import NamedTuple

from .types import Candle


def exact_context() -> AbstractContextManager[Context]:
    """A fresh ``localcontext`` in which sums, differences and products of decimals are never rounded."""
    return localcontext(prec=MAX_PREC, Emax=MAX_EMAX, Emin=MIN_EMIN)


def quoted(price: float) -> Decimal:
    """``price`` as the shortest decimal that reads back as it, the quote the venue sent at 15 digits or fewer."""
    return Decimal(repr(price))


def quote_sign(plus: Iterable[float], minus: Iterable[float]) -> int:
    """-1, 0 or 1 as the ``quoted`` values in ``plus`` sum below, to or above those in ``minus``."""
    with exact_context():
        gap = sum(map(quoted, plus), Decimal(0)) - sum(map(quoted, minus), Decimal(0))
    return (gap > 0) - (gap < 0)


class QuotedBar(NamedTuple):
    """One candle's ``high``, ``low`` and ``close``, each ``quoted``."""

    high: Decimal
    low: Decimal
    close: Decimal


def quoted_bars(candles: Sequence[Candle]) -> list[QuotedBar]:
    """Each of ``candles`` as a ``QuotedBar``."""
    return [QuotedBar(quoted(c.high), quoted(c.low), quoted(c.close)) for c in candles]
