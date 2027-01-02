"""A titled group whose gap under the title is covered by the spacing its layout declares.

GUI008 passes this file: the group's layout declares `INNER_SPACING_PX` between its
rows, wider than the gap `GROUP_SHEET` and `INNER_MARGINS_PX` leave under the title.
"""

from PySide6.QtWidgets import QGroupBox, QLineEdit, QVBoxLayout, QWidget

#: The group's title.
GROUP_TITLE = "ATA-SPM"

#: A 24 px top margin the title is drawn in, and no padding under it.
GROUP_SHEET = (
    "QGroupBox { margin-top: 24px; padding-top: 0px; }"
    " QGroupBox::title { subcontrol-origin: margin; padding: 0px 12px; }"
)

#: The group layout's left, top, right and bottom margins.
INNER_MARGINS_PX = (9, 10, 9, 9)

#: The gap the group's layout declares between two of its rows.
INNER_SPACING_PX = 40


def build() -> QWidget:
    """The fixture screen: one `GROUP_TITLE` group whose layout declares `INNER_SPACING_PX`."""
    screen = QWidget()
    screen.setAccessibleName("Declared title gap fixture")
    column = QVBoxLayout(screen)
    group = QGroupBox(GROUP_TITLE, screen)
    group.setStyleSheet(GROUP_SHEET)
    inner = QVBoxLayout(group)
    inner.setContentsMargins(*INNER_MARGINS_PX)
    inner.setSpacing(INNER_SPACING_PX)
    for label in ("Ticker", "Sector"):
        field = QLineEdit(group)
        field.setAccessibleName(label)
        field.setPlaceholderText(label)
        inner.addWidget(field)
    column.addWidget(group)
    column.addStretch(1)
    return screen
