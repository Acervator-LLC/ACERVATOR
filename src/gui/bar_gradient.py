"""``bar_reading`` turns one value and its range into the fill share and the colour every entry of ``BARS`` draws."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from ..trading.container.config import as_finite_float
from . import design_system as ds

RED_AT_LOWEST = "lowest"
RED_AT_HIGHEST = "highest"

EMPTY_SHARE = 0.0
HALF_SHARE = 0.5
FULL_SHARE = 1.0

#: Red, orange, yellow, green and blue from ``design_system``, one per equal fifth of the scale, bottom to top.
SCALE_COLORS: tuple[str, ...] = (
    ds.ERROR,
    ds.WARNING_STRONG,
    ds.ACCENT_GOLD,
    ds.SUCCESS,
    ds.SCALE_BLUE,
)

#: Each ``SCALE_COLORS`` entry at the middle of its fifth, so yellow sits at ``HALF_SHARE``.
GRADIENT_STOPS: tuple[tuple[float, str], ...] = tuple(
    ((2 * at + 1) / (2 * len(SCALE_COLORS)), color)
    for at, color in enumerate(SCALE_COLORS)
)

#: The top edge of each fifth: the four edges between the fifths, then ``FULL_SHARE``.
FIFTH_EDGES: tuple[float, ...] = tuple(
    (at + 1) / len(SCALE_COLORS) for at in range(len(SCALE_COLORS))
)

#: The colour a bar and its figure draw while ``is_zero`` holds for their value.
ZERO_COLOR = ds.TEXT_MAX
ZERO_VALUE = 0.0

#: The colour a bar and its figure draw while ``bar_reading`` cannot read the value or its range.
UNREADABLE_COLOR = ds.STATUS_NEUTRAL

#: The sign each direction name gives a directed bar's colour share.
DIRECTION_SIGNS = {"BULLISH": 1.0, "BEARISH": -1.0}
NO_SIGN = 0.0

CHANNEL_DIGITS = 2
HEX_BASE = 16
RGB_FORMAT = "#{:02x}{:02x}{:02x}"


@dataclass(frozen=True)
class Bar:
    """One entry of ``BARS``: its ``hosts``, its ``value`` and ``span`` sources, ``red_at`` and ``directed``."""

    name: str
    hosts: tuple[str, ...]
    value: str
    span: str
    red_at: str = RED_AT_LOWEST
    directed: bool = False


@dataclass(frozen=True)
class BarReading:
    """``bar_reading``'s answer: the fill ``share``, its ``rgb`` and ``color``, and whether it was ``readable``."""

    share: float
    rgb: tuple[int, int, int]
    color: str
    readable: bool


def rgb_of(color: str) -> tuple[int, int, int]:
    """The three channels of one ``#rrggbb`` ``color``."""
    digits = color.lstrip("#")
    red, green, blue = (
        int(digits[at : at + CHANNEL_DIGITS], HEX_BASE) for at in (0, 2, 4)
    )
    return red, green, blue


def color_of(rgb: tuple[int, int, int]) -> str:
    """``rgb`` as the ``#rrggbb`` string ``RGB_FORMAT`` writes."""
    return RGB_FORMAT.format(*rgb)


def whole(number: float) -> int:
    """``number`` rounded to the nearest whole number, a half rounding up."""
    return int(math.floor(number + HALF_SHARE))


def gradient_rgb(position: float) -> tuple[int, int, int]:
    """The channels at ``position`` along ``GRADIENT_STOPS``: straight between two stops, the end stop's colour past either end stop."""
    at = min(max(position, GRADIENT_STOPS[0][0]), GRADIENT_STOPS[-1][0])
    for (low, low_color), (high, high_color) in zip(
        GRADIENT_STOPS, GRADIENT_STOPS[1:], strict=False
    ):
        if at <= high:
            part = (at - low) / (high - low)
            low_rgb, high_rgb = rgb_of(low_color), rgb_of(high_color)
            red, green, blue = (
                whole(one + (two - one) * part)
                for one, two in zip(low_rgb, high_rgb, strict=True)
            )
            return red, green, blue
    return rgb_of(GRADIENT_STOPS[-1][1])


def color_position(bar: Bar, share: float, direction: Any) -> float:
    """Where ``share`` reads along ``GRADIENT_STOPS``: signed about the half for a ``directed`` bar, else from ``red_at``."""
    if bar.directed:
        sign = DIRECTION_SIGNS.get(str(direction), NO_SIGN)
        return HALF_SHARE + HALF_SHARE * sign * share
    if bar.red_at == RED_AT_HIGHEST:
        return FULL_SHARE - share
    return share


def is_zero(bar: Bar, number: float, direction: Any) -> bool:
    """Whether ``number`` reads exactly ``ZERO_VALUE``, signed by ``direction`` for a ``directed`` bar."""
    if bar.directed:
        return number * DIRECTION_SIGNS.get(str(direction), NO_SIGN) == ZERO_VALUE
    return number == ZERO_VALUE


def bar_reading(
    bar: Bar,
    value: Any,
    lowest: Any = EMPTY_SHARE,
    highest: Any = FULL_SHARE,
    direction: Any = None,
) -> BarReading:
    """``bar``'s share of ``value`` from ``lowest`` to ``highest``, held 0 to 1, and its colour: ``ZERO_COLOR`` while ``is_zero``, else at ``color_position``."""
    number = as_finite_float(value)
    low = as_finite_float(lowest)
    high = as_finite_float(highest)
    if number is None or low is None or high is None or high == low:
        return BarReading(
            EMPTY_SHARE, rgb_of(UNREADABLE_COLOR), UNREADABLE_COLOR, False
        )
    share = min(max((number - low) / (high - low), EMPTY_SHARE), FULL_SHARE)
    if is_zero(bar, number, direction):
        rgb = rgb_of(ZERO_COLOR)
    else:
        rgb = gradient_rgb(color_position(bar, share, direction))
    return BarReading(share, rgb, color_of(rgb), True)


def fill_px(share: Any, length_px: Any) -> int:
    """``share`` of ``length_px`` to the nearest whole pixel; 0 while either is unreadable."""
    read = as_finite_float(share)
    length = as_finite_float(length_px)
    if read is None or length is None:
        return 0
    return whole(min(max(read, EMPTY_SHARE), FULL_SHARE) * length)


INDICATOR_BAR = Bar(
    name="TA-IVP indicator bar",
    hosts=(
        "src/gui/indicator_panel.py, in ConfidenceBarsWidget",
        "src/gui/paper/paper_indicator_panel.py, in ConfidenceBarsWidget",
        "src/gui/simulator/sim_indicator_panel.py, in ConfidenceBarsWidget",
        "src/gui/web/indicator_panel.js, in Bar",
        "src/gui/web/paper_indicator_panel.js, in Bar",
        "src/gui/web/sim_indicator_panel.js, in Bar",
        "src/gui/main_tabs/indicator_panel_surface.py, in indicator_cell_colors",
    ),
    value="src/trading/indicators/types.py, in Signal: confidence, signed by direction",
    span="src/trading/indicators/types.py, in Signal: confidence runs 0.0 to 1.0",
    directed=True,
)

NET_PILLAR = Bar(
    name="TA-IVP Net pillar",
    hosts=(
        "src/gui/indicator_panel.py, in CollatedPillarsWidget",
        "src/gui/paper/paper_indicator_panel.py, in CollatedPillarsWidget",
        "src/gui/simulator/sim_indicator_panel.py, in CollatedPillarsWidget",
        "src/gui/web/indicator_panel.js, in Pillar",
        "src/gui/web/paper_indicator_panel.js, in Pillar",
        "src/gui/web/sim_indicator_panel.js, in Pillar",
        "src/gui/main_tabs/indicator_panel_surface.py, in net_cell",
    ),
    value="src/trading/ta_engine.py, in VotingEngine._aggregate: net_score",
    span=(
        "src/trading/ta_engine.py, in VotingEngine._aggregate: minus to plus "
        "voted_weight, the divisor consensus_confidence takes, read as net_score "
        "over consensus_confidence"
    ),
)

COMP_PILLAR = Bar(
    name="TA-IVP Comp pillar",
    hosts=NET_PILLAR.hosts[:-1]
    + ("src/gui/main_tabs/indicator_panel_surface.py, in comp_cell",),
    value="src/trading/ata_gate_scan.py, in composite_net",
    span=(
        "the largest NET_PILLAR span among the rows of one reading, since "
        "composite_net averages those rows' net_score"
    ),
)

CONF_PILLAR = Bar(
    name="TA-IVP Conf pillar",
    hosts=NET_PILLAR.hosts[:-1]
    + ("src/gui/main_tabs/indicator_panel_surface.py, in conf_cell",),
    value=(
        "src/trading/ta_engine.py, in VotingEngine._aggregate: "
        "consensus_confidence, signed by consensus_direction"
    ),
    span="src/trading/indicators/types.py, in VotingSummary: 0.0 to 1.0",
    directed=True,
)

CONF_CELL_BAR = Bar(
    name="TA-IVP Conf cell bar",
    hosts=(
        "src/gui/widgets/conf_cell_bar.py, in paint_conf_cell",
        "src/gui/web/indicator_panel.js, in confBar",
        "src/gui/web/paper_indicator_panel.js, in confBar",
        "src/gui/web/sim_indicator_panel.js, in confBar",
        "src/gui/main_tabs/indicator_panel_surface.py, in conf_bar",
    ),
    value=CONF_PILLAR.value,
    span=CONF_PILLAR.span,
    directed=True,
)

CONF_BLOCK_BAR = Bar(
    name="Market Inspector grid Conf block bar",
    hosts=(
        "src/gui/main_tabs/indicator_panel_surface.py, in confidence_bar",
        "src/gui/main_tabs/market_inspector_surface.py, in panel_aggregate_cells",
    ),
    value=CONF_PILLAR.value,
    span=CONF_PILLAR.span,
    directed=True,
)

TIMING_BAR = Bar(
    name="TA-IVP Timing bar",
    hosts=(
        "src/gui/widgets/zone_timing_row.py, in ZoneTimingRow",
        "src/gui/web/indicator_panel.js, in TimingRow",
        "src/gui/web/paper_indicator_panel.js, in TimingRow",
        "src/gui/web/sim_indicator_panel.js, in TimingRow",
    ),
    value="src/trading/zone_phase.py, in zone_phase: the named phase's share",
    span=(
        "src/trading/zone_phase.py, in share_between: 0.0 at the phase's start "
        "price to 1.0 at its end price"
    ),
)

API_FIGURE = Bar(
    name="status bar API figure",
    hosts=("src/gui/main_tabs/main_window_surface.py, in api_pill",),
    value="src/exchange/api_load_monitor.py, in APILoadMonitor.sample: load_score",
    span=(
        "src/exchange/api_load_monitor.py, in APILoadMonitor.safety_pct: 0.0 to "
        "the share where new phantom sets are refused"
    ),
    red_at=RED_AT_HIGHEST,
)

HISTORY_BUSY_BAR = Bar(
    name="History busy bar",
    hosts=(
        "src/gui/history_tab.py, in HistoryTab",
        "src/gui/web/history_tab.js",
    ),
    value="none: it runs while a fetch runs and holds no value",
    span="none",
)

#: Every bar the window draws, in both builds.
BARS: tuple[Bar, ...] = (
    INDICATOR_BAR,
    NET_PILLAR,
    COMP_PILLAR,
    CONF_PILLAR,
    CONF_CELL_BAR,
    CONF_BLOCK_BAR,
    TIMING_BAR,
    API_FIGURE,
    HISTORY_BUSY_BAR,
)
