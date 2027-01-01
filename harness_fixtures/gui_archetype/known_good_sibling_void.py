"""A row of three buttons that share the row's whole width.

GUI008 passes this file: each `ROW_LABELS` button takes an `Expanding` share, so
the row keeps no empty background at its head, between its buttons or at its tail.
"""

from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

#: The buttons the row draws, left to right.
ROW_LABELS = ("Post Selected", "Post All", "Chart Folder")


def build() -> QWidget:
    """The fixture screen: one row of `ROW_LABELS` buttons, each taking an equal share."""
    screen = QWidget()
    screen.setAccessibleName("Shared row fixture")
    column = QVBoxLayout(screen)
    row = QHBoxLayout()
    for label in ROW_LABELS:
        button = QPushButton(label, screen)
        button.setAccessibleName(label)
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        row.addWidget(button, 1)
    column.addLayout(row)
    column.addStretch(1)
    return screen
