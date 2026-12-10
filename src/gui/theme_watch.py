"""``ThemeWatch`` gives each window built with no parent the sheet ``window_sheet`` answers, at its ``QEvent.Polish``.

``watch_windows`` installs one ``ThemeWatch`` on the application, and
``MainWindow._switch_theme`` calls it after painting a theme on the windows.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QApplication, QWidget

from .theme_engine import window_sheet

POLISH = QEvent.Type.Polish

_installed: list = []


class ThemeWatch(QObject):
    """An application event filter that sets ``window_sheet`` on each parentless window at ``POLISH``."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Return False after a parentless ``watched`` window at ``POLISH`` takes ``window_sheet``."""
        if event.type() != POLISH or not isinstance(watched, QWidget):
            return False
        if watched.parentWidget() is not None or not watched.isWindow():
            return False
        app = QApplication.instance()
        held = app.styleSheet() if isinstance(app, QApplication) else ""
        own = watched.styleSheet()
        wanted = window_sheet(own, held)
        if wanted != own:
            watched.setStyleSheet(wanted)
        return False


def watch_windows(app: QApplication) -> ThemeWatch:
    """Install one ``ThemeWatch`` on ``app`` and return it; later calls return the one ``_installed`` holds."""
    if not _installed:
        watch = ThemeWatch(app)
        app.installEventFilter(watch)
        _installed.append(watch)
    return _installed[0]
