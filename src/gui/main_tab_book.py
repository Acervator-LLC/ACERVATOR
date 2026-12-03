# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""The Qt main tab book, whose tabs share the width up to the Live tab's vertical bar.

``MainTabBook`` is the ``QTabWidget`` ``variant_surface`` answers for the Qt build.
``HandleEdgeFollower`` reports where a splitter handle sits, so the window can hand
that point to ``MainTabBook.set_tab_edge``. ``PrivacySlot`` holds the Privacy Mode
button in the tab row's right corner, and ``ExchangeTabBook`` puts one Live layer's
exchange tabs on the main tabs' places with ``ArrowSlot`` in the last place.
"""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QEvent, QObject, QPoint, QSize, Qt
from PySide6.QtGui import QFont, QFontInfo, QFontMetrics
from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QStyle,
    QStyleOptionTab,
    QStylePainter,
    QTabBar,
    QTabWidget,
    QWidget,
)

from .main_tabs import indicator_panel_surface as ivp
from .main_tabs.bot_status_table_surface import fitted_font_px
from .main_tabs.exchange_tab_surface import (
    PRIVACY_SLOT_TOOLTIP,
    privacy_slot_label,
    privacy_style,
    spans,
)
from .main_tabs.main_window_surface import MAIN_TAB_STYLE, tab_edges, tab_widths
from .main_tabs.trading_tab_surface import (
    ARROWS_SHOWN,
    BACK_LIVE,
    CONTAINER_SPACING_PX,
    EXCHANGE_BACK_TOOLTIP,
    EXCHANGE_ON_TOOLTIP,
    FIRST_IN_VIEW,
    ON_LIVE,
    PLACE_RIGHTS,
    SLOT_EDGES,
    exchange_row,
    first_showing,
)
from .tooltips import set_description

ACCESSIBLE_NAME = "Main Tab Book"
BAR_ACCESSIBLE_NAME = "Main Window Tab Bar"
PRIVACY_SLOT_NAME = "Privacy Mode slot"
PRIVACY_BUTTON_NAME = "Privacy Mode"
EXCHANGE_BOOK_NAME = "Exchange Tab Book"
EXCHANGE_BAR_NAME = "Exchange Tab Bar"
ARROW_SLOT_NAME = "Exchange Tab Arrows"
BACK_ARROW_NAME = "Exchange Tabs Left Arrow"
ON_ARROW_NAME = "Exchange Tabs Right Arrow"

#: The exchange bar's own rule: the main tabs' padding and abutting tabs, and no left line on the first tab.
EXCHANGE_TAB_STYLE = (
    MAIN_TAB_STYLE + " QTabBar::tab:first, QTabBar::tab:only-one { border-left: none; }"
)

#: The layer tab book's frame with no left line and no left corners.
EXCHANGE_PANE_STYLE = (
    "QTabWidget::pane { border-left: none; border-top-left-radius: 0px; "
    "border-bottom-left-radius: 0px; } "
)

#: The width, in pixels, of the theme's pane line ``EXCHANGE_PANE_STYLE`` takes off the left side.
EXCHANGE_PANE_LINE_PX = 1

#: The object name ``MAIN_PANE_STYLE`` selects, so the rule reaches no tab book on a page.
MAIN_BOOK_OBJECT_NAME = "MainTabBook"

#: The main tab book's frame with no right line, so each page meets the Market Sector square's right edge.
MAIN_PANE_STYLE = (
    f"QTabWidget#{MAIN_BOOK_OBJECT_NAME}::pane {{ border-right: none; "
    "border-top-right-radius: 0px; border-bottom-right-radius: 0px; }"
)

#: The handle events that carry a new left edge.
EDGE_EVENTS = (QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.Show)


class MainTabBar(QTabBar):
    """The main tab bar; once ``set_span`` holds a width, each shown tab takes one ``tab_widths`` share."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(BAR_ACCESSIBLE_NAME)
        self._span_px = 0
        self.setExpanding(False)
        self.setStyleSheet(MAIN_TAB_STYLE)

    def span_px(self) -> int:
        """The width the shown tabs share, or 0 while each tab takes its own label's width."""
        return self._span_px

    def set_span(self, span_px: int) -> None:
        """Hold ``span_px`` for ``tabSizeHint``; ``setIconSize`` with the held size lays the tabs out again."""
        held = max(0, int(span_px))
        if held == self._span_px:
            return
        self._span_px = held
        self.setIconSize(self.iconSize())

    def _shares(self) -> dict:
        """Each shown tab's index beside its ``tab_widths`` share of ``_span_px``."""
        shown = [at for at in range(self.count()) if self.isTabVisible(at)]
        return dict(zip(shown, tab_widths(self._span_px, len(shown))))

    def edges(self) -> list:
        """The shown tabs' window x edges, ``tab_edges`` of ``_span_px``, or empty while no span is held."""
        left = self.mapTo(self.window(), QPoint(0, 0)).x()
        shown = sum(1 for at in range(self.count()) if self.isTabVisible(at))
        return tab_edges(left, self._span_px, shown)

    def tabSizeHint(self, index: int) -> QSize:
        """The tab's share of ``_span_px`` at its own height, or its label's size with no span."""
        natural = super().tabSizeHint(index)
        share = self._shares().get(index)
        return natural if share is None else QSize(share, natural.height())

    def minimumTabSizeHint(self, index: int) -> QSize:
        """The same size ``tabSizeHint`` gives, so the bar never squeezes a share."""
        return self.tabSizeHint(index)


class PrivacySlot(QWidget):
    """The tab row's right corner; ``place`` keeps ``button`` on one window x range, centred in the tab row's height."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        from .main_tabs.exchange_tab_surface import PRIVACY_SLOT_HEIGHT_PX

        super().__init__(parent)
        self.setAccessibleName(PRIVACY_SLOT_NAME)
        self._span: Optional[tuple] = None
        self._rows: Optional[tuple] = None
        self._width_px = 0
        self.button = QPushButton(privacy_slot_label(False), self)
        self.button.setAccessibleName(PRIVACY_BUTTON_NAME)
        self.button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.button.setStyleSheet(privacy_style(False))
        self.button.setFixedHeight(PRIVACY_SLOT_HEIGHT_PX)
        set_description(self.button, PRIVACY_SLOT_TOOLTIP)
        self._row = QHBoxLayout(self)
        self._row.setContentsMargins(0, 0, 0, 0)
        self._row.setSpacing(0)
        self._row.addWidget(self.button)

    def place(
        self, left_x: int, right_x: int, width_px: int, row_y: int, row_px: int
    ) -> None:
        """Hold ``left_x`` to ``right_x`` as the span ``button`` covers, in a corner ``width_px`` wide, centred in the row from ``row_y`` ``row_px`` tall, all window pixels."""
        self._span = (int(left_x), int(right_x))
        rows = (int(row_y), max(0, int(row_px)))
        if int(width_px) != self._width_px or rows != self._rows:
            self._width_px = max(0, int(width_px))
            self._rows = rows
            self.setFixedWidth(self._width_px)
            self.updateGeometry()
        self._fit()

    def sizeHint(self) -> QSize:
        """``_width_px`` wide and the tab row's height once placed, so the tab book seats this corner across the row."""
        natural = super().sizeHint()
        if not self._width_px or self._rows is None:
            return natural
        return QSize(self._width_px, max(natural.height(), self._rows[1]))

    def show_masked(self, masked: bool) -> None:
        """Draw ``privacy_slot_label`` and ``privacy_style`` for ``masked`` on ``button``."""
        self.button.setText(privacy_slot_label(masked))
        self.button.setStyleSheet(privacy_style(masked))

    def moveEvent(self, event) -> None:
        """Refit ``button`` after the tab book moves this corner."""
        super().moveEvent(event)
        self._fit()

    def resizeEvent(self, event) -> None:
        """Refit ``button`` after the tab book resizes this corner."""
        super().resizeEvent(event)
        self._fit()

    def _fit(self) -> None:
        """Set ``_row``'s margins so ``button`` covers ``_span`` and sits centred in ``_rows`` from where the corner sits."""
        if self._span is None:
            return
        at = self.mapTo(self.window(), QPoint(0, 0))
        start, end = self._span
        top = bottom = 0
        if self._rows is not None:
            row_y, row_px = self._rows
            tall = self.button.height()
            top = max(0, row_y + (row_px - tall) // 2 - at.y())
            bottom = max(0, self.height() - top - tall)
        self._row.setContentsMargins(
            max(0, start - at.x()), top, max(0, at.x() + self.width() - end), bottom
        )


class MainTabBook(QTabWidget):
    """The Qt main tab book: a ``QTabWidget`` over one ``MainTabBar``, with ``PrivacySlot`` in its corner."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(ACCESSIBLE_NAME)
        self.setObjectName(MAIN_BOOK_OBJECT_NAME)
        self.setStyleSheet(MAIN_PANE_STYLE)
        self._bar = MainTabBar(self)
        self.setTabBar(self._bar)
        self._privacy = PrivacySlot(self)
        self._privacy_span: Optional[tuple] = None
        self.setCornerWidget(self._privacy, Qt.Corner.TopRightCorner)
        self._privacy.hide()

    def set_tab_edge(self, window_x: int) -> None:
        """Stretch the tabs from the bar's left edge to ``window_x``, both in window pixels."""
        left = self._bar.mapTo(self.window(), QPoint(0, 0)).x()
        self._bar.set_span(window_x - left)

    def tab_edges(self) -> list:
        """Each shown main tab's window x edges, from ``MainTabBar.edges``."""
        return self._bar.edges()

    def set_privacy_press(self, press: Callable[[], None]) -> None:
        """Run ``press`` at each press of the Privacy Mode button."""
        self._privacy.button.clicked.connect(lambda _checked=False: press())

    def set_privacy_masked(self, masked: bool) -> None:
        """Draw the Privacy Mode button for ``masked``."""
        self._privacy.show_masked(masked)

    def privacy_label(self) -> str:
        """The words the Privacy Mode button draws now."""
        return self._privacy.button.text()

    def set_privacy_shown(self, shown: bool) -> None:
        """Show or hide the Privacy Mode button in the tab row's corner."""
        self._privacy.setVisible(bool(shown))
        self._fit_privacy()

    def set_privacy_slot(self, left_x: int, right_x: int) -> None:
        """Put the Privacy Mode button from ``left_x`` to ``right_x``, in window pixels."""
        self._privacy_span = (int(left_x), int(right_x))
        self._fit_privacy()

    def resizeEvent(self, event) -> None:
        """Refit the Privacy Mode corner to the new right edge."""
        super().resizeEvent(event)
        self._fit_privacy()

    def _fit_privacy(self) -> None:
        """Widen ``_privacy`` from ``_privacy_span``'s start to this book's right edge, and place it in the tab row's height."""
        if self._privacy_span is None:
            return
        right = self.mapTo(self.window(), QPoint(self.width(), 0)).x()
        row_y = self._bar.mapTo(self.window(), QPoint(0, 0)).y()
        start, end = self._privacy_span
        self._privacy.place(start, end, right - start, row_y, self._bar.height())


class ExchangeTabBar(QTabBar):
    """One layer's exchange tab row; once ``set_places`` holds widths, each tab in view takes one place and the rest take none."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(EXCHANGE_BAR_NAME)
        self.setExpanding(False)
        self.setUsesScrollButtons(False)
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.setStyleSheet(EXCHANGE_TAB_STYLE)
        self._widths: list = []
        self._first = 0

    def set_places(self, widths: list, first: int) -> None:
        """Hold ``widths``, the places in view, and ``first``, the shown tab on the first place; lay the tabs out again."""
        held = ([int(width) for width in widths], int(first))
        if held == (self._widths, self._first):
            return
        self._widths, self._first = held
        self.setIconSize(self.iconSize())

    def in_view(self) -> list:
        """The indices of the shown tabs that sit on a place, left to right."""
        shown = [at for at in range(self.count()) if self.isTabVisible(at)]
        return shown[self._first : self._first + len(self._widths)]

    def _place_widths(self) -> dict:
        """Each shown tab's index beside its width: its place's, or 0 out of view."""
        if not self._widths:
            return {}
        held = {at: 0 for at in range(self.count()) if self.isTabVisible(at)}
        held.update(zip(self.in_view(), self._widths))
        return held

    def tabSizeHint(self, index: int) -> QSize:
        """The tab's place at its own height, or its label's size with no places held."""
        natural = super().tabSizeHint(index)
        width = self._place_widths().get(index)
        return natural if width is None else QSize(width, natural.height())

    def minimumTabSizeHint(self, index: int) -> QSize:
        """The same size ``tabSizeHint`` gives, so the bar never squeezes a place."""
        return self.tabSizeHint(index)

    def fitted_px(self, index: int, option: QStyleOptionTab) -> Optional[int]:
        """The pixel size ``fitted_font_px`` gives the tab's words in its text room, or None where the bar's own size fits."""
        words = self.tabText(index)
        room = (
            self.style()
            .subElementRect(QStyle.SubElement.SE_TabBarTabText, option, self)
            .width()
        )
        start = QFontInfo(self.font()).pixelSize()

        def width_at(size: int) -> int:
            font = QFont(self.font())
            font.setPixelSize(size)
            return QFontMetrics(font).horizontalAdvance(words)

        if width_at(start) <= room:
            return None
        return fitted_font_px(width_at, room, start)

    def paintEvent(self, event) -> None:
        """Draw the tabs, then draw again each tab in view whose words need ``fitted_px``, and the first one in view once the row has moved."""
        super().paintEvent(event)
        shown = self.in_view()
        if not self._widths or not shown:
            return
        painter = QStylePainter(self)
        for spot, index in enumerate(shown):
            option = QStyleOptionTab()
            self.initStyleOption(option, index)
            option.text = self.tabText(index)
            fitted = self.fitted_px(index, option)
            leading = spot == 0 and self._first > 0
            if fitted is None and not leading:
                continue
            if leading:
                option.position = (
                    QStyleOptionTab.TabPosition.OnlyOneTab
                    if len(shown) == 1
                    else QStyleOptionTab.TabPosition.Beginning
                )
            painter.drawControl(QStyle.ControlElement.CE_TabBarTabShape, option)
            font = QFont(self.font())
            if fitted is not None:
                font.setPixelSize(fitted)
            painter.setFont(font)
            painter.drawControl(QStyle.ControlElement.CE_TabBarTabLabel, option)


class ArrowSlot(QWidget):
    """The exchange tab row's last place: ``back`` and ``on`` at its right end, with the TA-IVP arrows' glyphs and sheet at ``ARROW_WIDTH_PX``."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(ARROW_SLOT_NAME)
        self._size = QSize(0, 0)
        self.back = self._arrow(
            ivp.PREV_BOT_TEXT, EXCHANGE_BACK_TOOLTIP, BACK_ARROW_NAME
        )
        self.on = self._arrow(ivp.NEXT_BOT_TEXT, EXCHANGE_ON_TOOLTIP, ON_ARROW_NAME)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(CONTAINER_SPACING_PX)
        row.addStretch(1)
        row.addWidget(self.back, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(self.on, 0, Qt.AlignmentFlag.AlignVCenter)

    def _arrow(self, glyph: str, tip: str, name: str) -> QPushButton:
        """One arrow built as ``IndicatorVotingPanel._build_bot_arrow`` builds the TA-IVP's."""
        button = QPushButton(glyph, self)
        button.setAccessibleName(name)
        set_description(button, tip)
        button.setFixedSize(ivp.ARROW_WIDTH_PX, ivp.ARROW_HEIGHT_PX)
        button.setStyleSheet(ivp.ARROW_STYLE_SHEET)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.hide()
        return button

    def place(self, size: QSize, shown: bool, back_live: bool, on_live: bool) -> None:
        """Take ``size``, show both arrows while ``shown``, and grey each one its live flag leaves off."""
        if size != self._size:
            self._size = QSize(size)
            self.setFixedWidth(max(0, size.width()))
            self.updateGeometry()
        self.back.setVisible(bool(shown))
        self.on.setVisible(bool(shown))
        self.back.setEnabled(bool(back_live))
        self.on.setEnabled(bool(on_live))

    def sizeHint(self) -> QSize:
        """The place's width and the tab row's height, so the arrows centre on the row."""
        natural = super().sizeHint()
        if self._size.width() <= 0:
            return natural
        return QSize(self._size.width(), max(natural.height(), self._size.height()))


class ExchangeTabBook(QTabWidget):
    """One Live layer's ``QTabWidget``: its tabs sit on the main tabs' places from ``exchange_row``, and ``ArrowSlot`` takes the last place."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(EXCHANGE_BOOK_NAME)
        self._row_bar = ExchangeTabBar(self)
        self.setTabBar(self._row_bar)
        self._slot = ArrowSlot(self)
        self._slot.back.clicked.connect(lambda _checked=False: self.step(ivp.STEP_BACK))
        self._slot.on.clicked.connect(lambda _checked=False: self.step(ivp.STEP_ON))
        self.setCornerWidget(self._slot, Qt.Corner.TopRightCorner)
        self._edges: list = []
        self._first = 0
        self.currentChanged.connect(self._show_current)
        super().setStyleSheet(EXCHANGE_PANE_STYLE)

    def setStyleSheet(self, sheet: str) -> None:
        """Set ``sheet`` after ``EXCHANGE_PANE_STYLE``, so a caller's sheet keeps the frame's open left side."""
        super().setStyleSheet(EXCHANGE_PANE_STYLE + str(sheet or ""))

    def set_tab_edges(self, edges: list) -> None:
        """Hold ``edges``, the main tabs' window x edges, and place the row on them."""
        self._edges = list(edges or [])
        self._place()

    def step(self, by: int) -> None:
        """Move the first tab in view by ``by``; ``exchange_row`` stops it at either end."""
        self._first += int(by)
        self._place()

    def first_in_view(self) -> int:
        """The shown tab, counted from 0, on the first place."""
        return self._first

    def setTabVisible(self, index: int, visible: bool) -> None:
        """Show or hide the tab at ``index``, then place the row again."""
        super().setTabVisible(index, visible)
        self._place()

    def tabInserted(self, index: int) -> None:
        """Place the row again after a tab is added."""
        super().tabInserted(index)
        self._place()

    def tabRemoved(self, index: int) -> None:
        """Place the row again after a tab is taken off."""
        super().tabRemoved(index)
        self._place()

    def resizeEvent(self, event) -> None:
        """Place the row again at the new size."""
        super().resizeEvent(event)
        self._place()

    def moveEvent(self, event) -> None:
        """Place the row again from the new window x."""
        super().moveEvent(event)
        self._place()

    def showEvent(self, event) -> None:
        """Place the row once the book is laid out on show."""
        super().showEvent(event)
        self._place()

    def _shown(self) -> list:
        """The indices of the tabs the bar shows."""
        return [at for at in range(self.count()) if self.isTabVisible(at)]

    def _place(self) -> None:
        """Hand ``exchange_row`` of ``_edges`` to the bar, from the bar's own window x, and to ``_slot``."""
        row = exchange_row(self._edges, len(self._shown()), self._first)
        if not row:
            self._row_bar.set_places([], 0)
            self._slot.place(QSize(0, 0), False, False, False)
            return
        self._first = row[FIRST_IN_VIEW]
        left = self._row_bar.mapTo(self.window(), QPoint(0, 0)).x()
        self._row_bar.set_places(spans(row[PLACE_RIGHTS], left), self._first)
        slot_left, slot_right = row[SLOT_EDGES]
        self._slot.place(
            QSize(slot_right - slot_left, self._row_bar.sizeHint().height()),
            row[ARROWS_SHOWN],
            row[BACK_LIVE],
            row[ON_LIVE],
        )

    def _show_current(self, index: int) -> None:
        """Move the row the fewest places that bring the tab at ``index`` into view."""
        shown = self._shown()
        row = exchange_row(self._edges, len(shown), self._first)
        if not row or index not in shown:
            return
        self._first = first_showing(
            self._first, shown.index(index), len(row[PLACE_RIGHTS])
        )
        self._place()


class HandleEdgeFollower(QObject):
    """Hands ``report`` the window x of ``handle``'s left edge at each ``EDGE_EVENTS`` event while shown."""

    def __init__(self, handle: QWidget, report: Callable[[int], None]) -> None:
        super().__init__(handle)
        self._handle = handle
        self._report = report
        handle.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Report the handle's left edge after ``EDGE_EVENTS``, and let every event through."""
        if (
            watched is self._handle
            and event.type() in EDGE_EVENTS
            and self._handle.isVisible()
        ):
            self._report(self._handle.mapTo(self._handle.window(), QPoint(0, 0)).x())
        return False
