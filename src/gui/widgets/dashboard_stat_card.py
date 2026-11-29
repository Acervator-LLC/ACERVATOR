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
    LINE_STACK_GAP_PX,
    LINES_STYLE,
    PANEL_FRAME_BORDER_PX,
    VALUE_FONT_MIN_PX,
    VALUE_FONT_PX,
    line_rows,
)

try:
    from PySide6.QtWidgets import (
        QBoxLayout,
        QFrame,
        QHBoxLayout,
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


def _need(label: Any, size_px: int) -> int:
    """The width ``label`` asks for at ``size_px``: its text's bounding box and its own margins."""
    margins = label.contentsMargins()
    return (
        label.boundsAt(size_px) + margins.left() + margins.right() + 2 * label.margin()
    )


def _largest(label: Any, top: int, floor: int, room: int) -> int:
    """The largest size from ``top`` down to ``floor`` whose ``_need`` fits ``room``."""
    for size_px in range(top, floor - 1, -1):
        if _need(label, size_px) <= room:
            return size_px
    return floor


#: The widest a layout lets a widget draw, which a fixed width is cleared back to.
_ANY_WIDTH = 16777215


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

    class LineSlot(QWidget):
        """One ``StatLinesCard`` row, holding a ``StatLine`` or nothing.

        Its ``Ignored`` height shares the panel equally between rows, and grows nothing.
        """

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setAccessibleName("Header line row")
            self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Ignored)
            held = QHBoxLayout(self)
            held.setContentsMargins(0, 0, 0, 0)

    class StatLine(QWidget):
        """One ``StatLinesCard`` line: the caption at the left and its figure at the right.

        ``_fit`` stacks the caption over the figure where one row cannot hold both whole.
        """

        def __init__(self, label: str, value: str, panel: Any, parent=None):
            super().__init__(parent)
            self._panel = panel
            self._privacy_dot: Optional[PrivacyDot] = None
            self._privacy_field_id: Optional[str] = None
            self._raw_value: str = str(value)
            self._stacked = False
            self.setAccessibleName(str(label))
            self._setup_ui(label, value)

        def _setup_ui(self, label: str, value: str) -> None:
            """Build the caption and the figure in one ``QBoxLayout`` that ``_fit`` turns."""
            self._box = QBoxLayout(QBoxLayout.LeftToRight, self)
            self._box.setContentsMargins(LINE_SIDE_MARGIN_PX, 0, LINE_SIDE_MARGIN_PX, 0)
            self._label = FittedLabel(
                label, LABEL_FONT_PX, LABEL_FONT_MIN_PX, weight="600"
            )
            self._label.setProperty("muted", True)
            self._label.set_skin(f"color: {ds.MAIN_CAPTION};")
            self._value = FittedLabel(value, VALUE_FONT_PX, VALUE_FONT_MIN_PX)
            self._value.setProperty("heading", True)
            self._value.set_skin(f"color: {ds.PRIMARY};")
            self._box.addWidget(self._label, 1)
            self._box.addWidget(self._value, 0)

        def _sizes(self, room: int) -> tuple:
            """The caption size, the figure size and whether the pair stacks, for ``room``.

            The figure shrinks to ``VALUE_FONT_MIN_PX`` first, then the caption to ``LABEL_FONT_MIN_PX``.
            """
            caption, figure = self._label, self._value
            whole = _need(caption, LABEL_FONT_PX)
            value_px = _largest(
                figure, VALUE_FONT_PX, VALUE_FONT_MIN_PX, room - LINE_GAP_PX - whole
            )
            figure_w = _need(figure, value_px)
            label_px = _largest(
                caption, LABEL_FONT_PX, LABEL_FONT_MIN_PX, room - LINE_GAP_PX - figure_w
            )
            if figure_w + LINE_GAP_PX + _need(caption, label_px) <= room:
                return label_px, value_px, False
            # A stacked caption draws at its floor, so it fits above a centred figure.
            return (
                LABEL_FONT_MIN_PX,
                _largest(figure, VALUE_FONT_PX, VALUE_FONT_MIN_PX, room),
                True,
            )

        def _fit(self) -> None:
            """Size the caption and the figure through ``_sizes``, then lay them side by side or stacked."""
            room = max(self.width() - 2 * LINE_SIDE_MARGIN_PX, 0)
            label_px, value_px, self._stacked = self._sizes(room)
            self._label.setSizes(label_px, label_px)
            self._value.setSizes(value_px, value_px)
            if self._stacked:
                self._stack()
            else:
                self._box.setDirection(QBoxLayout.LeftToRight)
                self._box.setSpacing(LINE_GAP_PX)
                self._box.setStretch(0, 1)
                self._box.setContentsMargins(
                    LINE_SIDE_MARGIN_PX, 0, LINE_SIDE_MARGIN_PX, 0
                )
                for label in (self._label, self._value):
                    label.setMinimumHeight(0)
                    label.setMaximumHeight(_ANY_WIDTH)
                self._label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self._value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self._value.setFixedWidth(_need(self._value, value_px))
            # The new widths take hold now, not on the next layout pass.
            self._box.activate()

        def _stack(self) -> None:
            """Centre the figure on the line's centre row, and put the caption ``LINE_STACK_GAP_PX`` above it."""
            above = self._label.sizeHint().height()
            below = self._value.sizeHint().height()
            top = max(self.height() // 2 - below // 2 - LINE_STACK_GAP_PX - above, 0)
            bottom = max(self.height() - top - above - LINE_STACK_GAP_PX - below, 0)
            self._box.setDirection(QBoxLayout.TopToBottom)
            self._box.setSpacing(LINE_STACK_GAP_PX)
            self._box.setStretch(0, 0)
            self._box.setContentsMargins(
                LINE_SIDE_MARGIN_PX, top, LINE_SIDE_MARGIN_PX, bottom
            )
            self._label.setFixedHeight(above)
            self._value.setFixedHeight(below)
            self._label.setAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
            self._value.setAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
            self._value.setMinimumWidth(0)
            self._value.setMaximumWidth(_ANY_WIDTH)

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

        def showEvent(self, event) -> None:
            """Fit again once shown, when the style sheet's fonts have taken hold."""
            super().showEvent(event)
            self._fit()

        def event(self, event) -> bool:
            """Fit again after a ``LayoutRequest``, which a label's changed font posts."""
            handled = super().event(event)
            if event.type() == event.Type.LayoutRequest:
                self._fit()
            return handled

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
            """Build the frame and one ``LineSlot`` per ``line_rows``, each an equal share of the height."""
            self.setFrameShape(QFrame.StyledPanel)
            self.setStyleSheet(LINES_STYLE)
            column = QVBoxLayout(self)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(0)
            for _row in range(line_rows()):
                holder = LineSlot(self)
                column.addWidget(holder)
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
