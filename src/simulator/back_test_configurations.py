"""``BackTestConfiguration``, a Back Test setup, kept by ``save_configuration`` and read by ``read_configurations``."""

from __future__ import annotations

import json
import math
import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from .price_paths import PathSetting, path_setting
from .sim_options import NOISE_HIGH_FIELD, NOISE_LOW_FIELD, PATH_COUNT_FIELD

CONFIGURATIONS_FILE = "back_test_configurations.json"
CONFIGURATIONS_KEY = "configurations"
SCRATCH_SUFFIX = ".tmp"

USER_SOURCE = "user"
VALIDATION_SOURCE = "validation"
SOURCE_TEXT = {USER_SOURCE: "saved by you", VALIDATION_SOURCE: "injected by Validation"}
#: The ``name`` of the bots on show, a setup nobody saved.
UNSAVED_NAME = ""
NAME_FORMAT = "Back Test Configuration {number}"
FIRST_NUMBER = 1

NAME_KEY = "name"
SOURCE_KEY = "source"
EXCHANGE_KEY = "exchange_id"
RECORDS_KEY = "records"
WIRES_KEY = "wires"
LEDGERS_KEY = "ledgers"
PATHS_KEY = "paths"
WEIGHTS_KEY = "ta_weights"
BOT_ID_KEY = "bot_id"
SETTINGS_KEY = "config"
#: The ``BackTestConfiguration`` field each row key names where the two differ.
FIELD_OF_KEY = {WEIGHTS_KEY: "weights"}

SAVE_TEXT = "Save Back Test Configuration"
FIELD_REFUSED_FORMAT = "its {field} is not {kind}: {value!r}"
KINDS = {
    NAME_KEY: "a text",
    SOURCE_KEY: "one of " + ", ".join(SOURCE_TEXT),
    EXCHANGE_KEY: "an exchange's name",
    RECORDS_KEY: "one or more bot records, each with its bot id and its settings",
    WIRES_KEY: "a list of Smart Wire rows",
    LEDGERS_KEY: "a list of wire ledger rows",
    PATHS_KEY: "a count of price paths and a noise range",
    WEIGHTS_KEY: "each indicator's name and a finite weight",
}
SAVED_NAME_KIND = "a name that is not blank"
SAVED_FORMAT = (
    "{name}, {source}, is saved as a Back Test Configuration in {path}: {bots} "
    "bot(s) on {exchange}, {count} price path(s), and noise from {low:g} to "
    "{high:g} percent.{replaced}"
)
REPLACED_TEXT = " It replaces the earlier configuration of that name."
UNSAVED_FORMAT = "{name} is not saved as a Back Test Configuration: {reason}."
NO_NAME_TEXT = "it has no name"
UNREAD_FORMAT = "The Back Test Configurations in {path} could not be read ({error})"
NOT_A_LIST_TEXT = f"it holds no list under {CONFIGURATIONS_KEY}"
ROW_FAULT_FORMAT = "entry {number}: {error}"
UNREAD_ROWS_FORMAT = (
    "{count} Back Test Configuration(s) in {path} could not be read: {faults}"
)
CHOICE_FORMAT = (
    "{name}, {source}: {bots} bot(s) on {exchange}, {count} price path(s), "
    "noise {low:g} to {high:g} percent"
)
NO_BOT_FORMAT = SAVE_TEXT + ": no bot is held on {exchange}, so nothing is saved."
SAVE_CANCELLED_TEXT = SAVE_TEXT + " was cancelled, and nothing is saved."
SIDE_BY_SIDE_FORMAT = (
    "Back Test: {first} and {second} run side by side over the same {count} "
    "price path(s), with noise from {low:g} to {high:g} percent. The run's "
    "report sets the units each ends every path with beside the other's."
)


def is_record(value: object) -> bool:
    """True where ``value`` is a dict holding a text ``BOT_ID_KEY`` and a dict ``SETTINGS_KEY``."""
    return (
        isinstance(value, dict)
        and isinstance(value.get(BOT_ID_KEY), str)
        and bool(value[BOT_ID_KEY])
        and isinstance(value.get(SETTINGS_KEY), dict)
    )


def is_weights(value: object) -> bool:
    """True where ``value`` is a dict of text names to finite ints or floats."""
    return isinstance(value, dict) and all(
        isinstance(name, str) and type(weight) in (int, float) and math.isfinite(weight)
        for name, weight in value.items()
    )


def is_rows(value: object) -> bool:
    """True where ``value`` is a tuple of dicts."""
    return isinstance(value, tuple) and all(isinstance(one, dict) for one in value)


@dataclass(frozen=True)
class BackTestConfiguration:
    """A Back Test setup: its ``name``, ``source``, bots' ``records`` on ``exchange_id``, Smart Wires, ``paths`` and ``weights``."""

    name: str
    source: str
    exchange_id: str
    records: tuple
    wires: tuple
    ledgers: tuple
    paths: PathSetting
    weights: dict

    def __post_init__(self) -> None:
        """Refuse, with ``FIELD_REFUSED_FORMAT``, the first field ``field_fault`` names."""
        named = field_fault(self)
        if named:
            raise ValueError(
                FIELD_REFUSED_FORMAT.format(
                    field=named,
                    kind=KINDS[named],
                    value=getattr(self, FIELD_OF_KEY.get(named, named)),
                )
            )


def field_fault(setup: BackTestConfiguration) -> str:
    """The row key of the first field of ``setup`` that holds a wrong value, else an empty text."""
    checks = (
        (NAME_KEY, type(setup.name) is str),
        (SOURCE_KEY, setup.source in SOURCE_TEXT),
        (EXCHANGE_KEY, type(setup.exchange_id) is str and bool(setup.exchange_id)),
        (
            RECORDS_KEY,
            isinstance(setup.records, tuple)
            and bool(setup.records)
            and all(is_record(one) for one in setup.records),
        ),
        (WIRES_KEY, is_rows(setup.wires)),
        (LEDGERS_KEY, is_rows(setup.ledgers)),
        (PATHS_KEY, type(setup.paths) is PathSetting),
        (WEIGHTS_KEY, is_weights(setup.weights)),
    )
    return next((key for key, holds in checks if not holds), "")


def configurations_path() -> Path:
    """``CONFIGURATIONS_FILE`` in the Simulator's own folder, resolved on each call."""
    from .clone.bubble import simulator_folder

    return simulator_folder() / CONFIGURATIONS_FILE


def setup_row(setup: BackTestConfiguration) -> dict:
    """The JSON row ``save_configuration`` writes for ``setup``."""
    return {
        NAME_KEY: setup.name,
        SOURCE_KEY: setup.source,
        EXCHANGE_KEY: setup.exchange_id,
        RECORDS_KEY: list(setup.records),
        WIRES_KEY: list(setup.wires),
        LEDGERS_KEY: list(setup.ledgers),
        PATHS_KEY: {
            PATH_COUNT_FIELD: setup.paths.count,
            NOISE_LOW_FIELD: setup.paths.low_pct,
            NOISE_HIGH_FIELD: setup.paths.high_pct,
        },
        WEIGHTS_KEY: dict(setup.weights),
    }


def tuple_of(value: Any) -> Any:
    """``value`` as a tuple where it is a list, else ``value`` unchanged."""
    return tuple(value) if isinstance(value, list) else value


def setup_of(row: object) -> BackTestConfiguration:
    """The ``BackTestConfiguration`` a ``setup_row`` row holds, else ``ValueError`` naming its wrong field."""
    held: dict[str, Any] = row if isinstance(row, dict) else {}
    name = held.get(NAME_KEY)
    if type(name) is not str or not name.strip():
        raise ValueError(
            FIELD_REFUSED_FORMAT.format(
                field=NAME_KEY, kind=SAVED_NAME_KIND, value=name
            )
        )
    paths = held.get(PATHS_KEY)
    stored = paths if isinstance(paths, dict) else {}
    setting = path_setting(
        stored.get(PATH_COUNT_FIELD),
        stored.get(NOISE_LOW_FIELD),
        stored.get(NOISE_HIGH_FIELD),
    )
    return BackTestConfiguration(
        name=name,
        source=held.get(SOURCE_KEY),
        exchange_id=held.get(EXCHANGE_KEY),
        records=tuple_of(held.get(RECORDS_KEY)),
        wires=tuple_of(held.get(WIRES_KEY)),
        ledgers=tuple_of(held.get(LEDGERS_KEY)),
        paths=setting,
        weights=held.get(WEIGHTS_KEY),
    )


@dataclass(frozen=True)
class SavedRead:
    """What ``read_configurations`` found: each ``BackTestConfiguration`` in file order, and the ``fault`` of any unread part."""

    configurations: tuple = ()
    fault: str = ""


def read_configurations(path: Optional[Path] = None) -> SavedRead:
    """Each ``setup_of`` row in ``path``, else ``configurations_path``; none where the file is missing."""
    where = Path(path) if path is not None else configurations_path()
    try:
        held = json.loads(where.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return SavedRead()
    except (OSError, ValueError) as exc:
        return SavedRead(fault=UNREAD_FORMAT.format(path=where, error=exc))
    rows = held.get(CONFIGURATIONS_KEY) if isinstance(held, dict) else None
    if not isinstance(rows, list):
        return SavedRead(fault=UNREAD_FORMAT.format(path=where, error=NOT_A_LIST_TEXT))
    found: list[BackTestConfiguration] = []
    faults: list[str] = []
    for number, row in enumerate(rows, FIRST_NUMBER):
        try:
            found.append(setup_of(row))
        except ValueError as exc:
            faults.append(ROW_FAULT_FORMAT.format(number=number, error=exc))
    fault = ""
    if faults:
        fault = UNREAD_ROWS_FORMAT.format(
            count=len(faults), path=where, faults="; ".join(faults)
        )
    return SavedRead(tuple(found), fault)


def saved_line(setup: BackTestConfiguration, where: Path, replaced: bool) -> str:
    """``SAVED_FORMAT`` of ``setup`` in ``where``, with ``REPLACED_TEXT`` where ``replaced``."""
    return SAVED_FORMAT.format(
        name=setup.name,
        source=SOURCE_TEXT[setup.source],
        path=where,
        bots=len(setup.records),
        exchange=setup.exchange_id,
        count=setup.paths.count,
        low=setup.paths.low_pct,
        high=setup.paths.high_pct,
        replaced=REPLACED_TEXT if replaced else "",
    )


def save_configuration(
    setup: BackTestConfiguration, path: Optional[Path] = None
) -> tuple[str, str]:
    """Write ``setup`` to ``path``, else ``configurations_path``, over any of its name; answer the tab's line and level."""
    from .directed_back_test import dropped
    from .run_process import LINE_LEVEL, WARNING_LEVEL

    where = Path(path) if path is not None else configurations_path()
    if not setup.name.strip():
        return UNSAVED_FORMAT.format(name=SAVE_TEXT, reason=NO_NAME_TEXT), WARNING_LEVEL
    held = read_configurations(where)
    if held.fault:
        return UNSAVED_FORMAT.format(name=setup.name, reason=held.fault), WARNING_LEVEL
    replaced = any(one.name == setup.name for one in held.configurations)
    kept = [setup if one.name == setup.name else one for one in held.configurations]
    if not replaced:
        kept.append(setup)
    scratch = where.with_name(where.name + SCRATCH_SUFFIX)
    try:
        text = json.dumps(
            {CONFIGURATIONS_KEY: [setup_row(one) for one in kept]}, indent=1
        )
        where.parent.mkdir(parents=True, exist_ok=True)
        scratch.write_text(text + "\n", encoding="utf-8", newline="\n")
        os.replace(scratch, where)
    except (OSError, TypeError, ValueError) as exc:
        dropped(scratch)
        return UNSAVED_FORMAT.format(name=setup.name, reason=exc), WARNING_LEVEL
    return saved_line(setup, where, replaced), LINE_LEVEL


def free_name(taken: Sequence[str]) -> str:
    """The first ``NAME_FORMAT`` name from ``FIRST_NUMBER`` up that ``taken`` does not hold."""
    held = set(taken)
    number = FIRST_NUMBER
    while NAME_FORMAT.format(number=number) in held:
        number += 1
    return NAME_FORMAT.format(number=number)


def choice_text(setup: BackTestConfiguration) -> str:
    """``CHOICE_FORMAT`` of ``setup``, its entry in the chooser's Configuration list."""
    return CHOICE_FORMAT.format(
        name=setup.name,
        source=SOURCE_TEXT[setup.source],
        bots=len(setup.records),
        exchange=setup.exchange_id,
        count=setup.paths.count,
        low=setup.paths.low_pct,
        high=setup.paths.high_pct,
    )


def fleet_setup(
    fleet: Any,
    bots: Sequence[Any],
    exchange_id: str,
    paths: PathSetting,
    name: str = UNSAVED_NAME,
) -> BackTestConfiguration:
    """The user's setup: ``bots``' records and Smart Wires in ``fleet``, ``paths`` and ``run_weights``, under ``name``."""
    from .back_test import run_weights

    return BackTestConfiguration(
        name=name,
        source=USER_SOURCE,
        exchange_id=str(exchange_id),
        records=tuple(
            named_record(fleet.record_for(one.bot_id), one.bot_id) for one in bots
        ),
        wires=tuple(fleet.wire_rows()),
        ledgers=tuple(fleet.wire_ledger_rows()),
        paths=paths,
        weights=run_weights(),
    )


def named_record(record: object, bot_id: str) -> dict:
    """A copy of ``record``, empty where it is no dict, with ``BOT_ID_KEY`` set to ``bot_id``."""
    held = dict(record) if isinstance(record, dict) else {}
    held[BOT_ID_KEY] = str(bot_id)
    return held


def injected_setup(experimental: Any) -> BackTestConfiguration:
    """``experimental``'s record under its name, with no Smart Wire, ``back_test_paths`` and ``run_weights``."""
    from .back_test import run_weights
    from .sim_options import back_test_paths
    from .validation import record_market

    record = named_record(experimental.record, experimental.proposal.bot_id)
    return BackTestConfiguration(
        name=str(experimental.name),
        source=VALIDATION_SOURCE,
        exchange_id=record_market(record)[1],
        records=(record,),
        wires=(),
        ledgers=(),
        paths=back_test_paths(),
        weights=run_weights(),
    )


def inject(experimental: Any) -> tuple[str, str]:
    """``save_configuration`` of ``injected_setup`` of a Validation push's ``experimental``; the tab's line and level."""
    from .run_process import WARNING_LEVEL

    try:
        setup = injected_setup(experimental)
    except ValueError as exc:
        name = str(getattr(experimental, "name", SAVE_TEXT))
        return UNSAVED_FORMAT.format(name=name, reason=exc), WARNING_LEVEL
    return save_configuration(setup)


def setup_bots(setup: BackTestConfiguration) -> list:
    """Each record of ``setup`` as the ``SimBot`` that ``record_bot`` makes of it."""
    from .fleet_source import record_bot

    return [bot for bot in map(record_bot, setup.records) if bot is not None]


def seated_setup(setup: BackTestConfiguration, note: Any) -> Optional[Any]:
    """``setup`` with the records of the ``setup_bots`` that ``split_starts`` keeps, each refusal's ``refusal_line`` handed to ``note``; None when it keeps none."""
    from dataclasses import replace

    from ..trading.coin_holder import START_RUN_PATH, refusal_line, split_starts

    kept, refused = split_starts((), setup_bots(setup))
    for bot, holder in refused:
        note(refusal_line(START_RUN_PATH, bot, holder))
    if not refused:
        return setup
    if not kept:
        return None
    kept_ids = {bot.bot_id for bot in kept}
    return replace(
        setup,
        records=tuple(
            one for one in setup.records if str(one.get(BOT_ID_KEY)) in kept_ids
        ),
    )


def run_setups(pick: Any, shown: Any, note: Any) -> tuple:
    """``pick``'s first setup through ``seated_setup``, with its second on the first's ``paths`` or None; empty where either keeps no bot.

    ``shown`` makes the setup of the bots on show, which ``pick`` names with no saved configuration.
    """
    from dataclasses import replace

    first = seated_setup(pick.configuration or shown(), note)
    if first is None:
        return ()
    if not pick.side_by_side:
        return first, None
    second = seated_setup(pick.second or shown(), note)
    if second is None:
        return ()
    return first, replace(second, paths=first.paths)


def setup_name(setup: BackTestConfiguration) -> str:
    """``setup.name``, or ``configuration_pair.SHOWN_NAME`` for the bots on show."""
    from .configuration_pair import SHOWN_NAME

    return setup.name or SHOWN_NAME


def side_by_side_line(
    first: BackTestConfiguration, second: BackTestConfiguration
) -> str:
    """``SIDE_BY_SIDE_FORMAT`` of ``first`` and ``second`` on ``first.paths``."""
    return SIDE_BY_SIDE_FORMAT.format(
        first=setup_name(first),
        second=setup_name(second),
        count=first.paths.count,
        low=first.paths.low_pct,
        high=first.paths.high_pct,
    )


def run_job(
    setup: BackTestConfiguration,
    tablet_root: object,
    funding: str,
    stats_every_s: float,
    second: Optional[BackTestConfiguration] = None,
) -> Any:
    """The Back Test ``RunJob`` of ``setup`` over ``tablet_root``, named for ``setup.name``, its ``second`` the ``run_job`` of ``second`` on ``setup.paths``."""
    from dataclasses import replace

    from .fleet_source import MODE_BACK_TEST
    from .run_process import BACK_TEST_RUNNER, RunJob, WireRows

    beside = None
    if second is not None:
        beside = run_job(
            replace(second, paths=setup.paths), tablet_root, funding, stats_every_s
        )
    return RunJob(
        second=beside,
        runner=BACK_TEST_RUNNER,
        run=MODE_BACK_TEST,
        tablet_root=str(tablet_root),
        bots=tuple(setup_bots(setup)),
        exchange_id=setup.exchange_id,
        funding=str(funding),
        wires=WireRows(setup.wires, setup.ledgers),
        stats_every_s=float(stats_every_s),
        records=setup.records,
        weights=dict(setup.weights),
        paths=setup.paths,
        configuration=setup.name,
    )
