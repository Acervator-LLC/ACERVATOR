"""One per-exchange tab holding the Scrumming and Extractor bot tables."""

from __future__ import annotations

import logging

from .. import design_system as ds
from ..main_tabs.asset_class_surface import (
    add_exchange_enabled,
    add_exchange_tooltip,
    normalise,
)
from ..main_tabs.exchange_tab_surface import (
    ADD_BOT_KEY,
    ADD_BOT_LABEL,
    ADD_BOT_TOOLTIP,
    ADD_CELL_INSET_PX,
    ADD_EXCHANGE_KEY,
    ADD_EXCHANGE_LABEL,
    ADD_FLEET_KEY,
    ADD_FLEET_LABEL,
    ADD_FLEET_TOOLTIP,
    ADD_LEFTS,
    ADD_WIDTH,
    BLOCK_LEFT,
    COMMAND_BUTTONS,
    COMMAND_RIGHTS,
    COMMAND_TOOLTIPS,
    DANGER_COMMAND_LABEL,
    EXTRACTOR_RIGHTS,
    EXTRACTOR_TABLE_STRETCH,
    FLEET_COMMANDS,
    LIVE_FILLED_LIST_STYLE,
    LIVE_LIST_STYLE,
    POOL_STOPPED_TOOLTIP,
    PULL_RATE_TOOLTIP,
    ROW_RIGHT,
    SCRUM_RIGHTS,
    SCRUM_TABLE_STRETCH,
    add_button_style,
    cleared_words,
    pool_stopped_words,
    pull_rate_text,
    shift_held_after_key,
    spans,
    venue_layout,
)

logger = logging.getLogger("acervator.gui")

try:
    from PySide6.QtWidgets import (
        QApplication,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QPushButton,
        QSizePolicy,
        QVBoxLayout,
        QWidget,
    )
    from PySide6.QtCore import QEvent, QPoint, Qt, QTimer

    from .bot_status_table import BotStatusTable
    from .extractor_bot_table import ExtractorBotTable
    from ..tooltips import set_description

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class ExchangeTab(QWidget):
        """One venue page; a subclass replaces the table classes, the data readers and ``_report_signal``."""

        scrum_table_class = BotStatusTable
        extractor_table_class = ExtractorBotTable
        command_tooltips = COMMAND_TOOLTIPS

        def __init__(
            self,
            exchange_id: str,
            exchange_name: str,
            on_new_bot=None,
            on_bot_clicked=None,
            on_bot_cmd=None,
            on_bot_fire=None,
            status_log=None,
            parent=None,
            on_bot_selected=None,
            on_fleet_cmd=None,
            asset_class=None,
            on_add_exchange=None,
            on_new_fleet=None,
        ):
            super().__init__(parent)
            self.setAccessibleName(f"{exchange_name} layer")
            self.exchange_id = exchange_id
            self.asset_class = normalise(asset_class)
            self._status_log = status_log
            self._on_bot_cmd = on_bot_cmd
            self._on_fleet_cmd = on_fleet_cmd
            self._on_bot_selected = on_bot_selected
            self._cmd_buttons: dict = {}
            self._tab_edges: list = []
            self._placed: tuple = ()
            self._sides: tuple = ()
            self._inset_rows: list = []
            self._list_rows: list = []

            layout = QVBoxLayout(self)

            # Not displayed here; the QTabWidget tab label carries the name.
            self._exchange_name = exchange_name
            header = QHBoxLayout()
            header.setContentsMargins(0, 0, 0, 0)
            # Hourly RSS refresh across 10 feeds, 15 s per headline.
            try:
                from ..crypto_news_ticker import CryptoNewsTicker

                self._news_ticker = CryptoNewsTicker()
                header.addWidget(self._news_ticker, stretch=1)
                self._news_ticker.start()
            except Exception as _news_exc:
                logger.debug("news ticker failed to initialise: %s", _news_exc)
                header.addStretch()
            add_sheet = add_button_style(self.asset_class)
            self._add_exchange_btn = QPushButton(ADD_EXCHANGE_LABEL, self)
            set_description(
                self._add_exchange_btn, add_exchange_tooltip(self.asset_class)
            )
            self._add_exchange_btn.setEnabled(add_exchange_enabled(self.asset_class))
            self._add_exchange_btn.setStyleSheet(add_sheet)
            if on_add_exchange:
                self._add_exchange_btn.clicked.connect(lambda: on_add_exchange())
            self._add_bot_btn = QPushButton(ADD_BOT_LABEL, self)
            set_description(self._add_bot_btn, ADD_BOT_TOOLTIP)
            self._add_bot_btn.setStyleSheet(add_sheet)
            if on_new_bot:
                self._add_bot_btn.clicked.connect(lambda: on_new_bot(exchange_id))
            self._add_fleet_btn = QPushButton(ADD_FLEET_LABEL, self)
            set_description(self._add_fleet_btn, ADD_FLEET_TOOLTIP)
            self._add_fleet_btn.setStyleSheet(add_sheet)
            if on_new_fleet:
                self._add_fleet_btn.clicked.connect(lambda: on_new_fleet(exchange_id))
            button_height = self._add_exchange_btn.sizeHint().height()
            header.addStrut(button_height)
            self._header_row = header
            layout.addLayout(header)

            self._pull_rate_lbl = QLabel("Next data pull: — ")
            self._pull_rate_lbl.setStyleSheet(
                f"color:{ds.MAIN_BADGE_TEXT}; font-size:11px; padding:2px 6px;"
            )
            # The hidden bot tables leave this box taller than its one line, and
            # a QLabel with no vertical flag paints its words at the box's top.
            self._pull_rate_lbl.setAlignment(Qt.AlignLeft)
            set_description(self._pull_rate_lbl, PULL_RATE_TOOLTIP)
            self._pool_row = QHBoxLayout()
            self._pool_row.setContentsMargins(0, 0, 0, 0)
            self._pool_row.addWidget(self._pull_rate_lbl)
            layout.addLayout(self._pool_row)

            self._pool_stopped_lbl = QLabel("")
            self._pool_stopped_lbl.setWordWrap(True)
            # Without this the line takes the spare height whenever the bot
            # tables are hidden.
            _stopped_policy = self._pool_stopped_lbl.sizePolicy()
            _stopped_policy.setVerticalPolicy(QSizePolicy.Maximum)
            _stopped_policy.setHeightForWidth(True)
            self._pool_stopped_lbl.setSizePolicy(_stopped_policy)
            self._pool_stopped_lbl.setStyleSheet(
                f"background-color:{ds.MAIN_ALERT_SURFACE}; color:{ds.TEXT_MAX}; "
                f"border:1px solid {ds.ERROR}; border-radius:4px; "
                "font-size:13px; font-weight:bold; padding:6px 8px;"
            )
            set_description(self._pool_stopped_lbl, POOL_STOPPED_TOOLTIP)
            self._pool_stopped_lbl.setVisible(False)
            layout.addLayout(self._inset_row(self._pool_stopped_lbl, self._inset_rows))

            from ..main_tabs.exchange_tab_surface import (
                ACCESS_WAIT_STYLE,
                ACCESS_WAIT_TOOLTIP,
            )

            self._access_wait_lbl = QLabel("")
            self._access_wait_lbl.setWordWrap(True)
            self._access_wait_lbl.setSizePolicy(_stopped_policy)
            self._access_wait_lbl.setStyleSheet(ACCESS_WAIT_STYLE)
            set_description(self._access_wait_lbl, ACCESS_WAIT_TOOLTIP)
            self._access_wait_lbl.setVisible(False)
            layout.addLayout(self._inset_row(self._access_wait_lbl, self._inset_rows))

            self._pull_rate_timer = QTimer(self)
            self._pull_rate_timer.setInterval(1000)
            self._pull_rate_timer.timeout.connect(self._update_pull_rate_label)
            self._pull_rate_timer.start()

            # Scrumming columns are Target/Ammo; Extractor columns are
            # Pool/Liquid, so the two bot types need separate tables.
            self._scrum_label = QLabel("Scrumming Bots")
            self._scrum_label.setStyleSheet(
                f"font-size: 11px; color: {ds.TEXT_MED}; "
                "font-weight: bold; padding: 6px 2px 2px 2px;"
            )
            layout.addLayout(self._inset_row(self._scrum_label, self._inset_rows))

            # Qt clearSelection() leaves currentRow() set, so
            # setCurrentCell(-1, -1) is needed to drop the visual focus.
            self._last_clicked_table = "scrumming"

            def _scrum_clicked(bot_id):
                # Fires from the table's Detail button, not row selection.
                self._last_clicked_table = "scrumming"
                if on_bot_clicked:
                    on_bot_clicked(bot_id)

            def _extractor_clicked(bot_id):
                self._last_clicked_table = "extractor"
                if on_bot_clicked:
                    on_bot_clicked(bot_id)

            self._bot_table = self.scrum_table_class(
                on_bot_clicked=_scrum_clicked, on_fire_clicked=on_bot_fire
            )
            self._bot_table.setStyleSheet(LIVE_LIST_STYLE)
            self._scrum_row = self._inset_row(self._bot_table, self._list_rows)
            layout.addLayout(self._scrum_row, SCRUM_TABLE_STRETCH)

            self._extractor_label = QLabel("Extractor Bots")
            self._extractor_label.setStyleSheet(
                f"font-size: 11px; color: {ds.TEXT_MED}; "
                "font-weight: bold; padding: 10px 2px 2px 2px;"
            )
            layout.addLayout(self._inset_row(self._extractor_label, self._inset_rows))
            self._extractor_table = self.extractor_table_class(
                on_bot_clicked=_extractor_clicked
            )
            self._extractor_table.setStyleSheet(LIVE_LIST_STYLE)
            self._extractor_row = self._inset_row(
                self._extractor_table, self._list_rows
            )
            layout.addLayout(self._extractor_row, EXTRACTOR_TABLE_STRETCH)

            # blockSignals stops the sibling's clear from re-entering here.
            def _on_scrum_selection_changed():
                if self._bot_table.selectedItems():
                    self._last_clicked_table = "scrumming"
                    self._extractor_table.blockSignals(True)
                    self._extractor_table.clearSelection()
                    self._extractor_table.setCurrentCell(-1, -1)
                    self._extractor_table.blockSignals(False)
                if self._on_bot_selected:
                    self._on_bot_selected(self._bot_table.get_selected_bot_id())

            def _on_extractor_selection_changed():
                if self._extractor_table.selectedItems():
                    self._last_clicked_table = "extractor"
                    self._bot_table.blockSignals(True)
                    self._bot_table.clearSelection()
                    self._bot_table.setCurrentCell(-1, -1)
                    self._bot_table.blockSignals(False)

            self._bot_table.itemSelectionChanged.connect(_on_scrum_selection_changed)
            self._extractor_table.itemSelectionChanged.connect(
                _on_extractor_selection_changed
            )

            # update_bots() reveals each section when its list is non-empty.
            self._scrum_label.setVisible(False)
            self._bot_table.setVisible(False)
            self._extractor_label.setVisible(False)
            self._extractor_table.setVisible(False)

            self._cmd_bar = QHBoxLayout()
            self._cmd_bar.setContentsMargins(0, 0, 0, 0)
            self._cmd_bar.setSpacing(0)
            for label, cmd in COMMAND_BUTTONS:
                btn = QPushButton(label)
                set_description(btn, self.command_tooltips[cmd])
                if label == DANGER_COMMAND_LABEL:
                    btn.setProperty("danger", True)
                btn.clicked.connect(lambda _checked, c=cmd: self._cmd(c))
                self._cmd_bar.addWidget(btn)
                self._cmd_buttons[cmd] = btn
            layout.addLayout(self._cmd_bar)
            self._watched_window: QWidget | None = None
            for table in (self._bot_table, self._extractor_table):
                table.installEventFilter(self)
            QApplication.instance().aboutToQuit.connect(self.stop_feeds)

        @staticmethod
        def _inset_row(widget, rows: list) -> QHBoxLayout:
            """A row holding ``widget``, kept in ``rows`` for ``_fit_sides`` to give its margins."""
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.addWidget(widget)
            rows.append(row)
            return row

        def _fit_sides(self) -> bool:
            """Move the layout's side margins onto each row but the lists and ``_cmd_bar``, once seated in a parent."""
            from ..main_tab_book import EXCHANGE_PANE_LINE_PX
            from ..main_tabs.trading_tab_surface import LIVE_LEFT_INSET_PX

            if self._sides:
                return True
            if self.parentWidget() is None:
                return False
            layout = self.layout()
            side = layout.contentsMargins()
            inset = LIVE_LEFT_INSET_PX + EXCHANGE_PANE_LINE_PX
            self._sides = (side.left() + inset, side.right())
            layout.setContentsMargins(0, side.top(), 0, side.bottom())
            for row in self._inset_rows:
                row.setContentsMargins(self._sides[0], 0, self._sides[1], 0)
            for row in self._list_rows + [self._cmd_bar]:
                row.setContentsMargins(0, 0, self._sides[1], 0)
            return True

        def set_tab_edges(self, edges) -> None:
            """Hold ``edges``, the main tabs' window x edges, and run ``_place_to_edges``."""
            self._tab_edges = list(edges or [])
            self._place_to_edges()

        def resizeEvent(self, event) -> None:
            """Run ``_place_to_edges`` at the page's new size."""
            super().resizeEvent(event)
            self._place_to_edges()

        def showEvent(self, event) -> None:
            """Run ``_watch_window``, then ``_place_to_edges`` once the page is laid out on show."""
            super().showEvent(event)
            self._watch_window()
            self._place_to_edges()

        def _watch_window(self) -> None:
            """Move ``eventFilter`` onto the window holding the tab, off the one ``_watched_window`` names."""
            window = self.window()
            if window is self or window is self._watched_window:
                return
            if self._watched_window is not None:
                self._watched_window.removeEventFilter(self)
            window.installEventFilter(self)
            self._watched_window = window

        def _place_to_edges(self) -> None:
            """Fit the lists, the command bar and the add buttons to ``venue_layout`` of ``_tab_edges``."""
            if not self._fit_sides():
                return
            origin = self.mapTo(self.window(), QPoint(0, 0)).x()
            held = (tuple(self._tab_edges), origin, self.width(), self.height())
            if held == self._placed:
                return
            self._placed = held
            plan = venue_layout(self._tab_edges)
            adds = (self._add_exchange_btn, self._add_bot_btn, self._add_fleet_btn)
            if not plan:
                from ..main_tabs.exchange_tab_surface import ADD_RESET_KEY

                width = max(button.sizeHint().width() for button in adds)
                place = width + 2 * ADD_CELL_INSET_PX
                block = self.width() - self._sides[1] - 2 * place
                self._place_add_buttons(
                    {
                        ADD_EXCHANGE_KEY: block + ADD_CELL_INSET_PX,
                        ADD_BOT_KEY: block + place + ADD_CELL_INSET_PX,
                        ADD_FLEET_KEY: block + ADD_CELL_INSET_PX,
                        ADD_RESET_KEY: block - place + ADD_CELL_INSET_PX,
                    },
                    width,
                    block,
                )
                return
            right = origin + self.width()
            self._place_list(
                self._bot_table,
                self._scrum_row,
                plan[SCRUM_RIGHTS],
                plan[ROW_RIGHT],
                right,
            )
            self._place_list(
                self._extractor_table,
                self._extractor_row,
                plan[EXTRACTOR_RIGHTS],
                plan[ROW_RIGHT],
                right,
            )
            commands = [min(edge, right) for edge in plan[COMMAND_RIGHTS]]
            for button, width in zip(
                self._cmd_buttons.values(), spans(commands, origin)
            ):
                button.setFixedWidth(max(1, int(width)))
            self._cmd_bar.setContentsMargins(0, 0, max(0, right - int(commands[-1])), 0)
            self._place_add_buttons(
                {name: x - origin for name, x in plan[ADD_LEFTS].items()},
                plan[ADD_WIDTH],
                plan[BLOCK_LEFT] - origin,
            )

        def _place_list(self, table, row, rights, row_right, right) -> None:
            """Fix ``table`` on ``rights``; a list reaching ``row_right`` ends ``row`` at ``right`` and stretches its last column."""
            fills = rights[-1] >= row_right
            margin = max(0, right - int(row_right)) if fills else self._sides[1]
            row.setContentsMargins(0, 0, margin, 0)
            sheet = LIVE_FILLED_LIST_STYLE if fills else LIVE_LIST_STYLE
            if table.styleSheet() != sheet:
                table.setStyleSheet(sheet)
            self._fix_columns(table, rights[:-1] if fills else rights)

        def _fix_columns(self, table, rights) -> None:
            """Give ``table``'s columns fixed widths ending on ``rights``, from its viewport's window x, and stretch each column past them."""
            left = table.viewport().mapTo(self.window(), QPoint(0, 0)).x()
            header = table.horizontalHeader()
            widths = spans(rights, left)[: table.columnCount()]
            for column, width in enumerate(widths):
                header.setSectionResizeMode(column, QHeaderView.Fixed)
                table.setColumnWidth(column, max(1, int(width)))
            for column in range(len(widths), table.columnCount()):
                header.setSectionResizeMode(column, QHeaderView.Stretch)

        def _add_seats(self) -> tuple:
            """Each add-block button, the ``ADD_LEFTS`` key of its column and its row, 0 or 1."""
            return (
                (self._add_exchange_btn, ADD_EXCHANGE_KEY, 0),
                (self._add_bot_btn, ADD_BOT_KEY, 0),
                (self._add_fleet_btn, ADD_FLEET_KEY, 1),
            )

        def _place_add_buttons(self, lefts: dict, width, block) -> None:
            """Seat ``_add_seats`` ``width`` wide at ``lefts`` in two rows filling ``_header_row`` and ``_pool_row``; each row ends at ``block`` or its leftmost seat's place."""
            seats = self._add_seats()
            ends = [int(block), int(block)]
            for _button, name, row in seats:
                ends[row] = min(ends[row], int(lefts[name]) - ADD_CELL_INSET_PX)
            for held, end in zip((self._header_row, self._pool_row), ends):
                held.setContentsMargins(
                    self._sides[0], 0, max(0, self.width() - end), 0
                )
            self.layout().activate()
            top = self._header_row.geometry().y()
            pool_row = self._pool_row.geometry()
            gap = self.layout().spacing()
            height = max(1, (pool_row.y() + pool_row.height() - top - gap) // 2)
            for button, name, row in seats:
                button.setGeometry(
                    int(lefts[name]), top + row * (height + gap), int(width), height
                )

        def highlight_bot(self, bot_id: str) -> str:
            """Put the Scrumming table's highlight on the Voting Panel's bot.

            ``BotListPanelLink.panel_selected`` calls this, so the move
            reports nothing back and cannot answer its own ask.
            """
            return self._bot_table.highlight_bot(bot_id)

        def stop_feeds(self) -> None:
            """Halt ``_news_ticker`` and ``_pull_rate_timer``, and take ``eventFilter`` off ``_watched_window``.

            A tab taken off the bar keeps both running otherwise, because the
            tab widget stays a child of the layer's stack.
            """
            ticker = getattr(self, "_news_ticker", None)
            if ticker is not None:
                ticker.stop()
            timer = getattr(self, "_pull_rate_timer", None)
            if timer is not None:
                timer.stop()
            if self._watched_window is not None:
                self._watched_window.removeEventFilter(self)
                self._watched_window = None

        def closeEvent(self, event) -> None:  # noqa: N802 - Qt name
            """Reach ``stop_feeds`` when the tab itself is closed.

            ``_drop_unlisted_exchange_tabs`` covers an exchange leaving
            Settings, ``aboutToQuit`` covers the application quitting, and
            ``eventFilter`` covers the window holding the tab closing.
            """
            self.stop_feeds()
            super().closeEvent(event)

        def _update_pull_rate_label(self) -> None:
            """Update the data-pull countdown ``_pull_rate_lbl`` draws beside ``_add_fleet_btn``.

            Reads ``_pool_summary`` and shows either the seconds until the
            next expected pull, or the coalesced-cache hit ratio when the
            pool is idle (no fetches yet).
            """
            try:
                summary = self._pool_summary()
            except Exception as summary_exc:
                logger.debug(
                    "data pool countdown could not be read (%s: %s); the line "
                    "keeps the text it already shows and the pool-stopped "
                    "warning is not re-tested this tick",
                    type(summary_exc).__name__,
                    summary_exc,
                )
                return
            self._draw_pool_stopped(summary.get("freshest_age_s"))
            self._pull_rate_lbl.setText(pull_rate_text(summary))

        def _pool_summary(self) -> dict:
            """``MarketDataPool.pull_rate_summary`` of the shared market cache."""
            from ...exchange.data_pool import get_data_pool

            return get_data_pool().pull_rate_summary()

        def _report_signal(self, name: str, **fields) -> None:
            """Hand ``name`` and ``fields`` to ``signal_contract.emit``, logging a refusal at debug."""
            try:
                from src.core.signal_contract import emit as _ex_emit

                _ex_emit(name, **fields)
            except Exception as emit_exc:
                logger.debug(
                    "%s did not emit (%s: %s); the page still draws and the "
                    "signal reports nothing for this pass",
                    name,
                    type(emit_exc).__name__,
                    emit_exc,
                )

        @staticmethod
        def _cleared_words(wedged_locks_cleared) -> str:
            """The data pool line's tail naming blocked fetches the pool cleared.

            ``exchange_tab_surface.cleared_words`` answers it, so this tail and
            the one the React venue page draws cannot differ.
            """
            return cleared_words(wedged_locks_cleared)

        def _venue_call_rate(self) -> float:
            """This venue's calls per minute, or zero when the monitor refuses."""
            try:
                from ...exchange.api_load_monitor import get_load_monitor

                return float(
                    get_load_monitor().sample(self.exchange_id).calls_per_minute
                )
            except Exception as exc:
                logger.debug("venue call rate could not be read: %s", exc)
                return 0.0

        def _draw_pool_stopped(self, freshest_age_s) -> None:
            """Show one line while the data pool has stopped refreshing, and
            hide it again once a reading comes back.

            ``freshest_age_s`` is the pool's own age of its most recently
            fetched slot. ``exchange_tab_surface.pool_stopped_words`` answers
            the words, read here with this venue's own calls-per-minute, so
            this line and the one the React venue page draws cannot differ.
            """
            words = pool_stopped_words(
                self._exchange_name, freshest_age_s, self._venue_call_rate()
            )
            if not words:
                self._pool_stopped_lbl.clear()
                self._pool_stopped_lbl.setVisible(False)
                return
            self._pool_stopped_lbl.setText(words)
            self._pool_stopped_lbl.setVisible(True)

        def _draw_access_wait(self, statuses: list[dict]) -> None:
            """Show ``access_wait_words`` for *statuses* above the bot tables, and hide the line when it is empty."""
            from ..main_tabs.exchange_tab_surface import access_wait_words

            words = access_wait_words(self._exchange_name, statuses)
            self._access_wait_lbl.setText(words)
            self._access_wait_lbl.setVisible(bool(words))

        def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt name
            """Redraw the command bar on a Shift key move, and halt the feeds
            when the window holding the tab closes.

            The filter sits on both bot tables and on ``_watched_window``, so the
            key reaches the bar while the focus is on a bot table, and the
            window's own close reaches ``stop_feeds`` where Qt sends the tab no
            close of its own.
            """
            kind = event.type()
            if kind in (QEvent.KeyPress, QEvent.KeyRelease):
                self._draw_cmd_labels(
                    shift_held_after_key(
                        kind == QEvent.KeyPress,
                        event.key() == Qt.Key_Shift,
                        bool(event.modifiers() & Qt.ShiftModifier),
                    )
                )
            elif kind == QEvent.WindowDeactivate:
                self._draw_cmd_labels(False)
            elif kind == QEvent.Close and watched is self.window():
                self.stop_feeds()
            return super().eventFilter(watched, event)

        def _draw_cmd_labels(self, fleet: bool) -> None:
            """Write each button's all-bots label when ``fleet``, its own when
            not. A command with no all-bots form keeps its own label."""
            for label, command in COMMAND_BUTTONS:
                btn = self._cmd_buttons.get(command)
                if btn is None:
                    continue
                wanted = (
                    FLEET_COMMANDS[command][0]
                    if fleet and command in FLEET_COMMANDS
                    else label
                )
                if btn.text() != wanted:
                    btn.setText(wanted)

        def _cmd(self, command: str) -> None:
            if bool(QApplication.keyboardModifiers() & Qt.ShiftModifier):
                fleet = FLEET_COMMANDS.get(command)
                if fleet is not None:
                    if self._on_fleet_cmd:
                        self._on_fleet_cmd(fleet[1])
                    return
            if self._last_clicked_table == "extractor":
                bot_id = self._extractor_table.get_selected_bot_id()
                if not bot_id:
                    bot_id = self._bot_table.get_selected_bot_id()
            else:
                bot_id = self._bot_table.get_selected_bot_id()
                if not bot_id:
                    bot_id = self._extractor_table.get_selected_bot_id()
            if not bot_id:
                if self._status_log:
                    self._status_log.log("Select a bot first.", "warning")
                return
            # Context carries no bot id: ids are privacy-masked and the
            # context persists to disk. No every=: this is operator-driven.
            _chosen = self._last_clicked_table
            _scrum_sel = self._bot_table.get_selected_bot_id()
            _ext_sel = self._extractor_table.get_selected_bot_id()
            if _chosen == "extractor":
                _from = (
                    "extractor"
                    if bot_id == _ext_sel
                    else "scrumming" if bot_id == _scrum_sel else "neither"
                )
            else:
                _from = (
                    "scrumming"
                    if bot_id == _scrum_sel
                    else "extractor" if bot_id == _ext_sel else "neither"
                )
            self._report_signal(
                "exchange.15.001.postcondition.command_routed_to_chosen_table",
                actual=_from,
                expected=_chosen,
                context={
                    "exchange": self.exchange_id,
                    "command": command,
                    "scrumming_selected": bool(_scrum_sel),
                    "extractor_selected": bool(_ext_sel),
                    "fell_back": _from != _chosen,
                },
            )
            if self._on_bot_cmd:
                self._on_bot_cmd(bot_id, command)

        def update_bots(self, statuses: list[dict]) -> None:
            self._draw_access_wait(statuses)
            # Read before the re-render: setRowCount/setItem lose which
            # bot the highlight was on.
            _sel_before = (
                self._bot_table.get_selected_bot_id(),
                self._extractor_table.get_selected_bot_id(),
            )
            scrum_statuses = [s for s in statuses if s.get("mode", "") == "scrumming"]
            extractor_statuses = [
                s for s in statuses if s.get("mode", "") == "extractor"
            ]
            self._bot_table.update_bots(scrum_statuses)
            self._extractor_table.update_bots(extractor_statuses)
            self._scrum_label.setVisible(bool(scrum_statuses))
            self._bot_table.setVisible(bool(scrum_statuses))
            self._extractor_label.setVisible(bool(extractor_statuses))
            self._extractor_table.setVisible(bool(extractor_statuses))
            # A wrong-mode status leaves a blank row, so count only rows
            # that hold a column-0 item.
            _scrum_drawn = 0
            for _row in range(self._bot_table.rowCount()):
                if self._bot_table.item(_row, 0) is not None:
                    _scrum_drawn += 1
            _ext_drawn = 0
            for _row in range(self._extractor_table.rowCount()):
                if self._extractor_table.item(_row, 0) is not None:
                    _ext_drawn += 1
            _sel_after = (
                self._bot_table.get_selected_bot_id(),
                self._extractor_table.get_selected_bot_id(),
            )
            _moved = [
                bool(_was and _now and _was != _now)
                for _was, _now in zip(_sel_before, _sel_after, strict=True)
            ]
            # Called per exchange tab at each _refresh_dashboard.
            # instance= gives each exchange its own throttle window.
            self._report_signal(
                "exchange.15.002.invariant.every_bot_reaches_a_table",
                actual=_scrum_drawn + _ext_drawn,
                expected=len(statuses),
                every=30.0,
                instance=self.exchange_id,
                context={
                    "exchange": self.exchange_id,
                    "scrumming_rows": _scrum_drawn,
                    "extractor_rows": _ext_drawn,
                    "routed_scrumming": len(scrum_statuses),
                    "routed_extractor": len(extractor_statuses),
                },
            )
            self._report_signal(
                "exchange.15.003.invariant.selection_survives_refresh",
                actual=sum(_moved),
                expected=0,
                every=30.0,
                instance=self.exchange_id,
                context={
                    "exchange": self.exchange_id,
                    "scrumming_selection_moved": _moved[0],
                    "extractor_selection_moved": _moved[1],
                    "selections_before": sum(1 for _s in _sel_before if _s),
                    "selections_after": sum(1 for _s in _sel_after if _s),
                    "preferred_table": self._last_clicked_table,
                    "scrumming_rows": _scrum_drawn,
                    "extractor_rows": _ext_drawn,
                },
            )

        def refresh_privacy_dots(self) -> None:
            """Repaint ``_bot_table``'s privacy dots from the mask register."""
            self._bot_table.refresh_privacy_dots()
