"""The Paper tab in Qt: Live's tab body over the Paper Trader's fleet, adapter, ledger and logs.

``PaperTradingTab`` builds Live's layers through ``make_layer`` and
``make_unlayered_page`` at Live's sizes, seats one ``PaperExchangeTab`` per
venue on every layer ``exchange_layers`` names, and draws Live's
``PaperIndicatorVotingPanel`` and ``PaperStatusLog`` subclasses.
+Exchange reaches ``_add_exchange``, +Bot ``_create_bot``, +Fleet
``_create_fleet`` with Load Live Fleet beside Create, Start Run
``_toggle_run``, which opens one ``PaperRunner`` over the held fleet, and
Reset ``_reset_fleet``, which empties it.
Every venue read goes through ``PaperExchange`` and every write lands in
``PaperFleetSource``'s paper fleet file alone.
"""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Any, Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.sound_engine import get_sound_engine
from ...exchange.api_logger import APIInteractionLog
from ...paper import paper_run
from ...paper.fake_balance import PaperLedger
from ...paper.fleet_source import (
    EXTRACTOR_MODE,
    PaperFleetSource,
    SendRefused,
    push_spawned_line,
    push_wired_line,
    strip_aggregate,
)
from ...paper.paper_bot_manager import PaperBotManager
from ...paper.paper_bot_view import PaperBotView
from ...paper.paper_exchange import PaperExchange, read_fleet
from ...paper.paper_run import PaperRun, PaperRunner, PaperTrade
from .. import design_system as ds
from ..main_tabs import asset_class_surface as acs
from ..main_tabs import class_filter_surface
from ..main_tabs.exchange_tab_surface import FLEET_COMMANDS
from ..main_tabs.header_strip import HeaderStripMixin
from ..main_tabs.main_window_surface import NARROWEST_TAB_SPAN_PX
from ..main_tabs.trading_tab import (
    LIVE_NOTE_STYLE,
    MAIN_SPLITTER_NAME,
    MAIN_SPLITTER_STYLE,
    make_layer,
    make_unlayered_page,
    unlayered_title,
)
from ..main_tabs.trading_tab_surface import (
    ACTIVITY_LABEL_TEXT,
    API_LOG_VIEW,
    BOTTOM_SPLITTER_SIZES_PX,
    LIVE_LEFT_INSET_PX,
    LIVE_MAIN_SPLITTER_SIZES_PX,
    LIVE_MARGINS_PX,
    LIVE_TOP_SPLITTER_SIZES_PX,
    LOG_SPLITTER_SIZES_PX,
    PLACEHOLDER_TAB_TOOLTIP,
    WATCHDOG_INTERVAL_MS,
    WATCHDOG_STAT_FAILURE_FORMAT,
    WatchdogState,
    exchange_display_name,
    exchange_layers,
    venue_tab_tooltip,
)
from ..variant_surface import PAPER_BOT_DETAIL, PAPER_BOT_WIZARD, surface_class
from ..widgets.bot_selection import BotListPanelLink
from . import paper_bot_wizard_surface as wizard_surface
from . import paper_trading_tab_surface as tab_surface
from .paper_bot_status_table_surface import usd_rates
from .paper_exchange_choice import PaperExchangeChoiceDialog
from .paper_exchange_tab import PaperExchangeTab
from .paper_indicator_panel import PaperIndicatorVotingPanel
from .paper_status_log import PaperStatusLog
from .paper_trading_tab_surface import notification_line
from ..descriptions import TRADING_TAB_DESCRIPTIONS
from ..tooltips import set_description

logger = logging.getLogger("acervator.gui")

ACCESSIBLE_NAME = "Paper"

#: The four all-bots verbs a SHIFT press on the command bar may name.
FLEET_VERBS = tuple(pair[1] for pair in FLEET_COMMANDS.values())

#: The fleet menu's Load Live Fleet button, as ``FleetMenuModel.extra_buttons`` holds it.
LOAD_LIVE_FLEET_KEY = "load_live_fleet"
LOAD_LIVE_FLEET_BUTTON = {
    "key": LOAD_LIVE_FLEET_KEY,
    "text": tab_surface.LOAD_LIVE_FLEET_TEXT,
    "tooltip": tab_surface.LOAD_LIVE_FLEET_TOOLTIP,
}

#: The Trading Gate Activity lines a paper +Fleet batch writes, Live's own two.
FLEET_REFUSED_FORMAT = "New Fleet on {venue}: {line}"
FLEET_SUMMARY_FORMAT = "New Fleet on {venue}: {summary}"


class PaperTradingTab(QWidget):
    """The Paper tab: Live's tab body over the Paper Trader's fleet source."""

    #: Fired by whatever loads a fleet; the venue sub-tabs re-seat on it.
    fleet_changed = Signal()
    #: One ``APIInteractionLog`` entry, queued onto the GUI thread for ``_on_api_event``.
    apiEntryLogged = Signal(object)  # noqa: N815 - Qt signal name
    #: One ``read_fleet`` summary, queued onto the GUI thread for ``_on_feed_read``.
    feedRead = Signal(object)  # noqa: N815 - Qt signal name
    #: One runner line and its level, queued onto the GUI thread.
    run_line = Signal(str, str)
    #: One ``PaperTrade``, queued onto the GUI thread for ``_take_trade``.
    run_trade = Signal(object)
    #: The ``PaperRun`` the runner ended with, queued for ``_take_paper_run``.
    run_finished = Signal(object)
    #: The ledger's figures after a worked pass, queued for ``_take_figures``.
    run_figures = Signal(object)
    #: One ``BotStatsSnapshot``, queued off the runner's thread so
    #: ``_take_bot_stats`` writes the held record on the GUI thread.
    bot_stats = Signal(object)

    def __init__(
        self,
        fleet_source: Optional[PaperFleetSource] = None,
        parent: Optional[QWidget] = None,
        api_log: Optional[APIInteractionLog] = None,
        exchange: Optional[PaperExchange] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(ACCESSIBLE_NAME)
        self.setAccessibleName(ACCESSIBLE_NAME)
        self._fleet_source = (
            fleet_source if fleet_source is not None else PaperFleetSource()
        )
        self._api_log = api_log if api_log is not None else APIInteractionLog()
        self._exchange = (
            exchange if exchange is not None else PaperExchange(api_log=self._api_log)
        )
        self._bot_manager = PaperBotManager(self._fleet_source)
        from ..widgets.coin_held_box import CoinHeldBox

        self._fleet_source.on_held = CoinHeldBox(self).add
        self._asset_class = class_filter_surface.active()
        self._ledger = PaperLedger()
        self._figures: dict = {}
        #: Each bot's newest ``BotStatsSnapshot.zone_count``, by ``bot_id``.
        self._zone_counts: dict = {}
        self._states: dict = {}
        self._runner: Optional[PaperRunner] = None
        #: The runner a Reset or a load ended, until its ``run_finished`` lands.
        self._dropped_runner: Optional[PaperRunner] = None
        #: The venue read threads the last Load Live Fleet started.
        self._load_reads: list[threading.Thread] = []
        self._fills: list[PaperTrade] = []
        self._add_exchange_buttons: list[QPushButton] = []
        self._authorized: Any = tab_surface.no_authorized
        self._exchange_tabs: dict = {}
        self._tab_edges: list = []
        self._stats_redraw_timer = QTimer(self)
        self._stats_redraw_timer.setSingleShot(True)
        self._stats_redraw_timer.setInterval(tab_surface.STATS_REDRAW_MS)
        self._stats_redraw_timer.timeout.connect(self._redraw_stats)
        self._build()
        self.run_line.connect(self._status_log.log)
        self.run_line.connect(lambda _line, _level: self._feed_votes())
        self.run_trade.connect(self._take_trade)
        self.run_finished.connect(self._take_paper_run)
        self.run_figures.connect(self._take_figures)
        self.bot_stats.connect(self._take_bot_stats)
        self.apiEntryLogged.connect(self._on_api_event)
        self._api_log.add_listener(self._cross_api_event)
        self.feedRead.connect(self._on_feed_read)
        self._indicator_panel.bot_selected.connect(self._feed_votes)
        self._bot_list_link = BotListPanelLink(
            self._indicator_panel, self._bot_list_hosts
        )
        self._indicator_panel.bot_selected.connect(self._bot_list_link.panel_moved)
        self.fleet_changed.connect(self._fleet_source.save)
        self.fleet_changed.connect(self._sync_exchange_tabs)
        self._sync_exchange_tabs()

    def fleet_source(self) -> PaperFleetSource:
        """The fleet reader the tables are fed from."""
        return self._fleet_source

    def bot_manager(self) -> PaperBotManager:
        """The forked bot manager the command bar moves records through."""
        return self._bot_manager

    def ledger(self) -> PaperLedger:
        """The paper ledger the strip's four money figures read."""
        return self._ledger

    def aggregate(self) -> dict:
        """The header strip's figures, ``strip_aggregate`` over the held fleet
        and the ledger figures the runner last posted through ``run_figures``,
        with ``zone_figures`` of ``_zone_counts`` and ``fleet_coin_rates``."""
        from ...exchange.currency_rate_monitor import COIN_RATES_KEY
        from ...trading.container.aggregation import zone_figures
        from ...trading.zone_phase import counted_symbols
        from .paper_bot_status_table_surface import fleet_coin_rates

        statuses = self._fleet_source.statuses()
        zone = counted_symbols(statuses, self._zone_counts)
        return {
            **strip_aggregate(self._fleet_source.bots(), self._figures),
            **zone_figures(zone),
            COIN_RATES_KEY: fleet_coin_rates(list(statuses)),
        }

    def figures(self) -> dict:
        """The ledger figures the runner last posted, empty before a run."""
        return dict(self._figures)

    def runner(self) -> Optional[PaperRunner]:
        """The ``PaperRunner`` of the run in flight or last finished, or None."""
        return self._runner

    def run(self) -> Optional[PaperRun]:
        """The ``PaperRun`` in flight or last finished, or None before one."""
        return self._runner.run if self._runner is not None else None

    def run_running(self) -> bool:
        """True while the ``RUN_THREAD_NAME`` worker thread is alive."""
        return self._runner is not None and self._runner.running()

    def fills(self) -> list[PaperTrade]:
        """Every ``PaperTrade`` the run in flight or last finished handed
        ``run_trade``, in fill order; empty before the first run."""
        return list(self._fills)

    def api_log(self) -> APIInteractionLog:
        """The tab's own API log; every entry it records reaches the pane."""
        return self._api_log

    def exchange(self) -> PaperExchange:
        """The tab's ``PaperExchange``, recording every venue call on ``api_log``."""
        return self._exchange

    def set_connector_source(self, connectors: Any, schedule: Any) -> None:
        """Hand ``exchange()`` the window's signed-in connectors through ``connectors`` and its ``schedule`` that runs a coroutine on the window's loop."""
        self._exchange.set_connector_source(connectors, schedule)

    def set_authorized_source(self, authorized: Any) -> None:
        """Hand +Exchange ``authorized``, the window's function answering the authorized exchange ids for one class."""
        self._authorized = authorized

    def exchange_count(self) -> int:
        """How many venues ``add_exchange_tab`` has seated; EXCH reads it."""
        return len(self._exchange_tabs)

    def _venue_pages(self) -> list:
        """Every seated venue page, on every layer."""
        return [
            page
            for held in self._class_layers.values()
            for page in held["exchange_tabs"].values()
        ]

    def _bot_list_hosts(self) -> list:
        """Every venue sub-tab that draws a bot list, every layer together."""
        return self._venue_pages()

    def _on_bot_row_selected(self, bot_id: str) -> str:
        """Draw the pressed bot on the Paper Trader's own Voting Panel.

        Every venue sub-tab calls this, so the tab does not wait for its next
        refresh to show what the operator just pressed.
        """
        return self._bot_list_link.row_selected(bot_id)

    def show_tab_edges(self, edges: Any) -> None:
        """Hold ``edges``, the main tabs' window x edges, for every layer's book and venue page, and seat the vertical bar on them."""
        self._tab_edges = list(edges or [])
        for held in self._class_layers.values():
            held["tabs"].set_tab_edges(self._tab_edges)
        for page in self._venue_pages():
            page.set_tab_edges(self._tab_edges)
        self._seat_bar()

    def _seat_bar(self) -> bool:
        """Move ``_top_splitter``'s bar onto the last of ``_tab_edges`` while shown; answers whether it moved."""
        splitter = getattr(self, "_top_splitter", None)
        if splitter is None or not self._tab_edges or not self.isVisible():
            return False
        handle = splitter.handle(1)
        left = handle.mapTo(self.window(), handle.rect().topLeft()).x()
        shift = int(self._tab_edges[-1]) - left
        sizes = splitter.sizes()
        if abs(shift) <= 1 or len(sizes) != 2 or sizes[1] - shift <= 0:
            return False
        splitter.setSizes([sizes[0] + shift, sizes[1] - shift])
        return True

    def showEvent(self, event) -> None:  # noqa: N802 - Qt name
        """Seat the vertical bar on the held tab edges each time the tab shows."""
        super().showEvent(event)
        self._seat_bar()

    def refresh_privacy_widgets(self) -> None:
        """Repaint every venue page's privacy dots, the rows and the panel's dot after the window's Privacy Mode press."""
        for page in self._venue_pages():
            page.refresh_privacy_dots()
        self.refresh_bots()
        self._indicator_panel.refresh_privacy_dot()

    def _toggle_run(self) -> None:
        """Start Run, or Stop Run while a run is up."""
        if self.run_running():
            self._stop_paper_run()
        else:
            self._start_paper_run()

    def _start_paper_run(self) -> None:
        """Start Run: ``paper_run.start`` over the held fleet, one ``PaperRunner`` on the ``RUN_THREAD_NAME`` thread reading ``_states`` and routing a fold's share over ``wire_manager``, the started line, and the run button relabelled Stop.

        A fleet holding no record writes ``RUN_NO_BOT_TEXT`` and starts nothing, and each runner line lands at the level the runner names, ``info`` where it names none.
        """
        bots = self._fleet_source.bots()
        if not bots:
            self._status_log.log(tab_surface.RUN_NO_BOT_TEXT, "warning")
            return
        run = paper_run.start(bots)
        self._ledger = run.ledger
        self._figures = run.figures()
        self._fills = []
        self._refresh_states()
        self._runner = PaperRunner(
            run,
            self._exchange,
            self._read_states,
            on_trade=self.run_trade.emit,
            on_figures=self.run_figures.emit,
            on_finished=self.run_finished.emit,
            on_stats=self.bot_stats.emit,
            say=lambda line, level="info": self.run_line.emit(line, level),
            wires=self._fleet_source.wire_manager(),
        )
        self._runner.start()
        self._status_log.log(
            tab_surface.run_started_line(
                len(bots),
                len(tab_surface.running_bot_ids(bots)),
                run.ledger.fleet_target_usd,
            ),
            "success",
        )
        self._relabel_run_buttons(True)

    def _stop_paper_run(self) -> None:
        """Stop Run: ``RUN_STOPPING_TEXT`` and the event the runner
        reads before each tick; ``run_finished`` follows from the thread."""
        self._status_log.log(tab_surface.RUN_STOPPING_TEXT, "warning")
        if self._runner is not None:
            self._runner.stop()

    def _drop_run(self) -> bool:
        """End the paper run that is up for a Reset or a load: the runner stops
        at the tick reached and is held as ``_dropped_runner``, so its late
        figures, stats and wires leave the fleet as it is; answers whether a
        run was ended."""
        runner = self._runner
        if runner is None or not runner.running() or runner is self._dropped_runner:
            return False
        self._dropped_runner = runner
        runner.stop()
        return True

    def _take_paper_run(self, run: PaperRun) -> None:
        """The runner's end on the GUI thread: the final figures held, the
        run's wire rows and ledgers written to the paper fleet file,
        ``run_ended_line`` written and the run button relabelled Start; the
        run of ``_dropped_runner`` holds no figure and writes no wire."""
        dropped = self._dropped_runner
        if dropped is not None and run is dropped.run:
            self._dropped_runner = None
            self._figures = {}
        else:
            self._figures = run.figures()
            self._hold_run_wires()
        self._status_log.log(tab_surface.run_ended_line(run), "info")
        self._relabel_run_buttons(False)

    def _hold_run_wires(self) -> dict:
        """Take the runner's wire manager onto the fleet through
        ``hold_wire_manager`` and ``save`` it, so a paper wire and what it
        carried survive the next launch; answers the row counts held."""
        runner = self._runner
        manager = runner.wires if runner is not None else None
        if manager is None:
            return {"wires": 0, "ledgers": 0}
        held = self._fleet_source.hold_wire_manager(manager)
        self._fleet_source.save()
        return held

    def _take_figures(self, figures: dict) -> None:
        """Hold the ledger figures the runner posted, what ``aggregate`` reads; none while ``_dropped_runner`` ends."""
        if self._dropped_runner is not None:
            return
        self._figures = dict(figures or {})

    def _take_trade(self, trade: PaperTrade) -> None:
        """Hold one fill the runner posted, and write its ``fill_line`` at ``fill_stamp``."""
        self._fills.append(trade)
        self._status_log.log_at(
            tab_surface.fill_stamp(trade),
            tab_surface.fill_line(trade),
            tab_surface.FILL_LINE_LEVEL,
            tab_surface.FILL_LINE_KIND,
        )

    def _take_bot_stats(self, snapshot: Any) -> None:
        """Write one ``BotStatsSnapshot`` into the held record through
        ``PaperFleetSource.write_stats`` on the GUI thread.

        A ``running`` mark moves the bot through ``PaperBotManager.start`` with
        Live's RUNNING line and redraws the rows at once, a ``stopped`` mark
        moves it through ``PaperBotManager.stop`` with the run's ended line and
        redraws at once, and every other snapshot arms ``_stats_redraw_timer``
        so the rows redraw once per ``STATS_REDRAW_MS``. A snapshot for a
        record no longer held, or from ``_dropped_runner``, is dropped. Its
        ``zone_count`` is held in ``_zone_counts``.
        """
        if self._dropped_runner is not None:
            return
        bot_id = str(getattr(snapshot, "bot_id", ""))
        self._zone_counts[bot_id] = getattr(snapshot, "zone_count", None)
        try:
            self._fleet_source.write_stats(
                bot_id, snapshot.stats, snapshot.scrumming_state
            )
            if snapshot.state == paper_run.RUNNING_STATE:
                self._bot_manager.start(bot_id)
                self._status_log.log(tab_surface.bot_running_line(bot_id), "success")
                self._status_log.log(tab_surface.bot_opened_line(snapshot), "info")
                self._redraw_stats()
                return
            if snapshot.state == paper_run.STOPPED_STATE:
                self._bot_manager.stop(bot_id)
                self._status_log.log(tab_surface.bot_stopped_line(bot_id), "info")
                self._status_log.log(tab_surface.bot_ended_line(snapshot), "info")
                self._redraw_stats()
                return
        except KeyError:
            logger.debug("paper stats for %s dropped: no record held", bot_id)
            return
        if not self._stats_redraw_timer.isActive():
            self._stats_redraw_timer.start()

    def _redraw_stats(self) -> None:
        """Redraw the rows through ``refresh_bots`` and the panel through ``_feed_votes``, after ``_refresh_states``."""
        self._stats_redraw_timer.stop()
        self._refresh_states()
        self.refresh_bots()
        self._feed_votes(self._indicator_panel.selected_bot_id)

    def _read_states(self) -> dict:
        """The state per held ``bot_id`` as of the last ``_refresh_states``,
        the map the runner reads on its own thread."""
        return self._states

    def _refresh_states(self) -> dict:
        """Rebuild ``_states`` from ``PaperBotManager.bots`` on the GUI thread."""
        self._states = {bot.bot_id: bot.state for bot in self._bot_manager.bots()}
        return self._states

    def _relabel_run_buttons(self, running: bool) -> None:
        """Draw ``run_seat`` of ``running`` on every venue page's run button."""
        for page in self._venue_pages():
            page.show_run(running)

    def _add_exchange(self) -> None:
        """+Exchange: list ``add_venue_options`` over ``_authorized`` for the active class, hold the chosen venue, and read it once."""
        key = acs.normalise(self._asset_class)
        if not acs.add_exchange_enabled(key):
            self._status_log.log(acs.class_state(key)["note"], "warning")
            return
        authorized = list(self._authorized(key))
        options = tab_surface.add_venue_options(
            key, self._fleet_source.exchanges(), authorized
        )
        if not options:
            line = tab_surface.empty_choice_line(key, authorized)
            self._status_log.log(line, "warning")
            logger.info(line)
            return
        logger.info(tab_surface.offered_line(key, options))
        dialog = PaperExchangeChoiceDialog(options, self)
        if dialog.exec() != QDialog.Accepted or not dialog.chosen():
            self._status_log.log(tab_surface.ADD_VENUE_CANCELLED_TEXT, "warning")
            return
        chosen = dialog.chosen()
        self._fleet_source.add_venue(chosen)
        line = tab_surface.add_venue_line(chosen, self._exchange.route(chosen))
        self._status_log.log(line, "success")
        logger.info(line)
        self._sync_exchange_tabs()
        self._read_added_venue(chosen)

    def _create_fleet(self, exchange_id: str = "") -> None:
        """+Fleet: Live's fleet menu over the paper fleet on ``exchange_id``, with Load Live Fleet beside Create."""
        from ...trading.bot_presets import PresetStore
        from ..main_tabs.fleet_menu_surface import FleetMenuModel
        from ..variant_surface import FLEET_MENU

        store = PresetStore(
            fleet=lambda: [
                self._fleet_source.record_for(bot.bot_id)
                for bot in self._fleet_source.bots()
            ]
        )
        model = FleetMenuModel(
            exchange_id,
            exchange_display_name({"exchange_id": exchange_id}),
            acs.normalise(self._asset_class),
            defaults=wizard_surface.stored_defaults(),
            statuses=self._fleet_source.statuses(),
            preset_names=store.names(),
            extra_buttons=[LOAD_LIVE_FLEET_BUTTON],
        )
        try:
            menu_class = surface_class(FLEET_MENU)
        except Exception as exc:
            logger.warning("React fleet menu did not import, so Qt draws it: %s", exc)
            from ..fleet_menu import FleetMenuDialog

            menu_class = FleetMenuDialog
        menu_class(
            model,
            self,
            on_create=lambda menu: self._make_fleet(menu, store),
            on_extra=self._fleet_extra,
        ).exec()

    def _make_fleet(self, menu: Any, store: Any) -> None:
        """Create on the paper fleet menu: one idle paper bot per checked market the menu's own refusals and ``PaperFleetSource.create`` pass."""
        from ...exchange.timeframes import available_timeframes
        from ...trading.coin_holder import FLEET_PATH, CoinHeld

        model = menu.model
        preset = store.read(model.preset_name())
        markets = model.begin()
        offered = available_timeframes(model.exchange_id)
        for market in markets:
            refusal = model.market_refusal(market, preset)
            if not refusal:
                try:
                    bot = self._fleet_source.create(
                        model.bot_config(market, preset, offered), FLEET_PATH
                    )
                    model.record_made(market, bot.bot_id)
                    continue
                except CoinHeld as exc:
                    refusal = str(exc)
                except (ValueError, TypeError, KeyError) as exc:
                    refusal = f"{type(exc).__name__}: {exc}"
            model.record_refused(market, refusal)
            self._status_log.log(
                FLEET_REFUSED_FORMAT.format(
                    venue=model.exchange_name, line=model.outcome_lines[-1]
                ),
                "warning",
            )
        model.finish()
        if model.made:
            self.fleet_changed.emit()
        self._status_log.log(
            FLEET_SUMMARY_FORMAT.format(
                venue=model.exchange_name, summary=model.status
            ),
            "info",
        )
        menu.redraw()

    def _fleet_extra(self, menu: Any, key: str) -> None:
        """Run the fleet menu's extra press ``key``: ``_load_live_fleet`` for ``LOAD_LIVE_FLEET_KEY``."""
        if key == LOAD_LIVE_FLEET_KEY:
            self._load_live_fleet()
            menu.redraw()

    def _load_live_fleet(self) -> dict:
        """Load Live Fleet: replace the paper fleet with every bot of the saved fleet file, asking where one is when none lies at ``PaperFleetSource.path``.

        A ``load_refusal`` line loads nothing. A load that copies a bot ends the
        paper run through ``_drop_run``, and its venue reads are held in
        ``_load_reads``. One ``load_live_fleet_line`` reaches the Trading Gate
        Activity and the log, and the file read is never written.
        """
        found = self._fleet_source.path()
        refusal = tab_surface.load_refusal(
            self._load_reads, self._dropped_runner is not None
        )
        if refusal:
            self._status_log.log(refusal, "warning")
            logger.info(refusal)
            return {"path": found, "copied": [], "refused": [], "sealed": False}
        source: Optional[Path] = found if found.exists() else None
        if source is None:
            chosen, _kind = QFileDialog.getOpenFileName(
                self,
                tab_surface.LOAD_PICKER_TITLE,
                str(Path.home()),
                tab_surface.LOAD_PICKER_FILTER,
            )
            if not chosen:
                line = tab_surface.load_none_chosen_line(found)
                self._status_log.log(line, "warning")
                logger.warning(line)
                return {"path": found, "copied": [], "refused": [], "sealed": False}
            source = Path(chosen)
        answer = self._fleet_source.load_live_fleet(source)
        run_ended = False
        if answer["copied"]:
            run_ended = self._drop_run()
            self._zone_counts = {}
            self._figures = {}
        line = tab_surface.load_live_fleet_line(answer, run_ended)
        self._status_log.log(line, "success" if answer["copied"] else "warning")
        logger.info(line)
        self.fleet_changed.emit()
        venues: dict = {}
        for bot in answer["copied"]:
            venues.setdefault(bot.exchange_id, []).append(bot.symbol)
        reads = [
            self._read_feed(venue, symbols) for venue, symbols in sorted(venues.items())
        ]
        self._load_reads = [one for one in reads if one is not None]
        return answer

    def _reset_fleet(self) -> None:
        """Reset: after Live's Delete box shape under ``RESET_BOX_TITLE``, end the paper run through ``_drop_run``, drop every paper bot, wire and venue through ``PaperFleetSource.clear``, write ``reset_line`` and fire ``fleet_changed``.

        An empty fleet writes ``RESET_NOTHING_TEXT``, and No writes ``RESET_CANCELLED_TEXT``; neither clears.
        """
        held = self._fleet_source.bots()
        venues = self._fleet_source.exchanges()
        if not held and not venues:
            self._status_log.log(tab_surface.RESET_NOTHING_TEXT, "warning")
            logger.info(tab_surface.RESET_NOTHING_TEXT)
            return
        running = self.run_running() and self._runner is not self._dropped_runner
        confirm = QMessageBox.question(
            self,
            tab_surface.RESET_BOX_TITLE,
            tab_surface.reset_question(len(held), venues, running),
            QMessageBox.Yes | QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            self._status_log.log(tab_surface.RESET_CANCELLED_TEXT, "warning")
            logger.info(tab_surface.RESET_CANCELLED_TEXT)
            return
        run_ended = self._drop_run()
        self._fleet_source.clear()
        self._zone_counts = {}
        self._figures = {}
        line = tab_surface.reset_line(held, venues, run_ended)
        self._status_log.log(line, "warning")
        logger.info(line)
        get_sound_engine().play_state_change()
        self.fleet_changed.emit()

    def push_to_paper(self, candidate: Any) -> dict:
        """Spawn the paper bots one pushed Market Inspector candidate names
        through ``PaperFleetSource.push_candidate``, and answer its
        ``{"held", "wires", "venue", "symbols", "refused"}``.

        ``candidate`` is the Inspector's ``{"bots", "wires"}`` payload. A
        refusal writes its own Trading Gate Activity line and spawns nothing; a push
        that lands writes ``push_spawned_line``, writes ``push_wired_line``
        when the candidate carried wires, fires ``fleet_changed`` so the venue
        tables re-seat, and reads the venue feed for the pushed symbols.
        """
        answered = self._fleet_source.push_candidate(candidate)
        refusal = str(answered.get("refused") or "")
        if refusal:
            self._status_log.log(refusal, "warning")
            return answered
        self._status_log.log(
            push_spawned_line(answered.get("symbols"), answered.get("venue")),
            "success",
        )
        if int(answered.get("wires") or 0):
            self._status_log.log(push_wired_line(answered.get("wired")), "success")
        self.fleet_changed.emit()
        self._read_feed(
            str(answered.get("venue") or ""), list(answered.get("symbols") or [])
        )
        return answered

    def _read_feed(self, venue: str, symbols: list) -> Optional[threading.Thread]:
        """Run ``read_fleet`` over ``exchange()`` for ``symbols`` through ``_run_feed``; answers its thread, None with no symbol."""
        if not symbols:
            return None
        return self._run_feed(lambda: read_fleet(self._exchange, venue, symbols))

    def _read_added_venue(self, venue: str) -> None:
        """Run ``read_venue`` over ``exchange()`` for ``venue`` through ``_run_feed``."""
        from ...paper.paper_exchange import read_venue

        self._run_feed(lambda: read_venue(self._exchange, venue))

    def _run_feed(self, read: Any) -> threading.Thread:
        """Run ``read`` on one ``FEED_THREAD_NAME`` worker thread, answered; its summary crosses ``feedRead``."""

        def run() -> None:
            summary = read()
            try:
                self.feedRead.emit(summary)
            except RuntimeError:
                # The host was deleted while the reads ran; nothing draws the line.
                return

        thread = threading.Thread(
            target=run, name=tab_surface.FEED_THREAD_NAME, daemon=True
        )
        thread.start()
        return thread

    def _on_feed_read(self, summary: dict) -> None:
        """Write one ``feed_summary_line`` for ``summary`` on the Trading Gate Activity and the log."""
        text, level = tab_surface.feed_summary_line(summary)
        self._status_log.log(text, level)
        logger.info(text)

    def show_header_anchors(self, anchors: dict) -> None:
        """Hand ``anchors``, the TA-IVP header's anchors in window pixels, to ``_indicator_panel``."""
        self._indicator_panel.show_header_anchors(anchors)

    def _build(self) -> None:
        self.setStyleSheet(LIVE_NOTE_STYLE)
        trading_layout = QVBoxLayout(self)
        trading_layout.setContentsMargins(*LIVE_MARGINS_PX)
        trading_layout.setSpacing(2)

        # Full-height splitter: exchange tabs + indicators on top, logs on bottom
        main_splitter = QSplitter(Qt.Vertical)
        main_splitter.setObjectName(MAIN_SPLITTER_NAME)
        main_splitter.setStyleSheet(MAIN_SPLITTER_STYLE)
        main_splitter.setHandleWidth(5)
        main_splitter.setChildrenCollapsible(False)

        # Top section: exchange tabs + indicator panel side by side
        top_splitter = QSplitter(Qt.Horizontal)
        top_splitter.setHandleWidth(5)
        top_splitter.setChildrenCollapsible(False)
        self._top_splitter = top_splitter

        self._trading_stack = QStackedWidget()
        self._trading_stack.setMinimumWidth(NARROWEST_TAB_SPAN_PX)

        # One layer per layered class, in the order layer_page numbers.
        self._class_layers: dict = {}
        for layered in acs.layered_classes():
            page, bar, store, card, ph_add = make_layer(layered, self._add_exchange)
            self._add_exchange_buttons.append(ph_add)
            self._class_layers[layered] = {
                "page": page,
                "tabs": bar,
                "exchange_tabs": store,
                "placeholder": card,
            }
            self._trading_stack.addWidget(page)
        unlayered, self._unlayered_title, self._unlayered_note = make_unlayered_page()
        self._trading_stack.addWidget(unlayered)
        self._trading_stack.setCurrentIndex(acs.layer_page("crypto"))

        top_splitter.addWidget(self._trading_stack)

        # Right panel: Live's voting panel with Live's sends cut
        self._indicator_panel = PaperIndicatorVotingPanel()
        self._chart = None  # No chart in trading tab
        top_splitter.addWidget(self._indicator_panel)

        top_splitter.setSizes(list(LIVE_TOP_SPLITTER_SIZES_PX))

        main_splitter.addWidget(top_splitter)

        # Bottom section: spool + two symmetrical log panels
        bottom_splitter = QSplitter(Qt.Vertical)
        bottom_splitter.setContentsMargins(LIVE_LEFT_INSET_PX, 0, 0, 0)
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
        self._status_log = PaperStatusLog()
        self._status_log.setMaximumHeight(16777215)  # Remove height limit
        activity_layout.addWidget(self._status_log)
        log_splitter.addWidget(activity_widget)

        # Polls PaperStatusLog.health_stats() every 60s on the GUI thread.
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
        # _on_api_event reads this flag; QPlainTextEdit has no PaperStatusLog subclass.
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

        main_splitter.setSizes(list(LIVE_MAIN_SPLITTER_SIZES_PX))
        trading_layout.addWidget(main_splitter)

    def add_exchange_tab(self, exchange_id: str, display_name: str) -> None:
        """Seat one ``PaperExchangeTab`` for ``exchange_id`` on every layer ``exchange_layers`` serves it under, as Live seats its venue pages."""
        wanted = [
            name
            for name in exchange_layers(exchange_id)
            if name in self._class_layers
            and exchange_id not in self._class_layers[name]["exchange_tabs"]
        ]
        for name in wanted:
            held = self._class_layers[name]
            book = held["tabs"]
            placeholder = held["placeholder"]
            at = book.indexOf(placeholder)
            if at >= 0:
                book.removeTab(at)
            page = PaperExchangeTab(
                exchange_id,
                display_name,
                pool_reader=self._exchange.pull_rate_summary,
                rate_reader=self._exchange.calls_per_minute,
                on_run=self._toggle_run,
                on_reset=self._reset_fleet,
                on_new_bot=self._create_bot,
                on_new_fleet=self._create_fleet,
                on_add_exchange=self._add_exchange,
                on_bot_clicked=self._on_bot_detail,
                on_bot_cmd=self._on_bot_command,
                on_fleet_cmd=self._global_bot_cmd,
                on_bot_fire=self._on_bot_fire,
                status_log=self._status_log,
                on_bot_selected=self._on_bot_row_selected,
                asset_class=name,
            )
            page.show_run(self.run_running())
            set_description(
                book, venue_tab_tooltip(display_name), book.addTab(page, display_name)
            )
            held["exchange_tabs"][exchange_id] = page
            self._exchange_tabs.setdefault(exchange_id, page)
            if self._tab_edges:
                page.set_tab_edges(self._tab_edges)

    def _drop_unlisted_exchange_tabs(self, listed: list) -> int:
        """Take off every venue sub-tab whose id is not in ``listed``; the
        layer's Get Started page is added back once its bar empties."""
        kept = set(listed)
        dropped = 0
        for held in self._class_layers.values():
            store = held["exchange_tabs"]
            book = held["tabs"]
            for eid in [one for one in store if one not in kept]:
                page = store.pop(eid)
                at = book.indexOf(page)
                if at >= 0:
                    book.removeTab(at)
                page.stop_feeds()
                page.setParent(None)
                page.deleteLater()
                dropped += 1
            placeholder = held["placeholder"]
            if not store and book.indexOf(placeholder) < 0:
                set_description(
                    book,
                    PLACEHOLDER_TAB_TOOLTIP,
                    book.addTab(placeholder, "Get Started"),
                )
        for eid in [one for one in self._exchange_tabs if one not in kept]:
            self._exchange_tabs.pop(eid)
        return dropped

    def _sync_exchange_tabs(self) -> None:
        """Seat a sub-tab for each exchange the fleet names and drop the rest;
        the caption is ``exchange_display_name`` over the id, as Live captions
        an exchange saved with no name."""
        wanted = [str(eid) for eid in self._fleet_source.exchanges() if eid]
        for eid in wanted:
            self.add_exchange_tab(eid, exchange_display_name({"exchange_id": eid}))
        self._drop_unlisted_exchange_tabs(wanted)
        self._refresh_states()
        self.refresh_bots()
        self.refresh_votes()

    def refresh_bots(self) -> int:
        """Hand every seated venue its rows from ``PaperFleetSource.statuses``,
        each with its ``_zone_counts`` entry through ``with_counts``, and answer
        how many rows were handed out."""
        from ...trading.zone_phase import with_counts

        handed = 0
        for page in self._venue_pages():
            statuses = class_filter_surface.bots_of_class(
                self._fleet_source.statuses(page.exchange_id), self._asset_class
            )
            page.update_bots(with_counts(statuses, self._zone_counts))
            handed += len(statuses)
        return handed

    def set_asset_class(self, name) -> tuple:
        """Hold ``name``, show that class's layer and relabel Add Exchange.

        Answers the rows ``refresh_bots`` kept for ``name`` and the rows
        ``PaperFleetSource.statuses`` holds in all.
        """
        self._asset_class = class_filter_surface.normalise(name)
        self._show_class_layer(self._asset_class)
        self._retitle_add_exchange()
        return (self.refresh_bots(), len(self._fleet_source.statuses()))

    def _show_class_layer(self, key: str) -> int:
        """Put ``_trading_stack`` on the page ``layer_page`` gives ``key``, writing the unlayered page's title and note for a class with no layer.

        Answers the page index on show, or -1 while ``_trading_stack`` is unbuilt.
        """
        stack = getattr(self, "_trading_stack", None)
        if stack is None:
            return -1
        if key not in self._class_layers:
            self._unlayered_title.setText(unlayered_title(key))
            self._unlayered_note.setText(acs.class_state(key)["note"])
        stack.setCurrentIndex(acs.layer_page(key))
        return stack.currentIndex()

    #: Live's relabel loop, over this tab's own buttons and its own class.
    _retitle_add_exchange = HeaderStripMixin._retitle_add_exchange

    def class_venues(self, name: Any = None) -> list:
        """The venue ids this tab has seated that serve one asset class."""
        key = class_filter_surface.normalise(
            self._asset_class if name is None else name
        )
        return class_filter_surface.venues_of_class(list(self._exchange_tabs), key)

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
        """Draw ``bot_id``'s Timing row from ``zone_state_for``, its ``state_zone_phase`` and the ZONE count ``bot_count`` holds."""
        from ...trading.zone_phase import bot_count, state_zone_phase

        state = tab_surface.zone_state_for(self.run(), bot_id)
        return self._indicator_panel.show_timing(
            bot_id,
            state,
            phase=state_zone_phase(state) if state is not None else None,
            count=bot_count(self._fleet_source.statuses(), self._zone_counts, bot_id),
        )

    def _feed_votes(self, bot_id: str = "") -> dict:
        """Draw ``bot_id``'s, or the selected bot's, newest paper check votes on the panel, else ``ivp_feed``'s cause through ``show_no_data``."""
        panel = self._indicator_panel
        chosen = str(bot_id or panel.selected_bot_id or "")
        self._show_timing(chosen)
        if not chosen:
            panel.show_no_data(cause=tab_surface.NO_SELECTION_CAUSE)
            return {"cause": tab_surface.NO_SELECTION_CAUSE}
        run = self.run()
        bot = self._fleet_source.bot_for(chosen)
        votes = tab_surface.votes_for(run, bot)
        if votes and bot is not None:
            panel.update_data(votes, bot.symbol)
            return {"cause": "", "votes": votes}
        refusal = run.refusals.get(chosen, "") if run is not None else ""
        feed = tab_surface.ivp_feed(bot, refusal)
        panel.show_no_data(
            bot_id=chosen,
            symbol=feed["symbol"],
            reason=feed["reason"],
            cause=feed["cause"],
            detail=feed["detail"],
        )
        return feed

    def _create_bot(
        self,
        exchange_id: str = "",
        defaults_override: Optional[dict] = None,
    ) -> None:
        """Open the Paper Trader's Bot Creation Wizard over ``seated_exchanges``,
        the stored defaults and the venues' market table; on Finish hand
        its config to ``PaperFleetSource.create`` and fire ``fleet_changed``.

        The window's ``_create_bot``, forked, with no pre-flight, no
        ``ScrummingBot`` and no bot manager; ``defaults_override`` merges over
        the stored defaults.
        """
        self._status_log.log(
            wizard_surface.OPENING_FORMAT.format(exchange_id=exchange_id)
        )
        from ..main_tabs.bot_wizard_surface import asked_venue_first

        wizard_class = surface_class(PAPER_BOT_WIZARD)
        exchanges = asked_venue_first(
            wizard_surface.seated_exchanges(self._exchange_tabs), exchange_id
        )
        defaults = wizard_surface.stored_defaults()
        if defaults_override:
            defaults = {**defaults, **defaults_override}
        markets = wizard_surface.venue_markets(self._exchange, self._exchange_tabs)
        wizard = wizard_class(exchanges, defaults, self, markets=markets)
        if wizard.exec() != wizard.DialogCode.Accepted:
            self._status_log.log(wizard_surface.CANCELLED_TEXT, "warning")
            return
        config = wizard.get_bot_config()
        logger.info("Paper bot creation config: %s", config)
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
            logger.error("Paper bot creation rejected: %s", exc)
            return
        self._status_log.log(wizard_surface.created_line(bot), "success")
        self.fleet_changed.emit()

    def _on_bot_fire(self, bot_id: str) -> None:
        """Manual Fire on a paper bot: ask ``PaperFleetSource`` to ``fire`` and
        log the refusal to the Trading Gate Activity, as the window logs a failed
        Fire."""
        try:
            self._fleet_source.fire(bot_id)
        except SendRefused as exc:
            self._status_log.log(f"Fire on {bot_id[:8]} failed: {exc}", "error")

    def _notify(self, message: str, level: str) -> None:
        """Write the window notification's line, ``notification_line``, into
        the Trading Gate Activity through ``PaperStatusLog.notice``."""
        self._status_log.notice(notification_line(message, level))

    def _activity_log_watchdog(self) -> None:
        """One tick of Live's Trading Gate Activity watchdog over ``PaperStatusLog``
        and ``PaperBotManager.bots``: each line ``watchdog_lines`` answers is
        written through ``force_log`` and to the file logger."""
        try:
            stats = self._status_log.health_stats()
        except Exception as exc:  # noqa: BLE001 - Live's watchdog catches all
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

    def _cross_api_event(self, entry: dict) -> None:
        """The ``api_log()`` listener: emit ``apiEntryLogged``, which Qt queues
        onto the GUI thread for ``_on_api_event`` from any other thread."""
        self.apiEntryLogged.emit(entry)

    def _on_api_event(self, entry: dict) -> None:
        """Append one ``api_log()`` entry to ``_api_log_view`` as Live's block,
        refusing a call off the GUI thread; while ``_api_log_paused`` the
        block goes to ``_api_log_pause_buffer``, the oldest dropped past its
        cap, and the view follows its newest block when already at the bottom.
        """
        current = threading.current_thread().name
        if tab_surface.api_event_off_thread(
            entry, "PaperTradingTab._on_api_event", current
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
        forked over ``PaperBotManager``, with no venue connect, Live's Trading Gate
        Activity lines, Live's sounds and Live's Delete box, and ``fleet_changed``
        fired when the state moved or the record left."""
        bot = self._bot_manager.get_bot(bot_id)
        if not bot:
            self._status_log.log(f"Bot {bot_id} not found.", "error")
            return

        sound = get_sound_engine()
        moved = False

        if command == "start":
            try:
                moved = self._bot_manager.start(bot_id) != bot.state
                self._status_log.log(f"✓ Bot {bot_id} RUNNING.", "success")
                self._notify(f"Bot {bot_id} RUNNING", "success")
                sound.play_state_change()
            except Exception as exc:  # noqa: BLE001 - Live's handler catches all
                self._status_log.log(f"Failed to start bot {bot_id}: {exc}", "error")
                sound.play_error()

        elif command == "pause":
            self._status_log.log(f"Pausing bot {bot_id}...", "info")
            try:
                moved = self._bot_manager.pause(bot_id) != bot.state
                self._status_log.log(f"Bot {bot_id} paused.", "warning")
                self._notify(f"Bot {bot_id} PAUSED", "warning")
                sound.play_state_change()
            except Exception as exc:  # noqa: BLE001 - Live's handler catches all
                self._status_log.log(f"Failed to pause bot {bot_id}: {exc}", "error")

        elif command == "stop":
            self._status_log.log(f"Stopping bot {bot_id}...", "info")
            try:
                moved = self._bot_manager.stop(bot_id) != bot.state
                self._status_log.log(f"Bot {bot_id} stopped.", "info")
                self._notify(f"Bot {bot_id} STOPPED", "info")
                sound.play_state_change()
            except Exception as exc:  # noqa: BLE001 - Live's handler catches all
                self._status_log.log(f"Failed to stop bot {bot_id}: {exc}", "error")

        elif command == "restart":
            try:
                self._bot_manager.restart(bot_id)
                moved = True
                self._status_log.log(f"✓ Bot {bot_id} restarted.", "success")
                self._notify(f"Bot {bot_id} RESTARTED", "success")
                sound.play_state_change()
            except Exception as exc:  # noqa: BLE001 - Live's handler catches all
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
                except Exception as exc:  # noqa: BLE001 - Live's handler catches all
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

    def _global_bot_cmd(self, command: str) -> None:
        """One SHIFT press on the command bar: the named all-bots verb run over
        ``PaperBotManager``, which moves a saved state per bot and connects to
        no venue."""
        if command not in FLEET_VERBS:
            self._status_log.log(f"{command} is not a fleet command.", "error")
            return
        self._status_log.log(f"Executing {command} on all paper bots...", "info")
        sound = get_sound_engine()
        try:
            moved = getattr(self._bot_manager, command)()
        except Exception as exc:  # noqa: BLE001 - Live's handler catches all
            self._status_log.log(f"{command} failed: {exc}", "error")
            sound.play_error()
            return
        self._status_log.log(f"{command}: {moved} bot(s) moved.", "success")
        self._notify(f"{moved} paper bot(s): {command}", "success")
        sound.play_state_change()
        if moved:
            self.fleet_changed.emit()

    def _on_bot_detail(self, bot_id: str) -> None:
        """Open the Paper Trader's Bot Settings window,
        ``surface_class(PAPER_BOT_DETAIL)``, for ``bot_id`` over its
        ``PaperBotView`` and follow Prev and Next over the venue's paper fleet,
        keeping the geometry and the tab."""
        bot = self._fleet_source.bot_for(bot_id)
        if bot is None:
            return
        window_class = surface_class(PAPER_BOT_DETAIL)
        saved_geometry = None
        saved_tab_index = None
        while bot is not None:
            siblings = [
                one.bot_id
                for one in self._fleet_source.bots()
                if one.exchange_id == bot.exchange_id
            ]
            rates = usd_rates(self._fleet_source.statuses(bot.exchange_id))
            view = PaperBotView(
                bot,
                self._fleet_source.record_for(bot.bot_id),
                tab_surface.config_writer(
                    self._fleet_source, bot.bot_id, self.fleet_changed.emit
                ),
                lambda: self.aggregate().get("wallet_cash_usd"),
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


__all__ = ["ACCESSIBLE_NAME", "PaperTradingTab"]
