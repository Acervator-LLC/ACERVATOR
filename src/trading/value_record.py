"""Each exchange's saved total value: ``ValueRecord`` keeps one file per exchange, ``thinned`` bounds it, ``value_at`` reads a window's start."""

from __future__ import annotations

import bisect
import json
import logging
import math
from pathlib import Path
from typing import Optional

from ..core.io_utils import atomic_write_json
from ..core.log_paths import get_exchange_values_dir, path_segment
from .container.config import as_finite_float

logger = logging.getLogger("acervator.value_record")

MINUTE_S = 60.0
HOUR_S = 60 * MINUTE_S
DAY_S = 24 * HOUR_S

#: Seconds between two values ``PnlReader`` saves for one exchange.
RECORD_INTERVAL_S = MINUTE_S

#: Each age span with the step ``thinned`` keeps one value per: minutes, then hours, then days.
TIERS: tuple[tuple[float, float], ...] = (
    (25 * HOUR_S, MINUTE_S),
    (33 * DAY_S, HOUR_S),
    (400 * DAY_S, DAY_S),
)

#: The most values ``thinned`` keeps: one per step of each ``TIERS`` span, plus one at its edge.
MOST_VALUES = sum(
    math.ceil((span - before) / step) + 1
    for (span, step), before in zip(TIERS, (0.0, *(span for span, _ in TIERS[:-1])))
)

#: The suffix of each exchange's file under ``get_exchange_values_dir``.
RECORD_SUFFIX = ".json"


def step_at(age_s: float) -> Optional[float]:
    """The ``TIERS`` step a value ``age_s`` seconds old is kept at, None past the last span."""
    for span, step in TIERS:
        if age_s <= span:
            return step
    return None


def thinned(values: list, now_s: float) -> list:
    """``values`` keeping the oldest value of each ``step_at`` step at ``now_s``, dropping any past the last span."""
    kept: list = []
    seen: set = set()
    for at_s, usd in values:
        step = step_at(now_s - at_s)
        if step is None:
            continue
        bucket = (step, math.floor(at_s / step))
        if bucket in seen:
            continue
        seen.add(bucket)
        kept.append((at_s, usd))
    return kept


def value_at(values: list, start_s: float, now_s: float) -> Optional[tuple]:
    """The newest of ``values`` at or before ``start_s``, at most two ``step_at`` steps older, else None."""
    step = step_at(now_s - start_s)
    if step is None:
        return None
    index = bisect.bisect_right([at_s for at_s, _usd in values], start_s)
    if index == 0:
        return None
    at_s, usd = values[index - 1]
    return (at_s, usd) if start_s - at_s <= 2 * step else None


def read_values(path: Path) -> list:
    """The (seconds, dollars) pairs ``path`` holds, oldest first; none where it is absent or unreadable."""
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as exc:
        logger.warning(
            "Saved exchange values: %s could not be read (%s); its record starts again",
            path.name,
            exc,
        )
        return []
    rows = held.get("values") if isinstance(held, dict) else None
    pairs = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, list) or len(row) != 2:
            continue
        at_s, usd = as_finite_float(row[0]), as_finite_float(row[1])
        if at_s is not None and usd is not None:
            pairs.append((at_s, usd))
    return sorted(pairs)


class ValueRecord:
    """One exchange's saved ``values`` as (seconds, dollars), oldest first, kept in ``path``."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.values: list = read_values(self.path)

    def add(self, at_s: float, usd: float, now_s: float) -> bool:
        """Append ``usd`` at ``at_s`` past the newest value, ``thinned`` at ``now_s``, and write ``path``."""
        if not (math.isfinite(at_s) and math.isfinite(usd)):
            return False
        if self.values and at_s <= self.values[-1][0]:
            return False
        self.values = thinned([*self.values, (at_s, usd)], now_s)
        payload = {"values": [[at, value] for at, value in self.values]}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write_json(self.path, payload, indent=None)
        except OSError as exc:
            logger.warning(
                "Saved exchange values: %s was not written (%s)", self.path.name, exc
            )
            return False
        return True


def record_path(exchange_id: str, folder: Optional[Path] = None) -> Path:
    """The ``RECORD_SUFFIX`` file of ``exchange_id`` under ``folder``, else ``get_exchange_values_dir``."""
    root = Path(folder) if folder is not None else get_exchange_values_dir()
    return root / (path_segment(exchange_id) + RECORD_SUFFIX)
