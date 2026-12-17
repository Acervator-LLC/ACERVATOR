"""The Fold Tranche Budget, the Stack Tranche Budget and the Total Tranche Budget, and the Fold Tranche Budget against Spendable.

``fold_tranche_usd`` and ``stack_tranche_usd`` give one tranche's dollars, which its window row lists and ``bot_tranche_budget`` and ``fleet_tranche_budget`` add.
``spendable_check`` reads a ``TrancheBudget.fold_usd`` against Spendable to the cent.
``oldest_over_spendable`` names the oldest Fold Tranches to remove while ``spendable_check`` reads the rest over Spendable.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Callable, Iterable, Optional

from .container.config import as_finite_float
from .stack_math import (
    STACK_PRICE_KEY,
    STACK_SIZE_KEY,
    order_records,
    rung_is_pending,
    rung_open_units,
)

logger = logging.getLogger("acervator.bot")

#: The figure a Fold Tranche keeps its dollars under, in the pair's quote currency.
FOLD_DOLLARS_KEY = "usd"

#: The aggregate keys ``budget_figures`` publishes for the header's tranche trio.
FOLD_BUDGET_KEY = "tranche_fold_usd"
STACK_BUDGET_KEY = "tranche_stack_usd"
TOTAL_BUDGET_KEY = "tranche_total_usd"

#: The aggregate keys ``budget_figures`` publishes the tranches each side leaves out under.
FOLD_UNREAD_KEY = "tranche_fold_unread"
STACK_UNREAD_KEY = "tranche_stack_unread"

#: The three answers of ``spendable_check``.
WITHIN_SPENDABLE = "within"
OVER_SPENDABLE = "over"
SPENDABLE_UNREAD = "unread"

#: How ``budget_text`` writes a figure, and what it writes for one not read.
BUDGET_FORMAT = "${usd:,.2f}"
UNREAD_TEXT = "—"

#: The decimal places a tranche's dollars are listed and added at, and how a window row lists them.
LISTED_PLACES = 4
LISTED_FORMAT = f"${{usd:,.{LISTED_PLACES}f}}"

#: The bot attribute ``bot_dollar_rate`` reads the quote rate from.
QUOTE_RATE_ATTRIBUTE = "_quote_to_usd"

#: How ``side_budget`` names a tranche it leaves out: the place its window lists it at.
FOLD_PLACE_FORMAT = "#{place}"
STACK_PLACE_FORMAT = "row {place}"

#: The words ``unread_note`` names one and several tranches of each side by.
FOLD_KINDS = ("Fold Tranche", "Fold Tranches")
STACK_KINDS = ("Stack Tranche", "Stack Tranches")
TOTAL_KINDS = ("tranche", "tranches")

#: The mouse-over ``unread_note`` writes, and how many names it lists before a count.
UNREAD_NOTE_FORMAT = "Leaves out {count} {kind} whose dollars cannot be read: {names}."
UNREAD_MORE_FORMAT = "{names} and {more} more"
UNREAD_NAMES_SHOWN = 2

#: The log lines ``log_unread_change`` writes when the tranches left out change.
UNREAD_LOG_FORMAT = (
    "TRANCHE DOLLARS UNREAD ({scope}): the tranche budgets leave out "
    "{fold_count} Fold Tranche(s) {fold} and {stack_count} Stack Tranche(s) "
    "{stack} whose dollars cannot be read, and add every other tranche."
)
UNREAD_CLEARED_FORMAT = (
    "TRANCHE DOLLARS READ ({scope}): every tranche's dollars read again, and "
    "the tranche budgets add every tranche."
)

#: The names ``log_unread_change`` last logged, per scope.
_LOGGED_UNREAD: dict = {}


def dollar_rate(quote_to_usd: Any) -> Optional[float]:
    """``quote_to_usd`` through ``as_finite_float``, a zero rate read as 1.0, None where it is refused."""
    rate = as_finite_float(quote_to_usd)
    if rate is None:
        return None
    return rate or 1.0


def bot_dollar_rate(bot: Any) -> Optional[float]:
    """``dollar_rate`` of ``bot``'s ``QUOTE_RATE_ATTRIBUTE``."""
    return dollar_rate(getattr(bot, QUOTE_RATE_ATTRIBUTE, 1.0))


def fold_tranche_usd(record: Any, rate: Optional[float]) -> Optional[float]:
    """One Fold Tranche's ``FOLD_DOLLARS_KEY`` at ``rate`` to ``LISTED_PLACES``, a missing figure as zero; None where either is unread."""
    if rate is None or not isinstance(record, dict):
        return None
    read = as_finite_float(record.get(FOLD_DOLLARS_KEY, 0.0))
    return None if read is None else round(read * rate, LISTED_PLACES)


def stack_tranche_usd(record: Any, rate: Optional[float]) -> Optional[float]:
    """``rung_open_units`` of each pending ``order_records`` order at ``STACK_PRICE_KEY`` and ``rate``, to ``LISTED_PLACES``; None where one is unread."""
    if rate is None or not isinstance(record, dict):
        return None
    price = as_finite_float(record.get(STACK_PRICE_KEY))
    held = []
    for order in order_records(record):
        if not rung_is_pending(order):
            continue
        if price is None or price <= 0.0:
            return None
        if as_finite_float(order.get(STACK_SIZE_KEY)) is None:
            return None
        held.append(rung_open_units(order) * price)
    return round(math.fsum(held) * rate, LISTED_PLACES)


@dataclass(frozen=True)
class SideBudget:
    """``usd`` the readable tranches of one side add, None where the rate is unread, and ``unread``, the rest named."""

    usd: Optional[float]
    unread: tuple = ()


def side_budget(
    tranches: Any,
    rate: Optional[float],
    dollars: Callable[[Any, Optional[float]], Optional[float]],
    place_format: str,
    owner: str = "",
) -> SideBudget:
    """``dollars`` of each tranche dict in ``tranches`` at ``rate`` added; each it refuses is named by ``owner`` and ``place_format``."""
    if rate is None:
        return SideBudget(None)
    held = []
    unread = []
    for place, one in enumerate(tranches or (), start=1):
        if not isinstance(one, dict):
            continue
        usd = dollars(one, rate)
        if usd is None:
            unread.append(f"{owner} {place_format.format(place=place)}".strip())
        else:
            held.append(usd)
    return SideBudget(math.fsum(held), tuple(unread))


def fold_tranche_dollars(tranches: Any) -> Optional[float]:
    """``side_budget`` of ``fold_tranche_usd`` over ``tranches`` at a rate of 1.0, None where it leaves one out."""
    budget = side_budget(tranches, 1.0, fold_tranche_usd, FOLD_PLACE_FORMAT)
    return None if budget.unread else budget.usd


@dataclass(frozen=True)
class TrancheBudget:
    """``fold_usd`` and ``stack_usd`` in dollars, each None where its rate is unread, and the tranches each leaves out."""

    fold_usd: Optional[float]
    stack_usd: Optional[float]
    fold_unread: tuple = ()
    stack_unread: tuple = ()

    @property
    def total_usd(self) -> Optional[float]:
        """``fold_usd`` plus ``stack_usd`` in ``whole_cents``, as ``BUDGET_FORMAT`` writes each; None where either is None."""
        if self.fold_usd is None or self.stack_usd is None:
            return None
        return (whole_cents(self.fold_usd) + whole_cents(self.stack_usd)) / 100.0

    @property
    def total_unread(self) -> tuple:
        """``fold_unread`` and ``stack_unread``, each name led by its side."""
        return tuple(f"Fold {one}" for one in self.fold_unread) + tuple(
            f"Stack {one}" for one in self.stack_unread
        )


def tranche_budget(
    fold_tranches: Any, stack_tranches: Any, quote_to_usd: Any, owner: str = ""
) -> TrancheBudget:
    """``side_budget`` of ``fold_tranche_usd`` and of ``stack_tranche_usd`` at ``dollar_rate`` of ``quote_to_usd``, naming by ``owner``."""
    rate = dollar_rate(quote_to_usd)
    fold = side_budget(fold_tranches, rate, fold_tranche_usd, FOLD_PLACE_FORMAT, owner)
    stack = side_budget(
        stack_tranches, rate, stack_tranche_usd, STACK_PLACE_FORMAT, owner
    )
    return TrancheBudget(fold.usd, stack.usd, fold.unread, stack.unread)


def bot_tranche_budget(bot: Any, owner: str = "") -> TrancheBudget:
    """``tranche_budget`` of ``bot``'s ``_fold_tranches`` and ``_stack_tranches`` at its ``QUOTE_RATE_ATTRIBUTE``, naming by ``owner``."""
    return tranche_budget(
        getattr(bot, "_fold_tranches", None),
        getattr(bot, "_stack_tranches", None),
        getattr(bot, QUOTE_RATE_ATTRIBUTE, 1.0),
        owner,
    )


def bot_fold_budget(bot: Any, fold_tranches: Any) -> Optional[float]:
    """The Fold side of ``tranche_budget`` for ``fold_tranches`` at ``bot``'s ``QUOTE_RATE_ATTRIBUTE``, None where it leaves one out."""
    budget = tranche_budget(fold_tranches, (), getattr(bot, QUOTE_RATE_ATTRIBUTE, 1.0))
    return None if budget.fold_unread else budget.fold_usd


def _added(figures: list) -> Optional[float]:
    """``math.fsum`` of ``figures``, None where one of them is None."""
    if any(one is None for one in figures):
        return None
    return math.fsum(figures)


def fleet_tranche_budget(budgets: Iterable[TrancheBudget]) -> TrancheBudget:
    """Each ``TrancheBudget`` in ``budgets`` added side by side by ``_added``, with every tranche each leaves out."""
    held = list(budgets)
    return TrancheBudget(
        _added([one.fold_usd for one in held]),
        _added([one.stack_usd for one in held]),
        tuple(name for one in held for name in one.fold_unread),
        tuple(name for one in held for name in one.stack_unread),
    )


def budget_figures(budget: TrancheBudget) -> dict:
    """``budget`` under ``FOLD_BUDGET_KEY``, ``STACK_BUDGET_KEY``, ``TOTAL_BUDGET_KEY``, ``FOLD_UNREAD_KEY`` and ``STACK_UNREAD_KEY``."""
    return {
        FOLD_BUDGET_KEY: budget.fold_usd,
        STACK_BUDGET_KEY: budget.stack_usd,
        TOTAL_BUDGET_KEY: budget.total_usd,
        FOLD_UNREAD_KEY: list(budget.fold_unread),
        STACK_UNREAD_KEY: list(budget.stack_unread),
    }


def unread_note(kinds: tuple, names: Any) -> str:
    """``UNREAD_NOTE_FORMAT`` naming ``names`` by the singular or plural of ``kinds``; empty while ``names`` holds none."""
    held = [str(one) for one in names or ()]
    if not held:
        return ""
    shown = ", ".join(held[:UNREAD_NAMES_SHOWN])
    if len(held) > UNREAD_NAMES_SHOWN:
        shown = UNREAD_MORE_FORMAT.format(
            names=shown, more=len(held) - UNREAD_NAMES_SHOWN
        )
    kind = kinds[0] if len(held) == 1 else kinds[1]
    return UNREAD_NOTE_FORMAT.format(count=len(held), kind=kind, names=shown)


def log_unread_change(scope: str, budget: TrancheBudget) -> None:
    """Log ``budget``'s ``fold_unread`` and ``stack_unread`` under ``scope`` each time they differ from the last logged."""
    names = (tuple(budget.fold_unread), tuple(budget.stack_unread))
    if _LOGGED_UNREAD.get(scope, ((), ())) == names:
        return
    _LOGGED_UNREAD[scope] = names
    if not any(names):
        logger.info(UNREAD_CLEARED_FORMAT.format(scope=scope))
        return
    logger.warning(
        UNREAD_LOG_FORMAT.format(
            scope=scope,
            fold_count=len(names[0]),
            fold=list(names[0]),
            stack_count=len(names[1]),
            stack=list(names[1]),
        )
    )


def whole_cents(usd: float) -> int:
    """``usd`` in whole cents, rounded as ``BUDGET_FORMAT`` writes it."""
    return int(Decimal(f"{usd:.2f}") * 100)


def spendable_check(budget_usd: Any, spendable_usd: Any) -> str:
    """``OVER_SPENDABLE`` where the Fold Tranche Budget ``budget_usd`` passes ``spendable_usd`` in ``whole_cents``, else ``WITHIN_SPENDABLE``.

    ``SPENDABLE_UNREAD`` where ``as_finite_float`` refuses either figure.
    """
    budget = as_finite_float(budget_usd)
    cash = as_finite_float(spendable_usd)
    if budget is None or cash is None:
        return SPENDABLE_UNREAD
    if whole_cents(budget) > whole_cents(cash):
        return OVER_SPENDABLE
    return WITHIN_SPENDABLE


def fold_check(fold_usd: Any, fold_unread: Any, spendable_usd: Any) -> str:
    """``spendable_check`` of ``fold_usd``, ``SPENDABLE_UNREAD`` where ``fold_unread`` names a Fold Tranche and ``fold_usd`` is within ``spendable_usd``."""
    verdict = spendable_check(fold_usd, spendable_usd)
    if fold_unread and verdict == WITHIN_SPENDABLE:
        return SPENDABLE_UNREAD
    return verdict


def budget_text(usd: Optional[float]) -> str:
    """``usd`` in ``BUDGET_FORMAT``, or ``UNREAD_TEXT`` where it is None."""
    return UNREAD_TEXT if usd is None else BUDGET_FORMAT.format(usd=usd)


@dataclass(frozen=True)
class HeldFold:
    """One Fold Tranche ``record`` of ``owner``, its dollars ``usd`` and stamp ``created_s``, each None where unread."""

    owner: Any
    record: dict
    usd: Optional[float]
    created_s: Optional[float]


def held_folds(owner: Any, tranches: Any, quote_to_usd: Any) -> list[HeldFold]:
    """A ``HeldFold`` per Fold Tranche dict in ``tranches``, its ``usd`` read by ``fold_tranche_usd`` at ``dollar_rate`` of ``quote_to_usd``."""
    from .scrumming.sizing import FOLD_AGE_KEY

    rate = dollar_rate(quote_to_usd)
    held = []
    for one in tranches or ():
        if not isinstance(one, dict):
            continue
        stamp = as_finite_float(one.get(FOLD_AGE_KEY))
        held.append(
            HeldFold(
                owner,
                one,
                fold_tranche_usd(one, rate),
                stamp if stamp is not None and stamp > 0.0 else None,
            )
        )
    return held


def oldest_over_spendable(
    held: list[HeldFold], spendable_usd: Any
) -> Optional[list[HeldFold]]:
    """The ``held`` to remove, undated then oldest ``created_s`` first, while ``spendable_check`` reads the rest over ``spendable_usd``; None where unread or below zero."""
    cash = as_finite_float(spendable_usd)
    dollars = [one.usd for one in held]
    if cash is None or cash < 0.0 or any(one is None for one in dollars):
        return None
    figures = [float(one or 0.0) for one in dollars]
    order = sorted(
        range(len(held)),
        key=lambda i: (held[i].created_s is not None, held[i].created_s or 0.0, i),
    )
    kept = set(range(len(held)))
    gone = []
    for index in order:
        if spendable_check(math.fsum(figures[i] for i in kept), cash) != OVER_SPENDABLE:
            break
        kept.discard(index)
        gone.append(held[index])
    return gone


def age_text(record: dict, field: str, now: float) -> str:
    """Days from ``record``'s ``field`` stamp to ``now``, or ``no age`` without a positive finite stamp."""
    stamp = as_finite_float(record.get(field))
    if stamp is None or stamp <= 0:
        return "no age"
    return f"{(now - stamp) / 86400.0:.2f} days old"


def over_spendable_line(
    budget_usd: float,
    spendable_usd: float,
    removed: list,
    kept: int,
    now: float,
    left_out: int = 0,
) -> str:
    """The bot log line naming ``removed`` Fold Tranches, ``budget_usd`` over ``spendable_usd``, with ``kept`` left queued and ``left_out`` bots with an open buy order named."""
    from .scrumming.sizing import FOLD_AGE_KEY

    usd = math.fsum(
        as_finite_float(one.get(FOLD_DOLLARS_KEY)) or 0.0 for one in removed
    )
    detail = "; ".join(
        f"ref ${as_finite_float(one.get('ref')) or 0.0:.8f}, "
        f"{as_finite_float(one.get('units')) or 0.0:.8f} units, "
        f"${as_finite_float(one.get(FOLD_DOLLARS_KEY)) or 0.0:.4f}, "
        f"{age_text(one, FOLD_AGE_KEY, now)}"
        for one in removed
    )
    resting = (
        f" It leaves out the Fold Tranches of {left_out} bot(s) with an open buy order "
        f"on the venue, until that buy books."
        if left_out
        else ""
    )
    return (
        f"FOLD TRANCHE BUDGET OVER SPENDABLE: the Fold Tranche Budget "
        f"{budget_text(budget_usd)} is over Spendable {budget_text(spendable_usd)}, so "
        f"the oldest Fold Tranches are removed first until it fits.{resting} This bot removed "
        f"{len(removed)} Fold Tranche(s) holding ${usd:.4f}, the wire credits on them "
        f"included: [{detail}]. {kept} Fold Tranche(s) kept. These are counted as "
        f"DISCARDED, never as closed. No order was placed or cancelled; holdings, cost "
        f"basis and target balance are unchanged."
    )
