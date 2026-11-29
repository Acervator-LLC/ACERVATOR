# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""One header stat card, and the grey header counters panel, drawn by React inside ``QWebEngineView``.

``StatCardReact`` answers the ``set_value``, ``attach_privacy_dot``,
``refresh_privacy_dot`` and ``set_clickable`` calls ``StatCard`` answers and
writes them into ``StatCardModel``. ``CounterPanelReact`` holds one
``StatSegmentReact`` per segment, and a press on a dot runs ``PrivacyDotModel.clicked``.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Callable, Optional

from .main_tabs import dashboard_stat_card_surface as surface
from .main_tabs import header_strip_surface as header
from .main_tabs import privacy_dot_surface as dot_surface
from .react_history_panel import STYLE_SOURCE_ASSETS, page_html
from .widgets.dashboard_stat_card import StatCard, _HAS_QT

try:
    from PySide6.QtWebEngineCore import QWebEnginePage
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtCore import QEvent, QSize, Signal
    from PySide6.QtWidgets import QFrame, QVBoxLayout, QWidget

    from .tooltips import set_description

    _HAS_WEBENGINE = True
except ImportError:
    # Without WebEngine the class is never defined and its import fails by name.
    _HAS_WEBENGINE = False

logger = logging.getLogger("acervator.gui.react_dashboard_stat_card")

#: The console line prefix a card or dot press reaches ``pressed`` under.
CALL_PREFIX = "acervator-call:"

#: The method name the page reports a press of the card itself under.
CARD_METHOD = "dashboard_stat_card.clicked"

#: The method name the page reports a press of a clickable segment under.
SEGMENT_METHOD = "dashboard_stat_card.segment_clicked"

#: The element ``dashboard_stat_card.js`` draws the card into.
CARD_ROOT_ID = "stat-card-root"

#: The element ``dashboard_stat_card.js`` draws the counters panel into.
SEGMENTS_ROOT_ID = "stat-segments-root"

ACCESSIBLE_NAME = "React Stat Card"

SEGMENTS_ACCESSIBLE_NAME = "React Header counters panel"

#: The width one card asks for. The page inside a ``QWebEngineView``
#: reports none, so the header row would otherwise draw it at its floor.
CARD_WIDTH_PX = header.COUNTER_NATURAL_W

#: The height the card asks for, matching the Qt card it replaces.
CARD_HEIGHT_PX = 72

#: The scripts the page carries. Order is load order, and the style
#: sources parse the Qt sheets before the card is drawn from them.
CARD_SCRIPT_ASSETS: tuple[str, ...] = (
    ("vendor/react.production.min.js", "vendor/react-dom.production.min.js")
    + STYLE_SOURCE_ASSETS
    + ("dashboard_stat_card.js",)
)

#: The page ground. ``page_html`` declares these six chrome colours on the
#: root from the theme, so the card carries no colour of its own.
PAGE_STYLE = (
    "*{margin:0;padding:0;box-sizing:border-box}"
    "html,body{height:100%;overflow:hidden}"
    "body{background:var(--bg);color:var(--text)}"
    f"#{CARD_ROOT_ID},#{SEGMENTS_ROOT_ID}{{height:100%}}"
    '[data-part="card"],[data-part="segments"]{height:100%;background:var(--btn-bg)}'
)

CARD_BODY = "<style>" + PAGE_STYLE + "</style>" + f'<div id="{CARD_ROOT_ID}"></div>'

SEGMENTS_BODY = (
    "<style>" + PAGE_STYLE + "</style>" + f'<div id="{SEGMENTS_ROOT_ID}"></div>'
)

#: The JS expression reading the caption the browser drew.
LABEL_TEXT_JS = "document.querySelector('[data-part=\"label\"]').textContent"

#: The JS expression reading the amount the browser drew.
VALUE_TEXT_JS = "document.querySelector('[data-part=\"value\"]').textContent"

HOST_SCRIPT = """(function (global) {
  "use strict";

  global.acervator = {
    call: function (method, params) {
      console.log("%(call)s" + JSON.stringify({ method: method, params: params }));
      return Promise.resolve(null);
    }
  };

  document.addEventListener("click", function (event) {
    var at = event.target;
    while (at) {
      if (typeof at.getAttribute === "function") {
        var part = at.getAttribute("%(part)s");
        if (part === "privacy-dot") {
          global.acervator.call("%(dot)s", {
            field_id: at.getAttribute("data-field-id")
          });
          return;
        }
        if (part === "segment" && at.getAttribute("data-clickable") === "true") {
          global.acervator.call("%(segment)s", { key: at.getAttribute("data-key") });
          return;
        }
        if (part === "card") {
          global.acervator.call("%(card)s", {});
          return;
        }
      }
      at = at.parentElement;
    }
  });

  global.acervatorStatCardDraw = function (model) {
    global.acervatorSetStatCard(model);
    return (
      global.acervatorStatCard.renderCard(
        document.getElementById("%(root)s"),
        null
      ) !== null
    );
  };

  global.acervatorStatSegmentsDraw = function (model) {
    return (
      global.acervatorStatCard.renderSegments(
        document.getElementById("%(segments_root)s"),
        model
      ) !== null
    );
  };
})(window);""" % {
    "call": CALL_PREFIX,
    "card": CARD_METHOD,
    "segment": SEGMENT_METHOD,
    "dot": dot_surface.METHOD,
    "part": "data-part",
    "root": CARD_ROOT_ID,
    "segments_root": SEGMENTS_ROOT_ID,
}


def card_html(theme: object = None) -> str:
    """The whole card page as one string, with no network fetch."""
    return page_html((), CARD_SCRIPT_ASSETS, CARD_BODY, theme, (HOST_SCRIPT,))


def segments_html(theme: object = None) -> str:
    """The whole counters panel page as one string, with no network fetch."""
    return page_html((), CARD_SCRIPT_ASSETS, SEGMENTS_BODY, theme, (HOST_SCRIPT,))


def draw_script(model: dict) -> str:
    """The one JS statement that hands ``model`` to the page."""
    return "window.acervatorStatCardDraw(" + json.dumps(model, ensure_ascii=True) + ");"


def segments_draw_script(model: dict) -> str:
    """The one JS statement that hands a counters panel ``model`` to the page."""
    return (
        "window.acervatorStatSegmentsDraw("
        + json.dumps(model, ensure_ascii=True)
        + ");"
    )


def press_asked(payload: str) -> tuple:
    """The method, the ``field_id`` and the segment ``key`` a ``CALL_PREFIX`` console line asks for."""
    try:
        asked = json.loads(payload)
    except ValueError:
        return ("", None, None)
    params = asked.get("params")
    held = params if isinstance(params, dict) else {}
    return (str(asked.get("method") or ""), held.get("field_id"), held.get("key"))


if _HAS_QT and _HAS_WEBENGINE:

    class StatCardPage(QWebEnginePage):
        """Routes the page's ``CALL_PREFIX`` console lines to its owner."""

        def __init__(self, owner) -> None:
            """Hold ``owner`` as the card that answers the page."""
            super().__init__(owner)
            self._owner = owner

        def javaScriptConsoleMessage(self, level, message, line, source) -> None:
            """Hand a press to the owner and drop every other line."""
            del level, line, source
            if message.startswith(CALL_PREFIX):
                self._owner.pressed(*press_asked(message[len(CALL_PREFIX) :]))

    class StatCardReact(StatCard):
        """The caption, the amount and the privacy dot, drawn by React.

        ``set_value``, ``attach_privacy_dot``, ``refresh_privacy_dot`` and
        ``set_clickable`` are the four calls the header strip makes.
        """

        def sizeHint(self) -> "QSize":
            """The room one amount needs, which the page cannot report."""
            return QSize(CARD_WIDTH_PX, CARD_HEIGHT_PX)

        def _setup_ui(self, label: str, value: str) -> None:
            """Build the one web view the whole card is drawn in."""
            self._model = surface.StatCardModel(label, value)
            self._dot: Optional[dot_surface.PrivacyDotModel] = None
            self._page_ready = False
            self.setAccessibleName(ACCESSIBLE_NAME)
            self.setMinimumHeight(CARD_HEIGHT_PX)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            self._web = QWebEngineView(self)
            self._web_page = StatCardPage(self)
            self._web.setPage(self._web_page)
            self._web.loadFinished.connect(self._on_load_finished)
            self._web.setHtml(card_html())
            layout.addWidget(self._web, 1)

        @property
        def page_ready(self) -> bool:
            """True once ``_on_load_finished`` has seen a successful load."""
            return self._page_ready

        def model(self) -> dict:
            """The whole card as one payload the page is drawn from."""
            return surface.build_view_model(self._model)

        def set_value(self, value: str) -> None:
            """Show ``value``, through the mask once a dot is attached."""
            self._model.set_value(value)
            self._push()

        def attach_privacy_dot(self, field_id: str) -> Any:
            """Put a dot for ``field_id`` under the amount and redraw."""
            self._model.attach_privacy_dot(field_id)
            if self._dot is None:
                self._dot = dot_surface.PrivacyDotModel(
                    field_id, on_toggle=self._model.dot_clicked
                )
            self._push()
            return self._dot

        def refresh_privacy_dot(self) -> None:
            """Repaint the dot and re-render the amount from the kept value."""
            if self._dot is not None:
                self._dot.refresh()
            self._model.refresh_privacy_dot()
            self._push()

        def set_clickable(self, clickable: bool, tooltip_suffix: str = "") -> None:
            """Arm or disarm the card's press and carry the pointer cursor."""
            self._model.set_clickable(clickable, tooltip_suffix)
            set_description(self, self._model.tooltip)

        def setToolTip(self, words) -> None:  # noqa: N802
            """Hold ``words`` on the card and on the frame around it."""
            self._model.tooltip = "" if words is None else str(words)
            super().setToolTip(self._model.tooltip)
            self._push()

        def pressed(self, method: str, field_id: Any, key: Any = None) -> bool:
            """Answer one press the page reports, and redraw the card.

            A press the page names no handler for answers False.
            """
            del key
            if method == CARD_METHOD:
                if self._model.is_clickable:
                    self._model.mouse_pressed(surface.LEFT_BUTTON)
                    self.clicked.emit()
                    self._push()
                    return True
                return False
            if method == dot_surface.METHOD and self._dot is not None:
                if field_id == self._dot.field_id():
                    self._dot.clicked()
                    self._push()
                    return True
            return False

        def label_text(self, callback: Callable[[Any], None]) -> bool:
            """Run ``LABEL_TEXT_JS`` and hand the caption to ``callback``.

            Returns False and calls nothing while the page is not ready.
            """
            if not self._page_ready:
                return False
            self._web.page().runJavaScript(LABEL_TEXT_JS, callback)
            return True

        def value_text(self, callback: Callable[[Any], None]) -> bool:
            """Run ``VALUE_TEXT_JS`` and hand the amount to ``callback``.

            Returns False and calls nothing while the page is not ready.
            """
            if not self._page_ready:
                return False
            self._web.page().runJavaScript(VALUE_TEXT_JS, callback)
            return True

        def _push(self) -> None:
            if self._page_ready:
                self._web.page().runJavaScript(draw_script(self.model()))

        def _on_load_finished(self, ok: bool) -> None:
            self._page_ready = bool(ok)
            if not ok:
                logger.warning("React stat card page failed to load")
                return
            self._push()

    class StatLineReact(QWidget):
        """One line of a ``StatSegmentReact``, held as a ``StatCardModel`` its panel's page draws.

        It answers the ``StatLine`` calls the header strip and the window make, and stays hidden.
        """

        def __init__(
            self,
            label: str,
            value: str,
            segment: Any,
            money: bool = True,
            caption_colour: Any = None,
        ):
            super().__init__(segment)
            del caption_colour
            self._segment = segment
            self._money = bool(money)
            self._model = surface.StatCardModel(label, value)
            self.setAccessibleName(str(label))
            self.hide()

        def money(self) -> bool:
            """Whether this line draws money, which shrinks to keep its digits."""
            return self._money

        def set_value(self, value: str) -> None:
            """Write ``value`` into ``_model`` through its mask and redraw the page."""
            self._model.set_value(value)
            self._segment.redraw()

        def set_value_skin(self, skin: str) -> None:
            """Write ``skin`` into ``_model`` as the figure's colour and ground, and redraw the page."""
            self._model.set_value_skin(skin)
            self._segment.redraw()

        def attach_privacy_dot(self, field_id: str) -> Any:
            """Mask this line under ``field_id``, through the one dot its segment holds."""
            self._model.attach_privacy_dot(field_id)
            dot = self._segment.attach_privacy_dot(field_id)
            self._segment.redraw()
            return dot

        def remask(self) -> None:
            """Render the figure again through its mask, after the segment's dot moved."""
            self._model.dot_toggled()

        def refresh_privacy_dot(self) -> None:
            """Repaint the segment's dot and render every line of it again."""
            self._segment.refresh_privacy_dot()

        def card_model(self) -> Any:
            """``_model`` carrying the tooltip ``set_description`` gave this line."""
            self._model.tooltip = self.toolTip()
            return self._model

        def event(self, event) -> bool:
            """Redraw the page when ``set_description`` changes this line's tooltip."""
            handled = super().event(event)
            if event.type() == QEvent.ToolTipChange and getattr(self, "_segment", None):
                self._segment.redraw()
            return handled

    class StatSegmentReact(QWidget):
        """One segment of ``CounterPanelReact``: its ``StatLineReact`` list and one ``PrivacyDotModel``.

        It answers the ``StatSegment`` calls and stays hidden, while the page draws it.
        """

        clicked = Signal()

        def __init__(self, key: str, panel: Any):
            super().__init__(panel)
            self._key = str(key)
            self._panel = panel
            self._lines: list = []
            self._dot: Optional[dot_surface.PrivacyDotModel] = None
            self._is_clickable = False
            self.setAccessibleName(f"Header column {self._key}")
            self.hide()

        def key(self) -> str:
            """The ``COUNTER_SEGMENTS`` key this segment draws."""
            return self._key

        def lines(self) -> list:
            """Every ``StatLineReact`` this segment holds, top to bottom."""
            return list(self._lines)

        def privacy_dot(self) -> Optional["dot_surface.PrivacyDotModel"]:
            """The one ``PrivacyDotModel`` this segment holds, or None."""
            return self._dot

        def add_line(self, label: str, value: str, **style: Any) -> "StatLineReact":
            """Hold a new ``StatLineReact`` for ``label`` under the lines already held."""
            line = StatLineReact(label, value, self, **style)
            self._lines.append(line)
            self.redraw()
            return line

        def attach_privacy_dot(self, field_id: str, on_toggle: Any = None) -> Any:
            """The segment's one ``PrivacyDotModel``, built for ``field_id`` on the first call."""
            if self._dot is None:
                self._dot = dot_surface.PrivacyDotModel(
                    field_id, on_toggle=on_toggle or self._remask
                )
            return self._dot

        def _remask(self) -> None:
            """Render every line through its mask again, then redraw the page."""
            for line in self._lines:
                line.remask()
            self.redraw()

        def redraw(self) -> None:
            """Hand the panel's model to its page."""
            self._panel.redraw()

        def refresh_privacy_dot(self) -> None:
            """Repaint the dot from the registry, then render every line again."""
            if self._dot is not None:
                self._dot.refresh()
            self._remask()

        def set_clickable(self, clickable: bool) -> None:
            """Arm or disarm the segment's press on the page."""
            self._is_clickable = bool(clickable)
            self.redraw()

        def press(self) -> bool:
            """Emit ``clicked`` for a press the page reports, while clickable."""
            if not self._is_clickable:
                return False
            self.clicked.emit()
            return True

        def press_dot(self, field_id: Any) -> bool:
            """Click the segment's dot when ``field_id`` names it; False for any other field."""
            if self._dot is None or field_id != self._dot.field_id():
                return False
            self._dot.clicked()
            return True

        def view(self) -> dict:
            """The ``segment_view`` input: key, line models, money flags, dot, press and tooltip."""
            return {
                "key": self._key,
                "lines": [line.card_model() for line in self._lines],
                "money": [line.money() for line in self._lines],
                "dot": (
                    dot_surface.build_view_model(self._dot)
                    if self._dot is not None
                    else None
                ),
                "clickable": self._is_clickable,
                "tooltip": self.toolTip(),
            }

    class CounterPanelReact(QFrame):
        """The grey header counters panel drawn by React, one ``StatSegmentReact`` per segment.

        ``add_segment`` returns the segment the header strip fills, and ``pressed`` answers the page.
        """

        def __init__(self, parent=None):
            super().__init__(parent)
            self._segments: list = []
            self._page_ready = False
            self.setAccessibleName(SEGMENTS_ACCESSIBLE_NAME)
            self.setMinimumHeight(CARD_HEIGHT_PX)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            self._web = QWebEngineView(self)
            self._web_page = StatCardPage(self)
            self._web.setPage(self._web_page)
            self._web.loadFinished.connect(self._on_load_finished)
            self._web.setHtml(segments_html())
            layout.addWidget(self._web, 1)

        def sizeHint(self) -> "QSize":
            """``counters_floor_w`` wide, the room the page cannot report."""
            return QSize(header.counters_floor_w(), CARD_HEIGHT_PX)

        @property
        def page_ready(self) -> bool:
            """True once ``_on_load_finished`` has seen a successful load."""
            return self._page_ready

        def add_segment(self, key: str) -> "StatSegmentReact":
            """Hold a new ``StatSegmentReact`` right of the ones held."""
            segment = StatSegmentReact(key, self)
            self._segments.append(segment)
            self.redraw()
            return segment

        def segments(self) -> list:
            """Every ``StatSegmentReact`` this panel holds, left to right."""
            return list(self._segments)

        def model(self) -> dict:
            """The whole panel as one payload the page is drawn from."""
            return surface.build_segments_view_model(
                [segment.view() for segment in self._segments]
            )

        def redraw(self) -> None:
            """Hand ``model`` to the page once it has loaded."""
            if getattr(self, "_page_ready", False):
                self._web.page().runJavaScript(segments_draw_script(self.model()))

        def pressed(self, method: str, field_id: Any, key: Any = None) -> bool:
            """Answer a dot or segment press the page reports; False for any other press."""
            if method == SEGMENT_METHOD:
                for segment in self._segments:
                    if segment.key() == key:
                        return segment.press()
                return False
            if method != dot_surface.METHOD:
                return False
            for segment in self._segments:
                if segment.press_dot(field_id):
                    return True
            return False

        def _on_load_finished(self, ok: bool) -> None:
            self._page_ready = bool(ok)
            if not ok:
                logger.warning("React counters panel page failed to load")
                return
            self.redraw()
