"""``StatCard``, and the segmented header panels of the crypto main window.

``StatCard`` draws one caption over one figure. ``SegmentedPanel`` holds one
``StatSegment`` per column, each on ``PANEL_ROWS`` rows of equal height, and
``CounterPanel`` is the grey panel of ``COUNTER_SEGMENTS``.
"""

from __future__ import annotations

from typing import Any, Optional

from ...core.privacy_mask_registry import mask_or

from .. import design_system as ds
from ..main_tabs.header_strip_surface import (
    CARD_SIDE_MARGIN_PX,
    CARD_STYLE,
    COUNTER_SEGMENTS,
    DOT_CENTRE_FROM_BOTTOM_PX,
    DOT_ROW,
    LABEL_FONT,
    LABEL_FONT_MIN_PX,
    LABEL_FONT_PX,
    PANEL_FRAME_BORDER_PX,
    PANEL_ROWS,
    PANEL_TEXT_INSET_PX,
    SEGMENT_RULE_PX,
    SEPARATOR_STYLE,
    VALUE_FONT_MIN_PX,
    VALUE_FONT_PX,
    counter_places,
    counters_floor_w,
    line_rows,
    money_cell_w,
    pixel_rooms,
    segment_floor_w,
    segment_needs,
    text_centre,
)

try:
    from PySide6.QtWidgets import (
        QFrame,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QLayout,
        QSizePolicy,
        QVBoxLayout,
        QWidget,
    )
    from PySide6.QtCore import QSize, Qt, Signal
    from PySide6.QtGui import QMouseEvent

    from .fitted_label import FittedLabel
    from .privacy_dot import PrivacyDot
    from ..tooltips import set_description

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


def place_dot(dot: Any, panel: Any, centre_x: float) -> None:
    """Centre ``dot`` on ``centre_x``, ``DOT_CENTRE_FROM_BOTTOM_PX`` above ``panel``'s inner bottom edge."""
    size = dot.sizeHint()
    dot.resize(size)
    centre_y = panel.height() - PANEL_FRAME_BORDER_PX - DOT_CENTRE_FROM_BOTTOM_PX
    dot.move(round(centre_x - size.width() / 2), round(centre_y - size.height() / 2))
    dot.raise_()


#: The text a rule between two columns of a ``SegmentedPanel`` draws.
RULE_TEXT = "|"

#: The panel's own frame: the theme's border, and no padding, so the rows fill it.
SEGMENTED_STYLE = "SegmentedPanel { padding: 0px; }"


if _HAS_QT:

    class DotRoom(QWidget):
        """The room a ``PrivacyDot`` asks for in a layout, while ``place_dot`` draws the dot."""

        def __init__(self, dot: Any, parent=None):
            super().__init__(parent)
            self._dot = dot
            self.setAccessibleName("Privacy Dot room")
            self.setSizePolicy(dot.sizePolicy())
            self.setAttribute(Qt.WA_TransparentForMouseEvents)

        def sizeHint(self) -> "QSize":
            """The room ``_dot`` asks for."""
            return self._dot.sizeHint()

        def minimumSizeHint(self) -> "QSize":
            """The least room ``_dot`` asks for."""
            return self._dot.minimumSizeHint()

    class StatCard(QFrame):
        # Emitted only while `set_clickable(True)` has armed the card.
        clicked = Signal()

        #: What the card leaves either side of its caption and its amount,
        #: read from ``header_strip_surface.CARD_SIDE_MARGIN_PX`` so the card
        #: and the width budget hold one number.
        _SIDE_MARGIN_PX = CARD_SIDE_MARGIN_PX

        def __init__(self, label: str, value: str = "---", parent=None):
            super().__init__(parent)
            self.setAccessibleName(str(label))
            self._setup_ui(label, value)

        def _setup_ui(self, label: str, value: str) -> None:
            """Build the caption, the amount and the dot slot under them."""
            self.setFrameShape(QFrame.StyledPanel)
            # The theme pads every StyledPanel 12 px either side. On a card
            # that is the room its amount needs, so the card declares its own.
            self.setStyleSheet(CARD_STYLE)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(self._SIDE_MARGIN_PX, 4, self._SIDE_MARGIN_PX, 4)
            layout.setSpacing(2)
            self._label_row = QHBoxLayout()
            self._label_row.setContentsMargins(0, 0, 0, 0)
            self._label_row.setSpacing(4)
            # The caption shrinks too: a card is narrower than its own longest
            # caption at the narrowest window, and a cut caption loses a word.
            self._label = FittedLabel(
                label, LABEL_FONT_PX, LABEL_FONT_MIN_PX, weight="600"
            )
            self._label.setProperty("muted", True)
            self._label.setAlignment(Qt.AlignHCenter | Qt.AlignBottom)
            self._label.set_skin(f"color: {ds.MAIN_CAPTION};")
            self._label_row.addStretch()
            self._label_row.addWidget(self._label)
            self._privacy_dot: Optional[PrivacyDot] = None
            self._privacy_field_id: Optional[str] = None
            self._label_row.addStretch()
            # The same shrink rule the strip's money columns draw under: the
            # amount loses type size before it loses a digit.
            self._value = FittedLabel(value, VALUE_FONT_PX, VALUE_FONT_MIN_PX)
            self._value.setProperty("heading", True)
            self._value.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
            self._value.set_skin(f"color: {ds.PRIMARY};")
            layout.addLayout(self._label_row)
            layout.addWidget(self._value)
            # The unmasked text `refresh_privacy_dot` re-renders from.
            self._raw_value: str = value
            self._is_clickable = False

        def set_value(self, value: str) -> None:
            """Show ``value`` and keep it in ``_raw_value``.

            A card holding a ``_privacy_field_id`` renders through
            ``mask_or``.
            """
            self._raw_value = str(value)
            if self._privacy_field_id:
                self._value.setText(mask_or(self._raw_value, self._privacy_field_id))
            else:
                self._value.setText(self._raw_value)

        def attach_privacy_dot(self, field_id: str) -> "PrivacyDot":
            """Add a ``PrivacyDot`` for ``field_id`` on the row's dot height, centred.

            Its ``DotRoom`` keeps the caption and the amount where they were; a
            second call returns the dot already attached.
            """
            if self._privacy_dot is not None:
                return self._privacy_dot
            self._privacy_field_id = field_id

            def _on_toggle():
                if self._privacy_field_id:
                    self._value.setText(
                        mask_or(self._raw_value, self._privacy_field_id)
                    )

            dot = PrivacyDot(field_id, on_toggle=_on_toggle, parent=self)
            self.layout().addWidget(DotRoom(dot, self), alignment=Qt.AlignHCenter)
            self._privacy_dot = dot
            place_dot(dot, self, self.width() / 2)
            _on_toggle()
            return dot

        def resizeEvent(self, event) -> None:
            """Hold the ``PrivacyDot`` on the row's dot height through ``place_dot``."""
            super().resizeEvent(event)
            dot = getattr(self, "_privacy_dot", None)
            if dot is not None:
                place_dot(dot, self, self.width() / 2)

        def refresh_privacy_dot(self) -> None:
            """Repaint the ``PrivacyDot`` and re-render the value.

            The text comes from ``_raw_value`` through ``mask_or``, not
            from a fresh dashboard tick.
            """
            if self._privacy_dot is not None:
                self._privacy_dot.refresh()
            if self._privacy_field_id:
                self._value.setText(mask_or(self._raw_value, self._privacy_field_id))

        def set_clickable(self, clickable: bool, tooltip_suffix: str = "") -> None:
            """Arm or disarm ``_is_clickable`` and set the pointer cursor.

            ``mousePressEvent`` emits ``clicked`` only while armed;
            ``tooltip_suffix`` is appended once.
            """
            self._is_clickable = bool(clickable)
            if self._is_clickable:
                self.setCursor(Qt.PointingHandCursor)
                if tooltip_suffix:
                    base = self.toolTip() or ""
                    if tooltip_suffix not in base:
                        set_description(self, (base + "\n\n" + tooltip_suffix).strip())
            else:
                self.unsetCursor()

        def mousePressEvent(self, event: QMouseEvent) -> None:
            """Emit ``clicked`` on a left press while ``_is_clickable``.

            ``QFrame.mousePressEvent`` runs for every press either way.
            """
            if (
                self._is_clickable
                and getattr(event, "button", lambda: None)() == Qt.LeftButton
            ):
                self.clicked.emit()
            super().mousePressEvent(event)

    class PanelRoom(QWidget):
        """A room in a header panel that paints nothing, so the panel's own fill shows through it."""

        def __init__(self, name: str, parent: Any = None):
            super().__init__(parent)
            self.setAccessibleName(str(name))

    def _row_cell(widget: Any) -> Any:
        """``widget`` set to take its grid row's share of the height and no more."""
        widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        return widget

    class StatLine(QWidget):
        """One caption on the row above its figure, in one ``StatSegment``.

        ``set_value`` draws the figure through ``mask_or`` once ``attach_privacy_dot`` names its field.
        """

        clicked = Signal()

        def __init__(
            self,
            label: str,
            value: str,
            segment: Any,
            money: bool = True,
            caption_colour: str = ds.MAIN_CAPTION,
        ):
            super().__init__(segment)
            self._segment = segment
            self._money = bool(money)
            self._is_clickable = False
            self._field_id: Optional[str] = None
            self._raw_value: str = str(value)
            self.setAccessibleName(str(label))
            self._caption = _row_cell(QLabel(str(label), self))
            self._caption.setTextFormat(Qt.PlainText)
            self._caption.setAlignment(Qt.AlignCenter)
            self._caption.setStyleSheet(f"color: {caption_colour}; {LABEL_FONT}")
            floor = VALUE_FONT_MIN_PX if self._money else VALUE_FONT_PX
            self._value = _row_cell(FittedLabel(str(value), VALUE_FONT_PX, floor, self))
            self._value.setAlignment(Qt.AlignCenter)
            self._value.set_skin(f"color: {ds.PRIMARY};")
            rows = QVBoxLayout(self)
            rows.setContentsMargins(0, 0, 0, 0)
            rows.setSpacing(0)
            rows.addWidget(self._caption, 1)
            rows.addWidget(self._value, 1)

        def caption(self) -> "QLabel":
            """The caption label, drawn on one line in ``LABEL_FONT``."""
            return self._caption

        def figure(self) -> "FittedLabel":
            """The figure label ``set_value`` draws into."""
            return self._value

        def caption_w(self) -> int:
            """The width the caption label asks for to draw its whole text on one line."""
            self._caption.ensurePolished()
            return self._caption.sizeHint().width()

        def box_w(self) -> int:
            """The width this line's text needs: its caption, and ``money_cell_w`` or its count."""
            if self._money:
                figure = money_cell_w(VALUE_FONT_PX)
            else:
                figure = self._value.sizeHint().width()
            return max(self.caption_w(), figure)

        def least_w(self) -> int:
            """The least width this line's text needs: its caption, and a money figure at ``VALUE_FONT_MIN_PX``, never under ``money_cell_w``."""
            if not self._money:
                return self.box_w()
            return max(
                self.caption_w(),
                money_cell_w(VALUE_FONT_MIN_PX),
                self._value.advanceAt(VALUE_FONT_MIN_PX),
            )

        def draw(self) -> None:
            """Draw ``_raw_value``, through ``mask_or`` once a field is attached, then ``text_changed``."""
            if self._field_id:
                self._value.setText(mask_or(self._raw_value, self._field_id))
            else:
                self._value.setText(self._raw_value)
            self._segment.text_changed()

        def set_value(self, value: str) -> None:
            """Show ``value`` and keep it in ``_raw_value``."""
            self._raw_value = str(value)
            self.draw()

        def set_value_skin(self, skin: str) -> None:
            """Paint the figure in ``skin``, or in ``ds.PRIMARY`` while ``skin`` is empty."""
            self._value.set_skin(skin or f"color: {ds.PRIMARY};")

        def attach_privacy_dot(self, field_id: str) -> "PrivacyDot":
            """Mask the figure under ``field_id``, through the one dot its segment holds."""
            self._field_id = field_id
            dot = self._segment.attach_privacy_dot(field_id)
            self.draw()
            return dot

        def refresh_privacy_dot(self) -> None:
            """Repaint the segment's dot and draw every line of the segment again."""
            self._segment.refresh_privacy_dot()

        def set_clickable(self, clickable: bool) -> None:
            """Arm or disarm this line's ``clicked`` and its pointer cursor."""
            self._is_clickable = bool(clickable)
            if self._is_clickable:
                self.setCursor(Qt.PointingHandCursor)
            else:
                self.unsetCursor()

        def mousePressEvent(self, event: QMouseEvent) -> None:
            """Emit ``clicked`` on a left press while this line is clickable."""
            if self._is_clickable and event.button() == Qt.LeftButton:
                self.clicked.emit()
            super().mousePressEvent(event)

    class StatSegment(QWidget):
        """One column of a ``SegmentedPanel`` on ``PANEL_ROWS`` equal rows: its lines and one dot.

        ``set_span`` sets the margins that centre the lines and the dot where ``text_centre`` says.
        """

        def __init__(self, key: str, panel: Any):
            super().__init__(panel)
            self._key = str(key)
            self._lines: list = []
            self._dot: Optional[PrivacyDot] = None
            self.setAccessibleName(f"Header column {self._key}")
            self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
            self._grid = QGridLayout(self)
            self._grid.setSizeConstraint(QLayout.SetNoConstraint)
            self._grid.setContentsMargins(0, 0, 0, 0)
            self._grid.setHorizontalSpacing(0)
            self._grid.setVerticalSpacing(0)
            for row in range(PANEL_ROWS):
                self._grid.setRowStretch(row, 1)
            self._dot_row = _row_cell(
                PanelRoom(f"Header column {self._key} privacy row", self)
            )
            self._dot_box = QHBoxLayout(self._dot_row)
            self._dot_box.setSizeConstraint(QLayout.SetNoConstraint)
            self._dot_box.setContentsMargins(0, 0, 0, 0)
            self._grid.addWidget(self._dot_row, DOT_ROW, 0)

        def key(self) -> str:
            """The ``COUNTER_SEGMENTS`` or ``KPI_COLUMNS`` key this column draws."""
            return self._key

        def lines(self) -> list:
            """Every ``StatLine`` this column holds, top to bottom."""
            return list(self._lines)

        def privacy_dot(self) -> Optional["PrivacyDot"]:
            """The one ``PrivacyDot`` this column holds, or None."""
            return self._dot

        def add_line(self, label: str, value: str, **style: Any) -> "StatLine":
            """Hold a new ``StatLine`` for ``label``, every line on its ``line_rows`` pair."""
            line = _row_cell(StatLine(label, value, self, **style))
            self._lines.append(line)
            for held in self._lines:
                self._grid.removeWidget(held)
            for held, (above, _below) in zip(self._lines, line_rows(len(self._lines))):
                self._grid.addWidget(held, above, 0, 2, 1)
            return line

        def attach_privacy_dot(
            self, field_id: str, on_toggle: Any = None
        ) -> "PrivacyDot":
            """The column's one ``PrivacyDot``, built for ``field_id`` on the first call.

            A press runs ``on_toggle``, or ``redraw`` where none is given.
            """
            if self._dot is None:
                self._dot = PrivacyDot(
                    field_id, on_toggle=on_toggle or self.redraw, parent=self._dot_row
                )
                self._dot_box.addWidget(self._dot, 0, Qt.AlignCenter)
            return self._dot

        def redraw(self) -> None:
            """Draw every line's figure again through its mask."""
            for line in self._lines:
                line.draw()

        def refresh_privacy_dot(self) -> None:
            """Repaint the dot from the registry, then ``redraw``."""
            if self._dot is not None:
                self._dot.refresh()
            self.redraw()

        def box_w(self) -> int:
            """The width the widest line's text needs, or 0 for an empty column."""
            return max((line.box_w() for line in self._lines), default=0)

        def least_w(self) -> int:
            """The least width the widest line's text needs, or 0 for an empty column."""
            return max((line.least_w() for line in self._lines), default=0)

        def text_changed(self) -> None:
            """Run the shown panel's ``lay_out`` again, so a figure's new width gets its room."""
            panel = self.parentWidget()
            lay_out = getattr(panel, "lay_out", None)
            if callable(lay_out) and panel.isVisible():
                lay_out()

        def set_span(self, width: int, centre: float) -> None:
            """Margin the column ``width`` wide so its text and dot centre on ``centre``."""
            local = min(max(float(centre), 0.0), float(width))
            half = min(local, width - local)
            left = round(local - half)
            right = width - round(local + half)
            self._grid.setContentsMargins(left, 0, right, 0)

    class SegmentedPanel(QFrame):
        """A header panel of ``StatSegment`` columns, a rule between two, on ``PANEL_ROWS`` rows.

        ``_places`` answers each column's width, its text centre and the room past the last column.
        """

        def __init__(self, parent=None):
            super().__init__(parent)
            self._segments: list = []
            self.setFrameShape(QFrame.StyledPanel)
            self.setStyleSheet(SEGMENTED_STYLE)
            self.setAttribute(Qt.WidgetAttribute.WA_LayoutOnEntireRect)
            self._row = QHBoxLayout(self)
            self._row.setSizeConstraint(QLayout.SetNoConstraint)
            inset, border = PANEL_TEXT_INSET_PX, PANEL_FRAME_BORDER_PX
            self._row.setContentsMargins(inset, border, inset, border)
            self._row.setSpacing(0)
            self._trailing = _row_cell(
                PanelRoom("Header panel room past the last column", self)
            )
            self._row.addWidget(self._trailing, 0)

        def add_segment(self, key: str, rule_w: int = SEGMENT_RULE_PX) -> "StatSegment":
            """Hold a new ``StatSegment`` right of the ones held, a rule ``rule_w`` wide between."""
            at = self._row.indexOf(self._trailing)
            if self._segments:
                rule = QLabel(RULE_TEXT, self)
                rule.setAccessibleName("Header column rule")
                rule.setAlignment(Qt.AlignCenter)
                rule.setStyleSheet(SEPARATOR_STYLE)
                rule.setFixedWidth(int(rule_w))
                rule.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Ignored)
                self._row.insertWidget(at, rule, 0)
                at += 1
            segment = StatSegment(key, self)
            self._row.insertWidget(at, segment, 1)
            self._segments.append(segment)
            return segment

        def segments(self) -> list:
            """Every ``StatSegment`` this panel holds, left to right."""
            return list(self._segments)

        def _places(self, width: int) -> tuple:
            """At ``width``: each column's (left, right), its text centre, and the last column's right edge."""
            raise NotImplementedError

        def lay_out(self) -> None:
            """Share the row between the columns as ``_places`` says, and centre each one's text."""
            if not self._segments:
                return
            width = self.width()
            rooms, centres, end = self._places(width)
            edges = [round(left) for left, _right in rooms]
            for at, (segment, centre) in enumerate(zip(self._segments, centres)):
                span = max(round(rooms[at][1]) - edges[at], 0)
                self._row.setStretch(self._row.indexOf(segment), span)
                segment.set_span(span, centre - edges[at])
            past = max(round(width - PANEL_TEXT_INSET_PX - end), 0)
            self._row.setStretch(self._row.indexOf(self._trailing), past)
            self._row.invalidate()

        def resizeEvent(self, event) -> None:
            """``lay_out`` at the new width."""
            super().resizeEvent(event)
            self.lay_out()

        def showEvent(self, event) -> None:
            """``lay_out`` once shown, when the style sheets' fonts have taken hold."""
            super().showEvent(event)
            self.lay_out()

    class CounterPanel(SegmentedPanel):
        """The grey header panel: one ``StatSegment`` per ``COUNTER_SEGMENTS`` entry.

        ``counter_places`` shares its width, and ``text_centre`` places each column's text.
        """

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setAccessibleName("Header counters panel")

        def sizeHint(self) -> "QSize":
            """``counters_floor_w`` wide, so the row shares its width from that floor."""
            return QSize(counters_floor_w(), super().sizeHint().height())

        def _needs(self, width: int) -> list:
            """Each column's ``segment_needs`` at ``width``, from its ``segment_floor_w`` and its ``least_w``."""
            floors = {one["key"]: segment_floor_w(one) for one in COUNTER_SEGMENTS}
            return segment_needs(
                width,
                [floors.get(segment.key(), 0) for segment in self._segments],
                [segment.least_w() for segment in self._segments],
            )

        def _places(self, width: int) -> tuple:
            """``counter_places`` at ``width`` on whole pixels, and each column's ``text_centre``."""
            placed = counter_places(width, self._needs(width))
            rooms = pixel_rooms(placed["segments"])
            centres = [
                text_centre(anchor, segment.box_w(), room)
                for segment, anchor, room in zip(
                    self._segments, placed["anchors"], rooms
                )
            ]
            return rooms, centres, rooms[-1][1]
