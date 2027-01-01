"""``YtdTradeSource`` reads Live's History data, ``HISTORY_STORE_DIR_NAME`` market files and ``gate_log_files`` rows, and writes nothing."""

from __future__ import annotations

import json
import logging
import math
import os
import re
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from .clone.core.log_paths import (
    HISTORY_STORE_DIR_NAME,
    LOG_ROOT_ENV,
    UNNAMED_SEGMENT,
    gate_log_files,
)
from .clone.exchange.history_store import (
    ANY_BOT,
    RECORDS_SUFFIX,
    MarketRecord,
    market_rows,
    order_bot,
    read_lines,
)

logger = logging.getLogger("acervator.simulator.ytd")

#: The home folder's subfolder Live's ``resolve_log_root`` names while ``LOG_ROOT_ENV`` is unset.
LIVE_LOG_DIR_NAME = ".acervator_logs"

#: The log folder's subfolder holding ``HISTORY_STORE_DIR_NAME`` and the folder ``gate_log_files`` lists.
TRADE_DIR_NAME = "trade"

#: What ``root_state`` answers: no folder, no market file, or market files to read.
ROOT_MISSING = "missing"
ROOT_EMPTY = "empty"
ROOT_READY = "ready"

#: The ``mode`` of a bot with ``gate_log_files`` rows, which only ``SnapshotEmitterMixin`` writes.
SCRUMMING_KIND = "scrumming"

#: Each flag setting a row carries: the setting, its block under ``data`` and its field.
ROW_FLAGS = (
    ("scrum_require_ta_bullish", "scrum_fixture", "flag_require_ta_bullish"),
    ("scrum_hold_in_uptrend", "scrum_fixture", "flag_hold_in_uptrend"),
    ("scrum_defer_to_htf", "scrum_fixture", "flag_defer_to_htf"),
    ("fold_require_ta_bearish", "fold_fixture", "flag_fold_require_ta_bearish"),
    ("fold_defer_to_htf", "fold_fixture", "flag_fold_defer_to_htf"),
    ("profit_folding_active", "compounding_snapshot", "profit_folding_active"),
)

#: The setting holding a bot's Target Balance anchor.
ANCHOR_SETTING = "target_balance"

#: Each figure setting a row carries: the setting, its block, its field, and whether zero is refused.
ROW_FIGURES = (
    (ANCHOR_SETTING, "compounding_snapshot", "anchor_target_balance", True),
    ("max_target_growth_pct", "compounding_snapshot", "max_target_growth_pct", False),
)

#: The interval ``BELOW_INTERVAL_EXIT_FORMAT`` writes into a quiet tick's ``tick_exit`` and blockers.
INTERVAL_TEXT = re.compile(r"below-interval\([^()%]*% of target < ([0-9.eE+-]+)%\)")

#: The setting ``INTERVAL_TEXT`` reads, and the field ``row_settings`` names for it.
INTERVAL_SETTING = "scrumming_interval_pct"
INTERVAL_FIELD = "gate.tick_exit"

#: Milliseconds in one second, for ``HistoryFill.ts_ms``.
MS_PER_S = 1000.0

#: The line ``span_line`` writes where fills name a bot, and where none does, and its moment format.
NAMED_SPAN_FORMAT = (
    "History data: {named} of {fills} fill(s) since {start} name a bot, from {first} "
    "to {last} UTC; {no_bot} with no bot and {market_bot} that no piece names, read "
    "as their market's bot, are not in the run"
)
NO_NAMED_SPAN_FORMAT = (
    "History data: none of its {fills} fill(s) since {start} names a bot, so the run "
    "holds no fill; {no_bot} have no bot and {market_bot} that no piece names read "
    "as their market's bot"
)
SPAN_MOMENT_FORMAT = "%Y-%m-%d %H:%M"

#: The trade folders ``held_trade_dir`` holds, the newest last.
_HELD_TRADE_DIRS: list[Path] = []

BOT_MARK = b'"bot_id":"'
EXCHANGE_MARK = b'"exchange":"'
TIME_MARK = b'"timestamp":"'
SECTOR_MARK = b'"asset_class":"'
UNNAMED_SECTOR_MARK = SECTOR_MARK + UNNAMED_SEGMENT.encode() + b'"'
INTERVAL_MARK = b"% of target < "

#: The name ``newest_rows`` keys each bot's newest line under, beside each ``ROW_MARKS`` name.
ANY_ROW = "row"

#: Each mark ``newest_rows`` looks for in a line, by the name ``row_settings`` reads it under.
ROW_MARKS = (
    ("asset_class", SECTOR_MARK),
    ("interval", INTERVAL_MARK),
    *((name, b'"' + field.encode() + b'":') for name, _block, field in ROW_FLAGS),
    *(
        (name, b'"' + field.encode() + b'":')
        for name, _block, field, _zero in ROW_FIGURES
    ),
)


@dataclass(frozen=True)
class HistoryMarket:
    """One market file under ``root``: the exchange and symbol it names, and its ``file`` path."""

    exchange_id: str
    symbol: str
    file: str


@dataclass(frozen=True)
class HistoryFill:
    """One venue fill a market file holds, its ``ts_ms`` in milliseconds."""

    id: str
    ts_ms: int
    side: str
    amount: float
    price: float
    cost: float
    fee: float
    fee_currency: str


@dataclass(frozen=True)
class RecordedBot:
    """One bot a piece line books, and each ``settings`` entry as setting, value and record field."""

    bot_id: str
    exchange_id: str
    symbol: str
    settings: tuple[tuple[str, Any, str], ...]


@dataclass(frozen=True)
class RecordedFleet:
    """What ``recorded_bots`` read on one exchange: bots, files, unread markets, the record's fills, kindless bots, unbooked files."""

    bots: tuple[RecordedBot, ...] = ()
    files: tuple[str, ...] = ()
    unread: tuple[HistoryMarket, ...] = ()
    fills: int = 0
    kindless: tuple[str, ...] = ()
    unbooked: tuple[str, ...] = ()


@dataclass(frozen=True)
class NamedSpan:
    """The History rows from ``start_s`` ``YtdTradeSource.named_span`` read: named, no bot, read as the market's bot, all, and named moments."""

    named: int = 0
    fills: int = 0
    first_s: Optional[float] = None
    last_s: Optional[float] = None
    start_s: float = 0.0
    no_bot: int = 0
    market_bot: int = 0


def live_trade_dir() -> Path:
    """The folder ``held_trade_dir`` holds, else ``TRADE_DIR_NAME`` under ``LOG_ROOT_ENV`` or ``LIVE_LOG_DIR_NAME`` in the home folder."""
    if _HELD_TRADE_DIRS:
        return _HELD_TRADE_DIRS[-1]
    override = os.environ.get(LOG_ROOT_ENV)
    root = Path(override) if override else Path.home() / LIVE_LOG_DIR_NAME
    return root / TRADE_DIR_NAME


@contextmanager
def held_trade_dir(trade_dir: Path) -> Iterator[Path]:
    """Inside the block ``live_trade_dir`` answers ``trade_dir``, whatever ``LOG_ROOT_ENV`` then names."""
    _HELD_TRADE_DIRS.append(Path(trade_dir))
    try:
        yield _HELD_TRADE_DIRS[-1]
    finally:
        _HELD_TRADE_DIRS.pop()


def span_line(span: NamedSpan) -> str:
    """``NAMED_SPAN_FORMAT`` of ``span`` in UTC, or ``NO_NAMED_SPAN_FORMAT`` where no row names a bot."""
    opens = datetime.fromtimestamp(span.start_s, tz=timezone.utc)
    start = f"{opens.day} {opens:%B %Y}"
    if not span.named or span.first_s is None or span.last_s is None:
        return NO_NAMED_SPAN_FORMAT.format(
            fills=span.fills,
            start=start,
            no_bot=span.no_bot,
            market_bot=span.market_bot,
        )
    return NAMED_SPAN_FORMAT.format(
        named=span.named,
        fills=span.fills,
        start=start,
        first=datetime.fromtimestamp(span.first_s, tz=timezone.utc).strftime(
            SPAN_MOMENT_FORMAT
        ),
        last=datetime.fromtimestamp(span.last_s, tz=timezone.utc).strftime(
            SPAN_MOMENT_FORMAT
        ),
        no_bot=span.no_bot,
        market_bot=span.market_bot,
    )


def moment_ms(stamp: Any) -> int:
    """A record's ISO ``timestamp`` in epoch milliseconds, zero where it does not parse."""
    try:
        moment = datetime.fromisoformat(str(stamp))
    except ValueError:
        return 0
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return int(round(moment.timestamp() * MS_PER_S))


def quoted_after(line: bytes, mark: bytes) -> bytes:
    """The bytes between the first ``mark`` in ``line`` and the next quote, empty without ``mark``."""
    start = line.find(mark)
    if start < 0:
        return b""
    start += len(mark)
    end = line.find(b'"', start)
    return line[start:end] if end >= 0 else b""


def _market_named(path: Path) -> Optional[tuple[str, str]]:
    """The ``exchange`` and ``symbol`` the first readable line of ``path`` names, else None."""
    try:
        with open(path, "rb") as handle:
            for line in handle:
                try:
                    held = json.loads(line)
                except ValueError:
                    continue
                if (
                    isinstance(held, dict)
                    and held.get("exchange")
                    and held.get("symbol")
                ):
                    return str(held["exchange"]), str(held["symbol"])
    except OSError as exc:
        logger.warning("History data: %s could not be read (%s)", path.name, exc)
    return None


def _fill(row: dict) -> HistoryFill:
    """The ``HistoryFill`` of one ``read_lines`` fill row, its ``timestamp`` seconds as ``ts_ms``."""
    return HistoryFill(
        id=str(row["id"]),
        ts_ms=int(round(float(row["timestamp"]) * MS_PER_S)),
        side=str(row["side"]),
        amount=float(row["amount"]),
        price=float(row["price"]),
        cost=float(row["cost"]),
        fee=float(row["fee"]),
        fee_currency=str(row["fee_currency"]),
    )


def newest_rows(trade_dir: Path, wanted: dict[str, str]) -> dict[str, dict[str, bytes]]:
    """Per ``wanted`` bot, its exchange's newest ``gate_log_files`` line overall and per ``ROW_MARKS`` mark."""
    marks = {bot.encode(): exchange.encode() for bot, exchange in wanted.items()}
    newest: dict[bytes, dict[str, tuple[bytes, bytes]]] = {}
    for path in gate_log_files(trade_dir):
        try:
            with open(path, "rb") as handle:
                for line in handle:
                    bot = quoted_after(line, BOT_MARK)
                    if (
                        bot not in marks
                        or quoted_after(line, EXCHANGE_MARK) != marks[bot]
                    ):
                        continue
                    stamp = quoted_after(line, TIME_MARK)
                    held = newest.setdefault(bot, {})
                    found = [ANY_ROW] + [
                        name for name, mark in ROW_MARKS if mark in line
                    ]
                    if UNNAMED_SECTOR_MARK in line:
                        found.remove("asset_class")
                    for name in found:
                        if name not in held or stamp >= held[name][0]:
                            held[name] = (stamp, line)
        except OSError as exc:
            logger.warning("History data: %s could not be read (%s)", path.name, exc)
    return {
        bot.decode(): {name: line for name, (_stamp, line) in held.items()}
        for bot, held in newest.items()
    }


def _row_data(line: Optional[bytes]) -> dict:
    """The ``data`` map of one ``gate_log_files`` line, empty where ``line`` is None or unreadable."""
    if line is None:
        return {}
    try:
        row = json.loads(line)
    except ValueError:
        return {}
    data = row.get("data") if isinstance(row, dict) else None
    return data if isinstance(data, dict) else {}


def block_field(data: dict, block: str, field: str) -> Any:
    """The ``field`` of ``block`` in a gate row's ``data``, None where either is absent."""
    held = data.get(block)
    return held.get(field) if isinstance(held, dict) else None


def figure_of(value: Any, zero_refused: bool) -> Optional[float]:
    """``value`` as a finite float at or above zero, above it while ``zero_refused``, else None."""
    if type(value) not in (int, float):
        return None
    figure = float(value)
    if not math.isfinite(figure) or figure < 0.0 or (zero_refused and figure == 0.0):
        return None
    return figure


def interval_of(data: dict) -> Optional[float]:
    """The first positive interval ``INTERVAL_TEXT`` reads in ``data``'s ``tick_exit`` or blockers, else None."""
    texts = [data.get("tick_exit")]
    for key in ("scrum_blockers", "fold_blockers"):
        held = data.get(key)
        texts.extend(held if isinstance(held, list) else [])
    for text in texts:
        found = INTERVAL_TEXT.search(str(text or ""))
        if found is None:
            continue
        try:
            interval = float(found.group(1))
        except ValueError:
            continue
        if math.isfinite(interval) and interval > 0.0:
            return interval
    return None


def row_settings(
    entry: HistoryMarket, held: dict[str, bytes]
) -> tuple[tuple[str, Any, str], ...]:
    """Each setting ``entry`` and the ``newest_rows`` lines ``held`` carry, as setting, value and record field."""
    base, _slash, quote = entry.symbol.partition("/")
    found: list[tuple[str, Any, str]] = [
        ("exchange_id", entry.exchange_id, "piece.exchange"),
        ("symbol", entry.symbol, "piece.symbol"),
        ("target_asset", base, "piece.symbol"),
        ("base_currency", quote, "piece.symbol"),
        ("mode", SCRUMMING_KIND, "gate.bot_id"),
    ]
    sector = _row_data(held.get("asset_class")).get("asset_class")
    if isinstance(sector, str) and sector and sector != UNNAMED_SEGMENT:
        found.append(("asset_class", sector, "gate.asset_class"))
    for name, block, field in ROW_FLAGS:
        flag = block_field(_row_data(held.get(name)), block, field)
        if type(flag) is bool:
            found.append((name, flag, f"gate.{block}.{field}"))
    for name, block, field, zero_refused in ROW_FIGURES:
        figure = figure_of(
            block_field(_row_data(held.get(name)), block, field), zero_refused
        )
        if figure is not None:
            found.append((name, figure, f"gate.{block}.{field}"))
    interval = interval_of(_row_data(held.get("interval")))
    if interval is not None:
        found.append((INTERVAL_SETTING, interval, INTERVAL_FIELD))
    return tuple(found)


class YtdTradeSource:
    """The History data under one trade folder: its market files, their fills, and the bots its rows show."""

    def __init__(self, trade_dir: Optional[Path] = None) -> None:
        """Read under ``trade_dir``, else under ``live_trade_dir``; nothing is created."""
        self._trade_dir = Path(trade_dir) if trade_dir is not None else live_trade_dir()

    def trade_dir(self) -> Path:
        """The trade folder holding ``root`` and the folder ``gate_log_files`` lists."""
        return self._trade_dir

    def root(self) -> Path:
        """The History store's folder, ``HISTORY_STORE_DIR_NAME`` under the trade folder."""
        return self._trade_dir / HISTORY_STORE_DIR_NAME

    def _market_paths(self) -> Iterator[Path]:
        """Each ``RECORDS_SUFFIX`` file one folder under ``root``, by path."""
        return iter(sorted(self.root().glob("*/*" + RECORDS_SUFFIX)))

    def root_state(self) -> str:
        """``ROOT_MISSING`` with no folder at ``root``, ``ROOT_EMPTY`` with no market file, else ``ROOT_READY``."""
        if not self.root().is_dir():
            return ROOT_MISSING
        if next(self._market_paths(), None) is None:
            return ROOT_EMPTY
        return ROOT_READY

    def entries(self) -> list[HistoryMarket]:
        """Each market file under ``root`` whose lines name its market, by exchange then symbol."""
        found = []
        for path in self._market_paths():
            named = _market_named(path)
            if named is not None:
                relative = path.relative_to(self.root()).as_posix()
                found.append(HistoryMarket(named[0], named[1], relative))
        return sorted(found, key=lambda one: (one.exchange_id, one.symbol))

    def _record(self, entry: HistoryMarket) -> Optional[MarketRecord]:
        """The ``read_lines`` record of ``entry``'s file, None where the file cannot be read."""
        try:
            raw = (self.root() / entry.file).read_bytes()
        except OSError as exc:
            logger.warning("History data: %s could not be read (%s)", entry.file, exc)
            return None
        record, _kept, _damaged = read_lines(raw, entry.exchange_id, entry.symbol)
        return record

    def named_span(self) -> NamedSpan:
        """The ``NamedSpan`` of ``market_rows`` from ``RECORD_START_S``, each count from ``fill_count``, each row's bot from ``order_bot``."""
        from .clone.exchange.history_store import RECORD_START_S, fill_count

        rows: list[dict] = []
        for entry in self.entries():
            record = self._record(entry)
            if record is not None:
                rows.extend(market_rows(record, RECORD_START_S))
        named: list[dict] = []
        no_bot: list[dict] = []
        market_bot: list[dict] = []
        for row in rows:
            bot = order_bot(row, ANY_BOT)
            (no_bot if not bot else market_bot if bot == ANY_BOT else named).append(row)
        stamps = [float(row["timestamp"]) for row in named]
        return NamedSpan(
            fill_count(named, RECORD_START_S),
            fill_count(rows, RECORD_START_S),
            min(stamps, default=None),
            max(stamps, default=None),
            RECORD_START_S,
            no_bot=fill_count(no_bot, RECORD_START_S),
            market_bot=fill_count(market_bot, RECORD_START_S),
        )

    def trades(self, entry: HistoryMarket) -> list[HistoryFill]:
        """``entry``'s venue fills, oldest first; an unreadable file answers none."""
        record = self._record(entry)
        if record is None:
            return []
        fills = (_fill(row) for row in record.fills.values())
        return sorted(fills, key=lambda one: (one.ts_ms, one.id))

    def recorded_bots(self, exchange_id: str) -> RecordedFleet:
        """Each bot a piece line on ``exchange_id`` books, with ``row_settings``; a bot no row names is ``kindless``."""
        from .clone.exchange.history_store import RECORD_START_S, fill_count

        booked: dict[str, Counter] = {}
        files: list[str] = []
        unread: list[HistoryMarket] = []
        unbooked: list[str] = []
        record_rows: list[dict] = []
        for entry in self.entries():
            if entry.exchange_id != exchange_id:
                continue
            record = self._record(entry)
            if record is None:
                unread.append(entry)
                continue
            files.append(entry.file)
            record_rows.extend(market_rows(record, RECORD_START_S))
            if record.fills and not record.pieces:
                unbooked.append(entry.file)
            for piece in record.pieces:
                booked.setdefault(piece["bot_id"], Counter())[entry] += 1
        markets = {bot_id: held.most_common(1)[0][0] for bot_id, held in booked.items()}
        rows = newest_rows(
            self._trade_dir,
            {bot_id: entry.exchange_id for bot_id, entry in markets.items()},
        )
        bots: list[RecordedBot] = []
        kindless: list[str] = []
        for bot_id in sorted(markets):
            entry = markets[bot_id]
            held = rows.get(bot_id)
            if held is None:
                kindless.append(bot_id)
                continue
            bots.append(
                RecordedBot(
                    bot_id, entry.exchange_id, entry.symbol, row_settings(entry, held)
                )
            )
        return RecordedFleet(
            bots=tuple(bots),
            files=tuple(files),
            unread=tuple(unread),
            fills=fill_count(record_rows, RECORD_START_S),
            kindless=tuple(kindless),
            unbooked=tuple(unbooked),
        )


__all__ = [
    "ANCHOR_SETTING",
    "BOT_MARK",
    "EXCHANGE_MARK",
    "INTERVAL_FIELD",
    "INTERVAL_SETTING",
    "LIVE_LOG_DIR_NAME",
    "NAMED_SPAN_FORMAT",
    "NO_NAMED_SPAN_FORMAT",
    "ROOT_EMPTY",
    "ROOT_MISSING",
    "ROOT_READY",
    "ROW_FIGURES",
    "ROW_FLAGS",
    "SCRUMMING_KIND",
    "TRADE_DIR_NAME",
    "HistoryFill",
    "HistoryMarket",
    "NamedSpan",
    "RecordedBot",
    "RecordedFleet",
    "YtdTradeSource",
    "block_field",
    "figure_of",
    "held_trade_dir",
    "interval_of",
    "live_trade_dir",
    "moment_ms",
    "newest_rows",
    "quoted_after",
    "row_settings",
    "span_line",
]
