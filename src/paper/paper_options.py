"""Paper's own options, ``paper_options_path`` under ``get_paper_root``, apart from Live's ``AppSettings``."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Optional

from ..core.io_utils import atomic_write_json
from ..trading.ta_engine import DEFAULT_WEIGHTS, weights_from_settings
from .paper_paths import paper_options_path

logger = logging.getLogger("acervator.paper.paper_options")

#: Paper's own indicator weights, each indicator's name and weight.
TA_WEIGHTS_KEY = "ta_indicator_weights"


def _options_at(path: Optional[Path]) -> Path:
    """``path``, else ``paper_options_path``."""
    return Path(path) if path is not None else paper_options_path()


def _read_options(where: Path) -> Optional[dict]:
    """The mapping ``where`` holds, empty where the file is missing, None where it is unreadable or no mapping."""
    try:
        held = json.loads(where.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        logger.warning("Paper's options in %s could not be read (%s)", where, exc)
        return None
    return held if isinstance(held, dict) else None


def _store_option(key: str, value: object, where: Path) -> None:
    """Write ``value`` under ``key`` of ``where``, keeping every other key a readable ``where`` holds."""
    held = _read_options(where) or {}
    held[key] = value
    atomic_write_json(where, held)


def ta_weights(
    seed: Callable[[], Mapping], path: Optional[Path] = None
) -> dict[str, float]:
    """The twelve weights ``TA_WEIGHTS_KEY`` of ``path``, else ``paper_options_path``, holds; with none held, ``seed``'s, stored once."""
    where = _options_at(path)
    held = _read_options(where)
    if held is None:
        return dict(DEFAULT_WEIGHTS)
    stored = held.get(TA_WEIGHTS_KEY)
    if isinstance(stored, dict):
        return weights_from_settings(stored)
    copied = weights_from_settings(dict(seed()))
    try:
        _store_option(TA_WEIGHTS_KEY, copied, where)
    except OSError as exc:
        logger.warning("Paper's indicator weights were not kept in %s (%s)", where, exc)
    return copied


def store_ta_weights(weights: Mapping, path: Optional[Path] = None) -> None:
    """Write ``weights``, read through ``weights_from_settings``, under ``TA_WEIGHTS_KEY`` of ``path``, else ``paper_options_path``."""
    if not isinstance(weights, Mapping):
        raise TypeError(
            f"{TA_WEIGHTS_KEY} takes each indicator's name and weight, not {weights!r}"
        )
    _store_option(
        TA_WEIGHTS_KEY, weights_from_settings(dict(weights)), _options_at(path)
    )
