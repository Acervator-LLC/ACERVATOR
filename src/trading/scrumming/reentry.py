"""The limit price a re-zero order takes after zone cancels of its trade, and the line no step passes."""

from __future__ import annotations

import math
from decimal import Decimal, InvalidOperation
from typing import Any

from ..otd_math import ROUND_TRIP_FEES, fold_rebuy_price, opposing_sale_price
from .sizing import SIDE_BUY, SIDE_SELL

#: Zone re-entries after which a re-zero order stands at the far side of the book.
REENTRY_STEPS = 3

#: The book spread, in price steps, where no spread was read.
UNREAD_SPREAD_STEPS = 1

#: The ``trace_context`` path of the calibrating fold buy.
CALIBRATING_FOLD_PATH = "calibrating_fold"

#: The ``label`` of the scrum sale.
SCRUM_LABEL = "SCRUM"

#: The ``_hold_resting_order`` context entry naming each side's re-zero order.
REZERO_CONTEXT = {
    SIDE_BUY: ("path", CALIBRATING_FOLD_PATH),
    SIDE_SELL: ("label", SCRUM_LABEL),
}

#: What a zone cancel's CANCEL SENT step adds once ``rezero_order`` counts it.
NEXT_REENTRY_FORMAT = "; the trade's next order goes in at zone re-entry {count}"

#: What a SENT step adds for an order ``reentry_price`` moved.
REENTRY_MOVED_FORMAT = (
    ", {steps} price step(s) nearer the far side of the book than the last price "
    "${last}, on zone re-entry {count}"
)

#: What a SENT step adds for an order a zone re-entry left at the last price.
REENTRY_HELD_FORMAT = ", at the last price on zone re-entry {count}, because {cause}"

#: Why a zone re-entry leaves the order at the last price on a market with no tick.
NO_PRICE_STEP = "the venue publishes no price step for this market"

#: Why a zone re-entry leaves the order at the last price where ``reentry_bound`` holds it.
STEP_PASSES_LINE = (
    "one step would pass the Minimum Opposing Trade Distance line or a sale's "
    "entry price with fees"
)


def rezero_order(record: dict, side: str) -> bool:
    """True where ``record``'s context holds the ``REZERO_CONTEXT`` entry of ``side``."""
    key, value = REZERO_CONTEXT.get(side, ("", None))
    context = record.get("context")
    return isinstance(context, dict) and context.get(key) == value


def spread_steps(spread_frac: Any, price: float, tick: float) -> int:
    """``spread_frac`` of ``price`` in whole ``tick`` steps, at least one, else ``UNREAD_SPREAD_STEPS``."""
    try:
        steps = float(spread_frac) * price / tick
    except (TypeError, ValueError, ZeroDivisionError):
        return UNREAD_SPREAD_STEPS
    if not math.isfinite(steps) or steps <= 0.0:
        return UNREAD_SPREAD_STEPS
    return max(1, round(steps))


def reentry_price(
    price: float, side: str, reentries: int, spread_frac: Any, tick: Any, bound: float
) -> float:
    """``price`` moved ``reentries`` of ``REENTRY_STEPS`` steps toward the book's far side, never past ``bound``."""
    try:
        step = Decimal(repr(float(tick)))
        held = Decimal(repr(float(price)))
    except (TypeError, ValueError, InvalidOperation):
        return price
    if reentries <= 0 or not (step.is_finite() and step > 0):
        return price
    if not (held.is_finite() and held > 0):
        return price
    far = spread_steps(spread_frac, float(held), float(step))
    each = -(-far // REENTRY_STEPS)
    toward = 1 if side == SIDE_BUY else -1
    for taken in range(min(reentries, REENTRY_STEPS), 0, -1):
        moved = float(held + toward * min(taken * each, far) * step)
        inside = moved <= bound if side == SIDE_BUY else moved >= bound
        if moved > 0.0 and inside:
            return moved
    return price


def reentry_bound(
    side: str, pivot: float, distance_pct: float, entry_price: float, fee_pct: float
) -> float:
    """A buy's ceiling at ``fold_rebuy_price`` of ``pivot``; a sale's floor at ``opposing_sale_price`` of ``pivot`` or ``entry_price``."""
    if side == SIDE_BUY:
        return fold_rebuy_price(pivot, distance_pct) if pivot > 0.0 else math.inf
    floors = [0.0]
    if pivot > 0.0:
        floors.append(opposing_sale_price(pivot, distance_pct))
    if entry_price > 0.0:
        floors.append(opposing_sale_price(entry_price, ROUND_TRIP_FEES * fee_pct))
    return max(floors)


def delta_at_price(
    delta: float, held_units: float, last: float, price: float, rate: float
) -> float:
    """``delta`` read at ``last`` moved to ``price`` for ``held_units`` at quote-to-dollar ``rate``."""
    return delta + held_units * (price - last) * rate
