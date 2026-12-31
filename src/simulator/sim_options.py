"""The Simulator's own options, ``OPTIONS_FILE`` in ``simulator_folder``, apart from Live's ``AppSettings``."""

from __future__ import annotations

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Optional

logger = logging.getLogger("acervator.simulator.sim_options")

OPTIONS_FILE = "sim_options.json"
#: How many Simulator bots run at once, a whole number of at least 1.
SIMULTANEOUS_BOTS_KEY = "simultaneous_bots"
DEFAULT_SIMULTANEOUS_BOTS = 1
LEAST_SIMULTANEOUS_BOTS = 1


def options_path() -> Path:
    """``OPTIONS_FILE`` in the Simulator's own folder, resolved on each call."""
    from .clone.bubble import simulator_folder

    return simulator_folder() / OPTIONS_FILE


def most_simultaneous_bots() -> int:
    """This computer's logical processor count, never below ``LEAST_SIMULTANEOUS_BOTS``."""
    return max(LEAST_SIMULTANEOUS_BOTS, os.cpu_count() or LEAST_SIMULTANEOUS_BOTS)


def simultaneous_bots(path: Optional[Path] = None) -> int:
    """``SIMULTANEOUS_BOTS_KEY`` of ``path``, else of ``options_path``; ``DEFAULT_SIMULTANEOUS_BOTS`` where the file, the key or a whole number of at least 1 is missing."""
    where = Path(path) if path is not None else options_path()
    try:
        held = json.loads(where.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return DEFAULT_SIMULTANEOUS_BOTS
    except (OSError, ValueError) as exc:
        logger.warning(
            "the Simulator's options in %s could not be read (%s)", where, exc
        )
        return DEFAULT_SIMULTANEOUS_BOTS
    value = held.get(SIMULTANEOUS_BOTS_KEY) if isinstance(held, dict) else None
    if type(value) is not int or value < LEAST_SIMULTANEOUS_BOTS:
        return DEFAULT_SIMULTANEOUS_BOTS
    return value


def _held_options(where: Path) -> dict:
    """The mapping ``where`` holds; empty where the file is missing, unreadable or holds no mapping."""
    try:
        held = json.loads(where.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return held if isinstance(held, dict) else {}


def store_simultaneous_bots(count: int, path: Optional[Path] = None) -> None:
    """Write ``count`` under ``SIMULTANEOUS_BOTS_KEY`` of ``path``, else ``options_path``, keeping every other key held there."""
    if type(count) is not int or count < LEAST_SIMULTANEOUS_BOTS:
        raise ValueError(
            f"{SIMULTANEOUS_BOTS_KEY} takes a whole number of at least "
            f"{LEAST_SIMULTANEOUS_BOTS}, not {count!r}"
        )
    where = Path(path) if path is not None else options_path()
    held = _held_options(where)
    held[SIMULTANEOUS_BOTS_KEY] = count
    where.parent.mkdir(parents=True, exist_ok=True)
    handle, spare = tempfile.mkstemp(dir=where.parent, prefix=where.name, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
            json.dump(held, out, indent=2)
        os.replace(spare, where)
    finally:
        Path(spare).unlink(missing_ok=True)
