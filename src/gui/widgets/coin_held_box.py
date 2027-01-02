"""``CoinHeldBox`` lists each ``refusal_line`` of one press in one warning box over the window or a tab."""

from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QMessageBox, QWidget

HELD_TITLE = "One running bot per coin"
HELD_TEXT_FORMAT = (
    "{lines}\n\nA coin runs one bot on each exchange. Stop the running bot "
    "first, or make this bot on another exchange."
)


class CoinHeldBox:
    """Adds each line to the open ``QMessageBox`` over ``parent``, or opens one, and never waits for its press."""

    def __init__(self, parent: QWidget) -> None:
        self._parent = parent
        self._box: Optional[QMessageBox] = None
        self._lines: list[str] = []

    def add(self, line: str) -> None:
        """Show ``line`` under the lines the open box lists, opening the box when none is open."""
        box = self._box
        if box is None:
            box = QMessageBox(
                QMessageBox.Icon.Warning,
                HELD_TITLE,
                "",
                QMessageBox.StandardButton.Ok,
                self._parent,
            )
            box.setAccessibleName(HELD_TITLE)
            box.finished.connect(self._closed)
            self._box = box
            self._lines = []
            box.open()
        self._lines.append(str(line))
        box.setText(HELD_TEXT_FORMAT.format(lines="\n".join(self._lines)))

    def _closed(self, _result: int) -> None:
        """Drop the closed box, so the next ``add`` opens a new one."""
        box, self._box = self._box, None
        if box is not None:
            box.deleteLater()
