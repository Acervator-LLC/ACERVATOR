"""Spendable-profits strip shown under the main window header."""

from __future__ import annotations

import logging

from ..main_tabs.header_strip_surface import (
    kpi_cells,
    kpi_places,
    pixel_rooms,
    strip_lines,
)
from ..main_tabs.spendable_profits_surface import (
    ACCESSIBLE_NAME,
    COLUMNS,
    FRAME_STYLE,
    MONEY_KEYS,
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
        """One ``StatSegment`` per ``COLUMNS`` entry: its lines, each a caption over its figure, and at most one dot.

        ``kpi_places`` shares the strip's width between them equally, and a
        column whose ``least_w`` passes its share takes that width from the others.
        """

        def __init__(self, parent=None):
            super().__init__(parent)
            self._setup_ui()

        def _setup_ui(self) -> None:
            """Build the frame, one ``StatSegment`` per ``COLUMNS`` entry, its lines and its dot."""
            self.setAccessibleName(ACCESSIBLE_NAME)
            self.setStyleSheet(FRAME_STYLE)
            # A dot toggle re-renders from this last data, not the next tick.
            self._last_data: dict = {}
            self._stats: dict = {}
            self._tips: dict = {}
            self._privacy_dots: list = []
            for column in COLUMNS:
                segment = self.add_segment(column["key"])
                for held in strip_lines(column):
                    key = held["key"]
                    line = segment.add_line(
                        held["label"],
                        held["initial_text"],
                        money=key in MONEY_KEYS,
                        caption_colour=held["caption_colour"],
                    )
                    set_description(line.caption(), held["label_tooltip"])
                    set_description(line.figure(), held["label_tooltip"])
                    line.figure().set_skin(held["initial_skin"])
                    self._stats[key] = line
                    self._tips[key] = held["label_tooltip"]
                if column["field_id"]:
                    self._privacy_dots.append(
                        segment.attach_privacy_dot(
                            column["field_id"], on_toggle=self._on_privacy_toggle
                        )
                    )

        def _places(self, width: int) -> tuple:
            """``kpi_places`` at ``width`` for each column's ``least_w``, on ``pixel_rooms``: each column, its centre, and the last column's right edge."""
            needs = [segment.least_w() for segment in self.segments()]
            rooms = pixel_rooms(kpi_places(width, needs)["columns"])
            centres = [(left + right) / 2 for left, right in rooms]
            return rooms, centres, rooms[-1][1]

        def update_profits(self, data: dict) -> None:
            """Draw every line from one payload through ``kpi_cells``, then keep that payload.

            Each figure takes its cell's skin, and its cell's tooltip where one is given.
            """
            kept = dict(data) if isinstance(data, dict) else {}
            cells = kpi_cells(kept)
            for key, line in self._stats.items():
                cell = cells[key]
                line.figure().set_skin(cell["skin"])
                set_description(line.figure(), cell["tooltip"] or self._tips[key])
                line.set_value(cell["text"])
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
