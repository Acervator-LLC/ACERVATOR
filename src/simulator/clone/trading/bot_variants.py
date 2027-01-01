"""One bot's variant, the variants each sector offers, and the variant each rule, option and message belongs to."""

from __future__ import annotations

import logging
from typing import Any, Optional

from .scrumming.sizing import (
    CLASS_COMMODITIES,
    CLASS_CRYPTO,
    CLASS_FOREX,
    CLASS_FUTURES_PERPS,
    CLASS_INDICES,
    CLASS_STOCKS,
    REFERENCE_SCRUM_EXCESS_USD,
    SECTOR_VARIANTS,
    VARIANT_WHOLE_UNIT,
    VARIANTS_BUILT,
    QuoteRate,
    sector_variant,
)

logger = logging.getLogger(__name__)

#: The variant an Extractor bot trades as, the name its creation row opens with.
VARIANT_EXTRACTOR = "Base Currency Extractor"

#: The mode word an Extractor's settings carry.
EXTRACTOR_MODE = "extractor"

#: The scrum excess an Extractor carries: none, so ``venue_variant`` reads no excess for it.
EXTRACTOR_EXCESS_USD = 0.0

#: Every Scrumming variant the program holds.
SCRUMMING_VARIANTS = VARIANTS_BUILT

#: Every variant a bot of either kind trades as.
EVERY_VARIANT = SCRUMMING_VARIANTS | {VARIANT_EXTRACTOR}

#: The sectors an Extractor trades in: its pool currencies are crypto coins.
EXTRACTOR_SECTORS = frozenset({CLASS_CRYPTO})

#: The sectors offering ``VARIANT_WHOLE_UNIT``: each holds a ``WHOLE_UNITS`` row
#: in ``sizing.CITED_UNIT_RULES``, and Crypto's spot orders take fractions.
WHOLE_UNIT_SECTORS = frozenset(
    {CLASS_STOCKS, CLASS_COMMODITIES, CLASS_FOREX, CLASS_INDICES, CLASS_FUTURES_PERPS}
)

#: Whole Unit Scrumming's own rules and its one option.
SINGLE_UNIT_TOLERANCE = "the Single Unit Tolerance"
OPENING_MINIMUM = "the whole-unit opening minimum"
WHOLE_UNIT_STACK = "whole-unit Stack Tranches"
GROWTH_HOLD = "the whole-unit growth hold"
STANDING_TRANCHES = "Standing Tranches"
OPEN_POSITION_AT = "the Open Position At option"

#: The variant check every Scrumming order passes before it is sent.
SCRUMMING_PREFLIGHT = "the Scrumming variant pre-flight"

#: The Scrumming rows and buttons the settings under Details and the creation pages draw.
SCRUMMING_CONTROLS = "the Scrumming settings"

#: The variants each item belongs to; an item absent here belongs to every variant.
ITEM_OWNERS: dict[str, frozenset[str]] = {
    SINGLE_UNIT_TOLERANCE: frozenset({VARIANT_WHOLE_UNIT}),
    OPENING_MINIMUM: frozenset({VARIANT_WHOLE_UNIT}),
    WHOLE_UNIT_STACK: frozenset({VARIANT_WHOLE_UNIT}),
    GROWTH_HOLD: frozenset({VARIANT_WHOLE_UNIT}),
    STANDING_TRANCHES: frozenset({VARIANT_WHOLE_UNIT}),
    OPEN_POSITION_AT: frozenset({VARIANT_WHOLE_UNIT}),
    SCRUMMING_PREFLIGHT: SCRUMMING_VARIANTS,
    SCRUMMING_CONTROLS: SCRUMMING_VARIANTS,
}

#: The line ``variant_reaches`` logs for an item reaching a bot of another variant.
CROSSOVER_REFUSED_FORMAT = (
    "VARIANT CROSSOVER REFUSED: %s belongs to %s and reached a %s bot%s; "
    "it is not applied"
)


def sector_offers(sector: Any) -> tuple[str, ...]:
    """Every variant ``sector`` offers, in the order Create Bot lists them.

    The ``SECTOR_VARIANTS`` variant first, then ``VARIANT_WHOLE_UNIT`` in
    ``WHOLE_UNIT_SECTORS`` and ``VARIANT_EXTRACTOR`` in ``EXTRACTOR_SECTORS``;
    empty for a sector ``SECTOR_VARIANTS`` holds no row for.
    """
    named = str(sector or "")
    held = SECTOR_VARIANTS.get(named)
    if held is None:
        return ()
    offered = [held]
    if named in WHOLE_UNIT_SECTORS:
        offered.append(VARIANT_WHOLE_UNIT)
    if named in EXTRACTOR_SECTORS:
        offered.append(VARIANT_EXTRACTOR)
    return tuple(offered)


def offered_in(variant: Any, sector: Any) -> bool:
    """True while ``sector_offers`` of ``sector`` holds ``variant``."""
    return str(variant) in sector_offers(sector)


def bot_variant(
    mode: Any,
    asset_class: str = "",
    rules: Any = None,
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> str:
    """``VARIANT_EXTRACTOR`` for an Extractor's ``mode``, else ``sector_variant`` of the sector, rules, price, excess and rate."""
    if str(getattr(mode, "value", mode)) == EXTRACTOR_MODE:
        return VARIANT_EXTRACTOR
    return sector_variant(asset_class, rules, price, excess_usd, rate=rate)


def owns(variant: Any, item: str, owners: Optional[frozenset] = None) -> bool:
    """True while ``variant`` sits among the owners ``owners`` or ``ITEM_OWNERS`` names for ``item``, or none are named."""
    held = owners if owners is not None else ITEM_OWNERS.get(item)
    return held is None or str(variant) in held


def owner_words(owners: frozenset) -> str:
    """``owners`` as one name: Scrumming for every Scrumming variant, else the names joined by or."""
    if owners == SCRUMMING_VARIANTS:
        return "Scrumming"
    return " or ".join(sorted(owners))


def variant_reaches(
    variant: Any, item: str, owners: Optional[frozenset] = None, bot_id: str = ""
) -> bool:
    """``owns``, logging ``CROSSOVER_REFUSED_FORMAT`` with both variant names where it answers False."""
    if owns(variant, item, owners):
        return True
    held = owners if owners is not None else ITEM_OWNERS[item]
    logger.warning(
        CROSSOVER_REFUSED_FORMAT,
        item,
        owner_words(held),
        variant,
        f" {bot_id}" if bot_id else "",
    )
    return False
