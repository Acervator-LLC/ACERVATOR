"""``touch_read`` reads the price at or past the live band on the Target Delta's side, and the band's pace against ``BAND_PACE_MULTIPLE``."""

from __future__ import annotations

import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any, Optional

from .candle_feed import fill_empty_intervals, no_trade_candle
from .indicators.bollinger import BollingerBands
from .indicators.types import Candle
from .vote_boost import SCRUM_SIDE, FOLD_SIDE

BAND_PACE_MULTIPLE: float = 4.58
"""Youden's cut over 317,291 stored 5m touch steps: past this many normal band moves, a large candle forms."""

PACE_HISTORY: int = 20
"""The closed candles whose band moves ``normal_pace`` takes the median of."""

MS_PER_S: float = 1000.0
"""``Candle.timestamp`` counts milliseconds."""

UPPER_INDEX: int = 0
LOWER_INDEX: int = 2


@dataclass(frozen=True)
class BandRead:
    """One read's live ``upper`` and ``lower`` band at epoch millisecond ``at_ms``."""

    upper: float
    lower: float
    at_ms: float

    def edge(self, side: str) -> float:
        """``upper`` on ``SCRUM_SIDE``, else ``lower``."""
        return self.upper if side == SCRUM_SIDE else self.lower


@dataclass(frozen=True)
class BandTouch:
    """``touch_read``'s answer: the touched ``side``, the read ``price``, its band ``edge``, the ``pace`` multiple and ``racing``."""

    side: str = ""
    price: float = 0.0
    edge: float = 0.0
    pace: float = 0.0
    racing: bool = False


@dataclass(frozen=True)
class FormingOpen:
    """The ``price`` that opens the candle starting at epoch millisecond ``start_ms``."""

    start_ms: float
    price: float


def held_open(
    candles: Sequence[Candle],
    price: float,
    read_ms: float,
    timeframe_ms: float,
    held: Optional[FormingOpen],
) -> Optional[FormingOpen]:
    """The ``FormingOpen`` of ``read_ms``'s period on the grid of ``candles``, ``held`` or the epoch: the venue's, else ``held``, else ``price``."""
    if not (
        math.isfinite(read_ms) and math.isfinite(timeframe_ms) and timeframe_ms > 0
    ):
        return held
    grid_ms = 0.0
    if candles:
        grid_ms = float(candles[-1].timestamp)
    elif held is not None:
        grid_ms = held.start_ms
    periods = math.floor((read_ms - grid_ms) / timeframe_ms)
    start_ms = grid_ms + timeframe_ms * periods
    if candles and float(candles[-1].timestamp) >= start_ms:
        return FormingOpen(float(candles[-1].timestamp), float(candles[-1].open))
    if held is not None and held.start_ms == start_ms:
        return held
    if math.isfinite(price) and price > 0.0:
        return FormingOpen(start_ms, float(price))
    return None


def live_candles(
    candles: Sequence[Candle],
    price: float,
    now_ms: float,
    timeframe_ms: float,
    opened_at: Optional[FormingOpen] = None,
) -> list[Candle]:
    """``candles`` with ``price`` closing the forming candle, or opening one at ``opened_at`` past each skipped interval."""
    held = list(candles)
    if not held:
        return held
    last = held[-1]
    if now_ms < last.timestamp + timeframe_ms:
        forming = replace(
            last, close=price, high=max(last.high, price), low=min(last.low, price)
        )
        return held[:-1] + [forming]
    periods = math.floor((now_ms - last.timestamp) / timeframe_ms)
    skipped = [
        no_trade_candle(last, last.timestamp + timeframe_ms * step)
        for step in range(1, periods)
    ]
    start_ms = last.timestamp + timeframe_ms * periods
    open_px = price
    if opened_at is not None and opened_at.start_ms == start_ms:
        open_px = opened_at.price
    opened = Candle(
        timestamp=start_ms,
        open=open_px,
        high=max(open_px, price),
        low=min(open_px, price),
        close=price,
        volume=0.0,
    )
    return held + skipped + [opened]


def vote_candles(
    candles: Sequence[Candle],
    price: float,
    now_ms: float,
    timeframe_ms: float,
    count: int,
    opened_at: Optional[FormingOpen] = None,
) -> list[Candle]:
    """The newest ``count`` of ``live_candles`` at ``price`` and ``opened_at`` over ``fill_empty_intervals`` of ``candles``."""
    filled = fill_empty_intervals(candles, timeframe_ms, count)
    if not (math.isfinite(price) and price > 0.0):
        return filled
    return live_candles(filled, price, now_ms, timeframe_ms, opened_at)[-count:]


def closed_candles(
    candles: Sequence[Candle], now_ms: float, timeframe_ms: float
) -> list[Candle]:
    """The ``candles`` whose ``timeframe_ms`` period ended by ``now_ms``."""
    return [c for c in candles if c.timestamp + timeframe_ms <= now_ms]


def normal_pace(bands: Sequence[Any], side: str) -> float:
    """The median percent move of the ``side`` band over the last ``PACE_HISTORY`` steps of ``bands``; 0.0 short of them."""
    index = UPPER_INDEX if side == SCRUM_SIDE else LOWER_INDEX
    edges = [band[index] for band in bands[-(PACE_HISTORY + 1) :] if band is not None]
    if len(edges) <= PACE_HISTORY or min(edges) <= 0.0:
        return 0.0
    moves = [
        abs(edges[k] - edges[k - 1]) / edges[k - 1] * 100.0
        for k in range(1, len(edges))
    ]
    return statistics.median(moves)


def touch_side(delta: float, price: float, band: BandRead) -> str:
    """``SCRUM_SIDE`` at or past ``band.upper`` on a positive ``delta``, ``FOLD_SIDE`` at or past ``band.lower`` on a negative one."""
    if delta > 0 and price >= band.upper:
        return SCRUM_SIDE
    if delta < 0 and price <= band.lower:
        return FOLD_SIDE
    return ""


def pace_multiple(
    before: BandRead, now: BandRead, side: str, normal_pct: float, timeframe_ms: float
) -> float:
    """The ``side`` band's move from ``before`` to ``now``, scaled to one ``timeframe_ms`` candle by root time, over ``normal_pct``."""
    elapsed_ms = now.at_ms - before.at_ms
    start = before.edge(side)
    if elapsed_ms <= 0.0 or start <= 0.0:
        return 0.0
    move_pct = abs(now.edge(side) - start) / start * 100.0
    scaled_pct = move_pct * math.sqrt(timeframe_ms / elapsed_ms)
    if normal_pct > 0.0:
        return scaled_pct / normal_pct
    return math.inf if scaled_pct > 0.0 else 0.0


def touch_read(
    candles: Sequence[Candle],
    price: float,
    delta: float,
    before: Optional[BandRead],
    now_s: float,
    timeframe_s: float,
) -> tuple[BandTouch, Optional[BandRead]]:
    """The read's ``BandTouch`` and its ``BandRead``; the last closed candle's band stands in for an older ``before``."""
    if not candles or not (math.isfinite(price) and price > 0.0):
        return BandTouch(), before
    now_ms = now_s * MS_PER_S
    timeframe_ms = timeframe_s * MS_PER_S
    from .indicators.helpers import _window_has_no_range

    bands = BollingerBands()
    live_rows = live_candles(candles, price, now_ms, timeframe_ms)
    live = bands.bands(live_rows)[-1]
    if (
        live is None
        or _window_has_no_range([row.close for row in live_rows[-bands.period :]])
        or live[UPPER_INDEX] <= live[LOWER_INDEX]
    ):
        return BandTouch(), before
    read = BandRead(upper=live[UPPER_INDEX], lower=live[LOWER_INDEX], at_ms=now_ms)
    side = touch_side(delta, price, read)
    if not side:
        return BandTouch(), read
    closed = closed_candles(candles, now_ms, timeframe_ms)
    history = bands.bands(closed)
    last = history[-1] if history else None
    if last is not None:
        closed_ms = closed[-1].timestamp + timeframe_ms
        if before is None or before.at_ms < closed_ms:
            before = BandRead(
                upper=last[UPPER_INDEX], lower=last[LOWER_INDEX], at_ms=closed_ms
            )
    pace = 0.0
    if before is not None:
        normal = normal_pace(history, side)
        pace = pace_multiple(before, read, side, normal, timeframe_ms)
    touch = BandTouch(
        side=side,
        price=price,
        edge=read.edge(side),
        pace=pace,
        racing=pace > BAND_PACE_MULTIPLE,
    )
    return touch, read
