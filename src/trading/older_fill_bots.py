"""``write_once`` writes a piece line naming the bot behind each stored order its gate and profit and loss rows tie."""

from __future__ import annotations

import logging
import math
import time
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from ..core.io_utils import atomic_write_json
from ..core.log_paths import gate_log_files, pnl_day_files
from ..exchange.history_store import (
    ANY_BOT,
    BOT_KEY,
    NAMED_FROM_KEY,
    HistoryStore,
    finite,
    order_bot,
    order_key,
)
from .gate_row_facts import (
    BOOKING_SPAN_S,
    FIRE_MARK,
    TICK_EXIT_KEY,
    bot_of,
    marked_rows,
    moment_s,
)

logger = logging.getLogger("acervator.trading.older_fill_bots")

#: The file under the History store folder whose presence marks the write done.
DONE_FILE = "older_fill_bots.json"

#: The record kinds a written piece's ``NAMED_FROM_KEY`` names, joined by ``KIND_JOIN``.
GATE_ROW_RECORD = "gate_row"
PNL_RECORD = "pnl"
KIND_JOIN = "+"

#: The bytes every profit and loss row holds.
PNL_MARK = b'"category":"pnl"'

#: Each profit and loss ``kind``: the side its order took, and the ``data`` field holding its units.
PNL_KINDS = {"SCRUM": ("SELL", "units"), "FOLD": ("BUY", "units_rebought")}

#: The share by which a profit and loss row's units and its order's units may differ.
UNITS_REL_TOL = 1e-9


@dataclass(frozen=True)
class BotRecord:
    """One row naming a bot at a fill: kind, bot, exchange, market, side, moment, and units or None."""

    kind: str
    bot_id: str
    exchange: str
    symbol: str
    side: str
    at_s: float
    units: Optional[float]


@dataclass(frozen=True)
class StoredOrder:
    """One stored venue order: its market, venue order id, side, fills oldest first, and whether a piece names it."""

    exchange: str
    symbol: str
    order_id: str
    side: str
    fills: tuple
    named: bool

    @property
    def first_s(self) -> float:
        """The time of the order's first fill."""
        return float(self.fills[0]["timestamp"])

    @property
    def last_s(self) -> float:
        """The time of the order's last fill."""
        return float(self.fills[-1]["timestamp"])

    @property
    def units(self) -> float:
        """The units the order's fills hold."""
        return math.fsum(float(one["amount"]) for one in self.fills)


@dataclass(frozen=True)
class OrderBucket:
    """The ``StoredOrder`` indexes of one market and side by first fill, their ``starts``, and the longest order's span."""

    starts: tuple
    held: tuple
    longest_s: float


def gate_records(trade_dir: Path) -> list:
    """Each gate row written at a fill in ``gate_log_files``, the archived set among them, as a ``BotRecord``."""
    found: list = []
    for path in gate_log_files(trade_dir):
        for row in marked_rows(path, FIRE_MARK):
            data = row.get("data")
            at = moment_s(row.get("timestamp"))
            if not isinstance(data, dict) or at is None or TICK_EXIT_KEY in data:
                continue
            exchange, bot_id = bot_of(row)
            found.append(
                BotRecord(
                    GATE_ROW_RECORD,
                    bot_id,
                    exchange,
                    str(data.get("symbol") or ""),
                    str(data.get("side") or ""),
                    at,
                    None,
                )
            )
    return found


def pnl_records(trade_dir: Path) -> list:
    """Each ``PNL_KINDS`` row in ``pnl_day_files`` holding positive units, as a ``BotRecord``."""
    found: list = []
    for path in pnl_day_files(trade_dir):
        for row in marked_rows(path, PNL_MARK):
            data = row.get("data")
            at = moment_s(row.get("timestamp"))
            kind = (
                PNL_KINDS.get(str(data.get("kind") or ""))
                if isinstance(data, dict)
                else None
            )
            if kind is None or at is None:
                continue
            units = finite(data.get(kind[1]))
            if units is None or units <= 0:
                continue
            exchange, bot_id = bot_of(row)
            found.append(
                BotRecord(
                    PNL_RECORD,
                    bot_id,
                    exchange,
                    str(data.get("symbol") or ""),
                    kind[0],
                    at,
                    units,
                )
            )
    return found


def stored_orders(store: HistoryStore) -> list:
    """Each stored market's fills joined by ``order_key`` into ``StoredOrder`` values; a side mix leaves the side empty."""
    found: list = []
    for exchange, symbol in store.markets():
        named = {order_key(one) for one in store.market_pieces(exchange, symbol)}
        grouped: dict = {}
        for fill in store.market_fills(exchange, symbol):
            grouped.setdefault(order_key(fill), []).append(fill)
        for key, fills in grouped.items():
            fills.sort(key=lambda one: (one["timestamp"], one["id"]))
            sides = {one["side"] for one in fills}
            found.append(
                StoredOrder(
                    exchange,
                    symbol,
                    str(fills[0]["order_id"]),
                    sides.pop() if len(sides) == 1 else "",
                    tuple(fills),
                    key in named,
                )
            )
    return found


def meets(record: BotRecord, order: StoredOrder) -> bool:
    """True where ``record`` and ``order`` share market, side, moment within ``BOOKING_SPAN_S``, and units the record holds."""
    if (record.symbol, record.side) != (order.symbol, order.side):
        return False
    if record.exchange and record.exchange != order.exchange:
        return False
    if (
        not order.first_s - BOOKING_SPAN_S
        <= record.at_s
        <= order.last_s + BOOKING_SPAN_S
    ):
        return False
    return record.units is None or math.isclose(
        record.units, order.units, rel_tol=UNITS_REL_TOL
    )


def order_buckets(orders: list) -> dict:
    """An ``OrderBucket`` of ``orders`` for each market and side."""
    grouped: dict = {}
    for at, order in enumerate(orders):
        grouped.setdefault((order.symbol, order.side), []).append(at)
    buckets: dict = {}
    for key, held in grouped.items():
        held.sort(key=lambda at: orders[at].first_s)
        buckets[key] = OrderBucket(
            tuple(orders[at].first_s for at in held),
            tuple(held),
            max(orders[at].last_s - orders[at].first_s for at in held),
        )
    return buckets


def matched(record: BotRecord, orders: list, buckets: dict) -> list:
    """The index in ``orders`` of each order that ``record`` ``meets``."""
    bucket = buckets.get((record.symbol, record.side))
    if bucket is None:
        return []
    low = bisect_left(bucket.starts, record.at_s - BOOKING_SPAN_S - bucket.longest_s)
    high = bisect_right(bucket.starts, record.at_s + BOOKING_SPAN_S)
    return [at for at in bucket.held[low:high] if meets(record, orders[at])]


def tied_bots(records: list, orders: list) -> dict:
    """Each bot and record kind tying an order, by its ``orders`` index, from each record that ``meets`` exactly one."""
    buckets = order_buckets(orders)
    tied: dict = {}
    for record in records:
        if not (record.bot_id and record.symbol and record.side):
            continue
        found = matched(record, orders, buckets)
        if len(found) == 1:
            tied.setdefault(found[0], set()).add((record.bot_id, record.kind))
    return tied


def fee_usd(fill: dict, symbol: str) -> float:
    """``fill``'s fee in dollars: as held in the quote currency, at its price in the base, else zero."""
    base, _slash, quote = symbol.upper().partition("/")
    currency = str(fill["fee_currency"]).upper()
    if currency == quote:
        return float(fill["fee"])
    if currency == base:
        return float(fill["fee"]) * float(fill["price"])
    return 0.0


def named_pieces(order: StoredOrder, bot_id: str, kinds: str) -> list:
    """One piece for each fill of ``order``, naming ``bot_id``, the record ``kinds``, and the units filled by then."""
    rows: list = []
    filled = 0.0
    for fill in order.fills:
        filled += float(fill["amount"])
        rows.append(
            {
                "bot_id": bot_id,
                "order_id": order.order_id,
                "exchange": order.exchange,
                "symbol": order.symbol,
                "side": order.side,
                "amount": float(fill["amount"]),
                "price": float(fill["price"]),
                "fee_usd": fee_usd(fill, order.symbol),
                "filled": filled,
                "timestamp": float(fill["timestamp"]),
                NAMED_FROM_KEY: kinds,
            }
        )
    return rows


def unnamed_orders(store: HistoryStore) -> tuple[int, int]:
    """The orders no piece names in ``store``: those ``order_bot`` gives no bot, then those it gives their market's bot."""
    no_bot: set = set()
    market_bot: set = set()
    for exchange, symbol in store.markets():
        for row in store.market_history(exchange, symbol, 0.0):
            if row[BOT_KEY]:
                continue
            (market_bot if order_bot(row, ANY_BOT) else no_bot).add(order_key(row))
    return len(no_bot), len(market_bot)


def write_once(store: HistoryStore, trade_dir: Path) -> Optional[dict]:
    """Append ``named_pieces`` for each unnamed order one bot alone ties, unless ``DONE_FILE`` exists; answers counts, None where skipped."""
    root = Path(store.root)
    done = root / DONE_FILE
    if not root.is_dir() or done.exists():
        return None
    records = gate_records(trade_dir) + pnl_records(trade_dir)
    orders = stored_orders(store)
    tied = tied_bots(records, orders)
    pieces: dict = {}
    named = two_bots = 0
    for at, held in tied.items():
        order = orders[at]
        if order.named or not order.order_id:
            continue
        bots = {bot for bot, _kind in held}
        if len(bots) != 1:
            two_bots += 1
            continue
        kinds = KIND_JOIN.join(sorted({kind for _bot, kind in held}))
        pieces.setdefault((order.exchange, order.symbol), []).extend(
            named_pieces(order, bots.pop(), kinds)
        )
        named += 1
    fills = markets = 0
    landed = True
    for (exchange, symbol), rows in pieces.items():
        added = store.add_named_pieces(exchange, symbol, rows)
        landed = landed and added == len(rows)
        fills += added
        markets += int(added > 0)
    unnamed_no_bot, unnamed_market_bot = unnamed_orders(store)
    counts = {
        "written_s": time.time(),
        "records": len(records),
        "orders": named,
        "fills": fills,
        "markets": markets,
        "two_bots": two_bots,
        "unnamed": unnamed_no_bot + unnamed_market_bot,
        "unnamed_no_bot": unnamed_no_bot,
        "unnamed_market_bot": unnamed_market_bot,
    }
    if not landed:
        logger.warning(
            "Older fill bots: a market file refused its lines; the next launch writes again"
        )
        return counts
    try:
        atomic_write_json(done, counts)
    except OSError as exc:
        logger.warning("Older fill bots: %s was not written (%s)", DONE_FILE, exc)
    return counts


def counts_line(counts: dict) -> str:
    """The launch log line naming what ``write_once`` wrote."""
    return (
        f"History store: the bot behind {counts['fills']} older fill(s) of "
        f"{counts['orders']} order(s) written into {counts['markets']} market "
        f"file(s), from {counts['records']} gate and profit and loss row(s); "
        f"{counts['unnamed']} order(s) stay unnamed, {counts['two_bots']} of them "
        f"tied to two bots: History reads {counts['unnamed_no_bot']} of them as no "
        f"bot's and {counts['unnamed_market_bot']} as their market's bot's; this "
        f"write runs once"
    )


__all__ = [
    "DONE_FILE",
    "GATE_ROW_RECORD",
    "KIND_JOIN",
    "PNL_KINDS",
    "PNL_RECORD",
    "UNITS_REL_TOL",
    "BotRecord",
    "OrderBucket",
    "StoredOrder",
    "counts_line",
    "fee_usd",
    "gate_records",
    "matched",
    "meets",
    "named_pieces",
    "order_buckets",
    "pnl_records",
    "stored_orders",
    "tied_bots",
    "unnamed_orders",
    "write_once",
]
