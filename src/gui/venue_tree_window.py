"""``VenueTreeWindow`` draws the Exchanges window with Qt, one ``QTreeWidget`` in the Fold Tranche table's style.

``show_model`` draws a ``venue_tree_surface.build_view_model`` payload, ``tick`` rewrites the TRADING TIMER cells, and ``expanded`` names the open rows.
"""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .live_settings.fold_chrome import _TrancheRowBorderDelegate
from .live_settings.fold_tokens import (
    configure_tranche_row_numbers,
    fold_table_chrome_px,
    fold_table_max_height_px,
)
from .main_tabs import venue_tree_surface as surface
from .tooltips import set_description

#: The item data role each row's id rides on.
ROW_ID_ROLE = Qt.ItemDataRole.UserRole

#: The item data role each row's kind rides on.
ROW_KIND_ROLE = Qt.ItemDataRole.UserRole + 1

#: The room ``VenueTreeWindow`` keeps around its tree.
WINDOW_MARGIN_PX = 8


class TreeRowDelegate(_TrancheRowBorderDelegate):
    """``_TrancheRowBorderDelegate`` that also holds each row at ``row_height_px`` at least."""

    def __init__(self, parent: Any, row_height_px: int) -> None:
        super().__init__(parent)
        self._row_height_px = int(row_height_px)

    def sizeHint(self, option: Any, index: Any) -> QSize:
        """The cell's own size, at least ``_row_height_px`` tall."""
        size = super().sizeHint(option, index)
        return QSize(size.width(), max(size.height(), self._row_height_px))


def painted_item(text: str, style: dict, colour: Any = None) -> QTableWidgetItem:
    """One order cell holding ``text`` on ``style``'s row ground, centred, in ``colour`` or the row text."""
    item = QTableWidgetItem(str(text))
    item.setBackground(QBrush(QColor(style["row_ground"])))
    item.setForeground(QBrush(QColor(colour or style["row_text"])))
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    return item


def orders_widget(orders: dict, style: dict) -> QWidget:
    """One open row's orders as a ``QTableWidget`` in the Fold Tranche table's style, or its ``empty`` words."""
    if orders["empty"]:
        words = QLabel(orders["empty"])
        words.setStyleSheet(
            f"color: {style['empty_text']}; font-style: italic; padding: 10px;"
        )
        return words
    rows = orders["rows"]
    table = QTableWidget(len(rows), len(orders["columns"]))
    table.setAccessibleName("Executed orders")
    table.setHorizontalHeaderLabels(list(orders["columns"]))
    table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.ResizeToContents
    )
    table.horizontalHeader().setMinimumSectionSize(style["minimum_section_px"])
    table.setAlternatingRowColors(True)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setItemDelegate(_TrancheRowBorderDelegate(table))
    configure_tranche_row_numbers(table)
    table.setShowGrid(False)
    for row, cells in enumerate(rows):
        for column, text in enumerate(cells):
            table.setItem(row, column, painted_item(text, style))
    table.setFixedHeight(
        fold_table_max_height_px(
            len(rows),
            table.horizontalHeader().sizeHint().height(),
            fold_table_chrome_px(table),
        )
    )
    return table


class VenueTreeWindow(QWidget):
    """The Exchanges window drawn with Qt: ``show_model`` draws each ``venue_tree_surface`` row into one ``QTreeWidget``."""

    def __init__(
        self, on_toggle: Callable[[str, bool], Any], parent: Any = None
    ) -> None:
        super().__init__(parent, Qt.WindowType.Window)
        self._on_toggle = on_toggle
        self._items: dict = {}
        self._order: list = []
        self._orders_shown: dict = {}
        self._open: set = set()
        self._drawing = False
        self._sized = False
        self._placed = False
        self._timer_column = 0
        self.setAccessibleName(surface.ACCESSIBLE_NAME)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            WINDOW_MARGIN_PX, WINDOW_MARGIN_PX, WINDOW_MARGIN_PX, WINDOW_MARGIN_PX
        )
        self._tree = QTreeWidget(self)
        self._tree.setAccessibleName(surface.ACCESSIBLE_NAME)
        self._tree.setAlternatingRowColors(True)
        self._tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._tree.setUniformRowHeights(False)
        header = self._tree.header()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self._delegate: Any = None
        self._tree.itemExpanded.connect(self._on_expanded)
        self._tree.itemCollapsed.connect(self._on_collapsed)
        layout.addWidget(self._tree, 1)

    def expanded(self) -> set:
        """The ids of the rows open now."""
        return set(self._open)

    def set_open(self, row_ids: Any) -> None:
        """Hold ``row_ids`` as the rows open at the next ``show_model``."""
        self._open = {str(one) for one in row_ids}

    def show_model(self, model: dict) -> None:
        """Draw ``model``'s rows, rebuilt where its row ids moved and rewritten in place where they did not."""
        self._drawing = True
        try:
            self._draw(model)
        finally:
            self._drawing = False
        if not self._sized:
            self._sized = True
            self._fit(model["style"])

    def tick(self, texts: dict) -> None:
        """Write each row id's TRADING TIMER text of ``texts`` into its row."""
        for row_id, text in texts.items():
            item = self._items.get(row_id)
            if item is not None:
                item.setText(self._timer_column, str(text))

    def _draw(self, model: dict) -> None:
        """Set the title, the column captions and their mouse-overs, then lay ``model``'s rows down."""
        style = model["style"]
        columns = model["columns"]
        self.setWindowTitle(model["title"])
        self._timer_column = int(model["timer_column"])
        self._tree.setColumnCount(len(columns))
        self._tree.setHeaderLabels([column["caption"] for column in columns])
        head = self._tree.headerItem()
        for at, column in enumerate(columns):
            set_description(head, column["tooltip"], at)
            head.setTextAlignment(at, Qt.AlignmentFlag.AlignCenter)
        self._tree.header().setMinimumSectionSize(style["minimum_section_px"])
        if self._delegate is None:
            self._delegate = TreeRowDelegate(self._tree, style["row_height_px"])
            self._tree.setItemDelegate(self._delegate)
        rows = model["rows"]
        wanted = {row["id"] for row in rows}
        for row_id in reversed([one for one in self._items if one not in wanted]):
            self._drop(row_id)
        kept = [row["id"] for row in rows if row["id"] in self._items]
        if kept != [one for one in self._order if one in wanted]:
            self._tree.clear()
            self._items = {}
            self._orders_shown = {}
        self._order = [row["id"] for row in rows]
        for row in rows:
            self._lay_row(row, rows, style)
        for row in rows:
            item = self._items[row["id"]]
            if row["kind"] != surface.ORDERS_ROW:
                item.setExpanded(bool(row["expanded"]))

    def _drop(self, row_id: str) -> None:
        """Take the row ``row_id`` names out of the tree, with its orders."""
        item = self._items.pop(row_id)
        self._orders_shown.pop(row_id, None)
        parent = item.parent()
        if parent is not None:
            parent.removeChild(item)
        else:
            self._tree.takeTopLevelItem(self._tree.indexOfTopLevelItem(item))

    def _lay_row(self, row: dict, rows: list, style: dict) -> None:
        """Create ``row``'s item where it is new, at its place among its siblings in ``rows``, then write its cells or its orders."""
        item = self._items.get(row["id"])
        if item is None:
            item = QTreeWidgetItem()
            item.setData(0, ROW_ID_ROLE, row["id"])
            item.setData(0, ROW_KIND_ROLE, row["kind"])
            siblings = [one["id"] for one in rows if one["parent"] == row["parent"]]
            place = siblings.index(row["id"])
            parent = self._items.get(row["parent"])
            if parent is not None:
                parent.insertChild(min(place, parent.childCount()), item)
            else:
                count = self._tree.topLevelItemCount()
                self._tree.insertTopLevelItem(min(place, count), item)
            self._items[row["id"]] = item
        if row["kind"] == surface.ORDERS_ROW:
            self._lay_orders(item, row, style)
            return
        indicator = (
            QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator
            if row["expandable"]
            else QTreeWidgetItem.ChildIndicatorPolicy.DontShowIndicatorWhenChildless
        )
        item.setChildIndicatorPolicy(indicator)
        for at, cell in enumerate(row["cells"]):
            item.setText(at, cell["text"])
            item.setBackground(at, QBrush(QColor(style["row_ground"])))
            item.setForeground(
                at, QBrush(QColor(cell.get("colour") or style["row_text"]))
            )
            item.setTextAlignment(at, Qt.AlignmentFlag.AlignCenter)
            font = item.font(at)
            font.setBold(row["kind"] == surface.VENUE_ROW)
            item.setFont(at, font)

    def _lay_orders(self, item: QTreeWidgetItem, row: dict, style: dict) -> None:
        """Put ``row``'s orders across ``item``'s whole width, once per change of its lines."""
        shown = (
            tuple(tuple(cells) for cells in row["orders"]["rows"]),
            row["orders"]["empty"],
        )
        if self._orders_shown.get(row["id"]) == shown:
            return
        self._orders_shown[row["id"]] = shown
        item.setFirstColumnSpanned(True)
        widget = orders_widget(row["orders"], style)
        tall = (
            widget.height()
            if isinstance(widget, QTableWidget)
            else widget.sizeHint().height()
        )
        item.setSizeHint(0, QSize(0, tall))
        self._tree.setItemWidget(item, 0, widget)

    def _fit(self, style: dict) -> None:
        """Size the window to every column's widest text and the header plus ``visible_venues`` rows, within its screen's free area."""
        tree = self._tree
        open_now = {row_id: item.isExpanded() for row_id, item in self._items.items()}
        self._drawing = True
        try:
            tree.expandAll()
            widths = [
                max(tree.sizeHintForColumn(at), tree.header().sectionSizeHint(at))
                for at in range(tree.columnCount())
            ]
            for row_id, item in self._items.items():
                item.setExpanded(open_now[row_id])
        finally:
            self._drawing = False
        frame = 2 * tree.frameWidth()
        width = (
            sum(widths)
            + frame
            + tree.verticalScrollBar().sizeHint().width()
            + 2 * WINDOW_MARGIN_PX
        )
        height = (
            tree.header().sizeHint().height()
            + int(style["visible_venues"]) * int(style["row_height_px"])
            + frame
            + tree.horizontalScrollBar().sizeHint().height()
            + 2 * WINDOW_MARGIN_PX
        )
        area = self.screen().availableGeometry()
        self.resize(min(width, area.width()), min(height, area.height()))

    def showEvent(self, event: Any) -> None:
        """On the first show, move the whole frame inside the screen's free area."""
        super().showEvent(event)
        if self._placed:
            return
        self._placed = True
        self.move(
            *surface.placed_corner(
                self.frameGeometry().getRect(),
                self.screen().availableGeometry().getRect(),
            )
        )

    def _on_expanded(self, item: QTreeWidgetItem) -> None:
        """Hold ``item``'s row open and tell the owner."""
        self._toggled(item, True)

    def _on_collapsed(self, item: QTreeWidgetItem) -> None:
        """Hold ``item``'s row closed and tell the owner."""
        self._toggled(item, False)

    def _toggled(self, item: QTreeWidgetItem, opened: bool) -> None:
        """Record a press that opened or closed ``item``'s row and hand it to ``_on_toggle``."""
        if self._drawing:
            return
        row_id = str(item.data(0, ROW_ID_ROLE) or "")
        if opened:
            self._open.add(row_id)
        else:
            self._open.discard(row_id)
        self._on_toggle(row_id, opened)
