"""
# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
MainWindow builds the tab shell, header strip, status bar and dashboard timer.
"""

from __future__ import annotations

import asyncio
import logging
import math
import re
import time
from functools import partial
from pathlib import Path
from typing import Optional

from ..core.event_bus import get_event_bus
from .. import __version__
from ..trading.container.config import LIVE_FLEET_STATES, fleet_takes
from ..trading.market_cycles import GATE_ACTIVITY_KEY
from . import design_system as ds
from .main_tabs.exchange_tab_surface import (
    ADJUST_STACK_COMMAND,
    DELETE_COMMAND,
    FLEET_SEQUENCE_ROUTE,
    LIVE_COMMAND_BAR_ROUTE,
    PAUSE_COMMAND,
    REACT_LIVE_COMMAND_ROUTE,
    RESTART_COMMAND,
    START_COMMAND,
    STOP_COMMAND,
    bot_command_branch,
    bot_command_line,
)
from .main_tabs.main_window_surface import (
    ABOUT_TITLE,
    BAR_TAB_ORDER,
    CHARTS_TAB,
    CONSOLE_TAB,
    FLEET_LOCKED_SEQUENCE_LOG,
    FLEET_LOCKED_TEXT,
    FLEET_SEALED_CREATE_ACTION,
    FLEET_SEALED_CREATE_RESULT,
    FLEET_SEALED_CREATE_TEXT,
    FLEET_SEALED_CREATE_TITLE,
    FLEET_SEALED_CREATE_USAGE,
    FLEET_UNLOCK_NO_READER_TEXT,
    FLEET_UNLOCK_NO_START_TEXT,
    FLEET_UNLOCK_REFUSED_TEXT,
    FLEET_UNLOCK_SEALED_TEXT,
    FLEET_UNLOCK_WIRES_FORMAT,
    FLEET_UNLOCKED_FORMAT,
    HISTORY_TAB,
    INSPECTOR_TAB,
    ISOLATED_TABS,
    LIVE_TAB,
    PAPER_TAB,
    SIM_TAB,
    STATUS_TAB,
    SWARM_TAB,
    TAB_TOOLTIPS,
    about_text,
    api_pill_tooltip,
    header_strip_reads_paper,
    header_strip_reads_sim,
)
from .main_tabs import main_window_surface as window_surface
from .main_tabs.trading_tab_surface import (
    PLACEHOLDER_TAB_TITLE,
    PLACEHOLDER_TAB_TOOLTIP,
    exchange_display_name,
    venue_tab_tooltip,
)


from .table_cells import (
    _AMMO_FOLD,
    _AMMO_NEUTRAL,
    _AMMO_SCRUM,
    _MANUAL_FIRE_DUST_PCT,
    _STALE_MARKER,
    _ammo_price_pool,
    _compose_ammo_cell,
    _compose_table_target_denom_cell,
    _fresh_display_price,
)
from ..exchange.fleet_clock import BLOCK_WAIT_S

logger = logging.getLogger("acervator.gui")

#: Milliseconds between two runs of the dashboard timer, which redraws only while no
#: ``FLEET_REFRESHED_TOPIC`` block landed within ``FLEET_REFRESH_LAPSE_S``.
UNFED_REFRESH_MS = 2000
FLEET_REFRESH_LAPSE_S = BLOCK_WAIT_S

#: The ``ReadSlot`` names of the window's reads; the pairs and the market record keep one for each exchange.
CHART_SLOT = "chart"
CURRENCY_SLOT = "currency rates"
PAIRS_SLOT_FORMAT = "pairs of {eid}"
MARKET_RECORD_SLOT_FORMAT = "market record of {eid}"

#: A chart read asks the venue, then the public source.
CHART_READ_CALLS = 2
#: A currency read asks two prices of each exchange.
CURRENCY_READ_CALLS = 2
#: The time of two calls holds one call of a pairs reading and its wait for a free place.
PAIRS_READ_CALLS = 2
#: The time of one call holds each call of a market record read, its mark moving at each answer.
MARKET_RECORD_READ_CALLS = 1

#: The route a broker publishing a paper one opens on, which chooses the paper
#: host in ``AlpacaConnector.connect``. A key reaches one host only, paper or
#: live, and ``broker_paper_route`` False drops this to a live session because
#: the paper host does not exist.
BROKER_SESSION_PAPER = True

#: Why ``_open_broker_session`` refused before reaching the venue.
NO_BROKER_CREDENTIAL = "no API credentials are stored"
VENUE_NOT_STORED = "Settings no longer holds this venue, so the bot stays stopped"
#: The refusal a broker call past ``CONNECT_LIMIT_SEC`` gives ``_connect_broker_for_bot``.
BROKER_CALL_UNANSWERED_FORMAT = "no answer in {limit:g}s"

#: The status line a Start writes while ``_venue_start_on_way`` holds that bot's start.
START_ON_WAY_FORMAT = "Bot {bot_id} is already starting: it waits for {venue}."
#: The status line ``_end_venue_starts`` writes for each start it ends.
START_ENDED_FORMAT = (
    "Bot {bot_id}: its start waited for {venue} and ended: {reason}. "
    "Nothing was started."
)
#: The reasons ``_end_venue_starts`` names: a press, a lock, a venue removal, a close.
PRESS_ENDS_START_FORMAT = "{command} was pressed"
FLEET_LOCK_ENDS_START = "the fleet was locked"
VENUE_RELEASE_ENDS_START = "the venue was disconnected"
WINDOW_CLOSE_ENDS_START = "the window closed"
NO_BOT_CREATED = "No bot was created."

#: The branches ``_on_bot_command`` and ``run_fleet_sequence`` pass for a bot
#: whose exchange ``api_access_required`` names.
ACCESS_GATED_BRANCHES = (START_COMMAND, RESTART_COMMAND)
API_ACCESS_LINE_FORMAT = (
    "Bot {bot_id}: {required}. {venue} has no stored API keys in Settings, "
    "so the bot stays as it is."
)
#: The Trading Gate Activity line each answer to ``MainWindow._offer_released_starts``
#: writes.
OFFER_STARTED_FORMAT = "{venue} has API keys: starting {bots}."
OFFER_DECLINED_FORMAT = (
    "{venue} has API keys: {bots} stay Idle until Start or Start All."
)

#: What the status log carries for a venue the sync keeps off ``remove_refusal``.
VENUE_KEPT_FORMAT = "{why} Its tab and connection stay."
KEY_WAITS_FORMAT = "{venue}: the new key takes effect at each live bot's next Start."

#: What the status log carries while the configuration window opens for a bot
#: whose venue holds no stored connection yet.
CONNECTION_WANTED_FORMAT = (
    "{venue} has no stored connection for the {sector} sector. Opening the "
    "configuration window."
)

#: What the status log carries when no configured venue serves the active class,
#: so +Bot never opens a wizard with an empty venue list.
NO_MATCHING_VENUE_LOG = (
    "No configured venue serves this asset class. "
    "Add one from this class's +Exchange button first."
)
#: The line a +Bot or an adopt asked for a venue the wizard does not offer leaves.
UNOFFERED_VENUE_LOG_FORMAT = (
    "No configured exchange named {exchange_id} serves this asset class, so "
    "the Bot Wizard does not open. Add it from this class's +Exchange button."
)


#: The window's own floor, the figure it held before the header strip's own
#: floor was read here. ``window_min_w_px`` takes whichever of the two is wider.
WINDOW_MIN_W_PX = 1400
WINDOW_MIN_H_PX = 900


def _main_tab_book_class() -> type:
    """The main tab book class the running variant draws, Qt or React."""
    from .variant_surface import MAIN_TAB_BOOK, surface_class

    return surface_class(MAIN_TAB_BOOK)


try:
    from PySide6.QtWidgets import (
        QMainWindow,
        QLabel,
        QPushButton,
        QStatusBar,
        QGroupBox,
        QPlainTextEdit,
        QMessageBox,
    )
    from PySide6.QtCore import Qt, QTimer, Signal, Slot
    from PySide6.QtGui import QIcon

    from .main_tabs.bot_swarm_tab import BotSwarmTabMixin
    from .main_tabs.charts_tab import ChartsTabMixin
    from .main_tabs import class_filter_surface as _class_filter
    from .main_tabs.class_filter_tab import ClassFilterTabMixin
    from .main_tabs.console_tab import ConsoleTabMixin
    from .main_tabs import header_strip_surface
    from .main_tabs.header_strip import HeaderStripMixin, SectorUnknown
    from .main_tabs.history_tab import HistoryTabMixin
    from .main_tabs.market_inspector_tab import MarketInspectorTabMixin
    from .main_tabs.paper_trader_tab import PaperTraderTabMixin
    from .main_tabs.privacy_slot import PrivacySlotMixin
    from .main_tabs.retired_tabs import RetiredTabsMixin
    from .main_tabs.simulator_tab import SimulatorTabMixin
    from .main_tabs.system_status_tab import SystemStatusTabMixin
    from .main_tabs.trading_tab import TradingTabMixin
    from .widgets.api_tester_tab import APITesterTab
    from .main_tabs import indicator_panel_surface as _ivp_surface
    from .widgets.bot_selection import (
        BotListPanelLink as _BotListPanelLink,
        _reanchor_bot_selection,
        _select_row_for_bot,
    )
    from .widgets.bot_status_table import SCRUMMING_COLUMNS, BotStatusTable
    from .widgets.dashboard_stat_card import StatCard
    from .widgets.exchange_tab import ExchangeTab
    from .widgets.extractor_bot_table import EXTRACTOR_COLUMNS, ExtractorBotTable
    from .widgets.notification_spool import NotificationSpool
    from .widgets.placeholder_exchange import _PlaceholderExchange
    from .widgets.privacy_dot import PrivacyDot
    from .widgets.pulse_manager import PULSE_CSS, PulseManager
    from .widgets.spendable_profits import SpendableProfitsWidget
    from .widgets.status_log import StatusLog
    from .widgets.trade_charts_tab import TradeChartsTab
    from .tooltips import set_description

    _HAS_QT = True
except ImportError:
    _HAS_QT = False

__all__ = [
    "APITesterTab",
    "BROKER_SESSION_PAPER",
    "BotStatusTable",
    "EXTRACTOR_COLUMNS",
    "ExchangeTab",
    "ExtractorBotTable",
    "MainWindow",
    "NotificationSpool",
    "PULSE_CSS",
    "PrivacyDot",
    "PulseManager",
    "SCRUMMING_COLUMNS",
    "SpendableProfitsWidget",
    "StatCard",
    "StatusLog",
    "TradeChartsTab",
    "_AMMO_FOLD",
    "_AMMO_NEUTRAL",
    "_AMMO_SCRUM",
    "_MANUAL_FIRE_DUST_PCT",
    "_PlaceholderExchange",
    "_STALE_MARKER",
    "_ammo_price_pool",
    "_compose_ammo_cell",
    "_compose_table_target_denom_cell",
    "_fresh_display_price",
    "_reanchor_bot_selection",
    "_select_row_for_bot",
]


if _HAS_QT:

    def window_min_w_px() -> int:
        """The narrowest the window opens at, holding the header strip whole.

        The wider of ``WINDOW_MIN_W_PX`` and
        ``header_strip_surface.window_min_w``, which is the one declaration of
        what the top row's own slots need.
        """
        return max(WINDOW_MIN_W_PX, header_strip_surface.window_min_w())

    def _set_console_paused(window: MainWindow, *, paused: bool) -> None:
        """Set `window._console_paused`; `_drain_signals` reads it before rendering."""
        window._console_paused = bool(paused)

    def _draw_signal_gap_marker(
        view: QPlainTextEdit,
        *,
        skipped: int,
        path: object,
    ) -> int:
        """Draw a marker naming `path` in `view`; returns 1, or 0 if `skipped <= 0`."""
        if skipped <= 0:
            return 0
        from html import escape as _esc

        text = window_surface.signal_gap_marker_text(skipped, path)
        view.appendHtml(
            "<span "
            f'style="color:{ds.MAIN_HIGHLIGHT_AMBER_TEXT};background-color:{ds.MAIN_HIGHLIGHT_AMBER}">'
            f"{_esc(text)}</span>"
        )
        return 1

    from .fleet_creation import FleetCreationMixin
    from .main_tabs.venue_tree import VenueTreeMixin

    class MainWindow(
        ClassFilterTabMixin,
        BotSwarmTabMixin,
        ChartsTabMixin,
        ConsoleTabMixin,
        FleetCreationMixin,
        HeaderStripMixin,
        HistoryTabMixin,
        MarketInspectorTabMixin,
        PaperTraderTabMixin,
        PrivacySlotMixin,
        RetiredTabsMixin,
        SimulatorTabMixin,
        SystemStatusTabMixin,
        TradingTabMixin,
        VenueTreeMixin,
        QMainWindow,
    ):

        # Annotated only: `_drain_signals` reads it by `getattr`, default False.
        _console_paused: bool

        # Annotated only: `fleet_locked` reads it by `getattr`, default False.
        _fleet_locked: bool

        #: One API Interaction Log entry, crossed to the GUI thread for `_on_api_event`.
        apiEntryLogged = Signal(object)  # noqa: N815 - Qt signal name

        #: One bridge press, crossed to the GUI thread for `_run_live_press`.
        livePressAsked = Signal(str, object)

        #: One landed fleet block, crossed to the GUI thread for `_refresh_dashboard`.
        fleetRefreshed = Signal()

        def __init__(self, bot_manager=None, settings_manager=None, parent=None):
            super().__init__(parent)
            self.setWindowTitle("Acervator v" + __version__ + "")
            self.setAccessibleName(window_surface.WINDOW_ACCESSIBLE_NAME)
            self.setMinimumSize(window_min_w_px(), WINDOW_MIN_H_PX)
            self._bot_manager = bot_manager
            self._settings = settings_manager
            self._exchange_tabs: dict[str, ExchangeTab] = {}
            self._bus = get_event_bus()
            self._async_loop = None
            self._exchange_connectors: dict[str, object] = {}
            # The BrokerExchange held for each broker venue, keyed by venue id.
            # The broker itself stays in _exchange_connectors, which
            # _held_broker, _live_connector and the two connector pumps read.
            self._broker_exchanges: dict[str, object] = {}

            try:
                from .buy_confirmation_dialog import get_broker as _get_bcd_broker

                self._buy_confirmation_broker = _get_bcd_broker()
            except Exception as _bcd_exc:
                logger.warning(
                    "buy confirmation broker init failed: %s; "
                    "buys requiring confirmation will fail-closed.",
                    _bcd_exc,
                )
                self._buy_confirmation_broker = None

            from ..trading.risk_manager import RiskManager
            from ..core.notifications import get_notification_manager

            self._risk_manager = RiskManager(bot_manager)
            self._notif_manager = get_notification_manager()

            self._bus.subscribe("bot.log", self._on_bot_log)
            self._bus.subscribe("wire.created", self._on_wire_created)
            self._bus.subscribe("ai.feedback", self._on_ai_feedback)
            self._bus.subscribe("trade.filled", self._on_trade_filled_sfx)
            from ..exchange.fleet_clock import FLEET_REFRESHED_TOPIC

            self._bus.subscribe(FLEET_REFRESHED_TOPIC, self._on_fleet_refreshed)
            from collections import deque as _deque

            self._error_log_buffer: _deque = _deque(maxlen=200)
            self._bus.subscribe("bot.error", self._on_bot_error_for_log)
            self.livePressAsked.connect(self._run_live_press)

            icon_path = Path(__file__).parent.parent.parent / "resources" / "icon.ico"
            if icon_path.exists():
                self.setWindowIcon(QIcon(str(icon_path)))

            self._setup_menu()
            self._setup_ui()
            self._setup_bot_list_link()
            self._setup_status_bar()
            self._setup_refresh_timer()
            self._setup_market_record_timer()
            self._setup_pulse()
            self._setup_tooltips()

            self._init_live_monitor()

            self._status_log.log("Acervator v" + __version__ + " started.", "success")
            logger.info(
                "Acervator v"
                + __version__
                + " — Console logging active. All system messages appear here."
            )
            self._report_stored_credentials_on_startup()

        def _setup_bot_list_link(self) -> None:
            """Tie the bot lists and the Indicator Voting Panel to one bot.

            ``BotListPanelLink.row_selected`` is what every venue tab reports
            a row press to, and ``panel_selected`` reads the panel's own
            ``indicator.bot_selected`` topic back the other way.
            """
            panel = getattr(self, "_indicator_panel", None)
            self._bot_list_link = (
                None
                if panel is None
                else _BotListPanelLink(panel, self._bot_list_hosts)
            )
            if self._bot_list_link is None:
                logger.warning(
                    "BOT LIST: no Indicator Voting Panel, so a row press "
                    "moves no panel"
                )
                return
            self._bus.subscribe(
                _ivp_surface.BOT_SELECTED_TOPIC, self._bot_list_link.panel_selected
            )
            self._bus.subscribe(_ivp_surface.BOT_SELECTED_TOPIC, self._draw_cycle_time)

        def _bot_list_hosts(self) -> list:
            """Every venue tab that draws a bot list, on every layer of ``_class_layers``."""
            layers = (getattr(self, "_class_layers", None) or {}).values()
            return [tab for held in layers for tab in held["exchange_tabs"].values()]

        def _on_bot_row_selected(self, bot_id: str) -> str:
            """Draw the pressed bot on the panel and redraw the React page.

            Every venue tab calls this, so the window does not wait for the
            next refresh tick to show what the operator just pressed.
            """
            if self._bot_list_link is None:
                return ""
            found = self._bot_list_link.row_selected(bot_id)
            self._publish_votes()
            return found

        def _selected_bot(self) -> str:
            """The bot ``_bot_list_link`` holds, the one every bot list highlights, else empty."""
            link = getattr(self, "_bot_list_link", None)
            return "" if link is None else link.bot_id

        def _draw_cycle_time(self, event: object = None) -> str:
            """Draw CYCLE TIME from ``_strip_stats`` and ``_strip_statuses`` for ``_selected_bot``, and answer its text."""
            del event
            line = (getattr(self, "_stat_cards", None) or {}).get(
                header_strip_surface.CYCLE_TIME_KEY
            )
            if line is None:
                return ""
            text = header_strip_surface.cycle_time_text(
                getattr(self, "_strip_stats", None),
                self._selected_bot(),
                getattr(self, "_strip_statuses", None),
            )
            line.set_value(text)
            return text

        def _seed_panel_for(self, bot_id: str, symbol: str, ta_timeframe: str) -> str:
            """Draw a created bot on the Voting Panel and each venue's bot list, highlight the panel's bot there, and draw CYCLE TIME."""
            self._indicator_panel.update_bot_list(self._bot_manager.list_bots())
            self._indicator_panel.force_refresh(
                bot_id=bot_id, symbol=symbol, ta_timeframe=ta_timeframe
            )
            for eid, tab in self._exchange_tabs.items():
                tab.update_bots(self._venue_statuses(eid))
            link = getattr(self, "_bot_list_link", None)
            shown = "" if link is None else link.panel_moved(link.bot_id)
            self._draw_cycle_time()
            self._publish_votes()
            return shown

        def set_async_loop(self, loop) -> None:
            """Store the asyncio loop `main.py` runs every coroutine on, with no read held from an earlier one."""
            self._end_reads()
            self._async_loop = loop

        def _setup_menu(self) -> None:
            menu_bar = self.menuBar()
            file_menu = menu_bar.addMenu("&File")
            file_menu.addAction("&Settings", self._open_settings)
            file_menu.addAction("&Reset All Settings", self._reset_settings)
            file_menu.addSeparator()
            file_menu.addAction("E&xit", self.close)
            exchange_menu = menu_bar.addMenu("&Exchange")
            from .main_tabs.settings_dialog_surface import ADD_EXCHANGE_MENU_ROUTE

            exchange_menu.addAction(
                "&Add Exchange", lambda: self._add_exchange(ADD_EXCHANGE_MENU_ROUTE)
            )
            theme_menu = menu_bar.addMenu("&Theme")
            from .theme_engine import THEMES

            for name, tokens in THEMES.items():
                theme_menu.addAction(
                    tokens.display_name,
                    lambda n=name: self._switch_theme(n, self._stored_accent()),
                )
            help_menu = menu_bar.addMenu("&Help")
            help_menu.addAction("&About", self._show_about)

        def _timed_build_step(self, name: str, step):
            """Run ``step``, log the seconds it took, and return what ``step`` returned.

            ``_setup_ui`` calls it for every tab, so each tab names its own
            share of the window's construction.
            """
            started = time.perf_counter()
            try:
                return step()
            finally:
                logger.info(
                    "Startup build: %s took %.3fs",
                    name,
                    time.perf_counter() - started,
                )

        def _setup_ui(self) -> None:
            construction_started = time.perf_counter()
            main_layout = self._timed_build_step(
                "header strip", self._build_header_strip
            )

            self._main_tabs = _main_tab_book_class()()
            self._main_tabs.setMovable(True)

            self._timed_build_step(LIVE_TAB, self._build_trading_tab)
            self._timed_build_step(CHARTS_TAB, self._build_charts_tab)
            self._timed_build_step(SWARM_TAB, self._build_bot_swarm_tab)
            self._timed_build_step(INSPECTOR_TAB, self._build_market_inspector_tab)
            self._timed_build_step(SIM_TAB, self._build_simulator_tab)
            self._timed_build_step(
                "retired tab sentinels", self._install_retired_tab_sentinels
            )
            self._timed_build_step(HISTORY_TAB, self._build_history_tab)
            self._timed_build_step(CONSOLE_TAB, self._build_console_tab)
            self._timed_build_step(PAPER_TAB, self._build_paper_trader_tab)
            self._timed_build_step(STATUS_TAB, self._build_system_status_tab)
            self._timed_build_step("inactive tabs", self._add_inactive_tabs)

            logger.info(
                "Startup build: every tab took %.3fs in all",
                time.perf_counter() - construction_started,
            )

            self._reorder_main_tabs(list(BAR_TAB_ORDER))
            self._describe_main_tabs()

            self._main_tabs.currentChanged.connect(self._on_main_tab_changed)
            self._main_tabs.tabBar().tabMoved.connect(self._on_main_tab_moved)

            main_layout.addWidget(self._main_tabs, 1)
            self._build_privacy_slot()
            self._apply_asset_class()

        def _add_inactive_tabs(self) -> None:
            """Append each ``INACTIVE_TABS`` label over an empty ``QLabel``, a tab no press opens."""
            for name in window_surface.INACTIVE_TABS:
                at = self._main_tabs.addTab(QLabel(), name)
                self._main_tabs.setTabEnabled(at, False)

        def _on_main_tab_moved(self, _from: int, _to: int) -> None:
            """Queue ``_join_inactive_tabs`` behind the move the bar just made."""
            QTimer.singleShot(0, self._join_inactive_tabs)

        def _join_inactive_tabs(self) -> None:
            """Put each ``INACTIVE_TABS`` label back right after the one before it."""
            labels = [
                self._main_tabs.tabText(at) for at in range(self._main_tabs.count())
            ]
            joined = window_surface.joined_tabs(labels)
            if joined != labels:
                self._reorder_main_tabs(joined)

        def _describe_main_tabs(self) -> None:
            """Give each main tab the ``TAB_TOOLTIPS`` sentence its label names."""
            for at in range(self._main_tabs.count()):
                label = self._main_tabs.tabText(at)
                if label in TAB_TOOLTIPS:
                    set_description(self._main_tabs, TAB_TOOLTIPS[label], at)

        def _reorder_main_tabs(self, desired: list[str]) -> None:
            """Move each label in ``desired`` to the next slot; unlisted tabs stay put.

            A label no tab carries takes no slot, so a tab that failed to build
            leaves the labels after it in ``desired`` order.
            """
            tab_bar = self._main_tabs.tabBar()
            target_idx = 0
            for name in desired:
                if target_idx >= self._main_tabs.count():
                    break
                for cur_idx in range(target_idx, self._main_tabs.count()):
                    if self._main_tabs.tabText(cur_idx) == name:
                        if cur_idx != target_idx:
                            tab_bar.moveTab(cur_idx, target_idx)
                        target_idx += 1
                        break

        def _on_main_tab_changed(self, index: int) -> None:
            """Hide the header strip on the isolated tabs; refresh History if stale."""
            try:
                tab_name = self._main_tabs.tabText(index)
            except (AttributeError, RuntimeError) as tab_name_exc:
                logger.debug(
                    "main tab name unreadable, the header strip is left as "
                    "it was: %s",
                    tab_name_exc,
                )
                return
            self._show_privacy_slot(tab_name)
            isolated_tabs = set(ISOLATED_TABS)
            container = getattr(self, "_header_strip_container", None)
            if container is not None:
                container.setVisible(tab_name not in isolated_tabs)
            try:
                self._refresh_header_strip()
            except Exception as _strip_exc:
                logger.debug("header strip refresh on tab change: %s", _strip_exc)

            if tab_name == HISTORY_TAB:
                hist = getattr(self, "_history_tab", None)
                if hist is not None:
                    try:
                        hist.follow_store()
                    except (AttributeError, RuntimeError) as _hexc:
                        logger.debug(
                            "History store read on tab-activate skipped: %s", _hexc
                        )

        def _drain_signals(self) -> None:
            """Render sink records past `_signal_seq`, keeping the newest 200."""
            try:
                # Counts invocations, not records: a quiet sink is not a stopped timer.
                self._signal_drain_ticks = getattr(self, "_signal_drain_ticks", 0) + 1
                if getattr(self, "_console_paused", False):
                    return
                view = getattr(self, "_signal_view", None)
                if view is None:
                    return
                from html import escape as _esc

                from src.core.signal_contract import get_sink, render

                sink = get_sink()
                if sink is None:
                    return
                new = sink.since(getattr(self, "_signal_seq", 0))
                if not new:
                    return
                self._signal_seq = new[-1].seq
                # The watermark passed all of `new`, including what the slice drops.
                _shown = new[-200:]
                _skipped = len(new) - len(_shown)
                self._signal_read = getattr(self, "_signal_read", 0) + len(new)
                self._signal_slice_dropped = (
                    getattr(self, "_signal_slice_dropped", 0) + _skipped
                )
                self._signal_rendered = getattr(self, "_signal_rendered", 0)
                # Drawn above the slice: skipped records are older than the 200 below.
                self._signal_markers = getattr(
                    self, "_signal_markers", 0
                ) + _draw_signal_gap_marker(view, skipped=_skipped, path=sink.path)
                for r in _shown:
                    if r.ok is True:
                        mark, colour = "OK  ", ds.SUCCESS
                    elif r.ok is False:
                        mark, colour = "FAIL", ds.ERROR
                    else:
                        mark, colour = "--  ", ds.STATUS_NEUTRAL
                    # `appendHtml` parses its input, so an unescaped `<` is swallowed.
                    exp = (
                        ""
                        if r.expected is None
                        else f"  exp={_esc(render(r.expected))}"
                    )
                    view.appendHtml(
                        f'<span style="color:{colour}">{mark}</span> '
                        f'<span style="color:{ds.MAIN_LOG_NAME}">{_esc(r.name)}</span>'
                        f'<span style="color:{ds.MAIN_LOG_SITE}"> {_esc(r.site)}</span>'
                        f'<span style="color:{ds.TEXT_LOG_MINT}">  '
                        f"got={_esc(render(r.actual))}{exp}</span>"
                    )
                    # Incremented after the append, so a raise leaves the count true.
                    self._signal_rendered += 1
            except Exception as exc:
                logger.debug("signal drain failed: %s", exc)

        def _toggle_console_pause(self) -> None:
            """Pause or resume the log pane and the signals drain together."""
            paused = self._console_pause_btn.isChecked()
            _set_console_paused(self, paused=paused)
            handler = getattr(self, "_console_log_handler", None)
            if handler is None:
                return
            import contextlib
            import time as _pause_clock

            # Read before resume drains it; an empty QPlainTextEdit reports one block.
            _console = getattr(self, "_console", None)
            _held = 0
            _dropped = 0
            _before = 0
            try:
                _held = int(handler.buffered_count())
                _dropped = int(getattr(handler, "_buffer_dropped", 0))
                if _console is not None:
                    _before = (
                        0
                        if _console.document().isEmpty()
                        else int(_console.blockCount())
                    )
            except (AttributeError, RuntimeError, TypeError, ValueError) as pause_exc:
                logger.debug(
                    "console pause counts not read, the read-back reports "
                    "nothing: %s",
                    pause_exc,
                )
                _console = None
            _t0 = _pause_clock.monotonic()
            handler.set_paused(paused)
            _elapsed = _pause_clock.monotonic() - _t0
            # Read back before the button text and the label change.
            _after = -1
            if _console is not None:
                with contextlib.suppress(Exception):
                    _after = int(_console.blockCount())
            if paused:
                self._console_pause_btn.setText("▶  Resume")
                self._console_pause_indicator.setText("PAUSED · 0 buffered")
                self._console_pause_refresh.start()
            else:
                self._console_pause_btn.setText("⏸  Pause")
                self._console_pause_indicator.setText("")
                self._console_pause_refresh.stop()
            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _co_emit

                _co_emit(
                    "console.14.004.postcondition.pause_quiets_both_panes",
                    actual=bool(getattr(self, "_console_paused", False)),
                    expected=paused,
                    context={
                        "log_pane_paused": bool(getattr(handler, "_paused", False)),
                        "button_checked": paused,
                        "buffered": _held,
                    },
                )
            if not paused and _after >= 0 and _console is not None:
                with contextlib.suppress(Exception):
                    from src.core.signal_contract import emit as _co_emit

                    _co_emit(
                        "console.14.005.postcondition.pause_buffer_delivered",
                        actual=_after,
                        expected=max(_before + _held + (1 if _dropped else 0), 1),
                        duration=_elapsed,
                        context={
                            "held": _held,
                            "dropped_at_cap": _dropped,
                            "buffer_cap": int(getattr(handler, "_buffer_max", 0)),
                            "blocks_before": _before,
                            "max_blocks": int(_console.maximumBlockCount()),
                        },
                    )

        def _refresh_console_pause_indicator(self) -> None:
            """Show the buffered count in `_console_pause_indicator` while paused."""
            handler = getattr(self, "_console_log_handler", None)
            if handler is None or not handler._paused:
                return
            n = handler.buffered_count()
            cap = handler._buffer_max
            dropped = handler._buffer_dropped
            if dropped > 0:
                msg = f"PAUSED · {n} buffered (cap {cap}, {dropped} dropped)"
            else:
                msg = f"PAUSED · {n} buffered (cap {cap})"
            self._console_pause_indicator.setText(msg)

        def _emit_console_health(self) -> None:
            """Emit the three console.14 invariants over read, rendered and blocks."""
            try:
                view = getattr(self, "_signal_view", None)
                if view is None:
                    return
                import contextlib

                from src.core.signal_contract import emit as _co_emit

                _ticks = getattr(self, "_signal_drain_ticks", 0)
                _seen = getattr(self, "_signal_health_ticks_seen", 0)
                # Advanced every call, so `console.14.003` compares `_ticks` to `_seen`.
                self._signal_health_ticks_seen = _ticks
                _read = getattr(self, "_signal_read", 0)
                _rendered = getattr(self, "_signal_rendered", 0)
                _markers = getattr(self, "_signal_markers", 0)
                _blocks = int(view.blockCount())
                _cap = int(view.maximumBlockCount())
                _timer = getattr(self, "_signal_timer", None)
                _look = getattr(self, "_console_health_timer", None)
                # An empty QPlainTextEdit reports one block; a gap marker adds one.
                _want = max(_rendered + _markers, 1)
                if _cap > 0:
                    _want = min(_want, _cap)
                with contextlib.suppress(Exception):
                    _co_emit(
                        "console.14.001.invariant.records_rendered",
                        actual=_rendered,
                        expected=_read,
                        every=30.0,
                        context={
                            "lost_to_slice": getattr(self, "_signal_slice_dropped", 0),
                            "slice_cap": 200,
                            "watermark": getattr(self, "_signal_seq", 0),
                            "drain_ticks": _ticks,
                        },
                    )
                with contextlib.suppress(Exception):
                    _co_emit(
                        "console.14.002.invariant.view_holds_rendered",
                        actual=_blocks,
                        expected=_want,
                        every=30.0,
                        context={
                            "evicted": max(0, _rendered + _markers - _blocks),
                            "max_blocks": _cap,
                            "rendered": _rendered,
                            "gap_markers": _markers,
                        },
                    )
                with contextlib.suppress(Exception):
                    _co_emit(
                        "console.14.003.invariant.drain_alive",
                        actual=bool(_ticks - _seen > 0),
                        expected=True,
                        every=30.0,
                        context={
                            "ticks_since_last_look": _ticks - _seen,
                            "drain_timer_active": bool(
                                _timer is not None and _timer.isActive()
                            ),
                            "drain_interval_ms": (
                                int(_timer.interval()) if _timer is not None else 0
                            ),
                            "look_interval_ms": (
                                int(_look.interval()) if _look is not None else 0
                            ),
                        },
                    )
            except Exception as exc:
                logger.debug("console health emit failed: %s", exc)

        def _setup_status_bar(self) -> None:
            from ..exchange.api_load_monitor import get_load_monitor

            status = QStatusBar()
            status.showMessage("Ready")

            # Worst-case calls per minute on the busiest connected exchange.
            self._api_load_label = QLabel("API: —")
            self._api_load_label.setStyleSheet(
                f"color: {ds.CARD_METRIC_LABEL}; font-size: 10px; padding: 0 8px; "
                "font-family: Consolas;"
            )
            set_description(
                self._api_load_label, api_pill_tooltip(get_load_monitor().safety_pct)
            )
            status.addPermanentWidget(self._api_load_label)

            self._ai_monitor_label = QLabel("AI: OFF")
            self._ai_monitor_label.setStyleSheet(
                f"color: {ds.TEXT_PLACEHOLDER}; font-size: 10px; padding: 0 8px; "
                "font-family: Consolas;"
            )
            status.addPermanentWidget(self._ai_monitor_label)

            if self._settings:
                ai_cfg = self._settings.get("ai_monitor", {})
                self._draw_ai_monitor_pill(
                    bool(ai_cfg.get("enabled") and ai_cfg.get("api_key"))
                )

            self.setStatusBar(status)

        # Class attributes: one ThrottledFault per pump, shared by every MainWindow.
        from ..exchange.fetch_stall import FetchStallReport
        from ..exchange.lazy_singleton import ThrottledFault

        # One report for the fleet, shared by every MainWindow.
        _fetch_stall_report = FetchStallReport()

        _currency_pump_fault = ThrottledFault(
            "the currency rate pump",
            "The BTC/USD and ETH/USD rates on the dashboard, and the "
            "satoshi and wei prices derived from them, will stop "
            "updating.",
        )
        _scout_pump_fault = ThrottledFault(
            "the market pairs scout pump",
            "Cross-pair readings on the dashboard and in the Bot "
            "Details Status tab will stop updating.",
        )
        # logger.debug reaches no crash-log writer; note_failure emits at ERROR.
        _tab_bots_fault = ThrottledFault(
            "the exchange tab bot list",
            "Every bot row on each exchange tab keeps its last figures and "
            "stops refreshing.",
        )
        _tab_privacy_fault = ThrottledFault(
            "the exchange tab privacy button",
            "The privacy button on each exchange tab stops following the "
            "privacy mode it is set to.",
        )
        _chart_fetch_fault = ThrottledFault(
            "the asset chart candle fetch",
            "The Asset Charts tab keeps its last candles and stops refreshing.",
        )

        def _pump_currency_rates(self) -> None:
            """Ask for ``_read_currency_rates`` and push the monitor's snapshot to the voting panel."""
            try:
                from ..exchange.currency_rate_monitor import get_currency_monitor

                mon = get_currency_monitor()
                if mon is None:
                    return
                connectors = getattr(self, "_exchange_connectors", {}) or {}
                if connectors or self.fleet_locked():
                    self._schedule_coalesced(
                        CURRENCY_SLOT,
                        self._read_currency_rates(),
                        CURRENCY_READ_CALLS * max(1, len(connectors)),
                    )
                if hasattr(self, "_indicator_panel"):
                    self._indicator_panel.update_currency_rates(mon.snapshot())
                    self._publish_votes()
                self._currency_pump_fault.note_success()
            except Exception as exc:
                self._currency_pump_fault.note_failure(exc)

        async def _read_currency_rates(self) -> None:
            """Refresh CurrencyRateMonitor through the connectors held now, or ``_public_feed`` with none and ``fleet_locked`` True."""
            from ..exchange.currency_rate_monitor import get_currency_monitor

            mon = get_currency_monitor()
            if mon is None:
                return
            connectors = dict(getattr(self, "_exchange_connectors", {}) or {})
            if connectors:
                await mon.refresh_from_connectors(connectors)
            elif self.fleet_locked():
                await mon.refresh_from_feed(self._public_feed())

        def _public_feed(self):
            """The one keyless ``LiveFeedSource`` a locked window reads the rate strip through."""
            held = getattr(self, "_locked_feed", None)
            if held is None:
                from ..paper.live_feed_source import LiveFeedSource

                held = LiveFeedSource()
                self._locked_feed = held
            return held

        def _feed_locked_price_screens(self) -> None:
            """Feed the Charts ATA-SMP list and the rate strip while ``fleet_locked`` holds no bot.

            ``fetch_chart_data`` reads with no connector, so ``ChartDataFetcher`` asks no exchange.
            """
            try:
                self._charts_tab.update_charts([], bot_manager=self._bot_manager)
                self._schedule_coalesced(
                    CHART_SLOT, self._charts_tab.fetch_chart_data({}), CHART_READ_CALLS
                )
                self._chart_fetch_fault.note_success()
            except Exception as chart_fetch_exc:
                self._chart_fetch_fault.note_failure(chart_fetch_exc)
            self._pump_currency_rates()

        def _pump_market_pairs_scout(self) -> None:
            """Ask for one ``_read_market_pairs`` of each connected exchange."""
            try:
                from ..exchange.market_pairs_scout import get_scout

                scout = get_scout()
                if scout is None:
                    return
                for eid in list(getattr(self, "_exchange_connectors", {}) or {}):
                    self._schedule_coalesced(
                        PAIRS_SLOT_FORMAT.format(eid=eid),
                        self._read_market_pairs(eid),
                        PAIRS_READ_CALLS,
                        venue=eid,
                        mark=partial(scout.last_refresh, eid),
                    )
                self._scout_pump_fault.note_success()
            except Exception as exc:
                self._scout_pump_fault.note_failure(exc)

        async def _read_market_pairs(self, eid: str) -> None:
            """Wait for the ``reading`` MarketPairsScout makes of *eid*, and end it where this read ends first."""
            from ..exchange.market_pairs_scout import get_scout

            scout = get_scout()
            connector = (getattr(self, "_exchange_connectors", {}) or {}).get(eid)
            if scout is None or connector is None:
                return
            try:
                await scout.refresh_from_connectors({eid: connector})
                reading = scout.books[eid].reading
                if reading is not None:
                    await reading
            finally:
                book = scout.books.get(eid)
                if book is not None and book.reading is not None:
                    book.reading.cancel()

        def _report_fetch_stall(self) -> None:
            """Tell the Console when no exchange call has come back across the fleet.

            Reads ``MarketDataPool.slot_ages`` and the highest
            ``calls_per_minute`` of the connected exchanges, and hands both to
            ``fetch_stall.stall_seconds``.
            """
            from ..exchange.api_load_monitor import get_load_monitor
            from ..exchange.data_pool import get_data_pool
            from ..exchange.fetch_stall import stall_seconds

            connectors = getattr(self, "_exchange_connectors", {}) or {}
            if not connectors:
                return
            monitor = get_load_monitor()
            busiest_cpm = max(
                monitor.sample(eid).calls_per_minute for eid in connectors
            )
            freshest_age_s = get_data_pool().slot_ages().get("freshest_age_s")
            self._fetch_stall_report.note(stall_seconds(freshest_age_s, busiest_cpm))

        def _refresh_api_load_pill(self) -> None:
            """Set the API-load pill from the worst-loaded exchange of ``_api_samples``."""
            try:
                from ..exchange.api_load_monitor import get_load_monitor

                mon = get_load_monitor()
                samples = getattr(self, "_api_samples", None) or {}
                if not samples:
                    self._api_load_label.setText("API: —")
                    self._api_load_label.setStyleSheet(
                        f"color: {ds.CARD_METRIC_LABEL}; font-size: 10px; padding: 0 "
                        "8px; "
                        "font-family: Consolas;"
                    )
                    return
                from .main_tabs.main_window_surface import api_pill

                worst = max(samples.values(), key=lambda reading: reading.load_score)
                pill = api_pill(worst, mon.safety_pct)
                self._api_load_label.setText(pill["text"])
                self._api_load_label.setStyleSheet(pill["style"])
                set_description(self._api_load_label, api_pill_tooltip(mon.safety_pct))
            except Exception as _pill_exc:
                # Logged at debug: each dashboard refresh would flood a warning stream.
                logger.debug(
                    "API-load pill refresh skipped: %s: %s",
                    type(_pill_exc).__name__,
                    _pill_exc,
                )

        def _setup_refresh_timer(self) -> None:
            """Redraw the dashboard on each ``fleetRefreshed`` block, and on the ``UNFED_REFRESH_MS`` timer while
            no block landed within ``FLEET_REFRESH_LAPSE_S``."""
            self._fleet_refreshed_s = 0.0
            self.fleetRefreshed.connect(self._refresh_dashboard)
            self._timer = QTimer(self)
            self._timer.timeout.connect(self._refresh_unfed_dashboard)
            self._timer.start(UNFED_REFRESH_MS)
            self._setup_trading_timer()

        def _on_fleet_refreshed(self, event) -> None:
            """Note the landed block and cross it to the GUI thread, where every field redraws from it at once."""
            self._fleet_refreshed_s = time.monotonic()
            self.fleetRefreshed.emit()

        @Slot()
        def _refresh_unfed_dashboard(self) -> None:
            """``_refresh_dashboard`` while no fleet block landed within ``FLEET_REFRESH_LAPSE_S``."""
            if time.monotonic() - self._fleet_refreshed_s > FLEET_REFRESH_LAPSE_S:
                self._refresh_dashboard()

        def _setup_trading_timer(self) -> None:
            """Run ``_tick_trading_timer`` every ``TIMER_TICK_MS`` on a precise ``QTimer``."""
            self._timer_seen: Optional[float] = None
            self._trading_timer = QTimer(self)
            self._trading_timer.setTimerType(Qt.PreciseTimer)
            self._trading_timer.timeout.connect(self._tick_trading_timer)
            self._trading_timer.start(header_strip_surface.TIMER_TICK_MS)

        def _tick_trading_timer(self) -> None:
            """Draw the Trading Timer line and the Exchanges window's timer cells from one ``_live_fill_times`` read."""
            times = self._live_fill_times()
            self._tick_venue_tree(times)
            line = (getattr(self, "_stat_cards", None) or {}).get(
                header_strip_surface.TIMER_KEY
            )
            if line is None:
                return
            last_s, sector = self._trading_timer_fill(times)
            cell = header_strip_surface.timer_cell(
                last_s, sector, time.time(), getattr(self, "_timer_seen", None)
            )
            self._timer_seen = cell["seen"]
            line.set_value_skin(cell["skin"])
            line.set_value(cell["text"])

        def _live_fill_times(self) -> dict:
            """The live fleet's ``fill_times``, or none with no fleet."""
            reader = getattr(getattr(self, "_bot_manager", None), "fill_times", None)
            found = reader() if callable(reader) else None
            return found if isinstance(found, dict) else {}

        def _trading_timer_fill(self, times: dict) -> tuple:
            """The live fleet's ``newest_fill`` of ``times``, or ``(None, "")`` with Sim or Paper in front or no fleet."""
            if self._header_strip_reads_sim() or self._header_strip_reads_paper():
                return (None, "")
            reader = getattr(self._bot_manager, "newest_fill", None)
            found = reader(times) if callable(reader) else None
            if not isinstance(found, tuple) or len(found) != 2:
                return (None, "")
            return (found[0], found[1])

        def _setup_pulse(self) -> None:
            """Animate accent widgets with QGraphicsOpacityEffect on an 80 ms timer."""
            from PySide6.QtWidgets import QGraphicsOpacityEffect

            self._pulse_phase = 0.0
            self._pulse_effects: list[QGraphicsOpacityEffect] = []
            # Drop-shadow of each armed Fire button; `_pulse_tick` animates its blur.
            self._fire_glow_effects: list = []

            pulse_targets = [
                self._stat_cards["trades"],
                self._stat_cards["exchanges"],
                self._stat_cards["bots"],
                self._stat_cards["errors"],
                self._spendable_widget,
            ]
            for widget in pulse_targets:
                effect = QGraphicsOpacityEffect(widget)
                effect.setOpacity(1.0)
                widget.setGraphicsEffect(effect)
                self._pulse_effects.append(effect)

            self._pulse_timer = QTimer(self)
            self._pulse_timer.timeout.connect(self._pulse_tick)
            self._pulse_timer.start(80)

        def _register_fire_glow(self, effect) -> None:
            """Add `effect` to `_fire_glow_effects` and drop the deleted Qt objects."""
            # Calling a method on a deleted Qt object raises RuntimeError.
            live = []
            for e in self._fire_glow_effects:
                try:
                    _ = e.blurRadius()
                    live.append(e)
                except RuntimeError:
                    pass
                except Exception as glow_exc:
                    logger.debug("fire-glow effect probe failed: %s", glow_exc)
            live.append(effect)
            self._fire_glow_effects = live

        def _pulse_tick(self) -> None:
            self._pulse_phase += 0.05
            # Opacity swings 0.82 to 1.00.
            opacity = 0.91 + 0.09 * math.sin(self._pulse_phase)
            for effect in self._pulse_effects:
                try:  # noqa: SIM105
                    effect.setOpacity(opacity)
                except RuntimeError:
                    pass
            # Glow blur swings 12 to 22.
            import math as _math

            glow_blur = 17.0 + 5.0 * _math.sin(self._pulse_phase * 1.6)
            dead = []
            for effect in self._fire_glow_effects:
                try:
                    effect.setBlurRadius(glow_blur)
                except RuntimeError:
                    dead.append(effect)
                except Exception as glow_blur_exc:
                    logger.debug(
                        "glow blur refused by an unexpected failure, the "
                        "effect is dropped: %s",
                        glow_blur_exc,
                    )
                    dead.append(effect)
            if dead:
                self._fire_glow_effects = [
                    e for e in self._fire_glow_effects if e not in dead
                ]

        def refresh_all_privacy_widgets(self) -> None:
            """Call every privacy refresh hook on the slot button, cards, tabs and panels."""
            try:
                self._restyle_privacy_slot()
            except Exception as slot_exc:
                logger.debug("privacy slot restyle failed: %s", slot_exc)
            try:
                if (
                    hasattr(self, "_spendable_widget")
                    and self._spendable_widget is not None
                ):
                    self._spendable_widget.refresh_privacy_dots()
            except Exception as spendable_exc:
                logger.debug(
                    "spendable widget privacy refresh failed: %s",
                    spendable_exc,
                )
            for card in (getattr(self, "_stat_cards", None) or {}).values():
                try:
                    if hasattr(card, "refresh_privacy_dot"):
                        card.refresh_privacy_dot()
                except Exception as card_exc:
                    logger.debug("stat card privacy refresh failed: %s", card_exc)
            try:
                for tab in getattr(self, "_exchange_tabs", {}).values():
                    if hasattr(tab, "refresh_privacy_dots"):
                        tab.refresh_privacy_dots()
                    try:
                        if self._bot_manager and hasattr(tab, "exchange_id"):
                            tab.update_bots(self._venue_statuses(tab.exchange_id))
                            self._tab_bots_fault.note_success()
                    except Exception as tab_bots_exc:
                        self._tab_bots_fault.note_failure(tab_bots_exc)
            except Exception as tabs_exc:
                self._tab_privacy_fault.note_failure(tabs_exc)
            else:
                self._tab_privacy_fault.note_success()
            try:
                if (
                    hasattr(self, "_indicator_panel")
                    and self._indicator_panel is not None
                    and hasattr(self._indicator_panel, "refresh_privacy_dot")
                ):
                    self._indicator_panel.refresh_privacy_dot()
                    self._publish_votes()
            except Exception as panel_exc:
                logger.debug("indicator panel privacy refresh failed: %s", panel_exc)
            paper = getattr(
                getattr(self, "_paper_trader_tab", None),
                "refresh_privacy_widgets",
                None,
            )
            try:
                if callable(paper):
                    paper()
            except Exception as paper_exc:
                logger.debug("paper tab privacy refresh failed: %s", paper_exc)

        def _setup_tooltips(self) -> None:
            """Build `_abbreviation_tooltips` and rescan widgets every 5000 ms."""
            self._abbreviation_tooltips = {
                "P/L": "Profit / Loss - net gain or loss from closed trades",
                "P&L": "Profit and Loss - same as P/L",
                "Realised": "Realised P/L - profit/loss from positions that have been closed",
                "Locked": "Locked - value committed to open positions less than 30 days old",
                "Mature": "Mature - profits from positions filled 30+ days ago, safely withdrawable",
                "Spendable": "Spendable Profits - estimated expendable liquidity from mature positions",
                "Extended": "Extended Position - extra position created when accumulated profit reaches position size",
                "Scrumming": "Speculative Scrumming - TA-driven delta trading against a target balance",
                "Phantom": "Phantom Bot - shadow bot analyzing a different timeframe",
                "Folding": "Profit Folding - distributing realized sell profits back into buy positions",
                "Distribution": "Upward Distribution - distributing accumulated asset into sell positions",
                "TA": "Technical Analysis - mathematical indicators computed from price/volume data",
                "BB": "Bollinger Bands - volatility envelope 2 std deviations from a moving average",
                "MACD": "Moving Average Convergence Divergence - trend-following momentum indicator",
                "RSI": "Relative Strength Index - momentum oscillator measuring overbought/oversold (0-100)",
                "StochRSI": "Stochastic RSI - RSI applied to its own values, more sensitive to extremes",
                "EMA": "Exponential Moving Average - weighted average favoring recent data points",
                "SMA": "Simple Moving Average - arithmetic mean of prices over N periods",
                "Ichimoku": "Ichimoku Cloud - trend, momentum, and support/resistance indicator system",
                "Vortex": "Vortex Indicator - identifies trend direction and reversals using true range",
                "Slingshot": "Slingshot Entry - custom momentum signal detecting sharp directional moves",
                "TF": "Timeframe - candle duration (1m, 5m, 15m, 1h, 4h, 1d, 1w)",
                "OHLCV": "Open, High, Low, Close, Volume - the five data points per candle",
                "Vol": "Volume - total value traded in a given period",
                "Volat": "Volatility - measure of price variation; higher = more price movement",
                "API": "Application Programming Interface - how this app communicates with exchanges",
                "WS": "WebSocket - persistent bidirectional connection for real-time data",
                "CCXT": "CryptoCurrency eXchange Trading - library connecting to 100+ exchanges",
                "Bots": "Automated trading agents executing buy/sell strategies continuously",
                "IDLE": "Bot is created but not started. Click Start to begin.",
                "RUNNING": "Bot is actively monitoring the market and executing trades.",
                "PAUSED": "Bot is suspended. Open orders remain but no new trades.",
                "COOLDOWN": "Bot hit max errors and is waiting before retrying.",
                "Exch": "Exchange - cryptocurrency trading platform",
            }

            QTimer.singleShot(500, self._apply_abbreviation_tooltips)
            self._tooltip_timer = QTimer(self)
            self._tooltip_timer.timeout.connect(self._apply_abbreviation_tooltips)
            self._tooltip_timer.start(5000)

        def _apply_abbreviation_tooltips(self) -> None:
            """Set a tooltip on each QLabel, QPushButton and QGroupBox lacking one."""
            for label in self.findChildren(QLabel):
                self._describe_abbreviation(label, label.text())
            for btn in self.findChildren(QPushButton):
                self._describe_abbreviation(btn, btn.text())
            for gb in self.findChildren(QGroupBox):
                self._describe_abbreviation(gb, gb.title())

        def _describe_abbreviation(self, widget, text: str) -> None:
            """Describe ``widget`` by the first abbreviation ``text`` holds as a whole word.

            A widget already carrying a description, or holding no text, is left alone.
            """
            if not text or widget.toolTip():
                return
            for abbrev, explanation in self._abbreviation_tooltips.items():
                if re.search(r"(?<!\w)" + re.escape(abbrev) + r"(?!\w)", text):
                    set_description(widget, explanation)
                    return

        def _cross_api_event(self, entry: dict) -> None:
            """The `APIInteractionLog` listener: emit `apiEntryLogged`, which Qt
            queues onto the GUI thread for `_on_api_event` from any other thread."""
            self.apiEntryLogged.emit(entry)

        def _on_api_event(self, entry: dict) -> None:
            """Append one API entry to `_api_log_view`, refusing off-thread calls."""
            # Touching a widget off the GUI thread ends the process through Qt.
            import threading as _threading

            current = _threading.current_thread().name
            origin = entry.get("_thread_name", "unknown")
            if current != "MainThread":
                try:
                    from datetime import datetime as _dt

                    from src.core.log_paths import get_log_root

                    log_path = (
                        get_log_root()
                        / f"thread_violation_{_dt.now().strftime('%Y%m%d')}.log"
                    )
                    with open(log_path, "a", encoding="utf-8") as f:
                        f.write(
                            f"[{_dt.now().isoformat()}] _on_api_event "
                            f"called on thread={current} "
                            f"(origin={origin}) — REFUSED to avoid Qt "
                            f"qFatal. Entry action={entry.get('action')}.\n"
                        )
                except Exception:
                    # No widget is touched here: this branch runs on the wrong thread.
                    logger.exception(
                        "_on_api_event called on thread=%s "
                        "(origin=%s) - REFUSED to avoid Qt qFatal; "
                        "the thread_violation log file could not "
                        "be written",
                        current,
                        origin,
                    )
                return

            import time as _time

            ts = _time.strftime("%H:%M:%S", _time.localtime(entry["timestamp"]))

            from .main_tabs.main_window_surface import api_event_block

            block_text = api_event_block(entry, ts)
            self._push_live_tab({"api_lines": [block_text]})
            if getattr(self, "_api_log_paused", False):
                buf = self._api_log_pause_buffer
                buf.append(block_text)
                cap = self._api_log_pause_buffer_cap
                if len(buf) > cap:
                    del buf[: len(buf) - cap]
                return
            self._api_log_view.appendPlainText(block_text)
            sb = self._api_log_view.verticalScrollBar()
            if sb.value() >= sb.maximum() - 20:
                sb.setValue(sb.maximum())

        def _report_stored_credentials_on_startup(self) -> None:
            """Report each configured exchange's credential and its last answer.

            Reads the settings entries and the record
            ``src.exchange.credential_state`` keeps, then writes one line per
            exchange to the Trading Gate Activity, the notification spool and the API
            panel. No exchange is contacted: the record carries what the last
            authenticated call answered, which the fleet start placed about
            nine seconds into the previous launch.
            """
            from ..exchange.api_logger import get_api_log
            from ..exchange.credential_state import (
                CONNECTION_LOST,
                VALIDATED,
                recorded_at,
                recorded_state,
            )

            _log = get_api_log()

            exchanges = self._settings.list_exchanges() if self._settings else []
            if not exchanges:
                self._status_log.log(
                    "No exchanges configured. Go to Settings to add one.", "warning"
                )
                self._spool.notify("No exchanges configured.", "warning")
                _log.record(
                    exchange="app",
                    action="STARTUP_CHECK",
                    reason="Application launched, reading exchanges from settings",
                    result="No exchanges configured",
                    level="warning",
                    data_usage="User needs to add an exchange in Settings before creating bots",
                )
                return

            _log.record(
                exchange="app",
                action="STARTUP_CHECK",
                reason=f"Application launched, reading {len(exchanges)} exchange(s)",
                result=(
                    "Reading settings and the stored credential record. "
                    "No exchange is contacted."
                ),
                level="info",
                data_usage=(
                    "Each exchange is read for a stored API credential and "
                    "for what its last authenticated call answered"
                ),
            )

            self._status_log.log(
                f"Reading stored credentials for {len(exchanges)} exchange(s)...",
            )
            for exch in exchanges:
                eid = exch.get("exchange_id", "")
                has_key = bool(exch.get("api_key_enc", ""))
                if has_key:
                    state = recorded_state(eid)
                    stamp = recorded_at(eid)
                    when = (
                        f" at {time.strftime('%Y-%m-%d %H:%M', time.localtime(stamp))}"
                        if stamp
                        else ""
                    )
                    if state == VALIDATED:
                        line = f"credentials stored, accepted{when}"
                        level = "info"
                        result = f"The last credential check was accepted{when}."
                        usage = (
                            "Read from the stored record, not from the venue. "
                            "Only a venue answering an authenticated call "
                            "records this. A check of the credential's format "
                            "alone does not."
                        )
                    elif state == CONNECTION_LOST:
                        line = f"credentials stored, the venue did not answer{when}"
                        level = "warning"
                        result = f"The last call to this venue got no answer{when}."
                        usage = (
                            "Read from the stored record, not from the venue. "
                            "No call has succeeded since that one."
                        )
                    else:
                        line = "credentials stored, no answer on record"
                        level = "info"
                        result = "No venue answer is on record for this venue."
                        usage = (
                            "Either no authenticated call has run, or the last "
                            "one was rejected, or only the credential's format "
                            "was checked. A rejected credential drops the "
                            "record, so this one line covers all three."
                        )
                    self._status_log.log(f"  {eid.capitalize()}: {line}", level)
                    self._spool.notify(f"{eid.capitalize()}: {line}", level)
                    _log.record(
                        exchange=eid,
                        action="CREDENTIAL_CHECK",
                        reason=(
                            f"Reading {eid.capitalize()}'s stored credential "
                            f"and its recorded state"
                        ),
                        result=result,
                        level=level,
                        data_usage=usage,
                    )
                else:
                    self._status_log.log(
                        f"  {eid.capitalize()}: no credentials - add in Settings",
                        "warning",
                    )
                    self._spool.notify(
                        f"{eid.capitalize()}: no API credentials", "warning"
                    )
                    _log.record(
                        exchange=eid,
                        action="CREDENTIAL_CHECK",
                        reason=f"Checking if {eid.capitalize()} has stored API credentials",
                        result="No credentials found. Cannot make authenticated API calls.",
                        level="warning",
                        data_usage="User must add API key and secret in Settings before trading on this exchange.",
                    )

        def _header_strip_reads_sim(self) -> bool:
            """True while the tab in front is one ``SIM_FED_TABS`` names."""
            tabs = getattr(self, "_main_tabs", None)
            if tabs is None or getattr(self, "_simulator_tab", None) is None:
                return False
            return header_strip_reads_sim(tabs.tabText(tabs.currentIndex()))

        def _header_strip_reads_paper(self) -> bool:
            """True while the tab in front is one ``PAPER_FED_TABS`` names."""
            tabs = getattr(self, "_main_tabs", None)
            if tabs is None or getattr(self, "_paper_trader_tab", None) is None:
                return False
            return header_strip_reads_paper(tabs.tabText(tabs.currentIndex()))

        def _fleet_rows(self, tab) -> list:
            """Every bot row one mode's fleet source holds.

            A source that answers no rows answers an empty list, which
            ``sector_ammo`` reads as a sector with nothing to sum.
            """
            source = getattr(tab, "fleet_source", None)
            reader = getattr(source, "statuses", None)
            if not callable(reader):
                return []
            try:
                return list(reader())
            except Exception as _rows_exc:
                logger.debug("header strip read no fleet rows: %s", _rows_exc)
                return []

        def _write_header_strip(
            self, agg: dict, exchanges: int, statuses: Optional[list] = None
        ) -> None:
            """Write every counter card and every strip column from one aggregate.

            The cards are walked from ``COUNTER_CARDS``, so the window pushes
            into exactly the cards ``_build_header_strip`` drew and no value
            goes to a card that is not there. Each card's figure comes from
            ``counter_amount`` and is rendered by ``_strip_cell_text``, so one
            unreadable figure costs one cell, and a total the fleet could not
            sum whole and a key the fleet never published both draw the dash.
            ``statuses`` names the fleet's rows and scopes the AMMO column and
            CYCLE TIME to the sector in front, and ``exchanges`` is the
            EXCHANGES figure. ``_tick_trading_timer`` draws ``TICKED_KEYS``,
            and ``_draw_cycle_time`` reads the ``_strip_stats`` and
            ``_strip_statuses`` held here at each change of bot.
            """
            self._strip_stats = agg
            self._strip_statuses = statuses
            figures = header_strip_surface.counter_figures(agg, exchanges)
            for model in header_strip_surface.COUNTER_CARDS:
                if model["key"] in header_strip_surface.TICKED_KEYS:
                    continue
                line = self._stat_cards[model["key"]]
                line.set_value(
                    self._strip_cell_text(
                        model,
                        header_strip_surface.counter_amount(
                            figures, model, self._selected_bot(), statuses
                        ),
                    )
                )
                tip = header_strip_surface.counter_tooltip(model, agg)
                if line.toolTip() != tip:
                    set_description(line, tip)
            # One builder for both hosts: the React strip reads the same
            # `profits_payload` over the bridge.
            self._spendable_widget.update_profits(
                header_strip_surface.profits_payload(
                    agg,
                    statuses,
                    header_strip_surface.settings_currency(self._settings),
                )
            )

        def _strip_cell_text(self, model: dict, raw) -> str:
            """One counter card's text from ``raw``, or the strip's empty marker.

            ``header_strip_surface.card_text`` admits ``raw``, and a refusal
            it does not admit is logged and costs this one card.
            """
            try:
                return header_strip_surface.card_text(model, raw)
            except (KeyError, TypeError, ValueError) as cell_exc:
                logger.exception(
                    "Header strip: the %s card refused to draw (%s); it "
                    "carries the empty marker and every other cell still draws",
                    model["label"],
                    type(cell_exc).__name__,
                )
                return header_strip_surface.EMPTY_TEXT

        def _refresh_header_strip(self, live_stats: Optional[dict] = None) -> None:
            """Repaint the strip from the Sim, Paper or live fleet in front, and feed a live aggregate to ``_feed_venue_tree``."""
            if self._header_strip_reads_sim():
                sim_tab = self._simulator_tab
                self._write_header_strip(
                    sim_tab.aggregate(),
                    sim_tab.exchange_count(),
                    self._fleet_rows(sim_tab),
                )
            elif self._header_strip_reads_paper():
                paper_tab = self._paper_trader_tab
                self._write_header_strip(
                    paper_tab.aggregate(),
                    paper_tab.exchange_count(),
                    self._fleet_rows(paper_tab),
                )
            else:
                if live_stats is None:
                    if not self._bot_manager:
                        return
                    live_stats = self._bot_manager.get_aggregate_stats()
                self._write_header_strip(
                    live_stats, len(self._exchange_tabs), self._live_fleet()
                )
            if live_stats is not None:
                self._feed_venue_tree(live_stats)

        @Slot()
        def _refresh_dashboard(self) -> None:
            try:
                if not self._bot_manager:
                    self._refresh_header_strip()
                    return
                agg = self._bot_manager.get_aggregate_stats()
                self._api_samples = self._sample_api_load()
                self._refresh_header_strip(agg)
                for eid, name in self._fleet_venues().items():
                    self._seat_venue(eid, name)

                # Every feed below takes the active asset class's bots only.
                _class = _class_filter.active()
                all_statuses = []
                for eid, tab in self._exchange_tabs.items():
                    exchange_statuses = self._venue_statuses(eid)
                    tab.update_bots(exchange_statuses)
                    all_statuses.extend(exchange_statuses)

                all_bot_statuses = _class_filter.bots_of_class(
                    self._bot_manager.list_bots(), _class
                )
                seen_ids = {s.get("bot_id") for s in all_statuses}
                for s in all_bot_statuses:
                    if s.get("bot_id") not in seen_ids:
                        all_statuses.append(s)

                self._refilter_class_tabs()

                # Unconditional: `update_bots([])` drops every widget when all bots go.
                try:
                    self._bot_viz.update_bots(all_statuses)
                except Exception as e:
                    logger.error("DASHBOARD: Bot Viz CRASHED: %s", e)
                    import traceback

                    traceback.print_exc()

                if all_statuses:
                    try:
                        self._charts_tab.update_charts(
                            all_statuses, bot_manager=self._bot_manager
                        )
                    except Exception as e:
                        logger.error("DASHBOARD: Asset Charts CRASHED: %s", e)
                        import traceback

                        traceback.print_exc()
                    try:
                        self._market_inspector.update_active_symbols(all_statuses)
                    except Exception as e:
                        logger.error("DASHBOARD: Market Inspector CRASHED: %s", e)
                        import traceback

                        traceback.print_exc()

                    try:
                        self._refresh_api_load_pill()
                    except Exception as _api_pill_exc:
                        logger.debug("API-load pill refresh raised: %s", _api_pill_exc)

                    try:
                        self._report_fetch_stall()
                    except Exception as _stall_exc:
                        logger.debug("fetch stall report raised: %s", _stall_exc)

                    try:
                        self._pump_currency_rates()
                    except Exception as _rate_exc:
                        logger.debug("currency rate pump raised: %s", _rate_exc)

                    try:
                        self._pump_market_pairs_scout()
                    except Exception as _scout_exc:
                        logger.debug("market pairs scout pump raised: %s", _scout_exc)

                    try:
                        self._dispatch_tracking_beep(all_statuses)
                    except Exception as exc:
                        logger.debug("tracking beep failed: %s", exc)
                else:
                    if not getattr(self, "_dash_empty_warned", False):
                        logger.warning(
                            "DASHBOARD: all_statuses EMPTY — tabs not fed. "
                            "exchange_tabs=%d, list_bots=%d",
                            len(self._exchange_tabs),
                            len(all_bot_statuses),
                        )
                        self._dash_empty_warned = True

                if self.fleet_locked():
                    self._feed_locked_price_screens()

                if self._bot_manager:
                    try:
                        all_bot_statuses = self._bot_manager.list_bots()
                        self._indicator_panel.update_bot_list(all_bot_statuses)
                        self._wire_ivp_snapshot_dir()
                        sel_bid = self._indicator_panel.selected_bot_id
                        if sel_bid:
                            from ..trading.zone_phase import bot_zone_phase

                            bot = self._bot_manager.get_bot(sel_bid)
                            self._indicator_panel.show_timing(
                                sel_bid,
                                getattr(bot, "zone_state", None),
                                bot_zone_phase(bot),
                                getattr(bot, "zone_count", None),
                            )
                            summary = getattr(bot, "_last_summary", None)
                            if bot is not None and summary is None:
                                summary = self._ivp_summary_from_pool(bot)
                            if bot and summary:
                                tf = (
                                    getattr(bot.config, "ta_timeframe", None)
                                    or getattr(summary, "timeframe", None)
                                    or "1h"
                                )
                                from .main_tabs.indicator_panel_surface import (
                                    timeframe_votes,
                                )

                                parent_tf_data = timeframe_votes(summary)
                                parent_net = parent_tf_data["net_score"]
                                merged: dict = {tf: parent_tf_data}
                                composite_net = parent_net
                                skipped: list = []
                                try:
                                    if getattr(bot, "_phantoms_enabled", False):
                                        pmulti = (
                                            bot.get_multi_tf_summary()
                                            if hasattr(bot, "get_multi_tf_summary")
                                            else {}
                                        )
                                        for p_tf, p_data in (pmulti or {}).items():
                                            if p_tf == tf:
                                                continue
                                            merged[p_tf] = dict(p_data)
                                        from ..trading.phantom_balance import (
                                            tf_rank as _tf_rank,
                                        )

                                        num = parent_net * max(1, _tf_rank(tf))
                                        den = max(1, _tf_rank(tf))
                                        for p_tf, p_data in (pmulti or {}).items():
                                            if p_tf == tf:
                                                continue
                                            p_rank = _tf_rank(p_tf)
                                            if p_rank <= _tf_rank(tf):
                                                skipped.append(p_tf)
                                                continue
                                            p_conf = float(
                                                p_data.get("confidence", 0) or 0
                                            )
                                            if p_conf < 0.30:
                                                continue
                                            p_net = float(
                                                p_data.get("net_score", 0) or 0
                                            )
                                            num += p_net * p_rank * p_conf
                                            den += p_rank * p_conf
                                        if den > 0:
                                            composite_net = num / den
                                except Exception as _cp_exc:
                                    logger.debug(
                                        "phantom composite Net calc raised: %s", _cp_exc
                                    )
                                parent_tf_data["composite_net"] = composite_net
                                # Named on the Comp cell's tool tip: these
                                # phantoms never reach composite_net.
                                parent_tf_data["composite_skipped"] = skipped
                                symbol = bot.config.symbol
                                self._indicator_panel.update_data(merged, symbol)
                                self._indicator_panel.remember_ta(
                                    sel_bid, symbol, merged
                                )
                                logger.debug(
                                    "IVP feed: %s %s -> %d timeframe(s)",
                                    sel_bid[:8],
                                    symbol,
                                    len(merged),
                                )
                            else:
                                _sym = (
                                    ""
                                    if bot is None
                                    else getattr(bot.config, "symbol", "") or ""
                                )
                                _cause, _detail = self._ivp_empty_state_cause(
                                    bot, sel_bid
                                )
                                self._indicator_panel.show_no_data(
                                    bot_id=sel_bid,
                                    symbol=_sym,
                                    cause=_cause,
                                    detail=_detail,
                                )
                        else:
                            self._indicator_panel.show_no_data(cause="no_selection")
                        self._publish_votes(all_bot_statuses)
                    except Exception as exc:
                        logger.error("DASHBOARD: Indicator panel CRASHED: %s", exc)

                if all_statuses:
                    if (
                        hasattr(self, "_exchange_connectors")
                        and self._exchange_connectors
                    ):
                        try:
                            shown = self._charts_tab.current_entry()
                            self._schedule_coalesced(
                                CHART_SLOT,
                                self._charts_tab.fetch_chart_data(
                                    self._exchange_connectors
                                ),
                                CHART_READ_CALLS,
                                venue=shown.get("exchange_id", ""),
                            )
                            self._chart_fetch_fault.note_success()
                        except Exception as chart_fetch_exc:
                            self._chart_fetch_fault.note_failure(chart_fetch_exc)

                try:
                    if self._risk_manager:
                        self._notif_manager.send_risk_alerts(
                            self._risk_manager.evaluate(self._bot_manager)
                        )

                    if self._notif_manager and agg:
                        self._notif_manager.check_pnl_milestone(
                            agg.get("total_realised_pnl", 0)
                        )
                        day = header_strip_surface.day_summary(agg)
                        if day is not None:
                            self._notif_manager.check_daily_summary(*day)

                    if not hasattr(self, "_last_tab_refresh"):
                        self._last_tab_refresh = 0
                    if time.time() - self._last_tab_refresh >= 4:
                        self._last_tab_refresh = time.time()
                        if self._risk_tab:
                            self._risk_tab.refresh(self._risk_manager)
                        if self._alerts_tab:
                            self._alerts_tab.refresh(self._notif_manager)

                    if (
                        self._bot_manager
                        and self._bot_manager._live_monitor
                        and self._bot_manager._live_monitor.should_check
                    ):
                        self._schedule_async(self._bot_manager.check_live_monitor())

                except Exception as sub_exc:
                    logger.error("DASHBOARD: Subsystem update error: %s", sub_exc)

            except Exception as exc:
                logger.error("DASHBOARD: _refresh_dashboard CRASHED: %s", exc)
                import traceback

                traceback.print_exc()

        def _answer_votes(self, asked) -> dict:
            """Apply one voting-panel ask from the React page and answer it.

            ``TradingTabReact.set_votes_handler`` binds this, so an arrow, the
            dropdown and the privacy dot on the page all move the one Qt panel
            the window holds rather than a second model.
            """
            panel = getattr(self, "_indicator_panel", None)
            if panel is None:
                return {}
            request = asked if isinstance(asked, dict) else {}
            action = str(request.get("action") or "")
            if action == "select_bot":
                panel.select_bot(request.get("bot_id", ""))
            elif action == "set_masked":
                panel.set_masked(bool(request.get("masked", False)))
            from .react_trading_tab import votes_payload

            statuses = self._bot_manager.list_bots() if self._bot_manager else []
            return votes_payload(statuses, panel.panel_reading())

        def _run_live_press(self, method: str, params: dict) -> None:
            """Run one press ``desktop_bridge`` carried on ``TradingTabReact.run_press``."""
            run = getattr(getattr(self, "_trading_tab", None), "run_press", None)
            if callable(run):
                run(method, dict(params))

        def _publish_votes(self, bot_statuses=None) -> bool:
            """Draw the same voting reading on the React Live tab.

            ``IndicatorVotingPanel.panel_reading`` names what the Qt panel
            holds, so both panels show one bot, one set of cells, one staleness
            banner and one rate line.
            """
            show = getattr(getattr(self, "_trading_tab", None), "show_votes", None)
            panel = getattr(self, "_indicator_panel", None)
            if not callable(show) or panel is None:
                return False
            statuses = bot_statuses
            if statuses is None:
                statuses = self._bot_manager.list_bots() if self._bot_manager else []
            from .react_trading_tab import votes_payload

            return bool(show(votes_payload(statuses, panel.panel_reading())))

        def _is_equity_exchange(self, exchange_id: str) -> bool:
            """True where ``EQUITY_VENUES`` names ``exchange_id``.

            Read from ``asset_class_surface`` rather than an instance attribute,
            which this window never set.
            """
            from .main_tabs.asset_class_surface import EQUITY_VENUES

            return exchange_id.lower() in EQUITY_VENUES

        def _served_layers(self, exchange_id: str) -> tuple:
            """Every trading layer this exchange's tab belongs on.

            ``trading_tab_surface.exchange_layers`` reads the sector map, and a
            venue it answers no layer for sits on none.
            """
            from .main_tabs.trading_tab_surface import exchange_layers

            return exchange_layers(exchange_id)

        def add_exchange_tab(self, exchange_id: str, display_name: str) -> None:
            """Seat one exchange tab on every layer the sector map serves it under."""
            from .main_tabs.settings_dialog_surface import LIVE_EXCHANGE_ROW_ROUTE
            from .variant_surface import EXCHANGE, surface_class

            layers = getattr(self, "_class_layers", None) or {}
            wanted = [
                name
                for name in self._served_layers(exchange_id)
                if name in layers and exchange_id not in layers[name]["exchange_tabs"]
            ]
            if not wanted:
                return

            try:
                page_class = surface_class(EXCHANGE)
            except Exception as exc:
                logger.warning("React exchange page unavailable: %s", exc)
                page_class = ExchangeTab
            command_route = (
                LIVE_COMMAND_BAR_ROUTE
                if page_class is ExchangeTab
                else REACT_LIVE_COMMAND_ROUTE
            )

            _ph_dropped = 0
            _seated: list = []
            for name in wanted:
                held = layers[name]
                target_tabs, target_widget = held["exchange_tabs"], held["tabs"]
                ph = held.get("placeholder")
                # ph stays set, so _drop_unlisted_exchange_tabs can add it back.
                if ph is not None:
                    idx = target_widget.indexOf(ph)
                    if idx >= 0:
                        target_widget.removeTab(idx)
                        _ph_dropped += 1
                tab = page_class(
                    exchange_id,
                    display_name,
                    on_new_bot=self._create_bot,
                    on_new_fleet=self._create_fleet,
                    on_bot_clicked=self._on_bot_clicked,
                    on_bot_cmd=partial(self._on_bot_command, route=command_route),
                    on_fleet_cmd=self._global_bot_cmd,
                    on_bot_fire=self._on_bot_fire,
                    status_log=self._status_log,
                    on_bot_selected=self._on_bot_row_selected,
                    asset_class=name,
                    on_add_exchange=partial(
                        self._add_exchange, LIVE_EXCHANGE_ROW_ROUTE
                    ),
                )
                set_description(
                    target_widget,
                    venue_tab_tooltip(display_name),
                    target_widget.addTab(tab, display_name),
                )
                target_tabs[exchange_id] = tab
                if target_tabs is self._exchange_tabs:
                    self._exchange_tabs[exchange_id] = tab
                _seated.append(name)
            self._hold_live_venue(layers[_seated[0]]["exchange_tabs"][exchange_id])
            self._push_live_tab({})
            self._send_tab_edges()

            # `_landed` asks each layer's own tab bar, never the store written above.
            _landed = []
            for name in sorted(_seated):
                held = layers[name]
                if held["tabs"].indexOf(held["exchange_tabs"][exchange_id]) >= 0:
                    _landed.append(name)
            import contextlib

            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _tr_emit

                _tr_emit(
                    "trading.12.002.postcondition.exchange_tab_routed",
                    actual=_landed,
                    expected=sorted(wanted),
                    context={
                        "exchange": exchange_id,
                        "served_layers": list(self._served_layers(exchange_id)),
                        "layer_tab_counts": {
                            name: held["tabs"].count() for name, held in layers.items()
                        },
                        "placeholders_dropped": _ph_dropped,
                    },
                )

        def _on_bot_error_for_log(self, event) -> None:
            """Append (timestamp, bot_id, error, consecutive) to `_error_log_buffer`."""
            try:
                from datetime import datetime as _dt

                _ts = _dt.now().strftime("%Y-%m-%d %H:%M:%S")
                _bot_id = str(
                    getattr(event, "data", {}).get("bot_id", "")
                    or getattr(event, "bot_id", "")
                    or ""
                )
                _err = str(
                    getattr(event, "data", {}).get("error", "")
                    or getattr(event, "error", "")
                    or ""
                )
                _consec = int(getattr(event, "data", {}).get("consecutive", 0) or 0)
                self._error_log_buffer.append((_ts, _bot_id, _err, _consec))
            except Exception:
                logger.exception(
                    "bot.error capture failed; this error record "
                    "was dropped and the Errors card under-reports "
                    "by one"
                )

        @Slot()
        def _show_error_log_dialog(self) -> None:
            """Open the Error Log dialog built by `_build_error_log_dialog`."""
            try:
                dlg = self._build_error_log_dialog()
                dlg.exec()
            except Exception as exc:
                logger.exception("Error Log dialog raised: %s", exc)

        def _wire_manager(self):
            """Return `self._bot_manager.smart_wire_manager`, or None if unreachable."""
            try:
                mgr = getattr(self._bot_manager, "smart_wire_manager", None)
            except AttributeError as exc:
                logger.warning("C06c: wire manager unreachable: %s", exc)
                return None
            return mgr

        def _wire_is_registered(self, src_id: str, tgt_id: str) -> bool:
            """True when `tgt_id` is in the source's outgoing wires, or no manager."""
            mgr = self._wire_manager()
            if mgr is None:
                return True
            try:
                return tgt_id in (mgr.get_outgoing_wires(src_id) or {})
            except Exception:
                logger.exception(
                    "C06c: wire read-back raised for %s -> %s; the "
                    "wire is reported as NOT confirmed",
                    src_id,
                    tgt_id,
                )
                return False

        def _topology_wire_collisions(
            self, wires: list, asset_to_bot: dict
        ) -> list[dict]:
            """Return one dict per proposal wire whose bot pair is already wired."""
            mgr = self._wire_manager()
            if mgr is None:
                return []
            out: list[dict] = []
            for w in wires or []:
                try:
                    src_asset = str(w.get("source_asset", "")).upper()
                    tgt_asset = str(w.get("target_asset", "")).upper()
                    src_id = asset_to_bot.get(src_asset, "")
                    tgt_id = asset_to_bot.get(tgt_asset, "")
                    if not src_id or not tgt_id or src_id == tgt_id:
                        continue
                    current = (mgr.get_outgoing_wires(src_id) or {}).get(tgt_id)
                    if current is None:
                        continue
                    out.append(
                        {
                            "source_asset": src_asset,
                            "target_asset": tgt_asset,
                            "source_id": src_id,
                            "target_id": tgt_id,
                            "current_pct": float(current),
                            "proposed_pct": float(w.get("pct", 0.0)),
                        }
                    )
                except (AttributeError, KeyError, TypeError, ValueError) as exc:
                    logger.warning("C06c: collision pre-flight skipped a wire: %s", exc)
            return out

        def _snapshot_wires_for_adopt(self, title: str):
            """Write the wires to a dated JSON file, keep the newest 20, return it."""
            import json
            from datetime import datetime

            mgr = self._wire_manager()
            if mgr is None:
                return None
            try:
                wires = mgr.export_wires()
            except (AttributeError, RuntimeError) as exc:
                logger.warning("C06c: export_wires failed: %s", exc)
                return None
            try:
                # Read the StateManager's `_dir`, which may differ from `_DEFAULT_DIR`.
                sm = getattr(self._bot_manager, "_state_manager", None)
                base = getattr(sm, "_dir", None)
                if base is None:
                    from ..core.state_manager import _DEFAULT_DIR

                    base = _DEFAULT_DIR
                root = base / "topology_snapshots"
                root.mkdir(parents=True, exist_ok=True)
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                dest = root / f"wires_before_adopt.{ts}.json"
                dest.write_text(
                    json.dumps(
                        {"title": title, "taken_at": ts, "wires": wires}, indent=2
                    ),
                    encoding="utf-8",
                )
                for old in sorted(root.glob("wires_before_adopt.*.json"))[:-20]:
                    old.unlink(missing_ok=True)
                return dest
            except (AttributeError, OSError, TypeError, ValueError) as exc:
                logger.error(
                    "C06c: wire snapshot FAILED (%s) — the adopt will "
                    "proceed with no restore point",
                    exc,
                )
                return None

        def _wire_ivp_snapshot_dir(self) -> None:
            """Point the Indicator Panel's TA snapshots at the live state directory."""
            if getattr(self, "_ivp_snapshot_dir_wired", False):
                return
            panel = getattr(self, "_indicator_panel", None)
            if panel is None or not hasattr(panel, "set_ta_state_dir"):
                return
            try:
                sm = getattr(self._bot_manager, "_state_manager", None)
                base = getattr(sm, "_dir", None)
                if base is None:
                    from ..core.state_manager import _DEFAULT_DIR

                    base = _DEFAULT_DIR
                panel.set_ta_state_dir(base)
                self._ivp_snapshot_dir_wired = True
                logger.info("IVP: TA snapshots resolved to %s", base)
            except (AttributeError, ImportError, OSError, TypeError, ValueError) as exc:
                logger.warning(
                    "IVP: TA snapshot directory not wired (%s); stored "
                    "readings will fall back to the default state dir",
                    exc,
                )

        def _ivp_cached_candle_count(self, bot) -> int | None:
            """Intervals ``_ivp_pool_vote_candles`` reads for this bot; None when the pool has no slot."""
            try:
                pool = _ammo_price_pool()
                if pool is None:
                    return None
                from ..exchange.data_pool import _candle_key

                key = _candle_key(
                    getattr(bot.config, "exchange_id", ""),
                    getattr(bot.config, "symbol", ""),
                    getattr(bot.config, "ta_timeframe", "1h") or "1h",
                )
                entry = getattr(pool, "_candles", {}).get(key)
                if entry is None:
                    return None
                return len(self._ivp_pool_vote_candles(bot, entry.candles))
            except (AttributeError, ImportError, TypeError, ValueError) as exc:
                logger.debug("IVP: candle count unavailable: %s", exc)
                return None

        def _ivp_pool_vote_candles(self, bot, raw, count=None) -> list:
            """``vote_candles`` of the pool rows ``raw`` at this bot's TA timeframe and last read price, ``count`` or ``VOTE_CANDLES`` intervals."""
            import time as _clock

            from ..trading.band_touch import MS_PER_S, vote_candles
            from ..trading.candle_feed import VOTE_CANDLES, CandleRepairs
            from ..trading.phantom_balance import TIMEFRAME_SECONDS

            timeframe = getattr(bot.config, "ta_timeframe", "1h") or "1h"
            seconds = TIMEFRAME_SECONDS.get(timeframe, TIMEFRAME_SECONDS["1h"])
            return vote_candles(
                CandleRepairs().read(raw or [])[0],
                self._ivp_last_read_price(bot),
                _clock.time() * MS_PER_S,
                seconds * MS_PER_S,
                VOTE_CANDLES if count is None else count,
            )

        def _ivp_last_read_price(self, bot) -> float:
            """The last price this bot read from its venue, 0.0 when it has read none.

            ``ScrummingBot.tick`` writes ``stats.current_price`` from the
            ticker it just fetched, so a figure above zero is a measurement
            that the bot has reached the market. ``_ivp_empty_state_cause``
            reads it before it may name ``cold_start``.
            """
            try:
                price = float(
                    getattr(getattr(bot, "stats", None), "current_price", 0.0) or 0.0
                )
            except (TypeError, ValueError):
                return 0.0
            if price > 0:
                return price
            try:
                return max(0.0, float(getattr(bot, "_last_price", 0.0) or 0.0))
            except (TypeError, ValueError):
                return 0.0

        def _ivp_summary_from_pool(self, bot):
            """A voting summary for ``bot`` computed from the shared pool's own
            candles, or None when the pool holds too few.

            The dashboard calls this when the bot holds no reading of its own,
            so the panel draws votes from the candles the platform already has.
            A bot that is not running is refused, because the states
            ``_ivp_empty_state_cause`` names ``not_running`` and ``bot_error``
            read no market, and so is a bot whose own ``ta_feed`` read gave no
            vote. No venue call is made.
            """
            from ..trading.ta_engine import (
                MIN_CANDLES_FOR_TA,
                VotingEngine,
            )
            from .main_tabs.main_window_surface import (
                ERROR_STATE,
                NOT_RUNNING_STATES,
            )

            try:
                state = str(getattr(getattr(bot, "state", None), "value", "")).lower()
                if state in NOT_RUNNING_STATES or state == ERROR_STATE:
                    return None
                if getattr(bot, "ta_feed", None) is not None:
                    return None
                pool = _ammo_price_pool()
                if pool is None:
                    return None
                timeframe = getattr(bot.config, "ta_timeframe", "1h") or "1h"
                venue = getattr(bot.config, "exchange_id", "")
                symbol = getattr(bot.config, "symbol", "")
                raw = pool.get_candles(venue, symbol, timeframe)
                candles = self._ivp_pool_vote_candles(bot, raw)
                if len(candles) < MIN_CANDLES_FOR_TA:
                    return None
                from ..trading.candle_feed import READ_CANDLES
                from ..trading.indicators.zscore import chart_turns

                return VotingEngine().compute_all(
                    candles,
                    timeframe,
                    symbol=symbol,
                    history=self._ivp_pool_vote_candles(bot, raw, READ_CANDLES),
                    turns=chart_turns(venue, symbol, timeframe).copy(),
                )
            except Exception as exc:
                logger.debug("IVP: pool-side voting compute unavailable: %s", exc)
                return None

        def _ivp_empty_state_cause(self, bot, bot_id: str = "") -> tuple:
            """Return one (cause_token, detail) pair saying why this bot shows no TA."""
            if bot is None:
                return "bot_missing", {"bot_id": str(bot_id or "")}

            detail: dict = {"bot_id": str(bot_id or "")}
            state = ""
            try:
                state = str(getattr(getattr(bot, "state", None), "value", "")).lower()
            except (AttributeError, TypeError, ValueError) as exc:
                logger.debug("IVP: bot state unreadable: %s", exc)

            if state in ("idle", "stopped"):
                detail["state"] = state
                return "not_running", detail
            if state == "error":
                detail["error"] = str(
                    getattr(getattr(bot, "stats", None), "last_error", "") or ""
                )
                return "bot_error", detail

            feed = getattr(bot, "ta_feed", None)
            feed_cause, feed_detail = feed.cause() if feed is not None else ("", {})
            if feed_cause:
                detail.update(feed_detail)
                detail["symbol"] = getattr(bot.config, "symbol", "") or ""
                return feed_cause, detail

            try:
                parked_ticks = int(getattr(bot, "_at_target_counter", 0) or 0)
            except (TypeError, ValueError):
                parked_ticks = 0
            if parked_ticks > 0:
                try:
                    position = float(getattr(bot, "position_value_usd", 0.0) or 0.0)
                    target = float(getattr(bot, "_target_balance", 0.0) or 0.0)
                except (TypeError, ValueError):
                    position, target = 0.0, 0.0
                detail.update(
                    {
                        "position": position,
                        "target": target,
                        "delta": position - target,
                    }
                )
                return "parked_at_target", detail

            from ..trading.ta_engine import MIN_CANDLES_FOR_TA

            cached = self._ivp_cached_candle_count(bot)
            price = self._ivp_last_read_price(bot)
            detail["price"] = price
            if price <= 0:
                return "cold_start", detail

            detail.update(
                {
                    "candles": 0 if cached is None else cached,
                    "symbol": getattr(bot.config, "symbol", "") or "",
                    "timeframe": (getattr(bot.config, "ta_timeframe", "") or "1h"),
                }
            )
            if cached is not None and cached >= MIN_CANDLES_FOR_TA:
                return "ta_compute_failed", detail
            return "too_few_candles", detail

        def _report_adopt_orphans(self, created_ids: list) -> None:
            """Log the bot ids an aborted adopt created and left unwired."""
            if not created_ids:
                return
            self._status_log.log(
                f"Topology adopt: {len(created_ids)} bot(s) were already "
                f"created before the abort and remain: "
                f"{', '.join(str(b)[:8] for b in created_ids)}. "
                f"They are not wired. Remove them from the Bot Swarm tab "
                f"if they are not wanted.",
                "warning",
            )

        def _push_candidate_to_sim(self, candidate: dict) -> dict:
            """Hand one Inspector candidate to the Sim tab's Back Test mode.

            ``candidate`` is the ``{"bots", "wires"}`` payload the Inspector
            built. With no Sim tab the push is refused and no mode moves, which
            is what the Inspector reports. Answers the Simulator's
            ``{"mode", "held", "wires", "refused"}``.
            """
            from .simulator.sim_trading_tab_surface import PUSH_NO_SIM_TAB_TEXT

            tab = getattr(self, "_simulator_tab", None)
            push = getattr(tab, "push_to_back_test", None)
            if push is None:
                self._status_log.log(PUSH_NO_SIM_TAB_TEXT, "warning")
                return {
                    "mode": "",
                    "held": 0,
                    "wires": 0,
                    "refused": PUSH_NO_SIM_TAB_TEXT,
                }
            return dict(push(candidate) or {})

        def _push_candidate_to_paper(self, candidate: dict) -> dict:
            """Hand one Inspector candidate to the Paper tab, which spawns the
            paper bots it names.

            ``candidate`` is the ``{"bots", "wires"}`` payload the Inspector
            built. With no Paper tab the push is refused and nothing is
            spawned, which is what the Inspector reports. Answers the Paper
            Trader's ``{"held", "wires", "wired", "venue", "symbols",
            "refused"}``.
            """
            from .paper.paper_trading_tab_surface import PUSH_NO_PAPER_TAB_TEXT

            tab = getattr(self, "_paper_trader_tab", None)
            push = getattr(tab, "push_to_paper", None)
            if push is None:
                self._status_log.log(PUSH_NO_PAPER_TAB_TEXT, "warning")
                return {
                    "held": 0,
                    "wires": 0,
                    "wired": [],
                    "symbols": [],
                    "venue": "",
                    "refused": PUSH_NO_PAPER_TAB_TEXT,
                }
            return dict(push(candidate) or {})

        def _adopt_topology_proposal(self, proposal: dict) -> None:
            """Confirm, open the wizard for each new bot, then emit `wire.created`."""
            from PySide6.QtWidgets import QMessageBox

            if not isinstance(proposal, dict) or not proposal.get("bots"):
                return
            if not self._bot_manager:
                QMessageBox.warning(
                    self, "Adopt topology", "Bot manager not available."
                )
                return
            if self._refuse_while_sealed():
                return

            from ..trading.ata_spm import candidate_venue

            new_bots = [
                b for b in proposal.get("bots", []) if not b.get("existing_bot_id")
            ]
            venue = candidate_venue(proposal)
            if new_bots and not venue:
                self._status_log.log(
                    "Topology adopt refused: the proposal names no venue its "
                    "markets were read from, so no bot is made.",
                    "warning",
                )
                return
            wires = list(proposal.get("wires", []))
            new_count = len(new_bots)
            new_budget = sum(
                float(b.get("suggested_target_usd", 0.0)) for b in new_bots
            )

            asset_to_bot: dict[str, str] = {}
            for b in proposal.get("bots", []):
                if b.get("existing_bot_id"):
                    asset_to_bot[str(b.get("asset", "")).upper()] = str(
                        b["existing_bot_id"]
                    )

            # Only existing-to-existing pairs can collide: a bot that does not
            # exist yet has no wires.
            collisions = self._topology_wire_collisions(wires, asset_to_bot)

            summary_lines = [
                f"Adopt proposal: {proposal.get('title', 'topology')}",
                "",
                f"New bots to create: {new_count} (${new_budget:,.0f} total)",
                f"Wires to draw: {len(wires)}",
            ]
            if collisions:
                summary_lines += [
                    "",
                    f"{len(collisions)} of these wire(s) ALREADY EXIST. "
                    f"Adopting CHANGES them:",
                ]
                for c in collisions[:12]:
                    summary_lines.append(
                        f"    {c['source_asset']} -> {c['target_asset']}: "
                        f"{c['current_pct']:.2f}% -> "
                        f"{c['proposed_pct']:.2f}%"
                    )
                if len(collisions) > 12:
                    summary_lines.append(f"    ... and {len(collisions) - 12} more")
                summary_lines.append(
                    "The previous rates are saved to a snapshot file "
                    "before anything is applied."
                )
            summary_lines += [
                "",
                "The Bot Wizard will open for each new bot; cancel any "
                "wizard to abort the entire adoption. Existing bots are "
                "not modified.",
            ]
            reply = QMessageBox.question(
                self,
                "Adopt topology",
                "\n".join(summary_lines),
                QMessageBox.Ok | QMessageBox.Cancel,
                QMessageBox.Cancel,
            )
            if reply != QMessageBox.Ok:
                self._status_log.log(
                    "Topology adoption cancelled at confirm gate.", "info"
                )
                return

            snap = self._snapshot_wires_for_adopt(
                str(proposal.get("title", "topology"))
            )
            if snap:
                self._status_log.log(
                    f"Topology adopt: wire snapshot saved to {snap.name}", "info"
                )

            created_ids: list[str] = []
            for i, b in enumerate(new_bots, start=1):
                asset = str(b.get("asset", "")).upper()
                target_usd = float(b.get("suggested_target_usd", 25.0))
                self._status_log.log(
                    f"Topology adopt: creating bot {i}/{new_count} — "
                    f"{asset} target ${target_usd:.0f}",
                    "info",
                )
                before_ids = {
                    str(s.get("bot_id", ""))
                    for s in (self._bot_manager.list_bots() or [])
                }
                try:
                    from ..trading.coin_holder import ADOPT_PATH

                    self._create_bot(
                        exchange_id=venue,
                        defaults_override={"default_target_balance": target_usd},
                        path=ADOPT_PATH,
                    )
                    self._wait_for_preflight()
                except Exception as _cb_exc:
                    logger.exception("Topology adopt: _create_bot raised: %s", _cb_exc)
                    self._status_log.log(
                        f"Topology adopt aborted: bot creation raised "
                        f"({_cb_exc}). No wires drawn.",
                        "error",
                    )
                    return
                after = self._bot_manager.list_bots() or []
                after_ids = {str(s.get("bot_id", "")) for s in after}
                new_ids = after_ids - before_ids
                if not new_ids:
                    self._status_log.log(
                        f"Topology adopt aborted at bot {i}/{new_count} "
                        f"({asset}): wizard cancelled. No wires drawn.",
                        "warning",
                    )
                    self._report_adopt_orphans(created_ids)
                    return
                # The wizard can create several bots; the lowest sorted id is mapped.
                chosen = sorted(new_ids)[0]

                # The wizard opens on the proposal's venue with only the target balance set.
                made: dict = next(
                    (s for s in after if str(s.get("bot_id", "")) == chosen), {}
                )
                made_symbol = str(made.get("symbol", "") or "")
                made_base = made_symbol.split("/")[0].split("-")[0].upper()
                if asset and made_base and made_base != asset:
                    self._status_log.log(
                        f"Topology adopt ABORTED at bot {i}/{new_count}: "
                        f"the proposal asked for {asset} but the wizard "
                        f"created {made_symbol}. Binding {asset} to that "
                        f"bot would route this topology's wires through "
                        f"the wrong asset. No wires drawn.",
                        "error",
                    )
                    QMessageBox.warning(
                        self,
                        "Adopt topology",
                        f"Adoption stopped.\n\nStep {i} of {new_count} "
                        f"asked for a {asset} bot, but the bot that was "
                        f"created trades {made_symbol}.\n\nNo wires have "
                        f"been drawn. Any bots already created are "
                        f"listed in the status log and were left in "
                        f"place.",
                    )
                    self._report_adopt_orphans(created_ids + [chosen])
                    return
                if asset and not made_base:
                    logger.warning(
                        "Topology adopt: bot %s reports no symbol; "
                        "binding %s to it UNVERIFIED",
                        chosen,
                        asset,
                    )
                    self._status_log.log(
                        f"Topology adopt: could not read a symbol from "
                        f"the new bot; binding {asset} unverified.",
                        "warning",
                    )
                created_ids.append(chosen)
                asset_to_bot[asset] = chosen

            changed_pairs = {(c["source_asset"], c["target_asset"]) for c in collisions}

            wires_drawn = 0
            wires_changed = 0
            for w in wires:
                src_asset = str(w.get("source_asset", "")).upper()
                tgt_asset = str(w.get("target_asset", "")).upper()
                pct = float(w.get("pct", 0.0))
                src_id = asset_to_bot.get(src_asset, "")
                tgt_id = asset_to_bot.get(tgt_asset, "")
                if not src_id or not tgt_id or src_id == tgt_id:
                    self._status_log.log(
                        f"Topology adopt: skip wire {src_asset}→"
                        f"{tgt_asset} (unresolved bot id)",
                        "warning",
                    )
                    continue
                if (src_asset, tgt_asset) in changed_pairs:
                    wires_changed += 1
                try:
                    self._bus.emit(
                        "wire.created", source_id=src_id, target_id=tgt_id, pct=pct
                    )
                except Exception as _emit_exc:
                    logger.exception("Topology adopt: wire emit raised: %s", _emit_exc)
                    continue
                # Counted from the engine read-back: the emit above reports no refusal.
                if self._wire_is_registered(src_id, tgt_id):
                    wires_drawn += 1
                else:
                    self._status_log.log(
                        f"Topology adopt: {src_asset}→{tgt_asset} @ "
                        f"{pct:.2f}% was REFUSED by the wire engine and "
                        f"is not routing profit",
                        "error",
                    )

            tail = (
                f" ({wires_changed} replaced an existing rate)" if wires_changed else ""
            )
            self._status_log.log(
                f"Topology adopted: {proposal.get('title','')} — "
                f"{new_count} new bot(s), {wires_drawn}/{len(wires)} "
                f"wire(s) drawn{tail}.",
                "success" if wires_drawn or not wires else "warning",
            )
            try:
                self._spool.notify(
                    f"Topology adopted: {new_count} bot(s), "
                    f"{wires_drawn} wire(s){tail}",
                    "success",
                )
            except (AttributeError, RuntimeError, TypeError) as _spool_exc:
                logger.warning("Topology adopt: spool notify failed: %s", _spool_exc)

        def _build_topology_proposals(self) -> list[dict]:
            """Build detector context from scout, roster and inspector, then rank."""
            try:
                from ..trading.topology_proposals import detect_all_topologies
                from ..trading.market_inspector import get_shared_inspector
                from ..exchange.market_pairs_scout import get_scout
            except ImportError as _imp_exc:
                logger.debug("topology proposals unavailable: %s", _imp_exc)
                return []

            # Aggregated across every polled exchange; the highest-volume row wins.
            tickers: dict[str, dict] = {}
            try:
                scout = get_scout()
                for eid, book in getattr(scout, "_snapshots", {}).items():
                    for _sym, snap in (book or {}).items():
                        base = (snap.base or "").upper()
                        quote = (snap.quote or "").upper()
                        if not base or quote not in ("USD", "USDC"):
                            continue
                        cur = tickers.get(base)
                        vol = float(getattr(snap, "volume_24h", 0.0) or 0.0)
                        if cur is None or vol > float(
                            cur.get("baseVolume", 0.0) or 0.0
                        ):
                            tickers[base] = {
                                "quote": quote,
                                "symbol": snap.symbol,
                                "baseVolume": vol,
                                "last": float(getattr(snap, "last", 0.0) or 0.0),
                                "existing_bot_id": "",
                            }
            except Exception as _scout_exc:
                logger.debug("topology: scout snapshot unavailable: %s", _scout_exc)

            bots_snapshot: list[dict] = []
            try:
                if self._bot_manager:
                    for st in self._bot_manager.list_bots() or []:
                        sym = st.get("symbol", "") or ""
                        base = sym.split("/")[0].upper() if "/" in sym else ""
                        if not base:
                            continue
                        if base in tickers and not tickers[base]["existing_bot_id"]:
                            tickers[base]["existing_bot_id"] = str(st.get("bot_id", ""))
                        bots_snapshot.append(
                            {
                                "bot_id": st.get("bot_id", ""),
                                "asset": base,
                                "quote": (
                                    sym.split("/")[1].upper() if "/" in sym else "USD"
                                ),
                                "symbol": sym,
                                "position_val": float(
                                    st.get("stats", {}).get("position_value", 0.0)
                                    or 0.0
                                ),
                                "target_balance": float(
                                    st.get("target_balance", 0.0) or 0.0
                                ),
                            }
                        )
            except Exception as _bot_exc:
                logger.debug("topology: bot snapshot unavailable: %s", _bot_exc)

            opposing: list[dict] = []
            closes_by_asset: dict[str, list] = {}
            try:
                inspector = get_shared_inspector()
                closes_by_asset = dict(getattr(inspector, "last_closes", {}) or {})
                for op in getattr(inspector, "_last_pairs", []) or []:
                    l_sym = op.long_side.symbol
                    s_sym = op.short_side.symbol
                    l_asset = (
                        l_sym.split("/")[0].upper() if "/" in l_sym else l_sym.upper()
                    )
                    s_asset = (
                        s_sym.split("/")[0].upper() if "/" in s_sym else s_sym.upper()
                    )
                    opposing.append(
                        {
                            "long_asset": l_asset,
                            "short_asset": s_asset,
                            "corr": float(op.correlation_30d),
                            "method": op.method,
                        }
                    )
            except Exception as _op_exc:
                logger.debug("topology: opposing-pairs unavailable: %s", _op_exc)

            ctx = {
                "tickers_by_asset": tickers,
                "closes_by_asset": closes_by_asset,
                "opposing_pairs": opposing,
                "bots_snapshot": bots_snapshot,
            }
            try:
                return detect_all_topologies(ctx)
            except Exception as _det_exc:
                logger.exception("topology: detect_all_topologies raised: %s", _det_exc)
                return []

        def _build_error_log_dialog(self):
            """Build and return the Error Log QDialog without executing it."""
            from PySide6.QtWidgets import (
                QDialog,
                QVBoxLayout,
                QHBoxLayout,
                QLabel,
                QTabWidget,
                QTableWidget,
                QTableWidgetItem,
                QPushButton,
                QHeaderView,
                QAbstractItemView,
            )

            dlg = QDialog(self)
            dlg.setWindowTitle("Error Log")
            dlg.resize(900, 480)
            v = QVBoxLayout(dlg)

            try:
                agg = self._bot_manager.get_aggregate_stats()
                _life = int(agg.get("total_errors_lifetime", 0) or 0)
            except Exception as agg_exc:
                logger.warning(
                    "Error Log: the lifetime error aggregate would not read "
                    "(%s: %s); the header draws 0 and under-reports",
                    type(agg_exc).__name__,
                    agg_exc,
                )
                _life = 0
            hdr = QLabel(
                f"<b>Errors:</b> {_life} &nbsp;·&nbsp; "
                f"<b>Buffered events:</b> "
                f"{len(self._error_log_buffer)} (capped at 200)"
            )
            hdr.setStyleSheet(f"padding: 6px 4px; color: {ds.MAIN_TABLE_HEADER};")
            v.addWidget(hdr)

            tabs = QTabWidget()
            v.addWidget(tabs, stretch=1)

            ev_tab = QTableWidget()
            ev_tab.setColumnCount(4)
            ev_tab.setHorizontalHeaderLabels(
                ["Timestamp", "Bot", "Consecutive", "Error"]
            )
            ev_tab.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
            ev_tab.setEditTriggers(QAbstractItemView.NoEditTriggers)
            events = list(reversed(list(self._error_log_buffer)))
            ev_tab.setRowCount(len(events))
            for row, (ts, bot_id, err, consec) in enumerate(events):
                ev_tab.setItem(row, 0, QTableWidgetItem(str(ts)))
                _bid_short = (
                    str(bot_id)[:8] + "…" if len(str(bot_id)) > 8 else str(bot_id)
                )
                ev_tab.setItem(row, 1, QTableWidgetItem(_bid_short))
                ev_tab.setItem(row, 2, QTableWidgetItem(str(consec)))
                ev_tab.setItem(row, 3, QTableWidgetItem(str(err)))
            for column, words in enumerate(
                window_surface.ERROR_LOG_EVENT_COLUMN_TOOLTIPS
            ):
                set_description(ev_tab.horizontalHeaderItem(column), words)
            events_at = tabs.addTab(ev_tab, f"Recent events ({len(events)})")
            set_description(tabs, window_surface.ERROR_LOG_EVENTS_TOOLTIP, events_at)

            snap = QTableWidget()
            snap.setColumnCount(5)
            snap.setHorizontalHeaderLabels(
                ["Bot", "Asset", "Lifetime errors", "Consecutive (now)", "Last error"]
            )
            snap.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
            snap.setEditTriggers(QAbstractItemView.NoEditTriggers)
            try:
                _bots = list(self._bot_manager._bots.values())
            except (AttributeError, RuntimeError) as roster_exc:
                logger.warning(
                    "Error Log: the bot roster would not read (%s: %s); the "
                    "per-bot tab draws no rows",
                    type(roster_exc).__name__,
                    roster_exc,
                )
                _bots = []
            snap.setRowCount(len(_bots))
            for row, bot in enumerate(_bots):
                try:
                    _bid = str(getattr(bot, "bot_id", ""))[:8]
                    _asset = str(getattr(bot.config, "target_asset", ""))
                    _tot = int(getattr(bot.stats, "total_errors", 0) or 0)
                    _con = int(getattr(bot.stats, "consecutive_errors", 0) or 0)
                    _last = str(getattr(bot.stats, "last_error", "") or "—")
                except (AttributeError, TypeError, ValueError) as row_exc:
                    logger.debug(
                        "Error Log: one bot row drew placeholders: %s",
                        row_exc,
                    )
                    _bid, _asset, _tot, _con, _last = "?", "?", 0, 0, "?"
                snap.setItem(row, 0, QTableWidgetItem(_bid))
                snap.setItem(row, 1, QTableWidgetItem(_asset))
                snap.setItem(row, 2, QTableWidgetItem(str(_tot)))
                snap.setItem(row, 3, QTableWidgetItem(str(_con)))
                snap.setItem(row, 4, QTableWidgetItem(_last))
            for column, words in enumerate(
                window_surface.ERROR_LOG_SNAPSHOT_COLUMN_TOOLTIPS
            ):
                set_description(snap.horizontalHeaderItem(column), words)
            snap_at = tabs.addTab(snap, f"Per-bot snapshot ({len(_bots)})")
            set_description(tabs, window_surface.ERROR_LOG_SNAPSHOT_TOOLTIP, snap_at)

            btns = QHBoxLayout()
            btns.addStretch(1)
            btn_reset = QPushButton("Reset all errors")
            set_description(btn_reset, window_surface.ERROR_LOG_RESET_TOOLTIP)

            def _reset_all_errors():
                self._error_log_buffer.clear()
                try:
                    for _bot in self._bot_manager._bots.values():
                        try:
                            _bot.stats.total_errors = 0
                            _bot.stats.consecutive_errors = 0
                            _bot.stats.last_error = ""
                        except (AttributeError, TypeError, ValueError) as _stat_exc:
                            logger.warning(
                                "Reset all errors: one bot's counters "
                                "were NOT cleared (%s: %s); the error "
                                "card still counts it.",
                                type(_stat_exc).__name__,
                                _stat_exc,
                            )
                            continue
                    try:
                        self._bot_manager.save_all_state()
                    except Exception as _save_exc:
                        logger.warning(
                            "Reset all errors: state was cleared in "
                            "memory but NOT saved (%s: %s); a restart "
                            "will restore the old counters.",
                            type(_save_exc).__name__,
                            _save_exc,
                        )
                except (AttributeError, RuntimeError, TypeError) as _reset_exc:
                    logger.warning(
                        "Reset all errors: the bot roster could not be "
                        "walked (%s: %s); per-bot counters were left "
                        "as they were.",
                        type(_reset_exc).__name__,
                        _reset_exc,
                    )
                dlg.accept()

            btn_reset.clicked.connect(_reset_all_errors)
            btns.addWidget(btn_reset)
            btn_close = QPushButton("Close")
            set_description(btn_close, window_surface.ERROR_LOG_CLOSE_TOOLTIP)
            btn_close.clicked.connect(dlg.accept)
            btns.addWidget(btn_close)
            v.addLayout(btns)
            return dlg

        def _on_bot_log(self, event) -> None:
            """Prefix each bot log line with [TICKER/last4] for the Trading Gate
            Activity, leaving out a line whose ``GATE_ACTIVITY_KEY`` is False."""
            message = event.data.get("message", "")
            if not (message and self._status_log):
                return
            if event.data.get(GATE_ACTIVITY_KEY) is False:
                return
            bot_id = event.data.get("bot_id", "")
            prefix = ""
            if bot_id:
                try:
                    bot = (
                        self._bot_manager.get_bot(bot_id) if self._bot_manager else None
                    )
                    if bot is not None:
                        ticker = getattr(bot.config, "target_asset", "")
                        id_tail = bot_id[-4:] if len(bot_id) >= 4 else bot_id
                        if ticker:
                            prefix = f"[{ticker}/{id_tail}] "
                        else:
                            prefix = f"[{id_tail}] "
                    else:
                        prefix = (
                            f"[{bot_id[-8:]}] " if len(bot_id) >= 8 else f"[{bot_id}] "
                        )
                except (AttributeError, IndexError, TypeError) as prefix_exc:
                    logger.debug(
                        "status log: bot ticker not read, the line carries a "
                        "short prefix: %s",
                        prefix_exc,
                    )
                    prefix = f"[{bot_id[-8:]}] " if len(bot_id) >= 8 else ""
            # The writer names the kind on its own emit; a writer naming none
            # sends None and the line draws plain.
            # A per-tick writer also sends ``lights``, resolved on its own emit.
            self._status_log.log(
                prefix + message,
                "info",
                kind=event.data.get("kind"),
                lights=event.data.get("lights"),
            )

        def _on_wire_created(self, event) -> None:
            """Log the new wire; warn while ``profit_folding_active`` is off."""
            source_id = event.data.get("source_id", "")
            if not self._bot_manager:
                return
            bot = self._bot_manager.get_bot(source_id)
            if not bot:
                return
            target_id = str(event.data.get("target_id", ""))
            line = (
                f"Wire active: {source_id[:8]} → {target_id[:8]} at "
                f"{event.data.get('pct')}% of each sale's Profit."
            )
            if getattr(bot.config, "profit_folding_active", True):
                self._status_log.log(line, "success")
                return
            self._status_log.log(
                f"{line} Profit Folding is off for {source_id[:8]}: its sales still "
                f"send this wire its share of each sale's Profit, and its folds grow "
                f"no Target Balance.",
                "warning",
            )

        def _draw_ai_monitor_pill(self, enabled: bool) -> None:
            """The status strip's AI pill for ``enabled`` and the package reading.

            ``monitor_package_absence`` answers ``MONITOR_MISSING_LABEL`` and an
            installed client answers READY.
            """
            from ..trading.live_monitor import (
                MONITOR_MISSING_LABEL,
                monitor_package_absence,
            )

            if not enabled:
                text, colour = "AI: OFF", ds.TEXT_PLACEHOLDER
            elif monitor_package_absence():
                text, colour = MONITOR_MISSING_LABEL, ds.WARNING
            else:
                text, colour = "AI: READY", ds.STATUS_AUTHENTICATED
            self._ai_monitor_label.setText(text)
            self._ai_monitor_label.setStyleSheet(
                f"color: {colour}; font-size: 10px; padding: 0 8px; "
                "font-family: Consolas;"
            )

        def _log_ai_monitor_absence(self) -> None:
            """Write ``monitor_package_absence`` to the Console when it answers one.

            ``_init_live_monitor`` and ``_on_live_settings_changed`` both call it.
            """
            from ..trading.live_monitor import monitor_package_absence

            absence = monitor_package_absence()
            if absence:
                self._status_log.log(absence, "warning")

        def _init_live_monitor(self) -> None:
            """Initialize LiveMonitor from saved settings."""
            if not self._settings or not self._bot_manager:
                return
            from ..core.settings import AIMonitorSettings

            ai_cfg = self._settings.get("ai_monitor", {})
            if ai_cfg.get("enabled") and ai_cfg.get("api_key"):
                self._bot_manager.configure_live_monitor(ai_cfg)
                phrase = ai_cfg.get("connect_phrase", "")[:20]
                wait = ai_cfg.get("interval_hours", AIMonitorSettings.interval_hours)
                self._status_log.log(
                    f"AI Monitor enabled (phrase: '{phrase}...', "
                    f"interval: {wait}h)",
                    "info",
                )
                self._log_ai_monitor_absence()
            else:
                self._status_log.log(
                    "AI Monitor: disabled (configure in Settings → AI Monitor)",
                    ds.TEXT_MUTED,
                )

        def _on_ai_feedback(self, event) -> None:
            """Update the AI status label, log the feedback, journal it when enabled."""
            data = event.data if hasattr(event, "data") else {}
            feedback = data.get("feedback", "")
            authenticated = data.get("authenticated", False)

            if hasattr(self, "_ai_monitor_label"):
                if authenticated:
                    self._ai_monitor_label.setText("AI: ✓ AUTH")
                    self._ai_monitor_label.setStyleSheet(
                        f"color: {ds.SUCCESS}; font-size: 10px; padding: 0 8px; "
                        "font-family: Consolas; font-weight: bold;"
                    )
                else:
                    self._ai_monitor_label.setText("AI: ⚠ UNAUTH")
                    self._ai_monitor_label.setStyleSheet(
                        f"color: {ds.WARNING}; font-size: 10px; padding: 0 8px; "
                        "font-family: Consolas; font-weight: bold;"
                    )
            if feedback:
                tag = "✓ AUTH" if authenticated else "⚠ UNAUTH"
                self._status_log.log(
                    f"[AI MONITOR {tag}] {feedback[:200]}",
                    ds.STATUS_AUTHENTICATED if authenticated else ds.WARNING,
                )
                ai_cfg = self._settings.get("ai_monitor", {}) if self._settings else {}
                if ai_cfg.get("log_feedback"):
                    try:
                        from ..trading.reconciliation import TradeJournal

                        TradeJournal().record_from_trade(
                            bot_id="AI_MONITOR",
                            symbol="SYSTEM",
                            action="AI_FEEDBACK",
                            side="neutral",
                            price=0.0,
                            quantity=0.0,
                            reason=feedback[:500],
                        )
                    except Exception:
                        logger.exception(
                            "AI feedback note was not written to " "the journal"
                        )

        def _on_bot_clicked(self, bot_id: str) -> None:
            if not self._bot_manager:
                return
            bot = self._bot_manager.get_bot(bot_id)
            if not bot:
                return

            from .variant_surface import BOT_LIVE_SETTINGS, surface_class

            _cls = surface_class(BOT_LIVE_SETTINGS)
            saved_geometry = None
            saved_tab_index = None
            current_bot = bot
            while current_bot is not None:
                dlg = _cls(current_bot, self._bot_manager, self)
                dlg.settings_changed.connect(self._on_live_settings_changed)
                if saved_geometry is not None:
                    try:
                        dlg.setGeometry(saved_geometry)
                    except Exception as geometry_exc:
                        logger.debug(
                            "bot settings geometry restore failed: %s",
                            geometry_exc,
                        )
                if saved_tab_index is not None:
                    try:
                        dlg._tabs.setCurrentIndex(int(saved_tab_index))
                    except Exception as tab_index_exc:
                        logger.debug(
                            "bot settings tab restore failed: %s",
                            tab_index_exc,
                        )
                dlg.exec()
                try:
                    saved_geometry = dlg.geometry()
                except (AttributeError, RuntimeError) as geometry_read_exc:
                    logger.debug(
                        "bot settings geometry not captured, the next "
                        "dialog opens at its default position: %s",
                        geometry_read_exc,
                    )
                    saved_geometry = None
                try:
                    saved_tab_index = dlg.active_tab_index()
                except (AttributeError, RuntimeError) as tab_read_exc:
                    logger.debug(
                        "bot settings tab not captured, the next dialog "
                        "opens on its default tab: %s",
                        tab_read_exc,
                    )
                    saved_tab_index = None
                target_id = getattr(dlg, "_pending_navigate_to", None)
                if not target_id:
                    break
                next_bot = self._bot_manager.get_bot(target_id)
                if next_bot is None:
                    break
                current_bot = next_bot

        def _on_live_settings_changed(self, bot_id: str, changes: dict):
            """Log the changed live-settings fields and play the state-change sound."""
            self._status_log.log(
                f"Bot {bot_id[:8]}: settings updated live — "
                f"{', '.join(f'{k}={v}' for k, v in changes.items())}",
                "success",
            )
            from ..core.sound_engine import get_sound_engine

            get_sound_engine().play_state_change()

        def _schedule_async(self, coro):
            """Run `coro` on `_async_loop`, returning its Future or None on fallback."""
            if self._async_loop:
                return asyncio.run_coroutine_threadsafe(coro, self._async_loop)
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(asyncio.run, coro)
            return None

        def _schedule_coalesced(
            self, slot: str, coro, calls: int, venue: str = "", mark=None
        ) -> None:
            """Hand the ``ReadAsk`` of ``coro`` to the ``ReadSlot`` named ``slot``."""
            from .read_slot import ReadAsk, ReadSlot

            slots = getattr(self, "_read_slots", None)
            if slots is None:
                slots = dict[str, ReadSlot]()
                self._read_slots = slots
            if slot not in slots:
                slots[slot] = ReadSlot(slot)
            ask = ReadAsk(coro, calls, venue, mark or float)
            slots[slot].ask(ask, self._schedule_async)

        def _end_reads(self, eid: str = "") -> None:
            """End every read in ``_read_slots``, or those that ``may_ask`` *eid*."""
            slots = getattr(self, "_read_slots", None) or {}
            for name, held in list(slots.items()):
                if not eid or held.may_ask(eid):
                    slots.pop(name).end()

        def _venue_start_on_way(self, bot_id: str) -> bool:
            """True while ``_venue_starts`` holds an unfinished start for *bot_id*."""
            held = getattr(self, "_venue_starts", {}).get(bot_id)
            return held is not None and not held.done()

        def _begin_venue_start(self, bot, command: str, sound, route: str) -> None:
            """Schedule ``_run_venue_start`` unless ``_venue_start_on_way`` reads True, and keep its Future."""
            from concurrent.futures import Future

            if self._venue_start_on_way(bot.bot_id):
                return
            future = self._schedule_async(
                self._run_venue_start(bot, command, sound, route)
            )
            if future is not None:
                starts = getattr(self, "_venue_starts", None)
                if starts is None:
                    starts = self._venue_starts = dict[str, Future]()
                starts[bot.bot_id] = future

        def _end_venue_starts(
            self, reason: str, eid: str = "", bot_id: str = ""
        ) -> None:
            """Cancel each start ``_venue_start_on_way`` reads, on *eid* or of *bot_id* where given, and log ``START_ENDED_FORMAT``."""
            for held_id in list(getattr(self, "_venue_starts", {})):
                held = self._bot_manager.get_bot(held_id) if self._bot_manager else None
                venue = held.config.exchange_id if held is not None else ""
                if not self._venue_start_on_way(held_id):
                    continue
                if (eid and venue != eid) or (bot_id and held_id != bot_id):
                    continue
                self._venue_starts[held_id].cancel()
                self._status_log.log(
                    START_ENDED_FORMAT.format(
                        bot_id=held_id, venue=venue.capitalize(), reason=reason
                    ),
                    "warning",
                )

        def _venue_lock(self, eid: str) -> asyncio.Lock:
            """The ``asyncio.Lock`` that runs one ``_connect_exchange_for_bot`` of *eid* at a time."""
            locks = getattr(self, "_venue_locks", None)
            if locks is None:
                locks = self._venue_locks = dict[str, asyncio.Lock]()
            if eid not in locks:
                locks[eid] = asyncio.Lock()
            return locks[eid]

        def closeEvent(self, event) -> None:
            """Run ``_end_venue_starts``, ``_end_preflight`` and ``_end_reads``, then close the window."""
            self._end_venue_starts(WINDOW_CLOSE_ENDS_START)
            self._end_preflight(WINDOW_CLOSE_ENDS_START)
            self._end_reads()
            super().closeEvent(event)

        def _live_connector(self, eid: str):
            """Return the connector held for *eid* while it reports connected.

            A held connector that reports disconnected is released and dropped
            from `_exchange_connectors`, so the caller builds a fresh one.
            """
            held = self._exchange_connectors.get(eid)
            if held is None:
                return None
            if getattr(held, "is_connected", False):
                return held
            self._release_connector(eid)
            return None

        def _release_connector(self, eid: str) -> None:
            """Drop *eid* from `_exchange_connectors`, end its reads and call `release` on its connector."""
            self._end_reads(eid)
            held = self._exchange_connectors.pop(eid, None)
            release = getattr(held, "release", None)
            if release is not None:
                try:
                    release()
                except Exception as exc:
                    logger.warning("connector release for %s failed: %s", eid, exc)

        def _wire_connector_for_bot(self, connector, bot) -> None:
            """Register *bot*'s symbol on *connector* and feed the history tab."""
            try:
                connector.add_scan_symbol(bot.config.symbol)
                tab = getattr(self, "_trade_history_tab", None)
                if tab is not None:
                    connector.set_history_callback(tab.get_history_callback())
            except Exception as exc:
                logger.warning("pre-connect history wiring failed: %s", exc)

        def _held_broker(self, eid: str):
            """The broker connector held for *eid*, or None where the slot holds
            a crypto connector or nothing.

            A broker connector holds no scan thread and no venue handle, so it is
            reused whether or not its session is open; one object serves every bot
            on that broker.
            """
            from ..stocks.broker_base import BrokerBase

            held = self._exchange_connectors.get(eid)
            return held if isinstance(held, BrokerBase) else None

        def _broker_exchange(self, eid: str, broker):
            """The ``BrokerExchange`` holding *broker* for *eid*, built once and
            reused.

            A venue whose held exchange wraps a different broker object gets a
            fresh one, so ``BotManager.set_connector`` registers one object per
            broker and every bot on that venue trades through it.
            """
            from ..stocks.broker_exchange import BrokerExchange

            held = self._broker_exchanges.get(eid)
            if isinstance(held, BrokerExchange) and held.broker is broker:
                return held
            built = BrokerExchange(broker)
            self._broker_exchanges[eid] = built
            return built

        def _written_crypto_credential(self, eid: str) -> tuple[str, str, str]:
            """The stored API key, signing key and account number for *eid*,
            decrypted, and ("", "", "") where no entry holds the first two.

            ``_connect_written_crypto_for_bot`` hands these to ``connect``, where
            the second signs a request and the third names the account the order
            path takes.
            """
            exchanges = self._settings.list_exchanges() if self._settings else []
            stored = None
            for entry in exchanges:
                if entry.get("exchange_id") == eid:
                    stored = entry
                    break
            if not stored:
                return "", "", ""
            if not stored.get("api_key_enc") or not stored.get("api_secret_enc"):
                return "", "", ""

            from ..core.encryption import decrypt, vault_phrase

            master = vault_phrase(self._settings.get("username", ""))
            account_number = ""
            if stored.get("passphrase_enc"):
                account_number = decrypt(stored["passphrase_enc"], master)
            return (
                decrypt(stored["api_key_enc"], master),
                decrypt(stored["api_secret_enc"], master),
                account_number,
            )

        def _record_broker_markets(self, connector) -> tuple[int, str]:
            """Record every asset record *connector* holds and answer the row
            count written with the failure that stopped it, "" where none did.

            ``BrokerBase.record_markets`` reads each record through the broker's
            own ``market_rules``, so no broker is contacted.
            """
            try:
                return len(connector.record_markets(connector.held_assets())), ""
            except Exception as exc:
                failure = f"{type(exc).__name__}: {exc}"
                logger.warning(
                    "broker markets for %s not recorded: %s",
                    getattr(connector, "exchange_id", "<unknown broker>"),
                    failure,
                )
                return 0, failure

        def _broker_credential(self, eid: str, sector: str = "") -> tuple[str, str]:
            """The stored credential pair for *eid* on *sector*, decrypted, and
            ("", "") where the venue holds no entry or no second token.

            ``ata_spm_signin.credential_store_fields`` names the two fields, so a
            venue signing in at a browser is read from its own pair and never
            from the typed key its other sectors sign with.
            """
            from ..trading.ata_spm_signin import credential_store_fields

            first, second = credential_store_fields(eid, sector)
            exchanges = self._settings.list_exchanges() if self._settings else []
            stored = None
            for entry in exchanges:
                if entry.get("exchange_id") == eid:
                    stored = entry
                    break
            if not stored:
                return "", ""
            if not stored.get(first) or not stored.get(second):
                return "", ""

            from ..core.encryption import decrypt, vault_phrase

            master = vault_phrase(self._settings.get("username", ""))
            return (
                decrypt(stored[first], master),
                decrypt(stored[second], master),
            )

        def _ask_for_venue_connection(self, eid: str, sector: str) -> None:
            """Open ``_run_settings_window`` on Exchanges with *eid* bound, on the class ``wing_showing_venue`` answers for *sector*."""
            from .main_tabs.settings_dialog_surface import (
                START_ROUTE,
                wing_showing_venue,
            )

            self._status_log.log(
                CONNECTION_WANTED_FORMAT.format(
                    venue=eid.capitalize(), sector=sector or "active"
                ),
                "warning",
            )
            self._run_settings_window(wing_showing_venue(eid, sector), START_ROUTE, eid)

        async def _open_broker_session(
            self, connector, eid: str, sector: str = ""
        ) -> tuple[bool, str]:
            """Open *connector*'s session with the stored credential for *eid* on
            *sector* and answer whether it opened with the refusal that stopped
            it.

            ``BrokerBase.open_session`` contacts the broker, so a venue with no
            stored credential is refused here and nothing is sent.
            ``broker_paper_route`` picks the route: a broker publishing a paper
            one opens on ``BROKER_SESSION_PAPER`` and a broker publishing none
            opens live, because asking for a host the venue does not serve
            refuses every session.
            """
            from ..exchange.ccxt_connector import CONNECT_LIMIT_SEC
            from ..stocks.broker_base import broker_paper_route

            if getattr(connector, "is_connected", False):
                if self._settings and self._settings.get_exchange(eid) is None:
                    return False, VENUE_NOT_STORED
                return True, ""
            try:
                api_key, api_secret = self._broker_credential(eid, sector)
            except Exception as exc:
                return False, f"the stored credential would not decrypt: {exc}"
            if not api_key or not api_secret:
                return False, NO_BROKER_CREDENTIAL
            paper = BROKER_SESSION_PAPER and broker_paper_route(connector)
            try:
                opened = bool(
                    await asyncio.wait_for(
                        connector.open_session(api_key, api_secret, paper),
                        CONNECT_LIMIT_SEC,
                    )
                )
            except asyncio.TimeoutError as exc:
                refusal = str(exc) or BROKER_CALL_UNANSWERED_FORMAT.format(
                    limit=CONNECT_LIMIT_SEC
                )
                logger.warning("broker session for %s not opened: %s", eid, refusal)
                return False, refusal
            except Exception as exc:
                refusal = f"{type(exc).__name__}: {exc}"
                logger.warning("broker session for %s not opened: %s", eid, refusal)
                return False, refusal
            if opened:
                return True, ""
            return False, getattr(connector, "session_refusal", "") or "refused"

        async def _read_broker_markets(self, connector, eid: str) -> tuple[int, str]:
            """Read *connector*'s asset list over its open session and record it,
            answering the row count written with the failure that stopped it.

            ``list_assets`` needs the session ``_open_broker_session`` opened, and
            runs once a session: a second bot records what the first read.
            """
            from ..exchange.ccxt_connector import CONNECT_LIMIT_SEC

            if not connector.held_assets():
                try:
                    await asyncio.wait_for(connector.list_assets(), CONNECT_LIMIT_SEC)
                except asyncio.TimeoutError as exc:
                    failure = str(exc) or BROKER_CALL_UNANSWERED_FORMAT.format(
                        limit=CONNECT_LIMIT_SEC
                    )
                    logger.warning("broker assets for %s not read: %s", eid, failure)
                    return 0, failure
                except Exception as exc:
                    failure = f"{type(exc).__name__}: {exc}"
                    logger.warning("broker assets for %s not read: %s", eid, failure)
                    return 0, failure
            return self._record_broker_markets(connector)

        async def _connect_broker_for_bot(self, bot) -> tuple[bool, str]:
            """Build or reuse the broker's connector, open its session, record its
            markets and hand it to *bot* as a ``BrokerExchange``; returns
            (ok, message).

            ``ok`` is True once the session opened and the market rules recorded,
            and ``BrokerExchange`` answers the ``ExchangeInterface`` members
            ``BotContainer`` reads.
            """
            from ..exchange.api_logger import get_api_log
            from ..stocks.alpaca_connector import broker_connector_class

            _log = get_api_log()
            eid = bot.config.exchange_id

            _log.record(
                exchange=eid,
                action="BROKER_CONNECT",
                reason=f"Connecting bot {bot.bot_id} to {eid.capitalize()}",
                result="Building the broker connector...",
                level="info",
                data_usage="No broker is contacted while the connector is built",
            )

            connector = self._held_broker(eid)
            built_now = connector is None
            if connector is None:
                connector_class = broker_connector_class(eid)
                if connector_class is None:
                    msg = (
                        f"No broker connector for {eid.capitalize()}. "
                        f"The venue has no connector module."
                    )
                    _log.record(
                        exchange=eid,
                        action="BROKER_CONNECT_FAILED",
                        reason="No broker connector class for this venue",
                        result=msg,
                        level="error",
                        data_usage="Bot cannot trade without a venue connector",
                    )
                    return False, msg
                connector = connector_class()
                self._exchange_connectors[eid] = connector

            exchange = self._broker_exchange(eid, connector)
            self._wire_connector_for_bot(exchange, bot)

            try:
                bot.exchange = exchange
            except Exception as exc:
                msg = f"Bot {bot.bot_id} would not accept the {eid} connector: {exc}"
                _log.record(
                    exchange=eid,
                    action="BROKER_CONNECT_FAILED",
                    reason="The bot refused the connector",
                    result=msg,
                    level="error",
                    data_usage="Bot cannot trade without a venue connector",
                )
                return False, msg

            try:
                if getattr(self, "_bot_manager", None):
                    self._bot_manager.set_connector(exchange)
            except Exception as exc:
                logger.warning("set_connector failed for %s: %s", eid, exc)

            _log.record(
                exchange=eid,
                action="BROKER_CONNECTOR_BUILT",
                reason=(
                    f"{eid.capitalize()} connector built"
                    if built_now
                    else f"{eid.capitalize()} connector reused"
                ),
                result=f"Opening the {eid.capitalize()} session...",
                level="info",
                data_usage="No market is read until the session is open",
            )

            venue = eid.capitalize()
            sector = str(getattr(bot, "sector", "") or "")
            opened, refusal = await self._open_broker_session(connector, eid, sector)

            if not opened:
                msg = (
                    f"{venue} session not opened: {refusal}. No market list was "
                    f"read, and the market rules already recorded for {venue} "
                    f"are unchanged."
                )
                _log.record(
                    exchange=eid,
                    action="BROKER_SESSION_REFUSED",
                    reason=refusal,
                    result=msg,
                    level="error",
                    data_usage="No market was read and no rule row was written",
                )
                return False, msg

            from ..stocks.broker_base import session_mode_words

            route = session_mode_words(getattr(connector, "session_mode", ""))

            _log.record(
                exchange=eid,
                action="BROKER_SESSION_OPEN",
                reason=f"{venue} accepted the stored credential {route}",
                result=f"Reading the {venue} market list...",
                level="success",
                data_usage="Recorded market rules size every later order",
            )

            recorded, failure = await self._read_broker_markets(connector, eid)

            if failure:
                msg = (
                    f"{venue} session is open {route} and its markets were NOT "
                    f"recorded: {failure}. An order on {venue} would be sized "
                    f"without the venue's own rules."
                )
                _log.record(
                    exchange=eid,
                    action="BROKER_MARKETS_NOT_RECORDED",
                    reason=failure,
                    result=msg,
                    level="error",
                    data_usage="Without recorded rules an order is sized blind",
                )
                return False, msg

            msg = (
                f"{venue} session is open {route} and {recorded} market rule "
                f"row(s) recorded. The bot holds the {venue} broker as its "
                f"exchange and trades the {sector or 'active'} sector through it."
            )
            _log.record(
                exchange=eid,
                action="BROKER_MARKETS_RECORDED",
                reason=f"{recorded} market rule row(s) written for {eid}",
                result=msg,
                level="success",
                data_usage="Recorded market rules size every later order",
            )
            return True, msg

        async def _connect_written_crypto_for_bot(self, bot) -> tuple[bool, str]:
            """Build or reuse the hand-written crypto connector for *bot*'s venue,
            hold the stored credential on it and hand it to *bot*; returns
            (ok, message).

            ``crypto_connector_class`` names the class, and no read method is
            called while the connector is built.
            """
            from ..exchange.api_logger import get_api_log
            from ..exchange.robinhood_connector import crypto_connector_class

            _log = get_api_log()
            eid = bot.config.exchange_id
            venue = eid.capitalize()

            _log.record(
                exchange=eid,
                action="BOT_CONNECT",
                reason=f"Connecting bot {bot.bot_id} to {venue}",
                result="Building the hand-written crypto connector...",
                level="info",
                data_usage="No venue is contacted while the connector is built",
            )

            connector_class = crypto_connector_class(eid)
            if connector_class is None:
                msg = (
                    f"No hand-written connector for {venue}. "
                    f"The venue has no connector module."
                )
                _log.record(
                    exchange=eid,
                    action="BOT_CONNECT_FAILED",
                    reason="No hand-written connector class for this venue",
                    result=msg,
                    level="error",
                    data_usage="Bot cannot trade without a venue connector",
                )
                return False, msg

            api_key, signing_key, account_number = self._written_crypto_credential(eid)
            if not api_key or not signing_key:
                msg = (
                    f"No API credentials for {venue}. Add them in Settings. "
                    f"No connector was built."
                )
                _log.record(
                    exchange=eid,
                    action="BOT_CONNECT_FAILED",
                    reason="No API credentials stored",
                    result=msg,
                    level="error",
                    data_usage="No connector is built and nothing is signed",
                )
                return False, msg

            connector = self._live_connector(eid)
            built_now = connector is None
            if connector is None:
                connector = connector_class()

            self._wire_connector_for_bot(connector, bot)

            if not getattr(connector, "is_connected", False):
                try:
                    await connector.connect(api_key, signing_key, account_number)
                except Exception as exc:
                    msg = (
                        f"{venue} connector would not hold the credential: "
                        f"{type(exc).__name__}: {exc}"
                    )
                    _log.record(
                        exchange=eid,
                        action="BOT_CONNECT_FAILED",
                        reason=f"{type(exc).__name__}: {exc}",
                        result=msg,
                        level="error",
                        data_usage="No request was signed and no order was sent",
                    )
                    return False, msg

            if not getattr(connector, "is_connected", False):
                msg = (
                    f"The {venue} connector holds no credential, so no request "
                    f"can be signed. Check the stored key and secret in Settings."
                )
                _log.record(
                    exchange=eid,
                    action="BOT_CONNECT_FAILED",
                    reason="The connector reports no credential held",
                    result=msg,
                    level="error",
                    data_usage="No request was signed and no order was sent",
                )
                return False, msg

            try:
                bot.exchange = connector
            except Exception as exc:
                msg = f"Bot {bot.bot_id} would not accept the {eid} connector: {exc}"
                _log.record(
                    exchange=eid,
                    action="BOT_CONNECT_FAILED",
                    reason="The bot refused the connector",
                    result=msg,
                    level="error",
                    data_usage="Bot cannot trade without a venue connector",
                )
                return False, msg

            self._exchange_connectors[eid] = connector

            try:
                if getattr(self, "_bot_manager", None):
                    self._bot_manager.set_connector(connector)
            except Exception as exc:
                logger.warning("set_connector failed for %s: %s", eid, exc)

            msg = (
                f"{venue} connector {'built' if built_now else 'reused'} and held "
                f"by the bot. No market list and no balance was read, because "
                f"{venue} publishes no address for either. The bot runs and an "
                f"order waits on a recorded market."
            )
            _log.record(
                exchange=eid,
                action="BOT_READY",
                reason=f"{venue} connector holds the stored credential",
                result=msg,
                level="success",
                data_usage="Recorded trading pairs size every later order",
            )
            return True, msg

        def _api_access_required(self, bot) -> bool:
            """``api_access_required`` for *bot*'s exchange and ``BotContainer.sector``, read from ``_settings``."""
            from ..exchange.api_access import api_access_required

            return api_access_required(
                self._settings,
                bot.config.exchange_id,
                str(getattr(bot, "sector", "") or ""),
            )

        async def _connect_exchange_for_bot(self, bot) -> tuple[bool, str]:
            """Reuse the exchange's connector, or build one; returns (ok, message).

            ``BotContainer.sector`` picks the transport ``start_transport``
            names: the broker path, the hand-written crypto one, or the ccxt one.
            """
            from ..exchange.api_access import (
                BROKER_TRANSPORT,
                WRITTEN_TRANSPORT,
                start_transport,
            )
            from ..exchange.api_logger import get_api_log

            _log = get_api_log()
            eid = bot.config.exchange_id
            sector = str(getattr(bot, "sector", "") or "")
            transport = start_transport(eid, sector)

            if transport == BROKER_TRANSPORT:
                return await self._connect_broker_for_bot(bot)

            if transport == WRITTEN_TRANSPORT:
                return await self._connect_written_crypto_for_bot(bot)

            _log.record(
                exchange=eid,
                action="BOT_CONNECT",
                reason=f"Connecting bot {bot.bot_id} to {eid.capitalize()}",
                result="Looking up stored credentials...",
                level="info",
                data_usage="Will authenticate with exchange API and verify balance",
            )

            exchanges = self._settings.list_exchanges() if self._settings else []
            exch_config = None
            for e in exchanges:
                if e.get("exchange_id") == eid:
                    exch_config = e
                    break

            if not exch_config:
                msg = f"Exchange {eid} not found in settings. Add it in Settings first."
                _log.record(
                    exchange=eid,
                    action="BOT_CONNECT_FAILED",
                    reason="No exchange configuration found",
                    result=msg,
                    level="error",
                    data_usage="Bot cannot start without exchange configuration",
                )
                return False, msg

            if not exch_config.get("api_key_enc"):
                msg = (
                    f"No API credentials for {eid.capitalize()}. Add them in Settings."
                )
                _log.record(
                    exchange=eid,
                    action="BOT_CONNECT_FAILED",
                    reason="No API credentials stored",
                    result=msg,
                    level="error",
                    data_usage="Bot requires authenticated API access to check balances and place orders",
                )
                return False, msg

            connect_call: Optional["asyncio.Future[None]"] = None
            connector = None
            try:
                connector = self._live_connector(eid)

                if connector is not None:
                    self._wire_connector_for_bot(connector, bot)
                    _log.record(
                        exchange=eid,
                        action="BOT_CONNECT_REUSED",
                        reason=f"{eid.capitalize()} already has a live connection",
                        result=f"Reusing the {eid.capitalize()} connector, checking balances...",
                        level="info",
                        data_usage="No second session is opened and no credential is decrypted",
                    )
                else:
                    from ..core.encryption import decrypt, vault_phrase

                    master = vault_phrase(self._settings.get("username", ""))
                    api_key = decrypt(exch_config["api_key_enc"], master)
                    api_secret = decrypt(exch_config["api_secret_enc"], master)
                    # None means no stored passphrase; `sync_connect` still receives "".
                    passphrase: str | None = None
                    if exch_config.get("passphrase_enc"):
                        passphrase = decrypt(exch_config["passphrase_enc"], master)

                    _log.record(
                        exchange=eid,
                        action="BOT_AUTHENTICATING",
                        reason="Credentials decrypted, connecting to exchange API",
                        result="Calling exchange.connect()...",
                        level="info",
                        data_usage="Will load markets and verify API key validity",
                    )

                    from ..exchange.ccxt_connector import CCXTConnector

                    connector = CCXTConnector(eid)

                    # Registered before `sync_connect`, which starts the scan thread.
                    self._wire_connector_for_bot(connector, bot)

                    connect_call = asyncio.ensure_future(
                        connector.connect(api_key, api_secret, passphrase or "")
                    )
                    await asyncio.shield(connect_call)

                    _log.record(
                        exchange=eid,
                        action="BOT_CONNECTED",
                        reason="Exchange API authenticated successfully",
                        result="Markets loaded, checking balances...",
                        level="success",
                        data_usage="Bot now has a live exchange connection for trading",
                    )

                from ..exchange.data_pool import get_data_pool

                pool = get_data_pool()
                base = bot.config.base_currency
                # Extractor mode passes no target asset to `check_start_balance`.
                from ..trading.bot_container import BotMode as _BM
                from src.trading.start_balance_check import check_start_balance

                _is_extractor_mode = bot.config.mode == _BM.EXTRACTOR

                if _is_extractor_mode:
                    _target_for_helper = ""
                    _target_free_for_helper = 0.0
                else:
                    _target_for_helper = bot.config.target_asset
                    _target_free_for_helper = float(
                        (
                            await pool.get_or_fetch_balance(
                                connector, eid, _target_for_helper
                            )
                        ).free
                    )
                base_free = float(
                    (await pool.get_or_fetch_balance(connector, eid, base)).free
                )

                _base_usd_price = None
                if _is_extractor_mode and base.upper() not in {
                    "USD",
                    "USDC",
                    "USDT",
                    "DAI",
                    "BUSD",
                    "PYUSD",
                    "FDUSD",
                }:
                    try:
                        _t = await pool.get_or_fetch_ticker(
                            connector, eid, f"{base}/USD"
                        )
                        _base_usd_price = float(_t.last or 0)
                        if _base_usd_price <= 0:
                            _base_usd_price = None
                    except Exception as _exc:
                        logger.warning(
                            "could not fetch %s/USD price "
                            "for start-balance check: %s",
                            base,
                            _exc,
                        )
                        _base_usd_price = None

                _sufficient, _start_msg, bal_summary = check_start_balance(
                    is_extractor=_is_extractor_mode,
                    exchange_label=eid.capitalize(),
                    base=base,
                    base_free=base_free,
                    target=_target_for_helper,
                    target_free=_target_free_for_helper,
                    chunk_size_usd=float(
                        getattr(bot.config, "extractor_chunk_size_usd", 0) or 0
                    ),
                    target_balance=float(getattr(bot.config, "target_balance", 0) or 0),
                    base_usd_price=_base_usd_price,
                )

                if _is_extractor_mode:
                    _bc_reason = (
                        f"Checking available {base} pool for "
                        f"Extractor bot {bot.bot_id}"
                    )
                    _bc_data = (
                        f"Extractor needs {base} pool to fund "
                        f"chunks. Chunk size: "
                        f"${float(getattr(bot.config, 'extractor_chunk_size_usd', 0) or 0):.2f}"
                    )
                else:
                    _bc_reason = (
                        f"Checking available {base} and "
                        f"{bot.config.target_asset} for bot "
                        f"{bot.bot_id}"
                    )
                    _bc_data = (
                        f"Bot needs {base} to place buy orders. "
                        f"Target balance: ${bot.config.target_balance:.2f}"
                    )
                _log.record(
                    exchange=eid,
                    action="BALANCE_CHECK",
                    reason=_bc_reason,
                    result=bal_summary,
                    level="info",
                    data_usage=_bc_data,
                )

                if not _sufficient:
                    _start_reason = _start_msg or (
                        f"Insufficient balance on {eid.capitalize()} to "
                        f"start trading. {bal_summary}"
                    )
                    _log.record(
                        exchange=eid,
                        action="INSUFFICIENT_BALANCE",
                        reason="Not enough funds to start trading",
                        result=_start_reason,
                        level="error",
                        data_usage="Bot will NOT start. User must deposit funds or adjust bot configuration.",
                    )
                    return False, _start_reason

                bot.exchange = connector
                self._exchange_connectors[eid] = connector

                try:
                    if hasattr(self, "_bot_manager") and self._bot_manager:
                        self._bot_manager.set_connector(connector)
                except Exception as _exc:
                    logger.warning("set_connector failed: %s", _exc)

                _log.record(
                    exchange=eid,
                    action="BOT_READY",
                    reason="Balance verified, exchange connected",
                    result=f"Bot {bot.bot_id} ready to trade. {bal_summary}",
                    level="success",
                    data_usage="Bot will now enter the trading loop: fetch price, compute target delta, place orders",
                )

                return True, f"Connected. {bal_summary}"

            except Exception as exc:
                from ..exchange.ccxt_connector import CCXTConnector, note_venue_refusal

                note_venue_refusal(eid, exc)
                detail = CCXTConnector._format_exchange_error(exc, eid)
                msg = f"Connection failed: {detail}"
                _log.record(
                    exchange=eid,
                    action="BOT_CONNECT_FAILED",
                    reason=detail,
                    result=msg,
                    level="error",
                    data_usage="See DIAGNOSIS above for specific troubleshooting steps",
                )
                return False, msg
            finally:
                if (
                    connect_call is not None
                    and self._exchange_connectors.get(eid) is not connector
                ):
                    self._release_when_done(connector, connect_call)

        @staticmethod
        def _release_when_done(connector, connect_call) -> None:
            """Call ``connector.release`` now, or once *connect_call* ends where it still runs."""

            def release(ended) -> None:
                if not ended.cancelled():
                    ended.exception()
                connector.release()

            if connect_call.done():
                connector.release()
                return
            connect_call.add_done_callback(release)

        async def _restart_bot(self, bot, sound) -> None:
            """``bot.restart``, then the restarted line once ``bot`` reads RUNNING."""
            await bot.restart()
            await asyncio.sleep(0)
            if bot.state.value != "running" or bot.order_hold_reason():
                return
            self._status_log.log(f"✓ Bot {bot.bot_id} restarted.", "success")
            self._spool.notify(f"Bot {bot.bot_id} RESTARTED", "success")
            sound.play_state_change()

        def _on_bot_fire(self, bot_id: str) -> None:
            """Call ``force_fire(bot_id, aggressive=True)`` and play the fire sound.

            While ``order_holding_press`` names an earlier order of the bot, the press
            first asks through ``FIRE_CANCEL_TITLE``: Yes passes ``cancel_resting``,
            and No writes the bot's ``hold_press`` outcome and sends nothing.
            """
            if not self._bot_manager:
                return
            from .main_tabs.bot_status_table_surface import (
                FIRE_CANCEL_TITLE,
                fire_cancel_question,
            )

            resting = self._bot_manager.order_holding_press(bot_id)
            if resting is not None:
                answer = QMessageBox.question(
                    self,
                    FIRE_CANCEL_TITLE,
                    fire_cancel_question(resting),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                if answer != QMessageBox.Yes:
                    words = self._bot_manager.hold_press(bot_id, resting)
                    self._status_log.log(
                        f"Manual Fire on {bot_id[:8]} held: {words}.", "warning"
                    )
                    return
            try:
                ok = self._bot_manager.force_fire(
                    bot_id, aggressive=True, cancel_resting=resting is not None
                )
            except Exception as exc:
                self._status_log.log(f"Fire on {bot_id[:8]} failed: {exc}", "error")
                return
            if ok:
                first = "cancel its earlier order, then " if resting is not None else ""
                self._status_log.log(
                    f"🎯 Manual Fire (aggressive): {bot_id[:8]} will "
                    f"{first}rebalance to target on next tick "
                    f"(bypasses gates).",
                    "info",
                )
                try:
                    from ..core.sound_engine import get_sound_engine

                    get_sound_engine().play_fire()
                except Exception as fire_sound_exc:
                    logger.debug("fire sound playback failed: %s", fire_sound_exc)
            else:
                self._status_log.log(
                    f"Manual Fire unavailable for {bot_id[:8]} "
                    f"(no scrum target mode or unknown id).",
                    "warning",
                )

        def _on_trade_filled_sfx(self, event) -> None:
            """Play every clip ``trade_filled_sounds`` names for one fill.

            Buy on a filled buy, sell on a filled sell, rifle on
            SCRUM/FOLD/DIST, coins on profit above zero and drip on FOLD.
            ``fill_fields`` reads the fill in the one shape ``SettledFill`` declares.
            """
            try:
                from ..core.sound_engine import get_sound_engine
                from .main_tabs.main_window_surface import (
                    BUY_SOUND,
                    DRIP_SOUND,
                    FIRE_SOUND,
                    PROFIT_SOUND,
                    SELL_SOUND,
                    fill_fields,
                    trade_filled_sounds,
                )

                se = get_sound_engine()
                players = {
                    BUY_SOUND: se.play_buy,
                    SELL_SOUND: se.play_sell,
                    FIRE_SOUND: se.play_fire,
                    PROFIT_SOUND: se.play_profit,
                    DRIP_SOUND: se.play_drip,
                }
                fill = fill_fields(event.data)
                for name in trade_filled_sounds(
                    fill.get("type"),
                    fill.get("profit", 0) or 0,
                    fill.get("side"),
                ):
                    players[name]()
            except Exception as trade_sfx_exc:
                logger.debug("trade fill sound playback failed: %s", trade_sfx_exc)

        def _dispatch_tracking_beep(self, statuses: list) -> None:
            """Beep for the hottest scrumming bot, no sooner than its floor.

            The floor is 0.2 s in FIRE and 0.8 s in TRACK. Only
            ``_refresh_dashboard`` calls this, on the two-second timer, so the
            tick sets the rate the operator hears and neither floor binds.
            """
            import time

            hottest = None
            for s in statuses:
                if s.get("mode") != "scrumming" or s.get("hold_reason"):
                    continue
                if s.get("state") not in ("running", "paused"):
                    continue
                phase = s.get("scrum_target_mode")
                if phase == "fire":
                    hottest = "fire"
                    break
                if phase == "track" and hottest != "fire":
                    hottest = "track"

            if hottest is None:
                return

            cadence_s = 0.2 if hottest == "fire" else 0.8
            now = time.monotonic()
            last_ts = getattr(self, "_beep_last_ts", 0.0)
            if now - last_ts < cadence_s:
                return

            self._beep_last_ts = now
            try:
                from ..core.sound_engine import get_sound_engine

                get_sound_engine().play_track()
            except Exception as beep_exc:
                logger.debug("tracking beep playback failed: %s", beep_exc)

        async def _start_marked_bot(self, bot) -> None:
            """Run ``bot.start``, then lift the ``start_pending`` mark ``_on_bot_command`` set."""
            try:
                await bot.start()
            finally:
                bot.start_pending = False

        async def _run_venue_start(self, bot, command: str, sound, route: str) -> None:
            """Await ``_connect_exchange_for_bot`` under ``_venue_lock``, its reads naming *command* and *route*, then finish the Start or Restart."""
            from ..exchange.api_logger import asked_because

            success, msg, raised = False, "", None
            try:
                async with self._venue_lock(bot.config.exchange_id):
                    with asked_because(
                        f"the venue connection and start balances of bot {bot.bot_id}",
                        f"{command.capitalize()} came from {route}",
                    ):
                        success, msg = await self._connect_exchange_for_bot(bot)
            except Exception as exc:
                raised = exc
                msg = f"{type(exc).__name__}: {exc}"
            finally:
                if command == START_COMMAND:
                    bot.start_pending = success
            if command == START_COMMAND:
                self._finish_start(bot, success, msg, sound)
            else:
                self._finish_restart(bot, success, msg, raised, sound)

        def _finish_start(self, bot, success: bool, msg: str, sound) -> None:
            """Write the Start words for *bot*'s connect answer and, on *success*, schedule ``_start_marked_bot`` unless ``_coin_held`` refuses it."""
            from ..trading.coin_holder import START_PATH

            bot_id = bot.bot_id
            if not success:
                self._status_log.log(f"Cannot start bot {bot_id}: {msg}", "error")
                self._spool.notify(f"Bot {bot_id} FAILED: {msg}", "error")
                sound.play_error()
                return
            if self._coin_held(bot, START_PATH):
                bot.start_pending = False
                return

            self._status_log.log(f"✓ Bot {bot_id}: {msg}", "success")

            if not getattr(bot, "_user_verified", False):
                cfg = bot.config
                sym = cfg.symbol
                vis = "Invisible" if cfg.visibility == "internal" else "Order Book"
                mode = cfg.mode.value.upper()

                pf = "ON" if cfg.profit_folding_active else "OFF"
                hr = "ON" if cfg.hedge_rebalance_active else "OFF"
                detail = (
                    f"Mode: {mode} — {vis} | "
                    f"Target: ${cfg.target_balance:.2f} | "
                    f"Interval: {cfg.scrumming_interval_pct}% | "
                    f"TA TF: {cfg.ta_timeframe} | "
                    f"BB tol: {cfg.bb_tolerance_pct}%, strip: {cfg.bb_landing_strip_candles} | "
                    f"Advanced: travel={cfg.band_travel_pct}%, "
                    f"read={cfg.scrum_read_timeframe} | "
                    f"Hedge: {hr} (${cfg.hedge_balance:.2f}) | "
                    f"Fold: {pf}"
                )

                self._status_log.log(
                    f"⚠ REAL MONEY: Bot {bot_id[:8]} on "
                    f"{cfg.exchange_id.capitalize()} — {sym} — {detail}",
                    "warning",
                )
                self._spool.notify(
                    f"⚠ Bot {bot_id[:8]} starting on REAL — {sym}", "warning"
                )
                bot._user_verified = True

            try:
                self._schedule_async(self._start_marked_bot(bot))
                if bot.order_hold_reason():
                    return
                self._status_log.log(f"✓ Bot {bot_id} RUNNING.", "success")
                self._spool.notify(f"Bot {bot_id} RUNNING", "success")
                sound.play_state_change()
            except Exception as exc:
                bot.start_pending = False
                self._status_log.log(f"Failed to start bot {bot_id}: {exc}", "error")
                sound.play_error()

        def _finish_restart(self, bot, success: bool, msg: str, raised, sound) -> None:
            """Schedule ``_restart_bot`` after *bot*'s connect unless ``_coin_held`` refuses it, or ``bot.stop`` with the words of a failed one."""
            from ..trading.coin_holder import RESTART_PATH

            bot_id = bot.bot_id
            if raised is not None:
                self._status_log.log(
                    f"Failed to restart bot {bot_id}: {raised}", "error"
                )
                sound.play_error()
                return
            if success:
                if not self._coin_held(bot, RESTART_PATH):
                    self._schedule_async(self._restart_bot(bot, sound))
                return
            self._schedule_async(bot.stop())
            self._status_log.log(f"Cannot restart bot {bot_id}: {msg}", "error")
            sound.play_error()

        def _ask_for_missing_credential(self, bot) -> None:
            """Run ``_ask_for_venue_connection`` before a start whose broker or written venue stores no credential."""
            from ..exchange.api_access import (
                BROKER_TRANSPORT,
                WRITTEN_TRANSPORT,
                start_transport,
            )
            from ..exchange.robinhood_connector import crypto_connector_class
            from ..stocks.alpaca_connector import broker_connector_class

            eid = bot.config.exchange_id
            sector = str(getattr(bot, "sector", "") or "")
            transport = start_transport(eid, sector)
            try:
                if transport == BROKER_TRANSPORT:
                    held = self._held_broker(eid)
                    if getattr(held, "is_connected", False):
                        return
                    if held is None and broker_connector_class(eid) is None:
                        return
                    stored = all(self._broker_credential(eid, sector))
                elif transport == WRITTEN_TRANSPORT:
                    if crypto_connector_class(eid) is None:
                        return
                    stored = all(self._written_crypto_credential(eid)[:2])
                else:
                    return
            except Exception as exc:
                logger.warning("stored credential for %s not read: %s", eid, exc)
                return
            if not stored:
                self._ask_for_venue_connection(eid, sector)

        def _on_bot_command(self, bot_id: str, command: str, route: str) -> None:
            """Log ``bot_command_line`` for *command* from *route*, then run the branch ``bot_command_branch`` names."""
            if not self._bot_manager:
                return
            bot = self._bot_manager.get_bot(bot_id)
            branch = bot_command_branch(command)
            logger.info(
                bot_command_line(
                    route, command, bot.config.exchange_id if bot else None, branch
                )
            )
            if not bot:
                self._status_log.log(f"Bot {bot_id} not found.", "error")
                return
            if branch in ACCESS_GATED_BRANCHES and self._api_access_required(bot):
                from ..exchange.api_access import API_ACCESS_REQUIRED

                self._status_log.log(
                    API_ACCESS_LINE_FORMAT.format(
                        bot_id=bot_id,
                        required=API_ACCESS_REQUIRED,
                        venue=bot.config.exchange_id.capitalize(),
                    ),
                    "warning",
                )
                return
            from ..trading.coin_holder import (
                RESTART_PATH,
                ROUTED_PATH_FORMAT,
                START_PATH,
            )

            starts = {START_COMMAND: START_PATH, RESTART_COMMAND: RESTART_PATH}
            if branch in starts and self._coin_held(
                bot, ROUTED_PATH_FORMAT.format(path=starts[branch], route=route)
            ):
                return

            from ..exchange.api_logger import get_api_log

            get_api_log()
            from ..core.sound_engine import get_sound_engine

            sound = get_sound_engine()

            if branch in (PAUSE_COMMAND, STOP_COMMAND, RESTART_COMMAND):
                self._end_venue_starts(
                    PRESS_ENDS_START_FORMAT.format(command=branch.capitalize()),
                    bot_id=bot_id,
                )

            if branch == START_COMMAND:
                eid_display = bot.config.exchange_id.capitalize()
                if self._venue_start_on_way(bot_id):
                    self._status_log.log(
                        START_ON_WAY_FORMAT.format(bot_id=bot_id, venue=eid_display),
                        "info",
                    )
                    return
                bot.start_pending = True
                self._status_log.log(
                    f"⏳ Starting bot {bot_id}... Connecting to {eid_display} "
                    f"(this can take 5-15 seconds)",
                    "info",
                )
                self._spool.notify(
                    f"⏳ Bot {bot_id}: connecting to {eid_display}...", "info"
                )
                self._ask_for_missing_credential(bot)
                try:
                    self._begin_venue_start(bot, START_COMMAND, sound, route)
                except Exception as exc:
                    bot.start_pending = False
                    self._status_log.log(
                        f"Failed to start bot {bot_id}: {exc}", "error"
                    )
                    sound.play_error()

            elif branch == PAUSE_COMMAND:
                self._status_log.log(f"Pausing bot {bot_id}...", "info")
                try:
                    self._schedule_async(bot.pause())
                    self._status_log.log(f"Bot {bot_id} paused.", "warning")
                    self._spool.notify(f"Bot {bot_id} PAUSED", "warning")
                    sound.play_state_change()
                except Exception as exc:
                    self._status_log.log(
                        f"Failed to pause bot {bot_id}: {exc}", "error"
                    )

            elif branch == STOP_COMMAND:
                self._status_log.log(f"Stopping bot {bot_id}...", "info")
                try:
                    self._schedule_async(bot.stop())
                    self._status_log.log(f"Bot {bot_id} stopped.", "info")
                    self._spool.notify(f"Bot {bot_id} STOPPED", "info")
                    sound.play_state_change()
                except Exception as exc:
                    self._status_log.log(f"Failed to stop bot {bot_id}: {exc}", "error")

            elif branch == RESTART_COMMAND:
                eid_display = bot.config.exchange_id.capitalize()
                self._status_log.log(
                    f"⏳ Restarting bot {bot_id}... Reconnecting to "
                    f"{eid_display} (5-15 seconds)",
                    "info",
                )
                self._ask_for_missing_credential(bot)
                try:
                    self._begin_venue_start(bot, RESTART_COMMAND, sound, route)
                except Exception as exc:
                    self._status_log.log(
                        f"Failed to restart bot {bot_id}: {exc}", "error"
                    )
                    sound.play_error()

            elif branch == DELETE_COMMAND:
                confirm = QMessageBox.question(
                    self,
                    "Delete Bot",
                    f"Delete bot {bot_id}? This cannot be undone.",
                    QMessageBox.Yes | QMessageBox.No,
                )
                if confirm == QMessageBox.Yes:
                    self._end_venue_starts(
                        PRESS_ENDS_START_FORMAT.format(command="Delete"),
                        bot_id=bot_id,
                    )
                    # Scheduled before `unregister` so the bot is told to stop first.
                    try:
                        self._schedule_async(bot.stop())
                    except Exception as exc:
                        self._status_log.log(
                            f"Failed to stop bot {bot_id} before "
                            f"delete: {exc}. It was NOT told to "
                            f"stop and may still be trading.",
                            "error",
                        )
                    self._bot_manager.unregister(bot_id)
                    self._status_log.log(f"Bot {bot_id} deleted.", "warning")
                    self._spool.notify(f"Bot {bot_id} DELETED", "warning")
                    sound.play_state_change()

            elif branch == ADJUST_STACK_COMMAND:
                self._on_bot_clicked(bot_id)

        def fleet_locked(self) -> bool:
            """True while a sealed saved fleet is waiting for ``unlock_fleet``."""
            return bool(getattr(self, "_fleet_locked", False))

        def _refuse_while_sealed(self, exchange_id: str = "") -> bool:
            """Show ``FLEET_SEALED_CREATE_TEXT`` and answer True while
            ``launch_classification`` reads ``LAUNCH_LOCKED``."""
            if not window_surface.fleet_is_sealed(self._bot_manager):
                return False
            QMessageBox.warning(
                self, FLEET_SEALED_CREATE_TITLE, FLEET_SEALED_CREATE_TEXT
            )
            self._status_log.log(FLEET_SEALED_CREATE_TEXT, "warning")
            from ..exchange.api_logger import get_api_log

            get_api_log().record(
                exchange=exchange_id or "app",
                action=FLEET_SEALED_CREATE_ACTION,
                reason=FLEET_SEALED_CREATE_TEXT,
                result=FLEET_SEALED_CREATE_RESULT,
                level="warning",
                data_usage=FLEET_SEALED_CREATE_USAGE,
            )
            return True

        def set_fleet_start_callback(self, callback) -> None:
            """Hold what ``unlock_fleet`` runs once the fleet is in the process.

            ``main.py`` registers the same instance-guard gate the splash
            callback runs, so an unlock mid-session reaches
            ``run_fleet_sequence`` with no restart.
            """
            self._fleet_start_callback = callback

        def hold_fleet_for_unlock(self, reason: str = "") -> None:
            """Latch this window locked and put ``FLEET_LOCKED_TEXT`` in the Console.

            ``main.py`` calls it on a launch whose saved fleet is sealed, after
            every screen is already built, so the window draws unchanged and
            ``run_fleet_sequence`` starts nothing until ``unlock_fleet`` runs.
            ``_end_reads`` ends the reads the fleet's connectors were asked for.
            """
            self._fleet_locked = True
            self._end_venue_starts(FLEET_LOCK_ENDS_START)
            self._end_reads()
            self._status_log.log(FLEET_LOCKED_TEXT, "warning")
            logger.info("%s (%s)", FLEET_LOCKED_TEXT, reason or "sealed")

        def unlock_fleet(self, password: str) -> bool:
            """Open the sealed saved fleet with *password* and load it into this session.

            Answers False and leaves ``fleet_locked`` True where *password*
            does not open the master key, or the key does not open the payload;
            on True the saved bots and wires are in ``_bot_manager`` and the
            callback ``set_fleet_start_callback`` holds has run.
            """
            state_mgr = getattr(self._bot_manager, "_state_manager", None)
            if state_mgr is None:
                self._status_log.log(FLEET_UNLOCK_NO_READER_TEXT, "error")
                return False
            if not state_mgr.unlock(str(password)):
                self._status_log.log(FLEET_UNLOCK_REFUSED_TEXT, "error")
                return False

            saved = state_mgr.load_state()
            from ..core.state_manager import fleet_sealed

            if fleet_sealed(saved):
                from ..core.encryption import hold_master_key

                hold_master_key(None)
                self._status_log.log(FLEET_UNLOCK_SEALED_TEXT, "error")
                return False
            restored = self._bot_manager.restore_bots_from_state(saved)
            self._fleet_locked = False
            self._status_log.log(
                FLEET_UNLOCKED_FORMAT.format(bots=len(restored)), "success"
            )
            try:
                wires = self._bot_manager.restore_smart_wires_from_state(saved)
            except Exception as exc:
                logger.warning("Smart Wire restore after unlock raised: %s", exc)
                wires = 0
            if wires:
                self._status_log.log(
                    FLEET_UNLOCK_WIRES_FORMAT.format(wires=wires), "info"
                )

            callback = getattr(self, "_fleet_start_callback", None)
            if callback is None:
                self._status_log.log(FLEET_UNLOCK_NO_START_TEXT, "warning")
                return True
            callback()
            return True

        def run_fleet_sequence(
            self, command: str = "start", bot_ids: Optional[set[str]] = None
        ) -> int:
            """Move every eligible bot through ``_on_bot_command`` one at a
            time, with the Start All progress window open, waiting for each to
            answer ``start_settled`` before the next, and listing a held bot
            with its hold. A bot ``_api_access_required`` names is passed at
            once and listed with ``API_ACCESS_REQUIRED`` as its hold.

            This is the sequence the application runs at launch: ``main.py``
            calls it after the instance consent gate, and the command bar's
            Start All and Restart All call the same method.
            ``_offer_released_starts`` passes ``bot_ids``, and then only those
            bots are eligible. A True ``fleet_locked`` takes no bot as
            eligible. Answers how many bots it took as eligible.
            """
            if self.fleet_locked():
                logger.warning(FLEET_LOCKED_SEQUENCE_LOG, command)
                self._status_log.log(FLEET_LOCKED_TEXT, "warning")
                return 0
            if not self._bot_manager:
                return 0
            eligible = [
                bot
                for bot in self._bot_manager._bots.values()
                if fleet_takes(LIVE_FLEET_STATES, command, bot.state)
                and (bot_ids is None or bot.bot_id in bot_ids)
            ]
            total = len(eligible)
            if total == 0:
                return 0
            logger.info(
                "Fleet %s: %d bot(s) eligible, verify-then-next staggered on "
                "the GUI thread",
                command,
                total,
            )
            from .main_tabs.start_all_progress_surface import (
                BEGIN,
                BOT_HELD,
                BOT_STARTED,
                BOT_STARTING,
                BOT_TIMEOUT,
                CANCELLED,
                DONE,
                FLEET_SEQUENCE_MIN_GAP_MS,
                FLEET_SEQUENCE_POLL_INTERVAL_MS,
                FLEET_SEQUENCE_VERIFY_TIMEOUT_S,
                SequenceRun,
            )
            from .variant_surface import START_ALL_PROGRESS, surface_class

            run = SequenceRun()
            dlg = surface_class(START_ALL_PROGRESS)(run, parent=self)
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()

            bus = self._bot_manager._bus
            run.emit(bus, phase=BEGIN, total=total, started=0)

            def _move_one(idx: int) -> None:
                if idx >= total:
                    from ..exchange.market_record import FLEET_STARTED

                    run.emit(bus, phase=DONE, total=total, started=total)
                    self._scan_history_after_sequence()
                    self.read_market_record(FLEET_STARTED)
                    return
                if self.fleet_locked() or run.cancelled:
                    run.emit(bus, phase=CANCELLED, total=total, started=idx)
                    self._scan_history_after_sequence()
                    return
                bot = eligible[idx]
                run.emit(
                    bus,
                    phase=BOT_STARTING,
                    total=total,
                    started=idx,
                    bot_id=bot.bot_id,
                )
                waits = bot_command_branch(
                    command
                ) in ACCESS_GATED_BRANCHES and self._api_access_required(bot)
                from ..trading.coin_holder import (
                    RESTART_PATH,
                    ROUTED_PATH_FORMAT,
                    START_PATH,
                )

                restarts = bot_command_branch(command) == RESTART_COMMAND
                held = (
                    ""
                    if waits
                    else self._coin_held(
                        bot,
                        ROUTED_PATH_FORMAT.format(
                            path=RESTART_PATH if restarts else START_PATH,
                            route=FLEET_SEQUENCE_ROUTE,
                        ),
                    )
                )
                if held:
                    run.emit(
                        bus,
                        phase=BOT_HELD,
                        total=total,
                        started=idx + 1,
                        bot_id=bot.bot_id,
                        reason=held,
                    )
                    QTimer.singleShot(0, lambda: _move_one(idx + 1))
                    return
                try:
                    self._on_bot_command(bot.bot_id, command, FLEET_SEQUENCE_ROUTE)
                except Exception as exc:
                    logger.warning(
                        "Fleet %s of bot %s raised: %s", command, bot.bot_id, exc
                    )
                if waits:
                    from ..exchange.api_access import API_ACCESS_REQUIRED

                    run.emit(
                        bus,
                        phase=BOT_HELD,
                        total=total,
                        started=idx + 1,
                        bot_id=bot.bot_id,
                        reason=API_ACCESS_REQUIRED,
                    )
                    QTimer.singleShot(0, lambda: _move_one(idx + 1))
                    return

                started_at = [time.monotonic()]

                def _verify_or_next() -> None:
                    if self._venue_start_on_way(bot.bot_id):
                        started_at[0] = time.monotonic()
                        QTimer.singleShot(
                            FLEET_SEQUENCE_POLL_INTERVAL_MS, _verify_or_next
                        )
                        return
                    elapsed = time.monotonic() - started_at[0]
                    if run.cancelled:
                        run.emit(bus, phase=CANCELLED, total=total, started=idx)
                        self._scan_history_after_sequence()
                        return
                    if bot.start_settled():
                        hold = bot.order_hold_reason()
                        run.emit(
                            bus,
                            phase=BOT_HELD if hold else BOT_STARTED,
                            total=total,
                            started=idx + 1,
                            bot_id=bot.bot_id,
                            reason=hold,
                        )
                    elif elapsed >= FLEET_SEQUENCE_VERIFY_TIMEOUT_S:
                        run.emit(
                            bus,
                            phase=BOT_TIMEOUT,
                            total=total,
                            started=idx + 1,
                            bot_id=bot.bot_id,
                            timeout_seconds=FLEET_SEQUENCE_VERIFY_TIMEOUT_S,
                        )
                    else:
                        QTimer.singleShot(
                            FLEET_SEQUENCE_POLL_INTERVAL_MS, _verify_or_next
                        )
                        return
                    QTimer.singleShot(
                        FLEET_SEQUENCE_MIN_GAP_MS, lambda: _move_one(idx + 1)
                    )

                QTimer.singleShot(FLEET_SEQUENCE_POLL_INTERVAL_MS, _verify_or_next)

            _move_one(0)
            return total

        def _scan_history_after_sequence(self) -> None:
            """The fleet sequence's last step: ``_history_tab.refresh_because``, which asks each market for the span ``history_store`` lacks."""
            hist = getattr(self, "_history_tab", None)
            if hist is None:
                return
            try:
                hist.refresh_because(
                    "the fleet sequence ended, and fills since the store's last read "
                    "are unread"
                )
            except (AttributeError, RuntimeError) as exc:
                logger.warning(
                    "The History scan after the fleet sequence did not start: %s", exc
                )

        def _setup_market_record_timer(self) -> None:
            """Hold ``_market_record_asked`` and a single-shot ``QTimer`` that runs
            ``_read_day_old_venues``."""
            self._market_record_asked: dict[str, float] = {}
            self._market_record_timer = QTimer(self)
            self._market_record_timer.setSingleShot(True)
            self._market_record_timer.timeout.connect(self._read_day_old_venues)

        def _stored_venue_ids(self) -> list[str]:
            """Each stored venue's id, once, in stored order."""
            held = self._settings.list_exchanges() if self._settings else []
            named = (str(one.get("exchange_id") or "") for one in held)
            return list(dict.fromkeys(venue for venue in named if venue))

        def read_market_record(
            self, because: str, venues: Optional[list[str]] = None
        ) -> int:
            """Read ``venues``, or every stored venue, into the market record, each
            on its ``ReadSlot``, and answer how many it asked."""
            from ..exchange.market_record import VenueRead, wall_clock

            asked = list(venues) if venues is not None else self._stored_venue_ids()
            connectors = getattr(self, "_exchange_connectors", {}) or {}
            for venue in asked:
                read = VenueRead(venue, connectors.get(venue), because)
                self._market_record_asked[venue] = wall_clock()
                self._schedule_coalesced(
                    MARKET_RECORD_SLOT_FORMAT.format(eid=venue),
                    self._read_into_record(read),
                    MARKET_RECORD_READ_CALLS,
                    venue=venue,
                    mark=read.progress,
                )
            return len(asked)

        async def _read_into_record(self, read) -> None:
            """``read.run``, then ``_arm_market_record_timer``."""
            try:
                await read.run()
            finally:
                self._arm_market_record_timer()

        def _arm_market_record_timer(self) -> None:
            """Start ``_market_record_timer`` for the seconds ``next_read_s`` answers
            over the stored venues, and stop it where no venue is stored."""
            from ..exchange.market_record import next_read_s, wall_clock
            from ..exchange.market_rules_store import venue_written_times

            left = next_read_s(
                self._stored_venue_ids(),
                venue_written_times(),
                self._market_record_asked,
                wall_clock(),
            )
            if left is None:
                self._market_record_timer.stop()
                return
            self._market_record_timer.start(int(left * 1000))

        def _read_day_old_venues(self) -> None:
            """Read each stored venue ``due_venues`` names into the market record,
            or arm ``_market_record_timer`` again where none is due."""
            from ..exchange.market_record import DAY_OLD, due_venues, wall_clock
            from ..exchange.market_rules_store import venue_written_times

            due = due_venues(
                self._stored_venue_ids(),
                venue_written_times(),
                self._market_record_asked,
                wall_clock(),
            )
            if due:
                self.read_market_record(DAY_OLD, due)
                return
            self._arm_market_record_timer()

        def _read_added_venues(self, listed_before: set) -> int:
            """Read each stored venue ``listed_before`` did not hold into the market
            record, and answer how many were asked."""
            from ..exchange.market_record import VENUE_ADDED

            added = [
                venue
                for venue in self._stored_venue_ids()
                if venue not in listed_before
            ]
            return self.read_market_record(VENUE_ADDED, added) if added else 0

        def _global_bot_cmd(self, command: str) -> None:
            """One all-bots command from the command bar's SHIFT press.

            Start All and Restart All run ``run_fleet_sequence``, the same
            sequence the application runs at launch; Pause All and Stop All
            reach the bot manager's own coroutines, which need no venue.
            """
            if not self._bot_manager:
                return
            self._status_log.log(f"Executing {command} on all bots...", "info")
            try:
                if command == "start_all":
                    if not self.run_fleet_sequence("start"):
                        self._status_log.log(
                            "start_all: no bots eligible (none idle/stopped).", "info"
                        )
                        return
                elif command == "restart_all":
                    if not self.run_fleet_sequence("restart"):
                        self._status_log.log("restart_all: no bots held.", "info")
                        return
                elif command == "pause_all":
                    self._schedule_async(self._bot_manager.pause_all())
                elif command == "stop_all":
                    self._schedule_async(self._bot_manager.stop_all())
                self._status_log.log(f"{command} completed.", "success")
            except Exception as exc:
                self._status_log.log(f"{command} failed: {exc}", "error")

        def _open_settings(self) -> None:
            try:
                _wing = self.active_sector()
            except SectorUnknown as exc:
                self._status_log.log(f"Settings not opened: {exc}", "error")
                return
            self._status_log.log(f"Opening settings ({_wing} wing)...")
            from .main_tabs.settings_dialog_surface import SETTINGS_MENU_ROUTE

            self._run_settings_window(_wing, SETTINGS_MENU_ROUTE)

        def _run_settings_window(self, wing: str, route: str, venue: str = "") -> None:
            """Run Settings on *wing* at ``ROUTE_PAGES[route]`` and *venue*, logging ``settings_opened_line`` and ``settings_closed_line``."""
            from .main_tabs.settings_dialog_surface import (
                ROUTE_PAGES,
                settings_closed_line,
                settings_opened_line,
            )
            from .variant_surface import SETTINGS_DIALOG, surface_class

            dialog = surface_class(SETTINGS_DIALOG)(
                self._settings, self._status_log, self, wing=wing
            )
            saves = {"pressed": 0, "applied": 0}

            def _apply_save() -> None:
                saves["pressed"] += 1
                self._on_settings_changed()
                saves["applied"] += 1

            dialog.settings_changed.connect(_apply_save)
            dialog.show_tab(ROUTE_PAGES[route])
            if venue:
                dialog.bind_venue(venue)
            logger.info(
                settings_opened_line(route, wing, dialog.tab, venue, dialog.venue)
            )
            keys_before = self._stored_key_fields()
            listed_before = set(self._stored_venue_ids())
            waited = self._access_waits()
            dialog.exec()
            logger.info(settings_closed_line(route, saves["pressed"], saves["applied"]))
            dialog.deleteLater()
            self._release_changed_keys(keys_before)
            self._sync_exchange_tabs()
            self._read_added_venues(listed_before)
            self._offer_released_starts(waited)

        def _access_waits(self) -> dict:
            """``waiting_bots`` over every bot ``_bot_manager`` holds, read against ``_settings``."""
            from ..exchange.api_access import waiting_bots

            if not self._bot_manager:
                return {}
            return waiting_bots(self._bot_manager.list_bots(), self._settings)

        def _offer_released_starts(self, waited: dict) -> int:
            """Ask once per ``released_bots`` exchange whether to start its bots, and hand each Start's bots to ``run_fleet_sequence``."""
            from ..exchange.api_access import released_bots
            from .main_tabs.exchange_tab_surface import (
                ACCESS_OFFER_LATER,
                ACCESS_OFFER_START,
                ACCESS_OFFER_TITLE,
                access_offer_words,
            )

            if not waited or not self._bot_manager:
                return 0
            released = released_bots(
                waited, self._bot_manager.list_bots(), self._settings
            )
            if not released:
                return 0
            self._refresh_dashboard()
            chosen: set[str] = set()
            for eid, bot_ids in released.items():
                venue = exchange_display_name(
                    self._settings.get_exchange(eid) or {"exchange_id": eid}
                )
                box = QMessageBox(self)
                box.setIcon(QMessageBox.Icon.Question)
                box.setWindowTitle(ACCESS_OFFER_TITLE)
                box.setAccessibleName(ACCESS_OFFER_TITLE)
                box.setText(access_offer_words(venue, bot_ids))
                start = box.addButton(
                    ACCESS_OFFER_START, QMessageBox.ButtonRole.AcceptRole
                )
                later = box.addButton(
                    ACCESS_OFFER_LATER, QMessageBox.ButtonRole.RejectRole
                )
                box.setDefaultButton(later)
                box.setEscapeButton(later)
                box.exec()
                taken = box.clickedButton() is start
                box.deleteLater()
                line = OFFER_STARTED_FORMAT if taken else OFFER_DECLINED_FORMAT
                self._status_log.log(
                    line.format(venue=venue, bots=", ".join(bot_ids)), "info"
                )
                if taken:
                    chosen.update(bot_ids)
            if not chosen:
                return 0
            return self.run_fleet_sequence(START_COMMAND, chosen)

        def _stored_key_fields(self) -> dict:
            """Each stored venue's ``_enc`` fields, which ``_release_changed_keys`` compares across a window."""
            return {
                one.get("exchange_id"): {
                    name: value for name, value in one.items() if name.endswith("_enc")
                }
                for one in self._settings.list_exchanges()
            }

        def _release_changed_keys(self, before: dict) -> None:
            """Release each connected venue whose key differs from *before*, or log that a live bot keeps it."""
            from .main_tabs.settings_dialog_surface import remove_refusal

            for eid, fields in self._stored_key_fields().items():
                held = self._exchange_connectors.get(eid)
                if fields == before.get(eid, fields):
                    continue
                if not getattr(held, "is_connected", False):
                    continue
                if remove_refusal(eid, self._bot_manager):
                    self._status_log.log(
                        KEY_WAITS_FORMAT.format(venue=eid.capitalize()), "warning"
                    )
                    continue
                self._end_venue_starts(VENUE_RELEASE_ENDS_START, eid=eid)
                self._broker_exchanges.pop(eid, None)
                self._release_connector(eid)

        def _on_settings_changed(self) -> None:
            if not self._settings:
                return
            from .theme_engine import DEFAULT_THEME_NAME, stored_theme

            theme = stored_theme(self._settings.get("theme", DEFAULT_THEME_NAME))
            self._switch_theme(theme, self._stored_accent())

            # A saved SMS page reaches the engine here, so a changed number or
            # switch applies without a restart.
            from src.core.sms_engine import (
                SETTINGS_GROUP,
                get_sms_engine,
                sms_config_from_settings,
            )

            get_sms_engine().update_config(
                sms_config_from_settings(self._settings.get(SETTINGS_GROUP, {}))
            )

            # Save emits settings_changed, and settings_changed is the only
            # caller of push_ta_weights.
            from src.trading.ta_engine import weights_from_settings

            if self._bot_manager:
                self._bot_manager.push_ta_weights(
                    weights_from_settings(
                        self._settings.get("ta_indicator_weights", {})
                    )
                )

            ai_cfg = self._settings.get("ai_monitor", {})
            if self._bot_manager:
                self._bot_manager.configure_live_monitor(ai_cfg)
                monitor_on = bool(ai_cfg.get("enabled") and ai_cfg.get("api_key"))
                self._draw_ai_monitor_pill(monitor_on)
                if monitor_on:
                    self._status_log.log(
                        f"AI Monitor reconfigured (phrase: '{ai_cfg.get('connect_phrase', '')[:20]}...')",
                        "info",
                    )
                    self._log_ai_monitor_absence()

            self._status_log.log("Settings saved.", "success")

        def _reset_settings(self) -> None:
            """Confirm, naming each stored venue's ``resting_orders_at`` reading, then call `reset_defaults` and tell the operator to restart."""
            from .main_tabs import settings_dialog_surface as sds

            stored = self._settings.list_exchanges() if self._settings else []
            resting = {
                eid: sds.resting_orders_at(eid, self._bot_manager)
                for eid in (one.get("exchange_id", "") for one in stored)
                if eid
            }
            orders_words = sds.reset_resting_words(resting)
            confirm = QMessageBox.question(
                self,
                "Reset All Settings",
                "This will clear ALL settings, exchanges, and stored credentials.\n"
                "The application will restart with the setup wizard.\n\n"
                + (orders_words + "\n\n" if orders_words else "")
                + "Are you sure?",
                QMessageBox.Yes | QMessageBox.No,
            )
            accepted = confirm == QMessageBox.Yes
            if accepted and self._settings:
                self._settings.reset_defaults()
            head, answer = (
                (sds.VENUE_REMOVED_HEAD, sds.ANSWER_YES)
                if accepted
                else (sds.VENUE_KEPT_HEAD, sds.ANSWER_NO)
            )
            for eid, held in resting.items():
                logger.info(
                    sds.venue_line(head, eid, sds.RESET_ALL_ROUTE, answer, held)
                )
            if accepted:
                self._status_log.log(
                    "All settings reset. Restart the application.", "warning"
                )
                self._spool.notify("Settings reset. Please restart.", "warning")
                QMessageBox.information(
                    self,
                    "Settings Reset",
                    "All settings have been cleared.\n"
                    "Close and reopen the application to run the setup wizard.",
                )

        def _toggle_trading_mode(self):
            """Step to the next asset class, for a caller holding no class name."""
            from .main_tabs.asset_class_surface import asset_classes, normalise

            classes = asset_classes()
            if not classes:
                return
            here = classes.index(normalise(getattr(self, "_asset_class", None)))
            self.select_asset_class(classes[(here + 1) % len(classes)])

            # `_alias_page` comes from `_tab_widget`'s parent, not from either branch.
            _alias_host = self._tab_widget.parentWidget() if self._tab_widget else None
            _alias_page = (
                self._trading_stack.indexOf(_alias_host)
                if _alias_host is not None
                else -1
            )
            _held = (getattr(self, "_class_layers", None) or {}).get(
                normalise(getattr(self, "_asset_class", None))
            ) or {}
            import contextlib

            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _tr_emit

                _tr_emit(
                    "trading.12.004.postcondition.active_layer_alias",
                    actual=_alias_page,
                    expected=self._trading_stack.currentIndex(),
                    context={
                        "mode": self._trading_mode,
                        "tabs_alias_ok": self._exchange_tabs
                        is _held.get("exchange_tabs"),
                        "placeholder_alias_ok": self._empty_placeholder
                        is _held.get("placeholder"),
                        "tabs_in_alias": self._tab_widget.count(),
                        "stack_pages": self._trading_stack.count(),
                    },
                )

        def _update_mode_btn_style(self):
            """Tint the layer tab bars with the active asset class's accent."""
            from .main_tabs.main_window_surface import mode_tab_styles

            layers = getattr(self, "_class_layers", None) or {}
            tabs_ready = bool(layers)
            if not tabs_ready:
                return

            sheets = mode_tab_styles(getattr(self, "_asset_class", None), tabs_ready)
            for _name, _held in layers.items():
                _held["tabs"].setStyleSheet(sheets.get(_name, ""))

        def _add_exchange(self, route: str) -> None:
            """Open Settings from the Add press *route* names, or log the active class's note when no venue serves it."""
            from .main_tabs.asset_class_surface import (
                add_exchange_enabled,
                class_state,
            )

            try:
                _wing = self.active_sector()
            except SectorUnknown as exc:
                self._status_log.log(f"Add Exchange not opened: {exc}", "error")
                return
            if not add_exchange_enabled(_wing):
                self._status_log.log(class_state(_wing)["note"], "warning")
                return
            self._status_log.log(
                f"Opening settings to add exchange " f"({_wing} class)..."
            )
            self._run_settings_window(_wing, route)

        def _keep_unlisted_venues(self, unlisted: set) -> set:
            """Answer each venue of *unlisted* that ``remove_refusal`` holds, logging why on ``_status_log`` and ``logger``."""
            from .main_tabs.settings_dialog_surface import (
                VENUE_CLOSE_KEPT_LINE_FORMAT,
                remove_refusal,
            )

            kept: set[str] = set()
            for eid in sorted(unlisted):
                why = remove_refusal(eid, self._bot_manager)
                if why:
                    kept.add(eid)
                    words = VENUE_KEPT_FORMAT.format(why=why)
                    self._status_log.log(words, "warning")
                    logger.info(VENUE_CLOSE_KEPT_LINE_FORMAT.format(kept=words))
            return kept

        def _drop_unlisted_exchange_tabs(self, listed: list, waiting=()) -> int:
            """Take off each tab neither ``listed``, ``waiting`` nor held by ``_keep_unlisted_venues``, and seat Get Started on an emptied bar."""
            from .main_tabs.settings_dialog_surface import (
                resting_orders_at,
                venue_dropped_line,
            )

            layers = getattr(self, "_class_layers", None) or {}
            kept = set(listed)
            seated = {eid for held in layers.values() for eid in held["exchange_tabs"]}
            kept |= self._keep_unlisted_venues(seated - kept)
            pages_only = set(waiting) - kept
            dropped = 0
            gone: set[str] = set()
            for held in layers.values():
                store, bar = held["exchange_tabs"], held["tabs"]
                for eid in [one for one in store if one not in kept | pages_only]:
                    tab = store.pop(eid)
                    at = bar.indexOf(tab)
                    if at >= 0:
                        bar.removeTab(at)
                    stop = getattr(tab, "stop_feeds", None)
                    if callable(stop):
                        stop()
                    tab.setParent(None)
                    tab.deleteLater()
                    dropped += 1
                    gone.add(eid)
                    self._status_log.log(f"Exchange tab removed: {eid}", "warning")
                ph = held.get("placeholder")
                if ph is not None and not store and bar.indexOf(ph) < 0:
                    set_description(
                        bar,
                        PLACEHOLDER_TAB_TOOLTIP,
                        bar.addTab(ph, PLACEHOLDER_TAB_TITLE),
                    )
            for eid in sorted(gone):
                logger.info(
                    venue_dropped_line(eid, resting_orders_at(eid, self._bot_manager))
                )
                self._forget_venue(eid)
            for eid in sorted(pages_only):
                self._release_venue_link(eid)
            return dropped

        def _forget_venue(self, eid: str) -> None:
            """Take *eid* out of ``TradingTabReact._venues``, then ``_release_venue_link`` it."""
            drop_venue = getattr(
                getattr(self, "_trading_tab", None), "drop_venue", None
            )
            if callable(drop_venue):
                drop_venue(eid)
            self._release_venue_link(eid)

        def _release_venue_link(self, eid: str) -> None:
            """Run ``_end_venue_starts`` on *eid*, then take it out of ``_broker_exchanges`` and ``_exchange_connectors``."""
            self._end_venue_starts(VENUE_RELEASE_ENDS_START, eid=eid)
            self._broker_exchanges.pop(eid, None)
            self._release_connector(eid)

        def _fleet_venues(self) -> dict:
            """Each exchange a held bot names that ``list_exchanges`` does not, to its tab caption."""
            from ..exchange.api_access import unstored_venues

            bots = getattr(self._bot_manager, "_bots", None) or {}
            listed = self._settings.list_exchanges() if self._settings else []
            named = (bot.config.exchange_id for bot in list(bots.values()))
            return {
                eid: exchange_display_name({"exchange_id": eid})
                for eid in unstored_venues(listed, named)
            }

        def _seat_venue(self, eid: str, name: str) -> bool:
            """Seat *eid*'s tab on each served layer that lacks it, logging the layers; False where none lacks it."""
            layers = getattr(self, "_class_layers", None) or {}
            unseated = [
                one
                for one in self._served_layers(eid)
                if one in layers and eid not in layers[one]["exchange_tabs"]
            ]
            if not unseated:
                return False
            self.add_exchange_tab(eid, name)
            self._status_log.log(
                f"Exchange tab added: {name} ({', '.join(unseated)} layer)",
                "success",
            )
            return True

        def _venue_statuses(self, eid: str) -> list:
            """The active class's bots on *eid*, each ``mark_api_access`` names carrying its mark."""
            from ..exchange.api_access import mark_api_access

            return mark_api_access(
                _class_filter.bots_of_class(
                    self._bot_manager.list_bots_by_exchange(eid),
                    _class_filter.active(),
                ),
                self._settings,
            )

        def _sync_exchange_tabs(self) -> None:
            """Seat and drop tabs until each bar matches ``list_exchanges`` and ``_fleet_venues``, then feed a changed bar through ``_refresh_dashboard``."""
            if not self._settings:
                return
            layers = getattr(self, "_class_layers", None) or {}
            _added = 0
            _wanted: list[str] = []
            for exch in self._settings.list_exchanges():
                eid = exch.get("exchange_id", "")
                if not eid:
                    continue
                _wanted.append(eid)
                _added += self._seat_venue(eid, exchange_display_name(exch))
            _waiting = self._fleet_venues()
            for eid, name in _waiting.items():
                _added += self._seat_venue(eid, name)

            _gone = self._drop_unlisted_exchange_tabs(_wanted, _waiting)
            if _added or _gone:
                self._refresh_dashboard()

            # `_missing` asks the layer tab bar, not the store the loop above wrote.
            _missing = 0
            for _eid in _wanted:
                for _name in self._served_layers(_eid):
                    _held = layers.get(_name)
                    if _held is None:
                        continue
                    _tab = _held["exchange_tabs"].get(_eid)
                    if _tab is None or _held["tabs"].indexOf(_tab) < 0:
                        _missing += 1
            import contextlib

            with contextlib.suppress(Exception):
                from src.core.signal_contract import emit as _tr_emit

                _tr_emit(
                    "trading.12.003.postcondition.exchange_tabs_synced",
                    actual=_missing,
                    expected=0,
                    context={
                        "configured": len(_wanted),
                        "dropped": _gone,
                        "layer_bars": {
                            _name: _held["tabs"].count()
                            for _name, _held in layers.items()
                        },
                        "layer_stores": {
                            _name: len(_held["exchange_tabs"])
                            for _name, _held in layers.items()
                        },
                    },
                )

        def _stored_ta_weights(self):
            """The indicator weights a new bot votes with, read off the store.

            Falls back to the manager's copy, then to None, which leaves the
            engine on ``ta_engine.DEFAULT_WEIGHTS``.
            """
            if self._settings is not None:
                from ..trading.ta_engine import weights_from_settings

                return weights_from_settings(
                    self._settings.get("ta_indicator_weights", {})
                )
            if self._bot_manager is not None:
                return getattr(self._bot_manager, "ta_weights", None)
            return None

        def _coin_held(self, bot: object, path: str) -> str:
            """The ``refusal_line`` when ``running_holder`` finds another bot running *bot*'s coin on its exchange, logged and shown in ``CoinHeldBox``; else empty."""
            from ..trading.coin_holder import fleet_bots, refusal_line, running_holder

            holder = running_holder(fleet_bots(self._bot_manager), bot)
            if holder is None:
                return ""
            line = refusal_line(path, bot, holder)
            logger.warning(line)
            self._status_log.log(line, "warning")
            box = getattr(self, "_coin_held_box", None)
            if box is None:
                from .widgets.coin_held_box import CoinHeldBox

                box = self._coin_held_box = CoinHeldBox(self)
            box.add(line)
            return line

        def _refuse_extractor_without_parent(
            self,
            base_currency: str,
            exchange_id: str,
        ) -> bool:
            """Show the `_extractor_parent_refusal` reason; True when creation stops."""
            reason = self._extractor_parent_refusal(base_currency, exchange_id)
            if reason is None:
                return False
            QMessageBox.critical(
                self,
                "Extractor needs a parent bot",
                f"{reason}\n\nBot creation aborted.",
            )
            self._status_log.log(f"Extractor creation REFUSED — {reason}", "error")
            logger.warning(
                "Extractor creation refused for %s on %s: no single "
                "Scrumming Bot holds it",
                base_currency,
                exchange_id,
            )
            from ..exchange.api_logger import get_api_log

            get_api_log().record(
                exchange=exchange_id,
                action="BOT_CREATE_REFUSED",
                reason="Extractor has no single parent Scrumming Bot "
                "for its base currency",
                result=f"REFUSED: {base_currency}",
                level="warning",
                data_usage="No bot was created and no state was written.",
            )
            return True

        def _extractor_parent_refusal(
            self,
            base_currency: str,
            exchange_id: str,
        ) -> str | None:
            """Operator-facing text when no single Scrumming Bot holds this currency."""
            _asset = (base_currency or "").strip().upper() or "?"
            _venue = (exchange_id or "").strip() or "this exchange"
            manager = self._bot_manager
            if manager is None:
                return (
                    f"The bot roster is not available, so it cannot be "
                    f"confirmed that a Scrumming Bot on {_venue} holds "
                    f"{_asset}.\n\n"
                    f"An Extractor hands its base currency back to the "
                    f"Scrumming Bot that holds it, so it may not be "
                    f"created until that bot is known to exist."
                )

            parent = manager.find_parent_bot_for_base_currency(
                base_currency, exchange_id=exchange_id
            )
            if parent is not None:
                return None

            candidates = manager.list_parent_bot_candidates_for_base_currency(
                base_currency, exchange_id=exchange_id
            )

            if not candidates:
                return (
                    f"No Scrumming Bot on {_venue} holds {_asset}.\n\n"
                    f"An Extractor is a sibling of the Scrumming Bot "
                    f"that holds its base currency: when the Extractor "
                    f"closes a position it hands {_asset} back to that "
                    f"bot, which raises its target balance to keep the "
                    f"gain. With no such bot there is nowhere for the "
                    f"money to go.\n\n"
                    f"Create a Scrumming Bot for {_asset} on {_venue} "
                    f"first, then create this Extractor."
                )

            _ids = ", ".join(bot_id for bot_id, _bot in candidates)
            return (
                f"{len(candidates)} Scrumming Bots on {_venue} hold "
                f"{_asset}: {_ids}.\n\n"
                f"The parent is ambiguous. An Extractor hands {_asset} "
                f"back to ONE holder, and nothing here can tell which "
                f"of these earned it — choosing for you would raise the "
                f"wrong bot's target on money it never received, while "
                f"the right one stayed short.\n\n"
                f"Naming the parent is your call. Leave exactly one "
                f"Scrumming Bot holding {_asset} on {_venue}, then "
                f"create this Extractor."
            )

        def _matching_exchanges(self) -> list:
            """Every configured exchange serving the active asset class.

            The wizard offers these alone, so a venue that cannot trade the
            active class never reaches its venue drop-down.
            """
            from .main_tabs.asset_class_surface import normalise, serves

            held = self._settings.list_exchanges() if self._settings else []
            wing = normalise(getattr(self, "_asset_class", None))
            return [one for one in held if serves(one.get("exchange_id", ""), wing)]

        def _build_wizard(
            self, wizard_class, exchanges: list, defaults: dict, exchange_id: str = ""
        ):
            """The Bot Creation Wizard, opened on ``exchange_id`` through
            ``asked_venue_first``, handed the pressed sector and each venue's
            recorded market rows.

            The React wizard draws its market lists from the payload, so the rows
            the market record holds for the active asset class are passed in; the
            Qt wizard reads the same rows through ``recorded_market_rows``.
            """
            import inspect

            from .main_tabs.asset_class_surface import normalise
            from .main_tabs.bot_wizard_surface import (
                asked_venue_first,
                recorded_market_rows,
            )

            exchanges = asked_venue_first(exchanges, exchange_id)
            _wing = normalise(getattr(self, "_asset_class", None))
            if "markets" not in inspect.signature(wizard_class).parameters:
                wizard = wizard_class(exchanges, defaults, self, sector=_wing)
            else:
                rows = {
                    str(one.get("exchange_id", "")): recorded_market_rows(
                        one.get("exchange_id", ""), _wing
                    )
                    for one in exchanges
                    if one.get("exchange_id", "")
                }
                wizard = wizard_class(
                    exchanges, defaults, self, markets=rows, sector=_wing
                )
            wizard.set_exchange_source(
                lambda: dict(getattr(self, "_exchange_connectors", {}) or {}),
                self._schedule_async,
            )
            return wizard

        def _create_bot(
            self,
            exchange_id: str = "",
            defaults_override: Optional[dict] = None,
            path: str = "",
        ) -> None:
            """Open the Bot Creation Wizard; ``defaults_override`` merges in, and ``_coin_held`` under *path*, else ``CREATE_BOT_PATH``, reads its Finish."""
            from ..trading.coin_holder import CREATE_BOT_PATH

            if self._refuse_while_sealed(exchange_id):
                return
            waiting = self._held_preflight()
            if waiting is not None:
                self._status_log.log(waiting.on_way_line(), "warning")
                return
            self._status_log.log(f"Creating new bot for {exchange_id}...")
            from ..exchange.api_logger import get_api_log

            _log = get_api_log()
            _log.record(
                exchange=exchange_id or "app",
                action="BOT_WIZARD_OPEN",
                reason="User clicked +Bot",
                result="Opening wizard...",
                level="info",
                data_usage="The wizard lists the markets the market record holds for the pressed sector",
            )

            from .variant_surface import BOT_WIZARD, surface_class

            try:
                wizard_class = surface_class(BOT_WIZARD)
            except Exception as exc:
                logger.warning("React bot wizard unavailable: %s", exc)
                from .bot_wizard import BotCreationWizard

                wizard_class = BotCreationWizard
            from .main_tabs.bot_wizard_surface import venue_offered

            exchanges = self._matching_exchanges()
            if not exchanges:
                self._status_log.log(NO_MATCHING_VENUE_LOG, "warning")
                return
            if not venue_offered(exchanges, exchange_id):
                self._status_log.log(
                    UNOFFERED_VENUE_LOG_FORMAT.format(exchange_id=exchange_id),
                    "warning",
                )
                return
            defaults = self._settings.get_all() if self._settings else {}
            if defaults_override:
                defaults = {**defaults, **defaults_override}
            wizard = self._build_wizard(wizard_class, exchanges, defaults, exchange_id)
            if wizard.exec() == wizard.DialogCode.Accepted:
                config = wizard.get_bot_config()
                logger.info("Bot creation config: %s", config)
                seat = {
                    **config,
                    "exchange_id": config.get("exchange_id") or exchange_id,
                }
                if self._coin_held(seat, path or CREATE_BOT_PATH):
                    return

                # An extractor config carries no target_balance and a
                # scrumming one no extractor_chunk_size_usd.
                if config.get("mode") == "extractor":
                    _created = (
                        f"Chunk size=${config.get('extractor_chunk_size_usd', 0):.2f}, "
                        f"Scan top={config.get('extractor_scan_top_n', 0)}"
                    )
                else:
                    _created = (
                        f"Balance=${config.get('target_balance', 0):.2f}, "
                        f"Tranche count={config.get('stack_tranche_count_target', 0)}"
                    )

                _log.record(
                    exchange=config.get("exchange_id", exchange_id),
                    action="BOT_CREATE",
                    reason=f"Creating {config.get('mode','').upper()} bot for "
                    f"{config.get('symbol') or config.get('target_asset','') + '/' + config.get('base_currency','')}",
                    result=_created,
                    level="info",
                    data_usage="Bot will be registered with BotManager in IDLE state. Must be started manually.",
                )

                self._preflight_then_create(config, exchange_id, _log)
            else:
                self._status_log.log("Bot creation cancelled.", "warning")
                _log.record(
                    exchange=exchange_id or "app",
                    action="BOT_WIZARD_CANCELLED",
                    reason="User cancelled bot creation wizard",
                    result="No bot created",
                    level="warning",
                    data_usage="No action taken",
                )

        def _held_preflight(self):
            """The pre-flight ``VenueWait`` or the ``FleetBatch`` on its way, or None."""
            for held in (
                getattr(self, "_preflight_wait", None),
                getattr(self, "_fleet_batch", None),
            ):
                if held is not None and held.on_way:
                    return held
            return None

        def _wait_for_preflight(self) -> None:
            """Run a local event loop until ``_held_preflight`` answers None, so the bot it builds exists."""
            if self._held_preflight() is None:
                return
            from PySide6.QtCore import QEventLoop

            from .venue_wait import WAIT_LOOK_MS

            loop = QEventLoop(self)
            look = QTimer(self)
            look.setInterval(WAIT_LOOK_MS)

            def look_again() -> None:
                if self._held_preflight() is None:
                    loop.quit()

            look.timeout.connect(look_again)
            look.start()
            loop.exec()
            look.stop()
            look.deleteLater()

        def _end_preflight(self, reason: str) -> None:
            """End the pre-flight check or ``FleetBatch`` on its way, logging ``ended_line``, with ``NO_BOT_CREATED`` for a check."""
            held = self._held_preflight()
            if held is None:
                return
            if held is getattr(self, "_fleet_batch", None):
                held.end(reason)
                self._status_log.log(held.ended_line(reason), "warning")
                return
            held.end()
            self._status_log.log(
                f"{held.ended_line(reason)} {NO_BOT_CREATED}", "warning"
            )

        def _preflight_then_create(self, config: dict, exchange_id: str, _log) -> None:
            """Run ``check_symbol`` for *config* off the window's thread, then ``_preflight_landed``."""
            if config.get("mode") == "extractor":
                self._status_log.log(
                    "Pre-flight skipped (Extractor mode is "
                    "multi-pair; symbol validation deferred "
                    "to runtime watch-list refresh)",
                    "info",
                )
                self._create_from_config(config, exchange_id, _log)
                return
            try:
                from .preflight_check import PreflightResult, check_symbol
            except ImportError:
                self._status_log.log(
                    "Pre-flight check skipped (module unavailable)", "warning"
                )
                self._create_from_config(config, exchange_id, _log)
                return
            from .venue_wait import VENUE_ASK_LIMIT_SEC, VenueWait

            # The wizard's own recorded symbol first: a contract
            # cannot be rebuilt from its two legs.
            symbol = str(config.get("symbol") or "") or (
                config.get("target_asset", "BTC")
                + "/"
                + config.get("base_currency", "USDT")
            )
            venue = config.get("exchange_id", exchange_id)
            target = config.get("target_balance", 200.0)

            def landed(result) -> None:
                self._preflight_landed(result, symbol, venue, config, exchange_id, _log)

            def failed(exc: BaseException) -> None:
                if isinstance(exc, TimeoutError):
                    landed(
                        PreflightResult(
                            success=False,
                            exchange_id=venue,
                            symbol=symbol,
                            message=f"Pre-flight check failed: {type(exc).__name__}: {exc}",
                            elapsed_ms=VENUE_ASK_LIMIT_SEC * 1000.0,
                        )
                    )
                    return
                self._status_log.log(
                    f"Pre-flight check errored: {type(exc).__name__}: "
                    f"{exc} — continuing anyway",
                    "warning",
                )
                self._create_from_config(config, exchange_id, _log)

            wait = VenueWait(
                self,
                str(venue).capitalize(),
                f"Pre-flight check of {symbol}",
                lambda: check_symbol(
                    exchange_id=venue, symbol=symbol, target_balance=target
                ),
                landed,
                failed,
                self.statusBar().showMessage,
            )
            self._preflight_wait = wait
            wait.start()

        def _preflight_landed(
            self, result, symbol: str, venue: str, config: dict, exchange_id: str, _log
        ) -> None:
            """Show the landed pre-flight *result* as before; a pass goes on to ``_create_from_config``."""
            try:
                from .preflight_check import format_result_for_user

                _pf_text = format_result_for_user(result)
                if not result.success:
                    # Plain text: a symbol carrying tags is words, not markup.
                    _pf_box = QMessageBox(
                        QMessageBox.Critical,
                        "Pre-flight check failed",
                        f"{_pf_text}\n\nBot creation aborted.",
                        QMessageBox.Ok,
                        self,
                    )
                    _pf_box.setTextFormat(Qt.PlainText)
                    _pf_box.exec()
                    self._status_log.log(
                        f"Pre-flight FAILED for {symbol} on "
                        f"{venue}: {result.message}",
                        "error",
                    )
                    return
                if result.warnings:
                    _pf_ask = QMessageBox(
                        QMessageBox.Question,
                        "Pre-flight check — warnings",
                        f"{_pf_text}\n\nProceed with bot creation?",
                        QMessageBox.Yes | QMessageBox.No,
                        self,
                    )
                    _pf_ask.setTextFormat(Qt.PlainText)
                    _pf_ask.setDefaultButton(QMessageBox.No)
                    _pf_reply = _pf_ask.exec()
                    if _pf_reply != QMessageBox.Yes:
                        self._status_log.log(
                            f"Bot creation declined at pre-flight "
                            f"({len(result.warnings)} warning(s))",
                            "warning",
                        )
                        return
                self._status_log.log(
                    f"Pre-flight OK for {symbol} on "
                    f"{venue} ({result.elapsed_ms:.0f} ms)",
                    "info",
                )
            except Exception as _pf_exc:
                self._status_log.log(
                    f"Pre-flight check errored: {type(_pf_exc).__name__}: "
                    f"{_pf_exc} — continuing anyway",
                    "warning",
                )
            self._create_from_config(config, exchange_id, _log)

        def _create_from_config(
            self, config: dict, exchange_id: str, _log, path: str = ""
        ) -> tuple[str, str]:
            """Build and register the bot *config* names, answering ``(bot_id, "")`` or ``("", refusal)``; ``_coin_held`` under *path*, else ``CREATE_BOT_PATH``, refuses first."""
            from ..trading.coin_holder import CREATE_BOT_PATH

            seat = {**config, "exchange_id": config.get("exchange_id") or exchange_id}
            held = self._coin_held(seat, path or CREATE_BOT_PATH)
            if held:
                return "", held
            made = ""
            try:
                from ..trading.bot_container import BotMode

                _mode_str = config.get("mode", "scrumming")
                if _mode_str == "extractor":
                    _mode = BotMode.EXTRACTOR
                else:
                    _mode = BotMode.SCRUMMING
                from ..trading.bot_container import (
                    bot_config_kwargs,
                    make_bot_config,
                    phantom_init_kwargs,
                )

                _wizard_kwargs = bot_config_kwargs(
                    _mode, config, exchange_id=exchange_id
                )

                try:
                    bot_config = make_bot_config(_mode, **_wizard_kwargs)
                except (ValueError, TypeError) as _bc_err:
                    msg = f"Bot creation REJECTED — mode-shape " f"violation: {_bc_err}"
                    self._status_log.log(msg, "error")
                    self._spool.notify(msg, "error")
                    logger.error("Bot creation rejected: %s", _bc_err)
                    return "", msg

                _mode_violations = bot_config.validate_mode_shape()
                if _mode_violations:
                    for _v in _mode_violations:
                        logger.warning(
                            "Mode-shape violation on bot config " "(mode=%s): %s",
                            bot_config.mode.value,
                            _v,
                        )
                        self._status_log.log(
                            f"⚠ Bot config mode-shape " f"violation: {_v}",
                            "warning",
                        )

                # Checked after the config is shaped and before the bot is built.
                if (
                    bot_config.mode == BotMode.EXTRACTOR
                    and self._refuse_extractor_without_parent(
                        bot_config.base_currency, bot_config.exchange_id
                    )
                ):
                    return "", "Extractor needs a parent bot"

                from ..trading.scrumming_bot import ScrummingBot

                if bot_config.mode == BotMode.EXTRACTOR:
                    from ..trading.extractor_bot import ExtractorBot

                    bot = ExtractorBot(
                        bot_config,
                        _PlaceholderExchange(bot_config.exchange_id),
                        enable_phantoms=False,
                    )
                else:
                    bot = ScrummingBot(
                        bot_config,
                        _PlaceholderExchange(bot_config.exchange_id),
                        **phantom_init_kwargs(config),
                        ta_weights=self._stored_ta_weights(),
                    )

                if self._bot_manager:
                    # unregister drops a bot that register raised on after holding it.
                    try:
                        _reg_result = self._bot_manager.register(bot)
                    except Exception:
                        if self._bot_manager.get_bot(bot.bot_id) is not None:
                            self._bot_manager.unregister(bot.bot_id)
                        raise
                    # `register` may return a bool or a (granted, reason) tuple.
                    if isinstance(_reg_result, tuple):
                        _granted, _refuse_reason = _reg_result
                    else:
                        _granted, _refuse_reason = True, None
                    if not _granted:
                        _msg = (
                            f"Bot creation refused by CapitalRegistry: "
                            f"{_refuse_reason or 'over-allocation'}"
                        )
                        try:
                            self._status_log.log(_msg, "error")
                        except Exception as refusal_log_exc:
                            logger.debug(
                                "bot refusal message not shown in status log: %s",
                                refusal_log_exc,
                            )
                        return "", _msg
                made = bot.bot_id

                if bot_config.mode == BotMode.SCRUMMING:
                    try:
                        self._seed_panel_for(
                            bot.bot_id, bot_config.symbol, bot_config.ta_timeframe
                        )
                    except Exception as panel_seed_exc:
                        logger.debug(
                            "indicator panel seed for the new bot failed: %s",
                            panel_seed_exc,
                        )

                msg = (
                    f"Bot {bot.bot_id} created: {bot_config.symbol} "
                    f"({bot_config.mode.value}) - IDLE"
                )
                self._status_log.log(msg, "success")
                self._spool.notify(msg, "success")
                self.statusBar().showMessage(msg, 5000)

                _log.record(
                    exchange=bot_config.exchange_id,
                    action="BOT_CREATED",
                    reason="Bot instantiated and registered with BotManager",
                    result=f"ID={bot.bot_id}, State=IDLE, Symbol={bot_config.symbol}",
                    level="success",
                    data_usage="Bot is IDLE. Click Start to connect to exchange and begin trading. "
                    "Starting will authenticate API, load markets, fetch balances, and enter the trading loop.",
                )

                from ..core.sound_engine import get_sound_engine

                get_sound_engine().play_state_change()

            except Exception as exc:
                if made:
                    logger.warning(
                        "Bot %s is made; a notice of it failed: %s", made, exc
                    )
                    return made, ""
                self._status_log.log(f"Failed to create bot: {exc}", "error")
                logger.error("Bot creation failed: %s", exc)
                _log.record(
                    exchange=exchange_id,
                    action="BOT_CREATE_FAILED",
                    reason=str(exc),
                    result=f"ERROR: {type(exc).__name__}",
                    level="error",
                    data_usage="Bot was not created. Check error details above.",
                )
                return "", f"Failed to create bot: {exc}"
            return made, ""

        def _stored_accent(self) -> object:
            """The accent field the store holds, None when there is no store."""
            return self._settings.get("accent_color") if self._settings else None

        def _remember_theme(self, name: str) -> None:
            """Store ``name`` under ``theme`` so the Theme menu survives a restart."""
            if not self._settings or self._settings.get("theme") == name:
                return
            self._settings.set("theme", name)

        def _switch_theme(self, name: str, accent: object = None) -> None:
            from PySide6.QtWidgets import QApplication

            from .react_history_panel import repaint_pages
            from .theme_engine import (
                THEMES,
                ThemeManager,
                accent_refusal,
                stored_accent,
                stored_theme,
            )
            from .theme_watch import watch_windows

            tm = ThemeManager()
            taken = stored_accent(accent)
            if not taken and str(accent or "").strip():
                self._status_log.log(
                    f"Accent colour {accent!r} is not a hex colour; "
                    f"painting the {name} accent.",
                    "warning",
                )
            refusal = accent_refusal(THEMES[stored_theme(name)], taken)
            if refusal:
                self._status_log.log(refusal, "warning")
            app = QApplication.instance()
            if isinstance(app, QApplication):
                windows = [
                    one
                    for one in QApplication.topLevelWidgets()
                    if one.parentWidget() is None
                ]
                if tm.apply_to_windows(name, windows, app.styleSheet(), taken):
                    watch_windows(app)
                    swarm = getattr(self, "_bot_viz", None)
                    if hasattr(swarm, "set_app_theme"):
                        swarm.set_app_theme(name)
                    painted = repaint_pages(self, name)
                    self._charts_tab.set_theme(tm.current)
                    self._status_log.log(f"Theme switched to {name}.", "info")
                    self._status_log.log(
                        f"{painted} React pages repainted in {name}.", "info"
                    )
                self._remember_theme(name)

        def _show_about(self) -> None:
            QMessageBox.about(self, ABOUT_TITLE, about_text())
