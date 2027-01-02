"""A titled group whose first row sits right under the title, which straddles the frame.

GUI008 passes this file: `GROUP_SHEET` draws the title across the frame's top
edge with no padding under it, and the group's layout adds no top margin.
"""

from PySide6.QtWidgets import QGroupBox, QLineEdit, QVBoxLayout, QWidget

#: The group's title.
GROUP_TITLE = "ATA-SPM"

#: An 8 px top margin the title's upper half sits in, and no padding under it.
GROUP_SHEET = (
    "QGroupBox { margin-top: 8px; padding-top: 0px; }"
    " QGroupBox::title { subcontrol-origin: margin; padding: 0px 12px; }"
)

#: The group layout's left, top, right and bottom margins.
INNER_MARGINS_PX = (9, 0, 9, 9)


def build() -> QWidget:
    """The fixture screen: one `GROUP_TITLE` group under `GROUP_SHEET`, holding one field."""
    screen = QWidget()
    screen.setAccessibleName("Title fit fixture")
    column = QVBoxLayout(screen)
    group = QGroupBox(GROUP_TITLE, screen)
    group.setStyleSheet(GROUP_SHEET)
    inner = QVBoxLayout(group)
    inner.setContentsMargins(*INNER_MARGINS_PX)
    field = QLineEdit(group)
    field.setAccessibleName("Ticker")
    field.setPlaceholderText("Ticker")
    inner.addWidget(field)
    column.addWidget(group)
    column.addStretch(1)
    return screen
