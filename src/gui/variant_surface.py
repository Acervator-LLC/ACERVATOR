# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""One decision point for the Qt or the React build of a screen.

``register`` records a screen's two loaders. ``surface_class`` returns the
class the running variant selects and ``draws_react`` answers which side
that is. ``screens`` names every screen that carries both.
"""

from __future__ import annotations

from typing import Callable, Dict, Tuple

from src._variant import QT, resolve_variant

ALERTS = "Notifications and Alerts"
BOT_LIVE_SETTINGS = "Bot live settings"
BOT_SWARM = "Bot Swarm"
BOT_WIZARD = "Bot creation wizard"
BUY_CONFIRMATION = "Buy confirmation dialog"
CHARTS = "Charts"
CONSOLE = "Console"
DASHBOARD_STAT_CARD = "Dashboard stat card"
EMPTY_TAB = "Empty tab"
EXCHANGE = "Exchange page"
FLEET_MENU = "Fleet menu"
HISTORY = "History"
HISTORY_TABLE = "History table"
MAIN_TAB_BOOK = "Main tab book"
MARKET_INSPECTOR = "Market Inspector"
PAPER_BOT_DETAIL = "Paper bot settings"
PAPER_BOT_WIZARD = "Paper bot creation wizard"
PAPER_TRADER = "Paper"
SETTINGS_DIALOG = "Settings dialog"
SIM_BOT_DETAIL = "Simulator bot settings"
SIM_BOT_WIZARD = "Simulator bot creation wizard"
SIMULATOR = "Sim"
SPENDABLE_PROFITS = "Spendable profits"
START_ALL_PROGRESS = "Start All progress dialog"
SYSTEM_STATUS = "Status"
TRADING = "Trading"
VENUE_TREE = "Exchanges window"

Loader = Callable[[], type]

_LOADERS: Dict[str, Tuple[Loader, Loader]] = {}


def register(screen: str, qt_loader: Loader, react_loader: Loader) -> None:
    """Record the Qt loader and the React loader for ``screen``."""
    _LOADERS[screen] = (qt_loader, react_loader)


def screens() -> Tuple[str, ...]:
    """Every screen name ``register`` holds, in name order."""
    return tuple(sorted(_LOADERS))


def draws_react(screen: str, variant: str | None = None) -> bool:
    """True when ``variant`` selects the React loader for ``screen``.

    A ``variant`` of None asks ``resolve_variant`` for the running build.
    """
    chosen = resolve_variant() if variant is None else variant
    return chosen != QT and screen in _LOADERS


def surface_class(screen: str, variant: str | None = None) -> type:
    """Return the widget class ``screen`` builds under ``variant``.

    Raises KeyError for a screen ``register`` never recorded, and
    ImportError when the chosen side's widget cannot be imported.
    """
    qt_loader, react_loader = _LOADERS[screen]
    return react_loader() if draws_react(screen, variant) else qt_loader()


def _qt_alerts() -> type:
    """Import and return the Qt Notifications and Alerts tab."""
    from .alerts_tab import AlertsTab

    return AlertsTab


def _react_alerts() -> type:
    """Import and return the React Notifications and Alerts tab."""
    from .react_alerts_tab import AlertsReactTab

    return AlertsReactTab


def _qt_history() -> type:
    """Import and return the Qt History tab."""
    from .history_tab import HistoryTab

    return HistoryTab


def _react_history() -> type:
    """Import and return the React History tab."""
    from .react_history_tab import HistoryReactTab

    return HistoryReactTab


def _qt_history_table() -> type:
    """Import and return the Qt History table."""
    from .history_qt_table import HistoryQtTable

    return HistoryQtTable


def _react_history_table() -> type:
    """Import and return the React History table."""
    from .react_history_panel import HistoryWebTable

    return HistoryWebTable


def _qt_bot_swarm() -> type:
    """Import and return the Qt Bot Swarm tab."""
    from .bot_visualizer import BotVisualizationTab

    return BotVisualizationTab


def _react_bot_swarm() -> type:
    """Import and return the React Bot Swarm tab."""
    from .react_bot_swarm_tab import BotSwarmReactTab

    return BotSwarmReactTab


def _qt_console() -> type:
    """Import and return the Qt Console tab."""
    from .qt_console_tab import ConsoleQtTab

    return ConsoleQtTab


def _react_console() -> type:
    """Import and return the React Console tab."""
    from .react_console_tab import ConsoleReactTab

    return ConsoleReactTab


def _qt_empty_tab() -> type:
    """Import and return the Qt empty-tab panel."""
    from .main_tabs.empty_tabs import EmptyTabQtPanel

    return EmptyTabQtPanel


def _react_empty_tab() -> type:
    """Import and return the React empty-tab panel."""
    from .react_empty_tab import EmptyTabReactPanel

    return EmptyTabReactPanel


def _qt_main_tab_book() -> type:
    """Import and return the Qt main tab book."""
    from .main_tab_book import MainTabBook

    return MainTabBook


def _react_main_tab_book() -> type:
    """Import and return the React main tab book."""
    from .react_main_window import MainTabBookReact

    return MainTabBookReact


def _qt_market_inspector() -> type:
    """Import and return the Qt Market Inspector tab."""
    from .market_inspector import MarketInspectorTab

    return MarketInspectorTab


def _react_market_inspector() -> type:
    """Import and return the React Market Inspector tab."""
    from .react_market_inspector_tab import MarketInspectorReactTab

    return MarketInspectorReactTab


def _qt_bot_live_settings() -> type:
    """Import and return the Qt Live Bot Settings window."""
    from .bot_live_settings import BotLiveSettingsDialog

    return BotLiveSettingsDialog


def _react_bot_live_settings() -> type:
    """Import and return the React Live Bot Settings window."""
    from .react_bot_live_settings import dialog_class

    return dialog_class()


def _qt_settings_dialog() -> type:
    """Import and return the Qt Settings dialog."""
    from .settings_dialog import SettingsDialog

    return SettingsDialog


def _react_settings_dialog() -> type:
    """Import and return the React Settings dialog."""
    from .react_settings_dialog import SettingsDialogReact

    return SettingsDialogReact


def _qt_dashboard_stat_card() -> type:
    """Import and return the Qt header stat card."""
    from .widgets.dashboard_stat_card import StatCard

    return StatCard


def _react_dashboard_stat_card() -> type:
    """Import and return the React header stat card."""
    from .react_dashboard_stat_card import StatCardReact

    return StatCardReact


def _qt_spendable_profits() -> type:
    """Import and return the Qt spendable-profits strip."""
    from .widgets.spendable_profits import SpendableProfitsWidget

    return SpendableProfitsWidget


def _react_spendable_profits() -> type:
    """Import and return the React spendable-profits strip."""
    from .react_spendable_profits import SpendableProfitsReact

    return SpendableProfitsReact


def _qt_start_all_progress() -> type:
    """Import and return the Qt Start All progress dialog."""
    from .start_all_progress_dialog import StartAllProgressDialog

    return StartAllProgressDialog


def _react_start_all_progress() -> type:
    """Import and return the React Start All progress dialog."""
    from .react_start_all_progress import StartAllProgressReactDialog

    return StartAllProgressReactDialog


def _qt_simulator() -> type:
    """Import and return the Qt Sim tab, ``SimTradingTab``."""
    from .simulator.sim_trading_tab import SimTradingTab

    return SimTradingTab


def _react_simulator() -> type:
    """Import and return the React Sim tab, ``SimTradingTabReact``."""
    from .simulator.sim_react_trading_tab import SimTradingTabReact

    return SimTradingTabReact


def _qt_paper_trader() -> type:
    """Import and return the Qt Paper tab, ``PaperTradingTab``."""
    from .paper.paper_trading_tab import PaperTradingTab

    return PaperTradingTab


def _react_paper_trader() -> type:
    """Import and return the React Paper tab, ``PaperTradingTabReact``."""
    from .paper.paper_react_trading_tab import PaperTradingTabReact

    return PaperTradingTabReact


def _qt_paper_bot_detail() -> type:
    """Import and return the Qt Paper Trader Bot Settings window."""
    from .paper.paper_bot_detail import PaperBotDetailDialog

    return PaperBotDetailDialog


def _react_paper_bot_detail() -> type:
    """Import and return the React Paper Trader Bot Settings window."""
    from .paper.paper_react_bot_detail import dialog_class

    return dialog_class()


def _qt_trading() -> type:
    """Import and return the Qt Live tab page, which ``TradingTabMixin`` fills."""
    from PySide6.QtWidgets import QWidget

    return QWidget


def _react_trading() -> type:
    """Import and return the React Live tab."""
    from .react_trading_tab import TradingTabReact

    return TradingTabReact


def _qt_charts() -> type:
    """Import and return the Qt Charts tab."""
    from .widgets.trade_charts_tab import TradeChartsTab

    return TradeChartsTab


def _react_charts() -> type:
    """Import and return the React Charts tab."""
    from .react_charts_tab import ChartsTabReact

    return ChartsTabReact


def _qt_exchange() -> type:
    """Import and return the Qt page of one venue."""
    from .widgets.exchange_tab import ExchangeTab

    return ExchangeTab


def _react_exchange() -> type:
    """Import and return the React page of one venue."""
    from .react_exchange_tab import ExchangeTabReact

    return ExchangeTabReact


def _qt_bot_wizard() -> type:
    """Import and return the Qt bot creation wizard."""
    from .bot_wizard import BotCreationWizard

    return BotCreationWizard


def _react_bot_wizard() -> type:
    """Import and return the React bot creation wizard."""
    from .react_bot_wizard import BotWizardReactDialog

    return BotWizardReactDialog


def _qt_fleet_menu() -> type:
    """Import and return the Qt fleet menu."""
    from .fleet_menu import FleetMenuDialog

    return FleetMenuDialog


def _react_fleet_menu() -> type:
    """Import and return the React fleet menu."""
    from .react_fleet_menu import FleetMenuReactDialog

    return FleetMenuReactDialog


def _qt_sim_bot_detail() -> type:
    """Import and return the Qt Simulator Bot Settings window."""
    from .simulator.sim_bot_detail import SimBotDetailDialog

    return SimBotDetailDialog


def _react_sim_bot_detail() -> type:
    """Import and return the React Simulator Bot Settings window."""
    from .simulator.sim_react_bot_detail import dialog_class

    return dialog_class()


def _qt_paper_bot_wizard() -> type:
    """Import and return the Qt Paper Trader bot creation wizard."""
    from .paper.paper_bot_wizard import PaperBotCreationWizard

    return PaperBotCreationWizard


def _react_paper_bot_wizard() -> type:
    """Import and return the React Paper Trader bot creation wizard."""
    from .paper.paper_react_bot_wizard import PaperBotWizardReactDialog

    return PaperBotWizardReactDialog


def _qt_sim_bot_wizard() -> type:
    """Import and return the Qt Simulator bot creation wizard."""
    from .simulator.sim_bot_wizard import SimBotCreationWizard

    return SimBotCreationWizard


def _react_sim_bot_wizard() -> type:
    """Import and return the React Simulator bot creation wizard."""
    from .simulator.sim_react_bot_wizard import SimBotWizardReactDialog

    return SimBotWizardReactDialog


def _qt_system_status() -> type:
    """Import and return the Qt Status tab."""
    from .qt_system_status_tab import SystemStatusQtTab

    return SystemStatusQtTab


def _react_system_status() -> type:
    """Import and return the React Status tab."""
    from .react_system_status_tab import SystemStatusReactPanel

    return SystemStatusReactPanel


def _qt_buy_confirmation() -> type:
    """Import and return the Qt buy confirmation dialog."""
    from .buy_confirmation_dialog import BuyConfirmationDialog

    return BuyConfirmationDialog


def _react_buy_confirmation() -> type:
    """Import and return the React buy confirmation dialog."""
    from .react_buy_confirmation import BuyConfirmationReactDialog

    return BuyConfirmationReactDialog


def _qt_venue_tree() -> type:
    """Import and return the Qt Exchanges window."""
    from .venue_tree_window import VenueTreeWindow

    return VenueTreeWindow


def _react_venue_tree() -> type:
    """Import and return the React Exchanges window."""
    from .react_venue_tree import VenueTreeReactWindow

    return VenueTreeReactWindow


register(ALERTS, _qt_alerts, _react_alerts)
register(HISTORY, _qt_history, _react_history)
register(HISTORY_TABLE, _qt_history_table, _react_history_table)
register(MAIN_TAB_BOOK, _qt_main_tab_book, _react_main_tab_book)
register(EMPTY_TAB, _qt_empty_tab, _react_empty_tab)
register(BOT_SWARM, _qt_bot_swarm, _react_bot_swarm)
register(CONSOLE, _qt_console, _react_console)
register(SYSTEM_STATUS, _qt_system_status, _react_system_status)
register(MARKET_INSPECTOR, _qt_market_inspector, _react_market_inspector)
register(SETTINGS_DIALOG, _qt_settings_dialog, _react_settings_dialog)
register(BOT_LIVE_SETTINGS, _qt_bot_live_settings, _react_bot_live_settings)
register(SIM_BOT_DETAIL, _qt_sim_bot_detail, _react_sim_bot_detail)
register(SPENDABLE_PROFITS, _qt_spendable_profits, _react_spendable_profits)
register(DASHBOARD_STAT_CARD, _qt_dashboard_stat_card, _react_dashboard_stat_card)
register(START_ALL_PROGRESS, _qt_start_all_progress, _react_start_all_progress)
register(BUY_CONFIRMATION, _qt_buy_confirmation, _react_buy_confirmation)
register(SIMULATOR, _qt_simulator, _react_simulator)
register(PAPER_TRADER, _qt_paper_trader, _react_paper_trader)
register(PAPER_BOT_DETAIL, _qt_paper_bot_detail, _react_paper_bot_detail)
register(TRADING, _qt_trading, _react_trading)
register(CHARTS, _qt_charts, _react_charts)
register(EXCHANGE, _qt_exchange, _react_exchange)
register(BOT_WIZARD, _qt_bot_wizard, _react_bot_wizard)
register(FLEET_MENU, _qt_fleet_menu, _react_fleet_menu)
register(SIM_BOT_WIZARD, _qt_sim_bot_wizard, _react_sim_bot_wizard)
register(PAPER_BOT_WIZARD, _qt_paper_bot_wizard, _react_paper_bot_wizard)
register(VENUE_TREE, _qt_venue_tree, _react_venue_tree)
