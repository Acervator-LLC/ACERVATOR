"""Stone Tablet files and the MANIFEST index.

``read_tablet`` and ``write_tablet`` move one ``Tablet`` between JSON and
memory under ``STONE_TABLETS_DIR``, at the name ``tablet_filename`` builds from
``asset``, ``timeframe``, ``year`` and ``exchange_id``. ``read_manifest`` and
``write_manifest`` carry the ``TabletEntry`` index that ``entry_from_tablet``
fills in from a ``Tablet``. ``add_rows`` writes new candle rows into a tablet
file and copies the bytes of every row the file already holds.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import timezone
from src.simulator.clone.bubble import ClockDatetime as datetime
from pathlib import Path
from typing import Any, Optional

from ..._version import is_frozen
from ...core.io_utils import atomic_write_bytes, atomic_write_json
from src.simulator.clone.bubble import simulator_home

logger = logging.getLogger("acervator.stone_tablets.storage")

HOME_TABLETS_DIR: Path = Path(str(simulator_home() / ".acervator/stone_tablets"))


def _tablet_root() -> Path:
    """Return the tracked ``stone_tablets`` directory, or ``HOME_TABLETS_DIR``
    when ``is_frozen``.

    A bundle carries no ``stone_tablets`` directory, so ``project_root`` there
    names the unpacked bundle and the home tree answers instead.
    """
    if is_frozen():
        return HOME_TABLETS_DIR
    return simulator_home() / "stone_tablets"


STONE_TABLETS_DIR: Path = _tablet_root()
MANIFEST_PATH: Path = STONE_TABLETS_DIR / "MANIFEST.json"
SCRATCH_DIR: Path = STONE_TABLETS_DIR / "_scratch"

SCHEMA_VERSION: int = 2

CANDLES_OPEN: bytes = b'"candles":['
"""The bytes before the first candle row of a file ``write_tablet`` wrote."""

ROWS_CLOSE: bytes = b"]]"
"""The bytes closing the last candle row and the candle array."""

COMPACT: tuple[str, str] = (",", ":")
"""The JSON separators ``write_tablet`` and ``add_rows`` write."""


@dataclass
class TabletEntry:
    """One MANIFEST row indexing the tablet named by ``file``.

    ``read_manifest`` falls back to ``first_ts_ms`` for a row carrying no
    ``listed_at_ms``.
    """

    asset: str
    exchange_id: str
    timeframe: str
    year: int
    file: str
    checksum_sha256: str
    candle_count: int
    first_ts_ms: int
    last_ts_ms: int
    fetched_at: str
    source: str
    # Timestamp of the asset's earliest candle on the exchange; 0 when unknown.
    listed_at_ms: int = 0

    @property
    def listed_at_iso(self) -> str:
        """``YYYY-MM-DD`` in UTC from ``listed_at_ms``, or ``first_ts_ms`` when
        that is zero.

        Returns an empty string when both are zero or negative.
        """
        ts = self.listed_at_ms or self.first_ts_ms
        if ts <= 0:
            return ""
        return datetime.fromtimestamp(ts / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")


@dataclass
class Tablet:
    """One asset's ``candles`` with the metadata written beside them.

    ``to_dict`` adds ``candle_count``, ``first_ts_ms``, ``last_ts_ms``,
    ``listed_at_ms`` and ``checksum_sha256`` to the stored form.
    """

    asset: str
    exchange_id: str
    timeframe: str
    year: int
    source: str
    fetched_at: str
    candles: list[list[float]] = field(default_factory=list)
    schema_version: int = SCHEMA_VERSION

    @property
    def candle_count(self) -> int:
        return len(self.candles)

    @property
    def first_ts_ms(self) -> int:
        return int(self.candles[0][0]) if self.candles else 0

    @property
    def last_ts_ms(self) -> int:
        return int(self.candles[-1][0]) if self.candles else 0

    @property
    def listed_at_ms(self) -> int:
        """Timestamp of the earliest row in ``candles``, equal to
        ``first_ts_ms``.

        Zero when ``candles`` is empty.
        """
        return self.first_ts_ms

    @property
    def listed_at_iso(self) -> str:
        if self.listed_at_ms <= 0:
            return ""
        return datetime.fromtimestamp(
            self.listed_at_ms / 1000.0, tz=timezone.utc
        ).strftime("%Y-%m-%d")

    def compute_checksum(self) -> str:
        """SHA-256 over ``candles`` alone.

        ``fetched_at`` and ``source`` do not change the digest.
        """
        payload = json.dumps(self.candles, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict:
        d = asdict(self)
        d["candle_count"] = self.candle_count
        d["first_ts_ms"] = self.first_ts_ms
        d["last_ts_ms"] = self.last_ts_ms
        d["listed_at_ms"] = self.listed_at_ms
        d["checksum_sha256"] = self.compute_checksum()
        return d


@dataclass
class TabletFile:
    """One compact tablet file: its fields before ``candles``, its ``schema_version``,
    and each candle row's stored bytes, brackets included."""

    head: dict[str, Any]
    schema_version: int
    rows: list[bytes] = field(default_factory=list)


def tablet_filename(
    asset: str,
    timeframe: str,
    year: int,
    exchange_id: str,
) -> str:
    """Return ``ASSET_timeframe_year_exchangeid.json``.

    ``asset`` is upper-cased and ``year`` is coerced to ``int``.
    """
    return f"{asset.upper()}_{timeframe}_{int(year)}_{exchange_id}.json"


def tablet_path(
    asset: str,
    timeframe: str,
    year: int,
    root: Optional[Path] = None,
    *,
    exchange_id: str,
) -> Path:
    return (root or STONE_TABLETS_DIR) / tablet_filename(
        asset, timeframe, year, exchange_id=exchange_id
    )


def ensure_root(root: Optional[Path] = None) -> Path:
    """Create ``root`` and its ``_scratch`` subdirectory, then return ``root``.

    ``STONE_TABLETS_DIR`` is used when ``root`` is None.
    """
    r = root or STONE_TABLETS_DIR
    r.mkdir(parents=True, exist_ok=True)
    (r / "_scratch").mkdir(parents=True, exist_ok=True)
    return r


def read_tablet(path: Path) -> Optional[Tablet]:
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("stone_tablets: failed to read %s: %s", path, exc)
        return None
    tab = Tablet(
        asset=str(data.get("asset", "")),
        exchange_id=str(data.get("exchange_id", "")),
        timeframe=str(data.get("timeframe", "")),
        year=int(data.get("year", 0)),
        source=str(data.get("source", "unknown")),
        fetched_at=str(data.get("fetched_at", "")),
        candles=list(data.get("candles", [])),
        schema_version=int(data.get("schema_version", SCHEMA_VERSION)),
    )
    on_disk = str(data.get("checksum_sha256", ""))
    computed = tab.compute_checksum()
    if on_disk and on_disk != computed:
        logger.warning(
            "stone_tablets: checksum drift in %s "
            "(on_disk=%s, computed=%s) — tablet may be tampered",
            path,
            on_disk[:12],
            computed[:12],
        )
    return tab


def write_tablet(tab: Tablet, root: Optional[Path] = None) -> Path:
    r = ensure_root(root)
    path = tablet_path(
        tab.asset, tab.timeframe, tab.year, root=r, exchange_id=tab.exchange_id
    )
    atomic_write_json(path, tab.to_dict(), indent=None, separators=COMPACT)
    return path


def encoded_row(row: Sequence[float]) -> bytes:
    """``row`` as ``write_tablet`` writes it: compact JSON, brackets included."""
    return json.dumps(list(row), separators=COMPACT).encode("utf-8")


def row_stamp(row: bytes) -> int:
    """The open time, epoch milliseconds, of one stored candle row."""
    return int(float(row[1 : row.index(b",")]))


def read_tablet_file(path: Path) -> Optional[TabletFile]:
    """The ``TabletFile`` at ``path``, decoding no candle row.

    None for an absent or unreadable file, and for one ``write_tablet`` did not
    write.
    """
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    opened = raw.find(CANDLES_OPEN)
    if opened < 0:
        return None
    start = opened + len(CANDLES_OPEN)
    rows: list[bytes] = []
    after = start + 1
    if raw[start : start + 1] != b"]":
        closed = raw.find(ROWS_CLOSE, start)
        if closed < 0:
            return None
        body = raw[start + 1 : closed]
        rows = [b"[" + one + b"]" for one in body.split(b"],[")]
        after = closed + len(ROWS_CLOSE)
    try:
        head = json.loads(raw[:opened] + CANDLES_OPEN + b"]}")
        tail = json.loads(b"{" + raw[after + 1 :])
    except ValueError:
        return None
    if not isinstance(head, dict) or not isinstance(tail, dict):
        return None
    head.pop("candles", None)
    return TabletFile(
        head=head,
        schema_version=int(tail.get("schema_version", SCHEMA_VERSION)),
        rows=rows,
    )


def stored_stamps(path: Path) -> Optional[list[int]]:
    """Each candle row's open time in the file at ``path``, in file order.

    None where ``read_tablet_file`` reads no ``TabletFile``.
    """
    held = read_tablet_file(path)
    if held is None:
        return None
    return [row_stamp(row) for row in held.rows]


def valid_row(row: Sequence[Any]) -> bool:
    """True for ``[ts_ms, open, high, low, close, volume]`` with finite values,
    ``low`` at or under ``high``, and ``volume`` not negative."""
    try:
        values = [float(cell) for cell in row[:6]]
    except (TypeError, ValueError):
        return False
    if len(values) < 6 or not all(math.isfinite(value) for value in values):
        return False
    _, _, high, low, _, volume = values
    return low <= high and volume >= 0.0


def _merged_rows(stored: list[bytes], added: list[list[float]]) -> list[bytes]:
    """``stored`` with ``added`` encoded and placed by open time; ``stored`` bytes copied."""
    encoded = [encoded_row(row) for row in added]
    if not stored or int(added[0][0]) > row_stamp(stored[-1]):
        return stored + encoded
    keyed = [(row_stamp(row), row) for row in stored]
    keyed += [(int(row[0]), text) for row, text in zip(added, encoded)]
    keyed.sort(key=lambda pair: pair[0])
    return [text for _, text in keyed]


def add_rows(
    asset: str,
    timeframe: str,
    year: int,
    rows: Sequence[Sequence[Any]],
    source: str,
    root: Optional[Path] = None,
    *,
    exchange_id: str,
) -> tuple[Optional[TabletEntry], list[list[float]]]:
    """Write each ``valid_row`` of ``rows`` the tablet file lacks by open time, copying every
    stored row's bytes, into a new file under ``source`` where none exists.

    Returns the MANIFEST row and the rows written, or ``(None, [])`` when none is written
    or ``read_tablet_file`` reads nothing.
    """
    r = ensure_root(root)
    path = tablet_path(asset, timeframe, year, root=r, exchange_id=exchange_id)
    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    held: Optional[TabletFile] = TabletFile(
        head={
            "asset": asset.upper(),
            "exchange_id": exchange_id,
            "timeframe": timeframe,
            "year": int(year),
            "source": source,
            "fetched_at": fetched_at,
        },
        schema_version=SCHEMA_VERSION,
    )
    if path.exists():
        held = read_tablet_file(path)
    if held is None:
        logger.warning("stone_tablets: %s is not a compact tablet; nothing added", path)
        return None, []
    by_stamp: dict[int, list[float]] = {}
    for row in rows:
        if valid_row(row):
            by_stamp.setdefault(int(row[0]), [float(cell) for cell in row[1:6]])
    present: set[int] = set()
    if held.rows and by_stamp and min(by_stamp) <= row_stamp(held.rows[-1]):
        present = {row_stamp(row) for row in held.rows}
    added = [
        [stamp, *by_stamp[stamp]] for stamp in sorted(by_stamp) if stamp not in present
    ]
    if not added:
        return None, []
    merged = _merged_rows(held.rows, added)
    candles = b"[" + b",".join(merged) + b"]"
    checksum = hashlib.sha256(candles).hexdigest()
    first_ms = row_stamp(merged[0])
    last_ms = row_stamp(merged[-1])
    head = {**held.head, "fetched_at": fetched_at}
    tail = {
        "schema_version": held.schema_version,
        "candle_count": len(merged),
        "first_ts_ms": first_ms,
        "last_ts_ms": last_ms,
        "listed_at_ms": first_ms,
        "checksum_sha256": checksum,
    }
    head_bytes = json.dumps(head, separators=COMPACT).encode("utf-8")[:-1]
    tail_bytes = json.dumps(tail, separators=COMPACT).encode("utf-8")[1:]
    atomic_write_bytes(path, head_bytes + b',"candles":' + candles + b"," + tail_bytes)
    entry = TabletEntry(
        asset=str(head["asset"]),
        exchange_id=str(head["exchange_id"]),
        timeframe=str(head["timeframe"]),
        year=int(head["year"]),
        file=path.name,
        checksum_sha256=checksum,
        candle_count=len(merged),
        first_ts_ms=first_ms,
        last_ts_ms=last_ms,
        fetched_at=fetched_at,
        source=str(head["source"]),
        listed_at_ms=first_ms,
    )
    return entry, added


def read_manifest(
    root: Optional[Path] = None,
) -> list[TabletEntry]:
    r = root or STONE_TABLETS_DIR
    p = r / "MANIFEST.json"
    if not p.exists():
        return []
    try:
        with p.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("stone_tablets: MANIFEST read failed: %s", exc)
        return []
    out: list[TabletEntry] = []
    for row in data.get("tablets", []):
        if not isinstance(row, dict):
            continue
        try:
            _first_ts = int(row["first_ts_ms"])
            _listed_at = int(row.get("listed_at_ms", 0) or _first_ts)
            out.append(
                TabletEntry(
                    asset=str(row["asset"]),
                    exchange_id=str(row["exchange_id"]),
                    timeframe=str(row["timeframe"]),
                    year=int(row["year"]),
                    file=str(row["file"]),
                    checksum_sha256=str(row["checksum_sha256"]),
                    candle_count=int(row["candle_count"]),
                    first_ts_ms=_first_ts,
                    last_ts_ms=int(row["last_ts_ms"]),
                    fetched_at=str(row["fetched_at"]),
                    source=str(row["source"]),
                    listed_at_ms=_listed_at,
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return out


def write_manifest(
    entries: list[TabletEntry],
    root: Optional[Path] = None,
) -> Path:
    r = ensure_root(root)
    p = r / "MANIFEST.json"
    payload = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tablets": [asdict(e) for e in entries],
    }
    atomic_write_json(p, payload, indent=2)
    return p


def entry_from_tablet(tab: Tablet) -> TabletEntry:
    return TabletEntry(
        asset=tab.asset,
        exchange_id=tab.exchange_id,
        timeframe=tab.timeframe,
        year=tab.year,
        file=tablet_filename(
            tab.asset, tab.timeframe, tab.year, exchange_id=tab.exchange_id
        ),
        checksum_sha256=tab.compute_checksum(),
        candle_count=tab.candle_count,
        first_ts_ms=tab.first_ts_ms,
        last_ts_ms=tab.last_ts_ms,
        fetched_at=tab.fetched_at,
        source=tab.source,
        listed_at_ms=tab.listed_at_ms,
    )


__all__ = [
    "CANDLES_OPEN",
    "HOME_TABLETS_DIR",
    "MANIFEST_PATH",
    "ROWS_CLOSE",
    "SCHEMA_VERSION",
    "SCRATCH_DIR",
    "STONE_TABLETS_DIR",
    "Tablet",
    "TabletEntry",
    "TabletFile",
    "add_rows",
    "encoded_row",
    "ensure_root",
    "entry_from_tablet",
    "read_manifest",
    "read_tablet",
    "read_tablet_file",
    "row_stamp",
    "stored_stamps",
    "tablet_filename",
    "tablet_path",
    "valid_row",
    "write_manifest",
    "write_tablet",
]
