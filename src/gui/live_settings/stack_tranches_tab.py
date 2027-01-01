"""Stack Tranches tab of the Live Bot Settings dialog."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..main_tabs.fold_tranches_tab_surface import (
    FIRE_POLL_GIVE_UP_S,
    MINIMUM_SECTION_PX,
    bot_venue_name,
)
from ..main_tabs.stack_tranches_tab_surface import (
    ALIGNMENT_ROW_LABEL,
    SHADOW_ROW_LABEL,
    STACK_COLUMN_TOOLTIPS,
    STACK_COLUMNS,
    STACK_DELETE_COLUMN_INDEX,
    STACK_DELETE_KEPT_TOOLTIP,
    STACK_DELETE_TOOLTIP,
    STACK_FIRE_COLUMN_INDEX,
    STACK_FIRE_CONFIRM_FORMAT,
    STACK_FIRE_CONFIRM_TITLE,
    STACK_FIRE_DISPATCHED_FORMAT,
    STACK_FIRE_DISPATCHED_TITLE,
    STACK_FIRE_FILLED_TITLE,
    STACK_FIRE_OFF_TOOLTIP,
    STACK_FIRE_PLACED_TITLE,
    STACK_FIRE_REFUSED_TITLE,
    STACK_FIRE_RESULT_FORMAT,
    STACK_FIRE_TOOLTIP,
    STACK_TRANCHE_GONE_FORMAT,
    StackTable,
    compose_event_alignment_row,
    compose_shadow_rows,
    stack_budget_rows,
    stack_table,
)
from .. import design_system as ds
from ..descriptions import STACK_TRANCHES_TAB_DESCRIPTIONS
from ..tooltips import set_description
from .fold_chrome import (
    _TrancheRowBorderDelegate,
    fit_tranche_headers,
    install_budget_rows,
    tranche_row_button,
)
from .fold_tokens import (
    FOLD_TRANCHE_BG_HEX,
    FOLD_TRANCHE_FG_HEX,
    configure_tranche_row_numbers,
    fold_table_chrome_px,
    fold_table_max_height_px,
    fold_table_natural_width_px,
)

if TYPE_CHECKING:
    from ..bot_live_settings import BotLiveSettingsDialog

logger = logging.getLogger("acervator.gui")

#: What a lifetime-counter cell prints when the stored value is refused.
NO_VALUE = "—"


def fill_stack_table(table: QTableWidget, detail: StackTable) -> None:
    """Put each ``detail`` cell in ``table``, centred on ``FOLD_TRANCHE_BG_HEX``, in its colour or ``FOLD_TRANCHE_FG_HEX``."""
    ground = QBrush(QColor(FOLD_TRANCHE_BG_HEX))
    plain = QColor(FOLD_TRANCHE_FG_HEX)
    for row, (cells, tips, colours) in enumerate(
        zip(detail.rows, detail.tooltips, detail.colours)
    ):
        for column, (text, tip, colour) in enumerate(zip(cells, tips, colours)):
            item = QTableWidgetItem(text)
            if tip:
                set_description(item, tip)
            item.setBackground(ground)
            item.setForeground(QBrush(plain if colour is None else QColor(colour)))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            table.setItem(row, column, item)


def install_stack_row_buttons(
    table: QTableWidget,
    detail: StackTable,
    tranches: list,
    on_fire: Callable[[dict, int], Any],
    on_delete: Callable[[dict, int], Any],
) -> None:
    """Put each Stack row's Fire and delete ``tranche_row_button`` in ``table``, pressing ``on_fire`` or ``on_delete``."""
    for row, number in enumerate(detail.numbers):
        if number is None:
            continue
        rung = tranches[number - 1]
        for column, enabled, tips, press in (
            (
                STACK_FIRE_COLUMN_INDEX,
                bool(detail.fire_on[row]),
                (STACK_FIRE_TOOLTIP, STACK_FIRE_OFF_TOOLTIP),
                on_fire,
            ),
            (
                STACK_DELETE_COLUMN_INDEX,
                bool(detail.delete_on[row]),
                (STACK_DELETE_TOOLTIP, STACK_DELETE_KEPT_TOOLTIP),
                on_delete,
            ),
        ):
            button = tranche_row_button(
                STACK_COLUMNS[column], tips[0] if enabled else tips[1], enabled
            )
            button.clicked.connect(
                lambda _checked=False, act=press, tr=rung, shown=number: act(tr, shown)
            )
            table.setCellWidget(row, column, button)


class StackTranchesTabMixin:
    """The Stack Tranches tab of ``BotLiveSettingsDialog``.

    ``_create_stack_tranches_tab`` builds the ladder,
    ``_on_clear_stack_tranches`` discards the pending records and
    ``_on_clear_stack_lifetime_counters`` zeroes the two counters.
    """

    # BotLiveSettingsDialog supplies these; the annotations create no attribute.
    _bm: Any
    _bot: Any
    _configure_form: Callable[..., Any]
    _format_age: Callable[..., Any]
    _message_boxes: Callable[..., Any]
    _save_fleet_state_now: Callable[..., Any]
    _wrap_scrollable: Callable[..., Any]

    STACK_TRANCHES_TAB_LABEL = "Stack Tranches"

    def _stack_lifetime_counter(self, field: str) -> int | None:
        """Return the bot's ``field`` lifetime counter, or None when refused.

        ``as_whole_count`` is the one admission rule every lifetime counter
        in this product reads, the save and restore paths included: it
        refuses a bool, a non-number, a non-finite value, a float and an int
        too large for a float. A refusal is logged against the bot and the
        field, and every caller renders ``NO_VALUE`` instead of a count, so
        one unusable counter never ends the tab's build.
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

    def _on_clear_stack_tranches(self: BotLiveSettingsDialog) -> None:
        """Run ``_clear_stack_tranches`` over every Stack Tranche, the Clear Stack Tranches button's press."""
        self._clear_stack_tranches()

    def _on_delete_stack_tranche_clicked(
        self: BotLiveSettingsDialog, rung: dict, number: int
    ) -> None:
        """Run ``_clear_stack_tranches`` over ``rung`` alone, the press of row ``number``'s delete button."""
        self._clear_stack_tranches(rung, number)

    def _clear_stack_tranches(
        self: BotLiveSettingsDialog, only: Any = None, number: Any = None
    ) -> None:
        """Confirm, then call ``bot.clear_stack_tranches`` over every Stack Tranche, or ``only`` alone.

        A tranche ``holds_live_order`` reads is kept, and the confirm box
        states that count.
        """
        from ...trading.stack_math import holds_live_order

        QMessageBox = self._message_boxes()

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
        _live = [_t for _t in tranches if holds_live_order(_t)]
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

    def _on_fire_stack_tranche_clicked(
        self: BotLiveSettingsDialog, rung: dict, number: int
    ) -> None:
        """Confirm, then schedule ``bot.manual_fire_stack_tranche`` for ``rung`` on the manager's loop."""
        import asyncio as _asyncio

        from ...trading.bot_container import as_finite_float
        from ...trading.stack_math import rung_open_units

        QMessageBox = self._message_boxes()
        bot = self._bot
        tranches = list(getattr(bot, "_stack_tranches", []) or [])
        idx = next((at for at, one in enumerate(tranches) if one is rung), None)
        if idx is None:
            QMessageBox.warning(
                self,
                STACK_FIRE_REFUSED_TITLE,
                STACK_TRANCHE_GONE_FORMAT.format(number=number),
            )
            return
        firing = getattr(bot, "manual_fire_stack_tranche", None)
        if not callable(firing):
            QMessageBox.warning(
                self,
                STACK_FIRE_REFUSED_TITLE,
                "This bot type does not fire Stack Tranches.",
            )
            return
        answer = QMessageBox.question(
            self,
            STACK_FIRE_CONFIRM_TITLE,
            STACK_FIRE_CONFIRM_FORMAT.format(
                number=number,
                units=rung_open_units(rung),
                price=as_finite_float(rung.get("price")) or 0.0,
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        loop = getattr(self._bm, "_async_loop", None) if self._bm else None
        if loop is None:
            QMessageBox.warning(
                self,
                "Async loop unavailable",
                "Bot manager async loop not running. Is the trading platform "
                "fully started? Try again after launch completes.",
            )
            return
        try:
            future = _asyncio.run_coroutine_threadsafe(firing(idx), loop)
        except Exception as exc:
            QMessageBox.warning(
                self,
                "Schedule failed",
                f"Could not schedule the sale:\n\n{type(exc).__name__}: {exc}",
            )
            return
        QMessageBox.information(
            self,
            STACK_FIRE_DISPATCHED_TITLE,
            STACK_FIRE_DISPATCHED_FORMAT.format(
                number=number, venue=bot_venue_name(bot)
            ),
        )
        self._watch_stack_fire(future, number)

    def _watch_stack_fire(
        self: BotLiveSettingsDialog, future: Any, number: int
    ) -> None:
        """Poll ``future`` every 500 ms for up to ``FIRE_POLL_GIVE_UP_S``, then show its answer and rebuild the tab."""
        import time as _clock

        from PySide6.QtCore import QTimer

        QMessageBox = self._message_boxes()
        started = _clock.monotonic()
        timer = QTimer(self)
        timer.setInterval(500)

        def _check() -> None:
            if not future.done():
                if _clock.monotonic() - started > FIRE_POLL_GIVE_UP_S:
                    timer.stop()
                return
            timer.stop()
            try:
                result = future.result(timeout=0.1)
            except Exception as exc:
                QMessageBox.warning(
                    self,
                    STACK_FIRE_REFUSED_TITLE,
                    STACK_FIRE_RESULT_FORMAT.format(
                        number=number, reason=f"{type(exc).__name__}: {exc}"
                    ),
                )
                return
            answered = result if isinstance(result, dict) else {}
            reason = str(answered.get("reason") or "no answer")
            if answered.get("applied"):
                title = STACK_FIRE_FILLED_TITLE
            elif answered.get("placed"):
                title = STACK_FIRE_PLACED_TITLE
            else:
                title = STACK_FIRE_REFUSED_TITLE
            self._refresh_stack_tranches_tab()
            QMessageBox.information(
                self,
                title,
                STACK_FIRE_RESULT_FORMAT.format(number=number, reason=reason),
            )

        timer.timeout.connect(_check)
        timer.start()

    def _on_clear_stack_lifetime_counters(self: BotLiveSettingsDialog) -> None:
        """Confirm, then call ``bot.clear_stack_lifetime_counters``.

        ``_stack_created`` and ``_stack_discarded`` are the only two
        counters the Stack ledger keeps.
        """
        QMessageBox = self._message_boxes()

        bot = self._bot
        _counts = {
            "opened": self._stack_lifetime_counter("_stack_created"),
            "discarded": self._stack_lifetime_counter("_stack_discarded"),
        }
        _shown = {
            _k: (NO_VALUE if _v is None else str(_v)) for _k, _v in _counts.items()
        }
        _refused = any(_v is None for _v in _counts.values())
        if not _refused and not sum(_v or 0 for _v in _counts.values()):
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

        from ...trading.bot_container import (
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

        from ..main_tabs.stack_tranches_tab_surface import pending_size_reading

        pending_size_total, pending_size_unreadable = pending_size_reading(tranches)
        if created_lifetime is None:
            filled_ratio_str = f"{NO_VALUE}  (opened count unreadable)"
        elif created_lifetime > 0:
            filled_ratio_str = (
                f"{len(filled) / created_lifetime:.1%}  "
                f"({len(filled)}/{created_lifetime})"
            )
        elif reset_ts > 0:
            filled_ratio_str = f"{NO_VALUE}  (counters cleared)"
        else:
            filled_ratio_str = f"{NO_VALUE}  (no stacks opened yet)"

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
            QLabel(NO_VALUE if created_lifetime is None else str(created_lifetime)),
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
        # despawn sweep pushed down. A refused value shows the row with
        # `NO_VALUE`; a zero still hides it.
        if discarded_lifetime is None:
            sf.addRow(
                "Lifetime tranches discarded (removed, not filled):",
                QLabel(NO_VALUE),
            )
        elif discarded_lifetime:
            sf.addRow(
                "Lifetime tranches discarded (removed, not filled):",
                QLabel(str(discarded_lifetime)),
            )
        shadow_text, shadow_lines = compose_shadow_rows(self._bot, now_ts)
        if shadow_text:
            sf.addRow(SHADOW_ROW_LABEL, QLabel(shadow_text))

        layout.addWidget(summary)

        # `_droppable` and both buttons are built above the
        # empty-ledger return below.
        from ..main_tabs.stack_tranches_tab_surface import droppable_count

        _droppable = droppable_count(tranches)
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

        _stack_counter_total = (created_lifetime or 0) + (discarded_lifetime or 0)
        _stack_counter_refused = created_lifetime is None or discarded_lifetime is None
        stack_counters_btn = QPushButton(
            f"Clear Lifetime Counters ({created_lifetime} opened)"
            if _stack_counter_total and created_lifetime is not None
            else "Clear Lifetime Counters"
        )
        stack_counters_btn.setEnabled(
            bool(_stack_counter_total) or _stack_counter_refused
        )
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

        if not tranches and not shadow_lines:
            from ..main_tabs.stack_tranches_tab_surface import EMPTY_TEXT

            empty_lbl = QLabel(EMPTY_TEXT)
            empty_lbl.setStyleSheet(f"color: {ds.CARD_METRIC_LABEL}; padding: 12px;")
            empty_lbl.setWordWrap(True)
            layout.addWidget(empty_lbl)
            layout.addStretch()
            return w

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
