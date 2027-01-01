# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""The Live tab drawn by React inside ``QWebEngineView``.

``TradingTabReact`` asks ``trading_tab_surface`` for the tab and draws
``src/gui/web/trading_tab.js`` through the Electron shell's ``panel_host.js``,
so the page in the desktop window and the page in the shell run the same
module. ``trading_tab.js`` mounts ``indicator_panel.js``, ``status_log.js`` and
``exchange_tab.js`` into slots it keeps for them, so the voting panel, the
Trading Gate Activity and the venue page need no registration of their own.
``hold_venue`` takes one ``ExchangeTabReact``, whose ``published`` signal
carries each fresh fleet payload to the page. ``page_html`` inlines
``trading_tab.css``, ``exchange_tab.css`` and every script, so the page
fetches nothing.
"""

from __future__ import annotations

import json
import logging
import math
from typing import Any, Optional

from .main_tabs import bot_status_table_surface as scrum_surface
from .main_tabs import crypto_news_ticker_surface as ticker_surface
from .main_tabs import design_system_surface as token_surface
from .main_tabs import exchange_tab_surface as venue_surface
from .main_tabs import extractor_bot_table_surface as extractor_surface
from .main_tabs import indicator_panel_surface, status_log_surface, trading_tab_surface
from .react_history_panel import STYLE_SOURCE_ASSETS, page_html, read_asset
from .react_main_window import read_renderer_asset

try:
    from PySide6.QtCore import QTimer
    from PySide6.QtWebEngineCore import QWebEnginePage
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QVBoxLayout, QWidget

    _HAS_WEBENGINE = True
except ImportError:
    # Without WebEngine, TradingTabReact is never defined and its import
    # fails by name.
    _HAS_WEBENGINE = False

logger = logging.getLogger("acervator.gui.react_trading_tab")

ACCESSIBLE_NAME = "React Live Tab"

#: The element ``trading_tab.js`` draws the tab into.
PANEL_ROOT_ID = "panel-root"

#: The console line an ask carrying an action goes out on, and the key
#: that marks such an ask. A read is served from the page's own payload.
ASK_PREFIX = "acervator-ask:"
ACTION_PARAM = "action"

#: The renderer module the page draws.
PANEL_MODULE = "trading_tab.js"

#: The modules ``trading_tab.js`` mounts into its own slots. Order is load
#: order. ``exchange_tab.js`` mounts the four modules ahead of it.
CHILD_MODULES: tuple[str, ...] = (
    "status_log.js",
    "indicator_panel.js",
    "table_cells.js",
    "bot_status_table.js",
    "extractor_bot_table.js",
    "crypto_news_ticker.js",
    "exchange_tab.js",
)

#: The style sheets the page carries.
STYLE_ASSETS: tuple[str, ...] = ("trading_tab.css", "exchange_tab.css")

#: The global each module defines once it has run to its end.
MODULE_GLOBALS: dict[str, str] = {
    "design_tokens.js": "acervatorTokens",
    "theme_engine.js": "acervatorThemes",
    "shared_widgets.js": "acervatorWidgets",
    "header_strip.js": "acervatorHeader",
    "status_log.js": "acervatorLog",
    "indicator_panel.js": "acervatorIndicatorPanel",
    "table_cells.js": "acervatorCells",
    "bot_status_table.js": "acervatorBotTable",
    "extractor_bot_table.js": "acervatorExtractorTable",
    "crypto_news_ticker.js": "acervatorTicker",
    "exchange_tab.js": "acervatorExchangeTab",
    PANEL_MODULE: "acervatorTrading",
}

#: The setter each venue module publishes for the payload of its own method.
VENUE_SETTERS: dict[str, str] = {
    scrum_surface.METHOD: "acervatorSetBotTable",
    extractor_surface.METHOD: "acervatorSetExtractorTable",
    ticker_surface.METHOD: "acervatorSetTicker",
    venue_surface.METHOD: "acervatorSetExchangeTab",
}

#: The setter ``design_tokens.js`` publishes for the design-system payload.
DESIGN_SETTER = "acervatorSetTokens"

#: The global whose ``forget`` drops the one ask a module caches, by method.
MODULE_FORGETS: dict[str, str] = {
    indicator_panel_surface.METHOD: "acervatorIndicatorPanel",
    venue_surface.METHOD: "acervatorExchangeTab",
}

#: The request fields a venue module names its exchange under.
VENUE_KEYS: tuple[str, ...] = (
    venue_surface.EXCHANGE_ID_PARAM,
    scrum_surface.EXCHANGE_ID_PARAM,
    extractor_surface.EXCHANGE_ID_PARAM,
)

#: The selector of each space a bot table draws its own rows into.
TABLE_SPACES: tuple[str, ...] = (
    '[data-part="scrum-table"]',
    '[data-part="extractor-table"]',
)

#: The console line the page writes a privacy toggle on.
ACTION_PREFIX = "acervator-live:"

#: The console line the page writes its bot pane's right edge on, in page pixels.
EDGE_PREFIX = "acervator-edge:"

CELL_PRESS_REFUSED_LOG = "The Live page sent a cell press that names no row: %r"

#: The JS expression naming every module whose global reached the page.
LOADED_MODULES_JS = "window.acervatorTradingPage.modules().join(',')"

#: The JS expression naming each style sheet the page holds and its rule count.
LOADED_STYLES_JS = "JSON.stringify(window.acervatorTradingPage.styles())"

#: The JS expression counting the bot rows each table space really drew.
DRAWN_ROWS_JS = "JSON.stringify(window.acervatorTradingPage.rows())"

#: The JS expression naming the bot the voting panel is showing.
SHOWN_BOT_JS = 'window.acervatorIndicatorPanel.field("selected_bot_id")'

#: The scripts every page carries before the modules. Order is load order.
BASE_SCRIPT_ASSETS: tuple[str, ...] = (
    "vendor/react.production.min.js",
    "vendor/react-dom.production.min.js",
)

#: The panel host, read from ``desktop/renderer`` and inlined.
SHELL_SCRIPT = "panel_host.js"

#: The global a page carries the name of the module running now under.
NAME_GLOBAL = "acervatorInlinedModule"

#: The page ground. Every colour a part paints arrives on its own ``style``
#: attribute from the payload, so no rule here may set one on a part.
PAGE_STYLE = (
    "*{margin:0;padding:0;box-sizing:border-box}"
    "html,body{height:100%}"
    "body{background:var(--bg);color:var(--text);"
    'font:12px/1.4 "Segoe UI","Helvetica Neue",Arial,sans-serif}'
    f"#{PANEL_ROOT_ID}{{height:100%}}"
)

#: The JS expression naming every module that registered a panel.
DRAWN_MODULES_JS = "window.acervatorPanelHost.registered().join(',')"

#: The JS expression naming every panel the page refused to draw.
PANEL_FAULTS_JS = "JSON.stringify(window.acervatorPanelHost.faults())"

_NAMER_SOURCE = """(function (global) {
  "use strict";

  var host = global.acervatorPanelHost;
  var real = host.register;

  // Every module is inlined, so document.currentScript names no file.
  host.register = function (spec, called) {
    return real(spec, called || global.%(name_global)s || null);
  };
})(window);"""

_MARKER_SOURCE = "window.%(name_global)s = %(module)s;"

_HOST_SOURCE = """(function (global, doc) {
  "use strict";

  var MODELS = %(models)s;
  var IVP = %(ivp)s;
  var LOG = %(log)s;
  var TAB = %(tab)s;
  var PRESSES = %(presses)s;
  var PREFIX = %(prefix)s;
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
  var ACTION = %(action)s;
  var waiting = {};
  var nextAsk = 1;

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

  // PRESSES names the fields that make a call a press. A press goes out on
  // PREFIX. The voting panel's ACTION ask goes out on its own line and is
  // answered by its id. Every other call is answered from this page's payload.
  function isPress(method, params) {
    if (!params || !owns(PRESSES, method)) {
      return false;
    }
    return PRESSES[method].some(function (name) {
      return owns(params, name);
    });
  }

  global.acervator = {
    call: function (method, params) {
      if (isPress(method, params)) {
        global.console.log(
          PREFIX + JSON.stringify({ method: method, params: params })
        );
      }
      if (method === IVP && params && owns(params, ACTION)) {
        var id = nextAsk;
        nextAsk += 1;
        global.console.log(
          "%(ask)s" + JSON.stringify({ id: id, method: method, params: params })
        );
        return new Promise(function (resolve, reject) {
          waiting[id] = { resolve: resolve, reject: reject };
        });
      }
      return Promise.resolve(answer(method, params));
    }
  };

  global.acervatorLiveEdge = function (right) {
    global.console.log(%(edge)s + String(right));
  };

  global.acervatorTradingAnswer = function (id, model, refusal) {
    var held = waiting[id];
    delete waiting[id];
    if (!held) {
      return false;
    }
    if (refusal) {
      held.reject(new Error(refusal));
      return true;
    }
    held.resolve(model);
    return true;
  };

  // One fresh payload per bridge method. LOG appends its batch, TAB
  // replaces the tab's own model, and every other method drops the ask
  // its module caches so redraw() reads MODELS again.
  function holdModels(fresh) {
    Object.keys(fresh).forEach(function (method) {
      if (method === LOG) {
        var spool = global.acervatorLog;
        if (spool && typeof spool.take === "function") {
          spool.take(fresh[method]);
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

  global.acervatorTradingPage = {
    modules: modules,
    styles: styles,
    rows: rows,
    hold: hold,
    votes: votes,
    holdModels: holdModels
  };

  seat();
  global.acervatorTradingTabDrawn = global.acervatorPanelHost.open(
    NAME,
    doc.getElementById(ROOT)
  );
})(window, document);"""


def module_name(asset: str = PANEL_MODULE) -> str:
    """``asset`` without its ``.js`` suffix, which is the panel's own name."""
    return asset.rsplit(".", 1)[0]


def roster() -> tuple[str, ...]:
    """Every module the page carries, in load order.

    ``STYLE_SOURCE_ASSETS`` leads: ``trading_tab.js`` parses every Qt style
    sheet in its payload with ``header_strip.styleOf``.
    """
    return STYLE_SOURCE_ASSETS + CHILD_MODULES + (PANEL_MODULE,)


def models(live: Any = None, asked: Any = None) -> dict:
    """The view model of every bridge method the page's modules ask for.

    ``live`` is a ``desktop_bridge.LiveSystem``, ``bind_live`` builds the tab
    from the exchanges the running program is configured for, and ``asked``
    carries the layer and the two pause states a built tab already held.
    """
    tab = (
        trading_tab_surface.bind_live(live)
        if live is not None
        else trading_tab_surface.view_model
    )
    return {
        token_surface.METHOD: token_surface.view_model({}),
        trading_tab_surface.METHOD: tab(dict(asked or {})),
        status_log_surface.METHOD: status_log_surface.view_model({"whole": True}),
        indicator_panel_surface.METHOD: indicator_panel_surface.view_model({}),
    }


def venue_of_press(params: Any) -> str:
    """The exchange one press names, under any name in ``VENUE_KEYS``.

    The bot table names it ``for_exchange`` and the venue module names it
    ``exchange_id``, so a lookup under one name misses the other's presses.
    """
    held = params if isinstance(params, dict) else {}
    for name in VENUE_KEYS:
        found = held.get(name)
        if found:
            return str(found)
    return ""


def venue_models(venues: Any) -> dict:
    """Each venue page's own payloads, keyed by the exchange it draws.

    ``ExchangeTabReact.models`` already carries what ``update_bots`` last
    wrote, so the rows the Live page draws are the rows the window handed
    that venue.
    """
    found: dict = {}
    for exchange_id, venue in dict(venues or {}).items():
        read = getattr(venue, "models", None)
        if not callable(read):
            continue
        held = read()
        if held:
            found[str(exchange_id)] = held
    return found


def venue_setters() -> list:
    """Each venue bridge method beside the setter its own module publishes."""
    return [
        [method, VENUE_SETTERS[method]]
        for method in (
            scrum_surface.METHOD,
            extractor_surface.METHOD,
            ticker_surface.METHOD,
            venue_surface.METHOD,
        )
    ]


def module_globals() -> list:
    """Each module the page carries beside the global it defines when it runs."""
    return [[name, MODULE_GLOBALS[name]] for name in roster()]


def namer_script() -> str:
    """The shim that hands the panel host the name an inlined module lacks."""
    return _NAMER_SOURCE % {"name_global": NAME_GLOBAL}


def marker_script(asset: str) -> str:
    """The one statement naming the module whose script tag comes next."""
    return _MARKER_SOURCE % {
        "name_global": NAME_GLOBAL,
        "module": json.dumps(module_name(asset), ensure_ascii=True),
    }


def host_script(built: dict, venues: Optional[dict] = None) -> str:
    """The page's own glue: the models, the venues, and the panel to open."""
    return _HOST_SOURCE % {
        "models": json.dumps(built, ensure_ascii=True),
        "ask": ASK_PREFIX,
        "action": json.dumps(ACTION_PARAM, ensure_ascii=True),
        "ivp": json.dumps(indicator_panel_surface.METHOD, ensure_ascii=True),
        "log": json.dumps(status_log_surface.METHOD, ensure_ascii=True),
        "tab": json.dumps(trading_tab_surface.METHOD, ensure_ascii=True),
        "presses": json.dumps(trading_tab_surface.press_fields(), ensure_ascii=True),
        "prefix": json.dumps(ACTION_PREFIX, ensure_ascii=True),
        "edge": json.dumps(EDGE_PREFIX, ensure_ascii=True),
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
    }


def settled_frames() -> int:
    """The `step_bars` frames `ConfidenceBarsModel` takes to reach a target from zero.

    Read off `BARS_LERP_FACTOR` and `BARS_SETTLE_DELTA`.
    """
    surface = indicator_panel_surface
    return math.ceil(
        math.log(surface.BARS_SETTLE_DELTA) / math.log(1.0 - surface.BARS_LERP_FACTOR)
    )


def votes_payload(bots: Any, reading: Any = None) -> dict:
    """The voting panel payload after the fleet and the panel's own reading.

    ``IndicatorVotingPanel.panel_reading`` names the selection, the cells, the
    stored banner, the mask and the rate line, and
    ``indicator_panel_surface.view_model`` is the handler the Electron renderer
    asks, so the window and the shell draw one panel.
    """
    surface = indicator_panel_surface
    read = dict(reading or {})
    surface.view_model({"action": "set_bots", "bots": list(bots or [])})
    selected = str(read.get("selected_bot_id") or "")
    # An empty reading of the selection is a reading: it is what the panel
    # holds after a second press on one bot list row. ``set_bots`` keeps the
    # bot it already had, so the clear has to be sent.
    if "selected_bot_id" in read:
        surface.view_model({"action": "select_bot", "bot_id": selected})
    surface.view_model({"action": "set_masked", "masked": bool(read.get("masked"))})
    surface.view_model({"action": "set_timing", "timing": read.get("timing")})
    if "rates" in read:
        surface.view_model({"action": "set_rates", "snapshot": read.get("rates")})
    stored = read.get("stored")
    if stored:
        surface.view_model(
            {
                "action": "show_stored",
                "stored": stored,
                "when": read.get("when", ""),
                "age": read.get("age", ""),
                "message": read.get("message", ""),
            }
        )
        return surface.view_model({"action": "step_bars", "frames": settled_frames()})
    summary = read.get("summary")
    if summary:
        surface.view_model(
            {
                "action": "set_summary",
                "summary": summary,
                "symbol": read.get("symbol", ""),
            }
        )
        return surface.view_model({"action": "step_bars", "frames": settled_frames()})
    return surface.view_model(
        {
            "action": "show_no_data",
            "message": read.get("message", ""),
            "cause": read.get("cause", ""),
        }
    )


def log_request(
    action: str,
    message: str = "",
    level: Any = None,
    kind: Any = None,
    lights: Any = None,
) -> Optional[dict]:
    """The ``status_log.lines`` request one ``StatusLog`` call makes."""
    if action == "log":
        return {
            "messages": [
                {"message": message, "level": level, "kind": kind, "lights": lights}
            ]
        }
    if action == "force_log":
        return {
            "messages": [
                {
                    "message": message,
                    "level": level,
                    "force": True,
                    "kind": kind,
                    "lights": lights,
                }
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
        "window.acervatorTradingPage.votes("
        + json.dumps(dict(payload or {}), ensure_ascii=True)
        + ");"
    )


def models_script(fresh: dict) -> str:
    """The one JS statement handing the page a fresh payload per method."""
    return (
        "window.acervatorTradingPage.holdModels("
        + json.dumps(dict(fresh or {}), ensure_ascii=True)
        + ");"
    )


def push_script(venues: dict) -> str:
    """The one JS statement handing the page a fresh payload for each venue.

    ``ensure_ascii=True`` escapes U+2028 and U+2029, which are legal inside a
    JSON string and are JavaScript line terminators.
    """
    return (
        "window.acervatorTradingPage.hold("
        + json.dumps(dict(venues or {}), ensure_ascii=True)
        + ");"
    )


def edges_script(layout: dict) -> str:
    """The one JS statement handing ``exchange_tab.js`` one ``venue_layout`` in page pixels."""
    return (
        "window.acervatorExchangeTab && window.acervatorExchangeTab.setTabEdges("
        + json.dumps(dict(layout or {}), ensure_ascii=True)
        + ");"
    )


def row_edges_script(edges: Any, tab_height: Optional[float] = None) -> str:
    """The one JS statement handing ``trading_tab.js`` the main tabs' edges and one main tab's height in page pixels, for the exchange tab row."""
    return (
        "window.acervatorTrading && window.acervatorTrading.setTabEdges("
        + json.dumps(list(edges or []), ensure_ascii=True)
        + ","
        + json.dumps(tab_height)
        + ");"
    )


def main_tab_height_script() -> str:
    """The JS expression answering the React main bar's first tab height in that page's pixels, or null before the bar draws."""
    from .react_main_window import TABS_ID

    return (
        "(function(){var bar=window.acervatorTabBar;"
        "var tab=bar&&document.querySelector('#"
        + TABS_ID
        + " ['+bar.tabAttribute+']');"
        "return tab?tab.getBoundingClientRect().height:null;})()"
    )


def _tag(source: str) -> str:
    """``source`` wrapped in a script tag of its own."""
    return "<script>" + source + "</script>"


def answer_script(ask_id: Any, model: Any) -> str:
    """The statement that settles the ask ``ask_id`` with ``model``."""
    return (
        "window.acervatorTradingAnswer("
        + json.dumps(ask_id, ensure_ascii=True)
        + ","
        + json.dumps(model, ensure_ascii=True, default=str)
        + ",null);"
    )


def refusal_script(ask_id: Any, reason: str) -> str:
    """The statement that refuses the ask ``ask_id`` with ``reason``."""
    return (
        "window.acervatorTradingAnswer("
        + json.dumps(ask_id, ensure_ascii=True)
        + ",null,"
        + json.dumps(str(reason), ensure_ascii=True)
        + ");"
    )


def page_body() -> str:
    """The page's body: the root, the panel host, React, then every module.

    ``namer_script`` runs before any module, so a ``register`` call is given
    the name the module cannot read off its own inlined script tag.
    """
    parts = [
        "<style>" + PAGE_STYLE + "</style>",
        f'<div id="{PANEL_ROOT_ID}"></div>',
        _tag(read_renderer_asset(SHELL_SCRIPT)),
        _tag(namer_script()),
    ]
    for name in BASE_SCRIPT_ASSETS:
        parts.append(_tag(read_asset(name)))
    for name in roster():
        parts.append(_tag(marker_script(name)))
        parts.append(_tag(read_asset(name)))
    return "".join(parts)


def panel_html(built: dict, venues: Optional[dict] = None, theme: object = None) -> str:
    """The whole Live page as one string, with no network fetch.

    ``STYLE_ASSETS`` is inlined into the page head, so the tab's chrome
    reaches the browser without a stylesheet request.
    """
    return page_html(
        STYLE_ASSETS, (), page_body(), theme, (host_script(built, venues),)
    )


if _HAS_WEBENGINE:

    class LivePage(QWebEnginePage):
        """Routes the page's ``acervator-live:``, ``acervator-ask:`` and ``acervator-edge:`` lines."""

        def __init__(self, owner) -> None:
            """Hold ``owner`` as the widget that answers the page."""
            super().__init__(owner)
            self._owner = owner

        def javaScriptConsoleMessage(self, level, message, line, source) -> None:
            """Hand a press on after this callback, an ask and an edge now, and drop the rest.

            ``QTimer.singleShot`` lets a press open a modal window from the event loop.
            """
            del level, line, source
            if message.startswith(ACTION_PREFIX):
                press = message[len(ACTION_PREFIX) :]
                QTimer.singleShot(0, lambda: self._owner.run_action(press))
            elif message.startswith(ASK_PREFIX):
                self._owner.run_ask(message[len(ASK_PREFIX) :])
            elif message.startswith(EDGE_PREFIX):
                self._owner.show_bot_pane_edge(message[len(EDGE_PREFIX) :])
            elif message.startswith(indicator_panel_surface.FIT_PREFIX):
                self._owner.fit_selector(
                    message[len(indicator_panel_surface.FIT_PREFIX) :]
                )

    class TabEdgeMixin:
        """The tab-edge, main-bar and TA-IVP header placing a ``trading_tab.js`` host runs through its own ``_run``."""

        _web: Any
        _tab_edges: list
        _main_tab_height: Optional[float]
        _main_bar: Any
        _header_anchors: dict

        def _run(self, script: str) -> bool:
            """Answer False: a host class replaces ``_run`` with its page's own runner."""
            del script
            return False

        def show_tab_edges(self, edges: Any) -> bool:
            """Hold ``edges``, the main tabs' window x edges, and run ``_run_tab_edges``."""
            self._tab_edges = list(edges or [])
            return self._run_tab_edges()

        def _run_tab_edges(self) -> bool:
            """Hand the page ``venue_layout`` of ``_tab_edges`` moved into page pixels, and the edges and ``_main_tab_height`` for the exchange tab row."""
            if self._web is None:
                return False
            left = self._web.mapTo(self._web.window(), self._web.rect().topLeft()).x()
            zoom = self._web.zoomFactor() or 1.0
            page = [(edge - left) / zoom for edge in self._tab_edges]
            height = None
            if self._main_tab_height is not None:
                height = self._main_tab_height / zoom
            return self._run(
                edges_script(venue_surface.venue_layout(page))
                + row_edges_script(page, height)
            )

        def show_header_anchors(self, anchors: dict) -> bool:
            """Hold ``anchors``, the TA-IVP header's anchors in window pixels, and run ``_run_header_anchors``."""
            self._header_anchors = dict(anchors or {})
            return self._run_header_anchors()

        def _run_header_anchors(self) -> bool:
            """Hand the page's voting panel ``page_anchors`` of the held anchors."""
            if self._web is None or not self._header_anchors:
                return False
            left = self._web.mapTo(self._web.window(), self._web.rect().topLeft()).x()
            held = indicator_panel_surface.page_anchors(
                self._header_anchors, left, self._web.zoomFactor()
            )
            return self._run(
                indicator_panel_surface.panel_script(
                    MODULE_GLOBALS["indicator_panel.js"], "setAnchors", held
                )
            )

        def fit_selector(self, report: str) -> bool:
            """Draw the page's Bot selector at ``fitted_text_px`` of one ``FIT_PREFIX`` report."""
            size = indicator_panel_surface.fitted_text_px(report)
            if size is None:
                return False
            return self._run(
                indicator_panel_surface.panel_script(
                    MODULE_GLOBALS["indicator_panel.js"], "setSelectorPx", size
                )
            )

        def show_main_tab_height(self, height: Any) -> bool:
            """Hold ``height``, one main tab's height in window pixels, and run ``_run_tab_edges``."""
            held = indicator_panel_surface.as_finite_float(height)
            if held is None or held <= 0:
                return False
            self._main_tab_height = held
            return self._run_tab_edges()

        def follow_main_bar(self, view: Any) -> bool:
            """Read ``view``, the React main bar, for its tab height now and at each of its loads."""
            if view is None:
                return False
            if view is not self._main_bar:
                self._main_bar = view
                view.loadFinished.connect(self._read_main_tab_height)
            return self._read_main_tab_height()

        def _read_main_tab_height(self, _ok: bool = True) -> bool:
            """Run ``main_tab_height_script`` in ``_main_bar`` and hand its answer, in window pixels, to ``show_main_tab_height``."""
            view = self._main_bar
            if view is None:
                return False
            zoom = view.zoomFactor() or 1.0

            def take(height: Any) -> None:
                held = indicator_panel_surface.as_finite_float(height)
                if held is not None:
                    self.show_main_tab_height(held * zoom)

            view.page().runJavaScript(main_tab_height_script(), take)
            return True

    class TradingTabReact(TabEdgeMixin, QWidget):
        """The Live tab, drawn by ``trading_tab.js`` and its child modules.

        ``build_panel`` loads the page once, on the first show, so a window
        that never opens the tab pays for no web view. ``hold_venue`` takes
        one venue page, whose ``published`` signal pushes each fresh fleet.
        """

        def __init__(
            self,
            live: Any = None,
            parent: Optional[QWidget] = None,
            theme: object = None,
        ) -> None:
            """Hold ``live`` as the source the tab's view models are built from."""
            super().__init__(parent)
            self.setAccessibleName(ACCESSIBLE_NAME)
            self._live = live
            self._theme = theme
            self._models: dict = {}
            self._votes: dict = {}
            self._venues: dict = {}
            self._venue_models: dict = {}
            self._tab_request: dict = {}
            self._waiting: dict = {}
            self._votes_handler: Any = None
            self._edge_handler: Any = None
            self._tab_edges: list = []
            self._main_tab_height: Optional[float] = None
            self._main_bar: Any = None
            self._header_anchors: dict = {}
            self._window_presses: dict = {}
            self._page_ready = False
            self._web: Any = None
            self._layout = QVBoxLayout(self)
            self._layout.setContentsMargins(0, 0, 0, 0)
            self._layout.setSpacing(0)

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
            """A copy of the payload each venue page last published."""
            return dict(self._venue_models)

        def show_models(self, fresh: Any) -> bool:
            """Hold one payload per bridge method and draw them on the page.

            Every feed the window pushes into the Live tab arrives here, so a
            page built later still opens on what the window last held.
            """
            held = {str(name): body for name, body in dict(fresh or {}).items() if body}
            if not held:
                return False
            self._models.update(held)
            if not (self._page_ready and self._web is not None):
                self._waiting = status_log_surface.waiting_models(
                    self._waiting, held, status_log_surface.METHOD
                )
                return True
            self._web.page().runJavaScript(models_script(held))
            return True

        def set_votes_handler(self, handler: Any) -> None:
            """Take the callable that answers a voting-panel ask from the page.

            ``MainWindow._answer_votes`` is what the running window binds
            here; it applies the ask to the Qt panel and answers the payload
            the page then draws.
            """
            self._votes_handler = handler

        def set_edge_handler(self, handler: Any) -> None:
            """Take the callable ``show_bot_pane_edge`` hands the bot pane's right edge, in window pixels."""
            self._edge_handler = handler

        def show_bot_pane_edge(self, text: str) -> bool:
            """Map the page's bot pane right edge ``text`` to window pixels and hand it to ``_edge_handler``."""
            try:
                right = float(text)
            except ValueError:
                logger.warning("The React Live page sent an edge that is not a number")
                return False
            if not callable(self._edge_handler) or self._web is None:
                return False
            left = self._web.mapTo(self._web.window(), self._web.rect().topLeft()).x()
            self._edge_handler(left + round(right * self._web.zoomFactor()))
            return True

        def set_window_presses(self, presses: dict) -> None:
            """Take each ``trading.tab`` press field beside the callable that answers it.

            ``TradingTabMixin._wire_live_feeds`` binds the window's own handlers here.
            """
            self._window_presses = dict(presses)

        def run_ask(self, payload: str) -> None:
            """Answer one bridge ask the page reported and hand it back by id."""
            try:
                ask = json.loads(payload)
            except ValueError:
                logger.warning("The React Live page sent an ask that is not JSON")
                return
            ask_id = ask.get("id")
            try:
                answered = self._answer_ask(
                    str(ask.get("method") or ""), ask.get("params")
                )
            except Exception as exc:
                logger.warning("The React Live page ask was refused: %s", exc)
                self._run(refusal_script(ask_id, f"{type(exc).__name__}: {exc}"))
                return
            self._run(answer_script(ask_id, answered))

        def _answer_ask(self, method: str, params: Any) -> Any:
            """Apply one ask that names an action and answer the fresh payload.

            Only the voting panel's method carries an action today; any
            other method answers the payload the page was built with.
            """
            asked = params if isinstance(params, dict) else {}
            if method != indicator_panel_surface.METHOD:
                return self._models.get(method)
            if not callable(self._votes_handler):
                return self._votes
            payload = self._votes_handler(asked)
            if isinstance(payload, dict) and payload:
                self._votes = dict(payload)
                self._models[method] = self._votes
            return self._votes

        def _run(self, script: str) -> bool:
            """Run one statement on the page, or answer False before it loads."""
            if not (self._page_ready and self._web is not None):
                return False
            self._web.page().runJavaScript(script)
            return True

        def show_votes(self, payload: Any) -> bool:
            """Hold one voting-panel payload and draw it on the page.

            ``MainWindow._publish_votes`` calls this with the payload
            ``votes_payload`` builds from the reading the Qt panel holds.
            """
            held = dict(payload or {})
            if not held:
                return False
            self._votes = held
            return self.show_models({indicator_panel_surface.METHOD: held})

        def show_log_call(
            self,
            action: str,
            message: str = "",
            level: Any = None,
            kind: Any = None,
            lights: Any = None,
        ):
            """Apply one ``StatusLog`` call to the surface and draw its lines.

            ``StatusLog.set_relay`` reports ``log``, ``force_log``, ``notice``,
            ``pause`` and ``resume`` here as the Qt pane paints them.
            """
            asked = log_request(action, message, level, kind, lights)
            if asked is None:
                return False
            payload = status_log_surface.view_model(asked)
            return self.show_models({status_log_surface.METHOD: payload})

        def _seated_request(self) -> dict:
            """``_tab_request`` naming each ``_venues`` page, so the tab draws what is seated."""
            seated = [
                {
                    "exchange_id": exchange_id,
                    "display_name": getattr(venue, "exchange_name", ""),
                }
                for exchange_id, venue in self._venues.items()
            ]
            return {**self._tab_request, trading_tab_surface.EXCHANGES_PARAM: seated}

        def show_tab(self, asked: Any = None) -> bool:
            """Rebuild the tab payload from ``asked`` and draw it on the page.

            ``layer``, ``activity_paused`` and ``api_paused`` persist in
            ``_tab_request``; ``api_lines`` is spent on the call that carries it.
            """
            request = dict(asked or {})
            lines = request.pop("api_lines", None)
            self._tab_request.update(request)
            built = self._seated_request()
            if lines:
                built["api_lines"] = list(lines)
            handler = (
                trading_tab_surface.bind_live(self._live)
                if self._live is not None
                else trading_tab_surface.view_model
            )
            return self.show_models({trading_tab_surface.METHOD: handler(built)})

        # The presses a venue answers, each naming the field it is on. The
        # command bar and a cell press are answered beside them.
        VENUE_PRESSES = (
            (scrum_surface.PRIVACY_TOGGLE_PARAM, "toggle_privacy"),
            (scrum_surface.SORT_COLUMN_PARAM, "sort_by"),
            (scrum_surface.SELECT_BOT_PARAM, "select_bot"),
            (scrum_surface.VIEW_BAND_PARAM, "scroll_view"),
            (scrum_surface.FIRE_PARAM, "fire_bot"),
            (scrum_surface.DETAIL_PARAM, "open_detail"),
            (venue_surface.NEW_BOT_PARAM, "new_bot"),
            (venue_surface.NEW_FLEET_PARAM, "new_fleet"),
            (venue_surface.ADD_EXCHANGE_PARAM, "add_exchange"),
        )

        def run_action(self, payload: str) -> bool:
            """Read one press line the page sent and hand it to ``run_press``."""
            try:
                asked = json.loads(payload)
            except ValueError:
                logger.warning("The Live page sent a line that is not JSON")
                return False
            params = asked.get("params")
            if not isinstance(params, dict):
                return False
            return self.run_press(str(asked.get("method") or ""), params)

        def _press_window(self, params: dict) -> bool:
            """Run each ``_window_presses`` entry whose field ``params`` names."""
            named = [name for name in self._window_presses if name in params]
            for name in named:
                self._window_presses[name](params[name])
            return bool(named)

        def _press_ticker(self, params: dict) -> bool:
            """Run one headline press on the strip and push every venue back."""
            ticker_surface.view_model(params)
            for venue in self._venues.values():
                venue.publish()
            return True

        def _press_extractor(self, venue: Any, params: dict) -> bool:
            """Run one Extractor table press on ``venue``."""
            action = params.get(extractor_surface.ACTION_PARAM)
            bot_id = params.get(extractor_surface.BOT_ID_PARAM)
            if action == extractor_surface.DETAIL_ACTION:
                venue.open_extractor_detail(bot_id)
                return True
            if action == extractor_surface.SELECT_ACTION:
                venue.select_extractor(bot_id)
                return True
            if action == extractor_surface.SORT_ACTION:
                venue.sort_extractor(params.get(extractor_surface.COLUMN_PARAM))
                return True
            return False

        def run_press(self, method: str, params: dict) -> bool:
            """Answer one press from the page or ``desktop_bridge`` and push the fleet.

            ``VENUE_PRESSES`` routes a venue field; a row press also redraws the Voting Panel.
            """
            if method == trading_tab_surface.METHOD:
                return self._press_window(params)
            if method == ticker_surface.METHOD:
                return self._press_ticker(params)
            venue = self._venues.get(venue_of_press(params))
            if venue is not None and method == extractor_surface.METHOD:
                return self._press_extractor(venue, params)
            answered = False
            for name, method_name in self.VENUE_PRESSES:
                sent = params.get(name)
                if sent is None:
                    continue
                handler = getattr(venue, method_name, None)
                if not callable(handler):
                    continue
                handler(sent)
                answered = True
            if params.get(scrum_surface.CELL_CLICK_PARAM) is not None:
                if self._open_cell_address(
                    venue, params[scrum_surface.CELL_CLICK_PARAM]
                ):
                    answered = True
            command = params.get(venue_surface.COMMAND_PARAM)
            if command is not None:
                shift_held = params.get(venue_surface.SHIFT_PARAM)
                press = getattr(venue, "press_command", None)
                outcome = venue_surface.COMMAND_NO_PAGE
                if callable(press):
                    outcome = press(command, shift_held)
                    answered = True
                logger.info(
                    venue_surface.live_page_command_line(
                        command, shift_held, venue_of_press(params), outcome
                    )
                )
            if params.get(scrum_surface.SELECT_BOT_PARAM) is not None:
                self.refresh_votes()
            return answered

        def _open_cell_address(self, venue: Any, at: Any) -> bool:
            """Open the address the pressed cell carries in the system browser.

            The address is read from the payload that venue's page was drawn
            from, so the page sends a row and a column and never an address.
            ``opening_address`` refuses any value that is not https with a
            host, which is the same check the Qt window's own opener applies.
            """
            read = getattr(venue, "models", None)
            if not callable(read):
                return False
            held = read().get(scrum_surface.METHOD) or {}
            try:
                row, column = int(at[0]), int(at[1])
            except (IndexError, TypeError, ValueError):
                logger.warning(CELL_PRESS_REFUSED_LOG, at)
                return False
            field = scrum_surface.LINK_FIELD_BY_COLUMN.get(column)
            if field is None:
                return False
            rows = held.get("rows") or []
            if not 0 <= row < len(rows):
                return False
            cells = (rows[row] or {}).get("cells") or []
            if not 0 <= column < len(cells):
                return False
            address = scrum_surface.opening_address((cells[column] or {}).get(field))
            return scrum_surface.open_in_browser(address)

        def refresh_votes(self) -> bool:
            """Redraw the voting panel from the reading the window holds now.

            ``set_votes_handler`` bound that reading, and an ask carrying no
            action reads it without moving the selection.
            """
            if not callable(self._votes_handler):
                return False
            return self.show_votes(self._votes_handler({}))

        def hold_venue(self, venue: Any) -> bool:
            """Draw ``venue`` in place of the page held for its exchange, refusing one with no ``published``."""
            exchange_id = str(getattr(venue, "exchange_id", "") or "")
            published = getattr(venue, "published", None)
            if not exchange_id or published is None:
                return False
            held = self._venues.get(exchange_id)
            if held is venue:
                return True
            if held is not None:
                held.published.disconnect(self._venue_published)
            self._venues[exchange_id] = venue
            published.connect(self._venue_published)
            venue.publish()
            return True

        def drop_venue(self, exchange_id: Any) -> bool:
            """Let go of the page held for ``exchange_id`` and draw ``_venues`` without it."""
            named = str(exchange_id or "")
            held = self._venues.pop(named, None)
            if held is None:
                return False
            held.published.disconnect(self._venue_published)
            if self._tab_request.get(trading_tab_surface.EXCHANGE_PARAM) == named:
                del self._tab_request[trading_tab_surface.EXCHANGE_PARAM]
            self.show_tab({})
            self._venue_published()
            return True

        def showEvent(self, event) -> None:  # noqa: N802
            """Build the web view the first time the tab is shown."""
            super().showEvent(event)
            self.build_panel()

        def build_panel(self) -> None:
            """Create the tab's web view and load its page, once."""
            if self._web is not None:
                return
            self._models = models(self._live, self._seated_request())
            if self._votes:
                self._models[indicator_panel_surface.METHOD] = self._votes
            self._waiting = {}
            self._venue_models = venue_models(self._venues)
            self._web = QWebEngineView(self)
            self._web.setAccessibleName(ACCESSIBLE_NAME)
            self._web.setPage(LivePage(self))
            self._web.loadFinished.connect(self._on_load_finished)
            self._web.setHtml(panel_html(self._models, None, self._theme))
            self._layout.addWidget(self._web, 1)

        def _venue_published(self) -> None:
            """Re-read every held venue and push the fleet to the page."""
            self._venue_models = venue_models(self._venues)
            if self._page_ready and self._web is not None:
                self._web.page().runJavaScript(push_script(self._venue_models))

        def _on_load_finished(self, ok: bool) -> None:
            self._page_ready = bool(ok)
            if not ok:
                logger.warning("The React Live tab page failed to load")
                return
            self._venue_published()
            self._run_tab_edges()
            self._run_header_anchors()
            waited = dict(self._waiting)
            self._waiting = {}
            if waited:
                self._web.page().runJavaScript(models_script(waited))
            elif self._votes:
                self._web.page().runJavaScript(votes_script(self._votes))
