"""``fold_window`` and ``stack_window`` draw two sibling windows of one kind alike.

GUI012 passes this file: ``stack_window`` draws its records in the table
``style_like_fold`` gives, the settings ``fold_window`` writes out, and its
``CYCLE_HEALTH`` summary as labelled lines.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

FOLD_COLUMNS = ("#", "Age", "Units", "USD")
STACK_COLUMNS = ("#", "Target Price", "Size", "Status")
CYCLE_HEALTH = "Stack-Tranche Cycle Health"
ROW_HEIGHT_PX = 30


def fill(table: QTableWidget, rows: list[tuple[str, ...]]) -> None:
    """Put each cell of ``rows`` into ``table``."""
    for row, cells in enumerate(rows):
        for column, text in enumerate(cells):
            table.setItem(row, column, QTableWidgetItem(text))


def fold_window(rows: list[tuple[str, ...]]) -> QWidget:
    """Draw ``rows`` as a ``QTableWidget`` under ``FOLD_COLUMNS``, one row per record."""
    page = QWidget()
    layout = QVBoxLayout(page)
    table = QTableWidget(len(rows), len(FOLD_COLUMNS))
    table.setHorizontalHeaderLabels(list(FOLD_COLUMNS))
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    table.verticalHeader().setDefaultSectionSize(ROW_HEIGHT_PX)
    table.verticalHeader().hide()
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    fill(table, rows)
    layout.addWidget(table)
    return page


def style_like_fold(table: QTableWidget) -> None:
    """Give ``table`` the header, row height and cells ``fold_window`` gives its own."""
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    header = table.verticalHeader()
    header.setDefaultSectionSize(ROW_HEIGHT_PX)
    header.hide()
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)


def stack_window(rows: list[tuple[str, ...]], counts: list[tuple[str, str]]) -> QWidget:
    """Draw ``counts`` as labelled lines under ``CYCLE_HEALTH``, then ``rows`` as a table."""
    page = QWidget()
    layout = QVBoxLayout(page)
    summary = QGroupBox(CYCLE_HEALTH)
    form = QFormLayout(summary)
    for caption, value in counts:
        form.addRow(caption, QLabel(value))
    layout.addWidget(summary)
    table = QTableWidget(len(rows), len(STACK_COLUMNS))
    table.setHorizontalHeaderLabels(list(STACK_COLUMNS))
    style_like_fold(table)
    fill(table, rows)
    layout.addWidget(table)
    return page
