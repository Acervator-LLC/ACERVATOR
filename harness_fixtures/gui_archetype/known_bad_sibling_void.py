"""A row of three buttons drawn at their own width, with the rest of the row a stretch.

GUI008 refuses this file: `build` lays `ROW_LABELS` out in one `QHBoxLayout` and
`addStretch` leaves the row's tail as empty background.
"""

from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

#: The buttons the row draws, left to right.
ROW_LABELS = ("Post Selected", "Post All", "Chart Folder")


def build() -> QWidget:
    """The fixture screen: one row of `ROW_LABELS` buttons and a trailing stretch."""
    screen = QWidget()
    screen.setAccessibleName("Sibling void fixture")
    column = QVBoxLayout(screen)
    row = QHBoxLayout()
    for label in ROW_LABELS:
        button = QPushButton(label, screen)
        button.setAccessibleName(label)
        row.addWidget(button)
    row.addStretch(1)
    column.addLayout(row)
    column.addStretch(1)
    return screen
