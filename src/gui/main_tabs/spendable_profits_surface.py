"""The spendable-profits strip as plain data, with no Qt behind it."""

from __future__ import annotations

from collections import deque
from typing import Any, Optional

from ...core.privacy_mask_registry import (
    ABSENT_TEXT as _ABSENT_TEXT,
    get_privacy_mask_registry,
)

from . import header_strip_surface as header
from . import privacy_dot_surface

from .. import design_system as ds

METHOD = "spendable_profits.state"

#: The request field carrying ``header_strip_surface.profits_payload``.
PROFITS_PARAM = "profits"

#: The request fields a press on a line sends: the line's key, and the currency its local total shows.
PRESS_PARAM = "press"
SHOWN_PARAM = "shown"

EMPTY_TEXT = _ABSENT_TEXT

#: ``header.money_text`` writes the prefix and the format every amount carries.
MONEY_PREFIX = header.MONEY_PREFIX
MONEY_FORMAT = header.MONEY_FORMAT

#: Qt writes an rgba alpha over this scale, which a page needs to paint one.
ALPHA_SCALE = 255

FRAME_SHAPE = "StyledPanel"
FRAME_STYLE = header.SPENDABLE_STYLE

OUTER_MARGINS_PX = (
    header.SPENDABLE_SIDE_MARGIN_PX,
    4,
    header.SPENDABLE_SIDE_MARGIN_PX,
    4,
)
OUTER_SPACING_PX = 0
COLUMN_MARGINS_PX = (0, 0, 0, 0)
COLUMN_SPACING_PX = 2
SEPARATOR_GAP_PX = header.SPENDABLE_COLUMN_GAP_PX
RULE_W_PX = header.SPENDABLE_RULE_W_PX
DOT_ALIGN = "hcenter"
COLUMN_ALIGN = "hcenter"
SEPARATOR_ALIGN = "vcenter"

#: One share of the row each, so every column sits at one pitch.
TRAILING_STRETCH = False
COLUMN_STRETCH = header.SPENDABLE_COLUMN_STRETCH

LABEL_STYLE = f"color: {ds.CARD_METRIC_LABEL}; {header.LABEL_FONT}"
SPENDABLE_LABEL_STYLE = f"color: {ds.PRIMARY}; {header.LABEL_FONT}"
VALUE_STYLE_DEFAULT = f"color: {ds.TEXT_NEUTRAL}; {header.VALUE_FONT}"
VALUE_STYLE_HIGHLIGHT = f"color: {ds.SUCCESS}; {header.VALUE_FONT}"
VALUE_STYLE_NEGATIVE = f"color: {ds.ERROR}; {header.VALUE_FONT}"
VALUE_STYLE_MUTED = f"color: {ds.CARD_METRIC_LABEL}; {header.VALUE_FONT}"
SEPARATOR_STYLE = header.SEPARATOR_STYLE

SEPARATOR_TEXT = header.SEPARATOR["text"]

#: The name a screen reader announces for the Qt strip.
ACCESSIBLE_NAME = "Spendable Profits"

SPENDABLE_TOOLTIP = header.SPENDABLE_TOOLTIP
SPENDABLE_UNKNOWN_TOOLTIP = (
    "This amount is not in the data the strip was given for this refresh."
)
UNREADABLE_TOOLTIP = (
    "This amount did not arrive as a number, so nothing is shown for it."
)

DOT_STYLE = (
    "PrivacyDot { "
    f"  color: {ds.PRIMARY_BRIGHT}; "
    "  background: transparent; "
    "  border: none; "
    "  padding: 0 4px; "
    "  font-size: 14px; "
    "} "
    f"PrivacyDot:hover {{ color: {ds.TEXT_MAX}; }}"
)
DOT_REVEALED_GLYPH = "●"
DOT_MASKED_GLYPH = "○"
DOT_REVEALED_STATE = "REVEALED. Click to mask."
DOT_MASKED_STATE = "MASKED. Click to reveal."

#: The ``dot_view`` fields one column's dot carries. ``cursor_shape`` is the
#: pointing hand the Qt ``PrivacyDot`` sets on itself.
_DOT_FIELDS = (
    "field_id",
    "masked",
    "text",
    "tooltip",
    "style_sheet",
    "flat",
    "focus_policy",
    "cursor_shape",
)

#: The ``header.kpi_cell`` render whose line draws no money.
UNPRICED_RENDERS = (header.RENDER_INACTIVE,)

#: The strip's columns, ``header.KPI_COLUMNS``: each names its lines and the
#: field its one dot masks, and QUINT names none.
COLUMNS = header.KPI_COLUMNS

#: Every line those columns draw, by its key.
LINES_BY_KEY = {line["key"]: line for line in header.KPI_LINES}

COLUMN_ORDER = tuple(column["key"] for column in COLUMNS)
FIELD_ID_BY_KEY = {column["key"]: column["field_id"] for column in COLUMNS}

#: Every line drawing money, which shrinks to fit before it shortens; QUINT's dash keeps its size.
MONEY_KEYS = tuple(
    line["key"] for line in header.KPI_LINES if line["render"] not in UNPRICED_RENDERS
)

#: The payload key the SPENDABLE amount reads, which names the call it earns.
SPENDABLE_SOURCE_KEY = LINES_BY_KEY["spendable"]["source_key"]

ACTIONS: dict = {}
TIMERS: dict = {}
TIMER_DELAYS_MS: tuple = ()
BUS_TOPICS: tuple = ()

UPDATE = "update_profits"
SPENDABLE_UNKNOWN = "spendable_unknown"
SPENDABLE_UNREADABLE = "spendable_unreadable"
SPENDABLE_POSITIVE = "spendable_positive"
SPENDABLE_NEGATIVE = "spendable_negative"
PRIVACY_TOGGLED = "privacy_toggled"
PRIVACY_TOGGLE_SKIPPED = "privacy_toggle_skipped"
DOTS_REFRESHED = "dots_refreshed"
LOCAL_STEPPED = "local_stepped"

CALL_NAMES = (
    UPDATE,
    SPENDABLE_UNKNOWN,
    SPENDABLE_UNREADABLE,
    SPENDABLE_POSITIVE,
    SPENDABLE_NEGATIVE,
    PRIVACY_TOGGLED,
    PRIVACY_TOGGLE_SKIPPED,
    DOTS_REFRESHED,
    LOCAL_STEPPED,
)


def money_amount(value: Any) -> Any:
    """``header.money_amount``, so every strip cell shares one admission."""
    return header.money_amount(value)


def money_text(value: Any) -> str:
    """Render one amount as money text, or as the strip's empty marker."""
    return header.money_text(value)


def is_masked(field_id: Any) -> bool:
    """Whether the privacy registry currently hides one field."""
    try:
        return bool(get_privacy_mask_registry().is_masked(field_id))
    except Exception:
        return False


def privacy_dot(field_id: str, masked: Optional[bool] = None) -> dict:
    """``privacy_dot_surface.dot_view`` cut to ``_DOT_FIELDS``.

    ``_DOT_FIELDS`` names the glyph, tooltip and skin one column carries.
    """
    painted = privacy_dot_surface.dot_view(field_id, masked)
    return {name: painted[name] for name in _DOT_FIELDS}


def spendable_cell(value: Any) -> dict:
    """``header.spendable_cell``, so the SPENDABLE cell has one renderer.

    ``VALUE_STYLE_HIGHLIGHT``, ``VALUE_STYLE_NEGATIVE``,
    ``SPENDABLE_UNKNOWN_TOOLTIP`` and ``UNREADABLE_TOOLTIP`` are the skins and
    tooltips it answers with, written here the way a page reads them.
    """
    return header.spendable_cell(value)


def spendable_branch(value: Any) -> str:
    """The call name the SPENDABLE amount earns from its own value."""
    if value is None:
        return SPENDABLE_UNKNOWN
    amount = money_amount(value)
    if amount is None:
        return SPENDABLE_UNREADABLE
    return SPENDABLE_POSITIVE if amount >= 0 else SPENDABLE_NEGATIVE


def initial_cells() -> dict:
    """Every line as the strip is built, before any payload arrives, its tooltip the line's ``label_tooltip``."""
    return {
        line["key"]: header.skinned(
            line["initial_text"], line["initial_skin"], line["label_tooltip"]
        )
        for line in header.KPI_LINES
    }


class SpendableProfitsModel:
    """The strip's line cells, column dots, last payload, and the currency ``shown`` its local total draws, between refreshes."""

    def __init__(self) -> None:
        self.last_data: dict = {}
        self.cells: dict = initial_cells()
        self.dots: dict = {
            column["field_id"]: privacy_dot(column["field_id"])
            for column in COLUMNS
            if column["field_id"]
        }
        self.calls: deque = deque(maxlen=len(CALL_NAMES))
        self.shown: Optional[str] = None
        self.settings_seen: Optional[str] = None

    def update_profits(self, data: dict) -> None:
        """Render every line from one payload through ``header.kpi_cells``, then keep that payload.

        A payload naming another ``SETTINGS_CURRENCY_KEY`` sets ``shown`` back to None, the Settings currency.
        """
        kept = dict(data) if isinstance(data, dict) else {}
        named = kept.get(header.SETTINGS_CURRENCY_KEY)
        if named != self.settings_seen:
            self.settings_seen = named
            self.shown = None
        self.cells.update(header.kpi_cells(kept, self.shown))
        self.last_data = kept
        self.calls.append(UPDATE)
        self.calls.append(spendable_branch(kept.get(SPENDABLE_SOURCE_KEY)))

    def step_local(self, shown: Any = None) -> None:
        """Set ``shown`` to the code ``header.stepped_local`` names after ``shown``, or after the one held, and render the kept payload."""
        held = self.shown if shown is None else shown
        self.shown = header.stepped_local(self.last_data, held)
        self.cells.update(header.kpi_cells(self.last_data, self.shown))
        self.calls.append(LOCAL_STEPPED)

    def privacy_toggled(self) -> None:
        """Re-render the cells from the kept payload after a dot toggle."""
        if not self.last_data:
            self.calls.append(PRIVACY_TOGGLE_SKIPPED)
            return
        self.update_profits(self.last_data)
        self.calls.append(PRIVACY_TOGGLED)

    def refresh_privacy_dots(self) -> None:
        """Repaint every dot from the registry, then re-render the cells."""
        for field_id in self.dots:
            self.dots[field_id] = privacy_dot(field_id)
        if self.last_data:
            self.update_profits(self.last_data)
        self.calls.append(DOTS_REFRESHED)


def layout_items() -> list:
    """The outer row, item by item, in the order the strip adds them."""
    items: list = [{"kind": "layout", "column": COLUMNS[0]["key"]}]
    for column in COLUMNS[1:]:
        items.append({"kind": "spacing", "px": SEPARATOR_GAP_PX})
        items.append({"kind": "separator"})
        items.append({"kind": "spacing", "px": SEPARATOR_GAP_PX})
        items.append({"kind": "layout", "column": column["key"]})
    if TRAILING_STRETCH:
        items.append({"kind": "stretch"})
    return items


def build_view_model(model: Optional[SpendableProfitsModel] = None) -> dict:
    """The whole strip state as one serialisable dict, both lengths named."""
    state = SpendableProfitsModel() if model is None else model
    items = layout_items()
    return {
        "frame": {
            "style_sheet": header.spendable_page_style(),
            "frame_shape": FRAME_SHAPE,
        },
        "alpha_scale": ALPHA_SCALE,
        "layout": {
            "margins_px": list(OUTER_MARGINS_PX),
            "spacing_px": OUTER_SPACING_PX,
            "column_margins_px": list(COLUMN_MARGINS_PX),
            "column_spacing_px": COLUMN_SPACING_PX,
            "separator_gap_px": SEPARATOR_GAP_PX,
            "rule_w_px": RULE_W_PX,
            "dot_align": DOT_ALIGN,
            "column_align": COLUMN_ALIGN,
            "column_stretch": COLUMN_STRETCH,
            "trailing_stretch": TRAILING_STRETCH,
            "value_font_px": header.VALUE_FONT_PX,
            "value_font_min_px": header.VALUE_FONT_MIN_PX,
            "dot_centre_from_bottom_px": header.DOT_CENTRE_FROM_BOTTOM_PX,
        },
        "separator": {
            "text": SEPARATOR_TEXT,
            "style_sheet": SEPARATOR_STYLE,
            "align": SEPARATOR_ALIGN,
        },
        "grid": header.panel_grid(),
        "items": items,
        "item_count": len(items),
        "order": list(COLUMN_ORDER),
        "field_ids": dict(FIELD_ID_BY_KEY),
        "column_count": len(COLUMNS),
        "columns": [
            {
                **column,
                "lines": [
                    {
                        **LINES_BY_KEY[key],
                        **state.cells[key],
                        "fit": key in MONEY_KEYS,
                    }
                    for key in column["lines"]
                ],
                "dot": state.dots.get(column["field_id"]),
            }
            for column in COLUMNS
        ],
        "actions": dict(ACTIONS),
        "timers": dict(TIMERS),
        "timer_delays_ms": list(TIMER_DELAYS_MS),
        "bus_topics": list(BUS_TOPICS),
        "call_names": list(CALL_NAMES),
        "calls": list(state.calls),
        "method": METHOD,
    }


def view_model(params: dict) -> dict:
    """Bridge handler for ``spendable_profits.state``; a ``PRESS_PARAM`` naming ``LOCAL_TOTAL_KEY`` steps from ``SHOWN_PARAM``."""
    asked = params or {}
    state = SpendableProfitsModel()
    profits = asked.get(PROFITS_PARAM)
    if profits is not None:
        state.update_profits(profits)
    if asked.get(PRESS_PARAM) == header.LOCAL_TOTAL_KEY:
        state.step_local(asked.get(SHOWN_PARAM))
    if asked.get("refresh_dots"):
        state.refresh_privacy_dots()
    return build_view_model(state)


def live_view_model(params: dict, live: Any) -> dict:
    """Answer ``spendable_profits.state`` from the fleet ``live`` holds.

    The payload comes from ``header_strip_surface.profits_payload``, the one
    builder the Qt window's own tick calls, with the Settings currency
    ``settings_currency`` reads off ``live``, so both hosts read one aggregate
    and neither host derives a figure of its own.
    """
    asked = dict(params or {})
    if asked.get(PROFITS_PARAM) is None:
        aggregate = header.fleet_aggregate(live)
        if aggregate is not None:
            asked[PROFITS_PARAM] = header.profits_payload(
                aggregate,
                None,
                header.settings_currency(getattr(live, "settings_manager", None)),
            )
    return view_model(asked)


def bind_live(live: Any) -> Any:
    """Return a ``spendable_profits.state`` handler reading ``live``.

    ``build_registry`` calls this when the running program serves the bridge.
    """

    def handler(params: dict) -> dict:
        return live_view_model(params or {}, live)

    return handler
