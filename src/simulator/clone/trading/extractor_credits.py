"""Extractor Credits: how one Extractor profit spreads across the parent's Stack Tranches, and the dollars it raises the parent's Target Balance by.

``spread_extractor_credit`` is the one spread and ``profit_raise`` the one raise.
``ExtractorBot._book_exit`` calls ``profit_raise`` and
``ScrummingBot.apply_extractor_tranche_return`` calls ``spread_extractor_credit``,
in Live and in the Simulator's copy; the Stack Tranches window reads the credit
each Stack Tranche holds under ``CREDIT_USD_KEY``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Optional, Sequence

SPREAD_EVENLY = "evenly"
SPREAD_LOG = "log"
SPREAD_LOWEST = "lowest"
SPREAD_HIGHEST = "highest"

#: The four ways ``BotConfig.extractor_credit_spread`` names.
SPREAD_MODES = (SPREAD_EVENLY, SPREAD_LOG, SPREAD_LOWEST, SPREAD_HIGHEST)
DEFAULT_SPREAD_MODE = SPREAD_EVENLY

TOWARD_HIGHEST = "highest"
TOWARD_LOWEST = "lowest"

#: The two ends ``BotConfig.extractor_credit_log_toward`` names for ``SPREAD_LOG``.
LOG_DIRECTIONS = (TOWARD_HIGHEST, TOWARD_LOWEST)
DEFAULT_LOG_DIRECTION = TOWARD_HIGHEST

#: The keys one Stack Tranche holds its Extractor Credits under.
CREDIT_UNITS_KEY = "extractor_credit_units"
CREDIT_USD_KEY = "extractor_credit_usd"

STATED_SOURCE_FORMAT = "stated by {venue}: ${usd:,.2f} for {units:.8f} {coin}"
TRANSLATED_SOURCE_FORMAT = "translated at {price_words}, ${price:,.2f}"


@dataclass(frozen=True)
class ProfitRaise:
    """The dollars ``usd`` one Extractor profit raises a Target Balance by, and the words naming their ``source``."""

    usd: float
    source: str


def spread_mode(value: Any) -> str:
    """``value`` where ``SPREAD_MODES`` holds it, else ``DEFAULT_SPREAD_MODE``."""
    return value if value in SPREAD_MODES else DEFAULT_SPREAD_MODE


def log_direction(value: Any) -> str:
    """``value`` where ``LOG_DIRECTIONS`` holds it, else ``DEFAULT_LOG_DIRECTION``."""
    return value if value in LOG_DIRECTIONS else DEFAULT_LOG_DIRECTION


def positive_figure(value: Any) -> Optional[float]:
    """``value`` where ``as_finite_float`` admits it above 0, else None."""
    from .container.config import as_finite_float

    number = as_finite_float(value)
    return number if number is not None and number > 0.0 else None


def _spread_weights(prices: Sequence[float], mode: str, toward: str) -> list[float]:
    """One weight per entry of ``prices`` under ``mode``; ``SPREAD_LOG`` ranks from the end ``toward`` names the far end of."""
    count = len(prices)
    rising = sorted(range(count), key=lambda at: (prices[at], at))
    weights = [0.0] * count
    if mode == SPREAD_LOWEST:
        weights[rising[0]] = 1.0
    elif mode == SPREAD_HIGHEST:
        weights[rising[-1]] = 1.0
    elif mode == SPREAD_LOG:
        ranked = rising if toward == TOWARD_HIGHEST else rising[::-1]
        for rank, at in enumerate(ranked, start=1):
            weights[at] = math.log1p(1.0 / rank)
    else:
        weights = [1.0] * count
    return weights


def spread_extractor_credit(
    units: float, prices: Sequence[float], mode: str, toward: str
) -> list[float]:
    """Each entry of ``prices``' share of ``units`` by ``_spread_weights`` under ``spread_mode`` of ``mode``, in the order ``prices`` holds.

    ``SPREAD_LOG`` gives rank k, from the end opposite ``toward``, log(1 + 1/k) over log(n + 1), and the last weighted share takes the remainder of ``units``.
    """
    count = len(prices)
    held = positive_figure(units)
    if count == 0 or held is None:
        return [0.0] * count
    weights = _spread_weights(prices, spread_mode(mode), log_direction(toward))
    total = sum(weights)
    shares = [held * weight / total for weight in weights]
    last = max(at for at in range(count) if weights[at] > 0.0)
    shares[last] = held - sum(share for at, share in enumerate(shares) if at != last)
    return shares


def profit_raise(
    profit_units: Any,
    stated_usd: Any,
    stated_units: Any,
    price_usd: Any,
    words: dict,
) -> Optional[ProfitRaise]:
    """The ``ProfitRaise`` of ``profit_units`` at the venue's ``stated_usd`` for ``stated_units`` where both are readable, else at ``price_usd`` a unit.

    ``words`` carries ``venue``, ``coin`` and ``price_words`` for the source, and None means no ``positive_figure`` profit or dollar figure.
    """
    profit = positive_figure(profit_units)
    if profit is None:
        return None
    usd, units = positive_figure(stated_usd), positive_figure(stated_units)
    if usd is not None and units is not None:
        return ProfitRaise(
            profit * usd / units,
            STATED_SOURCE_FORMAT.format(
                venue=words.get("venue", ""),
                usd=usd,
                units=units,
                coin=words.get("coin", ""),
            ),
        )
    price = positive_figure(price_usd)
    if price is None:
        return None
    return ProfitRaise(
        profit * price,
        TRANSLATED_SOURCE_FORMAT.format(
            price_words=words.get("price_words", ""), price=price
        ),
    )


def held_credit_usd(rung: Any) -> float:
    """The ``CREDIT_USD_KEY`` dollars one Stack Tranche holds, 0.0 where it holds none readable."""
    if not isinstance(rung, dict):
        return 0.0
    return positive_figure(rung.get(CREDIT_USD_KEY)) or 0.0
