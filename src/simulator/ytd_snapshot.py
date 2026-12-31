"""``collate`` writes Live's records of each ``CARRIED_VALUES`` value to ``SNAPSHOT_FILE``; ``window_points`` reads one seat's span."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, Sequence

from .clone.bubble import simulator_folder
from .clone.core.io_utils import atomic_write_bytes
from .clone.core.log_paths import VARIABLES_LOG_NAME, gate_log_files
from .clone.exchange.history_store import (
    BUILD_KEY,
    FACTS_KEY,
    READ_AT_KEY,
    SAVED_STATE_FACT_KEYS,
    SETTINGS_KEY,
)
from .ytd_trade_source import (
    ANCHOR_SETTING,
    BOT_MARK,
    EXCHANGE_MARK,
    INTERVAL_SETTING,
    ROW_FIGURES,
    ROW_FLAGS,
    YtdTradeSource,
    block_field,
    figure_of,
    interval_of,
    moment_ms,
    quoted_after,
)

logger = logging.getLogger("acervator.simulator.ytd_snapshot")

#: The snapshot's file in ``simulator_folder``.
SNAPSHOT_FILE = "ytd_snapshot.jsonl"

SETTINGS_VALUE = "settings"
TARGET_VALUE = "target_balance"
WEIGHTS_VALUE = "ta_weights"
TRANCHES_VALUE = "tranches"
WIRE_VALUE = "wire_credits"
LEDGER_VALUE = "ledger"
RUN_STATE_VALUE = "run_state"
RULES_VALUE = "market_rules"
BUILD_VALUE = "build"
SLIPPAGE_VALUE = "slippage_guard"
BALANCE_VALUE = "balances"
SMART_WIRES_VALUE = "smart_wires"
REWIRE_VALUE = "rewire_group"
#: Each value a seat takes, in the order ``report_lines`` names them.
SEAT_VALUES = (
    SETTINGS_VALUE,
    TARGET_VALUE,
    WEIGHTS_VALUE,
    TRANCHES_VALUE,
    WIRE_VALUE,
    LEDGER_VALUE,
    RUN_STATE_VALUE,
    RULES_VALUE,
)
#: Each value a bot's records carry: ``SEAT_VALUES``, then the build, slippage guard and balances no seat takes.
CARRIED_VALUES = SEAT_VALUES + (BUILD_VALUE, SLIPPAGE_VALUE, BALANCE_VALUE)
#: The fleet's values no seat takes, kept on the ``FLEET_KIND`` line.
FLEET_VALUES = (SMART_WIRES_VALUE, REWIRE_VALUE)
#: The values ``record_values`` reads only from a record written at a fill.
FILL_ONLY_VALUES = (SLIPPAGE_VALUE,)

#: What ``report_lines`` calls each of ``CARRIED_VALUES`` and ``FLEET_VALUES``.
LABELS = {
    SETTINGS_VALUE: "the settings",
    TARGET_VALUE: "the grown Target Balance",
    WEIGHTS_VALUE: "the TA Weights",
    TRANCHES_VALUE: "the Stack and Fold Tranches",
    WIRE_VALUE: "the wire credits",
    LEDGER_VALUE: "the rest of the ledger",
    RUN_STATE_VALUE: "the run state",
    RULES_VALUE: "the venue rules",
    BUILD_VALUE: "the build Live ran, carried and not seated",
    SLIPPAGE_VALUE: "the book spread the slippage guard read, carried and not seated",
    BALANCE_VALUE: "the balances, carried and not seated",
    SMART_WIRES_VALUE: "the Smart Wires and wire ledgers, carried and not seated",
    REWIRE_VALUE: "the Dynamic ReWire group, carried and not seated",
}

#: The record fields each of ``CARRIED_VALUES`` and ``FLEET_VALUES`` is read from.
FIELDS = {
    SETTINGS_VALUE: (
        "facts.settings, the flags of scrum_fixture and fold_fixture, "
        "compounding_snapshot.max_target_growth_pct and profit_folding_active, "
        "tick_exit, the settings history's A, B and C, and each loaded and "
        "settings line"
    ),
    TARGET_VALUE: (
        "compounding_snapshot.target_balance, anchor_target_balance and "
        "fold_cycle_cap_consumed, and the same three in each ledger line"
    ),
    WEIGHTS_VALUE: (
        "the weight of each indicator under indicators, and each ta_weights line"
    ),
    TRANCHES_VALUE: (
        "facts.fold_tranches and facts.stack_tranches, and the same two in each "
        "ledger line"
    ),
    WIRE_VALUE: (
        "facts.pending_wire_credits and facts.pending_wire_ledger, and the same "
        "two in each ledger line"
    ),
    LEDGER_VALUE: "each ledger line's other fields",
    RUN_STATE_VALUE: "each run_state line",
    RULES_VALUE: "each rules line of the bot's market",
    BUILD_VALUE: "facts.build, and each launch line",
    SLIPPAGE_VALUE: "slippage_guard, at each fill",
    BALANCE_VALUE: "each balance line of the bot's two currencies on its exchange",
    SMART_WIRES_VALUE: "each wires line",
    REWIRE_VALUE: "each launch line and rewire line",
}

#: Why ``report_lines`` names each of these values as carried and not seated.
NOT_SEATED = {
    BALANCE_VALUE: (
        "a Validation run's cash is its bots' Target Balance total, and each "
        "bot's units are what its own trades leave"
    ),
    SMART_WIRES_VALUE: (
        "each bot runs in a worker of its own, so no wire joins two bots, and "
        "each bot's waiting wire credits are seated from its own ledger"
    ),
    REWIRE_VALUE: (
        "each bot runs in a worker of its own, so no wire joins two bots, and "
        "each bot's waiting wire credits are seated from its own ledger"
    ),
}

#: The ledger fields no seat writes: the bot's units, entry price, first buy mark and orders resting on Live's venue.
UNSEATED_LEDGER = ("main_lots", "entry_price", "first_buy_made", "resting_orders")

FILL_SOURCE = "fill record"
GATE_SOURCE = "gate row"
HISTORY_SOURCE = "settings history"
VARIABLES_SOURCE = "trading variables log"
#: The source of the oldest settings set, which holds before the first dated set and covers no stretch.
OLDEST_SOURCE = "oldest settings"
#: The sources Live writes at each change, so each record holds until the next of its kind from them.
CHANGE_SOURCES = (HISTORY_SOURCE, VARIABLES_SOURCE)
#: The order two records of one moment are seated in, so a ``FILL_SOURCE`` record holds.
SOURCE_ORDER = {
    OLDEST_SOURCE: -1,
    GATE_SOURCE: 0,
    HISTORY_SOURCE: 0,
    VARIABLES_SOURCE: 0,
    FILL_SOURCE: 1,
}

#: The setting holding a bot's own TA Weights, which a fleet ta_weights line does not replace.
OWN_WEIGHTS_SETTING = "own_ta_weights"

#: The saved settings a seat never writes: the bot's market, kind and anchor, and its own weights.
UNSEATED_SETTINGS = (
    "exchange_id",
    "symbol",
    "target_asset",
    "base_currency",
    "mode",
    "asset_class",
    ANCHOR_SETTING,
    OWN_WEIGHTS_SETTING,
)

COMPOUNDING_BLOCK = "compounding_snapshot"
#: The ``COMPOUNDING_BLOCK`` fields of a ``TARGET_VALUE``: grown target, anchor, the cycle's growth used.
TARGET_FIELDS = ("target_balance", "anchor_target_balance", "fold_cycle_cap_consumed")
INDICATORS_KEY = "indicators"
WEIGHT_KEY = "weight"
SLIPPAGE_KEY = "slippage_guard"
FOLD_KEY, STACK_KEY, CREDITS_KEY, LEDGER_KEY = SAVED_STATE_FACT_KEYS
#: The keys Live's writers put the TA Weights, rules and balance currency under in a line's data.
WEIGHTS_KEY = "weights"
SYMBOL_KEY = "symbol"
RULES_KEY = "rules"
CURRENCY_KEY = "currency"
#: The key of a seated record's settings, as ``validation.record_market`` reads it.
CONFIG_KEY = "config"

FIRE_MARK = b'"trade_action":"'
FACTS_MARK = b'"' + FACTS_KEY.encode() + b'":{'
PIECE_KIND = "piece"
MS_PER_S = 1000

#: A stretch longer than this after a fill or gate record of a value reads as none recorded.
RECORD_GAP_MS = 86_400_000

#: The ``kind`` of the report line, of each bot's line and of the fleet's line in ``SNAPSHOT_FILE``.
REPORT_KIND = "report"
BOT_KIND = "bot"
FLEET_KIND = "fleet"

START_FORMAT = "YTD snapshot: reading Live's records of {count} bot(s) into {path}."
LOG_FORMAT = (
    "YTD snapshot: Live's trading variables log holds {lines} line(s) from "
    "{first} to {last} UTC, in {files} file(s) at {path}."
)
NO_LOG_FORMAT = (
    "YTD snapshot: Live's trading variables log holds no line at {path}, so "
    "only the fill facts and the gate rows are read."
)
HISTORY_FORMAT = (
    "YTD snapshot: {bots} of {count} bot(s) carry Live's settings history on "
    "their seated record."
)
RECORDED_FORMAT = (
    "YTD snapshot: {label}, read from {fields}, is recorded for {bots} of "
    "{count} bot(s), from {first} to {last} UTC; no record of it is held "
    "before {first} UTC."
)
UNRECORDED_FORMAT = (
    "YTD snapshot: {label}, read from {fields}, is recorded for none of "
    "{count} bot(s)."
)
FLEET_RECORDED_FORMAT = (
    "YTD snapshot: {label}, read from {fields}, is recorded from {first} to "
    "{last} UTC; no record of it is held before {first} UTC."
)
FLEET_UNRECORDED_FORMAT = "YTD snapshot: {label}, read from {fields}, is not recorded."
NOT_SEATED_FORMAT = "YTD snapshot: {label}: {why}."
UNSEATED_LEDGER_FORMAT = (
    "YTD snapshot: {fields} in each ledger line are carried and not seated: "
    "each bot's units are what its own trades leave, and its orders rest on "
    "its own venue."
)
CURRENT_SETTINGS_FORMAT = (
    "YTD snapshot: {bots} of {count} bot(s) hold no recorded settings, so each "
    "runs its current settings for the whole span."
)
UNCHANGED_SETTINGS_FORMAT = (
    "YTD snapshot: {bots} of {count} bot(s) hold one set in Live's settings "
    "history and no change, so each runs that set, its current settings, for "
    "the whole span."
)
OLDEST_SETTINGS_FORMAT = (
    "YTD snapshot: {bots} of {count} bot(s) changed settings in Live's "
    "settings history; before each one's first dated set, its oldest set holds."
)
STOPPED_TEXT = (
    "YTD snapshot: Stop ended the read, so the snapshot holds only the records "
    "read before it."
)
UNWRITTEN_FORMAT = (
    "YTD snapshot: {path} was not written ({error}), so each seat holds its "
    "seated record's values."
)

_UNSET = object()


@dataclass(frozen=True)
class RecordedValue:
    """One ``CARRIED_VALUES`` value a record of Live's holds for a bot at ``at_ms``, read from ``source``."""

    at_ms: int
    kind: str
    value: Any
    source: str
    at_fill: bool = False

    @property
    def order(self) -> tuple[int, int]:
        """``at_ms``, then ``SOURCE_ORDER`` of ``source``."""
        return (self.at_ms, SOURCE_ORDER.get(self.source, 0))

    def row(self) -> list:
        """This value as one entry of a ``BOT_KIND`` line."""
        return [self.at_ms, self.kind, self.value, self.source, self.at_fill]


@dataclass(frozen=True)
class ValueStretch:
    """One stretch of a seat's span for ``kind``: recorded from ``sources``, else held from ``held_ms``."""

    kind: str
    from_ms: int
    to_ms: int
    sources: tuple[str, ...] = ()
    held_ms: int = 0
    held_source: str = ""

    @property
    def recorded(self) -> bool:
        """True where ``sources`` names a record."""
        return bool(self.sources)


@dataclass(frozen=True)
class VariableLine:
    """One line of Live's trading variables log: its moment, kind, exchange, bot and data."""

    at_ms: int
    kind: str
    exchange: str
    bot_id: str
    data: dict


@dataclass
class LogSpan:
    """The trading variables log ``read_variables`` read: its ``path``, file and line counts, first and last moment."""

    path: str = ""
    files: int = 0
    lines: int = 0
    first_ms: int = 0
    last_ms: int = 0

    def take(self, at_ms: int) -> None:
        """Count one line at ``at_ms``."""
        self.lines += 1
        self.first_ms = min(self.first_ms, at_ms) if self.first_ms else at_ms
        self.last_ms = max(self.last_ms, at_ms)


@dataclass
class VariablesRead:
    """What ``read_variables`` took: the ``span``, each ta_weights line, the fleet's values, and whether Stop ended it."""

    span: LogSpan
    weights: list[tuple[int, dict]] = field(default_factory=list)
    fleet: list[RecordedValue] = field(default_factory=list)
    stopped: bool = False


@dataclass
class BotSets:
    """One bot's settings sets from Live's settings history: each dated one with its moment and source, and the first undated."""

    dated: list[tuple[int, dict, str]] = field(default_factory=list)
    undated: Optional[dict] = None

    def take(self, entries: Any, source: str, line_ms: int = 0) -> None:
        """Keep each set of one A, B and C list; with ``line_ms``, its A also holds at that moment."""
        held = dated_sets(entries)
        for at_ms, settings in held:
            if at_ms is None:
                if self.undated is None:
                    self.undated = settings
                continue
            self.dated.append((at_ms, settings, source))
        if line_ms and held:
            self.dated.append((line_ms, held[0][1], source))

    def oldest(self) -> Optional[dict]:
        """The undated set where one was read, else the earliest dated set, else None."""
        if self.undated is not None:
            return self.undated
        return min(self.dated, key=lambda one: one[0])[1] if self.dated else None

    def held_at(self, at_ms: int) -> Optional[dict]:
        """The set in force at ``at_ms``: the newest dated at or before it, else ``oldest``."""
        earlier = [one for one in self.dated if one[0] <= at_ms]
        return max(earlier, key=lambda one: one[0])[1] if earlier else self.oldest()

    def distinct(self) -> int:
        """How many different sets ``dated`` and ``undated`` hold."""
        held = [one[1] for one in self.dated]
        if self.undated is not None:
            held.append(self.undated)
        return len({json.dumps(one, sort_keys=True, default=str) for one in held})

    def values(self) -> list[RecordedValue]:
        """Each dated set once as a ``SETTINGS_VALUE`` at its moment, from its source."""
        seen: set[str] = set()
        found: list[RecordedValue] = []
        for at_ms, settings, source in sorted(self.dated, key=lambda one: one[0]):
            key = json.dumps([at_ms, settings], sort_keys=True, default=str)
            if key not in seen:
                seen.add(key)
                found.extend(flat_values(settings, at_ms, source))
        return found


@dataclass
class SnapshotRead:
    """Each bot's records, the fleet's values, the log's ``LogSpan``, and the bots each settings line counts."""

    records: dict[str, list[RecordedValue]]
    fleet: list[RecordedValue] = field(default_factory=list)
    log: LogSpan = field(default_factory=LogSpan)
    with_history: tuple[str, ...] = ()
    unchanged: tuple[str, ...] = ()
    changed: tuple[str, ...] = ()


def snapshot_path() -> Path:
    """``SNAPSHOT_FILE`` in ``simulator_folder``."""
    return simulator_folder() / SNAPSHOT_FILE


def settings_of(data: dict) -> dict:
    """Each ``ROW_FLAGS`` flag, ``ROW_FIGURES`` figure, interval and ``SETTINGS_KEY`` setting ``data`` holds, less ``UNSEATED_SETTINGS``."""
    found: dict = {}
    for name, block, field_name in ROW_FLAGS:
        flag = block_field(data, block, field_name)
        if type(flag) is bool:
            found[name] = flag
    for name, block, field_name, zero_refused in ROW_FIGURES:
        figure = figure_of(block_field(data, block, field_name), zero_refused)
        if figure is not None:
            found[name] = figure
    interval = interval_of(data)
    if interval is not None:
        found[INTERVAL_SETTING] = interval
    saved = data.get(SETTINGS_KEY)
    if isinstance(saved, dict):
        found.update(saved)
    return {
        name: value for name, value in found.items() if name not in UNSEATED_SETTINGS
    }


def target_of(data: dict) -> Optional[list]:
    """The ``TARGET_FIELDS`` of ``data``'s ``COMPOUNDING_BLOCK``, None without a grown target and anchor above zero."""
    held = data.get(COMPOUNDING_BLOCK)
    if not isinstance(held, dict):
        return None
    target, anchor, used = (held.get(name) for name in TARGET_FIELDS)
    grown, anchored = figure_of(target, True), figure_of(anchor, True)
    if grown is None or anchored is None:
        return None
    return [grown, anchored, figure_of(used, False)]


def weights_of(data: dict) -> Optional[dict]:
    """Each indicator's ``WEIGHT_KEY`` under ``data``'s ``INDICATORS_KEY``, None with none readable."""
    held = data.get(INDICATORS_KEY)
    if not isinstance(held, dict):
        return None
    found = {}
    for name, cell in held.items():
        weight = figure_of(
            cell.get(WEIGHT_KEY) if isinstance(cell, dict) else None, False
        )
        if weight is not None:
            found[str(name)] = weight
    return found or None


def tranches_of(data: dict) -> Optional[list]:
    """``data``'s ``FOLD_KEY`` and ``STACK_KEY`` lists of records, None unless both are lists."""
    fold, stack = data.get(FOLD_KEY), data.get(STACK_KEY)
    if not isinstance(fold, list) or not isinstance(stack, list):
        return None
    return [
        [dict(one) for one in fold if isinstance(one, dict)],
        [dict(one) for one in stack if isinstance(one, dict)],
    ]


def wire_of(data: dict) -> Optional[list]:
    """``data``'s ``CREDITS_KEY`` figure and ``LEDGER_KEY`` records, None unless both read."""
    credits, ledger = figure_of(data.get(CREDITS_KEY), False), data.get(LEDGER_KEY)
    if credits is None or not isinstance(ledger, list):
        return None
    return [credits, [dict(one) for one in ledger if isinstance(one, dict)]]


def build_of(data: dict) -> Optional[str]:
    """``data``'s ``BUILD_KEY`` text, None where it holds none."""
    held = data.get(BUILD_KEY)
    return held if isinstance(held, str) and held else None


def slippage_of(data: dict) -> Optional[dict]:
    """``data``'s ``SLIPPAGE_KEY`` map, None where it holds none."""
    held = data.get(SLIPPAGE_KEY)
    return dict(held) if isinstance(held, dict) and held else None


#: Each fill and gate value with the reader of its value from one record's map.
READERS: tuple[tuple[str, Callable[[dict], Any]], ...] = (
    (SETTINGS_VALUE, settings_of),
    (TARGET_VALUE, target_of),
    (WEIGHTS_VALUE, weights_of),
    (TRANCHES_VALUE, tranches_of),
    (WIRE_VALUE, wire_of),
    (BUILD_VALUE, build_of),
    (SLIPPAGE_VALUE, slippage_of),
)


def record_values(
    data: dict, at_ms: int, source: str, at_fill: bool
) -> list[RecordedValue]:
    """Each ``READERS`` value one record holds at ``at_ms``, ``FILL_ONLY_VALUES`` only where ``at_fill``."""
    found = []
    for kind, reader in READERS:
        if kind in FILL_ONLY_VALUES and not at_fill:
            continue
        value = reader(data)
        if value:
            found.append(RecordedValue(at_ms, kind, value, source, at_fill))
    return found


def flat_values(settings: Any, at_ms: int, source: str) -> list[RecordedValue]:
    """One full saved settings map as a ``source`` ``SETTINGS_VALUE`` at ``at_ms``, none where it holds no setting."""
    if not isinstance(settings, dict):
        return []
    held = settings_of({SETTINGS_KEY: settings})
    return [RecordedValue(at_ms, SETTINGS_VALUE, held, source)] if held else []


def dated_sets(entries: Any) -> list[tuple[Optional[int], dict]]:
    """Each entry of one A, B and C list as its epoch millisecond, None where undated, and its settings."""
    from .clone.trading.container.fleet_changes import SETTINGS_KEY as SET_KEY
    from .clone.trading.container.fleet_changes import SINCE_KEY

    found: list[tuple[Optional[int], dict]] = []
    for entry in entries if isinstance(entries, list) else []:
        held = entry.get(SET_KEY) if isinstance(entry, dict) else None
        if not isinstance(held, dict):
            continue
        since = figure_of(entry.get(SINCE_KEY), True)
        found.append((None if since is None else int(round(since * MS_PER_S)), held))
    return found


def holds_own_weights(settings: Any) -> bool:
    """True where ``settings`` holds a non-empty ``OWN_WEIGHTS_SETTING`` map."""
    held = settings.get(OWN_WEIGHTS_SETTING) if isinstance(settings, dict) else None
    return isinstance(held, dict) and bool(held)


def own_weights_at(sets: BotSets, config: Any, at_ms: int) -> bool:
    """``holds_own_weights`` of the set ``sets`` holds at ``at_ms``, of ``config`` where it holds none."""
    held = sets.held_at(at_ms)
    return holds_own_weights(config if held is None else held)


def weights_values(
    sets: BotSets, config: Any, lines: Sequence[tuple[int, dict]]
) -> list[RecordedValue]:
    """Each ta_weights line where the bot holds no own weights, and the newest one again where a set clears them."""
    found = [
        RecordedValue(at_ms, WEIGHTS_VALUE, weights, VARIABLES_SOURCE)
        for at_ms, weights in lines
        if not own_weights_at(sets, config, at_ms)
    ]
    oldest = sets.oldest()
    owned = holds_own_weights(config if oldest is None else oldest)
    for at_ms, settings, _source in sorted(sets.dated, key=lambda one: one[0]):
        now = holds_own_weights(settings)
        newest = [weights for line_ms, weights in lines if line_ms <= at_ms]
        if owned and not now and newest:
            found.append(
                RecordedValue(at_ms, WEIGHTS_VALUE, newest[-1], VARIABLES_SOURCE)
            )
        owned = now
    return found


def line_weights(data: dict) -> Optional[dict]:
    """Each indicator's weight under a ta_weights line's ``WEIGHTS_KEY``, None with none readable."""
    held = data.get(WEIGHTS_KEY)
    if not isinstance(held, dict):
        return None
    found = {}
    for name, value in held.items():
        weight = figure_of(value, False)
        if weight is not None:
            found[str(name)] = weight
    return found or None


def ledger_values(row: Any, at_ms: int) -> list[RecordedValue]:
    """One ledger line's row as ``VARIABLES_SOURCE`` values: its grown target, tranches, wire credits and the rest."""
    if not isinstance(row, dict):
        return []
    taken = TARGET_FIELDS + SAVED_STATE_FACT_KEYS
    rest = {name: value for name, value in row.items() if name not in taken}
    held = (
        (TARGET_VALUE, target_of({COMPOUNDING_BLOCK: row})),
        (TRANCHES_VALUE, tranches_of(row)),
        (WIRE_VALUE, wire_of(row)),
        (LEDGER_VALUE, rest),
    )
    return [
        RecordedValue(at_ms, kind, value, VARIABLES_SOURCE)
        for kind, value in held
        if value
    ]


class Collated:
    """Each bot's records as ``collate`` reads them, dropping a fill or gate value one file repeats."""

    def __init__(self, bots: Sequence[str]) -> None:
        self.records: dict[str, list[RecordedValue]] = {bot: [] for bot in bots}
        self._last: dict[tuple[str, str], Any] = {}

    def begin_file(self) -> None:
        """Forget the values ``take`` held, at the start of each file."""
        self._last = {}

    def take(self, bot_id: str, values: Sequence[RecordedValue]) -> None:
        """Keep each of ``values`` from ``CHANGE_SOURCES``, ``at_fill``, or differing from ``bot_id``'s last of its kind."""
        for one in values:
            key = (bot_id, one.kind)
            kept = one.at_fill or one.source in CHANGE_SOURCES
            if not kept and self._last.get(key, _UNSET) == one.value:
                continue
            self._last[key] = one.value
            self.records[bot_id].append(one)


def squeezed(records: Sequence[RecordedValue]) -> list[RecordedValue]:
    """``records`` by ``RecordedValue.order``, each kept where it is ``at_fill``, from ``CHANGE_SOURCES``, or changes a value."""
    kept: list[RecordedValue] = []
    settings: dict = {}
    last: dict[str, Any] = {}
    for one in sorted(records, key=lambda held: held.order):
        held = one.at_fill or one.source in CHANGE_SOURCES
        if one.kind == SETTINGS_VALUE:
            changes = any(
                settings.get(name, _UNSET) != value for name, value in one.value.items()
            )
            settings.update(one.value)
            if not (changes or held):
                continue
        elif not held and last.get(one.kind, _UNSET) == one.value:
            continue
        last[one.kind] = one.value
        kept.append(one)
    return kept


def fill_values(
    history: YtdTradeSource, wanted: dict[str, tuple[str, str]]
) -> Iterator[tuple[str, list[RecordedValue]]]:
    """Each ``FACTS_KEY`` map a piece line of ``wanted`` bots holds, as ``FILL_SOURCE`` values, by bot."""
    markets = set(wanted.values())
    for entry in history.entries():
        if (entry.exchange_id, entry.symbol) not in markets:
            continue
        try:
            raw = (history.root() / entry.file).read_bytes()
        except OSError as exc:
            logger.warning("YTD snapshot: %s could not be read (%s)", entry.file, exc)
            continue
        for line in raw.split(b"\n"):
            if FACTS_MARK not in line:
                continue
            try:
                held = json.loads(line)
            except ValueError:
                continue
            if not isinstance(held, dict) or held.get("kind") != PIECE_KIND:
                continue
            bot_id = str(held.get("bot_id") or "")
            facts = held.get(FACTS_KEY)
            market = (str(held.get("exchange") or ""), str(held.get("symbol") or ""))
            if wanted.get(bot_id) != market or not isinstance(facts, dict):
                continue
            read_s = figure_of(facts.get(READ_AT_KEY), True) or figure_of(
                held.get("timestamp"), True
            )
            if read_s is None:
                continue
            at_ms = int(round(read_s * MS_PER_S))
            yield bot_id, record_values(facts, at_ms, FILL_SOURCE, True)


def gate_values(
    trade_dir: Path,
    exchanges: dict[str, str],
    collated: Collated,
    stop: Callable[[], bool],
) -> bool:
    """Give ``collated`` each ``exchanges`` bot's ``gate_log_files`` rows as ``GATE_SOURCE`` values; True where ``stop`` ended it."""
    marks = {bot.encode(): exchange.encode() for bot, exchange in exchanges.items()}
    for path in gate_log_files(trade_dir):
        if stop():
            return True
        collated.begin_file()
        try:
            with open(path, "rb") as handle:
                for line in handle:
                    bot = quoted_after(line, BOT_MARK)
                    if (
                        bot not in marks
                        or quoted_after(line, EXCHANGE_MARK) != marks[bot]
                    ):
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    data = row.get("data") if isinstance(row, dict) else None
                    at_ms = moment_ms(row.get("timestamp")) if data else 0
                    if not isinstance(data, dict) or at_ms <= 0:
                        continue
                    collated.take(
                        bot.decode(),
                        record_values(data, at_ms, GATE_SOURCE, FIRE_MARK in line),
                    )
        except OSError as exc:
            logger.warning("YTD snapshot: %s could not be read (%s)", path.name, exc)
    return False


def variables_files(trade_dir: Path) -> list[Path]:
    """``VARIABLES_LOG_NAME`` under ``trade_dir`` with each rotated file before it, oldest first."""
    from .clone.core.logging_engine import numbered_backups

    active = Path(trade_dir) / VARIABLES_LOG_NAME
    if not active.parent.is_dir():
        return []
    found = [
        active.with_name(f"{active.name}.{number}")
        for number in numbered_backups(active)
    ]
    return found + ([active] if active.is_file() else [])


def variable_lines(path: Path) -> Iterator[VariableLine]:
    """Each line of one trading variables log file whose ``data`` map and ``timestamp`` read, in file order."""
    from .clone.core.trading_variables import KIND_KEY

    try:
        with open(path, "rb") as handle:
            for raw in handle:
                try:
                    row = json.loads(raw)
                except ValueError:
                    continue
                data = row.get("data") if isinstance(row, dict) else None
                if not isinstance(data, dict):
                    continue
                at_ms = moment_ms(row.get("timestamp"))
                if at_ms <= 0:
                    continue
                yield VariableLine(
                    at_ms,
                    str(data.get(KIND_KEY) or ""),
                    str(row.get("exchange") or ""),
                    str(row.get("bot_id") or ""),
                    data,
                )
    except OSError as exc:
        logger.warning("YTD snapshot: %s could not be read (%s)", path.name, exc)


def bot_line_values(
    one: VariableLine, symbol: str, sets: BotSets
) -> list[RecordedValue]:
    """The values one line naming a bot holds for it; a loaded or settings line's history goes to ``sets``."""
    from .clone.core.trading_variables import (
        LEDGER_LINE,
        LOADED_LINE,
        RULES_LINE,
        RUN_STATE_LINE,
        SETTINGS_LINE,
    )
    from .clone.trading.container.fleet_changes import SETTINGS_HISTORY_KEY

    if one.kind in (LOADED_LINE, SETTINGS_LINE):
        line_ms = one.at_ms if one.kind == LOADED_LINE else 0
        sets.take(one.data.get(SETTINGS_HISTORY_KEY), VARIABLES_SOURCE, line_ms)
        return []
    if one.kind == LEDGER_LINE:
        return ledger_values(one.data.get(LEDGER_LINE), one.at_ms)
    state = one.data.get(RUN_STATE_LINE)
    if one.kind == RUN_STATE_LINE and isinstance(state, str) and state:
        return [RecordedValue(one.at_ms, RUN_STATE_VALUE, state, VARIABLES_SOURCE)]
    rules = one.data.get(RULES_KEY)
    if (
        one.kind == RULES_LINE
        and one.data.get(SYMBOL_KEY) == symbol
        and isinstance(rules, dict)
    ):
        return [RecordedValue(one.at_ms, RULES_VALUE, dict(rules), VARIABLES_SOURCE)]
    return []


def fleet_line_values(
    one: VariableLine,
    wanted: dict[str, tuple[str, str]],
    read: VariablesRead,
    collated: Collated,
) -> None:
    """Give each bot ``one``'s balance or build, and ``read`` its TA Weights, Smart Wires or Dynamic ReWire group."""
    from .clone.core.trading_variables import (
        BALANCE_LINE,
        KIND_KEY,
        LAUNCH_LINE,
        REWIRE_LINE,
        TA_WEIGHTS_LINE,
        WIRES_LINE,
    )
    from .clone.exchange.market_rules_store import base_currency, quote_currency

    payload = {name: value for name, value in one.data.items() if name != KIND_KEY}
    if one.kind == TA_WEIGHTS_LINE:
        weights = line_weights(one.data)
        if weights:
            read.weights.append((one.at_ms, weights))
    elif one.kind == BALANCE_LINE:
        currency = str(one.data.get(CURRENCY_KEY) or "").upper()
        value = [RecordedValue(one.at_ms, BALANCE_VALUE, payload, VARIABLES_SOURCE)]
        for bot_id, (exchange, symbol) in wanted.items():
            legs = {base_currency(symbol).upper(), quote_currency(symbol).upper()}
            if exchange == one.exchange and currency in legs:
                collated.take(bot_id, value)
    elif one.kind == LAUNCH_LINE:
        build = build_of(one.data)
        if build:
            built = [RecordedValue(one.at_ms, BUILD_VALUE, build, VARIABLES_SOURCE)]
            for bot_id in wanted:
                collated.take(bot_id, built)
        group = {name: value for name, value in payload.items() if name != BUILD_KEY}
        if group:
            read.fleet.append(
                RecordedValue(one.at_ms, REWIRE_VALUE, group, VARIABLES_SOURCE)
            )
    elif one.kind in (REWIRE_LINE, WIRES_LINE) and payload:
        kind = REWIRE_VALUE if one.kind == REWIRE_LINE else SMART_WIRES_VALUE
        read.fleet.append(RecordedValue(one.at_ms, kind, payload, VARIABLES_SOURCE))


def read_variables(
    trade_dir: Path,
    wanted: dict[str, tuple[str, str]],
    sets: dict[str, BotSets],
    collated: Collated,
    stop: Callable[[], bool],
) -> VariablesRead:
    """Read each ``variables_files`` line into ``collated``, ``sets`` and the ``VariablesRead`` it answers."""
    files = variables_files(trade_dir)
    read = VariablesRead(
        LogSpan(path=str(Path(trade_dir) / VARIABLES_LOG_NAME), files=len(files))
    )
    for path in files:
        if stop():
            read.stopped = True
            return read
        collated.begin_file()
        for one in variable_lines(path):
            read.span.take(one.at_ms)
            if not one.bot_id:
                fleet_line_values(one, wanted, read, collated)
                continue
            held = wanted.get(one.bot_id)
            if held is None or one.exchange not in ("", held[0]):
                continue
            collated.take(one.bot_id, bot_line_values(one, held[1], sets[one.bot_id]))
    return read


def report_lines(read: SnapshotRead, stopped: bool) -> list[str]:
    """The log and history lines, each value's recorded or unrecorded line, the settings counts, then each value not seated."""
    from .validation import iso_stamp

    count = len(read.records)
    span = read.log
    lines = [STOPPED_TEXT] if stopped else []
    if span.lines:
        lines.append(
            LOG_FORMAT.format(
                lines=span.lines,
                first=iso_stamp(span.first_ms),
                last=iso_stamp(span.last_ms),
                files=span.files,
                path=span.path,
            )
        )
    else:
        lines.append(NO_LOG_FORMAT.format(path=span.path))
    lines.append(HISTORY_FORMAT.format(bots=len(read.with_history), count=count))
    for kind in CARRIED_VALUES:
        held = {
            bot: [
                one.at_ms
                for one in values
                if one.kind == kind and one.source != OLDEST_SOURCE
            ]
            for bot, values in read.records.items()
        }
        moments = [at for values in held.values() for at in values]
        named = {"label": LABELS[kind], "fields": FIELDS[kind], "count": count}
        if not moments:
            lines.append(UNRECORDED_FORMAT.format(**named))
            continue
        lines.append(
            RECORDED_FORMAT.format(
                **named,
                bots=sum(1 for values in held.values() if values),
                first=iso_stamp(min(moments)),
                last=iso_stamp(max(moments)),
            )
        )
    for kind in FLEET_VALUES:
        moments = [one.at_ms for one in read.fleet if one.kind == kind]
        named = {"label": LABELS[kind], "fields": FIELDS[kind]}
        lines.append(
            FLEET_RECORDED_FORMAT.format(
                **named, first=iso_stamp(min(moments)), last=iso_stamp(max(moments))
            )
            if moments
            else FLEET_UNRECORDED_FORMAT.format(**named)
        )
    unrecorded = sum(
        1
        for values in read.records.values()
        if not any(one.kind == SETTINGS_VALUE for one in values)
    )
    if unrecorded:
        lines.append(CURRENT_SETTINGS_FORMAT.format(bots=unrecorded, count=count))
    if read.unchanged:
        lines.append(
            UNCHANGED_SETTINGS_FORMAT.format(bots=len(read.unchanged), count=count)
        )
    if read.changed:
        lines.append(OLDEST_SETTINGS_FORMAT.format(bots=len(read.changed), count=count))
    lines.extend(
        NOT_SEATED_FORMAT.format(label=LABELS[kind], why=why)
        for kind, why in NOT_SEATED.items()
    )
    lines.append(UNSEATED_LEDGER_FORMAT.format(fields=", ".join(UNSEATED_LEDGER)))
    return lines


def snapshot_bytes(read: SnapshotRead, report: list[str]) -> bytes:
    """The ``REPORT_KIND`` line, one ``BOT_KIND`` line per bot, then any ``FLEET_KIND`` line, as compact sorted JSON."""
    lines: list[dict] = [{"kind": REPORT_KIND, "lines": report}]
    lines.extend(
        {"kind": BOT_KIND, "bot_id": bot, "records": [one.row() for one in values]}
        for bot, values in sorted(read.records.items())
    )
    if read.fleet:
        lines.append({"kind": FLEET_KIND, "records": [one.row() for one in read.fleet]})
    return b"".join(
        json.dumps(one, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
        for one in lines
    )


def seated_markets(
    records: Sequence[Any],
) -> tuple[dict[str, tuple[str, str]], dict[str, dict]]:
    """Each seated record's bot as its exchange and symbol, and as the record itself."""
    from .validation import record_market

    wanted: dict[str, tuple[str, str]] = {}
    seated: dict[str, dict] = {}
    for record in records:
        bot_id, exchange, symbol = record_market(record)
        if bot_id:
            wanted[bot_id] = (exchange, symbol)
            seated[bot_id] = record
    return wanted, seated


def collated_read(
    history: YtdTradeSource,
    records: Sequence[Any],
    stop: Callable[[], bool],
) -> tuple[SnapshotRead, bool]:
    """``SnapshotRead`` of ``records``' bots over the fill facts, gate rows, trading variables log and settings history."""
    from .clone.trading.container.fleet_changes import SETTINGS_HISTORY_KEY

    wanted, seated = seated_markets(records)
    collated = Collated(list(wanted))
    for bot_id, values in fill_values(history, wanted):
        collated.take(bot_id, values)
    stopped = gate_values(
        history.trade_dir(),
        {bot: market[0] for bot, market in wanted.items()},
        collated,
        stop,
    )
    sets = {bot: BotSets() for bot in wanted}
    variables = VariablesRead(LogSpan(path=str(history.trade_dir())))
    if not stopped:
        variables = read_variables(history.trade_dir(), wanted, sets, collated, stop)
    with_history = []
    for bot_id, record in seated.items():
        saved = record.get(SETTINGS_HISTORY_KEY) if isinstance(record, dict) else None
        if isinstance(saved, list) and saved:
            sets[bot_id].take(saved, HISTORY_SOURCE)
            with_history.append(bot_id)
    kept: dict[str, list[RecordedValue]] = {}
    for bot_id in wanted:
        config = seated[bot_id].get(CONFIG_KEY)
        collated.take(bot_id, sets[bot_id].values())
        collated.take(bot_id, weights_values(sets[bot_id], config, variables.weights))
        oldest = flat_values(sets[bot_id].oldest(), 0, OLDEST_SOURCE)
        kept[bot_id] = oldest + squeezed(collated.records[bot_id])
    read = SnapshotRead(
        records=kept,
        fleet=squeezed(variables.fleet),
        log=variables.span,
        with_history=tuple(with_history),
        unchanged=tuple(bot for bot in wanted if sets[bot].distinct() == 1),
        changed=tuple(bot for bot in wanted if sets[bot].distinct() > 1),
    )
    return read, stopped or variables.stopped


def collate(
    history: YtdTradeSource,
    records: Sequence[Any],
    path: Path,
    line: Callable[[str], None],
    stop: Callable[[], bool],
) -> dict[str, list[RecordedValue]]:
    """Write the ``collated_read`` of ``records``' bots to ``path`` with ``report_lines``, telling ``line`` each."""
    count = len(seated_markets(records)[0])
    line(START_FORMAT.format(count=count, path=path))
    read, stopped = collated_read(history, records, stop)
    report = report_lines(read, stopped)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(path, snapshot_bytes(read, report))
    except OSError as exc:
        report.append(UNWRITTEN_FORMAT.format(path=path, error=exc))
        try:
            path.unlink(missing_ok=True)
        except OSError as gone:
            logger.warning("YTD snapshot: %s was not removed (%s)", path, gone)
    for text in report:
        line(text)
    return read.records


def value_of(row: Any) -> Optional[RecordedValue]:
    """The ``RecordedValue`` one ``RecordedValue.row`` entry holds, None where it is malformed."""
    if not isinstance(row, list) or len(row) != len(RecordedValue.__dataclass_fields__):
        return None
    at_ms, kind, value, source, at_fill = row
    if type(at_ms) is not int or kind not in CARRIED_VALUES + FLEET_VALUES:
        return None
    return RecordedValue(at_ms, kind, value, str(source), bool(at_fill))


def bot_records(path: Path, bot_id: str) -> tuple[RecordedValue, ...]:
    """``bot_id``'s records in the snapshot at ``path``, by ``RecordedValue.order``; none where either is absent."""
    mark = b'"bot_id":' + json.dumps(bot_id).encode("utf-8")
    try:
        with open(path, "rb") as handle:
            for line in handle:
                if mark not in line:
                    continue
                held = json.loads(line)
                if held.get("kind") != BOT_KIND or held.get("bot_id") != bot_id:
                    continue
                values = (value_of(one) for one in held.get("records") or [])
                found = [one for one in values if one is not None]
                return tuple(sorted(found, key=lambda one: one.order))
    except (OSError, ValueError) as exc:
        logger.warning("YTD snapshot: %s could not be read (%s)", path, exc)
    return ()


def opening_values(kind: str, held: Sequence[RecordedValue]) -> list[RecordedValue]:
    """The ``kind`` values in force at a seat's opening from ``held``, its records at or before it in order."""
    changed = [one for one in held if one.source in CHANGE_SOURCES]
    newest = held[-1]
    if kind == SETTINGS_VALUE:
        merged: dict = {}
        for one in held:
            merged.update(one.value)
        anchor = changed[-1] if changed else newest
        return [
            RecordedValue(anchor.at_ms, kind, merged, anchor.source, anchor.at_fill)
        ]
    if changed and changed[-1] is not newest:
        return [changed[-1], newest]
    return [newest]


def window_points(
    records: Sequence[RecordedValue], start_ms: int, end_ms: int
) -> tuple[RecordedValue, ...]:
    """Per ``SEAT_VALUES`` kind, ``opening_values`` at ``start_ms``, then each record after it to ``end_ms``."""
    before: dict[str, list[RecordedValue]] = {}
    inside: list[RecordedValue] = []
    for one in sorted(records, key=lambda held: held.order):
        if one.at_ms > end_ms:
            break
        if one.kind not in SEAT_VALUES:
            continue
        if one.at_ms > start_ms:
            inside.append(one)
            continue
        before.setdefault(one.kind, []).append(one)
    opening = [
        one for kind, held in before.items() for one in opening_values(kind, held)
    ]
    return tuple(sorted(opening, key=lambda held: held.order) + inside)


def record_reach(held: Sequence[RecordedValue], index: int, end_ms: int) -> int:
    """Where ``held[index]`` stops covering: at once for ``OLDEST_SOURCE``, at the next ``CHANGE_SOURCES`` record for one, else ``RECORD_GAP_MS`` on."""
    one = held[index]
    if one.source == OLDEST_SOURCE:
        return one.at_ms
    if one.source not in CHANGE_SOURCES:
        return one.at_ms + RECORD_GAP_MS
    later = (
        other.at_ms
        for other in held[index + 1 :]
        if other.source in CHANGE_SOURCES and other.at_ms > one.at_ms
    )
    return next(later, end_ms)


def kind_stretches(
    kind: str, held: Sequence[RecordedValue], start_ms: int, end_ms: int
) -> list[ValueStretch]:
    """``kind``'s stretches from ``start_ms`` to ``end_ms``: each record covers to its ``record_reach``, the rest is held."""
    runs: list[list] = []
    for index, one in enumerate(held):
        low = max(one.at_ms, start_ms)
        high = min(record_reach(held, index, end_ms), end_ms)
        if high <= low:
            continue
        if runs and low <= runs[-1][1]:
            runs[-1][1] = max(runs[-1][1], high)
            runs[-1][2].add(one.source)
        else:
            runs.append([low, high, {one.source}])
    found: list[ValueStretch] = []
    cursor = start_ms
    for low, high, sources in runs + [[end_ms, end_ms, set()]]:
        if low > cursor:
            earlier = [one for one in held if one.at_ms < cursor]
            newest = earlier[-1] if earlier else None
            found.append(
                ValueStretch(
                    kind,
                    cursor,
                    low,
                    held_ms=newest.at_ms if newest else 0,
                    held_source=newest.source if newest else "",
                )
            )
        if high > low:
            found.append(ValueStretch(kind, low, high, tuple(sorted(sources))))
        cursor = max(cursor, high)
    return found


def value_stretches(
    points: Sequence[RecordedValue], start_ms: int, end_ms: int
) -> tuple[ValueStretch, ...]:
    """Each of ``SEAT_VALUES``' ``kind_stretches`` over ``points`` from ``start_ms`` to ``end_ms``; none for an empty span."""
    if end_ms <= start_ms:
        return ()
    found: list[ValueStretch] = []
    for kind in SEAT_VALUES:
        held = [one for one in points if one.kind == kind]
        found.extend(kind_stretches(kind, held, start_ms, end_ms))
    return tuple(found)


__all__ = [
    "CARRIED_VALUES",
    "FLEET_VALUES",
    "LABELS",
    "LEDGER_VALUE",
    "OLDEST_SOURCE",
    "RULES_VALUE",
    "RUN_STATE_VALUE",
    "SEAT_VALUES",
    "SETTINGS_VALUE",
    "SNAPSHOT_FILE",
    "TARGET_VALUE",
    "TRANCHES_VALUE",
    "UNSEATED_LEDGER",
    "WEIGHTS_VALUE",
    "WIRE_VALUE",
    "RecordedValue",
    "ValueStretch",
    "bot_records",
    "collate",
    "snapshot_path",
    "value_stretches",
    "window_points",
]
