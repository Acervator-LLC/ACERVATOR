"""The History start: ``record_first_launch`` keeps the day this computer first launched the platform, and ``history_start_s`` reads it."""

from __future__ import annotations

import json
import logging
import math
import os
import threading
from src.simulator.clone.bubble import clock_time as time
from datetime import date
from src.simulator.clone.bubble import ClockDatetime as datetime
from pathlib import Path
from typing import Iterator, Optional

from ..core.io_utils import atomic_write_json
from ..core.log_paths import resolve_first_launch_path, resolve_log_root
from ..exchange.history_store import get_store

logger = logging.getLogger("acervator.exchange.history_start")

#: The History From every launch opened on before ``record_first_launch`` existed, as wall-clock parts.
UNRECORDED_FROM_LOCAL = (2026, 4, 1, 0, 0, 0)

#: The key ``record_first_launch`` writes the day under, as an ISO date.
FIRST_LAUNCH_KEY = "first_launch"


def recorded_day(path: Optional[Path] = None) -> Optional[date]:
    """The ``FIRST_LAUNCH_KEY`` date ``path``, by default ``resolve_first_launch_path``, holds; None where it holds none."""
    held_path = resolve_first_launch_path() if path is None else Path(path)
    try:
        held = json.loads(held_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        logger.warning(
            "History start: %s could not be read (%s); the day is found again from the records",
            held_path.name,
            exc,
        )
        return None
    text = held.get(FIRST_LAUNCH_KEY) if isinstance(held, dict) else None
    if not isinstance(text, str):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def file_times(root: Path) -> Iterator[float]:
    """Each modification and birth time of every file under ``root``, its links left unfollowed."""
    folders = [Path(root)]
    while folders:
        folder = folders.pop()
        try:
            entries = list(os.scandir(folder))
        except OSError:
            continue
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    folders.append(Path(entry.path))
                elif entry.is_file(follow_symlinks=False):
                    held = entry.stat(follow_symlinks=False)
                    yield held.st_mtime
                    yield getattr(held, "st_birthtime", held.st_mtime)
            except OSError:
                continue


def log_root_first_s(root: Optional[Path] = None) -> Optional[float]:
    """The earliest positive ``file_times`` under ``root``, by default ``resolve_log_root``; None with no file."""
    base = resolve_log_root() if root is None else Path(root)
    found = [one for one in file_times(base) if math.isfinite(one) and one > 0]
    return min(found, default=None)


def stored_first_s() -> Optional[float]:
    """The time of the earliest ``get_store`` row at or after ``UNRECORDED_FROM_LOCAL``; None with none."""
    rows = get_store().rows(datetime(*UNRECORDED_FROM_LOCAL).timestamp())
    return float(rows[-1]["timestamp"]) if rows else None


def first_launch_s(now_s: Optional[float] = None) -> float:
    """The earliest of ``log_root_first_s``, ``stored_first_s`` and ``now_s``, by default now."""
    held = [time.time() if now_s is None else float(now_s)]
    for found in (log_root_first_s(), stored_first_s()):
        if found is not None:
            held.append(found)
    return min(held)


_DAY: Optional[date] = None
_DAY_LOCK = threading.Lock()


def history_start_day() -> date:
    """``recorded_day``, else the day of ``first_launch_s``, held for this process."""
    global _DAY
    with _DAY_LOCK:
        if _DAY is None:
            _DAY = recorded_day() or datetime.fromtimestamp(first_launch_s()).date()
        return _DAY


def record_first_launch() -> date:
    """``history_start_day``, written to ``resolve_first_launch_path`` where ``recorded_day`` finds none."""
    day = history_start_day()
    if recorded_day() is not None:
        return day
    path = resolve_first_launch_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(path, {FIRST_LAUNCH_KEY: day.isoformat()}, indent=None)
    except OSError as exc:
        logger.warning(
            "History start: %s was not written (%s); the next launch finds the day again",
            path.name,
            exc,
        )
    return day


def history_start_s() -> float:
    """Midnight of ``history_start_day`` on this computer's clock, in unix seconds."""
    day = history_start_day()
    return datetime(day.year, day.month, day.day).timestamp()


def history_start_words() -> str:
    """``history_start_day`` as the captions name it, day then month."""
    return "{0.day} {0:%B}".format(history_start_day())


__all__ = [
    "FIRST_LAUNCH_KEY",
    "UNRECORDED_FROM_LOCAL",
    "file_times",
    "first_launch_s",
    "history_start_day",
    "history_start_s",
    "history_start_words",
    "log_root_first_s",
    "record_first_launch",
    "recorded_day",
    "stored_first_s",
]
