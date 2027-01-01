"""settings_dialog_surface.py -- the Settings dialog, without Qt.

Describes the window the operator opens from the Settings menu. The
``TOP_TABS`` row holds the pages and the ``SECTION_PAGES`` sections, each
section with its own row of sub-tabs, above one Cancel and one Save button.

``SettingsDialogModel`` holds the dialog's state. ``build`` lays out
every tab and then seeds every control from the settings store, which is
the order the shipped dialog does it in. ``save`` runs the Save button
and reports which groups persisted and which were discarded.
``test_api_connection``, ``add_exchange`` and ``remove_exchange`` run the
three Exchanges buttons. ``sfx_volume_changed``, ``test_sound`` and
``test_ai_handshake`` run the rest.

``SettingsSource``, ``StatusLogSink``, ``ValidatorSource``,
``ValidationResult`` and ``SoundEngineSink`` are plain stand-ins for the
settings store, the status line, the credential checker and the sound
engine, so the dialog can be driven over the bridge from values alone.
Nothing here reaches the operator's settings file: a ``SettingsSource``
holds its values in memory and records every write.

``src.core.desktop_bridge`` registers ``view_model`` as the handler for
the ``settings_dialog.state`` method, which is how the Electron renderer
reaches it. Every value below is written out here rather than read from
``src.gui.settings_dialog``, and nothing compares the two copies. Three
values are not written out and so cannot drift: the twelve indicator weights
read ``ta_engine.DEFAULT_WEIGHTS``, and ``exchange_status_rows`` and
``passphrase_exchange_ids`` read the venue registries.
Nothing here imports Qt, and nothing runs at import time that
reads a clock, opens a file or reaches a network.
"""

from __future__ import annotations

import math
from dataclasses import asdict
from functools import partial
from typing import Any, Optional

from ...core.encryption import looks_like_pem, unescape_pem_newlines, vault_phrase
from ...exchange.ccxt_connector import FIAT_CURRENCY_CODES, credential_hints
from ...exchange.market_lists import FRED_NOTICE
from ...exchange.timeframes import ALL_TIMEFRAMES
from ...core.settings import (
    CREDENTIAL_FIELDS,
    FRED_API_KEY_SETTING,
    LOCAL_CURRENCY_SETTING,
    SEC_CONTACT_SETTING,
    AIMonitorSettings,
    AppSettings,
    ExchangeConfig,
)
from ...core.sms_engine import (
    BATCH_INTERVALS,
    CARRIER_GATEWAYS,
    EMAIL_GATEWAY,
    FIELD_BOUNDS,
    IMMEDIATE,
    SETTINGS_GROUP,
    TWILIO,
    SMSConfig,
    gateway_address,
)
from ...simulator.sim_options import (
    DEFAULT_PAUSE_LIVE,
    DEFAULT_SIMULTANEOUS_BOTS,
    LEAST_SIMULTANEOUS_BOTS,
    most_simultaneous_bots,
)
from ...trading.ta_engine import DEFAULT_WEIGHTS
from ..color_alpha import ALPHA_HIGHEST, rgba
from .indicator_panel_surface import ABSENT_CELL_TEXT
from .init_wizard_surface import PHRASE_FIELD_PROMPT

#: The Simulator bots box's span: ``LEAST_SIMULTANEOUS_BOTS`` up to this computer's processor count.
SIM_BOTS_RANGE = (LEAST_SIMULTANEOUS_BOTS, most_simultaneous_bots())

#: The Simulator bots box's opening figure, before ``sim_options.simultaneous_bots`` is read.
SIM_BOTS_DEFAULT = DEFAULT_SIMULTANEOUS_BOTS

#: The Pause Live During Simulations box's opening tick, before ``sim_options.pause_live`` is read.
PAUSE_LIVE_DEFAULT = DEFAULT_PAUSE_LIVE

#: The SMS Delivery box's choices: each message at once, or one batch per ``BATCH_INTERVALS`` length.
SMS_DELIVERY_ITEMS = (("Immediate", IMMEDIATE),) + tuple(
    (f"Batch every {interval}", interval) for interval in BATCH_INTERVALS
)

#: The API Key and API Secret words the Add form opens with, before a venue press.
OPENING_CREDENTIAL_HINTS = credential_hints("")

#: The Local Currency box's codes: every ``FIAT_CURRENCY_CODES`` code, in name order.
LOCAL_CURRENCY_ITEMS = tuple(sorted(FIAT_CURRENCY_CODES))

#: The Local Currency box's opening code and its fallback, declared once by the store.
LOCAL_CURRENCY_DEFAULT = str(getattr(AppSettings(), LOCAL_CURRENCY_SETTING))

METHOD = "settings_dialog.state"

ACCESSIBLE_NAME = ""

#: The name a screen reader announces for the Qt dialog.
DIALOG_ACCESSIBLE_NAME = "Settings Dialog"

WINDOW_TITLE_FORMAT = "Settings — {wing} Wing"
PLAIN_WINDOW_TITLE = "Settings"
MINIMUM_SIZE = (700, 600)

CRYPTO_WING = "crypto"
STOCK_WING = "stock"
KNOWN_WINGS = (CRYPTO_WING, STOCK_WING)
DEFAULT_WING = CRYPTO_WING

#: The wing each asset class name reaches. `asset_class_surface.normalise`
#: answers `stocks`, where this module's own wing word is `stock`.
CLASS_WINGS = {"crypto": CRYPTO_WING, "stocks": STOCK_WING}

USER_TAB = "User"
EXCHANGE_TAB = "Exchanges"
TA_TAB = "TA Weights"
PHANTOM_TAB = "Phantom Bots"
THEME_TAB = "Theme"
SOUND_TAB = "Sound"
SMS_TAB = "SMS"
AI_TAB = "AI Monitor"
SIM_OPTIONS_TAB = "Options"

SIMULATOR_SECTION = "Simulator"
PAPER_SECTION = "Paper"
LIVE_SECTION = "Live"

#: Each section on the top row, and the pages its own row of sub-tabs holds.
SECTION_PAGES = {
    SIMULATOR_SECTION: (SIM_OPTIONS_TAB, TA_TAB, PHANTOM_TAB),
    PAPER_SECTION: (EXCHANGE_TAB, TA_TAB, PHANTOM_TAB),
    LIVE_SECTION: (EXCHANGE_TAB, TA_TAB, PHANTOM_TAB),
}

#: The ``SECTION_PAGES`` pages each section builds with its own controls and store.
SECTION_OWN_PAGES = (TA_TAB, PHANTOM_TAB)

#: The top row in painted order, each entry a page or a ``SECTION_PAGES`` section.
TOP_TABS = (
    USER_TAB,
    SIMULATOR_SECTION,
    PAPER_SECTION,
    LIVE_SECTION,
    THEME_TAB,
    SOUND_TAB,
    SMS_TAB,
    AI_TAB,
)

#: The section a page opens under when a caller names the page and no section.
PAGE_HOME_SECTION = {
    EXCHANGE_TAB: LIVE_SECTION,
    TA_TAB: LIVE_SECTION,
    PHANTOM_TAB: LIVE_SECTION,
}


def _pages_in_order() -> tuple:
    """Every page ``TOP_TABS`` reaches, each once, sections opened in place."""
    found: list = []
    for title in TOP_TABS:
        for page in SECTION_PAGES.get(title, (title,)):
            if page not in found:
                found.append(page)
    return tuple(found)


TAB_TITLES = _pages_in_order()


def home_section(page: Any) -> str:
    """The section ``page`` opens under when named alone, empty for a ``TOP_TABS`` page."""
    if page in TOP_TABS:
        return ""
    held = [one for one, pages in SECTION_PAGES.items() if page in pages]
    return PAGE_HOME_SECTION.get(page, held[0] if held else "")


def page_place(title: Any, section: Any = "") -> tuple:
    """The section and page a press on ``title`` shows; page empty for a section, both empty when unknown."""
    title = str(title or "")
    section = str(section or "")
    if title in SECTION_PAGES.get(section, ()):
        return section, title
    if title in SECTION_PAGES:
        return title, ""
    if title in TOP_TABS:
        return "", title
    home = home_section(title)
    return (home, title) if home else ("", "")


SETTINGS_MENU_ROUTE = "File > Settings"
ADD_EXCHANGE_MENU_ROUTE = "Exchange > Add Exchange"
LIVE_EXCHANGE_ROW_ROUTE = "the Live venue row +Exchange button"
GET_STARTED_ROUTE = "the Get Started Add button"
REACT_LIVE_ROUTE = "the React Live page Add button"
START_ROUTE = "Start with no stored key"

#: The page ``MainWindow._run_settings_window`` shows for each route into Settings.
ROUTE_PAGES = {
    SETTINGS_MENU_ROUTE: USER_TAB,
    ADD_EXCHANGE_MENU_ROUTE: EXCHANGE_TAB,
    LIVE_EXCHANGE_ROW_ROUTE: EXCHANGE_TAB,
    GET_STARTED_ROUTE: EXCHANGE_TAB,
    REACT_LIVE_ROUTE: EXCHANGE_TAB,
    START_ROUTE: EXCHANGE_TAB,
}

SETTINGS_OPENED = "SETTINGS OPENED"
SETTINGS_WRONG_PAGE = "SETTINGS OPENED ON THE WRONG PAGE"
SETTINGS_OPENED_FORMAT = (
    "{head} from {route}, {sector} class: {shown} page, the route opens {asked}"
)
SETTINGS_VENUE_FORMAT = "; {asked} asked, {pressed} pressed"
SETTINGS_CLOSED_FORMAT = (
    "SETTINGS CLOSED from {route}: {pressed} Save pressed, "
    "{applied} reached the running window"
)
#: The log line each build writes once it reads the pixels its top row needs.
TOP_ROW_FIT_FORMAT = (
    "SETTINGS TOP ROW: {needed} px wide on one line, {free} px free on the "
    "screen, window {width} px wide"
)
NO_PAGE_SHOWN = "no"
NO_VENUE_PRESSED = "none"

TAB_TOOLTIPS = {
    USER_TAB: (
        "Your user name, your local currency, your SEC contact and the Fleet Lock "
        "password."
    ),
    SIMULATOR_SECTION: "The Simulator's own settings, kept apart from Live's.",
    SIM_OPTIONS_TAB: (
        "How many Simulator bots run at once, and whether a run pauses Live's bots."
    ),
    PAPER_SECTION: (
        "The Paper Trader's settings. Exchanges is Live's page, with Live's venue "
        "keys. TA Weights and Phantom Bots are Paper's own."
    ),
    LIVE_SECTION: (
        "Live's settings: the venue keys Live trades with, the TA Weights its bots "
        "vote at, and new bots' phantom choices."
    ),
    EXCHANGE_TAB: "Add, test and remove exchange keys, and see each venue's state.",
    TA_TAB: "How much each indicator's vote counts, for this section's bots alone.",
    PHANTOM_TAB: "Phantom bot choices each new bot of this section starts with.",
    THEME_TAB: "The colour theme and accent colour.",
    SOUND_TAB: "Which events play a sound, and how loud.",
    SMS_TAB: (
        "Text message alerts: how they are sent, which events send them, and how "
        "often."
    ),
    AI_TAB: "The AI Monitor's API key, handshake phrases and behaviour.",
}

SCROLLING_TABS = (TA_TAB, SMS_TAB, AI_TAB)

CANCEL_BUTTON_TEXT = "Cancel"
SAVE_BUTTON_TEXT = "Save"
SAVE_BUTTON_STYLE = "font-weight: bold; padding: 6px 24px;"
ACCENT_PROPERTY = "accent"
DANGER_PROPERTY = "danger"

from .. import design_system as ds  # noqa: E402
from . import asset_class_surface as acs  # noqa: E402

STRONG_OPEN = "<b>"
STRONG_CLOSE = "</b>"
STRONG_WEIGHT = "bold"

STOCK_BANNER_LEAD = "Stock Wing:"
#: The banner's first sentence, which ``stock_banner_tail`` fills from ``offered_brokers``.
STOCK_BANNER_BROKERS = (
    " {count} brokers are offered here, each with a connector this program "
    "builds: {names}. "
)
STOCK_BANNER_REST = (
    "The form below takes each one's key and secret. "
    "A broker the program signs in at a browser keeps its own "
    "Connect with a Browser press. "
    "Test Connection answers where a credential can be checked without a "
    "session; elsewhere the Start press checks it."
)
STOCK_BANNER_WORD_WRAP = True

ALPHA_SCALE = ALPHA_HIGHEST
ALPHA_RECIPROCAL = 1.0 / ALPHA_SCALE
COLOUR_OPEN = "rgba("
COLOUR_JOIN = ","
COLOUR_CLOSE = ")"

BANNER_TINT = "#6699ff"
BANNER_TINT_RGB = (102, 153, 255)
BANNER_FILL_ALPHA = 30
BANNER_EDGE_ALPHA = 85
BANNER_BORDER_WIDTH_PX = 1
BANNER_BORDER_KIND = "solid"
BANNER_PADDING_PX = 8
BANNER_RADIUS_PX = 4


def banner_colour(alpha: Any) -> str:
    """The banner tint at `alpha`, built by `src.gui.color_alpha.rgba`.

    `COLOUR_OPEN` / `COLOUR_JOIN` / `COLOUR_CLOSE` publish the same
    format to the React side.
    """
    return rgba(BANNER_TINT, alpha)


STOCK_BANNER_STYLE_FORMAT = (
    "background: {fill}; "
    "color: {tint}; border: {width}px {kind} {edge}; "
    "padding: {padding}px; border-radius: {radius}px;"
)
STOCK_BANNER_STYLE = STOCK_BANNER_STYLE_FORMAT.format(
    fill=banner_colour(BANNER_FILL_ALPHA),
    tint=BANNER_TINT,
    width=BANNER_BORDER_WIDTH_PX,
    kind=BANNER_BORDER_KIND,
    edge=banner_colour(BANNER_EDGE_ALPHA),
    padding=BANNER_PADDING_PX,
    radius=BANNER_RADIUS_PX,
)
#: Why Test Connection refuses one venue. ``credential_route_held`` is the
#: reading, and ``api_validator.validate_credentials`` is the route it asks
#: after.
NO_CREDENTIAL_TEST_TIP = (
    "Nothing here checks this venue's key without a session. Add stores it; "
    "Start opens one and reports the answer."
)

#: What the feedback row carries for a venue id no registry holds a connector
#: for. ``connector_held`` is the reading.
NO_CONNECTOR_PROMPT = (
    "{name} has no connector registered, so a credential stored for it would "
    "be read by nothing."
)

#: The verification-code row and its words. One venue grants an access token
#: only after the operator approves this application on the venue's own page,
#: which then shows him a short code. That page redirects nowhere, so no
#: listener can collect the code and he pastes it into this row instead.
VERIFICATION_CODE_LABEL = "Verification Code:"
VERIFICATION_CODE_PLACEHOLDER = "Code the venue showed you after you approved"
VERIFICATION_CODE_TOOLTIP = (
    "Approve this application on the venue's page, then paste the code it "
    "shows. It is used once and never saved."
)

CRYPTO_LIST_LABEL = "Configured Crypto Exchanges:"
STOCK_LIST_LABEL = "Configured Stock Brokers:"
CRYPTO_ADD_GROUP = "Add Crypto Exchange"
ADD_GROUP_FORMAT = "Add {name} {noun}"
REMOVE_BUTTON_TEXT = "Remove Selected"

EXCHANGE_STATUS_LABEL = "Exchange Status"

VENUE_STATE_VALIDATED = "validated"
VENUE_STATE_LOST = "lost"
VENUE_STATE_FORMAT_CHECKED = "format_checked"
VENUE_STATE_UNSET = "unset"
#: A stored entry whose venue ``venue_classes`` lists under no sector.
VENUE_STATE_NOT_OFFERED = "not_offered"

#: The ``design_system`` token each venue state paints with. Only a venue's own
#: answer reaches ``SUCCESS``; a format check draws the resting colour.
VENUE_STATE_TOKENS = {
    VENUE_STATE_VALIDATED: "SUCCESS",
    VENUE_STATE_LOST: "ERROR",
    VENUE_STATE_FORMAT_CHECKED: "STATUS_NEUTRAL",
    VENUE_STATE_UNSET: "STATUS_NEUTRAL",
    VENUE_STATE_NOT_OFFERED: "WARNING",
}
VENUE_STATE_COLOURS = {
    VENUE_STATE_VALIDATED: ds.SUCCESS,
    VENUE_STATE_LOST: ds.ERROR,
    VENUE_STATE_FORMAT_CHECKED: ds.STATUS_NEUTRAL,
    VENUE_STATE_UNSET: ds.STATUS_NEUTRAL,
    VENUE_STATE_NOT_OFFERED: ds.WARNING,
}
VENUE_STATE_WORDS = {
    VENUE_STATE_VALIDATED: "credentials validated",
    VENUE_STATE_LOST: "API connection lost",
    VENUE_STATE_FORMAT_CHECKED: "credential format checked, no venue asked",
    VENUE_STATE_UNSET: "no valid credentials: never asked, or the venue refused one",
    VENUE_STATE_NOT_OFFERED: "stored, and listed under no sector",
}
VENUE_ROW_FORMAT = "{name} ({venue})"
VENUE_ROW_STYLE = (
    "color: {colour}; border: none; border-left: 3px solid {colour}; "
    "background: " + ds.SURFACE_CONTROL + "; padding: 4px 8px; text-align: left;"
)
VENUE_ROW_TOOLTIP = "{name} — {words}. Press to enter credentials."
NOT_OFFERED_ROW_TOOLTIP = (
    "{name} — {words}. Press it, then Remove Selected, to delete the stored entry."
)
#: What the feedback row carries once a ``VENUE_STATE_NOT_OFFERED`` row is pressed.
NOT_OFFERED_PROMPT = (
    "{name} is listed under no sector, so Add stores nothing for it. "
    "Remove Selected deletes its stored entry."
)
VENUE_FORM_BOUND = "Enter credentials for {name}."

#: The Add form's Exchange row while no venue button is pressed.
NO_VENUE_CHOSEN = "Press a venue above to choose it."

#: The Exchange Status row a dialog holds while no venue button is pressed.
NO_VENUE_ROW = -1

#: Why Test Connection and Test and Add refuse before reading a credential.
NO_VENUE_FEEDBACK = "Press a venue above to choose one first."

#: The venues one page of the Exchange Status array holds. Past this a pages
#: button draws and the array still never scrolls.
VENUE_PAGE_HOLDS = 16

#: The columns one page divides into, so a further venue adds a row and never
#: a column. Four, because ``VENUE_PAGE_HOLDS`` then fills four rows of four
#: exactly, and the widest venue label measures 152px with its padding against
#: the 164px each of four columns holds in a dialog at its 700px floor.
VENUE_GRID_COLUMNS = 4

#: The lines one venue button is tall enough for, so a label too wide for one
#: line breaks on its space instead of being clipped.
VENUE_BUTTON_LINES = 2

VENUE_PAGES_FORMAT = "Page {page} of {pages} ▸"
VENUE_PAGES_TOOLTIP = "Press for page {next} of {pages}."

LOCK_GROUP_TITLE = "Higher-TF Lock Settings"
SMS_PROVIDER_GROUP_TITLE = "SMS Provider"
SMS_EVENTS_GROUP_TITLE = "Notification Events"
SMS_RATE_GROUP_TITLE = "Rate Limiting"
AI_API_GROUP_TITLE = "Claude API Connection"
AI_HANDSHAKE_GROUP_TITLE = "Handshake Authentication"
AI_BEHAVIOUR_GROUP_TITLE = "Monitor Behavior"
AI_STATUS_GROUP_TITLE = "Connection Status"

TA_HEADING = "Adjust indicator weights in the voting engine."
PHANTOM_HEADING = "Default Phantom Timeframes:"
THEME_HEADING = "Visual Theme:"
ACCENT_HEADING = "Accent Color:"
SOUND_EVENTS_HEADING = "Sound Events:"
VOLUME_HEADING = "SFX Volume:"
SMS_GATEWAY_HEADING = "Email Gateway Settings"
SMS_GATEWAY_HEADING_STYLE = "color: #00cccc; font-weight: bold; margin-top: 6px;"

AI_INFO_TEXT = (
    "The connect phrase is embedded in the system prompt sent to Claude.\n"
    "The confirm phrase is what Claude must respond with to prove identity.\n"
    "Change both phrases together. Keep them secret."
)
AI_INFO_STYLE = "color: #888; font-size: 10px;"
AI_INFO_WORD_WRAP = True

#: Read off DEFAULT_WEIGHTS so the page cannot hold a second set of figures.
TA_INDICATOR_WEIGHTS = tuple(DEFAULT_WEIGHTS.items())
TA_LABEL_FORMAT = "{name}:"
TA_VALUE_FORMAT = "{weight:.2f}"
TA_SLIDER_RANGE = (0, 200)
TA_SLIDER_SCALE = 100
TA_LABEL_MIN_WIDTH = 140
TA_VALUE_MIN_WIDTH = 40
TA_SLIDER_NAME_FORMAT = "{weight_set}ta_weight_{name}"

#: Each set of twelve weights is named by the prefix its sliders carry.
LIVE_WEIGHTS = ""
PAPER_WEIGHTS = "paper_"
VALIDATION_WEIGHTS = "sim_validation_"
BACK_TEST_WEIGHTS = "sim_back_test_"
BATTERY_WEIGHTS = "sim_battery_"

#: The heading each Simulator set draws under on its section's TA Weights page.
WEIGHT_SET_TITLES = {
    VALIDATION_WEIGHTS: "Validation",
    BACK_TEST_WEIGHTS: "Back Test",
    BATTERY_WEIGHTS: "Portfolio Battery",
}

#: The sets a TA Weights page shows and never edits, each with the words it draws.
READ_ONLY_WEIGHT_NOTES = {
    VALIDATION_WEIGHTS: (
        "Validation reads no set from this page. Each bot votes at the TA "
        "Weights Live recorded for it, which the YTD snapshot seats at each "
        "candle."
    ),
}

#: Each section's sets on its TA Weights page, in painted order.
SECTION_WEIGHT_SETS = {
    SIMULATOR_SECTION: (VALIDATION_WEIGHTS, BACK_TEST_WEIGHTS, BATTERY_WEIGHTS),
    PAPER_SECTION: (PAPER_WEIGHTS,),
    LIVE_SECTION: (LIVE_WEIGHTS,),
}

#: Every set whose twelve sliders a TA Weights page draws, in ``SECTION_WEIGHT_SETS`` order.
EDITED_WEIGHT_SETS = tuple(
    one
    for sets in SECTION_WEIGHT_SETS.values()
    for one in sets
    if one not in READ_ONLY_WEIGHT_NOTES
)


def ta_label(name: str) -> str:
    """The printed name of one indicator weight row."""
    return TA_LABEL_FORMAT.format(name=name.replace("_", " ").title())


def ta_slider_name(name: str, weight_set: str = LIVE_WEIGHTS) -> str:
    """The control name of ``weight_set``'s slider for the indicator ``name``."""
    return TA_SLIDER_NAME_FORMAT.format(weight_set=weight_set, name=name)


def ta_slider_value(weight: float) -> int:
    """One indicator weight as its slider position."""
    return int(round(weight * TA_SLIDER_SCALE))


def ta_value_text(weight: float) -> str:
    """One indicator weight as the figure printed beside its slider."""
    return TA_VALUE_FORMAT.format(weight=weight)


TA_TOOLTIP_FORMAT = (
    "How much the {name} vote counts in the voting engine, from zero to two."
)


def ta_tooltip(name: str) -> str:
    """The description the indicator ``name`` weight slider carries."""
    return TA_TOOLTIP_FORMAT.format(name=name.replace("_", " ").title())


PHANTOM_TIMEFRAMES = ALL_TIMEFRAMES
PHANTOM_TIMEFRAME_ITEMS = tuple((one, one) for one in PHANTOM_TIMEFRAMES)
#: The store declares the opening choice, so the page and the schema agree.
PHANTOM_TIMEFRAME_DEFAULT = AppSettings().default_phantom_timeframe

#: The lock spin box's opening figure and its fallback, declared once.
LOCK_CANDLE_DEFAULT = AppSettings().default_lock_candle_count

#: The phantom master box's opening state and its fallback, declared once.
PHANTOM_ENABLE_DEFAULT = AppSettings().default_enable_phantoms

PHANTOM_ENABLE_NAME = "phantoms_enabled"
PHANTOM_TIMEFRAME_NAME = "phantom_timeframe"
LOCK_CANDLES_NAME = "lock_candles"
PHANTOM_ENABLE_TEXT = "Enable Phantom Bots for Scrumming"
LOCK_CANDLES_LABEL = "Lock duration (candles):"
LOCK_CANDLES_RANGE = (1, 10)

#: Each section's Phantom Bots set is named by the prefix its controls carry.
LIVE_PHANTOMS = ""
PAPER_PHANTOMS = "paper_"
SIM_PHANTOMS = "sim_"

#: The Phantom Bots set each section's page shows and saves.
SECTION_PHANTOM_SETS = {
    SIMULATOR_SECTION: SIM_PHANTOMS,
    PAPER_SECTION: PAPER_PHANTOMS,
    LIVE_SECTION: LIVE_PHANTOMS,
}

#: The words a set's Phantom Bots page draws above its controls.
PHANTOM_SET_NOTES = {
    SIM_PHANTOMS: (
        "Each new Simulator bot opens its wizard on these choices. Validation "
        "reads none of them: each bot runs on the phantom values Live recorded "
        "for it."
    ),
}

#: Each Phantom Bots control's ``AppSettings`` field, control name and fallback.
PHANTOM_FIELDS = (
    ("default_enable_phantoms", PHANTOM_ENABLE_NAME, PHANTOM_ENABLE_DEFAULT),
    ("default_phantom_timeframe", PHANTOM_TIMEFRAME_NAME, PHANTOM_TIMEFRAME_DEFAULT),
    ("default_lock_candle_count", LOCK_CANDLES_NAME, LOCK_CANDLE_DEFAULT),
)


def phantom_control_name(name: str, phantom_set: str = LIVE_PHANTOMS) -> str:
    """The control name of ``phantom_set``'s Phantom Bots control ``name``."""
    return phantom_set + name


def phantom_specs(phantom_set: str = LIVE_PHANTOMS) -> tuple:
    """The three control specs of ``phantom_set``'s Phantom Bots page, in painted order."""
    return (
        {
            "tab": PHANTOM_TAB,
            "group": None,
            "label": None,
            "name": phantom_control_name(PHANTOM_ENABLE_NAME, phantom_set),
            "tooltip": (
                "Whether a new Scrumming bot starts with its phantom bots running."
            ),
            "kind": CHECK,
            "text": PHANTOM_ENABLE_TEXT,
            "checked": PHANTOM_ENABLE_DEFAULT,
        },
        {
            "tab": PHANTOM_TAB,
            "group": None,
            "label": None,
            "name": phantom_control_name(PHANTOM_TIMEFRAME_NAME, phantom_set),
            "kind": COMBO_DATA,
            "items": PHANTOM_TIMEFRAME_ITEMS,
            "current_data": PHANTOM_TIMEFRAME_DEFAULT,
            "tooltip": "The one phantom timeframe a new bot starts with",
        },
        {
            "tab": PHANTOM_TAB,
            "group": LOCK_GROUP_TITLE,
            "label": LOCK_CANDLES_LABEL,
            "name": phantom_control_name(LOCK_CANDLES_NAME, phantom_set),
            "tooltip": (
                "Candles a higher-timeframe lock lasts, for new bots. Nothing creates a "
                "lock today."
            ),
            "kind": SPIN,
            "range": LOCK_CANDLES_RANGE,
            "value": LOCK_CANDLE_DEFAULT,
        },
    )


THEME_ITEMS = (
    ("Cyberpunk Dark", "cyberpunk_dark"),
    ("Neon Light", "neon_light"),
    ("Classic Terminal", "classic_terminal"),
    ("Minimal Modern", "minimal_modern"),
    ("Glass & Metal", "glass_metal"),
)

#: Read off CARRIER_GATEWAYS so the picker cannot offer a name the engine has
#: no gateway template for.
CARRIER_NAMES = tuple(CARRIER_GATEWAYS)

#: The engine's own opening figures, so the page declares no second set.
SMS_BUILT = SMSConfig()

#: The stored AI Monitor group's own opening figures, read by `AI_LOAD_KEYS`
#: and by the `ai_interval` control spec.
AI_BUILT = AIMonitorSettings()

#: The printed label beside the value the send path tests, so the picker stores
#: a provider the engine routes on.
SMS_PROVIDERS = (
    ("Email-to-SMS Gateway", EMAIL_GATEWAY),
    ("Twilio API", TWILIO),
)
SMS_FORM_SPACING_PX = 6
SMS_FORM_MARGINS = (8, 16, 8, 8)
SMS_CONTENT_SPACING_PX = 8
AI_CONTENT_SPACING_PX = 12
SMS_CONTROL_MIN_HEIGHT = 28
AI_TEST_BUTTON_MIN_HEIGHT = 32

AI_STATUS_LABEL = "Not connected"
AI_STATUS_STYLE = "color: #888; font-weight: bold;"
AI_HASH_LABEL = "—"
AI_HASH_STYLE = "color: #666; font-family: Consolas;"
AI_CHECKS_LABEL = "0"
AI_TEST_BUTTON_TEXT = "Test Handshake"
AI_TEST_BUTTON_STYLE = (
    "background: #1a3a4a; color: #00ddff; border: 1px solid #00aacc; "
    "border-radius: 4px; font-weight: bold;"
)
AI_MISSING_CREDENTIAL_TEXT = "No API key entered"
AI_MISSING_PHRASE_TEXT = "Phrases required"
AI_SAVED_TEXT = "Settings saved — handshake runs on next bot cycle"
AI_ERROR_STYLE = "color: #ff3366; font-weight: bold;"
AI_OK_STYLE = "color: #00ddff; font-weight: bold;"

FEEDBACK_COLORS = {
    "info": "#00aaff",
    "success": "#00ff88",
    "warning": "#ffaa00",
    "error": "#ff3366",
}
FEEDBACK_FALLBACK_COLOR = "#e0e0f0"
FEEDBACK_STYLE_FORMAT = "color: {color};"
INFO_LEVEL = "info"
SUCCESS_LEVEL = "success"
WARNING_LEVEL = "warning"
ERROR_LEVEL = "error"

#: Why Test and Add refuse a blank API Key or API Secret row, naming the venue's parts.
MISSING_CREDENTIALS_FORMAT = "Enter the {parts} first."
TESTING_FEEDBACK_FORMAT = "Testing connection to {name}..."
BALANCES_FEEDBACK_FORMAT = "\nBalances: {details}"
BALANCES_LOG_FORMAT = "Balances: {details}"
DETAILS_FEEDBACK_FORMAT = "\n{details}"
API_FAILED_LOG_FORMAT = "API failed ({eid}): {message}"
TEST_FAILED_FEEDBACK_FORMAT = "Test failed: {error}"

ADDED_WITH_CREDENTIALS = "with stored credentials"
ADDED_WITHOUT_CREDENTIALS = "without credentials"

#: The words a Save puts on screen when the Username row carries a different
#: name over a stored credential. ``username_rename_consequence`` fills the
#: question and both save paths read that one answer, so the Qt build and the
#: drawn build cannot ask differently.
USERNAME_KEY = "username"
RENAME_BOX_TITLE = "The Username row keys your stored credentials"
RENAME_QUESTION_FORMAT = (
    "Every venue secret on this install is encrypted under the name in the "
    "Username row.\n\n"
    "{count} venue(s) hold a stored secret: {names}.\n\n"
    "Saving the new name re-encrypts those secrets under it. Nothing is sent "
    "anywhere and no venue is contacted.\n\n"
    "Rename and re-encrypt the stored secrets? Answer No to keep the name you "
    "had."
)
RENAME_NAMES_JOIN = ", "
RENAME_RESEALED_LOG_FORMAT = "Username changed; {count} venue(s) re-encrypted: {names}"
RENAME_REFUSED_LOG_FORMAT = (
    "{count} venue(s) would not open under the old name and were left as they "
    "were: {names}"
)
RENAME_KEPT_LOG = "Username left as it was; no stored secret was re-encrypted"
RENAME_FAILED_LOG_FORMAT = (
    "Username left as it was; the re-encryption could not finish: {error}"
)
ADDED_FEEDBACK_FORMAT = "{name} added {how}."
ADDED_LOG_FORMAT = "Exchange added: {name} ({how})"
#: Whether ``SettingsDialog._add_exchange`` closes the window once the box is read.
ADD_CLOSES_WINDOW = True

ADDED_BOX_TITLE = "Exchange Added"
ADDED_BOX_TAB_NEW = "The exchange tab will appear in the main window."
ADDED_BOX_TAB_HELD = "The exchange tab is already in the main window."
ADDED_BOX_FORMAT = "{name} has been added {how}.\n{tab}"
EXCHANGE_ITEM_FORMAT = "{name} ({eid})"
CONFIGURED_ITEM_FORMAT = "{name} ({eid})"
KEY_FIELD = "api_key_enc"
SIGNING_FIELD = "api_secret_enc"
PHRASE_FIELD = "passphrase_enc"
TYPED_CREDENTIAL_CONTROLS = (
    "new_api_key",
    "new_api_secret",
    "new_passphrase",
    "new_verification_code",
)
EMPTY_TEXT = ""
#: The User tab control holding ``SEC_CONTACT_SETTING``, the name both builds hold it under.
SEC_CONTACT_NAME = "sec_contact"
#: The User tab control holding ``FRED_API_KEY_SETTING``, the name both builds hold it under.
FRED_API_KEY_NAME = "fred_api_key"
#: The User tab line showing ``FRED_NOTICE`` under the FRED API key.
FRED_NOTICE_NAME = "fred_notice"

#: The Fleet Lock rows of the User tab. One optional password seals the saved
#: fleet and the venue vault together. ``fleet_lock_intent`` is the whole
#: decision, and ``SettingsDialog._settle_fleet_lock`` and the drawn build read
#: that one answer, so neither can take a password the other would refuse.
FLEET_LOCK_GROUP_TITLE = "Fleet Lock"
FLEET_LOCK_PHRASE_LABEL = "Password:"
FLEET_LOCK_CONFIRM_LABEL = "Confirm Password:"
FLEET_LOCK_PHRASE_PLACEHOLDER_ABSENT = "Leave both rows empty for no lock"
FLEET_LOCK_PHRASE_PLACEHOLDER_HELD = "Type a new password to change the lock"
FLEET_LOCK_CONFIRM_PLACEHOLDER = "Type the same password again"
FLEET_LOCK_PHRASE_DESCRIPTION = (
    "Seals the saved fleet and the venue vault. Lose it and the lot book is gone."
)
FLEET_LOCK_CONFIRM_DESCRIPTION = (
    "Type the same password again. Neither row is taken unless both match."
)
FLEET_LOCK_CLEAR_BUTTON_TEXT = "Clear the lock"
FLEET_LOCK_CLEAR_DESCRIPTION = (
    "Destroys the sealed key and the venue vault. Every API key is entered again."
)
FLEET_LOCK_UNLOCK_BUTTON_TEXT = "Unlock the fleet now"
FLEET_LOCK_UNLOCK_DESCRIPTION = (
    "Opens the sealed fleet with the password and loads every saved bot now."
)

FLEET_LOCK_STATE_NAME = "lock_state"
FLEET_LOCK_PHRASE_NAME = "lock_phrase"
FLEET_LOCK_CONFIRM_NAME = "lock_confirm"
FLEET_LOCK_UNLOCK_NAME = "lock_unlock"
FLEET_LOCK_CLEAR_NAME = "lock_clear"

#: The five names ``SettingsDialog._show_fleet_lock_state`` and
#: ``SettingsDialog._settle_fleet_lock`` read, each prefixed with ``_``.
FLEET_LOCK_HELD_NAMES = (
    FLEET_LOCK_STATE_NAME,
    FLEET_LOCK_PHRASE_NAME,
    FLEET_LOCK_CONFIRM_NAME,
    FLEET_LOCK_UNLOCK_NAME,
    FLEET_LOCK_CLEAR_NAME,
)

HIDDEN_ECHO = "password"
FLEET_LOCK_MISSING_FAULT = "missing"
FLEET_LOCK_PLAIN_FAULT = "plain-echo"
FLEET_LOCK_FAULT_LOG_FORMAT = "Fleet Lock declaration fault: {where} {field} {fault}"

#: The Qt sheet a danger press is drawn with, ``{tint}`` the theme's danger colour.
FLEET_LOCK_DANGER_STYLE_FORMAT = "border-color: {tint}; color: {tint};"

FLEET_LOCK_ABSENT_WORDS = (
    "No password is set. The saved fleet is plain text on this computer and a "
    "launch starts the bots by itself."
)
FLEET_LOCK_HELD_WORDS = (
    "A password is set. The saved fleet is sealed, and a launch starts no bot "
    "until the password is given."
)

FLEET_LOCK_NOTHING = "nothing"
FLEET_LOCK_SET = "set"
FLEET_LOCK_CHANGE = "change"
FLEET_LOCK_CLEAR = "clear"
FLEET_LOCK_HALF_FILLED = "half_filled"
FLEET_LOCK_MISMATCH = "mismatch"
FLEET_LOCK_CLEAR_NEEDS_PHRASE = "clear_needs_password"
FLEET_LOCK_CHANGE_NEEDS_UNLOCK = "change_needs_unlock"

FLEET_LOCK_SET_BOX_TITLE = "This password becomes the only way into your lot book"
FLEET_LOCK_SET_QUESTION = (
    "Save will seal the saved fleet and every stored venue key under this "
    "password.\n\n"
    "The password itself is never written down. Nothing on this computer can "
    "recover it and nobody can reset it.\n\n"
    "Lose the password and you lose the lot book: every bot, every tranche and "
    "every lot the saved fleet holds.\n\n"
    "Seal the fleet under this password?"
)
FLEET_LOCK_CHANGE_BOX_TITLE = "The new password becomes the only way in"
FLEET_LOCK_CHANGE_QUESTION = (
    "Save will seal the master key under the new password. The old password "
    "stops working the moment it is written.\n\n"
    "Lose the new password and you lose the lot book: every bot, every tranche "
    "and every lot the saved fleet holds.\n\n"
    "Change the password?"
)
FLEET_LOCK_CLEAR_BOX_TITLE = "Clearing the lock destroys the key and the vault"
FLEET_LOCK_CLEAR_QUESTION = (
    "Clearing the lock throws two things away for good:\n\n"
    "  the sealed key file, which is the only thing the password opens\n"
    "  the venue vault, which holds the API keys you typed in\n\n"
    "The saved fleet is written back in plain text, and every venue has to be "
    "entered again by hand on the Exchanges page.\n\n"
    "This cannot be undone. Clear the lock?"
)

FLEET_LOCK_HALF_FILLED_LOG = (
    "Fleet Lock left as it was: one of the two password rows was empty, so "
    "neither was taken"
)
FLEET_LOCK_MISMATCH_LOG = (
    "Fleet Lock left as it was: the two password rows did not match, so "
    "neither was taken"
)
FLEET_LOCK_CLEAR_NEEDS_PHRASE_LOG = (
    "Fleet Lock left as it was: clearing the lock needs the current password "
    "in the Password row"
)
FLEET_LOCK_CHANGE_NEEDS_UNLOCK_LOG = (
    "Fleet Lock left as it was: give the current password through Unlock the "
    "fleet now, then change it"
)
FLEET_LOCK_KEPT_LOG = "Fleet Lock left as it was; nothing was sealed or destroyed"
FLEET_LOCK_SET_LOG_FORMAT = (
    "Fleet Lock set. The saved fleet is sealed and {count} venue(s) moved "
    "under the new key: {names}"
)
FLEET_LOCK_CHANGED_LOG = (
    "Fleet Lock password changed. The old password no longer opens it"
)
FLEET_LOCK_CLEARED_LOG_FORMAT = (
    "Fleet Lock cleared. The sealed key is gone and {count} venue(s) were "
    "written back: {names}"
)
FLEET_LOCK_REFUSED_LOG_FORMAT = (
    "Fleet Lock left as it was; the reseal could not finish: {error}"
)
FLEET_LOCK_WRONG_PHRASE_LOG = (
    "Fleet Lock left as it was: that password did not open the sealed key"
)
FLEET_LOCK_STATE_REFUSED_LOG = (
    "Fleet Lock changed, but the saved fleet file could not be written back. "
    "Save the fleet again before the next shutdown"
)
FLEET_LOCK_CLEAR_INCOMPLETE_LOG = (
    "Fleet Lock NOT cleared: the saved fleet would not open, so the sealed key "
    "was kept. Press Clear the lock again"
)


def fleet_lock_words(held: Any) -> str:
    """The sentence the Fleet Lock group shows for the lock this install holds.

    ``src/core/encryption.py, in has_master_key`` is what *held* answers, so
    these words name the key file on disk and never a typed row.
    """
    return FLEET_LOCK_HELD_WORDS if held else FLEET_LOCK_ABSENT_WORDS


def _fleet_lock_answer(
    action: str,
    *,
    asks: bool = False,
    title: str = EMPTY_TEXT,
    words: str = EMPTY_TEXT,
    refusal: str = EMPTY_TEXT,
) -> dict:
    """One ``fleet_lock_intent`` answer, with every field present on all of them."""
    return {
        "action": action,
        "asks": asks,
        "title": title,
        "words": words,
        "refusal": refusal,
    }


def fleet_lock_intent(
    held: Any, typed: Any, confirm: Any, clearing: Any, opened: Any = True
) -> dict:
    """What a Save does to the lock, from the two rows and the Clear press.

    ``action`` is one of ``FLEET_LOCK_NOTHING``, ``FLEET_LOCK_SET``,
    ``FLEET_LOCK_CHANGE``, ``FLEET_LOCK_CLEAR``, ``FLEET_LOCK_HALF_FILLED``,
    ``FLEET_LOCK_MISMATCH``, ``FLEET_LOCK_CLEAR_NEEDS_PHRASE`` or
    ``FLEET_LOCK_CHANGE_NEEDS_UNLOCK``; ``asks`` is True only for the three
    that change a file, ``words`` is the question those three put on screen,
    and no password is ever in the answer.
    """
    first = str(typed or "")
    second = str(confirm or "")
    if clearing:
        if not first:
            return _fleet_lock_answer(
                FLEET_LOCK_CLEAR_NEEDS_PHRASE,
                refusal=FLEET_LOCK_CLEAR_NEEDS_PHRASE_LOG,
            )
        return _fleet_lock_answer(
            FLEET_LOCK_CLEAR,
            asks=True,
            title=FLEET_LOCK_CLEAR_BOX_TITLE,
            words=FLEET_LOCK_CLEAR_QUESTION,
        )
    if not first and not second:
        return _fleet_lock_answer(FLEET_LOCK_NOTHING)
    if not first or not second:
        return _fleet_lock_answer(
            FLEET_LOCK_HALF_FILLED, refusal=FLEET_LOCK_HALF_FILLED_LOG
        )
    if first != second:
        return _fleet_lock_answer(FLEET_LOCK_MISMATCH, refusal=FLEET_LOCK_MISMATCH_LOG)
    if held:
        if not opened:
            return _fleet_lock_answer(
                FLEET_LOCK_CHANGE_NEEDS_UNLOCK,
                refusal=FLEET_LOCK_CHANGE_NEEDS_UNLOCK_LOG,
            )
        return _fleet_lock_answer(
            FLEET_LOCK_CHANGE,
            asks=True,
            title=FLEET_LOCK_CHANGE_BOX_TITLE,
            words=FLEET_LOCK_CHANGE_QUESTION,
        )
    return _fleet_lock_answer(
        FLEET_LOCK_SET,
        asks=True,
        title=FLEET_LOCK_SET_BOX_TITLE,
        words=FLEET_LOCK_SET_QUESTION,
    )


NO_SELECTION_FEEDBACK = "Select an exchange to remove."
REMOVED_TAB_TEXT = "Its exchange tab comes off the main window when this window closes."
REMOVED_FEEDBACK_FORMAT = "{name} removed. " + REMOVED_TAB_TEXT
REMOVED_LOG_FORMAT = "Exchange removed: {eid}"
REMOVE_REFUSED_FORMAT = (
    "{name} cannot be removed while a bot trades on it. Stop each bot first: {bots}."
)
REMOVE_UNREAD_FORMAT = "{name} cannot be removed: its bots could not be read ({error})."
REMOVE_BLOCKER_FORMAT = "{symbol} (bot {bot_id}, {state})"
REMOVE_BLOCKER_JOIN = ", "
REMOVE_QUESTION_TITLE = "Orders still resting"
RESTING_AT_FORMAT = "Orders resting at {name}: {orders} ({bots})."
REMOVE_QUESTION_FORMAT = (
    RESTING_AT_FORMAT + " They stay at the venue after a "
    "Remove, and nothing will read their fills. Remove {name}?"
)
RESET_RESTING_FORMAT = (
    RESTING_AT_FORMAT + " They stay at the venue after a "
    "Reset, and nothing will read their fills."
)
RESET_RESTING_JOIN = "\n"
REMOVE_QUESTION_BOT_FORMAT = "bot {bot_id}: {orders}"

#: The presses that take a stored venue out of Settings, as a venue line names them.
REMOVE_SELECTED_ROUTE = "Remove Selected"
RESET_ALL_ROUTE = "Reset All Settings"
#: The Yes or No answer a venue line names, and ``NO_BOX`` where no box asked.
ANSWER_YES = " after Yes"
ANSWER_NO = " after No"
NO_BOX = ""
#: The ``console/system.log`` lines for a venue a press, or a window close, removes or keeps.
VENUE_REMOVED_HEAD = "VENUE REMOVED"
VENUE_KEPT_HEAD = "VENUE KEPT"
VENUE_LINE_FORMAT = "{head}: {name} by {route}{answer}, orders resting there: {resting}"
VENUE_REFUSED_LINE_FORMAT = "VENUE KEPT: {name} by {route}, refused: {why}"
VENUE_CLOSE_KEPT_LINE_FORMAT = "VENUE KEPT AT CLOSE: {kept}"
VENUE_CLOSE_DROPPED_LINE_FORMAT = (
    "VENUE DROPPED AT CLOSE: {name}, its tab and connection leave, "
    "orders resting there: {resting}"
)
RESTING_NONE_TEXT = "none"
RESTING_COUNT_FORMAT = "{orders} ({bots})"
REMOVE_SEALED_FORMAT = (
    "{name} cannot be removed while the saved fleet is sealed, because its bots "
    "are not loaded. Unlock the fleet first: "
    f"{USER_TAB} tab, {FLEET_LOCK_UNLOCK_BUTTON_TEXT}."
)

PROCESS_EVENTS_REASON = "legacy processEvents site"

VOLUME_LABEL_FORMAT = "{value}%"
VOLUME_SCALE = 100.0
VOLUME_RANGE = (0, 100)
SOUND_NAMES = ("buy", "sell", "fire", "track", "profit", "drip")
SOUND_TEST_BUTTONS = (
    ("Test Buy", "buy", "Play the buy-fill tone."),
    ("Test Sell", "sell", "Play the sell-fill tone."),
    ("Test Fire", "fire", "Play the sniper rifle SFX."),
    ("Test Track", "track", "Play one tracking beep."),
    ("Test Profit", "profit", "Play the coins-in-bucket SFX."),
    ("Test Drip", "drip", "Play the water-drip SFX."),
)
SOUND_CONFIG_FIELDS = (
    ("enabled", "sound_enabled"),
    ("buy_sound", "sound_buy"),
    ("sell_sound", "sound_sell"),
    ("error_sound", "sound_error"),
    ("bot_state_sound", "sound_state"),
    ("fire_sound", "sound_fire"),
    ("track_sound", "sound_track"),
    ("profit_sound", "sound_profit"),
    ("drip_sound", "sound_drip"),
)
SOUND_GROUP_KEY = "sound"
VOLUME_FIELD = "volume"
VOLUME_NAME = "sound_volume"

#: One entry per SMSConfig field the SMS page sets: the field, and the control
#: carrying it. The save and the load both walk this list.
SMS_CONFIG_FIELDS = (
    ("enabled", "sms_enabled"),
    ("provider", "sms_provider"),
    ("phone_number", "sms_phone"),
    ("twilio_sid", "sms_twilio_sid"),
    ("twilio_auth_token", "sms_twilio_token"),
    ("twilio_from_number", "sms_twilio_from"),
    ("carrier", "sms_carrier"),
    ("gateway_email", "sms_gateway"),
    ("smtp_server", "sms_smtp_server"),
    ("smtp_port", "sms_smtp_port"),
    ("smtp_username", "sms_smtp_user"),
    ("smtp_password", "sms_smtp_pass"),
    ("notify_buy_fills", "sms_buy"),
    ("notify_sell_fills", "sms_sell"),
    ("notify_bot_state_changes", "sms_state"),
    ("notify_errors", "sms_errors"),
    ("notify_pl_threshold", "sms_pl"),
    ("pl_threshold_amount", "sms_pl_amount"),
    ("notify_balance_warning", "sms_balance"),
    ("notify_connection_status", "sms_connection"),
    ("notify_daily_summary", "sms_daily_summary"),
    ("notify_consensus_flip", "sms_consensus_flip"),
    ("notify_spread_detected", "sms_spread"),
    ("notify_risk_warning", "sms_risk_warning"),
    ("max_messages_per_hour", "sms_max_hour"),
    ("cooldown_seconds", "sms_cooldown"),
    ("delivery", "sms_delivery"),
)
#: The store key both builds persist the SMS page into, read off the engine so
#: the page cannot name a group the engine does not read.
MESSAGE_CHANNELS_GROUP_KEY = SETTINGS_GROUP

TA_WEIGHT_GROUP_KEY = "ta_indicator_weights"

#: The refusal-key prefix of each value Save writes to the Simulator's own options file.
SIM_OPTIONS_GROUP = "sim_options"
SIM_BOTS_NAME = "sim_bots"
PAUSE_LIVE_NAME = "pause_live"

SAVE_CALLED_PRINT = "[SETTINGS] _save called"
NO_MANAGER_PRINT = "[SETTINGS] No settings manager, closing"
SAVE_ERROR_PRINT_FORMAT = "[SETTINGS ERROR] {key}: {error}"
SAVE_DONE_PRINT_FORMAT = "[SETTINGS] Saved {saved} groups, closing dialog"
FAILED_ENTRY_FORMAT = "{key} ({error})"
PARTIAL_LOG_FORMAT = "Settings PARTIALLY saved: {saved} ok, {count} FAILED — {names}"
FAILED_JOIN = "; "
CLEAN_LOG_FORMAT = "Settings saved ({saved} groups)."
PARTIAL_BOX_TITLE = "Settings partially saved"
PARTIAL_BOX_FORMAT = (
    "{saved} setting group(s) saved, but "
    "{count} FAILED and were discarded:\n\n{names}"
    "\n\nThese values are NOT persisted and will "
    "revert when the dialog is reopened."
)
PARTIAL_BOX_ENTRY_FORMAT = "  • {entry}"
PARTIAL_BOX_JOIN = "\n"
WARNING_ICON = "warning"
INFORMATION_ICON = "information"

AI_LOAD_KEYS = (
    ("api_key", "", "ai_api_key"),
    ("interval_hours", AI_BUILT.interval_hours, "ai_interval"),
    ("connect_phrase", "", "ai_connect_phrase"),
    ("confirm_phrase", "", "ai_confirm_phrase"),
    ("enabled", False, "ai_enabled"),
    ("auto_handshake", True, "ai_auto_handshake"),
    ("log_feedback", True, "ai_log_feedback"),
)
AI_GROUP_KEY = "ai_monitor"
THEME_KEY = "theme"
#: The theme picker's opening name and its fallback, declared once by the store.
THEME_DEFAULT = AppSettings().theme
#: Empty leaves the theme's own accent painting, so the box opens on its
#: placeholder. ``theme_engine.THEME_ACCENT`` reads the same store field.
ACCENT_DEFAULT = AppSettings().accent_color
EXCHANGE_ID_KEY = "exchange_id"
DISPLAY_NAME_KEY = "display_name"
NO_MATCH_INDEX = -1
FIRST_INDEX = 0


#: One entry per setting the store holds at its top level: the store key, the
#: control carrying it, and what stands in for a store without the key. ``save``
#: and ``_load_current`` read this one list, so no setting can be written
#: without also being loaded.
PERSISTED_ROWS = (
    ("username", "username", EMPTY_TEXT),
    (LOCAL_CURRENCY_SETTING, "local_currency", LOCAL_CURRENCY_DEFAULT),
    (SEC_CONTACT_SETTING, SEC_CONTACT_NAME, EMPTY_TEXT),
    (FRED_API_KEY_SETTING, FRED_API_KEY_NAME, EMPTY_TEXT),
    *PHANTOM_FIELDS,
    (THEME_KEY, "theme_combo", THEME_DEFAULT),
    ("accent_color", "accent_color", ACCENT_DEFAULT),
)
SAVE_PAIRS = tuple((key, name) for key, name, _fallback in PERSISTED_ROWS)
SETTING_LOAD_KEYS = tuple(
    (key, fallback, name) for key, name, fallback in PERSISTED_ROWS
)

LINE = "line"
TEXT_AREA = "text_area"
COMBO_TEXT = "combo_text"
COMBO_DATA = "combo_data"
CHECK = "check"
SPIN = "spin"
DOUBLE_SPIN = "double_spin"
SLIDER = "slider"
LIST = "list"

SIGNAL_FOR_KIND = {
    LINE: "textChanged",
    COMBO_TEXT: "currentIndexChanged",
    COMBO_DATA: "currentIndexChanged",
    CHECK: "toggled",
    SPIN: "valueChanged",
    DOUBLE_SPIN: "valueChanged",
    SLIDER: "valueChanged",
}

BUS_SUBSCRIBES: tuple = ()
BUS_EMITS: tuple = ()
QT_SIGNALS = ("settings_changed",)
TIMERS_BUILT: tuple = ()
TIMERS_STARTED: tuple = ()
THREADS_BUILT: tuple = ()
THREADS_STARTED: tuple = ()

#: A Fleet Lock press; ``checkable`` marks the one that stays pressed in.
PRESS = "press"

#: The Fleet Lock group's four controls in painted order, the one declaration
#: ``SettingsDialog._create_fleet_lock_group`` and ``settings_dialog.js`` draw.
FLEET_LOCK_CONTROLS: tuple[dict, ...] = (
    {
        "name": FLEET_LOCK_PHRASE_NAME,
        "kind": LINE,
        "label": FLEET_LOCK_PHRASE_LABEL,
        "echo": HIDDEN_ECHO,
        "placeholder": FLEET_LOCK_PHRASE_PLACEHOLDER_ABSENT,
        "description": FLEET_LOCK_PHRASE_DESCRIPTION,
    },
    {
        "name": FLEET_LOCK_CONFIRM_NAME,
        "kind": LINE,
        "label": FLEET_LOCK_CONFIRM_LABEL,
        "echo": HIDDEN_ECHO,
        "placeholder": FLEET_LOCK_CONFIRM_PLACEHOLDER,
        "description": FLEET_LOCK_CONFIRM_DESCRIPTION,
    },
    {
        "name": FLEET_LOCK_UNLOCK_NAME,
        "kind": PRESS,
        "text": FLEET_LOCK_UNLOCK_BUTTON_TEXT,
        "checkable": False,
        "danger": False,
        "description": FLEET_LOCK_UNLOCK_DESCRIPTION,
    },
    {
        "name": FLEET_LOCK_CLEAR_NAME,
        "kind": PRESS,
        "text": FLEET_LOCK_CLEAR_BUTTON_TEXT,
        "checkable": True,
        "danger": True,
        "description": FLEET_LOCK_CLEAR_DESCRIPTION,
    },
)

#: Every field one Fleet Lock control of each kind carries.
FLEET_LOCK_FIELDS = {
    LINE: ("name", "kind", "label", "echo", "placeholder", "description"),
    PRESS: ("name", "kind", "text", "checkable", "danger", "description"),
}

FLEET_LOCK_ROWS = tuple(one for one in FLEET_LOCK_CONTROLS if one.get("kind") == LINE)
FLEET_LOCK_PRESSES = tuple(
    one for one in FLEET_LOCK_CONTROLS if one.get("kind") == PRESS
)


def fleet_lock_specs() -> tuple:
    """One ``CONTROL_SPECS`` entry per named ``FLEET_LOCK_ROWS`` row, carrying its declared fields."""
    found = []
    for one in FLEET_LOCK_ROWS:
        if not one.get("name"):
            continue
        spec = {
            "tab": USER_TAB,
            "group": FLEET_LOCK_GROUP_TITLE,
            "label": one.get("label"),
            "name": one.get("name"),
            "kind": LINE,
        }
        for field in ("echo", "placeholder"):
            if field in one:
                spec[field] = one[field]
        found.append(spec)
    return tuple(found)


def fleet_lock_faults(controls: Any = None) -> list:
    """Every field ``FLEET_LOCK_FIELDS`` names that a control lacks, and every row not hidden.

    ``controls`` of None reads ``FLEET_LOCK_CONTROLS``; a name of ``FLEET_LOCK_HELD_NAMES`` no control carries is a fault too.
    """
    held = FLEET_LOCK_CONTROLS if controls is None else controls
    found: list = []
    named: set = set()
    for at, one in enumerate(held):
        entry = one if isinstance(one, dict) else {}
        where = str(entry.get("name") or f"at:{at}")
        named.add(where)
        kind = entry.get("kind")
        for field in FLEET_LOCK_FIELDS.get(kind, ("name", "kind")):
            if field not in entry:
                found.append(
                    {"where": where, "field": field, "fault": FLEET_LOCK_MISSING_FAULT}
                )
        if kind == LINE and entry.get("echo", HIDDEN_ECHO) != HIDDEN_ECHO:
            found.append(
                {"where": where, "field": "echo", "fault": FLEET_LOCK_PLAIN_FAULT}
            )
    for name in FLEET_LOCK_HELD_NAMES:
        if name != FLEET_LOCK_STATE_NAME and name not in named:
            found.append(
                {"where": name, "field": "name", "fault": FLEET_LOCK_MISSING_FAULT}
            )
    return found


def fleet_lock_payload(tint: Any = None) -> dict:
    """The Fleet Lock declaration as plain data, with the danger press sheet in ``tint``.

    ``settings_dialog.js`` checks ``controls`` against ``fields`` and ``names`` itself.
    """
    return {
        "group": FLEET_LOCK_GROUP_TITLE,
        "names": [
            name for name in FLEET_LOCK_HELD_NAMES if name != FLEET_LOCK_STATE_NAME
        ],
        "fields": {kind: list(fields) for kind, fields in FLEET_LOCK_FIELDS.items()},
        "controls": [dict(one) for one in FLEET_LOCK_CONTROLS],
        "hidden_echo": HIDDEN_ECHO,
        "danger_style": FLEET_LOCK_DANGER_STYLE_FORMAT.format(
            tint=ds.DANGER if tint is None else tint
        ),
    }


CONTROL_SPECS: tuple[dict, ...] = (
    {
        "tab": USER_TAB,
        "group": None,
        "label": "Username:",
        "name": "username",
        "tooltip": (
            "Your user name. Stored exchange secrets are encrypted under it, so a "
            "change re-encrypts them."
        ),
        "kind": LINE,
    },
    {
        "tab": USER_TAB,
        "group": None,
        "label": "Local Currency:",
        "name": "local_currency",
        "tooltip": (
            "The currency the header's local total starts at. A press on the total "
            "steps through the others the scans find."
        ),
        "kind": COMBO_TEXT,
        "items": LOCAL_CURRENCY_ITEMS,
        "current_text": LOCAL_CURRENCY_DEFAULT,
    },
    {
        "tab": USER_TAB,
        "group": None,
        "label": "SEC Contact:",
        "name": SEC_CONTACT_NAME,
        "tooltip": (
            "Your name and email, which the SEC requires. While empty, nothing goes "
            "to the SEC; stocks take their quote's sector."
        ),
        "kind": LINE,
        "placeholder": "Your name and email address",
    },
    {
        "tab": USER_TAB,
        "group": None,
        "label": "FRED API Key:",
        "name": FRED_API_KEY_NAME,
        "tooltip": (
            "Your free FRED key from the St. Louis Fed. Scan All's indices list "
            "reads FRED with it. Empty sends nothing."
        ),
        "kind": LINE,
        "echo": HIDDEN_ECHO,
        "placeholder": "32 lower-case letters and digits",
    },
    *fleet_lock_specs(),
    {
        "tab": SIM_OPTIONS_TAB,
        "group": None,
        "label": "Simulator bots at once:",
        "name": SIM_BOTS_NAME,
        "tooltip": (
            "How many Simulator bots run at once, up to the processor count. Save "
            "writes it to the Simulator's own options."
        ),
        "kind": SPIN,
        "range": SIM_BOTS_RANGE,
        "value": SIM_BOTS_DEFAULT,
    },
    {
        "tab": SIM_OPTIONS_TAB,
        "group": None,
        "label": None,
        "name": PAUSE_LIVE_NAME,
        "tooltip": (
            "Pauses running Live bots during a Simulator run; at its end or stop, "
            "exactly those resume. Saved with Simulator options."
        ),
        "kind": CHECK,
        "text": "Pause Live During Simulations",
        "checked": PAUSE_LIVE_DEFAULT,
    },
    {
        "tab": EXCHANGE_TAB,
        "group": None,
        "label": None,
        "name": "exchange_list",
        "tooltip": (
            "The exchanges set up on this wing. Select one, then press Remove Selected "
            "to remove it."
        ),
        "kind": LIST,
    },
    {
        "tab": EXCHANGE_TAB,
        "group": CRYPTO_ADD_GROUP,
        "label": "API Key:",
        "name": "new_api_key",
        "kind": LINE,
        "echo": "password",
        "placeholder": OPENING_CREDENTIAL_HINTS["key_placeholder"],
        "tooltip": OPENING_CREDENTIAL_HINTS["key_tip"],
    },
    {
        "tab": EXCHANGE_TAB,
        "group": CRYPTO_ADD_GROUP,
        "label": "API Secret:",
        "name": "new_api_secret",
        "kind": TEXT_AREA,
        "echo": "password",
        "max_height": 60,
        "placeholder": OPENING_CREDENTIAL_HINTS["secret_placeholder"],
        "tooltip": OPENING_CREDENTIAL_HINTS["secret_tip"],
    },
    {
        "tab": EXCHANGE_TAB,
        "group": CRYPTO_ADD_GROUP,
        "label": None,
        "name": "pp_check",
        "tooltip": (
            "Tick when this exchange's API key has a passphrase, to show the "
            "passphrase row."
        ),
        "kind": CHECK,
        "text": "This exchange uses an API passphrase",
        "checked": False,
    },
    {
        "tab": EXCHANGE_TAB,
        "group": CRYPTO_ADD_GROUP,
        "label": "",
        "name": "new_passphrase",
        "tooltip": "The passphrase set on this exchange's API key.",
        "kind": LINE,
        "echo": "password",
        "visible": False,
        "placeholder": PHRASE_FIELD_PROMPT,
    },
    {
        "tab": EXCHANGE_TAB,
        "group": CRYPTO_ADD_GROUP,
        "label": VERIFICATION_CODE_LABEL,
        "name": "new_verification_code",
        "kind": LINE,
        "echo": "password",
        "visible": False,
        "placeholder": VERIFICATION_CODE_PLACEHOLDER,
        "tooltip": VERIFICATION_CODE_TOOLTIP,
    },
    *(
        spec
        for phantom_set in SECTION_PHANTOM_SETS.values()
        for spec in phantom_specs(phantom_set)
    ),
    {
        "tab": THEME_TAB,
        "group": None,
        "label": None,
        "name": "theme_combo",
        "tooltip": "The colour theme the whole application draws in.",
        "kind": COMBO_DATA,
        "items": THEME_ITEMS,
    },
    {
        "tab": THEME_TAB,
        "group": None,
        "label": None,
        "name": "accent_color",
        "tooltip": (
            "A hex colour, such as #00ffcc, that replaces the theme's accent. Empty "
            "keeps the theme's own."
        ),
        "kind": LINE,
        "placeholder": "#00ffcc",
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_enabled",
        "kind": CHECK,
        "text": "Enable sound notifications",
        "checked": True,
        "tooltip": "Master switch for all audio notifications",
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_buy",
        "kind": CHECK,
        "text": "Buy order fills (blurb + squirt tone)",
        "checked": True,
        "tooltip": "Plays a low bubbly rising tone when a buy order is filled",
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_sell",
        "kind": CHECK,
        "text": "Sell order fills (bell + jingle tone)",
        "checked": True,
        "tooltip": "Plays a high bright bell tone when a sell order is filled",
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_error",
        "tooltip": "Plays an alert tone on errors.",
        "kind": CHECK,
        "text": "Errors (alert tone)",
        "checked": True,
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_state",
        "tooltip": "Plays a soft click when a bot's state changes.",
        "kind": CHECK,
        "text": "Bot state changes (subtle click)",
        "checked": True,
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_fire",
        "kind": CHECK,
        "text": "Scrum/Fold Fire (sniper rifle shot)",
        "checked": True,
        "tooltip": (
            "Synthesized rifle shot plays when a scrum or fold\n"
            "actually executes. Also plays on Manual Fire."
        ),
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_track",
        "kind": CHECK,
        "text": "Tracking beeps (speeds up as bot closes on fire)",
        "checked": True,
        "tooltip": (
            "Short beep paced by scrum phase:\n"
            "  SEARCH = silent\n"
            "  TRACK  = slow beep (800ms)\n"
            "  FIRE   = fast beep (200ms)"
        ),
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_profit",
        "kind": CHECK,
        "text": "P/L increase (coins dropping into bucket)",
        "checked": True,
        "tooltip": (
            "A three-coin bucket drop plays on any trade with realized profit. "
            "Fires on scrumming and Extractor bots alike."
        ),
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_drip",
        "kind": CHECK,
        "text": "Accumulation (water drip)",
        "checked": True,
        "tooltip": (
            "A water drip plays on FOLD, when the bot buys back more than it sold. "
            "Silent on SCRUM and DIST."
        ),
    },
    {
        "tab": SOUND_TAB,
        "group": None,
        "label": None,
        "name": "sound_volume",
        "tooltip": "Loudness of every sound effect.",
        "kind": SLIDER,
        "range": VOLUME_RANGE,
        "value": 70,
    },
    {
        "tab": SMS_TAB,
        "group": None,
        "label": None,
        "name": "sms_enabled",
        "kind": CHECK,
        "text": "Enable SMS notifications",
        "checked": SMS_BUILT.enabled,
        "tooltip": "Send text messages to your phone for trading events",
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "Provider:",
        "name": "sms_provider",
        "tooltip": (
            "How messages are sent: through your carrier's email gateway, or through "
            "Twilio."
        ),
        "kind": COMBO_DATA,
        "items": SMS_PROVIDERS,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "Phone Number:",
        "name": "sms_phone",
        "tooltip": "The phone number that receives the messages.",
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "placeholder": "+15551234567",
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "Twilio Account SID:",
        "name": "sms_twilio_sid",
        "tooltip": "Your Twilio account SID, from the Twilio console.",
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "placeholder": "AC...",
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "Twilio Auth Token:",
        "name": "sms_twilio_token",
        "tooltip": "Your Twilio auth token, from the Twilio console.",
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "echo": "password",
        "placeholder": "Auth token from the Twilio console",
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "Twilio From Number:",
        "name": "sms_twilio_from",
        "tooltip": "The Twilio number the messages come from.",
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "placeholder": "+15559876543",
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "Carrier:",
        "name": "sms_carrier",
        "tooltip": (
            "Your phone carrier. Choosing one fills in the gateway email from the "
            "phone number."
        ),
        "kind": COMBO_TEXT,
        "items": CARRIER_NAMES,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "Gateway Email:",
        "name": "sms_gateway",
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "placeholder": "5551234567@vtext.com",
        "tooltip": "Full email address for carrier SMS gateway",
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "SMTP Username:",
        "name": "sms_smtp_user",
        "tooltip": "The email account that sends the gateway messages.",
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "placeholder": "your.email@gmail.com",
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "SMTP Password:",
        "name": "sms_smtp_pass",
        "tooltip": "That email account's app password, not its regular password.",
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "echo": "password",
        "placeholder": "App password (not regular password)",
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "Mail Server:",
        "name": "sms_smtp_server",
        "tooltip": "The outgoing mail server for that email account.",
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "placeholder": SMS_BUILT.smtp_server,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_PROVIDER_GROUP_TITLE,
        "label": "Mail Port:",
        "name": "sms_smtp_port",
        "tooltip": "The outgoing mail server's port.",
        "kind": SPIN,
        "range": FIELD_BOUNDS["smtp_port"],
        "value": SMS_BUILT.smtp_port,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_buy",
        "tooltip": "Send a message when a buy order fills.",
        "kind": CHECK,
        "text": "Buy fills",
        "checked": SMS_BUILT.notify_buy_fills,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_sell",
        "tooltip": "Send a message when a sell order fills.",
        "kind": CHECK,
        "text": "Sell fills",
        "checked": SMS_BUILT.notify_sell_fills,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_state",
        "tooltip": "Send a message when a bot starts, stops or errors.",
        "kind": CHECK,
        "text": "Bot state changes (start/stop/error)",
        "checked": SMS_BUILT.notify_bot_state_changes,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_errors",
        "tooltip": "Send a message on exchange API errors and failures.",
        "kind": CHECK,
        "text": "API errors and failures",
        "checked": SMS_BUILT.notify_errors,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_pl",
        "tooltip": "Send a message when profit or loss passes the threshold below.",
        "kind": CHECK,
        "text": "P/L threshold alerts",
        "checked": SMS_BUILT.notify_pl_threshold,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": "P/L threshold:",
        "name": "sms_pl_amount",
        "tooltip": "The dollar profit or loss that sends an alert.",
        "kind": DOUBLE_SPIN,
        "range": FIELD_BOUNDS["pl_threshold_amount"],
        "value": SMS_BUILT.pl_threshold_amount,
        "prefix": "$",
        "min_height": SMS_CONTROL_MIN_HEIGHT,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_balance",
        "tooltip": "Send a message when a balance runs low.",
        "kind": CHECK,
        "text": "Low balance warnings",
        "checked": SMS_BUILT.notify_balance_warning,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_connection",
        "tooltip": "Send a message when an exchange connection changes.",
        "kind": CHECK,
        "text": "Exchange connection status",
        "checked": SMS_BUILT.notify_connection_status,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_daily_summary",
        "tooltip": "Send one message when a day ends, with that day's cycles and trades.",
        "kind": CHECK,
        "text": "Daily summary",
        "checked": SMS_BUILT.notify_daily_summary,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_consensus_flip",
        "tooltip": "Send a message when a bot's TA vote turns bullish to bearish, or back.",
        "kind": CHECK,
        "text": "TA consensus flips",
        "checked": SMS_BUILT.notify_consensus_flip,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_spread",
        "tooltip": "Send a message when a Refresh keeps an opposing pair, or a book spread is too wide.",
        "kind": CHECK,
        "text": "Spread detected",
        "checked": SMS_BUILT.notify_spread_detected,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_EVENTS_GROUP_TITLE,
        "label": None,
        "name": "sms_risk_warning",
        "tooltip": "Send a message when a bot loss, concentration, correlated asset or rapid loss rule first goes over its limit.",
        "kind": CHECK,
        "text": "Risk warnings",
        "checked": SMS_BUILT.notify_risk_warning,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_RATE_GROUP_TITLE,
        "label": "Delivery:",
        "name": "sms_delivery",
        "tooltip": (
            "Send each message at once, or hold them for one batch at the end of "
            "each chart-length interval."
        ),
        "kind": COMBO_DATA,
        "items": SMS_DELIVERY_ITEMS,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_RATE_GROUP_TITLE,
        "label": "Max messages per hour:",
        "name": "sms_max_hour",
        "tooltip": "The most messages sent in one hour.",
        "kind": SPIN,
        "range": FIELD_BOUNDS["max_messages_per_hour"],
        "value": SMS_BUILT.max_messages_per_hour,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
    },
    {
        "tab": SMS_TAB,
        "group": SMS_RATE_GROUP_TITLE,
        "label": "Min time between messages:",
        "name": "sms_cooldown",
        "tooltip": "The shortest wait between two messages, in seconds.",
        "kind": SPIN,
        "range": FIELD_BOUNDS["cooldown_seconds"],
        "value": SMS_BUILT.cooldown_seconds,
        "suffix": " sec",
        "min_height": SMS_CONTROL_MIN_HEIGHT,
    },
    {
        "tab": AI_TAB,
        "group": AI_API_GROUP_TITLE,
        "label": "Anthropic API Key:",
        "name": "ai_api_key",
        "tooltip": "Your Anthropic API key, which the AI Monitor uses to reach Claude.",
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "echo": "password",
        "placeholder": "sk-ant-api03-...",
    },
    {
        "tab": AI_TAB,
        "group": AI_API_GROUP_TITLE,
        "label": "Check interval:",
        "name": "ai_interval",
        "tooltip": "Hours between the AI Monitor's checks.",
        "kind": DOUBLE_SPIN,
        "range": (0.5, 24.0),
        "value": AI_BUILT.interval_hours,
        "suffix": " hours",
        "decimals": 1,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
    },
    {
        "tab": AI_TAB,
        "group": AI_HANDSHAKE_GROUP_TITLE,
        "label": "Connect phrase:",
        "name": "ai_connect_phrase",
        "tooltip": (
            "The phrase the AI Monitor sends to open its handshake. Empty uses the "
            "built-in phrase."
        ),
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "placeholder": "acervator-heapbuilder-live",
    },
    {
        "tab": AI_TAB,
        "group": AI_HANDSHAKE_GROUP_TITLE,
        "label": "Confirm phrase:",
        "name": "ai_confirm_phrase",
        "tooltip": (
            "The phrase the reply must carry to complete the handshake. Empty uses the "
            "built-in phrase."
        ),
        "kind": LINE,
        "min_height": SMS_CONTROL_MIN_HEIGHT,
        "placeholder": "the-heap-grows-by-accumulation",
    },
    {
        "tab": AI_TAB,
        "group": AI_BEHAVIOUR_GROUP_TITLE,
        "label": None,
        "name": "ai_enabled",
        "tooltip": "Turns the AI Monitor's feedback loop on or off.",
        "kind": CHECK,
        "text": "Enable AI Monitor feedback loop",
        "checked": False,
    },
    {
        "tab": AI_TAB,
        "group": AI_BEHAVIOUR_GROUP_TITLE,
        "label": None,
        "name": "ai_auto_handshake",
        "tooltip": "Runs the handshake by itself before the first analysis.",
        "kind": CHECK,
        "text": "Auto-handshake on first analysis",
        "checked": True,
    },
    {
        "tab": AI_TAB,
        "group": AI_BEHAVIOUR_GROUP_TITLE,
        "label": None,
        "name": "ai_log_feedback",
        "tooltip": "Writes the AI Monitor's feedback into the trade journal.",
        "kind": CHECK,
        "text": "Log AI feedback to trade journal",
        "checked": True,
    },
    # One per indicator weight of each set. label None keeps them out of `rows`; the
    # TA_ROWS layout item draws them.
    *(
        {
            "tab": TA_TAB,
            "group": None,
            "label": None,
            "name": ta_slider_name(name, weight_set),
            "tooltip": ta_tooltip(name),
            "kind": SLIDER,
            "range": TA_SLIDER_RANGE,
            "value": ta_slider_value(weight),
        }
        for weight_set in EDITED_WEIGHT_SETS
        for name, weight in TA_INDICATOR_WEIGHTS
    ),
)

GROUPS = (
    (USER_TAB, FLEET_LOCK_GROUP_TITLE),
    (EXCHANGE_TAB, CRYPTO_ADD_GROUP),
    (PHANTOM_TAB, LOCK_GROUP_TITLE),
    (SMS_TAB, SMS_PROVIDER_GROUP_TITLE),
    (SMS_TAB, SMS_EVENTS_GROUP_TITLE),
    (SMS_TAB, SMS_RATE_GROUP_TITLE),
    (AI_TAB, AI_API_GROUP_TITLE),
    (AI_TAB, AI_HANDSHAKE_GROUP_TITLE),
    (AI_TAB, AI_BEHAVIOUR_GROUP_TITLE),
    (AI_TAB, AI_STATUS_GROUP_TITLE),
)

NO_STYLE = ""

TEXT_ROWS = (
    (USER_TAB, None, None, FRED_NOTICE_NAME, FRED_NOTICE, NO_STYLE),
    (
        USER_TAB,
        FLEET_LOCK_GROUP_TITLE,
        None,
        FLEET_LOCK_STATE_NAME,
        FLEET_LOCK_ABSENT_WORDS,
        NO_STYLE,
    ),
    (
        EXCHANGE_TAB,
        CRYPTO_ADD_GROUP,
        "Exchange:",
        "chosen_venue",
        NO_VENUE_CHOSEN,
        NO_STYLE,
    ),
    (
        AI_TAB,
        AI_STATUS_GROUP_TITLE,
        "Status:",
        "ai_status",
        AI_STATUS_LABEL,
        AI_STATUS_STYLE,
    ),
    (
        AI_TAB,
        AI_STATUS_GROUP_TITLE,
        "Journal hash:",
        "ai_hash",
        AI_HASH_LABEL,
        AI_HASH_STYLE,
    ),
    (
        AI_TAB,
        AI_STATUS_GROUP_TITLE,
        "Checks completed:",
        "ai_checks",
        AI_CHECKS_LABEL,
        NO_STYLE,
    ),
)

STATUS_ROWS = tuple(
    (label, name, text, style)
    for tab, _group, label, name, text, style in TEXT_ROWS
    if tab == AI_TAB
)

EXCHANGE_CONNECTIONS = (
    ("pp_check.toggled", "show_passphrase"),
    ("test_btn.clicked", "test_api_connection"),
    ("add_btn.clicked", "add_exchange"),
    ("remove_btn.clicked", "remove_exchange"),
)
SOUND_BOX_HANDLER = "push_sound_config"
SOUND_BOX_SIGNAL_FORMAT = "{name}.toggled"
SOUND_CONNECTIONS = (
    ("sound_volume.valueChanged", "update_volume_label"),
    ("sound_volume.valueChanged.2", "sfx_volume_changed"),
) + tuple(
    (SOUND_BOX_SIGNAL_FORMAT.format(name=name), SOUND_BOX_HANDLER)
    for _field, name in SOUND_CONFIG_FIELDS
)
SMS_CARRIER_CONNECTIONS = (("sms_carrier.currentIndexChanged", "fill_gateway_email"),)
AI_CONNECTIONS = (("ai_test_btn.clicked", "test_ai_handshake"),)
FOOTER_CONNECTIONS = (
    ("cancel_btn.clicked", "reject"),
    ("save_btn.clicked", "save"),
)
TA_SLIDER_HANDLER = "update_weight_label"
SOUND_BUTTON_HANDLER = "test_sound"
TA_SLIDER_SIGNAL_FORMAT = "{name}.valueChanged"
SOUND_BUTTON_SIGNAL_FORMAT = "sound_test[{name}].clicked"


def connect_order() -> tuple:
    """Every signal connected, with its handler, in the order wired."""
    found = list(EXCHANGE_CONNECTIONS)
    for weight_set in EDITED_WEIGHT_SETS:
        for name, _weight in TA_INDICATOR_WEIGHTS:
            found.append(
                (
                    TA_SLIDER_SIGNAL_FORMAT.format(
                        name=ta_slider_name(name, weight_set)
                    ),
                    TA_SLIDER_HANDLER,
                )
            )
    found.extend(SOUND_CONNECTIONS)
    for _text, name, _tip in SOUND_TEST_BUTTONS:
        found.append(
            (SOUND_BUTTON_SIGNAL_FORMAT.format(name=name), SOUND_BUTTON_HANDLER)
        )
    found.extend(SMS_CARRIER_CONNECTIONS)
    found.extend(AI_CONNECTIONS)
    found.extend(FOOTER_CONNECTIONS)
    return tuple(found)


ACTION_HANDLERS = dict(
    EXCHANGE_CONNECTIONS
    + SOUND_CONNECTIONS
    + SMS_CARRIER_CONNECTIONS
    + AI_CONNECTIONS
    + FOOTER_CONNECTIONS
)


HORIZONTAL_BAR_OFF_TABS = (TA_TAB, SMS_TAB)
CONTENT_SPACING = {
    SMS_TAB: SMS_CONTENT_SPACING_PX,
    AI_TAB: AI_CONTENT_SPACING_PX,
}
AI_STATUS_FORM_SPACING_PX = 4
GROUP_FORM_SPACING = {
    SMS_PROVIDER_GROUP_TITLE: SMS_FORM_SPACING_PX,
    SMS_EVENTS_GROUP_TITLE: SMS_FORM_SPACING_PX,
    SMS_RATE_GROUP_TITLE: SMS_FORM_SPACING_PX,
    AI_API_GROUP_TITLE: SMS_FORM_SPACING_PX,
    AI_HANDSHAKE_GROUP_TITLE: SMS_FORM_SPACING_PX,
    AI_BEHAVIOUR_GROUP_TITLE: SMS_FORM_SPACING_PX,
    AI_STATUS_GROUP_TITLE: AI_STATUS_FORM_SPACING_PX,
}
GROUP_FORM_MARGINS = {title: SMS_FORM_MARGINS for title in GROUP_FORM_SPACING}

COLUMN = "column"
FORM = "form"
ROW = "row"
SCROLL = "scroll"
GROUP = "group"

CONTROL = "control"
LABEL = "label"
TEXT = "text"
BUTTON = "button"
STRETCH = "stretch"
BANNER = "banner"
TA_ROWS = "ta_rows"
PHANTOM_ROWS = "phantom_rows"
SOUND_ROW = "sound_row"


def phantom_layout(phantom_set: str = LIVE_PHANTOMS) -> tuple:
    """``phantom_set``'s Phantom Bots page: its note, the enable box, the timeframe and the lock group."""
    note = PHANTOM_SET_NOTES.get(phantom_set)
    return (
        COLUMN,
        (
            *(((LABEL, note),) if note else ()),
            (CONTROL, phantom_control_name(PHANTOM_ENABLE_NAME, phantom_set)),
            (LABEL, PHANTOM_HEADING),
            (CONTROL, phantom_control_name(PHANTOM_TIMEFRAME_NAME, phantom_set)),
            (
                GROUP,
                LOCK_GROUP_TITLE,
                (
                    FORM,
                    ((CONTROL, phantom_control_name(LOCK_CANDLES_NAME, phantom_set)),),
                ),
            ),
        ),
    )


#: The key the payload carries each section's ``phantom_layout`` under.
PHANTOM_SETS = "phantom_sets"


def phantom_sets_payload() -> dict:
    """Each ``SECTION_PHANTOM_SETS`` section's ``phantom_layout``, as nested lists."""
    return {
        section: _plain(phantom_layout(phantom_set))
        for section, phantom_set in SECTION_PHANTOM_SETS.items()
    }


ADD_GROUP_BY_WING = "add_group"

TEST_BUTTON_TEXT = "Test Connection"
ADD_BUTTON_TEXT = "Test and Add Exchange"

#: The Fleet Lock presses the declaration names and words.
FLEET_LOCK_NAMED_PRESSES = tuple(
    one for one in FLEET_LOCK_PRESSES if one.get("name") and one.get("text")
)

BUTTON_NAMES_BY_TEXT = {
    TEST_BUTTON_TEXT: "test_btn",
    ADD_BUTTON_TEXT: "add_btn",
    REMOVE_BUTTON_TEXT: "remove_btn",
    AI_TEST_BUTTON_TEXT: "ai_test_btn",
    CANCEL_BUTTON_TEXT: "cancel_btn",
    SAVE_BUTTON_TEXT: "save_btn",
    **{one["text"]: one["name"] for one in FLEET_LOCK_NAMED_PRESSES},
}

#: Each press's description; ``credential_form`` holds the Test Connection and Add ones.
BUTTON_TOOLTIPS = {
    "remove_btn": (
        "Removes the selected exchange and its tab. Refused while a bot on it "
        "still trades."
    ),
    "ai_test_btn": (
        "Checks the API key and both phrases are filled in. Contacts nothing; the "
        "handshake runs on the next bot cycle."
    ),
    "cancel_btn": "Closes the window without saving.",
    "save_btn": "Saves every tab's settings and closes the window.",
}

#: The press names a Fleet Lock press keeps pressed in, as ``checkable`` declares.
CHECKABLE_PRESS_NAMES = frozenset(
    one["name"] for one in FLEET_LOCK_NAMED_PRESSES if one.get("checkable") is True
)

FLEET_LOCK_LAYOUT = (
    GROUP,
    FLEET_LOCK_GROUP_TITLE,
    (
        FORM,
        (
            (TEXT, FLEET_LOCK_STATE_NAME),
            *((CONTROL, one["name"]) for one in FLEET_LOCK_ROWS if one.get("name")),
            (ROW, tuple((BUTTON, one["text"]) for one in FLEET_LOCK_NAMED_PRESSES)),
        ),
    ),
)

LAYOUT = {
    USER_TAB: (
        FORM,
        (
            (CONTROL, "username"),
            (CONTROL, "local_currency"),
            (CONTROL, SEC_CONTACT_NAME),
            (CONTROL, FRED_API_KEY_NAME),
            (TEXT, FRED_NOTICE_NAME),
            FLEET_LOCK_LAYOUT,
        ),
    ),
    SIM_OPTIONS_TAB: (FORM, ((CONTROL, SIM_BOTS_NAME), (CONTROL, PAUSE_LIVE_NAME))),
    EXCHANGE_TAB: (
        COLUMN,
        (
            (BANNER,),
            (TEXT, "list_label"),
            (CONTROL, "exchange_list"),
            (
                GROUP,
                ADD_GROUP_BY_WING,
                (
                    FORM,
                    (
                        (TEXT, "chosen_venue"),
                        (CONTROL, "new_api_key"),
                        (CONTROL, "new_api_secret"),
                        (CONTROL, "pp_check"),
                        (CONTROL, "new_passphrase"),
                        (CONTROL, "new_verification_code"),
                        (
                            ROW,
                            (
                                (BUTTON, TEST_BUTTON_TEXT),
                                (BUTTON, ADD_BUTTON_TEXT),
                            ),
                        ),
                        (TEXT, "api_feedback"),
                    ),
                ),
            ),
            (BUTTON, REMOVE_BUTTON_TEXT),
        ),
    ),
    TA_TAB: (SCROLL, (COLUMN, ((LABEL, TA_HEADING), (TA_ROWS,), (STRETCH,)))),
    PHANTOM_TAB: (COLUMN, ((PHANTOM_ROWS,), (STRETCH,))),
    THEME_TAB: (
        COLUMN,
        (
            (LABEL, THEME_HEADING),
            (CONTROL, "theme_combo"),
            (LABEL, ACCENT_HEADING),
            (CONTROL, "accent_color"),
            (STRETCH,),
        ),
    ),
    SOUND_TAB: (
        COLUMN,
        (
            (CONTROL, "sound_enabled"),
            (LABEL, SOUND_EVENTS_HEADING),
            (CONTROL, "sound_buy"),
            (CONTROL, "sound_sell"),
            (CONTROL, "sound_error"),
            (CONTROL, "sound_state"),
            (CONTROL, "sound_fire"),
            (CONTROL, "sound_track"),
            (CONTROL, "sound_profit"),
            (CONTROL, "sound_drip"),
            (
                ROW,
                (
                    (LABEL, VOLUME_HEADING),
                    (CONTROL, "sound_volume"),
                    (TEXT, "vol_label"),
                ),
            ),
            (SOUND_ROW,),
            (STRETCH,),
        ),
    ),
    SMS_TAB: (
        SCROLL,
        (
            COLUMN,
            (
                (CONTROL, "sms_enabled"),
                (
                    GROUP,
                    SMS_PROVIDER_GROUP_TITLE,
                    (
                        FORM,
                        (
                            (CONTROL, "sms_provider"),
                            (CONTROL, "sms_phone"),
                            (CONTROL, "sms_twilio_sid"),
                            (CONTROL, "sms_twilio_token"),
                            (CONTROL, "sms_twilio_from"),
                            (LABEL, SMS_GATEWAY_HEADING),
                            (CONTROL, "sms_carrier"),
                            (CONTROL, "sms_gateway"),
                            (CONTROL, "sms_smtp_user"),
                            (CONTROL, "sms_smtp_pass"),
                            (CONTROL, "sms_smtp_server"),
                            (CONTROL, "sms_smtp_port"),
                        ),
                    ),
                ),
                (
                    GROUP,
                    SMS_EVENTS_GROUP_TITLE,
                    (
                        FORM,
                        (
                            (CONTROL, "sms_buy"),
                            (CONTROL, "sms_sell"),
                            (CONTROL, "sms_state"),
                            (CONTROL, "sms_errors"),
                            (CONTROL, "sms_pl"),
                            (CONTROL, "sms_pl_amount"),
                            (CONTROL, "sms_balance"),
                            (CONTROL, "sms_connection"),
                            (CONTROL, "sms_daily_summary"),
                            (CONTROL, "sms_consensus_flip"),
                            (CONTROL, "sms_spread"),
                            (CONTROL, "sms_risk_warning"),
                        ),
                    ),
                ),
                (
                    GROUP,
                    SMS_RATE_GROUP_TITLE,
                    (
                        FORM,
                        (
                            (CONTROL, "sms_delivery"),
                            (CONTROL, "sms_max_hour"),
                            (CONTROL, "sms_cooldown"),
                        ),
                    ),
                ),
                (STRETCH,),
            ),
        ),
    ),
    AI_TAB: (
        SCROLL,
        (
            COLUMN,
            (
                (
                    GROUP,
                    AI_API_GROUP_TITLE,
                    (FORM, ((CONTROL, "ai_api_key"), (CONTROL, "ai_interval"))),
                ),
                (
                    GROUP,
                    AI_HANDSHAKE_GROUP_TITLE,
                    (
                        FORM,
                        (
                            (LABEL, AI_INFO_TEXT),
                            (CONTROL, "ai_connect_phrase"),
                            (CONTROL, "ai_confirm_phrase"),
                        ),
                    ),
                ),
                (
                    GROUP,
                    AI_BEHAVIOUR_GROUP_TITLE,
                    (
                        FORM,
                        (
                            (CONTROL, "ai_enabled"),
                            (CONTROL, "ai_auto_handshake"),
                            (CONTROL, "ai_log_feedback"),
                        ),
                    ),
                ),
                (
                    GROUP,
                    AI_STATUS_GROUP_TITLE,
                    (
                        FORM,
                        (
                            (TEXT, "ai_status"),
                            (TEXT, "ai_hash"),
                            (TEXT, "ai_checks"),
                            (BUTTON, AI_TEST_BUTTON_TEXT),
                        ),
                    ),
                ),
                (STRETCH,),
            ),
        ),
    ),
}

PAINTED_KIND = {
    LINE: "line",
    TEXT_AREA: "text_area",
    COMBO_TEXT: "combo",
    COMBO_DATA: "combo",
    CHECK: "check",
    SPIN: "spin",
    DOUBLE_SPIN: "double_spin",
    SLIDER: "slider",
    LIST: "list",
}
SILENT_KINDS = ("spin", "double_spin", "slider", "list")

TEXT_ROW_LABELS = {
    name: label for _tab, _group, label, name, _text, _style in TEXT_ROWS
}


def title_for(wing: Any) -> str:
    """The window title for one wing, plain where the wing is unknown."""
    if wing in KNOWN_WINGS:
        return WINDOW_TITLE_FORMAT.format(wing=wing.capitalize())
    return PLAIN_WINDOW_TITLE


# OVERTAKEN, quoted whole:
#   "`wing` when the dialog knows it, the crypto wing otherwise."
# True today: `wing` when the dialog knows it, the wing `CLASS_WINGS` names for
# an asset class, and the crypto wing otherwise.
def wing_or_default(wing: Any) -> str:
    """`wing` when the dialog knows it, the crypto wing otherwise."""
    if wing in KNOWN_WINGS:
        return str(wing)
    return CLASS_WINGS.get(str(wing or "").strip().lower(), DEFAULT_WING)


def passphrase_exchange_ids() -> frozenset:
    """``PASSPHRASE_EXCHANGES``, the set ``on_exchange_changed`` ticks the box on.

    ``PASSPHRASE_EXCHANGES`` is imported when first asked, so importing this
    file loads no exchange library and reads no settings.
    """
    from ...exchange.ccxt_connector import PASSPHRASE_EXCHANGES

    return frozenset(PASSPHRASE_EXCHANGES)


def list_label_for(wing: str) -> str:
    """The heading above the Configured-exchanges list."""
    return STOCK_LIST_LABEL if wing == STOCK_WING else CRYPTO_LIST_LABEL


def add_group_title(sector: Any) -> str:
    """The title of the box holding the Add-exchange form, naming one sector.

    ``acs.display_name`` and ``acs.venue_noun`` fill ``ADD_GROUP_FORMAT``, and
    both builds read this one answer.
    """
    return ADD_GROUP_FORMAT.format(
        name=acs.display_name(sector), noun=acs.venue_noun(sector)
    )


def exchange_status_label() -> str:
    """The heading above the Exchange Status panel, the same in both builds."""
    return EXCHANGE_STATUS_LABEL


def venue_state(venue_id: Any, states: Any = None) -> str:
    """One venue's recorded state, ``VENUE_STATE_UNSET`` while nothing recorded one."""
    held = states if isinstance(states, dict) else {}
    found = str(held.get(str(venue_id or "").strip().lower()) or "")
    return found if found in VENUE_STATE_TOKENS else VENUE_STATE_UNSET


def venue_state_token(state: Any) -> str:
    """The ``design_system`` token name one venue state resolves."""
    return VENUE_STATE_TOKENS.get(str(state), VENUE_STATE_TOKENS[VENUE_STATE_UNSET])


def venue_state_colour(state: Any) -> str:
    """The colour one venue state draws."""
    return VENUE_STATE_COLOURS.get(str(state), VENUE_STATE_COLOURS[VENUE_STATE_UNSET])


def venue_row_style(state: Any) -> str:
    """The declarations one Exchange Status row paints its state with."""
    return VENUE_ROW_STYLE.format(colour=venue_state_colour(state))


def dialog_venue_states(recorded: Any, stored: Any) -> dict:
    """``recorded`` with ``VENUE_STATE_NOT_OFFERED`` on every ``stored`` entry
    whose venue ``acs.venue_classes`` lists under no sector."""
    held = dict(recorded) if isinstance(recorded, dict) else {}
    for entry in stored or ():
        named = entry.get(EXCHANGE_ID_KEY, "") if isinstance(entry, dict) else ""
        venue = str(named or "").strip().lower()
        if venue and not acs.venue_classes(venue):
            held[venue] = VENUE_STATE_NOT_OFFERED
    return held


def venue_row(venue: str, state: str) -> tuple:
    """The drawn Exchange Status row for ``venue`` in ``state``."""
    name = venue.capitalize()
    tip = VENUE_ROW_TOOLTIP
    if state == VENUE_STATE_NOT_OFFERED:
        tip = NOT_OFFERED_ROW_TOOLTIP
    return (
        VENUE_ROW_FORMAT.format(name=name, venue=venue),
        venue,
        state,
        venue_state_colour(state),
        venue_row_style(state),
        tip.format(name=name, words=VENUE_STATE_WORDS[state]),
    )


def exchange_status_rows(wing: Any, states: Any = None) -> tuple:
    """Every venue ``venues_for_class`` answers for one sector, then every
    ``VENUE_STATE_NOT_OFFERED`` venue ``states`` holds, as drawn rows.

    A row is ``(text, venue_id, state, colour, style, tooltip)``, and a sector
    with no venue draws ``class_state``'s note under an empty venue id.
    """
    held = states if isinstance(states, dict) else {}
    listed = sorted(acs.venues_for_class(wing))
    stored = sorted(
        venue
        for venue in held
        if venue_state(venue, held) == VENUE_STATE_NOT_OFFERED and venue not in listed
    )
    found = [venue_row(venue, venue_state(venue, held)) for venue in listed + stored]
    if not found:
        note = acs.class_state(wing)["note"]
        state = VENUE_STATE_UNSET
        found.append(
            (note, "", state, venue_state_colour(state), venue_row_style(state), note)
        )
    return tuple(found)


def exchange_status_lines(wing: Any, states: Any = None) -> tuple:
    """The text of every Exchange Status row, in drawn order."""
    return tuple(row[0] for row in exchange_status_rows(wing, states))


def row_venue_id(wing: Any, at: Any, states: Any = None) -> str:
    """The venue the row at ``at`` names, empty where that row names none.

    ``exchange_status_rows`` orders by venue id, so the answer is the same
    whatever ``states`` carries.
    """
    rows = exchange_status_rows(wing, states)
    try:
        found = int(at)
    except (TypeError, ValueError):
        return ""
    if not 0 <= found < len(rows):
        return ""
    return str(rows[found][1])


def venue_row_at(wing: Any, venue_id: Any, states: Any = None) -> int:
    """The ``exchange_status_rows`` index naming ``venue_id``, or ``NO_MATCH_INDEX``."""
    for at, row in enumerate(exchange_status_rows(wing, states)):
        if row[1] == venue_id:
            return at
    return NO_MATCH_INDEX


def venue_page_holding(at: Any) -> int:
    """The venue array page drawing the ``exchange_status_rows`` index ``at``."""
    return int(at) // VENUE_PAGE_HOLDS


def wing_showing_venue(venue_id: Any, sector: Any) -> str:
    """``sector`` where its rows name ``venue_id``, else the first listing class, else ``sector``."""
    for wing in (sector, *acs.asset_classes()):
        if venue_row_at(wing, venue_id) != NO_MATCH_INDEX:
            return str(wing)
    return str(sector)


def settings_opened_line(
    route: str, sector: str, shown: str, venue: str = "", pressed: str = ""
) -> str:
    """The ``SETTINGS_OPENED_FORMAT`` line for *route*, headed ``SETTINGS_WRONG_PAGE`` where *shown* differs from ``ROUTE_PAGES[route]``."""
    asked = ROUTE_PAGES[route]
    line = SETTINGS_OPENED_FORMAT.format(
        head=SETTINGS_OPENED if shown == asked else SETTINGS_WRONG_PAGE,
        route=route,
        sector=sector,
        shown=shown or NO_PAGE_SHOWN,
        asked=asked,
    )
    if venue:
        line += SETTINGS_VENUE_FORMAT.format(
            asked=venue, pressed=pressed or NO_VENUE_PRESSED
        )
    return line


def settings_closed_line(route: str, pressed: int, applied: int) -> str:
    """The ``SETTINGS_CLOSED_FORMAT`` line: Saves *pressed* in the window *route* opened, and Saves *applied* by ``_on_settings_changed``."""
    return SETTINGS_CLOSED_FORMAT.format(route=route, pressed=pressed, applied=applied)


def chosen_venue_text(wing: Any, at: Any, states: Any = None) -> str:
    """The Add form's Exchange row, naming the venue the row at ``at`` chose.

    Answers that row's own ``exchange_status_rows`` words, and
    ``NO_VENUE_CHOSEN`` while the row names no venue.
    """
    rows = exchange_status_rows(wing, states)
    try:
        found = int(at)
    except (TypeError, ValueError):
        return NO_VENUE_CHOSEN
    if not 0 <= found < len(rows) or not rows[found][1]:
        return NO_VENUE_CHOSEN
    return str(rows[found][0])


def venue_grid_shape(count: Any = None) -> tuple:
    """The rows and columns ``count`` venue buttons divide one page into.

    ``VENUE_GRID_COLUMNS`` fixes the width, so both builds read one shape and
    a further venue lengthens the array rather than narrowing a button.
    """
    held = max(int(count or 0), 0)
    if held <= 0:
        return (0, 0)
    columns = min(VENUE_GRID_COLUMNS, held)
    rows = math.ceil(held / columns)
    return (rows, columns)


def venue_row_holds(count: Any = None) -> list:
    """How many venue buttons each row of one page holds, the top row first.

    Every row but the last holds a full ``columns`` and the last holds what is
    left, so no row is empty and the last row's buttons widen to fill it.
    """
    held = max(int(count or 0), 0)
    rows, columns = venue_grid_shape(held)
    if rows <= 0:
        return []
    counts = [columns] * (rows - 1)
    counts.append(held - columns * (rows - 1))
    return counts


def venue_cell(at: Any, count: Any = None) -> dict:
    """Where venue button ``at`` of ``count`` sits on its page, and what it spans.

    Carries the fields ``asset_class_surface.segment_cell`` answers, so
    ``segment_box`` paints the array's shared borders and rounds only the four
    outer corners, exactly as it does for the Sector buttons.
    """
    held = max(int(count or 0), 0)
    rows, columns = venue_grid_shape(held)
    counts = venue_row_holds(held)
    index = min(max(int(at), 0), max(held - 1, 0))
    row = 0
    before = 0
    for holds in counts:
        if index < before + holds:
            break
        before += holds
        row += 1
    if row >= len(counts):
        row = max(len(counts) - 1, 0)
        before = sum(counts[:row])
    holds = counts[row] if counts else 0
    column = index - before
    spans = acs.column_spans(columns, holds)
    return {
        "row": row,
        "column": column,
        "rows": rows,
        "columns": columns,
        "row_holds": holds,
        "grid_column": sum(spans[:column]) if spans else 0,
        "column_span": spans[column] if spans and column < len(spans) else 1,
    }


def grid_page_count(count: Any) -> int:
    """How many pages ``count`` entries fill at ``VENUE_PAGE_HOLDS`` to a page, one at the fewest."""
    held = max(int(count or 0), 0)
    return max(math.ceil(held / VENUE_PAGE_HOLDS), 1)


def venue_page_count(wing: Any, states: Any = None) -> int:
    """How many pages the sector's venues fill, one page at the fewest.

    Exactly ``VENUE_PAGE_HOLDS`` venues fill one page, so a sector at the
    limit draws no pages button.
    """
    return grid_page_count(len(exchange_status_rows(wing, states)))


def venue_page_at(page: Any, pages: Any) -> int:
    """``page`` brought inside ``pages``, wrapping the last back to the first."""
    many = max(int(pages or 0), 1)
    try:
        found = int(page)
    except (TypeError, ValueError):
        return 0
    return found % many


def venue_next_page(page: Any, pages: Any) -> int:
    """The page the pages button moves to, the first again after the last."""
    return venue_page_at(venue_page_at(page, pages) + 1, pages)


def venue_page_offset(page: Any, pages: Any) -> int:
    """The ``exchange_status_rows`` index the first button of ``page`` names."""
    return venue_page_at(page, pages) * VENUE_PAGE_HOLDS


def venue_button_style(state: Any, cell: Any = None) -> str:
    """The Sector button skin one venue draws, accented by its API state.

    The form is ``asset_class_surface.button_style`` unchanged -- transparent
    ground, bold segment font, shared borders, hover, checked and disabled --
    and the accent is the colour ``venue_state_colour`` gives that state.
    """
    return acs.button_style(venue_state_colour(state), cell)


def grid_cells(count: Any, page: Any = 0) -> tuple:
    """The ``(index, cell)`` pairs page ``page`` of a grid of ``count`` entries draws.

    ``index`` counts into all ``count`` entries, and ``cell`` is the ``venue_cell`` it takes on ``page``.
    """
    held = max(int(count or 0), 0)
    first = venue_page_offset(page, grid_page_count(held))
    shown = min(VENUE_PAGE_HOLDS, max(held - first, 0))
    return tuple((first + at, venue_cell(at, shown)) for at in range(shown))


def grid_pages(count: Any, page: Any = 0, colour: Any = "") -> dict:
    """The pages control under a grid of ``count`` entries, in the ``acs.button_style`` skin of ``colour``.

    ``shown`` reads False at ``VENUE_PAGE_HOLDS`` entries or fewer.
    """
    pages = grid_page_count(count)
    here = venue_page_at(page, pages)
    onward = venue_next_page(here, pages)
    return {
        "shown": pages > 1,
        "page": here,
        "pages": pages,
        "next": onward,
        "text": VENUE_PAGES_FORMAT.format(page=here + 1, pages=pages),
        "tooltip": VENUE_PAGES_TOOLTIP.format(next=onward + 1, pages=pages),
        "style_sheet": acs.button_style(colour, venue_cell(0, 1)),
    }


def exchange_status_page(wing: Any, page: Any = 0, states: Any = None) -> tuple:
    """The venue buttons page ``page`` of the Exchange Status array draws, each at its ``grid_cells`` cell.

    Each button carries its ``exchange_status_rows`` row, ``at`` indexing that row, and ``venue_button_style``.
    """
    rows = exchange_status_rows(wing, states)
    found = []
    for at, cell in grid_cells(len(rows), page):
        row = rows[at]
        one = {
            "at": at,
            "text": row[0],
            "venue": row[1],
            "state": row[2],
            "colour": row[3],
            "style": row[4],
            "tooltip": row[5],
            "style_sheet": venue_button_style(row[2], cell),
        }
        one.update(cell)
        found.append(one)
    return tuple(found)


def venue_pages_button(wing: Any, page: Any = 0, states: Any = None) -> dict:
    """``grid_pages`` under the venue array, in the ``acs.accent`` of ``wing``."""
    return grid_pages(len(exchange_status_rows(wing, states)), page, acs.accent(wing))


def listed_exchange_position(listed: Any, exchange_id: Any) -> int:
    """Where ``exchange_id`` already sits in ``listed``, or ``NO_MATCH_INDEX``.

    Both builds call this before adding a line, so one venue cannot be drawn
    twice while ``add_exchange`` holds one entry for it.
    """
    tail = "(" + str(exchange_id) + ")"
    for at, line in enumerate(listed or []):
        if str(line).endswith(tail):
            return at
    return NO_MATCH_INDEX


def added_box_text(name: Any, how: Any, tab_is_new: Any) -> str:
    """The Exchange Added box, promising a tab only where the bar gains one.

    ``SettingsDialog._add_exchange`` and ``SettingsDialogModel.add_exchange``
    both read this one answer.
    """
    return ADDED_BOX_FORMAT.format(
        name=name,
        how=how,
        tab=ADDED_BOX_TAB_NEW if tab_is_new else ADDED_BOX_TAB_HELD,
    )


def removed_feedback_text(name: Any) -> str:
    """The Remove Selected line, naming the tab that comes off the bar.

    ``SettingsDialog._remove_exchange`` and
    ``SettingsDialogModel.remove_exchange`` both read this one answer.
    """
    return REMOVED_FEEDBACK_FORMAT.format(name=name)


def remove_refusal(exchange_id: str, fleet: object) -> str:
    """Say why a sealed fleet, a live bot or a failed read keeps ``exchange_id``, else nothing."""
    from .main_window_surface import NOT_RUNNING_STATES, fleet_is_sealed

    reader = getattr(fleet, "removal_statuses", None)
    if reader is None:
        return ""
    name = str(exchange_id).capitalize()
    if fleet_is_sealed(fleet):
        return REMOVE_SEALED_FORMAT.format(name=name)
    try:
        statuses = [dict(one) for one in reader(exchange_id) or ()]
    except (AttributeError, KeyError, RuntimeError, TypeError, ValueError) as exc:
        return REMOVE_UNREAD_FORMAT.format(
            name=name, error=f"{type(exc).__name__}: {exc}"
        )
    blocking = [
        REMOVE_BLOCKER_FORMAT.format(
            symbol=one.get("symbol", ""),
            bot_id=one.get("bot_id", ""),
            state=one.get("state", ""),
        )
        for one in statuses
        if str(one.get("state", "")) not in NOT_RUNNING_STATES
    ]
    if not blocking:
        return ""
    return REMOVE_REFUSED_FORMAT.format(
        name=name, bots=REMOVE_BLOCKER_JOIN.join(blocking)
    )


def resting_orders_at(exchange_id: str, fleet: object) -> dict:
    """``resting_orders_by_exchange`` on ``fleet`` for ``exchange_id``, or an empty dict where ``fleet`` has none."""
    reader = getattr(fleet, "resting_orders_by_exchange", None)
    return dict(reader(exchange_id)) if reader is not None else {}


def resting_bots_text(resting: dict) -> str:
    """Each bot in ``resting`` with its order count, in ``REMOVE_QUESTION_BOT_FORMAT``."""
    return REMOVE_BLOCKER_JOIN.join(
        REMOVE_QUESTION_BOT_FORMAT.format(bot_id=bot_id, orders=orders)
        for bot_id, orders in resting.items()
    )


def resting_text(resting: dict) -> str:
    """The orders ``resting`` holds, summed and named by bot, or ``RESTING_NONE_TEXT``."""
    if not resting:
        return RESTING_NONE_TEXT
    return RESTING_COUNT_FORMAT.format(
        orders=sum(resting.values()), bots=resting_bots_text(resting)
    )


def remove_question(exchange_id: str, resting: dict) -> str:
    """The Yes or No words for the ``resting_orders_at`` reading ``resting`` at ``exchange_id``, else nothing."""
    if not resting:
        return ""
    return REMOVE_QUESTION_FORMAT.format(
        name=str(exchange_id).capitalize(),
        orders=sum(resting.values()),
        bots=resting_bots_text(resting),
    )


def reset_resting_words(resting_by_venue: dict) -> str:
    """One ``RESET_RESTING_FORMAT`` sentence for each venue in ``resting_by_venue`` holding orders, else nothing."""
    return RESET_RESTING_JOIN.join(
        RESET_RESTING_FORMAT.format(
            name=str(exchange_id).capitalize(),
            orders=sum(resting.values()),
            bots=resting_bots_text(resting),
        )
        for exchange_id, resting in resting_by_venue.items()
        if resting
    )


def venue_line(
    head: str, exchange_id: str, route: str, answer: str, resting: dict
) -> str:
    """The ``VENUE_LINE_FORMAT`` line for ``exchange_id``, which ``route`` took or kept, naming ``resting``."""
    return VENUE_LINE_FORMAT.format(
        head=head,
        name=str(exchange_id).capitalize(),
        route=route,
        answer=answer,
        resting=resting_text(resting),
    )


def venue_dropped_line(exchange_id: str, resting: dict) -> str:
    """The ``VENUE_CLOSE_DROPPED_LINE_FORMAT`` line for ``exchange_id``, naming ``resting``."""
    return VENUE_CLOSE_DROPPED_LINE_FORMAT.format(
        name=str(exchange_id).capitalize(), resting=resting_text(resting)
    )


def stored_credential_phrase(entry: Any) -> str:
    """The phrase an add reports, read off ``entry`` and not off the typed rows.

    ``test_api_connection`` is the only step that reaches a venue, and it
    reports that venue's own answer, so no phrase here claims one.
    """
    holder = entry if isinstance(entry, dict) else {}
    if any(holder.get(name) for name in CREDENTIAL_FIELDS):
        return ADDED_WITH_CREDENTIALS
    return ADDED_WITHOUT_CREDENTIALS


def credential_bearing_venues(exchanges: Any) -> tuple:
    """Every venue id among *exchanges* holding at least one sealed token.

    ``stored_credential_phrase`` reads the same ``CREDENTIAL_FIELDS`` per entry,
    so a venue the Exchanges page reports as holding credentials is a venue this
    names. No token is opened and no value is read.
    """
    found = []
    for entry in exchanges or ():
        holder = entry if isinstance(entry, dict) else {}
        if any(holder.get(name) for name in CREDENTIAL_FIELDS):
            found.append(str(holder.get(EXCHANGE_ID_KEY, "")))
    return tuple(found)


def username_rename_consequence(stored: Any, typed: Any, exchanges: Any) -> dict:
    """What a Save does to the stored secrets when the Username row changed.

    ``asks`` is True only where the name changed and a venue holds a sealed
    token, which is the one case a Save would leave a secret under a phrase
    nothing rebuilds. ``words`` is the question that case puts on screen.
    ``SettingsDialog._settle_username_rename`` and ``SettingsDialogModel.save``
    read this one answer.
    """
    was = str(stored or "")
    now = str(typed or "")
    venues = credential_bearing_venues(exchanges)
    changed = now != was
    asks = changed and bool(venues)
    return {
        "changed": changed,
        "venues": venues,
        "asks": asks,
        "words": (
            RENAME_QUESTION_FORMAT.format(
                count=len(venues), names=RENAME_NAMES_JOIN.join(venues)
            )
            if asks
            else EMPTY_TEXT
        ),
    }


#: The two kinds of credential a venue takes. ``credential_kind`` answers one
#: and the Add form asks for that one alone.
CREDENTIAL_TYPED_KEY = "key and secret"
CREDENTIAL_BROWSER_AUTHORIZATION = "browser authorization"

#: What the Add button says for a venue signing in at a browser.
BROWSER_ADD_BUTTON_TEXT = "Connect with a Browser"

#: Why Test Connection is disabled for a venue holding no key to test.
NO_KEY_TO_TEST = (
    "This venue signs in at a browser and holds no API key to test. Press "
    "Connect with a Browser."
)
TEST_CONNECTION_TOOLTIP = (
    "Checks the typed key and secret with the venue and shows its balances. "
    "Saves nothing."
)
ADD_EXCHANGE_TOOLTIP = (
    "Adds this venue and stores any typed key, encrypted. A key the venue can "
    "check is tested first."
)
BROWSER_ADD_TOOLTIP = (
    "Signs in at the venue's own page and stores what it issues. No key or "
    "secret row is read."
)

#: The Add form's own prompt per credential kind, which ``venue_form_bound``
#: writes into the feedback row when a venue button is pressed.
KEY_FORM_PROMPT = "Enter the {parts} for {name}."
BROWSER_FORM_PROMPT = (
    "{name} takes a browser authorization, not an API key and secret. "
    "Press Connect with a Browser to sign in at the venue."
)
CODE_FORM_PROMPT = (
    "Enter the {parts} for {name}, then press Add. {name} answers "
    "with a web address. Open it yourself, sign in, and approve this "
    "application. {name} then shows you a short code. Paste that code into "
    "Verification Code and press Add again."
)

#: What the feedback row carries once a browser sign-in stored its credential.
BROWSER_CONNECTED_FORMAT = "{name} connected. {approval}"

#: What the feedback row carries while the browser sign-in is in flight, with
#: the wait ``LoopbackReceiver`` serves one callback for.
BROWSER_WAITING_FORMAT = (
    "{name}: approve in the browser that just opened. This page waits up to "
    "{seconds:.0f} seconds for the venue to answer."
)

#: Why one browser venue's stored client id could not be read back.
CLIENT_ID_UNREADABLE_FORMAT = "{name}: the stored client id would not decrypt: {said}"

#: What the feedback row carries at each step of a verification-code sign-in.
#: The address carries a token that lives five minutes, so it is drawn on the
#: screen and never written to a log.
VERIFICATION_PAGE_FORMAT = (
    "{name} answered with a page. Open this address yourself, sign in, and "
    "approve this application: {page} . Then paste the code {name} shows you "
    "into Verification Code and press Add again."
)
VERIFICATION_NO_PAGE_FORMAT = (
    "{name} named no page to approve. Check the API key and secret, then press "
    "Add again."
)
#: Which leg ``connect_verification_code_venue`` just walked. The page stage
#: hands the operator an address; the grant stage hands the venue his code.
VERIFICATION_STAGE_PAGE = "page"
VERIFICATION_STAGE_GRANT = "grant"

VERIFICATION_GRANTED_FORMAT = "{name} accepted that code and granted a session."
VERIFICATION_REFUSED_FORMAT = (
    "{name} did not accept that code. Press Add with the code row empty to get "
    "a fresh page, then paste the new code it shows you."
)


def browser_waiting_words(venue_id: Any) -> str:
    """What the feedback row says while one browser sign-in waits.

    ``ata_spm_signin.CALLBACK_TIMEOUT_SECONDS`` is the wait, so the page names
    no second figure.
    """
    from src.trading.ata_spm_signin import CALLBACK_TIMEOUT_SECONDS

    return BROWSER_WAITING_FORMAT.format(
        name=str(venue_id or "").capitalize(), seconds=CALLBACK_TIMEOUT_SECONDS
    )


def approval_level(state: Any) -> str:
    """The feedback level one trade-approval state draws.

    The off state draws ``WARNING_LEVEL``, since nothing at the venue holds an
    order this program sends, and an unread state draws ``ERROR_LEVEL``.
    """
    from src.trading.ata_spm_signin import approval_states

    approval_on, approval_off, _unread = approval_states()
    held = str(state)
    if held == approval_on:
        return SUCCESS_LEVEL
    if held == approval_off:
        return WARNING_LEVEL
    return ERROR_LEVEL


def serves_wing(venue_id: Any, wing: Any) -> bool:
    """Whether one venue serves the sector a wing stands for.

    ``acs.serves`` is the read, and ``class_of_wing`` turns the
    wing word into the sector name it asks under.
    """
    return bool(acs.serves(venue_id, class_of_wing(wing)))


def class_of_wing(wing: Any) -> str:
    """The asset class word one wing word names, and "" for an empty ``wing``.

    ``CLASS_WINGS`` maps a class onto a wing, and this reads the other way, so
    both the wing word `stock` and the class word `stocks` answer `stocks`.
    """
    held = str(wing or "").strip().lower()
    if not held:
        return ""
    for name, named in CLASS_WINGS.items():
        if held == named:
            return str(name)
    return held


def credential_kind(venue_id: Any, sector: Any = "") -> str:
    """``CREDENTIAL_BROWSER_AUTHORIZATION`` for a venue
    ``ata_spm_signin.BROWSER_AUTHORIZATION_SECTORS`` names on ``sector``, else
    ``CREDENTIAL_TYPED_KEY``.

    ``credential_form`` takes the kind from here, so the rows drawn and the
    credential stored cannot disagree. An empty ``sector`` asks after any sector
    the venue serves.
    """
    from src.trading.ata_spm_signin import takes_browser_authorization

    if takes_browser_authorization(venue_id, class_of_wing(sector)):
        return CREDENTIAL_BROWSER_AUTHORIZATION
    return CREDENTIAL_TYPED_KEY


def takes_browser_authorization(venue_id: Any, sector: Any = "") -> bool:
    """Whether ``credential_kind`` answers
    ``CREDENTIAL_BROWSER_AUTHORIZATION`` for one venue id on ``sector``."""
    return credential_kind(venue_id, sector) == CREDENTIAL_BROWSER_AUTHORIZATION


def verification_code_venue_ids() -> frozenset:
    """``etrade_connector.VERIFICATION_CODE_VENUES``, the venues whose Add form
    draws the verification-code row.

    The set is imported when first asked, so importing this file loads no
    broker connector and reaches no venue.
    """
    from ...stocks.etrade_connector import VERIFICATION_CODE_VENUES

    return frozenset(VERIFICATION_CODE_VENUES)


def takes_verification_code(venue_id: Any) -> bool:
    """Whether one venue grants its access token only after the operator pastes
    back a code the venue showed him.

    ``credential_form`` reads this for ``code_row``, so the row drawn and the
    leg the connector walks cannot disagree.
    """
    asked = str(venue_id or "").strip().lower()
    return asked in verification_code_venue_ids()


def credential_route_held(venue_id: Any) -> bool:
    """Whether ``api_validator.validate_credentials`` holds a route to check one
    venue's credential without opening a session.

    ``crypto_connector_class`` answers for a hand-written venue and
    ``ccxt_connector.SUPPORTED_EXCHANGES`` for a library one, and
    ``credential_form`` reads this for ``test_enabled``.
    """
    from ...exchange.ccxt_connector import SUPPORTED_EXCHANGES
    from ...exchange.robinhood_connector import crypto_connector_class

    asked = str(venue_id or "").strip().lower()
    if not asked:
        return False
    if crypto_connector_class(asked) is not None:
        return True
    return asked in SUPPORTED_EXCHANGES


def connector_held(venue_id: Any) -> bool:
    """Whether ``alpaca_connector.BROKER_CONNECTORS`` or
    ``credential_route_held`` holds a connector this program constructs for one
    venue.

    ``credential_form`` reads this for ``add_enabled``, so a venue id nothing
    builds for is not offered a form that stores a credential.
    """
    from ...stocks.alpaca_connector import broker_connector_class

    asked = str(venue_id or "").strip().lower()
    if not asked:
        return False
    if broker_connector_class(asked) is not None:
        return True
    return credential_route_held(asked)


def credential_form(venue_id: Any, wing: Any = "") -> dict:
    """Every row, press and button word the Add form draws for one venue's own
    credential kind, on one wing.

    ``key_rows`` false hides the API Key, API Secret and passphrase rows,
    ``code_row`` true adds the verification-code row for a venue
    ``takes_verification_code`` names, ``test_enabled`` follows
    ``credential_route_held``, ``add_enabled`` follows ``connector_held`` and
    ``acs.venue_classes``, and an empty ``venue_id`` keeps the shape the form
    opens with, both presses included.
    """
    from ...exchange.ccxt_connector import credential_parts_text

    held = str(venue_id or "")
    kind = credential_kind(venue_id, wing)
    browser = kind == CREDENTIAL_BROWSER_AUTHORIZATION
    coded = not browser and takes_verification_code(venue_id)
    name = held.capitalize()
    bound = bool(held.strip())
    route = credential_route_held(venue_id) if bound else True
    built = connector_held(venue_id) if bound else True
    listed = bool(acs.venue_classes(venue_id)) if bound else True
    tip = TEST_CONNECTION_TOOLTIP
    if browser:
        tip = NO_KEY_TO_TEST
    elif not route:
        tip = NO_CREDENTIAL_TEST_TIP
    if browser:
        prompt = BROWSER_FORM_PROMPT
    elif not listed:
        prompt = NOT_OFFERED_PROMPT
    elif not built:
        prompt = NO_CONNECTOR_PROMPT
    elif coded:
        prompt = CODE_FORM_PROMPT
    else:
        prompt = KEY_FORM_PROMPT
    return {
        "kind": kind,
        "key_rows": not browser and listed,
        "code_row": coded and listed,
        "add_text": BROWSER_ADD_BUTTON_TEXT if browser else ADD_BUTTON_TEXT,
        "add_enabled": built and listed,
        "add_tip": BROWSER_ADD_TOOLTIP if browser else ADD_EXCHANGE_TOOLTIP,
        "test_enabled": not browser and route and listed,
        "test_tip": tip,
        "prompt": prompt.format(name=name, parts=credential_parts_text(held)),
        **credential_hints(held),
    }


def venue_form_bound(venue_id: Any, wing: Any) -> str:
    """The feedback words one pressed venue button writes on ``wing``, naming the
    credential ``credential_form`` draws there."""
    return str(credential_form(venue_id, wing)["prompt"])


def missing_credentials_feedback(venue_id: Any) -> str:
    """``MISSING_CREDENTIALS_FORMAT`` naming the parts ``credential_parts_text`` gives *venue_id*."""
    from ...exchange.ccxt_connector import credential_parts_text

    return MISSING_CREDENTIALS_FORMAT.format(
        parts=credential_parts_text(str(venue_id or ""))
    )


def browser_credential_fields(venue_id: Any) -> tuple:
    """The client-id and bearer field names one venue's own sign-in answers.

    ``ata_spm_signin.BROWSER_CREDENTIAL_FIELDS`` is the table read, and a venue
    taking a typed key answers ("", "").
    """
    from src.trading.ata_spm_signin import browser_credential_fields as named

    return named(venue_id)


def connect_browser_venue(
    venue_id: Any,
    connect_one: Any,
    stored_client_id: Any = "",
    read_approval: Any = None,
) -> dict:
    """Sign one browser-authorization venue in and answer what to store and say.

    ``connect_one`` is ``ata_spm_signin.build_connector``'s callable, a refusal
    from it raises, and ``ata_spm_signin.read_venue_approval`` answers the unread
    state with its own ``refusal`` beside the credential.
    """
    from src.trading.ata_spm_signin import read_venue_approval

    client_field, bearer_field = browser_credential_fields(venue_id)
    typed = {client_field: str(stored_client_id or "")} if client_field else {}
    issued = dict(connect_one(venue_id, typed))
    bearer = str(issued.get(bearer_field, "") or "")
    read = read_venue_approval(venue_id, bearer, read_approval)
    approval = read["approval"]
    return {
        "venue": str(venue_id or "").strip().lower(),
        "client_id": str(issued.get(client_field, "") or ""),
        "bearer": bearer,
        "approval": approval,
        "refusal": read["refusal"],
        "level": approval_level(approval),
        "words": browser_connected_words(venue_id, approval),
    }


def connect_verification_code_venue(
    venue_id: Any,
    typed_code: Any,
    begin_page: Any,
    complete_grant: Any,
) -> dict:
    """Walk one leg of a verification-code sign-in and answer what to say.

    An empty ``typed_code`` calls ``begin_page``, which answers the address the
    operator opens himself. A typed code calls ``complete_grant`` with it, which
    answers whether the venue granted a session. Neither callable is built here,
    so this answers the words with no event loop and reaches no venue itself.

    ``code`` is never part of the answer, so no caller can log it.
    """
    name = str(venue_id or "").capitalize()
    code = str(typed_code or "").strip()
    if not code:
        page = str(begin_page() or "")
        if not page:
            return {
                "stage": VERIFICATION_STAGE_PAGE,
                "granted": False,
                "page": "",
                "level": ERROR_LEVEL,
                "words": VERIFICATION_NO_PAGE_FORMAT.format(name=name),
            }
        return {
            "stage": VERIFICATION_STAGE_PAGE,
            "granted": False,
            "page": page,
            "level": INFO_LEVEL,
            "words": VERIFICATION_PAGE_FORMAT.format(name=name, page=page),
        }
    granted = bool(complete_grant(code))
    return {
        "stage": VERIFICATION_STAGE_GRANT,
        "granted": granted,
        "page": "",
        "level": SUCCESS_LEVEL if granted else ERROR_LEVEL,
        "words": (
            VERIFICATION_GRANTED_FORMAT if granted else VERIFICATION_REFUSED_FORMAT
        ).format(name=name),
    }


def browser_connected_words(venue_id: Any, approval: Any) -> str:
    """What the feedback row carries after a browser sign-in, carrying the
    venue's own trade-approval reading.

    ``ata_spm_signin.approval_sentence`` is the one source of that sentence, so
    the page and the route read one wording.
    """
    from src.trading.ata_spm_signin import approval_sentence

    return BROWSER_CONNECTED_FORMAT.format(
        name=str(venue_id or "").capitalize(), approval=approval_sentence(approval)
    )


def offered_brokers() -> tuple:
    """Every venue id ``acs.venues_for_class`` lists under stocks that
    ``broker_connector_class`` builds a broker for, in id order."""
    from ...stocks.alpaca_connector import broker_connector_class

    listed = acs.venues_for_class(class_of_wing(STOCK_WING))
    return tuple(sorted(one for one in listed if broker_connector_class(one)))


def names_joined(names: Any) -> str:
    """``names`` as one phrase, a comma between each and "and" before the last."""
    held = [str(one) for one in (names or ())]
    if len(held) < 2:
        return "".join(held)
    return ", ".join(held[:-1]) + " and " + held[-1]


def stock_banner_tail() -> str:
    """``STOCK_BANNER_BROKERS`` over ``offered_brokers``, then ``STOCK_BANNER_REST``."""
    brokers = offered_brokers()
    named = STOCK_BANNER_BROKERS.format(count=len(brokers), names=names_joined(brokers))
    return named + STOCK_BANNER_REST


def stock_banner_text() -> str:
    """``STOCK_BANNER_LEAD`` in bold, then ``stock_banner_tail``, as one label."""
    return STRONG_OPEN + STOCK_BANNER_LEAD + STRONG_CLOSE + stock_banner_tail()


def banner_of(wing: str) -> dict:
    """The stock-wing banner, its words, its pieces and its colours."""
    tail = stock_banner_tail()
    return {
        "shown": wing == STOCK_WING,
        "text": STRONG_OPEN + STOCK_BANNER_LEAD + STRONG_CLOSE + tail,
        "lead": STOCK_BANNER_LEAD,
        "tail": tail,
        "pieces": [STOCK_BANNER_LEAD, tail],
        "word_wrap": STOCK_BANNER_WORD_WRAP,
        "style_sheet": STOCK_BANNER_STYLE,
        "marks": {
            "strong_open": STRONG_OPEN,
            "strong_close": STRONG_CLOSE,
            "strong_weight": STRONG_WEIGHT,
        },
        "tint": BANNER_TINT,
        "rgb": list(BANNER_TINT_RGB),
        "alpha": {
            "scale": ALPHA_SCALE,
            "reciprocal": ALPHA_RECIPROCAL,
            "fill": BANNER_FILL_ALPHA,
            "edge": BANNER_EDGE_ALPHA,
        },
        "colour_marks": {
            "open": COLOUR_OPEN,
            "join": COLOUR_JOIN,
            "close": COLOUR_CLOSE,
        },
        "border_width_px": BANNER_BORDER_WIDTH_PX,
        "border_kind": BANNER_BORDER_KIND,
        "padding_px": BANNER_PADDING_PX,
        "radius_px": BANNER_RADIUS_PX,
    }


def feedback_style(level: Any) -> str:
    """The one colour rule the feedback line carries for `level`."""
    return FEEDBACK_STYLE_FORMAT.format(
        color=FEEDBACK_COLORS.get(level, FEEDBACK_FALLBACK_COLOR)
    )


#: Every control name a TA Weights page holds a weight slider under.
TA_SLIDER_NAMES = frozenset(
    ta_slider_name(name, weight_set)
    for weight_set in EDITED_WEIGHT_SETS
    for name, _weight in TA_INDICATOR_WEIGHTS
)

#: The payload key naming each section's sets: heading, read-only words, slider names.
TA_SETS = "ta_sets"


def ta_rows(values: Optional[dict] = None, weight_set: str = LIVE_WEIGHTS) -> tuple:
    """Every indicator weight row of ``weight_set``: label, position, figure and control name.

    ``values`` is a control-name-to-value mapping; a row whose slider it
    carries draws at that position, and every other row at its default.
    """
    rows = []
    for name, weight in TA_INDICATOR_WEIGHTS:
        held = (values or {}).get(ta_slider_name(name, weight_set))
        position = ta_slider_value(weight) if held is None else int(held)
        rows.append(
            (
                ta_label(name),
                position,
                slider_label_text(position),
                ta_slider_name(name, weight_set),
            )
        )
    return tuple(rows)


def weight_rows(values: Optional[dict] = None) -> list:
    """``ta_rows`` of every ``EDITED_WEIGHT_SETS`` set, each row a list."""
    return [
        list(one)
        for weight_set in EDITED_WEIGHT_SETS
        for one in ta_rows(values, weight_set)
    ]


def weight_sets_payload() -> dict:
    """Each section's ``SECTION_WEIGHT_SETS``: heading, read-only words, and slider names in painted order."""
    return {
        section: [
            [
                WEIGHT_SET_TITLES.get(weight_set, EMPTY_TEXT),
                READ_ONLY_WEIGHT_NOTES.get(weight_set, EMPTY_TEXT),
                (
                    []
                    if weight_set in READ_ONLY_WEIGHT_NOTES
                    else [
                        ta_slider_name(name, weight_set)
                        for name, _weight in TA_INDICATOR_WEIGHTS
                    ]
                ),
            ]
            for weight_set in sets
        ]
        for section, sets in SECTION_WEIGHT_SETS.items()
    }


def fitted_width(width: Any, needed: Any, room: Any) -> int:
    """``needed`` pixels rounded up, never below ``width`` nor above ``room``."""
    return int(min(max(int(width), math.ceil(float(needed))), int(room)))


def slider_label_text(position: Any) -> str:
    """The figure printed beside a slider at `position`."""
    return TA_VALUE_FORMAT.format(weight=position / TA_SLIDER_SCALE)


def volume_label_text(position: Any) -> str:
    """The figure printed beside the volume slider."""
    return VOLUME_LABEL_FORMAT.format(value=position)


def index_of_data(items: Any, wanted: Any) -> int:
    """Where `wanted` sits among the items' data values, -1 when absent."""
    for at, pair in enumerate(items):
        if pair[1] == wanted:
            return at
    return NO_MATCH_INDEX


def index_of_text(texts: Any, wanted: Any) -> int:
    """Where `wanted` sits among the items' printed texts, -1 when absent."""
    for at, text in enumerate(texts):
        if text == wanted:
            return at
    return NO_MATCH_INDEX


INT32_MIN = -(2**31)
INT32_MAX = 2**31 - 1
INT64_MIN = -(2**63)
INT64_MAX = 2**63 - 1
FLOAT_LIMIT = 2**1024
DEFAULT_DECIMALS = 2

REFUSED_TYPE = "this control takes a number, not {found}"
REFUSED_SIZE = "{found} is outside the range this control can hold"
REFUSED_TEXT = "this control takes text, not {found}"
REFUSED_FLAG = "this control takes a true or false value, not {found}"
REFUSED_SPAN = "{found} is outside the span this control holds, {low} to {high}"
REFUSED_ITEM = "this list holds no row for {found}"

#: Suffix on the `texts` and `styles` key carrying one refused control's mark,
#: so the page draws the dash beside the control it belongs to.
REFUSED_MARK_SUFFIX = ".refused"

#: What `refused` records for a control whose reading could not be taken. A
#: reading equal to nothing never matches a control's own value, so `save`
#: treats such a row as touched and writes it.
REFUSED_NO_READING = object()

#: What a control reader raises when it cannot answer. `_reading` catches
#: exactly these, and `settings_dialog.py` names the same set.
READER_FAULTS = (LookupError, TypeError, ValueError, ArithmeticError, AttributeError)

#: What a numeric control draws in place of a stored figure `as_box_figure`
#: refuses. The dash the indicator panel's absent cells draw, so one
#: unreadable figure says so the one way the platform has always said it.
REFUSED_FIGURE_TEXT: str = ABSENT_CELL_TEXT

#: The colour a refused control draws its dash in.
REFUSED_FIGURE_COLOR: str = ds.TEXT_MUTED

REFUSED_TOOLTIP = (
    "The stored value is not a usable figure, so {dash} shows. Set one; Save keeps "
    "the old value until then."
)


def refused_tooltip() -> str:
    """The sentence a refused control shows in place of its own description."""
    return REFUSED_TOOLTIP.format(dash=REFUSED_FIGURE_TEXT)


#: What a drop-down shows when its list holds no row for the stored value.
#: `REFUSED_TOOLTIP` names a figure, which a list of words is not.
REFUSED_ITEM_TOOLTIP = (
    "The stored choice is not in this list. Pick one; until then Save keeps the "
    "old value."
)


def refused_item_tooltip() -> str:
    """The sentence a refused drop-down shows in place of its own description."""
    return REFUSED_ITEM_TOOLTIP


def _named(value: Any) -> str:
    return type(value).__name__


def seed_whole(raw: Any, low: int, high: int) -> int:
    """The figure a whole-number control shows once it is given `raw`.

    `as_box_figure` is the admission: a stored flag, a text number, a
    not-a-number, an endless number, an integer too large for a float and a
    finite figure outside `low`..`high` each raise for the load step to catch.
    """
    from ...trading.container.config import as_box_figure

    if type(raw) is not int and type(raw) is not float:
        raise TypeError(REFUSED_TYPE.format(found=_named(raw)))
    read = as_box_figure(raw, float(low), float(high))
    if read is None:
        raise OverflowError(REFUSED_SPAN.format(found=raw, low=low, high=high))
    number = int(read)
    if not INT32_MIN <= number <= INT32_MAX:
        raise OverflowError(REFUSED_SIZE.format(found=number))
    return number


def seed_decimal(raw: Any, low: float, high: float, decimals: int) -> float:
    """The figure a decimal control shows once it is given `raw`.

    `as_box_figure` is the admission `seed_whole` reads, and what it admits is
    cut to `decimals`.
    """
    from ...trading.container.config import as_box_figure

    if type(raw) is not int and type(raw) is not float:
        raise TypeError(REFUSED_TYPE.format(found=_named(raw)))
    if type(raw) is int and not -FLOAT_LIMIT < raw < FLOAT_LIMIT:
        raise OverflowError(REFUSED_SIZE.format(found=_named(raw)))
    read = as_box_figure(raw, low, high)
    if read is None:
        raise OverflowError(REFUSED_SPAN.format(found=raw, low=low, high=high))
    return float(round(read, decimals))


def seed_flag(raw: Any) -> bool:
    """Whether a tick box is ticked once it is given `raw`."""
    if type(raw) is bool:
        return raw
    if type(raw) is int:
        if not INT32_MIN <= raw <= INT32_MAX:
            raise OverflowError(REFUSED_SIZE.format(found=_named(raw)))
        return bool(raw)
    raise TypeError(REFUSED_FLAG.format(found=_named(raw)))


def seed_text(raw: Any) -> str:
    """The text a text field shows once it is given `raw`."""
    if raw is None:
        return EMPTY_TEXT
    if type(raw) is str:
        return raw
    raise TypeError(REFUSED_TEXT.format(found=_named(raw)))


def seed_index(raw: Any, count: int) -> int:
    """Which item a list control shows once it is given `raw`.

    Text is refused. A figure outside the platform's whole-number range
    is refused. A figure outside the list shows no item at all.
    """
    if type(raw) is bool:
        at = int(raw)
    elif type(raw) is float:
        if not math.isfinite(raw):
            raise OverflowError(REFUSED_SIZE.format(found=raw))
        at = int(raw)
    elif type(raw) is int:
        at = raw
    else:
        raise TypeError(REFUSED_TYPE.format(found=_named(raw)))
    if not INT32_MIN <= at <= INT32_MAX:
        raise OverflowError(REFUSED_SIZE.format(found=at))
    return at if FIRST_INDEX <= at < count else NO_MATCH_INDEX


def data_index(items: Any, wanted: Any) -> int:
    """Where `wanted` sits among the items' data values, as the list finds it.

    A whole number too large for the platform's data slot is refused
    rather than reported absent.
    """
    if type(wanted) is int and not INT64_MIN <= wanted <= INT64_MAX:
        raise OverflowError(REFUSED_SIZE.format(found=_named(wanted)))
    return index_of_data(items, wanted)


def text_index(texts: Any, wanted: Any) -> int:
    """Where `wanted` sits among the items' printed texts, as the list finds it."""
    if wanted is None:
        return NO_MATCH_INDEX
    if type(wanted) is not str:
        raise TypeError(REFUSED_TEXT.format(found=_named(wanted)))
    return index_of_text(texts, wanted)


def signal_for(spec: dict) -> Optional[str]:
    """The signal one control emits when the operator moves it."""
    if "signal" in spec:
        return spec["signal"]
    return SIGNAL_FOR_KIND.get(spec["kind"])


def spec_for(name: str) -> dict:
    """The one control spec carrying `name`."""
    for spec in CONTROL_SPECS:
        if spec["name"] == name:
            return spec
    raise KeyError(name)


def specs_on(tab: str) -> tuple:
    """Every control spec belonging to one tab, in painted order."""
    return tuple(spec for spec in CONTROL_SPECS if spec["tab"] == tab)


def group_titles(tab: str, sector: Any) -> tuple:
    """Every boxed group title on one tab, in painted order."""
    found = []
    for owner, title in GROUPS:
        if owner != tab:
            continue
        if owner == EXCHANGE_TAB and title == CRYPTO_ADD_GROUP:
            found.append(add_group_title(sector))
        else:
            found.append(title)
    return tuple(found)


def actions() -> dict:
    """Every signal the dialog connects, and what each one runs.

    One entry is one connection a built dialog holds. The volume slider
    carries two, and each indicator weight carries its own. Built from
    ``connect_order`` so the bag cannot name a signal the list omits.
    """
    return dict(connect_order())


def connection_counts() -> dict:
    """How many connections a built dialog holds."""
    return {"run_time": len(actions())}


def read_mapping(value: Any, key: str, default: Any) -> Any:
    """One value out of a stored group, refusing as the dialog refuses.

    The shipped dialog calls ``.get`` on whatever the store returned for
    the group, so a group stored as anything but a mapping raises
    ``AttributeError`` there and here alike.
    """
    return value.get(key, default)


class SettingsSource:
    """The settings store the dialog reads and writes, from a mapping.

    Holds its values in memory. ``set`` records every write and raises
    ``KeyError`` for a name in ``refuses``, which is what the shipped
    store does for a setting it does not carry.
    """

    def __init__(
        self,
        values: Optional[dict] = None,
        exchanges: Any = None,
        refuses: Any = (),
    ) -> None:
        self.values = dict(values or {})
        self.exchanges = list(exchanges) if exchanges is not None else []
        self.refuses = tuple(refuses)
        self.written: list = []
        self.removed: list = []
        self.declared = AppSettings()

    def get(self, key: str, default: Any = None) -> Any:
        """One stored value, a key `values` does not hold answering the field
        `declared` carries, as `SettingsManager.get` answers it."""
        if key in self.values:
            return self.values[key]
        return getattr(self.declared, key, default)

    def set(self, key: str, value: Any) -> None:
        if key in self.refuses:
            raise KeyError(f"Unknown setting: {key}")
        self.values[key] = value
        self.written.append([key, value])

    def list_exchanges(self) -> list:
        return list(self.exchanges)

    def get_exchange(self, exchange_id: Any) -> Optional[dict]:
        for one in self.exchanges:
            if isinstance(one, dict) and one.get(EXCHANGE_ID_KEY) == exchange_id:
                return dict(one)
        return None

    def add_exchange(self, config: ExchangeConfig) -> None:
        """Store ``config`` under its id, keeping a token it leaves empty.

        ``SettingsManager.add_exchange`` takes the same declared record and
        merges the same way.
        """
        entry = asdict(config)
        for at, one in enumerate(self.exchanges):
            if not isinstance(one, dict):
                continue
            if one.get(EXCHANGE_ID_KEY) != entry.get(EXCHANGE_ID_KEY):
                continue
            for name in CREDENTIAL_FIELDS:
                if not entry.get(name):
                    entry[name] = one.get(name, "")
            self.exchanges[at] = entry
            return
        self.exchanges.append(entry)

    def remove_exchange(self, exchange_id: Any) -> None:
        self.removed.append(exchange_id)
        self.exchanges = [
            one
            for one in self.exchanges
            if not isinstance(one, dict) or one.get(EXCHANGE_ID_KEY) != exchange_id
        ]


class StatusLogSink:
    """The status line, keeping every message it was handed."""

    def __init__(self) -> None:
        self.lines: list = []

    def log(self, message: Any, level: Any = INFO_LEVEL) -> None:
        self.lines.append([message, level])


class ValidationResult:
    """One answer from the credential checker."""

    def __init__(self, success: Any, message: Any, details: Any = None) -> None:
        self.success = success
        self.message = message
        self.details = details


class ValidatorSource:
    """The credential checker, answering from a value or an exception."""

    def __init__(
        self, result: Any = None, raises: Optional[BaseException] = None
    ) -> None:
        self.result = result
        self.raises = raises
        self.asked: list = []

    def validate(self, exchange_id: Any, key: Any, secret: Any, phrase: Any) -> Any:
        self.asked.append([exchange_id, key, secret, phrase])
        if self.raises is not None:
            raise self.raises
        return self.result


class SoundEngineSink:
    """The sound engine, keeping the configs it was given and what it played."""

    def __init__(self, raises: Optional[BaseException] = None) -> None:
        self.raises = raises
        self.configs: list = []
        self.played: list = []
        self._available = True
        self._cache: dict = {"stale": 1}

    def update_config(self, config: Any) -> None:
        """Take ``config`` and drop the clips, as ``SoundEngine`` does."""
        if self.raises is not None:
            raise self.raises
        self.configs.append(config)
        self._available = False
        self._cache = {}

    def play(self, name: Any) -> None:
        self.played.append(name)


class SettingsDialogModel:
    """The Settings dialog's state, filled by ``build``.

    ``values`` carries one entry per named control. ``rows`` carries the
    painted order of every labelled row. ``calls`` records every step the
    dialog ran, in order, so a run that refused part way still reports
    what it reached.
    """

    def __init__(
        self,
        settings: Any = None,
        status_log: Any = None,
        wing: Any = DEFAULT_WING,
        validator: Any = None,
        sound: Any = None,
        encryptor: Any = None,
        fleet: object = None,
    ) -> None:
        self.settings = settings
        self.status_log = status_log
        self.wing = wing_or_default(wing)
        # OVERTAKEN, the sentence below reading "Only the Exchange Status panel
        # reads it": the Configured-exchanges filter in `_load_current` reads it
        # too, so a venue is listed under the sectors it serves.
        #: The sector the dialog was opened from, before `wing_or_default`
        #: collapses it onto one of two wings. Only the Exchange Status
        #: panel reads it.
        self.asset_class = acs.normalise(wing)
        self.venue_states: dict = {}
        #: The Exchange Status row a press bound the Add form to, the dialog's
        #: only venue choice. ``NO_VENUE_ROW`` while no button is pressed.
        self.venue_row: int = NO_VENUE_ROW
        self.validator = validator
        self.sound = sound
        self.encryptor = encryptor
        #: The ``BotManager`` ``remove_refusal`` reads before ``remove_exchange``.
        self.fleet = fleet
        self.window_title = title_for(self.wing)
        self.minimum_size = MINIMUM_SIZE
        self.last_validation: Any = None
        self.values: dict = {}
        self.texts: dict = {}
        self.styles: dict = {}
        #: One entry per stored key whose control refused the stored value,
        #: carrying what that control holds once the refusal was drawn. `save`
        #: writes a named key only once its control no longer holds that
        #: figure, so Save never stores a figure the operator never set.
        self.refused: dict = {}
        self.enabled: dict = {}
        self.visible: dict = {}
        self.tooltips: dict = {}
        #: Whether each ``CHECKABLE_PRESS_NAMES`` press is pressed in.
        self.checked: dict = {}
        #: The placeholder a row shows in place of its spec's own.
        self.placeholders: dict = {}
        self.rows: list = []
        self.listed_exchanges: list = []
        self.calls: list = []
        self.processed_events: list = []
        self.accepted = False
        self.rejected = False
        self.emitted: list = []
        self.prints: list = []
        self.message_boxes: list = []

    def _record(self, name: str, *carried: Any) -> None:
        self.calls.append([name, *carried])

    def build(self) -> None:
        """Lay out every tab, then seed every control from the store."""
        self._record("build", self.wing)
        stored = self.settings.list_exchanges() if self.settings else []
        self.venue_states = dialog_venue_states(self.venue_states, stored)
        self._setup()
        self._load_current()

    def _setup(self) -> None:
        for spec in CONTROL_SPECS:
            name = spec["name"]
            self.enabled[name] = True
            self.visible[name] = spec.get("visible", True)
            if "tooltip" in spec:
                self.tooltips[name] = spec["tooltip"]
            self.values[name] = self._seed(spec)
            if spec["label"]:
                self.rows.append([spec["tab"], spec["group"], spec["label"], name])
        self.tooltips.update(BUTTON_TOOLTIPS)
        for button in BUTTON_NAMES_BY_TEXT.values():
            self.enabled[button] = True
        for button in CHECKABLE_PRESS_NAMES:
            self.checked[button] = False
        self.values[TA_ROWS] = weight_rows(self.values)
        self.texts["vol_label"] = volume_label_text(spec_for("sound_volume")["value"])
        self.texts["api_feedback"] = ""
        self.styles["api_feedback"] = ""
        for tab, group, label, name, text, style in TEXT_ROWS:
            self.texts[name] = text
            self.styles[name] = style
            self.rows.append([tab, group, label, name])
        self.texts["list_label"] = exchange_status_label()
        self.values["exchange_list"] = list(
            exchange_status_lines(self.asset_class, self.venue_states)
        )
        self.texts["add_group"] = add_group_title(self.asset_class)
        self.texts["banner"] = stock_banner_text() if self.wing == STOCK_WING else ""
        self.styles["banner"] = STOCK_BANNER_STYLE if self.wing == STOCK_WING else ""
        self.on_exchange_changed()

    def _seed(self, spec: dict) -> Any:
        kind = spec["kind"]
        if kind == CHECK:
            return spec["checked"]
        if kind in (SPIN, SLIDER):
            return seed_whole(spec.get("value", spec["range"][0]), *spec["range"])
        if kind == DOUBLE_SPIN:
            return self._decimal(spec, spec.get("value", spec["range"][0]))
        if kind == COMBO_DATA:
            if "current_data" in spec:
                return index_of_data(spec["items"], spec["current_data"])
            return FIRST_INDEX
        if kind == COMBO_TEXT:
            if "current_text" in spec:
                return index_of_text(spec["items"], spec["current_text"])
            return FIRST_INDEX
        if kind == LIST:
            return []
        return EMPTY_TEXT

    def _decimal(self, spec: dict, raw: Any) -> float:
        low, high = spec["range"]
        return seed_decimal(raw, low, high, spec.get("decimals", DEFAULT_DECIMALS))

    def _seed_control(self, name: str, raw: Any) -> Any:
        """One stored value put into one control, refusing as it refuses."""
        spec = spec_for(name)
        kind = spec["kind"]
        if kind in (LINE, TEXT_AREA):
            return seed_text(raw)
        if kind == CHECK:
            return seed_flag(raw)
        if kind in (SPIN, SLIDER):
            return seed_whole(raw, *spec["range"])
        if kind == DOUBLE_SPIN:
            return self._decimal(spec, raw)
        if kind in (COMBO_TEXT, COMBO_DATA):
            return seed_index(raw, len(self._items_for(spec)))
        raise KeyError(name)

    def _items_for(self, spec: dict) -> Any:
        return spec["items"]

    def _show_stored(self, name: str, raw: Any) -> None:
        """One stored value put into one control, as that control admits it.

        A drop-down holds a row number, so a value its list does not offer
        raises `LookupError` the way the shipped drop-down raises it.
        """
        spec = spec_for(name)
        kind = spec["kind"]
        if kind == COMBO_TEXT:
            found = text_index(self._items_for(spec), raw)
        elif kind == COMBO_DATA:
            found = data_index(self._items_for(spec), raw)
        else:
            self.values[name] = self._seed_control(name, raw)
            return
        if found < FIRST_INDEX:
            raise LookupError(REFUSED_ITEM.format(found=raw))
        self.values[name] = found

    def _load_stored(self, key: str, show: Any, raw: Any, read: Any = None) -> None:
        """Puts one stored value into its control, recording a value it refuses.

        A refused value names `key` under `refused` carrying the reading `read`
        gives once the mark is drawn, which is how `save` tells an untouched
        control from one the operator moved.
        """
        try:
            show(raw)
            self.refused.pop(key, None)
        except Exception as exc:  # noqa: BLE001
            self._record("load_refused", key, str(exc))
            name = show.args[0] if getattr(show, "args", None) else None
            if name:
                self._mark_refused(key, str(name))
            self.refused[key] = self._reading(read)

    @staticmethod
    def _reading(read: Any) -> Any:
        """What `read` answers now, or `REFUSED_NO_READING` when it answers nothing."""
        if read is None:
            return REFUSED_NO_READING
        try:
            return read()
        except READER_FAULTS:
            return REFUSED_NO_READING

    def _mark_refused(self, key: str, name: str) -> None:
        """Draw the platform's dash on the control named `name`.

        A numeric control is moved to the bottom of its own span, which is
        where the Qt box prints its dash, so the page and the box draw the one
        mark for the one refusal.
        """
        spec = spec_for(name)
        if spec["kind"] in (SPIN, SLIDER, DOUBLE_SPIN):
            self.values[name] = spec["range"][0]
        self.texts[name + REFUSED_MARK_SUFFIX] = REFUSED_FIGURE_TEXT
        self.styles[name + REFUSED_MARK_SUFFIX] = REFUSED_FIGURE_COLOR
        said = (
            refused_item_tooltip
            if spec["kind"] in (COMBO_TEXT, COMBO_DATA)
            else refused_tooltip
        )
        self.tooltips[name] = said()

    def _untouched_since_refusal(self, key: str, read: Any) -> bool:
        """Whether `key`'s control still holds what the refusal left in it.

        True keeps `save` off that row, so the stored value the control could
        not read stays as it is.
        """
        if key not in self.refused:
            return False
        left = self.refused[key]
        if left is REFUSED_NO_READING:
            return False
        return bool(self._reading(read) == left)

    def _ai_rows(self) -> tuple:
        """Every ``ai_monitor`` key, from the one list naming its controls."""
        return tuple(
            (
                key,
                partial(self._pair_value, name),
                partial(self._show_stored, name),
                fallback,
            )
            for key, fallback, name in AI_LOAD_KEYS
        )

    def _ta_weight_read(self, name: str) -> float:
        """The weight the slider named ``name`` is showing."""
        return self.values[name] / TA_SLIDER_SCALE

    def _ta_weight_show(self, name: str, value: Any) -> None:
        """Put the stored weight ``value`` on the slider named ``name``."""
        self.admit(name, int(round(float(value) * TA_SLIDER_SCALE)))

    def _ta_weight_rows(self) -> tuple:
        """Every ``ta_indicator_weights`` key, one per indicator weight slider."""
        return tuple(
            (
                name,
                partial(self._ta_weight_read, ta_slider_name(name)),
                partial(self._ta_weight_show, ta_slider_name(name)),
                weight,
            )
            for name, weight in TA_INDICATOR_WEIGHTS
        )

    def _volume_read(self) -> float:
        """The fraction the engine holds for the percent the slider is showing."""
        return self.values[VOLUME_NAME] / VOLUME_SCALE

    def _volume_show(self, value: Any) -> None:
        """Put the stored fraction on the slider as whole percent."""
        self.admit(VOLUME_NAME, int(round(float(value) * VOLUME_SCALE)))

    def _sound_rows(self) -> tuple:
        """Every ``sound`` key, from the one list naming its controls.

        The slider shows whole percent and ``SoundConfig.volume`` holds a
        fraction, so the volume row divides out and multiplies back.
        """
        switches = tuple(
            (
                key,
                partial(self._pair_value, name),
                partial(self._show_stored, name),
                spec_for(name)["checked"],
            )
            for key, name in SOUND_CONFIG_FIELDS
        )
        return switches + (
            (
                VOLUME_FIELD,
                self._volume_read,
                self._volume_show,
                spec_for(VOLUME_NAME)["value"] / VOLUME_SCALE,
            ),
        )

    def _sms_rows(self) -> tuple:
        """Every ``message_channels`` key, from the one list naming its controls."""
        return tuple(
            (
                key,
                partial(self._pair_value, name),
                partial(self._show_stored, name),
                getattr(SMS_BUILT, key),
            )
            for key, name in SMS_CONFIG_FIELDS
        )

    def _stored_groups(self) -> tuple:
        """Every group the dialog persists as one key, with the rows inside it."""
        return (
            (AI_GROUP_KEY, self._ai_rows()),
            (TA_WEIGHT_GROUP_KEY, self._ta_weight_rows()),
            (SOUND_GROUP_KEY, self._sound_rows()),
            (MESSAGE_CHANNELS_GROUP_KEY, self._sms_rows()),
        )

    def _load_current(self) -> None:
        if not self.settings:
            self._record("load_skipped")
            return
        self._record("load_current")
        for key, fallback, name in SETTING_LOAD_KEYS:
            self._load_stored(
                key,
                partial(self._show_stored, name),
                self.settings.get(key, fallback),
                partial(self._pair_value, name),
            )

        for group, rows in self._stored_groups():
            stored = self.settings.get(group, {})
            for key, read, show, fallback in rows:
                self._load_stored(
                    group + "." + key,
                    show,
                    read_mapping(stored, key, fallback),
                    read,
                )

        # OVERTAKEN, quoted whole:
        #   "is_equity = eid in EQUITY_EXCHANGE_IDS"
        # True today: one venue id can serve both wings, so membership of the
        # equity set no longer tells the two apart. asset_class_surface.serves
        # answers whether the venue serves the wing's own sector.
        # OVERTAKEN, the sentence above reading "the wing's own sector": four of
        # the six sectors collapse onto the crypto wing, so the wing names the
        # wrong sector for them. `asset_class` is the sector itself.
        for entry in self.settings.list_exchanges():
            eid = (entry.get(EXCHANGE_ID_KEY, "") or "").lower()
            if not serves_wing(eid, self.asset_class):
                continue
            self.listed_exchanges.append(
                CONFIGURED_ITEM_FORMAT.format(
                    name=entry.get(DISPLAY_NAME_KEY, ""),
                    eid=entry.get(EXCHANGE_ID_KEY, ""),
                )
            )
        self.values["exchange_list"] = list(self.listed_exchanges)
        if self.sound:
            self.push_sound_config()

    def current_exchange_id(self) -> Any:
        """The id of the venue ``venue_row`` names, None while it names none.

        ``venue_row`` is the Exchange Status array's own selected row, so the
        array is the only control naming a venue.
        """
        return row_venue_id(self.asset_class, self.venue_row) or None

    def bind_venue_row(self, at: Any) -> None:
        """Bind the Add form to the venue the array's row ``at`` names.

        A row naming no venue leaves ``venue_row`` where it was, and
        ``venue_form_bound`` writes the sentence
        ``SettingsDialog._open_credentials_for_row`` writes.
        """
        self._record("bind_venue_row", at)
        if not row_venue_id(self.asset_class, at):
            return
        self.venue_row = int(at)
        self.on_exchange_changed()
        self.set_feedback(
            venue_form_bound(self.current_exchange_id(), self.asset_class), INFO_LEVEL
        )

    def on_exchange_changed(self) -> None:
        """Tick the passphrase box for an exchange that needs one and draw the
        verification-code row for a venue that asks for one.

        ``show_passphrase`` draws ``new_passphrase`` for that venue alone, and
        the row set, the two presses and the Add button's words all read one
        ``credential_form`` answer, the one the Qt dialog reads.
        """
        eid = self.current_exchange_id()
        form = credential_form(eid, self.asset_class)
        self.texts["chosen_venue"] = chosen_venue_text(self.asset_class, self.venue_row)
        self.values["pp_check"] = eid in passphrase_exchange_ids()
        self.texts["api_feedback"] = ""
        self._record("on_exchange_changed", eid)
        typed = bool(form["key_rows"])
        self.show_key_rows(typed)
        self.show_passphrase(typed and self.values["pp_check"])
        self.show_verification_code(typed and form["code_row"])
        self.texts["add_btn"] = str(form["add_text"])
        self.enabled["add_btn"] = bool(form["add_enabled"])
        self.enabled["test_btn"] = bool(form["test_enabled"])
        self.tooltips["test_btn"] = str(form["test_tip"])
        self.tooltips["add_btn"] = str(form["add_tip"])
        for row, side in (("new_api_key", "key"), ("new_api_secret", "secret")):
            self.placeholders[row] = str(form[f"{side}_placeholder"])
            self.tooltips[row] = str(form[f"{side}_tip"])

    def show_key_rows(self, on: Any) -> None:
        """Show or hide the API Key, API Secret and passphrase-box rows.

        ``credential_form``'s ``key_rows`` is the reading, the one
        ``SettingsDialog._sync_credential_kind`` draws the Qt rows from.
        """
        for name in ("new_api_key", "new_api_secret", "pp_check"):
            self.visible[name] = bool(on)
        self._record("show_key_rows", bool(on))

    def show_passphrase(self, on: Any) -> None:
        """Show or hide the passphrase field."""
        self.visible["new_passphrase"] = on
        self._record("show_passphrase", on)

    def show_verification_code(self, on: Any) -> None:
        """Show or hide the verification-code field."""
        self.visible["new_verification_code"] = bool(on)
        self._record("show_verification_code", bool(on))

    def set_feedback(self, message: Any, level: Any = INFO_LEVEL) -> None:
        """Print one line under the Add-exchange form, coloured by level."""
        self.texts["api_feedback"] = message
        self.styles["api_feedback"] = feedback_style(level)
        self._record("set_feedback", level)

    def _typed_credentials(self) -> tuple:
        key = self.values["new_api_key"].strip()
        secret = self.values["new_api_secret"].strip()
        if looks_like_pem(secret):
            secret = unescape_pem_newlines(secret)
        phrase = (
            self.values["new_passphrase"].strip() if self.values["pp_check"] else ""
        )
        return key, secret, phrase

    def typed_verification_code(self) -> str:
        """The verification-code row, and "" while that row is not drawn.

        A venue whose form carries no such row answers "" whatever the row
        holds, so a value left behind by another venue cannot be sent.
        """
        if not self.visible.get("new_verification_code"):
            return ""
        return str(self.values.get("new_verification_code", "") or "").strip()

    def _process_events(self) -> None:
        self.processed_events.append(PROCESS_EVENTS_REASON)

    def test_api_connection(self) -> Any:
        """Check the typed credentials and report on the feedback line."""
        self._record("test_api_connection")
        eid = self.current_exchange_id()
        if not eid:
            self.set_feedback(NO_VENUE_FEEDBACK, ERROR_LEVEL)
            return None
        key, secret, phrase = self._typed_credentials()

        if not key or not secret:
            self.set_feedback(missing_credentials_feedback(eid), ERROR_LEVEL)
            return None

        self.set_feedback(
            TESTING_FEEDBACK_FORMAT.format(name=eid.capitalize()), INFO_LEVEL
        )
        self.enabled["test_btn"] = False
        self.enabled["add_btn"] = False
        self._process_events()

        try:
            result = self.validator.validate(eid, key, secret, phrase)
            if result.success:
                message = result.message
                if result.details:
                    message += BALANCES_FEEDBACK_FORMAT.format(details=result.details)
                self.set_feedback(message, SUCCESS_LEVEL)
                if self.status_log:
                    self.status_log.log(result.message, SUCCESS_LEVEL)
                    if result.details:
                        self.status_log.log(
                            BALANCES_LOG_FORMAT.format(details=result.details),
                            INFO_LEVEL,
                        )
                self.last_validation = result
                return result
            message = result.message
            if result.details:
                message += DETAILS_FEEDBACK_FORMAT.format(details=result.details)
            self.set_feedback(message, ERROR_LEVEL)
            if self.status_log:
                self.status_log.log(
                    API_FAILED_LOG_FORMAT.format(eid=eid, message=result.message),
                    ERROR_LEVEL,
                )
            self.last_validation = None
            return None
        except Exception as exc:
            self.set_feedback(
                TEST_FAILED_FEEDBACK_FORMAT.format(error=exc), ERROR_LEVEL
            )
            self.last_validation = None
            return None
        finally:
            self.enabled["test_btn"] = True
            self.enabled["add_btn"] = True

    def _master_phrase(self) -> str:
        return vault_phrase(self.settings.get("username", ""))

    def add_exchange(self) -> None:
        """Check the credentials, store the exchange and close the dialog."""
        self._record("add_exchange")
        self.enabled["add_btn"] = False
        self.enabled["test_btn"] = False
        self._process_events()

        try:
            eid = self.current_exchange_id()
            if not eid:
                self.set_feedback(NO_VENUE_FEEDBACK, ERROR_LEVEL)
                return
            key, secret, phrase = self._typed_credentials()

            if key and secret:
                result = self.test_api_connection()
                if result is None or not result.success:
                    return

            config = ExchangeConfig(exchange_id=eid, display_name=eid.capitalize())

            if key and secret:
                master = self._master_phrase()
                for field, typed in (
                    (KEY_FIELD, key),
                    (SIGNING_FIELD, secret),
                    (PHRASE_FIELD, phrase),
                ):
                    if typed:
                        setattr(config, field, self.encryptor(typed, master))

            tab_is_new = self.settings.get_exchange(eid) is None
            self.settings.add_exchange(config)
            if listed_exchange_position(self.listed_exchanges, eid) == NO_MATCH_INDEX:
                self.listed_exchanges.append(
                    EXCHANGE_ITEM_FORMAT.format(name=eid.capitalize(), eid=eid)
                )
            self.values["exchange_list"] = list(self.listed_exchanges)
            for name in TYPED_CREDENTIAL_CONTROLS:
                self.values[name] = EMPTY_TEXT

            how = stored_credential_phrase(self.settings.get_exchange(eid))
            self.set_feedback(
                ADDED_FEEDBACK_FORMAT.format(name=eid.capitalize(), how=how),
                SUCCESS_LEVEL,
            )
            if self.status_log:
                self.status_log.log(
                    ADDED_LOG_FORMAT.format(name=eid.capitalize(), how=how),
                    SUCCESS_LEVEL,
                )
            self.message_boxes.append(
                [
                    INFORMATION_ICON,
                    ADDED_BOX_TITLE,
                    added_box_text(eid.capitalize(), how, tab_is_new),
                ]
            )
            self.accepted = ADD_CLOSES_WINDOW
        finally:
            self.enabled["add_btn"] = True
            self.enabled["test_btn"] = True

    def remove_exchange(self, selected: Any = None) -> None:
        """Remove the selected exchange unless ``remove_refusal`` refuses it."""
        self._record("remove_exchange", selected)
        if selected is None:
            self.set_feedback(NO_SELECTION_FEEDBACK, WARNING_LEVEL)
            return
        eid = selected.split("(")[-1].rstrip(")")
        refusal = remove_refusal(eid, self.fleet)
        if refusal:
            self.set_feedback(refusal, WARNING_LEVEL)
            if self.status_log:
                self.status_log.log(refusal, WARNING_LEVEL)
            return
        self.settings.remove_exchange(eid)
        if self.venue_states.get(eid) == VENUE_STATE_NOT_OFFERED:
            self.venue_states.pop(eid)
        if selected in self.listed_exchanges:
            self.listed_exchanges.remove(selected)
        self.values["exchange_list"] = list(self.listed_exchanges)
        self.venue_row = NO_VENUE_ROW
        self.on_exchange_changed()
        self.set_feedback(removed_feedback_text(eid.capitalize()), INFO_LEVEL)
        if self.status_log:
            self.status_log.log(REMOVED_LOG_FORMAT.format(eid=eid), WARNING_LEVEL)

    def update_volume_label(self, position: Any) -> None:
        """Print the volume figure beside the slider."""
        self.texts["vol_label"] = volume_label_text(position)
        self._record("update_volume_label", position)

    def update_weight_label(self) -> None:
        """Redraw every set's weight rows so each prints its slider's figure."""
        self.values[TA_ROWS] = weight_rows(self.values)
        self._record("update_weight_label")

    def sfx_volume_changed(self, position: Any) -> None:
        """Hand the sound engine a fresh config.

        ``update_config`` drops the engine's own cache, because volume is
        baked into each sample when it is made.
        """
        self._record("sfx_volume_changed", position)
        try:
            config = {field: self.values[name] for field, name in SOUND_CONFIG_FIELDS}
            config["volume"] = position / VOLUME_SCALE
            self.sound.update_config(config)
        except Exception as exc:
            self._record("sfx_volume_failed", type(exc).__name__)

    def push_sound_config(self) -> None:
        """Hand the engine every switch at the volume the slider is showing.

        Wired to each sound box, so one box ticked on its own reaches the
        engine without the slider moving.
        """
        self._record("push_sound_config")
        self.sfx_volume_changed(self.values[VOLUME_NAME])

    def fill_gateway_email(self) -> None:
        """Build the Gateway Email row from the carrier and the typed number.

        A number the carrier's gateway cannot address, and the manual choice,
        both leave the row as the operator left it.
        """
        self._record("fill_gateway_email")
        carrier = CARRIER_NAMES[self.values["sms_carrier"]]
        built = gateway_address(carrier, self.values["sms_phone"])
        if built:
            self.admit("sms_gateway", built)

    def test_sound(self, name: Any) -> None:
        """Apply the current volume, then play one sound."""
        self._record("test_sound", name)
        self.sfx_volume_changed(self.values[VOLUME_NAME])
        self.sound.play(name)

    def test_ai_handshake(self) -> None:
        """Report whether the AI Monitor has what it needs to connect."""
        self._record("test_ai_handshake")
        key = self.values["ai_api_key"].strip()
        connect = self.values["ai_connect_phrase"].strip()
        confirm = self.values["ai_confirm_phrase"].strip()
        if not key:
            self.texts["ai_status"] = AI_MISSING_CREDENTIAL_TEXT
            self.styles["ai_status"] = AI_ERROR_STYLE
            return
        if not connect or not confirm:
            self.texts["ai_status"] = AI_MISSING_PHRASE_TEXT
            self.styles["ai_status"] = AI_ERROR_STYLE
            return
        self.texts["ai_status"] = AI_SAVED_TEXT
        self.styles["ai_status"] = AI_OK_STYLE

    def _pair_value(self, name: str) -> Any:
        spec = spec_for(name)
        value = self.values[name]
        if spec["kind"] == COMBO_TEXT:
            return spec["items"][value]
        if spec["kind"] == COMBO_DATA:
            return spec["items"][value][1]
        if spec["kind"] == LINE:
            return value.strip()
        return value

    def _hold_username_over_credentials(self) -> None:
        """Keep the stored name in the Username row where a Save would orphan a secret.

        This model carries no press, so it refuses the one case
        ``username_rename_consequence`` calls dangerous: the stored name goes
        back into the row and the question is recorded as a box.
        ``SettingsDialog._settle_username_rename`` is where the press is read and
        the stored secrets are resealed.
        """
        answer = username_rename_consequence(
            self.settings.get(USERNAME_KEY, EMPTY_TEXT),
            self._pair_value(USERNAME_KEY),
            self.settings.list_exchanges(),
        )
        if not answer["asks"]:
            return
        self.values[USERNAME_KEY] = str(self.settings.get(USERNAME_KEY, EMPTY_TEXT))
        self.message_boxes.append([WARNING_ICON, RENAME_BOX_TITLE, answer["words"]])
        if self.status_log:
            self.status_log.log(RENAME_KEPT_LOG, WARNING_LEVEL)

    def save(self) -> dict:
        """Write every setting, report what failed, and close the dialog.

        The dialog always closes. A group the store refused is named on
        the status line and in a warning box, and is not persisted.
        """
        self._record("save")
        self.prints.append(SAVE_CALLED_PRINT)
        if not self.settings:
            self.prints.append(NO_MANAGER_PRINT)
            self.accepted = True
            return {"saved": 0, "failed": [], "closed": True}

        self._hold_username_over_credentials()

        saved = 0
        failed: list = []
        for key, name in SAVE_PAIRS:
            if self._untouched_since_refusal(key, partial(self._pair_value, name)):
                continue
            try:
                self.settings.set(key, self._pair_value(name))
                saved += 1
            except Exception as exc:
                failed.append(FAILED_ENTRY_FORMAT.format(key=key, error=exc))
                self.prints.append(SAVE_ERROR_PRINT_FORMAT.format(key=key, error=exc))

        for key, rows in self._stored_groups():
            kept = {
                name: read()
                for name, read, _show, _fallback in rows
                if not self._untouched_since_refusal(key + "." + name, read)
            }
            if not kept:
                continue
            try:
                # A group the store holds as something other than a mapping
                # cannot be merged into, so only the kept rows are written.
                held = self.settings.get(key, {})
                under = dict(held) if isinstance(held, dict) else {}
                self.settings.set(key, {**under, **kept})
                saved += 1
            except Exception as exc:
                failed.append(FAILED_ENTRY_FORMAT.format(key=key, error=exc))
                self.prints.append(SAVE_ERROR_PRINT_FORMAT.format(key=key, error=exc))

        self.emitted.append(QT_SIGNALS[0])

        if self.status_log:
            if failed:
                self.status_log.log(
                    PARTIAL_LOG_FORMAT.format(
                        saved=saved,
                        count=len(failed),
                        names=FAILED_JOIN.join(failed),
                    ),
                    ERROR_LEVEL,
                )
            else:
                self.status_log.log(CLEAN_LOG_FORMAT.format(saved=saved), SUCCESS_LEVEL)

        self.prints.append(SAVE_DONE_PRINT_FORMAT.format(saved=saved))

        if failed:
            self.message_boxes.append(
                [
                    WARNING_ICON,
                    PARTIAL_BOX_TITLE,
                    PARTIAL_BOX_FORMAT.format(
                        saved=saved,
                        count=len(failed),
                        names=PARTIAL_BOX_JOIN.join(
                            PARTIAL_BOX_ENTRY_FORMAT.format(entry=one) for one in failed
                        ),
                    ),
                ]
            )

        self.accepted = True
        return {"saved": saved, "failed": list(failed), "closed": True}

    def cancel(self) -> None:
        """Close the dialog, writing nothing."""
        self._record("cancel")
        self.rejected = True

    def admit(self, name: str, value: Any) -> Any:
        """Store ``value`` under ``name`` as that control admits it.

        A ``list`` control keeps the lines it is given; every other kind
        goes through ``_seed_control``.
        """
        if spec_for(name)["kind"] == LIST:
            self.values[name] = list(value or [])
        else:
            self.values[name] = self._seed_control(name, value)
        if name in TA_SLIDER_NAMES:
            self.values[TA_ROWS] = weight_rows(self.values)
        return self.values[name]

    def edit(self, name: str, value: Any) -> None:
        """One operator edit, admitted as the control admits it.

        The control takes the value the same way it takes a stored one,
        and every action wired to that control then runs.
        """
        spec = spec_for(name)
        self.admit(name, value)
        self._record("edit", name)
        signal = signal_for(spec)
        if signal is None:
            return
        for wired, handler in connect_order():
            head = wired.split(".")
            if head[0] != name or head[1] != signal:
                continue
            getattr(self, handler)(*self._handler_arguments(handler, name))

    def _handler_arguments(self, handler: str, name: str) -> tuple:
        if handler in ("update_volume_label", "sfx_volume_changed"):
            return (self.values[name],)
        if handler == "show_passphrase":
            return (self.values[name],)
        return ()

    def painted(self) -> dict:
        """Every widget each tab paints, in painted order, as kind and text."""
        found = {}
        for tab in TAB_TITLES:
            walker = _Walker(self)
            walker.block(LAYOUT[tab])
            found[tab] = [list(one) for one in walker.found]
        return found


def painted_kind(spec: dict) -> str:
    """The painted kind one control spec is drawn as."""
    return PAINTED_KIND[spec["kind"]]


def _combo_text(spec: dict, at: Any) -> str:
    items = spec["items"] if "items" in spec else ()
    if not items or not isinstance(at, int) or at < FIRST_INDEX or at >= len(items):
        return EMPTY_TEXT
    one = items[at]
    return one[0] if isinstance(one, tuple) else one


def control_painted_text(spec: dict, values: dict) -> str:
    """The text one control prints once it has been seeded."""
    kind = painted_kind(spec)
    if kind in SILENT_KINDS:
        return EMPTY_TEXT
    if kind == "check":
        return spec["text"]
    if kind == "combo":
        if spec["kind"] == COMBO_DATA:
            at = values[spec["name"]]
            items = spec["items"]
            if not isinstance(at, int) or at < FIRST_INDEX or at >= len(items):
                return EMPTY_TEXT
            return items[at][0]
        return _combo_text(spec, values[spec["name"]])
    return values[spec["name"]]


class _Walker:
    """Turns one tab's layout tree into the widgets it paints, in order."""

    def __init__(self, model: "SettingsDialogModel") -> None:
        self.model = model
        self.found: list = []

    def emit(self, kind: str, printed: Any) -> None:
        self.found.append([kind, printed])

    def block(self, node: Any) -> None:
        role = node[0]
        if role == SCROLL:
            self.block(node[1])
            return
        for item in node[1]:
            self.item(item)

    def item(self, item: Any) -> None:
        role = item[0]
        if role == STRETCH:
            return
        if role == BANNER:
            if self.model.wing == STOCK_WING:
                self.emit(LABEL, stock_banner_text())
            return
        if role == LABEL:
            self.emit(LABEL, item[1])
            return
        if role == BUTTON:
            # A press whose words the dialog rewrote carries them in the texts
            # bag, which is what the React page draws.
            named = BUTTON_NAMES_BY_TEXT.get(item[1], "")
            self.emit(BUTTON, self.model.texts.get(named) or item[1])
            return
        if role == TEXT:
            named = item[1]
            if TEXT_ROW_LABELS.get(named):
                self.emit(LABEL, TEXT_ROW_LABELS[named])
            self.emit(LABEL, self.model.texts[named])
            return
        if role == ROW:
            for inner in item[1]:
                self.item(inner)
            return
        if role == GROUP:
            title = item[1]
            if title == ADD_GROUP_BY_WING:
                title = add_group_title(self.model.asset_class)
            self.emit(GROUP, title)
            self.block(item[2])
            return
        if role == TA_ROWS:
            for label, _position, printed, _name in ta_rows(self.model.values):
                self.emit(LABEL, label)
                self.emit("slider", EMPTY_TEXT)
                self.emit(LABEL, printed)
            return
        if role == PHANTOM_ROWS:
            self.block(phantom_layout())
            return
        if role == SOUND_ROW:
            for printed, _name, _tip in SOUND_TEST_BUTTONS:
                self.emit(BUTTON, printed)
            return
        spec = spec_for(item[1])
        if spec["label"]:
            self.emit(LABEL, spec["label"])
        self.emit(painted_kind(spec), control_painted_text(spec, self.model.values))


def _plain(node: Any) -> Any:
    """`node` as nested lists and bags, so the payload carries no tuples."""
    if isinstance(node, tuple):
        return [_plain(one) for one in node]
    if isinstance(node, dict):
        return {key: _plain(value) for key, value in node.items()}
    return node


def build_view_model(model: SettingsDialogModel) -> dict:
    """Everything the frontend needs to paint the dialog, as plain values."""
    return {
        "window_title": model.window_title,
        "minimum_size": list(model.minimum_size),
        "wing": model.wing,
        "tabs": list(TAB_TITLES),
        "top_tabs": list(TOP_TABS),
        "sections": {name: list(pages) for name, pages in SECTION_PAGES.items()},
        "scrolling_tabs": list(SCROLLING_TABS),
        "groups": {
            tab: list(group_titles(tab, model.asset_class)) for tab in TAB_TITLES
        },
        "painted": model.painted(),
        "layout": {tab: _plain(LAYOUT[tab]) for tab in TAB_TITLES},
        "rows": [list(one) for one in model.rows],
        "values": dict(model.values),
        "texts": dict(model.texts),
        "styles": dict(model.styles),
        "enabled": dict(model.enabled),
        "visible": dict(model.visible),
        "tooltips": dict(model.tooltips),
        "tab_tooltips": dict(TAB_TOOLTIPS),
        "checked": dict(model.checked),
        "placeholders": dict(model.placeholders),
        "fleet_lock": fleet_lock_payload(),
        "refused": {str(key): True for key in model.refused},
        "refused_text": REFUSED_FIGURE_TEXT,
        "refused_color": REFUSED_FIGURE_COLOR,
        "control_specs": [_plain(dict(one)) for one in CONTROL_SPECS],
        "exchange_status": {
            "label": exchange_status_label(),
            "asset_class": model.asset_class,
            "rows": [
                list(one)
                for one in exchange_status_rows(model.asset_class, model.venue_states)
            ],
            "page": [
                dict(one)
                for one in exchange_status_page(
                    model.asset_class, 0, model.venue_states
                )
            ],
            "pages": venue_pages_button(model.asset_class, 0, model.venue_states),
            "page_holds": VENUE_PAGE_HOLDS,
            "grid_columns": VENUE_GRID_COLUMNS,
        },
        TA_ROWS: weight_rows(model.values),
        TA_SETS: weight_sets_payload(),
        PHANTOM_SETS: phantom_sets_payload(),
        "sound_test_buttons": [list(one) for one in SOUND_TEST_BUTTONS],
        "spacing": {
            "content": dict(CONTENT_SPACING),
            "group_form": dict(GROUP_FORM_SPACING),
            "group_margins": {
                title: list(margins) for title, margins in GROUP_FORM_MARGINS.items()
            },
            "no_horizontal_bar": list(HORIZONTAL_BAR_OFF_TABS),
        },
        "buttons": {
            "cancel": CANCEL_BUTTON_TEXT,
            "save": SAVE_BUTTON_TEXT,
            "save_style": SAVE_BUTTON_STYLE,
            "remove": REMOVE_BUTTON_TEXT,
            "test": TEST_BUTTON_TEXT,
            "add": ADD_BUTTON_TEXT,
            "ai_test": AI_TEST_BUTTON_TEXT,
            "ai_test_style": AI_TEST_BUTTON_STYLE,
        },
        "headings": {
            "ta": TA_HEADING,
            "phantom": PHANTOM_HEADING,
            "theme": THEME_HEADING,
            "accent": ACCENT_HEADING,
            "sound_events": SOUND_EVENTS_HEADING,
            "volume": VOLUME_HEADING,
            "sms_gateway": SMS_GATEWAY_HEADING,
            "sms_gateway_style": SMS_GATEWAY_HEADING_STYLE,
            "ai_info": AI_INFO_TEXT,
            "ai_info_style": AI_INFO_STYLE,
        },
        "banner": banner_of(model.wing),
        "button_names": [[words, name] for words, name in BUTTON_NAMES_BY_TEXT.items()],
        "text_rows": [list(one) for one in TEXT_ROWS],
        "connect_order": [list(one) for one in connect_order()],
        "listed_exchanges": list(model.listed_exchanges),
        "calls": [list(one) for one in model.calls],
        "call_names": sorted(
            {
                "bind_venue_row",
                "build",
                "edit",
                "fill_gateway_email",
                "load_current",
                "load_refused",
                "load_skipped",
                "on_exchange_changed",
                "show_key_rows",
                "show_passphrase",
                "update_weight_label",
                "show_verification_code",
                "set_feedback",
                "test_api_connection",
                "add_exchange",
                "remove_exchange",
                "update_volume_label",
                "sfx_volume_changed",
                "sfx_volume_failed",
                "push_sound_config",
                "test_sound",
                "test_ai_handshake",
                "save",
                "cancel",
            }
        ),
        "actions": actions(),
        "connections": connection_counts(),
        "message_boxes": [list(one) for one in model.message_boxes],
        "prints": list(model.prints),
        "emitted": list(model.emitted),
        "processed_events": list(model.processed_events),
        "accepted": model.accepted,
        "rejected": model.rejected,
        "bus": {"subscribes": list(BUS_SUBSCRIBES), "emits": list(BUS_EMITS)},
        "timers": {"built": list(TIMERS_BUILT), "started": list(TIMERS_STARTED)},
        "threads": {"built": list(THREADS_BUILT), "started": list(THREADS_STARTED)},
    }


def view_model(params: dict) -> dict:
    """Build the dialog from `params` and return what it paints.

    ``params`` may carry ``wing``, ``settings`` (a mapping of stored
    values) and ``exchanges`` (a list of stored exchange entries).
    """
    params = params or {}
    model = SettingsDialogModel(
        settings=SettingsSource(
            params.get("settings") or {}, params.get("exchanges") or []
        ),
        status_log=StatusLogSink(),
        wing=params.get("wing", DEFAULT_WING),
    )
    model.build()
    return build_view_model(model)
