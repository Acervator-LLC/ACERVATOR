"""indicator_panel_surface.py -- the Indicator Voting Panel as plain data.

``IndicatorTableModel`` turns one ``multi_tf_summary`` into the rows and
cells a table draws, cell text and cell colours included.
``ConfidenceBarsModel`` holds the bar targets and steps the animation one
frame per call, so a caller drives frames rather than waiting on a clock.
``IndicatorPanelModel`` holds the header, the selector and the empty-state
text, and ``build_payload`` renders it.

``src.core.desktop_bridge`` registers ``view_model`` under ``METHOD``, which
is how the Electron renderer reaches this module.
``market_inspector_surface`` imports it as ``ivp``. Every value below is
written out here rather than read from ``src.gui.indicator_panel``. Nothing
here imports Qt.

``RAW_VALUE_INDICATORS`` render a raw value; every other indicator renders a
percentage. No indicator arithmetic happens here -- the voting engine has
already produced direction and confidence.
"""

from __future__ import annotations

from typing import Any, Optional

from dataclasses import asdict, is_dataclass

from ...exchange.timeframes import ALL_TIMEFRAMES
from ...trading import vote_boost as zone
from ...trading import zone_phase as phases
from ...trading.gate_chain import (
    RULE_ONE,
    ADXTrendSuppressionGate,
    BandPaceGate,
    BBProximityGate,
    CandleColourGate,
    CircuitBreakerGate,
    ContinuingTrendGate,
    DeltaPositiveGate,
    EfficiencyRatioRegimeGate,
    HTFDeferGate,
    HysteresisGate,
    IntervalGate,
    MidlineGate,
    SmartCeilingGate,
    TADirectionGate,
    TargetFiresGate,
    TrendHoldGate,
    ZoneTimingGate,
    ZScoreExtremityGate,
)

#: Each phase's short words for the row, then its full words, with the side, for the tooltip.
TIMING_PHASE_WORDS = {
    phases.PHASE_MOTD: (
        "MOTD + BBEx",
        "{side} MOTD + BBEx, the Minimum Opposing Trade Distance from the open tranche",
    ),
    phases.PHASE_APPROACH: (
        "Zone Approach",
        "{side} Zone Approach, from the band's midline to the zone's edge",
    ),
    phases.PHASE_TRAVEL: (
        "Zone Travel",
        "{side} Zone Travel, from the zone's edge to the band",
    ),
}

#: The row's short name and the tooltip's full name of each gate the zone releases, of zone timing, of band pace and of ``CandleColourGate``.
ZONE_GATE_WORDS = {
    CandleColourGate("scrum").name: (
        "Rule 1",
        f"{RULE_ONE}, no sale while the candle is red",
    ),
    CandleColourGate("fold").name: (
        "Rule 1",
        f"{RULE_ONE}, no buy while the candle is green",
    ),
    TADirectionGate("scrum").name: ("TA gate", "the TA gate"),
    TADirectionGate("fold").name: ("TA gate", "the TA gate"),
    TrendHoldGate.name: ("trend hold", "trend hold"),
    ADXTrendSuppressionGate.name: ("ADX", "ADX"),
    EfficiencyRatioRegimeGate.name: ("KER", "the efficiency ratio"),
    ZScoreExtremityGate.name: ("ZSc", "the z-score"),
    ZoneTimingGate("scrum").name: ("zone timing", "zone timing"),
    ZoneTimingGate("fold").name: ("zone timing", "zone timing"),
    BandPaceGate("fold").name: (
        "band pace",
        "the band moving past its normal pace, a large candle",
    ),
    ContinuingTrendGate("scrum").name: (
        "trend",
        "a continuing trend: two touching candles in a row, the newer stronger",
    ),
    ContinuingTrendGate("fold").name: (
        "trend",
        "a continuing trend: two touching candles in a row, the newer stronger",
    ),
}

from .. import bar_gradient as gradient
from .. import design_system as ds
from ..descriptions import INDICATOR_PANEL_DESCRIPTIONS, fitted
from . import privacy_dot_surface
from .native_chart_surface import (
    ARROW_GLYPH_FAMILY,
    CONTROL_HEIGHT_PX,
)

#: Net and Comp read as a share of their span, from minus one span to one span.
SPAN_LOWEST = -1.0
SPAN_HIGHEST = 1.0

#: The share of its space, up from its base, where a voter's bar and the Net and Comp pillars start.
CENTRE_LINE_SHARE = gradient.HALF_SHARE

#: The share of its space, up from its base, where the Conf pillar starts.
BASE_LINE_SHARE = gradient.EMPTY_SHARE


def indicator_reading(signal: Any) -> gradient.BarReading:
    """``INDICATOR_BAR``'s reading of one vote: its ``confidence``, its colour signed by its ``direction``."""
    reading = signal if isinstance(signal, dict) else {}
    return gradient.bar_reading(
        gradient.INDICATOR_BAR,
        reading.get("confidence"),
        direction=reading.get("direction"),
    )


def span_value(value: Any, span: Optional[float]) -> Optional[float]:
    """``value`` over ``span``: 0 for a zero ``value``, None while ``value`` or a needed ``span`` is unreadable."""
    read = as_finite_float(value)
    if read is None:
        return None
    if read == 0.0:
        return 0.0
    if span is None or span <= 0.0:
        return None
    return read / span


def vote_span(tf_data: Any) -> Optional[float]:
    """The weight that voted on one row, its ``net_score`` over its ``confidence``; None without a positive ``confidence``."""
    entry = tf_data if isinstance(tf_data, dict) else {}
    net = as_finite_float(entry.get("net_score"))
    conf = as_finite_float(entry.get("confidence"))
    if net is None or conf is None or conf <= 0.0:
        return None
    return abs(net) / conf


def comp_span(multi_tf_summary: Any) -> Optional[float]:
    """The largest ``vote_span`` among the rows of ``multi_tf_summary``, the rows ``composite_net`` averages."""
    rows = multi_tf_summary.values() if isinstance(multi_tf_summary, dict) else []
    spans = [span for span in (vote_span(row) for row in rows) if span is not None]
    return max(spans) if spans else None


def net_reading(tf_data: Any) -> gradient.BarReading:
    """``NET_PILLAR``'s reading: ``net_score`` over minus to plus its ``vote_span``, its ``share`` a half at zero."""
    entry = tf_data if isinstance(tf_data, dict) else {}
    return gradient.bar_reading(
        gradient.NET_PILLAR,
        span_value(entry.get("net_score"), vote_span(entry)),
        SPAN_LOWEST,
        SPAN_HIGHEST,
    )


def comp_reading(tf_data: Any, multi_tf_summary: Any) -> gradient.BarReading:
    """``COMP_PILLAR``'s reading: ``composite_net`` over minus to plus the ``comp_span`` of ``multi_tf_summary``."""
    entry = tf_data if isinstance(tf_data, dict) else {}
    return gradient.bar_reading(
        gradient.COMP_PILLAR,
        span_value(entry.get("composite_net"), comp_span(multi_tf_summary)),
        SPAN_LOWEST,
        SPAN_HIGHEST,
    )


def conf_reading(tf_data: Any) -> gradient.BarReading:
    """``CONF_PILLAR``'s reading: ``confidence``, its colour signed by the row's ``direction``."""
    entry = tf_data if isinstance(tf_data, dict) else {}
    return gradient.bar_reading(
        gradient.CONF_PILLAR,
        entry.get("confidence"),
        direction=entry.get("direction"),
    )


def timing_share(bar: dict) -> Optional[float]:
    """``bar``'s share at its printed whole percent: 1 once ``reached``, else at most ``TIMING_UNREACHED_CEILING`` percent; None while unreadable."""
    if bar.get("reached") is True:
        return gradient.FULL_SHARE
    read = gradient.bar_reading(gradient.TIMING_BAR, bar.get("share"))
    if not read.readable:
        return None
    percent = min(TIMING_UNREACHED_CEILING, gradient.whole(read.share * PERCENT_SCALE))
    return percent / PERCENT_SCALE


def timing_bar_reading(bar: dict) -> gradient.BarReading:
    """``TIMING_BAR``'s reading of one phase bar at its ``timing_share``."""
    return gradient.bar_reading(gradient.TIMING_BAR, timing_share(bar))


METHOD = "indicator_panel.state"

LOGGER_NAME = "acervator.gui"

PANEL_KIND = "IndicatorVotingPanel"
PANEL_BASE_KIND = "QWidget"
BARS_KIND = "ConfidenceBarsWidget"
BARS_BASE_KIND = "QWidget"
DOT_KIND = "_IVPPrivacyDot"
DOT_BASE_KIND = "QPushButton"
TABLE_KIND = "QTableWidget"
CELL_KIND = "QTableWidgetItem"

TITLE_TEXT = "TA-IVP"
#: The title's size, the design system's card title size, larger than ``HEADER_TEXT_FONT_PX``.
TITLE_FONT_PX = ds.TYPE_H4
#: The colour every header text draws in, the colour the enabled arrows draw their glyphs in.
HEADER_TEXT_COLOR = ds.PRIMARY
TITLE_STYLE_SHEET = f"font-size: {TITLE_FONT_PX}px; color: {HEADER_TEXT_COLOR};"
BARS_ACCESSIBLE_NAME = "Indicator Confidence Bar Graph"
STALENESS_ACCESSIBLE_NAME = "TA Staleness Banner"
RATE_STRIP_ACCESSIBLE_NAME = "Currency Rate Strip"

# Qt's alpha channel is a 0-255 byte; CSS wants 0-1. A published byte
# is multiplied by ALPHA_UNIT on the way to a CSS colour.
ALPHA_SCALE = 255.0
ALPHA_UNIT = 1.0 / ALPHA_SCALE

#: A 0-1 fraction reaches CSS as a percentage of this.
PERCENT_SCALE = 100.0

CONTAINER_SPACING_PX = 2

CONTAINER = {
    "margins_px": [0, 0, 0, 0],
    "spacing_px": CONTAINER_SPACING_PX,
    "children": [
        "header",
        "staleness",
        "rate_strip",
        "row_a",
        "row_b",
        "locks",
    ],
}

from .exchange_tab_surface import PRIVACY_SLOT_HEIGHT_PX

#: The header's parts, left to right; with no anchors each takes an even share of the header's width.
HEADER_PART_ORDER = ["title", "timing", "selector"]
HEADER_PART_STRETCH = [1, 1, 1]
HEADER_PART_ALIGNMENT = {"title": "center", "timing": "center", "selector": "right"}
HEADER_MARGINS_PX = [4, 2, 4, 2]
HEADER_TEXT_FONT_PX = 10
HEADER_ACCESSIBLE_NAME = "TA-IVP Header"
SELECTOR_ACCESSIBLE_NAME = "TA-IVP Bot Selector"
SELECTOR_TEXT_ALIGNMENT = "center"
#: The Bot selector's height in pixels, the Privacy Mode button's height.
SELECTOR_HEIGHT_PX = PRIVACY_SLOT_HEIGHT_PX
#: The selector's frame line and its drop arrow's width, in pixels, in both builds.
SELECTOR_BORDER_PX = 1
SELECTOR_DROP_WIDTH_PX = 16
SELECTOR_STYLE_SHEET = (
    f"QComboBox {{ padding: 0px; color: {HEADER_TEXT_COLOR}; }}"
    f"QComboBox::drop-down {{ width: {SELECTOR_DROP_WIDTH_PX}px; }}"
)
#: The style a header text other than the title takes: ``HEADER_TEXT_COLOR`` at ``size_px``.
HEADER_TEXT_STYLE_FORMAT = "color: {color}; font-size: {size_px}px;"
BOT_LABEL_STYLE_SHEET = HEADER_TEXT_STYLE_FORMAT.format(
    color=HEADER_TEXT_COLOR, size_px=HEADER_TEXT_FONT_PX
)
BOT_LABEL_TEXT = "Bot:"
#: Pixels the sector square's right edge may pass the header's and still lie over it.
HEADER_ANCHOR_SLACK_PX = 1

HEADER = {
    "margins_px": list(HEADER_MARGINS_PX),
    "spacing_px": CONTAINER_SPACING_PX,
    "parts": list(HEADER_PART_ORDER),
    "part_stretch": list(HEADER_PART_STRETCH),
    "part_alignments": dict(HEADER_PART_ALIGNMENT),
    "part_spacing_px": CONTAINER_SPACING_PX,
    "bot_label_text": BOT_LABEL_TEXT,
    "text_font_px": HEADER_TEXT_FONT_PX,
    "text_color": HEADER_TEXT_COLOR,
    "title_font_px": TITLE_FONT_PX,
    "selector_text_alignment": SELECTOR_TEXT_ALIGNMENT,
    "selector_height_px": SELECTOR_HEIGHT_PX,
    "selector_border_px": SELECTOR_BORDER_PX,
    "selector_drop_width_px": SELECTOR_DROP_WIDTH_PX,
    "selector_tooltip": INDICATOR_PANEL_DESCRIPTIONS["bot_selector"],
    "anchor_slack_px": HEADER_ANCHOR_SLACK_PX,
}

TITLE_HEADING_PROPERTY = "heading"
LOCKS_MUTED_PROPERTY = "muted"


#: The family the Charts tab's own arrows carry, and a smaller glyph and width.
PREV_BOT_TEXT = "◀"
NEXT_BOT_TEXT = "▶"
PREV_BOT_TOOLTIP = "Show the previous bot."
NEXT_BOT_TOOLTIP = "Show the next bot."
ARROW_WIDTH_PX = 24
ARROW_HEIGHT_PX = CONTROL_HEIGHT_PX
ARROW_GLYPH_PX = 12
ARROW_BORDER_PX = 1
#: The arrow glyph's ink width in pixels at ``ARROW_GLYPH_PX`` in Segoe UI Symbol, read off Qt.
ARROW_GLYPH_INK_PX = 10
#: The TA-IVP selector's arrows: the glyph's ink, ``ARROW_BORDER_PX`` and 1 px clear on each side.
SELECTOR_ARROW_WIDTH_PX = ARROW_GLYPH_INK_PX + 2 * (ARROW_BORDER_PX + 1)

#: A press moves the dropdown this many places, and stops at either end.
STEP_BACK = -1
STEP_ON = 1

ARROW_STYLE_SHEET = (
    f"QPushButton {{ background: {ds.SURFACE_CONTROL}; color: {HEADER_TEXT_COLOR}; "
    f"border: {ARROW_BORDER_PX}px solid {ds.GLOW_PRIMARY_EDGE}; "
    f"border-radius: {ds.RADIUS_XS}px; "
    f"font-family: {ARROW_GLYPH_FAMILY}; font-size: {ARROW_GLYPH_PX}px; "
    "padding: 0px; }"
    f"QPushButton:hover {{ background: {ds.GLOW_PRIMARY_FAINT}; "
    f"border: {ARROW_BORDER_PX}px solid {ds.PRIMARY}; }}"
    f"QPushButton:disabled {{ background: {ds.CARD_METRIC_BORDER}; "
    f"color: {ds.TEXT_PLACEHOLDER}; "
    f"border: {ARROW_BORDER_PX}px solid {ds.CARD_METRIC_BORDER}; }}"
)


def arrows_payload() -> dict:
    """The selector's two arrows as the page draws them, glyphs, size and skin."""
    return {
        "previous": {
            "text": PREV_BOT_TEXT,
            "tooltip": PREV_BOT_TOOLTIP,
            "step": STEP_BACK,
        },
        "next": {
            "text": NEXT_BOT_TEXT,
            "tooltip": NEXT_BOT_TOOLTIP,
            "step": STEP_ON,
        },
        "width_px": SELECTOR_ARROW_WIDTH_PX,
        "height_px": ARROW_HEIGHT_PX,
        "glyph_px": ARROW_GLYPH_PX,
        "glyph_family": ARROW_GLYPH_FAMILY,
        "style_sheet": ARROW_STYLE_SHEET,
    }


def selector_text_px(width_at: Any, room_px: float) -> int:
    """The size the Bot selector draws its shown words at: ``fitted_font_px`` of those words in ``room_px``, from ``HEADER_TEXT_FONT_PX``.

    Each build calls it with ``width_at`` measuring the words in its own selector face, at a size in pixels.
    """
    from .bot_status_table_surface import fitted_font_px

    return fitted_font_px(width_at, room_px, HEADER_TEXT_FONT_PX)


def header_payload() -> dict:
    """``HEADER`` with ``text_floor_px``, the least size ``selector_text_px`` steps down to."""
    from .bot_status_table_surface import CELL_MIN_FONT_PX

    return dict(HEADER, text_floor_px=CELL_MIN_FONT_PX)


def header_anchors(left_x: float, right_x: float) -> dict:
    """The header's anchors, each a window x: the Market Sector square's left and right edges."""
    return {"left_x": left_x, "right_x": right_x}


#: The console line prefix a page writes its Bot selector's shown words' widths on, for ``fitted_text_px``.
FIT_PREFIX = "acervator-fit:"


def page_anchors(anchors: dict, origin_x: float, zoom: float) -> dict:
    """``anchors`` moved from window pixels into a page's: less the view's window x ``origin_x``, over its ``zoom``."""
    scale = zoom or 1.0
    return {key: (value - origin_x) / scale for key, value in anchors.items()}


def panel_script(module: str, setter: str, value: Any) -> str:
    """The one JS statement handing ``value`` to the ``setter`` of the page's ``module`` global."""
    import json

    held = json.dumps(value, ensure_ascii=True)
    return f"window.{module} && window.{module}.{setter}({held});"


def fitted_text_px(report: str) -> Optional[int]:
    """``selector_text_px`` of one ``FIT_PREFIX`` report's ``widths`` by size and its ``room``, or None for a report that does not parse."""
    import json
    import math

    try:
        held = json.loads(report)
        widths = {int(size): float(wide) for size, wide in dict(held["widths"]).items()}
        room = float(held["room"])
    except (TypeError, ValueError, KeyError):
        return None
    return selector_text_px(lambda size: widths.get(size, math.inf), room)


def square_over_header(
    width_px: float, anchors: dict[str, float], lead_px: float = 0
) -> bool:
    """True while ``anchors`` put the sector square, ``lead_px`` and a gap wholly over a header ``width_px`` wide."""
    return (
        anchors["left_x"] - CONTAINER_SPACING_PX - lead_px >= HEADER_MARGINS_PX[0]
        and anchors["right_x"] <= width_px + HEADER_ANCHOR_SLACK_PX
    )


def header_spans(
    width_px: float,
    anchors: Optional[dict] = None,
    lead_px: float = 0,
    title_px: float = 0,
) -> dict:
    """Each ``HEADER_PART_ORDER`` part's edges: even shares, or with ``anchors`` even gaps between the title, timing and selector parts."""
    left, right = HEADER_MARGINS_PX[0], HEADER_MARGINS_PX[2]
    gap = CONTAINER_SPACING_PX
    count = len(HEADER_PART_ORDER)
    share = (width_px - left - right - gap * (count - 1)) / count
    if not anchors or not square_over_header(width_px, anchors, lead_px):
        return {
            name: (left + at * (share + gap), left + at * (share + gap) + share)
            for at, name in enumerate(HEADER_PART_ORDER)
        }
    selector_left = anchors["left_x"] - gap - lead_px
    spare = max(0.0, selector_left - left - title_px - share - 2 * gap)
    timing_right = max(left, selector_left - gap - spare / count)
    timing_left = min(timing_right, max(left + title_px + gap, timing_right - share))
    return {
        "title": (left, max(left, timing_left - gap)),
        "timing": (timing_left, timing_right),
        "selector": (selector_left, min(width_px, anchors["right_x"])),
    }


TIMING_KIND = "ZoneTimingRow"
TIMING_ACCESSIBLE_NAME = "TA-IVP Timing Row"
TIMING_TITLE_TEXT = "Timing"
TIMING_FORMAT = "{title}: {words}."
TIMING_NO_READING_STATE = "no reading"
TIMING_NO_READING_TEXT = "no reading yet"
TIMING_FONT_PX = HEADER_TEXT_FONT_PX
TIMING_SPACING_PX = 4
#: The phase bar's least width, where its part leaves it no more, and the gap beside it.
TIMING_BAR_WIDTH_PX = 12
TIMING_BAR_GAP_PX = 1
TIMING_BAR_HEIGHT_PX = 8
TIMING_PERCENT_FORMAT = "{percent}%"
#: The most percent a phase reads before it is reached, so only a reached phase reads 100%.
TIMING_UNREACHED_CEILING = 99
TIMING_SIDE_TEXT = {zone.SCRUM_SIDE: "Scrum", zone.FOLD_SIDE: "Fold"}
#: Each outside reason's short words for the row, then its full words for the tooltip.
TIMING_OUTSIDE_TEXT = {
    zone.ZONE_OFF_SIDE: ("outside the zone", "outside the zone"),
    zone.ZONE_UNDER_INTERVAL: (
        "outside, under the interval",
        "outside the zone, the Target Delta is under the interval",
    ),
    zone.ZONE_NOT_READ: (
        "outside, not read",
        "outside the zone, no zone test on the last read",
    ),
}
#: Each in-zone state's short words after the phase, a hold by its gate's short name, then its full words for the tooltip.
TIMING_STATE_FORMATS = {
    zone.ZONE_WAITING: ("waiting", "waiting, the vote reads deeper"),
    zone.ZONE_TRADE_NOW: ("trade now", "trade now"),
    zone.ZONE_LATE_TURN: ("late turn", "late turn"),
    zone.ZONE_HELD: ("{hold}", "held by {hold}"),
}
TIMING_HELD_ALONE_FORMATS = ("held", "held")
TIMING_UNDER_INTERVAL_WORDS = (
    "Interval",
    "the Target Delta is under the interval",
)
TIMING_OUTCOME_FORMAT = "{phase}, {outcome}"
TIMING_BAR_SUMMARY_FORMAT = "{phase} {percent}%"
TIMING_BAR_SUMMARY_JOIN = ", "
TIMING_SUMMARY_END = "."
TIMING_TOOLTIP_FORMAT = (
    "Line {line:.4f} x{scale:.2f}, boost {boost:.4f}: bar {bar:.4f}. "
    "Vote {direction} {confidence:.4f}, gap {gap:.4f}."
)
TIMING_NO_VOTE_TEXT = "NONE"
TIMING_OUTSIDE_TOOLTIP = (
    "No phase on this read: it held no band or no Target Delta side."
)
TIMING_NO_READING_TOOLTIP = "No zone reading for this bot yet."

#: Zone states of a read whose gate chain fired, worded trade now by ``counted_state`` only on a Trade Now count.
FIRED_STATES = (zone.ZONE_FIRED, zone.ZONE_LATE_TURN)
#: The states ``counted_state`` gives a Trade Now count, whose words say an order went out.
TRADE_NOW_STATES = (zone.ZONE_TRADE_NOW, zone.ZONE_LATE_TURN)
#: The hold ``counted_state`` names when the gate chain fired and no order to re-zero went out.
UNSENT_HOLD = "unsent"
#: The row's short name and the tooltip's full name of each holding gate ``timing_payload`` names.
HOLD_WORDS = {
    UNSENT_HOLD: ("check", "a check after the gate chain"),
    HysteresisGate("scrum").name: ("MOTD", "Minimum Opposing Trade Distance"),
    HysteresisGate("fold").name: ("MOTD", "Minimum Opposing Trade Distance"),
    CircuitBreakerGate("scrum").name: ("CB", "Circuit Breaker"),
    CircuitBreakerGate("fold").name: ("CB", "Circuit Breaker"),
    SmartCeilingGate.name: ("Ceiling", "Position Ceiling"),
    MidlineGate("scrum").name: ("phantom", "the phantom lock"),
    MidlineGate("fold").name: ("phantom", "the phantom lock"),
    HTFDeferGate("scrum").name: ("HTF", "the higher-timeframe defer"),
    HTFDeferGate("fold").name: ("HTF", "the higher-timeframe defer"),
    IntervalGate.name: ("Interval", "Opposing Trade Interval"),
    DeltaPositiveGate.name: ("Target Delta", "the Target Delta's side"),
    BBProximityGate("scrum").name: ("BB Tolerance", "BB Tolerance"),
    BBProximityGate("fold").name: ("BB Tolerance", "BB Tolerance"),
    TargetFiresGate.name: ("ramp", "the ramp"),
    **ZONE_GATE_WORDS,
}


def timing_outcome(held: dict) -> Optional[tuple[str, str]]:
    """What the read ``held`` did after its phase: an in-zone state's short and full words, the interval's, or None."""
    state = str(held.get("state", TIMING_NO_READING_STATE))
    if state in TIMING_STATE_FORMATS:
        hold = str(held.get("hold", EMPTY_TEXT))
        formats = TIMING_STATE_FORMATS[state]
        if state == zone.ZONE_HELD and not hold:
            formats = TIMING_HELD_ALONE_FORMATS
        short, full = HOLD_WORDS.get(hold, (hold, hold))
        return formats[0].format(hold=short), formats[1].format(hold=full)
    if str(held.get("reason", EMPTY_TEXT)) == zone.ZONE_UNDER_INTERVAL:
        return TIMING_UNDER_INTERVAL_WORDS
    return None


def timing_words(held: dict) -> tuple[str, str]:
    """The row's short words for ``held``, and its tooltip words, the phase short where full words pass ``DESCRIPTION_WORD_LIMIT``."""
    from ..descriptions import DESCRIPTION_WORD_LIMIT

    if not held:
        return TIMING_NO_READING_TEXT, TIMING_NO_READING_TEXT
    phase = phases.state_figures(held.get("phase"))
    name = str(phase.get("phase", EMPTY_TEXT))
    if name not in TIMING_PHASE_WORDS:
        sent = timing_outcome(held)
        if sent is not None and str(held.get("state", EMPTY_TEXT)) in TRADE_NOW_STATES:
            return sent
        reason = str(held.get("reason", zone.ZONE_NOT_READ))
        return TIMING_OUTSIDE_TEXT.get(reason, (reason, reason))
    side = str(phase.get("side", EMPTY_TEXT))
    named = TIMING_SIDE_TEXT.get(side, side)
    short_words, full_words = TIMING_PHASE_WORDS[name]
    short = short_words.format(side=named)
    full = full_words.format(side=named)
    outcome = timing_outcome(held)
    if outcome is None:
        return short, full
    said = TIMING_OUTCOME_FORMAT.format(phase=full, outcome=outcome[1])
    tip = TIMING_FORMAT.format(title=TIMING_TITLE_TEXT, words=said)
    if len(tip.split()) > DESCRIPTION_WORD_LIMIT:
        said = TIMING_OUTCOME_FORMAT.format(phase=short, outcome=outcome[1])
    return TIMING_OUTCOME_FORMAT.format(phase=short, outcome=outcome[0]), said


def counted_state(fields: dict, count: Any) -> dict:
    """The ``state`` and ``hold`` the Timing row draws for ``fields`` under ``count``, a ``zone_phase.ZoneCount`` or None."""
    state = str(fields.get("state", EMPTY_TEXT))
    counted = str(getattr(count, "count", EMPTY_TEXT))
    if counted == zone.ZONE_TRADE_NOW:
        late = state == zone.ZONE_LATE_TURN
        sent = zone.ZONE_LATE_TURN if late else zone.ZONE_TRADE_NOW
        return {"state": sent, "hold": EMPTY_TEXT}
    if state in FIRED_STATES and count is None:
        return {"state": zone.ZONE_OUTSIDE, "hold": EMPTY_TEXT}
    if state in FIRED_STATES:
        return {"state": zone.ZONE_HELD, "hold": UNSENT_HOLD}
    if counted == zone.ZONE_OUTSIDE and state == zone.ZONE_WAITING:
        return {"state": zone.ZONE_OUTSIDE}
    return {}


def timing_reading(
    bot_id: Any, state: Any, phase: Any = None, count: Any = None
) -> Optional[dict]:
    """``state``, a ``vote_boost.ZoneState`` or its fields, with ``bot_id``, the phase ``count`` stands on, and ``counted_state``; None with no state."""
    if is_dataclass(state) and not isinstance(state, type):
        fields = asdict(state)
    elif isinstance(state, dict):
        fields = dict(state)
    else:
        return None
    fields["bot_id"] = str(bot_id or EMPTY_TEXT)
    found = phases.state_zone_phase(state) if phase is None else phase
    held = getattr(count, "figures", None)
    if held is not None:
        found = held
    fields["phase"] = phases.state_figures(found)
    fields.update(counted_state(fields, count))
    return fields


def timing_percent(bar: dict) -> int:
    """``bar``'s ``timing_bar_reading`` share as a whole percent, 0 while unreadable."""
    return gradient.whole(timing_bar_reading(bar).share * PERCENT_SCALE)


def timing_bars(phase: dict) -> list:
    """The bar of the phase ``phase`` names, with its percent, fill and ``timing_bar_reading`` colour; empty outside a phase."""
    name = str(phase.get("phase", EMPTY_TEXT))
    for bar in phase.get("bars") or []:
        read = phases.state_figures(bar)
        if str(read.get("phase", EMPTY_TEXT)) != name:
            continue
        reading = timing_bar_reading(read)
        percent = timing_percent(read)
        return [
            {
                "phase": name,
                "percent": percent,
                "reached": read.get("reached") is True,
                "share": reading.share,
                "fill_px": gradient.fill_px(reading.share, TIMING_BAR_WIDTH_PX),
                "fill_percent": percent,
                "color": reading.color,
                "accessible_name": TIMING_BAR_SUMMARY_FORMAT.format(
                    phase=name, percent=percent
                ),
            }
        ]
    return []


def timing_summary(phase: dict) -> str:
    """Each phase bar ``phase`` holds as ``TIMING_BAR_SUMMARY_FORMAT``, joined by ``TIMING_BAR_SUMMARY_JOIN``."""
    reads = [phases.state_figures(bar) for bar in phase.get("bars") or []]
    return TIMING_BAR_SUMMARY_JOIN.join(
        TIMING_BAR_SUMMARY_FORMAT.format(
            phase=str(read.get("phase", EMPTY_TEXT)), percent=timing_percent(read)
        )
        for read in reads
    )


def timing_payload(reading: Any, selected_bot_id: Any) -> dict:
    """The Timing row for ``reading`` while it belongs to ``selected_bot_id``, else the no-reading row."""
    held = reading if isinstance(reading, dict) else {}
    chosen = str(selected_bot_id or EMPTY_TEXT)
    if not chosen or str(held.get("bot_id", EMPTY_TEXT)) != chosen:
        held = {}
    state = str(held.get("state", TIMING_NO_READING_STATE))
    phase = phases.state_figures(held.get("phase"))
    name = str(phase.get("phase", EMPTY_TEXT))
    read = {
        field: as_finite_float(held.get(field))
        for field in ("confidence", "bar", "line", "boost", "gap")
    }
    figures = {
        field: REFUSED_READING if value is None else value
        for field, value in read.items()
    }
    hold = str(held.get("hold", EMPTY_TEXT))
    words, full = timing_words(held)
    bars = timing_bars(phase)
    current = bars[0] if bars else None
    figure_text = EMPTY_TEXT
    said = TIMING_FORMAT.format(title=TIMING_TITLE_TEXT, words=full)
    if not held:
        tooltip = fitted(said, " " + TIMING_NO_READING_TOOLTIP)
    elif current is None:
        tooltip = fitted(said, " " + TIMING_OUTSIDE_TOOLTIP)
    else:
        figure_text = TIMING_PERCENT_FORMAT.format(percent=current["percent"])
        details = [" " + timing_summary(phase) + TIMING_SUMMARY_END]
        if state in TIMING_STATE_FORMATS:
            details.append(
                " "
                + TIMING_TOOLTIP_FORMAT.format(
                    scale=1.0 + figures["boost"],
                    direction=str(held.get("direction") or TIMING_NO_VOTE_TEXT),
                    **figures,
                )
            )
        tooltip = fitted(said, *details)
    return {
        "kind": TIMING_KIND,
        "accessible_name": TIMING_ACCESSIBLE_NAME,
        "bot_id": str(held.get("bot_id", EMPTY_TEXT)),
        "state": state,
        "side": str(phase.get("side") or held.get("side", EMPTY_TEXT)),
        "hold": hold,
        "phase": name,
        "text": TIMING_PHASE_WORDS[name][0] if current is not None else words,
        "full_text": full,
        "figure_text": figure_text,
        "figure_font_px": TIMING_FONT_PX,
        "tooltip": tooltip,
        "bars": bars,
        "figures": figures,
        "font_px": TIMING_FONT_PX,
        "spacing_px": TIMING_SPACING_PX,
        "bar_width_px": TIMING_BAR_WIDTH_PX,
        "bar_gap_px": TIMING_BAR_GAP_PX,
        "bar_height_px": TIMING_BAR_HEIGHT_PX,
        "text_color": HEADER_TEXT_COLOR,
        "track_color": _hex(BARS_BASELINE_RGB),
    }


#: (key, short label, group) -- T=Trend, M=Momentum, S=Structure.
INDICATOR_COLS = [
    ("bollinger_bands", "BB", "S"),
    ("vortex", "VTX", "T"),
    ("macd", "MACD", "M"),
    ("stochastic_rsi", "SRsi", "M"),
    ("ichimoku", "Ichi", "T"),
    ("volume", "Vol", "S"),
    ("slingshot", "Sling", "S"),
    ("adx", "ADX", "T"),
    ("supertrend", "STrd", "T"),
    ("zscore", "ZSc", "M"),
    ("kaufman_er", "KER", "M"),
    ("rsi", "RSI", "M"),
]

ROW_A_INDICATOR_COLS = INDICATOR_COLS[:6]
ROW_B_INDICATOR_COLS = INDICATOR_COLS[6:]

TF_COLUMN_TITLE = "TF"
AGGREGATE_TITLES = ["Net", "Comp", "Conf"]
EMPTY_TITLE = ""

#: The ground both mini-panels and the pillars behind them are painted on.
PANEL_GROUND_RGB = (10, 10, 18)


#: The share of its column a pillar leaves as padding on each side.
PILLAR_PAD_FRACTION = 0.12

#: The alpha of the halo drawn behind a pillar body.
PILLAR_GLOW_ALPHA = 30

#: Columns in each mini-panel: TF, six indicators and AGGREGATE_TITLES.
PANEL_COLUMN_COUNT = 1 + len(ROW_A_INDICATOR_COLS) + len(AGGREGATE_TITLES)

#: Columns the row partition rules: TF and the six indicators.
RULED_COLUMNS = PANEL_COLUMN_COUNT - len(AGGREGATE_TITLES)

GROUP_COLORS = {
    "T": "#00AAFF",
    "M": "#FFAA00",
    "S": "#00FFAA",
}

DIR_SYMBOLS = {
    "BULLISH": "▲",
    "BEARISH": "▼",
    "NEUTRAL": "─",
}

DEFAULT_DIRECTION = "NEUTRAL"
DEFAULT_SYMBOL = DIR_SYMBOLS[DEFAULT_DIRECTION]

#: Indicators whose cell shows a raw reading rather than a percentage.
RAW_VALUE_INDICATORS = ("adx", "zscore", "kaufman_er")

ADX_RANGING_FORMAT = "Rng {value:.0f}"
ADX_TRENDING_FORMAT = "{symbol} {value:.0f}"
ZSCORE_FORMAT = "{symbol} {value:+.1f}"
KAUFMAN_FORMAT = "{symbol} {value:.2f}"
CONFIDENCE_FORMAT = "{symbol} {value:.0%}"

NET_FORMAT = "{value:+.2f}"
COMP_FORMAT = "{value:+.2f}"
#: What an aggregate cell prints in place of a figure it cannot read.
ABSENT_CELL_TEXT = "—"
COMP_SKIPPED_FORMAT = (
    "Left out of Comp, at or below this bot's TA Timeframe: {timeframes}"
)
CONF_FORMAT = "{percent}%"
#: The Market Inspector grid's Conf text: ``confidence_bar``, then ``CONF_FORMAT``.
CONF_BLOCK_FORMAT = "{bar} {figure}"

CONF_BAR_FILLED = "█"
CONF_BAR_EMPTY = "░"
CONF_BAR_CELLS = 10
#: A part-filled cell's blocks by the halves it fills; Consolas holds these and no finer left block.
CONF_BAR_HALVES = ("", "▌")

CONF_BAR_HEIGHT_PX = TIMING_BAR_HEIGHT_PX
CONF_BAR_NAME_FORMAT = "Conf bar {percent}%"
#: The readings of which any one above 0 means a row carries a vote.
CONF_VOTE_FIELDS = ("confidence", "bullish", "bearish")


BULLISH_TEXT_COLOR = "#00ff88"
BEARISH_TEXT_COLOR = "#ff3366"
NEUTRAL_TEXT_COLOR = "#888888"
ABSENT_TEXT_COLOR = gradient.UNREADABLE_COLOR
WARNING_TEXT_COLOR = "#ffaa00"

#: Cell tints, as Qt writes them: (red, green, blue) with the alpha byte
#: supplied per cell. The bearish tint's blue is 100 while the bearish
#: text is #ff3366, whose blue is 102.
BULLISH_CELL_RGB = (0, 200, 100)
BEARISH_CELL_RGB = (255, 51, 100)
NEUTRAL_CELL_RGB = (60, 60, 80)

NEUTRAL_CELL_ALPHA = 12
CELL_ALPHA_SPAN = 50
CELL_ALPHA_FLOOR = 5

BARS_MINIMUM_HEIGHT_PX = 100
BARS_FRAME_INTERVAL_MS = 16
BARS_LERP_FACTOR = 0.12
BARS_SETTLE_DELTA = 0.002
BARS_EMPTY_TEXT = "Awaiting TA signals..."

BARS_MARGIN_TOP_PX = 8
BARS_MARGIN_BOTTOM_PX = 22
BARS_MARGIN_LEFT_PX = 10
BARS_MARGIN_RIGHT_PX = 10
BARS_GAP_PX = 6
BARS_FALLBACK_MIN_WIDTH_PX = 12
BARS_MIN_WIDTH_PX = 2
BARS_COLUMN_PAD_FRACTION = 0.12
BARS_COLUMN_MIN_PAD_PX = 2
#: The dotted lines across a bar graph, at each fifth's top edge in ``gradient.FIFTH_EDGES``.
BARS_GRID_FRACTIONS = list(gradient.FIFTH_EDGES)
BARS_SHINE_LIMIT_PX = 20
BARS_SHINE_FRACTION = 0.3
BARS_SHINE_MIN_HEIGHT_PX = 8
BARS_ARROW_MIN_HEIGHT_PX = 24
BARS_GLOW_INSET_PX = 3
BARS_GLOW_RADIUS_PX = 6
BARS_BODY_RADIUS_PX = 3
BARS_SHINE_RADIUS_PX = 2
BARS_LABEL_HEIGHT_PX = 16
BARS_LABEL_OFFSET_PX = 4
BARS_ARROW_HEIGHT_PX = 20

BARS_BACKGROUND_RGB = (10, 10, 18)
BARS_EMPTY_TEXT_RGB = (60, 60, 80)
BARS_GRID_RGB = (25, 25, 40)
BARS_LABEL_RGB = (160, 160, 190)
BARS_BASELINE_RGB = (40, 40, 60)
BARS_SHINE_RGB = (255, 255, 255)

BARS_GLOW_ALPHA = 30
BARS_GRADIENT_ALPHAS = [220, 160, 60]
BARS_GRADIENT_STOPS = [0.0, 0.6, 1.0]
BARS_OUTLINE_ALPHA = 180
BARS_SHINE_START_ALPHA = 40
BARS_SHINE_END_ALPHA = 0
BARS_ARROW_ALPHA = 150

BARS_EMPTY_FONT = ("Segoe UI", 9)
BARS_GRID_FONT = ("Consolas", 7)
BARS_LABEL_FONT = ("Consolas", 8)
BARS_ARROW_FONT = ("Segoe UI", 12)


ROW_HEIGHT_PX = 28
#: The most timeframe rows a mini-table makes room for; it cuts off the rest.
TABLE_ROW_LIMIT = 2
TABLE_SLACK_PX = 4


def table_rows_shown(rows: int) -> int:
    """The timeframe rows a mini-table holding ``rows`` makes room for: one at least, ``TABLE_ROW_LIMIT`` at most."""
    return min(max(int(rows), 1), TABLE_ROW_LIMIT)


def table_height_px(header_px: int, rows: int) -> int:
    """A mini-table's height: its ``header_px`` header, ``table_rows_shown`` rows of ``ROW_HEIGHT_PX`` and ``TABLE_SLACK_PX``."""
    return int(header_px) + table_rows_shown(rows) * ROW_HEIGHT_PX + TABLE_SLACK_PX


HEADER_MIN_PAD_PX = 2
FONT_POINT_DROP = 1
FONT_POINT_FLOOR = 6
ALTERNATING_ROW_COLORS = False
VERTICAL_HEADER_VISIBLE = False
SELECTION_BEHAVIOR = "SelectRows"
EDIT_TRIGGERS = "NoEditTriggers"
HORIZONTAL_SCROLL_POLICY = "ScrollBarAlwaysOff"
VERTICAL_SCROLL_POLICY = "ScrollBarAlwaysOff"
RESIZE_MODE = "Stretch"
STRETCH_LAST_SECTION = False
CELL_ALIGNMENT = "AlignCenter"
TABLE_SIZE_POLICY = ["Expanding", "Fixed"]
BARS_SIZE_POLICY = ["Expanding", "Expanding"]
PANEL_SIZE_POLICY = ["Expanding", "Expanding"]

#: Timeframes in the order the table lists them; anything else sorts last.
TIMEFRAME_ORDER = list(ALL_TIMEFRAMES)
UNKNOWN_TIMEFRAME_RANK = 99

BOT_SELECTED_TOPIC = "indicator.bot_selected"
BUS_TOPICS = [BOT_SELECTED_TOPIC]


SELECTOR_PLACEHOLDER_TEXT = "(select a bot)"
SELECTOR_PLACEHOLDER_VALUE = ""
SELECTOR_EMPTY_TEXT = "(no accumulation bots)"
SELECTOR_REPEAT_FORMAT = "{symbol} #{rank}"
ACCUMULATION_MODES = ("accumulation", "scrumming")
DEFAULT_SYMBOL_TEXT = "???"
DEFAULT_TA_TIMEFRAME = "1h"

PRIVACY_FIELD_ID = "ivp.bot_selector"
PRIVACY_MASK_TEXT = "****"
PRIVACY_DOT_SIZE_PX = 12
PRIVACY_DOT_RADIUS_PX = PRIVACY_DOT_SIZE_PX // 2
PRIVACY_BORDER_WIDTH_PX = 1
PRIVACY_MASKED_COLOR = "#1a2a4a"
PRIVACY_REVEALED_COLOR = "#3344ff"
PRIVACY_HOVER_BORDER_COLOR = "#ffffff"
PRIVACY_BORDER_RGB = (0, 0, 0)
PRIVACY_BORDER_ALPHA = 120
PRIVACY_STATE_MASKED = "MASKED"
PRIVACY_STATE_REVEALED = "REVEALED"
PRIVACY_TOOLTIP_FORMAT = "{field}: {state}. Click to {action}."
PRIVACY_ACTION_REVEAL = "reveal"
PRIVACY_ACTION_MASK = "mask"

#: The universal control the Live panel draws. ``privacy_dot_surface`` is
#: the one source for its glyph and its skin, so the page and
#: ``widgets.privacy_dot.PrivacyDot`` cannot paint different marks. The
#: block above stays for the Paper and Simulator pages, whose panels still
#: draw their own copy.
UNIVERSAL_DOT_KIND = "PrivacyDot"


def universal_dot_payload(*, masked: bool) -> dict:
    """The universal privacy control's glyph, tooltip and skin."""
    found = dict(privacy_dot_surface.dot_view(PRIVACY_FIELD_ID, masked=masked))
    found["kind"] = UNIVERSAL_DOT_KIND
    found["base_kind"] = DOT_BASE_KIND
    found["mask_text"] = PRIVACY_MASK_TEXT
    return found


STALENESS_TEXT_COLOR = "#ffb020"
STALENESS_BACKGROUND_RGB = (60, 45, 15)
STALENESS_BACKGROUND_ALPHA = 90
STALENESS_FORMAT = "⏱ THESE VOTES ARE OLD — read at {when}, {age}. {message}"

STALENESS_TOOLTIP = (
    "Shown when the panel has only a stored TA read, or no reading at all, "
    "naming the age and cause."
)

RATE_STRIP_TEXT_COLOR = "#66ccff"
RATE_STRIP_BACKGROUND_RGB = (30, 40, 60)
RATE_STRIP_BACKGROUND_ALPHA = 60
RATE_STRIP_PENDING_TEXT = "BTC —   ETH —   (currency rates pending)"
RATE_STRIP_ABSENT_TEXT = "BTC —   ETH —   (currency rates unavailable)"
RATE_STRIP_BTC_ABSENT_TEXT = "BTC —"
RATE_STRIP_ETH_ABSENT_TEXT = "ETH —"
RATE_STRIP_BTC_FORMAT = (
    "BTC ${usd:,.2f}  1$={per_dollar:,.0f} sat  1¢={per_cent:,.0f} sat"
)
RATE_STRIP_ETH_FORMAT = (
    "ETH ${usd:,.2f}  1$={per_dollar:,.0f} gwei  1¢={per_cent:,.0f} gwei"
)
RATE_STRIP_JOIN = "   "
RATE_STRIP_SOURCE_FORMAT = "  ·  {source}"
RATE_STRIP_SOURCE_NONE = "none"

RATE_STRIP_TOOLTIP = INDICATOR_PANEL_DESCRIPTIONS["rate_strip"]

BARS_TOOLTIP = (
    "Animated bar graph: per-indicator vote confidence for "
    "the parent bot's timeframe, colour-coded by direction "
    "(red=bearish, white=neutral, blue=bullish)."
)

LOCKS_IDLE_TEXT = "No active timeframe locks"
LOCKS_ACTIVE_PREFIX = "Active locks: "
LOCKS_JOIN = " | "
LOCK_ENTRY_FORMAT = (
    "{source_tf} → {locked_direction} lock ({candles_remaining} candles remaining)"
)
LOCKS_MAXIMUM_HEIGHT_PX = 20
LOCKS_MARGINS_PX = [4, 2, 4, 2]

NO_DATA_FORMAT = "No votes — {message}"

EMPTY_TEXT = ""


def _bar_fraction(threshold_px: int) -> float:
    """The confidence at which a bar first stands ``threshold_px`` tall.

    Qt measures the ornament thresholds against the painted bar; the
    pane's own minimum height is the one height that is known before
    layout, so a frontend gets the fraction rather than a pixel count.
    """
    usable = (
        BARS_MINIMUM_HEIGHT_PX - BARS_MARGIN_TOP_PX - BARS_MARGIN_BOTTOM_PX
    ) * CENTRE_LINE_SHARE
    if usable <= 0:
        return 1.0
    return min(1.0, threshold_px / usable)


def arrow_min_fraction() -> float:
    """The confidence at which a bar is tall enough to carry its arrow."""
    return _bar_fraction(BARS_ARROW_MIN_HEIGHT_PX)


def shine_min_fraction() -> float:
    """The confidence at which a bar is tall enough to carry its highlight."""
    return _bar_fraction(BARS_SHINE_MIN_HEIGHT_PX)


#: What an indicator cell, bar, pillar or tint draws when as_finite_float
#: refuses its reading. The three aggregate cells draw ABSENT_CELL_TEXT.
REFUSED_READING: float = 0.0

#: Frames one animation step runs when as_finite_float refuses params frames.
REFUSED_FRAME_COUNT: float = 1.0


def as_finite_float(value: Any) -> Optional[float]:
    """`value` as a float when it is EXACTLY int or float AND finite.

    Imports `as_finite_float` from `src.trading.container.config` inside the call.
    """
    from ...trading.container.config import as_finite_float as admitted

    return admitted(value)


def _clamped(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return min(max(value, low), high)


def _hex(channels: Any) -> str:
    """Three colour channels as the ``#rrggbb`` string both hosts take."""
    return "#" + "".join(
        "%02x" % int(_clamped(float(one), 0.0, 255.0)) for one in channels
    )


def cell_alpha(confidence: Any) -> int:
    """The tint's Qt alpha byte for one vote confidence.

    Runs from ``CELL_ALPHA_FLOOR`` at no confidence to
    ``CELL_ALPHA_FLOOR + CELL_ALPHA_SPAN`` at full confidence.
    """
    read = as_finite_float(confidence)
    conf = REFUSED_READING if read is None else read
    return int(_clamped(conf) * CELL_ALPHA_SPAN) + CELL_ALPHA_FLOOR


def confidence_bar(confidence: Any) -> str:
    """The Market Inspector grid's ten-cell block bar, ``CONF_BLOCK_BAR``'s share filled to the nearest half cell."""
    share = gradient.bar_reading(gradient.CONF_BLOCK_BAR, confidence).share
    halves = gradient.fill_px(share, CONF_BAR_CELLS * len(CONF_BAR_HALVES))
    full, part = divmod(halves, len(CONF_BAR_HALVES))
    drawn = CONF_BAR_FILLED * full + CONF_BAR_HALVES[part]
    return drawn + CONF_BAR_EMPTY * (CONF_BAR_CELLS - len(drawn))


def indicator_cell_text(indicator_key: str, signal: Optional[dict]) -> str:
    """The text one indicator cell prints.

    ADX, Z-Score and the Kaufman Efficiency Ratio print a raw reading;
    every other indicator prints its vote confidence as a percentage.
    """
    reading = signal if isinstance(signal, dict) else {}
    direction = str(reading.get("direction", DEFAULT_DIRECTION))
    symbol = DIR_SYMBOLS.get(direction, DEFAULT_SYMBOL)
    details = reading.get("details")
    details = details if isinstance(details, dict) else {}
    if indicator_key == "adx":
        read = as_finite_float(details.get("adx"))
        value = REFUSED_READING if read is None else read
        if details.get("ranging"):
            return ADX_RANGING_FORMAT.format(value=value)
        return ADX_TRENDING_FORMAT.format(symbol=symbol, value=value)
    if indicator_key == "zscore":
        read = as_finite_float(details.get("z"))
        return ZSCORE_FORMAT.format(
            symbol=symbol, value=REFUSED_READING if read is None else read
        )
    if indicator_key == "kaufman_er":
        read = as_finite_float(details.get("er"))
        return KAUFMAN_FORMAT.format(
            symbol=symbol, value=REFUSED_READING if read is None else read
        )
    read = as_finite_float(reading.get("confidence"))
    return CONFIDENCE_FORMAT.format(
        symbol=symbol, value=REFUSED_READING if read is None else read
    )


def indicator_cell_tooltip(indicator_key: str, signal: Optional[dict]) -> str:
    """The hover text one indicator cell carries: its vote, then each detail line ``fitted`` keeps."""
    reading = signal if isinstance(signal, dict) else {}
    direction = str(reading.get("direction", DEFAULT_DIRECTION))
    read = as_finite_float(reading.get("confidence"))
    confidence = REFUSED_READING if read is None else read
    vote_line = f"{str(indicator_key).upper()}: {direction}  ({confidence:.0%} conf)"
    detail_lines: list[str] = []
    details = reading.get("details")
    for name, value in (details if isinstance(details, dict) else {}).items():
        if isinstance(value, bool):
            if value:
                detail_lines.append(f"\n  {name}: ✓")
        elif isinstance(value, float):
            detail_lines.append(f"\n  {name}: {value:.3f}")
        else:
            detail_lines.append(f"\n  {name}: {value}")
    return fitted(vote_line, *detail_lines)


def indicator_cell_colors(signal: Optional[dict]) -> dict:
    """One indicator cell's text colour, its bar's ``indicator_reading`` colour, and its tint, as Qt paints them."""
    reading = signal if isinstance(signal, dict) else {}
    direction = str(reading.get("direction", DEFAULT_DIRECTION))
    text_color = indicator_reading(signal).color
    if direction == "BULLISH":
        return {
            "text_color": text_color,
            "fill_rgb": list(BULLISH_CELL_RGB),
            "fill_alpha": cell_alpha(reading.get("confidence")),
        }
    if direction == "BEARISH":
        return {
            "text_color": text_color,
            "fill_rgb": list(BEARISH_CELL_RGB),
            "fill_alpha": cell_alpha(reading.get("confidence")),
        }
    return {
        "text_color": text_color,
        "fill_rgb": list(NEUTRAL_CELL_RGB),
        "fill_alpha": NEUTRAL_CELL_ALPHA,
    }


def absent_cell(tooltip: str) -> dict:
    """The cell an aggregate column draws when it has no reading to print.

    One definition for all three aggregates, so a cell that cannot read its
    figure says so the one way the Comp column has always said it.
    """
    return {
        "text": ABSENT_CELL_TEXT,
        "text_color": ABSENT_TEXT_COLOR,
        "tooltip": tooltip,
    }


def net_cell(tf_data: dict) -> dict:
    """The Net column's cell: the weighted bull-minus-bear tally.

    Carries ``HEADER_TOOLTIPS`` so the reading answers a hover as well as the
    heading above it does, and its pillar's ``net_reading`` colour. A score
    ``as_finite_float`` refuses draws the absent mark rather than a zero it
    did not read.
    """
    read = as_finite_float((tf_data or {}).get("net_score"))
    if read is None:
        return absent_cell(HEADER_TOOLTIPS["Net"])
    return {
        "text": NET_FORMAT.format(value=read),
        "text_color": net_reading(tf_data).color,
        "tooltip": HEADER_TOOLTIPS["Net"],
    }


def comp_skipped_tooltip(tf_data: dict) -> str:
    """The Comp cell's note naming the phantoms left out of the composite.

    Empty while ``composite_skipped`` names none.
    """
    skipped = (tf_data or {}).get("composite_skipped") or []
    if not skipped:
        return ""
    return COMP_SKIPPED_FORMAT.format(timeframes=", ".join(str(one) for one in skipped))


def comp_cell(tf_data: dict, multi_tf_summary: Any) -> dict:
    """The Comp column's cell, an em-dash on a row carrying no composite.

    Carries ``comp_skipped_tooltip`` under ``HEADER_TOOLTIPS`` so a phantom the
    composite refused is named on the cell the operator reads, and its
    pillar's ``comp_reading`` colour over ``multi_tf_summary``.
    """
    skipped = comp_skipped_tooltip(tf_data)
    tooltip = HEADER_TOOLTIPS["Comp"]
    if skipped:
        tooltip = tooltip + "\n\n" + skipped
    read = as_finite_float((tf_data or {}).get("composite_net"))
    if read is None:
        return absent_cell(tooltip)
    return {
        "text": COMP_FORMAT.format(value=read),
        "text_color": comp_reading(tf_data, multi_tf_summary).color,
        "tooltip": tooltip,
    }


def conf_voted(tf_data: Any) -> bool:
    """True while one of ``tf_data``'s ``CONF_VOTE_FIELDS`` reads above 0."""
    entry = tf_data if isinstance(tf_data, dict) else {}
    reads = (as_finite_float(entry.get(field)) for field in CONF_VOTE_FIELDS)
    return any(read is not None and read > 0.0 for read in reads)


def conf_bar(percent: int, color: str, drawn: bool) -> dict:
    """``CONF_CELL_BAR`` at the printed ``percent``: its share in ``color`` over the Timing track, shown while ``drawn``."""
    share = gradient.bar_reading(gradient.CONF_CELL_BAR, percent / PERCENT_SCALE).share
    return {
        "drawn": drawn,
        "share": share,
        "fill_percent": percent,
        "color": color,
        "track_color": _hex(BARS_BASELINE_RGB),
        "height_px": CONF_BAR_HEIGHT_PX,
        "accessible_name": CONF_BAR_NAME_FORMAT.format(percent=percent),
    }


def conf_cell(tf_data: dict) -> dict:
    """The Conf column's cell: the agreement figure and its ``conf_bar``, both in the ``conf_reading`` colour."""
    read = as_finite_float((tf_data or {}).get("confidence"))
    if read is None:
        return absent_cell(HEADER_TOOLTIPS["Conf"])
    percent = round(_clamped(read) * PERCENT_SCALE)
    color = conf_reading(tf_data).color
    return {
        "text": CONF_FORMAT.format(percent=percent),
        "text_color": color,
        "tooltip": HEADER_TOOLTIPS["Conf"],
        "bar": conf_bar(percent, color, conf_voted(tf_data)),
    }


def conf_block_cell(tf_data: dict) -> dict:
    """``conf_cell`` as the Market Inspector grid prints it: ``confidence_bar`` before the figure, and no painted bar."""
    cell = conf_cell(tf_data)
    read = as_finite_float((tf_data or {}).get("confidence"))
    if read is not None:
        cell.pop("bar", None)
        cell["text"] = CONF_BLOCK_FORMAT.format(
            bar=confidence_bar(_clamped(read)), figure=cell["text"]
        )
    return cell


def ordered_timeframes(multi_tf_summary: dict) -> list:
    """The summary's timeframes, shortest first, unknown names last."""
    names = list((multi_tf_summary or {}).keys())

    def rank(name: str) -> int:
        if name in TIMEFRAME_ORDER:
            return TIMEFRAME_ORDER.index(name)
        return UNKNOWN_TIMEFRAME_RANK

    return sorted(names, key=rank)


def timeframe_votes(summary: Any) -> dict:
    """One timeframe's reading of a ``VotingEngine`` summary, the dict ``timeframe_rows`` reads under its timeframe."""
    net = float(summary.net_score)
    return {
        "bullish": summary.bullish_count,
        "bearish": summary.bearish_count,
        "neutral": summary.neutral_count,
        "net_score": net,
        "confidence": summary.consensus_confidence,
        "direction": summary.consensus_direction.name,
        "signals": [
            {
                "indicator": one.indicator,
                "direction": one.direction.name,
                "confidence": one.confidence,
                "details": getattr(one, "details", {}),
            }
            for one in summary.signals
        ],
        "locks": [],
        "composite_net": net,
        "composite_skipped": [],
    }


def timeframe_rows(multi_tf_summary: dict) -> list:
    """Every timeframe the summary holds, each with its reading and its signals.

    Built in ``ordered_timeframes`` order before a host draws anything, so the
    whole table is settled or none of it is. An entry that is not a reading
    becomes an empty one, which draws the absent mark in place of a figure
    instead of ending the refresh.
    """
    summary = multi_tf_summary if isinstance(multi_tf_summary, dict) else {}
    built: list = []
    for timeframe in ordered_timeframes(summary):
        reading = summary.get(timeframe)
        reading = reading if isinstance(reading, dict) else {}
        built.append(
            {
                "timeframe": str(timeframe),
                "reading": reading,
                "signals": signals_by_indicator(reading),
            }
        )
    return built


def vote_totals(multi_tf_summary: dict) -> tuple:
    """The bull, bear and neutral vote counts, summed over every timeframe.

    A count ``as_finite_float`` refuses adds nothing, so one malformed reading
    cannot end a refresh the other timeframes would have survived.
    """
    sums = dict.fromkeys(("bullish", "bearish", "neutral"), REFUSED_READING)
    for row in timeframe_rows(multi_tf_summary):
        for field in sums:
            read = as_finite_float(row["reading"].get(field))
            sums[field] += REFUSED_READING if read is None else read
    return (int(sums["bullish"]), int(sums["bearish"]), int(sums["neutral"]))


def signals_by_indicator(tf_data: dict) -> dict:
    """One timeframe's signal list keyed by its indicator name."""
    found: dict = {}
    reading = tf_data if isinstance(tf_data, dict) else {}
    for signal in reading.get("signals") or []:
        if isinstance(signal, dict) and "indicator" in signal:
            found[signal["indicator"]] = signal
    return found


def _lock_field(value: Any) -> str:
    """One lock field as text, or the absent mark when the lock lacks it."""
    named = str(EMPTY_TEXT if value is None else value).strip()
    return named or ABSENT_CELL_TEXT


def lock_line(lock: dict) -> str:
    """One active lock as the single line the locks label prints.

    A field the lock does not carry draws the absent mark, so the line never
    names a timeframe, a direction or a candle count it did not read.
    """
    entry = lock if isinstance(lock, dict) else {}
    read = as_finite_float(entry.get("candles_remaining"))
    return LOCK_ENTRY_FORMAT.format(
        source_tf=_lock_field(entry.get("source_tf")),
        locked_direction=_lock_field(entry.get("locked_direction")),
        candles_remaining=ABSENT_CELL_TEXT if read is None else f"{int(read)}",
    )


def locks_text(locks: list) -> str:
    """Every active lock on one line, or the idle sentence."""
    lines = [lock_line(one) for one in locks or []]
    if not lines:
        return LOCKS_IDLE_TEXT
    return LOCKS_ACTIVE_PREFIX + LOCKS_JOIN.join(lines)


def privacy_style_sheet(*, masked: bool) -> str:
    """The dot's Qt style sheet: blue when revealed, dark blue when masked."""
    color = PRIVACY_MASKED_COLOR if masked else PRIVACY_REVEALED_COLOR
    red, green, blue = PRIVACY_BORDER_RGB
    return (
        f"{DOT_KIND} {{ "
        f"  background-color: {color}; "
        f"  border: {PRIVACY_BORDER_WIDTH_PX}px solid "
        f"rgba({red},{green},{blue},{PRIVACY_BORDER_ALPHA}); "
        f"  border-radius: {PRIVACY_DOT_RADIUS_PX}px; "
        "  padding: 0px; "
        "} "
        f"{DOT_KIND}:hover {{ border: {PRIVACY_BORDER_WIDTH_PX}px solid "
        f"{PRIVACY_HOVER_BORDER_COLOR}; }}"
    )


def privacy_tooltip(*, masked: bool) -> str:
    """The dot's hover text, naming the state and what a click does."""
    return PRIVACY_TOOLTIP_FORMAT.format(
        field=PRIVACY_FIELD_ID,
        state=PRIVACY_STATE_MASKED if masked else PRIVACY_STATE_REVEALED,
        action=PRIVACY_ACTION_REVEAL if masked else PRIVACY_ACTION_MASK,
    )


STALENESS_STYLE_SHEET = (
    f"color: {STALENESS_TEXT_COLOR}; font-family: Consolas; font-size: 10px; "
    f"padding: 2px 6px; background: rgba({STALENESS_BACKGROUND_RGB[0]}, "
    f"{STALENESS_BACKGROUND_RGB[1]}, {STALENESS_BACKGROUND_RGB[2]}, "
    f"{STALENESS_BACKGROUND_ALPHA}); "
    "border-radius: 2px;"
)

RATE_STRIP_STYLE_SHEET = (
    f"color: {RATE_STRIP_TEXT_COLOR}; font-family: Consolas; "
    "font-size: 10px; padding: 2px 6px; "
    f"background: rgba({RATE_STRIP_BACKGROUND_RGB[0]}, "
    f"{RATE_STRIP_BACKGROUND_RGB[1]}, {RATE_STRIP_BACKGROUND_RGB[2]}, "
    f"{RATE_STRIP_BACKGROUND_ALPHA}); "
    "border-radius: 2px;"
)

HEADER_TOOLTIPS = {
    "TF": (
        "Timeframe identifier. Each row = one timeframe's "
        "verdict (5m/15m/1h/4h/1d/phantoms)."
    ),
    "BB": (
        "Bollinger Bands — distance from band extremes as "
        "% conviction. ▲▼ shows direction; NN% shows "
        "vote confidence."
    ),
    "VTX": ("Vortex — VI+ vs VI− crossover conviction. ▲▼ direction + NN% confidence."),
    "MACD": (
        "MACD — histogram + crossover + divergence. ▲▼ direction + NN% confidence."
    ),
    "SRsi": (
        "Stochastic RSI — K/D crossover in oversold/"
        "overbought zones. ▲▼ direction + NN% confidence."
    ),
    "Ichi": (
        "Ichimoku Cloud — future twist + cloud breakout + "
        "Tenkan/Kijun. ▲▼ direction + NN% confidence."
    ),
    "Vol": (
        "Volume composite — OBV divergence + MFI + CMF + "
        "volume spike ratio. ▲▼ direction + NN% confidence."
    ),
    "Sling": (
        "Slingshot — a squeeze release or a Bollinger snapback. "
        "▲▼ direction + NN% confidence."
    ),
    "ADX": (
        "ADX — raw 0 to 100, not a percent. Under 20 ranges; "
        "the gate stops a scrum at 30."
    ),
    "STrd": (
        "Supertrend — ATR-banded trend line. ▲▼ direction "
        "+ NN% confidence (proportional to distance from "
        "band)."
    ),
    "ZSc": (
        "Z-Score — raw and signed, not a percent. The gate stops "
        "a scrum under −2, a fold over +2."
    ),
    "KER": (
        "Kaufman Efficiency Ratio — a raw 0 to 1 trend-quality "
        "reading. It votes at 0.50 and over."
    ),
    "RSI": (
        "RSI — classic 70/30 overbought/oversold + "
        "divergence. ▲▼ direction + NN% confidence."
    ),
    "Net": (
        "Net — bullish weight less bearish weight. Its pillar rises from "
        "the centre line when bullish, falls when bearish."
    ),
    "Comp": (
        "Comp — this bot's Net joined with each higher timeframe a "
        "phantom watches. A dash means none."
    ),
    "Conf": (
        "Conf — how far the voters agree. Red is strong bearish, blue "
        "strong bullish, yellow weak, white no direction."
    ),
}


def column_titles(subset: list, *, include_aggregates: bool = False) -> list:
    """TF and ``subset``, padded to PANEL_COLUMN_COUNT.

    ``include_aggregates`` heads the collated columns with AGGREGATE_TITLES,
    which the table carrying the aggregate cells asks for; the other table
    pads with EMPTY_TITLE so a title is printed once over each pillar.
    """
    titles = [TF_COLUMN_TITLE] + [short for _, short, _ in subset]
    pad = AGGREGATE_TITLES if include_aggregates else []
    titles = titles + list(pad)
    return titles + [EMPTY_TITLE] * (PANEL_COLUMN_COUNT - len(titles))


def column_tooltips(subset: list, *, include_aggregates: bool = False) -> list:
    """The ``HEADER_TOOLTIPS`` sentence over each ``column_titles`` column; a blank one carries its pillar's."""
    first = PANEL_COLUMN_COUNT - len(AGGREGATE_TITLES)
    described = []
    titles = column_titles(subset, include_aggregates=include_aggregates)
    for at, title in enumerate(titles):
        if title == EMPTY_TITLE and at >= first:
            title = AGGREGATE_TITLES[at - first]
        described.append(HEADER_TOOLTIPS.get(title, title))
    return described


class IndicatorTableModel:
    """One mini-panel's table: its columns, and a row per timeframe.

    ``set_summary`` takes the dict ``TimeframeCoordinator`` publishes and
    rebuilds every row. Cell text, cell colours and hover text are
    settled here so a frontend paints what it is handed.
    """

    def __init__(self, subset: list, *, include_aggregates: bool) -> None:
        self.subset = list(subset)
        self.include_aggregates = bool(include_aggregates)
        self.titles = column_titles(
            self.subset, include_aggregates=self.include_aggregates
        )
        self.rows: list = []
        self.summary: dict = {}

    def column_count(self) -> int:
        return len(self.titles)

    def tooltips(self) -> list:
        return column_tooltips(self.subset, include_aggregates=self.include_aggregates)

    def _indicator_cells(self, signals: dict) -> list:
        cells = []
        for key, _short, group in self.subset:
            signal = signals.get(key)
            cell = {
                "kind": "indicator",
                "indicator": key,
                "group": group,
                "group_color": GROUP_COLORS.get(group),
                "text": indicator_cell_text(key, signal),
                "tooltip": indicator_cell_tooltip(key, signal),
            }
            cell.update(indicator_cell_colors(signal))
            cells.append(cell)
        return cells

    def _aggregate_cells(self, tf_data: dict) -> list:
        net = net_cell(tf_data)
        net["kind"] = "net"
        comp = comp_cell(tf_data, self.summary)
        comp["kind"] = "comp"
        conf = conf_cell(tf_data)
        conf["kind"] = "conf"
        return [net, comp, conf]

    def set_summary(self, multi_tf_summary: dict) -> list:
        """Rebuild every row from one multi-timeframe summary."""
        self.summary = multi_tf_summary if isinstance(multi_tf_summary, dict) else {}
        built = []
        for row in timeframe_rows(multi_tf_summary):
            timeframe = row["timeframe"]
            cells = [{"kind": "timeframe", "text": timeframe, "bold": True}]
            cells.extend(self._indicator_cells(row["signals"]))
            if self.include_aggregates:
                cells.extend(self._aggregate_cells(row["reading"]))
            while len(cells) < PANEL_COLUMN_COUNT:
                cells.append({"kind": "pad", "text": EMPTY_TITLE})
            built.append({"timeframe": timeframe, "cells": cells})
        self.rows = built
        return self.rows

    def payload(self) -> dict:
        return {
            "kind": TABLE_KIND,
            "cell_kind": CELL_KIND,
            "titles": list(self.titles),
            "tooltips": self.tooltips(),
            "column_count": self.column_count(),
            "row_count": len(self.rows),
            "row_height_px": ROW_HEIGHT_PX,
            "rows": [dict(row) for row in self.rows],
            "include_aggregates": self.include_aggregates,
            "alternating_row_colors": ALTERNATING_ROW_COLORS,
            "vertical_header_visible": VERTICAL_HEADER_VISIBLE,
            "selection_behavior": SELECTION_BEHAVIOR,
            "edit_triggers": EDIT_TRIGGERS,
            "horizontal_scroll_policy": HORIZONTAL_SCROLL_POLICY,
            "vertical_scroll_policy": VERTICAL_SCROLL_POLICY,
            "resize_mode": RESIZE_MODE,
            "stretch_last_section": STRETCH_LAST_SECTION,
            "cell_alignment": CELL_ALIGNMENT,
            "size_policy": list(TABLE_SIZE_POLICY),
            "header_min_pad_px": HEADER_MIN_PAD_PX,
            "font_point_drop": FONT_POINT_DROP,
            "font_point_floor": FONT_POINT_FLOOR,
            "shown_rows": table_rows_shown(len(self.rows)),
            "slack_px": TABLE_SLACK_PX,
        }


class ConfidenceBarsModel:
    """One mini-panel's bar graph, and the animation that fills it.

    ``set_bars`` names the targets; ``step`` advances every bar one
    frame toward them and answers whether the animation has settled.
    Frames are counted, never timed, so a caller drives the animation
    without a clock.
    """

    def __init__(self) -> None:
        self.targets: list = []
        self.current: list = []
        self.running = False
        self.column_positions: list = []

    def set_bars(self, bars: list) -> list:
        """Name the target bars, restarting the animation from zero; each drawn bar takes its target's ``rgb`` at once."""
        self.targets = [dict(one) for one in bars or [] if isinstance(one, dict)]
        if len(self.current) != len(self.targets):
            self.current = [
                {
                    "name": one.get("name"),
                    "confidence": 0.0,
                    "direction": one.get("direction", DEFAULT_DIRECTION),
                }
                for one in self.targets
            ]
        for drawn, target in zip(self.current, self.targets, strict=True):
            drawn["rgb"] = target.get("rgb")
        self.running = bool(self.targets)
        return self.current

    def set_column_positions(self, positions: list) -> list:
        """Align the bars under the table's columns above them."""
        self.column_positions = [list(one) for one in positions or []]
        return self.column_positions

    def step(self) -> bool:
        """Advance one frame, landing on a target a step brings within ``BARS_SETTLE_DELTA``; True once all settle."""
        if not self.targets:
            self.running = False
            return True
        settled = True
        for at, target in enumerate(self.targets):
            if at >= len(self.current):
                break
            here_read = as_finite_float(self.current[at].get("confidence"))
            there_read = as_finite_float(target.get("confidence"))
            here = REFUSED_READING if here_read is None else here_read
            there = REFUSED_READING if there_read is None else there_read
            stepped = here + (there - here) * BARS_LERP_FACTOR
            if abs(there - stepped) > BARS_SETTLE_DELTA:
                self.current[at]["confidence"] = stepped
                settled = False
            else:
                self.current[at]["confidence"] = there
            self.current[at]["direction"] = target.get("direction", DEFAULT_DIRECTION)
        if settled:
            self.running = False
        return settled

    def payload(self) -> dict:
        return {
            "kind": BARS_KIND,
            "base_kind": BARS_BASE_KIND,
            "accessible_name": BARS_ACCESSIBLE_NAME,
            "tooltip": BARS_TOOLTIP,
            "minimum_height_px": BARS_MINIMUM_HEIGHT_PX,
            "frame_interval_ms": BARS_FRAME_INTERVAL_MS,
            "lerp_factor": BARS_LERP_FACTOR,
            "settle_delta": BARS_SETTLE_DELTA,
            "running": self.running,
            "empty_text": BARS_EMPTY_TEXT,
            "targets": [dict(one) for one in self.targets],
            "bars": [dict(one) for one in self.current],
            "column_positions": [list(one) for one in self.column_positions],
            "size_policy": list(BARS_SIZE_POLICY),
            "geometry": {
                "margin_top_px": BARS_MARGIN_TOP_PX,
                "margin_bottom_px": BARS_MARGIN_BOTTOM_PX,
                "margin_left_px": BARS_MARGIN_LEFT_PX,
                "margin_right_px": BARS_MARGIN_RIGHT_PX,
                "gap_px": BARS_GAP_PX,
                "fallback_min_width_px": BARS_FALLBACK_MIN_WIDTH_PX,
                "min_width_px": BARS_MIN_WIDTH_PX,
                "column_pad_fraction": BARS_COLUMN_PAD_FRACTION,
                "column_body_fraction": column_body_fraction(),
                "column_min_pad_px": BARS_COLUMN_MIN_PAD_PX,
                "grid_fractions": list(BARS_GRID_FRACTIONS),
                "shine_limit_px": BARS_SHINE_LIMIT_PX,
                "shine_fraction": BARS_SHINE_FRACTION,
                "shine_min_height_px": BARS_SHINE_MIN_HEIGHT_PX,
                "shine_min_fraction": shine_min_fraction(),
                "arrow_min_height_px": BARS_ARROW_MIN_HEIGHT_PX,
                "arrow_min_fraction": arrow_min_fraction(),
                "glow_inset_px": BARS_GLOW_INSET_PX,
                "glow_radius_px": BARS_GLOW_RADIUS_PX,
                "body_radius_px": BARS_BODY_RADIUS_PX,
                "shine_radius_px": BARS_SHINE_RADIUS_PX,
                "label_height_px": BARS_LABEL_HEIGHT_PX,
                "label_offset_px": BARS_LABEL_OFFSET_PX,
                "arrow_height_px": BARS_ARROW_HEIGHT_PX,
                "line_share": CENTRE_LINE_SHARE,
            },
            "paint": {
                "background_rgb": list(BARS_BACKGROUND_RGB),
                "empty_text_rgb": list(BARS_EMPTY_TEXT_RGB),
                "grid_rgb": list(BARS_GRID_RGB),
                "label_rgb": list(BARS_LABEL_RGB),
                "baseline_rgb": list(BARS_BASELINE_RGB),
                "shine_rgb": list(BARS_SHINE_RGB),
                "glow_alpha": BARS_GLOW_ALPHA,
                "gradient_alphas": list(BARS_GRADIENT_ALPHAS),
                "gradient_stops": list(BARS_GRADIENT_STOPS),
                "outline_alpha": BARS_OUTLINE_ALPHA,
                "shine_start_alpha": BARS_SHINE_START_ALPHA,
                "shine_end_alpha": BARS_SHINE_END_ALPHA,
                "arrow_alpha": BARS_ARROW_ALPHA,
                "empty_font": list(BARS_EMPTY_FONT),
                "grid_font": list(BARS_GRID_FONT),
                "label_font": list(BARS_LABEL_FONT),
                "arrow_font": list(BARS_ARROW_FONT),
                "symbols": dict(DIR_SYMBOLS),
                "signs": dict(gradient.DIRECTION_SIGNS),
            },
        }


def selector_labels(bot_statuses: list) -> list:
    """Each status's selector words in list order: its symbol, then ``SELECTOR_REPEAT_FORMAT`` from the symbol's second bot."""
    ranks: dict = {}
    taken: set = set()
    labels: list = []
    for status in bot_statuses:
        symbol = str(status.get("symbol") or DEFAULT_SYMBOL_TEXT)
        rank = ranks.get(symbol, 0) + 1
        label = (
            symbol
            if rank == 1
            else SELECTOR_REPEAT_FORMAT.format(symbol=symbol, rank=rank)
        )
        while label in taken:
            rank += 1
            label = SELECTOR_REPEAT_FORMAT.format(symbol=symbol, rank=rank)
        ranks[symbol] = rank
        taken.add(label)
        labels.append(label)
    return labels


def selector_items(bot_statuses: list) -> list:
    """The bot dropdown's entries, accumulation bots only.

    "accumulation" is the operator's word and "scrumming" is the mode
    enum's; both name the same bot and both are kept.
    """
    accumulation = [
        status
        for status in bot_statuses or []
        if isinstance(status, dict)
        and str(status.get("mode", EMPTY_TEXT)).lower() in ACCUMULATION_MODES
    ]
    items: list = [
        {
            "text": label,
            "value": str(status.get("bot_id", EMPTY_TEXT)),
            "ta_timeframe": str(
                status.get("ta_timeframe", DEFAULT_TA_TIMEFRAME) or DEFAULT_TA_TIMEFRAME
            ),
        }
        for status, label in zip(
            accumulation, selector_labels(accumulation), strict=True
        )
    ]
    if not items:
        return [{"text": SELECTOR_EMPTY_TEXT, "value": SELECTOR_PLACEHOLDER_VALUE}]
    return items


def rate_strip_text(snapshot: Optional[dict]) -> str:
    """The BTC/ETH spot line, with an em-dash for a side that is missing."""
    if snapshot is None:
        return RATE_STRIP_ABSENT_TEXT
    reading = snapshot if isinstance(snapshot, dict) else {}
    parts = []
    btc_read = as_finite_float(reading.get("btc_usd"))
    btc = REFUSED_READING if btc_read is None else btc_read
    if btc > 0:
        sat_dollar = as_finite_float(reading.get("sat_per_dollar"))
        sat_cent = as_finite_float(reading.get("sat_per_cent"))
        parts.append(
            RATE_STRIP_BTC_FORMAT.format(
                usd=btc,
                per_dollar=REFUSED_READING if sat_dollar is None else sat_dollar,
                per_cent=REFUSED_READING if sat_cent is None else sat_cent,
            )
        )
    else:
        parts.append(RATE_STRIP_BTC_ABSENT_TEXT)
    eth_read = as_finite_float(reading.get("eth_usd"))
    eth = REFUSED_READING if eth_read is None else eth_read
    if eth > 0:
        gwei_dollar = as_finite_float(reading.get("gwei_per_dollar"))
        gwei_cent = as_finite_float(reading.get("gwei_per_cent"))
        parts.append(
            RATE_STRIP_ETH_FORMAT.format(
                usd=eth,
                per_dollar=REFUSED_READING if gwei_dollar is None else gwei_dollar,
                per_cent=REFUSED_READING if gwei_cent is None else gwei_cent,
            )
        )
    else:
        parts.append(RATE_STRIP_ETH_ABSENT_TEXT)
    source = str(reading.get("source", EMPTY_TEXT) or EMPTY_TEXT)
    tail = EMPTY_TEXT
    if source and source != RATE_STRIP_SOURCE_NONE:
        tail = RATE_STRIP_SOURCE_FORMAT.format(source=source)
    return RATE_STRIP_JOIN.join(parts) + tail


def no_data_text(multi_tf_summary: dict, message: str) -> str:
    """``message`` through ``NO_DATA_FORMAT``, or empty while a summary exists.

    A panel drawing a reading says nothing, so ``show_stored`` keeps its
    ``no_data_message`` for ``staleness_line`` without raising this line.
    """
    summary = multi_tf_summary if isinstance(multi_tf_summary, dict) else {}
    if summary or not message:
        return EMPTY_TEXT
    return NO_DATA_FORMAT.format(message=message)


def collected_locks(multi_tf_summary: dict) -> list:
    """Every active lock the summary carries, in timeframe order."""
    found: list = []
    for row in timeframe_rows(multi_tf_summary):
        locks = row["reading"].get("locks") or []
        found.extend(one for one in locks if isinstance(one, dict))
    return found


def sign_direction(value: Any) -> str:
    """The vote direction one signed score reads as; ``None`` reads NEUTRAL."""
    if value is None:
        return DEFAULT_DIRECTION
    read = as_finite_float(value)
    number = REFUSED_READING if read is None else read
    if number > 0.0:
        return "BULLISH"
    if number < 0.0:
        return "BEARISH"
    return DEFAULT_DIRECTION


def column_body_fraction() -> float:
    """The share of one column a bar body takes, BARS_COLUMN_PAD_FRACTION aside."""
    return 1.0 - 2.0 * BARS_COLUMN_PAD_FRACTION


def signed_share(bar: Any) -> float:
    """``bar``'s ``confidence``, held 0 to 1, times the sign ``gradient.DIRECTION_SIGNS`` gives its ``direction``."""
    entry = bar if isinstance(bar, dict) else {}
    read = as_finite_float(entry.get("confidence"))
    share = REFUSED_READING if read is None else _clamped(read)
    sign = gradient.DIRECTION_SIGNS.get(str(entry.get("direction")), gradient.NO_SIGN)
    return sign * share


def span_signed_share(reading: gradient.BarReading) -> float:
    """``reading.share`` back on ``SPAN_LOWEST`` to ``SPAN_HIGHEST``; ``REFUSED_READING`` while it is not ``readable``."""
    if not reading.readable:
        return REFUSED_READING
    return SPAN_LOWEST + reading.share * (SPAN_HIGHEST - SPAN_LOWEST)


def fill_edges_px(
    signed: Any, line_share: Any, top_px: int, base_px: int
) -> tuple[int, int]:
    """The top and bottom pixel rows of a fill leaving ``line_share`` of ``top_px`` to ``base_px``, up while ``signed`` is positive."""
    line = base_px - gradient.fill_px(line_share, base_px - top_px)
    read = as_finite_float(signed)
    lean = (
        REFUSED_READING if read is None else _clamped(read, SPAN_LOWEST, SPAN_HIGHEST)
    )
    if lean > 0.0:
        return line - gradient.fill_px(lean, line - top_px), line
    if lean < 0.0:
        return line, line + gradient.fill_px(-lean, base_px - line)
    return line, line


def collated_pillars(tf_data: dict, multi_tf_summary: Any) -> list:
    """One pillar per AGGREGATE_TITLES entry, each drawn from its own reading.

    A pillar carries its name, its state, the grid column it stands in, the
    ``line_share`` its fill leaves and the ``signed_share`` it travels, and
    its colour from ``net_reading``, ``comp_reading`` over
    ``multi_tf_summary`` and ``conf_reading``.
    """
    entry = tf_data if isinstance(tf_data, dict) else {}
    net = net_reading(entry)
    comp = comp_reading(entry, multi_tf_summary)
    conf = conf_reading(entry)
    drawn = [
        (
            sign_direction(entry.get("net_score")),
            net,
            CENTRE_LINE_SHARE,
            span_signed_share(net),
        ),
        (
            sign_direction(entry.get("composite_net")),
            comp,
            CENTRE_LINE_SHARE,
            span_signed_share(comp),
        ),
        (
            str(entry.get("direction", DEFAULT_DIRECTION)),
            conf,
            BASE_LINE_SHARE,
            conf.share,
        ),
    ]
    first = PANEL_COLUMN_COUNT - len(AGGREGATE_TITLES)
    return [
        {
            "name": title,
            "direction": state,
            "column": first + at,
            "line_share": line,
            "signed_share": travel,
            "rgb": list(reading.rgb),
        }
        for at, (title, (state, reading, line, travel)) in enumerate(
            zip(AGGREGATE_TITLES, drawn, strict=True)
        )
    ]


def bars_for(subset: list, tf_data: dict) -> list:
    """One mini-panel's bars for the timeframe the table lists first, each at its ``indicator_reading`` share and colour."""
    signals = signals_by_indicator(tf_data)
    bars = []
    for key, short, group in subset:
        signal = signals.get(key)
        reading = indicator_reading(signal)
        held = signal if isinstance(signal, dict) else {}
        bars.append(
            {
                "name": short,
                "confidence": reading.share,
                "direction": str(held.get("direction", DEFAULT_DIRECTION)),
                "group": group,
                "rgb": list(reading.rgb),
            }
        )
    return bars


class IndicatorPanelModel:
    """The whole panel: its chrome, its two mini-panels and its state.

    ``set_summary`` is the live path and ``show_no_data`` the empty one;
    ``show_stored`` draws a persisted reading and raises the amber age
    banner over it, because a stale reading shown as current is worse
    than an empty panel.
    """

    def __init__(self, *, sim_mode: bool = False) -> None:
        self.sim_mode = bool(sim_mode)
        self.table_a = IndicatorTableModel(
            ROW_A_INDICATOR_COLS, include_aggregates=True
        )
        self.table_b = IndicatorTableModel(
            ROW_B_INDICATOR_COLS, include_aggregates=False
        )
        self.bars_a = ConfidenceBarsModel()
        self.bars_b = ConfidenceBarsModel()
        self.pillars: list = []
        self.summary: dict = {}
        self.symbol = EMPTY_TEXT
        self.locks_line = LOCKS_IDLE_TEXT
        self.selector = [
            {"text": SELECTOR_PLACEHOLDER_TEXT, "value": SELECTOR_PLACEHOLDER_VALUE}
        ]
        self.selected_bot_id = EMPTY_TEXT
        self.bot_timeframes: dict = {}
        self.masked = False
        self.showing_stored = False
        self.staleness_line = EMPTY_TEXT
        self.no_data_cause = EMPTY_TEXT
        self.no_data_message = EMPTY_TEXT
        self.rate_line = RATE_STRIP_PENDING_TEXT
        self.timing: Optional[dict] = None

    def set_timing(self, reading: Any) -> Optional[dict]:
        """Hold one ``timing_reading``; ``timing_payload`` draws it only for the bot it names."""
        self.timing = dict(reading) if isinstance(reading, dict) else None
        return self.timing

    def set_summary(self, multi_tf_summary: dict, symbol: str = EMPTY_TEXT) -> None:
        """Draw a live reading, clearing any staleness banner over it."""
        self.summary = multi_tf_summary if isinstance(multi_tf_summary, dict) else {}
        self.symbol = str(symbol or EMPTY_TEXT)
        self.showing_stored = False
        # Votes have arrived, so the payload stops naming an empty-state
        # cause. show_no_data hands an empty summary and keeps its own.
        if self.summary:
            self.no_data_cause = EMPTY_TEXT
            self.no_data_message = EMPTY_TEXT
        self.staleness_line = EMPTY_TEXT
        self.table_a.set_summary(self.summary)
        self.table_b.set_summary(self.summary)
        self.locks_line = locks_text(collected_locks(self.summary))
        timeframes = ordered_timeframes(self.summary)
        if not timeframes:
            self.bars_a.set_bars([])
            self.bars_b.set_bars([])
            self.pillars = []
            return
        first = self.summary.get(timeframes[0]) or {}
        self.bars_a.set_bars(bars_for(ROW_A_INDICATOR_COLS, first))
        self.bars_b.set_bars(bars_for(ROW_B_INDICATOR_COLS, first))
        self.pillars = collated_pillars(first, self.summary)

    def show_no_data(self, message: str, cause: str = EMPTY_TEXT) -> None:
        """Empty the tables and say the one reason there is nothing to draw."""
        self.no_data_cause = str(cause or EMPTY_TEXT)
        self.no_data_message = str(message or EMPTY_TEXT)
        self.set_summary({}, self.symbol)
        # set_summary cleared staleness_line; the cause goes back on it so
        # empty tables name their own cause.
        self.staleness_line = self.no_data_message

    def show_stored(self, stored: dict, when: str, age: str, message: str) -> None:
        """Draw a persisted reading under the amber banner naming its age."""
        reading = stored if isinstance(stored, dict) else {}
        held_cause = self.no_data_cause
        self.set_summary(
            reading.get("timeframes") or {},
            str(reading.get("symbol") or self.symbol or EMPTY_TEXT),
        )
        self.showing_stored = True
        # The stored votes are data; the cause of the missing live reading
        # is still what the payload has to name.
        self.no_data_cause = held_cause
        self.no_data_message = str(message or EMPTY_TEXT)
        self.staleness_line = STALENESS_FORMAT.format(
            when=when, age=age, message=self.no_data_message
        )

    def set_bots(self, bot_statuses: list) -> list:
        """Rebuild the dropdown, keeping the selection when it survives."""
        self.selector = selector_items(bot_statuses)
        self.bot_timeframes = {
            one["value"]: one["ta_timeframe"]
            for one in self.selector
            if one.get("value") and "ta_timeframe" in one
        }
        values = [one.get("value") for one in self.selector]
        if self.selected_bot_id not in values:
            self.selected_bot_id = values[0] if values else EMPTY_TEXT
        return self.selector

    def select_bot(self, bot_id: str) -> str:
        self.selected_bot_id = str(bot_id or EMPTY_TEXT)
        return self.selected_bot_id

    def set_masked(self, *, masked: bool) -> bool:
        self.masked = bool(masked)
        return self.masked

    def set_rates(self, snapshot: Optional[dict]) -> str:
        self.rate_line = rate_strip_text(snapshot)
        return self.rate_line

    def selector_payload(self) -> list:
        """The dropdown as drawn: masked entries show ``****``, values intact."""
        drawn = []
        for one in self.selector:
            entry = dict(one)
            entry["raw_text"] = one.get("text")
            if self.masked:
                entry["text"] = PRIVACY_MASK_TEXT
            drawn.append(entry)
        return drawn


def build_payload(model: IndicatorPanelModel) -> dict:
    """The whole ``indicator_panel.state`` answer for one model."""
    return {
        "method": METHOD,
        "kind": PANEL_KIND,
        "base_kind": PANEL_BASE_KIND,
        "logger_name": LOGGER_NAME,
        "alpha_scale": ALPHA_SCALE,
        "alpha_unit": ALPHA_UNIT,
        "percent_scale": PERCENT_SCALE,
        "title_text": TITLE_TEXT,
        "title_heading_property": TITLE_HEADING_PROPERTY,
        "container": dict(CONTAINER),
        "header": header_payload(),
        "size_policy": list(PANEL_SIZE_POLICY),
        "sim_mode": model.sim_mode,
        "bus_topics": list(BUS_TOPICS),
        "selector": model.selector_payload(),
        "selector_placeholder": {
            "text": SELECTOR_PLACEHOLDER_TEXT,
            "value": SELECTOR_PLACEHOLDER_VALUE,
        },
        "selected_bot_id": model.selected_bot_id,
        "bot_timeframes": dict(model.bot_timeframes),
        "arrows": arrows_payload(),
        "privacy_dot": universal_dot_payload(masked=model.masked),
        "privacy": {
            "kind": DOT_KIND,
            "base_kind": DOT_BASE_KIND,
            "field_id": PRIVACY_FIELD_ID,
            "size_px": PRIVACY_DOT_SIZE_PX,
            "border_radius_px": PRIVACY_DOT_RADIUS_PX,
            "border_width_px": PRIVACY_BORDER_WIDTH_PX,
            "masked": model.masked,
            "state": (PRIVACY_STATE_MASKED if model.masked else PRIVACY_STATE_REVEALED),
            "mask_text": PRIVACY_MASK_TEXT,
            "masked_color": PRIVACY_MASKED_COLOR,
            "revealed_color": PRIVACY_REVEALED_COLOR,
            "hover_border_color": PRIVACY_HOVER_BORDER_COLOR,
            "border_rgb": list(PRIVACY_BORDER_RGB),
            "border_alpha": PRIVACY_BORDER_ALPHA,
            "style_sheet": privacy_style_sheet(masked=model.masked),
            "tooltip": privacy_tooltip(masked=model.masked),
        },
        "staleness": {
            "visible": bool(model.staleness_line),
            "text": model.staleness_line,
            "style_sheet": STALENESS_STYLE_SHEET,
            "text_color": STALENESS_TEXT_COLOR,
            "background_rgb": list(STALENESS_BACKGROUND_RGB),
            "background_alpha": STALENESS_BACKGROUND_ALPHA,
            "accessible_name": STALENESS_ACCESSIBLE_NAME,
            "tooltip": STALENESS_TOOLTIP,
        },
        "rate_strip": {
            "text": model.rate_line,
            "pending_text": RATE_STRIP_PENDING_TEXT,
            "absent_text": RATE_STRIP_ABSENT_TEXT,
            "style_sheet": RATE_STRIP_STYLE_SHEET,
            "text_color": RATE_STRIP_TEXT_COLOR,
            "background_rgb": list(RATE_STRIP_BACKGROUND_RGB),
            "background_alpha": RATE_STRIP_BACKGROUND_ALPHA,
            "accessible_name": RATE_STRIP_ACCESSIBLE_NAME,
            "tooltip": RATE_STRIP_TOOLTIP,
        },
        "tables": [model.table_a.payload(), model.table_b.payload()],
        "pillars": {
            "columns": [dict(one) for one in model.pillars],
            "column_count": PANEL_COLUMN_COUNT,
            "ground_rgb": list(PANEL_GROUND_RGB),
            "label_strip_px": BARS_MARGIN_BOTTOM_PX,
            "ceiling_px": BARS_MARGIN_TOP_PX,
            "ruled_columns": RULED_COLUMNS,
            "rule_rgb": list(BARS_BASELINE_RGB),
            "pad_fraction": PILLAR_PAD_FRACTION,
            "glow_alpha": PILLAR_GLOW_ALPHA,
            "glow_inset_px": BARS_GLOW_INSET_PX,
            "label_rgb": list(BARS_LABEL_RGB),
            "label_font": list(BARS_LABEL_FONT),
            "gradient_alphas": list(BARS_GRADIENT_ALPHAS),
            "gradient_stops": list(BARS_GRADIENT_STOPS),
            "outline_alpha": BARS_OUTLINE_ALPHA,
            "body_radius_px": BARS_BODY_RADIUS_PX,
            "glow_radius_px": BARS_GLOW_RADIUS_PX,
        },
        "bars": [model.bars_a.payload(), model.bars_b.payload()],
        "locks": {
            "text": model.locks_line,
            "idle_text": LOCKS_IDLE_TEXT,
            "muted_property": LOCKS_MUTED_PROPERTY,
            "maximum_height_px": LOCKS_MAXIMUM_HEIGHT_PX,
            "margins_px": list(LOCKS_MARGINS_PX),
        },
        "indicator_cols": [list(one) for one in INDICATOR_COLS],
        "row_a_cols": [list(one) for one in ROW_A_INDICATOR_COLS],
        "row_b_cols": [list(one) for one in ROW_B_INDICATOR_COLS],
        "group_colors": dict(GROUP_COLORS),
        "direction_symbols": dict(DIR_SYMBOLS),
        "raw_value_indicators": list(RAW_VALUE_INDICATORS),
        "timeframe_order": list(TIMEFRAME_ORDER),
        "header_tooltips": dict(HEADER_TOOLTIPS),
        "colors": {
            "bullish_text": BULLISH_TEXT_COLOR,
            "bearish_text": BEARISH_TEXT_COLOR,
            "neutral_text": NEUTRAL_TEXT_COLOR,
            "absent_text": ABSENT_TEXT_COLOR,
            "warning_text": WARNING_TEXT_COLOR,
            "bullish_fill_rgb": list(BULLISH_CELL_RGB),
            "bearish_fill_rgb": list(BEARISH_CELL_RGB),
            "neutral_fill_rgb": list(NEUTRAL_CELL_RGB),
            "neutral_fill_alpha": NEUTRAL_CELL_ALPHA,
            "cell_alpha_span": CELL_ALPHA_SPAN,
            "cell_alpha_floor": CELL_ALPHA_FLOOR,
        },
        "no_data": {
            "cause": model.no_data_cause,
            "message": model.no_data_message,
            "format": NO_DATA_FORMAT,
            "text": no_data_text(model.summary, model.no_data_message),
        },
        "showing_stored": model.showing_stored,
        "timing": timing_payload(model.timing, model.selected_bot_id),
    }


PANEL_MODEL = IndicatorPanelModel()

ACTIONS = (
    "set_timing",
    "set_summary",
    "show_no_data",
    "show_stored",
    "set_bots",
    "select_bot",
    "set_masked",
    "set_rates",
    "step_bars",
    "set_column_positions",
)


def _apply(model: IndicatorPanelModel, action: str, params: dict) -> None:
    if action == "set_timing":
        model.set_timing(params.get("timing"))
    elif action == "set_summary":
        model.set_summary(params.get("summary") or {}, params.get("symbol", EMPTY_TEXT))
    elif action == "show_no_data":
        model.show_no_data(
            params.get("message", EMPTY_TEXT), params.get("cause", EMPTY_TEXT)
        )
    elif action == "show_stored":
        model.show_stored(
            params.get("stored") or {},
            params.get("when", EMPTY_TEXT),
            params.get("age", EMPTY_TEXT),
            params.get("message", EMPTY_TEXT),
        )
    elif action == "set_bots":
        model.set_bots(params.get("bots") or [])
    elif action == "select_bot":
        model.select_bot(params.get("bot_id", EMPTY_TEXT))
    elif action == "set_masked":
        model.set_masked(masked=bool(params.get("masked", False)))
    elif action == "set_rates":
        model.set_rates(params.get("snapshot"))
    elif action == "step_bars":
        read = as_finite_float(params.get("frames"))
        frames = REFUSED_FRAME_COUNT if read is None else read
        for _frame in range(int(frames) or 1):
            model.bars_a.step()
            model.bars_b.step()
    elif action == "set_column_positions":
        model.bars_a.set_column_positions(params.get("row_a") or [])
        model.bars_b.set_column_positions(params.get("row_b") or [])


def view_model(params: dict) -> dict:
    """Bridge handler for ``indicator_panel.state``.

    Reads ``reset`` and one ``action``. The rows, the selection and the
    bar animation persist between calls because the panel on screen
    does; ``reset`` is what a fresh mount sends.
    """
    global PANEL_MODEL
    asked = params if isinstance(params, dict) else {}
    if asked.get("reset", False):
        PANEL_MODEL = IndicatorPanelModel(sim_mode=bool(asked.get("sim_mode", False)))
    _apply(PANEL_MODEL, str(asked.get("action", EMPTY_TEXT)), asked)
    return build_payload(PANEL_MODEL)
