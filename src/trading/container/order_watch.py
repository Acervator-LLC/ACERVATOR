"""What one decision hands ``BotContainer.order_refusal`` at each of its reads."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from ...core.price_age import PriceRead, first_wait
from .config import PRESS_AGAIN
from .press_outcome import count_text

#: What every line and box that refuses a press over the age of a price says last.
PRESS_AGAIN_FRESH = "Nothing is kept, so press it again once a fresh price is in"

#: What every line and box that refuses a press over the venue's free cash says last.
PRESS_AGAIN_CASH = (
    "Nothing is kept, so press it again once the venue reports the cash free"
)

#: The words ``sent_phrase`` gives each ``OrderType`` value.
ORDER_TYPE_WORDS = {
    "market": "market",
    "limit": "limit",
    "ioc_limit": "immediate-or-cancel limit",
}

#: What ``sent_phrase`` adds for a market buy the venue takes as cash.
CASH_BUY_NOTE = ", which the venue takes as the cash those units cost at its last price"


def sent_phrase(
    side: str,
    order_type: Any,
    count: float,
    price: Optional[float],
    noun: str = "units",
    cash_buy: bool = False,
) -> str:
    """The order one send hands the venue: its type, ``side``, ``count`` ``noun`` and
    its limit ``price``, with ``CASH_BUY_NOTE`` where ``cash_buy`` holds."""
    kind = str(getattr(order_type, "value", order_type))
    words = ORDER_TYPE_WORDS.get(kind, kind)
    article = "an" if words[:1] in "aeiou" else "a"
    phrase = f"{article} {words} {side.upper()} of {count_text(count)} {noun}"
    if price is not None:
        phrase += f" at ${count_text(price)}"
    return phrase + (CASH_BUY_NOTE if cash_buy else "")


@dataclass
class OrderWatch:
    """One decision's reads of ``BotContainer.order_refusal``.

    ``trips`` as it began, ``reads`` the prices it stands on, empty where no price
    decides it, ``press`` true for an operator's press, ``refusal`` why
    ``guarded_place_order`` stopped its newest send, ``aged`` that text where the
    age of a price stopped it, ``cash`` that text where the venue's free cash did,
    ``sent`` the ``sent_phrase`` of the order its newest send handed the venue,
    ``open_order_hold`` the ``open_order_hold`` words of an open order that stopped it,
    ``logged`` the cause ``BotContainer.refusal_step`` wrote to the order log for it,
    and ``reentry`` what ``sent`` adds for the zone re-entry step that priced the order.
    """

    trips: int
    reads: tuple[PriceRead, ...]
    press: bool = False
    refusal: str = ""
    aged: str = ""
    cash: str = ""
    sent: str = ""
    open_order_hold: str = ""
    logged: str = ""
    reentry: str = ""

    def price_wait(self) -> str:
        """Why no order starts on ``reads`` now, empty while one may."""
        return first_wait(self.reads)

    @property
    def held_by_age(self) -> bool:
        """True where the newest send stopped over the age of a price."""
        return bool(self.aged) and self.aged == self.refusal

    def press_again(self) -> str:
        """What the line that refuses this press says last."""
        if self.held_by_age:
            return PRESS_AGAIN_FRESH
        if self.cash and self.cash == self.refusal:
            return PRESS_AGAIN_CASH
        return PRESS_AGAIN
