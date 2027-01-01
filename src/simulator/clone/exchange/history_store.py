"""The stored trade record: every venue fill the platform reads and every piece a bot books, one file per market.

``HistoryStore`` appends each record to its market's file under ``get_history_store_dir`` and keeps the
spans a venue answered whole in a ``READS_SUFFIX`` file beside it. ``market_rows`` joins a market's venue
fills with the units each piece adds past them, and ``fill_count`` is the one count of those rows as fills.
"""

from __future__ import annotations

import json
import logging
import math
import os
import threading
from src.simulator.clone.bubble import clock_time as time
from dataclasses import dataclass, field
from datetime import timezone
from src.simulator.clone.bubble import ClockDatetime as datetime
from pathlib import Path
from typing import Any, Iterable, Optional

from ..core.io_utils import atomic_write_bytes, atomic_write_json
from ..core.log_paths import get_history_store_dir, path_segment
from src.simulator.clone.bubble import run_stamped, run_seen

logger = logging.getLogger("acervator.exchange.history_store")

#: Seconds before a market's last whole read that ``HistoryStore.read_from`` starts the next read.
SETTLE_LAG_S = 7 * 24 * 3600.0

#: Units under which a fill or a piece adds nothing.
DUST_UNITS = 1e-12

#: The ``kind`` of a venue fill line and of a booked piece line.
FILL_KIND = "fill"
PIECE_KIND = "piece"

#: The suffixes of a market's records file, its whole-read file, and the file its unreadable lines move to.
RECORDS_SUFFIX = ".jsonl"
READS_SUFFIX = ".reads.json"
DAMAGED_SUFFIX = ".damaged"

#: The two sides a stored record carries.
SIDES = ("BUY", "SELL")

#: The row keys ``market_rows`` adds: an order no bot made, a row a piece adds, and the bot that booked the order.
NO_BOT_KEY = "no_bot"
PIECE_KEY = "piece"
BOT_KEY = "bot_id"

#: The ``get_status`` stats keys a bot's stored counts ride on.
ORDERS_KEY = "total_trades"
FILLS_KEY = "total_fills"
COMPLETE_KEY = "trade_count_complete"

#: The mark ``figure_text`` adds while a market it counts has had no whole read since launch.
COUNTING_MARK = "+"

#: The words every caption over a ``figure_text`` figure names it by: trades, then fills.
TRADES_FILLS_WORDS = "Trades / Fills"

#: The fields a fill line and a piece line hold, beside ``kind``.
FILL_FIELDS = (
    "id",
    "order_id",
    "exchange",
    "symbol",
    "side",
    "amount",
    "price",
    "fee",
    "fee_currency",
    "timestamp",
)
PIECE_FIELDS = (
    "bot_id",
    "order_id",
    "exchange",
    "symbol",
    "side",
    "amount",
    "price",
    "fee_usd",
    "filled",
    "timestamp",
)

#: The piece line key naming which records tied a written piece to its bot; a booked piece holds none.
NAMED_FROM_KEY = "named_from"

#: The piece line key holding the facts of the tick that placed the piece's order.
FACTS_KEY = "facts"

#: The ``FACTS_KEY`` keys naming where the facts came from, when they were read, the build and the settings.
SOURCE_KEY = "source"
READ_AT_KEY = "read_at"
BUILD_KEY = "build"
SETTINGS_KEY = "settings"

#: The ``SOURCE_KEY`` values: read when the venue answered the order, or copied from the booking's gate row.
PLACEMENT_SOURCE = "placement"
GATE_ROW_SOURCE = "gate_row"

#: The gate row fields a piece's facts hold under the gate row's own names.
GATE_ROW_FACT_FIELDS = (
    "asset_class",
    "scrum_armed",
    "fold_armed",
    "scrum_blockers",
    "fold_blockers",
    "scrum_fixture",
    "fold_fixture",
    "indicators",
    "tranche_snapshot",
    "compounding_snapshot",
    "slippage_guard",
    "evaluated_at_tick",
)

#: The saved state keys a piece's facts hold: the open tranches and the wire credits.
SAVED_STATE_FACT_KEYS = (
    "fold_tranches",
    "stack_tranches",
    "pending_wire_credits",
    "pending_wire_ledger",
)

#: The ``FACTS_KEY`` key holding the voting panel ``voting.log`` keeps at a fire, read when the order is sent.
VOTING_PANEL_KEY = "voting_panel"

#: The ``GATE_ROW_FACT_FIELDS`` a History row's Gates cell reads.
GATE_READING_FIELDS = ("scrum_armed", "fold_armed", "scrum_blockers", "fold_blockers")

#: The row keys ``market_rows`` adds: the gate and voting ``history_readings`` of the order's record, else "".
GATE_READING_KEY = "gate_reading"
VOTING_READING_KEY = "voting_reading"

#: The row key ``fill_count`` reads each row's Unix seconds from.
TIMESTAMP_KEY = "timestamp"


def plain_facts(facts: Any) -> Optional[dict]:
    """``facts`` as plain JSON values, None where it is no map or JSON cannot hold it."""
    if not isinstance(facts, dict):
        return None
    try:
        held = json.loads(json.dumps(facts, default=str))
    except (TypeError, ValueError, RecursionError):
        return None
    return held if isinstance(held, dict) else None


def reading_text(fields: dict, read_at: Optional[float]) -> str:
    """``fields`` with ``read_at`` under ``READ_AT_KEY``, as compact sorted JSON text."""
    held = {**fields, READ_AT_KEY: read_at}
    return json.dumps(held, sort_keys=True, separators=(",", ":"), default=str)


def history_readings(facts: Any) -> tuple[str, str]:
    """The ``GATE_READING_FIELDS`` and the ``VOTING_PANEL_KEY`` panel ``facts`` holds, as ``reading_text``; "" for one absent."""
    held = facts if isinstance(facts, dict) else {}
    read_at = finite(held.get(READ_AT_KEY))
    gate = ""
    if all(name in held for name in GATE_READING_FIELDS):
        gate = reading_text({name: held[name] for name in GATE_READING_FIELDS}, read_at)
    panel = held.get(VOTING_PANEL_KEY)
    voting = (
        reading_text({VOTING_PANEL_KEY: panel}, read_at)
        if isinstance(panel, dict)
        else ""
    )
    return gate, voting


def unread_units(units: float, filled: float, held: float) -> float:
    """The part of a ``units`` piece, ending at ``filled`` units of its order, past the ``held`` units a reading already counts."""
    return max(0.0, min(float(units), float(filled) - float(held)))


def finite(value: Any) -> Optional[float]:
    """``value`` as a finite float, else None; a bool answers None."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def year_start_s(at_s: float) -> float:
    """Unix seconds at 00:00 UTC on 1 January of the year holding ``at_s``."""
    year = datetime.fromtimestamp(at_s, tz=timezone.utc).year
    return datetime(year, 1, 1, tzinfo=timezone.utc).timestamp()


def fill_count(
    rows: Iterable[dict], start_s: Optional[float] = None, end_s: float = math.inf
) -> int:
    """How many ``market_rows`` rows of ``rows`` fall from ``start_s``, else ``year_start_s`` of now, to before ``end_s``."""
    begin = year_start_s(time.time()) if start_s is None else float(start_s)
    stamps = (finite(row.get(TIMESTAMP_KEY)) for row in rows)
    return sum(1 for at in stamps if at is not None and begin <= at < end_s)


def order_key(row: dict) -> tuple:
    """The order ``row`` belongs to: its exchange and venue order id, else the row itself where it names none."""
    exchange = str(row.get("exchange") or "")
    order = str(row.get("order_id") or "")
    if order:
        return ("order", exchange, order)
    return (
        "row",
        exchange,
        str(row.get("symbol") or ""),
        str(row.get("id") or ""),
        row.get("timestamp"),
    )


#: The market bot a count hands ``order_bot`` where it asks only whether a bot made the order.
ANY_BOT = "*"


def order_bot(row: dict, market_bot: str) -> str:
    """The bot that made ``row``'s order: none where ``NO_BOT_KEY`` marks it, else its ``BOT_KEY``, else ``market_bot``."""
    if row.get(NO_BOT_KEY):
        return OTHER_HOLDER
    return str(row.get(BOT_KEY) or market_bot)


@dataclass(frozen=True)
class TradeCounts:
    """``orders`` trades, the ``fills`` they hold, and the ``orders_no_bot`` among them no bot made."""

    orders: int = 0
    fills: int = 0
    orders_no_bot: int = 0

    def __add__(self, other: TradeCounts) -> TradeCounts:
        """``other`` added to these counts, field by field."""
        return TradeCounts(
            self.orders + other.orders,
            self.fills + other.fills,
            self.orders_no_bot + other.orders_no_bot,
        )


def trade_counts(rows: Iterable[dict]) -> TradeCounts:
    """``rows`` as one trade per ``order_key``, every row's ``fill_count``, and each order ``order_bot`` gives no bot."""
    held = list(rows)
    orders: set = set()
    no_bot: set = set()
    for row in held:
        key = order_key(row)
        orders.add(key)
        if not order_bot(row, ANY_BOT):
            no_bot.add(key)
    return TradeCounts(len(orders), fill_count(held, 0.0), len(no_bot))


def figure_text(counts: TradeCounts, complete: bool = True) -> str:
    """``counts`` as a screen draws them: orders, then `` / `` and fills where they differ, then ``COUNTING_MARK`` while not ``complete``."""
    text = str(counts.orders)
    if counts.fills != counts.orders:
        text = f"{text} / {counts.fills}"
    return text if complete else text + COUNTING_MARK


def stats_figure(stats: Any) -> str:
    """``figure_text`` of a ``get_status`` stats map, read by ``ORDERS_KEY``, ``FILLS_KEY`` and ``COMPLETE_KEY``."""
    held = stats if isinstance(stats, dict) else {}
    orders = held.get(ORDERS_KEY, 0)
    if type(orders) is not int:
        return str(orders)
    fills = held.get(FILLS_KEY, orders)
    counted = TradeCounts(orders, fills if type(fills) is int else orders)
    return figure_text(counted, held.get(COMPLETE_KEY, True) is not False)


#: The key a published fleet figure lists the symbols of its markets still counting under.
COUNTING_KEY = "counting"

#: The ``TradeCounts`` fields a published fleet figure holds.
COUNT_FIELDS = ("orders", "fills", "orders_no_bot")


def published_figure(counts: TradeCounts, counting: Iterable[tuple]) -> dict:
    """``counts`` by ``COUNT_FIELDS``, with the symbol of each ``counting`` market under ``COUNTING_KEY``."""
    figure: dict = {name: getattr(counts, name) for name in COUNT_FIELDS}
    figure[COUNTING_KEY] = sorted({str(one[1]) for one in counting})
    return figure


def published_counts(figure: Any) -> Optional[TradeCounts]:
    """The ``TradeCounts`` a ``published_figure`` map holds, or None where a field is not a whole count."""
    held = figure if isinstance(figure, dict) else {}
    values = [held.get(name) for name in COUNT_FIELDS]
    if any(type(value) is not int or value < 0 for value in values):
        return None
    return TradeCounts(*values)


def published_text(figure: Any) -> Optional[str]:
    """``figure_text`` of a ``published_figure`` map, marked while ``COUNTING_KEY`` lists a market; None where ``published_counts`` refuses it."""
    counted = published_counts(figure)
    if counted is None:
        return None
    return figure_text(counted, not figure.get(COUNTING_KEY))


def merged_spans(spans: Iterable[tuple]) -> list:
    """``spans`` as ``[start, end)`` pairs of unix seconds, sorted and joined where they touch or overlap."""
    joined: list = []
    for start, end in sorted((float(one[0]), float(one[1])) for one in spans):
        if end <= start:
            continue
        if joined and start <= joined[-1][1]:
            joined[-1] = (joined[-1][0], max(joined[-1][1], end))
        else:
            joined.append((start, end))
    return joined


def covering(spans: Iterable[tuple], at: float) -> Optional[tuple]:
    """The span of ``spans`` holding ``at``, else None."""
    for start, end in spans:
        if start <= at < end:
            return (start, end)
    return None


def fill_row(record: Any) -> Optional[dict]:
    """The History row a fill ``record`` holds, or None where its id, side, units, price or time is missing or no number."""
    held = record if isinstance(record, dict) else {}
    fill_id = str(held.get("id") or "")
    side = held.get("side")
    amount = finite(held.get("amount"))
    price = finite(held.get("price"))
    stamp = finite(held.get("timestamp"))
    if (
        not fill_id
        or side not in SIDES
        or amount is None
        or price is None
        or stamp is None
    ):
        return None
    if amount <= 0 or price <= 0 or stamp <= 0:
        return None
    return {
        "id": fill_id,
        "order_id": str(held.get("order_id") or ""),
        "exchange": str(held.get("exchange") or ""),
        "symbol": str(held.get("symbol") or ""),
        "side": side,
        "amount": amount,
        "price": price,
        "cost": amount * price,
        "fee": finite(held.get("fee")) or 0.0,
        "fee_currency": str(held.get("fee_currency") or ""),
        "timestamp": stamp,
        "datetime": datetime.fromtimestamp(stamp, tz=timezone.utc),
    }


def piece_row(record: Any) -> Optional[dict]:
    """The piece ``record`` holds with ``NAMED_FROM_KEY``; None where its bot, side, units, price, filled units or time is missing."""
    held = record if isinstance(record, dict) else {}
    bot_id = str(held.get("bot_id") or "")
    side = held.get("side")
    amount = finite(held.get("amount"))
    price = finite(held.get("price"))
    filled = finite(held.get("filled"))
    stamp = finite(held.get("timestamp"))
    if not bot_id or side not in SIDES or amount is None or price is None:
        return None
    if filled is None or stamp is None or amount <= 0 or price <= 0 or stamp <= 0:
        return None
    return {
        "bot_id": bot_id,
        "order_id": str(held.get("order_id") or ""),
        "exchange": str(held.get("exchange") or ""),
        "symbol": str(held.get("symbol") or ""),
        "side": side,
        "amount": amount,
        "price": price,
        "fee_usd": finite(held.get("fee_usd")) or 0.0,
        "filled": max(filled, amount),
        "timestamp": stamp,
        NAMED_FROM_KEY: str(held.get(NAMED_FROM_KEY) or ""),
    }


def stored_line(kind: str, row: dict, fields: tuple) -> bytes:
    """One line of ``kind`` holding ``fields`` of ``row``, as compact sorted JSON."""
    held = {name: row.get(name) for name in fields}
    held["kind"] = kind
    held = run_stamped(held)
    return json.dumps(held, sort_keys=True, separators=(",", ":")).encode("utf-8")


def piece_key(row: dict) -> tuple:
    """The bot, venue order id and time naming one ``piece_row``."""
    return (row["bot_id"], row["order_id"], row["timestamp"])


def line_with_facts(line: bytes, market: tuple, facts: dict) -> Optional[bytes]:
    """``line`` with ``FACTS_KEY`` added from ``facts`` by ``piece_key``, where it is a piece of ``market`` lacking one."""
    try:
        held = json.loads(line)
    except ValueError:
        return None
    if (
        not isinstance(held, dict)
        or held.get("kind") != PIECE_KIND
        or FACTS_KEY in held
    ):
        return None
    if (str(held.get("exchange") or ""), str(held.get("symbol") or "")) != market:
        return None
    row = piece_row(held)
    plain = plain_facts(facts.get(piece_key(row))) if row is not None else None
    if plain is None:
        return None
    fields = tuple(name for name in held if name != "kind") + (FACTS_KEY,)
    added = stored_line(PIECE_KIND, {**held, FACTS_KEY: plain}, fields)
    kept = json.loads(added)
    kept.pop(FACTS_KEY, None)
    return added if kept == held else None


@dataclass
class MarketRecord:
    """One market's fills by id, pieces in file order, ``history_readings`` by ``piece_key``, whole-read spans and unreadable lines."""

    fills: dict = field(default_factory=dict)
    pieces: list = field(default_factory=list)
    reads: list = field(default_factory=list)
    damaged: int = 0
    readings: dict = field(default_factory=dict)


def keep_readings(record: MarketRecord, piece: dict, facts: Any) -> None:
    """Hold ``history_readings`` of ``facts`` in ``record.readings`` under ``piece``'s ``piece_key``, where it holds either."""
    readings = history_readings(facts)
    if any(readings):
        record.readings[piece_key(piece)] = readings


def read_lines(
    raw: bytes, exchange: str, symbol: str
) -> tuple[MarketRecord, list, list]:
    """The ``MarketRecord`` of ``exchange`` and ``symbol`` that ``raw`` holds, the lines read, and the lines no record reads."""
    record = MarketRecord()
    kept: list = []
    damaged: list = []
    for line in raw.split(b"\n"):
        if not line.strip():
            continue
        try:
            held = run_seen(json.loads(line))
        except ValueError:
            damaged.append(line)
            continue
        kind = held.get("kind") if isinstance(held, dict) else None
        row = (
            fill_row(held)
            if kind == FILL_KIND
            else piece_row(held) if kind == PIECE_KIND else held
        )
        if row is None or not isinstance(held, dict):
            damaged.append(line)
            continue
        kept.append(line)
        if (str(held.get("exchange") or ""), str(held.get("symbol") or "")) != (
            exchange,
            symbol,
        ):
            continue
        if kind == FILL_KIND:
            record.fills.setdefault(row["id"], row)
        elif kind == PIECE_KIND:
            record.pieces.append(row)
            keep_readings(record, row, held.get(FACTS_KEY))
    record.damaged = len(damaged)
    return record, kept, damaged


def market_rows(record: MarketRecord, start_s: float, in_fleet: bool = True) -> list:
    """``record``'s History rows from ``start_s``: fills, then each piece's ``unread_units``, carrying ``BOT_KEY``, ``NO_BOT_KEY`` and its order's readings."""
    rows = list(record.fills.values())
    held: dict = {}
    for row in rows:
        key = order_key(row)
        held[key] = held.get(key, 0.0) + row["amount"]
    bots: dict = {}
    gates: dict = {}
    votes: dict = {}
    for piece in sorted(record.pieces, key=lambda one: one["timestamp"]):
        key = order_key(piece)
        bots.setdefault(key, piece["bot_id"])
        gate, vote = record.readings.get(piece_key(piece), ("", ""))
        if gate:
            gates.setdefault(key, gate)
        if vote:
            votes.setdefault(key, vote)
        units = unread_units(piece["amount"], piece["filled"], held.get(key, 0.0))
        if units <= DUST_UNITS:
            continue
        held[key] = held.get(key, 0.0) + units
        rows.append(piece_history_row(piece, units))
    first_piece = min(
        (one["timestamp"] for one in record.pieces if not one[NAMED_FROM_KEY]),
        default=None,
    )
    first_at: dict = {}
    for row in rows:
        key = order_key(row)
        first_at[key] = min(first_at.get(key, math.inf), row["timestamp"])
    shown = []
    for row in rows:
        if row["timestamp"] < start_s:
            continue
        key = order_key(row)
        bot = str(bots.get(key, ""))
        after_pieces = first_piece is not None and first_at[key] >= first_piece
        shown.append(
            {
                **row,
                BOT_KEY: bot,
                NO_BOT_KEY: not bot and (not in_fleet or after_pieces),
                GATE_READING_KEY: gates.get(key, ""),
                VOTING_READING_KEY: votes.get(key, ""),
            }
        )
    return shown


def piece_history_row(piece: dict, units: float) -> dict:
    """The History row of ``units`` of ``piece``, its fee the share of ``fee_usd`` those units carry."""
    share = units / piece["amount"]
    return {
        "id": "",
        "order_id": piece["order_id"],
        "exchange": piece["exchange"],
        "symbol": piece["symbol"],
        "side": piece["side"],
        "amount": units,
        "price": piece["price"],
        "cost": units * piece["price"],
        "fee": piece["fee_usd"] * share,
        "fee_currency": "USD",
        "timestamp": piece["timestamp"],
        "datetime": datetime.fromtimestamp(piece["timestamp"], tz=timezone.utc),
        PIECE_KEY: True,
    }


#: The holder ``row_holder`` gives an order no bot of the market holds.
OTHER_HOLDER = ""


@dataclass(frozen=True)
class OrderLine:
    """One order of ``market_rows``: its side, units, average price, fees by currency, fill times, ``row_holder`` and rows."""

    key: tuple
    side: str
    units: float
    price: float
    fees: tuple
    stamps: tuple
    no_bot: bool
    holder: str
    rows: tuple = field(default=(), compare=False, repr=False)


def row_holder(row: dict, bots: tuple) -> str:
    """The bot ``order_bot`` gives ``row`` with ``bots[0]`` as its market's bot, where ``bots`` holds it, else ``OTHER_HOLDER``."""
    held = order_bot(row, str(bots[0]) if bots else OTHER_HOLDER)
    return held if held in tuple(str(bot) for bot in bots) else OTHER_HOLDER


def order_lines(rows: Iterable[dict], bots: tuple) -> tuple:
    """``rows`` joined by ``order_key`` into ``OrderLine`` values, the newest last fill first, each held by ``row_holder`` of its first row."""
    grouped: dict = {}
    for row in rows:
        grouped.setdefault(order_key(row), []).append(row)
    lines = []
    for key, held in grouped.items():
        held.sort(key=lambda one: one["timestamp"])
        units = math.fsum(one["amount"] for one in held)
        cost = math.fsum(one["cost"] for one in held)
        fees: dict = {}
        for one in held:
            fees[one["fee_currency"]] = fees.get(one["fee_currency"], 0.0) + one["fee"]
        lines.append(
            OrderLine(
                key=key,
                side=str(held[0]["side"]),
                units=units,
                price=cost / units if units > 0 else 0.0,
                fees=tuple(fees.items()),
                stamps=tuple(one["timestamp"] for one in held),
                no_bot=not order_bot(held[0], ANY_BOT),
                holder=row_holder(held[0], bots),
                rows=tuple(held),
            )
        )
    lines.sort(key=lambda line: line.stamps[-1], reverse=True)
    return tuple(lines)


def line_counts(lines: Iterable[OrderLine], start_s: float) -> TradeCounts:
    """The ``TradeCounts`` of ``lines`` from ``start_s``: one trade per line with a fill since, each ``fill_count``, and ``no_bot`` lines."""
    orders = fills = no_bot = 0
    for line in lines:
        held = fill_count(line.rows, start_s)
        if held:
            orders += 1
            fills += held
            no_bot += int(line.no_bot)
    return TradeCounts(orders, fills, no_bot)


class HistoryStore:
    """Every market stored under ``root``, each file read once and each record appended as it arrives.

    ``rows_version`` moves with each fill or piece appended, and ``opened_s`` is when this process opened the store.
    """

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.opened_s = time.time()
        self.rows_version = 0
        self._lock = threading.RLock()
        self._markets: dict = {}
        self._listed = False
        self._ordered: dict = {}

    def market_path(self, exchange: str, symbol: str) -> Path:
        """The records file of ``exchange`` and ``symbol``."""
        return (
            self.root / path_segment(exchange) / (path_segment(symbol) + RECORDS_SUFFIX)
        )

    def _reads_path(self, exchange: str, symbol: str) -> Path:
        """The ``READS_SUFFIX`` file beside ``market_path``."""
        return (
            self.root / path_segment(exchange) / (path_segment(symbol) + READS_SUFFIX)
        )

    def _market(self, exchange: str, symbol: str) -> MarketRecord:
        """The loaded ``MarketRecord`` of ``exchange`` and ``symbol``, read from disk on first use."""
        key = (str(exchange), str(symbol))
        held = self._markets.get(key)
        if held is None:
            held = self._load(*key)
            self._markets[key] = held
        return held

    def _load(self, exchange: str, symbol: str) -> MarketRecord:
        """Read one market's records and whole reads; a file with unreadable lines moves them aside and drops its whole reads."""
        path = self.market_path(exchange, symbol)
        try:
            raw = path.read_bytes()
        except FileNotFoundError:
            raw = b""
        except OSError as exc:
            logger.warning(
                "History store: %s could not be read (%s); its whole reads start again",
                path.name,
                exc,
            )
            return MarketRecord(damaged=1)
        record, kept, damaged = read_lines(raw, exchange, symbol)
        if not damaged:
            record.reads = self._read_spans(exchange, symbol)
            return record
        self._set_aside(path, kept, damaged)
        self._write_spans(exchange, symbol, [])
        logger.warning(
            "History store: %d line(s) of %s could not be read and moved to %s; that market is read again from the window's start",
            len(damaged),
            path.name,
            path.name + DAMAGED_SUFFIX,
        )
        return record

    def _set_aside(self, path: Path, kept: list, damaged: list) -> None:
        """Append ``damaged`` to the ``DAMAGED_SUFFIX`` file beside ``path``, then rewrite ``path`` with ``kept`` alone."""
        try:
            with open(path.with_name(path.name + DAMAGED_SUFFIX), "ab") as handle:
                handle.write(b"".join(line + b"\n" for line in damaged))
            atomic_write_bytes(path, b"".join(line + b"\n" for line in kept))
        except OSError as exc:
            logger.warning(
                "History store: %s keeps its unreadable lines (%s)", path.name, exc
            )

    def _read_spans(self, exchange: str, symbol: str) -> list:
        """The whole reads the ``READS_SUFFIX`` file holds for this market, merged; none where it is absent or unreadable."""
        path = self._reads_path(exchange, symbol)
        try:
            held = run_seen(json.loads(path.read_text(encoding="utf-8")))
        except FileNotFoundError:
            return []
        except (OSError, ValueError) as exc:
            logger.warning(
                "History store: %s could not be read (%s); its whole reads start again",
                path.name,
                exc,
            )
            return []
        spans = held.get("reads") if isinstance(held, dict) else None
        if not isinstance(spans, list):
            return []
        pairs = [
            (finite(one[0]), finite(one[1]))
            for one in spans
            if isinstance(one, list) and len(one) == 2
        ]
        return merged_spans(pair for pair in pairs if None not in pair)

    def _write_spans(self, exchange: str, symbol: str, spans: list) -> bool:
        """Replace this market's ``READS_SUFFIX`` file with ``spans``; False where the disk refuses."""
        payload = {
            "exchange": exchange,
            "symbol": symbol,
            "reads": [list(one) for one in spans],
        }
        try:
            self._reads_path(exchange, symbol).parent.mkdir(parents=True, exist_ok=True)
            payload = run_stamped(payload)
            atomic_write_json(
                self._reads_path(exchange, symbol), payload, indent=None, sort_keys=True
            )
        except OSError as exc:
            logger.warning(
                "History store: the whole reads of %s %s were not written (%s)",
                exchange,
                symbol,
                exc,
            )
            return False
        return True

    def _append(self, path: Path, lines: list) -> bool:
        """Append ``lines`` to ``path``, first ending a torn last line; False where the disk refuses."""
        data = b"".join(line + b"\n" for line in lines)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "ab+") as handle:
                handle.seek(0, os.SEEK_END)
                if handle.tell() > 0:
                    handle.seek(-1, os.SEEK_END)
                    if handle.read(1) != b"\n":
                        data = b"\n" + data
                    handle.seek(0, os.SEEK_END)
                handle.write(data)
        except OSError as exc:
            logger.warning(
                "History store: %s refused %d line(s) (%s)", path.name, len(lines), exc
            )
            return False
        return True

    def record_fills(
        self,
        exchange: str,
        symbol: str,
        rows: Iterable[dict],
        span: Optional[tuple] = None,
    ) -> int:
        """Append each History row of ``rows`` this market lacks, then join ``span`` to its whole reads; answers the rows appended."""
        with self._lock:
            record = self._market(exchange, symbol)
            fresh: dict = {}
            for row in rows:
                held = fill_row(row)
                if held is None or (held["exchange"], held["symbol"]) != (
                    exchange,
                    symbol,
                ):
                    continue
                if held["id"] not in record.fills:
                    fresh.setdefault(held["id"], held)
            if fresh:
                lines = [
                    stored_line(FILL_KIND, one, FILL_FIELDS) for one in fresh.values()
                ]
                if not self._append(self.market_path(exchange, symbol), lines):
                    return 0
                record.fills.update(fresh)
                self.rows_version += 1
            if span is not None:
                self._join_read(exchange, symbol, record, span)
            return len(fresh)

    def _join_read(
        self, exchange: str, symbol: str, record: MarketRecord, span: tuple
    ) -> None:
        """Merge ``span`` into ``record.reads``, writing the ``READS_SUFFIX`` file where the merge moved them."""
        start, end = finite(span[0]), finite(span[1])
        if start is None or end is None or end <= start:
            return
        joined = merged_spans([*record.reads, (start, end)])
        if joined != record.reads and self._write_spans(exchange, symbol, joined):
            record.reads = joined

    def record_piece(
        self, fill: Any, filled: float, at: float, facts: Any = None
    ) -> bool:
        """Append the piece ``fill`` names at ``at``, its order ``filled`` units in, with ``plain_facts`` of ``facts``; answers if it landed."""
        held = piece_row(
            {
                "bot_id": getattr(fill, "bot_id", ""),
                "order_id": getattr(fill, "venue_order_id", ""),
                "exchange": getattr(fill, "exchange", ""),
                "symbol": getattr(fill, "symbol", ""),
                "side": getattr(fill, "side", ""),
                "amount": getattr(fill, "amount", None),
                "price": getattr(fill, "price", None),
                "fee_usd": getattr(fill, "fee_usd", None),
                "filled": filled,
                "timestamp": at,
            }
        )
        if held is None:
            logger.warning(
                "History store: a %s piece of order %s holds no number to store",
                getattr(fill, "side", ""),
                getattr(fill, "venue_order_id", ""),
            )
            return False
        plain = plain_facts(facts)
        with self._lock:
            record = self._market(held["exchange"], held["symbol"])
            line = (
                stored_line(PIECE_KIND, held, PIECE_FIELDS)
                if plain is None
                else stored_line(
                    PIECE_KIND, {**held, FACTS_KEY: plain}, PIECE_FIELDS + (FACTS_KEY,)
                )
            )
            if not self._append(
                self.market_path(held["exchange"], held["symbol"]), [line]
            ):
                return False
            record.pieces.append(held)
            keep_readings(record, held, plain)
            self.rows_version += 1
            return True

    def markets(self) -> list:
        """Every stored market's exchange and symbol, sorted, each file listed once per process."""
        with self._lock:
            self._list_markets()
            return sorted(self._markets)

    def market_pieces(self, exchange: str, symbol: str) -> list:
        """A copy of each ``piece_row`` one stored market holds, in file order."""
        with self._lock:
            return [dict(one) for one in self._market(exchange, symbol).pieces]

    def market_fills(self, exchange: str, symbol: str) -> list:
        """A copy of each ``fill_row`` one stored market holds."""
        with self._lock:
            return [dict(one) for one in self._market(exchange, symbol).fills.values()]

    def add_named_pieces(self, exchange: str, symbol: str, rows: Iterable[dict]) -> int:
        """Append each piece of ``rows`` holding ``NAMED_FROM_KEY`` whose order this market has no piece for; answers the lines appended."""
        with self._lock:
            record = self._market(exchange, symbol)
            booked = {order_key(one) for one in record.pieces}
            fresh = []
            for one in rows:
                held = piece_row(one)
                if held is None or not held[NAMED_FROM_KEY]:
                    continue
                if (held["exchange"], held["symbol"]) != (exchange, symbol):
                    continue
                if order_key(held) not in booked:
                    fresh.append(held)
            if not fresh:
                return 0
            lines = [
                stored_line(PIECE_KIND, one, PIECE_FIELDS + (NAMED_FROM_KEY,))
                for one in fresh
            ]
            if not self._append(self.market_path(exchange, symbol), lines):
                return 0
            record.pieces.extend(fresh)
            self.rows_version += 1
            return len(fresh)

    def add_piece_facts(self, exchange: str, symbol: str, facts: dict) -> int:
        """Rewrite one market's file with ``line_with_facts`` of each line, changing nothing else; answers the lines changed."""
        path = self.market_path(exchange, symbol)
        with self._lock:
            try:
                lines = path.read_bytes().split(b"\n")
            except OSError as exc:
                logger.warning(
                    "History store: %s could not be read for its facts (%s)",
                    path.name,
                    exc,
                )
                return 0
            added_lines = []
            for at, line in enumerate(lines):
                added = line_with_facts(line, (exchange, symbol), facts)
                if added is not None:
                    lines[at] = added
                    added_lines.append(added)
            if not added_lines:
                return 0
            try:
                atomic_write_bytes(path, b"\n".join(lines))
            except OSError as exc:
                logger.warning(
                    "History store: %s kept its lines without facts (%s)",
                    path.name,
                    exc,
                )
                return 0
            self._keep_added_readings(exchange, symbol, added_lines)
            return len(added_lines)

    def _keep_added_readings(self, exchange: str, symbol: str, lines: list) -> None:
        """``keep_readings`` of each piece line of ``lines`` in its market's record where loaded, moving ``rows_version``."""
        record = self._markets.get((str(exchange), str(symbol)))
        if record is None:
            return
        for line in lines:
            held = json.loads(line)
            piece = piece_row(held)
            if piece is not None:
                keep_readings(record, piece, held.get(FACTS_KEY))
        self.rows_version += 1

    def _list_markets(self) -> None:
        """Load every market a records file under ``root`` holds, once per process."""
        if self._listed:
            return
        self._listed = True
        if not self.root.is_dir():
            return
        for path in sorted(self.root.glob("*/*" + RECORDS_SUFFIX)):
            try:
                raw = path.read_bytes()
            except OSError as exc:
                logger.warning(
                    "History store: %s could not be listed (%s)", path.name, exc
                )
                continue
            for line in raw.split(b"\n"):
                try:
                    held = json.loads(line)
                except ValueError:
                    continue
                if (
                    isinstance(held, dict)
                    and held.get("exchange")
                    and held.get("symbol")
                ):
                    self._market(str(held["exchange"]), str(held["symbol"]))
                    break

    def rows(self, start_s: float, fleet: Iterable[tuple] = ()) -> list:
        """Every stored market's ``market_rows`` from ``start_s``, newest first, each market in ``fleet`` read as one a bot trades."""
        traded = {(str(exchange), str(symbol)) for exchange, symbol in fleet}
        with self._lock:
            self._list_markets()
            shown: list = []
            for key, record in self._markets.items():
                shown.extend(market_rows(record, start_s, key in traded))
        shown.sort(key=lambda row: row["timestamp"], reverse=True)
        return shown

    def market_history(self, exchange: str, symbol: str, start_s: float) -> list:
        """One stored market's ``market_rows`` from ``start_s``, its file read on first use."""
        with self._lock:
            return market_rows(self._market(exchange, symbol), start_s)

    def counts(self, exchange: str, symbol: str, start_s: float) -> TradeCounts:
        """``trade_counts`` of one fleet market's ``market_rows`` from ``start_s``, read at each call."""
        with self._lock:
            return trade_counts(market_rows(self._market(exchange, symbol), start_s))

    def holds_whole(self, markets: Iterable[tuple], start_s: float) -> bool:
        """True when a whole read of each of ``markets`` reaches back to ``start_s``."""
        with self._lock:
            return all(
                covering(self._market(str(exchange), str(symbol)).reads, start_s)
                is not None
                for exchange, symbol in markets
            )

    def read_whole_since_open(self, exchange: str, symbol: str, start_s: float) -> bool:
        """True once a whole read reaching back to ``start_s`` ends after ``opened_s``."""
        with self._lock:
            span = covering(self._market(exchange, symbol).reads, start_s)
        return span is not None and span[1] >= self.opened_s

    def market_orders(
        self, exchange: str, symbol: str, start_s: float, bots: tuple
    ) -> tuple:
        """``order_lines`` of one market's ``market_rows`` from ``start_s`` among ``bots``, held until that market's fills or pieces grow."""
        key = (str(exchange), str(symbol))
        with self._lock:
            record = self._market(*key)
            stamp = (float(start_s), tuple(bots), len(record.fills), len(record.pieces))
            held = self._ordered.get(key)
            if held is None or held[0] != stamp:
                held = (stamp, order_lines(market_rows(record, start_s), tuple(bots)))
                self._ordered[key] = held
            return held[1]

    def read_from(self, exchange: str, symbol: str, start_s: float) -> float:
        """Where a venue read of the market starts for the store to hold every fill from ``start_s``."""
        with self._lock:
            span = covering(self._market(exchange, symbol).reads, start_s)
        if span is None:
            return float(start_s)
        return max(float(start_s), span[1] - SETTLE_LAG_S)

    def last_read_s(self) -> float:
        """The end of the newest whole read any stored market holds, 0.0 with none."""
        with self._lock:
            self._list_markets()
            ends = [
                span[1] for record in self._markets.values() for span in record.reads
            ]
        return max(ends, default=0.0)


_STORE: Optional[HistoryStore] = None
_STORE_LOCK = threading.Lock()


def get_store() -> HistoryStore:
    """The one ``HistoryStore`` of this process, rooted at ``get_history_store_dir`` on first use, else at ``os.devnull``, where it stores nothing."""
    global _STORE
    with _STORE_LOCK:
        if _STORE is None:
            try:
                root = get_history_store_dir()
            except OSError as exc:
                logger.warning(
                    "History store: its folder could not be created (%s); nothing is stored this run",
                    exc,
                )
                root = Path(os.devnull)
            _STORE = HistoryStore(root)
        return _STORE


__all__ = [
    "ANY_BOT",
    "BOT_KEY",
    "BUILD_KEY",
    "COMPLETE_KEY",
    "COUNTING_KEY",
    "COUNTING_MARK",
    "COUNT_FIELDS",
    "DUST_UNITS",
    "FACTS_KEY",
    "FILLS_KEY",
    "GATE_READING_FIELDS",
    "GATE_READING_KEY",
    "GATE_ROW_FACT_FIELDS",
    "GATE_ROW_SOURCE",
    "HistoryStore",
    "MarketRecord",
    "NAMED_FROM_KEY",
    "NO_BOT_KEY",
    "ORDERS_KEY",
    "OTHER_HOLDER",
    "OrderLine",
    "PIECE_KEY",
    "PLACEMENT_SOURCE",
    "READ_AT_KEY",
    "SAVED_STATE_FACT_KEYS",
    "SETTINGS_KEY",
    "SETTLE_LAG_S",
    "SOURCE_KEY",
    "TradeCounts",
    "VOTING_PANEL_KEY",
    "VOTING_READING_KEY",
    "figure_text",
    "fill_count",
    "get_store",
    "history_readings",
    "keep_readings",
    "line_counts",
    "line_with_facts",
    "market_rows",
    "order_bot",
    "order_key",
    "order_lines",
    "piece_key",
    "plain_facts",
    "published_counts",
    "published_figure",
    "published_text",
    "reading_text",
    "row_holder",
    "stats_figure",
    "trade_counts",
    "unread_units",
    "year_start_s",
]
