"""What became of a bot's newest Manual Fire press, which ``BotContainer.get_status`` carries."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

#: The bot status key ``BotContainer.get_status`` carries ``PressOutcome.reading`` under.
PRESS_OUTCOME_FIELD = "manual_fire_press"

#: The ``_resting_orders`` bookers a Manual Fire press's order books through.
PRESS_BOOKERS = ("_book_manual_sale", "_book_manual_purchase")

PRESS_QUEUED = "queued"
PRESS_SENT = "sent"
PRESS_FILLED = "filled"
PRESS_HELD = "held"
PRESS_REFUSED = "refused"

#: Every ``PressOutcome.kind``, in the order a press can reach them.
PRESS_KINDS = (PRESS_QUEUED, PRESS_SENT, PRESS_FILLED, PRESS_HELD, PRESS_REFUSED)

#: The ``PRESS_QUEUED`` words ``ScrummingBot.force_fire`` writes.
PRESS_QUEUED_WORDS = "it waits for the bot's next tick"

#: The ``PRESS_QUEUED`` words of a press that cancels an earlier open order first.
PRESS_QUEUED_CANCEL_WORDS = (
    "it waits for the bot's next tick, which cancels the earlier open order first"
)

#: The ``PRESS_HELD`` words ``BotContainer.hold_press`` writes over ``resting_words``.
PRESS_HELD_FORMAT = (
    "this bot has an earlier open order at the venue: {order}. No second order goes "
    "out for what it covers. Press Fire again to cancel it and send this press"
)

#: The ``PRESS_REFUSED`` words of a press whose cancel of the earlier order failed.
PRESS_CANCEL_REFUSED_FORMAT = "nothing was sent, because {reason}"


@dataclass(frozen=True)
class PressOutcome:
    """One press's end: ``kind`` from ``PRESS_KINDS``, ``words`` naming why, and
    ``at_s`` the epoch second it was written."""

    kind: str
    words: str
    at_s: float

    def reading(self) -> dict:
        """The plain record ``BotContainer.get_status`` carries under ``PRESS_OUTCOME_FIELD``."""
        return {"kind": self.kind, "words": self.words, "at_s": self.at_s}


def count_text(value: Any) -> str:
    """``value`` with up to eight decimals and no trailing zeros, "?" where it is not
    a finite number."""
    try:
        held = float(value)
    except (TypeError, ValueError):
        return "?"
    if not math.isfinite(held):
        return "?"
    return f"{held:,.8f}".rstrip("0").rstrip(".")


def resting_words(record: Any) -> str:
    """The resting ``_resting_orders`` order ``record`` names: its id, its side, the
    units it asked, its limit price and the units still unfilled."""
    held = record if isinstance(record, dict) else {}
    side = str(held.get("side") or "").upper() or "ORDER"
    return (
        f"order {held.get('order_id', '?')}, a {side} of "
        f"{count_text(held.get('asked'))} units at "
        f"${count_text(held.get('price'))}, with "
        f"{count_text(unfilled_units(held))} unfilled"
    )


def unfilled_units(record: Any) -> float:
    """The ``asked`` less ``booked`` units of an open-order ``record``, 0.0 where either is not a finite number."""
    held = record if isinstance(record, dict) else {}
    try:
        unfilled = float(held.get("asked", 0.0) or 0.0) - float(
            held.get("booked", 0.0) or 0.0
        )
    except (TypeError, ValueError):
        return 0.0
    return unfilled if math.isfinite(unfilled) else 0.0
