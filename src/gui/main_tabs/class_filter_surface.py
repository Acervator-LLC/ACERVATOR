# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""The asset class filter every tab but Status and Console reads.

``asset_class_surface`` owns the class list and the venue map; this module
narrows a fleet, a venue list and a trade history to one of those classes.
Both variants read ``bots_of_class``, so the Qt tab
and the React page filter one fleet the same way. ``set_active`` records the
class the header strip group last selected and ``active`` answers it.
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, Optional

from .asset_class_surface import (
    class_groups,
    display_name,
    normalise,
    recorded_symbol_classes,
    recorded_venue_classes,
    symbol_class,
    venue_classes,
)

#: What each tab holds one of, for ``empty_note``.
TAB_SUBJECTS = {
    "Live": "bot",
    "Charts": "chart",
    "Inspector": "scanned market",
    "Swarm": "bot",
    "History": "trade",
    "Sim": "simulated bot",
    "Paper": "paper bot",
}

EMPTY_NOTE = "No {name} {subject} to show."
EMPTY_GROUP_NOTE = "No {name} {subject} in {group} to show."

#: What the status bar names while ``read_groups`` runs.
GROUP_READ_DOING = "Filing each stock under its group"
GROUP_READ_SOURCE = "Yahoo and the SEC"
GROUP_READ_FAILED_FORMAT = "Stock groups not read: {kind}: {reason}"

SYMBOL_SEPARATOR = "/"

_active = ""
_active_group = ""


def active() -> str:
    """The asset class the header strip group last selected."""
    return normalise(_active) if _active else normalise(None)


def set_active(name: Any) -> str:
    """Record ``name`` as the active asset class, clearing ``_active_group`` when the class moves."""
    global _active, _active_group
    key = normalise(name)
    if key != _active:
        _active_group = ""
    _active = key
    return _active


def active_group() -> str:
    """The group of the active class the header layer last selected, empty for none."""
    return _active_group


def set_active_group(name: Any) -> str:
    """Record ``name`` as the active group where ``class_groups`` of the active class holds it."""
    global _active_group
    asked = str(name or "").strip()
    _active_group = asked if asked in class_groups(active()) else ""
    return _active_group


def symbol_base(symbol: Any) -> str:
    """The upper-case asset left of ``SYMBOL_SEPARATOR`` in one market symbol."""
    return str(symbol or "").split(SYMBOL_SEPARATOR)[0].strip().upper()


def in_group(name: Any, group: Any) -> Callable[[Any], bool]:
    """Whether one market symbol files under ``group`` by ``in_groups``; none where ``class_groups`` lacks it."""
    picked = str(group or "")
    if picked not in class_groups(name):
        return lambda _symbol: False
    return in_groups(name, (picked,))


def in_groups(name: Any, groups: Any) -> Callable[[Any], bool]:
    """Whether one market symbol files under one of ``groups`` by ``group_reader``, an empty group meaning none."""
    held = class_groups(name)
    picked = {str(one) for one in groups or () if str(one) in held or not str(one)}
    if not picked:
        return lambda _symbol: False
    from ...trading.sector_groups import group_reader

    reader = group_reader(normalise(name))
    return lambda symbol: reader(symbol) in picked


def held_group(name: Any = None, group: Any = None) -> str:
    """The group a filter of ``name`` applies: ``group`` where given, else ``active_group`` while ``name`` is active."""
    key = normalise(name) if name is not None else active()
    if group is not None:
        return str(group or "")
    return active_group() if key == active() else ""


def rows_in_group(rows: Any, name: Any = None, group: Any = None) -> list:
    """The ``rows`` whose ``symbol`` is ``in_group`` of ``held_group``, every row for no group."""
    key = normalise(name) if name is not None else active()
    picked = held_group(key, group)
    held = list(rows or [])
    if not picked:
        return held
    kept = in_group(key, picked)
    return [one for one in held if isinstance(one, dict) and kept(one.get("symbol"))]


def files_stocks(name: Any) -> bool:
    """True for the Stocks class alone, the one class whose groups ``read_groups`` files."""
    from ...trading.ata_spm import CLASS_STOCKS

    return normalise(name) == CLASS_STOCKS


def groups_unread(name: Any, symbols: Any = ()) -> bool:
    """True where ``files_stocks`` holds and ``filed_rows`` lacks a ``symbols`` base or every row."""
    if not files_stocks(name):
        return False
    from ...trading.stock_groups import filed_rows

    filed = {str(one.symbol).strip().upper() for one in filed_rows()}
    asked = {symbol_base(one) for one in symbols or ()} - {""}
    return not filed or not asked <= filed


def read_groups(name: Any, symbols: Any = ()) -> int:
    """Read the screener's stocks once, else the portfolio's, then ``grouped`` each unfiled ``symbols`` base."""
    if not files_stocks(name):
        return 0
    from ...trading import ata_asset_maps
    from ...trading.stock_groups import filed_rows, grouped

    if not filed_rows() and not ata_asset_maps.screener_listings()[0]:
        ata_asset_maps.portfolio_listings()
    filed = {str(one.symbol).strip().upper() for one in filed_rows()}
    missing = sorted({symbol_base(one) for one in symbols or ()} - filed - {""})
    if missing:
        grouped(
            [
                ata_asset_maps.AssetListing(
                    symbol=one,
                    form=ata_asset_maps.FORM_EQUITY,
                    asset_class=normalise(name),
                )
                for one in missing
            ],
            {},
            ata_asset_maps.SCREENER_TIMEOUT_S,
        )
    return len(filed_rows())


def market_class(
    venue_id: Any, symbol: Any = "", venues: Any = None, symbols: Any = None
) -> str:
    """The asset class one market belongs to, or an empty string for none.

    ``symbol_class`` reads the venue's own recording, then the one class the
    venue serves, and answers an empty string where neither can; ``venues`` and
    ``symbols`` stand in for the two recording reads.
    """
    if not venue_classes(venue_id, venues):
        return ""
    return symbol_class(venue_id, symbol, symbols, venues)


def bot_class(status: Any) -> str:
    """The asset class of the market one bot status trades, the class the bot
    published under ``asset_class`` answering first.

    ``BotContainer._asset_class`` resolved that class, and a status carrying
    none is narrowed by ``market_class`` from its venue and symbol.
    """
    held = status if isinstance(status, dict) else {}
    declared = str(held.get("asset_class") or "").strip()
    if declared:
        return normalise(declared)
    venue = held.get("exchange") or held.get("exchange_id") or ""
    return market_class(venue, held.get("symbol", ""))


def bots_of_class(
    statuses: Any, name: Optional[Any] = None, group: Optional[Any] = None
) -> list:
    """Every bot status whose market belongs to one asset class, narrowed by ``rows_in_group``."""
    key = normalise(name) if name is not None else active()
    kept = [one for one in (statuses or []) if bot_class(one) == key]
    return rows_in_group(kept, key, group)


def venues_of_class(venue_ids: Iterable, name: Optional[Any] = None) -> list:
    """Every venue id in ``venue_ids`` that serves one asset class, sorted.

    ``venue_classes`` answers every sector one venue could serve, and a venue
    serving several is answered under each of them.
    """
    key = normalise(name) if name is not None else active()
    return sorted(one for one in (venue_ids or ()) if key in venue_classes(one))


def trades_by_class(rows: Any, answered: Optional[dict] = None) -> dict:
    """Every trade row filed under the class ``market_class`` answers for its
    ``exchange`` and ``symbol``, each list in the order given.

    ``market_class`` answers each distinct venue and symbol pair once from one
    read of the recording, and ``answered`` carries those answers across calls.
    """
    if answered is None:
        answered = {}
    venues: Optional[dict] = None
    symbols: dict = {}
    filed: dict = {}
    for row in rows or []:
        held = row if isinstance(row, dict) else {}
        venue = str(held.get("exchange") or held.get("exchange_id") or "")
        pair = (venue, str(held.get("symbol", "") or ""))
        if pair not in answered:
            if venues is None:
                venues = recorded_venue_classes()
            if venue not in symbols:
                symbols[venue] = recorded_symbol_classes(venue)
            answered[pair] = market_class(venue, pair[1], venues, symbols[venue])
        filed.setdefault(answered[pair], []).append(row)
    return filed


def empty_note(tab: Any, name: Optional[Any] = None) -> str:
    """The sentence naming what one tab holds none of for an asset class.

    ``ClassFilterTabMixin._draw_class_notes`` seats it on that tab, and a tab
    outside ``TAB_SUBJECTS`` answers an empty string.
    """
    key = normalise(name) if name is not None else active()
    subject = TAB_SUBJECTS.get(str(tab))
    if not subject:
        return ""
    group = held_group(key)
    if group:
        return EMPTY_GROUP_NOTE.format(
            subject=subject, name=display_name(key), group=group
        )
    return EMPTY_NOTE.format(subject=subject, name=display_name(key))
