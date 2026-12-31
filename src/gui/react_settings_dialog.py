# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""The whole Settings dialog drawn by React inside ``QWebEngineView``.

``SettingsDialogReact`` replaces every Qt control ``SettingsDialog._setup_ui``
builds and inherits ``_load_current``, ``_save``, ``_add_exchange`` and every
other handler unchanged. The page-backed holders answer ``text``, ``value``,
``isChecked`` and ``currentData`` the way the widgets they replace do.
``SettingsDialogPage`` carries the page's edits and presses back to
``apply_edit`` and ``run_action``.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Callable, Optional

from .main_tabs import settings_dialog_surface as surface
from .react_history_panel import page_html
from .settings_dialog import _HAS_QT, SettingsDialog
from .theme_engine import DEFAULT_THEME_NAME, stored_theme

try:
    from PySide6.QtWebEngineCore import QWebEnginePage
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QVBoxLayout

    _HAS_WEBENGINE = True
except ImportError:
    # Without WebEngine, SettingsDialogReact is never defined and its import fails.
    _HAS_WEBENGINE = False

logger = logging.getLogger("acervator.gui.react_settings_dialog")

EDIT_PREFIX = "acervator-edit:"
ACTION_PREFIX = "acervator-act:"

#: The element ``settings_dialog.js`` draws the whole dialog into.
DIALOG_ROOT_ID = "dialog-root"

ACCESSIBLE_NAME = "React Settings Dialog"

#: The style sheet the page carries.
DIALOG_STYLE_ASSETS: tuple[str, ...] = ("settings_dialog.css",)

#: The three scripts the page carries. Order is load order.
#: ``header_strip.js`` owns the rule that turns a Qt style sheet into CSS, and
#: ``settings_dialog.js`` reads it off ``window.acervatorHeader``, so the venue
#: array's Sector button skin reaches the page only while it is loaded first.
DIALOG_SCRIPT_ASSETS: tuple[str, ...] = (
    "vendor/react.production.min.js",
    "vendor/react-dom.production.min.js",
    "header_strip.js",
    "settings_dialog.js",
)

DIALOG_BODY = f'<div id="{DIALOG_ROOT_ID}"></div>'

#: The count of drawn controls, read back off the page.
CONTROL_COUNT_JS = "document.querySelectorAll('[data-part=\"control\"]').length"

#: The pixels the page's top row of tabs needs in one line, read off the drawn page.
TOP_ROW_WIDTH_JS = "window.acervatorSettingsDialog.topRowWidth(document)"

#: What ``QListWidget.currentRow`` reports while no line is selected.
NO_SELECTED_ROW = -1

#: The bridge this host answers. The Electron shell binds ``window.acervator``
#: in its own preload, so this source is never a file under ``src/gui/web``.
HOST_SCRIPT = """(function (global) {
  "use strict";

  global.acervator = {
    call: function () {
      return Promise.resolve(null);
    }
  };

  var api = global.acervatorSettingsDialog;
  var root = document.getElementById("%(root)s");
  root.setAttribute("data-part", api.spacePart);

  function readValue(node, kind) {
    if (kind === "check") {
      return node.checked === true;
    }
    if (kind === "combo_text" || kind === "combo_data") {
      return node.selectedIndex;
    }
    if (kind === "spin" || kind === "slider") {
      return parseInt(node.value, 10);
    }
    if (kind === "double_spin") {
      return parseFloat(node.value);
    }
    return node.value;
  }

  function report(node) {
    var name = node.getAttribute("data-name");
    var kind = node.getAttribute("data-kind");
    if (name === null || kind === null) {
      return false;
    }
    var value = readValue(node, kind);
    // An emptied number box parses to NaN, which is no figure to report.
    if (typeof value === "number" && !isFinite(value)) {
      node.value = api.valueOf(name);
      return false;
    }
    console.log("%(edit)s" + JSON.stringify({ name: name, value: value }));
    return true;
  }

  document.addEventListener("change", function (event) {
    report(event.target);
  });

  document.addEventListener("click", function (event) {
    var at = event.target;
    while (at) {
      if (typeof at.getAttribute === "function") {
        var part = at.getAttribute("data-part");
        if (part === "button") {
          console.log(
            "%(act)s" +
              JSON.stringify({ key: at.getAttribute("data-name") })
          );
          return;
        }
        if (part === "tab-button") {
          console.log(
            "%(act)s" +
              JSON.stringify({
                tab: at.getAttribute("data-key"),
                section: at.getAttribute("data-section")
              })
          );
          return;
        }
        if (part === "list-item") {
          console.log(
            "%(act)s" +
              JSON.stringify({ row: at.getAttribute("data-index") })
          );
          return;
        }
        // A Test button carries its own part name, and its sound in data-name.
        if (part === "sound-button") {
          console.log(
            "%(act)s" +
              JSON.stringify({ sound: at.getAttribute("data-name") })
          );
          return;
        }
      }
      at = at.parentElement;
    }
  });

  global.acervatorSettingsDialogDrawn = function () {
    return root.querySelector('[data-part="settings-dialog"]') !== null;
  };
})(window);""" % {
    "edit": EDIT_PREFIX,
    "act": ACTION_PREFIX,
    "root": DIALOG_ROOT_ID,
}


def dialog_html(theme: object = None) -> str:
    """The whole dialog page as one string, with no network fetch."""
    return page_html(
        DIALOG_STYLE_ASSETS, DIALOG_SCRIPT_ASSETS, DIALOG_BODY, theme, (HOST_SCRIPT,)
    )


def push_script(model: dict, tab: str, section: str = "") -> str:
    """The one JS statement that hands ``model`` to the page and draws ``tab`` under ``section``.

    ``ensure_ascii=True`` escapes U+2028 and U+2029, which are legal inside a
    JSON string and are JavaScript line terminators.
    """
    return (
        "window.acervatorSettingsDialog.fill("
        + 'document.getElementById("'
        + DIALOG_ROOT_ID
        + '"), '
        + json.dumps(model, ensure_ascii=True)
        + ", "
        + json.dumps(tab, ensure_ascii=True)
        + ", "
        + json.dumps(section, ensure_ascii=True)
        + ");"
    )


class _Held:
    """One named value in the dialog's store, drawn by the page.

    ``owner`` holds the store and redraws; ``name`` is the control spec name.
    """

    def __init__(self, owner: Any, name: str) -> None:
        self._owner = owner
        self._name = name

    def _get(self) -> Any:
        return self._owner.store().values.get(self._name)

    def _put(self, value: Any) -> None:
        self._owner.set_value(self._name, value)

    def admit(self, value: Any) -> None:
        """Take one operator edit of this control from the page."""
        self._put(value)

    def toolTip(self) -> str:
        """The words hanging off this control, as ``QWidget`` reports them."""
        held = self._owner.store().tooltips.get(self._name)
        return "" if held is None else str(held)

    def setToolTip(self, words: Any) -> None:
        """Hang ``words`` off this control and redraw.

        ``settings_dialog.js`` draws the tooltips bag as the control's title,
        which is where ``_mark_refused`` puts a refused value's reason.
        """
        self._owner.set_tooltip(self._name, "" if words is None else str(words))

    def setVisible(self, shown: Any) -> None:
        """Show or hide the control and redraw."""
        self._owner.set_visible(self._name, bool(shown))


class PageLine(_Held):
    """A line of text, as ``QLineEdit`` reports it."""

    def text(self) -> str:
        """The words typed in the field."""
        held = self._get()
        return "" if held is None else str(held)

    def setText(self, words: Any) -> None:
        """Put ``words`` in the field and redraw."""
        self._put("" if words is None else str(words))

    def clear(self) -> None:
        """Empty the field and redraw."""
        self._put("")

    def isEnabled(self) -> bool:
        """True while the field takes typing."""
        return self._owner.store().enabled.get(self._name) is True

    def setEnabled(self, on: Any) -> None:
        """Take typing or refuse it, and redraw."""
        self._owner.set_enabled(self._name, bool(on))

    def setPlaceholderText(self, words: Any) -> None:
        """Show ``words`` in the empty field in place of its spec's placeholder."""
        self._owner.set_placeholder(self._name, "" if words is None else str(words))


class PageTextArea(_Held):
    """A block of text, as ``QTextEdit`` reports it."""

    def toPlainText(self) -> str:
        """Every line in the box, with no markup."""
        held = self._get()
        return "" if held is None else str(held)

    def clear(self) -> None:
        """Empty the box and redraw."""
        self._put("")

    def setPlaceholderText(self, words: Any) -> None:
        """Show ``words`` in the empty box in place of its spec's placeholder."""
        self._owner.set_placeholder(self._name, "" if words is None else str(words))


class PageToggle(_Held):
    """A tick box, as ``QCheckBox`` reports it."""

    def isChecked(self) -> bool:
        """True while the box is ticked."""
        return self._get() is True

    def setChecked(self, ticked: Any) -> None:
        """Tick or clear the box and redraw."""
        self._put(bool(ticked))


#: What ``QDoubleSpinBox`` keeps when nothing sets its decimal places, so a
#: spec naming none answers the figure the Qt control answers.
DEFAULT_DECIMALS = 2


class PageNumber(_Held):
    """A number box or a slider, as ``QSpinBox`` reports it.

    ``minimum`` and ``maximum`` answer the span the control's own spec names,
    which is what ``_StoredWriter`` reads to admit a stored figure.
    """

    def value(self) -> Any:
        """The number the control is showing."""
        return self._get()

    def setValue(self, number: Any) -> None:
        """Show ``number`` and redraw. The spec's kind decides the type."""
        self._put(number)

    def _span(self) -> Any:
        return surface.spec_for(self._name)["range"]

    def minimum(self) -> Any:
        """The lowest figure the control takes."""
        return self._span()[0]

    def maximum(self) -> Any:
        """The highest figure the control takes."""
        return self._span()[1]


class PageDecimal(PageNumber):
    """A number box keeping decimal places, as ``QDoubleSpinBox`` reports it."""

    def decimals(self) -> int:
        """How many decimal places the control keeps."""
        named = surface.spec_for(self._name).get("decimals")
        return DEFAULT_DECIMALS if named is None else int(named)


class PageCombo(_Held):
    """A drop-down, as ``QComboBox`` reports it.

    ``items`` is the list the Qt side loads: a pair of words and data for a
    ``combo_data`` control, and plain words for a ``combo_text`` one.
    """

    def __init__(self, owner: Any, name: str, items: Any) -> None:
        super().__init__(owner, name)
        self._items = [
            list(one) if isinstance(one, (list, tuple)) else one for one in items
        ]

    def items(self) -> list:
        """The choices the drop-down offers, in painted order."""
        return list(self._items)

    def isEditable(self) -> bool:
        """False: the page draws a fixed list and takes no typed text."""
        return False

    def _at(self) -> Any:
        held = self._get()
        try:
            at = int(held)
        except (TypeError, ValueError):
            return None
        return self._items[at] if 0 <= at < len(self._items) else None

    def currentText(self) -> str:
        """The words the drop-down is showing."""
        one = self._at()
        if one is None:
            return ""
        return str(one[0]) if isinstance(one, list) else str(one)

    def currentData(self) -> Any:
        """The value carried beside the words, or None for a plain list."""
        one = self._at()
        if one is None:
            return None
        return one[1] if isinstance(one, list) else None

    def setCurrentIndex(self, at: Any) -> None:
        """Show the choice at ``at`` and redraw."""
        self._put(at)

    def setCurrentText(self, words: Any) -> None:
        """Show the choice whose words are ``words``, if the list holds it."""
        at = self.findText(words)
        if at >= 0:
            self._put(at)

    def findText(self, words: Any) -> int:
        """The position of ``words`` in the list, or -1."""
        for at, one in enumerate(self._items):
            found = one[0] if isinstance(one, list) else one
            if str(found) == str(words):
                return at
        return -1

    def findData(self, value: Any) -> int:
        """The position of the choice carrying ``value``, or -1."""
        for at, one in enumerate(self._items):
            if isinstance(one, list) and one[1] == value:
                return at
        return -1


class ListRow:
    """One line of a ``PageList``, as ``QListWidgetItem`` reports it."""

    def __init__(self, words: str) -> None:
        self._words = words

    def text(self) -> str:
        """The words on the line."""
        return self._words


class PageList(_Held):
    """The configured-exchange list, as ``QListWidget`` reports it."""

    def __init__(self, owner: Any, name: str) -> None:
        super().__init__(owner, name)
        self._current = NO_SELECTED_ROW

    def _lines(self) -> list:
        held = self._get()
        return list(held) if isinstance(held, list) else []

    def count(self) -> int:
        """How many lines the list holds."""
        return len(self._lines())

    def addItem(self, words: Any) -> None:
        """Append ``words`` as the last line and redraw."""
        lines = self._lines()
        lines.append(str(words))
        self._put(lines)

    def item(self, at: Any) -> Optional[ListRow]:
        """The line at ``at``, or None when ``at`` is outside the list."""
        lines = self._lines()
        try:
            found = int(at)
        except (TypeError, ValueError):
            return None
        if not 0 <= found < len(lines):
            return None
        return ListRow(lines[found])

    def setCurrentRow(self, at: Any) -> None:
        """Select the line at ``at``."""
        try:
            self._current = int(at)
        except (TypeError, ValueError):
            self._current = NO_SELECTED_ROW

    def currentRow(self) -> int:
        """The selected line's index, ``NO_SELECTED_ROW`` while none is.

        ``_draw_venue_array`` reads this to mark the venue button a press
        bound, so the page draws the same checked segment the Qt array does.
        """
        return self._current

    def currentItem(self) -> Optional[ListRow]:
        """The selected line, or None while nothing is selected."""
        lines = self._lines()
        if 0 <= self._current < len(lines):
            return ListRow(lines[self._current])
        return None

    def row(self, item: Any) -> int:
        """The position of ``item`` in the list, or -1."""
        words = item.text() if item is not None else None
        lines = self._lines()
        return lines.index(words) if words in lines else -1

    def takeItem(self, at: Any) -> Optional[ListRow]:
        """Remove the line at ``at``, redraw, and return it."""
        lines = self._lines()
        try:
            found = int(at)
        except (TypeError, ValueError):
            return None
        if not 0 <= found < len(lines):
            return None
        words = lines.pop(found)
        self._current = -1
        self._put(lines)
        return ListRow(words)


class PageText:
    """A label the dialog writes words and a style into."""

    def __init__(self, owner: Any, name: str) -> None:
        self._owner = owner
        self._name = name

    def text(self) -> str:
        """The words the label is showing."""
        held = self._owner.store().texts.get(self._name)
        return "" if held is None else str(held)

    def setText(self, words: Any) -> None:
        """Show ``words`` and redraw."""
        self._owner.set_text(self._name, "" if words is None else str(words))

    def setStyleSheet(self, sheet: Any) -> None:
        """Paint the label with ``sheet`` and redraw."""
        self._owner.set_style(self._name, "" if sheet is None else str(sheet))


class PagePress:
    """A button the dialog turns on and off."""

    def __init__(self, owner: Any, name: str) -> None:
        self._owner = owner
        self._name = name

    def isEnabled(self) -> bool:
        """True while the button takes a press."""
        return self._owner.store().enabled.get(self._name) is True

    def setEnabled(self, on: Any) -> None:
        """Take presses or refuse them, and redraw."""
        self._owner.set_enabled(self._name, bool(on))

    def setText(self, words: Any) -> None:
        """Show ``words`` on the button and redraw.

        ``DialogButton`` reads the texts bag before the words its layout node
        carries, so the Add press draws the words ``credential_form`` named.
        """
        self._owner.set_text(self._name, "" if words is None else str(words))

    def setToolTip(self, words: Any) -> None:
        """Hang ``words`` off the button and redraw.

        ``DialogButton`` draws the tooltips bag as the button's title, which is
        where ``_sync_credential_kind`` puts a refused press's reason.
        """
        self._owner.set_tooltip(self._name, "" if words is None else str(words))


class PageCheckedPress(PagePress):
    """A button that stays pressed in, as a checkable ``QPushButton`` reports it."""

    def isChecked(self) -> bool:
        """True while the button is pressed in."""
        return self._owner.store().checked.get(self._name) is True

    def setChecked(self, on: Any) -> None:
        """Press the button in or let it out, and redraw."""
        self._owner.set_checked(self._name, bool(on))


#: The holder class each control kind is drawn by.
HOLDER_BY_KIND = {
    surface.LINE: PageLine,
    surface.TEXT_AREA: PageTextArea,
    surface.CHECK: PageToggle,
    surface.SPIN: PageNumber,
    surface.DOUBLE_SPIN: PageDecimal,
    surface.SLIDER: PageNumber,
    surface.LIST: PageList,
}

#: The labels the dialog writes into, beside the named controls.
TEXT_NAMES: tuple[str, ...] = (
    "chosen_venue",
    "api_feedback",
    "ai_status",
    "ai_hash",
    "ai_checks",
    "vol_label",
    surface.FLEET_LOCK_STATE_NAME,
)

#: Every button the dialog turns on or off.
PRESS_NAMES: tuple[str, ...] = tuple(surface.BUTTON_NAMES_BY_TEXT.values())

#: What the page reports a press of each button as, and the method it runs.
ACTION_HANDLERS: dict[str, str] = {
    "venue_pages_btn": "_next_venue_page",
    "test_btn": "_test_api_connection",
    "add_btn": "_add_exchange",
    "remove_btn": "_remove_exchange",
    "ai_test_btn": "_test_ai_handshake",
    "cancel_btn": "reject",
    "save_btn": "_save",
    surface.FLEET_LOCK_UNLOCK_NAME: "_open_fleet_unlock",
    surface.FLEET_LOCK_CLEAR_NAME: "_press_fleet_lock_clear",
}

#: The sound each Test button plays, as the page reports its press. A name the
#: page did not draw never reaches the engine.
SOUND_PRESS_NAMES: frozenset[str] = frozenset(
    name for _text, name, _tip in surface.SOUND_TEST_BUTTONS
)

#: The control whose edit runs a method, and the method it runs. ``apply_edit``
#: calls with no argument, so every entry names a method that takes none.
EDIT_HANDLERS: dict[str, str] = {
    "sms_carrier": "_fill_gateway_email",
    surface.VOLUME_NAME: "_push_sound_config",
    **{name: "_push_sound_config" for _key, name in surface.SOUND_CONFIG_FIELDS},
}


def combo_items(name: str) -> tuple:
    """The choices one drop-down offers, from the module the Qt side reads.

    ``theme_combo`` comes from ``theme_engine``, and every other drop-down
    carries its list on its spec.
    """
    if name == "theme_combo":
        from .theme_engine import THEMES

        return tuple((tokens.display_name, key) for key, tokens in THEMES.items())
    return tuple(surface.spec_for(name).get("items") or ())


def plain_combo_item(one: Any) -> Any:
    """One drop-down choice as plain data.

    A display-and-key pair becomes a list; a choice that is one word stays
    that word, because listing a word gives its letters.
    """
    return list(one) if isinstance(one, (tuple, list)) else one


if _HAS_QT and _HAS_WEBENGINE:

    class SettingsDialogPage(QWebEnginePage):
        """Routes the page's ``acervator-`` console lines to its owner."""

        def __init__(self, owner) -> None:
            """Hold ``owner`` as the dialog that answers the page."""
            super().__init__(owner)
            self._owner = owner

        def javaScriptConsoleMessage(self, level, message, line, source) -> None:
            """Hand an edit or a press to the owner and drop every other line."""
            del level, line, source
            if message.startswith(EDIT_PREFIX):
                self._owner.apply_edit(message[len(EDIT_PREFIX) :])
            elif message.startswith(ACTION_PREFIX):
                self._owner.run_action(message[len(ACTION_PREFIX) :])

    class SettingsDialogReact(SettingsDialog):
        """The Settings dialog with every ``surface.TOP_TABS`` tab and section drawn by React."""

        def _setup_ui(self) -> None:
            """Build the one web view the whole dialog is drawn in.

            Every control the Qt dialog builds gets a page-backed holder under
            the same attribute name, so ``_load_current`` and ``_save`` run
            unchanged.
            """
            self._model = surface.SettingsDialogModel(wing=self._wing)
            self._model.build()
            self._tab = surface.TAB_TITLES[0]
            self._section = ""
            self._section_pages: dict = {}
            self._page_ready = False
            self._venue_page = 0
            self._last_model: dict = {}
            self._passphrase_exchanges = surface.passphrase_exchange_ids()
            self._build_holders()
            self._refresh_exchange_status()
            self._describe_fleet_lock()
            self._report_fleet_lock_faults()
            self._show_fleet_lock_state()

            self.setAccessibleName(ACCESSIBLE_NAME)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            self._web = QWebEngineView(self)
            self._web_page = SettingsDialogPage(self)
            self._web.setPage(self._web_page)
            self._web.loadFinished.connect(self._on_load_finished)
            self._web.setHtml(dialog_html(self._theme_name()))
            layout.addWidget(self._web, 1)

        # -- the store every holder reads and writes ---------------------

        def store(self) -> surface.SettingsDialogModel:
            """The dialog's values, texts, styles and enabled flags."""
            return self._model

        def set_value(self, name: str, value: Any) -> None:
            """Take ``value`` for ``name`` the way its control admits it."""
            self._model.admit(name, value)
            self.redraw()

        def set_text(self, name: str, words: str) -> None:
            """Show ``words`` in the label named ``name``."""
            self._model.texts[name] = words
            self.redraw()

        def set_style(self, name: str, sheet: str) -> None:
            """Paint the part named ``name`` with ``sheet``."""
            self._model.styles[name] = sheet
            self.redraw()

        def set_enabled(self, name: str, on: bool) -> None:
            """Let the part named ``name`` take a press, or refuse one."""
            self._model.enabled[name] = on
            self.redraw()

        def set_visible(self, name: str, shown: bool) -> None:
            """Draw the part named ``name``, or leave it out."""
            self._model.visible[name] = shown
            self.redraw()

        def set_tooltip(self, name: str, words: str) -> None:
            """Hang ``words`` off the part named ``name``."""
            self._model.tooltips[name] = words
            self.redraw()

        def set_checked(self, name: str, on: bool) -> None:
            """Press the button named ``name`` in, or let it out."""
            self._model.checked[name] = on
            self.redraw()

        def set_placeholder(self, name: str, words: str) -> None:
            """Show ``words`` in the empty row named ``name``."""
            self._model.placeholders[name] = words
            self.redraw()

        def _press_fleet_lock_clear(self) -> None:
            """Press Clear the lock in or let it out, then redraw the group's line.

            A press while ``_lock_clear`` is dead changes nothing, as the Qt button refuses it.
            """
            press = getattr(self, "_" + surface.FLEET_LOCK_CLEAR_NAME, None)
            if press is None or not press.isEnabled():
                return
            press.setChecked(not press.isChecked())
            self._show_fleet_lock_state()

        def _danger_tint(self) -> str:
            """The danger colour of the stored theme, the one its Qt sheet paints."""
            from .theme_engine import THEMES

            return str(THEMES[self._theme_name()].accent_danger)

        @property
        def page_ready(self) -> bool:
            """True once ``_on_load_finished`` has seen a successful load."""
            return self._page_ready

        @property
        def tab(self) -> str:
            """The page on show, inside ``section`` where one shows."""
            return self._tab

        @property
        def section(self) -> str:
            """The section on show, empty while a top-row page shows."""
            return self._section

        def model(self) -> dict:
            """A copy of the last payload pushed, empty before the first push."""
            return dict(self._last_model)

        def redraw(self) -> None:
            """Build the payload from the store and push it to the page."""
            found = surface.build_view_model(self._model)
            found["control_specs"] = [
                (
                    {
                        **spec,
                        "items": [
                            plain_combo_item(one) for one in combo_items(spec["name"])
                        ],
                    }
                    if spec["kind"] in (surface.COMBO_TEXT, surface.COMBO_DATA)
                    else spec
                )
                for spec in found["control_specs"]
            ]
            found["exchange_status"].update(self._venue_array_payload())
            found["fleet_lock"] = surface.fleet_lock_payload(self._danger_tint())
            self._last_model = found
            if self._page_ready:
                self._run(push_script(found, self._tab, self._section))

        def control_count(self, callback: Callable[[Any], None]) -> bool:
            """Count the drawn controls and hand the number to ``callback``.

            Returns False and calls nothing while the page is not ready.
            """
            if not self._page_ready:
                return False
            self._web.page().runJavaScript(CONTROL_COUNT_JS, callback)
            return True

        def apply_edit(self, payload: str) -> None:
            """Take one operator edit and run whatever the control is wired to."""
            try:
                asked = json.loads(payload)
            except ValueError:
                logger.warning("Settings page sent an edit that is not JSON")
                return
            name = str(asked.get("name") or "")
            if name not in self._holders:
                return
            typed = asked.get("value")
            try:
                self._holders[name].admit(typed)
            except Exception as exc:  # noqa: BLE001
                # A cleared number box reports null, which admit refuses; redraw
                # puts the held figure back instead of leaving the box empty.
                logger.warning(
                    "Settings page sent %s a value its control refuses: %s",
                    name,
                    exc,
                )
                self.redraw()
                return
            if name == "pp_check":
                self._sync_passphrase_row()
            if name == "sound_volume":
                self._vol_label.setText(f"{self._sound_volume.value()}%")
            handler = EDIT_HANDLERS.get(name)
            if handler is not None:
                getattr(self, handler)()

        def run_action(self, payload: str) -> None:
            """Run the button, tab, list row or Test button the page reports."""
            try:
                asked = json.loads(payload)
            except ValueError:
                logger.warning("Settings page sent an action that is not JSON")
                return
            if "tab" in asked:
                self.show_tab(
                    str(asked.get("tab") or ""), str(asked.get("section") or "")
                )
                return
            if "sound" in asked:
                named = str(asked.get("sound") or "")
                if named in SOUND_PRESS_NAMES:
                    self._test_sound(named)
                else:
                    logger.warning("Settings page reported no such sound: %r", named)
                return
            if "row" in asked:
                self._exchange_list.setCurrentRow(asked.get("row"))
                self._open_credentials_for_row(asked.get("row"))
                return
            handler = ACTION_HANDLERS.get(str(asked.get("key") or ""))
            if handler is not None:
                getattr(self, handler)()

        def _venue_array_payload(self) -> dict:
            """The venue array's page, its pages control and the bound row.

            ``build_view_model`` answers page zero, so the page the operator
            paged to is read from ``_venue_page`` here, exactly as the Qt
            build's ``_draw_venue_array`` reads it. ``group_spacing`` carries
            the gap the Sector segmented group leaves, so the array shares its
            borders rather than naming a figure of its own.
            """
            from .main_tabs import asset_class_surface as acs

            sector = self._status_class()
            states = self._model.venue_states
            pages = surface.venue_pages_button(sector, self._venue_page, states)
            self._venue_page = pages["page"]
            return {
                "page": [
                    dict(one)
                    for one in surface.exchange_status_page(
                        sector, self._venue_page, states
                    )
                ],
                "pages": pages,
                "selected": self._exchange_list.currentRow(),
                "group_spacing": acs.GROUP_SPACING_PX,
            }

        def _next_venue_page(self) -> None:
            """Draw the next page of the venue array, the first after the last."""
            pages = surface.venue_page_count(
                self._status_class(), self._model.venue_states
            )
            self._venue_page = surface.venue_next_page(self._venue_page, pages)
            self.redraw()

        def _refresh_exchange_status(self) -> None:
            """Put the recorded venue states on the model and redraw the page.

            Reads the records off disk, so a redraw places no venue call.
            """
            self._model.venue_states = surface.dialog_venue_states(
                self._recorded_venue_states(), self._stored_exchanges()
            )
            self._venue_states = self._model.venue_states
            self._model.values["exchange_list"] = list(
                surface.exchange_status_lines(
                    self._model.asset_class, self._model.venue_states
                )
            )
            self._model.texts["list_label"] = surface.exchange_status_label()
            self._draw_chosen_venue()
            self.redraw()

        def show_tab(self, title: str, section: str = "") -> None:
            """Draw where ``surface.page_place`` places ``title`` and ``section``, and ignore an unknown title."""
            shown, page = surface.page_place(title, section)
            if shown and not page:
                page = self._section_pages.get(shown, surface.SECTION_PAGES[shown][0])
            if not page:
                return
            self._section, self._tab = shown, page
            if shown:
                self._section_pages[shown] = page
            self.redraw()

        def _theme_name(self) -> str:
            """The stored theme the page paints in, always a name ``THEMES`` holds."""
            if not self._sm:
                return DEFAULT_THEME_NAME
            return stored_theme(self._sm.get("theme", DEFAULT_THEME_NAME))

        def _build_holders(self) -> None:
            self._holders: dict = {}
            for spec in surface.CONTROL_SPECS:
                name = spec["name"]
                kind = spec["kind"]
                if kind in (surface.COMBO_TEXT, surface.COMBO_DATA):
                    held: Any = PageCombo(self, name, combo_items(name))
                else:
                    held = HOLDER_BY_KIND[kind](self, name)
                self._holders[name] = held
                setattr(self, "_" + name, held)
            for name in TEXT_NAMES:
                setattr(self, "_" + name, PageText(self, name))
            for name in PRESS_NAMES:
                press = (
                    PageCheckedPress
                    if name in surface.CHECKABLE_PRESS_NAMES
                    else PagePress
                )
                setattr(self, "_" + name, press(self, name))
            # _ta_weight_rows reads each set's page holders here, keyed as Qt's are.
            self._weight_sliders = {
                weight_set: {
                    indicator: self._holders[
                        surface.ta_slider_name(indicator, weight_set)
                    ]
                    for indicator, _weight in surface.TA_INDICATOR_WEIGHTS
                }
                for weight_set in surface.EDITED_WEIGHT_SETS
            }

        def _run(self, script: str) -> None:
            self._web.page().runJavaScript(script)

        def _on_load_finished(self, ok: bool) -> None:
            self._page_ready = bool(ok)
            if not ok:
                logger.warning("React Settings dialog page failed to load")
                return
            self.redraw()
            self._web.page().runJavaScript(TOP_ROW_WIDTH_JS, self._fit_top_row)

        def _fit_top_row(self, needed: Any) -> None:
            """Widen the window to ``needed``, the page's one-line top row, inside the screen's free width."""
            if isinstance(needed, bool) or not isinstance(needed, (int, float)):
                return
            screen = self.screen()
            room = screen.availableGeometry().width() if screen is not None else needed
            self.resize(surface.fitted_width(self.width(), needed, room), self.height())
            logger.info(
                surface.TOP_ROW_FIT_FORMAT.format(
                    needed=int(needed), free=int(room), width=self.width()
                )
            )
