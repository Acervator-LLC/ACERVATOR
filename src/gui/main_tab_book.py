# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""The Qt main tab book, whose tabs share the width up to the Live tab's vertical bar.

``MainTabBook`` is the ``QTabWidget`` ``variant_surface`` answers for the Qt build.
``HandleEdgeFollower`` reports where a splitter handle sits, so the window can hand
that point to ``MainTabBook.set_tab_edge``.
"""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QEvent, QObject, QPoint, QSize
from PySide6.QtWidgets import QTabBar, QTabWidget, QWidget

from .main_tabs.main_window_surface import MAIN_TAB_STYLE, tab_widths

ACCESSIBLE_NAME = "Main Tab Book"
BAR_ACCESSIBLE_NAME = "Main Window Tab Bar"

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

    def tabSizeHint(self, index: int) -> QSize:
        """The tab's share of ``_span_px`` at its own height, or its label's size with no span."""
        natural = super().tabSizeHint(index)
        share = self._shares().get(index)
        return natural if share is None else QSize(share, natural.height())

    def minimumTabSizeHint(self, index: int) -> QSize:
        """The same size ``tabSizeHint`` gives, so the bar never squeezes a share."""
        return self.tabSizeHint(index)


class MainTabBook(QTabWidget):
    """The Qt main tab book: a ``QTabWidget`` over one ``MainTabBar``."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAccessibleName(ACCESSIBLE_NAME)
        self._bar = MainTabBar(self)
        self.setTabBar(self._bar)

    def set_tab_edge(self, window_x: int) -> None:
        """Stretch the tabs from the bar's left edge to ``window_x``, both in window pixels."""
        left = self._bar.mapTo(self.window(), QPoint(0, 0)).x()
        self._bar.set_span(window_x - left)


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
