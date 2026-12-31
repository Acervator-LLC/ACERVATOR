"""How old a price may be when an order starts on it or a cell draws it:
``BotContainer.order_refusal`` and ``TableCellsModel`` both read ``past_age_limit``.
"""

from __future__ import annotations

import math
from src.simulator.clone.bubble import clock_time as time
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Optional

#: Seconds old a price may be when an order starts on it or a cell draws it.
DEFAULT_PRICE_AGE_LIMIT_S = 20.0

#: Tenths of a second in one second, the grain ``shown_age`` rounds up to.
TENTHS_PER_SECOND = 10.0

#: Decimal places of a second ``shown_age`` reads, past which a clock holds noise.
CLOCK_DECIMALS = 6


@dataclass(frozen=True)
class ReadMoment:
    """When a venue answered: ``wall_s`` on ``time.time``, and ``mono_s`` on
    ``time.monotonic`` where this run saw it."""

    wall_s: float
    mono_s: Optional[float] = None

    @classmethod
    def now(cls) -> ReadMoment:
        """This moment on both clocks."""
        return cls(time.time(), time.monotonic())

    @classmethod
    def at_monotonic(cls, mono_s: float) -> ReadMoment:
        """The moment ``time.monotonic`` read ``mono_s``."""
        return cls(time.time() - (time.monotonic() - mono_s), mono_s)

    def age_s(self) -> float:
        """Seconds since this moment: the larger of what the two clocks read, and never
        below zero."""
        ran_s = 0.0 if self.mono_s is None else time.monotonic() - self.mono_s
        return max(0.0, time.time() - self.wall_s, ran_s)

    def before(self, other: ReadMoment) -> bool:
        """True where this moment came first, read off ``mono_s`` where both hold one."""
        if self.mono_s is not None and other.mono_s is not None:
            return self.mono_s < other.mono_s
        return self.wall_s < other.wall_s


def past_age_limit(age_s: float) -> bool:
    """True where a price ``age_s`` old is past ``DEFAULT_PRICE_AGE_LIMIT_S``, a
    not-a-number age included."""
    return not age_s <= DEFAULT_PRICE_AGE_LIMIT_S


def shown_age(age_s: float) -> str:
    """``age_s`` for a line the operator reads, rounded up to one tenth of a second."""
    if not math.isfinite(age_s):
        return f"{age_s}"
    tenths = math.ceil(round(age_s, CLOCK_DECIMALS) * TENTHS_PER_SECOND)
    return f"{tenths / TENTHS_PER_SECOND:,.1f}"


@dataclass(frozen=True)
class PriceRead:
    """One price a decision stands on: ``what`` it is, and ``at``, None for no read time."""

    what: str
    at: Optional[ReadMoment]

    def wait(self) -> str:
        """Why no order starts on this price now, empty while one may."""
        if self.at is None:
            return f"{self.what} carries no read time"
        age_s = self.at.age_s()
        if not past_age_limit(age_s):
            return ""
        return (
            f"{self.what} is {shown_age(age_s)}s old, past the "
            f"{DEFAULT_PRICE_AGE_LIMIT_S:g}s limit"
        )


def first_wait(reads: Iterable[PriceRead]) -> str:
    """The first ``PriceRead.wait`` among ``reads`` that names one, else empty."""
    return next((wait for wait in (read.wait() for read in reads) if wait), "")
