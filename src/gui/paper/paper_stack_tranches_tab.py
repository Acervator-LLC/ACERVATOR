"""Stack Tranches tab of the Paper Trader's Bot Settings window, forked from
``live_settings.stack_tranches_tab``; every write reaches ``PaperBotView`` and is refused.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Callable

from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..main_tabs.stack_tranches_tab_surface import (
    ALIGNMENT_ROW_LABEL,
    compose_event_alignment_row,
)
from .. import design_system as ds
from ..descriptions import STACK_TRANCHES_TAB_DESCRIPTIONS
from ..tooltips import set_description

if TYPE_CHECKING:
    from .paper_bot_detail import PaperBotDetailDialog

logger = logging.getLogger("acervator.gui")


class PaperStackTranchesTabMixin:
    """The Stack Tranches tab of ``PaperBotDetailDialog``.

    ``_create_stack_tranches_tab`` builds the ladder,
    ``_on_clear_stack_tranches`` discards the pending records and
    ``_on_clear_stack_lifetime_counters`` zeroes the two counters.
    """

    # PaperBotDetailDialog supplies these; the annotations create no attribute.
    _bot: Any
    _configure_form: Callable[..., Any]
    _format_age: Callable[..., Any]
    _save_fleet_state_now: Callable[..., Any]
    _wrap_scrollable: Callable[..., Any]

    STACK_TRANCHES_TAB_LABEL = "Stack Tranches"

    NO_VALUE = "—"

    def _stack_lifetime_counter(self, field: str) -> int | None:
        """Return the bot's ``field`` lifetime counter, or None when refused.

        ``as_whole_count`` is the one admission rule every lifetime counter
        in this product reads, the save and restore paths included; a refusal
        is logged against the bot and the field, and every caller renders
        ``NO_VALUE`` instead of a count.
        """
        from ...trading.container.config import as_whole_count

        stored = getattr(self._bot, field, 0)
        counted = as_whole_count(stored)
        if counted is None:
            logger.warning(
                "Bot %s stored an unusable %s (%s); the Stack Tranches "
                "panel shows no count for it",
                getattr(self._bot, "bot_id", "unknown"),
                field,
                type(stored).__name__,
            )
            return None
        return counted

    def _stack_counter_text(self, counted: int | None) -> str:
        """One lifetime counter as a count, or ``NO_VALUE`` where
        ``_stack_lifetime_counter`` refused it."""
        if counted is None:
            return self.NO_VALUE
        return str(counted)

    def _stack_counters_stand(self, counts: dict) -> bool:
        """True where either lifetime counter is non-zero or was refused.

        Keeps the Clear Lifetime Counters button live on a counter
        ``_stack_lifetime_counter`` refused.
        """
        return any(value is None or value for value in counts.values())

    def _install_stack_tranches_tab(self, tabs: QTabWidget) -> QWidget:
        """Build the Stack Tranches tab and add it to ``tabs``.

        ``_refresh_stack_tranches_tab`` swaps the page kept in
        ``_stack_tab_page``.
        """
        page = self._wrap_scrollable(self._create_stack_tranches_tab())
        tabs.addTab(page, self.STACK_TRANCHES_TAB_LABEL)
        self._stack_tab_page = page
        return page

    def _refresh_stack_tranches_tab(self) -> str:
        """Rebuild the Stack Tranches tab at the index ``indexOf`` reports.

        Returns ``"refreshed"``, or a sentence naming why it did not;
        ``removeTab`` reparents the old page and ``deleteLater`` drops it.
        """
        tabs = getattr(self, "_tabs", None)
        page = getattr(self, "_stack_tab_page", None)
        if tabs is None or page is None:
            return "not refreshed: this dialog has no Stack " "Tranches tab installed"
        try:
            index = tabs.indexOf(page)
        except Exception as exc:
            logger.warning(
                "Stack Tranches refresh could not locate its tab (%s: %s)",
                type(exc).__name__,
                exc,
            )
            return (
                f"not refreshed: the tab could not be located "
                f"({type(exc).__name__})"
            )
        if index < 0:
            return (
                "not refreshed: the Stack Tranches tab is no " "longer in this dialog"
            )
        label = tabs.tabText(index)
        was_current = tabs.currentIndex() == index
        try:
            fresh = self._wrap_scrollable(self._create_stack_tranches_tab())
        except Exception as exc:
            logger.exception("Stack Tranches refresh raised while rebuilding")
            return (
                f"not refreshed: rebuilding the tab raised "
                f"{type(exc).__name__}: {exc}"
            )
        tabs.removeTab(index)
        tabs.insertTab(index, fresh, label)
        self._stack_tab_page = fresh
        if was_current:
            tabs.setCurrentIndex(index)
        page.setParent(None)
        page.deleteLater()
        return "refreshed"

    def _settle_after_stack_clear(self, what: str) -> list[str]:
        """Save the fleet, rebuild the Stack tab, and return the two lines.

        ``_save_fleet_state_now`` runs before
        ``_refresh_stack_tranches_tab``, and this path emits no pin.
        """
        saved, why = self._save_fleet_state_now(what)
        refresh = self._refresh_stack_tranches_tab()
        lines = []
        if refresh == "refreshed":
            lines.append(
                "The panel behind this message has been rebuilt "
                "and now shows the new state."
            )
        else:
            lines.append(
                f"The panel was {refresh}. Close and reopen this "
                f"dialog to see the new state."
            )
        if saved:
            lines.append("Saved to disk.")
        else:
            lines.append(
                f"NOT SAVED TO DISK - {why}. The change holds in "
                f"memory, and the platform's rolling save should "
                f"write it within 60 seconds; a restart before "
                f"that would bring it back."
            )
        return lines

    def _on_clear_stack_tranches(self: PaperBotDetailDialog) -> None:
        """Run ``_clear_stack_tranches`` over every Stack Tranche, the Clear Stack Tranches button's press."""
        self._clear_stack_tranches()

    def _on_delete_stack_tranche_clicked(
        self: PaperBotDetailDialog, rung: dict, number: int
    ) -> None:
        """Run ``_clear_stack_tranches`` over ``rung`` alone, the press of row ``number``'s delete button."""
        self._clear_stack_tranches(rung, number)

    def _on_fire_stack_tranche_clicked(
        self: PaperBotDetailDialog, rung: dict, number: int
    ) -> None:
        """Ask ``manual_fire_stack_tranche`` of ``_bot`` for ``rung``, and show the refusal it raises."""
        from PySide6.QtWidgets import QMessageBox

        from ..main_tabs.stack_tranches_tab_surface import (
            STACK_FIRE_REFUSED_TITLE,
            STACK_FIRE_RESULT_FORMAT,
        )

        tranches = list(getattr(self._bot, "_stack_tranches", []) or [])
        idx = next((at for at, one in enumerate(tranches) if one is rung), number - 1)
        try:
            self._bot.manual_fire_stack_tranche(idx)
        except Exception as exc:
            QMessageBox.warning(
                self,
                STACK_FIRE_REFUSED_TITLE,
                STACK_FIRE_RESULT_FORMAT.format(number=number, reason=exc),
            )

    def _clear_stack_tranches(
        self: PaperBotDetailDialog, only: Any = None, number: Any = None
    ) -> None:
        """Confirm, then call ``bot.clear_stack_tranches`` over every Stack Tranche, or ``only`` alone.

        A pending tranche carrying an ``order_id`` is kept, and the
        confirm box states that count.
        """
        from PySide6.QtWidgets import QMessageBox

        from ..main_tabs.stack_tranches_tab_surface import STACK_TRANCHE_GONE_FORMAT

        bot = self._bot
        tranches = list(getattr(bot, "_stack_tranches", []) or [])
        if only is not None:
            tranches = [_t for _t in tranches if _t is only]
            if not tranches:
                QMessageBox.information(
                    self,
                    "Clear stack tranches",
                    STACK_TRANCHE_GONE_FORMAT.format(number=number),
                )
                return
        _live = [
            _t
            for _t in tranches
            if _t.get("status") == "pending" and _t.get("order_id")
        ]
        _droppable = len(tranches) - len(_live)
        if not _droppable:
            QMessageBox.information(
                self,
                "Clear stack tranches",
                "This bot has no stack tranche this clear may "
                "discard."
                + (
                    f"\n\n{len(_live)} tranche(s) hold resting "
                    f"exchange orders and are never removed."
                    if _live
                    else ""
                ),
            )
            return
        if not hasattr(bot, "clear_stack_tranches"):
            QMessageBox.warning(
                self,
                "Clear stack tranches",
                "This bot type does not support clearing stack " "tranches.",
            )
            return

        body = [
            f"Discard {_droppable} stack tranche(s) for "
            f"{getattr(bot.config, 'symbol', '')}?",
            "",
            "This places NO order and cancels NO order. Holdings, "
            "cost basis and target balance are untouched - only the "
            "queued intent to sell is discarded.",
            "",
            "This cannot be undone.",
        ]
        if _live:
            body += [
                "",
                f"NOTE - {len(_live)} tranche(s) hold resting "
                f"exchange orders and are KEPT. Removing a record "
                f"that owns a live order would leave that order on "
                f"the book with nothing tracking it.",
            ]

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("Clear stack tranches")
        box.setText("\n".join(body))
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.Cancel)
        box.setDefaultButton(QMessageBox.Cancel)
        if box.exec() != QMessageBox.Yes:
            return

        try:
            report = bot.clear_stack_tranches(reason="operator (GUI)", only=only)
        except Exception as exc:
            logger.exception("clear_stack_tranches failed: %s", exc)
            QMessageBox.critical(
                self,
                "Clear stack tranches",
                f"Nothing was cleared - the call failed:\n\n{exc}",
            )
            return

        _settled = self._settle_after_stack_clear("Clear stack tranches")
        _kept = int(report.get("kept_live_order", 0))
        QMessageBox.information(
            self,
            "Clear stack tranches",
            "\n\n".join(
                [
                    f"Discarded {int(report.get('count', 0))} stack "
                    f"tranche(s) covering "
                    f"{float(report.get('size', 0.0)):.8f} base "
                    f"units.",
                    "\n".join(_settled),
                    f"No order was placed or cancelled. "
                    f"{_kept} tranche(s) holding resting exchange "
                    f"orders were kept, and every holding, cost "
                    f"basis and target balance is unchanged.",
                ]
            ),
        )

    def _on_clear_stack_lifetime_counters(self: PaperBotDetailDialog) -> None:
        """Confirm, then call ``bot.clear_stack_lifetime_counters``.

        ``_stack_created`` and ``_stack_discarded`` are the only two
        counters the Stack ledger keeps.
        """
        from PySide6.QtWidgets import QMessageBox

        bot = self._bot
        _counts = {
            "opened": self._stack_lifetime_counter("_stack_created"),
            "discarded": self._stack_lifetime_counter("_stack_discarded"),
        }
        _shown = {_k: self._stack_counter_text(_v) for _k, _v in _counts.items()}
        if not self._stack_counters_stand(_counts):
            QMessageBox.information(
                self,
                "Clear stack lifetime counters",
                "This bot's lifetime stack counters already read " "zero.",
            )
            return
        if not hasattr(bot, "clear_stack_lifetime_counters"):
            QMessageBox.warning(
                self,
                "Clear stack lifetime counters",
                "This bot type does not support clearing stack " "lifetime counters.",
            )
            return

        open_now = len(getattr(bot, "_stack_tranches", []) or [])
        body = [
            f"Set the two lifetime stack counters for "
            f"{getattr(bot.config, 'symbol', '')} to zero?",
            "",
            f"    opened    {_shown['opened']}",
            f"    discarded {_shown['discarded']}",
            "",
            "This places NO order and removes NO tranche. Open "
            "stack tranches, holdings, cost basis and target balance "
            "are all unchanged - this clears the record of what "
            "happened, not what the bot holds.",
            "",
            "This cannot be undone.",
        ]
        if open_now:
            body += [
                "",
                f"NOTE - this bot still holds {open_now} stack "
                f"tranche(s). The panel reconciles opened minus "
                f"discarded against that count, so it will read 0 "
                f"against {open_now} until the next stack opens. No "
                f"tranche is lost.",
            ]

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("Clear stack lifetime counters")
        box.setText("\n".join(body))
        box.setStandardButtons(QMessageBox.Yes | QMessageBox.Cancel)
        box.setDefaultButton(QMessageBox.Cancel)
        if box.exec() != QMessageBox.Yes:
            return

        try:
            report = bot.clear_stack_lifetime_counters(reason="operator (GUI)")
        except Exception as exc:
            logger.exception("clear_stack_lifetime_counters failed: %s", exc)
            QMessageBox.critical(
                self,
                "Clear stack lifetime counters",
                f"Nothing was cleared - the call failed:\n\n{exc}",
            )
            return

        _settled = self._settle_after_stack_clear("Clear stack lifetime counters")
        _before = report.get("before", {}) or {}
        QMessageBox.information(
            self,
            "Clear stack lifetime counters",
            "\n\n".join(
                [
                    f"Cleared {int(report.get('cleared', 0))} counted "
                    f"stack event(s): opened "
                    f"{int(_before.get('created', 0))} and discarded "
                    f"{int(_before.get('discarded', 0))}.",
                    "Both now read 0 for this bot.",
                    "\n".join(_settled),
                    "No order was placed and no tranche was removed. "
                    f"This bot still holds "
                    f"{len(getattr(bot, '_stack_tranches', []) or [])} "
                    f"stack tranche(s) and every holding it had.",
                ]
            ),
        )

    def _create_stack_tranches_tab(self) -> QWidget:
        import time as _time

        from ...trading.container.config import (
            as_finite_float as _as_finite_float,
        )

        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(8)

        tranches = list(getattr(self._bot, "_stack_tranches", []) or [])
        now_ts = _time.time()
        created_lifetime = self._stack_lifetime_counter("_stack_created")
        discarded_lifetime = self._stack_lifetime_counter("_stack_discarded")
        reset_ts = (
            _as_finite_float(getattr(self._bot, "_stack_counters_reset_ts", 0.0)) or 0.0
        )

        summary = QGroupBox("Stack-Tranche Cycle Health")
        sf = QFormLayout(summary)
        self._configure_form(sf)

        pending = [t for t in tranches if t.get("status") == "pending"]
        filled = [t for t in tranches if t.get("status") == "filled"]
        cancelled = [t for t in tranches if t.get("status") == "cancelled"]

        # A size `as_finite_float` refuses is counted in
        # `pending_size_unreadable`, never dropped.
        pending_size_total = 0.0
        pending_size_unreadable = 0
        for _pending in pending:
            _pending_size = _as_finite_float(_pending.get("size", 0))
            if _pending_size is None:
                pending_size_unreadable += 1
            else:
                pending_size_total += _pending_size
        if created_lifetime is None:
            filled_ratio_str = f"{self.NO_VALUE}  (opened count unreadable)"
        elif created_lifetime > 0:
            filled_ratio_str = (
                f"{len(filled) / created_lifetime:.1%}  "
                f"({len(filled)}/{created_lifetime})"
            )
        elif reset_ts > 0:
            filled_ratio_str = f"{self.NO_VALUE}  (counters cleared)"
        else:
            filled_ratio_str = f"{self.NO_VALUE}  (no stacks opened yet)"

        from ..live_settings.fold_chrome import install_budget_rows
        from ..main_tabs.stack_tranches_tab_surface import stack_budget_rows

        sf.addRow("Pending tranches:", QLabel(str(len(pending))))
        sf.addRow("Filled tranches:", QLabel(str(len(filled))))
        sf.addRow("Cancelled tranches:", QLabel(str(len(cancelled))))
        install_budget_rows(sf, stack_budget_rows(self._bot))

        pending_size_str = f"{pending_size_total:,.6f} base units"
        if pending_size_unreadable:
            pending_size_str += f"  (+{pending_size_unreadable} unreadable)"
        pending_lbl = QLabel(pending_size_str)
        pending_lbl.setStyleSheet(
            f"font-weight: bold; font-size: 13px; color: {ds.FOLD_RATIO_AMBER};"
        )
        sf.addRow("Pending size (unfilled):", pending_lbl)

        # compose_event_alignment_row is the one declaration of this row; the
        # React page draws the same call's answer.
        _alignment_text, _alignment_style = compose_event_alignment_row(tranches)
        _alignment_lbl = QLabel(_alignment_text)
        if _alignment_style:
            _alignment_lbl.setStyleSheet(_alignment_style)
        sf.addRow(ALIGNMENT_ROW_LABEL, _alignment_lbl)

        ages_sec = []
        for t in pending:
            ots = _as_finite_float(t.get("opened_ts"))
            if ots is not None and ots > 0:
                ages_sec.append(now_ts - ots)
        if ages_sec:
            oldest_str = self._format_age(max(ages_sec))
        elif pending:
            oldest_str = "— (no timestamp)"
        else:
            oldest_str = "no pending tranches"
        sf.addRow("Oldest pending age:", QLabel(oldest_str))

        sf.addRow(
            "Lifetime tranches opened:",
            QLabel(self._stack_counter_text(created_lifetime)),
        )

        ratio_lbl = QLabel(filled_ratio_str)
        if created_lifetime is not None and created_lifetime >= 3 and len(pending) > 0:
            _ratio = len(filled) / created_lifetime
            if _ratio < 0.3:
                ratio_lbl.setStyleSheet(f"color: {ds.ERROR};")
            elif _ratio < 0.7:
                ratio_lbl.setStyleSheet(f"color: {ds.FOLD_RATIO_AMBER};")
            else:
                ratio_lbl.setStyleSheet(f"color: {ds.SUCCESS};")
        sf.addRow("Fill ratio (filled/opened):", ratio_lbl)

        # `discarded_lifetime` accounts for a fill ratio that a
        # despawn sweep pushed down. A refused value shows the row
        # with `NO_VALUE`; a zero still hides it.
        if discarded_lifetime is None or discarded_lifetime:
            sf.addRow(
                "Lifetime tranches discarded (removed, not filled):",
                QLabel(self._stack_counter_text(discarded_lifetime)),
            )

        layout.addWidget(summary)

        # `_droppable` and both buttons are built above the
        # empty-ledger return below.
        _droppable = len(
            [
                _t
                for _t in tranches
                if not (_t.get("status") == "pending" and _t.get("order_id"))
            ]
        )
        stack_clear_btn = QPushButton(
            f"Clear {_droppable} Stack Tranche(s)"
            if _droppable
            else "Clear Stack Tranches"
        )
        stack_clear_btn.setEnabled(bool(_droppable))
        set_description(
            stack_clear_btn, STACK_TRANCHES_TAB_DESCRIPTIONS["stack_clear_btn"]
        )
        stack_clear_btn.setStyleSheet(
            f"QPushButton {{ background: {ds.SETTINGS_DANGER_SURFACE}; color: {ds.FOLD_RATIO_AMBER}; "
            f"border: 1px solid {ds.ERROR}; padding: 6px 12px; }} "
            f"QPushButton:disabled {{ color: {ds.TEXT_MUTED}; "
            f"border-color: {ds.BORDER_DISABLED}; }}"
        )
        stack_clear_btn.clicked.connect(self._on_clear_stack_tranches)
        self._stack_clear_btn = stack_clear_btn

        _stack_counters_stand = self._stack_counters_stand(
            {
                "opened": created_lifetime,
                "discarded": discarded_lifetime,
            }
        )
        stack_counters_btn = QPushButton(
            f"Clear Lifetime Counters ({created_lifetime} opened)"
            if _stack_counters_stand and created_lifetime is not None
            else "Clear Lifetime Counters"
        )
        stack_counters_btn.setEnabled(_stack_counters_stand)
        set_description(
            stack_counters_btn, STACK_TRANCHES_TAB_DESCRIPTIONS["stack_counters_btn"]
        )
        stack_counters_btn.setStyleSheet(
            f"QPushButton {{ background: {ds.SETTINGS_DANGER_SURFACE}; color: {ds.FOLD_RATIO_AMBER}; "
            f"border: 1px solid {ds.ERROR}; padding: 6px 12px; }} "
            f"QPushButton:disabled {{ color: {ds.TEXT_MUTED}; "
            f"border-color: {ds.BORDER_DISABLED}; }}"
        )
        stack_counters_btn.clicked.connect(self._on_clear_stack_lifetime_counters)
        self._stack_counters_btn = stack_counters_btn

        stack_btn_row = QHBoxLayout()
        stack_btn_row.addWidget(stack_clear_btn)
        stack_btn_row.addWidget(stack_counters_btn)
        stack_btn_row.addStretch()
        layout.addLayout(stack_btn_row)

        if not tranches:
            empty_lbl = QLabel(
                "No stack tranches yet. When Stack Mode is enabled "
                "and a SCRUM fires, tranches will appear here."
            )
            empty_lbl.setStyleSheet(f"color: {ds.CARD_METRIC_LABEL}; padding: 12px;")
            empty_lbl.setWordWrap(True)
            layout.addWidget(empty_lbl)
            layout.addStretch()
            return w

        from PySide6.QtWidgets import QHeaderView, QTableWidget

        from ..live_settings.fold_chrome import (
            _TrancheRowBorderDelegate,
            fit_tranche_headers,
        )
        from ..live_settings.fold_tokens import (
            configure_tranche_row_numbers,
            fold_table_chrome_px,
            fold_table_max_height_px,
            fold_table_natural_width_px,
        )
        from ..live_settings.stack_tranches_tab import (
            fill_stack_table,
            install_stack_row_buttons,
        )
        from ..main_tabs.fold_tranches_tab_surface import MINIMUM_SECTION_PX
        from ..main_tabs.stack_tranches_tab_surface import (
            STACK_COLUMN_TOOLTIPS,
            STACK_COLUMNS,
            stack_table,
        )

        detail = stack_table(self._bot, tranches, now_ts)
        detail_group = QGroupBox(f"Tranches ({len(detail.rows)})")
        dg = QVBoxLayout(detail_group)

        table = QTableWidget()
        table.setColumnCount(len(STACK_COLUMNS))
        table.setHorizontalHeaderLabels(list(STACK_COLUMNS))
        for _col, _tip in enumerate(STACK_COLUMN_TOOLTIPS):
            _head = table.horizontalHeaderItem(_col)
            if _head is not None:
                set_description(_head, _tip)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        table.horizontalHeader().setMinimumSectionSize(MINIMUM_SECTION_PX)
        table.setRowCount(len(detail.rows))
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        # Held on self: setItemDelegate does not take ownership of the delegate.
        self._stack_row_delegate = _TrancheRowBorderDelegate(table)
        table.setItemDelegate(self._stack_row_delegate)
        configure_tranche_row_numbers(table)
        table.setShowGrid(False)
        fill_stack_table(table, detail)
        install_stack_row_buttons(
            table,
            detail,
            tranches,
            self._on_fire_stack_tranche_clicked,
            self._on_delete_stack_tranche_clicked,
        )
        fit_tranche_headers(table)
        table.setFixedHeight(
            fold_table_max_height_px(
                len(detail.rows),
                table.horizontalHeader().sizeHint().height(),
                fold_table_chrome_px(table),
            )
        )
        table.setMinimumWidth(fold_table_natural_width_px(table))
        dg.addWidget(table)

        layout.addWidget(detail_group)
        layout.addStretch()
        return w
