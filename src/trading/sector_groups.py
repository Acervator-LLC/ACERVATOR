# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""Each sector's groups, and the group one market files under, for every layer, filter and wizard."""

from __future__ import annotations

from typing import Any, Callable

from .ata_spm import (
    CLASS_COMMODITIES,
    CLASS_CRYPTO,
    CLASS_FOREX,
    CLASS_STOCKS,
    asset_class_named,
)

SYMBOL_SEPARATOR = "/"
CONTRACT_SEPARATOR = ":"
PAIR_SEPARATORS = ("/", "-", "_")
YAHOO_PAIR_SUFFIX = "=X"
CODE_LENGTH = 3
TAG_SEPARATOR = "_"

#: Each ``sector_map.json`` tag its assets carry, in plain words, in the map's own tag order.
CRYPTO_TAG_NAMES: dict[str, str] = {
    "l1": "Layer 1",
    "l2": "Layer 2",
    "defi": "DeFi",
    "dex": "DEX",
    "storage": "Storage",
    "oracle": "Oracles",
    "meme": "Meme",
    "ai": "AI",
    "gaming": "Gaming",
    "privacy": "Privacy",
    "payments": "Payments",
    "stablecoin": "Stablecoins",
    "wrapped": "Wrapped",
    "rwa": "Real Assets",
    "depin": "DePIN",
    "wallet_infra": "Wallets",
    "interop": "Cross-Chain",
    "identity": "Identity",
}


def key_words(key: Any) -> str:
    """One ``MAPS`` sector key in words, each word capitalised."""
    return " ".join(part.capitalize() for part in str(key or "").split())


def tag_words(tag: Any) -> str:
    """One crypto tag as ``CRYPTO_TAG_NAMES`` words it, else the tag with spaces for underscores."""
    held = str(tag or "").strip().lower()
    if not held:
        return ""
    return CRYPTO_TAG_NAMES.get(held) or key_words(held.replace(TAG_SEPARATOR, " "))


def market_base(symbol: Any) -> str:
    """The upper-case asset left of ``SYMBOL_SEPARATOR`` and ``CONTRACT_SEPARATOR`` in one market symbol."""
    held = str(symbol or "").split(SYMBOL_SEPARATOR)[0]
    return held.split(CONTRACT_SEPARATOR)[0].strip().upper()


def pair_legs(symbol: Any) -> tuple:
    """The two currency codes of one forex symbol, empty where it names no pair of three-letter codes."""
    held = str(symbol or "").strip().upper().split(CONTRACT_SEPARATOR)[0]
    if held.endswith(YAHOO_PAIR_SUFFIX):
        held = held[: -len(YAHOO_PAIR_SUFFIX)]
    legs: tuple = (held[:CODE_LENGTH], held[CODE_LENGTH:])
    for one in PAIR_SEPARATORS:
        if one in held:
            legs = tuple(part.strip() for part in held.split(one))
            break
    if len(legs) != 2 or any(
        len(leg) != CODE_LENGTH or not leg.isalpha() for leg in legs
    ):
        return ()
    return legs


def crypto_tags() -> dict:
    """The ``{base: tag}`` map ``load_sector_map`` reads from ``sector_map.json``."""
    from .topology_proposals import load_sector_map

    return load_sector_map()


def crypto_groups(tags: Any) -> tuple:
    """The ``tag_words`` of each tag ``tags`` carries, ``CRYPTO_TAG_NAMES`` order first, then the rest sorted."""
    carried = {str(one).strip().lower() for one in dict(tags or {}).values()} - {""}
    named = [tag for tag in CRYPTO_TAG_NAMES if tag in carried]
    rest = sorted(carried - set(CRYPTO_TAG_NAMES))
    return tuple(tag_words(tag) for tag in named + rest)


def sector_groups(asset_class: Any) -> tuple:
    """The groups one sector's layer offers, in order, empty for a sector with none."""
    key = asset_class_named(asset_class)
    if key == CLASS_STOCKS:
        from .stock_groups import STOCK_GROUPS

        return tuple(STOCK_GROUPS)
    if key in (CLASS_FOREX, CLASS_COMMODITIES):
        from .ata_asset_maps import MAPS

        return tuple(key_words(name) for name in MAPS.get(key, {}))
    if key == CLASS_CRYPTO:
        return crypto_groups(crypto_tags())
    return ()


def forex_group(symbol: Any) -> str:
    """Major for two majors holding ``USD``, Minor for two other majors, Exotic for one major."""
    from .ata_asset_maps import (
        CROSS_ORDER,
        SECTOR_EXOTIC,
        SECTOR_MAJOR,
        SECTOR_MINOR,
        USD,
    )

    legs = pair_legs(symbol)
    if not legs:
        return ""
    majors = [leg in CROSS_ORDER or leg == USD for leg in legs]
    if all(majors):
        return key_words(SECTOR_MAJOR if USD in legs else SECTOR_MINOR)
    return key_words(SECTOR_EXOTIC) if any(majors) else ""


def commodity_group(symbol: Any) -> str:
    """The commodities group of the ``listing_of`` row's sector, else of the ``NON_CRYPTO_ROOTS`` root."""
    from .ata_asset_maps import MAPS, NON_CRYPTO_ROOTS, listing_of

    keys = MAPS.get(CLASS_COMMODITIES, {})
    sector = str(getattr(listing_of(symbol), "sector", "") or "")
    if sector not in keys:
        root = NON_CRYPTO_ROOTS.get(market_base(symbol)) or ()
        sector = root[1] if root and root[0] == CLASS_COMMODITIES else ""
    return key_words(sector) if sector in keys else ""


def group_reader(asset_class: Any) -> Callable[[Any], str]:
    """A function giving the group one market symbol of ``asset_class`` files under, empty for none."""
    key = asset_class_named(asset_class)
    if key == CLASS_STOCKS:
        from .stock_groups import filed_rows

        filed: dict = {}
        for one in filed_rows():
            profile = getattr(one, "profile", None)
            if profile is not None:
                filed[market_base(one.symbol)] = str(profile.group or "")
        return lambda symbol: filed.get(market_base(symbol), "")
    if key == CLASS_CRYPTO:
        tags = crypto_tags()
        return lambda symbol: tag_words(tags.get(market_base(symbol), ""))
    if key == CLASS_FOREX:
        return forex_group
    if key == CLASS_COMMODITIES:
        return commodity_group
    return lambda _symbol: ""
