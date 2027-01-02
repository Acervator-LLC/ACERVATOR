"""The Simulator tab in Qt: Live's tab body, forked under the Simulator's name.

``SimTradingTab`` is ``TradingTabMixin._build_trading_tab`` from
``src/gui/main_tabs/trading_tab.py`` as a widget of its own: the exchange layer
stack, the forked ``SimIndicatorVotingPanel``, and the Trading Gate Activity and API
Interaction Log spools, in Live's four splitters at Live's sizes.
``add_exchange_tab`` is the window's method of that name, forked, and seats a
``SimExchangeTab``; ``_sync_exchange_tabs`` seats one per exchange
``FleetSource.exchanges`` names, at build and on every ``fleet_changed``, drops
the rest as the window's ``_drop_unlisted_exchange_tabs`` does, and then
``refresh_bots`` hands each venue its rows from ``FleetSource.statuses`` and
``refresh_votes`` hands the panel the fleet, its own rates and the selected
bot's ``ivp_feed`` over ``TabletSource``, run again by ``bot_selected``; every
``fleet_changed`` first writes the sim fleet file through ``FleetSource.save``. The
run mode, ``mode``, is ``FleetSource.mode``, the first of ``MODES`` at open,
and names which of the source's three fleets every table, the strip, the
venue stack and the way-in row draw; a venue page's mode button or the card's
reaches ``set_mode``, which moves ``FleetSource.set_mode``, draws the active
sheet on every seated page through ``SimExchangeTab.show_mode`` and on the
card's mode row, and fires ``fleet_changed``, so the venues, the rows and the
way-ins redraw from that mode's fleet. Each layer's tab corner holds
nothing; a way-in row above each layer's exchange tab bar
holds Clear Fleet then the way-in buttons the run mode offers then Start
Run while a fleet is held, from ``way_in_buttons``, and is hidden with nothing
held; the Get Started card holds the three mode buttons from
``placeholder_mode_buttons`` and the mode's way-in buttons where Live's card
holds its add button, with Clear Fleet above them while a fleet is held, from
``placeholder_way_in_buttons``; each
reaches ``_way_in``, which runs ``_clear_fleet`` for Clear Fleet, runs
``_start_run_pressed`` for Start Run, opens the wizard for Create New Bots,
runs ``_import_live_fleet`` for Import Live Fleet, runs
``_generate_from_ytd`` for Generate From YTD, and logs the ``SendRefused``
``FleetSource`` raises for every other action. ``_clear_fleet`` refuses with
the in-flight line while a run or a Battery is in flight, says so with no
record held, otherwise opens Live's Delete box shape naming the count and on
Yes drops every held record through ``FleetSource.clear`` and fires
``fleet_changed``, so every venue unseats, the card returns and the sim fleet
file is written empty; each press emits ``CLEAR_PRESSED_SIGNAL`` and a clear
emits ``CLEARED_SIGNAL`` through ``signal_contract``. ``_import_live_fleet`` puts
``exchange_choice`` over ``FleetSource.stored_exchanges``, opens
``SimExchangeChoiceDialog`` when it prompts, copies the chosen exchange's
records through ``FleetSource.import_live_fleet`` and fires ``fleet_changed``,
so the venue seats and its rows draw; the tab starts empty because
``FleetSource.bots`` answers the held records alone. ``_generate_from_ytd``
reads ``YtdTradeSource.root_state`` and writes one line for a directory that
is missing, empty or without a manifest, puts ``exchange_choice`` over the
exchanges the manifest names, opens the same chooser under Generate From
YTD's title, holds one record per traded pair through
``FleetSource.generate_from_ytd``, writes one line per manifest row whose
file is missing, the generation line and the no-target line, and fires
``fleet_changed``. ``_run_battery`` opens ``SimPortfolioChoiceDialog``, holds
the ``plan_run`` bots through ``FleetSource.hold_battery_fleet`` under Run
Portfolio and none under Run Every Portfolio, fires
``fleet_changed`` and starts a ``run_process.RunProcess``, whose
``battery_line``, ``battery_trade`` and ``battery_finished`` signals reach the
Trading Gate Activity, ``log_trade`` and ``_take_battery`` on the GUI thread; the
process walks one portfolio at a time, ``battery_portfolio_started`` reaching
``_battery_portfolio_started``, which holds that portfolio's bots through
``FleetSource.hold_battery_fleet`` and fires ``fleet_changed``, and
``battery_portfolio_finished`` reaching ``_battery_portfolio_finished``, which
writes the portfolio's report line and, under Run Every Portfolio, holds an
empty fleet and fires ``fleet_changed`` so every venue unseats before the
next; Stop on a Battery row reaches ``_stop_battery``, which asks the process
to stop before the walk's next tick. Start Run
on the way-in row reaches ``_start_run_pressed``, which refuses with the in-flight
line while a run or a Battery is in flight, runs ``_run_battery`` under Run
Portfolio's chooser in Portfolio Battery mode, and in Validation or Back Test
mode reaches ``_start_run`` over the venue on show, which under Validation
moves every scrumming bot on that exchange to ``running``
through ``SimBotManager.start``, fires ``fleet_changed``, writes the started
line and starts a ``run_process.RunProcess``: ``run_process.validate`` in
Validation, ``user_back_test.run`` in Back Test over every bot on that
exchange, carrying the mode's ``run_process.WireRows`` so a sale routes its
share to another copy bot, each fill crossing on ``run_copy_fill`` or
``run_trade`` to ``log_trade`` and the outcome on ``run_finished`` to
``_take_run``, which moves the run's bots to ``stopped``, writes the run's wire
rows and ledgers back through ``_hold_run_wires`` and writes the run's
lines and the report line; Stop on a run row reaches ``_stop_run``, which asks
the process to stop, so the pass ends where it is and the report reads
``stopped``; each Start Run press emits ``START_PRESSED_SIGNAL`` through
``signal_contract``.
The replay layer, ``LineView`` over ``ReplayChart``, sits behind the
panel in ``_layer_stack``, reached by ``show_layer``; its header row holds the
layer buttons, the ``Tablet:`` chooser and the retrieval button. The one
``LayerButtons`` pair sits first in whichever header row is showing, at
``FLIP_SEAT_INDEX``, and each change of layer emits ``LAYER_FLIPPED_SIGNAL``
through ``signal_contract`` with ``flip_rect`` against the previous press's rect.
``_refresh_replay`` fills the chooser from ``tablet_choices`` and
``_feed_replay`` draws ``replay_feed`` on the two windows, at build, on every
``fleet_changed``, on a layer press, on the chooser's change, on
``bot_selected``, after a retrieval, and while a run's ``run_votes`` and fills
arrive. ``_retrieve_tablet`` runs ``tablet_retrieval.retrieve``
on a daemon thread over the tab's ``ReadOnlyConnector``, the one venue path,
which answers ``get_ohlcv`` over the public candle endpoint and raises
``SendRefused`` for every other name; each venue call crosses on
``retrieval_call`` and ``_record_venue_call`` records it on ``api_log``, each
line crosses on ``retrieval_line``, and ``_take_retrieval`` writes the finished
or refused line and redraws. A venue's ``+ New Bot``
reaches ``_create_bot``, which opens ``SimBotCreationWizard`` and hands its
config to ``FleetSource.create``. A row's Fire reaches ``_on_bot_fire``, which
asks ``FleetSource`` and logs its refusal; a row's Detail reaches
``_on_bot_detail``, which opens the Simulator's Bot Settings window through
``surface_class(SIM_BOT_DETAIL)`` over a ``SimBotView``. The command bar's
Start, Pause, Stop, Restart and Delete reach ``_on_bot_command``, the window's
handler forked over ``SimBotManager`` with no venue connect, which logs Live's
lines, opens Live's Delete box, and fires ``fleet_changed`` on every state
move. ``TabletSource`` and ``FleetSource`` are the tab's only sources, and
neither answers a send. The API Interaction Log is written by
``_on_api_event``, the window's writer forked over the tab's own
``SimApiLog``, never the process-wide ``get_api_log``: each entry
recorded on ``api_log()`` draws Live's block, or is held while Pause API Log is
down and flushed in order on Resume. That log accepts ``ALLOWED_ACTIONS``
only, the ``FETCH_TABLET`` entries ``_record_venue_call`` records and the
``FETCH_YTD`` entry ``_generate_from_ytd`` records, and raises ``SendRefused``
for any other action before anything is drawn.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any, Optional

from PySide6.QtCore import QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.signal_contract import emit as _pin_emit
from ...core.signal_contract import get_sink as _pin_sink
from ...core.sound_engine import get_sound_engine
from ...simulator import back_test, portfolio_battery, run_process
from ...simulator.back_test import SimTrade
from ...simulator.fleet_source import (
    EXTRACTOR_MODE,
    SCRUMMING_MODE,
    FleetSource,
    SendRefused,
    SimBot,
    exchange_choice,
)
from ...simulator import tablet_retrieval
from ...simulator.parity_report import ParityReport, report_line
from ...simulator.portfolios import PORTFOLIOS
from ...simulator.read_only_connector import ReadOnlyConnector, VenueCall
from ...simulator.sim_api_log import SimApiLog
from ...simulator.sim_bus import RETRIEVAL_RUN, routed_run
from ...simulator.sim_bot_manager import SimBotManager
from ...simulator.sim_bot_view import SimBotView
from ...simulator.tablet_source import TabletSource, tablet_key
from ...simulator.ytd_trade_source import ROOT_READY, YtdTradeSource
from ...trading.stone_tablets.storage import tablet_filename
from .. import design_system as ds
from ..color_alpha import rgba
from ..main_tabs import asset_class_surface as acs
from ..main_tabs import class_filter_surface
from ..main_tabs import simulator_tab_surface as surface
from ..main_tabs.trading_tab_surface import (
    ACTIVITY_LABEL_TEXT,
    API_LOG_VIEW,
    BOTTOM_SPLITTER_SIZES_PX,
    LOG_SPLITTER_SIZES_PX,
    MAIN_SPLITTER_SIZES_PX,
    PLACEHOLDER_TAB_TITLE,
    TOP_SPLITTER_SIZES_PX,
    WATCHDOG_INTERVAL_MS,
    WATCHDOG_STAT_FAILURE_FORMAT,
    WatchdogState,
    exchange_display_name,
    exchange_layers,
    venue_tab_tooltip,
)
from ..simulator_tab import LineView
from ..theme_engine import NIGREDO, TONE_PROPERTY
from ..variant_surface import SIM_BOT_DETAIL, SIM_BOT_WIZARD, surface_class
from ..widgets.bot_selection import BotListPanelLink
from . import sim_bot_wizard_surface as wizard_surface
from .sim_bot_status_table_surface import usd_rates
from .sim_exchange_choice import SimExchangeChoiceDialog, SimPortfolioChoiceDialog
from .sim_exchange_tab import SimExchangeTab
from .sim_indicator_panel import SimIndicatorVotingPanel
from .sim_replay_chart import REPLAY_SCROLL_NAME, ReplayChart
from .sim_status_log import SimStatusLog
from . import sim_trading_tab_surface as tab_surface
from .sim_trading_tab_surface import (
    notification_line,
    placeholder_hint_text,
    placeholder_title_text,
)
from ..descriptions import TRADING_TAB_DESCRIPTIONS
from ..tooltips import set_description

logger = logging.getLogger("acervator.gui")

PLACEHOLDER_CARD_BORDER_ALPHA = 68

ACCESSIBLE_NAME = "Sim"

TABLET_LABEL_NAME = tab_surface.TABLET_LABEL_NAME
TABLET_CHOOSER_NAME = tab_surface.TABLET_CHOOSER_NAME
RETRIEVE_BUTTON_NAME = tab_surface.RETRIEVE_BUTTON_NAME
REPLAY_FIGURES_NAME = tab_surface.REPLAY_FIGURES_NAME

TABLET_CHOOSER_WIDTH_PX = tab_surface.TABLET_CHOOSER_WIDTH_PX

#: The layer buttons' seat in both header rows: the row's first item.
FLIP_SEAT_INDEX = 0

#: The card column's seat of its first way-in: after the title and the mode row.
CARD_WAY_IN_SEAT = 2


class WayInSlot:
    """One layer's two way-in positions: ``row``, the way-in row above the
    exchange tab bar inside ``row_widget``, and ``card``, the Get Started
    card's column, with the buttons drawn in each and the card's three mode
    buttons in ``mode_buttons`` by mode."""

    def __init__(
        self,
        row: QHBoxLayout,
        row_widget: QWidget,
        card: QVBoxLayout,
        accent: str,
        mode_buttons: Optional[dict[str, QPushButton]] = None,
        hint: Optional[QLabel] = None,
        label: str = "",
    ) -> None:
        self.row = row
        self.row_widget = row_widget
        self.card = card
        self.accent = accent
        self.row_buttons: list[QPushButton] = []
        self.card_buttons: list[QPushButton] = []
        self.mode_buttons: dict[str, QPushButton] = dict(mode_buttons or {})
        self.hint = hint
        self.label = label


#: The two layer buttons' gap, and the side padding each keeps where the theme gives 20 px.
LAYER_BUTTON_SPACING_PX = 2
LAYER_BUTTON_SIDE_PADDING_PX = 4
LAYER_BUTTON_QSS = (
    f"QPushButton {{ padding-left: {LAYER_BUTTON_SIDE_PADDING_PX}px; "
    f"padding-right: {LAYER_BUTTON_SIDE_PADDING_PX}px; }} "
    f"QPushButton:checked {{ border: 1px solid {ds.PRIMARY}; color: {ds.PRIMARY}; }}"
)


class LayerButton(QPushButton):
    """One checkable button named ``name``, reading ``text``, whose layout may shrink it to width 0."""

    def __init__(self, text: str, name: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(text, parent)
        self.setObjectName(name)
        self.setAccessibleName(name)
        self.setCheckable(True)
        self.setStyleSheet(LAYER_BUTTON_QSS)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        """The base hint's height over a width of 0."""
        return QSize(0, super().minimumSizeHint().height())


class LayerButtons(QWidget):
    """The ``layer_buttons`` pair named ``LAYER_BUTTONS_NAME``; ``layer_pressed`` carries the layer a press names."""

    layer_pressed = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName(tab_surface.LAYER_BUTTONS_NAME)
        self.setAccessibleName(tab_surface.LAYER_BUTTONS_NAME)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(LAYER_BUTTON_SPACING_PX)
        self._buttons: dict[str, QPushButton] = {}
        for entry in tab_surface.layer_buttons(surface.LAYER_INDICATORS):
            button = LayerButton(entry["text"], entry["name"])
            button.setChecked(entry["checked"])
            set_description(button, entry["tooltip"])
            button.clicked.connect(
                lambda _checked=False, layer=entry["layer"]: self.layer_pressed.emit(
                    layer
                )
            )
            row.addWidget(button)
            self._buttons[entry["layer"]] = button

    def buttons(self) -> dict[str, QPushButton]:
        """Each layer button by the layer it shows."""
        return dict(self._buttons)

    def show_layer(self, layer: str) -> None:
        """Check the button of ``layer`` and clear the other."""
        for key, button in self._buttons.items():
            button.setChecked(key == layer)


class SimTradingTab(QWidget):
    """The Sim tab: Live's tab body over the Simulator's two sources."""

    #: Fired by whatever loads a fleet; the venue sub-tabs re-seat on it.
    fleet_changed = Signal()
    #: One Trading Gate Activity line and its level from the Battery's ``RunProcess``.
    battery_line = Signal(str, str)
    #: One ``SimTrade`` the Battery's walk filled in its ``RunProcess``.
    battery_trade = Signal(object)
    #: The ``BatteryRun`` the Battery's ``RunProcess`` finished with.
    battery_finished = Signal(object)
    #: One portfolio's name and its ``SimBot`` list, as the Battery's
    #: ``RunProcess`` reaches it; the slot holds them as the fleet.
    battery_portfolio_started = Signal(str, object)
    #: One portfolio's name and its own ``BatteryRun``, its report written, as
    #: the ``RunProcess`` leaves it; the slot writes the report line and clears.
    battery_portfolio_finished = Signal(str, object)
    #: One Trading Gate Activity line and its level from a Validation or Back Test
    #: ``RunProcess``.
    run_line = Signal(str, str)
    #: One ``SimTrade`` a Back Test run filled in its ``RunProcess``.
    run_trade = Signal(object)
    #: The ``ValidationRun`` or ``BackTestRun`` the ``RunProcess`` finished
    #: with, or None when it failed or ended early.
    run_finished = Signal(object)
    #: One ``BotStatsSnapshot`` a ``RunProcess`` sent through ``StatsRelay``,
    #: so the record is written on the GUI thread.
    bot_stats = Signal(object)
    #: One ``RunVotes`` any ``RunProcess`` sent, drawn on the panel on the GUI thread.
    run_votes = Signal(object)
    #: One ``CopyFill`` a Validation or Directed Back Test ``RunProcess`` sent.
    run_copy_fill = Signal(object)
    #: One ``RunCandles`` a Back Test's drawn path sent, held for the Replay chart on the GUI thread.
    run_candles = Signal(object)
    #: One Trading Gate Activity line and its level from a retrieval's worker thread.
    retrieval_line = Signal(str, str)
    #: One ``VenueCall`` the read-only connector made on the worker thread.
    retrieval_call = Signal(object)
    #: The ``RetrievalOutcome`` a retrieval's worker thread finished with.
    retrieval_finished = Signal(object)

    def __init__(
        self,
        tablet_source: Optional[TabletSource] = None,
        fleet_source: Optional[FleetSource] = None,
        parent: Optional[QWidget] = None,
        api_log: Optional[SimApiLog] = None,
        battery_tablet_source: Optional[TabletSource] = None,
        connector: Optional[ReadOnlyConnector] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(ACCESSIBLE_NAME)
        self.setAccessibleName(ACCESSIBLE_NAME)
        # The theme's nigredo_qss paints this tree, and the windows it parents.
        # A QWidget subclass paints its stylesheet ground only with this attribute.
        self.setProperty(TONE_PROPERTY, NIGREDO)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._tablet_source = (
            tablet_source
            if tablet_source is not None
            else TabletSource(surface.TABLET_ROOT)
        )
        self._battery_tablet_source = (
            battery_tablet_source
            if battery_tablet_source is not None
            else TabletSource(surface.BATTERY_TABLET_ROOT)
        )
        self._fleet_source = fleet_source if fleet_source is not None else FleetSource()
        self._api_log = api_log if api_log is not None else SimApiLog()
        self._bot_manager = SimBotManager(self._fleet_source)
        from ..widgets.coin_held_box import CoinHeldBox

        self._fleet_source.on_held = CoinHeldBox(self).add
        self._connector = (
            connector
            if connector is not None
            else ReadOnlyConnector(on_call=self._on_venue_call)
        )
        self._layer = surface.LAYER_INDICATORS
        self._asset_class = class_filter_surface.active()
        self._battery_process: Optional[run_process.RunProcess] = None
        self._battery: dict = {}
        self._run_process: Optional[run_process.RunProcess] = None
        self._run: dict = {}
        self._kept_proposals: Any = None
        self._retrieval_thread: Optional[threading.Thread] = None
        self._retrieval: dict = {}
        self._tablet_key: str = ""
        self._replay: dict = {}
        self._fills: list[SimTrade] = []
        #: Each bot's newest ``BotStatsSnapshot.zone_state``, by ``bot_id``.
        self._zone_states: dict = {}
        #: Each bot's newest ``BotStatsSnapshot.zone_count``, by ``bot_id``.
        self._zone_counts: dict = {}
        self._battery_outcome: Any = None
        #: Each bot's newest ``RunVotes`` and its run clock, by ``bot_id``.
        self._run_votes: dict[str, Any] = {}
        self._run_clocks: dict[str, int] = {}
        #: Each market's newest run candles, by ``run_feed.candles_key``, which the Replay chart reads.
        self._run_candles: dict[tuple[str, str], list] = {}
        #: Each shown bot's History orders, by ``bot_id``, for the Replay chart's YTD marks.
        self._ytd_cache: dict[str, list] = {}
        self._feed_mode = ""
        self._feed_ended = False
        self._stats_dirty = False
        self._stats_redraw_timer = QTimer(self)
        self._stats_redraw_timer.setSingleShot(True)
        self._stats_redraw_timer.setInterval(tab_surface.STATS_REDRAW_MS)
        self._stats_redraw_timer.timeout.connect(self._redraw_stats)
        self._replay_redraw_timer = QTimer(self)
        self._replay_redraw_timer.setSingleShot(True)
        self._replay_redraw_timer.setInterval(tab_surface.STATS_REDRAW_MS)
        self._replay_redraw_timer.timeout.connect(self._feed_replay)
        self._build()
        self._draw_way_ins()
        self._api_log.add_listener(self._on_api_event)
        self._indicator_panel.bot_selected.connect(self._feed_votes)
        self._indicator_panel.bot_selected.connect(self._follow_bot_tablet)
        self._bot_list_link = BotListPanelLink(
            self._indicator_panel, self._bot_list_hosts
        )
        self._indicator_panel.bot_selected.connect(self._bot_list_link.panel_moved)
        self.fleet_changed.connect(self._fleet_source.save)
        self.fleet_changed.connect(self._sync_exchange_tabs)
        self.battery_line.connect(self._status_log.log)
        self.battery_trade.connect(self.log_trade)
        self.battery_finished.connect(self._take_battery)
        self.battery_portfolio_started.connect(self._battery_portfolio_started)
        self.battery_portfolio_finished.connect(self._battery_portfolio_finished)
        self.run_line.connect(self._status_log.log)
        self.run_trade.connect(self.log_trade)
        self.run_finished.connect(self._take_run)
        self.bot_stats.connect(self._take_bot_stats)
        self.run_votes.connect(self._take_run_votes)
        self.run_copy_fill.connect(self._take_copy_fill)
        self.run_candles.connect(self._take_run_candles)
        self.retrieval_line.connect(self._status_log.log)
        self.retrieval_call.connect(self._record_venue_call)
        self.retrieval_finished.connect(self._take_retrieval)
        self._sync_exchange_tabs()
        self._read_kept_proposals()

    def tablet_source(self) -> TabletSource:
        """The tablet reader the panel is fed from."""
        return self._tablet_source

    def battery_tablet_source(self) -> TabletSource:
        """The RA-StoneTablet reader the Portfolio Battery runs over."""
        return self._battery_tablet_source

    def battery_running(self) -> bool:
        """True while the Battery's ``RunProcess`` is still read."""
        held = self._battery_process
        return held is not None and held.running()

    def run_running(self) -> bool:
        """True while a Validation or Back Test ``RunProcess`` is still read."""
        held = self._run_process
        return held is not None and held.running()

    def run_state(self) -> dict:
        """The run in flight or last finished: ``mode``, ``exchange_id``,
        ``bot_ids`` and ``stopper``, the bot Stop was pressed on."""
        return dict(self._run)

    def connector(self) -> ReadOnlyConnector:
        """The read-only connector a retrieval reads candles through."""
        return self._connector

    def set_connector_source(self, connectors: Any, schedule: Any) -> None:
        """Hand ``connector()`` the window's signed-in connectors through ``connectors``
        and its ``schedule`` that runs a coroutine on the window's loop."""
        self._connector.set_connector_source(connectors, schedule)

    def retrieval_running(self) -> bool:
        """True while a retrieval worker thread is alive."""
        thread = self._retrieval_thread
        return thread is not None and thread.is_alive()

    def tablet_key(self) -> str:
        """The chooser's chosen key, the item the two windows draw."""
        return self._tablet_key

    def replay(self) -> dict:
        """The ``replay_feed`` the two windows last drew."""
        return dict(self._replay)

    def fills(self) -> list[SimTrade]:
        """Every ``SimTrade`` the run in flight or last finished handed
        ``log_trade``, in fill order; empty before the first run."""
        return list(self._fills)

    def battery_outcome(self) -> Any:
        """The ``BatteryRun`` the last Battery finished with, or None."""
        return self._battery_outcome

    def replay_source(self) -> TabletSource:
        """The tablet reader the replay layer lists and draws from:
        ``battery_tablet_source`` under ``MODE_PORTFOLIO_BATTERY``,
        ``tablet_source`` otherwise."""
        if self._mode == surface.MODE_PORTFOLIO_BATTERY:
            return self._battery_tablet_source
        return self._tablet_source

    def fleet_source(self) -> FleetSource:
        """The fleet reader the tables are fed from."""
        return self._fleet_source

    def aggregate(self) -> dict:
        """The header strip's figures, ``fleet_aggregate`` over the held fleet in
        the tab's ``mode``, with ``zone_figures`` of ``_zone_counts``."""
        from ...trading.container.aggregation import zone_figures
        from ...trading.zone_phase import counted_symbols

        zone = counted_symbols(self._fleet_source.statuses(), self._zone_counts)
        return {
            **surface.fleet_aggregate(self._fleet_source, self._mode),
            **zone_figures(zone),
        }

    def api_log(self) -> SimApiLog:
        """The tab's own API log; every entry it accepts reaches the pane, and
        it accepts ``ALLOWED_ACTIONS`` only."""
        return self._api_log

    def exchange_count(self) -> int:
        """How many venue sub-tabs ``add_exchange_tab`` has seated; EXCH reads it."""
        return len(self._exchange_tabs)

    def _bot_list_hosts(self) -> list:
        """Every venue sub-tab that draws a bot list, both layers together."""
        return list(self._crypto_exchange_tabs.values()) + list(
            self._stock_exchange_tabs.values()
        )

    def _on_bot_row_selected(self, bot_id: str) -> str:
        """Draw the pressed bot on the Simulator's own Voting Panel.

        Every venue sub-tab calls this, so the tab does not wait for its next
        refresh to show what the operator just pressed.
        """
        return self._bot_list_link.row_selected(bot_id)

    def layer(self) -> str:
        """The layer the stack is showing, ``indicators`` or ``playback``."""
        return self._layer

    def way_in_buttons(self) -> dict[str, QPushButton]:
        """The way-in row's buttons, keyed by action; empty with no fleet held."""
        return dict(self._way_in_buttons)

    def card_way_in_buttons(self) -> dict[str, QPushButton]:
        """The Get Started card's buttons, keyed by action."""
        return dict(self._card_way_in_buttons)

    @property
    def _mode(self) -> str:
        """The run mode in force, ``FleetSource.mode``, the one place it lives."""
        return self._fleet_source.mode()

    def mode(self) -> str:
        """The run mode in force, one of ``MODES``."""
        return self._mode

    def set_mode(self, mode: str) -> str:
        """Make ``mode`` the run mode through ``FleetSource.set_mode``, so its
        fleet is the one every table, the strip, the venue stack and the
        way-in row draw: the active sheet on every seated venue page's header
        and on the card's mode row, then ``fleet_changed``. A name outside
        ``MODES`` changes nothing; a press while ``battery_running`` or
        ``run_running`` writes the in-flight line and changes nothing. Each
        press emits ``MODE_SHOWN_SIGNAL`` with its outcome; answers the mode
        in force."""
        left = self._mode
        expected = tab_surface.mode_shown_expected(
            mode, self._fleet_source.held_by_mode()
        )

        def shown(outcome: str) -> None:
            _pin_emit(
                tab_surface.MODE_SHOWN_SIGNAL,
                actual={
                    "mode": self._mode,
                    "held": len(self._fleet_source.bots()),
                    "venues": list(self._fleet_source.exchanges()),
                },
                expected=expected,
                context={
                    "outcome": outcome,
                    "from": left,
                    "held_by_mode": self._fleet_source.held_by_mode(),
                },
            )
            sink = _pin_sink()
            if sink is not None:
                sink.flush()

        if mode not in surface.MODES:
            shown(tab_surface.MODE_OUTCOME_UNKNOWN)
            return self._mode
        if self.battery_running():
            self._status_log.log(tab_surface.BATTERY_RUNNING_TEXT, "warning")
            shown(tab_surface.MODE_OUTCOME_IN_FLIGHT)
            return self._mode
        if self.run_running():
            self._status_log.log(
                tab_surface.run_in_flight_line(
                    self._run.get("mode", ""),
                    len(self._run.get("bot_ids", [])),
                    surface.MODE_TEXT.get(mode, mode),
                ),
                "warning",
            )
            shown(tab_surface.MODE_OUTCOME_IN_FLIGHT)
            return self._mode
        self._fleet_source.set_mode(mode)
        for venue in list(self._crypto_exchange_tabs.values()) + list(
            self._stock_exchange_tabs.values()
        ):
            venue.show_mode(mode)
        self.fleet_changed.emit()
        self._status_log.log(
            tab_surface.mode_shown_line(
                mode, len(self._fleet_source.bots()), self._fleet_source.exchanges()
            ),
            "info",
        )
        shown(tab_surface.MODE_OUTCOME_SHOWN)
        return self._mode

    def _draw_way_ins(self) -> None:
        """Draw ``way_in_buttons`` on each layer's way-in row above the exchange
        tab bar, Clear Fleet then the run mode's two way-ins then Start Run
        while a fleet is held, at each row's minimum size, the row hidden
        with nothing held; and ``placeholder_way_in_buttons`` on each layer's
        Get Started card between its mode row and its hint, Clear Fleet leading
        while a fleet is held, replacing the buttons drawn before; the card's
        mode row takes the run mode's sheets through ``placeholder_mode_buttons``."""
        held = len(self._fleet_source.bots())
        row_entries = tab_surface.way_in_buttons(self._mode, held)
        mode_sheets = {
            entry["key"]: entry["style_sheet"]
            for entry in tab_surface.placeholder_mode_buttons(self._mode)
        }
        self._way_in_buttons.clear()
        self._card_way_in_buttons.clear()
        for slot in self._way_in_slots:
            for key, mode_btn in slot.mode_buttons.items():
                mode_btn.setStyleSheet(mode_sheets.get(key, mode_btn.styleSheet()))
            if slot.hint is not None:
                slot.hint.setText(placeholder_hint_text(slot.label, self._mode))
                slot.hint.setVisible(bool(slot.hint.text()))
            for layout, drawn in (
                (slot.row, slot.row_buttons),
                (slot.card, slot.card_buttons),
            ):
                for old in drawn:
                    layout.removeWidget(old)
                    old.setParent(None)
                    old.deleteLater()
                drawn.clear()
            for row in row_entries:
                way_in = QPushButton(row["text"])
                way_in.setMinimumWidth(row["minimum_width_px"])
                way_in.setMinimumHeight(row["minimum_height_px"])
                way_in.setAccessibleName(row["accessible_name"])
                set_description(way_in, row["tooltip"])
                way_in.clicked.connect(
                    lambda _checked=False, action=row["action"]: self._way_in(action)
                )
                slot.row.insertWidget(slot.row.count() - 1, way_in)
                slot.row_buttons.append(way_in)
                self._way_in_buttons.setdefault(row["action"], way_in)
            slot.row_widget.setVisible(bool(row_entries))
            card_rows = tab_surface.placeholder_way_in_buttons(
                slot.accent, self._mode, held
            )
            for at, row in enumerate(card_rows):
                card_way_in = QPushButton(row["text"])
                card_way_in.setMinimumSize(*row["minimum_size_px"])
                card_way_in.setStyleSheet(row["style_sheet"])
                card_way_in.setAccessibleName(row["accessible_name"])
                set_description(card_way_in, row["tooltip"])
                card_way_in.clicked.connect(
                    lambda _checked=False, action=row["action"]: self._way_in(action)
                )
                slot.card.insertWidget(
                    CARD_WAY_IN_SEAT + at, card_way_in, alignment=Qt.AlignCenter
                )
                slot.card_buttons.append(card_way_in)
                self._card_way_in_buttons.setdefault(row["action"], card_way_in)

    def _current_venue_id(self) -> str:
        """The exchange of the venue sub-tab on show, or ``""`` with none seated."""
        shown = self._tab_widget.currentWidget()
        return str(getattr(shown, "exchange_id", "") or "")

    def _way_in(self, action: str) -> None:
        """One button pressed on the way-in row or on the card: Clear Fleet runs
        ``_clear_fleet``, Start Run runs ``_start_run_pressed``, Create New
        Bots opens the wizard through ``_create_bot``, Import Live Fleet runs
        ``_import_live_fleet``, Generate From YTD runs ``_generate_from_ytd``,
        Run Portfolio and Run Every Portfolio run ``_run_battery``, Push to
        Back Test runs ``_push_proposal_pressed``, Save Back Test Configuration
        runs ``_save_configuration_pressed``; every other
        action asks ``FleetSource`` for it by name, which raises
        ``SendRefused``, and the refusal is logged to the Trading Gate Activity."""
        if action == surface.CLEAR_FLEET_ACTION:
            self._clear_fleet()
            return
        if action == surface.START_RUN_ACTION:
            self._start_run_pressed()
            return
        if action == surface.CREATE_NEW_BOTS_ACTION:
            self._create_bot(self._current_venue_id())
            return
        if action == surface.IMPORT_LIVE_FLEET_ACTION:
            self._import_live_fleet()
            return
        if action == surface.GENERATE_FROM_YTD_ACTION:
            self._generate_from_ytd()
            return
        if action in (surface.RUN_PORTFOLIO_ACTION, surface.RUN_EVERY_PORTFOLIO_ACTION):
            self._run_battery(action)
            return
        if action == tab_surface.PUSH_TO_BACK_TEST_ACTION:
            self._push_proposal_pressed()
            return
        if action == tab_surface.SAVE_CONFIGURATION_ACTION:
            self._save_configuration_pressed()
            return
        try:
            getattr(self._fleet_source, action)
        except SendRefused as exc:
            self._status_log.log(tab_surface.way_in_refused_line(action, exc), "error")

    def _clear_fleet(self) -> None:
        """Clear Fleet: the in-flight line and nothing removed while
        ``battery_running`` or ``run_running``; the nothing-held line with no
        record held; otherwise Live's Delete box shape under
        ``CLEAR_FLEET_BOX_TITLE`` naming the run mode and the count, and on
        Yes ``FleetSource.clear`` on that mode's fleet, the cleared line, the
        notification, the sound and ``fleet_changed``, so every venue
        unseats, the card returns and the sim fleet file is written with that
        fleet empty and the other two kept; each press emits
        ``CLEAR_PRESSED_SIGNAL`` with its outcome and a clear emits
        ``CLEARED_SIGNAL`` with what left."""
        held = self._fleet_source.bots()
        venues = self._fleet_source.exchanges()
        context = {"held": len(held), "venues": list(venues), "mode": self._mode}

        def pressed(outcome: str) -> None:
            kept = 0 if outcome == tab_surface.CLEAR_OUTCOME_CLEARED else len(held)
            _pin_emit(
                tab_surface.CLEAR_PRESSED_SIGNAL,
                actual={
                    "outcome": outcome,
                    "held_after": len(self._fleet_source.bots()),
                },
                expected={"outcome": outcome, "held_after": kept},
                context=context,
            )
            sink = _pin_sink()
            if sink is not None:
                sink.flush()

        if self.battery_running():
            self._status_log.log(tab_surface.BATTERY_RUNNING_TEXT, "warning")
            pressed(tab_surface.CLEAR_OUTCOME_IN_FLIGHT)
            return
        if self.run_running():
            self._status_log.log(
                tab_surface.run_in_flight_line(
                    self._run.get("mode", ""),
                    len(self._run.get("bot_ids", [])),
                    surface.CLEAR_FLEET_TEXT,
                ),
                "warning",
            )
            pressed(tab_surface.CLEAR_OUTCOME_IN_FLIGHT)
            return
        if not held:
            self._status_log.log(tab_surface.NOTHING_HELD_TEXT, "warning")
            pressed(tab_surface.CLEAR_OUTCOME_NOTHING_HELD)
            return
        confirm = QMessageBox.question(
            self,
            tab_surface.CLEAR_FLEET_BOX_TITLE,
            tab_surface.clear_fleet_question(len(held), venues, self._mode),
            QMessageBox.Yes | QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            self._status_log.log(tab_surface.CLEAR_CANCELLED_TEXT, "warning")
            pressed(tab_surface.CLEAR_OUTCOME_CANCELLED)
            return
        removed = self._fleet_source.clear()
        self._status_log.log(
            tab_surface.cleared_line(removed, venues, self._mode), "warning"
        )
        self._notify(tab_surface.FLEET_CLEARED_NOTICE, "warning")
        get_sound_engine().play_state_change()
        self.fleet_changed.emit()
        pressed(tab_surface.CLEAR_OUTCOME_CLEARED)
        _pin_emit(
            tab_surface.CLEARED_SIGNAL,
            actual={
                "held_after": len(self._fleet_source.bots()),
                "venues_after": self.exchange_count(),
            },
            expected={"held_after": 0, "venues_after": 0},
            context={
                "removed": removed,
                "venues_unseated": list(venues),
                "mode": self._mode,
            },
        )
        sink = _pin_sink()
        if sink is not None:
            sink.flush()

    def _run_battery(self, action: str) -> str:
        """Run Portfolio or Run Every Portfolio: one line and nothing started
        while ``battery_running``; ``SimPortfolioChoiceDialog`` over
        ``PORTFOLIOS`` and ``BATTERY_SPANS``, the portfolio row left out for
        ``RUN_EVERY_PORTFOLIO_ACTION``; then ``plan_run`` over the held fleet,
        ``FleetSource.hold_battery_fleet`` on the plan's bots under Run
        Portfolio and on nothing under Run Every Portfolio, whose fleets
        ``_battery_portfolio_started`` holds one at a time, ``fleet_changed``,
        the started line, and a ``run_process.RunProcess`` running
        ``portfolio_battery.run_battery``; a cancelled chooser writes one line
        and moves nothing. Answers the outcome: ``START_OUTCOME_IN_FLIGHT``,
        ``START_OUTCOME_CANCELLED`` or ``START_OUTCOME_STARTED``."""
        if self.battery_running():
            self._status_log.log(tab_surface.BATTERY_RUNNING_TEXT, "warning")
            return tab_surface.START_OUTCOME_IN_FLIGHT
        every = action == surface.RUN_EVERY_PORTFOLIO_ACTION
        dialog = SimPortfolioChoiceDialog(
            PORTFOLIOS,
            surface.BATTERY_SPANS,
            self,
            every=every,
            venue=tab_surface.held_venue(self._fleet_source.bots()),
        )
        if dialog.exec() != QDialog.Accepted:
            self._status_log.log(tab_surface.BATTERY_CANCELLED_TEXT, "warning")
            return tab_surface.START_OUTCOME_CANCELLED
        names = () if every else (dialog.chosen_portfolio(),)
        span = dialog.chosen_span() or surface.DEFAULT_SPAN
        plan = portfolio_battery.plan_run(
            names,
            self._battery_tablet_source,
            self._fleet_source.bots(),
            venue=dialog.chosen_venue(),
        )
        self._begin_fills(surface.MODE_PORTFOLIO_BATTERY)
        # Run Every Portfolio loads each portfolio's fleet in turn through
        # _battery_portfolio_started, so the press itself holds none.
        self._fleet_source.hold_battery_fleet(() if every else plan.bots)
        self.fleet_changed.emit()
        subject = tab_surface.EVERY_PORTFOLIO_SUBJECT if every else names[0]
        self._status_log.log(
            tab_surface.battery_started_line(
                subject, span, len(plan.bots), plan.plan_origins, plan.budget_usd
            ),
            "success",
        )
        self._battery = {
            "bot_ids": [bot.bot_id for bot in plan.bots],
            "every": len(plan.names) > 1,
            "stopper": "",
        }
        self._battery_process = run_process.RunProcess(
            run_process.RunJob(
                runner=run_process.BATTERY_RUNNER,
                run=surface.MODE_PORTFOLIO_BATTERY,
                tablet_root=str(self._battery_tablet_source.root()),
                plan=plan,
                span=span,
                stats_every_s=tab_surface.STATS_REDRAW_MS / 1000.0,
            ),
            run_process.battery_handlers(
                self.battery_line.emit,
                self.battery_trade.emit,
                self.bot_stats.emit,
                self.battery_portfolio_started.emit,
                self.battery_portfolio_finished.emit,
                self.retrieval_call.emit,
                self.battery_finished.emit,
                tab_surface.battery_failed_line,
                self.run_votes.emit,
            ),
        )
        self._battery_process.start()
        return tab_surface.START_OUTCOME_STARTED

    def _battery_portfolio_started(self, name: str, bots) -> None:
        """Empty the held fills through ``_begin_fills`` so the replay layer
        marks this portfolio's alone, hold ``bots``, one portfolio's, as the
        fleet through ``FleetSource.hold_battery_fleet``, fire
        ``fleet_changed`` so the venues seat and the rows and the strip draw
        them, and write ``battery_loaded_line`` with their budget."""
        self._begin_fills(surface.MODE_PORTFOLIO_BATTERY)
        self._fleet_source.hold_battery_fleet(list(bots))
        self.fleet_changed.emit()
        self._status_log.log(
            tab_surface.battery_loaded_line(
                name, bots, back_test.run_budget_usd(list(bots))
            ),
            "info",
        )

    def _battery_portfolio_finished(self, name: str, run) -> None:
        """Write ``run``'s report line through ``log_report``; when the press
        names more than one portfolio, hold an empty fleet through
        ``FleetSource.hold_battery_fleet``, fire ``fleet_changed`` so every
        venue unseats, and write ``battery_cleared_line``."""
        if run.report is not None:
            self.log_report(run.report)
        if not self._battery.get("every"):
            return
        self._fleet_source.hold_battery_fleet(())
        self.fleet_changed.emit()
        self._status_log.log(tab_surface.battery_cleared_line(name), "info")

    def _stop_battery(self, bot_id: str) -> None:
        """Stop on ``bot_id``, a row of the Battery in flight: Live's stopping
        line, ``battery_stopping_line``, and ``RunProcess.stop`` on its process."""
        self._status_log.log(f"Stopping bot {bot_id}...", "info")
        self._battery["stopper"] = bot_id
        self._status_log.log(tab_surface.battery_stopping_line(bot_id), "warning")
        if self._battery_process is not None:
            self._battery_process.stop()

    def _take_battery(self, outcome) -> None:
        """Write Live's stopped line for the bot Stop was pressed on, the
        finished run's ``lines`` and, when a summary was written, its report
        line through ``log_report`` on the GUI thread; hold ``outcome`` for the
        replay layer's improvement figure and redraw the layer on the run's
        last bot through ``_refresh_replay``."""
        self._feed_ended = True
        stopper = self._battery.get("stopper")
        if stopper:
            self._status_log.log(f"Bot {stopper} stopped.", "info")
            self._notify(f"Bot {stopper} STOPPED", "info")
            get_sound_engine().play_state_change()
        self._battery_outcome = outcome
        for line in outcome.lines:
            self._status_log.log(line, "info")
        if outcome.report is not None:
            self.log_report(outcome.report)
        self._refresh_replay(follow_run=True)

    def _generate_from_ytd(self) -> None:
        """Generate From YTD: one line and nothing held unless
        ``YtdTradeSource.root_state`` is ``ROOT_READY`` and the manifest names
        a pair; ``exchange_choice`` over the exchanges it names,
        ``SimExchangeChoiceDialog`` under ``GENERATE_FROM_YTD_TEXT`` when it
        prompts, then ``FleetSource.generate_from_ytd`` on the exchange chosen,
        one ``ytd_api_entry`` recorded on ``api_log`` for that read, one line
        per manifest row whose file is missing, the generation line, the
        no-target line and ``fleet_changed``; a cancelled chooser writes one
        line and moves nothing."""
        source = YtdTradeSource()
        state = source.root_state()
        if state != ROOT_READY:
            self._status_log.log(
                tab_surface.ytd_root_line(state, source.root()), "warning"
            )
            return
        options = sorted({entry.exchange_id for entry in source.entries()})
        if not options:
            self._status_log.log(tab_surface.ytd_no_pair_line(source.root()), "warning")
            return
        choice = exchange_choice(options)
        chosen = choice["chosen"]
        if choice["prompt"]:
            dialog = SimExchangeChoiceDialog(
                options, self, title=surface.GENERATE_FROM_YTD_TEXT
            )
            if dialog.exec() != QDialog.Accepted:
                self._status_log.log(tab_surface.GENERATE_CANCELLED_TEXT, "warning")
                return
            chosen = dialog.chosen()
        started = time.perf_counter()
        made = self._fleet_source.generate_from_ytd(source, chosen)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        self._api_log.record(
            **tab_surface.ytd_api_entry(made, chosen, source.root(), elapsed_ms)
        )
        for entry in made.missing:
            self._status_log.log(tab_surface.ytd_file_missing_line(entry), "warning")
        if not made.bots:
            return
        self._status_log.log(
            tab_surface.generated_line(len(made.bots), made.files_read, chosen),
            "success",
        )
        without_target = sum(1 for bot in made.bots if bot.target_usd is None)
        if without_target:
            self._status_log.log(tab_surface.no_target_line(without_target), "warning")
        self.fleet_changed.emit()

    def _import_live_fleet(self) -> None:
        """Import Live Fleet: ``exchange_choice`` over the exchanges
        ``FleetSource.stored_exchanges`` names, ``SimExchangeChoiceDialog`` when
        it prompts, then ``FleetSource.import_live_fleet`` on the exchange chosen,
        one Trading Gate Activity line and ``fleet_changed``; a file naming no bot and a
        cancelled chooser each write one line and move nothing."""
        options = self._fleet_source.stored_exchanges()
        if not options:
            self._status_log.log(tab_surface.no_stored_bot_line(), "warning")
            return
        choice = exchange_choice(options)
        chosen = choice["chosen"]
        if choice["prompt"]:
            dialog = SimExchangeChoiceDialog(options, self)
            if dialog.exec() != QDialog.Accepted:
                self._status_log.log(tab_surface.IMPORT_CANCELLED_TEXT, "warning")
                return
            chosen = dialog.chosen()
        imported = self._fleet_source.import_live_fleet(chosen)
        self._status_log.log(
            tab_surface.imported_line(len(imported), chosen), "success"
        )
        self.fleet_changed.emit()

    def _read_kept_proposals(self, ended_run: Optional[str] = None) -> None:
        """Hold the set ``read_kept`` reads for Push to Back Test, and show its line."""
        from ...simulator import directed_back_test

        read = directed_back_test.read_kept(ended_run)
        self._kept_proposals = read.kept
        self._status_log.log(read.line, read.level)

    def _push_proposal_pressed(self) -> None:
        """Push to Back Test: ``SimProposalChoiceDialog`` over the kept proposals, then ``push_to_back_test`` on the pick."""
        from ...simulator import directed_back_test
        from .sim_proposal_choice import SimProposalChoiceDialog

        proposals = tuple(getattr(self._kept_proposals, "proposals", ()) or ())
        if not proposals:
            self._status_log.log(directed_back_test.NO_PROPOSAL_TEXT, "warning")
            return
        dialog = SimProposalChoiceDialog(proposals, self)
        if dialog.exec() != QDialog.Accepted:
            self._status_log.log(directed_back_test.PUSH_CANCELLED_TEXT, "warning")
            return
        self.push_to_back_test(dialog.chosen())

    def _push_proposal(self, proposal: Any) -> dict:
        """Start ``proposal``'s Validation Directed Back Test as a ``RunProcess`` after ``inject`` saves it, or write why the push is refused.

        ``FleetSource.held_line`` refuses the push when another sim bot runs the proposal bot's coin on its exchange.
        """
        from ...simulator import back_test_configurations, directed_back_test
        from ...trading.coin_holder import PUSH_TO_BACK_TEST_PATH

        refusal = ""
        configuration = None
        if self._mode != surface.MODE_VALIDATION:
            refusal = directed_back_test.NOT_VALIDATION_TEXT
        elif self.battery_running() or self.run_running():
            refusal = directed_back_test.IN_FLIGHT_TEXT
        else:
            try:
                configuration = directed_back_test.configuration_of(
                    self._kept_proposals, proposal
                )
            except directed_back_test.PushRefused as exc:
                refusal = str(exc)
        if configuration is None:
            line = directed_back_test.PUSH_REFUSED_FORMAT.format(reason=refusal)
            self._status_log.log(line, "warning")
            return {"mode": self._mode, "held": 0, "wires": 0, "refused": line}
        held = self._bot_manager.get_bot(proposal.bot_id)
        line = (
            self._fleet_source.held_line(PUSH_TO_BACK_TEST_PATH, held) if held else ""
        )
        if line:
            self._status_log.log(line, "warning")
            return {"mode": self._mode, "held": 0, "wires": 0, "refused": line}
        self._run = {
            "mode": directed_back_test.RUN_TEXT,
            "exchange_id": "",
            "bot_ids": [proposal.bot_id] if held else [],
            "stopper": "",
            "wires": None,
        }
        self._begin_fills(directed_back_test.RUN_TEXT)
        for bot_id in self._run["bot_ids"]:
            self._bot_manager.start(bot_id)
        self.fleet_changed.emit()
        self._status_log.log(directed_back_test.pushed_line(configuration), "success")
        self._status_log.log(*back_test_configurations.inject(configuration))
        self._run_process = run_process.RunProcess(
            directed_back_test.job_of(
                configuration, tab_surface.STATS_REDRAW_MS / 1000.0
            ),
            run_process.run_handlers(
                self._run,
                self.run_line.emit,
                self.run_trade.emit,
                self.bot_stats.emit,
                self.run_finished.emit,
                lambda text: tab_surface.run_failed_line(
                    directed_back_test.RUN_TEXT, text
                ),
                self.run_votes.emit,
                self.run_copy_fill.emit,
            ),
        )
        self._run_process.start()
        return {
            "mode": self._mode,
            "held": 0,
            "wires": 0,
            "refused": "",
            "configuration": configuration.name,
        }

    def push_to_back_test(self, candidate: Any) -> dict:
        """Hold one sim bot per pushed market under Back Test, register the
        wires between them, and leave Back Test the run mode.

        ``candidate`` is the Market Inspector's ``{"bots", "wires"}`` payload.
        Every market must name a Target Balance ``pushed_target_usd`` admits
        and must be named by a Stone Tablet, and every wire must reach two
        different held bots and name its pair once; any gap refuses the whole
        push through ``push_target_refused_line``, ``push_refused_line`` or
        ``push_wire_refused_line``, holds nothing, registers nothing and leaves
        the run mode as it stands. Answers
        ``{"mode", "held", "wires", "refused"}``.

        A Validation ``Proposal`` goes to ``_push_proposal`` instead.
        """
        from ...simulator.directed_back_test import Proposal
        from ...trading.ata_spm import candidate_venue
        from ...trading.coin_holder import PUSH_TO_SIM_PATH

        if isinstance(candidate, Proposal):
            return self._push_proposal(candidate)
        bots, wires = tab_surface.push_payload(candidate)
        venue = candidate_venue(candidate)
        configs, missing, refused_targets = tab_surface.push_configs(
            bots, self._tablet_source.entries(), venue
        )
        if refused_targets:
            refusal = tab_surface.push_target_refused_line(refused_targets)
            self._status_log.log(refusal, "warning")
            return {"mode": self._mode, "held": 0, "wires": 0, "refused": refusal}
        if missing or not configs:
            refusal = tab_surface.push_refused_line(missing, venue)
            self._status_log.log(refusal, "warning")
            return {"mode": self._mode, "held": 0, "wires": 0, "refused": refusal}
        undeliverable = tab_surface.undeliverable_wires(wires, configs)
        if undeliverable:
            refusal = tab_surface.push_wire_refused_line(undeliverable)
            self._status_log.log(refusal, "warning")
            return {"mode": self._mode, "held": 0, "wires": 0, "refused": refusal}
        held = self._fleet_source.held_lines(
            configs, PUSH_TO_SIM_PATH, surface.MODE_BACK_TEST
        )
        if held:
            refusal = " ".join(held)
            self._status_log.log(refusal, "warning")
            return {"mode": self._mode, "held": 0, "wires": 0, "refused": refusal}
        self.set_mode(surface.MODE_BACK_TEST)
        if self._mode != surface.MODE_BACK_TEST:
            refusal = tab_surface.PUSH_IN_FLIGHT_TEXT
            self._status_log.log(refusal, "warning")
            return {"mode": self._mode, "held": 0, "wires": 0, "refused": refusal}
        manager = self._fleet_source.wire_manager()
        bot_ids: dict[str, str] = {}
        for config in configs:
            bot = self._fleet_source.create(config, PUSH_TO_SIM_PATH)
            asset = str(config.get("target_asset") or "").upper()
            bot_ids[asset] = bot.bot_id
            manager.register_bot(
                bot.bot_id, asset, float(config.get("target_balance") or 0.0)
            )
        registered = tab_surface.register_pushed_wires(manager, wires, bot_ids)
        self._fleet_source.hold_wire_manager(manager)
        self._status_log.log(tab_surface.push_held_line(configs), "success")
        if wires:
            self._status_log.log(tab_surface.push_wired_line(registered), "success")
        self.fleet_changed.emit()
        return {
            "mode": self._mode,
            "held": len(configs),
            "wires": len(registered),
            "refused": "",
        }

    def log_report(self, report: ParityReport) -> None:
        """One Trading Gate Activity line, ``report_line`` over ``report``, through
        ``SimStatusLog.log`` at the ``success`` level ``_import_live_fleet`` uses."""
        self._status_log.log(report_line(report), "success")

    def _run_bots(self, exchange_id: str) -> list[SimBot]:
        """The held bots on ``exchange_id`` a run covers: every bot under Back Test, the scrumming bots otherwise."""
        every = self._mode == surface.MODE_BACK_TEST
        return [
            one
            for one in self._fleet_source.bots()
            if one.exchange_id == exchange_id and (every or one.mode == SCRUMMING_MODE)
        ]

    def _start_run_pressed(self) -> None:
        """Start Run on the way-in row: the in-flight line and nothing started
        while ``battery_running`` or ``run_running``; otherwise the run the
        tab's ``mode`` names over the venue on show, ``_start_run`` for
        Validation and Back Test, ``_run_battery`` under Run Portfolio's
        chooser for Portfolio Battery; each press emits
        ``START_PRESSED_SIGNAL`` with its outcome and the venue's ``_run_bots``
        rows reading ``running`` after it, every run bot under a started
        Validation and the count before the press otherwise, a Back Test row
        moving when its copy bot's first ``CopyStats`` arrives."""
        venue = self._current_venue_id()
        mode = self._mode
        run_bots = self._run_bots(venue)
        running_before = tab_surface.rows_running(run_bots)
        context = {
            "mode": mode,
            "venue": venue,
            "held": len(self._fleet_source.bots()),
            "bots": len(run_bots),
        }
        if self.battery_running():
            self._status_log.log(tab_surface.BATTERY_RUNNING_TEXT, "warning")
            outcome = tab_surface.START_OUTCOME_IN_FLIGHT
        elif self.run_running():
            self._status_log.log(
                tab_surface.run_in_flight_line(
                    self._run.get("mode", ""),
                    len(self._run.get("bot_ids", [])),
                    surface.START_RUN_TEXT,
                ),
                "warning",
            )
            outcome = tab_surface.START_OUTCOME_IN_FLIGHT
        elif mode in tab_surface.RUN_MODES:
            outcome = self._start_run(venue, mode)
        else:
            outcome = self._run_battery(surface.RUN_PORTFOLIO_ACTION)
        expected_running = running_before
        if (
            outcome == tab_surface.START_OUTCOME_STARTED
            and mode == surface.MODE_VALIDATION
        ):
            expected_running = len(run_bots)
        running_after = tab_surface.rows_running(self._run_bots(venue))
        _pin_emit(
            tab_surface.START_PRESSED_SIGNAL,
            actual={"outcome": outcome, "rows_running": running_after},
            expected={"outcome": outcome, "rows_running": expected_running},
            context=context,
        )
        sink = _pin_sink()
        if sink is not None:
            sink.flush()

    def _start_run(self, exchange_id: str, mode: str) -> str:
        """Start ``mode``'s run over the ``_run_bots`` of ``exchange_id`` that ``FleetSource.seated`` keeps, as a ``RunProcess``, Back Test through ``_start_back_test``; answer its start outcome."""
        from ...trading.coin_holder import START_RUN_PATH

        if mode == surface.MODE_BACK_TEST:
            return self._start_back_test(exchange_id)
        bots = self._fleet_source.seated(self._run_bots(exchange_id), START_RUN_PATH)
        if not bots:
            self._status_log.log(
                tab_surface.run_no_bot_line(mode, exchange_id), "warning"
            )
            return tab_surface.START_OUTCOME_NO_BOT
        self._run = {
            "mode": mode,
            "exchange_id": exchange_id,
            "bot_ids": [one.bot_id for one in bots],
            "stopper": "",
            "wires": None,
        }
        self._begin_fills(mode)
        for one in bots:
            self._bot_manager.start(one.bot_id)
        self.fleet_changed.emit()
        source = YtdTradeSource()
        state = source.root_state()
        if state != ROOT_READY:
            self._status_log.log(
                tab_surface.ytd_root_line(state, source.root()), "warning"
            )
        self._status_log.log(
            tab_surface.run_started_line(
                mode, exchange_id, len(bots), back_test.run_budget_usd(bots), None
            ),
            "success",
        )
        self._run_process = run_process.RunProcess(
            run_process.RunJob(
                runner=run_process.VALIDATION_RUNNER,
                run=mode,
                tablet_root=str(self._tablet_source.root()),
                bots=tuple(bots),
                exchange_id=exchange_id,
                funding=surface.funding_for(mode),
                stats_every_s=tab_surface.STATS_REDRAW_MS / 1000.0,
                records=tuple(
                    self._fleet_source.record_for(one.bot_id) for one in bots
                ),
            ),
            self._run_handlers(mode),
        )
        self._run_process.start()
        return tab_surface.START_OUTCOME_STARTED

    def _run_handlers(self, mode: str) -> Any:
        """``run_process.run_handlers`` of ``_run`` for a ``mode`` run, wired to this tab's signals."""
        return run_process.run_handlers(
            self._run,
            self.run_line.emit,
            self.run_trade.emit,
            self.bot_stats.emit,
            self.run_finished.emit,
            lambda text: tab_surface.run_failed_line(mode, text),
            self.run_votes.emit,
            self.run_copy_fill.emit,
            candles=self.run_candles.emit,
        )

    def _start_back_test(self, exchange_id: str) -> str:
        """Start Run under Back Test: ``ask_price_paths`` over the bots on ``exchange_id`` and the saved setups, then ``run_job`` of the one or two setups ``run_setups`` keeps."""
        from ...simulator import back_test_configurations as saved
        from ...simulator import user_back_test
        from . import sim_price_paths_choice

        mode = surface.MODE_BACK_TEST
        bots = self._run_bots(exchange_id)
        held = saved.read_configurations()
        if held.fault:
            self._status_log.log(held.fault, "warning")
        if not bots and not held.configurations:
            self._status_log.log(
                tab_surface.run_no_bot_line(mode, exchange_id), "warning"
            )
            return tab_surface.START_OUTCOME_NO_BOT
        entries = self._tablet_source.entries()
        pick = sim_price_paths_choice.ask_price_paths(
            self,
            user_back_test.tape_cost(bots, entries).candles if bots else None,
            held.configurations,
            lambda setup: user_back_test.tape_cost(
                saved.setup_bots(setup), entries
            ).candles,
        )
        if pick is None:
            self._status_log.log(sim_price_paths_choice.CANCELLED_TEXT, "warning")
            return tab_surface.START_OUTCOME_CANCELLED
        setups = saved.run_setups(
            pick,
            lambda: saved.fleet_setup(
                self._fleet_source, bots, exchange_id, pick.setting
            ),
            self._fleet_source.note_held,
        )
        if not setups:
            self._status_log.log(
                tab_surface.run_no_bot_line(mode, exchange_id), "warning"
            )
            return tab_surface.START_OUTCOME_NO_BOT
        setup, second = setups
        run_bots = saved.setup_bots(setup)
        self._run = {
            "mode": mode,
            "exchange_id": setup.exchange_id,
            "bot_ids": [one.bot_id for one in run_bots],
            "stopper": "",
            "wires": run_process.WireRows(setup.wires, setup.ledgers),
            "configuration": setup.name,
        }
        self._begin_fills(mode)
        self._status_log.log(
            tab_surface.run_started_line(
                mode,
                setup.exchange_id,
                len(run_bots),
                back_test.run_budget_usd(run_bots),
                user_back_test.tape_cost(run_bots, entries),
            ),
            "success",
        )
        if second is not None:
            self._status_log.log(saved.side_by_side_line(setup, second), "info")
        self._run_process = run_process.RunProcess(
            saved.run_job(
                setup,
                self._tablet_source.root(),
                surface.funding_for(mode),
                tab_surface.STATS_REDRAW_MS / 1000.0,
                second,
            ),
            self._run_handlers(mode),
        )
        self._run_process.start()
        return tab_surface.START_OUTCOME_STARTED

    def _save_configuration_pressed(self) -> None:
        """Save Back Test Configuration: the in-flight line while a run goes, else ``ask_save`` and ``save_configuration`` of the bots on show."""
        from ...simulator import back_test_configurations as saved
        from ...simulator import user_back_test
        from . import sim_price_paths_choice

        if self.battery_running():
            self._status_log.log(tab_surface.BATTERY_RUNNING_TEXT, "warning")
            return
        if self.run_running():
            self._status_log.log(
                tab_surface.run_in_flight_line(
                    self._run.get("mode", ""),
                    len(self._run.get("bot_ids", [])),
                    saved.SAVE_TEXT,
                ),
                "warning",
            )
            return
        venue = self._current_venue_id()
        bots = self._run_bots(venue)
        if not bots:
            self._status_log.log(saved.NO_BOT_FORMAT.format(exchange=venue), "warning")
            return
        held = saved.read_configurations()
        if held.fault:
            self._status_log.log(held.fault, "warning")
            return
        candles = user_back_test.tape_cost(bots, self._tablet_source.entries()).candles
        pick = sim_price_paths_choice.ask_save(
            self, candles, [one.name for one in held.configurations]
        )
        if pick is None:
            self._status_log.log(saved.SAVE_CANCELLED_TEXT, "warning")
            return
        name, paths = pick
        self._status_log.log(
            *saved.save_configuration(
                saved.fleet_setup(self._fleet_source, bots, venue, paths, name)
            )
        )

    def _stop_run(self, bot_id: str) -> None:
        """Stop on ``bot_id``, a row of the run in flight: Live's stopping
        line, the run's stopping line, and ``RunProcess.stop`` on its process."""
        self._status_log.log(f"Stopping bot {bot_id}...", "info")
        self._run["stopper"] = bot_id
        self._status_log.log(
            tab_surface.run_stopping_line(self._run.get("mode", ""), bot_id), "warning"
        )
        if self._run_process is not None:
            self._run_process.stop()

    def _take_run(self, outcome) -> None:
        """Move every run bot to ``stopped`` through ``SimBotManager.stop`` and
        fire ``fleet_changed``; write Live's stopped line for the bot Stop was
        pressed on, the finished run's ``lines`` and its report line through
        ``log_report`` on the GUI thread.

        ``_hold_run_wires`` writes the run's wire rows and ledgers back to the
        sim fleet file first, so what a wire carried is on disk whether the pass
        finished or raised."""
        self._feed_ended = True
        for bot_id in self._run.get("bot_ids", []):
            try:
                self._bot_manager.stop(bot_id)
            except KeyError:
                continue
        self._hold_run_wires()
        self.fleet_changed.emit()
        stopper = self._run.get("stopper")
        if stopper:
            self._status_log.log(f"Bot {stopper} stopped.", "info")
            self._notify(f"Bot {stopper} STOPPED", "info")
            get_sound_engine().play_state_change()
        if outcome is None:
            self._refresh_replay(follow_run=True)
            return
        from ...simulator.validation import ValidationRun

        for line in outcome.lines:
            self._status_log.log(line, "info")
        if isinstance(outcome, ValidationRun):
            self._read_kept_proposals(outcome.run_id)
        if outcome.report is not None:
            self.log_report(outcome.report)
        self._refresh_replay(follow_run=True)

    def _hold_run_wires(self) -> dict:
        """Take the finished run's ``WireRows`` onto the fleet through
        ``wire_manager_of`` and ``hold_wire_manager`` and ``save`` it, so a
        simulated wire and what it carried survive the next launch; answers the
        row counts held.

        A Validation run, and a run of a saved Back Test Configuration, hold no
        rows, so nothing is written."""
        rows = self._run.get("wires")
        if rows is None or self._run.get("configuration"):
            return {"wires": 0, "ledgers": 0}
        held = self._fleet_source.hold_wire_manager(tab_surface.wire_manager_of(rows))
        self._fleet_source.save()
        return held

    def _begin_fills(self, mode: str) -> None:
        """Empty ``_fills``, ``_run_votes``, ``_run_clocks`` and ``_run_candles`` and drop ``_battery_outcome`` as a ``mode`` run starts."""
        self._fills = []
        self._battery_outcome = None
        self._run_votes = {}
        self._run_clocks = {}
        self._run_candles = {}
        self._ytd_cache = {}
        self._feed_mode = str(mode)
        self._feed_ended = False

    def log_trade(self, trade: SimTrade) -> None:
        """One Trading Gate Activity line per ``SimTrade``: ``trade_line`` under
        ``trade_stamp`` through ``SimStatusLog.log_at`` at ``TRADE_LINE_LEVEL``,
        and the trade appended to ``_fills`` for the replay layer's marks."""
        self._fills.append(trade)
        self._status_log.log_at(
            tab_surface.trade_stamp(trade),
            tab_surface.trade_line(trade),
            tab_surface.TRADE_LINE_LEVEL,
        )
        self._arm_replay_redraw()

    def _take_copy_fill(self, fill: Any) -> None:
        """Log one ``CopyFill`` through ``log_trade`` as ``copy_trade`` makes it a ``SimTrade``."""
        self.log_trade(tab_surface.copy_trade(fill))

    def _take_run_votes(self, votes: Any) -> None:
        """Hold ``votes`` and its clock by bot, draw them when the panel shows that bot, and arm the replay redraw."""
        bot_id = str(votes.bot_id)
        self._run_votes[bot_id] = votes
        self._run_clocks[bot_id] = int(votes.at_ms)
        if bot_id == str(self._indicator_panel.selected_bot_id or ""):
            self._feed_votes(bot_id)
        self._arm_replay_redraw()

    def _take_run_candles(self, candles: Any) -> None:
        """Hold ``candles`` after its market's held run candles through ``held_candles``, and arm the replay redraw."""
        from ...simulator.run_feed import candles_key, held_candles

        key = candles_key(candles.exchange_id, candles.asset)
        self._run_candles[key] = held_candles(self._run_candles.get(key, ()), candles)
        self._arm_replay_redraw()

    def _arm_replay_redraw(self) -> None:
        """Start ``_replay_redraw_timer`` while the replay layer shows and the timer is idle."""
        if self._layer != surface.LAYER_PLAYBACK:
            return
        if not self._replay_redraw_timer.isActive():
            self._replay_redraw_timer.start()

    def _ytd_trades(self, bot_id: str) -> list:
        """``bot_id``'s History orders through ``ytd_trades``, read once until the next run starts."""
        if bot_id and bot_id not in self._ytd_cache:
            self._ytd_cache[bot_id] = tab_surface.ytd_trades(self._fleet_source, bot_id)
        return list(self._ytd_cache.get(bot_id, []))

    def _in_run(self, bot_id: str) -> bool:
        """True while ``bot_id`` belongs to a run in flight that has not ended."""
        if self._feed_ended:
            return False
        if self.battery_running():
            return self._fleet_source.bot_for(bot_id) is not None
        return self.run_running() and bot_id in self._run.get("bot_ids", [])

    def _take_bot_stats(self, snapshot: Any) -> None:
        """Write one ``BotStatsSnapshot`` of a walk, or one ``CopyStats`` of a
        copy bot, into the held record through
        ``FleetSource.write_stats`` on the GUI thread; a ``running`` mark
        moves the bot through ``SimBotManager.start`` with Live's
        ``✓ Bot <id> RUNNING.`` line and redraws the rows at once, a
        ``stopped`` mark moves it through ``SimBotManager.stop`` with the
        walk's ended line, and every other snapshot arms
        ``_stats_redraw_timer`` so the rows redraw once per
        ``STATS_REDRAW_MS``. A snapshot for a record no longer held is
        dropped. Its ``zone_count`` and ``zone_state`` are held in
        ``_zone_counts`` and ``_zone_states``."""
        bot_id = str(getattr(snapshot, "bot_id", ""))
        self._zone_counts[bot_id] = getattr(snapshot, "zone_count", None)
        state = getattr(snapshot, "zone_state", None)
        if state is not None:
            self._zone_states[bot_id] = state
        try:
            self._fleet_source.write_stats(
                bot_id,
                snapshot.stats,
                snapshot.scrumming_state,
                extractor_state=getattr(snapshot, "extractor_state", None),
            )
            if snapshot.state == back_test.RUNNING_STATE:
                self._bot_manager.start(bot_id)
                self._status_log.log(f"✓ Bot {bot_id} RUNNING.", "success")
                self._status_log.log(tab_surface.walk_started_line(snapshot), "info")
                self._redraw_stats()
                return
            if snapshot.state == back_test.STOPPED_STATE:
                self._bot_manager.stop(bot_id)
                self._status_log.log(tab_surface.walk_ended_line(snapshot), "info")
                self._redraw_stats()
                return
        except KeyError:
            logger.debug("stats for %s dropped: no record held", bot_id)
            return
        self._stats_dirty = True
        if not self._stats_redraw_timer.isActive():
            self._stats_redraw_timer.start()

    def _redraw_stats(self) -> None:
        """Redraw the rows through ``refresh_bots`` and the Timing row through ``_show_timing``, clearing ``_stats_dirty``."""
        self._stats_dirty = False
        self._stats_redraw_timer.stop()
        self.refresh_bots()
        self._show_timing(self._indicator_panel.selected_bot_id)

    def show_header_anchors(self, anchors: dict) -> None:
        """Hand ``anchors``, the TA-IVP header's anchors in window pixels, to ``_indicator_panel``."""
        self._indicator_panel.show_header_anchors(anchors)

    def _build(self) -> None:
        from ..main_tabs.trading_tab_surface import CONTAINER_MARGINS_PX

        trading_layout = QVBoxLayout(self)
        trading_layout.setContentsMargins(*CONTAINER_MARGINS_PX)
        trading_layout.setSpacing(2)

        # Full-height splitter: exchange tabs + indicators on top, logs on bottom
        main_splitter = QSplitter(Qt.Vertical)
        main_splitter.setHandleWidth(5)
        main_splitter.setChildrenCollapsible(False)

        # Top section: exchange tabs + indicator panel side by side
        top_splitter = QSplitter(Qt.Horizontal)
        top_splitter.setHandleWidth(5)
        top_splitter.setChildrenCollapsible(False)

        # ── Equity exchange IDs (routes to Stock layer) ────────────
        self._equity_exchange_ids = acs.EQUITY_VENUES

        # ── QStackedWidget: one page per layered class, as Live's ──
        self._trading_stack = QStackedWidget()
        self._way_in_buttons: dict[str, QPushButton] = {}
        self._card_way_in_buttons: dict[str, QPushButton] = {}
        self._way_in_slots: list[WayInSlot] = []

        def _make_layer(label_text: str, accent: str) -> tuple:
            """Build one trading layer — returns (page_widget, tab_widget,
            exchange_tabs_dict, placeholder_widget)."""
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(0, 0, 0, 0)

            tab_w = QTabWidget()
            # The way-in row above the tab bar holds Clear Fleet, the run
            # mode's two way-ins and Start Run, drawn by _draw_way_ins; the
            # tab corner holds nothing.
            way_in_row_widget = QWidget()
            way_in_row = QHBoxLayout(way_in_row_widget)
            way_in_row.setContentsMargins(*tab_surface.WAY_IN_ROW_LAYOUT["margins_px"])
            way_in_row.setSpacing(tab_surface.WAY_IN_ROW_LAYOUT["spacing_px"])
            way_in_row.addStretch(1)
            way_in_row_widget.setVisible(False)
            page_layout.addWidget(way_in_row_widget)

            # Empty state placeholder
            placeholder = QWidget()
            ph_outer = QVBoxLayout(placeholder)
            ph_outer.setAlignment(Qt.AlignCenter)
            ph_card = QFrame()
            ph_card.setMinimumSize(280, 140)
            ph_card.setStyleSheet(
                f"QFrame {{ background: rgba(0,255,204,8); "
                f"border: 1px solid {rgba(accent, PLACEHOLDER_CARD_BORDER_ALPHA)}; "
                f"border-radius: 6px; }}"
            )
            ph_layout = QVBoxLayout(ph_card)
            ph_layout.setAlignment(Qt.AlignCenter)
            ph_layout.setSpacing(12)
            ph_title = QLabel(placeholder_title_text(label_text))
            ph_title.setStyleSheet(f"color: {ds.TEXT_INACTIVE}; border: none;")
            ph_title.setAlignment(Qt.AlignCenter)
            ph_layout.addWidget(ph_title)
            # The card's mode row, under the title: the venue header's three
            # mode buttons, so a mode whose fleet is empty can be left.
            mode_row_widget = QWidget()
            mode_row = QHBoxLayout(mode_row_widget)
            mode_row.setContentsMargins(*tab_surface.WAY_IN_ROW_LAYOUT["margins_px"])
            mode_row.setSpacing(tab_surface.WAY_IN_ROW_LAYOUT["spacing_px"])
            card_modes: dict[str, QPushButton] = {}
            for entry in tab_surface.placeholder_mode_buttons(self._mode):
                mode_btn = QPushButton(entry["text"])
                mode_btn.setAccessibleName(entry["accessible_name"])
                set_description(mode_btn, entry["tooltip"])
                mode_btn.setFocusPolicy(Qt.NoFocus)
                mode_btn.setStyleSheet(entry["style_sheet"])
                mode_btn.clicked.connect(
                    lambda _checked=False, key=entry["key"]: self.set_mode(key)
                )
                mode_row.addWidget(mode_btn)
                card_modes[entry["key"]] = mode_btn
            ph_layout.addWidget(mode_row_widget, alignment=Qt.AlignCenter)
            # The card's button position, between the mode row and the hint,
            # holds the run mode's two way-ins, drawn by _draw_way_ins.
            ph_hint = QLabel(placeholder_hint_text(label_text, self._mode))
            ph_hint.setStyleSheet(
                f"color: {ds.TEXT_PLACEHOLDER}; font-size: 10px; border: none;"
            )
            ph_hint.setAlignment(Qt.AlignCenter)
            self._way_in_slots.append(
                WayInSlot(
                    way_in_row,
                    way_in_row_widget,
                    ph_layout,
                    accent,
                    card_modes,
                    ph_hint,
                    label_text,
                )
            )
            ph_layout.addWidget(ph_hint)
            ph_outer.addWidget(ph_card, alignment=Qt.AlignCenter)
            set_description(
                tab_w,
                tab_surface.PLACEHOLDER_TAB_TOOLTIP,
                tab_w.addTab(placeholder, "Get Started"),
            )

            page_layout.addWidget(tab_w)
            return page, tab_w, {}, placeholder

        # One layer per declared class, in the order layer_page numbers.
        self._class_layers: dict = {}
        for layered in acs.layered_classes():
            page, bar, store, card = _make_layer(
                acs.display_name(layered), acs.accent(layered)
            )
            self._class_layers[layered] = {
                "page": page,
                "tabs": bar,
                "exchange_tabs": store,
                "placeholder": card,
            }
            self._trading_stack.addWidget(page)

        self._crypto_tab_widget = self._class_layers["crypto"]["tabs"]
        self._crypto_placeholder = self._class_layers["crypto"]["placeholder"]
        self._stock_tab_widget = self._class_layers["stocks"]["tabs"]
        self._stock_placeholder = self._class_layers["stocks"]["placeholder"]

        self._crypto_exchange_tabs: dict = self._class_layers["crypto"]["exchange_tabs"]
        self._stock_exchange_tabs: dict = self._class_layers["stocks"]["exchange_tabs"]

        self._trading_stack.setCurrentIndex(acs.layer_page("crypto"))

        # Legacy alias: points to whichever layer is active
        self._tab_widget = self._crypto_tab_widget
        self._exchange_tabs = self._crypto_exchange_tabs
        self._empty_placeholder = self._crypto_placeholder

        top_splitter.addWidget(self._trading_stack)

        # Right panel: the forked voting panel, with the replay layer behind it
        self._indicator_panel = SimIndicatorVotingPanel()
        self._chart = None  # No chart in trading tab
        self._layer_buttons = LayerButtons()
        self._layer_buttons.layer_pressed.connect(self.show_layer)
        # The rect the last layer press read, in the layer stack's coordinates.
        self._last_flip_rect: Optional[dict] = None
        # At the header's left edge, before the title: the same seat the
        # replay layer's header gives it, so the way back is where the way in was.
        self._indicator_panel.title_part().insertWidget(
            FLIP_SEAT_INDEX, self._layer_buttons
        )
        self._layer_stack = QStackedWidget()
        self._layer_stack.addWidget(self._indicator_panel)
        self._layer_stack.addWidget(self._build_chart_pane())
        top_splitter.addWidget(self._layer_stack)

        top_splitter.setSizes(list(TOP_SPLITTER_SIZES_PX))

        main_splitter.addWidget(top_splitter)

        # Bottom section: spool + two symmetrical log panels
        bottom_splitter = QSplitter(Qt.Vertical)
        bottom_splitter.setHandleWidth(5)
        bottom_splitter.setChildrenCollapsible(False)

        # Two symmetrical log panels side by side
        log_splitter = QSplitter(Qt.Horizontal)
        log_splitter.setHandleWidth(5)
        log_splitter.setChildrenCollapsible(False)

        activity_widget = QWidget()
        activity_layout = QVBoxLayout(activity_widget)
        activity_layout.setContentsMargins(2, 2, 2, 2)
        activity_layout.setSpacing(2)
        # The pause toggle freezes the spool so the operator can read errors.
        activity_header_row = QHBoxLayout()
        activity_label = QLabel(ACTIVITY_LABEL_TEXT)
        activity_label.setStyleSheet(f"color: {ds.PRIMARY}; font-weight: bold;")
        activity_header_row.addWidget(activity_label)
        activity_header_row.addStretch()
        self._activity_pause_btn = QPushButton("⏸  Pause Console")
        self._activity_pause_btn.setStyleSheet(
            f"QPushButton{{background:{ds.MAIN_TOGGLE_SURFACE};color:{ds.WARNING};"
            f"border:1px solid {ds.WARNING};border-radius:3px;"
            "padding:3px 10px;font-size:11px;}"
            f"QPushButton:hover{{background:{ds.MAIN_TOGGLE_HOVER};}}"
            f"QPushButton:checked{{background:{ds.MAIN_TOGGLE_CHECKED};color:{ds.ERROR};"
            f"border:1px solid {ds.ERROR};}}"
        )
        self._activity_pause_btn.setCheckable(True)
        set_description(
            self._activity_pause_btn, TRADING_TAB_DESCRIPTIONS["activity_pause_btn"]
        )

        def _on_activity_pause_toggled(checked: bool):
            if checked:
                self._status_log.pause()
                self._activity_pause_btn.setText("▶  Resume Console")
            else:
                self._status_log.resume()
                self._activity_pause_btn.setText("⏸  Pause Console")

        self._activity_pause_btn.toggled.connect(_on_activity_pause_toggled)
        activity_header_row.addWidget(self._activity_pause_btn)
        activity_layout.addLayout(activity_header_row)
        self._status_log = SimStatusLog()
        self._status_log.setMaximumHeight(16777215)  # Remove height limit
        activity_layout.addWidget(self._status_log)
        log_splitter.addWidget(activity_widget)

        # Polls SimStatusLog.health_stats() every 60s on the GUI thread.
        self._activity_log_watchdog_state = WatchdogState()
        self._activity_log_watchdog_timer = QTimer(self)
        self._activity_log_watchdog_timer.timeout.connect(self._activity_log_watchdog)
        self._activity_log_watchdog_timer.start(WATCHDOG_INTERVAL_MS)

        api_widget = QWidget()
        api_layout = QVBoxLayout(api_widget)
        api_layout.setContentsMargins(2, 2, 2, 2)
        api_layout.setSpacing(2)
        api_header_row = QHBoxLayout()
        api_label = QLabel("API Interaction Log")
        api_label.setStyleSheet(f"color: {ds.PRIMARY}; font-weight: bold;")
        api_header_row.addWidget(api_label)
        api_header_row.addStretch()
        self._api_pause_btn = QPushButton("⏸  Pause API Log")
        self._api_pause_btn.setStyleSheet(
            f"QPushButton{{background:{ds.MAIN_TOGGLE_SURFACE};color:{ds.WARNING};"
            f"border:1px solid {ds.WARNING};border-radius:3px;"
            "padding:3px 10px;font-size:11px;}"
            f"QPushButton:hover{{background:{ds.MAIN_TOGGLE_HOVER};}}"
        )
        self._api_pause_btn.setCheckable(True)
        set_description(self._api_pause_btn, TRADING_TAB_DESCRIPTIONS["api_pause_btn"])
        # _on_api_event reads this flag; QPlainTextEdit has no SimStatusLog subclass.
        self._api_log_paused: bool = False
        self._api_log_pause_buffer: list[str] = []
        self._api_log_pause_buffer_cap: int = 2000

        def _on_api_pause_toggled(checked: bool):
            self._api_log_paused = checked
            if checked:
                self._api_pause_btn.setText("▶  Resume API Log")
            else:
                # Flush the buffer
                buf = list(self._api_log_pause_buffer)
                self._api_log_pause_buffer.clear()
                for line in buf:
                    self._api_log_view.appendPlainText(line)
                if buf:
                    self._api_log_view.appendPlainText(
                        f"--- (resumed; {len(buf)} buffered line(s) above) ---"
                    )
                self._api_pause_btn.setText("⏸  Pause API Log")

        self._api_pause_btn.toggled.connect(_on_api_pause_toggled)
        api_header_row.addWidget(self._api_pause_btn)
        api_layout.addLayout(api_header_row)
        self._api_log_view = QPlainTextEdit()
        self._api_log_view.setReadOnly(True)
        self._api_log_view.setPlaceholderText(
            "API calls, responses, timing, data usage..."
        )
        set_description(self._api_log_view, TRADING_TAB_DESCRIPTIONS["api_log_view"])
        self._api_log_view.setLineWrapMode(
            QPlainTextEdit.WidgetWidth
            if API_LOG_VIEW["wrap"]
            else QPlainTextEdit.NoWrap
        )
        self._api_log_view.setMaximumBlockCount(2000)
        api_layout.addWidget(self._api_log_view)
        log_splitter.addWidget(api_widget)

        # Equal sizes for symmetry
        log_splitter.setSizes(list(LOG_SPLITTER_SIZES_PX))
        bottom_splitter.addWidget(log_splitter)

        bottom_splitter.setSizes(list(BOTTOM_SPLITTER_SIZES_PX))
        main_splitter.addWidget(bottom_splitter)

        main_splitter.setSizes(list(MAIN_SPLITTER_SIZES_PX))
        trading_layout.addWidget(main_splitter)

    def _build_chart_pane(self) -> QWidget:
        """The replay layer: a header row for the layer buttons, the ``Tablet:``
        chooser and the retrieval button, over ``LineView`` and the scrolled
        ``ReplayChart`` in one splitter."""
        pane = QWidget()
        column = QVBoxLayout(pane)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(2)
        # The panel header's own margins and spacing, read off it, so the flip
        # button keeps its corner when it moves here.
        panel_header = self._indicator_panel.header_row()
        self._chart_header = QHBoxLayout()
        self._chart_header.setContentsMargins(panel_header.contentsMargins())
        self._chart_header.setSpacing(panel_header.spacing())
        self._chart_header.addStretch()
        self._tablet_label = QLabel(surface.TABLET_LABEL_TEXT)
        self._tablet_label.setObjectName(TABLET_LABEL_NAME)
        self._tablet_label.setAccessibleName(TABLET_LABEL_NAME)
        self._chart_header.addWidget(self._tablet_label)
        self._tablet_chooser = QComboBox()
        self._tablet_chooser.setObjectName(TABLET_CHOOSER_NAME)
        self._tablet_chooser.setAccessibleName(TABLET_CHOOSER_NAME)
        set_description(self._tablet_chooser, surface.TABLET_CHOOSER_TOOLTIP)
        self._tablet_chooser.setFixedWidth(TABLET_CHOOSER_WIDTH_PX)
        self._tablet_chooser.currentIndexChanged.connect(self._on_tablet_chosen)
        self._chart_header.addWidget(self._tablet_chooser)
        self._retrieve_button = QPushButton(surface.RETRIEVE_TABLET_TEXT)
        self._retrieve_button.setObjectName(RETRIEVE_BUTTON_NAME)
        self._retrieve_button.setAccessibleName(RETRIEVE_BUTTON_NAME)
        set_description(
            self._retrieve_button,
            surface.retrieve_tooltip(surface.RETRIEVE_TABLET_TEXT),
        )
        self._retrieve_button.clicked.connect(self._retrieve_tablet)
        self._chart_header.addWidget(self._retrieve_button)
        column.addLayout(self._chart_header)
        # The header's second line: the run's figures, wrapping at the floor.
        # The first line's fixed-width chooser leaves it 180 px at 1400.
        self._replay_figures = QLabel(surface.NO_RUN_TEXT)
        self._replay_figures.setObjectName(REPLAY_FIGURES_NAME)
        self._replay_figures.setAccessibleName(REPLAY_FIGURES_NAME)
        self._replay_figures.setWordWrap(True)
        self._replay_figures.setContentsMargins(panel_header.contentsMargins())
        column.addWidget(self._replay_figures)
        self._replay_refusal = QLabel("")
        self._replay_refusal.setObjectName(tab_surface.REPLAY_REFUSAL_NAME)
        self._replay_refusal.setAccessibleName(tab_surface.REPLAY_REFUSAL_NAME)
        self._replay_refusal.setWordWrap(True)
        self._replay_refusal.setContentsMargins(panel_header.contentsMargins())
        self._replay_refusal.setStyleSheet(f"color: {ds.TEXT_EMPTY_STATE};")
        self._replay_refusal.hide()
        column.addWidget(self._replay_refusal)
        self._layer_splitter = QSplitter(Qt.Vertical)
        self._layer_splitter.setHandleWidth(surface.HANDLE_WIDTH_PX)
        self._layer_splitter.setChildrenCollapsible(False)
        self._vwap_view = LineView()
        self._playback_view = ReplayChart()
        self._replay_scroll = QScrollArea()
        self._replay_scroll.setObjectName(REPLAY_SCROLL_NAME)
        self._replay_scroll.setAccessibleName(REPLAY_SCROLL_NAME)
        self._replay_scroll.setWidgetResizable(True)
        self._replay_scroll.setFrameShape(QFrame.NoFrame)
        self._replay_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._replay_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._replay_scroll.setWidget(self._playback_view)
        self._layer_splitter.addWidget(self._vwap_view)
        self._layer_splitter.addWidget(self._replay_scroll)
        self._layer_splitter.setSizes(surface.LAYER_SPLITTER_SIZES)
        column.addWidget(self._layer_splitter, 1)
        column.addLayout(self._cycle_map_row(panel_header.contentsMargins()))
        return pane

    def _cycle_map_row(self, margins: Any) -> QHBoxLayout:
        """The row under the Replay chart holding the Cycle Map box, as the Charts tab's row holds its own."""
        from PySide6.QtWidgets import QCheckBox

        from .sim_replay_chart import CYCLE_MAP, CYCLE_MAP_BOX_NAME, cycle_map_style

        self._cycle_map_on = CYCLE_MAP.starts_on
        self._cycle_map_box = QCheckBox(CYCLE_MAP.label)
        self._cycle_map_box.setObjectName(CYCLE_MAP_BOX_NAME)
        self._cycle_map_box.setAccessibleName(CYCLE_MAP_BOX_NAME)
        set_description(self._cycle_map_box, CYCLE_MAP.tooltip)
        self._cycle_map_box.setStyleSheet(cycle_map_style(self._playback_view))
        self._cycle_map_box.setChecked(self._cycle_map_on)
        self._cycle_map_box.toggled.connect(self._on_cycle_map_toggled)
        row = QHBoxLayout()
        row.setContentsMargins(margins)
        row.addWidget(self._cycle_map_box)
        row.addStretch()
        return row

    def _is_equity_exchange(self, exchange_id: str) -> bool:
        """Return True if this exchange ID belongs to the stock/equity layer."""
        return exchange_id.lower() in self._equity_exchange_ids

    def add_exchange_tab(self, exchange_id: str, display_name: str) -> None:
        """Add exchange tab to the correct layer (crypto or stock), and to none for
        a venue ``exchange_layers`` answers no layer for."""
        if not exchange_layers(exchange_id):
            return
        is_equity = self._is_equity_exchange(exchange_id)

        if is_equity:
            target_tabs = self._stock_exchange_tabs
            target_widget = self._stock_tab_widget
            target_ph_attr = "_stock_placeholder"
        else:
            target_tabs = self._crypto_exchange_tabs
            target_widget = self._crypto_tab_widget
            target_ph_attr = "_crypto_placeholder"

        if exchange_id in target_tabs:
            return

        ph = getattr(self, target_ph_attr, None)
        if ph is not None:
            idx = target_widget.indexOf(ph)
            if idx >= 0:
                target_widget.removeTab(idx)

        tab = SimExchangeTab(
            exchange_id,
            display_name,
            on_new_bot=self._create_bot,
            on_bot_clicked=self._on_bot_detail,
            on_bot_cmd=self._on_bot_command,
            on_bot_fire=self._on_bot_fire,
            status_log=self._status_log,
            on_mode=self.set_mode,
            mode=self._mode,
            on_bot_selected=self._on_bot_row_selected,
        )
        set_description(
            target_widget,
            venue_tab_tooltip(display_name),
            target_widget.addTab(tab, display_name),
        )
        target_tabs[exchange_id] = tab

        if target_tabs is self._exchange_tabs:
            self._exchange_tabs[exchange_id] = tab

    def _drop_unlisted_exchange_tabs(self, listed: list) -> int:
        """Take off every venue sub-tab whose id is not in ``listed``.

        The layer's Get Started page is added back once its bar empties.
        """
        kept = set(listed)
        dropped = 0
        layers = (
            (
                self._crypto_exchange_tabs,
                self._crypto_tab_widget,
                "_crypto_placeholder",
            ),
            (
                self._stock_exchange_tabs,
                self._stock_tab_widget,
                "_stock_placeholder",
            ),
        )
        for store, bar, ph_attr in layers:
            for eid in [one for one in store if one not in kept]:
                tab = store.pop(eid)
                self._exchange_tabs.pop(eid, None)
                at = bar.indexOf(tab)
                if at >= 0:
                    bar.removeTab(at)
                tab.setParent(None)
                tab.deleteLater()
                dropped += 1
            ph = getattr(self, ph_attr, None)
            if ph is not None and not store and bar.indexOf(ph) < 0:
                set_description(
                    bar,
                    tab_surface.PLACEHOLDER_TAB_TOOLTIP,
                    bar.addTab(ph, PLACEHOLDER_TAB_TITLE),
                )
        return dropped

    def _sync_exchange_tabs(self) -> None:
        """Seat a sub-tab for each exchange the fleet names and drop the rest.

        The caption is ``exchange_display_name`` over the id, as Live captions
        an exchange saved with no name.
        """
        wanted = [str(eid) for eid in self._fleet_source.exchanges() if eid]
        for eid in wanted:
            self.add_exchange_tab(eid, exchange_display_name({"exchange_id": eid}))
        self._drop_unlisted_exchange_tabs(wanted)
        self.refresh_bots()
        self.refresh_votes()
        self._refresh_replay()
        self._draw_way_ins()

    def refresh_bots(self) -> int:
        """Hand every seated venue its rows from ``FleetSource.statuses``, each
        with its ``_zone_counts`` entry through ``with_counts``.

        Answers how many rows were handed out. A venue whose list is empty
        hides its tables, as Live's does.
        """
        from ...trading.zone_phase import with_counts

        handed = 0
        for store in (self._crypto_exchange_tabs, self._stock_exchange_tabs):
            for eid, tab in list(store.items()):
                statuses = class_filter_surface.bots_of_class(
                    self._fleet_source.statuses(eid), self._asset_class
                )
                tab.update_bots(with_counts(statuses, self._zone_counts))
                handed += len(statuses)
        return handed

    def set_asset_class(self, name) -> tuple:
        """Hold ``name`` as the class this tab shows and show that class's layer.

        Answers the rows ``refresh_bots`` kept for ``name`` and the rows
        ``FleetSource.statuses`` holds in all.
        """
        self._asset_class = class_filter_surface.normalise(name)
        self._show_class_layer(self._asset_class)
        return (self.refresh_bots(), len(self._fleet_source.statuses()))

    def _show_class_layer(self, key: str) -> int:
        """Put ``_trading_stack`` on the page ``layer_page`` gives ``key``.

        Answers the page index on show, or -1 while ``_trading_stack`` is unbuilt.
        """
        stack = getattr(self, "_trading_stack", None)
        if stack is None:
            return -1
        stack.setCurrentIndex(acs.layer_page(key))
        return stack.currentIndex()

    def refresh_votes(self) -> dict:
        """Hand the panel the fleet's statuses, the fleet's own rate snapshot
        and the selected bot's reading, as the window's tick feeds Live's."""
        statuses = self._fleet_source.statuses()
        panel = self._indicator_panel
        held = panel.blockSignals(True)
        try:
            panel.update_bot_list(statuses)
        finally:
            panel.blockSignals(held)
        panel.update_currency_rates(tab_surface.rate_snapshot(statuses))
        return self._feed_votes(panel.selected_bot_id)

    def _show_timing(self, bot_id: str) -> dict:
        """Draw ``bot_id``'s Timing row from its ``_zone_states`` entry and the ZONE count ``bot_count`` holds."""
        from ...trading.zone_phase import bot_count

        return self._indicator_panel.show_timing(
            bot_id,
            self._zone_states.get(bot_id),
            bot_count(self._fleet_source.statuses(), self._zone_counts, bot_id),
        )

    def _feed_votes(self, bot_id: str = "") -> dict:
        """Draw ``ivp_feed`` for ``bot_id``, or the selected bot, on the panel:
        ``show_stored`` over a reading, ``show_no_data`` with its cause."""
        panel = self._indicator_panel
        chosen = str(bot_id or panel.selected_bot_id or "")
        self._show_timing(chosen)
        if not chosen:
            panel.show_no_data(cause="no_selection")
            return {"cause": "no_selection"}
        votes = self._run_votes.get(chosen)
        if votes is not None or self._in_run(chosen):
            run = tab_surface.run_panel_feed(votes, self._feed_mode, self._feed_ended)
            if run["summary"]:
                panel.show_run(run["summary"], run["symbol"], run["line"])
            else:
                panel.show_no_data(
                    bot_id=chosen, symbol=run["symbol"], reason=run["line"]
                )
            return run
        feed = tab_surface.ivp_feed(
            self._tablet_source, self._fleet_source.bot_for(chosen), mode=self.mode()
        )
        if feed.get("summary"):
            panel.show_stored(
                feed["stored"], feed["when"], feed["age"], feed["message"]
            )
        else:
            panel.show_no_data(
                bot_id=chosen,
                symbol=feed["symbol"],
                reason=feed["reason"],
                cause=feed["cause"],
                detail=feed["detail"],
            )
        return feed

    def _selected_bot(self):
        chosen = str(self._indicator_panel.selected_bot_id or "")
        return self._fleet_source.bot_for(chosen) if chosen else None

    def _last_fill_bot(self):
        last = self._fills[-1].bot_id if self._fills else ""
        return self._fleet_source.bot_for(last) if last else None

    def _refresh_replay(
        self, follow_bot: bool = False, follow_run: bool = False
    ) -> dict:
        """Rebuild the chooser from ``tablet_choices`` over ``replay_source``
        and the held fleet, one disabled heading row per ``group``, keeping the
        chosen key while listed, else ``default_tablet_key`` for the run's last
        bot under ``follow_run`` or the selected bot, then ``_feed_replay``."""
        from PySide6.QtGui import QStandardItemModel

        source = self.replay_source()
        choices = surface.tablet_choices(source, self._fleet_source.bots())
        keys = [str(one["key"]) for one in choices]
        if follow_run or follow_bot or self._tablet_key not in keys:
            bot = self._last_fill_bot() if follow_run else None
            wanted = surface.default_tablet_key(
                source, bot if bot is not None else self._selected_bot()
            )
            self._tablet_key = wanted if wanted in keys else (keys[0] if keys else "")
        held = self._tablet_chooser.blockSignals(True)
        try:
            self._tablet_chooser.clear()
            model = self._tablet_chooser.model()
            heading = None
            for one in choices:
                if one["group"] != heading:
                    heading = one["group"]
                    self._tablet_chooser.addItem(str(heading))
                    row = self._tablet_chooser.count() - 1
                    if isinstance(model, QStandardItemModel):
                        model.item(row).setEnabled(False)
                self._tablet_chooser.addItem(str(one["text"]), str(one["key"]))
            chosen = self._tablet_chooser.findData(self._tablet_key)
            if chosen >= 0:
                self._tablet_chooser.setCurrentIndex(chosen)
        finally:
            self._tablet_chooser.blockSignals(held)
        return self._feed_replay()

    def _feed_replay(self) -> dict:
        """Draw ``replay_feed`` for the chosen key on the two windows, the
        run's fills marked on the playback and ``replay_figures_text`` on the
        header, read the retrieval button's text off it, and emit
        ``MARKS_DRAWN_SIGNAL`` with the view's payload against the feed's."""
        last = self._fills[-1].bot_id if self._fills else ""
        feed = surface.replay_feed(
            self.replay_source(),
            self._tablet_key,
            bots=self._fleet_source.bots(),
            fills=self._fills,
            outcome=self._battery_outcome,
            last_bot_id=last,
            selected_bot_id=str(self._indicator_panel.selected_bot_id or ""),
            clocks=self._run_clocks,
            run_candles=self._run_candles,
        )
        self._replay = feed
        chart = tab_surface.chart_payload(
            feed, self._ytd_trades(feed["bot_id"]), self._cycle_map_on
        )
        self._vwap_view.set_payload(feed["vwap"])
        self._playback_view.show_chart(chart)
        self._replay_figures.setText(tab_surface.replay_figures_text(feed["figures"]))
        self._replay_refusal.setText(str(feed["refusal"]))
        self._replay_refusal.setVisible(bool(feed["refusal"]))
        self._retrieve_button.setText(feed["button_text"])
        set_description(
            self._retrieve_button, surface.retrieve_tooltip(feed["button_text"])
        )
        self._retrieve_button.setEnabled(
            bool(self._tablet_key) and not self.retrieval_running()
        )
        _pin_emit(
            tab_surface.MARKS_DRAWN_SIGNAL,
            actual=tab_surface.marks_reading(
                self._tablet_key, self._playback_view.payload(), feed["figures"]
            ),
            expected=tab_surface.marks_reading(
                self._tablet_key, tab_surface.chart_reading(chart), feed["figures"]
            ),
            context={"layer": self._layer, "mode": self._mode},
        )
        sink = _pin_sink()
        if sink is not None:
            sink.flush()
        return feed

    def _on_tablet_chosen(self, index: int) -> None:
        """The chooser moved: draw the item it names."""
        key = self._tablet_chooser.itemData(index) if index >= 0 else ""
        self._tablet_key = str(key or "")
        self._feed_replay()

    def _on_cycle_map_toggled(self, on: bool) -> None:
        """The Cycle Map box moved: hold ``on`` and draw the replay again."""
        self._cycle_map_on = bool(on)
        self._feed_replay()

    def _follow_bot_tablet(self, bot_id: str = "") -> None:
        """The panel's bot changed: the chooser takes that bot's tablet."""
        del bot_id
        self._refresh_replay(follow_bot=True)

    def _retrieve_tablet(self) -> None:
        """Retrieve Tablet or Update Tablet: one line and nothing started while
        ``retrieval_running`` or with no item chosen; else ``retrieval_span``
        over the chosen item, the started line, and ``_compute_retrieval`` on a
        daemon thread over the read-only connector."""
        if self.retrieval_running():
            self._status_log.log(tab_surface.RETRIEVAL_RUNNING_TEXT, "warning")
            return
        choice = next(
            (
                one
                for one in surface.tablet_choices(
                    self.replay_source(), self._fleet_source.bots()
                )
                if str(one["key"]) == self._tablet_key
            ),
            None,
        )
        if choice is None:
            self._status_log.log(tab_surface.RETRIEVAL_NO_CHOICE_TEXT, "warning")
            return
        entry = self.replay_source().entry_for(self._tablet_key)
        timeframe = str(choice["timeframe"])
        since_ms, until_ms = tablet_retrieval.retrieval_span(entry, None, timeframe)
        if since_ms > until_ms:
            self._status_log.log(
                tab_surface.retrieval_current_line(self._tablet_key, until_ms), "info"
            )
            return
        asset = str(choice["asset"])
        exchange_id = str(choice["exchange_id"])
        year = datetime.fromtimestamp(until_ms / 1000.0, tz=timezone.utc).year
        self._retrieval = {
            "key": self._tablet_key,
            "asset": asset,
            "exchange_id": exchange_id,
            "on_disk": entry is not None,
            "file": tablet_filename(asset, timeframe, year, exchange_id=exchange_id),
            "root": self.replay_source().root(),
        }
        self._status_log.log(
            tab_surface.retrieval_started_line(
                self._tablet_key,
                asset,
                exchange_id,
                entry is not None,
                since_ms,
                until_ms,
                timeframe,
            ),
            "success",
        )
        self._retrieval_thread = threading.Thread(
            target=self._compute_retrieval,
            args=(
                asset,
                exchange_id,
                since_ms,
                until_ms,
                self._retrieval["root"],
                timeframe,
            ),
            name="sim-tablet-retrieval",
            daemon=True,
        )
        self._retrieval_thread.start()
        self._retrieve_button.setEnabled(False)

    def _compute_retrieval(
        self,
        asset: str,
        exchange_id: str,
        since_ms: int,
        until_ms: int,
        root: Any,
        timeframe: str,
    ) -> None:
        """Run ``tablet_retrieval.retrieve`` at ``timeframe`` over ``root``, the replay
        layer's root at the press, and the connector and hand the
        ``RetrievalOutcome`` to the GUI thread through ``retrieval_finished``,
        the thread routed to the sim signal sink by ``routed_run`` for the
        walk; a walk that raises hands one carrying the error."""
        with routed_run(
            RETRIEVAL_RUN, lambda line: self.retrieval_line.emit(line, "info")
        ):
            try:
                outcome = asyncio.run(
                    tablet_retrieval.retrieve(
                        root,
                        self._connector,
                        asset,
                        exchange_id,
                        since_ms,
                        until_ms,
                        timeframe=timeframe,
                    )
                )
            except Exception as exc:  # noqa: BLE001 - the walk runs off-thread
                logger.exception("Stone Tablet retrieval failed: %s", exc)
                outcome = tablet_retrieval.RetrievalOutcome(
                    asset=asset,
                    exchange_id=exchange_id,
                    since_ms=since_ms,
                    until_ms=until_ms,
                    error=f"{type(exc).__name__}: {exc}",
                    timeframe=timeframe,
                )
            self.retrieval_finished.emit(outcome)

    def _on_venue_call(self, call: VenueCall) -> None:
        """The connector's report, on the worker thread: cross to the GUI thread."""
        self.retrieval_call.emit(call)

    def _record_venue_call(self, call: VenueCall) -> None:
        """Record one venue call on ``api_log`` as ``retrieval_api_entry``, on
        the GUI thread: the tablet key and file come from ``call_tablet`` over
        the call itself, the root is the replay layer's held press while
        ``retrieval_running`` and ``battery_tablet_source`` otherwise, and the
        progress line is written for the replay layer's press alone, the
        Battery writing its own line per asset."""
        replay = self.retrieval_running()
        key, file = tablet_retrieval.call_tablet(call)
        root = (
            self._retrieval.get("root", "")
            if replay
            else self._battery_tablet_source.root()
        )
        on_disk = tablet_retrieval.tablet_on_disk(root, file)
        self._api_log.record(
            **tab_surface.retrieval_api_entry(call, key, file, root, on_disk, replay)
        )
        if replay and not call.error:
            self._status_log.log(tab_surface.retrieval_progress_line(key, call), "info")

    def _take_retrieval(self, outcome) -> None:
        """Write the finished or refused line, point the chooser at the tablet
        now on disk, redraw the two windows and re-read the panel."""
        held = self._retrieval
        key = str(held.get("key") or "")
        self._status_log.log(
            tab_surface.retrieval_finished_line(
                key, outcome, str(held.get("file") or ""), held.get("root", "")
            ),
            "error" if outcome.refused else "success",
        )
        written = surface.tablet_for(
            self.replay_source(),
            outcome.exchange_id,
            outcome.asset,
            outcome.timeframe,
        )
        if written is not None:
            self._tablet_key = tablet_key(written)
        self._refresh_replay()
        self._feed_votes()

    def _create_bot(
        self,
        exchange_id: str = "",
        defaults_override: Optional[dict] = None,
    ) -> None:
        """Open the Simulator's Bot Creation Wizard over ``wizard_exchanges``, the
        stored defaults and the tablet market table; on Finish hand its config
        to ``FleetSource.create`` and fire ``fleet_changed``.

        The window's ``_create_bot``, forked, with no pre-flight, no ``ScrummingBot``
        and no bot manager; ``defaults_override`` merges over the stored defaults.
        """
        self._status_log.log(
            wizard_surface.OPENING_FORMAT.format(exchange_id=exchange_id)
        )
        from ..main_tabs.bot_wizard_surface import asked_venue_first

        wizard_class = surface_class(SIM_BOT_WIZARD)
        exchanges = asked_venue_first(
            wizard_surface.wizard_exchanges(self._exchange_tabs, self._tablet_source),
            exchange_id,
        )
        defaults = wizard_surface.stored_defaults()
        if defaults_override:
            defaults = {**defaults, **defaults_override}
        markets = wizard_surface.tablet_markets(self._tablet_source)
        wizard = wizard_class(exchanges, defaults, self, markets=markets)
        if wizard.exec() != wizard.DialogCode.Accepted:
            self._status_log.log(wizard_surface.CANCELLED_TEXT, "warning")
            return
        config = wizard.get_bot_config()
        logger.info("Sim bot creation config: %s", config)
        if config.get("mode") == EXTRACTOR_MODE:
            reason = wizard_surface.extractor_parent_refusal(
                self._fleet_source.bots(),
                str(config.get("base_currency") or ""),
                str(config.get("exchange_id") or exchange_id),
            )
            if reason is not None:
                QMessageBox.critical(
                    self,
                    wizard_surface.REFUSAL_TITLE,
                    wizard_surface.REFUSAL_BOX_FORMAT.format(reason=reason),
                )
                self._status_log.log(
                    wizard_surface.REFUSED_FORMAT.format(reason=reason), "error"
                )
                return
        try:
            bot = self._fleet_source.create(config)
        except (ValueError, TypeError) as exc:
            self._status_log.log(
                wizard_surface.REJECTED_FORMAT.format(error=exc), "error"
            )
            logger.error("Sim bot creation rejected: %s", exc)
            return
        self._status_log.log(wizard_surface.created_line(bot), "success")
        self.fleet_changed.emit()

    def _on_bot_fire(self, bot_id: str) -> None:
        """Manual Fire on a sim bot: ask ``FleetSource`` to ``fire`` and log the
        refusal to the Trading Gate Activity, as the window logs a failed Fire."""
        try:
            self._fleet_source.fire(bot_id)
        except SendRefused as exc:
            self._status_log.log(f"Fire on {bot_id[:8]} failed: {exc}", "error")

    def _notify(self, message: str, level: str) -> None:
        """Write the window notification's line, ``notification_line``, into
        the Trading Gate Activity through ``SimStatusLog.notice``."""
        self._status_log.notice(notification_line(message, level))

    def _activity_log_watchdog(self) -> None:
        """One tick of Live's Trading Gate Activity watchdog over ``SimStatusLog`` and
        ``SimBotManager.bots``: each line ``watchdog_lines`` answers is written
        through ``force_log`` and to the file logger."""
        try:
            stats = self._status_log.health_stats()
        except Exception as exc:
            logger.warning(WATCHDOG_STAT_FAILURE_FORMAT, exc)
            return
        lines = tab_surface.watchdog_lines(
            self._activity_log_watchdog_state,
            stats,
            self._bot_manager.bots(),
            time.time(),
        )
        for text, level in lines:
            self._status_log.force_log(text, level)
            logger.log(logging.ERROR if level == "error" else logging.WARNING, text)

    def _on_api_event(self, entry: dict) -> None:
        """Append one ``api_log()`` entry to ``_api_log_view`` as Live's block,
        refusing a call off the GUI thread; while ``_api_log_paused`` the
        block goes to ``_api_log_pause_buffer``, the oldest dropped past its
        cap, and the view follows its newest block when already at the bottom.
        """
        current = threading.current_thread().name
        if tab_surface.api_event_off_thread(
            entry, "SimTradingTab._on_api_event", current
        ):
            return
        block_text = tab_surface.api_block(entry)
        if self._api_log_paused:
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

    def _on_bot_command(self, bot_id: str, command: str) -> None:
        """One command-bar press on ``bot_id``: the window's ``_on_bot_command``
        forked over ``SimBotManager``, with no venue connect, Live's Trading Gate
        Activity lines, Live's sounds and Live's Delete box, and ``fleet_changed``
        fired when the state moved or the record left."""
        bot = self._bot_manager.get_bot(bot_id)
        if not bot:
            self._status_log.log(f"Bot {bot_id} not found.", "error")
            return

        if (
            self.battery_running()
            and command == "stop"
            and bot_id in self._battery.get("bot_ids", [])
        ):
            self._stop_battery(bot_id)
            return

        if self.run_running():
            if command == "stop" and bot_id in self._run.get("bot_ids", []):
                self._stop_run(bot_id)
                return
            self._status_log.log(
                tab_surface.run_in_flight_line(
                    self._run.get("mode", ""),
                    len(self._run.get("bot_ids", [])),
                    command,
                ),
                "warning",
            )
            return

        sound = get_sound_engine()
        moved = False

        if command == "start":
            try:
                moved = self._bot_manager.start(bot_id) != bot.state
                self._status_log.log(f"✓ Bot {bot_id} RUNNING.", "success")
                self._notify(f"Bot {bot_id} RUNNING", "success")
                sound.play_state_change()
            except Exception as exc:
                self._status_log.log(f"Failed to start bot {bot_id}: {exc}", "error")
                sound.play_error()

        elif command == "pause":
            self._status_log.log(f"Pausing bot {bot_id}...", "info")
            try:
                moved = self._bot_manager.pause(bot_id) != bot.state
                self._status_log.log(f"Bot {bot_id} paused.", "warning")
                self._notify(f"Bot {bot_id} PAUSED", "warning")
                sound.play_state_change()
            except Exception as exc:
                self._status_log.log(f"Failed to pause bot {bot_id}: {exc}", "error")

        elif command == "stop":
            self._status_log.log(f"Stopping bot {bot_id}...", "info")
            try:
                moved = self._bot_manager.stop(bot_id) != bot.state
                self._status_log.log(f"Bot {bot_id} stopped.", "info")
                self._notify(f"Bot {bot_id} STOPPED", "info")
                sound.play_state_change()
            except Exception as exc:
                self._status_log.log(f"Failed to stop bot {bot_id}: {exc}", "error")

        elif command == "restart":
            try:
                self._bot_manager.restart(bot_id)
                moved = True
                self._status_log.log(f"✓ Bot {bot_id} restarted.", "success")
                self._notify(f"Bot {bot_id} RESTARTED", "success")
                sound.play_state_change()
            except Exception as exc:
                self._status_log.log(f"Failed to restart bot {bot_id}: {exc}", "error")
                sound.play_error()

        elif command == "delete":
            confirm = QMessageBox.question(
                self,
                "Delete Bot",
                f"Delete bot {bot_id}? This cannot be undone.",
                QMessageBox.Yes | QMessageBox.No,
            )
            if confirm == QMessageBox.Yes:
                try:
                    self._bot_manager.stop(bot_id)
                except Exception as exc:
                    self._status_log.log(
                        f"Failed to stop bot {bot_id} before delete: {exc}.",
                        "error",
                    )
                moved = self._bot_manager.unregister(bot_id)
                self._status_log.log(f"Bot {bot_id} deleted.", "warning")
                self._notify(f"Bot {bot_id} DELETED", "warning")
                sound.play_state_change()

        if moved:
            self.fleet_changed.emit()

    def _on_bot_detail(self, bot_id: str) -> None:
        """Open the Simulator's Bot Settings window, ``surface_class(SIM_BOT_DETAIL)``,
        for ``bot_id`` over its ``SimBotView`` and follow Prev and Next over the
        venue's sim fleet, keeping the geometry and the tab."""
        bot = self._fleet_source.bot_for(bot_id)
        if bot is None:
            return
        window_class = surface_class(SIM_BOT_DETAIL)
        saved_geometry = None
        saved_tab_index = None
        while bot is not None:
            siblings = [
                one.bot_id
                for one in self._fleet_source.bots()
                if one.exchange_id == bot.exchange_id
            ]
            rates = usd_rates(self._fleet_source.statuses(bot.exchange_id))
            view = SimBotView(
                bot,
                self._fleet_source.record_for(bot.bot_id),
                spendable=lambda: self.aggregate().get("wallet_cash_usd"),
            )
            dlg = window_class(view, siblings, self, rates)
            if saved_geometry is not None:
                dlg.setGeometry(saved_geometry)
            if saved_tab_index is not None:
                dlg._tabs.setCurrentIndex(int(saved_tab_index))
            dlg.exec()
            saved_geometry = dlg.geometry()
            saved_tab_index = dlg.active_tab_index()
            target_id = dlg._pending_navigate_to
            bot = self._fleet_source.bot_for(target_id) if target_id else None

    def flip_rect(self) -> dict:
        """The layer buttons' rect in the layer stack's coordinates."""
        corner = self._layer_buttons.mapTo(self._layer_stack, QPoint(0, 0))
        return {
            "x": corner.x(),
            "y": corner.y(),
            "width": self._layer_buttons.width(),
            "height": self._layer_buttons.height(),
        }

    def layer_buttons(self) -> dict[str, QPushButton]:
        """Each layer button by the layer it shows, read off ``LayerButtons``."""
        return self._layer_buttons.buttons()

    def show_layer(self, layer: str) -> str:
        """Show ``layer`` with its button checked, seat the buttons in its header, emit ``LAYER_FLIPPED_SIGNAL`` on a change."""
        if layer not in surface.LAYERS or layer == self._layer:
            self._layer_buttons.show_layer(self._layer)
            return self._layer
        pressed = self.flip_rect()
        leaving = self._layer
        self._layer = layer
        # One pair, seated first on whichever layer is showing, so the way
        # back is never hidden with the panel and sits where the way in sat.
        if self._layer == surface.LAYER_PLAYBACK:
            self._indicator_panel.title_part().removeWidget(self._layer_buttons)
            self._chart_header.insertWidget(FLIP_SEAT_INDEX, self._layer_buttons)
        else:
            self._chart_header.removeWidget(self._layer_buttons)
            self._indicator_panel.title_part().insertWidget(
                FLIP_SEAT_INDEX, self._layer_buttons
            )
        self._layer_stack.setCurrentIndex(surface.LAYERS.index(self._layer))
        self._layer_buttons.show_layer(self._layer)
        self._layer_buttons.show()
        _pin_emit(
            tab_surface.LAYER_FLIPPED_SIGNAL,
            **tab_surface.flipped_pin(
                leaving, self._layer, pressed, self._last_flip_rect
            ),
        )
        self._last_flip_rect = pressed
        sink = _pin_sink()
        if sink is not None:
            sink.flush()
        if self._layer == surface.LAYER_PLAYBACK:
            self._refresh_replay()
        return self._layer
