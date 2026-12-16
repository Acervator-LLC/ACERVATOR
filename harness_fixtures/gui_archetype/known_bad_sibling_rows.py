"""``fold_window`` and ``stack_window`` draw two sibling windows of one kind.

GUI012 refuses this file: ``stack_window`` draws each record as one ``QLabel``
holding the line ``stack_lines`` joins, beside the table ``fold_window`` draws.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

COLUMNS = ("#", "Target Price", "Size", "Status")
COLUMN_JOIN = " | "
ROW_HEIGHT_PX = 30


def fold_window(rows: list[tuple[str, ...]]) -> QWidget:
    """Draw ``rows`` as a ``QTableWidget`` under ``COLUMNS``, one row per record."""
    page = QWidget()
    layout = QVBoxLayout(page)
    table = QTableWidget(len(rows), len(COLUMNS))
    table.setHorizontalHeaderLabels(list(COLUMNS))
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    table.verticalHeader().setDefaultSectionSize(ROW_HEIGHT_PX)
    table.verticalHeader().hide()
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    for row, cells in enumerate(rows):
        for column, text in enumerate(cells):
            table.setItem(row, column, QTableWidgetItem(text))
    layout.addWidget(table)
    return page


def stack_lines(rows: list[tuple[str, ...]]) -> list[str]:
    """``COLUMNS`` and each of ``rows`` as one line, its cells joined by ``COLUMN_JOIN``."""
    return [COLUMN_JOIN.join(cells) for cells in (COLUMNS, *rows)]


def stack_window(rows: list[tuple[str, ...]]) -> QWidget:
    """Draw each of ``stack_lines`` as one ``QLabel`` in a ``QVBoxLayout``."""
    page = QWidget()
    layout = QVBoxLayout(page)
    for line in stack_lines(rows):
        label = QLabel(line)
        layout.addWidget(label)
    return page
