"""The Simulator's own options, ``OPTIONS_FILE`` in ``simulator_folder``, apart from Live's ``AppSettings``."""

from __future__ import annotations

import json
import logging
import os
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Optional

logger = logging.getLogger("acervator.simulator.sim_options")

OPTIONS_FILE = "sim_options.json"
#: How many Simulator bots run at once, a whole number of at least 1.
SIMULTANEOUS_BOTS_KEY = "simultaneous_bots"
DEFAULT_SIMULTANEOUS_BOTS = 1
LEAST_SIMULTANEOUS_BOTS = 1
#: The Back Test's own indicator weights, each indicator's name and weight.
BACK_TEST_WEIGHTS_KEY = "back_test_ta_weights"
#: The Portfolio Battery's own indicator weights, each indicator's name and weight.
BATTERY_WEIGHTS_KEY = "portfolio_battery_ta_weights"
WEIGHTS_KEYS = (BACK_TEST_WEIGHTS_KEY, BATTERY_WEIGHTS_KEY)


def options_path() -> Path:
    """``OPTIONS_FILE`` in the Simulator's own folder, resolved on each call."""
    from .clone.bubble import simulator_folder

    return simulator_folder() / OPTIONS_FILE


def _options_at(path: Optional[Path]) -> Path:
    """``path``, else ``options_path``."""
    return Path(path) if path is not None else options_path()


def most_simultaneous_bots() -> int:
    """This computer's logical processor count, never below ``LEAST_SIMULTANEOUS_BOTS``."""
    return max(LEAST_SIMULTANEOUS_BOTS, os.cpu_count() or LEAST_SIMULTANEOUS_BOTS)


def _read_options(where: Path) -> Optional[dict]:
    """The mapping ``where`` holds, empty where the file is missing, None where it is unreadable or no mapping."""
    try:
        held = json.loads(where.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        logger.warning(
            "the Simulator's options in %s could not be read (%s)", where, exc
        )
        return None
    return held if isinstance(held, dict) else None


def simultaneous_bots(path: Optional[Path] = None) -> int:
    """``SIMULTANEOUS_BOTS_KEY`` of ``path``, else of ``options_path``; ``DEFAULT_SIMULTANEOUS_BOTS`` where the file, the key or a whole number of at least 1 is missing."""
    value = (_read_options(_options_at(path)) or {}).get(SIMULTANEOUS_BOTS_KEY)
    if type(value) is not int or value < LEAST_SIMULTANEOUS_BOTS:
        return DEFAULT_SIMULTANEOUS_BOTS
    return value


def _store_option(key: str, value: object, where: Path) -> None:
    """Write ``value`` under ``key`` of ``where``, keeping every other key a readable ``where`` holds."""
    held = _read_options(where) or {}
    held[key] = value
    where.parent.mkdir(parents=True, exist_ok=True)
    handle, spare = tempfile.mkstemp(dir=where.parent, prefix=where.name, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
            json.dump(held, out, indent=2)
        os.replace(spare, where)
    finally:
        Path(spare).unlink(missing_ok=True)


def store_simultaneous_bots(count: int, path: Optional[Path] = None) -> None:
    """Write ``count`` under ``SIMULTANEOUS_BOTS_KEY`` of ``path``, else ``options_path``, keeping every other key held there."""
    if type(count) is not int or count < LEAST_SIMULTANEOUS_BOTS:
        raise ValueError(
            f"{SIMULTANEOUS_BOTS_KEY} takes a whole number of at least "
            f"{LEAST_SIMULTANEOUS_BOTS}, not {count!r}"
        )
    _store_option(SIMULTANEOUS_BOTS_KEY, count, _options_at(path))


def _weights_key(key: str) -> str:
    """``key``, refusing with ``ValueError`` any name ``WEIGHTS_KEYS`` does not hold."""
    if key not in WEIGHTS_KEYS:
        raise ValueError(f"the Simulator keeps no indicator weights under {key!r}")
    return key


def ta_weights(
    key: str, seed: Callable[[], Mapping], path: Optional[Path] = None
) -> dict[str, float]:
    """The twelve weights ``key`` of ``path``, else ``options_path``, holds; with none held, ``seed``'s, stored once."""
    from .clone.trading.ta_engine import DEFAULT_WEIGHTS, weights_from_settings

    named = _weights_key(key)
    where = _options_at(path)
    held = _read_options(where)
    if held is None:
        return dict(DEFAULT_WEIGHTS)
    stored = held.get(named)
    if isinstance(stored, dict):
        return weights_from_settings(stored)
    copied = weights_from_settings(dict(seed()))
    try:
        _store_option(named, copied, where)
    except OSError as exc:
        logger.warning("the Simulator's %s were not kept in %s (%s)", named, where, exc)
    return copied


def store_ta_weights(key: str, weights: Mapping, path: Optional[Path] = None) -> None:
    """Write ``weights``, read through ``weights_from_settings``, under ``key`` of ``path``, else ``options_path``."""
    from .clone.trading.ta_engine import weights_from_settings

    named = _weights_key(key)
    if not isinstance(weights, Mapping):
        raise TypeError(
            f"{named} takes each indicator's name and weight, not {weights!r}"
        )
    _store_option(named, weights_from_settings(dict(weights)), _options_at(path))
