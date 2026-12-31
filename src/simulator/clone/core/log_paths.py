"""src/core/log_paths.py — Single-source-of-truth for the two runtime roots.

``resolve_state_root`` names the operational state tree and ``resolve_log_root``
names the log tree, so no caller composes either directory name. Each bucket
function reads ``resolve_log_root`` on every call and creates its directory.
"""

import os
from pathlib import Path
from typing import Optional
from src.simulator.clone.bubble import simulator_home

LOG_ROOT_ENV = "ACERVATOR_CRASH_LOG_ROOT"
"""The variable naming the directory ``resolve_log_root`` returns when set."""


def resolve_log_root() -> Path:
    """Return the log root ``LOG_ROOT_ENV`` names, else ``~/.acervator_logs``.

    An empty ``LOG_ROOT_ENV`` counts as unset, and ``resolve_log_root``
    creates nothing.
    """
    override = os.environ.get(LOG_ROOT_ENV)
    return Path(override) if override else simulator_home() / ".acervator_logs"


STATE_DIR_NAME = ".acervator"
"""The home-relative directory name ``resolve_state_root`` returns."""


def resolve_state_root() -> Path:
    """Return ``STATE_DIR_NAME`` under the home directory, creating nothing.

    ``src/core/encryption.py, in master_key_path`` resolves the sealed master
    key file through ``resolve_state_root``.
    """
    return simulator_home() / STATE_DIR_NAME


FLEET_FILE_NAME = "bot_state.json"
"""The fleet file name ``resolve_fleet_path`` joins under a state root."""

PRESET_FILE_NAME = "bot_presets.json"
"""The Preset store's file name ``resolve_preset_path`` joins under a state root."""


def _state_file(name: str, state_root: Optional[Path]) -> Path:
    """Return ``name`` under ``state_root``, else under ``resolve_state_root``,
    creating nothing."""
    root = Path(state_root) if state_root is not None else resolve_state_root()
    return root / name


def resolve_fleet_path(state_root: Optional[Path] = None) -> Path:
    """Return ``FLEET_FILE_NAME`` under ``state_root``, else under
    ``resolve_state_root``, creating nothing."""
    return _state_file(FLEET_FILE_NAME, state_root)


def resolve_preset_path(state_root: Optional[Path] = None) -> Path:
    """Return ``PRESET_FILE_NAME`` under ``state_root``, else under
    ``resolve_state_root``, creating nothing."""
    return _state_file(PRESET_FILE_NAME, state_root)


FIRST_LAUNCH_FILE_NAME = "first_launch.json"
"""The first-launch file name ``resolve_first_launch_path`` joins under a state root."""


def resolve_first_launch_path(state_root: Optional[Path] = None) -> Path:
    """Return ``FIRST_LAUNCH_FILE_NAME`` under ``state_root``, else under
    ``resolve_state_root``, creating nothing."""
    return _state_file(FIRST_LAUNCH_FILE_NAME, state_root)


FLEET_BACKUP_SUFFIX = ".backup.json"
"""The suffix ``resolve_fleet_backup_path`` puts on ``FLEET_FILE_NAME``."""


def resolve_fleet_backup_path(state_root: Optional[Path] = None) -> Path:
    """Return the backup beside ``resolve_fleet_path(state_root)``, creating nothing."""
    return resolve_fleet_path(state_root).with_suffix(FLEET_BACKUP_SUFFIX)


def get_log_root() -> Path:
    """Return the root ``resolve_log_root`` names, created by ``mkdir`` when missing."""
    root = resolve_log_root()
    root.mkdir(parents=True, exist_ok=True)
    return root


def get_activity_dir() -> Path:
    """``activity/`` bucket — platform faults (subsystem-level NDJSON).

    Reserved for a queued activity writer; nothing writes here yet. Dir
    created up front so the layout is observable from the operator's
    file browser the moment the platform runs.
    """
    p = resolve_log_root() / "activity"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_api_dir() -> Path:
    """``api/`` bucket — exchange + REST call NDJSON (subset of platform faults).

    ``src.exchange.api_logger.APIFailureStore`` writes
    ``api_failures.ndjson`` here. Dir created up front for the same
    observability reason as ``activity/``.
    """
    p = resolve_log_root() / "api"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_console_dir() -> Path:
    """``console/`` bucket — stdout/stderr/tracebacks/crash bundles.

    The auto-prune mechanism in ``acervator_watchdog.py::prune_postmortem_bundles``
    keeps this bucket bounded. Existing console-prune logic continues to
    handle this bucket unchanged.
    """
    p = resolve_log_root() / "console"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_trade_dir() -> Path:
    """``trade/`` bucket — trade events + per-tick gate decisions (PERSISTENT).

    Treated as the long-term parity ground truth. Size-based rotation
    only; no age-prune to ensure long windows remain queryable by the
    sim parity tool and operator-facing dashboards.

    Sub-files written here:
      * ``trade.log``        — every executed trade (existing pipeline)
      * ``orders.log``       — every step of every order, ``ORDER_LOG_NAME``
      * ``trading_variables.log`` — each change a bot trades by, ``VARIABLES_LOG_NAME``
      * ``gate/<exchange>/<sector>/gate.log`` — every gate decision
      * ``pnl/<day>.ndjson`` — daily PnL snapshots (existing PnLCascade)
    """
    p = resolve_log_root() / "trade"
    p.mkdir(parents=True, exist_ok=True)
    return p


ORDER_LOG_NAME = "orders.log"
"""The ``trade/`` file holding one line per step of every order, sent to closed."""

VARIABLES_LOG_NAME = "trading_variables.log"
"""The ``trade/`` file holding one line per change to a variable a Live bot trades by."""

GATE_DIR_NAME = "gate"
"""The ``trade/`` subdir holding one directory per exchange."""

GATE_LOG_NAME = "gate.log"
"""The active gate log inside one exchange-and-sector directory."""

GATE_ARCHIVE_DIR_NAME = "archive"
"""The subdir holding gate records carried over from the pre-split layout.

``NDJSONWriter`` never rotates these files and nothing prunes them, because
they are recorded decisions behind real fills rather than a running stream.
"""

UNNAMED_SEGMENT = "unnamed"
"""The path segment a gate record with no exchange or no sector lands under."""

_SEGMENT_KEEP = frozenset("abcdefghijklmnopqrstuvwxyz0123456789-_")

SEGMENT_MAX_CHARS = 64
"""Characters ``path_segment`` keeps, well inside the 255 a directory name takes.

The longest sector name is thirteen characters and the longest venue id is under
twenty, so no name the platform holds reaches this.
"""


def path_segment(value: object) -> str:
    """``value`` as one lowercase directory name, or ``UNNAMED_SEGMENT``.

    Every character outside ``_SEGMENT_KEEP`` becomes an underscore and
    ``SEGMENT_MAX_CHARS`` bounds the length, so a venue id or a sector name
    cannot reach a parent directory, a drive, or a name the filesystem refuses.
    """
    text = str(value or "").strip().lower()
    folded = "".join(one if one in _SEGMENT_KEEP else "_" for one in text)
    return folded.strip("_")[:SEGMENT_MAX_CHARS].strip("_") or UNNAMED_SEGMENT


def gate_root(trade_dir: Optional[Path] = None) -> Path:
    """The ``gate/`` directory under ``trade_dir``, or under ``get_trade_dir()``.

    Creates nothing, so a reader can enumerate a layout no bot has written
    into yet.
    """
    base = Path(trade_dir) if trade_dir is not None else get_trade_dir()
    return base / GATE_DIR_NAME


def gate_log_dir(
    exchange: object,
    asset_class: object,
    trade_dir: Optional[Path] = None,
) -> Path:
    """The directory one exchange-and-sector's gate records live in, created.

    ``LogManager._gate_writer_for`` resolves a writer through this, so every
    bot on one venue trading one sector appends to a single file.
    """
    p = gate_root(trade_dir) / path_segment(exchange) / path_segment(asset_class)
    p.mkdir(parents=True, exist_ok=True)
    return p


def gate_log_path(
    exchange: object,
    asset_class: object,
    trade_dir: Optional[Path] = None,
) -> Path:
    """The active gate log one exchange-and-sector's decisions append to."""
    return gate_log_dir(exchange, asset_class, trade_dir) / GATE_LOG_NAME


def gate_archive_dir(
    exchange: object,
    asset_class: object,
    trade_dir: Optional[Path] = None,
) -> Path:
    """The archive directory of one exchange-and-sector bucket, created."""
    p = gate_log_dir(exchange, asset_class, trade_dir) / GATE_ARCHIVE_DIR_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


def legacy_gate_logs(trade_dir: Optional[Path] = None) -> list[Path]:
    """The pre-split ``trade/gate.log`` and its rotations, oldest first.

    ``migrate_legacy_gate_logs`` empties this list on the first run of a
    build carrying the split layout; until then every reader still reads
    these files, so a decision recorded before the split stays readable.
    """
    base = Path(trade_dir) if trade_dir is not None else get_trade_dir()
    active = base / GATE_LOG_NAME
    return _rotations_in(base) + ([active] if active.is_file() else [])


def _rotations_in(where: Path) -> list[Path]:
    """``GATE_LOG_NAME`` rotations in ``where``, the highest number first.

    A name whose suffix is not a number is left out, so an archive member and
    a carry marker are never read as a rotation.
    """
    if not where.is_dir():
        return []
    found = [
        one
        for one in where.iterdir()
        if one.is_file()
        and one.name.startswith(GATE_LOG_NAME + ".")
        and one.suffix.lstrip(".").isdigit()
    ]
    return sorted(found, key=lambda one: int(one.suffix.lstrip(".")), reverse=True)


def _archive_members(archive: Path) -> list[Path]:
    """Every promoted member of one ``GATE_ARCHIVE_DIR_NAME`` directory.

    A name starting with a dot is a carry still in flight and is left out, so
    a reader never sees a decision twice.
    """
    if not archive.is_dir():
        return []
    found = [
        one
        for one in archive.iterdir()
        if one.is_file() and not one.name.startswith(".")
    ]
    return sorted(found, key=lambda one: one.name)


def _bucket_gate_logs(bucket: Path) -> list[Path]:
    """One bucket's archive members, rotations and active file, oldest first."""
    found = _archive_members(bucket / GATE_ARCHIVE_DIR_NAME)
    found.extend(_rotations_in(bucket))
    active = bucket / GATE_LOG_NAME
    if active.is_file():
        found.append(active)
    return found


def gate_log_buckets(trade_dir: Optional[Path] = None) -> list[tuple[str, str, Path]]:
    """Every ``(exchange, sector, directory)`` the gate layout holds, sorted."""
    root = gate_root(trade_dir)
    if not root.is_dir():
        return []
    found: list[tuple[str, str, Path]] = []
    for venue in sorted(one for one in root.iterdir() if one.is_dir()):
        for sector in sorted(one for one in venue.iterdir() if one.is_dir()):
            found.append((venue.name, sector.name, sector))
    return found


def gate_log_files(trade_dir: Optional[Path] = None) -> list[Path]:
    """Every gate log a reader must read to see all recorded decisions.

    The pre-split files come first, then each bucket in sorted order with its
    archive members, rotations and active file oldest first. Nothing is listed
    twice, so a reader joining a fill to its decision finds exactly one row.
    """
    found = legacy_gate_logs(trade_dir)
    for _venue, _sector, bucket in gate_log_buckets(trade_dir):
        found.extend(_bucket_gate_logs(bucket))
    return found


PNL_DIR_NAME = "pnl"
"""The ``trade/`` subdir ``PnLCascade`` writes into."""

PNL_DAY_DIR_NAME = "daily"
"""The ``PNL_DIR_NAME`` subdir holding one ``<date>.ndjson`` file per day."""

PNL_DAY_SUFFIX = ".ndjson"
"""The suffix of each file in ``PNL_DAY_DIR_NAME``."""


def get_pnl_dir() -> Path:
    """``pnl/`` subdir under ``trade/`` — PnL cascade.

    Sits under ``trade/`` because PnL snapshots are part of the trade
    evidence layer, not a separate concern. The existing PnLCascade
    schema is preserved verbatim.
    """
    p = get_trade_dir() / PNL_DIR_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


def pnl_day_files(trade_dir: Path) -> list[Path]:
    """Each daily profit and loss file under ``trade_dir``, oldest first; creates nothing."""
    where = Path(trade_dir) / PNL_DIR_NAME / PNL_DAY_DIR_NAME
    if not where.is_dir():
        return []
    return sorted(one for one in where.glob("*" + PNL_DAY_SUFFIX) if one.is_file())


def get_exchange_history_dir() -> Path:
    """``exchange_history/`` bucket — the YTD trade files.

    ``src.exchange.ytd_trade_store`` writes one JSON file per exchange,
    symbol and year here, beside its MANIFEST.json and GAPS.json, and
    ``unreached.exchange.ytd_csv_import`` fills them from a transactions CSV
    export. ``ytd_trade_store.get_ytd_root`` resolves this path and
    accepts the ``ACERVATOR_YTD_TRADES_ROOT`` override.
    """
    p = resolve_log_root() / "exchange_history"
    p.mkdir(parents=True, exist_ok=True)
    return p


HISTORY_STORE_DIR_NAME = "history"
"""The ``trade/`` subdirectory ``get_history_store_dir`` names."""


def get_history_store_dir() -> Path:
    """``trade/history/``, created: the folder ``src.exchange.history_store`` keeps one file per market in."""
    p = get_trade_dir() / HISTORY_STORE_DIR_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


EXCHANGE_VALUES_DIR_NAME = "exchange_values"
"""The ``trade/`` subdirectory ``get_exchange_values_dir`` names."""


def get_exchange_values_dir() -> Path:
    """Create and return ``trade/exchange_values/``, where ``src.trading.value_record`` keeps one file per exchange."""
    p = get_trade_dir() / EXCHANGE_VALUES_DIR_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


PRICE_MINUTES_DIR_NAME = "price_minutes"
"""The ``trade/`` subdirectory ``get_price_minutes_dir`` names."""


def get_price_minutes_dir() -> Path:
    """Create and return ``trade/price_minutes/``, where ``src.exchange.price_minutes`` keeps one file per market."""
    p = get_trade_dir() / PRICE_MINUTES_DIR_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_meta_dir() -> Path:
    """``_meta/`` bucket — startup markers + index.json discovery file.

    Markers that sat directly under ``~/.acervator_logs/`` move into
    this subdir to keep the top level clean. Existing marker consumers
    are unchanged; the migration happens transparently when the marker
    is rewritten.
    """
    p = resolve_log_root() / "_meta"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_reports_dir() -> Path:
    """``reports/`` bucket — machine-readable output of operator-run tools.

    ``src.simulator.parity_report`` is the only reached caller, and it
    writes into the ``simulator`` subdirectory rather than the top level.
    ``unreached/core/version_sweep.py`` was the only writer of the top
    level itself; it has no importer and no caller, so nothing writes
    there now. Generated output may not land in a tracked tree, which is
    why a writer resolves its default through here instead of composing a
    path under the repo root.
    """
    p = resolve_log_root() / "reports"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_sim_dir() -> Path:
    """``sim/`` bucket — every file the Simulator writes.

    ``src.simulator.fleet_source.FleetSource`` keeps the sim fleet file
    here; ``~/.acervator/bot_state.json`` is never written from the
    Simulator.
    """
    p = resolve_log_root() / "sim"
    p.mkdir(parents=True, exist_ok=True)
    return p


SIGNALS_DIR_NAME = "signals"
"""The log root's subdirectory ``get_signals_dir`` names."""


def get_signals_dir() -> Path:
    """``SIGNALS_DIR_NAME`` under ``resolve_log_root``, created."""
    p = resolve_log_root() / SIGNALS_DIR_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


def layout_map() -> dict[str, Path]:
    """Return a ``{bucket_name -> Path}`` dict for diagnostics + audit tools.

    Every bucket this module exposes, for inventory renderers and for
    future ``index.json`` writers that surface the layout to operator
    dashboards.
    """
    return {
        "root": get_log_root(),
        "activity": get_activity_dir(),
        "api": get_api_dir(),
        "console": get_console_dir(),
        "trade": get_trade_dir(),
        "pnl": get_pnl_dir(),
        "exchange_history": get_exchange_history_dir(),
        "reports": get_reports_dir(),
        "sim": get_sim_dir(),
        "signals": get_signals_dir(),
        "_meta": get_meta_dir(),
    }
