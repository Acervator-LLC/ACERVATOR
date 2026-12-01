"""``ZoneTimingRow``, the TA-IVP Timing row the Live, Paper and Simulator panels draw."""

from __future__ import annotations

try:
    from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:
    from ..tooltips import set_description
    from .header_parts import CentredFlow, WrappedLabel

    TRACK_NAME = "timing-track"
    FILL_NAME = "timing-fill"

    class ZoneTimingRow(QWidget):
        """Draws one ``timing_payload``: its words, then each phase bar and the phase figure, which flow under the words when narrow."""

        def __init__(self, parent=None):
            super().__init__(parent)
            self._layout = CentredFlow(self)
            self._words = WrappedLabel("", self)
            self._gauge = QWidget(self)
            self._gauge_row = QHBoxLayout(self._gauge)
            self._gauge_row.setContentsMargins(0, 0, 0, 0)
            self._bars_row = QHBoxLayout()
            self._bars_row.setContentsMargins(0, 0, 0, 0)
            self._tracks: list = []
            self._fills: list = []
            self._figure = QLabel("", self._gauge)
            self._gauge_row.addLayout(self._bars_row)
            self._gauge_row.addWidget(self._figure)
            self._layout.addWidget(self._words)
            self._layout.addWidget(self._gauge)
            self._row: dict = {}

        def _bar(self, at: int) -> tuple:
            """The track and fill of phase bar ``at``, built the first time a row shows that many bars."""
            while len(self._tracks) <= at:
                track = QFrame(self._gauge)
                track.setObjectName(TRACK_NAME)
                fill = QFrame(track)
                fill.setObjectName(FILL_NAME)
                self._bars_row.addWidget(track)
                self._tracks.append(track)
                self._fills.append(fill)
            return self._tracks[at], self._fills[at]

        def draw(self, row: dict) -> None:
            """Show ``row``'s words, each phase bar's fill and colour, the phase figure, the tooltip and the accessible name."""
            self._row = dict(row)
            spacing = int(row["spacing_px"])
            self._layout.setSpacing(spacing)
            self._gauge_row.setSpacing(spacing)
            self._bars_row.setSpacing(int(row["bar_gap_px"]))
            color = row["text_color"]
            self._words.setStyleSheet(f"color: {color}; font-size: {row['font_px']}px;")
            self._words.setText(str(row["text"]))
            self._figure.setStyleSheet(
                f"color: {color}; font-size: {row['figure_font_px']}px;"
            )
            self._figure.setText(str(row["figure_text"]))
            bars = list(row["bars"])
            width = int(row["bar_width_px"])
            height = int(row["bar_height_px"])
            for at, bar in enumerate(bars):
                track, fill = self._bar(at)
                track.setFixedSize(width, height)
                track.setStyleSheet(
                    f"QFrame#{TRACK_NAME} {{ background: {row['track_color']}; border: none; }}"
                )
                track.setAccessibleName(str(bar["accessible_name"]))
                fill.setGeometry(0, 0, int(bar["fill_px"]), height)
                fill.setStyleSheet(
                    f"QFrame#{FILL_NAME} {{ background: {bar['color']}; border: none; }}"
                )
                track.show()
            for track in self._tracks[len(bars) :]:
                track.hide()
            set_description(self, str(row["tooltip"]))
            self.setAccessibleName(str(row["accessible_name"]))
            self._layout.invalidate()
            self.updateGeometry()

        def reading(self) -> dict:
            """The words, the phase figure and its size, each shown bar's name, fill and width, and the tooltip this row draws."""
            return {
                "text": self._words.text(),
                "figure_text": self._figure.text(),
                "figure_font_px": int(self._row.get("figure_font_px", 0)),
                "bars": [
                    {
                        "accessible_name": track.accessibleName(),
                        "fill_px": fill.width(),
                        "width_px": track.width(),
                    }
                    for track, fill in zip(self._tracks, self._fills, strict=True)
                    if not track.isHidden()
                ],
                "tooltip": self.toolTip(),
                "state": str(self._row.get("state", "")),
                "phase": str(self._row.get("phase", "")),
            }
