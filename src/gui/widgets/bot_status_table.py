"""Scrumming-bot dashboard table, its column specification and its header."""

from __future__ import annotations

import logging

from ...core.privacy_mask_registry import mask_or

from .. import design_system as ds
from ..main_tabs.bot_status_table_surface import (
    BOT_ID_COLUMN,
    BROWSER_NEW_WINDOW,
    BUTTON_HEIGHT_PX,
    COLUMN_LABELS,
    COLUMN_TOOLTIPS,
    DETAIL_STYLE,
    DETAIL_TIP,
    FIRE_GLOWS,
    FIRE_LABELS,
    FIRE_MASK_FIELD,
    FIRE_PATH_INACTIVE,
    FIRE_PATH_NOT_SCRUMMING,
    FIRE_STYLES,
    FIRE_TIP_INACTIVE_FORMAT,
    FIRE_TIP_NOT_SCRUMMING,
    FIXED_WIDTHS,
    GLOW_BLUR_RADIUS,
    GLOW_OFFSET,
    HEADER_CELL_GAP_PX,
    HEADER_CELL_PAD_PX,
    HEADER_DOT_ROW_PX,
    HEADER_LABEL_FONT_PX,
    HEADER_LABEL_MIN_FONT_PX,
    HEADER_LABEL_SIZE_FORMAT,
    HEADER_LABEL_SKIN,
    HEADER_LABEL_WRAP,
    HEADER_SORT_MARK_BOX_PX,
    HEADER_SORT_MARK_STYLE,
    LINK_FIELD_BY_COLUMN,
    LOGO_SIZE_PX,
    LOGO_TIP_FORMAT,
    NO_LOGO_TIP_FORMAT,
    NO_SELECTION_BOT_ID,
    NO_SELECTION_ROW,
    NO_SORT_COLUMN,
    ROW_HEIGHT_PX,
    SORTABLE_COLUMNS,
    TOOLTIP_LINE_GAP,
    SortLookups,
    armed_fire,
    held_tooltip,
    icon_asset_of,
    kept_logo_path,
    lot_units_of,
    manual_fire_dispute,
    mode_tooltip,
    opening_address,
    organisation_address,
    organisation_tooltip,
    order_statuses,
    selection_after_press,
    shown_state,
    selection_after_view_moved,
    sort_direction,
    sort_mark,
    sort_tooltip,
    target_value,
)
from ..table_cells import (
    _ammo_price_pool,
    _compose_ammo_cell,
    _compose_position_value_cell,
    _compose_table_target_denom_cell,
    _fresh_display_price,
)

logger = logging.getLogger("acervator.gui")

#: Qt dynamic property carrying the Fire button's ``FIRE_PATHS`` entry, so the
#: path this row chose is readable off the button the operator presses.
FIRE_PATH_PROPERTY = "fire_path"


def _qt_lookups() -> SortLookups:
    """The ``SortLookups`` the window's own cell composers answer.

    ``_fresh_display_price`` prices one row and
    ``_compose_table_target_denom_cell`` answers what a denom cell draws.
    """

    def price(status) -> tuple:
        stats = status.get("stats", {}) or {}
        return _fresh_display_price(
            _ammo_price_pool(),
            str(status.get("exchange", "") or ""),
            str(status.get("symbol", "") or ""),
            float(stats.get("current_price", 0.0) or 0.0),
        )

    def denom_text(quote: str, base: str, exchange_id: str, target: float) -> str:
        return _compose_table_target_denom_cell(quote, base, exchange_id, target)[0]

    return SortLookups(price, denom_text)


try:
    from PySide6.QtWidgets import (
        QHeaderView,
        QLabel,
        QPushButton,
        QStyle,
        QStyledItemDelegate,
        QStyleOptionViewItem,
        QTableWidget,
        QTableWidgetItem,
        QVBoxLayout,
        QWidget,
    )
    from PySide6.QtCore import (
        QModelIndex,
        QPersistentModelIndex,
        QRect,
        QSignalBlocker,
        QSize,
        Qt,
    )
    from PySide6.QtGui import (
        QColor,
        QFont,
        QFontInfo,
        QFontMetrics,
        QFontMetricsF,
        QIcon,
    )

    from . import ColumnSpec, ColumnarTableWidget
    from .bot_selection import _reanchor_bot_selection, _select_row_for_bot
    from .privacy_dot import PrivacyDot
    from ..main_tabs import bot_status_table_surface as scrum_surface
    from ..tooltips import set_description

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    def figure_width(font: QFont, words: str, size: int) -> float:
        """The width ``words`` draws at in ``font`` set to ``size`` pixels."""
        sized = QFont(font)
        sized.setPixelSize(size)
        return QFontMetricsF(sized).horizontalAdvance(words)

    def fit_figures(table: QTableWidget, columns: tuple) -> None:
        """Give each item in ``columns`` of ``table`` the size ``fitted_font_px`` finds for its column's width."""
        side = max(
            table.style().pixelMetric(
                QStyle.PixelMetric.PM_FocusFrameHMargin, None, table
            )
            + 1,
            scrum_surface.CELL_TEXT_PAD_PX,
        )
        base = QFont(table.font())
        start = QFontInfo(base).pixelSize()
        for column in columns:
            room = table.columnWidth(column) - 2 * side
            for row in range(table.rowCount()):
                item = table.item(row, column)
                if item is None:
                    continue
                words = item.text()
                font = QFont(base)
                font.setPixelSize(
                    scrum_surface.fitted_font_px(
                        lambda size, words=words: figure_width(base, words, size),
                        room,
                        start,
                    )
                )
                item.setFont(font)

    class CentredMarkDelegate(QStyledItemDelegate):
        """Centres a cell's decoration by setting ``decorationPosition`` to ``Top``."""

        def initStyleOption(self, option, index) -> None:  # noqa: N802
            """Take the base option, then stack the decoration over the cell's text."""
            super().initStyleOption(option, index)
            option.decorationPosition = QStyleOptionViewItem.Top

    class GridLineButtonDelegate(QStyledItemDelegate):
        """Seats each ``indexWidget`` over its cell and the cell's right grid line.

        Beside a cell with no ``indexWidget``, it covers the left grid line too.
        """

        def updateEditorGeometry(
            self,
            editor: QWidget,
            option: QStyleOptionViewItem,
            index: QModelIndex | QPersistentModelIndex,
        ) -> None:
            """Give ``editor`` the cell's ``option.rect``, widened onto the grid lines.

            ``editor`` keeps its own height.
            """
            view = self.parent()
            grid = 1 if view.showGrid() else 0
            left = index.sibling(index.row(), index.column() - 1)
            beside_widget = left.isValid() and view.indexWidget(left) is not None
            reach_left = 0 if beside_widget else grid
            rect = option.rect
            editor.setGeometry(
                QRect(
                    rect.x() - reach_left,
                    rect.y(),
                    rect.width() + reach_left + grid,
                    editor.height(),
                )
            )

    class ColumnHeaderCell(QWidget):
        """One column's label, wrapped as ``HEADER_LABEL_WRAP`` says, over the privacy dot that masks it.

        ``fit`` re-sizes the label to a width and answers the height that
        width needs, and a press anywhere but on the dot calls ``on_sort``.
        """

        def __init__(
            self,
            label: str,
            field_id: str,
            on_toggle=None,
            on_sort=None,
            column: int = NO_SORT_COLUMN,
            *,
            sortable: bool = False,
            parent=None,
        ):
            super().__init__(parent)
            self.setAccessibleName(label)
            self._label_text = label
            self._font_px: int = HEADER_LABEL_FONT_PX
            self._on_sort = on_sort
            self._column = column
            self._pressed = False
            if sortable:
                self.setCursor(Qt.PointingHandCursor)
            box = QVBoxLayout(self)
            box.setContentsMargins(
                HEADER_CELL_PAD_PX,
                HEADER_CELL_PAD_PX,
                HEADER_CELL_PAD_PX,
                HEADER_CELL_PAD_PX,
            )
            box.setSpacing(HEADER_CELL_GAP_PX)
            self._label = QLabel(label, self)
            self._label.setWordWrap(HEADER_LABEL_WRAP)
            self._label.setAlignment(Qt.AlignHCenter | Qt.AlignBottom)
            self._label.setStyleSheet(self._skin())
            self._label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            box.addWidget(self._label, 1)
            self.dot = None
            if field_id:
                self.dot = PrivacyDot(field_id, on_toggle=on_toggle, parent=self)
                self.dot.setFixedHeight(HEADER_DOT_ROW_PX)
                box.addWidget(self.dot, 0, Qt.AlignHCenter)
            else:
                # A column the privacy register does not carry leaves the
                # dot's row empty, so every label sits on the same line.
                box.addSpacing(HEADER_DOT_ROW_PX)
            # The mark is outside the layout, so neither the wrap nor the
            # dot's centring moves when it appears.
            self.mark = QLabel("", self)
            self.mark.setStyleSheet(HEADER_SORT_MARK_STYLE)
            self.mark.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self.mark.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.mark.raise_()

        def set_sort_mark(self, text: str) -> None:
            """Draw one column's own sort arrow, or nothing when it is unsorted."""
            self.mark.setText(text)
            self.mark.setVisible(bool(text))

        def sort_mark_text(self) -> str:
            """The arrow this column's header is drawing now."""
            return self.mark.text()

        def resizeEvent(self, event):  # noqa: N802
            """Keep the sort mark on the privacy dot's row, at the cell's right edge."""
            super().resizeEvent(event)
            self._place_mark()

        def _place_mark(self) -> None:
            """Give the mark the dot's row, right of the dot, inside the cell."""
            top, height = self._dot_row()
            left = max(self._dot_right(), self.width() - HEADER_SORT_MARK_BOX_PX)
            self.mark.setGeometry(left, top, max(0, self.width() - left), height)

        def _dot_row(self) -> tuple:
            """The top and the height of the row this cell's privacy dot sits on."""
            if self.dot is not None:
                box = self.dot.geometry()
                return box.y(), box.height()
            height = min(HEADER_DOT_ROW_PX, self.height())
            return max(0, self.height() - HEADER_CELL_PAD_PX - height), height

        def _dot_right(self) -> int:
            """The x this cell's privacy dot ends at, or 0 when it carries none."""
            return 0 if self.dot is None else self.dot.geometry().x() + self.dot.width()

        def mousePressEvent(self, event):  # noqa: N802
            """Take the press, so the release arrives at this same cell."""
            self._pressed = True
            event.accept()

        def mouseReleaseEvent(self, event):  # noqa: N802
            """Sort this column when the press and the release are both on it.

            The dot is its own button and consumes its own press, so a
            press that reaches here is a press on the label.
            """
            was_pressed = self._pressed
            self._pressed = False
            event.accept()
            if not was_pressed or not callable(self._on_sort):
                return
            if not self.rect().contains(event.position().toPoint()):
                return
            self._on_sort(self._column)

        def label_text(self) -> str:
            """The whole label this column draws, wrapped or not."""
            return self._label_text

        def font_px(self) -> int:
            """The size this column's label is drawing at now."""
            return self._font_px

        def drawn_lines(self, width: int) -> int:
            """How many lines the label takes at one column width."""
            metrics = QFontMetrics(self._font())
            return max(1, round(self._text_height(width) / metrics.lineSpacing()))

        def fit(self, width: int) -> int:
            """Size the label to ``width`` and answer the height it needs.

            The label steps down to ``HEADER_LABEL_MIN_FONT_PX`` when its
            longest word does not fit ``width`` at ``HEADER_LABEL_FONT_PX``.
            """
            inner = max(1, width - 2 * HEADER_CELL_PAD_PX)
            chosen = self._size_that_fits(inner)
            if chosen != self._font_px:
                self._font_px = chosen
                self._label.setStyleSheet(self._skin())
            return (
                self._text_height(width)
                + HEADER_CELL_GAP_PX
                + HEADER_DOT_ROW_PX
                + 2 * HEADER_CELL_PAD_PX
            )

        def _skin(self) -> str:
            return HEADER_LABEL_SKIN + HEADER_LABEL_SIZE_FORMAT.format(px=self._font_px)

        def _font(self) -> QFont:
            font = QFont(self._label.font())
            font.setPixelSize(self._font_px)
            return font

        def _size_that_fits(self, inner: int) -> int:
            for size in (HEADER_LABEL_FONT_PX, HEADER_LABEL_MIN_FONT_PX):
                font = QFont(self._label.font())
                font.setPixelSize(size)
                if self._longest_word_width(font) <= inner:
                    return size
            return HEADER_LABEL_MIN_FONT_PX

        def _longest_word_width(self, font: QFont) -> int:
            metrics = QFontMetrics(font)
            words = self._label_text.split() or [self._label_text]
            return max(metrics.horizontalAdvance(word) for word in words)

        def _text_height(self, width: int) -> int:
            inner = max(1, width - 2 * HEADER_CELL_PAD_PX)
            metrics = QFontMetrics(self._font())
            return metrics.boundingRect(
                0, 0, inner, 0, Qt.TextWordWrap | Qt.AlignHCenter, self._label_text
            ).height()

    class WrappedColumnHeader(QHeaderView):
        """A header that draws each column's label as a wrapped widget.

        ``build`` takes one cell a column, and every re-layout gives every
        cell the height the tallest label needs, so the header is one height
        across all columns.
        """

        def __init__(self, parent=None):
            super().__init__(Qt.Horizontal, parent)
            self._cells: list = []
            # Each cell handles its own press, so the section itself is not
            # a control and cannot fire a second time for the same click.
            self.setSectionsClickable(False)
            self.setSectionsMovable(False)
            self.sectionResized.connect(self._place)
            self.geometriesChanged.connect(self._place)

        def build(self, cells: list) -> None:
            """Hold one ``ColumnHeaderCell`` a column and lay them out."""
            for cell in self._cells:
                cell.setParent(None)
                cell.deleteLater()
            self._cells = list(cells)
            for cell in self._cells:
                cell.setParent(self)
                cell.show()
            self._place()

        def cells(self) -> list:
            """Every column's header cell, in column order."""
            return list(self._cells)

        def resizeEvent(self, event):  # noqa: N802
            """Re-fit every label whenever the header's own width changes."""
            super().resizeEvent(event)
            self._place()

        def _place(self, *_args) -> None:
            if not self._cells:
                return
            widths = [self.sectionSize(at) for at in range(len(self._cells))]
            tallest = max(cell.fit(width) for cell, width in zip(self._cells, widths))
            if self.height() != tallest:
                self.setFixedHeight(tallest)
            for at, cell in enumerate(self._cells):
                cell.setGeometry(
                    self.sectionViewportPosition(at), 0, widths[at], tallest
                )

    #: The labels, tooltips and widths the surface publishes, so the window and
    #: the renderer cannot drift apart on any of the three.
    SCRUMMING_COLUMNS = ColumnSpec(
        labels=COLUMN_LABELS,
        tooltips=dict(COLUMN_TOOLTIPS),
        fixed_widths=dict(FIXED_WIDTHS),
    )

    class BotStatusTable(ColumnarTableWidget):
        COLUMN_SPEC = SCRUMMING_COLUMNS
        COLUMNS = SCRUMMING_COLUMNS.labels
        COLUMN_TOOLTIPS = SCRUMMING_COLUMNS.tooltips

        STATE_COLORS = {
            "running": QColor(ds.SUCCESS),
            "idle": QColor(ds.CARD_METRIC_LABEL),
            "paused": QColor(ds.WARNING),
            "error": QColor(ds.ERROR),
            "cooldown": QColor(ds.WARNING_STRONG),
            "stopped": QColor(ds.TEXT_MUTED),
            "starting": QColor(ds.STATE_STARTING),
            "held": QColor(ds.ERROR),
        }

        PRIVACY_FIELD_BY_COL = {
            0: "bot_table.bot_id",
            1: "bot_table.symbol",
            2: "bot_table.ammo",  # position value reuses the ammo mask
            3: "bot_table.trades",
            4: "bot_table.target",
            5: "bot_table.target",  # target_btc reuses target mask
            6: "bot_table.target",  # target_eth reuses target mask
            7: "bot_table.ammo",
            8: "bot_table.fire",
        }

        def __init__(self, on_bot_clicked=None, on_fire_clicked=None, parent=None):
            super().__init__(parent=parent)
            self._on_bot_clicked = on_bot_clicked
            self._on_fire_clicked = on_fire_clicked
            self._bot_ids = []
            self._sort_column = NO_SORT_COLUMN
            self._sort_descending = False
            # One QIcon per kept logo file, so a rewrite reads no file twice.
            self._logo_icons: dict = {}

            # Last payload seen, so a dot toggle repopulates
            # without refetching from the bot manager.
            self._last_statuses: list = []

            # The first column draws a LOGO_SIZE_PX mark, so every row takes
            # ROW_HEIGHT_PX rather than the style's own section size.
            self.setIconSize(QSize(LOGO_SIZE_PX, LOGO_SIZE_PX))
            self.verticalHeader().setDefaultSectionSize(ROW_HEIGHT_PX)

            # Held on self: setItemDelegateForColumn does not take ownership.
            self._mark_delegate = CentredMarkDelegate(self)
            self.setItemDelegateForColumn(BOT_ID_COLUMN, self._mark_delegate)
            self._button_cells = seat_buttons_on_grid(
                self, scrum_surface.BUTTON_COLUMNS
            )

            # Qt scrolls to its current item while autoScroll is on, which
            # takes the scroll bar away from the operator.
            self.setAutoScroll(False)
            self.verticalScrollBar().valueChanged.connect(
                lambda _value: self.release_selection_off_view()
            )

            # Symbol cell (col 1) is a hyperlink to the pair's chart on
            # the bot's exchange.
            self.cellClicked.connect(self._on_cell_clicked)

            self._build_header()

        def mousePressEvent(self, event):  # noqa: N802
            """Apply the press, then settle the selection the panel follows.

            Qt moves the highlight itself, so a press on the row already
            shown leaves it where it was; ``selection_after_press`` reads
            that as the second press and clears the selection.
            """
            shown = self.get_selected_bot_id()
            super().mousePressEvent(event)
            pressed = self.get_selected_bot_id()
            if not selection_after_press(pressed, shown):
                self.clear_bot_selection()

        def clear_bot_selection(self) -> str:
            """Take the highlight off every row and answer the bot then held."""
            self.clearSelection()
            self.setCurrentCell(-1, -1)
            return self.get_selected_bot_id()

        def visible_row_band(self) -> tuple[int, int]:
            """The first and last row the viewport draws, in row indexes."""
            last = self.rowAt(self.viewport().height() - 1)
            if last < 0:
                last = self.rowCount() - 1
            return self.rowAt(0), last

        def release_selection_off_view(self) -> str:
            """Drop the highlight when its row is outside the drawn band.

            ``QSignalBlocker`` keeps the drop off ``itemSelectionChanged``, so
            the Voting Panel keeps the bot it is drawing.
            """
            if not self.selectedItems():
                return NO_SELECTION_BOT_ID
            first, last = self.visible_row_band()
            kept = selection_after_view_moved(self.currentRow(), first, last)
            if kept != NO_SELECTION_ROW:
                return self.get_selected_bot_id()
            with QSignalBlocker(self):
                self.clearSelection()
                self.setCurrentCell(-1, -1)
            return NO_SELECTION_BOT_ID

        def highlight_bot(self, bot_id: str) -> str:
            """Put the highlight on the bot the Voting Panel draws.

            The window calls this when the panel's dropdown or an arrow
            moved the selection, so the move emits nothing back.
            """
            wanted = str(bot_id or "")
            with QSignalBlocker(self):
                if wanted:
                    _select_row_for_bot(self, wanted, self._bot_ids)
                else:
                    self.clearSelection()
                    self.setCurrentCell(-1, -1)
            return self.release_selection_off_view()

        def _build_header(self) -> None:
            """Put one ``ColumnHeaderCell`` label, over its own dot, on every column.

            The header item keeps the tooltip and gives up its text, so the
            section paints its ground and the cell paints the label.
            """
            cells = [
                ColumnHeaderCell(
                    label,
                    self.PRIVACY_FIELD_BY_COL.get(col, ""),
                    on_toggle=self._on_privacy_toggled,
                    on_sort=self._on_header_sorted,
                    column=col,
                    sortable=col in SORTABLE_COLUMNS,
                )
                for col, label in enumerate(self.COLUMNS)
            ]
            tips = [self._header_tooltip(col) for col in range(len(self.COLUMNS))]
            header = install_wrapped_header(self, cells, tips)
            self._header = header
            header.sectionResized.connect(self._fit_resized_column)
            self._refresh_sort_marks()

        def _fit_resized_column(self, column: int, _old: int, _new: int) -> None:
            """Run ``fit_figures`` on ``column`` when it is one of ``FIT_COLUMNS``."""
            if column in scrum_surface.FIT_COLUMNS:
                fit_figures(self, (column,))

        def header_cells(self) -> list:
            """Every column's header cell, in column order."""
            return self._header.cells()

        def _header_tooltip(self, column: int) -> str:
            """One column's tooltip, with the line about pressing to sort."""
            direction = sort_direction(column, self._sort_column, self._sort_descending)
            base = self.COLUMN_TOOLTIPS.get(column, "")
            return (base + sort_tooltip(column, direction)).strip()

        def _refresh_sort_marks(self) -> None:
            """Draw the arrow on the sorted column and clear every other one."""
            for col, cell in enumerate(self._header.cells()):
                direction = sort_direction(
                    col, self._sort_column, self._sort_descending
                )
                cell.set_sort_mark(sort_mark(direction))
                item = self.horizontalHeaderItem(col)
                if item is not None:
                    set_description(item, self._header_tooltip(col))

        def sort_state(self) -> tuple:
            """Which column this table is ordered by, and which way."""
            return self._sort_column, self._sort_descending

        def _on_header_sorted(self, column: int) -> None:
            """Order the rows by one column, reversing when it is already the one.

            A column outside ``SORTABLE_COLUMNS`` changes nothing.
            """
            if column not in SORTABLE_COLUMNS:
                return
            if column == self._sort_column:
                self._sort_descending = not self._sort_descending
            else:
                self._sort_column = column
                self._sort_descending = False
            self._refresh_sort_marks()
            if self._last_statuses:
                self.update_bots(self._last_statuses)

        def refresh_privacy_dots(self) -> None:
            """Re-read the privacy register into every column's own dot.

            Three of the nine dots share a field with another column, so
            one press repaints all of them.
            """
            for cell in self._header.cells():
                if cell.dot is not None:
                    cell.dot.refresh()

        def _on_privacy_toggled(self) -> None:
            """Repaint every dot and every cell after one dot was pressed.

            ``PrivacyDot`` writes the register itself, so this repaints the
            rows from the payload the table is already holding.
            """
            self.refresh_privacy_dots()
            if self._last_statuses:
                self.update_bots(self._last_statuses)

        def _sort_lookups(self) -> SortLookups:
            """The two readings ``order_statuses`` orders this table's rows by."""
            return _qt_lookups()

        def _display_price(self, status: dict, stats: dict) -> tuple:
            """One row's drawn price and its age, read from the price pool."""
            return _fresh_display_price(
                _ammo_price_pool(),
                str(status.get("exchange", "") or ""),
                str(status.get("symbol", "") or ""),
                float(stats.get("current_price", 0.0)),
            )

        def _denom_cell(
            self, quote: str, base_asset: str, exchange_id: str, target_val: float
        ) -> tuple:
            """One Target-BTC or Target-ETH cell: its text and its colour."""
            return _compose_table_target_denom_cell(
                quote, base_asset, exchange_id, target_val
            )

        def update_bots(self, bot_statuses: list[dict]) -> None:
            """Rewrite every row from one list of bot statuses.

            The order is recomputed on every rewrite, so a column whose
            figures keep moving keeps the order the last press asked for.
            """
            # Kept so a header-dot toggle re-renders without refetching.
            self._last_statuses = list(bot_statuses)
            bot_statuses = order_statuses(
                self._last_statuses,
                self._sort_column,
                self._sort_descending,
                self._sort_lookups(),
            )
            # Read before setRowCount: a row index cannot name its bot afterwards.
            _selected_before = self.get_selected_bot_id()
            self.setRowCount(len(bot_statuses))
            self._bot_ids = []
            for row, status in enumerate(bot_statuses):
                bid = status.get("bot_id", "")
                self._bot_ids.append(bid)
                mode = status.get("mode", "")
                # ExchangeTab pre-filters by mode, so a non-scrumming status is a routing fault.
                if mode != "scrumming":
                    import logging as _l

                    _l.getLogger(__name__).warning(
                        "BotStatusTable.update_bots received non-scrumming "
                        "status (mode=%r bot=%r) — should have been routed "
                        "to ExtractorBotTable. Skipping row.",
                        mode,
                        bid[:8] if bid else "?",
                    )
                    self._clear_row(row)
                    continue
                try:
                    self._write_row(row, status)
                except Exception as _row_exc:
                    # One bad field stops one row; every other bot still paints.
                    logger.warning(
                        "BotStatusTable row %d refused for bot %r: %s: %s",
                        row,
                        bid[:8] if bid else "?",
                        type(_row_exc).__name__,
                        _row_exc,
                    )
                    self._clear_row(row)
            fit_figures(self, scrum_surface.FIT_COLUMNS)
            # The highlight follows the bot, not the row.
            _reanchor_bot_selection(self, _selected_before, self._bot_ids)
            # A sort or a rewrite can put that bot on a row the viewport
            # no longer draws, and then the highlight goes rather than the
            # scroll position.
            self.release_selection_off_view()

        def _clear_row(self, row: int) -> None:
            """Empty one row's cells and take its two buttons off it."""
            for col in range(self.columnCount()):
                self.setItem(row, col, None)
                if self.cellWidget(row, col) is not None:
                    self.removeCellWidget(row, col)

        def _logo_icon(self, path: str):
            """``path``'s own icon, held in ``_logo_icons`` after one read, None for a file holding no image.

            The file is handed to ``QIcon`` whole rather than as one pixmap
            scaled to ``LOGO_SIZE_PX``, so an icon file carrying several sizes
            draws the size nearest that figure and a mark smaller than it draws
            at its own size rather than enlarged.
            """
            held = self._logo_icons.get(path)
            if held is not None:
                return held
            icon = QIcon(path)
            found = icon if icon.availableSizes() else None
            self._logo_icons[path] = found
            return found

        def _draw_logo(self, item, symbol: str, shown: str) -> None:
            """Put ``symbol``'s kept logo and organisation address on ``item``.

            ``shown`` stays as the cell's text where no logo is kept. The
            address goes on ``UserRole`` for ``_on_cell_clicked``, and the
            tooltip names where a click goes or says the mark is not a link.
            """
            asset = icon_asset_of(symbol)
            if not asset or shown != asset:
                return
            link = organisation_address(symbol)
            if link:
                from PySide6.QtCore import Qt as _Qt

                item.setData(_Qt.UserRole, link)
            mark_tip = organisation_tooltip(asset, link)
            path = kept_logo_path(symbol)
            icon = self._logo_icon(path) if path else None
            if icon is None:
                set_description(
                    item,
                    NO_LOGO_TIP_FORMAT.format(asset=asset)
                    + TOOLTIP_LINE_GAP
                    + mark_tip,
                )
                return
            item.setIcon(icon)
            item.setText("")
            set_description(
                item, LOGO_TIP_FORMAT.format(asset=asset) + TOOLTIP_LINE_GAP + mark_tip
            )

        def _apply_fire_glow(self, fire_btn, color_hex: str, bid: str) -> None:
            """Put a ``GLOW_BLUR_RADIUS`` glow of ``color_hex`` on ``fire_btn`` and register it with the window."""
            try:
                from PySide6.QtWidgets import QGraphicsDropShadowEffect

                glow = QGraphicsDropShadowEffect(fire_btn)
                glow.setColor(QColor(color_hex))
                glow.setBlurRadius(GLOW_BLUR_RADIUS)
                glow.setOffset(*GLOW_OFFSET)
                fire_btn.setGraphicsEffect(glow)
                try:
                    _root = self.window()
                    if hasattr(_root, "_register_fire_glow"):
                        _root._register_fire_glow(glow)
                except Exception as _glow_reg_exc:
                    logger.debug(
                        "Fire glow for bot %r was applied but not "
                        "registered (%s: %s); it draws and never "
                        "pulses",
                        bid[:8] if bid else "?",
                        type(_glow_reg_exc).__name__,
                        _glow_reg_exc,
                    )
            except Exception as _glow_exc:
                logger.debug(
                    "Fire glow for bot %r could not be applied "
                    "(%s: %s); the button draws flat",
                    bid[:8] if bid else "?",
                    type(_glow_exc).__name__,
                    _glow_exc,
                )

        def _write_row(self, row: int, status: dict) -> None:
            """Write one bot's eight cells, its Fire button and its Detail button."""
            stats = status.get("stats", {})
            bid = status.get("bot_id", "")
            state = status.get("state", "")
            mode = status.get("mode", "")
            target_val = target_value(status)
            stats_pv = float(stats.get("position_value", 0.0))
            holdings = float(status.get("current_holdings", 0.0))
            # Display only; the trading path still reads stats.current_price.
            cur_price, _price_age = self._display_price(status, stats)
            # quote_to_usd is 1.0 for USD-quoted pairs.
            qrate = float(status.get("quote_to_usd", 1.0) or 1.0)
            _position = _compose_position_value_cell(
                holdings,
                cur_price,
                qrate,
                price_age_s=_price_age,
                venue_units=status.get("audited_venue_units"),
            )
            _ammo = _compose_ammo_cell(
                stats_pv,
                holdings,
                cur_price,
                qrate,
                target_val,
                price_age_s=_price_age,
                venue_units=status.get("audited_venue_units"),
                venue_refusal=status.get("venue_units_refusal"),
                lot_units=lot_units_of(status),
            )
            ammo_color = QColor(_ammo["color"])
            ammo_tip = _ammo["tip"]
            ammo_text = _ammo["text"]
            # The button reads the distance this row's own Ammo cell drew.
            fire_dispute = manual_fire_dispute(
                _ammo, status, target_val, cur_price, qrate
            )

            # Colour encodes direction, so the magnitudes print unsigned.
            def _mag(v: float) -> str:
                return f"${abs(v):,.4f}"

            target_text = _mag(target_val) if target_val > 0 else "---"
            # Blank for self-reference, or when the pair is not listed on this exchange.
            symbol = status.get("symbol", "") or ""
            base_asset = symbol.split("/")[0].upper() if "/" in symbol else ""
            exchange_id = status.get("exchange", "") or ""
            target_btc_text, target_btc_color = self._denom_cell(
                "BTC", base_asset, exchange_id, target_val
            )
            target_eth_text, target_eth_color = self._denom_cell(
                "ETH", base_asset, exchange_id, target_val
            )
            from ...exchange.history_store import stats_figure

            logo_asset = icon_asset_of(symbol)
            items = [
                mask_or(logo_asset, "bot_table.bot_id"),
                mask_or(status.get("symbol", ""), "bot_table.symbol"),
                mask_or(_position["text"], "bot_table.ammo"),
                mask_or(stats_figure(stats), "bot_table.trades"),
                mask_or(target_text, "bot_table.target"),
                mask_or(target_btc_text, "bot_table.target"),
                mask_or(target_eth_text, "bot_table.target"),
                mask_or(ammo_text, "bot_table.ammo"),
                "",  # Fire button placeholder (col 8)
                "",  # Detail button placeholder (col 9)
            ]
            for col, text in enumerate(items):
                if col in (8, 9):
                    continue  # Buttons handled below
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignCenter)
                if col == 1 and text:
                    shown = shown_state(status)
                    color = self.STATE_COLORS.get(shown, QColor(ds.TEXT_HIGH))
                    item.setForeground(color)
                    from ..main_tabs.bot_status_table_surface import symbol_tooltip

                    set_description(
                        item, symbol_tooltip(mode_tooltip(mode, shown), status)
                    )
                    # UserRole carries (exchange_id, raw_symbol) for _on_cell_clicked.
                    try:
                        from ...exchange.exchange_chart_urls import (
                            chart_url as _chart_url,
                        )

                        _url = _chart_url(exchange_id, status.get("symbol", "") or "")
                        if _url:
                            from PySide6.QtCore import Qt as _Qt

                            item.setData(_Qt.UserRole, _url)
                            # The state colour stays; the underline is what
                            # marks the cell as the chart's link.
                            _f = item.font()
                            _f.setUnderline(True)
                            item.setFont(_f)
                            set_description(
                                item,
                                item.toolTip()
                                + TOOLTIP_LINE_GAP
                                + f"Open chart on {exchange_id} "
                                f"in default browser: {_url}",
                            )
                    except Exception as _chart_url_exc:
                        # The status dict may be the malformed input, so only the exception is logged.
                        logger.debug(
                            "Chart-URL decoration skipped: %s: %s",
                            type(_chart_url_exc).__name__,
                            _chart_url_exc,
                        )
                if col == 0:
                    self._draw_logo(item, symbol, text)
                if col == 2:
                    set_description(item, _position["tip"])
                if col == 5:
                    item.setForeground(QColor(target_btc_color))
                if col == 6:
                    item.setForeground(QColor(target_eth_color))
                if col == 7:
                    item.setForeground(ammo_color)
                    set_description(item, ammo_tip)
                self.setItem(row, col, item)

            # Masking is display only; the button stays clickable.
            fire_btn = QPushButton(mask_or("Fire", "bot_table.fire"))
            fire_btn.setFixedHeight(BUTTON_HEIGHT_PX)
            # NoFocus stops Qt's autoScroll from jumping the table on a focus grab.
            fire_btn.setFocusPolicy(Qt.NoFocus)
            is_scrumming = mode == "scrumming"
            is_active = state in ("running", "paused")
            fire_btn.setEnabled(is_scrumming and is_active)
            if is_scrumming and is_active:
                fire_path, fire_tip = armed_fire(
                    status, _ammo, target_val, fire_dispute
                )
            elif not is_scrumming:
                fire_path, fire_tip = FIRE_PATH_NOT_SCRUMMING, FIRE_TIP_NOT_SCRUMMING
            else:
                fire_path = FIRE_PATH_INACTIVE
                fire_tip = FIRE_TIP_INACTIVE_FORMAT.format(state=state)
            fire_btn.setText(mask_or(FIRE_LABELS[fire_path], FIRE_MASK_FIELD))
            fire_btn.setStyleSheet(FIRE_STYLES[fire_path])
            if FIRE_GLOWS[fire_path]:
                self._apply_fire_glow(fire_btn, FIRE_GLOWS[fire_path], bid)
            set_description(fire_btn, held_tooltip(fire_tip, status))
            # The path the row chose, readable off the button itself.
            fire_btn.setProperty(FIRE_PATH_PROPERTY, fire_path)
            fire_btn.clicked.connect(lambda _checked, b=bid: self._on_fire(b))
            self.setCellWidget(row, 8, fire_btn)

            detail_btn = QPushButton("Detail")
            detail_btn.setFixedHeight(BUTTON_HEIGHT_PX)
            detail_btn.setStyleSheet(DETAIL_STYLE)
            set_description(detail_btn, DETAIL_TIP)
            detail_btn.clicked.connect(lambda _checked, b=bid: self._on_detail(b))
            self.setCellWidget(row, 9, detail_btn)

        def _on_detail(self, bot_id: str) -> None:
            # Select before the modal dialog: exec() does not return until it closes.
            _select_row_for_bot(self, bot_id, self._bot_ids)
            if self._on_bot_clicked:
                self._on_bot_clicked(bot_id)

        def _on_cell_clicked(self, row: int, col: int) -> None:
            """Open the address stored on a clicked cell, refusing any that is not https.

            ``LINK_FIELD_BY_COLUMN`` names the columns that carry one: the
            logo's own column and the Symbol column. ``opening_address``
            refuses an http, file, javascript, data or scheme-less value, so
            nothing but an https address with a host reaches the browser.
            """
            if col not in LINK_FIELD_BY_COLUMN:
                return
            item = self.item(row, col)
            if item is None:
                return
            from PySide6.QtCore import Qt as _Qt

            held = item.data(_Qt.UserRole)
            if not held:
                return
            url = opening_address(held)
            if not url:
                logger.warning("Cell address refused for %r", held)
                return
            try:
                import webbrowser

                webbrowser.open(url, new=BROWSER_NEW_WINDOW)
            except Exception as _wb_exc:
                logger.warning("Cell address open failed for %r: %s", url, _wb_exc)

        def _on_fire(self, bot_id: str) -> None:
            """Manual Fire button click handler."""
            if self._on_fire_clicked:
                self._on_fire_clicked(bot_id)

        def get_selected_bot_id(self) -> str:
            # clearSelection() empties selectedItems() but leaves currentRow() stale.
            if not self.selectedItems():
                return ""
            row = self.currentRow()
            if 0 <= row < len(self._bot_ids):
                return self._bot_ids[row]
            return ""


def install_wrapped_header(
    table: ColumnarTableWidget, cells: list, tooltips: list
) -> WrappedColumnHeader:
    """Put ``cells`` on a ``WrappedColumnHeader`` of ``table`` and answer it.

    Each section takes its ``tooltips`` entry, and ``COLUMN_SPEC`` sets the widths.
    """
    header = WrappedColumnHeader(table)
    for column, tip in enumerate(tooltips):
        item = QTableWidgetItem("")
        set_description(item, tip)
        table.setHorizontalHeaderItem(column, item)
    table.setHorizontalHeader(header)
    header.setSectionResizeMode(QHeaderView.Stretch)
    for column, width in table.COLUMN_SPEC.fixed_widths.items():
        header.setSectionResizeMode(column, QHeaderView.Fixed)
        table.setColumnWidth(column, width)
    header.build(cells)
    return header


def seat_buttons_on_grid(table: QTableWidget, columns: tuple) -> GridLineButtonDelegate:
    """Give ``columns`` of ``table`` one ``GridLineButtonDelegate`` and answer it."""
    delegate = GridLineButtonDelegate(table)
    for column in columns:
        table.setItemDelegateForColumn(column, delegate)
    return delegate
