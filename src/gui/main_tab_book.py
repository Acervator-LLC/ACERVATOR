# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""The Qt main tab book, whose tabs share the width up to the Live tab's vertical bar.

``MainTabBook`` is the ``QTabWidget`` ``variant_surface`` answers for the Qt build.
``HandleEdgeFollower`` reports where a splitter handle sits, so the window can hand
that point to ``MainTabBook.set_tab_edge``. ``PrivacySlot`` holds the Privacy Mode
button in the tab row's right corner.
"""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QEvent, QObject, QPoint, QSize, Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QTabBar, QTabWidget, QWidget

from .main_tabs.exchange_tab_surface import (
    PRIVACY_SLOT_TOOLTIP,
    privacy_slot_label,
    privacy_style,
)
from .main_tabs.main_window_surface import MAIN_TAB_STYLE, tab_edges, tab_widths
from .tooltips import set_description

ACCESSIBLE_NAME = "Main Tab Book"
BAR_ACCESSIBLE_NAME = "Main Window Tab Bar"
PRIVACY_SLOT_NAME = "Privacy Mode slot"
PRIVACY_BUTTON_NAME = "Privacy Mode"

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
    """The tab row's right corner; ``place`` keeps ``button`` on one window x range."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(PRIVACY_SLOT_NAME)
        self._span: Optional[tuple] = None
        self._width_px = 0
        self.button = QPushButton(privacy_slot_label(False), self)
        self.button.setAccessibleName(PRIVACY_BUTTON_NAME)
        self.button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.button.setStyleSheet(privacy_style(False))
        set_description(self.button, PRIVACY_SLOT_TOOLTIP)
        self._row = QHBoxLayout(self)
        self._row.setContentsMargins(0, 0, 0, 0)
        self._row.setSpacing(0)
        self._row.addWidget(self.button)

    def place(self, left_x: int, right_x: int, width_px: int) -> None:
        """Hold ``left_x`` to ``right_x``, in window pixels, as the span ``button`` covers, in a corner ``width_px`` wide."""
        self._span = (int(left_x), int(right_x))
        if int(width_px) != self._width_px:
            self._width_px = max(0, int(width_px))
            self.setFixedWidth(self._width_px)
            self.updateGeometry()
        self._fit()

    def sizeHint(self) -> QSize:
        """``_width_px`` wide once placed, so the tab book seats this corner flush with its right edge."""
        natural = super().sizeHint()
        return QSize(self._width_px, natural.height()) if self._width_px else natural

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
        """Set ``_row``'s side margins so ``button`` covers ``_span`` from where the corner sits."""
        if self._span is None:
            return
        left = self.mapTo(self.window(), QPoint(0, 0)).x()
        start, end = self._span
        self._row.setContentsMargins(
            max(0, start - left), 0, max(0, left + self.width() - end), 0
        )


class MainTabBook(QTabWidget):
    """The Qt main tab book: a ``QTabWidget`` over one ``MainTabBar``, with ``PrivacySlot`` in its corner."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(ACCESSIBLE_NAME)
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
        """Widen ``_privacy`` from ``_privacy_span``'s start to this book's right edge, and place it."""
        if self._privacy_span is None:
            return
        right = self.mapTo(self.window(), QPoint(self.width(), 0)).x()
        start, end = self._privacy_span
        self._privacy.place(start, end, right - start)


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
