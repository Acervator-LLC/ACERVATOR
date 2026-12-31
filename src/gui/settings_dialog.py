"""Declares ``SettingsDialog``, the Qt Settings window ``variant_surface`` returns."""

from __future__ import annotations

import logging
from typing import Callable

logger = logging.getLogger("acervator.gui")

#: What `_refused` records for a control `_show_stored` could not read back.
#: A reading equal to nothing never matches a control's own value, so `_save`
#: treats such a row as touched and writes it.
_NO_READING = object()

#: What a control reader raises when it cannot answer. `_show_stored` and
#: `_untouched_since_refusal` catch exactly these.
READER_FAULTS = (LookupError, TypeError, ValueError, ArithmeticError, AttributeError)

#: What putting the Username question can raise. `_save` skips the Username row
#: on one of these, so a question it could not put cannot orphan a stored secret.
RENAME_FAULTS = (RuntimeError, TypeError, AttributeError, ValueError, KeyError, OSError)


class _StoredWriter:
    """Puts one stored figure into a numeric control, admitting it first.

    ``as_box_figure`` is the admission, read against the control's own span
    divided by ``scale``; a refused figure raises ``ValueError`` for
    ``SettingsDialog._show_stored``, which reads ``box`` off this writer to
    mark the control.
    """

    def __init__(self, box: object, scale: float = 1.0) -> None:
        self.box = box
        self.scale = scale

    def __call__(self, value: object) -> None:
        from src.trading.container.config import as_box_figure

        from .main_tabs.settings_dialog_surface import REFUSED_SPAN

        box = self.box
        low = box.minimum() / self.scale
        high = box.maximum() / self.scale
        read = as_box_figure(value, low, high)
        if read is None:
            raise ValueError(REFUSED_SPAN.format(found=value, low=low, high=high))
        decimals = getattr(box, "decimals", None)
        if callable(decimals):
            box.setValue(round(read * self.scale, decimals()))
        else:
            box.setValue(int(round(read * self.scale)))


class _ItemWriter:
    """Puts one stored choice into a drop-down through ``show``.

    ``SettingsDialog._mark_refused`` reads ``box`` off this writer to mark the
    drop-down a refused choice left on its build row.
    """

    def __init__(self, box: object, show: Callable[[object, object], None]) -> None:
        self.box = box
        self.show = show

    def __call__(self, value: object) -> None:
        self.show(self.box, value)


def _combo_takes_typed_text(combo: object) -> bool:
    """Whether ``combo`` answers ``isEditable`` and reports it takes typed text.

    The page-backed drop-down draws a fixed list and declares no such method,
    so a control that cannot answer is read as taking no typed text.
    """
    asked = getattr(combo, "isEditable", None)
    return bool(asked()) if callable(asked) else False


try:
    from PySide6.QtWidgets import (
        QDialog,
        QVBoxLayout,
        QHBoxLayout,
        QGridLayout,
        QSizePolicy,
        QButtonGroup,
        QTabWidget,
        QWidget,
        QLabel,
        QLineEdit,
        QComboBox,
        QSpinBox,
        QDoubleSpinBox,
        QCheckBox,
        QGroupBox,
        QPushButton,
        QSlider,
        QListWidget,
        QListWidgetItem,
        QTextEdit,
        QFormLayout,
        QMessageBox,
    )
    from PySide6.QtCore import Qt, Signal
    from PySide6.QtGui import QValidator

    from .tooltips import set_description

    _HAS_QT = True
except ImportError:
    _HAS_QT = False
from src.gui.main_tabs.settings_dialog_surface import REFUSED_ITEM
from src.gui.qt_safe_events import safe_process_events

if _HAS_QT:

    from .main_tabs import asset_class_surface as acs
    from .main_tabs import settings_dialog_surface as sds

    #: The dynamic property a dashed number box keeps the operator's last typed text in.
    TYPED_TEXT_PROPERTY = "typed_text"

    def _accepts(box: object, text: str) -> bool:
        """Whether ``box.validate`` reads ``text`` as a figure the box takes."""
        answer = box.validate(text, 0)
        state = answer[0] if isinstance(answer, tuple) else answer
        return bool(state == QValidator.State.Acceptable)

    class VenueArrayPanel(QWidget):
        """The Exchange Status array, one segment per venue of one sector.

        ``set_labels`` keeps each button's full venue label, and every resize
        re-elides that label to the width its own segment has, which is how
        the Sector button group fits its class names.
        """

        def __init__(self, parent=None):
            super().__init__(parent)
            self._labels: dict = {}
            self.setAccessibleName("Exchange Status array")
            self.setAccessibleDescription(
                "One button per venue serving this sector, each accented by "
                "its own API state. Press one to enter its credentials."
            )

        def set_labels(self, labels: dict) -> None:
            """Hold the full label every venue button draws before elision."""
            self._labels = dict(labels)
            self._elide()

        def resizeEvent(self, event):  # noqa: N802
            """Re-elide every label to the width its own segment now has."""
            super().resizeEvent(event)
            self._elide()

        def _elide(self) -> None:
            """Shorten each button's label to the room that button now has."""
            for button, full in self._labels.items():
                room = max(button.width() - acs.BUTTON_TEXT_PAD, 0)
                button.setText(self._fitted(button, full, room))

        def _fitted(self, button, full: str, room: int) -> str:
            """One venue label on one line, broken over two, or shortened.

            The break is the last space leaving both lines inside ``room``, so
            a long venue id drops under its own name instead of being clipped.
            """
            metrics = button.fontMetrics()

            def whole(text: str) -> bool:
                return metrics.elidedText(text, Qt.ElideRight, room) == text

            if whole(full):
                return full
            for at in range(len(full) - 1, 0, -1):
                if full[at] != " ":
                    continue
                head = full[:at]
                tail = full[at + 1 :]
                if whole(head) and whole(tail):
                    return head + "\n" + tail
            return metrics.elidedText(full, Qt.ElideRight, room)

    class SettingsDialog(QDialog):

        settings_changed = Signal()

        def __init__(
            self, settings_manager, status_log=None, parent=None, wing: str = "crypto"
        ):
            """Wing-aware Settings dialog.

            Parameters
            ----------
            wing : {"crypto", "stock"}
                Which trading-mode wing the dialog was opened from.
                Filters the Exchanges tab so the operator only sees
                exchanges that belong to that wing:
                  * crypto: the CCXT-supported list (binance, coinbase,
                    kraken, etc.) — current behaviour
                  * stock:  the brokers `offered_brokers` names, with
                    its own banner, and every control settled per
                    venue by `credential_form`
                The "Configured Exchanges" list at the top of the tab
                is also filtered to match — stock-wing operators no
                longer see their crypto exchanges in the Stock
                Settings, and vice versa.
            """
            super().__init__(parent)
            self.setWindowTitle(
                f"Settings — {wing.capitalize()} Wing"
                if wing in ("crypto", "stock")
                else "Settings"
            )
            self.setAccessibleName(sds.DIALOG_ACCESSIBLE_NAME)
            self.setMinimumSize(700, 600)
            self._sm = settings_manager
            self._status_log = status_log
            self._last_validation = None
            # One connector per venue mid-authorization, holding the request
            # token between the press that opens the page and the press that
            # sends the code back.
            self._authorizing: dict = {}
            self._venue_waits: dict = {}
            self.finished.connect(self._end_venue_waits)
            # _sync_credential_kind hides each row's label beside its row, and
            # only _create_exchange_tab holds one. The React build draws no Qt
            # form and reaches that method through the Add press, so the three
            # names are declared here and answer None on that build.
            self._api_key_label = None
            self._api_secret_label = None
            self._verification_code_label = None
            # One entry per stored key whose control refused the stored value,
            # carrying what that control held once the refusal was drawn.
            # `_save` writes a named key only once its control no longer holds
            # that figure, so Save never stores a figure the operator never set.
            self._refused: dict = {}
            # normalise resolves the legacy wing word "stock" onto "stocks".
            self._wing = acs.normalise(wing)
            self._setup_ui()
            self._load_current()

        def _setup_ui(self) -> None:
            layout = QVBoxLayout(self)
            builders = {
                sds.USER_TAB: self._create_user_tab,
                sds.SIM_OPTIONS_TAB: self._create_sim_options_tab,
                sds.EXCHANGE_TAB: self._create_exchange_tab,
                sds.THEME_TAB: self._create_theme_tab,
                sds.SOUND_TAB: self._create_sound_tab,
                sds.SMS_TAB: self._create_sms_tab,
                sds.AI_TAB: self._create_ai_monitor_tab,
            }
            own_builders = {
                sds.TA_TAB: self._create_ta_tab,
                sds.PHANTOM_TAB: self._create_phantom_tab,
            }
            self._weight_sliders: dict = {}
            self._pages = {
                title: builders[title]()
                for title in sds.TAB_TITLES
                if title not in sds.SECTION_OWN_PAGES
            }
            self._section_books: dict = {}
            self._section_seats: dict = {}
            tabs = QTabWidget()
            for title in sds.TOP_TABS:
                held = sds.SECTION_PAGES.get(title)
                if held is None:
                    tabs.addTab(self._pages[title], title)
                    continue
                book = QTabWidget()
                book.setAccessibleName(title)
                for page in held:
                    if page in own_builders:
                        book.addTab(own_builders[page](title), page)
                        continue
                    seat = QWidget()
                    QVBoxLayout(seat).setContentsMargins(0, 0, 0, 0)
                    self._section_seats[(title, page)] = seat
                    book.addTab(seat, page)
                self._describe_tabs(book)
                self._section_books[title] = book
                tabs.addTab(book, title)
            self._tabs = tabs
            self._describe_tabs(tabs)
            for page in self._pages:
                self._seat_page(sds.home_section(page), page)
            tabs.currentChanged.connect(lambda _at: self._seat_section_pages())
            layout.addWidget(tabs)

            btn_row = QHBoxLayout()
            btn_row.addStretch()
            self._cancel_btn = QPushButton("Cancel")
            self._cancel_btn.clicked.connect(lambda: self.reject())
            btn_row.addWidget(self._cancel_btn)
            self._save_btn = QPushButton("Save")
            self._save_btn.setProperty("accent", True)
            self._save_btn.setStyleSheet("font-weight: bold; padding: 6px 24px;")
            self._save_btn.clicked.connect(lambda: self._save())
            btn_row.addWidget(self._save_btn)
            layout.addLayout(btn_row)
            set_description(self._cancel_btn, sds.BUTTON_TOOLTIPS["cancel_btn"])
            set_description(self._save_btn, sds.BUTTON_TOOLTIPS["save_btn"])
            self._describe_controls()
            self._fit_tab_row()

        def _fit_tab_row(self) -> None:
            """Drop ``_tabs``' scroll arrows where the screen holds the whole row, size the window, and log ``sds.TOP_ROW_FIT_FORMAT``."""
            self._tabs.setElideMode(Qt.ElideNone)
            self._tabs.setUsesScrollButtons(False)
            screen = self.screen()
            room = screen.availableGeometry().width() if screen is not None else 0
            needed = self.minimumSizeHint().width()
            if room and needed > room:
                self._tabs.setUsesScrollButtons(True)
            self.adjustSize()
            logger.info(
                sds.TOP_ROW_FIT_FORMAT.format(
                    needed=needed, free=room, width=self.width()
                )
            )

        def _describe_controls(self) -> None:
            """Sets each ``sds.CONTROL_SPECS`` tooltip on the control held as ``self._<name>``."""
            for spec in sds.CONTROL_SPECS:
                said = spec.get("tooltip")
                held = getattr(self, f"_{spec['name']}", None)
                if said and held is not None:
                    set_description(held, said)

        @staticmethod
        def _describe_tabs(book: QTabWidget) -> None:
            """Hang each ``sds.TAB_TOOLTIPS`` description on its tab of ``book``."""
            for at in range(book.count()):
                said = sds.TAB_TOOLTIPS.get(book.tabText(at))
                if said:
                    set_description(book, said, at)

        @staticmethod
        def _tab_at(book: QTabWidget, title: str) -> int:
            """The position of the tab ``title`` in ``book``, or -1."""
            for at in range(book.count()):
                if book.tabText(at) == title:
                    return at
            return -1

        def _seat_page(self, section: str, page: str) -> None:
            """Put the built ``page`` into ``section``'s own seat for it, where ``section`` holds one."""
            seat = self._section_seats.get((section, page))
            built = self._pages.get(page)
            if seat is None or built is None or built.parentWidget() is seat:
                return
            seat.layout().addWidget(built)
            built.show()

        def _seat_section_pages(self) -> None:
            """Put every page the shown section holds into that section's seats."""
            shown = self.section
            for page in sds.SECTION_PAGES.get(shown, ()):
                self._seat_page(shown, page)

        @property
        def section(self) -> str:
            """The ``sds.SECTION_PAGES`` section on show, empty while a top-row page shows."""
            book = getattr(self, "_tabs", None)
            if book is None:
                return ""
            shown = book.tabText(book.currentIndex())
            return shown if shown in sds.SECTION_PAGES else ""

        @property
        def tab(self) -> str:
            """The title of the page on show, inside the section on show where one is."""
            book = getattr(self, "_tabs", None)
            if book is None:
                return ""
            inner = getattr(self, "_section_books", {}).get(self.section)
            if inner is not None:
                return inner.tabText(inner.currentIndex())
            return book.tabText(book.currentIndex())

        @property
        def venue(self) -> str:
            """The venue id ``_bound_venue`` answers, empty while no Exchange Status button is pressed."""
            return self._bound_venue()

        def show_tab(self, title: str, section: str = "") -> None:
            """Show where ``sds.page_place`` places ``title`` and ``section``, and ignore an unknown title."""
            book = getattr(self, "_tabs", None)
            if book is None:
                return
            shown, page = sds.page_place(title, section)
            top = self._tab_at(book, shown or page)
            if top < 0:
                return
            book.setCurrentIndex(top)
            inner = self._section_books.get(shown)
            if inner is not None and page:
                inner.setCurrentIndex(self._tab_at(inner, page))
            self._seat_section_pages()

        def _create_user_tab(self) -> QWidget:
            w = QWidget()
            form = QFormLayout(w)
            self._username = QLineEdit()
            form.addRow("Username:", self._username)
            spec = sds.spec_for("local_currency")
            self._local_currency = QComboBox()
            self._local_currency.addItems(list(spec["items"]))
            form.addRow(spec["label"], self._local_currency)
            contact = sds.spec_for(sds.SEC_CONTACT_NAME)
            self._sec_contact = QLineEdit()
            self._sec_contact.setPlaceholderText(contact["placeholder"])
            form.addRow(contact["label"], self._sec_contact)
            fred = sds.spec_for(sds.FRED_API_KEY_NAME)
            self._fred_api_key = QLineEdit()
            self._fred_api_key.setAccessibleName(fred["label"].rstrip(":"))
            self._fred_api_key.setEchoMode(QLineEdit.Password)
            self._fred_api_key.setPlaceholderText(fred["placeholder"])
            self._fred_api_key.setToolTip(fred["tooltip"])
            form.addRow(fred["label"], self._fred_api_key)
            notice = QLabel(sds.FRED_NOTICE, w)
            notice.setWordWrap(True)
            form.addRow(notice)
            form.addRow(self._create_fleet_lock_group(w))
            return w

        def _create_sim_options_tab(self) -> QWidget:
            """The Simulator section's Options page, holding ``_sim_bots`` and ``_pause_live`` from their specs."""
            w = QWidget()
            form = QFormLayout(w)
            spec = sds.spec_for(sds.SIM_BOTS_NAME)
            self._sim_bots = QSpinBox()
            self._sim_bots.setAccessibleName(spec["label"].rstrip(":"))
            self._sim_bots.setRange(*spec["range"])
            self._sim_bots.setValue(spec["value"])
            form.addRow(spec["label"], self._sim_bots)
            pause = sds.spec_for(sds.PAUSE_LIVE_NAME)
            self._pause_live = QCheckBox(pause["text"])
            self._pause_live.setAccessibleName(pause["text"])
            self._pause_live.setToolTip(pause["tooltip"])
            self._pause_live.setChecked(pause["checked"])
            form.addRow(self._pause_live)
            return w

        def _create_fleet_lock_group(self, parent: QWidget) -> QGroupBox:
            """Build the Fleet Lock group from ``sds.FLEET_LOCK_CONTROLS``, the declaration the React page draws.

            ``_settle_fleet_lock`` is the only method that writes a key, so a keystroke in either row changes nothing on disk.
            """
            group = QGroupBox(sds.FLEET_LOCK_GROUP_TITLE, parent)
            form = QFormLayout(group)

            self._lock_state = QLabel(group)
            self._lock_state.setWordWrap(True)
            form.addRow(self._lock_state)

            built: dict = {}
            buttons = QHBoxLayout()
            for one in sds.FLEET_LOCK_CONTROLS:
                name = str(one.get("name") or "")
                if one.get("kind") == sds.LINE:
                    row = QLineEdit(group)
                    if one.get("echo") == sds.HIDDEN_ECHO:
                        row.setEchoMode(QLineEdit.Password)
                    row.setPlaceholderText(str(one.get("placeholder") or ""))
                    form.addRow(str(one.get("label") or ""), row)
                    built[name] = row
                elif one.get("kind") == sds.PRESS:
                    press = QPushButton(str(one.get("text") or ""), group)
                    press.setCheckable(one.get("checkable") is True)
                    press.setProperty(sds.DANGER_PROPERTY, one.get("danger") is True)
                    buttons.addWidget(press)
                    built[name] = press
            form.addRow(buttons)

            self._lock_phrase = built.get(sds.FLEET_LOCK_PHRASE_NAME)
            self._lock_confirm = built.get(sds.FLEET_LOCK_CONFIRM_NAME)
            self._lock_unlock = built.get(sds.FLEET_LOCK_UNLOCK_NAME)
            self._lock_clear = built.get(sds.FLEET_LOCK_CLEAR_NAME)
            if self._lock_unlock is not None:
                self._lock_unlock.clicked.connect(self._open_fleet_unlock)
            if self._lock_clear is not None:
                self._lock_clear.toggled.connect(self._show_fleet_lock_state)

            self._describe_fleet_lock()
            self._report_fleet_lock_faults()
            self._show_fleet_lock_state()
            return group

        def _describe_fleet_lock(self) -> None:
            """Hang each ``sds.FLEET_LOCK_CONTROLS`` description on its control through ``set_description``."""
            for one in sds.FLEET_LOCK_CONTROLS:
                held = getattr(self, "_" + str(one.get("name") or ""), None)
                if held is not None and "description" in one:
                    set_description(held, one["description"])

        def _report_fleet_lock_faults(self) -> list:
            """Log every ``sds.fleet_lock_faults`` record at error and answer the list.

            ``fleet_lock_faults`` holds the faults this build read, on both builds.
            """
            found = sds.fleet_lock_faults()
            for one in found:
                logger.error(sds.FLEET_LOCK_FAULT_LOG_FORMAT.format(**one))
            self.fleet_lock_faults = list(found)
            return found

        def _fleet_lock_drawn(self) -> bool:
            """Whether this build holds every control ``sds.FLEET_LOCK_HELD_NAMES`` names.

            ``_create_fleet_lock_group`` builds them for the Qt page, and the React page holds one holder for each.
            """
            return all(
                getattr(self, "_" + name, None) is not None
                for name in sds.FLEET_LOCK_HELD_NAMES
            )

        def _fleet_lock_held(self) -> bool:
            """Whether a sealed master key file is on disk for this install.

            ``src/core/encryption.py, in has_master_key`` is the whole reading,
            and an unreadable file answers False there.
            """
            from src.core.encryption import has_master_key

            return bool(has_master_key())

        def _fleet_lock_opened(self) -> bool:
            """Whether this session already holds the opened master key.

            ``src/core/encryption.py, in held_master_key`` answers it, and a
            change of password reseals the key it returns.
            """
            from src.core.encryption import held_master_key

            return held_master_key() is not None

        def _show_fleet_lock_state(self) -> None:
            """Put the lock the install holds, or the demolition, on the group's line.

            ``sds.fleet_lock_words`` carries the resting sentence and
            ``sds.FLEET_LOCK_CLEAR_QUESTION`` replaces it while ``_lock_clear``
            is pressed in, so the demolition is on screen before Save is reached.
            """
            if not self._fleet_lock_drawn():
                return
            held = self._fleet_lock_held()
            clearing = bool(self._lock_clear.isChecked())
            self._lock_state.setText(
                sds.FLEET_LOCK_CLEAR_QUESTION
                if clearing
                else sds.fleet_lock_words(held)
            )
            self._lock_phrase.setPlaceholderText(
                sds.FLEET_LOCK_PHRASE_PLACEHOLDER_HELD
                if held
                else sds.FLEET_LOCK_PHRASE_PLACEHOLDER_ABSENT
            )
            self._lock_confirm.setEnabled(not clearing)
            self._lock_unlock.setEnabled(held and not self._fleet_lock_opened())
            self._lock_clear.setEnabled(held)

        def _log_fleet_lock(self, words: str, level: str) -> None:
            """Put one Fleet Lock line on the status log where this dialog holds one."""
            if self._status_log:
                self._status_log.log(words, level)

        def _open_fleet_unlock(self) -> None:
            """Raise the unlock screen over this dialog and refresh the group's line.

            ``src/gui/fleet_unlock_dialog.py, in ask_for_unlock`` owns the
            screen and the window it hands the password to, and this method
            decides nothing about the password itself.
            """
            from .fleet_unlock_dialog import ask_for_unlock

            ask_for_unlock(self.parent(), parent=self)
            self._show_fleet_lock_state()

        def _create_exchange_tab(self) -> QWidget:
            w = QWidget()
            layout = QVBoxLayout(w)

            if self._wing == "stocks":
                _banner = QLabel(sds.stock_banner_text())
                _banner.setWordWrap(sds.STOCK_BANNER_WORD_WRAP)
                # Qt reads eight hex digits alpha-first, so the edge is
                # written rgba and draws the tint it names.
                _banner.setStyleSheet(
                    "background: rgba(102, 153, 255, 30); "
                    "color: #6699ff; border: 1px solid rgba(102, 153, 255, 85); "
                    "padding: 8px; border-radius: 4px;"
                )
                layout.addWidget(_banner)

            # The list stays the configured-exchange line model that
            # _list_exchange_once, _remove_exchange and the React build's
            # PageList stand-in all read; the array below is what draws.
            self._exchange_list = QListWidget(w)
            self._exchange_list.setVisible(False)
            self._venue_page = 0
            self._venue_buttons: dict = {}
            self._venue_array = VenueArrayPanel(w)
            self._venue_grid = QGridLayout(self._venue_array)
            self._venue_grid.setContentsMargins(0, 0, 0, 0)
            self._venue_grid.setHorizontalSpacing(acs.GROUP_SPACING_PX)
            self._venue_grid.setVerticalSpacing(acs.GROUP_SPACING_PX)
            self._venue_array.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self._venue_group = QButtonGroup(self._venue_array)
            self._venue_group.setExclusive(True)
            self._venue_pages = QPushButton(w)
            self._venue_pages.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self._venue_pages.clicked.connect(self._next_venue_page)
            layout.addWidget(QLabel(sds.exchange_status_label()))
            layout.addWidget(self._venue_array)
            layout.addWidget(self._venue_pages)

            add_group = QGroupBox(sds.add_group_title(self._wing))
            add_form = QFormLayout(add_group)

            from src.exchange.ccxt_connector import PASSPHRASE_EXCHANGES

            self._passphrase_exchanges = PASSPHRASE_EXCHANGES

            # A label, so the only venue this tab names is the pressed button's.
            self._chosen_venue = QLabel(sds.NO_VENUE_CHOSEN)
            self._chosen_venue.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self._chosen_venue.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            add_form.addRow("Exchange:", self._chosen_venue)

            self._new_api_key = QLineEdit()
            add_form.addRow("API Key:", self._new_api_key)

            self._new_api_secret = QTextEdit()
            self._new_api_secret.setMaximumHeight(60)
            add_form.addRow("API Secret:", self._new_api_secret)

            # _new_passphrase is built above _pp_check so _sync_passphrase_row
            # has both names. The rows keep the painted order below.
            from .main_tabs.init_wizard_surface import PHRASE_FIELD_PROMPT

            self._new_passphrase = QLineEdit()
            self._new_passphrase.setEchoMode(QLineEdit.Password)
            self._new_passphrase.setPlaceholderText(PHRASE_FIELD_PROMPT)
            self._new_passphrase.setVisible(False)

            self._pp_check = QCheckBox("This exchange uses an API passphrase")
            self._pp_check.toggled.connect(lambda: self._sync_passphrase_row())
            add_form.addRow(self._pp_check)
            add_form.addRow("", self._new_passphrase)

            # The venue shows this code on a page the operator opens himself, so
            # it is typed rather than collected, and it is never stored.
            self._new_verification_code = QLineEdit()
            self._new_verification_code.setEchoMode(QLineEdit.Password)
            self._new_verification_code.setPlaceholderText(
                sds.VERIFICATION_CODE_PLACEHOLDER
            )
            self._new_verification_code.setVisible(False)
            add_form.addRow(sds.VERIFICATION_CODE_LABEL, self._new_verification_code)

            # _sync_credential_kind hides a row and its label together, and
            # labelForField answers the label addRow built from each string.
            self._api_key_label = add_form.labelForField(self._new_api_key)
            self._api_secret_label = add_form.labelForField(self._new_api_secret)
            self._verification_code_label = add_form.labelForField(
                self._new_verification_code
            )
            if self._verification_code_label is not None:
                self._verification_code_label.setVisible(False)

            btn_row = QHBoxLayout()
            self._test_btn = QPushButton("Test Connection")
            self._test_btn.clicked.connect(self._test_api_connection)
            btn_row.addWidget(self._test_btn)

            self._add_btn = QPushButton("Test and Add Exchange")
            self._add_btn.setProperty("accent", True)
            self._add_btn.clicked.connect(self._add_exchange)
            btn_row.addWidget(self._add_btn)
            add_form.addRow(btn_row)

            self._api_feedback = QLabel("")
            self._api_feedback.setWordWrap(True)
            add_form.addRow(self._api_feedback)

            layout.addWidget(add_group)

            rm_btn = QPushButton("Remove Selected")
            set_description(rm_btn, sds.BUTTON_TOOLTIPS["remove_btn"])
            rm_btn.setProperty("danger", True)
            rm_btn.clicked.connect(self._remove_exchange)
            layout.addWidget(rm_btn)

            self._on_exchange_changed()
            self._refresh_exchange_status()
            return w

        def _status_class(self) -> str:
            """The sector the Exchange Status panel lists venues for."""
            return acs.normalise(self._wing)

        def _recorded_venue_states(self) -> dict:
            """Every venue's last recorded credential check, read off disk."""
            from src.exchange.credential_state import recorded_states

            try:
                return recorded_states()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Exchange Status read no recorded state: %s", exc)
                return {}

        def _stored_exchanges(self) -> list:
            """Every entry ``list_exchanges`` answers on ``_sm``, and none without a store."""
            return list(self._sm.list_exchanges()) if self._sm else []

        def _refresh_exchange_status(self) -> None:
            """Draw one pressable row per venue ``exchange_status_rows`` answers,
            each stored entry ``dialog_venue_states`` marks not offered included.

            ``_recorded_venue_states`` reads off disk, so a redraw places no venue call.
            """
            states = sds.dialog_venue_states(
                self._recorded_venue_states(), self._stored_exchanges()
            )
            self._venue_states = states
            rows = sds.exchange_status_rows(self._status_class(), states)
            # clear() drops the selection, and the rows return in the same
            # order, so the pressed venue survives a redraw.
            pressed = self._exchange_list.currentRow()
            self._exchange_list.clear()
            for at, (words, venue, _state, _colour, style, tip) in enumerate(rows):
                # OVERTAKEN, quoted whole:
                #   "The item keeps the row text so _list_exchange_once and
                #   _remove_exchange read the venue id off it; the button covers it."
                # True today: the item keeps the row text for those two readers
                # and for the React build's PageList stand-in, and the button
                # sits at its own cell in _venue_array's grid.
                item = QListWidgetItem(words)
                self._exchange_list.addItem(item)
            if 0 <= pressed < self._exchange_list.count():
                self._exchange_list.setCurrentRow(pressed)
            self._draw_venue_array(states)
            self._draw_chosen_venue()

        def _draw_venue_array(self, states: dict) -> None:
            """Fill the venue array with one page of Sector-styled buttons.

            Every button takes its own API state colour as the accent of
            ``asset_class_surface.button_style``, sits at the ``venue_cell``
            the surface gives it, and reports the row index a press binds.
            """
            while self._venue_grid.count():
                taken = self._venue_grid.takeAt(0)
                gone = taken.widget()
                if gone is not None:
                    self._venue_group.removeButton(gone)
                    gone.setParent(None)
                    gone.deleteLater()
            self._venue_buttons = {}
            sector = self._status_class()
            pages = sds.venue_pages_button(sector, self._venue_page, states)
            self._venue_page = pages["page"]
            drawn = sds.exchange_status_page(sector, self._venue_page, states)
            width, height = self._venue_button_size(states)
            tallest = sds.venue_grid_shape(sds.VENUE_PAGE_HOLDS)[0]
            # A page holding fewer venues than VENUE_GRID_COLUMNS stretches
            # only the columns it fills, so one note button takes the width.
            held, wide = sds.venue_grid_shape(len(drawn))
            for at in range(sds.VENUE_GRID_COLUMNS):
                self._venue_grid.setColumnStretch(at, 1 if at < wide else 0)
            for at in range(tallest):
                self._venue_grid.setRowStretch(at, 1 if at < held else 0)
            labels = {}
            selected = self._exchange_list.currentRow()
            for one in drawn:
                press = QPushButton(one["text"], self._venue_array)
                press.setFont(acs.segment_font())
                press.setStyleSheet(one["style_sheet"])
                set_description(press, one["tooltip"])
                press.setEnabled(bool(one["venue"]))
                press.setCheckable(bool(one["venue"]))
                press.setChecked(int(one["at"]) == selected)
                press.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
                press.setMinimumSize(width, height)
                press.clicked.connect(
                    lambda *_ignored, row=one["at"]: self._open_credentials_for_row(row)
                )
                self._venue_group.addButton(press)
                self._venue_buttons[str(one["venue"])] = press
                labels[press] = one["text"]
                self._venue_grid.addWidget(
                    press,
                    int(one["row"]),
                    int(one["grid_column"]),
                    1,
                    int(one["column_span"]),
                )
            self._venue_pages.setText(pages["text"])
            set_description(self._venue_pages, pages["tooltip"])
            self._venue_pages.setStyleSheet(pages["style_sheet"])
            self._venue_pages.setFont(acs.segment_font())
            self._venue_pages.setMinimumHeight(height)
            self._venue_pages.setVisible(bool(pages["shown"]))
            # activate before set_labels: each label is fitted to the width its
            # own segment ends at, not the width it holds before the grid runs.
            self._venue_grid.activate()
            self._venue_array.set_labels(labels)

        def _venue_button_size(self, states: dict) -> tuple:
            """The width and height every venue button is held to.

            The width seats the wider half of the widest venue label, so a
            label too long for one line breaks on its space and no venue id is
            clipped; the height seats ``VENUE_BUTTON_LINES`` segment lines.
            """
            from PySide6.QtGui import QFontMetrics

            widest = 0
            for row in sds.exchange_status_rows(self._status_class(), states):
                if not row[1]:
                    continue
                for part in str(row[0]).split(" ", 1):
                    widest = max(widest, acs.label_width_px(part))
            metrics = QFontMetrics(acs.segment_font())
            tall = metrics.lineSpacing() * sds.VENUE_BUTTON_LINES
            return (
                max(acs.BUTTON_MIN_W, widest + acs.BUTTON_TEXT_PAD),
                tall + acs.BUTTON_TEXT_PAD,
            )

        def _next_venue_page(self) -> None:
            """Draw the next page of the venue array, the first after the last."""
            states = getattr(self, "_venue_states", {})
            pages = sds.venue_page_count(self._status_class(), states)
            self._venue_page = sds.venue_next_page(self._venue_page, pages)
            self._draw_venue_array(states)

        def _bound_venue(self) -> str:
            """The venue id the pressed button names, empty while none is pressed.

            The venue array's selected row is this tab's only venue choice, so
            every reader of the chosen venue takes it from here.
            """
            return sds.row_venue_id(
                self._status_class(),
                self._exchange_list.currentRow(),
                getattr(self, "_venue_states", {}),
            )

        def _draw_chosen_venue(self) -> None:
            """Write the pressed row's own words into the Add form's Exchange row.

            ``chosen_venue_text`` reads the same row ``_bound_venue`` does, so
            the form and the button cannot name two venues.
            """
            self._chosen_venue.setText(
                sds.chosen_venue_text(
                    self._status_class(),
                    self._exchange_list.currentRow(),
                    getattr(self, "_venue_states", {}),
                )
            )

        def _open_credentials_for_row(self, at) -> None:
            """Bind the Add-exchange form to the venue the row at ``at`` names."""
            venue = sds.row_venue_id(
                self._status_class(), at, getattr(self, "_venue_states", {})
            )
            if not venue:
                return
            self._exchange_list.setCurrentRow(int(at))
            self._on_exchange_changed()
            self._set_feedback(sds.venue_form_bound(venue, self._wing), "info")

        def bind_venue(self, eid: str) -> None:
            """Press the row naming ``eid`` on its venue array page, or write why on ``_api_feedback``."""
            at = sds.venue_row_at(
                self._status_class(), eid, getattr(self, "_venue_states", {})
            )
            if at == sds.NO_MATCH_INDEX:
                self._set_feedback(sds.venue_form_bound(eid, self._wing), "error")
                return
            self._venue_page = sds.venue_page_holding(at)
            self._open_credentials_for_row(at)
            self._refresh_exchange_status()

        def _on_exchange_changed(self) -> None:
            eid = self._bound_venue()
            self._draw_chosen_venue()
            needs_pp = eid in self._passphrase_exchanges
            self._pp_check.setChecked(needs_pp)
            self._sync_passphrase_row()
            self._sync_credential_kind(eid)
            self._api_feedback.setText("")

        def _sync_credential_kind(self, eid: str) -> None:
            """Draw the rows and button words the pressed venue's credential kind
            asks for.

            A browser-authorization venue hides the key, secret and passphrase
            rows and keeps its own Add press, a key-and-secret venue keeps all
            three rows, and a venue granting its token only on a code the
            operator pastes back also draws the verification-code row.

            The two presses read ``credential_form``: Test Connection takes a
            press only where ``credential_route_held`` answers a route, and Add
            takes one only where ``connector_held`` answers a connector.
            """
            form = sds.credential_form(eid, self._wing)
            typed = bool(form["key_rows"])
            coded = typed and bool(form["code_row"])
            for row, label, side in (
                (self._new_api_key, self._api_key_label, "key"),
                (self._new_api_secret, self._api_secret_label, "secret"),
            ):
                row.setVisible(typed)
                row.setPlaceholderText(str(form[f"{side}_placeholder"]))
                set_description(row, str(form[f"{side}_tip"]))
                if label is not None:
                    label.setVisible(typed)
            self._pp_check.setVisible(typed)
            if not typed:
                self._new_passphrase.setVisible(False)
            self._new_verification_code.setVisible(coded)
            if self._verification_code_label is not None:
                self._verification_code_label.setVisible(coded)
            if not coded:
                self._new_verification_code.clear()
            self._add_btn.setText(str(form["add_text"]))
            set_description(self._test_btn, str(form["test_tip"]))
            set_description(self._add_btn, str(form["add_tip"]))
            waiting = any(wait.on_way for wait in self._venue_waits.values())
            self._add_btn.setEnabled(bool(form["add_enabled"]) and not waiting)
            self._test_btn.setEnabled(bool(form["test_enabled"]) and not waiting)

        def _sync_passphrase_row(self) -> None:
            """Draw ``_new_passphrase`` while ``_pp_check`` is ticked.

            Both builds call this; the React holder's ``setChecked`` emits no
            Qt ``toggled``.
            """
            self._new_passphrase.setVisible(self._pp_check.isChecked())

        def _typed_secret(self) -> str:
            """The API Secret row, with a pasted PEM's escaped newlines made real.

            The row's tooltip promises the conversion, so it runs here rather
            than at connect, and every venue receives the same bytes.
            """
            from src.core.encryption import looks_like_pem, unescape_pem_newlines

            typed = self._new_api_secret.toPlainText().strip()
            if looks_like_pem(typed):
                return unescape_pem_newlines(typed)
            return typed

        def _venue_wait_on_way(self) -> bool:
            """Write ``on_way_line`` and answer True while a wait in ``_venue_waits`` is on its way."""
            for wait in self._venue_waits.values():
                if wait.on_way:
                    self._set_feedback(wait.on_way_line(), "warning")
                    return True
            return False

        def _ask_venue(
            self, eid: str, doing: str, call, done, failed, tell=None
        ) -> None:
            """Start one ``VenueWait`` for *eid*; its words go to *tell*, else the feedback line."""
            from .venue_wait import VenueWait

            wait = VenueWait(
                self,
                eid.capitalize(),
                doing,
                call,
                done,
                failed,
                tell or self._tell_waiting,
            )
            self._venue_waits[eid] = wait
            wait.start()

        def _tell_waiting(self, words: str) -> None:
            """Write one ``VenueWait`` line in the feedback line."""
            self._set_feedback(words, "info")

        def _keep_feedback(self, words: str) -> None:
            """Leave the feedback line as it stands while a browser sign-in waits."""
            del words

        def _end_venue_waits(self, code: int = 0) -> None:
            """End every wait in ``_venue_waits`` once the dialog closes with *code*."""
            del code
            from .venue_wait import WINDOW_CLOSED_ENDS_WAIT

            for wait in self._venue_waits.values():
                if not wait.on_way:
                    continue
                wait.end()
                ended = wait.ended_line(WINDOW_CLOSED_ENDS_WAIT)
                logger.warning(ended)
                if self._status_log:
                    self._status_log.log(ended, "warning")

        def _test_api_connection(self):
            """Start the Test Connection press's credential check."""
            self._start_test(None)

        def _start_test(self, then) -> None:
            """Start ``validate_credentials`` for the bound venue off the window's thread; a pass runs *then*."""
            eid = self._bound_venue()
            if not eid:
                self._set_feedback(sds.NO_VENUE_FEEDBACK, "error")
                return
            key = self._new_api_key.text().strip()
            secret = self._typed_secret()
            pp = (
                self._new_passphrase.text().strip()
                if self._pp_check.isChecked()
                else ""
            )

            if not key or not secret:
                self._set_feedback(sds.missing_credentials_feedback(eid), "error")
                return
            if self._venue_wait_on_way():
                return

            self._set_feedback(f"Testing connection to {eid.capitalize()}...", "info")
            self._test_btn.setEnabled(False)
            self._add_btn.setEnabled(False)
            safe_process_events("legacy processEvents site")

            from src.exchange.api_logger import caused_context
            from src.exchange.api_validator import validate_credentials

            checked = caused_context(
                f"the check of the {eid.capitalize()} key typed in Settings",
                (
                    "Test Connection was pressed"
                    if then is None
                    else "Add Exchange was pressed, and a key is checked before it is stored"
                ),
            )
            self._ask_venue(
                eid,
                f"Testing connection to {eid.capitalize()}",
                lambda: checked.run(validate_credentials, eid, key, secret, pp),
                lambda result: self._tested(eid, result, then),
                self._test_failed,
            )

        def _test_failed(self, exc: BaseException) -> None:
            """Write a check that raised or gave no answer in time, as ``Test failed``."""
            self._set_feedback(f"Test failed: {exc}", "error")
            self._last_validation = None
            self._refresh_exchange_status()
            self._sync_credential_kind(self._bound_venue())

        def _tested(self, eid: str, result, then) -> None:
            """Write the landed ``validate_credentials`` answer for *eid*; a pass then runs *then*."""
            try:
                if result.success:
                    msg = result.message
                    if result.details:
                        msg += f"\nBalances: {result.details}"
                    self._set_feedback(msg, "success")
                    if self._status_log:
                        self._status_log.log(result.message, "success")
                        if result.details:
                            self._status_log.log(f"Balances: {result.details}", "info")
                    self._last_validation = result
                else:
                    msg = result.message
                    if result.details:
                        msg += f"\n{result.details}"
                    self._set_feedback(msg, "error")
                    if self._status_log:
                        self._status_log.log(
                            f"API failed ({eid}): {result.message}", "error"
                        )
                    self._last_validation = None
                    return
            except Exception as exc:
                self._set_feedback(f"Test failed: {exc}", "error")
                self._last_validation = None
                return
            finally:
                self._refresh_exchange_status()
                self._sync_credential_kind(self._bound_venue())
            if then is not None:
                then()

        def _set_feedback(self, message: str, level: str = "info") -> None:
            colors = {
                "info": "#00aaff",
                "success": "#00ff88",
                "warning": "#ffaa00",
                "error": "#ff3366",
            }
            self._api_feedback.setText(message)
            self._api_feedback.setStyleSheet(f"color: {colors.get(level, '#e0e0f0')};")

        def _add_exchange(self) -> None:
            if self._venue_wait_on_way():
                return
            # Prevent duplicate clicks
            self._add_btn.setEnabled(False)
            self._test_btn.setEnabled(False)
            safe_process_events("legacy processEvents site")

            try:
                eid = self._bound_venue()
                if not eid:
                    self._set_feedback(sds.NO_VENUE_FEEDBACK, "error")
                    return
                if sds.takes_browser_authorization(eid, self._wing):
                    self._connect_browser_venue(eid)
                    return
                if not sds.connector_held(eid):
                    self._set_feedback(sds.venue_form_bound(eid, self._wing), "error")
                    return
                key = self._new_api_key.text().strip()
                secret = self._typed_secret()
                pp = (
                    self._new_passphrase.text().strip()
                    if self._pp_check.isChecked()
                    else ""
                )

                def store() -> None:
                    self._store_exchange(eid, key, secret, pp)

                if sds.takes_verification_code(eid):
                    # The code leg is this venue's own credential test, so the
                    # key and secret are not tested a second time.
                    if not (key and secret):
                        self._set_feedback(
                            sds.missing_credentials_feedback(eid), "error"
                        )
                        return
                    self._connect_verification_code_venue(eid, key, secret, store)
                    return
                if key and secret and sds.credential_route_held(eid):
                    self._start_test(store)
                    return
                store()
            finally:
                self._sync_credential_kind(self._bound_venue())

        def _store_exchange(self, eid: str, key: str, secret: str, pp: str) -> None:
            """Store *eid* with its typed credentials, once any test of them has passed."""
            try:
                from src.core.settings import ExchangeConfig

                config = ExchangeConfig(exchange_id=eid, display_name=eid.capitalize())

                if key and secret:
                    from src.core.encryption import encrypt, vault_phrase

                    master = vault_phrase(self._sm.get("username", ""))
                    config.api_key_enc = encrypt(key, master)
                    config.api_secret_enc = encrypt(secret, master)
                    if pp:
                        config.passphrase_enc = encrypt(pp, master)

                fleet_named = getattr(
                    self._window_fleet(), "list_bots_by_exchange", None
                )
                tab_is_new = self._sm.get_exchange(eid) is None and not (
                    fleet_named(eid) if callable(fleet_named) else []
                )
                self._sm.add_exchange(config)
                self._list_exchange_once(eid)
                self._refresh_exchange_status()
                self._new_api_key.clear()
                self._new_api_secret.clear()
                self._new_passphrase.clear()
                self._new_verification_code.clear()

                from .main_tabs.settings_dialog_surface import (
                    ADDED_BOX_TITLE,
                    added_box_text,
                    stored_credential_phrase,
                )

                has_creds = stored_credential_phrase(self._sm.get_exchange(eid))
                self._set_feedback(f"{eid.capitalize()} added {has_creds}.", "success")
                if self._status_log:
                    self._status_log.log(
                        f"Exchange added: {eid.capitalize()} ({has_creds})", "success"
                    )
                QMessageBox.information(
                    self,
                    ADDED_BOX_TITLE,
                    added_box_text(eid.capitalize(), has_creds, tab_is_new),
                )
                if sds.ADD_CLOSES_WINDOW:
                    self.accept()
            finally:
                self._sync_credential_kind(self._bound_venue())

        def _connect_verification_code_venue(
            self, eid: str, key: str, secret: str, then
        ) -> None:
            """Walk one leg of this venue's verification-code sign-in off the
            window's thread, and run *then* once it grants a session.

            The connector is held per venue, because the request token leg one
            takes must outlive the press that walked it — the operator opens the
            venue's page and pastes the code back on a second press. The code is
            read, sent and dropped; no branch here stores or logs it, and the
            page address carries a live token, so it reaches the screen only.
            """
            import asyncio

            from src.stocks.alpaca_connector import broker_connector_class

            built = broker_connector_class(eid)
            if built is None:
                self._set_feedback(sds.NO_VENUE_FEEDBACK, "error")
                return
            held = self._authorizing.get(eid)
            if held is None:
                held = built()
                self._authorizing[eid] = held
            code = self._new_verification_code.text()
            self._ask_venue(
                eid,
                f"Signing in to {eid.capitalize()}",
                lambda: sds.connect_verification_code_venue(
                    eid,
                    code,
                    lambda: asyncio.run(held.begin_authorization(key, secret)),
                    lambda given: asyncio.run(held.complete_authorization(given)),
                ),
                lambda answered: self._signed_in(answered, then),
                lambda exc: self._not_signed_in(eid, exc),
            )

        def _signed_in(self, answered: dict, then) -> None:
            """Write the venue's answer to the code leg; a granted session runs *then*."""
            self._new_verification_code.clear()
            self._set_feedback(str(answered["words"]), str(answered["level"]))
            self._sync_credential_kind(self._bound_venue())
            if answered["granted"]:
                then()

        def _not_signed_in(self, eid: str, exc: BaseException) -> None:
            """Write a code leg that raised or gave no answer in time."""
            self._set_feedback(f"{eid.capitalize()} not authorized: {exc}", "error")
            self._sync_credential_kind(self._bound_venue())

        def _connect_browser_venue(self, eid: str) -> None:
            """Sign one browser-authorization venue in off the window's thread;
            ``_browser_connected`` stores what it issued and writes the venue's
            own trade-approval setting to the feedback row.

            No API key or secret row is read, and a refusal leaves the stored
            credential exactly as it was.
            """
            from src.core.encryption import decrypt, vault_phrase
            from src.trading.ata_spm_signin import build_connector

            from .sign_in_view import sign_in_session

            master = vault_phrase(self._sm.get("username", ""))
            stored = self._sm.get_exchange(eid) or {}
            client_id = ""
            if stored.get("mcp_client_id_enc"):
                try:
                    client_id = decrypt(stored["mcp_client_id_enc"], master)
                except ValueError as exc:
                    self._set_feedback(
                        sds.CLIENT_ID_UNREADABLE_FORMAT.format(
                            name=eid.capitalize(), said=exc
                        ),
                        "error",
                    )
                    return
            self._set_feedback(sds.browser_waiting_words(eid), "info")
            safe_process_events("legacy processEvents site")
            connect_one = build_connector(sign_in_session())
            self._ask_venue(
                eid,
                f"Signing in to {eid.capitalize()} in the browser",
                lambda: sds.connect_browser_venue(eid, connect_one, client_id),
                lambda answered: self._browser_connected(eid, master, answered),
                lambda exc: self._browser_not_connected(eid, exc),
                self._keep_feedback,
            )

        def _browser_not_connected(self, eid: str, exc: BaseException) -> None:
            """Write a browser sign-in that was refused or gave no answer in time."""
            self._set_feedback(f"{eid.capitalize()} not connected: {exc}", "error")
            if self._status_log:
                self._status_log.log(
                    f"{eid.capitalize()} sign-in refused: {exc}", "error"
                )
            self._sync_credential_kind(self._bound_venue())

        def _browser_connected(self, eid: str, master: str, answered: dict) -> None:
            """Store what one browser sign-in of *eid* issued and write its words."""
            from src.core.encryption import encrypt
            from src.core.settings import ExchangeConfig

            self._sync_credential_kind(self._bound_venue())
            config = ExchangeConfig(exchange_id=eid, display_name=eid.capitalize())
            config.mcp_client_id_enc = encrypt(answered["client_id"], master)
            config.mcp_bearer_enc = encrypt(answered["bearer"], master)
            self._sm.add_exchange(config)
            self._list_exchange_once(eid)
            self._refresh_exchange_status()
            words = str(answered["words"])
            if answered["refusal"]:
                words = words + " " + str(answered["refusal"])
            level = str(answered["level"])
            self._set_feedback(words, level)
            if self._status_log:
                self._status_log.log(words, level)

        def _list_exchange_once(self, eid: str) -> None:
            """Draw ``eid`` in ``_exchange_list`` while no line names it yet."""
            from .main_tabs.settings_dialog_surface import (
                NO_MATCH_INDEX,
                listed_exchange_position,
            )

            drawn = [
                self._exchange_list.item(at).text()
                for at in range(self._exchange_list.count())
            ]
            if listed_exchange_position(drawn, eid) == NO_MATCH_INDEX:
                self._exchange_list.addItem(f"{eid.capitalize()} ({eid})")

        def _remove_exchange(self) -> None:
            item = self._exchange_list.currentItem()
            if not item:
                self._set_feedback("Select an exchange to remove.", "warning")
                return
            text = item.text()
            eid = text.split("(")[-1].rstrip(")")
            from src.exchange.credential_state import forget

            from .main_tabs.settings_dialog_surface import (
                remove_question,
                remove_refusal,
                removed_feedback_text,
                resting_orders_at,
                venue_line,
            )

            fleet = self._window_fleet()
            resting = (
                {} if remove_refusal(eid, fleet) else resting_orders_at(eid, fleet)
            )
            question = remove_question(eid, resting)
            answer = sds.NO_BOX
            if question:
                reply = QMessageBox.question(
                    self,
                    sds.REMOVE_QUESTION_TITLE,
                    question,
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if reply != QMessageBox.StandardButton.Yes:
                    logger.info(
                        venue_line(
                            sds.VENUE_KEPT_HEAD,
                            eid,
                            sds.REMOVE_SELECTED_ROUTE,
                            sds.ANSWER_NO,
                            resting,
                        )
                    )
                    return
                answer = sds.ANSWER_YES
            refusal = remove_refusal(eid, fleet)
            if refusal:
                self._set_feedback(refusal, "warning")
                if self._status_log:
                    self._status_log.log(refusal, "warning")
                logger.info(
                    sds.VENUE_REFUSED_LINE_FORMAT.format(
                        name=eid.capitalize(),
                        route=sds.REMOVE_SELECTED_ROUTE,
                        why=refusal,
                    )
                )
                return
            self._sm.remove_exchange(eid)
            self._exchange_list.takeItem(self._exchange_list.row(item))
            self._exchange_list.setCurrentRow(sds.NO_VENUE_ROW)
            forget(eid)
            self._refresh_exchange_status()
            self._on_exchange_changed()
            self._set_feedback(removed_feedback_text(eid.capitalize()), "info")
            if self._status_log:
                self._status_log.log(f"Exchange removed: {eid}", "warning")
            logger.info(
                venue_line(
                    sds.VENUE_REMOVED_HEAD,
                    eid,
                    sds.REMOVE_SELECTED_ROUTE,
                    answer,
                    resting,
                )
            )

        def _create_ta_tab(self, section: str) -> QWidget:
            """``section``'s TA Weights page: each ``sds.SECTION_WEIGHT_SETS`` set, scrolled, its sliders kept in ``_weight_sliders``."""
            from PySide6.QtWidgets import QScrollArea

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            inner = QWidget()
            layout = QVBoxLayout(inner)
            layout.addWidget(QLabel(sds.TA_HEADING))
            for weight_set in sds.SECTION_WEIGHT_SETS[section]:
                holder = layout
                title = sds.WEIGHT_SET_TITLES.get(weight_set)
                if title:
                    group = QGroupBox(title)
                    holder = QVBoxLayout(group)
                    layout.addWidget(group)
                note = sds.READ_ONLY_WEIGHT_NOTES.get(weight_set)
                if note:
                    words = QLabel(note)
                    words.setWordWrap(True)
                    holder.addWidget(words)
                    continue
                self._weight_sliders[weight_set] = self._add_weight_rows(holder)
            layout.addStretch()
            scroll.setWidget(inner)
            return scroll

        def _add_weight_rows(self, layout: QVBoxLayout) -> dict:
            """One label, slider and figure row per ``sds.TA_INDICATOR_WEIGHTS`` indicator in ``layout``, the sliders by name."""
            from src.gui.main_tabs.settings_dialog_surface import (
                TA_LABEL_MIN_WIDTH,
                TA_SLIDER_RANGE,
                TA_SLIDER_SCALE,
                TA_VALUE_MIN_WIDTH,
                ta_label,
                ta_slider_value,
                ta_value_text,
            )

            sliders: dict = {}
            for ind_name, default_w in sds.TA_INDICATOR_WEIGHTS:
                row = QHBoxLayout()
                label = QLabel(ta_label(ind_name))
                label.setMinimumWidth(TA_LABEL_MIN_WIDTH)
                row.addWidget(label)
                slider = QSlider(Qt.Horizontal)
                slider.setRange(*TA_SLIDER_RANGE)
                slider.setValue(ta_slider_value(default_w))
                set_description(slider, sds.ta_tooltip(ind_name))
                row.addWidget(slider)
                val_label = QLabel(ta_value_text(default_w))
                val_label.setMinimumWidth(TA_VALUE_MIN_WIDTH)
                slider.valueChanged.connect(
                    lambda v, lbl=val_label: lbl.setText(
                        ta_value_text(v / TA_SLIDER_SCALE)
                    )
                )
                row.addWidget(val_label)
                sliders[ind_name] = slider
                layout.addLayout(row)
            return sliders

        def _create_phantom_tab(self, section: str) -> QWidget:
            """``section``'s Phantom Bots page, each control held as ``self._`` plus its ``sds.phantom_control_name``."""
            phantom_set = sds.SECTION_PHANTOM_SETS[section]
            w = QWidget()
            layout = QVBoxLayout(w)
            note = sds.PHANTOM_SET_NOTES.get(phantom_set)
            if note:
                words = QLabel(note)
                words.setWordWrap(True)
                layout.addWidget(words)

            enabled = QCheckBox(sds.PHANTOM_ENABLE_TEXT)
            enabled.setChecked(sds.PHANTOM_ENABLE_DEFAULT)
            layout.addWidget(enabled)

            layout.addWidget(QLabel(sds.PHANTOM_HEADING))
            timeframe = QComboBox()
            for tf in sds.PHANTOM_TIMEFRAMES:
                timeframe.addItem(tf, tf)
            timeframe.setCurrentIndex(timeframe.findData(sds.PHANTOM_TIMEFRAME_DEFAULT))
            layout.addWidget(timeframe)
            lock_group = QGroupBox(sds.LOCK_GROUP_TITLE)
            lock_form = QFormLayout(lock_group)
            lock = QSpinBox()
            lock.setRange(*sds.LOCK_CANDLES_RANGE)
            lock.setValue(sds.LOCK_CANDLE_DEFAULT)
            lock_form.addRow(sds.LOCK_CANDLES_LABEL, lock)
            layout.addWidget(lock_group)
            layout.addStretch()
            for name, held in (
                (sds.PHANTOM_ENABLE_NAME, enabled),
                (sds.PHANTOM_TIMEFRAME_NAME, timeframe),
                (sds.LOCK_CANDLES_NAME, lock),
            ):
                setattr(self, "_" + sds.phantom_control_name(name, phantom_set), held)
            return w

        def _create_theme_tab(self) -> QWidget:
            w = QWidget()
            layout = QVBoxLayout(w)

            layout.addWidget(QLabel("Visual Theme:"))
            self._theme_combo = QComboBox()
            from src.gui.theme_engine import THEMES

            for name, tokens in THEMES.items():
                self._theme_combo.addItem(tokens.display_name, name)
            layout.addWidget(self._theme_combo)

            layout.addWidget(QLabel("Accent Color:"))
            self._accent_color = QLineEdit()
            self._accent_color.setPlaceholderText("#00ffcc")
            layout.addWidget(self._accent_color)

            layout.addStretch()
            return w

        def _create_sound_tab(self) -> QWidget:
            w = QWidget()
            layout = QVBoxLayout(w)
            self._sound_enabled = QCheckBox("Enable sound notifications")
            self._sound_enabled.setChecked(True)
            layout.addWidget(self._sound_enabled)

            layout.addWidget(QLabel("Sound Events:"))
            self._sound_buy = QCheckBox("Buy order fills (blurb + squirt tone)")
            self._sound_buy.setChecked(True)
            layout.addWidget(self._sound_buy)

            self._sound_sell = QCheckBox("Sell order fills (bell + jingle tone)")
            self._sound_sell.setChecked(True)
            layout.addWidget(self._sound_sell)

            self._sound_error = QCheckBox("Errors (alert tone)")
            self._sound_error.setChecked(True)
            layout.addWidget(self._sound_error)

            self._sound_state = QCheckBox("Bot state changes (subtle click)")
            self._sound_state.setChecked(True)
            layout.addWidget(self._sound_state)

            self._sound_fire = QCheckBox("Scrum/Fold Fire (sniper rifle shot)")
            self._sound_fire.setChecked(True)
            layout.addWidget(self._sound_fire)

            self._sound_track = QCheckBox(
                "Tracking beeps (speeds up as bot closes on fire)"
            )
            self._sound_track.setChecked(True)
            layout.addWidget(self._sound_track)

            self._sound_profit = QCheckBox("P/L increase (coins dropping into bucket)")
            self._sound_profit.setChecked(True)
            layout.addWidget(self._sound_profit)

            self._sound_drip = QCheckBox("Accumulation (water drip)")
            self._sound_drip.setChecked(True)
            layout.addWidget(self._sound_drip)

            vol_row = QHBoxLayout()
            vol_row.addWidget(QLabel("SFX Volume:"))
            self._sound_volume = QSlider(Qt.Horizontal)
            self._sound_volume.setRange(0, 100)
            self._sound_volume.setValue(70)
            vol_row.addWidget(self._sound_volume)
            self._vol_label = QLabel("70%")
            self._sound_volume.valueChanged.connect(
                lambda v: self._vol_label.setText(f"{v}%")
            )
            # Volume is baked into each sample at synth time, so the
            # cache is cleared here.
            self._sound_volume.valueChanged.connect(self._on_sfx_volume_changed)
            vol_row.addWidget(self._vol_label)
            layout.addLayout(vol_row)

            from src.gui.main_tabs.settings_dialog_surface import SOUND_CONFIG_FIELDS

            for _key, name in SOUND_CONFIG_FIELDS:
                getattr(self, f"_{name}").toggled.connect(self._push_sound_config)

            tips = {name: tip for _text, name, tip in sds.SOUND_TEST_BUTTONS}
            test_row = QHBoxLayout()
            test_buy = QPushButton("Test Buy")
            set_description(test_buy, tips["buy"])
            test_buy.clicked.connect(lambda: self._test_sound("buy"))
            test_row.addWidget(test_buy)
            test_sell = QPushButton("Test Sell")
            set_description(test_sell, tips["sell"])
            test_sell.clicked.connect(lambda: self._test_sound("sell"))
            test_row.addWidget(test_sell)
            test_fire = QPushButton("Test Fire")
            set_description(test_fire, tips["fire"])
            test_fire.clicked.connect(lambda: self._test_sound("fire"))
            test_row.addWidget(test_fire)
            test_track = QPushButton("Test Track")
            set_description(test_track, tips["track"])
            test_track.clicked.connect(lambda: self._test_sound("track"))
            test_row.addWidget(test_track)
            test_profit = QPushButton("Test Profit")
            set_description(test_profit, tips["profit"])
            test_profit.clicked.connect(lambda: self._test_sound("profit"))
            test_row.addWidget(test_profit)
            test_drip = QPushButton("Test Drip")
            set_description(test_drip, tips["drip"])
            test_drip.clicked.connect(lambda: self._test_sound("drip"))
            test_row.addWidget(test_drip)
            layout.addLayout(test_row)

            layout.addStretch()
            return w

        def _on_sfx_volume_changed(self, v: int) -> None:
            """Hand the engine this page's switches at volume ``v``, in percent.

            ``update_config`` drops the engine's own cache, because each sample
            bakes its volume when it is made. The switches come from
            ``SOUND_CONFIG_FIELDS``, which is also what ``_sound_rows`` persists.
            """
            try:
                from src.core.sound_engine import SoundConfig, get_sound_engine
                from src.gui.main_tabs.settings_dialog_surface import (
                    SOUND_CONFIG_FIELDS,
                    VOLUME_SCALE,
                )

                asked = {
                    key: getattr(self, f"_{name}").isChecked()
                    for key, name in SOUND_CONFIG_FIELDS
                }
                get_sound_engine().update_config(
                    SoundConfig(volume=v / VOLUME_SCALE, **asked)
                )
            except Exception as _sf_exc:  # noqa: BLE001
                logger.warning("sound settings did not reach the engine: %s", _sf_exc)

        def _push_sound_config(self) -> None:
            """Hand the engine every switch at the volume the slider is showing.

            Wired to each sound box, so one box ticked on its own reaches the
            engine without the slider moving.
            """
            self._on_sfx_volume_changed(self._sound_volume.value())

        def _test_sound(self, name: str) -> None:
            from src.core.sound_engine import get_sound_engine

            self._push_sound_config()
            get_sound_engine().play(name)

        def _create_sms_tab(self) -> QWidget:
            from PySide6.QtWidgets import QFormLayout as QFL, QScrollArea

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

            inner = QWidget()
            layout = QVBoxLayout(inner)
            layout.setSpacing(8)

            self._sms_enabled = QCheckBox("Enable SMS notifications")
            layout.addWidget(self._sms_enabled)

            provider_group = QGroupBox("SMS Provider")
            pf = QFL(provider_group)
            pf.setSpacing(6)
            pf.setContentsMargins(8, 16, 8, 8)

            from src.core.sms_engine import CARRIER_GATEWAYS, FIELD_BOUNDS, SMSConfig
            from src.gui.main_tabs.settings_dialog_surface import SMS_PROVIDERS

            built = SMSConfig()

            self._sms_provider = QComboBox()
            self._sms_provider.setMinimumHeight(28)
            for label, value in SMS_PROVIDERS:
                self._sms_provider.addItem(label, value)
            pf.addRow("Provider:", self._sms_provider)

            self._sms_phone = QLineEdit()
            self._sms_phone.setMinimumHeight(28)
            self._sms_phone.setPlaceholderText("+15551234567")
            pf.addRow("Phone Number:", self._sms_phone)

            self._sms_twilio_sid = QLineEdit()
            self._sms_twilio_sid.setMinimumHeight(28)
            self._sms_twilio_sid.setPlaceholderText("AC...")
            pf.addRow("Twilio Account SID:", self._sms_twilio_sid)

            self._sms_twilio_token = QLineEdit()
            self._sms_twilio_token.setMinimumHeight(28)
            self._sms_twilio_token.setEchoMode(QLineEdit.Password)
            self._sms_twilio_token.setPlaceholderText(
                "Auth token from the Twilio console"
            )
            pf.addRow("Twilio Auth Token:", self._sms_twilio_token)

            self._sms_twilio_from = QLineEdit()
            self._sms_twilio_from.setMinimumHeight(28)
            self._sms_twilio_from.setPlaceholderText("+15559876543")
            pf.addRow("Twilio From Number:", self._sms_twilio_from)

            sep = QLabel("Email Gateway Settings")
            sep.setStyleSheet("color: #00cccc; font-weight: bold; margin-top: 6px;")
            pf.addRow(sep)

            self._sms_carrier = QComboBox()
            self._sms_carrier.setMinimumHeight(28)
            for carrier in CARRIER_GATEWAYS:
                self._sms_carrier.addItem(carrier)
            self._sms_carrier.currentIndexChanged.connect(
                lambda _at: self._fill_gateway_email()
            )
            pf.addRow("Carrier:", self._sms_carrier)

            self._sms_gateway = QLineEdit()
            self._sms_gateway.setMinimumHeight(28)
            self._sms_gateway.setPlaceholderText("5551234567@vtext.com")
            pf.addRow("Gateway Email:", self._sms_gateway)

            self._sms_smtp_user = QLineEdit()
            self._sms_smtp_user.setMinimumHeight(28)
            self._sms_smtp_user.setPlaceholderText("your.email@gmail.com")
            pf.addRow("SMTP Username:", self._sms_smtp_user)

            self._sms_smtp_pass = QLineEdit()
            self._sms_smtp_pass.setMinimumHeight(28)
            self._sms_smtp_pass.setEchoMode(QLineEdit.Password)
            self._sms_smtp_pass.setPlaceholderText(
                "App password (not regular password)"
            )
            pf.addRow("SMTP Password:", self._sms_smtp_pass)

            self._sms_smtp_server = QLineEdit()
            self._sms_smtp_server.setMinimumHeight(28)
            self._sms_smtp_server.setPlaceholderText(built.smtp_server)
            pf.addRow("Mail Server:", self._sms_smtp_server)

            self._sms_smtp_port = QSpinBox()
            self._sms_smtp_port.setMinimumHeight(28)
            self._sms_smtp_port.setRange(*FIELD_BOUNDS["smtp_port"])
            self._sms_smtp_port.setValue(built.smtp_port)
            pf.addRow("Mail Port:", self._sms_smtp_port)

            layout.addWidget(provider_group)

            events_group = QGroupBox("Notification Events")
            ef = QFL(events_group)
            ef.setSpacing(6)
            ef.setContentsMargins(8, 16, 8, 8)
            self._sms_buy = QCheckBox("Buy fills")
            self._sms_buy.setChecked(built.notify_buy_fills)
            ef.addRow(self._sms_buy)
            self._sms_sell = QCheckBox("Sell fills")
            self._sms_sell.setChecked(built.notify_sell_fills)
            ef.addRow(self._sms_sell)
            self._sms_state = QCheckBox("Bot state changes (start/stop/error)")
            self._sms_state.setChecked(built.notify_bot_state_changes)
            ef.addRow(self._sms_state)
            self._sms_errors = QCheckBox("API errors and failures")
            self._sms_errors.setChecked(built.notify_errors)
            ef.addRow(self._sms_errors)
            self._sms_pl = QCheckBox("P/L threshold alerts")
            ef.addRow(self._sms_pl)
            self._sms_pl_amount = QDoubleSpinBox()
            self._sms_pl_amount.setMinimumHeight(28)
            self._sms_pl_amount.setRange(*FIELD_BOUNDS["pl_threshold_amount"])
            self._sms_pl_amount.setValue(built.pl_threshold_amount)
            self._sms_pl_amount.setPrefix("$")
            ef.addRow("P/L threshold:", self._sms_pl_amount)
            self._sms_balance = QCheckBox("Low balance warnings")
            ef.addRow(self._sms_balance)
            self._sms_connection = QCheckBox("Exchange connection status")
            ef.addRow(self._sms_connection)
            self._sms_daily_summary = QCheckBox(
                sds.spec_for("sms_daily_summary")["text"]
            )
            ef.addRow(self._sms_daily_summary)
            self._sms_consensus_flip = QCheckBox(
                sds.spec_for("sms_consensus_flip")["text"]
            )
            ef.addRow(self._sms_consensus_flip)
            self._sms_spread = QCheckBox(sds.spec_for("sms_spread")["text"])
            ef.addRow(self._sms_spread)
            self._sms_risk_warning = QCheckBox(sds.spec_for("sms_risk_warning")["text"])
            ef.addRow(self._sms_risk_warning)

            layout.addWidget(events_group)

            rate_group = QGroupBox("Rate Limiting")
            rf = QFL(rate_group)
            rf.setSpacing(6)
            rf.setContentsMargins(8, 16, 8, 8)
            delivery = sds.spec_for("sms_delivery")
            self._sms_delivery = QComboBox()
            self._sms_delivery.setMinimumHeight(delivery["min_height"])
            for label, value in delivery["items"]:
                self._sms_delivery.addItem(label, value)
            rf.addRow(delivery["label"], self._sms_delivery)
            self._sms_max_hour = QSpinBox()
            self._sms_max_hour.setMinimumHeight(28)
            self._sms_max_hour.setRange(*FIELD_BOUNDS["max_messages_per_hour"])
            self._sms_max_hour.setValue(built.max_messages_per_hour)
            rf.addRow("Max messages per hour:", self._sms_max_hour)
            self._sms_cooldown = QSpinBox()
            self._sms_cooldown.setMinimumHeight(28)
            self._sms_cooldown.setRange(*FIELD_BOUNDS["cooldown_seconds"])
            self._sms_cooldown.setValue(built.cooldown_seconds)
            self._sms_cooldown.setSuffix(" sec")
            rf.addRow("Min time between messages:", self._sms_cooldown)
            layout.addWidget(rate_group)

            layout.addStretch()
            scroll.setWidget(inner)
            return scroll

        def _create_ai_monitor_tab(self) -> QWidget:
            from PySide6.QtWidgets import QScrollArea

            QFL = QFormLayout
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            inner = QWidget()
            layout = QVBoxLayout(inner)
            layout.setSpacing(12)

            api_group = QGroupBox("Claude API Connection")
            af = QFL(api_group)
            af.setSpacing(6)
            af.setContentsMargins(8, 16, 8, 8)

            self._ai_api_key = QLineEdit()
            self._ai_api_key.setMinimumHeight(28)
            self._ai_api_key.setEchoMode(QLineEdit.Password)
            self._ai_api_key.setPlaceholderText("sk-ant-api03-...")
            af.addRow("Anthropic API Key:", self._ai_api_key)

            self._ai_interval = QDoubleSpinBox()
            self._ai_interval.setMinimumHeight(28)
            self._ai_interval.setRange(0.5, 24.0)
            self._ai_interval.setValue(sds.AI_BUILT.interval_hours)
            self._ai_interval.setSuffix(" hours")
            self._ai_interval.setDecimals(1)
            af.addRow("Check interval:", self._ai_interval)

            layout.addWidget(api_group)

            hs_group = QGroupBox("Handshake Authentication")
            hf = QFL(hs_group)
            hf.setSpacing(6)
            hf.setContentsMargins(8, 16, 8, 8)

            info = QLabel(
                "The connect phrase is embedded in the system prompt sent to Claude.\n"
                "The confirm phrase is what Claude must respond with to prove identity.\n"
                "Change both phrases together. Keep them secret."
            )
            info.setStyleSheet("color: #888; font-size: 10px;")
            info.setWordWrap(True)
            hf.addRow(info)

            self._ai_connect_phrase = QLineEdit()
            self._ai_connect_phrase.setMinimumHeight(28)
            self._ai_connect_phrase.setPlaceholderText("acervator-heapbuilder-live")
            hf.addRow("Connect phrase:", self._ai_connect_phrase)

            self._ai_confirm_phrase = QLineEdit()
            self._ai_confirm_phrase.setMinimumHeight(28)
            self._ai_confirm_phrase.setPlaceholderText("the-heap-grows-by-accumulation")
            hf.addRow("Confirm phrase:", self._ai_confirm_phrase)

            layout.addWidget(hs_group)

            bh_group = QGroupBox("Monitor Behavior")
            bf = QFL(bh_group)
            bf.setSpacing(6)
            bf.setContentsMargins(8, 16, 8, 8)

            self._ai_enabled = QCheckBox("Enable AI Monitor feedback loop")
            self._ai_enabled.setChecked(False)
            bf.addRow(self._ai_enabled)

            self._ai_auto_handshake = QCheckBox("Auto-handshake on first analysis")
            self._ai_auto_handshake.setChecked(True)
            bf.addRow(self._ai_auto_handshake)

            self._ai_log_feedback = QCheckBox("Log AI feedback to trade journal")
            self._ai_log_feedback.setChecked(True)
            bf.addRow(self._ai_log_feedback)

            layout.addWidget(bh_group)

            st_group = QGroupBox("Connection Status")
            sf = QFL(st_group)
            sf.setSpacing(4)
            sf.setContentsMargins(8, 16, 8, 8)

            self._ai_status = QLabel("Not connected")
            self._ai_status.setStyleSheet("color: #888; font-weight: bold;")
            sf.addRow("Status:", self._ai_status)

            self._ai_hash = QLabel("—")
            self._ai_hash.setStyleSheet("color: #666; font-family: Consolas;")
            sf.addRow("Journal hash:", self._ai_hash)

            self._ai_checks = QLabel("0")
            sf.addRow("Checks completed:", self._ai_checks)

            self._ai_test_btn = QPushButton("Test Handshake")
            set_description(self._ai_test_btn, sds.BUTTON_TOOLTIPS["ai_test_btn"])
            self._ai_test_btn.setMinimumHeight(32)
            self._ai_test_btn.setStyleSheet(
                "background: #1a3a4a; color: #00ddff; border: 1px solid #00aacc; "
                "border-radius: 4px; font-weight: bold;"
            )
            self._ai_test_btn.clicked.connect(self._test_ai_handshake)
            sf.addRow(self._ai_test_btn)

            layout.addWidget(st_group)

            layout.addStretch()
            scroll.setWidget(inner)
            return scroll

        def _test_ai_handshake(self):
            """Trigger a test handshake (informational only — real handshake needs async)."""
            key = self._ai_api_key.text().strip()
            connect = self._ai_connect_phrase.text().strip()
            confirm = self._ai_confirm_phrase.text().strip()
            if not key:
                self._ai_status.setText("No API key entered")
                self._ai_status.setStyleSheet("color: #ff3366; font-weight: bold;")
                return
            if not connect or not confirm:
                self._ai_status.setText("Phrases required")
                self._ai_status.setStyleSheet("color: #ff3366; font-weight: bold;")
                return
            self._ai_status.setText("Settings saved — handshake runs on next bot cycle")
            self._ai_status.setStyleSheet("color: #00ddff; font-weight: bold;")

        def _show_text(self, combo: QComboBox, value: object) -> None:
            """Shows ``value`` in a drop-down, by its row or as typed text.

            A fixed list that does not offer ``value`` raises ``LookupError``
            for ``_show_stored`` to catch, so the row the build chose is named
            in the log and ``_save`` leaves the stored name alone.
            """
            at = combo.findText(str(value))
            if at >= 0:
                combo.setCurrentIndex(at)
            elif _combo_takes_typed_text(combo):
                combo.setCurrentText(str(value))
            else:
                raise LookupError(REFUSED_ITEM.format(found=value))

        def _show_data(self, combo: QComboBox, value: object) -> None:
            """Shows the drop-down row carrying ``value``.

            A list that holds no row for ``value`` raises ``LookupError`` the
            way ``_show_text`` raises it.
            """
            at = combo.findData(value)
            if at < 0:
                raise LookupError(REFUSED_ITEM.format(found=value))
            combo.setCurrentIndex(at)

        def _stored_rows(self) -> tuple:
            """Every setting this dialog persists at the top level of the store.

            One row carries the store key, the read off its control, the write
            back into that control, and what stands in for a store without the
            key. ``_save`` and ``_load_current`` walk these same rows, so no row
            can be written without also being loaded.
            """
            from src.core.settings import (
                FRED_API_KEY_SETTING,
                LOCAL_CURRENCY_SETTING,
                SEC_CONTACT_SETTING,
            )
            from src.gui.main_tabs.settings_dialog_surface import (
                ACCENT_DEFAULT,
                LOCAL_CURRENCY_DEFAULT,
                THEME_DEFAULT,
            )

            return (
                (
                    "username",
                    lambda: self._username.text().strip(),
                    self._username.setText,
                    "",
                ),
                (
                    LOCAL_CURRENCY_SETTING,
                    self._local_currency.currentText,
                    _ItemWriter(self._local_currency, self._show_text),
                    LOCAL_CURRENCY_DEFAULT,
                ),
                (
                    SEC_CONTACT_SETTING,
                    lambda: self._sec_contact.text().strip(),
                    self._sec_contact.setText,
                    "",
                ),
                (
                    FRED_API_KEY_SETTING,
                    lambda: self._fred_api_key.text().strip(),
                    self._fred_api_key.setText,
                    "",
                ),
                *self._phantom_rows(sds.LIVE_PHANTOMS),
                (
                    "theme",
                    self._theme_combo.currentData,
                    _ItemWriter(self._theme_combo, self._show_data),
                    THEME_DEFAULT,
                ),
                (
                    "accent_color",
                    lambda: self._accent_color.text().strip(),
                    self._accent_color.setText,
                    ACCENT_DEFAULT,
                ),
            )

        def _stored_groups(self) -> tuple:
            """Every group this dialog persists as one key, with the rows inside it.

            A row reads and writes the same way a ``_stored_rows`` row does.
            """
            from src.core.sms_engine import SETTINGS_GROUP as MESSAGE_CHANNELS_GROUP_KEY

            return (
                (
                    "ai_monitor",
                    (
                        (
                            "api_key",
                            lambda: self._ai_api_key.text().strip(),
                            self._ai_api_key.setText,
                            "",
                        ),
                        (
                            "interval_hours",
                            self._ai_interval.value,
                            self._put_stored(self._ai_interval),
                            sds.AI_BUILT.interval_hours,
                        ),
                        (
                            "connect_phrase",
                            lambda: self._ai_connect_phrase.text().strip(),
                            self._ai_connect_phrase.setText,
                            "",
                        ),
                        (
                            "confirm_phrase",
                            lambda: self._ai_confirm_phrase.text().strip(),
                            self._ai_confirm_phrase.setText,
                            "",
                        ),
                        (
                            "enabled",
                            self._ai_enabled.isChecked,
                            lambda value: self._ai_enabled.setChecked(bool(value)),
                            False,
                        ),
                        (
                            "auto_handshake",
                            self._ai_auto_handshake.isChecked,
                            lambda value: self._ai_auto_handshake.setChecked(
                                bool(value)
                            ),
                            True,
                        ),
                        (
                            "log_feedback",
                            self._ai_log_feedback.isChecked,
                            lambda value: self._ai_log_feedback.setChecked(bool(value)),
                            True,
                        ),
                    ),
                ),
                (sds.TA_WEIGHT_GROUP_KEY, self._ta_weight_rows(sds.LIVE_WEIGHTS)),
                ("sound", self._sound_rows()),
                (MESSAGE_CHANNELS_GROUP_KEY, self._sms_rows()),
            )

        def _sim_option_rows(self) -> tuple:
            """Each value kept in the Simulator's own options file: key, control read, control write, stored read, store write."""
            from src.simulator.sim_options import (
                PAUSE_LIVE_KEY,
                SIMULTANEOUS_BOTS_KEY,
                pause_live,
                simultaneous_bots,
                store_pause_live,
                store_simultaneous_bots,
            )

            return (
                (
                    SIMULTANEOUS_BOTS_KEY,
                    self._sim_bots.value,
                    self._put_stored(self._sim_bots),
                    simultaneous_bots,
                    store_simultaneous_bots,
                ),
                (
                    PAUSE_LIVE_KEY,
                    self._pause_live.isChecked,
                    self._pause_live.setChecked,
                    pause_live,
                    store_pause_live,
                ),
            )

        def _fill_gateway_email(self) -> None:
            """Build the Gateway Email row from the carrier and the typed number.

            A number the carrier's gateway cannot address, and the manual choice,
            both leave the row as the operator left it.
            """
            from src.core.sms_engine import gateway_address

            built = gateway_address(
                self._sms_carrier.currentText(), self._sms_phone.text()
            )
            if built:
                self._sms_gateway.setText(built)

        def _sms_rows(self) -> tuple:
            """One ``_stored_groups`` row per SMS page control.

            ``SMS_CONFIG_FIELDS`` pairs each ``SMSConfig`` field with the control
            carrying it, and the control's spec kind decides how a row reads it.
            """
            from src.core.sms_engine import SMSConfig
            from src.gui.main_tabs.settings_dialog_surface import (
                CHECK,
                COMBO_DATA,
                COMBO_TEXT,
                DOUBLE_SPIN,
                LINE,
                SMS_CONFIG_FIELDS,
                spec_for,
            )

            built = SMSConfig()

            def pick_text(box) -> Callable[[object], None]:
                # findText and setCurrentIndex are the two calls both builds'
                # drop-downs answer; isEditable is Qt's alone.
                def put(value: object) -> None:
                    at = box.findText(str(value))
                    if at >= 0:
                        box.setCurrentIndex(at)

                return put

            def row(key: str, name: str) -> tuple:
                box = getattr(self, f"_{name}")
                fallback = getattr(built, key)
                kind = spec_for(name)["kind"]
                if kind == CHECK:
                    return (
                        key,
                        box.isChecked,
                        lambda value: box.setChecked(bool(value)),
                        fallback,
                    )
                if kind == LINE:
                    return (key, lambda: box.text().strip(), box.setText, fallback)
                if kind == COMBO_DATA:
                    return (
                        key,
                        box.currentData,
                        lambda value: self._show_data(box, value),
                        fallback,
                    )
                if kind == COMBO_TEXT:
                    return (key, box.currentText, pick_text(box), fallback)
                if kind == DOUBLE_SPIN:
                    return (key, box.value, self._put_stored(box), fallback)
                return (
                    key,
                    box.value,
                    self._put_stored(box),
                    fallback,
                )

            return tuple(row(key, name) for key, name in SMS_CONFIG_FIELDS)

        def _sound_rows(self) -> tuple:
            """One ``_stored_groups`` row per sound switch, plus the volume.

            The slider shows whole percent and ``SoundConfig.volume`` holds a
            fraction, so the volume row divides out and multiplies back.
            """
            from src.core.sound_engine import SoundConfig
            from src.gui.main_tabs.settings_dialog_surface import (
                SOUND_CONFIG_FIELDS,
                VOLUME_SCALE,
            )

            built = SoundConfig()

            def show(box) -> Callable[[object], None]:
                return lambda value: box.setChecked(bool(value))

            switches = tuple(
                (
                    key,
                    getattr(self, f"_{name}").isChecked,
                    show(getattr(self, f"_{name}")),
                    getattr(built, key),
                )
                for key, name in SOUND_CONFIG_FIELDS
            )
            return switches + (
                (
                    "volume",
                    lambda: self._sound_volume.value() / VOLUME_SCALE,
                    self._put_stored(self._sound_volume, VOLUME_SCALE),
                    built.volume,
                ),
            )

        def _ta_weight_rows(self, weight_set: str = sds.LIVE_WEIGHTS) -> tuple:
            """One stored row per ``weight_set`` slider.

            A slider holds the weight times ``TA_SLIDER_SCALE``, so a row reads
            the weight out of the position and writes the position back in.
            """
            from src.gui.main_tabs.settings_dialog_surface import TA_SLIDER_SCALE

            sliders = self._weight_sliders[weight_set]

            def read(name: str) -> Callable[[], float]:
                return lambda: (sliders[name].value() / TA_SLIDER_SCALE)

            return tuple(
                (
                    name,
                    read(name),
                    self._put_stored(sliders[name], TA_SLIDER_SCALE),
                    figure,
                )
                for name, figure in sds.TA_INDICATOR_WEIGHTS
            )

        def _live_weights(self) -> dict:
            """The twelve weights Live's bots vote at, read from ``_sm``'s ``TA_WEIGHT_GROUP_KEY``."""
            from src.trading.ta_engine import weights_from_settings

            held = self._sm.get(sds.TA_WEIGHT_GROUP_KEY, {}) if self._sm else {}
            return weights_from_settings(held if isinstance(held, dict) else {})

        def _weight_set_stores(self) -> tuple:
            """Each set kept in its own file: the set, its stored read and its store write."""
            from functools import partial

            from src.paper import paper_options
            from src.simulator import sim_options

            return (
                (
                    sds.BACK_TEST_WEIGHTS,
                    partial(
                        sim_options.ta_weights,
                        sim_options.BACK_TEST_WEIGHTS_KEY,
                        self._live_weights,
                    ),
                    partial(
                        sim_options.store_ta_weights, sim_options.BACK_TEST_WEIGHTS_KEY
                    ),
                ),
                (
                    sds.BATTERY_WEIGHTS,
                    partial(
                        sim_options.ta_weights,
                        sim_options.BATTERY_WEIGHTS_KEY,
                        self._live_weights,
                    ),
                    partial(
                        sim_options.store_ta_weights, sim_options.BATTERY_WEIGHTS_KEY
                    ),
                ),
                (
                    sds.PAPER_WEIGHTS,
                    partial(paper_options.ta_weights, self._live_weights),
                    paper_options.store_ta_weights,
                ),
            )

        def _phantom_rows(self, phantom_set: str = sds.LIVE_PHANTOMS) -> tuple:
            """One stored row per ``phantom_set`` Phantom Bots control, keyed by its ``sds.PHANTOM_FIELDS`` field."""
            enabled, timeframe, lock = (
                getattr(self, "_" + sds.phantom_control_name(name, phantom_set))
                for name in (
                    sds.PHANTOM_ENABLE_NAME,
                    sds.PHANTOM_TIMEFRAME_NAME,
                    sds.LOCK_CANDLES_NAME,
                )
            )
            controls = {
                sds.PHANTOM_ENABLE_NAME: (
                    enabled.isChecked,
                    lambda value: enabled.setChecked(bool(value)),
                ),
                sds.PHANTOM_TIMEFRAME_NAME: (
                    timeframe.currentData,
                    _ItemWriter(timeframe, self._show_data),
                ),
                sds.LOCK_CANDLES_NAME: (lock.value, self._put_stored(lock)),
            }
            return tuple(
                (key, *controls[name], fallback)
                for key, name, fallback in sds.PHANTOM_FIELDS
            )

        def _live_phantoms(self) -> dict:
            """The three Phantom Bots values Live's wizards open on, read from ``_sm``."""
            return {
                key: self._sm.get(key, fallback) if self._sm else fallback
                for key, _name, fallback in sds.PHANTOM_FIELDS
            }

        def _phantom_set_stores(self) -> tuple:
            """Each section whose Phantom Bots set has its own file: the section, its stored read and its store write."""
            from functools import partial

            from src.paper import paper_options
            from src.simulator import sim_options

            return (
                (
                    sds.SIMULATOR_SECTION,
                    partial(sim_options.phantom_defaults, self._live_phantoms),
                    sim_options.store_phantom_defaults,
                ),
                (
                    sds.PAPER_SECTION,
                    partial(paper_options.phantom_defaults, self._live_phantoms),
                    paper_options.store_phantom_defaults,
                ),
            )

        def _put_stored(
            self, box: object, scale: float = 1.0
        ) -> Callable[[object], None]:
            """A writer that puts one stored figure into ``box``, admitted first.

            ``as_box_figure`` is the admission, read against ``box``'s own span
            divided by ``scale``, so a slider holding whole percent admits the
            fraction the engine stores. A refused figure raises for
            ``_show_stored`` to catch, and the returned writer carries ``box``
            so ``_show_stored`` can mark the control it left behind.
            """
            return _StoredWriter(box, scale)

        def _show_stored(
            self,
            key: str,
            show: Callable[[object], None],
            value: object,
            read: Callable[[], object] | None = None,
        ) -> None:
            """Puts one stored value into its control.

            A value the control refuses leaves that control on its build figure,
            names ``key`` in the log, marks the control with the dash the
            platform draws for a figure it cannot read, and records what the
            control holds so ``_save`` can tell an untouched control from one the
            operator moved.
            """
            try:
                show(value)
                self._refused.pop(key, None)
            except READER_FAULTS as exc:
                logger.warning("Settings kept the default for %s: %s", key, exc)
                # Marked first: the mark moves a spin box to where its dash
                # draws, and the reading recorded has to be the one the
                # control is left holding.
                self._mark_refused(key, show)
                self._refused[key] = read() if read is not None else _NO_READING

        def _mark_refused(self, key: str, show: object) -> None:
            """Draw the platform's dash on the control ``show`` writes into.

            A control that holds no number of its own carries the refusal in its
            tooltip instead, and a spin box prints the dash in place of a figure
            until the operator moves it.
            """
            from .main_tabs.settings_dialog_surface import (
                REFUSED_FIGURE_COLOR,
                REFUSED_FIGURE_TEXT,
                refused_item_tooltip,
                refused_tooltip,
            )

            box = getattr(show, "box", None) or getattr(show, "__self__", None)
            if box is None:
                return
            said = (
                refused_item_tooltip
                if callable(getattr(box, "findText", None))
                else refused_tooltip
            )
            if callable(getattr(box, "setSpecialValueText", None)):
                box.setSpecialValueText(REFUSED_FIGURE_TEXT)
                box.setValue(box.minimum())
                box.valueChanged.connect(
                    lambda _v, _b=box, _k=key: self._clear_refused(_b, _k)
                )
                box.lineEdit().textEdited.connect(
                    lambda typed, _b=box: _b.setProperty(TYPED_TEXT_PROPERTY, typed)
                )
                box.editingFinished.connect(
                    lambda _b=box, _k=key: self._clear_typed(_b, _k)
                )
            if callable(getattr(box, "setStyleSheet", None)):
                box.setStyleSheet(f"color: {REFUSED_FIGURE_COLOR};")
            if callable(getattr(box, "setToolTip", None)):
                set_description(box, said())

        def _clear_refused(self, box: object, key: str) -> None:
            """Take the dash off ``box`` and drop ``key`` from ``_refused``, so Save
            writes the figure the operator set, its lowest one included."""
            box.setSpecialValueText("")
            box.setStyleSheet("")
            self._refused.pop(key, None)

        def _clear_typed(self, box: object, key: str) -> None:
            """Take the dash off ``box`` when the text typed into it is a figure it takes."""
            typed = box.property(TYPED_TEXT_PROPERTY)
            box.setProperty(TYPED_TEXT_PROPERTY, None)
            if isinstance(typed, str) and _accepts(box, typed):
                self._clear_refused(box, key)

        def _untouched_since_refusal(
            self, key: str, read: Callable[[], object]
        ) -> bool:
            """Whether ``key``'s control still holds what the refusal left in it.

            True keeps ``_save`` off that row, so the stored value the control
            could not read stays as it is rather than being overwritten with a
            build figure the operator never set.
            """
            if key not in self._refused:
                return False
            try:
                holding = read()
            except READER_FAULTS:
                return True
            left = self._refused[key]
            if left is _NO_READING:
                return False
            kept = holding == left
            if kept:
                logger.warning("Settings left %s as it was stored", key)
            return bool(kept)

        def _load_current(self) -> None:
            if not self._sm:
                return
            for key, read, show, fallback in self._stored_rows():
                self._show_stored(key, show, self._sm.get(key, fallback), read)
            for group, rows in self._stored_groups():
                stored = self._sm.get(group, {})
                for key, read, show, fallback in rows:
                    self._show_stored(
                        f"{group}.{key}", show, stored.get(key, fallback), read
                    )
            for key, read, show, held, _write in self._sim_option_rows():
                self._show_stored(f"{sds.SIM_OPTIONS_GROUP}.{key}", show, held(), read)
            for weight_set, held, _write in self._weight_set_stores():
                stored = held()
                group = weight_set + sds.TA_WEIGHT_GROUP_KEY
                for key, read, show, fallback in self._ta_weight_rows(weight_set):
                    self._show_stored(
                        f"{group}.{key}", show, stored.get(key, fallback), read
                    )
            for section, held, _write in self._phantom_set_stores():
                stored = held()
                phantom_set = sds.SECTION_PHANTOM_SETS[section]
                for key, read, show, fallback in self._phantom_rows(phantom_set):
                    self._show_stored(
                        phantom_set + key, show, stored.get(key, fallback), read
                    )
            for exch in self._sm.list_exchanges():
                _eid = (exch.get("exchange_id", "") or "").lower()
                if not acs.serves(_eid, self._wing):
                    continue
                self._list_exchange_once(_eid)
            self._push_sound_config()

        def _settle_username_rename(self) -> bool:
            """Put the Username question to the operator before any setting is written.

            The name in that row is the passphrase every stored venue secret is
            sealed under, so a Save that changes it over a stored credential
            either reseals every secret under the new phrase or puts the stored
            name back in the row. ``_save`` calls this before its own write loop
            and writes whichever name the answer left in the row, so no secret is
            left under a phrase nothing rebuilds.

            Nothing reseals without the press. A reseal that cannot finish leaves
            both the name and the stored secrets as they were.
            """
            stored = str(self._sm.get(sds.USERNAME_KEY, "") or "")
            typed = self._username.text().strip()
            answer = sds.username_rename_consequence(
                stored, typed, self._sm.list_exchanges()
            )
            if not answer["asks"]:
                return True

            reply = QMessageBox.question(
                self,
                sds.RENAME_BOX_TITLE,
                answer["words"],
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                self._username.setText(stored)
                if self._status_log:
                    self._status_log.log(sds.RENAME_KEPT_LOG, "warning")
                return True

            from src.core.encryption import rekey_credential_stores, vault_phrase

            try:
                moved = rekey_credential_stores(
                    self._sm, vault_phrase(stored), vault_phrase(typed)
                )
            except (OSError, ValueError, KeyError) as exc:
                self._username.setText(stored)
                logger.warning("username rename abandoned: %s", exc)
                if self._status_log:
                    self._status_log.log(
                        sds.RENAME_FAILED_LOG_FORMAT.format(error=exc), "error"
                    )
                return True

            if self._status_log:
                resealed = moved["resealed"]
                self._status_log.log(
                    sds.RENAME_RESEALED_LOG_FORMAT.format(
                        count=len(resealed),
                        names=sds.RENAME_NAMES_JOIN.join(resealed),
                    ),
                    "success",
                )
                refused = moved["refused"]
                if refused:
                    self._status_log.log(
                        sds.RENAME_REFUSED_LOG_FORMAT.format(
                            count=len(refused),
                            names=sds.RENAME_NAMES_JOIN.join(refused),
                        ),
                        "error",
                    )
            return True

        def _settle_fleet_lock(self) -> None:
            """Put the Fleet Lock question to the operator, then seal, reseal or clear.

            ``sds.fleet_lock_intent`` is the whole decision and
            ``_seal_fleet_lock``, ``_reseal_fleet_lock`` and
            ``_clear_fleet_lock`` are the three that touch a file, each reached
            only after the operator answers Yes to the question that names what
            it does. A build whose ``_fleet_lock_drawn`` answers False is left
            alone, so no Save reports a question it had no rows to put.
            """
            if not self._fleet_lock_drawn():
                return
            answer = sds.fleet_lock_intent(
                self._fleet_lock_held(),
                self._lock_phrase.text(),
                self._lock_confirm.text(),
                self._lock_clear.isChecked(),
                self._fleet_lock_opened(),
            )
            action = answer["action"]
            if action == sds.FLEET_LOCK_NOTHING:
                return
            if not answer["asks"]:
                self._log_fleet_lock(answer["refusal"], "warning")
                return
            reply = QMessageBox.question(
                self,
                answer["title"],
                answer["words"],
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                self._log_fleet_lock(sds.FLEET_LOCK_KEPT_LOG, "warning")
                return
            typed = self._lock_phrase.text()
            try:
                if action == sds.FLEET_LOCK_SET:
                    self._seal_fleet_lock(typed)
                elif action == sds.FLEET_LOCK_CHANGE:
                    self._reseal_fleet_lock(typed)
                else:
                    self._clear_fleet_lock(typed)
            except (OSError, ValueError, KeyError) as exc:
                logger.warning("fleet lock abandoned: %s", exc)
                self._log_fleet_lock(
                    sds.FLEET_LOCK_REFUSED_LOG_FORMAT.format(error=exc), "error"
                )
            self._lock_phrase.clear()
            self._lock_confirm.clear()
            self._lock_clear.setChecked(False)
            self._show_fleet_lock_state()

        def _state_manager(self):
            """The saved-fleet reader this dialog reseals through.

            The window that opened this dialog holds the one the fleet runs on,
            and ``src/core/state_manager.py, in StateManager`` resolves the same
            file for a reader built here where that window holds none.
            """
            from src.core.state_manager import StateManager

            manager = getattr(self._window_fleet(), "_state_manager", None)
            return manager if manager is not None else StateManager()

        def _window_fleet(self) -> object:
            """Answer the ``BotManager`` the opening window runs, or None."""
            return getattr(self.parent(), "_bot_manager", None)

        def _move_vault(self, old_phrase: str, new_phrase: str) -> dict:
            """Reseal every stored venue secret from *old_phrase* to *new_phrase*.

            ``src/core/encryption.py, in rekey_credential_stores`` carries both
            stores, and a venue it could not open keeps the tokens it had and is
            named under ``refused``.
            """
            from src.core.encryption import rekey_credential_stores

            return rekey_credential_stores(self._sm, old_phrase, new_phrase)

        def _username_phrase(self) -> str:
            """The vault phrase an install holding no master key builds.

            ``src/core/encryption.py, in username_phrase`` answers it off the
            stored Username whether or not this session holds a key, which
            ``in vault_phrase`` would not while the lock is open.
            """
            from src.core.encryption import username_phrase

            return username_phrase(str(self._sm.get(sds.USERNAME_KEY, "") or ""))

        def _seal_fleet_lock(self, typed: str) -> None:
            """Mint a master key, seal it under *typed*, and move the fleet and the vault.

            The sealed key is opened again before it reaches disk, so a seal
            that does not round-trip writes nothing; the latch is set through
            ``reseal_on_disk`` before the vault moves, so the saved fleet is
            never the thing left behind.
            """
            from src.core.encryption import (
                hold_master_key,
                master_key_phrase,
                open_master_key,
                seal_master_key,
                write_master_key,
            )

            was = self._username_phrase()
            sealed = seal_master_key(typed)
            key = open_master_key(sealed, typed)
            write_master_key(sealed)
            hold_master_key(key)
            if not self._state_manager().reseal_on_disk():
                self._log_fleet_lock(sds.FLEET_LOCK_STATE_REFUSED_LOG, "error")
            moved = self._move_vault(was, master_key_phrase(key))
            self._report_vault_move(sds.FLEET_LOCK_SET_LOG_FORMAT, moved)

        def _reseal_fleet_lock(self, typed: str) -> None:
            """Seal the held master key under *typed* and write it over the key file.

            Nothing but the key file moves: ``src/core/encryption.py, in
            vault_phrase`` and the fleet payload are both keyed on the master
            key, and ``seal_master_key`` is given the key this session already
            holds.
            """
            from src.core.encryption import (
                held_master_key,
                seal_master_key,
                write_master_key,
            )

            key = held_master_key()
            if key is None:
                self._log_fleet_lock(sds.FLEET_LOCK_CHANGE_NEEDS_UNLOCK_LOG, "warning")
                return
            write_master_key(seal_master_key(typed, key))
            self._log_fleet_lock(sds.FLEET_LOCK_CHANGED_LOG, "success")

        def _clear_fleet_lock(self, typed: str) -> None:
            """Destroy the sealed key and the vault *typed* opens, the key file last.

            ``src/core/state_manager.py, in unseal_on_disk`` has to write the
            fleet back in plain text before ``master_key_path`` is unlinked, and
            a run that stops before it keeps the sealed key, so a second press
            of Clear is the recovery at every point.
            """
            from src.core.encryption import (
                hold_master_key,
                master_key_phrase,
                master_key_path,
                open_master_key,
                read_master_key,
            )

            sealed = read_master_key()
            if sealed is None:
                self._log_fleet_lock(sds.FLEET_LOCK_WRONG_PHRASE_LOG, "warning")
                return
            try:
                key = open_master_key(sealed, typed)
            except ValueError:
                self._log_fleet_lock(sds.FLEET_LOCK_WRONG_PHRASE_LOG, "warning")
                return
            back_to = self._username_phrase()
            hold_master_key(key)
            moved = self._move_vault(master_key_phrase(key), back_to)
            if self._state_manager().unseal_on_disk():
                master_key_path().unlink(missing_ok=True)
                self._report_vault_move(sds.FLEET_LOCK_CLEARED_LOG_FORMAT, moved)
                return
            hold_master_key(None)
            self._log_fleet_lock(sds.FLEET_LOCK_CLEAR_INCOMPLETE_LOG, "error")

        def _report_vault_move(self, words: str, moved: dict) -> None:
            """Put what ``_move_vault`` resealed, and what it refused, on the status log.

            ``sds.FLEET_LOCK_REFUSED_LOG_FORMAT`` is not this refusal: a venue
            under ``refused`` keeps the tokens it had and is named through
            ``sds.RENAME_REFUSED_LOG_FORMAT``.
            """
            resealed = moved["resealed"]
            self._log_fleet_lock(
                words.format(
                    count=len(resealed),
                    names=sds.RENAME_NAMES_JOIN.join(resealed),
                ),
                "success",
            )
            refused = moved["refused"]
            if refused:
                self._log_fleet_lock(
                    sds.RENAME_REFUSED_LOG_FORMAT.format(
                        count=len(refused),
                        names=sds.RENAME_NAMES_JOIN.join(refused),
                    ),
                    "error",
                )

        def _save(self) -> None:
            """Save all settings and close. ALWAYS closes the dialog."""
            import sys

            print("[SETTINGS] _save called", file=sys.stderr, flush=True)

            if not self._sm:
                print(
                    "[SETTINGS] No settings manager, closing",
                    file=sys.stderr,
                    flush=True,
                )
                self.accept()
                return

            try:
                write_username = self._settle_username_rename()
            except RENAME_FAULTS as _rn_exc:
                write_username = False
                logger.warning(
                    "Username question not put; the stored name is kept: %s", _rn_exc
                )

            try:
                self._settle_fleet_lock()
            except RENAME_FAULTS as _fl_exc:
                logger.warning(
                    "Fleet Lock question not put; the lock is kept: %s", _fl_exc
                )

            # A setting that fails to save never blocks the close.
            pairs = {key: read for key, read, _show, _fallback in self._stored_rows()}
            saved = 0
            failed: list[str] = []
            for key, getter in pairs.items():
                if key == sds.USERNAME_KEY and not write_username:
                    continue
                if self._untouched_since_refusal(key, getter):
                    continue
                try:
                    self._sm.set(key, getter())
                    saved += 1
                except Exception as e:
                    failed.append(f"{key} ({e})")
                    print(f"[SETTINGS ERROR] {key}: {e}", file=sys.stderr, flush=True)

            for group, rows in self._stored_groups():
                kept = {
                    key: read()
                    for key, read, _show, _fallback in rows
                    if not self._untouched_since_refusal(f"{group}.{key}", read)
                }
                if not kept:
                    continue
                try:
                    # A group the store holds as something other than a mapping
                    # cannot be merged into, so only the kept rows are written.
                    held = self._sm.get(group, {})
                    under = dict(held) if isinstance(held, dict) else {}
                    self._sm.set(group, {**under, **kept})
                    saved += 1
                except Exception as e:
                    failed.append(f"{group} ({e})")
                    print(f"[SETTINGS ERROR] {group}: {e}", file=sys.stderr, flush=True)

            for key, read, _show, _held, write in self._sim_option_rows():
                named = f"{sds.SIM_OPTIONS_GROUP}.{key}"
                if self._untouched_since_refusal(named, read):
                    continue
                try:
                    write(read())
                    saved += 1
                except (OSError, TypeError, ValueError) as e:
                    failed.append(f"{named} ({e})")
                    print(f"[SETTINGS ERROR] {named}: {e}", file=sys.stderr, flush=True)

            for weight_set, held, write in self._weight_set_stores():
                group = weight_set + sds.TA_WEIGHT_GROUP_KEY
                kept = {
                    key: read()
                    for key, read, _show, _fallback in self._ta_weight_rows(weight_set)
                    if not self._untouched_since_refusal(f"{group}.{key}", read)
                }
                if not kept:
                    continue
                try:
                    write({**held(), **kept})
                    saved += 1
                except (OSError, TypeError, ValueError) as e:
                    failed.append(f"{group} ({e})")
                    print(f"[SETTINGS ERROR] {group}: {e}", file=sys.stderr, flush=True)

            for section, held, write in self._phantom_set_stores():
                phantom_set = sds.SECTION_PHANTOM_SETS[section]
                kept = {
                    key: read()
                    for key, read, _show, _fallback in self._phantom_rows(phantom_set)
                    if not self._untouched_since_refusal(phantom_set + key, read)
                }
                if not kept:
                    continue
                named = f"{section} {sds.PHANTOM_TAB}"
                try:
                    write({**held(), **kept})
                    saved += 1
                except (OSError, TypeError, ValueError) as e:
                    failed.append(f"{named} ({e})")
                    print(f"[SETTINGS ERROR] {named}: {e}", file=sys.stderr, flush=True)

            try:
                self.settings_changed.emit()
            except Exception as _sf_exc:  # noqa: BLE001
                logger.warning(
                    "settings save step failed — a field may not have persisted: %s",
                    _sf_exc,
                )

            try:
                if self._status_log:
                    if failed:
                        self._status_log.log(
                            f"Settings PARTIALLY saved: {saved} ok, "
                            f"{len(failed)} FAILED — {'; '.join(failed)}",
                            "error",
                        )
                    else:
                        self._status_log.log(
                            f"Settings saved ({saved} groups).", "success"
                        )
            except Exception as _sf_exc:  # noqa: BLE001
                logger.warning(
                    "settings save step failed — a field may not have persisted: %s",
                    _sf_exc,
                )

            print(
                f"[SETTINGS] Saved {saved} groups, closing dialog",
                file=sys.stderr,
                flush=True,
            )

            # Wrapped and last: a message box must not be able to
            # strand the dialog open.
            if failed:
                try:
                    QMessageBox.warning(
                        self,
                        "Settings partially saved",
                        f"{saved} setting group(s) saved, but "
                        f"{len(failed)} FAILED and were discarded:\n\n"
                        + "\n".join(f"  • {f}" for f in failed)
                        + "\n\nThese values are NOT persisted and will "
                        "revert when the dialog is reopened.",
                    )
                except Exception as _mb_exc:  # noqa: BLE001
                    logger.warning("could not show partial-save warning: %s", _mb_exc)

            self.accept()
