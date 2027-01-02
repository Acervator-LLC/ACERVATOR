"""A shared row whose wide margins and wide spacing are declared by its layout.

GUI008 passes this file: the `ROW_MARGIN_PX` margins and the `ROW_SPACING_PX` gaps
are the layout's own, and the `ROW_LABELS` buttons take the rest of the width.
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

#: The margin the row's layout declares on every side.
ROW_MARGIN_PX = 24

#: The gap the row's layout declares between two buttons.
ROW_SPACING_PX = 40


def build() -> QWidget:
    """The fixture screen: one bar whose layout declares `ROW_MARGIN_PX` and `ROW_SPACING_PX`."""
    screen = QWidget()
    screen.setAccessibleName("Declared spacing row fixture")
    column = QVBoxLayout(screen)
    bar = QWidget(screen)
    row = QHBoxLayout(bar)
    row.setContentsMargins(ROW_MARGIN_PX, ROW_MARGIN_PX, ROW_MARGIN_PX, ROW_MARGIN_PX)
    row.setSpacing(ROW_SPACING_PX)
    for label in ROW_LABELS:
        button = QPushButton(label, bar)
        button.setAccessibleName(label)
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        row.addWidget(button, 1)
    column.addWidget(bar)
    column.addStretch(1)
    return screen
