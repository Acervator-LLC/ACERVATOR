"""Spendable-profits strip shown under the main window header."""

from __future__ import annotations

import logging

from ..main_tabs.header_strip_surface import (
    kpi_places,
    pixel_rooms,
    strip_lines,
)
from ..main_tabs.spendable_profits_surface import (
    ACCESSIBLE_NAME,
    COLUMNS,
    FRAME_STYLE,
    MONEY_KEYS,
    SpendableProfitsModel,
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
            """Build the frame, one ``StatSegment`` per ``COLUMNS`` entry, its lines and its dot; a line marked ``press`` steps the local total."""
            self.setAccessibleName(ACCESSIBLE_NAME)
            self.setStyleSheet(FRAME_STYLE)
            # A dot toggle and a press re-render from this model's payload, not the next tick.
            self._model = SpendableProfitsModel()
            self._stats: dict = {}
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
                    if held["press"]:
                        line.set_clickable(True)
                        line.clicked.connect(self._step_local)
                    self._stats[key] = line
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
            """Render one payload through ``SpendableProfitsModel.update_profits``, then ``_draw_cells``."""
            self._model.update_profits(data)
            self._draw_cells()

        def _draw_cells(self) -> None:
            """Draw each line from the model's cells: its figure in its skin and tooltip, and the caption a cell names."""
            for key, line in self._stats.items():
                cell = self._model.cells[key]
                label = cell.get("label")
                if label:
                    line.caption().setText(str(label))
                    line.setAccessibleName(str(label))
                line.figure().set_skin(cell["skin"])
                set_description(line.figure(), cell["tooltip"])
                line.set_value(cell["text"])

        def _step_local(self) -> None:
            """A press on the local total: ``SpendableProfitsModel.step_local``, then ``_draw_cells``."""
            self._model.step_local()
            self._draw_cells()

        def _on_privacy_toggle(self) -> None:
            """``refresh_privacy_dots``, so a second dot on the toggled field and the kept payload both show at once."""
            self.refresh_privacy_dots()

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
            if self._model.last_data:
                self.update_profits(self._model.last_data)
