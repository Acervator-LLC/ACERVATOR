"""The Fold Tranche Budget, the Stack Tranche Budget and the Total Tranche Budget, and the Total against Spendable.

``bot_tranche_budget`` adds the dollars one bot's tranches mark, and ``fleet_tranche_budget`` adds the bots' answers.
``spendable_check`` reads a ``TrancheBudget.total_usd`` against Spendable to the cent.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Iterable, Optional

from .container.config import as_finite_float
from .stack_math import (
    STACK_PRICE_KEY,
    STACK_SIZE_KEY,
    order_records,
    rung_is_pending,
    rung_open_units,
)

#: The figure a Fold Tranche keeps its dollars under, in the pair's quote currency.
FOLD_DOLLARS_KEY = "usd"

#: The aggregate keys ``budget_figures`` publishes for the header's tranche trio.
FOLD_BUDGET_KEY = "tranche_fold_usd"
STACK_BUDGET_KEY = "tranche_stack_usd"
TOTAL_BUDGET_KEY = "tranche_total_usd"

#: The three answers of ``spendable_check``.
WITHIN_SPENDABLE = "within"
OVER_SPENDABLE = "over"
SPENDABLE_UNREAD = "unread"

#: How ``budget_text`` writes a figure, and what it writes for one not read.
BUDGET_FORMAT = "${usd:,.2f}"
UNREAD_TEXT = "—"

#: The bot attribute ``bot_tranche_budget`` and ``bot_fold_budget`` read the quote rate from.
QUOTE_RATE_ATTRIBUTE = "_quote_to_usd"


def fold_tranche_dollars(tranches: Any) -> Optional[float]:
    """The ``FOLD_DOLLARS_KEY`` figure of each Fold Tranche dict in ``tranches`` added, a missing figure as zero.

    None where ``as_finite_float`` refuses one Fold Tranche's figure.
    """
    held = []
    for one in tranches or ():
        if not isinstance(one, dict):
            continue
        read = as_finite_float(one.get(FOLD_DOLLARS_KEY, 0.0))
        if read is None:
            return None
        held.append(read)
    return math.fsum(held)


def stack_tranche_dollars(tranches: Any) -> Optional[float]:
    """The ``rung_open_units`` of each pending order of each Stack Tranche dict in ``tranches``, at its ``STACK_PRICE_KEY``, added.

    None where a pending order holds no ``STACK_SIZE_KEY`` figure, or its Stack Tranche no positive price.
    """
    held = []
    for one in tranches or ():
        if not isinstance(one, dict):
            continue
        price = as_finite_float(one.get(STACK_PRICE_KEY))
        for order in order_records(one):
            if not rung_is_pending(order):
                continue
            if price is None or price <= 0.0:
                return None
            if as_finite_float(order.get(STACK_SIZE_KEY)) is None:
                return None
            held.append(rung_open_units(order) * price)
    return math.fsum(held)


@dataclass(frozen=True)
class TrancheBudget:
    """``fold_usd`` and ``stack_usd`` in dollars, each None where it is not read."""

    fold_usd: Optional[float]
    stack_usd: Optional[float]

    @property
    def total_usd(self) -> Optional[float]:
        """``fold_usd`` plus ``stack_usd``, None where either is None."""
        if self.fold_usd is None or self.stack_usd is None:
            return None
        return self.fold_usd + self.stack_usd


def tranche_budget(
    fold_tranches: Any, stack_tranches: Any, quote_to_usd: Any
) -> TrancheBudget:
    """``fold_tranche_dollars`` and ``stack_tranche_dollars`` at ``quote_to_usd``, a zero rate read as 1.0.

    Both sides are None where ``as_finite_float`` refuses ``quote_to_usd``.
    """
    rate = as_finite_float(quote_to_usd)
    if rate is None:
        return TrancheBudget(None, None)
    rate = rate or 1.0
    fold = fold_tranche_dollars(fold_tranches)
    stack = stack_tranche_dollars(stack_tranches)
    return TrancheBudget(
        None if fold is None else fold * rate,
        None if stack is None else stack * rate,
    )


def bot_tranche_budget(bot: Any) -> TrancheBudget:
    """``tranche_budget`` of ``bot``'s ``_fold_tranches`` and ``_stack_tranches`` at its ``QUOTE_RATE_ATTRIBUTE``."""
    return tranche_budget(
        getattr(bot, "_fold_tranches", None),
        getattr(bot, "_stack_tranches", None),
        getattr(bot, QUOTE_RATE_ATTRIBUTE, 1.0),
    )


def bot_fold_budget(bot: Any, fold_tranches: Any) -> Optional[float]:
    """The Fold side of ``tranche_budget`` for ``fold_tranches`` at ``bot``'s ``QUOTE_RATE_ATTRIBUTE``."""
    return tranche_budget(
        fold_tranches, (), getattr(bot, QUOTE_RATE_ATTRIBUTE, 1.0)
    ).fold_usd


def _added(figures: list) -> Optional[float]:
    """``math.fsum`` of ``figures``, None where one of them is None."""
    if any(one is None for one in figures):
        return None
    return math.fsum(figures)


def fleet_tranche_budget(budgets: Iterable[TrancheBudget]) -> TrancheBudget:
    """Each ``TrancheBudget`` in ``budgets`` added side by side by ``_added``."""
    held = list(budgets)
    return TrancheBudget(
        _added([one.fold_usd for one in held]),
        _added([one.stack_usd for one in held]),
    )


def budget_figures(budget: TrancheBudget) -> dict:
    """``budget`` under ``FOLD_BUDGET_KEY``, ``STACK_BUDGET_KEY`` and ``TOTAL_BUDGET_KEY``."""
    return {
        FOLD_BUDGET_KEY: budget.fold_usd,
        STACK_BUDGET_KEY: budget.stack_usd,
        TOTAL_BUDGET_KEY: budget.total_usd,
    }


def whole_cents(usd: float) -> int:
    """``usd`` in whole cents, rounded as ``BUDGET_FORMAT`` writes it."""
    return int(Decimal(f"{usd:.2f}") * 100)


def spendable_check(total_usd: Any, spendable_usd: Any) -> str:
    """``OVER_SPENDABLE`` where ``total_usd`` passes ``spendable_usd`` in ``whole_cents``, else ``WITHIN_SPENDABLE``.

    ``SPENDABLE_UNREAD`` where ``as_finite_float`` refuses either figure.
    """
    total = as_finite_float(total_usd)
    cash = as_finite_float(spendable_usd)
    if total is None or cash is None:
        return SPENDABLE_UNREAD
    if whole_cents(total) > whole_cents(cash):
        return OVER_SPENDABLE
    return WITHIN_SPENDABLE


def budget_text(usd: Optional[float]) -> str:
    """``usd`` in ``BUDGET_FORMAT``, or ``UNREAD_TEXT`` where it is None."""
    return UNREAD_TEXT if usd is None else BUDGET_FORMAT.format(usd=usd)
