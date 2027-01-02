# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""The Paper tab drawn by React inside ``QWebEngineView`` from Live's own page modules.

``PaperTradingTabReact`` loads ``trading_tab.js`` and the child modules Live's
``react_trading_tab`` names, and answers their asks from the Paper tab's own
fleet, adapter, ledger, panel and logs through ``_HOST_SOURCE``.
Each ``PaperVenue`` holds Live's venue, table and news models over
``PaperExchange``, with Start Run in the add block's fourth cell and Reset
left of +Exchange. +Exchange, +Bot, +Fleet with Load Live Fleet, Reset, the
command bar and the runner reach the same ``PaperFleetSource`` and
``PaperRunner`` the Qt tab reaches.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from typing import Any, Optional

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
from ..indicator_panel import describe_no_data_cause, rate_fields
from ..main_tabs import asset_class_surface, class_filter_surface
from ..main_tabs import bot_status_table_surface as scrum_surface
from ..main_tabs import crypto_news_ticker_surface as ticker_surface
from ..main_tabs import design_system_surface as token_surface
from ..main_tabs import exchange_tab_surface as venue_surface
from ..main_tabs import extractor_bot_table_surface as extractor_surface
from ..main_tabs import indicator_panel_surface, status_log_surface
from ..main_tabs import trading_tab_surface as live_tab
from ..main_tabs.trading_tab_surface import (
    EXCHANGE_PARAM,
    WATCHDOG_INTERVAL_MS,
    WATCHDOG_STAT_FAILURE_FORMAT,
    WatchdogState,
    exchange_display_name,
)
from ..react_history_panel import page_html
from ..react_trading_tab import (
    DESIGN_SETTER,
    MODULE_FORGETS,
    PANEL_ROOT_ID,
    STYLE_ASSETS,
    TABLE_SPACES,
    VENUE_KEYS,
    module_globals,
    module_name,
    page_body,
    roster,
    settled_frames,
    venue_setters,
)
from ..variant_surface import PAPER_BOT_DETAIL, PAPER_BOT_WIZARD, surface_class
from . import paper_bot_status_table_surface as paper_scrum_surface
from . import paper_bot_wizard_surface as wizard_surface
from . import paper_trading_tab_surface as tab_surface
from .paper_status_log import PaperStatusLogModel

try:
    from PySide6.QtCore import QTimer, Signal
    from PySide6.QtWebEngineCore import QWebEnginePage
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import (
        QDialog,
        QFileDialog,
        QMessageBox,
        QVBoxLayout,
        QWidget,
    )

    from ..react_trading_tab import TabEdgeMixin
    from .paper_exchange_choice import PaperExchangeChoiceDialog

    _HAS_WEBENGINE = True
except ImportError:
    # Without WebEngine, PaperTradingTabReact is never defined and its import
    # fails by name.
    _HAS_WEBENGINE = False

logger = logging.getLogger("acervator.gui.paper_react_trading_tab")

ACCESSIBLE_NAME = tab_surface.HEADING

#: The bridge method each of Live's modules asks, answered from Paper's models.
TAB_METHOD = live_tab.METHOD
VENUE_METHOD = venue_surface.METHOD
SCRUM_METHOD = scrum_surface.METHOD
EXTRACTOR_METHOD = extractor_surface.METHOD
TICKER_METHOD = ticker_surface.METHOD
PANEL_METHOD = indicator_panel_surface.METHOD
LOG_METHOD = status_log_surface.METHOD

#: The log payload's document field and the list of lines under it, which the
#: page's own answer to a log ask carries as the document the page holds.
LOG_DOCUMENT_FIELD = "document"
LOG_LINES_FIELD = "lines"

#: The request fields that carry a press on the bot table.
TABLE_PRESS_PARAMS: tuple[str, ...] = (
    scrum_surface.FIRE_PARAM,
    scrum_surface.DETAIL_PARAM,
    scrum_surface.PRIVACY_TOGGLE_PARAM,
    scrum_surface.SORT_COLUMN_PARAM,
    scrum_surface.SELECT_BOT_PARAM,
    scrum_surface.CELL_CLICK_PARAM,
    scrum_surface.VIEW_BAND_PARAM,
)

#: The request fields that carry a press on the venue page: its add block, its
#: command bar and its run button.
VENUE_PRESS_PARAMS: tuple[str, ...] = (
    *venue_surface.PRESS_PARAMS,
    tab_surface.RUN_PARAM,
    tab_surface.RESET_PARAM,
)

#: The ``action`` values that carry a press on the Extractor table.
EXTRACTOR_PRESS_ACTIONS: tuple[str, ...] = (
    extractor_surface.DETAIL_ACTION,
    extractor_surface.SELECT_ACTION,
    extractor_surface.SORT_ACTION,
)

#: The request fields a news strip press names.
TICKER_PRESS_PARAMS: tuple[str, ...] = (
    ticker_surface.ADVANCE_PARAM,
    ticker_surface.CLICK_PARAM,
    ticker_surface.HOVER_PARAM,
    ticker_surface.REFRESH_PARAM,
)

#: The JS expression naming every module whose global reached the page.
LOADED_MODULES_JS = "window.acervatorPaperTradingPage.modules().join(',')"

#: The JS expression naming each style sheet the page holds and its rule count.
LOADED_STYLES_JS = "JSON.stringify(window.acervatorPaperTradingPage.styles())"

#: The JS expression counting the bot rows each table space really drew.
DRAWN_ROWS_JS = "JSON.stringify(window.acervatorPaperTradingPage.rows())"

#: The JS expression naming the bot the voting panel is showing.
SHOWN_BOT_JS = 'window.acervatorIndicatorPanel.field("selected_bot_id")'

#: The console line the page writes a bridge ask on.
ACTION_PREFIX = "acervator-paper:"

#: The four all-bots verbs a SHIFT press on the command bar may name.
FLEET_VERBS = tuple(pair[1] for pair in venue_surface.FLEET_COMMANDS.values())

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

_HOST_SOURCE = """(function (global, doc) {
  "use strict";

  var MODELS = %(models)s;
  var IVP = %(ivp)s;
  var LOG = %(log)s;
  var LOG_DOCUMENT = %(log_document)s;
  var LOG_LINES = %(log_lines)s;
  var TAB = %(tab)s;
  var FORGETS = %(forgets)s;
  var VENUES = %(venues)s;
  var SETTERS = %(setters)s;
  var DESIGN = %(design)s;
  var KEYS = %(keys)s;
  var GLOBALS = %(globals)s;
  var NAME = %(name)s;
  var ROOT = %(root)s;
  var ASSET = %(asset)s;
  var ROW = %(row)s;
  var SPACES = %(spaces)s;
  var PREFIX = %(prefix)s;

  global.ACERVATOR_MODULES = %(roster)s;

  function owns(bag, name) {
    return Object.prototype.hasOwnProperty.call(bag, name);
  }

  // A venue module names its exchange under one of KEYS, so one page can
  // answer two layers without either reading the other's rows.
  function venueOf(params) {
    for (var at = 0; at < KEYS.length; at++) {
      if (params && owns(params, KEYS[at])) {
        return String(params[KEYS[at]]);
      }
    }
    return null;
  }

  function answer(method, params) {
    var id = venueOf(params);
    if (id !== null && owns(VENUES, id) && owns(VENUES[id], method)) {
      return VENUES[id][method];
    }
    return owns(MODELS, method) ? MODELS[method] : null;
  }

  // Hands each venue module the payload of its own method, then writes the
  // design tokens onto the document so a var(--TOKEN) rule resolves.
  function seat() {
    Object.keys(VENUES).forEach(function (id) {
      SETTERS.forEach(function (pair) {
        var setter = global[pair[1]];
        if (typeof setter === "function" && owns(VENUES[id], pair[0])) {
          setter(VENUES[id][pair[0]]);
        }
      });
    });
    var design = global[DESIGN[1]];
    if (typeof design === "function" && owns(MODELS, DESIGN[0])) {
      design(MODELS[DESIGN[0]]);
    }
    if (global.acervatorTokens && typeof global.acervatorTokens.apply === "function") {
      global.acervatorTokens.apply(doc.documentElement);
    }
  }

  function modules() {
    return GLOBALS.filter(function (pair) {
      return global[pair[1]] !== undefined;
    }).map(function (pair) {
      return pair[0];
    });
  }

  function styles() {
    var found = [];
    var tags = doc.querySelectorAll("style[" + ASSET + "]");
    for (var at = 0; at < tags.length; at++) {
      var sheet = tags[at].sheet;
      found.push([
        tags[at].getAttribute(ASSET),
        sheet === null ? 0 : sheet.cssRules.length
      ]);
    }
    return found;
  }

  function rows() {
    var found = {};
    SPACES.forEach(function (part) {
      found[part] = doc.querySelectorAll(part + " " + ROW).length;
    });
    return found;
  }

  // exchange_tab.js answers a second ask from the first ask's payload, so
  // forget() runs before a fresh fleet is seated and drawn.
  function hold(venues) {
    VENUES = venues;
    var venue = global.acervatorExchangeTab;
    if (venue && typeof venue.forget === "function") {
      venue.forget();
    }
    seat();
    var tab = global.acervatorTrading;
    return tab && typeof tab.redraw === "function" ? tab.redraw() : 0;
  }

  // Every ask is written to the console for the host to read, then
  // answered from the payloads held here; nothing is sent anywhere else.
  global.acervator = {
    call: function (method, params) {
      global.console.log(
        PREFIX + JSON.stringify({ method: method, params: params || {} })
      );
      return Promise.resolve(answer(method, params));
    }
  };

  // LOG appends its batch and keeps the whole held document in MODELS for
  // the page's own ask; TAB replaces the tab's model; the rest drop their cache.
  function holdModels(fresh) {
    Object.keys(fresh).forEach(function (method) {
      if (method === LOG) {
        var spool = global.acervatorLog;
        if (spool && typeof spool.take === "function") {
          spool.take(fresh[method]);
          var whole = JSON.parse(JSON.stringify(fresh[method]));
          var carried = {};
          carried[LOG_LINES] = spool.lines();
          whole[LOG_DOCUMENT] = carried;
          MODELS[method] = whole;
        }
        return;
      }
      MODELS[method] = fresh[method];
      if (method === TAB) {
        var setter = global.acervatorSetTrading;
        if (typeof setter === "function") {
          setter(fresh[method]);
        }
        return;
      }
      var owner = owns(FORGETS, method) ? global[FORGETS[method]] : null;
      if (owner && typeof owner.forget === "function") {
        owner.forget();
      }
    });
    var tab = global.acervatorTrading;
    return tab && typeof tab.redraw === "function" ? tab.redraw() : 0;
  }

  function votes(model) {
    var fresh = {};
    fresh[IVP] = model;
    return holdModels(fresh);
  }

  global.acervatorPaperTradingPage = {
    modules: modules,
    styles: styles,
    rows: rows,
    hold: hold,
    votes: votes,
    holdModels: holdModels
  };

  seat();
  global.acervatorPaperTradingTabDrawn = global.acervatorPanelHost.open(
    NAME,
    doc.getElementById(ROOT)
  );
})(window, document);"""


def panel_payload(panel: indicator_panel_surface.IndicatorPanelModel) -> dict:
    """The voting panel's payload under ``PANEL_METHOD``, Live's own."""
    return dict(indicator_panel_surface.build_payload(panel))


def log_payload(
    log: status_log_surface.StatusLogModel, asked: Optional[dict] = None
) -> dict:
    """The Trading Gate Activity's payload after one request, the
    lines ``log_at`` painted since the last push ahead of this request's batch."""
    request = dict(asked or {})
    paused = request.get("paused")
    whole = bool(request.get("whole", False))
    pending = log.take_painted()
    payload = status_log_surface.build_view_model(
        log,
        request.get("messages") or [],
        paused=None if paused is None else bool(paused),
        toggle=bool(request.get("toggle", False)),
        notices=request.get("notices") or [],
        whole=whole,
    )
    if pending and not whole:
        payload["document"] = {"lines": pending + list(payload["document"]["lines"])}
    return payload


def models(
    state: tab_surface.PaperTradingTabState,
    log: status_log_surface.StatusLogModel,
    panel: indicator_panel_surface.IndicatorPanelModel,
) -> dict:
    """The view model of every bridge method the page's modules ask for."""
    return {
        token_surface.METHOD: token_surface.view_model({}),
        TAB_METHOD: state.view_model({}),
        LOG_METHOD: log_payload(log, {"whole": True}),
        PANEL_METHOD: panel_payload(panel),
    }


class PaperVenue:
    """One seated venue's Live models over the Paper tab's fleet and ``PaperExchange``; ``answer`` applies one ask from its page."""

    def __init__(
        self,
        exchange_id: str,
        exchange_name: str,
        exchange: Any,
        asset_class: Any = None,
        status_log: Any = None,
        on_run: Any = None,
        on_reset: Any = None,
        **wiring: Any,
    ) -> None:
        self.exchange_id = exchange_id
        self.exchange_name = exchange_name
        self.running = False
        self._on_run = on_run
        self._on_reset = on_reset
        self.screen = venue_surface.ExchangeTabModel(
            exchange_id,
            exchange_name,
            on_new_bot=wiring.get("on_new_bot"),
            on_new_fleet=wiring.get("on_new_fleet"),
            on_add_exchange=wiring.get("on_add_exchange"),
            on_bot_clicked=wiring.get("on_bot_clicked"),
            on_bot_cmd=wiring.get("on_bot_cmd"),
            on_fleet_cmd=wiring.get("on_fleet_cmd"),
            on_bot_fire=wiring.get("on_bot_fire"),
            status_log=status_log,
            news_ticker_factory=venue_surface.react_news_ticker,
            pool_reader=exchange.pull_rate_summary,
            rate_reader=lambda: exchange.calls_per_minute(exchange_id),
            asset_class=asset_class,
        )
        self.scrum = paper_scrum_surface.PaperBotStatusTableModel(
            on_bot_clicked=self._scrum_detail,
            on_fire_clicked=wiring.get("on_bot_fire"),
            on_bot_selected=wiring.get("on_bot_selected"),
        )
        self.scrum.exchange_id = exchange_id
        self.extractor = extractor_surface.ExtractorBotTableModel(
            on_bot_clicked=self._extractor_detail,
        )
        self.extractor.exchange_id = exchange_id

    def models(self, news: dict) -> dict:
        """Live's venue, table and news payloads, the venue's carrying ``PAPER_COMMAND_TOOLTIPS``, ``run_seat`` and ``reset_seat``."""
        screen = venue_surface.build_view_model(self.screen)
        screen["command_tooltips"] = dict(venue_surface.PAPER_COMMAND_TOOLTIPS)
        seat = tab_surface.run_seat(self.running)
        screen["run_label"] = seat["text"]
        screen["run_tooltip"] = seat["tooltip"]
        screen["run_param"] = tab_surface.RUN_PARAM
        reset = tab_surface.reset_seat()
        screen["reset_label"] = reset["text"]
        screen["reset_tooltip"] = reset["tooltip"]
        screen["reset_param"] = tab_surface.RESET_PARAM
        return {
            VENUE_METHOD: screen,
            SCRUM_METHOD: scrum_surface.build_view_model(self.scrum),
            EXTRACTOR_METHOD: dict(extractor_surface.build_payload(self.extractor)),
            TICKER_METHOD: news,
        }

    def update_bots(self, statuses: list) -> None:
        """Route one fleet list to the screen and to both bot tables."""
        venue_surface.drive(self.screen, {venue_surface.STATUSES_PARAM: statuses})
        scrum_surface.drive(
            self.scrum,
            {scrum_surface.STATUSES_PARAM: scrum_surface.scrumming_statuses(statuses)},
        )
        extractor_surface.drive(
            self.extractor,
            {
                extractor_surface.ACTION_PARAM: extractor_surface.UPDATE_ACTION,
                extractor_surface.BOT_STATUSES_PARAM: (
                    extractor_surface.extractor_statuses(statuses)
                ),
            },
        )

    def answer(self, method: str, params: dict) -> bool:
        """Apply one press the page made on this venue: a bot table press, an add-block or command-bar press, Start Run or Reset."""
        if method == VENUE_METHOD:
            if not any(params.get(name) is not None for name in VENUE_PRESS_PARAMS):
                return False
            if params.get(tab_surface.RUN_PARAM) and callable(self._on_run):
                self._on_run()
                return True
            if params.get(tab_surface.RESET_PARAM) and callable(self._on_reset):
                self._on_reset()
                return True
            # The command bar reads screen.scrum_table; the row press reaches
            # self.scrum.
            self.screen.hold_scrum_bot(self.scrum.get_selected_bot_id())
            venue_surface.drive(self.screen, params)
            return True
        if method == EXTRACTOR_METHOD:
            if (
                params.get(extractor_surface.ACTION_PARAM)
                not in EXTRACTOR_PRESS_ACTIONS
            ):
                return False
            extractor_surface.drive(self.extractor, params)
            if (
                params.get(extractor_surface.ACTION_PARAM)
                == extractor_surface.SELECT_ACTION
            ):
                self._select_extractor(
                    str(params.get(extractor_surface.BOT_ID_PARAM) or "")
                )
            return True
        if method != SCRUM_METHOD:
            return False
        if not any(params.get(name) is not None for name in TABLE_PRESS_PARAMS):
            return False
        opened = len(self.scrum.opened_urls)
        scrum_surface.drive(self.scrum, params)
        for url in self.scrum.opened_urls[opened:]:
            scrum_surface.open_in_browser(url)
        if params.get(scrum_surface.SELECT_BOT_PARAM) is not None:
            self._select_scrum(self.scrum.get_selected_bot_id())
        return True

    def refresh_privacy(self) -> None:
        """Redraw the venue's privacy button face and the table's privacy dots from the mask register."""
        self.screen.refresh_privacy_mode_btn_style()
        self.scrum.refresh_header_dots()

    def _row_of(self, table: Any, bot_id: str) -> int:
        ids = list(table.bot_ids)
        return ids.index(bot_id) if bot_id in ids else venue_surface.NO_SELECTION_ROW

    def _scrum_detail(self, bot_id: str) -> None:
        self.screen.select_scrum_row(self._row_of(self.scrum, bot_id))
        self.screen.scrum_clicked(bot_id)

    def _extractor_detail(self, bot_id: str) -> None:
        self.screen.select_extractor_row(self._row_of(self.extractor, bot_id))
        self.screen.extractor_clicked(bot_id)

    def _select_extractor(self, bot_id: str) -> None:
        """Give the command bar ``bot_id``'s Extractor row and clear ``scrum``."""
        self.scrum.clear_selection()
        self.scrum.current_row = venue_surface.NO_SELECTION_ROW
        self.screen.select_extractor_row(self._row_of(self.extractor, bot_id))

    def _select_scrum(self, bot_id: str) -> None:
        """Give the command bar ``bot_id``'s Scrumming row and clear ``extractor``."""
        if not bot_id:
            return
        self.extractor.clear_selection()
        self.screen.hold_scrum_bot(bot_id)
        self.screen.on_scrum_selection_changed()


def venue_of_ask(method: str, params: dict) -> str:
    """The exchange one ask names, under any name in ``VENUE_KEYS``."""
    del method
    for name in VENUE_KEYS:
        found = params.get(name)
        if found:
            return str(found)
    return ""


def host_script(built: dict, venues: Optional[dict] = None) -> str:
    """The page's own glue: the models, the venues, and the panel to open."""
    return _HOST_SOURCE % {
        "models": json.dumps(built, ensure_ascii=True),
        "ivp": json.dumps(PANEL_METHOD, ensure_ascii=True),
        "log": json.dumps(LOG_METHOD, ensure_ascii=True),
        "log_document": json.dumps(LOG_DOCUMENT_FIELD, ensure_ascii=True),
        "log_lines": json.dumps(LOG_LINES_FIELD, ensure_ascii=True),
        "tab": json.dumps(TAB_METHOD, ensure_ascii=True),
        "forgets": json.dumps(MODULE_FORGETS, ensure_ascii=True),
        "venues": json.dumps(dict(venues or {}), ensure_ascii=True),
        "setters": json.dumps(venue_setters(), ensure_ascii=True),
        "design": json.dumps([token_surface.METHOD, DESIGN_SETTER], ensure_ascii=True),
        "keys": json.dumps(list(VENUE_KEYS), ensure_ascii=True),
        "globals": json.dumps(module_globals(), ensure_ascii=True),
        "name": json.dumps(module_name(), ensure_ascii=True),
        "roster": json.dumps(list(roster()), ensure_ascii=True),
        "root": json.dumps(PANEL_ROOT_ID, ensure_ascii=True),
        "asset": json.dumps("data-asset", ensure_ascii=True),
        "row": json.dumps('[data-part="row"]', ensure_ascii=True),
        "spaces": json.dumps(list(TABLE_SPACES), ensure_ascii=True),
        "prefix": json.dumps(ACTION_PREFIX, ensure_ascii=True),
    }


def log_request(
    action: str, message: str = "", level: Any = None, kind: Any = None
) -> Optional[dict]:
    """The ``status_log.lines`` request one Trading Gate Activity call makes."""
    if action == "log":
        return {"messages": [{"message": message, "level": level, "kind": kind}]}
    if action == "force_log":
        return {
            "messages": [
                {"message": message, "level": level, "force": True, "kind": kind}
            ]
        }
    if action == "notice":
        return {"notices": [message]}
    if action == "pause":
        return {"paused": True}
    if action == "resume":
        return {"paused": False}
    return None


def votes_script(payload: dict) -> str:
    """The one JS statement handing the page a fresh voting-panel payload."""
    return (
        "window.acervatorPaperTradingPage.votes("
        + json.dumps(dict(payload or {}), ensure_ascii=True)
        + ");"
    )


def models_script(fresh: dict) -> str:
    """The one JS statement handing the page a fresh payload per method."""
    return (
        "window.acervatorPaperTradingPage.holdModels("
        + json.dumps(dict(fresh or {}), ensure_ascii=True)
        + ");"
    )


def push_script(venues: dict) -> str:
    """The one JS statement handing the page a fresh payload for each venue;
    ``ensure_ascii=True`` escapes U+2028 and U+2029, which are legal inside a
    JSON string and are JavaScript line terminators."""
    return (
        "window.acervatorPaperTradingPage.hold("
        + json.dumps(dict(venues or {}), ensure_ascii=True)
        + ");"
    )


def panel_html(built: dict, venues: Optional[dict] = None, theme: object = None) -> str:
    """The whole Paper page as one string, with no network fetch;
    ``STYLE_ASSETS`` is inlined into the page head."""
    return page_html(
        STYLE_ASSETS, (), page_body(), theme, (host_script(built, venues),)
    )


if _HAS_WEBENGINE:

    class PaperTradingPage(QWebEnginePage):
        """Routes the page's ``acervator-paper:`` console lines to its owner."""

        def __init__(self, owner) -> None:
            """Hold ``owner`` as the widget that answers the page."""
            super().__init__(owner)
            self._owner = owner

        def javaScriptConsoleMessage(self, level, message, line, source) -> None:
            """Hand a bridge ask to the owner and drop every other line."""
            del level, line, source
            if message.startswith(ACTION_PREFIX):
                self._owner.run_action(message[len(ACTION_PREFIX) :])
            elif message.startswith(indicator_panel_surface.FIT_PREFIX):
                self._owner.fit_selector(
                    message[len(indicator_panel_surface.FIT_PREFIX) :]
                )

    class PaperTradingTabReact(TabEdgeMixin, QWidget):
        """The Paper tab, drawn by Live's ``trading_tab.js`` and its child modules over Paper's own models."""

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
            theme: object = None,
            api_log: Optional[APIInteractionLog] = None,
            exchange: Optional[PaperExchange] = None,
        ) -> None:
            """Hold the fleet source, the API log and the ``PaperExchange`` the tab's view models are built from."""
            super().__init__(parent)
            self.setObjectName(ACCESSIBLE_NAME)
            self.setAccessibleName(ACCESSIBLE_NAME)
            self._fleet_source = (
                fleet_source if fleet_source is not None else PaperFleetSource()
            )
            self._api_log = api_log if api_log is not None else APIInteractionLog()
            self._exchange = (
                exchange
                if exchange is not None
                else PaperExchange(api_log=self._api_log)
            )
            self._bot_manager = PaperBotManager(self._fleet_source)
            from ..widgets.coin_held_box import CoinHeldBox

            self._fleet_source.on_held = CoinHeldBox(self).add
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
            self._theme = theme
            self._state = tab_surface.PaperTradingTabState()
            self._log = PaperStatusLogModel()
            self._panel = indicator_panel_surface.IndicatorPanelModel()
            self._models: dict = {}
            self._votes: dict = {}
            self._venues: dict = {}
            self._authorized: Any = tab_surface.no_authorized
            self._asset_class = class_filter_surface.active()
            self._state.layer = self._asset_class
            self._venue_models: dict = {}
            self._waiting: dict = {}
            self._news_started = False
            self._tab_edges: list = []
            self._main_tab_height: Optional[float] = None
            self._main_bar: Any = None
            self._header_anchors: dict = {}
            self._page_ready = False
            self._web: Any = None
            self._layout = QVBoxLayout(self)
            self._layout.setContentsMargins(0, 0, 0, 0)
            self._layout.setSpacing(0)
            self.fleet_changed.connect(self._fleet_source.save)
            self.fleet_changed.connect(self._sync_exchange_tabs)
            self._sync_exchange_tabs()
            self.apiEntryLogged.connect(self._on_api_event)
            self._api_log.add_listener(self._cross_api_event)
            self.feedRead.connect(self._on_feed_read)
            self.run_line.connect(self.log)
            self.run_line.connect(lambda _line, _level: self._feed_votes())
            self.run_trade.connect(self._take_trade)
            self.run_finished.connect(self._take_paper_run)
            self.run_figures.connect(self._take_figures)
            self.bot_stats.connect(self._take_bot_stats)
            self._stats_redraw_timer = QTimer(self)
            self._stats_redraw_timer.setSingleShot(True)
            self._stats_redraw_timer.setInterval(tab_surface.STATS_REDRAW_MS)
            self._stats_redraw_timer.timeout.connect(self._redraw_stats)
            self._pull_rate_timer = QTimer(self)
            self._pull_rate_timer.setInterval(venue_surface.PULL_RATE_INTERVAL_MS)
            self._pull_rate_timer.timeout.connect(self._update_pull_rate_lines)
            self._pull_rate_timer.start()
            # Polls StatusLogModel.health_stats() every 60s on the GUI thread.
            self._activity_log_watchdog_state = WatchdogState()
            self._activity_log_watchdog_timer = QTimer(self)
            self._activity_log_watchdog_timer.timeout.connect(
                self._activity_log_watchdog
            )
            self._activity_log_watchdog_timer.start(WATCHDOG_INTERVAL_MS)

        @property
        def page_ready(self) -> bool:
            """True once ``_on_load_finished`` has seen a successful load."""
            return self._page_ready

        def panel_view(self):
            """The web view the tab draws in, or None before the first show."""
            return self._web

        def models(self) -> dict:
            """A copy of the models the page was built from, empty before that."""
            return dict(self._models)

        def venue_payloads(self) -> dict:
            """A copy of the payload each venue last published."""
            return dict(self._venue_models)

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
            """The header strip's figures, ``strip_aggregate`` over the held fleet and the runner's ledger figures, with ``zone_figures`` and ``fleet_coin_rates``."""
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
            """Every ``PaperTrade`` the run in flight or last finished handed ``run_trade``, in fill order."""
            return list(self._fills)

        def api_log(self) -> APIInteractionLog:
            """The host's own API log; every entry it records reaches the pane."""
            return self._api_log

        def exchange(self) -> PaperExchange:
            """The host's ``PaperExchange``, recording every venue call on ``api_log``."""
            return self._exchange

        def set_connector_source(self, connectors: Any, schedule: Any) -> None:
            """Hand ``exchange()`` the window's signed-in connectors through ``connectors`` and its ``schedule`` that runs a coroutine on the window's loop."""
            self._exchange.set_connector_source(connectors, schedule)

        def set_authorized_source(self, authorized: Any) -> None:
            """Hand +Exchange ``authorized``, the window's function answering the authorized exchange ids for one class."""
            self._authorized = authorized

        def exchange_count(self) -> int:
            """How many venues ``add_exchange_tab`` has seated; EXCH reads it."""
            return len(self._venues)

        def _toggle_run(self) -> None:
            """Start Run, or Stop Run while a run is up."""
            if self.run_running():
                self._stop_paper_run()
            else:
                self._start_paper_run()

        def _start_paper_run(self) -> None:
            """Start Run: ``paper_run.start`` over the held fleet, one ``PaperRunner`` on the ``RUN_THREAD_NAME`` thread, the started line, and the run button redrawn Stop.

            A fleet holding no record writes ``RUN_NO_BOT_TEXT`` and starts nothing.
            """
            bots = self._fleet_source.bots()
            if not bots:
                self.log(tab_surface.RUN_NO_BOT_TEXT, "warning")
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
            self.log(
                tab_surface.run_started_line(
                    len(bots),
                    len(tab_surface.running_bot_ids(bots)),
                    run.ledger.fleet_target_usd,
                ),
                "success",
            )
            self._relabel_run(True)

        def _stop_paper_run(self) -> None:
            """Stop Run: ``RUN_STOPPING_TEXT`` and the event the runner reads before each tick; ``run_finished`` follows from the thread."""
            self.log(tab_surface.RUN_STOPPING_TEXT, "warning")
            if self._runner is not None:
                self._runner.stop()

        def _drop_run(self) -> bool:
            """End the paper run that is up for a Reset or a load: the runner stops at the tick reached and is held as ``_dropped_runner``, so its late figures, stats and wires leave the fleet as it is; answers whether a run was ended."""
            runner = self._runner
            if runner is None or not runner.running() or runner is self._dropped_runner:
                return False
            self._dropped_runner = runner
            runner.stop()
            return True

        def _take_paper_run(self, run: PaperRun) -> None:
            """The runner's end on the GUI thread: the final figures held, the run's wires saved, ``run_ended_line`` written and the run button redrawn Start; the run of ``_dropped_runner`` holds no figure and writes no wire."""
            dropped = self._dropped_runner
            if dropped is not None and run is dropped.run:
                self._dropped_runner = None
                self._figures = {}
            else:
                self._figures = run.figures()
                self._hold_run_wires()
            self.log(tab_surface.run_ended_line(run), "info")
            self._relabel_run(False)

        def _relabel_run(self, running: bool) -> None:
            """Draw ``run_seat`` of ``running`` on every venue page's run button."""
            for venue in self._venues.values():
                venue.running = running
            self._venue_published()

        def _hold_run_wires(self) -> dict:
            """Take the runner's wire manager onto the fleet through ``hold_wire_manager`` and ``save`` it; answers the row counts held."""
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
            """Hold one fill the runner posted, and paint its ``fill_line`` at ``fill_stamp``."""
            self._fills.append(trade)
            self._log.log_at(
                tab_surface.fill_stamp(trade),
                tab_surface.fill_line(trade),
                tab_surface.FILL_LINE_LEVEL,
                tab_surface.FILL_LINE_KIND,
            )
            self.show_models({LOG_METHOD: log_payload(self._log)})

        def _take_bot_stats(self, snapshot: Any) -> None:
            """Write one ``BotStatsSnapshot`` into the held record through ``PaperFleetSource.write_stats`` on the GUI thread.

            A ``running`` or ``stopped`` mark moves the bot through ``PaperBotManager`` and redraws at once; every other snapshot arms ``_stats_redraw_timer``. A snapshot from ``_dropped_runner`` is dropped.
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
                    self.log(tab_surface.bot_running_line(bot_id), "success")
                    self.log(tab_surface.bot_opened_line(snapshot), "info")
                    self._redraw_stats()
                    return
                if snapshot.state == paper_run.STOPPED_STATE:
                    self._bot_manager.stop(bot_id)
                    self.log(tab_surface.bot_stopped_line(bot_id), "info")
                    self.log(tab_surface.bot_ended_line(snapshot), "info")
                    self._redraw_stats()
                    return
            except KeyError:
                logger.debug("paper stats for %s dropped: no record held", bot_id)
                return
            if not self._stats_redraw_timer.isActive():
                self._stats_redraw_timer.start()

        def _redraw_stats(self) -> None:
            """Push the rows through ``refresh_bots`` and the panel through ``_feed_votes``, after ``_refresh_states``."""
            self._stats_redraw_timer.stop()
            self._refresh_states()
            self.refresh_bots()
            self._feed_votes(self._panel.selected_bot_id)

        def _read_states(self) -> dict:
            """The state per held ``bot_id`` as of the last ``_refresh_states``, the map the runner reads."""
            return self._states

        def _refresh_states(self) -> dict:
            """Rebuild ``_states`` from ``PaperBotManager.bots`` on the GUI thread."""
            self._states = {bot.bot_id: bot.state for bot in self._bot_manager.bots()}
            return self._states

        def _update_pull_rate_lines(self) -> None:
            """Rewrite each venue's data pool line from ``PaperExchange.pull_rate_summary`` and push the venues."""
            if not self._venues:
                return
            for venue in self._venues.values():
                venue.screen.update_pull_rate_label()
            self._venue_published()

        def _news_model(self) -> dict:
            """The news strip's payload, started against its feeds on the first ask."""
            if self._news_started:
                return ticker_surface.view_model({})
            self._news_started = True
            from ..react_exchange_tab import bind_news_transport

            bind_news_transport()
            return ticker_surface.view_model({"start": True})

        def _add_exchange(self) -> None:
            """+Exchange, one turn later: a page opened inside the page's console callback never finishes loading."""
            QTimer.singleShot(0, self._choose_venue)

        def _choose_venue(self) -> None:
            """List ``add_venue_options`` over ``_authorized`` for the active class, hold the chosen venue, and read it once."""
            key = asset_class_surface.normalise(self._asset_class)
            if not asset_class_surface.add_exchange_enabled(key):
                self.log(asset_class_surface.class_state(key)["note"], "warning")
                return
            authorized = list(self._authorized(key))
            options = tab_surface.add_venue_options(
                key, self._fleet_source.exchanges(), authorized
            )
            if not options:
                line = tab_surface.empty_choice_line(key, authorized)
                self.log(line, "warning")
                logger.info(line)
                return
            logger.info(tab_surface.offered_line(key, options))
            dialog = PaperExchangeChoiceDialog(options, self)
            if dialog.exec() != QDialog.Accepted or not dialog.chosen():
                self.log(tab_surface.ADD_VENUE_CANCELLED_TEXT, "warning")
                return
            chosen = dialog.chosen()
            self._fleet_source.add_venue(chosen)
            line = tab_surface.add_venue_line(chosen, self._exchange.route(chosen))
            self.log(line, "success")
            logger.info(line)
            self._sync_exchange_tabs()
            self._read_added_venue(chosen)

        def _create_fleet(self, exchange_id: str = "") -> None:
            """+Fleet, one turn later, off the page's console callback."""
            QTimer.singleShot(0, lambda: self._open_fleet_menu(exchange_id))

        def _open_fleet_menu(self, exchange_id: str = "") -> None:
            """Live's fleet menu over the paper fleet on ``exchange_id``, with Load Live Fleet beside Create."""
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
                asset_class_surface.normalise(self._asset_class),
                defaults=wizard_surface.stored_defaults(),
                statuses=self._fleet_source.statuses(),
                preset_names=store.names(),
                extra_buttons=[LOAD_LIVE_FLEET_BUTTON],
            )
            try:
                menu_class = surface_class(FLEET_MENU)
            except Exception as exc:
                logger.warning(
                    "React fleet menu did not import, so Qt draws it: %s", exc
                )
                from ..fleet_menu import FleetMenuDialog

                menu_class = FleetMenuDialog
            menu = menu_class(
                model,
                self,
                theme=self._theme,
                on_create=lambda held: self._make_fleet(held, store),
                on_extra=self._fleet_extra,
            )
            try:
                menu.exec()
            finally:
                menu.deleteLater()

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
                self.log(
                    FLEET_REFUSED_FORMAT.format(
                        venue=model.exchange_name, line=model.outcome_lines[-1]
                    ),
                    "warning",
                )
            model.finish()
            if model.made:
                self.fleet_changed.emit()
            self.log(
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

            A ``load_refusal`` line loads nothing. A load that copies a bot ends the paper run through ``_drop_run``, and its venue reads are held in ``_load_reads``. One ``load_live_fleet_line`` reaches the Trading Gate Activity and the log, and the file read is never written.
            """
            found = self._fleet_source.path()
            refusal = tab_surface.load_refusal(
                self._load_reads, self._dropped_runner is not None
            )
            if refusal:
                self.log(refusal, "warning")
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
                    self.log(line, "warning")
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
            self.log(line, "success" if answer["copied"] else "warning")
            logger.info(line)
            self.fleet_changed.emit()
            venues: dict = {}
            for bot in answer["copied"]:
                venues.setdefault(bot.exchange_id, []).append(bot.symbol)
            reads = [
                self._read_feed(venue, symbols)
                for venue, symbols in sorted(venues.items())
            ]
            self._load_reads = [one for one in reads if one is not None]
            return answer

        def _reset_fleet(self) -> None:
            """Reset, one turn later, off the page's console callback."""
            QTimer.singleShot(0, self._clear_fleet)

        def _clear_fleet(self) -> None:
            """After Live's Delete box shape under ``RESET_BOX_TITLE``, end the paper run through ``_drop_run``, drop every paper bot, wire and venue through ``PaperFleetSource.clear``, write ``reset_line`` and fire ``fleet_changed``.

            An empty fleet writes ``RESET_NOTHING_TEXT``, and No writes ``RESET_CANCELLED_TEXT``; neither clears.
            """
            held = self._fleet_source.bots()
            venues = self._fleet_source.exchanges()
            if not held and not venues:
                self.log(tab_surface.RESET_NOTHING_TEXT, "warning")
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
                self.log(tab_surface.RESET_CANCELLED_TEXT, "warning")
                logger.info(tab_surface.RESET_CANCELLED_TEXT)
                return
            run_ended = self._drop_run()
            self._fleet_source.clear()
            self._zone_counts = {}
            self._figures = {}
            line = tab_surface.reset_line(held, venues, run_ended)
            self.log(line, "warning")
            logger.info(line)
            get_sound_engine().play_state_change()
            self.fleet_changed.emit()

        def push_to_paper(self, candidate: Any) -> dict:
            """Spawn the paper bots one pushed Market Inspector candidate names through ``PaperFleetSource.push_candidate``.

            Answers its ``{"held", "wires", "wired", "venue", "symbols", "refused"}``, and a push that lands redraws the venues and reads the pushed symbols.
            """
            answered = self._fleet_source.push_candidate(candidate)
            refusal = str(answered.get("refused") or "")
            if refusal:
                self.log(refusal, "warning")
                return answered
            self.log(
                push_spawned_line(answered.get("symbols"), answered.get("venue")),
                "success",
            )
            if int(answered.get("wires") or 0):
                self.log(push_wired_line(answered.get("wired")), "success")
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
            self.log(text, level)
            logger.info(text)

        def show_models(self, fresh: Any) -> bool:
            """Hold one payload per bridge method and draw them on the page; a page built later opens on what the tab last held."""
            held = {str(name): body for name, body in dict(fresh or {}).items() if body}
            if not held:
                return False
            self._models.update(held)
            if not (self._page_ready and self._web is not None):
                self._waiting = status_log_surface.waiting_models(
                    self._waiting, held, LOG_METHOD
                )
                return True
            self._web.page().runJavaScript(models_script(held))
            return True

        def show_votes(self, payload: Any) -> bool:
            """Hold one voting-panel payload and draw it on the page."""
            held = dict(payload or {})
            if not held:
                return False
            self._votes = held
            return self.show_models({PANEL_METHOD: held})

        def show_log_call(
            self,
            action: str,
            message: str = "",
            level: Any = None,
            kind: Any = None,
        ):
            """Apply one Trading Gate Activity call to the tab's log and draw its lines."""
            asked = log_request(action, message, level, kind)
            if asked is None:
                return False
            return self.show_models({LOG_METHOD: log_payload(self._log, asked)})

        def show_tab(self, asked: Any = None) -> bool:
            """Apply ``asked`` to the tab state and draw Live's tab model of it on the page."""
            return self.show_models({TAB_METHOD: self._state.view_model(asked)})

        def add_exchange_tab(self, exchange_id: str, display_name: str) -> None:
            """Seat one venue's models and draw its page in the layer stack."""
            if exchange_id in self._venues:
                return
            layers = live_tab.exchange_layers(exchange_id)
            venue = PaperVenue(
                exchange_id,
                display_name,
                self._exchange,
                asset_class=layers[0] if layers else self._asset_class,
                status_log=self,
                on_run=self._toggle_run,
                on_reset=self._reset_fleet,
                on_bot_clicked=self._on_bot_detail,
                on_bot_fire=self._on_bot_fire,
                on_new_bot=self._create_bot,
                on_new_fleet=self._create_fleet,
                on_add_exchange=self._add_exchange,
                on_bot_cmd=self._on_bot_command,
                on_fleet_cmd=self._global_bot_cmd,
                on_bot_selected=self._on_bot_row_selected,
            )
            venue.running = self.run_running()
            self._venues[exchange_id] = venue
            self._state.seat(exchange_id, display_name)
            self._venue_published()
            self.show_tab({})

        def refresh_bots(self) -> int:
            """Hand every seated venue its rows from ``PaperFleetSource.statuses`` with ``with_counts``, and push the fleet; answers the rows handed out."""
            from ...trading.zone_phase import with_counts

            handed = 0
            for eid, venue in list(self._venues.items()):
                statuses = class_filter_surface.bots_of_class(
                    self._fleet_source.statuses(eid), self._asset_class
                )
                venue.update_bots(with_counts(statuses, self._zone_counts))
                handed += len(statuses)
            self._venue_published()
            return handed

        def refresh_privacy_widgets(self) -> None:
            """Redraw every venue's privacy dots and the rows after the window's Privacy Mode press."""
            for venue in self._venues.values():
                venue.refresh_privacy()
            self.refresh_bots()
            self._feed_votes()

        def set_asset_class(self, name) -> tuple:
            """Hold ``name`` as the class this tab shows and redraw the page on that layer.

            Answers the rows ``refresh_bots`` kept for ``name`` and the rows ``PaperFleetSource.statuses`` holds in all.
            """
            self._asset_class = class_filter_surface.normalise(name)
            self.show_tab({"layer": self._asset_class})
            return (self.refresh_bots(), len(self._fleet_source.statuses()))

        def class_venues(self, name: Any = None) -> list:
            """The venue ids this host has seated that serve one asset class."""
            key = class_filter_surface.normalise(
                self._asset_class if name is None else name
            )
            return class_filter_surface.venues_of_class(list(self._venues), key)

        def refresh_votes(self) -> dict:
            """Hand the panel model the fleet's statuses, its own rate snapshot and the selected bot's reading, then draw it."""
            statuses = self._fleet_source.statuses()
            self._panel.set_bots(statuses)
            self._panel.set_rates(rate_fields(tab_surface.rate_snapshot(statuses)))
            return self._feed_votes(self._panel.selected_bot_id)

        def _on_bot_row_selected(self, bot_id: str) -> str:
            """Draw the pressed bot on the Paper Trader's own panel model; empty on a second press of one row."""
            chosen = self._panel.select_bot(str(bot_id or ""))
            self._feed_votes(chosen)
            return chosen

        def _timing_reading(self, bot_id: str) -> Optional[dict]:
            """``bot_id``'s Timing row reading from ``zone_state_for``, its ``state_zone_phase`` and its ZONE count."""
            from ...trading.zone_phase import bot_count, state_zone_phase

            state = tab_surface.zone_state_for(self.run(), bot_id)
            return indicator_panel_surface.timing_reading(
                bot_id,
                state,
                state_zone_phase(state) if state is not None else None,
                bot_count(self._fleet_source.statuses(), self._zone_counts, bot_id),
            )

        def _feed_votes(self, bot_id: str = "") -> dict:
            """Draw ``bot_id``'s, or the selected bot's, newest paper check votes on the panel model, else ``ivp_feed``'s cause, and push it."""
            chosen = str(bot_id or self._panel.selected_bot_id or "")
            self._panel.set_timing(self._timing_reading(chosen))
            run = self.run()
            bot = self._fleet_source.bot_for(chosen) if chosen else None
            votes = tab_surface.votes_for(run, bot)
            if votes and bot is not None:
                self._panel.set_summary(votes, bot.symbol)
                feed: dict = {"cause": "", "votes": votes}
            else:
                refusal = run.refusals.get(chosen, "") if run is not None else ""
                feed = tab_surface.ivp_feed(bot, refusal)
                cause = str(feed.get("cause") or "")
                message = (
                    describe_no_data_cause(cause, feed.get("detail"))
                    if cause
                    else str(feed.get("reason") or "")
                )
                self._panel.show_no_data(message, cause)
            for _frame in range(settled_frames()):
                self._panel.bars_a.step()
                self._panel.bars_b.step()
            self.show_votes(panel_payload(self._panel))
            return feed

        def _create_bot(
            self,
            exchange_id: str = "",
            defaults_override: Optional[dict] = None,
        ) -> None:
            """Open the wizard one turn later, off the page's console callback."""
            QTimer.singleShot(
                0, lambda: self._open_bot_wizard(exchange_id, defaults_override)
            )

        def _open_bot_wizard(
            self,
            exchange_id: str = "",
            defaults_override: Optional[dict] = None,
        ) -> None:
            """Open the Paper Trader's Bot Creation Wizard over the seated venues and hand its config to ``PaperFleetSource.create``.

            ``defaults_override`` merges over the stored defaults, and no pre-flight, ``ScrummingBot`` or bot manager runs.
            """
            self.show_log_call(
                "log", wizard_surface.OPENING_FORMAT.format(exchange_id=exchange_id)
            )
            from ..main_tabs.bot_wizard_surface import asked_venue_first

            wizard_class = surface_class(PAPER_BOT_WIZARD)
            exchanges = asked_venue_first(
                wizard_surface.seated_exchanges(self._venues), exchange_id
            )
            defaults = wizard_surface.stored_defaults()
            if defaults_override:
                defaults = {**defaults, **defaults_override}
            markets = wizard_surface.venue_markets(self._exchange, self._venues)
            wizard = wizard_class(
                exchanges,
                defaults,
                self,
                theme=self._theme,
                markets=markets,
                timeframes=wizard_surface.venue_timeframes(exchanges),
            )
            try:
                accepted = wizard.exec() == wizard.DialogCode.Accepted
                config = wizard.get_bot_config() if accepted else {}
            finally:
                # The dialog's QWebEngineView is deleted on this thread by the
                # event loop; a worker thread's garbage collection would abort.
                wizard.deleteLater()
            if not accepted:
                self.show_log_call("log", wizard_surface.CANCELLED_TEXT, "warning")
                return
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
                    self.show_log_call(
                        "log",
                        wizard_surface.REFUSED_FORMAT.format(reason=reason),
                        "error",
                    )
                    return
            try:
                bot = self._fleet_source.create(config)
            except (ValueError, TypeError) as exc:
                self.show_log_call(
                    "log", wizard_surface.REJECTED_FORMAT.format(error=exc), "error"
                )
                logger.error("Paper bot creation rejected: %s", exc)
                return
            self.show_log_call("log", wizard_surface.created_line(bot), "success")
            self.fleet_changed.emit()

        def _on_bot_fire(self, bot_id: str) -> None:
            """Manual Fire on a paper bot: ask ``PaperFleetSource`` to ``fire`` and log the refusal."""
            try:
                self._fleet_source.fire(bot_id)
            except SendRefused as exc:
                self.show_log_call(
                    "log", f"Fire on {bot_id[:8]} failed: {exc}", "error"
                )

        def log(
            self, message: str, level: str = "info", kind: str | None = None
        ) -> None:
            """One Trading Gate Activity line through ``show_log_call``, the ``log`` a venue's ``ExchangeTabModel`` calls."""
            self.show_log_call("log", message, level, kind)

        def _notify(self, message: str, level: str) -> None:
            """Write the window notification's line, ``notification_line``, as a notice through ``show_log_call``."""
            self.show_log_call("notice", tab_surface.notification_line(message, level))

        def set_activity_paused(self, paused: bool) -> bool:
            """Pause or resume the tab's log and set the toggle's caption; answers ``_log.paused``."""
            wanted = bool(paused)
            if wanted != self._log.paused:
                self.show_log_call("pause" if wanted else "resume")
            if wanted != self._state.activity_paused:
                self.show_tab({tab_surface.ACTIVITY_PAUSED_PARAM: wanted})
            return self._log.paused

        def set_api_paused(self, paused: bool) -> bool:
            """Pause or resume the state's ``ApiPauseBuffer`` and set the toggle's caption; answers its ``paused``."""
            wanted = bool(paused)
            if wanted != self._state.api_buffer.paused:
                self.show_tab({tab_surface.API_PAUSED_PARAM: wanted})
            return self._state.api_buffer.paused

        def _cross_api_event(self, entry: dict) -> None:
            """The ``api_log()`` listener: emit ``apiEntryLogged``, which Qt queues onto the GUI thread."""
            self.apiEntryLogged.emit(entry)

        def _on_api_event(self, entry: dict) -> None:
            """Push one ``api_log()`` entry to the page as Live's block, refusing a call off the GUI thread."""
            current = threading.current_thread().name
            if tab_surface.api_event_off_thread(
                entry, "PaperTradingTabReact._on_api_event", current
            ):
                return
            self.show_tab({tab_surface.API_LINES_PARAM: [tab_surface.api_block(entry)]})

        def _activity_log_watchdog(self) -> None:
            """One tick of Live's Trading Gate Activity watchdog over the tab's ``StatusLogModel`` and ``PaperBotManager.bots``."""
            try:
                stats = self._log.health_stats()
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
                self.show_log_call("force_log", text, level)
                logger.log(logging.ERROR if level == "error" else logging.WARNING, text)

        def _on_bot_command(self, bot_id: str, command: str) -> None:
            """One command-bar press on ``bot_id`` over ``PaperBotManager``, with Live's lines, sounds and Delete box.

            ``fleet_changed`` fires when the state moved or the record left, and no venue is reached.
            """
            bot = self._bot_manager.get_bot(bot_id)
            if not bot:
                self.log(f"Bot {bot_id} not found.", "error")
                return

            sound = get_sound_engine()
            moved = False

            if command == "start":
                try:
                    moved = self._bot_manager.start(bot_id) != bot.state
                    self.log(f"✓ Bot {bot_id} RUNNING.", "success")
                    self._notify(f"Bot {bot_id} RUNNING", "success")
                    sound.play_state_change()
                except Exception as exc:  # noqa: BLE001 - Live's handler catches all
                    self.log(f"Failed to start bot {bot_id}: {exc}", "error")
                    sound.play_error()

            elif command == "pause":
                self.log(f"Pausing bot {bot_id}...", "info")
                try:
                    moved = self._bot_manager.pause(bot_id) != bot.state
                    self.log(f"Bot {bot_id} paused.", "warning")
                    self._notify(f"Bot {bot_id} PAUSED", "warning")
                    sound.play_state_change()
                except Exception as exc:  # noqa: BLE001 - Live's handler catches all
                    self.log(f"Failed to pause bot {bot_id}: {exc}", "error")

            elif command == "stop":
                self.log(f"Stopping bot {bot_id}...", "info")
                try:
                    moved = self._bot_manager.stop(bot_id) != bot.state
                    self.log(f"Bot {bot_id} stopped.", "info")
                    self._notify(f"Bot {bot_id} STOPPED", "info")
                    sound.play_state_change()
                except Exception as exc:  # noqa: BLE001 - Live's handler catches all
                    self.log(f"Failed to stop bot {bot_id}: {exc}", "error")

            elif command == "restart":
                try:
                    self._bot_manager.restart(bot_id)
                    moved = True
                    self.log(f"✓ Bot {bot_id} restarted.", "success")
                    self._notify(f"Bot {bot_id} RESTARTED", "success")
                    sound.play_state_change()
                except Exception as exc:  # noqa: BLE001 - Live's handler catches all
                    self.log(f"Failed to restart bot {bot_id}: {exc}", "error")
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
                    except (
                        Exception
                    ) as exc:  # noqa: BLE001 - Live's handler catches all
                        self.log(
                            f"Failed to stop bot {bot_id} before delete: {exc}.",
                            "error",
                        )
                    moved = self._bot_manager.unregister(bot_id)
                    self.log(f"Bot {bot_id} deleted.", "warning")
                    self._notify(f"Bot {bot_id} DELETED", "warning")
                    sound.play_state_change()

            if moved:
                self.fleet_changed.emit()

        def _global_bot_cmd(self, command: str) -> None:
            """One SHIFT press on the command bar: the named all-bots verb over ``PaperBotManager``, reaching no venue."""
            if command not in FLEET_VERBS:
                self.log(f"{command} is not a fleet command.", "error")
                return
            self.log(f"Executing {command} on all paper bots...", "info")
            sound = get_sound_engine()
            try:
                moved = getattr(self._bot_manager, command)()
            except Exception as exc:  # noqa: BLE001 - Live's handler catches all
                self.log(f"{command} failed: {exc}", "error")
                sound.play_error()
                return
            self.log(f"{command}: {moved} bot(s) moved.", "success")
            self._notify(f"{moved} paper bot(s): {command}", "success")
            sound.play_state_change()
            if moved:
                self.fleet_changed.emit()

        def _on_bot_detail(self, bot_id: str) -> None:
            """Open ``_open_bot_detail`` on the next event-loop turn, after the page's console callback returns."""
            QTimer.singleShot(0, lambda: self._open_bot_detail(bot_id))

        def _open_bot_detail(self, bot_id: str) -> None:
            """Open the Paper Trader's Bot Settings window for ``bot_id`` over its ``PaperBotView``, following Prev and Next."""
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
                rates = paper_scrum_surface.usd_rates(
                    self._fleet_source.statuses(bot.exchange_id)
                )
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

        def _drop_unlisted_exchange_tabs(self, listed: list) -> int:
            """Take off every venue whose id is not in ``listed``; the page draws the Get Started card again once a layer holds none."""
            kept = set(listed)
            gone = [eid for eid in self._venues if eid not in kept]
            for eid in gone:
                del self._venues[eid]
                self._state.unseat(eid)
            if gone:
                self._venue_published()
                self.show_tab({})
            return len(gone)

        def _sync_exchange_tabs(self) -> None:
            """Seat a venue for each exchange the fleet names and drop the rest, each captioned ``exchange_display_name``."""
            wanted = [str(eid) for eid in self._fleet_source.exchanges() if eid]
            for eid in wanted:
                self.add_exchange_tab(eid, exchange_display_name({"exchange_id": eid}))
            self._drop_unlisted_exchange_tabs(wanted)
            self._refresh_states()
            self.refresh_bots()
            self.refresh_votes()
            self.show_tab({})

        def run_action(self, payload: str) -> None:
            """Answer one ask the page wrote: the tab's pause, +Exchange and sub-tab presses, the log's pause, the panel's ``select_bot``, the news strip, and each venue's presses."""
            try:
                asked = json.loads(payload)
            except ValueError:
                logger.warning("The Paper page sent an ask that is not JSON")
                return
            method = str(asked.get("method") or "")
            params = asked.get("params")
            params = params if isinstance(params, dict) else {}
            if method == TAB_METHOD:
                wanted = params.get(tab_surface.ACTIVITY_PAUSED_PARAM)
                if wanted is not None:
                    self.set_activity_paused(bool(wanted))
                wanted = params.get(tab_surface.API_PAUSED_PARAM)
                if wanted is not None:
                    self.set_api_paused(bool(wanted))
                if params.get(live_tab.ADD_EXCHANGE_PARAM) is not None:
                    self._add_exchange()
                shown = params.get(EXCHANGE_PARAM)
                if shown is not None:
                    self.show_tab({EXCHANGE_PARAM: str(shown)})
            elif method == LOG_METHOD:
                wanted = params.get(tab_surface.LOG_PAUSED_PARAM)
                if wanted is not None:
                    self.set_activity_paused(bool(wanted))
            elif (
                method == PANEL_METHOD
                and params.get("action") == tab_surface.SELECT_BOT_ACTION
            ):
                chosen = self._panel.select_bot(
                    str(params.get(tab_surface.BOT_ID_PARAM) or "")
                )
                self._feed_votes(chosen)
            elif method == TICKER_METHOD:
                if any(params.get(name) is not None for name in TICKER_PRESS_PARAMS):
                    ticker_surface.view_model(params)
                    self._venue_published()
            elif method in (SCRUM_METHOD, EXTRACTOR_METHOD, VENUE_METHOD):
                venue = self._venues.get(venue_of_ask(method, params))
                if venue is not None and venue.answer(method, params):
                    self._venue_published()

        def showEvent(self, event) -> None:  # noqa: N802
            """Build the web view the first time the tab is shown."""
            super().showEvent(event)
            self.build_panel()

        def build_panel(self) -> None:
            """Create the tab's web view and load its page, once."""
            if self._web is not None:
                return
            self._models = models(self._state, self._log, self._panel)
            if self._votes:
                self._models[PANEL_METHOD] = self._votes
            self._waiting = {}
            self._venue_models = self._read_venues()
            self._web = QWebEngineView(self)
            self._web.setAccessibleName(ACCESSIBLE_NAME)
            self._web.setPage(PaperTradingPage(self))
            self._web.loadFinished.connect(self._on_load_finished)
            self._web.setHtml(panel_html(self._models, self._venue_models, self._theme))
            self._layout.addWidget(self._web, 1)

        def _read_venues(self) -> dict:
            """Each seated venue's payloads, keyed by the exchange it draws, with one news payload."""
            news = self._news_model()
            return {str(eid): venue.models(news) for eid, venue in self._venues.items()}

        def _venue_published(self) -> None:
            """Re-read every seated venue and push the fleet to the page."""
            self._venue_models = self._read_venues()
            if self._page_ready and self._web is not None:
                self._web.page().runJavaScript(push_script(self._venue_models))

        def _run(self, script: str) -> bool:
            """Run ``script`` on the page, or answer False before the page loads."""
            if not (self._page_ready and self._web is not None):
                return False
            self._web.page().runJavaScript(script)
            return True

        def _on_load_finished(self, ok: bool) -> None:
            self._page_ready = bool(ok)
            if not ok:
                logger.warning("The React Paper tab page failed to load")
                return
            self._venue_published()
            self._run_header_anchors()
            self._run_tab_edges()
            waited = dict(self._waiting)
            self._waiting = {}
            if waited:
                self._web.page().runJavaScript(models_script(waited))
            elif self._votes:
                self._web.page().runJavaScript(votes_script(self._votes))
