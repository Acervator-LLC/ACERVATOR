"""The market record: every market each stored venue offers, with its order rules and sector, and each venue's write time.

``record_venue`` writes one venue's part from ``market_record.VenueRead`` and
Robinhood and broker connectors' market reads. ``recorded_rules`` answers a
``MarketRules`` from it with no venue call for the Simulator's back test and
Paper Trader, and both builds' +Bot lists read it.
"""

from __future__ import annotations

import json
import logging
import math
import os
import threading
from src.simulator.clone.bubble import clock_time as time
from pathlib import Path
from typing import Any, Iterable, Optional

from .base import MarketRules
from src.simulator.clone.bubble import simulator_home

logger = logging.getLogger(__name__)

STORE_NAME = "market_rules.json"

#: The key each venue's write time sits under, beside the venue ids; no venue id carries ``@``.
WRITTEN_KEY = "@written"

#: The numeric rules ``MarketRules`` carries, each recorded under its own name.
RULE_FIELDS = (
    "min_amount",
    "min_cost",
    "amount_increment",
    "price_increment",
    "quote_increment",
    "contract_size",
    "expiry_ms",
    "leverage_max",
)

#: The text rules ``MarketRules`` carries, each recorded under its own name. A row
#: recorded before one holds no such key and answers None.
TEXT_RULE_FIELDS = ("order_types", "session", "clearing_venue")

#: The mark rules ``MarketRules`` carries, each recorded as the venue's own
#: bool. A row recorded before one holds no such key, which ``rule_flag``
#: answers None for and no sizing path reads as a refusal.
FLAG_RULE_FIELDS = ("view_only",)

#: The permission rules ``MarketRules`` carries, each recorded as a sorted list
#: of size-shape names. A row recorded before one holds no such key, which
#: ``recorded_shapes`` answers None for and no sizing path reads as a refusal.
SHAPE_RULE_FIELDS = ("buy_size_shapes", "sell_size_shapes")

#: The tiered price rules ``MarketRules`` carries, each recorded as ``[below price, step]`` pairs.
TIER_RULE_FIELDS = ("price_tiers",)

#: The asset class a row records beside its rules, so one venue's recording can
#: be read one class at a time. A row recorded before it holds no such key and
#: ``recorded_classes`` answers an empty class for it.
CLASS_FIELD = "asset_class"

#: The paged product list a row was read from, and the venue's own product id on it.
PRODUCT_LIST_FIELD = "product_list"
PRODUCT_ID_FIELD = "product_id"


#: What divides the base from the quote in a recorded market symbol.
SYMBOL_SEPARATOR = "/"

#: What divides the quote currency from the settle leg a contract symbol carries.
SETTLE_SEPARATOR = ":"

#: What divides the settle leg from the expiry date a dated contract carries.
EXPIRY_SEPARATOR = "-"

#: Each record file's last parse, keyed by its path, with the write time and size it was read at.
_PARSED: dict[str, tuple[tuple[int, int], dict]] = {}

#: Held around each record file read and rewrite, so ``os.replace`` never meets an open reader.
_FILE_LOCK = threading.RLock()


def store_path() -> Path:
    """``STORE_NAME`` under the runtime home, resolved on every call and never
    held at import."""
    return simulator_home() / ".acervator" / STORE_NAME


def base_currency(symbol: Any) -> str:
    """The asset leg of a recorded market symbol, and empty for a symbol
    carrying no ``SYMBOL_SEPARATOR``.

    A spot pair is recorded as ``BASE/QUOTE``, a perpetual as
    ``BASE/QUOTE:SETTLE`` and a dated contract as ``BASE/QUOTE:SETTLE-YYMMDD``,
    and ``base_currency`` answers the same name for all three.
    ``ccxt_connector.redemption_sector`` reads this leg and ``quote_currency``
    together, so a recorded row's sector can be checked from its symbol alone.
    """
    held = str(symbol or "")
    if SYMBOL_SEPARATOR not in held:
        return ""
    return held.partition(SYMBOL_SEPARATOR)[0]


def quote_currency(symbol: Any) -> str:
    """The money leg of a recorded market symbol, with the ``SETTLE_SEPARATOR``
    leg and the ``EXPIRY_SEPARATOR`` date stripped, and empty for a symbol
    carrying no ``SYMBOL_SEPARATOR``.

    A spot pair is recorded as ``BASE/QUOTE``, a perpetual as
    ``BASE/QUOTE:SETTLE`` and a dated contract as ``BASE/QUOTE:SETTLE-YYMMDD``,
    and ``quote_currency`` answers the same name for all three.
    """
    rest = str(symbol or "").partition(SYMBOL_SEPARATOR)[2]
    held = rest.partition(SETTLE_SEPARATOR)[0]
    return held.partition(EXPIRY_SEPARATOR)[0]


def settle_currency(symbol: Any) -> str:
    """The ``SETTLE_SEPARATOR`` leg of a recorded contract symbol with its
    ``EXPIRY_SEPARATOR`` date stripped, and empty for a spot pair."""
    rest = str(symbol or "").partition(SYMBOL_SEPARATOR)[2]
    held = rest.partition(SETTLE_SEPARATOR)[2]
    return held.partition(EXPIRY_SEPARATOR)[0]


def is_contract(symbol: Any) -> bool:
    """True while a recorded market symbol carries a ``SETTLE_SEPARATOR`` leg,
    which a perpetual and a dated contract both do and a spot pair does not."""
    rest = str(symbol or "").partition(SYMBOL_SEPARATOR)[2]
    return SETTLE_SEPARATOR in rest


def rule_value(value: Any) -> Optional[float]:
    """``value`` as a float when it is a finite int or float, else None."""
    if type(value) not in (int, float):
        return None
    parsed = float(value)
    return parsed if math.isfinite(parsed) else None


def rule_text(value: Any) -> Optional[str]:
    """``value`` as a string when it is a non-empty string, else None."""
    if type(value) is not str:
        return None
    return value or None


def rule_flag(value: Any) -> Optional[bool]:
    """``value`` as a bool when it is one, else None.

    A bool is not a number, so ``rule_value`` reads one as None and a mark
    needs its own reader to survive the recording.
    """
    return value if type(value) is bool else None


def rule_shapes(value: Any) -> Optional[list]:
    """``value`` as a sorted list of shape names when it is a set, else None.

    An empty set answers an empty list, which a venue permitting no shape is
    recorded as and ``recorded_shapes`` reads back as an empty frozenset.
    """
    if not isinstance(value, (frozenset, set)):
        return None
    return sorted(str(one) for one in value)


def recorded_shapes(value: Any) -> Optional[frozenset]:
    """``value`` as a frozenset of shape names when it is a list, else None.

    None is the absent permission set a row recorded before ``SHAPE_RULE_FIELDS``
    carries, which is not a venue permitting nothing.
    """
    if not isinstance(value, list):
        return None
    return frozenset(str(one) for one in value)


def rule_tiers(value: Any) -> Optional[list]:
    """``value`` as ``[below price, step]`` pairs of positive finite numbers, else None."""
    if not isinstance(value, (list, tuple)):
        return None
    pairs = [
        [rule_value(one[0]), rule_value(one[1])]
        for one in value
        if isinstance(one, (list, tuple)) and len(one) == 2
    ]
    if not pairs or len(pairs) != len(value):
        return None
    if any(number is None or number <= 0.0 for pair in pairs for number in pair):
        return None
    return pairs


def recorded_tiers(value: Any) -> Optional[tuple]:
    """``rule_tiers`` of a recorded ``value`` as a tuple of ``(below price, step)`` pairs, else None."""
    pairs = rule_tiers(value)
    return None if pairs is None else tuple((below, step) for below, step in pairs)


def rules_row(rules: Any) -> dict[str, Any]:
    """``rules`` as one row, each unpublished rule None."""
    row: dict[str, Any] = {
        name: rule_value(getattr(rules, name, None)) for name in RULE_FIELDS
    }
    for name in TEXT_RULE_FIELDS:
        row[name] = rule_text(getattr(rules, name, None))
    for name in FLAG_RULE_FIELDS:
        row[name] = rule_flag(getattr(rules, name, None))
    for name in SHAPE_RULE_FIELDS:
        row[name] = rule_shapes(getattr(rules, name, None))
    for name in TIER_RULE_FIELDS:
        row[name] = rule_tiers(getattr(rules, name, None))
    return row


def stored_document(path: Optional[Path] = None) -> dict:
    """The whole record file as stored, ``WRITTEN_KEY`` included, parsed afresh,
    empty when the file is absent or holds no mapping."""
    target = path or store_path()
    try:
        with _FILE_LOCK:
            text = target.read_text(encoding="utf-8")
        body = json.loads(text)
    except (OSError, ValueError):
        return {}
    return body if isinstance(body, dict) else {}


def load_document(path: Optional[Path] = None) -> dict:
    """The record's venue to market rows without ``WRITTEN_KEY``, empty for an
    absent or unreadable file, reparsed when its ``stamp`` moves."""
    target = path or store_path()
    try:
        held = target.stat()
    except OSError:
        return {}
    stamp = (held.st_mtime_ns, held.st_size)
    parsed = _PARSED.get(str(target))
    if parsed is not None and parsed[0] == stamp:
        return parsed[1]
    body = {
        venue: rows
        for venue, rows in stored_document(target).items()
        if venue != WRITTEN_KEY
    }
    _PARSED[str(target)] = (stamp, body)
    return body


def venue_written_times(path: Optional[Path] = None) -> dict[str, float]:
    """Every venue's write time in epoch seconds, as ``record_venue`` stamped it,
    leaving out a venue written before the stamp existed."""
    held = stored_document(path).get(WRITTEN_KEY)
    if not isinstance(held, dict):
        return {}
    return {
        str(venue): float(seconds)
        for venue, seconds in held.items()
        if rule_value(seconds) is not None
    }


def record_venue(
    venue: str,
    markets: Iterable[Any],
    path: Optional[Path] = None,
    classes: Optional[dict] = None,
    complete: bool = True,
    product_ids: Optional[dict] = None,
) -> int:
    """Write each ``AssetInfo`` of ``markets`` under ``venue`` with its
    ``classes`` sector, ``product_ids`` list and id, and the write time, keep
    the other venues' parts, and answer the rows the part holds.

    Where ``complete`` is False every earlier row ``markets`` lacks stays, and
    an empty ``markets`` writes nothing.
    """
    name = str(venue or "")
    if not name:
        return 0
    target = path or store_path()
    held_classes = dict(classes or {})
    held_ids = dict(product_ids or {})
    rows: dict[str, dict] = {}
    for market in markets:
        symbol = str(getattr(market, "symbol", "") or "")
        if not symbol:
            continue
        rows[symbol] = rules_row(getattr(market, "rules", None))
        asset_class = str(held_classes.get(symbol, "") or "")
        if asset_class and CLASS_KEY_SEPARATOR not in symbol:
            rows[symbol][CLASS_FIELD] = asset_class
        if symbol in held_ids:
            listing, product_id = held_ids[symbol]
            rows[symbol][PRODUCT_LIST_FIELD] = str(listing)
            rows[symbol][PRODUCT_ID_FIELD] = str(product_id)
    if not rows:
        logger.warning(
            "read no market for %s, so its recorded market rule rows stand", name
        )
        return 0
    with _FILE_LOCK:
        document = stored_document(target)
        standing = document.get(name)
        for symbol, row in (standing if isinstance(standing, dict) else {}).items():
            if not complete and symbol not in rows and isinstance(row, dict):
                rows[symbol] = row
        document[name] = rows
        written = document.get(WRITTEN_KEY)
        document[WRITTEN_KEY] = {
            **(written if isinstance(written, dict) else {}),
            name: time.time(),
        }
        target.parent.mkdir(parents=True, exist_ok=True)
        scratch = target.with_name(target.name + ".writing")
        with open(scratch, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(document, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(scratch, target)
    logger.info("recorded %d market rule rows for %s", len(rows), name)
    return len(rows)


#: What joins a symbol another class already holds to the class of its second row, in that row's key.
CLASS_KEY_SEPARATOR = "|"


def row_key(symbol: Any, asset_class: Any) -> str:
    """The key ``symbol``'s ``asset_class`` row sits under where the plain ``symbol`` key holds another class."""
    named = str(asset_class or "").strip().lower()
    return f"{symbol}{CLASS_KEY_SEPARATOR}{named}"


def key_symbol(key: Any) -> str:
    """The market symbol one row key names, with ``CLASS_KEY_SEPARATOR`` and the class after it cut off."""
    return str(key or "").partition(CLASS_KEY_SEPARATOR)[0]


def recorded_rules(
    venue: str, symbol: str, asset_class: str = "", path: Optional[Path] = None
) -> MarketRules:
    """The ``MarketRules`` recorded for ``symbol`` on ``venue``, its ``row_key`` row of ``asset_class`` first, ``read`` False with no row.

    Every rule field ``rules_row`` writes is read back here, so none goes unread.
    """
    rows = load_document(path).get(str(venue or "")) or {}
    row = rows.get(row_key(symbol, asset_class)) if asset_class else None
    if not isinstance(row, dict):
        row = rows.get(str(symbol or ""))
    if not isinstance(row, dict):
        return MarketRules(read=False)
    return MarketRules(
        min_amount=rule_value(row.get("min_amount")),
        min_cost=rule_value(row.get("min_cost")),
        amount_increment=rule_value(row.get("amount_increment")),
        price_increment=rule_value(row.get("price_increment")),
        price_tiers=recorded_tiers(row.get("price_tiers")),
        quote_increment=rule_value(row.get("quote_increment")),
        contract_size=rule_value(row.get("contract_size")),
        expiry_ms=rule_value(row.get("expiry_ms")),
        leverage_max=rule_value(row.get("leverage_max")),
        order_types=rule_text(row.get("order_types")),
        session=rule_text(row.get("session")),
        clearing_venue=rule_text(row.get("clearing_venue")),
        view_only=rule_flag(row.get("view_only")),
        buy_size_shapes=recorded_shapes(row.get("buy_size_shapes")),
        sell_size_shapes=recorded_shapes(row.get("sell_size_shapes")),
        read=True,
    )


def recorded_classes(venue: str, path: Optional[Path] = None) -> dict[str, str]:
    """Every symbol recorded for ``venue`` mapped to its plain row's ``CLASS_FIELD``, leaving out each ``row_key`` row.

    A row recorded before the field answers an empty class.
    """
    rows = load_document(path).get(str(venue or "")) or {}
    if not isinstance(rows, dict):
        return {}
    return {
        str(symbol): str((row or {}).get(CLASS_FIELD, "") or "")
        for symbol, row in rows.items()
        if isinstance(row, dict) and CLASS_KEY_SEPARATOR not in str(symbol)
    }


def recorded_class(
    venue: str, symbol: str, declared: str = "", path: Optional[Path] = None
) -> str:
    """``declared`` where ``venue`` holds its ``row_key`` row for ``symbol``, else the plain row's class, else empty."""
    rows = load_document(path).get(str(venue or "")) or {}
    if declared and isinstance(rows.get(row_key(symbol, declared)), dict):
        return str(declared).strip().lower()
    row = rows.get(str(symbol or ""))
    return str(row.get(CLASS_FIELD, "") or "") if isinstance(row, dict) else ""


def class_rows(
    venue: str, asset_class: str = "", path: Optional[Path] = None
) -> dict[str, dict]:
    """``venue``'s rows by symbol, each ``row_key`` row of ``asset_class``, given its ``CLASS_FIELD``, standing in for the plain row."""
    rows = load_document(path).get(str(venue or "")) or {}
    found: dict[str, dict] = {}
    named = str(asset_class or "").strip().lower()
    for key, row in rows.items():
        symbol, _, held = str(key).partition(CLASS_KEY_SEPARATOR)
        if not isinstance(row, dict):
            continue
        if not held and symbol not in found:
            found[symbol] = row
        elif held and held == named:
            found[symbol] = {**row, CLASS_FIELD: held}
    return found


def recorded_product_ids(
    venue: str, path: Optional[Path] = None
) -> dict[str, list[str]]:
    """Each ``PRODUCT_LIST_FIELD`` list ``venue``'s rows name, mapped to the ``PRODUCT_ID_FIELD`` ids its rows carry."""
    rows = load_document(path).get(str(venue or "")) or {}
    found: dict[str, list[str]] = {}
    for row in rows.values() if isinstance(rows, dict) else ():
        if not isinstance(row, dict):
            continue
        listing = str(row.get(PRODUCT_LIST_FIELD) or "")
        product_id = str(row.get(PRODUCT_ID_FIELD) or "")
        if listing and product_id:
            found.setdefault(listing, []).append(product_id)
    return found


__all__ = [
    "CLASS_FIELD",
    "CLASS_KEY_SEPARATOR",
    "EXPIRY_SEPARATOR",
    "FLAG_RULE_FIELDS",
    "PRODUCT_ID_FIELD",
    "PRODUCT_LIST_FIELD",
    "RULE_FIELDS",
    "SETTLE_SEPARATOR",
    "SHAPE_RULE_FIELDS",
    "STORE_NAME",
    "SYMBOL_SEPARATOR",
    "TEXT_RULE_FIELDS",
    "TIER_RULE_FIELDS",
    "WRITTEN_KEY",
    "base_currency",
    "class_rows",
    "is_contract",
    "key_symbol",
    "load_document",
    "quote_currency",
    "record_venue",
    "recorded_class",
    "recorded_classes",
    "recorded_product_ids",
    "recorded_rules",
    "recorded_shapes",
    "recorded_tiers",
    "rule_flag",
    "rule_shapes",
    "rule_text",
    "rule_tiers",
    "row_key",
    "rule_value",
    "rules_row",
    "store_path",
    "stored_document",
    "venue_written_times",
]
