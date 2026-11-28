"""``StatCard`` and ``StatLinesCard``, the header panels of the crypto main window.

``StatCard`` draws one caption over one figure, and ``StatLinesCard`` one
``StatLine`` per Market Sector row. ``attach_privacy_dot`` makes ``set_value``
render through ``mask_or``, and ``place_dot`` sets every dot's height.
"""

from __future__ import annotations

from typing import Any, Optional

from ...core.privacy_mask_registry import mask_or

from .. import design_system as ds
from ..main_tabs.header_strip_surface import (
    CARD_SIDE_MARGIN_PX,
    CARD_STYLE,
    COUNTER_MIN_W,
    DOT_CENTRE_FROM_BOTTOM_PX,
    LABEL_FONT_MIN_PX,
    LABEL_FONT_PX,
    LINE_GAP_PX,
    LINE_SIDE_MARGIN_PX,
    LINES_STYLE,
    PANEL_FRAME_BORDER_PX,
    VALUE_FONT_MIN_PX,
    VALUE_FONT_PX,
    line_rows,
)

try:
    from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget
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

    class StatLine(QWidget):
        """One ``StatLinesCard`` line: the caption at the left, its figure at the right.

        ``set_value``, ``attach_privacy_dot`` and ``refresh_privacy_dot`` answer
        the calls ``StatCard`` answers.
        """

        def __init__(self, label: str, value: str, panel: Any, parent=None):
            super().__init__(parent)
            self._panel = panel
            self._privacy_dot: Optional[PrivacyDot] = None
            self._privacy_field_id: Optional[str] = None
            self._raw_value: str = str(value)
            self.setAccessibleName(str(label))
            self._setup_ui(label, value)

        def _setup_ui(self, label: str, value: str) -> None:
            """Build the caption and the figure, each centred on the line's one text row."""
            row = QHBoxLayout(self)
            row.setContentsMargins(LINE_SIDE_MARGIN_PX, 0, LINE_SIDE_MARGIN_PX, 0)
            row.setSpacing(LINE_GAP_PX)
            self._label = FittedLabel(
                label, LABEL_FONT_PX, LABEL_FONT_MIN_PX, weight="600"
            )
            self._label.setProperty("muted", True)
            self._label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self._label.set_skin(f"color: {ds.MAIN_CAPTION};")
            self._value = FittedLabel(value, VALUE_FONT_PX, VALUE_FONT_MIN_PX)
            self._value.setProperty("heading", True)
            self._value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self._value.set_skin(f"color: {ds.PRIMARY};")
            row.addWidget(self._label, 1)
            row.addWidget(self._value, 0)

        def _fit(self) -> None:
            """Width the figure at the largest size leaving the caption whole at ``LABEL_FONT_PX``.

            The figure floors at ``VALUE_FONT_MIN_PX``, and the caption shrinks or shortens in what is left.
            """
            room = max(self.width() - 2 * LINE_SIDE_MARGIN_PX - LINE_GAP_PX, 0)
            caption = self._label.advanceAt(LABEL_FONT_PX)
            size = VALUE_FONT_PX
            while (
                size > VALUE_FONT_MIN_PX
                and self._value.advanceAt(size) + caption > room
            ):
                size -= 1
            self._value.setFixedWidth(min(self._value.advanceAt(size), room))

        def _draw(self) -> None:
            """Draw ``_raw_value`` through ``mask_or`` once a field is attached, then ``_fit``."""
            if self._privacy_field_id:
                self._value.setText(mask_or(self._raw_value, self._privacy_field_id))
            else:
                self._value.setText(self._raw_value)
            self._fit()

        def set_value(self, value: str) -> None:
            """Show ``value`` and keep it in ``_raw_value``."""
            self._raw_value = str(value)
            self._draw()

        def attach_privacy_dot(self, field_id: str) -> "PrivacyDot":
            """Give the line a ``PrivacyDot`` for ``field_id`` on ``_panel``'s dot row.

            A second call returns the dot already attached.
            """
            if self._privacy_dot is not None:
                return self._privacy_dot
            self._privacy_field_id = field_id
            dot = PrivacyDot(field_id, on_toggle=self._draw, parent=self._panel)
            self._privacy_dot = dot
            self._panel.add_dot(dot)
            self._draw()
            return dot

        def refresh_privacy_dot(self) -> None:
            """Repaint the ``PrivacyDot`` and draw ``_raw_value`` again."""
            if self._privacy_dot is not None:
                self._privacy_dot.refresh()
            self._draw()

        def resizeEvent(self, event) -> None:
            """Fit the caption and the figure to the line's new width."""
            super().resizeEvent(event)
            self._fit()

    class LineSlot(QWidget):
        """One ``StatLinesCard`` row, holding a ``StatLine`` or nothing.

        A ``QWidget`` subclass paints no style sheet ground, so the panel's own shows through.
        """

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setAccessibleName("Header line row")

    class StatLinesCard(QFrame):
        """One header panel sharing its height between ``line_rows`` rows, a ``StatLine`` in each.

        ``add_line`` fills the next row, and ``place_dot`` puts each line's dot on the row's dot height.
        """

        def __init__(self, parent=None):
            super().__init__(parent)
            self._lines: list = []
            self._dots: list = []
            self._rows: list = []
            self.setAccessibleName("Header lines panel")
            self._setup_ui()

        def _setup_ui(self) -> None:
            """Build the frame and one row per ``line_rows``, each an equal share of the height."""
            self.setFrameShape(QFrame.StyledPanel)
            self.setStyleSheet(LINES_STYLE)
            column = QVBoxLayout(self)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(0)
            for _row in range(line_rows()):
                holder = LineSlot(self)
                held = QHBoxLayout(holder)
                held.setContentsMargins(0, 0, 0, 0)
                column.addWidget(holder, 1)
                self._rows.append(holder)

        def sizeHint(self) -> "QSize":
            """``COUNTER_MIN_W`` wide, so the row shares its width as it did between cards."""
            return QSize(COUNTER_MIN_W, super().sizeHint().height())

        def add_line(self, label: str, value: str) -> "StatLine":
            """Put a ``StatLine`` for ``label`` in the next empty row and return it."""
            line = StatLine(label, value, self)
            self._rows[len(self._lines)].layout().addWidget(line)
            self._lines.append(line)
            return line

        def add_dot(self, dot: Any) -> None:
            """Hold ``dot`` on the row's dot height, right of every dot added before it."""
            self._dots.append(dot)
            self._place_dots()

        def _place_dots(self) -> None:
            """Space ``_dots`` evenly across the inner width, in the order added."""
            inner = self.width() - 2 * PANEL_FRAME_BORDER_PX
            for at, dot in enumerate(self._dots):
                share = (at + 0.5) / len(self._dots)
                place_dot(dot, self, PANEL_FRAME_BORDER_PX + inner * share)

        def resizeEvent(self, event) -> None:
            """Hold every dot on the row's dot height through ``_place_dots``."""
            super().resizeEvent(event)
            self._place_dots()
