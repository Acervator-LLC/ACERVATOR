"""The Simulator's own options, ``OPTIONS_FILE`` in ``simulator_folder``, apart from Live's ``AppSettings``."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("acervator.simulator.sim_options")

OPTIONS_FILE = "sim_options.json"
#: How many Simulator bots run at once, a whole number of at least 1.
SIMULTANEOUS_BOTS_KEY = "simultaneous_bots"
DEFAULT_SIMULTANEOUS_BOTS = 1


def options_path() -> Path:
    """``OPTIONS_FILE`` in the Simulator's own folder, resolved on each call."""
    from .clone.bubble import simulator_folder

    return simulator_folder() / OPTIONS_FILE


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
    if type(value) is not int or value < 1:
        return DEFAULT_SIMULTANEOUS_BOTS
    return value
