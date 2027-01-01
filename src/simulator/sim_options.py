"""The Simulator's own options, ``OPTIONS_FILE`` in ``simulator_folder``, apart from Live's ``AppSettings``."""

from __future__ import annotations

import json
import logging
import os
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Optional

from .price_paths import PathSetting

logger = logging.getLogger("acervator.simulator.sim_options")
#: The Back Test's ``PathSetting`` before the user stores one.
DEFAULT_BACK_TEST_PATHS = PathSetting()

OPTIONS_FILE = "sim_options.json"
#: How many Simulator bots run at once, a whole number of at least 1.
SIMULTANEOUS_BOTS_KEY = "simultaneous_bots"
DEFAULT_SIMULTANEOUS_BOTS = 1
LEAST_SIMULTANEOUS_BOTS = 1
#: Whether each Simulator run pauses Live's running bots until it ends, True or False.
PAUSE_LIVE_KEY = "pause_live"
DEFAULT_PAUSE_LIVE = False
#: The Back Test's own indicator weights, each indicator's name and weight.
BACK_TEST_WEIGHTS_KEY = "back_test_ta_weights"
#: The Portfolio Battery's own indicator weights, each indicator's name and weight.
BATTERY_WEIGHTS_KEY = "portfolio_battery_ta_weights"
WEIGHTS_KEYS = (BACK_TEST_WEIGHTS_KEY, BATTERY_WEIGHTS_KEY)
#: The Simulator's own Phantom Bots set, each ``PHANTOM_FIELDS`` field and its value.
PHANTOM_DEFAULTS_KEY = "phantom_defaults"
#: The ``AppSettings`` fields a new bot's wizard opens its Phantom Bots page on.
PHANTOM_FIELDS = (
    "default_enable_phantoms",
    "default_phantom_timeframe",
    "default_lock_candle_count",
)
#: The Back Test's ``PathSetting``, under ``PATH_COUNT_FIELD``, ``NOISE_LOW_FIELD`` and ``NOISE_HIGH_FIELD``.
BACK_TEST_PATHS_KEY = "back_test_paths"
PATH_COUNT_FIELD = "count"
NOISE_LOW_FIELD = "noise_low_pct"
NOISE_HIGH_FIELD = "noise_high_pct"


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


def pause_live(path: Optional[Path] = None) -> bool:
    """``PAUSE_LIVE_KEY`` of ``path``, else of ``options_path``; ``DEFAULT_PAUSE_LIVE`` where no True or False is held."""
    value = (_read_options(_options_at(path)) or {}).get(PAUSE_LIVE_KEY)
    return value if type(value) is bool else DEFAULT_PAUSE_LIVE


def store_pause_live(on: bool, path: Optional[Path] = None) -> None:
    """Write ``on`` under ``PAUSE_LIVE_KEY`` of ``path``, else ``options_path``, keeping every other key held there."""
    if type(on) is not bool:
        raise ValueError(f"{PAUSE_LIVE_KEY} takes True or False, not {on!r}")
    _store_option(PAUSE_LIVE_KEY, on, _options_at(path))


def back_test_paths(path: Optional[Path] = None) -> PathSetting:
    """The ``PathSetting`` under ``BACK_TEST_PATHS_KEY`` of ``path``, else ``options_path``; ``DEFAULT_BACK_TEST_PATHS`` where ``path_setting`` refuses it."""
    from .price_paths import path_setting

    held = (_read_options(_options_at(path)) or {}).get(BACK_TEST_PATHS_KEY)
    stored = held if isinstance(held, dict) else {}
    try:
        return path_setting(
            stored.get(PATH_COUNT_FIELD),
            stored.get(NOISE_LOW_FIELD),
            stored.get(NOISE_HIGH_FIELD),
        )
    except ValueError:
        return DEFAULT_BACK_TEST_PATHS


def store_back_test_paths(setting: PathSetting, path: Optional[Path] = None) -> None:
    """Write ``setting``, read through ``path_setting``, under ``BACK_TEST_PATHS_KEY`` of ``path``, else ``options_path``."""
    from .price_paths import path_setting

    checked = path_setting(setting.count, setting.low_pct, setting.high_pct)
    _store_option(
        BACK_TEST_PATHS_KEY,
        {
            PATH_COUNT_FIELD: checked.count,
            NOISE_LOW_FIELD: checked.low_pct,
            NOISE_HIGH_FIELD: checked.high_pct,
        },
        _options_at(path),
    )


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


def phantom_values(held: Mapping) -> dict:
    """Each ``PHANTOM_FIELDS`` value ``held`` carries that the copy's ``declared_type_holds`` admits, else its ``AppSettings``' own."""
    from .clone.core.settings import AppSettings, declared_type_holds

    built = AppSettings()
    return {
        name: (
            held[name]
            if name in held and declared_type_holds(name, held[name])
            else getattr(built, name)
        )
        for name in PHANTOM_FIELDS
    }


def phantom_defaults(seed: Callable[[], Mapping], path: Optional[Path] = None) -> dict:
    """The set ``PHANTOM_DEFAULTS_KEY`` of ``path``, else ``options_path``, holds; with none held, ``seed``'s, stored once."""
    where = _options_at(path)
    held = _read_options(where)
    if held is None:
        return phantom_values({})
    stored = held.get(PHANTOM_DEFAULTS_KEY)
    if isinstance(stored, dict):
        return phantom_values(stored)
    copied = phantom_values(dict(seed()))
    try:
        _store_option(PHANTOM_DEFAULTS_KEY, copied, where)
    except OSError as exc:
        logger.warning(
            "the Simulator's Phantom Bots set was not kept in %s (%s)", where, exc
        )
    return copied


def store_phantom_defaults(values: Mapping, path: Optional[Path] = None) -> None:
    """Write ``values`` under ``PHANTOM_DEFAULTS_KEY`` of ``path``, else ``options_path``, refusing a type ``AppSettings`` refuses."""
    from .clone.core.settings import declared_type_holds

    if not isinstance(values, Mapping):
        raise TypeError(
            f"{PHANTOM_DEFAULTS_KEY} takes each field's name and value, not {values!r}"
        )
    refused = [
        name
        for name in PHANTOM_FIELDS
        if name in values and not declared_type_holds(name, values[name])
    ]
    if refused:
        raise TypeError(f"{PHANTOM_DEFAULTS_KEY} refuses the value of {refused}")
    _store_option(PHANTOM_DEFAULTS_KEY, phantom_values(values), _options_at(path))
