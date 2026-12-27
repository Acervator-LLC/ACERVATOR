"""``verify_book_spread`` judges the bid-ask gap ``book_spread_pct`` reads against the tolerance an order's caller gives."""

from __future__ import annotations

import math
from typing import Optional, Tuple

# VERIFY_DRIFT_PCT is a fraction of price, not a percent.
VERIFY_HIT_ENABLED: bool = True
VERIFY_DRIFT_PCT: float = 0.005


def book_spread_pct(best_bid: float, best_ask: float) -> Optional[float]:
    """Return the venue's bid-ask gap as a fraction of the mid price.

    A ``best_bid`` or ``best_ask`` that is not finite and positive, or a pair
    that crosses, returns None.
    """
    try:
        bid = float(best_bid)
        ask = float(best_ask)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(bid) and math.isfinite(ask)):
        return None
    if bid <= 0.0 or ask <= 0.0 or ask < bid:
        return None
    mid = (bid + ask) / 2.0
    return (ask - bid) / mid


def verify_book_spread(
    intended_price: float, spread_pct: Optional[float], tolerance: float
) -> Tuple[Optional[float], str, Optional[float]]:
    """``(price, status, spread_pct)``: "unread" for None, "clean" within ``VERIFY_DRIFT_PCT``, "adjusted" to ``tolerance``, else "canceled" unpriced."""
    if spread_pct is None:
        return intended_price, "unread", None
    if not VERIFY_HIT_ENABLED:
        return intended_price, "clean", spread_pct
    if spread_pct > tolerance:
        return None, "canceled", spread_pct
    if spread_pct > VERIFY_DRIFT_PCT:
        return intended_price, "adjusted", spread_pct
    return intended_price, "clean", spread_pct
