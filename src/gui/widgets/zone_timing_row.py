"""``ZoneTimingRow``, the TA-IVP Timing row the Live, Paper and Simulator panels draw."""

from __future__ import annotations

try:
    from PySide6.QtGui import QColor, QPainter
    from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QWidget

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:
    from .. import bar_gradient as gradient
    from ..tooltips import set_description
    from .header_parts import WrappedLabel

    def restyle(widget: QWidget, sheet: str) -> None:
        """Set ``sheet`` on ``widget`` only where it holds another sheet."""
        if widget.styleSheet() != sheet:
            widget.setStyleSheet(sheet)

    class TimingBar(QWidget):
        """The phase bar: ``track_color`` across its width, then ``color`` over ``share`` of it as ``gradient.fill_px`` rounds."""

        def __init__(self, parent=None):
            super().__init__(parent)
            self._share = gradient.EMPTY_SHARE
            self._color = QColor(gradient.UNREADABLE_COLOR)
            self._track = QColor(gradient.UNREADABLE_COLOR)
            self.setSizePolicy(QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed))

        def set_bar(
            self, bar: dict, track_color: str, least_px: int, tall_px: int
        ) -> None:
            """Hold ``bar``'s ``share`` and ``color``, the ``track_color``, ``least_px`` wide at least and ``tall_px`` high."""
            self._share = float(bar["share"])
            self._color = QColor(str(bar["color"]))
            self._track = QColor(track_color)
            self.setMinimumWidth(least_px)
            self.setFixedHeight(tall_px)
            self.setAccessibleName(str(bar["accessible_name"]))
            self.update()

        def fill_px(self) -> int:
            """The pixels the fill covers: ``share`` of the drawn width."""
            return gradient.fill_px(self._share, self.width())

        def paintEvent(self, _event) -> None:
            """Fill the track, then the fill from the left edge."""
            painter = QPainter(self)
            painter.fillRect(self.rect(), self._track)
            painter.fillRect(0, 0, self.fill_px(), self.height(), self._color)
            painter.end()

    class ZoneTimingRow(QWidget):
        """Draws one ``timing_payload``: its phase words, the bar across the width left beside them, and the phase figure."""

        def __init__(self, parent=None):
            super().__init__(parent)
            self._line = QHBoxLayout(self)
            self._line.setContentsMargins(0, 0, 0, 0)
            self._words = WrappedLabel("", self)
            self._bar = TimingBar(self)
            self._figure = QLabel("", self)
            self._line.addWidget(self._words)
            self._line.addWidget(self._bar, 1)
            self._line.addWidget(self._figure)
            self._row: dict = {}

        def draw(self, row: dict) -> None:
            """Show ``row``'s words, bar and figure, unless it equals the row drawn."""
            if row == self._row:
                return
            self._row = dict(row)
            self._line.setSpacing(int(row["spacing_px"]))
            color = row["text_color"]
            restyle(self._words, f"color: {color}; font-size: {row['font_px']}px;")
            self._words.setText(str(row["text"]))
            restyle(
                self._figure, f"color: {color}; font-size: {row['figure_font_px']}px;"
            )
            self._figure.setText(str(row["figure_text"]))
            bars = list(row["bars"])
            if bars:
                self._bar.set_bar(
                    bars[0],
                    str(row["track_color"]),
                    int(row["bar_width_px"]),
                    int(row["bar_height_px"]),
                )
                self._bar.show()
            else:
                self._bar.hide()
            set_description(self, str(row["tooltip"]))
            self.setAccessibleName(str(row["accessible_name"]))
            self.updateGeometry()

        def reading(self) -> dict:
            """The words, the phase figure and its size, the shown bar's name, fill and width, and the tooltip this row draws."""
            shown = [] if self._bar.isHidden() else [self._bar]
            return {
                "text": self._words.text(),
                "figure_text": self._figure.text(),
                "figure_font_px": int(self._row.get("figure_font_px", 0)),
                "bars": [
                    {
                        "accessible_name": bar.accessibleName(),
                        "fill_px": bar.fill_px(),
                        "width_px": bar.width(),
                    }
                    for bar in shown
                ],
                "tooltip": self.toolTip(),
                "state": str(self._row.get("state", "")),
                "phase": str(self._row.get("phase", "")),
            }
