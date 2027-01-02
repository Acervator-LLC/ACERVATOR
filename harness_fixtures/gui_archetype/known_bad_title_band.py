"""A titled group whose first row sits far under its title.

GUI008 refuses this file: `GROUP_SHEET` gives the group a top margin the title
sits in and a top padding under it, so empty background fills the band between
the title and the `QLineEdit` below it.
"""

from PySide6.QtWidgets import QGroupBox, QLineEdit, QVBoxLayout, QWidget

#: The group's title.
GROUP_TITLE = "ATA-SPM"

#: A 16 px top margin the title is drawn in, and 24 px of padding under it.
GROUP_SHEET = (
    "QGroupBox { margin-top: 16px; padding-top: 24px; }"
    " QGroupBox::title { subcontrol-origin: margin; padding: 4px 12px; }"
)


def build() -> QWidget:
    """The fixture screen: one `GROUP_TITLE` group under `GROUP_SHEET`, holding one field."""
    screen = QWidget()
    screen.setAccessibleName("Title band fixture")
    column = QVBoxLayout(screen)
    group = QGroupBox(GROUP_TITLE, screen)
    group.setStyleSheet(GROUP_SHEET)
    inner = QVBoxLayout(group)
    field = QLineEdit(group)
    field.setAccessibleName("Ticker")
    field.setPlaceholderText("Ticker")
    inner.addWidget(field)
    column.addWidget(group)
    column.addStretch(1)
    return screen
