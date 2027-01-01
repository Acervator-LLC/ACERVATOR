"""``FleetMenuReactDialog`` draws ``FleetMenuModel`` through ``src/gui/web/fleet_menu.js`` for the React build."""

from __future__ import annotations

import json
import logging
from typing import Any, Callable, Optional

from .main_tabs import fleet_menu_surface as surface
from .react_history_panel import STYLE_SOURCE_ASSETS, page_html

try:
    from PySide6.QtWebEngineCore import QWebEnginePage
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QDialog, QVBoxLayout

    _HAS_WEBENGINE = True
except ImportError:
    _HAS_WEBENGINE = False

logger = logging.getLogger(surface.LOGGER_NAME)

ACCESSIBLE_NAME = "React Fleet Menu"

#: The console line prefix ``answer_call`` reads a page press under.
CALL_PREFIX = "acervator-fleet-call:"

MENU_SPACE_PART = "fleet-menu-page"
STYLE_ASSET = "fleet_menu.css"
MENU_ASSET = "fleet_menu.js"

#: Load order: React, the four style sources, then ``MENU_ASSET``.
MENU_SCRIPT_ASSETS: tuple[str, ...] = (
    ("vendor/react.production.min.js", "vendor/react-dom.production.min.js")
    + STYLE_SOURCE_ASSETS
    + (MENU_ASSET,)
)

MENU_BODY = f'<div data-part="{MENU_SPACE_PART}"></div>'

#: The JS expression naming every payload field ``fleet_menu.js`` found missing.
MENU_FAULTS_JS = "JSON.stringify(window.acervatorFleetMenu.faults());"

HOST_SCRIPT = """(function (global) {
  "use strict";

  var SPACE = "%(space)s";
  var kept = {};
  var nextId = 0;

  global.acervator = {
    call: function (method, params) {
      nextId = nextId + 1;
      var id = nextId;
      var held = new Promise(function (keep) {
        kept[id] = keep;
      });
      console.log(
        "%(call)s" + JSON.stringify({ id: id, method: method, params: params })
      );
      return held;
    }
  };

  global.acervatorFleetMenuAnswer = function (id, model) {
    var keep = kept[id];
    if (keep === undefined) {
      return false;
    }
    delete kept[id];
    keep(model);
    return true;
  };

  global.acervatorFleetMenuOpen = function (model) {
    var space = document.querySelector('[data-part="' + SPACE + '"]');
    if (space === null) {
      return false;
    }
    return global.acervatorFleetMenu.fill(space, model) !== null;
  };
})(window);""" % {
    "call": CALL_PREFIX,
    "space": MENU_SPACE_PART,
}


def dialog_html(theme: object = None) -> str:
    """The whole menu page as one string, through ``page_html``, with no network fetch."""
    return page_html(
        (STYLE_ASSET,), MENU_SCRIPT_ASSETS, MENU_BODY, theme, (HOST_SCRIPT,)
    )


def open_script(model: dict) -> str:
    """The one JS statement handing ``model`` to ``acervatorFleetMenuOpen``."""
    return (
        "window.acervatorFleetMenuOpen(" + json.dumps(model, ensure_ascii=True) + ");"
    )


def answer_script(call_id: int, model: dict) -> str:
    """The one JS statement answering the page's ``call_id`` with ``model``."""
    return (
        "window.acervatorFleetMenuAnswer("
        + json.dumps(call_id, ensure_ascii=True)
        + ", "
        + json.dumps(model, ensure_ascii=True)
        + ");"
    )


def read_call(payload: str) -> Optional[tuple]:
    """The ``call_id`` and the step one ``CALL_PREFIX`` line carries, or None for a line not naming ``surface.METHOD``."""
    try:
        asked = json.loads(payload)
    except ValueError:
        return None
    if not isinstance(asked, dict) or asked.get("method") != surface.METHOD:
        return None
    call_id = asked.get("id")
    if type(call_id) is not int:
        return None
    params = asked.get("params")
    return call_id, params if isinstance(params, dict) else {}


if _HAS_WEBENGINE:

    class FleetMenuPage(QWebEnginePage):
        """Routes the page's ``CALL_PREFIX`` console lines to ``FleetMenuReactDialog.answer_call``."""

        def __init__(self, owner) -> None:
            super().__init__(owner)
            self._owner = owner

        def javaScriptConsoleMessage(self, level, message, line, source) -> None:
            """Hand one ``CALL_PREFIX`` line to the owner and log every other line."""
            del source
            if message.startswith(CALL_PREFIX):
                self._owner.answer_call(message[len(CALL_PREFIX) :])
                return
            logger.debug("fleet menu page line %s at %s: %s", level, line, message)

    class FleetMenuReactDialog(QDialog):
        """The "+Fleet" menu over ``model``, drawn by ``fleet_menu.js``; Create calls ``on_create``."""

        def __init__(
            self,
            model: Any,
            parent: Any = None,
            theme: object = None,
            on_create: Optional[Callable[[Any], None]] = None,
            on_close: Optional[Callable[[Any], None]] = None,
            on_extra: Optional[Callable[[Any, str], None]] = None,
        ) -> None:
            super().__init__(parent)
            self.model = model
            self.on_create = on_create
            self.on_close = on_close
            self.on_extra = on_extra
            self._page_ready = False
            self._payload = surface.build_view_model(model)
            self.setAccessibleName(ACCESSIBLE_NAME)
            self.setAccessibleDescription(surface.ACCESSIBLE_DESCRIPTION)
            self.setWindowTitle(surface.WINDOW_TITLE)
            self.setMinimumSize(*surface.MINIMUM_SIZE_PX)
            self.resize(*surface.OPENING_SIZE_PX)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            self._web = QWebEngineView(self)
            self._web.setAccessibleName(ACCESSIBLE_NAME)
            self._web.setPage(FleetMenuPage(self))
            self._web.loadFinished.connect(self._on_load_finished)
            self._web.setHtml(dialog_html(theme))
            layout.addWidget(self._web, 1)

        @property
        def page_ready(self) -> bool:
            """True once ``_on_load_finished`` has seen a successful load."""
            return self._page_ready

        def panel_view(self):
            """The ``QWebEngineView`` the menu is drawn in."""
            return self._web

        def payload(self) -> dict:
            """The ``build_view_model`` payload the page was last drawn from."""
            return dict(self._payload)

        def answer_call(self, payload: str) -> bool:
            """Apply one page press through ``surface.drive`` and answer it with the fresh payload."""
            asked = read_call(payload)
            if asked is None:
                return False
            call_id, step = asked
            if step.get(surface.CLOSE_PARAM) is True:
                self.reject()
            asks = len(self.model.extra_asks)
            self._payload = surface.drive(self.model, step)
            self._web.page().runJavaScript(answer_script(call_id, self._payload))
            if step.get(surface.CREATE_PARAM) is True:
                self._create()
            for key in self.model.extra_asks[asks:]:
                if self.on_extra is not None:
                    self.on_extra(self, key)
            return True

        def _create(self) -> None:
            if self.model.create_refusal() or self.on_create is None:
                return
            self.on_create(self)

        def redraw(self) -> bool:
            """Push ``build_view_model`` of ``model`` to the page; False before the page loads."""
            self._payload = surface.build_view_model(self.model)
            if not self._page_ready:
                return False
            self._web.page().runJavaScript(open_script(self._payload))
            return True

        def menu_faults(self, callback: Callable[[Any], None]) -> bool:
            """Run ``MENU_FAULTS_JS`` and hand the answer to ``callback``; False before the page loads."""
            if not self._page_ready:
                return False
            self._web.page().runJavaScript(MENU_FAULTS_JS, callback)
            return True

        def done(self, code: int) -> None:
            """Mark ``model`` closed and run ``on_close`` once, then close with ``code``."""
            if self.model.outcome != surface.OUTCOME_CLOSED:
                self.model.close()
                if self.on_close is not None:
                    self.on_close(self)
            super().done(code)

        def _on_load_finished(self, ok: bool) -> None:
            self._page_ready = bool(ok)
            if not ok:
                logger.warning("The React fleet menu page failed to load")
                return
            self.redraw()
