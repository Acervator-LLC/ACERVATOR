# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""``VenueTreeReactWindow`` draws the Exchanges window with React inside ``QWebEngineView``.

It answers the ``show_model``, ``tick``, ``expanded`` and ``set_open`` calls ``VenueTreeWindow`` answers, and a toggle press on the page reaches ``on_toggle``.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Callable

from .color_alpha import css_colours
from .main_tabs import venue_tree_surface as surface
from .react_history_panel import page_html

try:
    from PySide6.QtCore import Qt
    from PySide6.QtWebEngineCore import QWebEnginePage
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QVBoxLayout, QWidget

    _HAS_WEBENGINE = True
except ImportError:
    # Without WebEngine the class is never defined and its import fails by name.
    _HAS_WEBENGINE = False

logger = logging.getLogger("acervator.gui.react_venue_tree")

#: The console line prefix a toggle press reaches ``VenueTreeReactWindow.toggle`` under.
CALL_PREFIX = "acervator-call:"

#: The method name ``venue_tree.js`` reports a toggle press under.
TOGGLE_METHOD = "venue_tree.toggle"

#: The element ``venue_tree.js`` draws the window into.
ROOT_ID = "venue-tree-root"

STYLE_ASSET = "venue_tree.css"

#: The scripts the page carries, in load order.
SCRIPT_ASSETS: tuple[str, ...] = (
    "vendor/react.production.min.js",
    "vendor/react-dom.production.min.js",
    "venue_tree.js",
)

BODY = f'<div id="{ROOT_ID}" style="height:100%"></div>'

#: The room the page keeps beside the table: its own scroll bar and edge.
PAGE_ROOM_PX = 24

HOST_SCRIPT = """(function (global) {
  "use strict";

  global.acervator = {
    call: function (method, params) {
      console.log("%(call)s" + JSON.stringify({ method: method, params: params }));
      return Promise.resolve(null);
    }
  };

  global.acervatorVenueTreeDraw = function (model) {
    return global.acervatorVenueTree.render(document.getElementById("%(root)s"), model) !== null;
  };

  global.acervatorVenueTreeTick = function (texts) {
    return global.acervatorVenueTree.tick(document.getElementById("%(root)s"), texts) !== null;
  };

  global.acervatorVenueTreeMeasure = function () {
    return JSON.stringify(global.acervatorVenueTree.measure(document.getElementById("%(root)s")));
  };
})(window);""" % {
    "call": CALL_PREFIX,
    "root": ROOT_ID,
}


def window_html(theme: object = None) -> str:
    """The whole window page as one string, with no network fetch."""
    return page_html((STYLE_ASSET,), SCRIPT_ASSETS, BODY, theme, (HOST_SCRIPT,))


def draw_script(model: dict) -> str:
    """The one JS statement that hands ``model``, with its colours as a browser reads them, to the page."""
    payload = json.dumps(css_colours(model), ensure_ascii=True)
    return "window.acervatorVenueTreeDraw(" + payload + ");"


def tick_script(texts: dict) -> str:
    """The one JS statement that hands each row's TRADING TIMER text to the page."""
    return (
        "window.acervatorVenueTreeTick(" + json.dumps(texts, ensure_ascii=True) + ");"
    )


def toggled_row(payload: str) -> str:
    """The row id a ``CALL_PREFIX`` line's ``TOGGLE_METHOD`` call names, or the empty string."""
    try:
        asked = json.loads(payload)
    except ValueError:
        return ""
    if not isinstance(asked, dict) or asked.get("method") != TOGGLE_METHOD:
        return ""
    params = asked.get("params")
    return str(params.get("row") or "") if isinstance(params, dict) else ""


def fitted_size(measured: Any, style: dict) -> tuple:
    """The window size ``measured`` asks for: the table's width and the header plus ``visible_venues`` rows, with ``PAGE_ROOM_PX``."""
    found = measured if isinstance(measured, dict) else {}
    row_px = float(found.get("row") or style["row_height_px"])
    width = int(float(found.get("width") or 0)) + PAGE_ROOM_PX
    height = int(float(found.get("head") or 0) + int(style["visible_venues"]) * row_px)
    return width, height + PAGE_ROOM_PX


if _HAS_WEBENGINE:

    class VenueTreePage(QWebEnginePage):
        """Routes the page's ``CALL_PREFIX`` console lines to its owner."""

        def __init__(self, owner: Any) -> None:
            """Hold ``owner`` as the window that answers the page."""
            super().__init__(owner)
            self._owner = owner

        def javaScriptConsoleMessage(self, level, message, line, source) -> None:
            """Hand a toggle press to the owner and drop every other line."""
            del level, line, source
            if message.startswith(CALL_PREFIX):
                self._owner.toggle(toggled_row(message[len(CALL_PREFIX) :]))

    class VenueTreeReactWindow(QWidget):
        """The Exchanges window with every row drawn by React, in one web view."""

        def __init__(
            self, on_toggle: Callable[[str, bool], Any], parent: Any = None
        ) -> None:
            super().__init__(parent, Qt.WindowType.Window)
            self._on_toggle = on_toggle
            self._open: set = set()
            self._model: dict = {}
            self._page_ready = False
            self._sized = False
            self._placed = False
            self.setAccessibleName(surface.ACCESSIBLE_NAME)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            self._web = QWebEngineView(self)
            self._web_page = VenueTreePage(self)
            self._web.setPage(self._web_page)
            self._web.loadFinished.connect(self._on_load_finished)
            self._web.setHtml(window_html())
            layout.addWidget(self._web, 1)

        @property
        def page_ready(self) -> bool:
            """True once ``_on_load_finished`` has seen a successful load."""
            return self._page_ready

        @property
        def sized(self) -> bool:
            """True once ``_fit`` has sized the window from the drawn table."""
            return self._sized

        def expanded(self) -> set:
            """The ids of the rows open now."""
            return set(self._open)

        def set_open(self, row_ids: Any) -> None:
            """Hold ``row_ids`` as the rows open at the next ``show_model``."""
            self._open = {str(one) for one in row_ids}

        def show_model(self, model: dict) -> None:
            """Hold ``model`` and hand it to the page once it has loaded."""
            self._model = model
            self.setWindowTitle(str(model.get("title", "")))
            self._push()

        def tick(self, texts: dict) -> None:
            """Hand each row id's TRADING TIMER text of ``texts`` to the page."""
            if self._page_ready:
                self._web.page().runJavaScript(tick_script(texts))

        def toggle(self, row_id: str) -> bool:
            """Open or close the row ``row_id`` names and tell the owner; False for no row."""
            if not row_id:
                return False
            opened = row_id not in self._open
            if opened:
                self._open.add(row_id)
            else:
                self._open.discard(row_id)
            self._on_toggle(row_id, opened)
            return True

        def _push(self) -> None:
            """Draw the held model, then size the window from it on the first draw."""
            if not (self._page_ready and self._model):
                return
            self._web.page().runJavaScript(draw_script(self._model))
            if not self._sized:
                self._web.page().runJavaScript(
                    "window.acervatorVenueTreeMeasure();", 0, self._fit
                )

        def _fit(self, answer: Any) -> None:
            """Size the window to ``fitted_size`` of the page's measure, within its screen's free area."""
            if self._sized:
                return
            try:
                measured = json.loads(answer) if isinstance(answer, str) else None
            except ValueError:
                measured = None
            if not isinstance(measured, dict):
                return
            self._sized = True
            width, height = fitted_size(measured, self._model["style"])
            area = self.screen().availableGeometry()
            self.resize(min(width, area.width()), min(height, area.height()))
            self._place()

        def showEvent(self, event: Any) -> None:
            """On the first show, move the whole frame inside the screen's free area."""
            super().showEvent(event)
            if not self._placed:
                self._placed = True
                self._place()

        def _place(self) -> None:
            """Move the window so its whole frame sits inside its screen's free area."""
            self.move(
                *surface.placed_corner(
                    self.frameGeometry().getRect(),
                    self.screen().availableGeometry().getRect(),
                )
            )

        def _on_load_finished(self, ok: bool) -> None:
            self._page_ready = bool(ok)
            if not ok:
                logger.warning("React Exchanges window page failed to load")
                return
            self._push()
