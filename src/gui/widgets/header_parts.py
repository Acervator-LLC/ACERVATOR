"""``HeaderParts``, the TA-IVP header's parts, and the wrapping widgets that draw their text uncut."""

from __future__ import annotations

import math

try:
    from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt
    from PySide6.QtGui import QPainter, QPalette, QTextLayout, QTextOption
    from PySide6.QtWidgets import (
        QComboBox,
        QHBoxLayout,
        QLayout,
        QSizePolicy,
        QStyle,
        QStyleOptionComboBox,
        QStylePainter,
        QWidget,
    )

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


#: A line width no header text reaches, so ``text_width`` measures the text on one line.
UNBOUNDED_LINE_PX = 1_000_000.0

#: The combo face's border plus one pixel, kept clear above and below its words.
FACE_INSET_PX = 2

if _HAS_QT:
    ALIGNMENTS = {
        "left": Qt.AlignLeft,
        "center": Qt.AlignHCenter,
        "right": Qt.AlignRight,
    }

    def wrapped_lines(text: str, font, width: float) -> list:
        """``text`` as the lines ``width`` holds in ``font``: broken at a space, or inside a word wider than ``width``."""
        option = QTextOption()
        option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        layout = QTextLayout(str(text), font)
        layout.setTextOption(option)
        layout.beginLayout()
        lines = []
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(max(1.0, float(width)))
            start = line.textStart()
            lines.append(str(text)[start : start + line.textLength()].rstrip())
        layout.endLayout()
        return lines or [""]

    def text_width(text: str, font) -> int:
        """The whole pixels ``text`` needs on one line in ``font``, rounded up from the layout's own width."""
        option = QTextOption()
        option.setWrapMode(QTextOption.NoWrap)
        layout = QTextLayout(str(text), font)
        layout.setTextOption(option)
        layout.beginLayout()
        line = layout.createLine()
        natural = 0.0
        if line.isValid():
            line.setLineWidth(UNBOUNDED_LINE_PX)
            natural = line.naturalTextWidth()
        layout.endLayout()
        return math.ceil(natural) + 1

    class WrappedLabel(QWidget):
        """Draws ``text`` on as many lines as its width needs; ``heightForWidth`` answers their height."""

        def __init__(self, text: str = "", parent=None):
            super().__init__(parent)
            self._text = str(text)
            policy = QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
            policy.setHeightForWidth(True)
            self.setSizePolicy(policy)
            self.setAccessibleName(self._text)

        def setText(self, text) -> None:
            """Hold ``text`` and lay it out again; the held text asks for nothing."""
            if str(text) == self._text:
                return
            self._text = str(text)
            self.setAccessibleName(self._text)
            self.updateGeometry()
            self.update()

        def text(self) -> str:
            """The whole text, however many lines it draws on."""
            return self._text

        def lines(self, width=None) -> list:
            """The lines ``text`` takes at ``width``, or at the drawn width."""
            return wrapped_lines(
                self._text, self.font(), self.width() if width is None else width
            )

        def hasHeightForWidth(self) -> bool:
            """True: the height follows the width the layout gives."""
            return True

        def heightForWidth(self, width: int) -> int:
            """The height of every line ``text`` takes at ``width``."""
            return len(self.lines(width)) * self.fontMetrics().height()

        def sizeHint(self) -> QSize:
            """The whole text on one line, at the width the text layout itself needs."""
            return QSize(
                text_width(self._text, self.font()), self.fontMetrics().height()
            )

        def minimumSizeHint(self) -> QSize:
            """One character wide, so the part decides the width and the text wraps."""
            metrics = self.fontMetrics()
            return QSize(metrics.maxWidth(), metrics.height())

        def paintEvent(self, _event) -> None:
            """Draw each line left-aligned, the block centred in the height."""
            painter = QPainter(self)
            painter.setFont(self.font())
            painter.setPen(self.palette().color(QPalette.WindowText))
            line_px = self.fontMetrics().height()
            lines = self.lines()
            top = max(0, (self.height() - len(lines) * line_px) // 2)
            for at, line in enumerate(lines):
                painter.drawText(
                    QRect(0, top + at * line_px, self.width(), line_px),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    line,
                )
            painter.end()

    def line_height(font) -> int:
        """The whole pixels one line of ``font`` takes."""
        layout = QTextLayout(" ", font)
        layout.beginLayout()
        line = layout.createLine()
        tall = 0.0
        if line.isValid():
            line.setLineWidth(UNBOUNDED_LINE_PX)
            tall = line.height()
        layout.endLayout()
        return math.ceil(tall)

    class WrappedComboBox(QComboBox):
        """A combo box drawing every entry at ``text_alignment``, its face wrapping the current text at ``text_font_px``, or at ``fit`` of its width."""

        def __init__(
            self,
            accessible_name: str,
            text_font_px: int = 0,
            parent=None,
            *,
            text_alignment: str,
            fit=None,
        ):
            super().__init__(parent)
            self.setAccessibleName(accessible_name)
            self.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            self.setMinimumContentsLength(2)
            policy = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            policy.setHeightForWidth(True)
            self.setSizePolicy(policy)
            self._text_font_px = int(text_font_px)
            self._text_alignment = ALIGNMENTS[text_alignment]
            self._fit = fit
            self._laid_text = ""
            self.currentTextChanged.connect(self._reflow)
            model = self.model()
            model.rowsInserted.connect(self._align_rows)
            for changed in (
                model.rowsInserted,
                model.rowsRemoved,
                model.dataChanged,
                model.modelReset,
            ):
                changed.connect(self._reflow)

        def _align_rows(self, _parent, first: int, last: int) -> None:
            """Store ``_text_alignment`` on rows ``first`` to ``last``, where the open list reads it."""
            for row in range(first, last + 1):
                self.setItemData(
                    row, self._text_alignment | Qt.AlignVCenter, Qt.TextAlignmentRole
                )

        def face_font(self):
            """The box's own font at ``text_font_px``, the size the face draws its words in."""
            face = self.font()
            if self._text_font_px > 0:
                face.setPixelSize(self._text_font_px)
            return face

        def set_text_px(self, text_font_px: int) -> None:
            """Draw the face at ``text_font_px``; only a new size lays it out again."""
            if int(text_font_px) == self._text_font_px:
                return
            self._text_font_px = int(text_font_px)
            self.updateGeometry()
            self.update()

        def setCurrentIndex(self, index: int) -> None:
            """Select row ``index``; a changed text lays the face out again."""
            super().setCurrentIndex(index)
            self._reflow()

        def _reflow(self, *_changed: object) -> None:
            """Lay out, fit and redraw once the current text differs from ``_laid_text``."""
            if self.currentText() == self._laid_text:
                return
            self._laid_text = self.currentText()
            self._refit()
            self.updateGeometry()
            self.update()

        def _refit(self) -> None:
            """Draw the face at ``fit`` of the current words' width in the box's font, against ``text_area``'s width."""
            if self._fit is None:
                return
            face = self.font()
            shown = self.currentText()

            def width_at(size: int) -> int:
                face.setPixelSize(size)
                return text_width(shown, face)

            self.set_text_px(self._fit(width_at, self.text_area().width()))

        def resizeEvent(self, event) -> None:
            """Fit the face to the new width."""
            super().resizeEvent(event)
            self._refit()

        def _field(self, width: int, height: int) -> QRect:
            """The text field the style gives a face ``width`` by ``height``."""
            option = QStyleOptionComboBox()
            self.initStyleOption(option)
            option.rect = QRect(0, 0, width, height)
            return self.style().subControlRect(
                QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxEditField, self
            )

        def lines(self, width=None) -> list:
            """The lines the current text takes in the field at ``width``, or at the drawn width."""
            wide = self.width() if width is None else width
            field = self._field(wide, super().sizeHint().height())
            return wrapped_lines(self.currentText(), self.face_font(), field.width())

        def text_area(self) -> QRect:
            """Where the face draws its words: the style's text field across, the box inside its border down."""
            field = self._field(self.width(), self.height())
            tall = max(0, self.height() - 2 * FACE_INSET_PX)
            return QRect(field.x(), FACE_INSET_PX, field.width(), tall)

        def hasHeightForWidth(self) -> bool:
            """True: the face grows once its lines no longer fit the box's own height."""
            return True

        def heightForWidth(self, width: int) -> int:
            """The box's own height, or the height its lines need inside its border where that is taller."""
            needed = len(self.lines(width)) * line_height(self.face_font())
            return max(super().sizeHint().height(), needed + 2 * FACE_INSET_PX)

        def paintEvent(self, _event) -> None:
            """Draw the frame and the arrow through the style, then each text line in the field."""
            painter = QStylePainter(self)
            option = QStyleOptionComboBox()
            self.initStyleOption(option)
            option.currentText = ""
            painter.drawComplexControl(QStyle.CC_ComboBox, option)
            painter.drawControl(QStyle.CE_ComboBoxLabel, option)
            field = self.text_area()
            face = self.face_font()
            lines = wrapped_lines(self.currentText(), face, field.width())
            line_px = line_height(face)
            top = field.y() + max(0, (field.height() - len(lines) * line_px) // 2)
            painter.setFont(face)
            painter.setPen(self.palette().color(QPalette.ButtonText))
            for at, line in enumerate(lines):
                painter.drawText(
                    QRect(field.x(), top + at * line_px, field.width(), line_px),
                    self._text_alignment | Qt.AlignVCenter,
                    line,
                )
            painter.end()

    class CentredFlow(QLayout):
        """Lays its widgets left to right, starts a new line where the next does not fit, and centres each line."""

        def __init__(self, parent=None):
            super().__init__(parent)
            self._items: list = []
            self.setContentsMargins(0, 0, 0, 0)

        def addItem(self, item) -> None:
            """Keep ``item`` after the ones already held."""
            self._items.append(item)

        def count(self) -> int:
            """How many items the flow holds."""
            return len(self._items)

        def itemAt(self, index: int):
            """The item at ``index``, or None past the end."""
            return self._items[index] if 0 <= index < len(self._items) else None

        def takeAt(self, index: int):
            """Remove and answer the item at ``index``, or None past the end."""
            return self._items.pop(index) if 0 <= index < len(self._items) else None

        def expandingDirections(self):
            """No direction: the flow takes the room its items ask for."""
            return Qt.Orientation(0)

        def hasHeightForWidth(self) -> bool:
            """True: a narrower width can start a second line."""
            return True

        def heightForWidth(self, width: int) -> int:
            """The height every line takes at ``width``."""
            return self._arrange(QRect(0, 0, width, 0), place=False)

        def setGeometry(self, rect: QRect) -> None:
            """Place each item inside ``rect``."""
            super().setGeometry(rect)
            self._arrange(rect, place=True)

        def sizeHint(self) -> QSize:
            """Every item on one line."""
            shown = [item for item in self._items if not item.isEmpty()]
            gaps = self.spacing() * max(0, len(shown) - 1)
            width = sum(item.sizeHint().width() for item in shown) + gaps
            height = max((item.sizeHint().height() for item in shown), default=0)
            return QSize(width, height)

        def minimumSize(self) -> QSize:
            """The widest item's floor, since every item may take a line of its own."""
            shown = [item for item in self._items if not item.isEmpty()]
            width = max((item.minimumSize().width() for item in shown), default=0)
            height = max((item.minimumSize().height() for item in shown), default=0)
            return QSize(width, height)

        def _lines(self, width: int) -> list:
            """The items split into lines, each with the width it takes."""
            lines: list = [[]]
            used = 0
            for item in self._items:
                if item.isEmpty():
                    continue
                wide = min(item.sizeHint().width(), max(width, 1))
                if lines[-1] and used + self.spacing() + wide > width:
                    lines.append([])
                    used = 0
                used += (self.spacing() if lines[-1] else 0) + wide
                lines[-1].append((item, wide))
            return [line for line in lines if line]

        def _arrange(self, rect: QRect, place: bool) -> int:
            """Lay the lines from the top of ``rect`` and answer the height they take."""
            gap = self.spacing()
            top = rect.y()
            for line in self._lines(rect.width()):
                heights = [
                    (
                        item.heightForWidth(wide)
                        if item.hasHeightForWidth()
                        else item.sizeHint().height()
                    )
                    for item, wide in line
                ]
                tall = max(heights)
                used = sum(wide for _, wide in line) + gap * (len(line) - 1)
                left = rect.x() + max(0, (rect.width() - used) // 2)
                for (item, wide), high in zip(line, heights, strict=True):
                    if place:
                        item.setGeometry(
                            QRect(left, top + (tall - high) // 2, wide, high)
                        )
                    left += wide + gap
                top += tall + gap
            return max(0, top - gap - rect.y())

    class AnchoredParts(QLayout):
        """Lays the header's parts, title first, at ``header_spans`` of its width, its anchors and its lead widget's width."""

        def __init__(self, header: dict, parent=None):
            super().__init__(parent)
            self._items: list = []
            self._anchors: dict = {}
            self._lead = None
            self.setContentsMargins(*header["margins_px"])
            self.setSpacing(int(header["spacing_px"]))

        def addItem(self, item) -> None:
            """Keep ``item`` after the parts already held."""
            self._items.append(item)

        def count(self) -> int:
            """How many parts the row holds."""
            return len(self._items)

        def itemAt(self, index: int):
            """The part at ``index``, or None past the end."""
            return self._items[index] if 0 <= index < len(self._items) else None

        def takeAt(self, index: int):
            """Remove and answer the part at ``index``, or None past the end."""
            return self._items.pop(index) if 0 <= index < len(self._items) else None

        def expandingDirections(self):
            """Across: the row takes the header's whole width."""
            return Qt.Horizontal

        def set_anchors(self, anchors: dict) -> None:
            """Hold ``anchors``, ``header_anchors`` in window pixels, and lay the parts out again."""
            self._anchors = dict(anchors or {})
            self.invalidate()

        def set_lead(self, widget) -> None:
            """Hold ``widget``, the selector part's first widget, which sits left of the square's left edge."""
            self._lead = widget
            self.invalidate()

        def sizeHint(self) -> QSize:
            """Every part at its own width side by side, at the tallest part's height."""
            margins = self.contentsMargins()
            hints = [item.sizeHint() for item in self._items]
            gaps = self.spacing() * max(0, len(hints) - 1)
            return QSize(
                sum(one.width() for one in hints)
                + gaps
                + margins.left()
                + margins.right(),
                max((one.height() for one in hints), default=0)
                + margins.top()
                + margins.bottom(),
            )

        def minimumSize(self) -> QSize:
            """Every part at the widest part's floor, so even parts still fit at the narrowest width."""
            margins = self.contentsMargins()
            floors = [item.minimumSize() for item in self._items]
            widest = max((one.width() for one in floors), default=0)
            gaps = self.spacing() * max(0, len(floors) - 1)
            return QSize(
                widest * len(floors) + gaps + margins.left() + margins.right(),
                max((one.height() for one in floors), default=0)
                + margins.top()
                + margins.bottom(),
            )

        def setGeometry(self, rect: QRect) -> None:
            """Place each part at its ``header_spans`` span, the anchors moved from window pixels into the header's."""
            from ..main_tabs.indicator_panel_surface import header_spans

            super().setGeometry(rect)
            owner = self.parentWidget()
            origin = owner.mapTo(owner.window(), QPoint(0, 0)).x() if owner else 0
            local = {
                key: value - origin - rect.x() for key, value in self._anchors.items()
            }
            lead = self._lead
            lead_px = (
                0
                if lead is None or lead.isHidden()
                else lead.sizeHint()
                .expandedTo(lead.minimumSize())
                .boundedTo(lead.maximumSize())
                .width()
            )
            title_px = self._items[0].sizeHint().width() if self._items else 0
            spans = header_spans(rect.width(), local or None, lead_px, title_px)
            margins = self.contentsMargins()
            tall = rect.height() - margins.top() - margins.bottom()
            for item, (left, right) in zip(self._items, spans.values()):
                start = rect.x() + round(left)
                item.setGeometry(
                    QRect(
                        start,
                        rect.y() + margins.top(),
                        rect.x() + round(right) - start,
                        tall,
                    )
                )

    class HeaderParts(QWidget):
        """The TA-IVP header: one part per ``header["parts"]`` name, each seating its widgets at its alignment, placed by ``AnchoredParts``."""

        def __init__(self, header: dict, accessible_name: str, parent=None):
            super().__init__(parent)
            self.setAccessibleName(accessible_name)
            row = AnchoredParts(header, self)
            self._order = list(header["parts"])
            self._parts: dict = {}
            for name in self._order:
                part = QWidget(self)
                part.setAccessibleName(f"{accessible_name} {name}")
                part.setSizePolicy(
                    QSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
                )
                seat = QHBoxLayout(part)
                seat.setContentsMargins(0, 0, 0, 0)
                seat.setSpacing(int(header["part_spacing_px"]))
                seat.setAlignment(ALIGNMENTS[header["part_alignments"][name]])
                row.addWidget(part)
                self._parts[name] = part
            if parent is not None:
                parent.installEventFilter(self)

        def part(self, name: str) -> QHBoxLayout:
            """The layout of the part ``name``, where its widgets are seated."""
            return self._parts[name].layout()

        def seat(self, name: str, widget, stretch: int = 0) -> None:
            """Add ``widget`` to the part ``name``, centred in its height at the height its width needs."""
            self.part(name).addWidget(widget, stretch, Qt.AlignVCenter)

        def parts(self) -> list:
            """Each part's widget, left to right."""
            return [self._parts[name] for name in self._order]

        def set_anchors(self, anchors: dict) -> None:
            """Place the parts at ``anchors``, ``header_anchors`` in window pixels."""
            self.layout().set_anchors(anchors)

        def set_lead(self, widget) -> None:
            """Seat ``widget`` left of the square's left edge, as the selector part's first widget."""
            self.layout().set_lead(widget)

        def eventFilter(self, watched, event) -> bool:
            """Lay the parts out again once the panel moves, since the anchors are window pixels."""
            if watched is self.parentWidget() and event.type() == QEvent.Type.Move:
                self.layout().invalidate()
            return False
