"""The steps of one order's life and the plain line each writes to the order log.

``BotContainer.order_step`` writes every step through ``step_line``, and
``LogManager.log_order_step`` files it in ``orders.log`` under the trade folder.
"""

from __future__ import annotations

import re
from typing import Any

from .press_outcome import count_text

STEP_SENT = "SENT"
STEP_ANSWERED = "ANSWERED"
STEP_OPEN = "OPEN"
STEP_FILLED = "FILLED"
STEP_CLOSED = "CLOSED"
STEP_REFUSED = "REFUSED"
STEP_UNANSWERED = "NO ANSWER"
STEP_CANCEL_SENT = "CANCEL SENT"
STEP_CANCEL_REFUSED = "CANCEL REFUSED"
STEP_READ = "READ"
STEP_RESTORED = "RESTORED"

#: Every step ``step_line`` writes, in the order an order can reach them.
ORDER_STEPS = (
    STEP_SENT,
    STEP_ANSWERED,
    STEP_UNANSWERED,
    STEP_REFUSED,
    STEP_OPEN,
    STEP_FILLED,
    STEP_CANCEL_SENT,
    STEP_CANCEL_REFUSED,
    STEP_CLOSED,
    STEP_READ,
    STEP_RESTORED,
)

#: What ``venue_id_words`` writes where neither the venue nor the platform named an id.
NO_VENUE_ID = "no venue id"

#: The line ``step_line`` writes for one step of one order.
STEP_LINE_FORMAT = "ORDER {step}: {head}: {words}."

#: What ``cause_key`` writes in place of each number in a cause.
NUMBER_MARK = "#"

_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def venue_id_words(order_id: Any, client_id: Any = "") -> str:
    """``order <id>`` where the venue named an id, ``client id <id>`` where only the
    platform's own id stands, else ``NO_VENUE_ID``."""
    if order_id:
        return f"order {order_id}"
    if client_id:
        return f"client id {client_id}, {NO_VENUE_ID}"
    return NO_VENUE_ID


def step_line(
    step: str,
    side: str,
    symbol: str,
    words: str,
    order_id: Any = "",
    client_id: Any = "",
) -> str:
    """``STEP_LINE_FORMAT`` over ``step``, ``side``, ``symbol``, ``venue_id_words`` and
    ``words``, its closing period dropped; a ``STEP_READ`` step, which reads many
    orders, names no one order's id."""
    head = " ".join(part for part in (str(side or "").upper(), str(symbol)) if part)
    if step != STEP_READ:
        head = f"{head} {venue_id_words(order_id, client_id)}"
    return STEP_LINE_FORMAT.format(step=step, head=head, words=str(words).rstrip(". "))


def first_sentence(text: Any) -> str:
    """``text`` up to its first ``. `` break, its closing period dropped."""
    return str(text or "").split(". ", 1)[0].rstrip(". ")


def cause_key(cause: Any) -> str:
    """``first_sentence`` of ``cause`` with each number replaced by ``NUMBER_MARK``, so
    one refusal read at two prices answers one key."""
    return _NUMBER.sub(NUMBER_MARK, first_sentence(cause))


def listed_words(order: Any) -> str:
    """One open order the venue listed: its id, its side, its unfilled units and its
    limit price."""
    side = getattr(getattr(order, "side", None), "value", "") or "order"
    amount = float(getattr(order, "amount", 0.0) or 0.0)
    filled = float(getattr(order, "filled", 0.0) or 0.0)
    return (
        f"{getattr(order, 'id', '?')} {str(side).upper()} "
        f"{count_text(amount - filled)} at ${count_text(getattr(order, 'price', 0.0))}"
    )


def answered_words(order: Any, asked: float) -> str:
    """The venue's answer to one send: the status it gave, the units it filled of
    ``asked`` and their average price."""
    status = getattr(getattr(order, "status", None), "value", "") or "unnamed"
    filled = float(getattr(order, "filled", 0.0) or 0.0)
    average = float(getattr(order, "average", 0.0) or 0.0)
    words = f"status {status}, {count_text(filled)} of {count_text(asked)} filled"
    if filled > 0.0 and average > 0.0:
        words += f" at ${count_text(average)}"
    return words
