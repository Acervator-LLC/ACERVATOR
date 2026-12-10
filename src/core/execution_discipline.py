"""``verify_book_spread`` judges the bid-ask gap ``book_spread_pct`` reads against ``class_tolerance`` of the bot's own asset class."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from ..trading.scrumming.sizing import CLASS_CRYPTO, CLASS_STOCKS

# VERIFY_DRIFT_PCT is a fraction of price, not a percent.
VERIFY_HIT_ENABLED: bool = True
VERIFY_DRIFT_PCT: float = 0.005

VERIFY_MIN_PROFIT_BY_CLASS = {
    CLASS_CRYPTO: 0.04,
    CLASS_STOCKS: 0.02,
    "default": 0.02,
}


def class_tolerance(asset_class: str) -> float:
    """The ``VERIFY_MIN_PROFIT_BY_CLASS`` figure of ``asset_class``, else its "default" figure."""
    return VERIFY_MIN_PROFIT_BY_CLASS.get(
        asset_class, VERIFY_MIN_PROFIT_BY_CLASS["default"]
    )


@dataclass(frozen=True)
class SpreadVerdict:
    """``verify_book_spread``'s kept ``price``, ``status`` and ``spread_pct``, with the ``asset_class`` and ``tolerance`` judging it."""

    price: Optional[float]
    status: str
    spread_pct: Optional[float]
    asset_class: str
    tolerance: float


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
    intended_price: float, spread_pct: Optional[float], asset_class: str
) -> SpreadVerdict:
    """``spread_pct`` against ``class_tolerance``: "unread" for None, "clean" within ``VERIFY_DRIFT_PCT``, "adjusted", else "canceled" unpriced."""
    tolerance = class_tolerance(asset_class)
    if spread_pct is None:
        return SpreadVerdict(intended_price, "unread", None, asset_class, tolerance)
    if not VERIFY_HIT_ENABLED:
        return SpreadVerdict(
            intended_price, "clean", spread_pct, asset_class, tolerance
        )
    if spread_pct > tolerance:
        return SpreadVerdict(None, "canceled", spread_pct, asset_class, tolerance)
    if spread_pct > VERIFY_DRIFT_PCT:
        return SpreadVerdict(
            intended_price, "adjusted", spread_pct, asset_class, tolerance
        )
    return SpreadVerdict(intended_price, "clean", spread_pct, asset_class, tolerance)
