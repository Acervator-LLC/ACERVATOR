# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""The main window's tab bar, drawn by React inside ``QWebEngineView``.

``MainTabBookReact`` answers the tab-book calls ``MainWindow._setup_ui`` and
``_reorder_main_tabs`` make, keeps a ``QTabWidget`` with a hidden bar as the
page stack, and draws the labels and the selection in React above it.
``MainWindowChromePage`` carries the bar's presses back to ``run_action``.

The page runs ``desktop/renderer/panel_host.js`` and
``desktop/renderer/tab_bar.js``, the Electron shell's own navigation, so the
window and the shell draw one bar.
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any, Optional

from .main_tabs import design_system_surface
from .main_tabs.main_window_surface import MAIN_TAB_PADDING_X_PX, tab_widths
from .react_history_panel import page_html

try:
    from PySide6.QtCore import QPoint
    from PySide6.QtWebEngineCore import QWebEnginePage
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QTabWidget, QVBoxLayout, QWidget

    _HAS_WEBENGINE = True
except ImportError:
    # Without WebEngine, MainTabBookReact is never defined and its import
    # fails by name.
    _HAS_WEBENGINE = False

logger = logging.getLogger("acervator.gui.react_main_window")

ACTION_PREFIX = "acervator-act:"

#: The element the bar draws into, and the one its panel hosts sit in.
TABS_ID = "tabs"
PANELS_ID = "panels"

ACCESSIBLE_NAME = "React Main Tab Book"
BAR_ACCESSIBLE_NAME = "React Main Window Tab Bar"

BAR_HEIGHT_PX = 44

#: The scripts the page carries from ``src/gui/web``. Order is load order.
BAR_SCRIPT_ASSETS: tuple[str, ...] = (
    "vendor/react.production.min.js",
    "vendor/react-dom.production.min.js",
    "design_tokens.js",
    "main_window.js",
)

#: The shell's own navigation, read from ``desktop/renderer`` and inlined.
SHELL_SCRIPTS: tuple[str, ...] = ("panel_host.js", "tab_bar.js")

#: The shell's own bar skin, read from ``desktop/renderer``.
SHELL_STYLE = "tab_bar.css"

RENDERER_DIRNAME = "renderer"
DESKTOP_DIRNAME = "desktop"


class ChromeAssetMissing(RuntimeError):
    """A shell asset the bar cannot be drawn without is not on disk."""


def renderer_dir() -> Path:
    """The directory holding the Electron shell's renderer scripts.

    ``__file__`` covers running from source; ``sys._MEIPASS`` covers the
    React build, which carries ``desktop/renderer`` inside the bundle.
    """
    from_source = (
        Path(__file__).resolve().parents[2] / DESKTOP_DIRNAME / RENDERER_DIRNAME
    )
    if from_source.is_dir():
        return from_source
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle) / DESKTOP_DIRNAME / RENDERER_DIRNAME
    return from_source


def read_renderer_asset(name: str) -> str:
    """Return one shell asset's text, or raise ``ChromeAssetMissing``.

    ``newline=""`` keeps a CRLF checkout from reaching the page.
    """
    path = renderer_dir() / name
    try:
        with open(path, "r", encoding="utf-8", newline="") as handle:
            return handle.read()
    except OSError as exc:
        raise ChromeAssetMissing(
            f"Shell asset not readable: {path} ({type(exc).__name__})"
        ) from exc


def host_script() -> str:
    """The page's own glue: the design tokens, the tab set and the presses.

    ``acervatorMainWindowSetTabs`` registers one stub panel per label so the
    shell's bar has a screen to draw a tab for, and reports a press and a
    drop back over the console channel.
    """
    tokens = json.dumps(design_system_surface.view_model({}), ensure_ascii=True)
    return _HOST_SOURCE % {
        "act": ACTION_PREFIX,
        "tabs": TABS_ID,
        "panels": PANELS_ID,
        "tokens": tokens,
    }


_HOST_SOURCE = """(function (global) {
  "use strict";

  var TABS = "%(tabs)s";
  var PANELS = "%(panels)s";

  global.acervatorSetTokens(%(tokens)s);
  global.acervatorTokens.apply(document.documentElement);

  function report(payload) {
    console.log("%(act)s" + JSON.stringify(payload));
  }

  function stub() {
    return {
      render: function (target) {
        return target;
      }
    };
  }

  global.acervatorMainWindowSetTabs = function (
    labels,
    selected,
    descriptions,
    inactive,
    widths
  ) {
    var host = global.acervatorPanelHost;
    var bar = global.acervatorTabBar;
    global.acervatorMainWindowDescriptions = descriptions || {};
    bar.forget();
    host.forget();
    var declared = [];
    for (var index = 0; index < labels.length; index++) {
      declared.push(labels[index] + ".js");
      host.register(stub(), labels[index]);
    }
    global.ACERVATOR_MODULES = declared;
    var panels = document.getElementById(PANELS);
    panels.textContent = "";
    var drawn = bar.build(
      document.getElementById(TABS),
      panels,
      function (from, to) {
        report({ move: { from: from, to: to } });
      },
      inactive || []
    );
    if (selected) {
      bar.select(selected);
    }
    bar.setWidths(widths || []);
    return drawn;
  };

  global.acervatorMainWindowSetWidths = function (widths) {
    return global.acervatorTabBar.setWidths(widths || []);
  };

  global.acervatorMainWindowSetPrivacy = function (model) {
    model.onPress = function () {
      report({ privacy: true });
    };
    return global.acervatorMainWindow.setPrivacy(model);
  };

  global.acervatorMainWindowSelect = function (name) {
    global.acervatorTabBar.select(name);
    return global.acervatorTabBar.selected();
  };

  global.acervatorMainWindowLabels = function () {
    var found = [];
    var buttons = document
      .getElementById(TABS)
      .querySelectorAll("[" + global.acervatorTabBar.tabAttribute + "]");
    for (var index = 0; index < buttons.length; index++) {
      found.push(buttons[index].textContent);
    }
    return found;
  };

  document.addEventListener("click", function (event) {
    var at = event.target;
    while (at) {
      var name =
        typeof at.getAttribute === "function"
          ? at.getAttribute(global.acervatorTabBar.tabAttribute)
          : null;
      if (name !== null) {
        report({ tab: name });
        return;
      }
      at = at.parentElement;
    }
  });
})(window);"""


#: The page ground behind ``#tabs``, which is narrower and shorter than the
#: bar. ``design_tokens.js`` writes SURFACE_0; ``page_html`` writes ``--bg``.
#: The bar starts at the page's left edge and its tabs abut, as the Qt bar's do.
PAGE_STYLE = (
    "*{margin:0;padding:0;box-sizing:border-box}"
    "html,body{height:100%;overflow:hidden}"
    "body{background:var(--SURFACE_0, var(--bg));color:var(--text)}"
    "#tabs{gap:0;padding-left:0;padding-right:0;flex-wrap:nowrap;position:relative}"
    "#tabs button{flex:none;white-space:nowrap;"
    f"padding-left:{MAIN_TAB_PADDING_X_PX}px;padding-right:{MAIN_TAB_PADDING_X_PX}px}}"
)


def chrome_html(theme: object = None) -> str:
    """The whole bar page as one string, with no network fetch."""
    body = (
        "<style>"
        + read_renderer_asset(SHELL_STYLE)
        + PAGE_STYLE
        + "</style>"
        + f'<nav id="{TABS_ID}"></nav><div id="{PANELS_ID}" hidden></div>'
    )
    inline = tuple(read_renderer_asset(name) for name in SHELL_SCRIPTS)
    return page_html((), BAR_SCRIPT_ASSETS, body, theme, inline + (host_script(),))


def set_tabs_script(
    labels: list,
    selected: Optional[str],
    descriptions: Optional[dict] = None,
    inactive: Optional[list] = None,
    widths: Optional[list] = None,
) -> str:
    """The one JS statement that hands the page its tab set, selection, each
    tab's description, the labels no press opens and each tab's width."""
    return (
        "window.acervatorMainWindowSetTabs("
        + json.dumps(list(labels), ensure_ascii=True)
        + ", "
        + json.dumps(selected, ensure_ascii=True)
        + ", "
        + json.dumps(dict(descriptions or {}), ensure_ascii=True)
        + ", "
        + json.dumps(list(inactive or []), ensure_ascii=True)
        + ", "
        + json.dumps(list(widths or []), ensure_ascii=True)
        + ");"
    )


def widths_script(widths: list) -> str:
    """The one JS statement that hands the page each tab's width, by position."""
    return (
        "window.acervatorMainWindowSetWidths("
        + json.dumps(list(widths), ensure_ascii=True)
        + ");"
    )


def select_script(label: Optional[str]) -> str:
    """The one JS statement that marks ``label`` as the selected tab."""
    return (
        "window.acervatorMainWindowSelect("
        + json.dumps(label, ensure_ascii=True)
        + ");"
    )


def css_style(sheet: str) -> dict:
    """The base block of the Qt ``sheet`` as React style keys, so the bar page paints its colours."""
    body = sheet.split("{", 1)[-1].split("}", 1)[0]
    found: dict = {}
    for one in body.split(";"):
        name, _, value = one.partition(":")
        words = name.strip().split("-")
        if words[0] and value.strip():
            found[words[0] + "".join(word.title() for word in words[1:])] = (
                value.strip()
            )
    return found


def privacy_slot_view(
    masked: bool, shown: bool, span: Optional[tuple], bar_right_x: Optional[int]
) -> dict:
    """The Privacy Mode button the bar page draws: its words, colours, width, height and right margin.

    ``span`` is the window x range the button covers, and ``bar_right_x`` the bar's own right edge.
    """
    from .main_tabs.exchange_tab_surface import (
        PRIVACY_SLOT_HEIGHT_PX,
        PRIVACY_SLOT_TOOLTIP,
        privacy_slot_label,
        privacy_style,
    )

    placed = span is not None and bar_right_x is not None
    left, right = span if span is not None else (0, 0)
    return {
        "shown": bool(shown and placed),
        "label": privacy_slot_label(masked),
        "title": PRIVACY_SLOT_TOOLTIP,
        "masked": bool(masked),
        "style": css_style(privacy_style(masked)),
        "width_px": max(0, int(right) - int(left)),
        "height_px": PRIVACY_SLOT_HEIGHT_PX,
        "margin_right_px": max(0, int(bar_right_x or 0) - int(right)) if placed else 0,
    }


def privacy_script(view: dict) -> str:
    """The one JS statement that hands the bar page its Privacy Mode button."""
    return (
        "window.acervatorMainWindowSetPrivacy("
        + json.dumps(view, ensure_ascii=True)
        + ");"
    )


#: The JS expression that reads back the labels the browser drew, in order.
LABELS_JS = "window.acervatorMainWindowLabels()"


if _HAS_WEBENGINE:

    class MainWindowChromePage(QWebEnginePage):
        """Routes the bar's ``acervator-`` console lines to its owner."""

        def __init__(self, owner) -> None:
            """Hold ``owner`` as the widget that answers the bar."""
            super().__init__(owner)
            self._owner = owner

        def javaScriptConsoleMessage(self, level, message, line, source) -> None:
            """Hand an action to the owner and drop every other line."""
            del level, line, source
            if message.startswith(ACTION_PREFIX):
                self._owner.run_action(message[len(ACTION_PREFIX) :])

    class MainTabBookReact(QWidget):
        """The main tab book with its bar in React and its pages in Qt.

        Answers ``addTab``, ``insertTab``, ``removeTab``, ``count``,
        ``tabText``, ``widget``, ``indexOf``, ``currentIndex``,
        ``setCurrentIndex``, ``setMovable``, ``isTabVisible``,
        ``setTabVisible``, ``isTabEnabled``, ``setTabEnabled`` and ``tabBar``
        over the ``QTabWidget`` it holds, whose own bar is hidden.
        """

        def __init__(self, parent=None) -> None:
            """Build the hidden-bar page stack; the React bar waits for a show."""
            from .main_tab_book import MAIN_BOOK_OBJECT_NAME, MAIN_PANE_STYLE

            super().__init__(parent)
            self.setAccessibleName(ACCESSIBLE_NAME)
            self._book = QTabWidget(self)
            self._book.setObjectName(MAIN_BOOK_OBJECT_NAME)
            self._book.setStyleSheet(MAIN_PANE_STYLE)
            self._book.tabBar().hide()
            self._web: Any = None
            self._page_ready = False
            self._tab_edge_x: Optional[int] = None
            self._privacy_press: Any = None
            self._privacy_masked = False
            self._privacy_shown = False
            self._privacy_span: Optional[tuple] = None
            self._layout = QVBoxLayout(self)
            self._layout.setContentsMargins(0, 0, 0, 0)
            self._layout.setSpacing(0)
            self._layout.addWidget(self._book, 1)
            self.currentChanged = self._book.currentChanged
            self._book.currentChanged.connect(self._on_current_changed)
            self._book.tabBar().tabMoved.connect(self._on_tab_moved)

        def addTab(self, widget, label: str) -> int:
            """Add ``widget`` under ``label`` and redraw the bar."""
            index = self._book.addTab(widget, label)
            self._push_tabs()
            return index

        def insertTab(self, index: int, widget, label: str) -> int:
            """Insert ``widget`` under ``label`` at ``index`` and redraw the bar."""
            at = self._book.insertTab(index, widget, label)
            self._push_tabs()
            return at

        def removeTab(self, index: int) -> None:  # noqa: N802 - the QTabWidget name
            """Take the tab at ``index`` off the book and redraw the bar."""
            self._book.removeTab(index)
            self._push_tabs()

        def count(self) -> int:
            """How many tabs the book holds."""
            return self._book.count()

        def tabText(self, index: int) -> str:
            """The label of the tab at ``index``."""
            return self._book.tabText(index)

        def widget(self, index: int):
            """The page of the tab at ``index``."""
            return self._book.widget(index)

        def indexOf(self, widget) -> int:
            """The index of ``widget``, or -1."""
            return self._book.indexOf(widget)

        def currentIndex(self) -> int:
            """The index of the tab on show."""
            return self._book.currentIndex()

        def setCurrentIndex(self, index: int) -> None:
            """Show the tab at ``index``."""
            self._book.setCurrentIndex(index)

        def tabBar(self):
            """The hidden ``QTabBar`` that carries the order and the pages."""
            return self._book.tabBar()

        def setMovable(self, movable: bool) -> None:
            """Let a press drag a tab to another slot."""
            self._book.setMovable(movable)

        def isTabVisible(self, index: int) -> bool:
            """True while the tab at ``index`` is one the bar draws."""
            return self._book.isTabVisible(index)

        def setTabVisible(self, index: int, visible: bool) -> None:
            """Show or hide the tab at ``index`` and redraw the bar without it."""
            self._book.setTabVisible(index, visible)
            self._push_tabs()

        def isTabEnabled(self, index: int) -> bool:
            """True while a press can open the tab at ``index``."""
            return self._book.isTabEnabled(index)

        def setTabEnabled(self, index: int, enabled: bool) -> None:
            """Let a press open the tab at ``index``, or refuse every press, and redraw."""
            self._book.setTabEnabled(index, enabled)
            self._push_tabs()

        def inactive_labels(self) -> list:
            """The labels of the tabs the bar draws and no press opens."""
            return [
                self._book.tabText(at)
                for at in range(self._book.count())
                if not self._book.isTabEnabled(at)
            ]

        def setTabToolTip(self, index: int, text: str) -> None:
            """Hold ``text`` as the description of the tab at ``index`` and redraw."""
            self._book.setTabToolTip(index, text)
            self._push_tabs()

        def tabToolTip(self, index: int) -> str:
            """The description of the tab at ``index``."""
            return self._book.tabToolTip(index)

        def descriptions(self) -> dict:
            """Each tab label with the description it carries."""
            return {
                self._book.tabText(at): self._book.tabToolTip(at)
                for at in range(self._book.count())
            }

        def labels(self) -> list:
            """Every tab label, left to right, hidden tabs included."""
            return [self._book.tabText(at) for at in range(self._book.count())]

        def shown_labels(self) -> list:
            """The labels of the visible tabs alone, which the bar draws."""
            return [
                self._book.tabText(at)
                for at in range(self._book.count())
                if self._book.isTabVisible(at)
            ]

        def set_tab_edge(self, window_x: int) -> None:
            """Stretch the tabs from the book's left edge to ``window_x``, both in window pixels."""
            self._tab_edge_x = int(window_x)
            self._run(widths_script(self.tab_widths()))

        def tab_widths(self) -> list:
            """Each shown tab's ``tab_widths`` share up to ``_tab_edge_x``, or empty before an edge arrives."""
            if self._tab_edge_x is None:
                return []
            left = self.mapTo(self.window(), QPoint(0, 0)).x()
            return tab_widths(self._tab_edge_x - left, len(self.shown_labels()))

        def tab_edges(self) -> list:
            """Each shown tab's window x edges, ``tab_edges`` up to ``_tab_edge_x``, or empty before an edge arrives."""
            from .main_tabs.main_window_surface import tab_edges

            if self._tab_edge_x is None:
                return []
            left = self.mapTo(self.window(), QPoint(0, 0)).x()
            return tab_edges(left, self._tab_edge_x - left, len(self.shown_labels()))

        def set_privacy_press(self, press: Any) -> None:
            """Run ``press`` at each press of the bar page's Privacy Mode button."""
            self._privacy_press = press

        def set_privacy_masked(self, masked: bool) -> None:
            """Draw the Privacy Mode button for ``masked``."""
            self._privacy_masked = bool(masked)
            self._push_privacy()

        def privacy_label(self) -> str:
            """The words ``privacy_view`` hands the Privacy Mode button."""
            return str(self.privacy_view()["label"])

        def set_privacy_shown(self, shown: bool) -> None:
            """Show or hide the Privacy Mode button at the bar's right end."""
            self._privacy_shown = bool(shown)
            self._push_privacy()

        def set_privacy_slot(self, left_x: int, right_x: int) -> None:
            """Put the Privacy Mode button from ``left_x`` to ``right_x``, in window pixels."""
            self._privacy_span = (int(left_x), int(right_x))
            self._push_privacy()

        def privacy_view(self) -> dict:
            """``privacy_slot_view`` for the held state, measured against the bar's right edge."""
            right = None
            if self._web is not None:
                right = self._web.mapTo(self.window(), QPoint(self._web.width(), 0)).x()
            return privacy_slot_view(
                self._privacy_masked, self._privacy_shown, self._privacy_span, right
            )

        def resizeEvent(self, event) -> None:
            """Move the Privacy Mode button with the bar's new right edge."""
            super().resizeEvent(event)
            self._push_privacy()

        def _push_privacy(self) -> None:
            self._run(privacy_script(self.privacy_view()))

        @property
        def page_ready(self) -> bool:
            """True once ``_on_load_finished`` has seen a successful load."""
            return self._page_ready

        def bar_view(self):
            """The web view the bar draws in, or None before the first show."""
            return self._web

        def showEvent(self, event) -> None:
            """Draw the React bar the first time the book is shown."""
            super().showEvent(event)
            self.build_bar()

        def build_bar(self) -> None:
            """Create the bar's web view and load its page, once."""
            if self._web is not None:
                return
            self._web = QWebEngineView(self)
            self._web.setAccessibleName(BAR_ACCESSIBLE_NAME)
            self._web.setFixedHeight(BAR_HEIGHT_PX)
            self._web_page = MainWindowChromePage(self)
            self._web.setPage(self._web_page)
            self._web.loadFinished.connect(self._on_load_finished)
            self._web.setHtml(chrome_html())
            self._layout.insertWidget(0, self._web)

        def run_action(self, payload: str) -> None:
            """Apply one press the bar reported: a tab, a dropped tab, or Privacy Mode.

            A press on a tab ``isTabEnabled`` refuses, or a drag of one, changes nothing.
            """
            try:
                request = json.loads(payload)
            except ValueError:
                logger.warning("The tab bar sent an action that is not JSON")
                return
            if request.get("privacy"):
                if callable(self._privacy_press):
                    self._privacy_press()
                return
            name = request.get("tab")
            if name is not None:
                labels = self.labels()
                if name in labels and self._book.isTabEnabled(labels.index(name)):
                    self._book.setCurrentIndex(labels.index(name))
                return
            move = request.get("move") or {}
            if "from" in move and "to" in move:
                source = int(move["from"])
                if self._book.isTabEnabled(source):
                    self._book.tabBar().moveTab(source, int(move["to"]))

        def _run(self, script: str) -> None:
            if self._web is not None and self._page_ready:
                self._web.page().runJavaScript(script)

        def _push_tabs(self) -> None:
            index = self._book.currentIndex()
            selected = self._book.tabText(index) if index >= 0 else None
            self._run(
                set_tabs_script(
                    self.shown_labels(),
                    selected,
                    self.descriptions(),
                    self.inactive_labels(),
                    self.tab_widths(),
                )
            )

        def _on_current_changed(self, index: int) -> None:
            if index >= 0:
                self._run(select_script(self._book.tabText(index)))

        def _on_tab_moved(self, frm: int, to: int) -> None:
            del frm, to
            self._push_tabs()

        def _on_load_finished(self, ok: bool) -> None:
            self._page_ready = bool(ok)
            if not ok:
                logger.warning("The React main window tab bar failed to load")
                return
            self._push_tabs()
            self._push_privacy()
