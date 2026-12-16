"""``fold_window`` and ``stack_window`` draw two sibling tables of one kind.

GUI012 refuses this file: ``stack_window`` shows its row header, sets taller
rows and selects whole rows, where ``fold_window`` does none of these.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

COLUMNS = ("#", "Target Price", "Size", "Status")
ROW_HEIGHT_PX = 30
TALL_ROW_HEIGHT_PX = 36


def fill(table: QTableWidget, rows: list[tuple[str, ...]]) -> None:
    """Put each cell of ``rows`` into ``table``."""
    for row, cells in enumerate(rows):
        for column, text in enumerate(cells):
            table.setItem(row, column, QTableWidgetItem(text))


def fold_window(rows: list[tuple[str, ...]]) -> QWidget:
    """Draw ``rows`` as a ``QTableWidget`` under ``COLUMNS``, its row header hidden."""
    page = QWidget()
    layout = QVBoxLayout(page)
    table = QTableWidget(len(rows), len(COLUMNS))
    table.setHorizontalHeaderLabels(list(COLUMNS))
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    table.verticalHeader().setDefaultSectionSize(ROW_HEIGHT_PX)
    table.verticalHeader().hide()
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    fill(table, rows)
    layout.addWidget(table)
    return page


def stack_window(rows: list[tuple[str, ...]]) -> QWidget:
    """Draw ``rows`` as a ``QTableWidget`` at ``TALL_ROW_HEIGHT_PX``, its row header shown."""
    page = QWidget()
    layout = QVBoxLayout(page)
    table = QTableWidget(len(rows), len(COLUMNS))
    table.setHorizontalHeaderLabels(list(COLUMNS))
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    table.verticalHeader().setDefaultSectionSize(TALL_ROW_HEIGHT_PX)
    table.verticalHeader().show()
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    fill(table, rows)
    layout.addWidget(table)
    return page
