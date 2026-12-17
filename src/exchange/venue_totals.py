"""Each venue's own total value in dollars: its ``VENUE_TOTAL_CALLS`` field, else its balances at its own prices (``balances_value``)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Optional

from ..trading.container.config import DOLLAR_PEGGED_CURRENCIES
from .history_store import DUST_UNITS, finite

#: The quote currencies whose last price ``dollar_price`` reads, in order.
DOLLAR_QUOTES: tuple[str, ...] = ("USD", "USDC", "USDT")

#: The ``VenueTotal.source`` of a total read from the venue's portfolio breakdown.
BREAKDOWN_SOURCE = "portfolio breakdown"

#: The ``VenueTotal.source`` of a total ``balances_value`` works out.
BALANCES_SOURCE = "balances at the venue's own prices"

#: The ``VenueTotal.source`` of a broker's total, its account equity.
ACCOUNT_SOURCE = "account equity"


@dataclass(frozen=True)
class TotalCall:
    """One venue's documented total call: ccxt ``method``, its ``params``, the ``path`` to the dollars, and whether ``adds`` list entries."""

    method: str
    params: dict = field(default_factory=dict)
    path: tuple = ()
    adds: bool = False


#: Each venue whose documentation names a total value, by exchange id, with the call that reads it.
VENUE_TOTAL_CALLS: dict[str, TotalCall] = {
    "kraken": TotalCall("privatePostTradeBalance", {"asset": "ZUSD"}, ("result", "eb")),
    "bybit": TotalCall(
        "privateGetV5AccountWalletBalance",
        {"accountType": "UNIFIED"},
        ("result", "list", 0, "totalEquity"),
    ),
    "okx": TotalCall("privateGetAccountBalance", {}, ("data", 0, "totalEq")),
    "okxus": TotalCall("privateGetAccountBalance", {}, ("data", 0, "totalEq")),
    "gateio": TotalCall(
        "privateWalletGetTotalBalance", {"currency": "USD"}, ("total", "amount")
    ),
    "huobi": TotalCall(
        "v2PrivateGetAccountAssetValuation",
        {"accountType": "spot", "valuationCurrency": "USD"},
        ("data", "balance"),
    ),
    "gemini": TotalCall(
        "privatePostV1NotionalbalancesCurrency",
        {"currency": "usd"},
        ("amountNotional",),
        adds=True,
    ),
}


@dataclass(frozen=True)
class VenueTotal:
    """A venue's total value in ``usd`` at ``read_s`` from ``source``, None naming ``unpriced`` currencies or no answer."""

    usd: Optional[float]
    read_s: float
    source: str
    unpriced: tuple = ()


def field_value(raw: Any, path: tuple) -> Optional[float]:
    """The ``finite`` number ``path`` reaches in ``raw``, keys by name and list entries by index, else None."""
    held = raw
    for step in path:
        if isinstance(step, int):
            if not isinstance(held, list) or len(held) <= step:
                return None
            held = held[step]
        elif isinstance(held, dict):
            held = held.get(step)
        else:
            return None
    return finite(held)


def called_total(raw: Any, call: TotalCall) -> Optional[float]:
    """The dollars ``call.path`` reads in ``raw``, each list entry's value added where ``call.adds``."""
    if not call.adds:
        return field_value(raw, call.path)
    if not isinstance(raw, list) or not raw:
        return None
    values = [field_value(one, call.path) for one in raw]
    if any(value is None for value in values):
        return None
    return math.fsum(value for value in values if value is not None)


def dollar_price(code: str, tickers: dict) -> Optional[float]:
    """The last price ``tickers`` gives ``code`` in the first ``DOLLAR_QUOTES`` currency quoting it, else None."""
    for quote in DOLLAR_QUOTES:
        row = tickers.get(f"{code}/{quote}")
        last = finite(row.get("last")) if isinstance(row, dict) else None
        if last is not None and last > 0:
            return last
    return None


def balances_value(balances: dict, tickers: dict) -> tuple[Optional[float], tuple]:
    """``balances`` valued at ``dollar_price``, each ``DOLLAR_PEGGED_CURRENCIES`` unit at one; None and the codes no price reaches."""
    total = 0.0
    unpriced: list = []
    for code, held in balances.items():
        units = finite(getattr(held, "total", None))
        if units is None or units <= DUST_UNITS:
            continue
        name = str(code).upper()
        if name in DOLLAR_PEGGED_CURRENCIES:
            total += units
            continue
        price = dollar_price(name, tickers)
        if price is None:
            unpriced.append(name)
            continue
        total += units * price
    if unpriced:
        return None, tuple(sorted(unpriced))
    return total, ()
