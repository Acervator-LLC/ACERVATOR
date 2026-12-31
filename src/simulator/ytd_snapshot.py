"""``collate`` writes Live's records of each ``CARRIED_VALUES`` value to ``SNAPSHOT_FILE``; ``window_points`` reads one seat's span."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, Sequence

from .clone.bubble import simulator_folder
from .clone.core.io_utils import atomic_write_bytes
from .clone.core.log_paths import gate_log_files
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
BUILD_VALUE = "build"
SLIPPAGE_VALUE = "slippage_guard"
#: Each value a seat takes, in the order ``report_lines`` names them.
SEAT_VALUES = (SETTINGS_VALUE, TARGET_VALUE, WEIGHTS_VALUE, TRANCHES_VALUE, WIRE_VALUE)
#: Each value the snapshot carries: ``SEAT_VALUES``, then the build and slippage guard no seat takes.
CARRIED_VALUES = SEAT_VALUES + (BUILD_VALUE, SLIPPAGE_VALUE)
#: The values ``record_values`` reads only from a record written at a fill.
FILL_ONLY_VALUES = (SLIPPAGE_VALUE,)

#: What ``report_lines`` calls each of ``CARRIED_VALUES``.
LABELS = {
    SETTINGS_VALUE: "the settings",
    TARGET_VALUE: "the grown Target Balance",
    WEIGHTS_VALUE: "the TA Weights",
    TRANCHES_VALUE: "the Stack and Fold Tranches",
    WIRE_VALUE: "the wire credits",
    BUILD_VALUE: "the build that placed each order, carried and not seated",
    SLIPPAGE_VALUE: "the book spread the slippage guard read, carried and not seated",
}

#: The record fields each of ``CARRIED_VALUES`` is read from.
FIELDS = {
    SETTINGS_VALUE: (
        "facts.settings, the flags of scrum_fixture and fold_fixture, "
        "compounding_snapshot.max_target_growth_pct and profit_folding_active, "
        "and tick_exit"
    ),
    TARGET_VALUE: (
        "compounding_snapshot.target_balance, anchor_target_balance and "
        "fold_cycle_cap_consumed"
    ),
    WEIGHTS_VALUE: "the weight of each indicator under indicators",
    TRANCHES_VALUE: "facts.fold_tranches and facts.stack_tranches",
    WIRE_VALUE: "facts.pending_wire_credits and facts.pending_wire_ledger",
    BUILD_VALUE: "facts.build",
    SLIPPAGE_VALUE: "slippage_guard, at each fill",
}

#: Each variable a Live bot trades on that no record of Live's holds over time, with what it is.
NOT_RECORDED = (
    (
        "the A, B and C settings",
        "each bot's last three sets of settings with the moment each took effect",
    ),
    (
        "the other settings between fills",
        "each change of a setting no gate row holds, with its moment",
    ),
    (
        "the phantom settings",
        "phantoms_enabled, phantom_timeframes and lock_candle_count",
    ),
    ("the balances", "the venue's free, used and total of each currency a bot reads"),
    (
        "the units a bot holds and the rest of its ledger",
        "main_lots, entry_price, surplus_past_cap_usd, hedge_bal and each other "
        "ledger field beside the tranches and wire credits",
    ),
    ("the run state", "whether each bot ran, paused, stopped or sat idle"),
    ("the Smart Wires and wire ledgers", "each wire and each bot's wire ledger"),
    ("the Dynamic ReWire group", "the group of bots Dynamic ReWire wires"),
    (
        "the venue rules Live read",
        "each market's minimum size, size and price steps and minimum cost",
    ),
)

FILL_SOURCE = "fill record"
GATE_SOURCE = "gate row"
#: The order two records of one moment are seated in, so a ``FILL_SOURCE`` record holds.
SOURCE_ORDER = {GATE_SOURCE: 0, FILL_SOURCE: 1}

#: The saved settings a seat never writes: the bot's market, kind and anchor, and its own weights.
UNSEATED_SETTINGS = (
    "exchange_id",
    "symbol",
    "target_asset",
    "base_currency",
    "mode",
    "asset_class",
    ANCHOR_SETTING,
    "own_ta_weights",
)

COMPOUNDING_BLOCK = "compounding_snapshot"
#: The ``COMPOUNDING_BLOCK`` fields of a ``TARGET_VALUE``: grown target, anchor, the cycle's growth used.
TARGET_FIELDS = ("target_balance", "anchor_target_balance", "fold_cycle_cap_consumed")
INDICATORS_KEY = "indicators"
WEIGHT_KEY = "weight"
SLIPPAGE_KEY = "slippage_guard"
FOLD_KEY, STACK_KEY, CREDITS_KEY, LEDGER_KEY = SAVED_STATE_FACT_KEYS

FIRE_MARK = b'"trade_action":"'
FACTS_MARK = b'"' + FACTS_KEY.encode() + b'":{'
PIECE_KIND = "piece"
MS_PER_S = 1000

#: A stretch longer than this with no record of a value reads as none recorded.
RECORD_GAP_MS = 86_400_000

#: The ``kind`` of the report line and of each bot's line in ``SNAPSHOT_FILE``.
REPORT_KIND = "report"
BOT_KIND = "bot"

START_FORMAT = "YTD snapshot: reading Live's records of {count} bot(s) into {path}."
RECORDED_FORMAT = (
    "YTD snapshot: {label}, read from {fields}, is recorded for {bots} of "
    "{count} bot(s), from {first} to {last} UTC."
)
UNRECORDED_FORMAT = (
    "YTD snapshot: {label}, read from {fields}, is recorded for none of "
    "{count} bot(s)."
)
NOT_RECORDED_FORMAT = (
    "YTD snapshot: {label}, {what}, is not recorded over time in Live's "
    "records, so no seat holds it."
)
CURRENT_SETTINGS_FORMAT = (
    "YTD snapshot: {bots} of {count} bot(s) hold no recorded settings, so each "
    "runs its current settings for the whole span."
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


def snapshot_path() -> Path:
    """``SNAPSHOT_FILE`` in ``simulator_folder``."""
    return simulator_folder() / SNAPSHOT_FILE


def settings_of(data: dict) -> dict:
    """Each ``ROW_FLAGS`` flag, ``ROW_FIGURES`` figure, interval and ``SETTINGS_KEY`` setting ``data`` holds, less ``UNSEATED_SETTINGS``."""
    found: dict = {}
    for name, block, field in ROW_FLAGS:
        flag = block_field(data, block, field)
        if type(flag) is bool:
            found[name] = flag
    for name, block, field, zero_refused in ROW_FIGURES:
        figure = figure_of(block_field(data, block, field), zero_refused)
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


#: Each of ``CARRIED_VALUES`` with the reader of its value from one record's map.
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


class Collated:
    """Each bot's records as ``collate`` reads them, dropping a value one file repeats."""

    def __init__(self, bots: Sequence[str]) -> None:
        self.records: dict[str, list[RecordedValue]] = {bot: [] for bot in bots}
        self._last: dict[tuple[str, str], Any] = {}

    def begin_file(self) -> None:
        """Forget the values ``take`` held, at the start of each file."""
        self._last = {}

    def take(self, bot_id: str, values: Sequence[RecordedValue]) -> None:
        """Keep each of ``values`` that is ``at_fill`` or differs from ``bot_id``'s last one of its kind."""
        for one in values:
            key = (bot_id, one.kind)
            if not one.at_fill and self._last.get(key, _UNSET) == one.value:
                continue
            self._last[key] = one.value
            self.records[bot_id].append(one)


def squeezed(records: Sequence[RecordedValue]) -> list[RecordedValue]:
    """``records`` by ``RecordedValue.order``, each kept where it is ``at_fill`` or changes a value in force."""
    kept: list[RecordedValue] = []
    settings: dict = {}
    last: dict[str, Any] = {}
    for one in sorted(records, key=lambda held: held.order):
        if one.kind == SETTINGS_VALUE:
            changes = any(
                settings.get(name, _UNSET) != value for name, value in one.value.items()
            )
            settings.update(one.value)
            if not (changes or one.at_fill):
                continue
        elif not one.at_fill and last.get(one.kind, _UNSET) == one.value:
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


def report_lines(records: dict[str, list[RecordedValue]], stopped: bool) -> list[str]:
    """Each ``CARRIED_VALUES`` value's ``RECORDED_FORMAT`` or ``UNRECORDED_FORMAT`` line over ``records``, then ``NOT_RECORDED``."""
    from .validation import iso_stamp

    count = len(records)
    lines = [STOPPED_TEXT] if stopped else []
    for kind in CARRIED_VALUES:
        held = {
            bot: [one.at_ms for one in values if one.kind == kind]
            for bot, values in records.items()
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
    unchanged = sum(
        1
        for values in records.values()
        if not any(one.kind == SETTINGS_VALUE for one in values)
    )
    if unchanged:
        lines.append(CURRENT_SETTINGS_FORMAT.format(bots=unchanged, count=count))
    lines.extend(
        NOT_RECORDED_FORMAT.format(label=label, what=what)
        for label, what in NOT_RECORDED
    )
    return lines


def snapshot_bytes(records: dict[str, list[RecordedValue]], report: list[str]) -> bytes:
    """The ``REPORT_KIND`` line, then one ``BOT_KIND`` line per bot of ``records``, as compact sorted JSON."""
    lines = [{"kind": REPORT_KIND, "lines": report}]
    lines.extend(
        {"kind": BOT_KIND, "bot_id": bot, "records": [one.row() for one in values]}
        for bot, values in sorted(records.items())
    )
    return b"".join(
        json.dumps(one, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
        for one in lines
    )


def collate(
    history: YtdTradeSource,
    bots: Sequence[tuple[str, str, str]],
    path: Path,
    line: Callable[[str], None],
    stop: Callable[[], bool],
) -> dict[str, list[RecordedValue]]:
    """Write each of ``bots``' records in ``history`` to ``path`` with ``report_lines``, telling ``line`` each."""
    wanted = {bot_id: (exchange, symbol) for bot_id, exchange, symbol in bots if bot_id}
    line(START_FORMAT.format(count=len(wanted), path=path))
    collated = Collated(list(wanted))
    for bot_id, values in fill_values(history, wanted):
        collated.take(bot_id, values)
    stopped = gate_values(
        history.trade_dir(),
        {bot: market[0] for bot, market in wanted.items()},
        collated,
        stop,
    )
    records = {bot: squeezed(values) for bot, values in collated.records.items()}
    report = report_lines(records, stopped)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(path, snapshot_bytes(records, report))
    except OSError as exc:
        report.append(UNWRITTEN_FORMAT.format(path=path, error=exc))
        try:
            path.unlink(missing_ok=True)
        except OSError as gone:
            logger.warning("YTD snapshot: %s was not removed (%s)", path, gone)
    for text in report:
        line(text)
    return records


def value_of(row: Any) -> Optional[RecordedValue]:
    """The ``RecordedValue`` one ``RecordedValue.row`` entry holds, None where it is malformed."""
    if not isinstance(row, list) or len(row) != len(RecordedValue.__dataclass_fields__):
        return None
    at_ms, kind, value, source, at_fill = row
    if type(at_ms) is not int or kind not in CARRIED_VALUES:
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


def window_points(
    records: Sequence[RecordedValue], start_ms: int, end_ms: int
) -> tuple[RecordedValue, ...]:
    """Per ``SEAT_VALUES`` kind, the value in force at ``start_ms``, then each record after it to ``end_ms``."""
    before: dict[str, RecordedValue] = {}
    inside: list[RecordedValue] = []
    for one in sorted(records, key=lambda held: held.order):
        if one.at_ms > end_ms:
            break
        if one.kind not in SEAT_VALUES:
            continue
        if one.at_ms > start_ms:
            inside.append(one)
            continue
        held = before.get(one.kind)
        if one.kind == SETTINGS_VALUE and held is not None:
            merged = {**held.value, **one.value}
            before[one.kind] = RecordedValue(
                one.at_ms, one.kind, merged, one.source, one.at_fill
            )
            continue
        before[one.kind] = one
    opening = sorted(before.values(), key=lambda held: held.order)
    return tuple(opening + inside)


def kind_stretches(
    kind: str, held: Sequence[RecordedValue], start_ms: int, end_ms: int
) -> list[ValueStretch]:
    """``kind``'s stretches from ``start_ms`` to ``end_ms``: each record covers ``RECORD_GAP_MS``, the rest is held."""
    runs: list[list] = []
    for one in held:
        low, high = max(one.at_ms, start_ms), min(one.at_ms + RECORD_GAP_MS, end_ms)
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
    "LABELS",
    "SEAT_VALUES",
    "SETTINGS_VALUE",
    "SNAPSHOT_FILE",
    "TARGET_VALUE",
    "TRANCHES_VALUE",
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
