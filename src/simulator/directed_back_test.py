"""``configuration_of`` makes a pushed ``Proposal`` an ``ExperimentalConfiguration``, and ``run`` runs it on the Simulator's copy."""

from __future__ import annotations

import json
import logging
import os
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

logger = logging.getLogger("acervator.simulator.directed_back_test")

#: The name of the run on the tab's lines and in ``RunJob.run``.
RUN_TEXT = "Validation Directed Back Test"
PUSH_TEXT = "Push to Back Test"
NAME_FORMAT = "Experimental Configuration ID{number:04d}"

REGISTER_FILE = "experimental_configurations.json"
LAST_NUMBER_KEY = "last_number"
REGISTER_SCRATCH_SUFFIX = ".tmp"

#: The file in the Simulator's own folder that keeps the last finished Validation run's proposals.
KEPT_FILE = "validation_proposals.json"
RUN_ID_KEY = "run_id"
PROPOSALS_KEY = "proposals"
TAPES_KEY = "tapes"
KEPT_FORMAT = (
    "Validation run {run_id}: {count} proposal(s) kept in {path} for " + PUSH_TEXT + "."
)
UNKEPT_FORMAT = (
    "Validation run {run_id}: its proposals were not kept in {path} ({error}); "
    + PUSH_TEXT
    + " reads no proposal until a Validation run's proposals are kept."
)
STALE_FORMAT = " An earlier set stays in that file ({error})."
READ_FORMAT = (
    PUSH_TEXT + " reads {count} proposal(s) of Validation run {run_id} from {path}."
)
ABSENT_FORMAT = PUSH_TEXT + ": {path} keeps no Validation run's proposals."
UNREAD_FORMAT = PUSH_TEXT + " reads no proposal: {path} could not be read ({error})."
OTHER_RUN_FORMAT = (
    PUSH_TEXT + " reads no proposal: {path} keeps Validation run {held}, not {ended}."
)
UNLOGGED_FORMAT = "{line} The Simulator's own log took no line ({error})."
FIELD_FAULT_FORMAT = "its {name} is missing or of the wrong kind"

#: The two values of a change row's ``kind``.
WEIGHT_CHANGE = "weight"
SETTING_CHANGE = "setting"
#: The key of a seated record that holds its settings.
SETTINGS_KEY = "config"
#: The copy's ``BotConfig`` field that ``changed_settings`` writes each ``WEIGHT_CHANGE`` into.
OWN_WEIGHTS_SETTING = "own_ta_weights"

NOT_VALIDATION_TEXT = "the Sim tab is not in Validation mode"
IN_FLIGHT_TEXT = "a run is in flight"
NOT_OF_RUN_TEXT = "no finished Validation run on this tab holds that proposal"
NO_RECORD_FORMAT = "the Validation run holds no seated record and span for {bot_id}"
UNKNOWN_CHANGE_FORMAT = "its change {name} is of the unknown kind {kind}"
NOT_AN_INDICATOR_FORMAT = "its weight change names no indicator of the copy: {names}"
NOT_A_NUMBER_TEXT = "its last number is not a whole number"
REGISTER_UNREAD_FORMAT = "the register {path} could not be read ({error})"
REGISTER_UNWRITTEN_FORMAT = "the register {path} could not be written ({error})"
NO_CONFIGURATION_TEXT = (
    "a Directed Back Test starts only from a Validation proposal, and this job "
    "holds no Experimental Configuration"
)
NO_READING_TEXT = "its worker sent no reading"

NO_PROPOSAL_TEXT = (
    f"{PUSH_TEXT}: no finished Validation run on this tab holds a proposal. Run "
    "Validation first."
)
PUSH_CANCELLED_TEXT = f"{PUSH_TEXT} cancelled."
PUSH_REFUSED_FORMAT = PUSH_TEXT + " refused: {reason}."
PUSHED_FORMAT = (
    "{run}: {name} pushed to the Back Test from Validation run "
    "{validation_run}: {proposal}."
)

CHANGE_FORMAT = "{name} from {held} to {proposed}"
PROPOSAL_FORMAT = (
    "{bot_id} ({symbol}): the {trade} missed at the candle of {at} UTC: {changes}"
)

HEAD_FORMAT = "{run} (run {run_id}): {name}"
START_FORMAT = "{head}: from Validation run {validation_run}: {proposal}."
TAPES_FORMAT = (
    "{head}: {bot_id} runs on the Simulator's copy over its Stone Tablets in "
    "{root}, from {start} to {end} UTC, with the Validation run's budget of "
    "${budget:,.2f}; the History data's fills are laid over the run as its "
    "baseline, and the bot trades in each candle where the record holds none."
)
UNFINISHED_FORMAT = "{head}: {bot_id} did not run to its end: {reason}."
TRADES_FORMAT = (
    "{head}: the copy made {sales} sale(s) and {buys} buy(s), {beyond} of them "
    "where the record holds none, and it holds {held:.8g} units at its end; the "
    "History data holds {live_sales} sale(s) and {live_buys} buy(s) for "
    "{bot_id} over the same span, and with them the YTD holds {live_held:.8g} "
    "units; the copy holds {difference:+.8g} units against the YTD."
)
TAKEN_FORMAT = (
    "{head}: a re-zero the record does not hold: a {side} of {units:.8g} at "
    "{price:.8g} at {at} UTC."
)
CYCLE_FORMAT = (
    "{head}: in the missed cycle, from {start} to {end} UTC, the copy made "
    "{count} fill(s){first}."
)
FIRST_FILL_FORMAT = ", the first a {side} of {units:.8g} at {price:.8g} at {at} UTC"
MISSES_FORMAT = (
    "{head}: {cycles} market cycle(s), {missed} with no fill, and {misses} "
    "potential re-zero miss(es); the Validation run read {was_cycles}, "
    "{was_missed} and {was_misses}."
)
MISSES_UNREAD_FORMAT = "{head}: its re-zero misses are not read: {reason}."
ROWS_LINE_FORMAT = "{head}: each row is in the Simulator's own log."

#: One row ``log_row`` writes: the run's id, the configuration's name, the row's kind and its JSON.
ROW_LOG_FORMAT = "Validation Directed Back Test (run %s): %s %s %s"
CONFIGURATION_ROW = "configuration"
RESULT_ROW = "result"
TAKEN_ROW = "taken"

#: The keys of ``BotMisses.row`` that ``MISSES_FORMAT`` reads.
CYCLES_KEY = "cycles"
MISSED_KEY = "missed_cycles"
MISSES_KEY = "misses"


class PushRefused(ValueError):
    """Why ``configuration_of`` or ``next_number`` made no ``ExperimentalConfiguration``."""


def changes_text(changes: Sequence[dict]) -> str:
    """``CHANGE_FORMAT`` of each row of ``changes``, joined by semicolons."""
    return "; ".join(
        CHANGE_FORMAT.format(
            name=one["name"], held=one["held"], proposed=one["proposed"]
        )
        for one in changes
    )


@dataclass(frozen=True)
class Proposal:
    """One missed ``trade`` of ``bot_id`` at ``candle_ms`` of its cycle, and each change row proposed for it."""

    bot_id: str
    symbol: str
    trade: str
    side: str
    candle_ms: int
    cycle_start_ms: int
    cycle_end_ms: int
    changes: tuple

    def text(self) -> str:
        """``PROPOSAL_FORMAT`` of this ``Proposal``, with ``changes_text`` of its ``changes``."""
        from .validation import iso_stamp

        return PROPOSAL_FORMAT.format(
            bot_id=self.bot_id,
            symbol=self.symbol,
            trade=self.trade,
            at=iso_stamp(self.candle_ms),
            changes=changes_text(self.changes),
        )


@dataclass(frozen=True)
class RunTapes:
    """What a Validation run read for its proposed bots: ``tablet_root``, ``start_s``, ``budget_usd``, and each bot's record, span and ``BotMisses.row``."""

    tablet_root: str
    start_s: Optional[float]
    budget_usd: float
    records: dict
    spans: dict
    read: dict


@dataclass(frozen=True)
class ExperimentalConfiguration:
    """Configuration ``number``: ``proposal``'s changes in its bot's ``record``, with the span and tapes of ``validation_run``."""

    number: int
    validation_run: str
    proposal: Proposal
    record: dict
    start_ms: int
    end_ms: int
    tablet_root: str
    start_s: Optional[float]
    budget_usd: float
    read: dict

    @property
    def name(self) -> str:
        """``NAME_FORMAT`` of ``number``."""
        return NAME_FORMAT.format(number=self.number)


@dataclass(frozen=True)
class DirectedRun:
    """One Directed Back Test: its ``run_id``, its configuration's ``name`` and the ``lines`` the tab draws."""

    run_id: str
    name: str
    lines: tuple = ()
    stopped: bool = False
    report: Any = None


@dataclass(frozen=True)
class KeptProposals:
    """A finished Validation run's ``run_id``, its ``proposals`` and their ``tapes``, as ``kept_path`` holds them."""

    run_id: str
    proposals: tuple
    tapes: Optional[RunTapes]


@dataclass(frozen=True)
class KeptRead:
    """What ``read_kept`` found: the ``KeptProposals`` or None, and the tab's ``line`` at its ``level``."""

    kept: Optional[KeptProposals]
    line: str
    level: str


def register_path() -> Path:
    """``REGISTER_FILE`` in the Simulator's own folder, resolved on each call."""
    from .clone.bubble import simulator_folder

    return simulator_folder() / REGISTER_FILE


def next_number(path: Optional[Path] = None) -> int:
    """One above ``LAST_NUMBER_KEY`` of ``path``, else of ``register_path``, written there before it answers."""
    where = Path(path) if path is not None else register_path()
    try:
        held = json.loads(where.read_text(encoding="utf-8"))
    except FileNotFoundError:
        held = {}
    except (OSError, ValueError) as exc:
        raise PushRefused(REGISTER_UNREAD_FORMAT.format(path=where, error=exc)) from exc
    last = held.get(LAST_NUMBER_KEY, 0) if isinstance(held, dict) else None
    if type(last) is not int or last < 0:
        raise PushRefused(
            REGISTER_UNREAD_FORMAT.format(path=where, error=NOT_A_NUMBER_TEXT)
        )
    number = last + 1
    scratch = where.with_name(where.name + REGISTER_SCRATCH_SUFFIX)
    try:
        where.parent.mkdir(parents=True, exist_ok=True)
        scratch.write_text(
            json.dumps({LAST_NUMBER_KEY: number}) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        os.replace(scratch, where)
    except OSError as exc:
        raise PushRefused(
            REGISTER_UNWRITTEN_FORMAT.format(path=where, error=exc)
        ) from exc
    return number


def kept_path() -> Path:
    """``KEPT_FILE`` in the Simulator's own folder, resolved on each call."""
    from .clone.bubble import simulator_folder

    return simulator_folder() / KEPT_FILE


def kept_bytes(
    run_id: str, proposals: Sequence[Proposal], tapes: Optional[RunTapes]
) -> bytes:
    """The JSON object of ``run_id``, each of ``proposals`` and ``tapes``, as ``keep`` writes it."""
    from dataclasses import asdict

    data = {
        RUN_ID_KEY: str(run_id),
        PROPOSALS_KEY: [asdict(one) for one in proposals],
        TAPES_KEY: None if tapes is None else asdict(tapes),
    }
    return (json.dumps(data, indent=1) + "\n").encode("utf-8")


def dropped(path: Path) -> str:
    """Remove ``path`` where it stands; answer why it still stands, else an empty text."""
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        return str(exc)
    return ""


def keep(
    run_id: str,
    proposals: Sequence[Proposal],
    tapes: Optional[RunTapes],
    path: Optional[Path] = None,
) -> tuple[str, str]:
    """Write ``kept_bytes`` over ``path``, else ``kept_path``, answering its line and level; a failed write removes the older set."""
    from .run_process import LINE_LEVEL, WARNING_LEVEL

    where = Path(path) if path is not None else kept_path()
    scratch = where.with_name(where.name + REGISTER_SCRATCH_SUFFIX)
    try:
        data = kept_bytes(run_id, proposals, tapes)
        where.parent.mkdir(parents=True, exist_ok=True)
        scratch.write_bytes(data)
        os.replace(scratch, where)
    except (OSError, TypeError, ValueError) as exc:
        dropped(scratch)
        line = UNKEPT_FORMAT.format(run_id=run_id, path=where, error=exc)
        stale = dropped(where)
        if stale:
            line += STALE_FORMAT.format(error=stale)
        return line, WARNING_LEVEL
    count = len(proposals)
    return KEPT_FORMAT.format(run_id=run_id, count=count, path=where), LINE_LEVEL


def field_of(row: Any, name: str, kinds: tuple) -> Any:
    """``row[name]`` where ``row`` is a dict holding it as exactly one of ``kinds``, else ``ValueError`` naming ``name``."""
    if not isinstance(row, dict) or name not in row or type(row[name]) not in kinds:
        raise ValueError(FIELD_FAULT_FORMAT.format(name=name))
    return row[name]


def change_of(row: Any) -> dict:
    """``row`` as a change row ``changed_settings`` reads: a known ``kind``, a text ``name``, ``held`` and ``proposed``."""
    kind = field_of(row, "kind", (str,))
    field_of(row, "name", (str,))
    if kind == WEIGHT_CHANGE:
        field_of(row, "proposed", (float, int))
    elif kind != SETTING_CHANGE:
        raise ValueError(FIELD_FAULT_FORMAT.format(name="kind"))
    for name in ("held", "proposed"):
        if name not in row:
            raise ValueError(FIELD_FAULT_FORMAT.format(name=name))
    return dict(row)


def proposal_of(row: Any) -> Proposal:
    """One row of ``PROPOSALS_KEY`` as a ``Proposal``, each field of its own kind, else ``ValueError``."""
    return Proposal(
        bot_id=field_of(row, "bot_id", (str,)),
        symbol=field_of(row, "symbol", (str,)),
        trade=field_of(row, "trade", (str,)),
        side=field_of(row, "side", (str,)),
        candle_ms=field_of(row, "candle_ms", (int,)),
        cycle_start_ms=field_of(row, "cycle_start_ms", (int,)),
        cycle_end_ms=field_of(row, "cycle_end_ms", (int,)),
        changes=tuple(change_of(one) for one in field_of(row, "changes", (list,))),
    )


def span_of(row: Any) -> tuple:
    """One span of ``RunTapes.spans``: two whole numbers of milliseconds, else ``ValueError``."""
    if (
        type(row) is not list
        or len(row) != 2
        or any(type(one) is not int for one in row)
    ):
        raise ValueError(FIELD_FAULT_FORMAT.format(name="spans"))
    return (row[0], row[1])


def dicts_of(row: Any, name: str) -> dict:
    """``row[name]``: a dict holding one dict for each bot id, else ``ValueError``."""
    held = field_of(row, name, (dict,))
    if any(type(one) is not dict for one in held.values()):
        raise ValueError(FIELD_FAULT_FORMAT.format(name=name))
    return held


def tapes_of(row: Any) -> Optional[RunTapes]:
    """The value of ``TAPES_KEY`` as ``RunTapes``, None where it is null, else ``ValueError``."""
    if row is None:
        return None
    start_s = field_of(row, "start_s", (float, int, type(None)))
    spans = field_of(row, "spans", (dict,))
    return RunTapes(
        tablet_root=field_of(row, "tablet_root", (str,)),
        start_s=None if start_s is None else float(start_s),
        budget_usd=float(field_of(row, "budget_usd", (float, int))),
        records=dicts_of(row, "records"),
        spans={bot_id: span_of(one) for bot_id, one in spans.items()},
        read=dicts_of(row, "read"),
    )


def kept_of(data: Any) -> KeptProposals:
    """The JSON object ``keep`` wrote, as ``KeptProposals``, else ``ValueError`` naming the first field out of kind."""
    rows = field_of(data, PROPOSALS_KEY, (list,))
    return KeptProposals(
        run_id=field_of(data, RUN_ID_KEY, (str,)),
        proposals=tuple(proposal_of(one) for one in rows),
        tapes=tapes_of(field_of(data, TAPES_KEY, (dict, type(None)))),
    )


def run_log_path() -> Path:
    """The Simulator's ``RUN_LOG_FILE`` in its log set, where each run's process writes it."""
    from .clone.bubble import LOG_ROOT_NAME, simulator_home
    from .sim_bus import RUN_LOG_FILE, SIMULATOR_DIR

    return simulator_home() / LOG_ROOT_NAME / SIMULATOR_DIR / RUN_LOG_FILE


def logged_line(line: str, level: str, path: Optional[Path] = None) -> str:
    """Append ``line`` at ``level`` to ``path``, else ``run_log_path``, as runs write it; answer ``line`` and any refusal."""
    from .run_process import LINE_LEVELS
    from .sim_bus import RUN_LINE_FORMAT

    where = Path(path) if path is not None else run_log_path()
    name = logging.getLevelName(LINE_LEVELS.get(level, logging.INFO))
    record = logging.makeLogRecord({"msg": line, "levelname": name})
    text = logging.Formatter(RUN_LINE_FORMAT).format(record)
    try:
        where.parent.mkdir(parents=True, exist_ok=True)
        with open(where, "a", encoding="utf-8", errors="replace", newline=None) as log:
            log.write(text + "\n")
    except OSError as exc:
        return UNLOGGED_FORMAT.format(line=line, error=exc)
    return line


def read_kept(ended_run: Optional[str] = None, path: Optional[Path] = None) -> KeptRead:
    """The set ``path``, else ``kept_path``, keeps, refused where ``ended_run`` names another run; ``logged_line`` writes its line."""
    from .run_process import LINE_LEVEL, WARNING_LEVEL

    where = Path(path) if path is not None else kept_path()
    kept: Optional[KeptProposals] = None
    level = WARNING_LEVEL
    try:
        held = kept_of(json.loads(where.read_text(encoding="utf-8")))
    except FileNotFoundError:
        line, level = ABSENT_FORMAT.format(path=where), LINE_LEVEL
    except (OSError, ValueError) as exc:
        line = UNREAD_FORMAT.format(path=where, error=exc)
    else:
        if ended_run is not None and held.run_id != ended_run:
            line = OTHER_RUN_FORMAT.format(
                path=where, held=held.run_id, ended=ended_run
            )
        else:
            kept, level = held, LINE_LEVEL
            count = len(held.proposals)
            line = READ_FORMAT.format(count=count, run_id=held.run_id, path=where)
    return KeptRead(kept, logged_line(line, level), level)


def changed_settings(settings: dict, changes: Sequence[dict]) -> dict:
    """``settings`` with each ``SETTING_CHANGE`` at its name and each ``WEIGHT_CHANGE`` in ``OWN_WEIGHTS_SETTING``, and nothing else moved."""
    held = dict(settings)
    weights = dict(held.get(OWN_WEIGHTS_SETTING) or {})
    for one in changes:
        kind, name = one["kind"], str(one["name"])
        if kind == WEIGHT_CHANGE:
            weights[name] = float(one["proposed"])
        elif kind == SETTING_CHANGE:
            held[name] = one["proposed"]
        else:
            raise PushRefused(UNKNOWN_CHANGE_FORMAT.format(name=name, kind=kind))
    if weights:
        held[OWN_WEIGHTS_SETTING] = weights
    return held


def configuration_of(
    run: Any, proposal: Proposal, take_number: Callable[[], int] = next_number
) -> ExperimentalConfiguration:
    """The ``ExperimentalConfiguration`` of ``proposal``, which ``run.proposals`` must hold, numbered by ``take_number``."""
    tapes = getattr(run, "tapes", None)
    held = tuple(getattr(run, "proposals", ()) or ())
    if not isinstance(tapes, RunTapes) or proposal not in held:
        raise PushRefused(NOT_OF_RUN_TEXT)
    record = tapes.records.get(proposal.bot_id)
    span = tapes.spans.get(proposal.bot_id)
    if not isinstance(record, dict) or span is None:
        raise PushRefused(NO_RECORD_FORMAT.format(bot_id=proposal.bot_id))
    settings = record.get(SETTINGS_KEY)
    if not isinstance(settings, dict):
        raise PushRefused(NO_RECORD_FORMAT.format(bot_id=proposal.bot_id))
    changed = dict(record)
    changed[SETTINGS_KEY] = changed_settings(settings, proposal.changes)
    return ExperimentalConfiguration(
        number=take_number(),
        validation_run=str(run.run_id),
        proposal=proposal,
        record=changed,
        start_ms=int(span[0]),
        end_ms=int(span[1]),
        tablet_root=tapes.tablet_root,
        start_s=tapes.start_s,
        budget_usd=tapes.budget_usd,
        read=dict(tapes.read.get(proposal.bot_id) or {}),
    )


def job_of(configuration: ExperimentalConfiguration, stats_every_s: float) -> Any:
    """The ``RunJob`` whose ``DIRECTED_RUNNER`` runs ``configuration`` through ``run``."""
    from .run_process import DIRECTED_RUNNER, RunJob

    return RunJob(
        runner=DIRECTED_RUNNER,
        run=RUN_TEXT,
        tablet_root=configuration.tablet_root,
        plan=configuration,
        stats_every_s=float(stats_every_s),
    )


def pushed_line(configuration: ExperimentalConfiguration) -> str:
    """``PUSHED_FORMAT`` of ``configuration``, the tab's line at a push."""
    return PUSHED_FORMAT.format(
        run=RUN_TEXT,
        name=configuration.name,
        validation_run=configuration.validation_run,
        proposal=configuration.proposal.text(),
    )


def closed_by(trades: Sequence[Any], end_ms: int) -> list:
    """Each of ``trades`` whose candle closes by ``end_ms``."""
    from .validation import CANDLE_MS

    return [one for one in trades if one.candle_ms + CANDLE_MS <= end_ms]


def units_moved(fills: Sequence[Any]) -> float:
    """The units ``fills`` add: each buy's ``units`` less each sale's."""
    from .validation import BUY

    return float(sum(one.units if one.side == BUY else -one.units for one in fills))


def side_count(fills: Sequence[Any], side: str) -> int:
    """How many of ``fills`` are on ``side``."""
    return sum(1 for one in fills if one.side == side)


def cycle_line(head: str, proposal: Proposal, made: Sequence[Any]) -> str:
    """``CYCLE_FORMAT`` of the fills of ``made`` inside ``proposal``'s cycle, naming the first."""
    from .validation import iso_stamp, side_word

    inside = [
        one
        for one in made
        if proposal.cycle_start_ms <= one.at_ms < proposal.cycle_end_ms
    ]
    first = ""
    if inside:
        first = FIRST_FILL_FORMAT.format(
            side=side_word(inside[0].side),
            units=inside[0].units,
            price=inside[0].price,
            at=iso_stamp(inside[0].at_ms),
        )
    return CYCLE_FORMAT.format(
        head=head,
        start=iso_stamp(proposal.cycle_start_ms),
        end=iso_stamp(proposal.cycle_end_ms),
        count=len(inside),
        first=first,
    )


def misses_line(head: str, was: dict, read: Any) -> str:
    """``MISSES_FORMAT`` of ``read`` beside the Validation run's row ``was``, or ``MISSES_UNREAD_FORMAT`` with ``read.reason``."""
    if read is None or read.reason:
        reason = NO_READING_TEXT if read is None else str(read.reason)
        return MISSES_UNREAD_FORMAT.format(head=head, reason=reason)
    return MISSES_FORMAT.format(
        head=head,
        cycles=read.cycles,
        missed=read.missed,
        misses=len(read.misses),
        was_cycles=was.get(CYCLES_KEY),
        was_missed=was.get(MISSED_KEY),
        was_misses=was.get(MISSES_KEY),
    )


def result_row(outcome: Any, recorded: Sequence[Any]) -> dict:
    """The ``RESULT_ROW`` of ``outcome``: its fills and units held beside the History data's ``recorded`` fills."""
    from .validation import BUY, SELL, iso_stamp

    made = list(outcome.made)
    return {
        "reached": iso_stamp(outcome.reached_ms),
        "sales": side_count(made, SELL),
        "buys": side_count(made, BUY),
        "beyond_record": len(outcome.beyond),
        "units_moved": units_moved(made),
        "units_held": float(outcome.units_held),
        "history_sales": side_count(recorded, SELL),
        "history_buys": side_count(recorded, BUY),
        "history_units_moved": units_moved(recorded),
        "history_units_held": float(outcome.units_opened) + units_moved(recorded),
    }


def taken_row(fill: Any) -> dict:
    """The ``TAKEN_ROW`` of ``fill``, a ``SeatResult.beyond`` fill: its time, side, units and price."""
    from .validation import iso_stamp

    return {
        "at": iso_stamp(fill.at_ms),
        "side": fill.side,
        "units": fill.units,
        "price": fill.price,
    }


def taken_line(head: str, fill: Any) -> str:
    """``TAKEN_FORMAT`` of ``fill``, a ``SeatResult.beyond`` fill."""
    from .validation import iso_stamp, side_word

    return TAKEN_FORMAT.format(
        head=head,
        side=side_word(fill.side),
        units=fill.units,
        price=fill.price,
        at=iso_stamp(fill.at_ms),
    )


def result_lines(
    head: str,
    configuration: ExperimentalConfiguration,
    outcome: Any,
    row: dict,
) -> list[str]:
    """The lines of one finished run: its end line, ``TRADES_FORMAT``, each ``taken_line``, ``cycle_line``, ``misses_line`` and ``ROWS_LINE_FORMAT``."""
    lines = [outcome.end_line] if outcome.end_line else []
    lines.append(
        TRADES_FORMAT.format(
            head=head,
            bot_id=configuration.proposal.bot_id,
            sales=row["sales"],
            buys=row["buys"],
            beyond=row["beyond_record"],
            held=row["units_held"],
            live_sales=row["history_sales"],
            live_buys=row["history_buys"],
            live_held=row["history_units_held"],
            difference=row["units_held"] - row["history_units_held"],
        )
    )
    lines.extend(taken_line(head, one) for one in outcome.beyond)
    lines.append(cycle_line(head, configuration.proposal, outcome.made))
    lines.append(misses_line(head, configuration.read, outcome.misses))
    lines.append(ROWS_LINE_FORMAT.format(head=head))
    return lines


def configuration_row(configuration: ExperimentalConfiguration) -> dict:
    """The ``CONFIGURATION_ROW`` of ``configuration``: its number, its Validation run, its proposal and its settings."""
    from .validation import iso_stamp

    proposal = configuration.proposal
    return {
        "number": configuration.number,
        "validation_run": configuration.validation_run,
        "bot_id": proposal.bot_id,
        "symbol": proposal.symbol,
        "trade": proposal.trade,
        "candle_at": iso_stamp(proposal.candle_ms),
        "span": [iso_stamp(configuration.start_ms), iso_stamp(configuration.end_ms)],
        "budget_usd": configuration.budget_usd,
        "changes": list(proposal.changes),
        "settings": configuration.record.get(SETTINGS_KEY),
    }


def log_row(run_id: str, name: str, kind: str, row: dict) -> None:
    """Write ``row`` as one ``ROW_LOG_FORMAT`` line of ``kind`` to ``logger``."""
    logger.info(ROW_LOG_FORMAT, run_id, name, kind, json.dumps(row, default=str))


def run(
    job: Any,
    send: Callable[..., None],
    stop: threading.Event,
    writer: Any,
    shipper: Any,
) -> DirectedRun:
    """Run ``job.plan`` in one ``bot_workers`` worker with its recorded fills laid over, and answer its ``DirectedRun``."""
    from . import bot_workers, rezero_misses, validation
    from .run_process import (
        COPY_PROGRESS_EVERY_S,
        LINE,
        LINE_LEVEL,
        UNLAUNCHED_TEXT,
        WARNING_LEVEL,
    )
    from .sim_bus import BACK_TEST, new_run_id
    from .tablet_check import iso_minute
    from .ytd_trade_source import YtdTradeSource

    configuration = job.plan
    proposal = configuration.proposal
    bot_id = proposal.bot_id
    name = configuration.name
    run_id = new_run_id(BACK_TEST)
    head = HEAD_FORMAT.format(run=RUN_TEXT, run_id=run_id, name=name)

    def tell(text: str, level: str = LINE_LEVEL) -> None:
        send(LINE, text, level)

    tell(
        START_FORMAT.format(
            head=head,
            validation_run=configuration.validation_run,
            proposal=proposal.text(),
        )
    )
    tell(
        TAPES_FORMAT.format(
            head=head,
            bot_id=bot_id,
            root=configuration.tablet_root,
            start=iso_minute(configuration.start_ms),
            end=iso_minute(configuration.end_ms),
            budget=configuration.budget_usd,
        )
    )
    log_row(run_id, name, CONFIGURATION_ROW, configuration_row(configuration))
    from .clone.trading.ta_engine import DEFAULT_WEIGHTS

    strangers = [
        str(one["name"])
        for one in proposal.changes
        if one["kind"] == WEIGHT_CHANGE and one["name"] not in DEFAULT_WEIGHTS
    ]
    if strangers:
        reason = NOT_AN_INDICATOR_FORMAT.format(names=", ".join(strangers))
        tell(
            UNFINISHED_FORMAT.format(head=head, bot_id=bot_id, reason=reason),
            WARNING_LEVEL,
        )
        return DirectedRun(run_id, name, stopped=stop.is_set())
    booked = validation.bot_trades(YtdTradeSource(), [configuration.record])
    trades = closed_by(booked.get(bot_id, []), configuration.end_ms)
    found = bot_workers.run_side_by_side(
        [
            bot_workers.WorkerJob(
                run_name=run_id,
                record=configuration.record,
                trades=tuple(trades),
                tablet_root=configuration.tablet_root,
                live_rows=(),
                start_s=configuration.start_s,
                budget_usd=configuration.budget_usd,
                fills_beyond_record=True,
            )
        ],
        1,
        writer,
        tell,
        stop,
        shipper,
        bot_workers.SideProgress(tell, 1, COPY_PROGRESS_EVERY_S),
        send,
    )
    outcome = found.get(bot_id, UNLAUNCHED_TEXT)
    unrun = ""
    if not isinstance(outcome, bot_workers.SeatResult):
        unrun = str(outcome)
    elif not outcome.end_line:
        unrun = str(getattr(outcome.misses, "reason", "") or NO_READING_TEXT)
    if unrun:
        tell(
            UNFINISHED_FORMAT.format(head=head, bot_id=bot_id, reason=unrun),
            WARNING_LEVEL,
        )
        return DirectedRun(run_id, name, stopped=stop.is_set())
    recorded = [one for one in trades if one.candle_ms >= configuration.start_ms]
    row = result_row(outcome, recorded)
    lines = result_lines(head, configuration, outcome, row)
    for text in lines:
        logger.info("%s", text)
    log_row(run_id, name, RESULT_ROW, row)
    for one in outcome.beyond:
        log_row(run_id, name, TAKEN_ROW, taken_row(one))
    if outcome.misses is not None:
        rezero_misses.log_rows(run_id, [outcome.misses])
    return DirectedRun(run_id, name, tuple(lines), stop.is_set())
