"""Spendable-profits strip shown under the main window header."""

from __future__ import annotations

import logging

from ...trading.target_bands import TERRITORY_FOLD, TERRITORY_SCRUM

from .. import design_system as ds
from ..main_tabs.header_strip_surface import kpi_places
from ..main_tabs.spendable_profits_surface import (
    ACCESSIBLE_NAME,
    COLUMNS,
    FIELD_ID_BY_KEY,
    FRAME_STYLE,
    MONEY_KEYS,
    VALUE_STYLE_MUTED,
    column_cell,
    money_amount,
)

logger = logging.getLogger("acervator.gui")

try:
    from .dashboard_stat_card import SegmentedPanel
    from ..tooltips import set_description

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class SpendableProfitsWidget(SegmentedPanel):
        """One ``StatSegment`` per ``COLUMNS`` entry, each a caption over its amount and one dot.

        ``kpi_places`` shares the strip's width between them, so every column
        holds its place as the strip grows to the row's centre.
        """

        #: The skin each ``ammo_lean`` answer draws the Ammo total in.
        _VALUE_SKIN_DEFAULT = f"color: {ds.TEXT_NEUTRAL};"
        _VALUE_SKIN_HIGHLIGHT = f"color: {ds.SUCCESS};"
        _VALUE_SKIN_NEGATIVE = f"color: {ds.ERROR};"
        _VALUE_SKIN_MUTED = f"color: {ds.CARD_METRIC_LABEL};"
        _AMMO_SKIN_BY_LEAN = {
            TERRITORY_SCRUM: _VALUE_SKIN_HIGHLIGHT,
            TERRITORY_FOLD: _VALUE_SKIN_NEGATIVE,
        }

        #: Each column's description, read from the declaration the React strip reads.
        _TIP_BY_KEY = {column["key"]: column["label_tooltip"] for column in COLUMNS}

        #: The caption colour of each column: SPENDABLE's own, then every other.
        _CAPTION_COLOUR = {COLUMNS[0]["key"]: ds.PRIMARY}

        def __init__(self, parent=None):
            super().__init__(parent)
            self._setup_ui()

        def _setup_ui(self) -> None:
            """Build the frame, one ``StatSegment`` per ``COLUMNS`` entry, and their dots."""
            self.setAccessibleName(ACCESSIBLE_NAME)
            self.setStyleSheet(FRAME_STYLE)
            # A dot toggle re-renders from this last data, not the next tick.
            self._last_data: dict = {}
            self._stats: dict = {}
            self._privacy_dots: list = []
            for column in COLUMNS:
                key = column["key"]
                segment = self.add_segment(key)
                line = segment.add_line(
                    column["label"],
                    column["initial_text"],
                    money=key in MONEY_KEYS,
                    caption_colour=self._CAPTION_COLOUR.get(key, ds.CARD_METRIC_LABEL),
                )
                tip = self._TIP_BY_KEY.get(key, "")
                set_description(line.caption(), tip)
                set_description(line.figure(), tip)
                line.figure().set_skin(
                    self._VALUE_SKIN_MUTED
                    if column["initial_style"] == VALUE_STYLE_MUTED
                    else self._VALUE_SKIN_DEFAULT
                )
                self._stats[key] = line
                self._privacy_dots.append(
                    segment.attach_privacy_dot(
                        FIELD_ID_BY_KEY[key], on_toggle=self._on_privacy_toggle
                    )
                )
            self._amount = self._stats[COLUMNS[0]["key"]].figure()

        def _places(self, width: int) -> tuple:
            """``kpi_places`` at ``width``: each column, its centre, and the last column's right edge."""
            placed = kpi_places(width)
            rooms = placed["columns"]
            centres = [(left + right) / 2 for left, right in rooms]
            return rooms, centres, rooms[-1][1]

        # Every cell renders through the surface, so a format changed there
        # reaches this screen and the page in one edit.
        _amount_of = staticmethod(money_amount)

        def _ammo_skin(self, value, lean) -> str:
            """The skin the Ammo total draws in for one total and one lean."""
            if self._amount_of(value) is None:
                return self._VALUE_SKIN_MUTED
            return self._AMMO_SKIN_BY_LEAN.get(
                str(lean or ""), self._VALUE_SKIN_DEFAULT
            )

        def update_profits(self, data: dict) -> None:
            """Draw every column from one payload, then keep that payload.

            The cells are walked from ``COLUMNS``, the declaration
            ``_setup_ui`` built the columns from, so no text is rendered for a
            column this strip does not draw.
            """
            kept = dict(data) if isinstance(data, dict) else {}
            amount = self._amount_of(kept.get("spendable"))
            if amount is None:
                skin = self._VALUE_SKIN_MUTED
            elif amount >= 0:
                skin = self._VALUE_SKIN_HIGHLIGHT
            else:
                skin = self._VALUE_SKIN_NEGATIVE
            cells = {column["key"]: column_cell(column, kept) for column in COLUMNS}
            spendable_key = COLUMNS[0]["key"]
            self._stats["total_ammo"].figure().set_skin(
                self._ammo_skin(kept.get("total_ammo"), kept.get("ammo_lean"))
            )
            self._amount.set_skin(skin)
            set_description(self._amount, cells[spendable_key]["tooltip"])
            for key, line in self._stats.items():
                line.set_value(cells[key]["text"])
            self._last_data = kept

        def _on_privacy_toggle(self) -> None:
            """Re-draw the kept payload so a dot toggle shows at once."""
            if self._last_data:
                self.update_profits(self._last_data)

        def refresh_privacy_dots(self) -> None:
            """Repaint every dot, then re-draw the kept payload."""
            for d in self._privacy_dots:
                try:
                    d.refresh()
                except RuntimeError as dot_exc:
                    logger.debug(
                        "money strip: the %s dot could not repaint (%s); it "
                        "keeps the glyph it already shows, which may name the "
                        "wrong mask state",
                        d.field_id(),
                        dot_exc,
                    )
            if self._last_data:
                self.update_profits(self._last_data)
