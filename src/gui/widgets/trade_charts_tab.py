"""Asset Charts tab: one candlestick panel, stepped between two market lists."""

from __future__ import annotations

import contextlib
import logging
import time as _time
from datetime import datetime

from .. import design_system as ds
from ..main_tabs.native_chart_surface import (
    ARROW_GLYPH_FAMILY,
    ARROW_GLYPH_PX,
    CAPTION_PX,
    CONTROL_FONT_FAMILY,
    CONTROL_FONT_PX,
    CONTROL_HEIGHT_PX,
    synthetic_candle,
)
from ..main_tabs.trade_charts_tab_surface import (
    FETCH_LIMIT,
    FETCH_THROTTLE_S,
    bot_timeframe,
    fill_record,
    header_label,
    history_fills,
    history_never_fetched,
    history_of,
    history_state,
    landing_strip,
    merged_fills,
    position_reading,
)

#: The bus topic every fill of every bot crosses; ``_on_trade_filled`` records it.
FILLED_TOPIC = "trade.filled"

#: The pin ``_follow_current`` writes when a called market's chart draws:
#: the overlays the painter shows against the call's.
ATA_RENDERED_PIN = "charts.ata.rendered"

logger = logging.getLogger("acervator.gui")

MOUNTED_SIGNAL = "charts.13.001.invariant.panels_mounted"
SYMBOLS_SIGNAL = "charts.13.002.postcondition.panel_symbols_current"
REARMED_SIGNAL = "charts.13.003.postcondition.timeframe_rearmed"
REFRESHED_SIGNAL = "charts.13.004.postcondition.panel_refreshed"
FRESH_SIGNAL = "charts.13.005.invariant.panels_fresh"

EXTRACTOR_MODE = "extractor"
WILDCARD = "*"

PREV_TEXT = "◀"
NEXT_TEXT = "▶"
PREV_TOOLTIP = "Show the previous asset."
NEXT_TOOLTIP = "Show the next asset."
TICKER_TOOLTIP = "The asset on screen. Pick another from the list."
POSITION_FORMAT = "{at} of {total}"
EMPTY_TICKER_TEXT = "No asset"
EMPTY_POSITION_TEXT = "0 of 0"

LIST_LIVE = "live"
LIST_ATA = "ata_smp"
LIST_LIVE_TEXT = "Live"
LIST_ATA_TEXT = "ATA-SMP"
LIST_TEXTS = {LIST_LIVE: LIST_LIVE_TEXT, LIST_ATA: LIST_ATA_TEXT}
LIST_TOGGLE_TOOLTIP = (
    "The list the arrows walk: the traded markets, or the markets "
    "ATA-SMP has called."
)
ATA_EMPTY_TICKER_TEXT = "No called market"
ATA_EMPTY_HINT = "A market joins this list when it reaches Ready to Send."
LIST_TOGGLE_WIDTH_PX = 92
LIST_TOGGLE_HEIGHT_PX = CONTROL_HEIGHT_PX
LIST_TOGGLE_PAD_PX = ds.SPACE_S
ATA_EXCHANGE_ID = ""

ARROW_WIDTH_PX = 34
ARROW_HEIGHT_PX = CONTROL_HEIGHT_PX
TICKER_MIN_WIDTH_PX = 220
SELECTOR_SPACING_PX = ds.SPACE_S
OUTER_MARGINS_PX = (8, 8, 8, 8)
OUTER_SPACING_PX = 8

PANEL_TIMEFRAME = "1h"
PANEL_MINIMUM_HEIGHT_PX = 300
NUCLEAR_TIMEFRAME = "1m"

STALE_AFTER_S = 90.0
AGE_DECIMALS = 3

NUCLEAR_LABEL_FORMAT = "{symbol}  •  ${price:.4f}  •  ⚡{scenario}"
AWAITING_FORMAT = "{symbol}: awaiting candles"
ERROR_TEXT_LIMIT = 60

ARROW_STYLE = (
    f"QPushButton {{ background: {ds.SURFACE_CONTROL}; color: {ds.PRIMARY}; "
    f"border: 1px solid {ds.GLOW_PRIMARY_EDGE}; border-radius: {ds.RADIUS_XS}px; "
    f"font-family: {ARROW_GLYPH_FAMILY}; font-size: {ARROW_GLYPH_PX}px; "
    "padding: 0px; }"
    f"QPushButton:hover {{ background: {ds.GLOW_PRIMARY_FAINT}; "
    f"border: 1px solid {ds.PRIMARY}; }}"
    f"QPushButton:disabled {{ background: {ds.CARD_METRIC_BORDER}; "
    f"color: {ds.TEXT_PLACEHOLDER}; "
    f"border: 1px solid {ds.CARD_METRIC_BORDER}; }}"
)
TICKER_STYLE = (
    f"QComboBox {{ background: {ds.SURFACE_CONTROL}; color: {ds.PRIMARY}; "
    f"border: 1px solid {ds.GLOW_PRIMARY_EDGE}; border-radius: {ds.RADIUS_XS}px; "
    f"padding: 0px {ds.SPACE_S}px; font-family: {CONTROL_FONT_FAMILY}; "
    f"font-weight: bold; font-size: {CONTROL_FONT_PX}px; }}"
    f"QComboBox:hover {{ border: 1px solid {ds.PRIMARY}; }}"
)
POSITION_STYLE = f"color: {ds.TEXT_LOW}; font-size: {CAPTION_PX}px;"
LIST_TOGGLE_STYLE = (
    f"QPushButton {{ background: {ds.SURFACE_CONTROL}; color: {ds.PRIMARY}; "
    f"border: 1px solid {ds.GLOW_PRIMARY_EDGE}; border-radius: {ds.RADIUS_XS}px; "
    f"font-family: {CONTROL_FONT_FAMILY}; font-weight: bold; "
    f"font-size: {CONTROL_FONT_PX}px; }}"
    f"QPushButton:hover {{ background: {ds.GLOW_PRIMARY_FAINT}; "
    f"border: 1px solid {ds.PRIMARY}; }}"
)

try:
    from PySide6.QtGui import QFontMetrics
    from PySide6.QtWidgets import (
        QComboBox,
        QHBoxLayout,
        QLabel,
        QPushButton,
        QVBoxLayout,
        QWidget,
    )

    from ..tooltips import set_description

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class TradeChartsTab(QWidget):
        """One chart at a time, chosen with the arrows or the ticker list.

        ``update_charts`` rebuilds both lists and ``toggle_list`` chooses
        which one the arrows walk; ``fetch_chart_data`` refetches only the
        asset on screen.
        """

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setAccessibleName("Trade Charts Tab")
            layout = QVBoxLayout(self)
            layout.setContentsMargins(*OUTER_MARGINS_PX)
            layout.setSpacing(OUTER_SPACING_PX)

            self._entries: list[dict] = []
            self._shown = 0
            self._ata_entries: list[dict] = []
            self._ata_shown = 0
            self._ata_source = None
            self._ata_call_source = None
            self._live_overlays: list = []
            self._live_timeframe = ""
            self._list_mode = LIST_LIVE
            self._followed = ""
            self._trade_log: list[dict] = []
            self._history_asked = False
            self._history_connected = False

            from ..native_chart import ChartPanel, design_font

            self._control_font = design_font(
                CONTROL_FONT_FAMILY, CONTROL_FONT_PX, bold=True
            )
            self._panel = ChartPanel("", self)
            self._panel.chart.set_timeframe(PANEL_TIMEFRAME)
            self._panel.setMinimumHeight(PANEL_MINIMUM_HEIGHT_PX)
            self._panel.chart.timeframe_changed.connect(self._on_tf_changed)

            control_row = QHBoxLayout()
            control_row.setSpacing(SELECTOR_SPACING_PX)

            self._list_btn = QPushButton(LIST_TEXTS[self._list_mode], self)
            self._list_btn.setAccessibleName("Chart list")
            set_description(self._list_btn, LIST_TOGGLE_TOOLTIP)
            self._list_btn.setStyleSheet(LIST_TOGGLE_STYLE)
            self._list_btn.setFixedSize(
                self._list_toggle_width(), LIST_TOGGLE_HEIGHT_PX
            )
            self._list_btn.clicked.connect(self.toggle_list)
            control_row.addWidget(self._list_btn)

            self._prev_btn = QPushButton(PREV_TEXT, self)
            self._prev_btn.setAccessibleName("Previous asset")
            set_description(self._prev_btn, PREV_TOOLTIP)
            self._prev_btn.setFixedSize(ARROW_WIDTH_PX, ARROW_HEIGHT_PX)
            self._prev_btn.setStyleSheet(ARROW_STYLE)
            self._prev_btn.clicked.connect(lambda: self.step(-1))
            control_row.addWidget(self._prev_btn)

            self._ticker_combo = QComboBox(self)
            self._ticker_combo.setAccessibleName("Asset ticker")
            set_description(self._ticker_combo, TICKER_TOOLTIP)
            self._ticker_combo.setMinimumWidth(TICKER_MIN_WIDTH_PX)
            self._ticker_combo.setFixedHeight(CONTROL_HEIGHT_PX)
            self._ticker_combo.setStyleSheet(TICKER_STYLE)
            self._ticker_combo.currentIndexChanged.connect(self._on_ticker_picked)
            control_row.addWidget(self._ticker_combo)

            self._next_btn = QPushButton(NEXT_TEXT, self)
            self._next_btn.setAccessibleName("Next asset")
            set_description(self._next_btn, NEXT_TOOLTIP)
            self._next_btn.setFixedSize(ARROW_WIDTH_PX, ARROW_HEIGHT_PX)
            self._next_btn.setStyleSheet(ARROW_STYLE)
            self._next_btn.clicked.connect(lambda: self.step(1))
            control_row.addWidget(self._next_btn)

            self._position_label = QLabel(EMPTY_POSITION_TEXT, self)
            self._position_label.setAccessibleName("Asset position")
            self._position_label.setStyleSheet(POSITION_STYLE)
            self._position_label.setFixedHeight(CONTROL_HEIGHT_PX)
            control_row.addWidget(self._position_label)

            self._hint_label = QLabel(ATA_EMPTY_HINT, self)
            self._hint_label.setAccessibleName("Chart list hint")
            self._hint_label.setStyleSheet(POSITION_STYLE)
            self._hint_label.setFixedHeight(CONTROL_HEIGHT_PX)
            self._hint_label.hide()
            control_row.addWidget(self._hint_label)

            for widget in self._panel.timeframe_widgets():
                widget.setFixedHeight(CONTROL_HEIGHT_PX)
                control_row.addWidget(widget)
            control_row.addStretch()
            for widget in self._panel.legend_widgets():
                widget.setFixedHeight(CONTROL_HEIGHT_PX)
                control_row.addWidget(widget)
            layout.addLayout(control_row)
            layout.addWidget(self._panel)

            from src.exchange.chart_data import ChartDataFetcher

            self._fetcher = ChartDataFetcher()
            self._refresh_selector()

            from src.core.event_bus import get_event_bus

            get_event_bus().subscribe(FILLED_TOPIC, self._on_trade_filled)

        @property
        def panel(self):
            """The one ChartPanel every asset is drawn in."""
            return self._panel

        def set_theme(self, tokens) -> None:
            """Repaint the chart, its boxes and its labels in ``tokens``."""
            self._panel.set_theme(tokens)

        def _symbol_of(self, bot_id: str) -> str:
            """The symbol the tab lists for ``bot_id``, empty for a bot it does not list."""
            for entry in self._entries:
                if entry.get("bot_id") == bot_id:
                    return str(entry.get("symbol", "") or "")
            return ""

        def _on_trade_filled(self, event) -> None:
            """Record one ``trade.filled`` bus event through ``log_trade``.

            The next ``update_charts`` tick draws it as a glyph on its candle.
            """
            data = getattr(event, "data", None)
            if not isinstance(data, dict):
                return
            bot_id = str(data.get("bot_id", "") or "")
            recorded = fill_record(
                getattr(event, "timestamp", 0.0), data, self._symbol_of(bot_id)
            )
            if recorded is not None:
                self.log_trade(recorded)

        def _history(self):
            """The window's History tab, or None before the window built one."""
            return history_of(self.window())

        def _on_history_refreshed(self, rows) -> None:
            """Redraw the shown market's trade events when a History fetch lands."""
            del rows
            self._draw_history()
            self._panel.chart.update()

        def _draw_history(self) -> None:
            """Put the shown market's trade events on the chart: the History's fills
            for its symbol, then each bus fill since launch the venue has not
            answered for.

            A History that has never fetched is asked to ``refresh`` once, the
            call the window makes on activation; ``history_refreshed`` is
            connected once so the landing redraws without waiting for the tick.
            A called market on the ATA-SMP list gets none.
            """
            if self._showing_ata():
                return
            symbol = self.current_entry().get("symbol", "")
            if not symbol:
                return
            history = self._history()
            state = history_state(history)
            if history is not None and not self._history_connected:
                with contextlib.suppress(Exception):
                    history.history_refreshed.connect(self._on_history_refreshed)
                    self._history_connected = True
            if (
                history is not None
                and not self._history_asked
                and history_never_fetched(state)
            ):
                self._history_asked = True
                with contextlib.suppress(Exception):
                    history.refresh()
            venue = history_fills(state["rows"], symbol)
            logged = [one for one in self._trade_log if one.get("symbol") == symbol]
            self._panel.chart.set_trade_history_markers(merged_fills(venue, logged))

        @property
        def entries(self) -> list:
            """One record per chartable bot, in the order the list offers them."""
            return self._entries

        @property
        def ata_entries(self) -> list:
            """One record per market ATA-SMP has called, in call order."""
            return self._ata_entries

        @property
        def list_mode(self) -> str:
            """Which of the two lists the arrows walk."""
            return self._list_mode

        @property
        def shown(self) -> int:
            """The index into the list on screen the panel is drawing."""
            return self._ata_shown if self._showing_ata() else self._shown

        def _showing_ata(self) -> bool:
            """Whether ``list_mode`` is ``LIST_ATA``."""
            return self._list_mode == LIST_ATA

        def _list_entries(self) -> list:
            """The records of the list the arrows walk."""
            return self._ata_entries if self._showing_ata() else self._entries

        def _set_list_shown(self, at: int) -> None:
            """Move the shown index of the list the arrows walk."""
            if self._showing_ata():
                self._ata_shown = at
                return
            self._shown = at

        def _empty_ticker_text(self) -> str:
            """The one item the ticker offers while the list on screen is empty."""
            return ATA_EMPTY_TICKER_TEXT if self._showing_ata() else EMPTY_TICKER_TEXT

        def set_ata_source(self, source) -> None:
            """Take the callable answering the markets ATA-SMP has called.

            ``PushBoard.watched_markets`` is what the running window binds here.
            """
            self._ata_source = source

        def set_ata_call_source(self, source) -> None:
            """Take the callable answering one market's ``ChartCall``, or None.

            ``SectorBoard.chart_call`` is what the running window binds here.
            """
            self._ata_call_source = source

        def toggle_list(self) -> str:
            """Move the arrows to the other list and answer the mode on screen.

            ``_followed`` is cleared first: a market on both lists keeps one
            symbol and draws two pictures, the bot's and the call's.
            """
            self._list_mode = LIST_ATA if self._list_mode == LIST_LIVE else LIST_LIVE
            self._list_btn.setText(LIST_TEXTS[self._list_mode])
            self._followed = ""
            self._refresh_selector()
            self._follow_current()
            self._label_current()
            return self._list_mode

        def current_entry(self) -> dict:
            """The record the panel follows, or an empty one when none exists."""
            entries = self._list_entries()
            if not entries or self.shown >= len(entries):
                return {}
            return entries[self.shown]

        def step(self, by: int) -> int:
            """Move the shown asset by ``by`` and answer the new index.

            The list wraps, so the arrows never dead-end.
            """
            entries = self._list_entries()
            if not entries:
                return 0
            self._set_list_shown((self.shown + int(by)) % len(entries))
            self._refresh_selector()
            self._follow_current()
            return self.shown

        def _on_ticker_picked(self, index: int) -> None:
            """Draw the asset the ticker list now names."""
            if index < 0 or index >= len(self._list_entries()) or index == self.shown:
                return
            self._set_list_shown(index)
            self._position_label.setText(self._position_text())
            self._follow_current()

        def _position_text(self) -> str:
            """Which asset this is and how many there are."""
            entries = self._list_entries()
            if not entries:
                return EMPTY_POSITION_TEXT
            return POSITION_FORMAT.format(at=self.shown + 1, total=len(entries))

        def _refresh_selector(self) -> None:
            """Refill the ticker list and re-enable the arrows."""
            entries = self._list_entries()
            labels = [one["symbol"] for one in entries] or [self._empty_ticker_text()]
            blocked = self._ticker_combo.blockSignals(True)
            self._ticker_combo.clear()
            self._ticker_combo.addItems(labels)
            if entries:
                self._ticker_combo.setCurrentIndex(self.shown)
            self._ticker_combo.blockSignals(blocked)
            self._ticker_combo.setEnabled(bool(entries))
            stepping = len(entries) > 1
            self._prev_btn.setEnabled(stepping)
            self._next_btn.setEnabled(stepping)
            self._position_label.setText(self._position_text())
            self._hint_label.setVisible(self._showing_ata() and not entries)

        def _list_toggle_width(self) -> int:
            """The one width the list toggle keeps for both of its texts.

            The longer of ``LIST_TEXTS`` in the control font plus
            ``LIST_TOGGLE_PAD_PX`` a side, never under ``LIST_TOGGLE_WIDTH_PX``,
            so a press does not move the arrows.
            """
            metrics = QFontMetrics(self._control_font)
            widest = max(
                metrics.horizontalAdvance(text) for text in LIST_TEXTS.values()
            )
            return max(LIST_TOGGLE_WIDTH_PX, widest + LIST_TOGGLE_PAD_PX * 2)

        def _follow_current(self) -> None:
            """Point the panel at the shown asset and clear the last one's tape.

            ``_followed`` is the plain symbol; the chart's own label carries the
            price and the state, so it cannot answer this.
            """
            entry = self.current_entry()
            symbol = entry.get("symbol", "")
            chart = self._panel.chart
            if self._followed == symbol:
                return
            self._followed = symbol
            chart.symbol = symbol
            chart.set_candles([])
            chart.set_trade_history_markers([])
            self._panel.set_source("")
            call = entry.get("call") if self._showing_ata() else None
            if call is not None:
                self._draw_call(entry, call)
                return
            self._leave_call()
            if symbol:
                chart.set_error(AWAITING_FORMAT.format(symbol=symbol))
            entry["last_fetch"] = 0

        def _draw_call(self, entry: dict, call) -> None:
            """Draw ``call`` on the panel: its candles at its timeframe, its
            overlays, its badge and its caption, with no bot annotation.

            The overlay set the Live list showed is held in ``_live_overlays``
            until ``_leave_call`` restores it.
            """
            chart = self._panel.chart
            if not self._live_overlays:
                self._live_overlays = [
                    key for key, on in chart.overlays_shown().items() if on
                ]
            self._clear_annotations()
            if not self._live_timeframe:
                self._live_timeframe = self._panel.timeframe
            self._panel.choose_timeframe(str(call.timeframe))
            self._panel.show_only(list(call.overlays))
            chart.set_candles(list(call.candles))
            chart.set_call(call.direction, call.readings)
            chart.set_caption(call.caption)
            entry["last_fetch"] = _time.time()
            shown = sorted(key for key, on in chart.overlays_shown().items() if on)
            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _emit

                _emit(
                    ATA_RENDERED_PIN,
                    actual=shown,
                    expected=sorted(call.overlays),
                    context={
                        "symbol": call.symbol,
                        "timeframe": call.timeframe,
                        "list": LIST_ATA,
                        "width": chart.width(),
                        "height": chart.height(),
                        "direction": call.direction,
                        "candles": len(call.candles),
                        "variant": "qt",
                    },
                )

        def _leave_call(self) -> None:
            """Clear the call's badge and caption and restore the Live overlay set."""
            chart = self._panel.chart
            chart.set_call("", ())
            chart.set_caption("")
            if self._live_overlays:
                self._panel.show_only(self._live_overlays)
                self._live_overlays = []
            if self._live_timeframe:
                self._panel.choose_timeframe(self._live_timeframe)
                self._live_timeframe = ""
            if self._showing_ata():
                self._clear_annotations()

        def _clear_annotations(self) -> None:
            """Take every annotation off the chart: markers, target lines, glow, strip, position."""
            chart = self._panel.chart
            chart.set_trade_history_markers([])
            chart.set_target_balance_lines(None, None)
            chart.set_fire_armed_state(False, False, [], [])
            chart.set_landing_strip(None)
            chart.set_positions([])

        def update_charts(
            self,
            bot_statuses: list[dict],
            bot_manager=None,
            exchange_connectors: dict = None,
        ) -> None:
            """Rebuild the asset list and redraw the asset on screen.

            An Extractor status carries a ``*/USDC`` symbol the fetch path
            cannot render, so it is dropped before the list is built.
            """
            del exchange_connectors
            held = {one["bot_id"]: one for one in self._entries}
            shown_id = (
                self._entries[self._shown]["bot_id"]
                if self._shown < len(self._entries)
                else ""
            )

            rebuilt: list[dict] = []
            for status in bot_statuses or []:
                if status.get("mode", "") == EXTRACTOR_MODE:
                    continue
                bot_id = status.get("bot_id", "")
                symbol = status.get("symbol", "")
                if not bot_id or not symbol or WILDCARD in symbol:
                    continue
                entry = held.get(bot_id, {"bot_id": bot_id, "last_fetch": 0})
                if entry.get("symbol") not in (None, symbol):
                    logger.info(
                        "Asset Charts: bot %s follows %s -> %s",
                        bot_id[:8],
                        entry.get("symbol"),
                        symbol,
                    )
                    entry["last_fetch"] = 0
                entry["symbol"] = symbol
                entry["exchange_id"] = status.get("exchange", "")
                entry["state"] = status.get("state", "idle")
                entry["price"] = (status.get("stats", {}) or {}).get("current_price")
                rebuilt.append(entry)

            self._entries = rebuilt
            self._shown = next(
                (i for i, one in enumerate(rebuilt) if one["bot_id"] == shown_id), 0
            )
            if self._shown >= len(rebuilt):
                self._shown = 0
            self._rebuild_ata()
            self._refresh_selector()
            self._follow_current()
            self._draw_history()
            self._decorate_current(bot_manager)
            self._label_current()
            self._panel.chart.update()

            drift = sum(
                1
                for one in self._entries
                for status in (bot_statuses or [])
                if status.get("bot_id") == one["bot_id"]
                and status.get("symbol", "") != one["symbol"]
            )
            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _emit

                _emit(
                    MOUNTED_SIGNAL,
                    actual=1 if self._panel is not None else 0,
                    expected=1,
                    every=30.0,
                    context={
                        "assets": len(self._entries),
                        "statuses": len(bot_statuses or []),
                        "shown": self._shown,
                    },
                )
            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _emit

                _emit(
                    SYMBOLS_SIGNAL,
                    actual=drift,
                    expected=0,
                    every=30.0,
                    context={
                        "assets": len(self._entries),
                        "statuses": len(bot_statuses or []),
                        "shown_symbol": self.current_entry().get("symbol", ""),
                    },
                )

        def _rebuild_ata(self) -> None:
            """Rebuild the ATA-SMP list from the watched-market source.

            No source, or a source that raises, leaves the list empty; no
            entry is written that the source did not answer.
            """
            held_symbol = (
                self._ata_entries[self._ata_shown]["symbol"]
                if self._ata_shown < len(self._ata_entries)
                else ""
            )
            if self._ata_source is None:
                self._ata_entries = []
                self._ata_shown = 0
                return
            try:
                watched = list(self._ata_source())
            except Exception as exc:  # noqa: BLE001 - the board is another tab's
                logger.debug("ATA-SMP chart list read failed: %s", exc)
                return

            known = {one["symbol"]: one for one in self._ata_entries}
            rebuilt: list[dict] = []
            for market in watched:
                symbol = str(getattr(market, "symbol", ""))
                if not symbol or WILDCARD in symbol:
                    continue
                entry = known.get(
                    symbol,
                    {
                        "bot_id": symbol,
                        "symbol": symbol,
                        "exchange_id": ATA_EXCHANGE_ID,
                        "last_fetch": 0,
                    },
                )
                entry["vote"] = str(getattr(market, "vote", ""))
                entry["timeframes"] = list(getattr(market, "timeframes", ()))
                call = self._call_of(symbol)
                if call is not entry.get("call") and self._followed == symbol:
                    self._followed = ""
                entry["call"] = call
                rebuilt.append(entry)

            self._ata_entries = rebuilt
            self._ata_shown = next(
                (i for i, one in enumerate(rebuilt) if one["symbol"] == held_symbol), 0
            )

        def _call_of(self, symbol: str):
            """The ``ChartCall`` the call source holds for ``symbol``, or None."""
            if self._ata_call_source is None:
                return None
            try:
                return self._ata_call_source(symbol)
            except Exception as exc:
                logger.debug("ATA-SMP chart call read failed for %s: %s", symbol, exc)
                return None

        def _label_current(self) -> None:
            """Write the shown asset's price and state into the chart header.

            `header_label` answers None only while no price is saved, which
            leaves the header as it stands.
            """
            entry = self.current_entry()
            text = header_label(
                entry.get("symbol", ""),
                entry.get("price"),
                entry.get("state", "idle"),
            )
            if text is None:
                return
            self._panel.chart._symbol = text

        def _decorate_current(self, bot_manager) -> None:
            """Draw the shown bot's strip, position, target lines and glow."""
            entry = self.current_entry()
            bot_id = entry.get("bot_id", "")
            if not bot_manager or not bot_id:
                return
            bot = bot_manager.get_bot(bot_id)
            if not bot:
                return
            chart = self._panel.chart

            with contextlib.suppress(Exception):
                chart.set_landing_strip(
                    landing_strip(getattr(bot, "_last_bb", None), bot_timeframe(bot))
                )

            with contextlib.suppress(Exception):
                from ..native_chart import PositionMarker

                reading = position_reading(bot)
                chart.set_positions(
                    []
                    if reading is None
                    else [
                        PositionMarker(
                            price=reading["price"],
                            side=reading["side"],
                            visibility=reading["visibility"],
                            filled=True,
                            asset_held=reading["asset_held"],
                        )
                    ]
                )

            # cycle_growth_cap_usd caps the whole cycle from its opening target;
            # the consumption comes off first.
            with contextlib.suppress(Exception):
                anchor_usd = float(
                    getattr(
                        bot,
                        "_anchor_target_balance",
                        getattr(bot, "_target_balance", 0),
                    )
                    or 0
                )
                target_usd = float(
                    getattr(bot, "_target_balance", anchor_usd) or anchor_usd
                )
                cap_usd = float(getattr(bot, "cycle_growth_cap_usd", 0.0) or 0.0)
                consumed_usd = float(
                    getattr(bot, "_fold_cycle_cap_consumed", 0.0) or 0.0
                )
                cycle_open_usd = max(0.0, target_usd - consumed_usd)
                holdings = float(getattr(bot, "_current_holdings", 0) or 0)
                quote_rate = float(getattr(bot, "_quote_to_usd", 1.0) or 1.0)
                if anchor_usd > 0 and holdings > 0 and quote_rate > 0:
                    chart.set_target_balance_lines(
                        anchor_usd / holdings / quote_rate,
                        (cycle_open_usd + cap_usd) / holdings / quote_rate,
                    )
                else:
                    chart.set_target_balance_lines(None, None)

            with contextlib.suppress(Exception):
                gate_state = getattr(bot, "_last_gate_state", None) or {}
                chart.set_fire_armed_state(
                    bool(gate_state.get("scrum_armed")),
                    bool(gate_state.get("fold_armed")),
                    gate_state.get("scrum_blockers") or [],
                    gate_state.get("fold_blockers") or [],
                )

        def _on_tf_changed(self, tf: str):
            """Re-arm the shown asset's fetch after a timeframe change.

            ``ChartPanel.timeframe`` is the combo the fetch reads, so the check
            is against the widget and not against ``tf`` going straight back out.
            """
            entry = self.current_entry()
            if entry:
                entry["last_fetch"] = 0
            rearmed = bool(
                entry
                and entry.get("last_fetch", -1) == 0
                and self._panel.timeframe == tf
            )
            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _emit

                _emit(
                    REARMED_SIGNAL,
                    actual=rearmed,
                    expected=True,
                    context={
                        "requested_tf": tf,
                        "panel_tf": self._panel.timeframe,
                        "known_bot": bool(entry),
                        "assets": len(self._entries),
                    },
                )

        def _still_shows(self, entry: dict, symbol: str, timeframe: str) -> bool:
            """Whether the panel still follows ``entry`` on ``symbol`` at ``timeframe``, with no call drawn."""
            called = self._showing_ata() and entry.get("call") is not None
            return (
                not called
                and self.current_entry() is entry
                and entry.get("symbol") == symbol
                and self._panel.timeframe == timeframe
            )

        async def fetch_chart_data(self, exchange_connectors: dict = None) -> None:
            """Fetch OHLCV for the asset on screen: through its venue's connector on every ask, the shared pool
            asking the venue once after each candle closes; with no connector, at most every ``FETCH_THROTTLE_S``.

            Neither ``set_error`` path clears the candles, so ``REFRESHED_SIGNAL``
            reads the count back off the chart with the source beside it. An
            answer ``_still_shows`` refuses draws nothing.
            """
            from ..native_chart import Candle
            from ...trading.indicators.zscore import chart_turns

            now = _time.time()
            entry = self.current_entry()
            if not entry:
                self._emit_freshness(now)
                return
            if self._showing_ata() and entry.get("call") is not None:
                # A called market draws the call's own candles; nothing is fetched.
                self._emit_freshness(now)
                return

            symbol = entry["symbol"]
            timeframe = self._panel.timeframe
            exchange = None
            if exchange_connectors:
                exchange = exchange_connectors.get(entry.get("exchange_id", ""))
            if exchange is None and now - entry.get("last_fetch", 0) < FETCH_THROTTLE_S:
                self._emit_freshness(now)
                return

            started = _time.monotonic()
            elapsed = None
            outcome = "raised"
            raw_count = 0
            source_name = ""
            try:
                raw, source = await self._fetcher.fetch(
                    symbol, timeframe, exchange=exchange, limit=FETCH_LIMIT
                )
                elapsed = _time.monotonic() - started
                raw_count = len(raw or [])
                source_name = str(source)
                if not self._still_shows(entry, symbol, timeframe):
                    self._emit_freshness(now)
                    return
                if raw:
                    self._panel.chart.set_turns(
                        chart_turns(entry.get("exchange_id", ""), symbol, timeframe)
                    )
                    self._panel.chart.set_candles(
                        [
                            Candle(
                                time=one.time,
                                open=one.open,
                                high=one.high,
                                low=one.low,
                                close=one.close,
                                volume=one.volume,
                            )
                            for one in raw
                        ]
                    )
                    self._panel.set_source(source)
                    outcome = "candles"
                else:
                    self._panel.chart.set_error(source)
                    outcome = "empty"
            except Exception as exc:
                if not self._still_shows(entry, symbol, timeframe):
                    self._emit_freshness(now)
                    return
                if elapsed is None:
                    elapsed = _time.monotonic() - started
                self._panel.chart.set_error(str(exc)[:ERROR_TEXT_LIMIT])
                source_name = type(exc).__name__
            entry["last_fetch"] = now

            shown_count = len(getattr(self._panel.chart, "_candles", None) or [])
            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _emit

                _emit(
                    REFRESHED_SIGNAL,
                    actual=shown_count,
                    expected=raw_count,
                    duration=elapsed,
                    context={
                        "outcome": outcome,
                        "source": source_name,
                        "symbol": symbol,
                        "timeframe": timeframe,
                        "exchange_id": entry.get("exchange_id", ""),
                        "throttle_s": FETCH_THROTTLE_S,
                    },
                )
            self._emit_freshness(now)

        def _emit_freshness(self, now: float) -> None:
            """Report how many assets on both lists have gone past three windows."""
            stale = 0
            never = 0
            oldest = 0.0
            watched = self._entries + self._ata_entries
            for entry in watched:
                last = float(entry.get("last_fetch", 0) or 0)
                if last <= 0:
                    never += 1
                    stale += 1
                    continue
                age = now - last
                oldest = max(oldest, age)
                if age > STALE_AFTER_S:
                    stale += 1
            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _emit

                _emit(
                    FRESH_SIGNAL,
                    actual=stale,
                    expected=0,
                    every=30.0,
                    context={
                        "assets": len(watched),
                        "live_assets": len(self._entries),
                        "ata_assets": len(self._ata_entries),
                        "never_fetched": never,
                        "oldest_age_s": round(oldest, AGE_DECIMALS),
                        "stale_after_s": STALE_AFTER_S,
                        "throttle_s": FETCH_THROTTLE_S,
                        "shown": self.shown,
                    },
                )

        def log_trade(self, trade_data: dict) -> None:
            """Record a trade for chart markup."""
            self._trade_log.append(
                {"timestamp": datetime.now().isoformat(), **trade_data}
            )

        def push_synthetic_candles(
            self,
            bot_id: str,
            symbol: str,
            candles: list,
            scenario: str = "",
            last_price: float = 0.0,
        ) -> None:
            """Draw one Nuclear Mode scenario's candles without a fetch.

            The bot joins the Live list if it is new, and the panel switches
            to it.
            """
            from ..native_chart import Candle as NativeCandle

            self._list_mode = LIST_LIVE
            self._list_btn.setText(LIST_TEXTS[self._list_mode])
            known = next(
                (i for i, one in enumerate(self._entries) if one["bot_id"] == bot_id),
                None,
            )
            if known is None:
                self._entries.append(
                    {
                        "bot_id": bot_id,
                        "symbol": symbol,
                        "exchange_id": "NUCLEAR",
                        "last_fetch": 0,
                        "synthetic": True,
                    }
                )
                known = len(self._entries) - 1
            self._shown = known
            self._entries[known]["symbol"] = symbol
            self._refresh_selector()
            self._follow_current()
            self._panel.chart.set_timeframe(NUCLEAR_TIMEFRAME)

            drawn = []
            refused = 0
            for one in candles:
                read = synthetic_candle(one)
                if read is None:
                    refused += 1
                    continue
                drawn.append(NativeCandle(*read))
            self._panel.chart.set_candles(drawn, refused)
            label_price = last_price or (drawn[-1].close if drawn else 0.0)
            self._panel.chart._symbol = NUCLEAR_LABEL_FORMAT.format(
                symbol=symbol, price=label_price, scenario=scenario
            )
            self._panel.update()
