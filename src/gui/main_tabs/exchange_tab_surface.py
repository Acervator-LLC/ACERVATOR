"""exchange_tab_surface.py -- one per-exchange screen and everything on it.

Describes the screen the operator sees for one exchange. It holds a
news strip, the "+Exchange", "+Bot" and "+Fleet" buttons in its sector's colour, a
data-pool freshness line, two bot
tables with a heading each, and a command bar of five buttons: Start,
Pause, Stop, Restart and Delete. Four of the five take an all-bots form
from ``FLEET_COMMANDS`` while SHIFT is held, and reach ``on_fleet_cmd``.

The two tables are described here only as far as this screen reads them:
which bot went into which table, which row is highlighted, and how many
rows really carry a bot. ``HostedTableModel`` refuses exactly the bot
records the shipped tables refuse, so a screen driven with a bad record
stops in the same place on both sides.

Every check this screen makes on itself is recorded in ``pins`` rather
than sent, so nothing here writes to a log file or to a disk.

``src.core.desktop_bridge`` registers ``view_model`` as the handler for
the ``exchange_tab.state`` method, which is how the Electron renderer
reaches it. Nothing here imports Qt.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from ...core.privacy_mask_registry import get_privacy_mask_registry
from ...trading.container.config import LIVE_FLEET_STATES, PAPER_FLEET_STATES
from .. import design_system as ds
from .bot_status_table_surface import EXCHANGE_ID_PARAM as SCRUM_TABLE_EXCHANGE_PARAM
from .extractor_bot_table_surface import (
    EXCHANGE_ID_PARAM as EXTRACTOR_TABLE_EXCHANGE_PARAM,
)

logger = logging.getLogger("acervator.gui")

METHOD = "exchange_tab.state"

LOGGER_NAME = "acervator.gui"

ACCESSIBLE_NAME = ""

PRIVACY_LABEL_ON = "Privacy Mode: ON"
PRIVACY_LABEL_OFF = "Privacy Mode: OFF"
PRIVACY_TOOLTIP = (
    "Masks every registered field at once, for screen sharing. Each field's own "
    "dot still works when this is OFF."
)
#: The shorter words the main tab row's slot draws, which fit the sector square's width in the button's own type.
PRIVACY_SLOT_LABEL_ON = "Privacy: On"
PRIVACY_SLOT_LABEL_OFF = "Privacy: Off"
PRIVACY_SLOT_TOOLTIP = (
    "Privacy Mode masks every registered field at once, for screen sharing. "
    "Each field's own dot works while it is OFF."
)
#: The Privacy Mode button's height in pixels, in both builds; the TA-IVP Bot selector takes it too.
PRIVACY_SLOT_HEIGHT_PX = 27


def privacy_slot_label(all_masked: bool) -> str:
    """The words on the slot's Privacy Mode button for one register state."""
    return PRIVACY_SLOT_LABEL_ON if all_masked else PRIVACY_SLOT_LABEL_OFF


PRIVACY_STYLE_ON = (
    "QPushButton { "
    f"  background-color: {ds.STATE_ENGAGED_DIM}; color: {ds.TEXT_MAX}; "
    "  font-weight: bold; padding: 4px 12px; "
    f"  border: 1px solid {ds.STATE_ARMED}; border-radius: 4px; "
    "}"
)
PRIVACY_STYLE_OFF = (
    "QPushButton { "
    f"  background-color: transparent; color: {ds.TEXT_MED}; "
    "  font-weight: bold; padding: 4px 12px; "
    f"  border: 1px solid {ds.TEXT_PLACEHOLDER}; border-radius: 4px; "
    "}"
)
PRIVACY_UNREAD_LOG = (
    "the mask register could not be read (%s: %s); Privacy Mode reads OFF, the "
    "declared reading for an unreachable register"
)
PRIVACY_FOCUS_POLICY = "NoFocus"
# NoFocus is a word with no meaning outside Qt, so PRIVACY_FOCUSABLE answers it.
PRIVACY_FOCUSABLE = False

NEWS_TICKER_STRETCH = 1
NEWS_TICKER_FAILED_LOG = "news ticker failed to initialise: %s"
NEWS_TICKER_MODULE = "crypto_news_ticker"

ADD_EXCHANGE_LABEL = "+Exchange"
ADD_BOT_LABEL = "+Bot"
ADD_FLEET_LABEL = "+Fleet"
#: The add-bot words the Paper and Sim venue pages draw.
NEW_BOT_LABEL = "+ New Bot"
ADD_BOT_TOOLTIP = "Opens the Bot Wizard on this venue, which builds one new bot."
ADD_FLEET_TOOLTIP = (
    "Opens the fleet menu on this venue, which builds one bot per checked asset."
)
ADD_BOT_ACCENT = True
#: The sheet ``add_button_style`` fills with one sector's ``CLASS_ACCENTS`` colour.
ADD_BUTTON_STYLE_FORMAT = (
    "QPushButton {{ background-color: {fill}; color: {text}; border: none; "
    "font-weight: bold; padding: 0px; }} "
    "QPushButton:hover {{ color: {hover}; }}"
)
#: The main tab places, counted back from the vertical bar, the add buttons' block fills.
ADD_BLOCK_PLACES = 2
#: The pixels each add button keeps clear inside its tab place, at each side.
ADD_CELL_INSET_PX = 1
#: The bot list columns each command button spans.
COMMAND_SPAN_COLUMNS = 2
#: The Live lists' Qt frame sheet: no left padding, no left border, no left corner radius.
LIVE_LIST_STYLE = (
    "QTableWidget { padding-left: 0px; border-left: none; "
    "border-top-left-radius: 0px; border-bottom-left-radius: 0px; }"
)
#: The Qt frame sheet of a Live list filling its row: no side padding, no side border, square corners.
LIVE_FILLED_LIST_STYLE = (
    "QTableWidget { padding-left: 0px; padding-right: 0px; border-left: none; "
    "border-right: none; border-radius: 0px; }"
)
SCRUM_RIGHTS = "scrum_rights"
EXTRACTOR_RIGHTS = "extractor_rights"
COMMAND_RIGHTS = "command_rights"
#: The ``venue_layout`` key holding the last main tab edge; a list whose last right reaches it fills the row.
ROW_RIGHT = "row_right"
BLOCK_LEFT = "block_left"
ADD_PLACES = "add_places"
ADD_INSET = "add_inset"
ADD_WIDTH = "add_width"
ADD_LEFTS = "add_lefts"
ADD_EXCHANGE_KEY = "exchange"
ADD_BOT_KEY = "bot"
ADD_FLEET_KEY = "fleet"
#: The ``ADD_LEFTS`` key of Paper's Reset, one main tab place left of +Exchange.
ADD_RESET_KEY = "reset"
#: The ``venue_layout`` key holding the width of the main tab place Reset takes.
RESET_PLACE = "reset_place"
BOT_WIZARD_MODULE = "bot_wizard"
BOT_WIZARD_STRETCH = 1

# The share of the page each bot table takes. The Scrumming table holds the
# whole fleet and grows; the Extractor table keeps its own rows' height.
SCRUM_TABLE_STRETCH = 1
EXTRACTOR_TABLE_STRETCH = 0

PULL_RATE_INITIAL_TEXT = "Next data pull: — "
PULL_RATE_STYLE = f"color:{ds.MAIN_BADGE_TEXT}; font-size:11px; padding:2px 6px;"
PULL_RATE_TOOLTIP = (
    "Data pool freshness. Slots are cache entries, Freshest and Oldest their "
    "ages in seconds, Stale those past their lifetime."
)
PULL_RATE_INTERVAL_MS = 1000
POOL_STOPPED_STYLE = (
    f"background-color:{ds.MAIN_ALERT_SURFACE}; color:{ds.TEXT_MAX}; "
    f"border:1px solid {ds.ERROR}; border-radius:4px; "
    "font-size:13px; font-weight:bold; padding:6px 8px;"
)
POOL_STOPPED_TOOLTIP = (
    "Appears while nothing comes back from this venue. The age names the time "
    "since the last reading reached the pool."
)
POOL_STOPPED_FORMAT = (
    "DATA POOL STOPPED REFRESHING — nothing has come back from "
    "{venue} for {span}. Every price, balance and ammo figure below is "
    "at least that old. The platform clears a block of its own on the "
    "next fetch; restart only if this line stays."
)
NO_POOL_STOP_TEXT = ""
ACCESS_WAIT_STYLE = (
    f"color:{ds.WARNING}; border:1px solid {ds.WARNING}; border-radius:4px; "
    "font-size:13px; font-weight:bold; padding:6px 8px;"
)
ACCESS_WAIT_TOOLTIP = (
    "Shows while Settings holds no API keys for this exchange. Start and "
    "Start All skip these bots and send nothing."
)
ACCESS_WAIT_FORMAT = (
    "{required}: {venue} has no stored API keys, so {bots} until its keys "
    "are saved in Settings."
)
ACCESS_WAIT_ONE = "1 bot below waits"
ACCESS_WAIT_MANY_FORMAT = "{count} bots below wait"
NO_ACCESS_WAIT_TEXT = ""
#: The box ``MainWindow._offer_released_starts`` raises once a save gives a waiting exchange its keys.
ACCESS_OFFER_TITLE = "Start the waiting bots?"
ACCESS_OFFER_FORMAT = (
    "{venue} now has stored API keys. {bots} on {venue} waited with {required}: "
    "{names}. Start {them} now?"
)
ACCESS_OFFER_ONE = "1 bot"
ACCESS_OFFER_MANY_FORMAT = "{count} bots"
ACCESS_OFFER_IT = "it"
ACCESS_OFFER_THEM = "them"
ACCESS_OFFER_START = "Start"
ACCESS_OFFER_LATER = "Not now"
CLEARED_TAIL_FORMAT = "  ·  {count} {noun} cleared"
CLEARED_ONE_NOUN = "blocked fetch"
CLEARED_MANY_NOUN = "blocked fetches"
NO_CLEARED_TAIL = ""
NO_CLEARANCES = 0
PULL_RATE_IDLE_TEXT = "Data pool: idle (no active bots)"
PULL_RATE_AWAITING_FORMAT = (
    "Data pool: {slots} slots · awaiting first " "fetch  ·  cache-hit {hit:.0f}%"
)
PULL_RATE_FULL_FORMAT = (
    "Data pool: {slots} slots "
    "(tick {tick}/ohlcv {ohlcv}/bal {bal})  ·  "
    "freshest {fresh:>4.0f}s  ·  "
    "oldest {old:>4.0f}s  ·  "
    "{stale} stale  ·  cache-hit {hit:.0f}%"
)
#: The tail ``pull_rate_text`` adds for the pool's ``candle_waits`` text.
CANDLE_WAITS_TAIL_FORMAT = "  ·  {waits}"
PERCENT_SCALE = 100.0
NO_SLOTS = 0
NO_HITS = 0

SCRUM_SECTION_LABEL = "Scrumming Bots"
SCRUM_SECTION_STYLE = (
    f"font-size: 11px; color: {ds.TEXT_MED}; "
    "font-weight: bold; padding: 6px 2px 2px 2px;"
)
EXTRACTOR_SECTION_LABEL = "Extractor Bots"
EXTRACTOR_SECTION_STYLE = (
    f"font-size: 11px; color: {ds.TEXT_MED}; "
    "font-weight: bold; padding: 10px 2px 2px 2px;"
)

START_COMMAND = "start"
PAUSE_COMMAND = "pause"
STOP_COMMAND = "stop"
RESTART_COMMAND = "restart"
DELETE_COMMAND = "delete"
ADJUST_STACK_COMMAND = "adjust_stack"

COMMAND_BUTTONS = (
    ("Start", START_COMMAND),
    ("Pause", PAUSE_COMMAND),
    ("Stop", STOP_COMMAND),
    ("Restart", RESTART_COMMAND),
    ("Delete", DELETE_COMMAND),
)
DANGER_COMMAND_LABEL = "Delete"

#: The label and the command each single-bot command becomes while SHIFT is
#: held. Delete has no all-bots form, so SHIFT leaves it alone.
FLEET_COMMANDS = {
    START_COMMAND: ("Start All", "start_all"),
    PAUSE_COMMAND: ("Pause All", "pause_all"),
    STOP_COMMAND: ("Stop All", "stop_all"),
    RESTART_COMMAND: ("Restart All", "restart_all"),
}

#: The mouse-over words ``command_tooltips`` fills for one command button.
SELECTED_FORM_FORMAT = "{label}s the selected {noun}."
FLEET_FORM_FORMAT = (
    "Hold SHIFT to {command} every {states}{noun}, on every exchange and class."
)
NO_FLEET_FORM_FORMAT = "There is no all-bots form of {label}."
NO_FLEET_FORM_HERE = "There is no all-bots form here."
#: The bot a command bar's mouse-over names, on Live and Paper's selected row, on Paper's fleet, in the Simulator.
BOT_NOUN = "bot"
PAPER_BOT_NOUN = "paper bot"
SIM_BOT_NOUN = "simulated bot"


def state_words(states: Any) -> str:
    """The words naming ``states`` before a bot noun, empty where no state is named."""
    named = [str(getattr(state, "value", state)) for state in states or ()]
    if not named:
        return ""
    head = ", ".join(named[:-1])
    return (head + " or " if head else "") + named[-1] + " "


def command_tooltips(
    fleet_states: Optional[dict], selected_noun: str, fleet_noun: str
) -> Dict[str, str]:
    """Each command button's mouse-over: its form on the selected ``selected_noun``, then the ``fleet_noun`` states ``fleet_states`` takes, or none for None."""
    tooltips: Dict[str, str] = {}
    for label, command in COMMAND_BUTTONS:
        if fleet_states is None:
            shift = NO_FLEET_FORM_HERE
        elif command in FLEET_COMMANDS:
            shift = FLEET_FORM_FORMAT.format(
                command=command,
                states=state_words(fleet_states.get(command)),
                noun=fleet_noun,
            )
        else:
            shift = NO_FLEET_FORM_FORMAT.format(label=label)
        selected = SELECTED_FORM_FORMAT.format(label=label, noun=selected_noun)
        tooltips[command] = selected + " " + shift
    return tooltips


#: Each command button's mouse-over on Live, on Paper and in the Simulator, keyed by its command.
COMMAND_TOOLTIPS = command_tooltips(LIVE_FLEET_STATES, BOT_NOUN, BOT_NOUN)
PAPER_COMMAND_TOOLTIPS = command_tooltips(PAPER_FLEET_STATES, BOT_NOUN, PAPER_BOT_NOUN)
SIM_COMMAND_TOOLTIPS = command_tooltips(None, SIM_BOT_NOUN, SIM_BOT_NOUN)

#: Each command ``MainWindow._on_bot_command`` runs a branch for, keyed as it dispatches.
BOT_COMMAND_BRANCHES = (
    START_COMMAND,
    PAUSE_COMMAND,
    STOP_COMMAND,
    RESTART_COMMAND,
    DELETE_COMMAND,
    ADJUST_STACK_COMMAND,
)
NO_BRANCH = ""

#: The route each caller of ``MainWindow._on_bot_command`` names itself by.
REACT_LIVE_COMMAND_ROUTE = "the React Live page command bar"
LIVE_COMMAND_BAR_ROUTE = "the Live tab command bar"
FLEET_SEQUENCE_ROUTE = "the fleet sequence"

BOT_COMMAND = "BOT COMMAND"
BOT_COMMAND_NO_BRANCH = "BOT COMMAND WITH NO BRANCH"
BOT_COMMAND_RUNS_FORMAT = (
    "{head}: {command} from {route} runs the {branch} branch on {venue}"
)
BOT_COMMAND_UNANSWERED_FORMAT = (
    "{head}: {command} from {route} has no branch on {venue}"
)
BOT_COMMAND_NO_BOT_FORMAT = (
    "{head}: {command} from {route} names no bot the manager holds"
)

LIVE_PAGE_COMMAND = "LIVE PAGE COMMAND"
LIVE_PAGE_COMMAND_DROPPED = "LIVE PAGE COMMAND DROPPED"
LIVE_PAGE_COMMAND_FORMAT = "{head}: {command}, SHIFT {shift}, on {venue}: {outcome}"
SHIFT_DOWN_TEXT = "down"
SHIFT_UP_TEXT = "up"


def shift_held_after_key(
    is_press: bool, key_is_shift: bool, event_has_shift: bool
) -> bool:
    """Whether SHIFT is down once a key event has happened.

    Both window forks pick their ``FLEET_COMMANDS`` labels through this, so
    the two cannot disagree about what a key event leaves SHIFT in.
    """
    # A SHIFT event settles its own state: down on its press, up on its release.
    # event_has_shift is unreliable for SHIFT itself, and correct for other keys.
    if key_is_shift:
        return is_press
    return event_has_shift


DEFAULT_EXCHANGE_ID = ""
DEFAULT_EXCHANGE_NAME = ""

MODE_SCRUMMING = "scrumming"
MODE_EXTRACTOR = "extractor"
NO_MODE = ""

TABLE_SCRUMMING = "scrumming"
TABLE_EXTRACTOR = "extractor"
TABLE_NEITHER = "neither"
DEFAULT_TABLE = TABLE_SCRUMMING

NO_SELECTION_ROW = -1
NO_SELECTION_BOT_ID = ""
NO_BOT_ID = ""

SELECT_FIRST_MESSAGE = "Select a bot first."
SELECT_FIRST_LEVEL = "warning"

PIN_COMMAND_ROUTED = "exchange.15.001.postcondition.command_routed_to_chosen_table"
PIN_EVERY_BOT_DRAWN = "exchange.15.002.invariant.every_bot_reaches_a_table"
PIN_SELECTION_SURVIVES = "exchange.15.003.invariant.selection_survives_refresh"
PIN_PRIVACY_APPLIED = "exchange.15.004.postcondition.privacy_applied_to_every_field"
PIN_PRIVACY_BUTTON = "exchange.15.005.postcondition.privacy_button_matches_registry"
REFRESH_EVERY_S = 30.0
NO_EVERY = 0.0
NO_SELECTION_MOVED = 0

SKIN: dict = {}
STYLE_SHEET = ""
TIMERS = {"pull_rate": PULL_RATE_INTERVAL_MS}
TIMER_DELAYS_MS = (PULL_RATE_INTERVAL_MS,)
BUS_TOPICS: tuple = ()

# One PARAM for each request field ``view_model`` reads off one call.
RESET_PARAM = "reset"
EXCHANGE_ID_PARAM = "exchange_id"
EXCHANGE_NAME_PARAM = "exchange_name"
STATUSES_PARAM = "statuses"
SELECT_SCRUM_PARAM = "select_scrum"
SELECT_EXTRACTOR_PARAM = "select_extractor"
POOL_SUMMARY_PARAM = "pool_summary"
PULL_RATE_PARAM = "pull_rate"
COMMAND_PARAM = "command"
SHIFT_PARAM = "shift_held"
NEW_BOT_PARAM = "new_bot"
NEW_FLEET_PARAM = "new_fleet"
ADD_EXCHANGE_PARAM = "add_exchange"
#: The fields that make a call to ``METHOD`` a press the Live and Paper hosts answer.
PRESS_PARAMS: tuple[str, ...] = (
    COMMAND_PARAM,
    NEW_BOT_PARAM,
    NEW_FLEET_PARAM,
    ADD_EXCHANGE_PARAM,
)
CLOSE_BOT_WIZARD_PARAM = "close_bot_wizard"
PRIVACY_PARAM = "privacy"

ACTIONS = {
    "privacy_clicked": "on_global_privacy_clicked",
    "add_exchange_clicked": "on_add_exchange_clicked",
    "add_bot_clicked": "on_new_bot_clicked",
    "add_fleet_clicked": "on_new_fleet_clicked",
    "bot_wizard_closed": "close_bot_wizard",
    "pull_rate_timeout": "update_pull_rate_label",
    "scrum_selection_changed": "on_scrum_selection_changed",
    "extractor_selection_changed": "on_extractor_selection_changed",
    "command_clicked": "cmd",
}

TAB_BUILT = "tab.built"
NEWS_TICKER_ADDED = "news.added"
NEWS_TICKER_FAILED = "news.failed"
HEADER_STRETCH_ADDED = "news.stretch"
PULL_RATE_UNREADABLE = "pull.unreadable"
PULL_RATE_WRITTEN = "pull.written"
POOL_STOPPED_WRITTEN = "pool.stopped.written"
ACCESS_WAIT_WRITTEN = "access.wait.written"
NO_CALL_RATE = 0.0
ROUTED = "bots.routed"
SECTIONS_SHOWN = "sections.shown"
COMMAND_REFUSED = "command.refused"
COMMAND_SENT = "command.sent"
FLEET_COMMAND_SENT = "command.fleet"
COMMAND_UNWIRED = "command.unwired"
COMMAND_NO_PAGE = "command.no_page"
BOT_OPENED = "bot.opened"
SIBLING_CLEARED = "sibling.cleared"
SCRUM_BOT_HELD = "scrum.held"
NEW_BOT_ASKED = "bot.new"
NEW_FLEET_ASKED = "fleet.new"
ADD_EXCHANGE_ASKED = "exchange.add"
BOT_WIZARD_CLOSED = "wizard.closed"
PRIVACY_FLIPPED = "privacy.flipped"
PRIVACY_UNREADABLE = "privacy.unreadable"
PRIVACY_RESTYLED = "privacy.restyled"
WINDOW_REFRESHED = "window.refreshed"
WINDOW_UNREACHABLE = "window.unreachable"
ROW_REFUSED = "row.refused"
PIN_UNRECORDED = "pin.unrecorded"

#: What the Live page did with one command press, keyed by the tag ``ExchangeTabModel.cmd`` answers.
COMMAND_OUTCOMES = {
    COMMAND_SENT: "sent to the bot handler",
    FLEET_COMMAND_SENT: "sent to the fleet handler",
    COMMAND_REFUSED: "refused, no bot highlighted",
    COMMAND_UNWIRED: "dropped, no handler is wired",
    COMMAND_NO_PAGE: "dropped, no venue page holds it",
}
NO_OUTCOME_TEXT = "dropped, the page answered nothing"
DELIVERED_OUTCOMES = (COMMAND_SENT, FLEET_COMMAND_SENT, COMMAND_REFUSED)

TableCall = list

CHECK_STATS = "stats"
CHECK_NUMBERS = "numbers"
CHECK_SYMBOL = "symbol"
CHECK_STATE = "state"

ROW_CHECKS = {
    TABLE_SCRUMMING: (
        (CHECK_STATS, "AttributeError"),
        (CHECK_NUMBERS, "ValueError"),
        (CHECK_SYMBOL, "TypeError"),
        (CHECK_STATE, "AttributeError"),
    ),
    TABLE_EXTRACTOR: (
        (CHECK_STATS, "AttributeError"),
        (CHECK_STATE, "AttributeError"),
    ),
}
REFUSAL_TYPES = {
    "AttributeError": AttributeError,
    "TypeError": TypeError,
    "ValueError": ValueError,
}
CHECKS_BEFORE_FIRST_CELL = (CHECK_STATS, CHECK_NUMBERS, CHECK_SYMBOL)
NUMBER_FIELDS = ("current_holdings", "quote_to_usd", "live_target_balance")
NO_NUMBER = 0.0


def flip_privacy_masks() -> bool:
    """Mask every field while one shows, or show them all, and answer the masking.

    ``ExchangeTabModel.on_global_privacy_clicked`` and the Qt Privacy Mode button
    both run this, so the two builds flip the register one way.
    """
    registry = get_privacy_mask_registry()
    snapshot = registry.to_dict()
    any_revealed = any(
        not snapshot.get(field_id, False) for field_id in registry.known_field_ids()
    )
    registry.set_all(any_revealed)
    return any_revealed


def privacy_label(all_masked: bool) -> str:
    """The words on the Privacy Mode button for one register state."""
    return PRIVACY_LABEL_ON if all_masked else PRIVACY_LABEL_OFF


def privacy_style(all_masked: bool) -> str:
    """The colours on the Privacy Mode button for one register state."""
    return PRIVACY_STYLE_ON if all_masked else PRIVACY_STYLE_OFF


def all_fields_masked() -> bool:
    """True while the privacy register masks every field it knows, False when it cannot be read."""
    try:
        registry = get_privacy_mask_registry()
        return all(
            registry.is_masked(field_id) for field_id in registry.known_field_ids()
        )
    except Exception as exc:
        logger.warning(PRIVACY_UNREAD_LOG, type(exc).__name__, exc)
        return False


def add_button_style(asset_class: Any) -> str:
    """The "+Exchange", "+Bot" and "+Fleet" sheet, filled with ``asset_class``'s ``CLASS_ACCENTS`` colour."""
    from .asset_class_surface import accent

    return ADD_BUTTON_STYLE_FORMAT.format(
        fill=accent(asset_class),
        text=ds.SURFACE_0,
        hover=ds.TEXT_MAX,
    )


def spans(rights: Any, left: Any) -> list:
    """Each width from ``left`` to the first of ``rights``, then from each of ``rights`` to the next."""
    widths = []
    start = left
    for right in rights:
        widths.append(right - start)
        start = right
    return widths


def filling_rights(edges: list, columns: int) -> list:
    """The rights of ``columns`` columns filling ``edges``: the last ``ADD_BLOCK_PLACES`` under the add buttons, the one before spanning between."""
    return edges[1 : columns - ADD_BLOCK_PLACES] + edges[-1 - ADD_BLOCK_PLACES :]


def venue_layout(edges: Any) -> dict:
    """Where the Live venue page's lists, command buttons and add buttons end, and Paper's Reset cell, in the pixels of the main tabs' ``edges``."""
    from .bot_status_table_surface import COLUMN_COUNT as scrum_columns
    from .extractor_bot_table_surface import COLUMN_COUNT as extractor_columns

    held = list(edges or [])
    commands = COMMAND_SPAN_COLUMNS * len(COMMAND_BUTTONS)
    if len(held) < max(scrum_columns, commands, ADD_BLOCK_PLACES + 1) + 1:
        return {}
    block = held[-1 - ADD_BLOCK_PLACES :]
    places = [right - left for left, right in zip(block, block[1:])]
    reset_left = held[-2 - ADD_BLOCK_PLACES]
    scrum = filling_rights(held, scrum_columns)
    return {
        SCRUM_RIGHTS: scrum,
        EXTRACTOR_RIGHTS: held[1 : extractor_columns + 1],
        COMMAND_RIGHTS: scrum[
            COMMAND_SPAN_COLUMNS - 1 : commands : COMMAND_SPAN_COLUMNS
        ],
        ROW_RIGHT: held[-1],
        BLOCK_LEFT: block[0],
        ADD_PLACES: places,
        RESET_PLACE: block[0] - reset_left,
        ADD_INSET: ADD_CELL_INSET_PX,
        ADD_WIDTH: min(places) - 2 * ADD_CELL_INSET_PX,
        ADD_LEFTS: {
            ADD_EXCHANGE_KEY: block[0] + ADD_CELL_INSET_PX,
            ADD_BOT_KEY: block[1] + ADD_CELL_INSET_PX,
            ADD_FLEET_KEY: block[0] + ADD_CELL_INSET_PX,
            ADD_RESET_KEY: reset_left + ADD_CELL_INSET_PX,
        },
    }


def hit_rate_pct(hits: float, fetches: float) -> float:
    """Share of data reads answered from the shared cache, as a percentage."""
    total = hits + fetches
    if total <= 0:
        return 0.0
    return PERCENT_SCALE * hits / total


def cleared_words(wedged_locks_cleared) -> str:
    """The data-pool line's tail naming blocked fetches the pool cleared.

    Empty at a count of zero, which is every run that never stopped, so the
    line carries the figure only once the platform has recovered a stop of its
    own accord.
    """
    try:
        count = int(wedged_locks_cleared or NO_CLEARANCES)
    except (TypeError, ValueError):
        return NO_CLEARED_TAIL
    if count <= NO_CLEARANCES:
        return NO_CLEARED_TAIL
    noun = CLEARED_ONE_NOUN if count == 1 else CLEARED_MANY_NOUN
    return CLEARED_TAIL_FORMAT.format(count=count, noun=noun)


def pool_stopped_words(exchange_name: str, freshest_age_s, calls_per_minute) -> str:
    """The red line shown while one venue's fetching has stopped, or empty.

    ``fetch_stall.stall_seconds`` answers the span, so every surface drawing
    this line and the Console line read one verdict with one threshold.
    """
    try:
        from ...exchange.fetch_stall import span_words, stall_seconds

        stopped_for = stall_seconds(freshest_age_s, calls_per_minute)
    except Exception as exc:
        logger.debug("pool-stopped line could not be read: %s", exc)
        return NO_POOL_STOP_TEXT
    if stopped_for is None:
        return NO_POOL_STOP_TEXT
    return POOL_STOPPED_FORMAT.format(venue=exchange_name, span=span_words(stopped_for))


def access_wait_words(exchange_name: str, statuses: Any) -> str:
    """The line counting ``statuses`` that carry ``API_ACCESS_KEY``, or ``NO_ACCESS_WAIT_TEXT`` where none does."""
    from ...exchange.api_access import API_ACCESS_KEY, API_ACCESS_REQUIRED

    waiting = sum(
        1 for one in statuses or () if isinstance(one, dict) and one.get(API_ACCESS_KEY)
    )
    if not waiting:
        return NO_ACCESS_WAIT_TEXT
    bots = (
        ACCESS_WAIT_ONE
        if waiting == 1
        else ACCESS_WAIT_MANY_FORMAT.format(count=waiting)
    )
    return ACCESS_WAIT_FORMAT.format(
        required=API_ACCESS_REQUIRED, venue=exchange_name, bots=bots
    )


def access_offer_words(exchange_name: str, bot_ids: Any) -> str:
    """The question ``ACCESS_OFFER_TITLE`` asks, naming each of ``bot_ids`` on ``exchange_name``."""
    from ...exchange.api_access import API_ACCESS_REQUIRED

    names = [str(one) for one in bot_ids or ()]
    single = len(names) == 1
    return ACCESS_OFFER_FORMAT.format(
        venue=exchange_name,
        bots=(
            ACCESS_OFFER_ONE
            if single
            else ACCESS_OFFER_MANY_FORMAT.format(count=len(names))
        ),
        required=API_ACCESS_REQUIRED,
        names=", ".join(names),
        them=ACCESS_OFFER_IT if single else ACCESS_OFFER_THEM,
    )


def pull_rate_text(summary: dict) -> str:
    """The data-pool line under the venue row, for one pool report."""
    tick = summary["ticker_slots"]
    ohlcv = summary["ohlcv_slots"]
    bal = summary.get("balance_slots", NO_SLOTS)
    slots = tick + ohlcv + bal
    if slots <= NO_SLOTS:
        return PULL_RATE_IDLE_TEXT
    fetches = (
        summary["ticker_fetches"]
        + summary["ohlcv_fetches"]
        + summary.get("balance_fetches", NO_HITS)
    )
    hits = (
        summary["ticker_hits"]
        + summary["ohlcv_hits"]
        + summary.get("balance_hits", NO_HITS)
    )
    hit = hit_rate_pct(hits, fetches)
    fresh = summary.get("freshest_age_s")
    old = summary.get("oldest_age_s")
    stale = summary.get("stale_slots", NO_SLOTS)
    cleared = cleared_words(summary.get("wedged_locks_cleared", NO_CLEARANCES))
    waits = str(summary.get("candle_waits") or "")
    if waits:
        cleared += CANDLE_WAITS_TAIL_FORMAT.format(waits=waits)
    if fresh is None:
        return PULL_RATE_AWAITING_FORMAT.format(slots=slots, hit=hit) + cleared
    return (
        PULL_RATE_FULL_FORMAT.format(
            slots=slots,
            tick=tick,
            ohlcv=ohlcv,
            bal=bal,
            fresh=fresh,
            old=old,
            stale=stale,
            hit=hit,
        )
        + cleared
    )


def statuses_for(statuses: list, mode: str) -> list:
    """The bot records whose mode names one table, in the order given."""
    return [found for found in statuses if found.get("mode", NO_MODE) == mode]


def check_refuses(status: dict, check: str) -> bool:
    """Whether one named check refuses one bot record."""
    if check == CHECK_STATS:
        return not hasattr(status.get("stats", {}), "get")
    if check == CHECK_NUMBERS:
        for field in NUMBER_FIELDS:
            try:
                float(status.get(field, NO_NUMBER))
            except (TypeError, ValueError):
                return True
        return False
    if check == CHECK_SYMBOL:
        return not isinstance(status.get("symbol", NO_BOT_ID) or NO_BOT_ID, str)
    if check == CHECK_STATE:
        return not isinstance(status.get("state", NO_BOT_ID) or NO_BOT_ID, str)
    return False


def refusing_check(status: dict, kind: str) -> Optional[tuple]:
    """The first check one bot record fails in one table, and its refusal."""
    for check, refusal in ROW_CHECKS[kind]:
        if check_refuses(status, check):
            return (check, refusal)
    return None


def bot_command_branch(command: Any) -> str:
    """The ``BOT_COMMAND_BRANCHES`` entry equal to *command*, or ``NO_BRANCH``."""
    return str(command) if command in BOT_COMMAND_BRANCHES else NO_BRANCH


def bot_command_line(
    route: str, command: Any, venue: Optional[str], branch: str
) -> str:
    """The line ``MainWindow._on_bot_command`` logs, headed ``BOT_COMMAND_NO_BRANCH`` where *venue* or *branch* is absent."""
    if venue is None:
        return BOT_COMMAND_NO_BOT_FORMAT.format(
            head=BOT_COMMAND_NO_BRANCH, command=command, route=route
        )
    if branch == NO_BRANCH:
        return BOT_COMMAND_UNANSWERED_FORMAT.format(
            head=BOT_COMMAND_NO_BRANCH, command=command, route=route, venue=venue
        )
    return BOT_COMMAND_RUNS_FORMAT.format(
        head=BOT_COMMAND, command=command, route=route, branch=branch, venue=venue
    )


def live_page_command_line(
    command: Any, shift_held: Any, venue: str, outcome: Any
) -> str:
    """The line ``TradingTabReact.run_press`` logs once the page answers *command*, naming *outcome* from ``COMMAND_OUTCOMES``."""
    head = (
        LIVE_PAGE_COMMAND
        if outcome in DELIVERED_OUTCOMES
        else LIVE_PAGE_COMMAND_DROPPED
    )
    return LIVE_PAGE_COMMAND_FORMAT.format(
        head=head,
        command=command,
        shift=SHIFT_DOWN_TEXT if shift_held else SHIFT_UP_TEXT,
        venue=venue,
        outcome=COMMAND_OUTCOMES.get(outcome, NO_OUTCOME_TEXT),
    )


class HostedTableModel:
    """One of the two bot tables, as far as this screen reads it.

    ``update_bots`` rewrites every row from one list of bot records and
    puts the highlight back on the bot it was on. A record the table
    cannot draw stops the rewrite where the shipped table stops, leaving
    the rows written so far and the rows the previous list left behind.
    """

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.bot_ids: list = []
        self.drawn: list = []
        self.current_row = NO_SELECTION_ROW
        self.current_column = NO_SELECTION_ROW
        self.has_selection = False
        self.signals_blocked = False
        self.calls: list = []

    def row_count(self) -> int:
        """How many rows the table holds, drawn or blank."""
        return len(self.drawn)

    def set_row_count(self, count: int) -> None:
        """Grow the table with blank rows, or drop the rows past `count`."""
        while len(self.drawn) > count:
            self.drawn.pop()
        while len(self.drawn) < count:
            self.drawn.append(False)

    def drawn_rows(self) -> int:
        """How many rows really carry a bot rather than sitting blank."""
        return sum(1 for found in self.drawn if found)

    def get_selected_bot_id(self) -> str:
        """The bot under the highlight, or nothing when no row is highlighted."""
        if not self.has_selection:
            return NO_SELECTION_BOT_ID
        if not 0 <= self.current_row < len(self.bot_ids):
            return NO_SELECTION_BOT_ID
        return self.bot_ids[self.current_row]

    def selected_items(self) -> bool:
        """Whether any row is highlighted."""
        return self.has_selection

    def select_row(self, row: int) -> None:
        """Put the highlight on one row."""
        self.current_row = row
        self.has_selection = 0 <= row < len(self.drawn) and self.drawn[row]

    def clear_selection(self) -> None:
        """Take the highlight off every row."""
        self.has_selection = False

    def set_current_cell(self, row: int, column: int) -> None:
        """Move the focus the highlight is anchored to."""
        self.current_row = row
        self.current_column = column
        if row == NO_SELECTION_ROW:
            self.has_selection = False

    def block_signals(self, blocked: bool) -> bool:
        """Stop or restart this table telling the screen its highlight moved."""
        was = self.signals_blocked
        self.signals_blocked = blocked
        return was

    def update_bots(self, statuses: list) -> None:
        """Rewrite every row from one list of bot records."""
        selected_before = self.get_selected_bot_id()
        self.set_row_count(len(statuses))
        self.bot_ids = []
        for row, status in enumerate(statuses):
            self.bot_ids.append(status.get("bot_id", NO_BOT_ID))
            found = refusing_check(status, self.kind)
            if found is not None:
                check, refusal = found
                if check not in CHECKS_BEFORE_FIRST_CELL:
                    self.drawn[row] = True
                self.calls.append([ROW_REFUSED, self.kind, refusal])
                raise REFUSAL_TYPES[refusal](refusal)
            self.drawn[row] = True
        self.reanchor(selected_before)

    def reanchor(self, previous_bot_id: str) -> None:
        """Put the highlight back on the bot it was on, not on its row."""
        if not previous_bot_id:
            return
        if self.get_selected_bot_id() == previous_bot_id:
            return
        target = None
        for row, bot_id in enumerate(self.bot_ids):
            if bot_id == previous_bot_id:
                target = row
                break
        if target is not None and not self.drawn[target]:
            target = None
        was = self.block_signals(True)
        try:
            self.clear_selection()
            if target is None:
                self.set_current_cell(NO_SELECTION_ROW, 0)
            else:
                self.set_current_cell(target, 0)
                self.select_row(target)
        finally:
            self.block_signals(was)


class ExchangeTabModel:
    """One exchange screen: its header, its two tables and its command bar.

    ``update_bots`` routes one fleet list to the two tables and shows or
    hides each section. ``cmd`` sends one of the five commands to the bot
    the operator highlighted. ``on_global_privacy_clicked`` flips every
    registered mask at once. Every step is appended to ``calls``, and
    every check the screen makes on itself is appended to ``pins``.
    """

    def __init__(
        self,
        exchange_id: str,
        exchange_name: str,
        on_new_bot=None,
        on_bot_clicked=None,
        on_bot_cmd=None,
        on_bot_fire=None,
        status_log=None,
        news_ticker_factory=None,
        pool_reader=None,
        window_refresh=None,
        on_fleet_cmd=None,
        rate_reader=None,
        asset_class=None,
        on_add_exchange=None,
        on_new_fleet=None,
    ) -> None:
        from .asset_class_surface import normalise

        self.exchange_id = exchange_id
        self.exchange_name = exchange_name
        self.asset_class = normalise(asset_class)
        self.on_add_exchange = on_add_exchange
        self.add_exchange_asks: list = []
        self.on_new_fleet = on_new_fleet
        self.new_fleet_asks: list = []
        self.on_new_bot = on_new_bot
        self.on_bot_clicked = on_bot_clicked
        self.on_bot_cmd = on_bot_cmd
        self.on_fleet_cmd = on_fleet_cmd
        self.on_bot_fire = on_bot_fire
        self.status_log = status_log
        self.news_ticker_factory = news_ticker_factory
        self.pool_reader = pool_reader
        self.rate_reader = rate_reader
        self.window_refresh = window_refresh
        self.calls: list = []
        self.pins: list = []
        self.logged: list = []
        self.new_bot_asks: list = []
        self.bot_opens: list = []
        self.commands_sent: list = []
        self.fleet_commands_sent: list = []
        self.privacy_label_text = PRIVACY_LABEL_OFF
        self.privacy_style_sheet = PRIVACY_STYLE_OFF
        self.pull_rate_label_text = PULL_RATE_INITIAL_TEXT
        self.pool_stopped_label_text = NO_POOL_STOP_TEXT
        self.access_wait_label_text = NO_ACCESS_WAIT_TEXT
        self.news_ticker = None
        self.news_ticker_started = 0
        self.header_stretch = False
        self.scrum_section_visible = False
        self.extractor_section_visible = False
        self.scrum_table = HostedTableModel(TABLE_SCRUMMING)
        self.extractor_table = HostedTableModel(TABLE_EXTRACTOR)
        self.last_clicked_table = DEFAULT_TABLE
        self.bot_wizard = None
        self.build_news_ticker()
        self.refresh_privacy_mode_btn_style()
        self.calls.append([TAB_BUILT, exchange_id])

    def build_news_ticker(self) -> None:
        """Put the news strip ahead of ``ADD_EXCHANGE_LABEL`` and ``ADD_BOT_LABEL``, or plain space when it cannot be built."""
        if self.news_ticker_factory is None:
            self.header_stretch = True
            self.calls.append([HEADER_STRETCH_ADDED])
            return
        try:
            self.news_ticker = self.news_ticker_factory()
            self.news_ticker_started += 1
        except Exception as exc:
            logger.debug(NEWS_TICKER_FAILED_LOG, exc)
            self.news_ticker = None
            self.header_stretch = True
            self.calls.append([NEWS_TICKER_FAILED, type(exc).__name__])
            self.calls.append([HEADER_STRETCH_ADDED])
            return
        self.calls.append([NEWS_TICKER_ADDED, NEWS_TICKER_STRETCH])

    def on_new_bot_clicked(self) -> None:
        """Ask the window for a new bot on this exchange.

        Keeps whatever ``on_new_bot`` answers in ``bot_wizard``, which is
        the module the screen holds a space for while the wizard is open.
        """
        if not self.on_new_bot:
            return
        self.new_bot_asks.append(self.exchange_id)
        self.calls.append([NEW_BOT_ASKED, self.exchange_id])
        self.bot_wizard = self.on_new_bot(self.exchange_id)

    def on_new_fleet_clicked(self) -> None:
        """Ask the window, through ``on_new_fleet``, for the fleet menu on this exchange."""
        if not self.on_new_fleet:
            return
        self.new_fleet_asks.append(self.exchange_id)
        self.calls.append([NEW_FLEET_ASKED, self.exchange_id])
        self.on_new_fleet(self.exchange_id)

    def on_add_exchange_clicked(self) -> None:
        """Ask the window, through ``on_add_exchange``, to add a venue of ``asset_class``."""
        if not self.on_add_exchange:
            return
        self.add_exchange_asks.append(self.asset_class)
        self.calls.append([ADD_EXCHANGE_ASKED, self.asset_class])
        self.on_add_exchange()

    def close_bot_wizard(self) -> None:
        """Drop the wizard, so the screen keeps no space for it."""
        if self.bot_wizard is None:
            return
        self.bot_wizard = None
        self.calls.append([BOT_WIZARD_CLOSED, self.exchange_id])

    def update_pull_rate_label(self) -> None:
        """Rewrite the data-pool freshness line and the stop line above the
        bot tables.

        An unreadable pool leaves both lines carrying the words they already
        show, so a venue whose report cannot be read does not clear a stop the
        previous tick reported.
        """
        try:
            summary = self.pool_reader() if self.pool_reader else None
        except Exception:
            self.calls.append([PULL_RATE_UNREADABLE])
            return
        if summary is None:
            self.calls.append([PULL_RATE_UNREADABLE])
            return
        self.pull_rate_label_text = pull_rate_text(summary)
        self.pool_stopped_label_text = pool_stopped_words(
            self.exchange_name,
            summary.get("freshest_age_s"),
            self._venue_call_rate(),
        )
        self.calls.append([PULL_RATE_WRITTEN, self.pull_rate_label_text])
        self.calls.append([POOL_STOPPED_WRITTEN, self.pool_stopped_label_text])

    def _venue_call_rate(self) -> float:
        """This venue's calls per minute, or zero when no reader is wired."""
        if not self.rate_reader:
            return NO_CALL_RATE
        try:
            return float(self.rate_reader())
        except Exception:
            return NO_CALL_RATE

    def scrum_clicked(self, bot_id: str) -> None:
        """A Detail button on the Scrumming table was pressed."""
        self.last_clicked_table = TABLE_SCRUMMING
        self.bot_opens.append(bot_id)
        self.calls.append([BOT_OPENED, TABLE_SCRUMMING])
        if self.on_bot_clicked:
            self.on_bot_clicked(bot_id)

    def extractor_clicked(self, bot_id: str) -> None:
        """A Detail button on the Extractor table was pressed."""
        self.last_clicked_table = TABLE_EXTRACTOR
        self.bot_opens.append(bot_id)
        self.calls.append([BOT_OPENED, TABLE_EXTRACTOR])
        if self.on_bot_clicked:
            self.on_bot_clicked(bot_id)

    def on_scrum_selection_changed(self) -> None:
        """A Scrumming row was highlighted, so the Extractor one is cleared."""
        if not self.scrum_table.selected_items():
            return
        self.last_clicked_table = TABLE_SCRUMMING
        was = self.extractor_table.block_signals(True)
        self.extractor_table.clear_selection()
        self.extractor_table.set_current_cell(NO_SELECTION_ROW, NO_SELECTION_ROW)
        self.extractor_table.block_signals(was)
        self.calls.append([SIBLING_CLEARED, TABLE_EXTRACTOR])

    def on_extractor_selection_changed(self) -> None:
        """An Extractor row was highlighted, so the Scrumming one is cleared."""
        if not self.extractor_table.selected_items():
            return
        self.last_clicked_table = TABLE_EXTRACTOR
        was = self.scrum_table.block_signals(True)
        self.scrum_table.clear_selection()
        self.scrum_table.set_current_cell(NO_SELECTION_ROW, NO_SELECTION_ROW)
        self.scrum_table.block_signals(was)
        self.calls.append([SIBLING_CLEARED, TABLE_SCRUMMING])

    def select_scrum_row(self, row: int) -> None:
        """Highlight one Scrumming row the way an operator click does."""
        self.scrum_table.select_row(row)
        self.on_scrum_selection_changed()

    def select_extractor_row(self, row: int) -> None:
        """Highlight one Extractor row the way an operator click does."""
        self.extractor_table.select_row(row)
        self.on_extractor_selection_changed()

    def hold_scrum_bot(self, bot_id: str) -> str:
        """Put ``scrum_table`` on ``bot_id`` and answer the bot it then holds.

        ``cmd`` reads ``scrum_table``; a page's row press reaches the host's
        own drawn table, so the host hands the bot it holds over here.
        """
        table = self.scrum_table
        wanted = str(bot_id or NO_SELECTION_BOT_ID)
        row = (
            table.bot_ids.index(wanted) if wanted in table.bot_ids else NO_SELECTION_ROW
        )
        was = table.block_signals(True)
        try:
            table.clear_selection()
            table.set_current_cell(row, 0)
            if row != NO_SELECTION_ROW:
                table.select_row(row)
        finally:
            table.block_signals(was)
        self.calls.append([SCRUM_BOT_HELD, row])
        return table.get_selected_bot_id()

    def update_bots(self, statuses: list) -> None:
        """Write ``access_wait_words``, route one fleet list to the two tables and show or hide each section."""
        self.access_wait_label_text = access_wait_words(self.exchange_name, statuses)
        self.calls.append([ACCESS_WAIT_WRITTEN, self.access_wait_label_text])
        selected_before = (
            self.scrum_table.get_selected_bot_id(),
            self.extractor_table.get_selected_bot_id(),
        )
        scrum_statuses = statuses_for(statuses, MODE_SCRUMMING)
        extractor_statuses = statuses_for(statuses, MODE_EXTRACTOR)
        self.scrum_table.update_bots(scrum_statuses)
        self.extractor_table.update_bots(extractor_statuses)
        self.scrum_section_visible = bool(scrum_statuses)
        self.extractor_section_visible = bool(extractor_statuses)
        self.calls.append([ROUTED, len(scrum_statuses), len(extractor_statuses)])
        self.calls.append(
            [SECTIONS_SHOWN, self.scrum_section_visible, self.extractor_section_visible]
        )
        scrum_drawn = self.scrum_table.drawn_rows()
        extractor_drawn = self.extractor_table.drawn_rows()
        selected_after = (
            self.scrum_table.get_selected_bot_id(),
            self.extractor_table.get_selected_bot_id(),
        )
        moved = [
            bool(was and now and was != now)
            for was, now in zip(selected_before, selected_after)
        ]
        self.pins.append(
            {
                "name": PIN_EVERY_BOT_DRAWN,
                "actual": scrum_drawn + extractor_drawn,
                "expected": len(statuses),
                "every": REFRESH_EVERY_S,
                "instance": self.exchange_id,
                "context": {
                    "exchange": self.exchange_id,
                    "scrumming_rows": scrum_drawn,
                    "extractor_rows": extractor_drawn,
                    "routed_scrumming": len(scrum_statuses),
                    "routed_extractor": len(extractor_statuses),
                },
            }
        )
        self.pins.append(
            {
                "name": PIN_SELECTION_SURVIVES,
                "actual": sum(moved),
                "expected": NO_SELECTION_MOVED,
                "every": REFRESH_EVERY_S,
                "instance": self.exchange_id,
                "context": {
                    "exchange": self.exchange_id,
                    "scrumming_selection_moved": moved[0],
                    "extractor_selection_moved": moved[1],
                    "selections_before": sum(1 for found in selected_before if found),
                    "selections_after": sum(1 for found in selected_after if found),
                    "preferred_table": self.last_clicked_table,
                    "scrumming_rows": scrum_drawn,
                    "extractor_rows": extractor_drawn,
                },
            }
        )

    def cmd(self, command: str, shift_held: bool = False) -> str:
        """Send one command to the bot the operator highlighted, and answer its ``COMMAND_OUTCOMES`` tag.

        ``shift_held`` sends the whole fleet the all-bots form of ``command``
        from ``FLEET_COMMANDS`` instead, which needs no highlighted bot.
        """
        if shift_held and command in FLEET_COMMANDS:
            return self.fleet_cmd(FLEET_COMMANDS[command][1])
        if self.last_clicked_table == TABLE_EXTRACTOR:
            bot_id = self.extractor_table.get_selected_bot_id()
            if not bot_id:
                bot_id = self.scrum_table.get_selected_bot_id()
        else:
            bot_id = self.scrum_table.get_selected_bot_id()
            if not bot_id:
                bot_id = self.extractor_table.get_selected_bot_id()
        if not bot_id:
            if self.status_log:
                self.logged.append([SELECT_FIRST_MESSAGE, SELECT_FIRST_LEVEL])
                self.status_log.log(SELECT_FIRST_MESSAGE, SELECT_FIRST_LEVEL)
            self.calls.append([COMMAND_REFUSED, command])
            return COMMAND_REFUSED
        chosen = self.last_clicked_table
        scrum_selected = self.scrum_table.get_selected_bot_id()
        extractor_selected = self.extractor_table.get_selected_bot_id()
        if chosen == TABLE_EXTRACTOR:
            came_from = (
                TABLE_EXTRACTOR
                if bot_id == extractor_selected
                else TABLE_SCRUMMING if bot_id == scrum_selected else TABLE_NEITHER
            )
        else:
            came_from = (
                TABLE_SCRUMMING
                if bot_id == scrum_selected
                else TABLE_EXTRACTOR if bot_id == extractor_selected else TABLE_NEITHER
            )
        self.pins.append(
            {
                "name": PIN_COMMAND_ROUTED,
                "actual": came_from,
                "expected": chosen,
                "every": NO_EVERY,
                "instance": None,
                "context": {
                    "exchange": self.exchange_id,
                    "command": command,
                    "scrumming_selected": bool(scrum_selected),
                    "extractor_selected": bool(extractor_selected),
                    "fell_back": came_from != chosen,
                },
            }
        )
        if not self.on_bot_cmd:
            return COMMAND_UNWIRED
        self.commands_sent.append([bot_id, command])
        self.calls.append([COMMAND_SENT, command, came_from])
        self.on_bot_cmd(bot_id, command)
        return COMMAND_SENT

    def fleet_cmd(self, fleet_command: str) -> str:
        """Send one all-bots command to ``on_fleet_cmd``, which the window
        answers over every held bot, and answer its ``COMMAND_OUTCOMES`` tag."""
        self.calls.append([FLEET_COMMAND_SENT, fleet_command])
        if not self.on_fleet_cmd:
            return COMMAND_UNWIRED
        self.fleet_commands_sent.append(fleet_command)
        self.on_fleet_cmd(fleet_command)
        return FLEET_COMMAND_SENT

    def on_global_privacy_clicked(self) -> None:
        """Flip every registered privacy mask in one shot."""
        try:
            any_revealed = flip_privacy_masks()
        except Exception:
            self.calls.append([PRIVACY_UNREADABLE])
            return
        self.calls.append([PRIVACY_FLIPPED, bool(any_revealed)])
        try:
            registry = get_privacy_mask_registry()
            field_ids = registry.known_field_ids()
            state = registry.to_dict()
            applied = sum(
                1
                for field_id in field_ids
                if bool(state.get(field_id, False)) is bool(any_revealed)
            )
            self.pins.append(
                {
                    "name": PIN_PRIVACY_APPLIED,
                    "actual": applied,
                    "expected": len(field_ids),
                    "every": NO_EVERY,
                    "instance": None,
                    "context": {
                        "exchange": self.exchange_id,
                        "masking": bool(any_revealed),
                        "fields_declared": len(field_ids),
                        "fields_left_behind": len(field_ids) - applied,
                    },
                }
            )
        except Exception:
            self.calls.append([PIN_UNRECORDED, PIN_PRIVACY_APPLIED])
        self.refresh_privacy_mode_btn_style()
        try:
            registry = get_privacy_mask_registry()
            shown_on = PRIVACY_LABEL_ON.endswith("ON") and "ON" in (
                self.privacy_label_text
            )
            field_ids = registry.known_field_ids()
            state = registry.to_dict()
            all_masked = all(bool(state.get(field_id, False)) for field_id in field_ids)
            self.pins.append(
                {
                    "name": PIN_PRIVACY_BUTTON,
                    "actual": shown_on,
                    "expected": all_masked,
                    "every": NO_EVERY,
                    "instance": None,
                    "context": {
                        "exchange": self.exchange_id,
                        "masking": bool(any_revealed),
                        "fields_declared": len(field_ids),
                    },
                }
            )
        except Exception:
            self.calls.append([PIN_UNRECORDED, PIN_PRIVACY_BUTTON])
        try:
            if self.window_refresh is not None:
                self.window_refresh()
                self.calls.append([WINDOW_REFRESHED])
            else:
                self.calls.append([WINDOW_UNREACHABLE])
        except Exception:
            self.calls.append([WINDOW_UNREACHABLE])

    def refresh_privacy_mode_btn_style(self) -> None:
        """Rewrite the Privacy Mode button from ``all_fields_masked``."""
        all_masked = all_fields_masked()
        self.privacy_label_text = privacy_label(all_masked)
        self.privacy_style_sheet = privacy_style(all_masked)
        self.calls.append([PRIVACY_RESTYLED, all_masked])


PANE_MODEL: Optional[ExchangeTabModel] = None

PANE_MODELS: Dict[str, ExchangeTabModel] = {}


def react_news_ticker() -> str:
    """The module that draws the news strip, as ``build_news_ticker`` reads it.

    ``ExchangeTabModel`` calls this as its ``news_ticker_factory``, so
    ``news_ticker`` is set and the header keeps the strip's space.
    """
    return NEWS_TICKER_MODULE


def react_bot_wizard(exchange_id: str) -> str:
    """The module that draws the Create Auto Trader wizard for ``exchange_id``.

    ``ExchangeTabModel`` calls this as its ``on_new_bot``, so
    ``on_new_bot_clicked`` puts the module name in ``bot_wizard``.
    """
    return BOT_WIZARD_MODULE


def screen(exchange_id: str, exchange_name: str) -> ExchangeTabModel:
    """One ``ExchangeTabModel`` wired to ``react_news_ticker``.

    ``pane_model``, ``pane_model_for`` and ``view_model`` all build through
    here, so every screen the bridge serves carries the news strip and
    opens the wizard ``react_bot_wizard`` names.
    """
    return ExchangeTabModel(
        exchange_id,
        exchange_name,
        news_ticker_factory=react_news_ticker,
        on_new_bot=react_bot_wizard,
    )


def pane_model() -> ExchangeTabModel:
    """The one screen the bridge keeps between calls.

    Built on the first request, never at import: building one reads the
    privacy register, and the register reads the operator's settings
    file the first time anything asks for it.
    """
    global PANE_MODEL
    if PANE_MODEL is None:
        PANE_MODEL = screen(DEFAULT_EXCHANGE_ID, DEFAULT_EXCHANGE_NAME)
    return PANE_MODEL


def pane_model_for(exchange_id: str, exchange_name: str) -> ExchangeTabModel:
    """The screen ``PANE_MODELS`` keeps for one exchange.

    One ``ExchangeTabModel`` per exchange id, so two screens on the same
    page do not share a selection, a privacy state or a table.
    """
    held = PANE_MODELS.get(exchange_id)
    if held is None:
        held = screen(exchange_id, exchange_name)
        PANE_MODELS[exchange_id] = held
    return held


def table_view(table: HostedTableModel) -> dict:
    """One hosted table as the screen reads it."""
    return {
        "kind": table.kind,
        "bot_ids": list(table.bot_ids),
        "drawn": list(table.drawn),
        "row_count": table.row_count(),
        "drawn_rows": table.drawn_rows(),
        "current_row": table.current_row,
        "current_column": table.current_column,
        "has_selection": table.has_selection,
        "selected_bot_id": table.get_selected_bot_id(),
        "signals_blocked": table.signals_blocked,
        "calls": [list(call) for call in table.calls],
    }


def build_view_model(model: ExchangeTabModel) -> dict:
    """Return the whole surface state as one serialisable dict."""
    from .asset_class_surface import add_exchange_enabled, add_exchange_tooltip

    return {
        "method": METHOD,
        "accessible_name": ACCESSIBLE_NAME,
        "exchange_id": model.exchange_id,
        "exchange_name": model.exchange_name,
        "privacy_label": model.privacy_label_text,
        "privacy_label_on": PRIVACY_LABEL_ON,
        "privacy_label_off": PRIVACY_LABEL_OFF,
        "privacy_tooltip": PRIVACY_TOOLTIP,
        "privacy_style": model.privacy_style_sheet,
        "privacy_style_on": PRIVACY_STYLE_ON,
        "privacy_style_off": PRIVACY_STYLE_OFF,
        "privacy_focus_policy": PRIVACY_FOCUS_POLICY,
        "privacy_focusable": PRIVACY_FOCUSABLE,
        "news_ticker_stretch": NEWS_TICKER_STRETCH,
        "news_ticker_module": NEWS_TICKER_MODULE,
        "news_ticker_failed_log": NEWS_TICKER_FAILED_LOG,
        "news_ticker_built": model.news_ticker is not None,
        "news_ticker_started": model.news_ticker_started,
        "header_stretch": model.header_stretch,
        "asset_class": model.asset_class,
        "add_button_style": add_button_style(model.asset_class),
        "add_exchange_label": ADD_EXCHANGE_LABEL,
        "add_exchange_tooltip": add_exchange_tooltip(model.asset_class),
        "add_exchange_enabled": add_exchange_enabled(model.asset_class),
        "add_exchange_asks": list(model.add_exchange_asks),
        "add_exchange_param": ADD_EXCHANGE_PARAM,
        "add_bot_label": ADD_BOT_LABEL,
        "add_bot_tooltip": ADD_BOT_TOOLTIP,
        "add_bot_accent": ADD_BOT_ACCENT,
        "add_fleet_label": ADD_FLEET_LABEL,
        "add_fleet_tooltip": ADD_FLEET_TOOLTIP,
        "new_fleet_asks": list(model.new_fleet_asks),
        "new_fleet_param": NEW_FLEET_PARAM,
        "new_bot_asks": list(model.new_bot_asks),
        "bot_wizard_module": BOT_WIZARD_MODULE,
        "bot_wizard_open": model.bot_wizard is not None,
        "bot_wizard_stretch": BOT_WIZARD_STRETCH,
        "pull_rate_text": model.pull_rate_label_text,
        "pool_stopped_text": model.pool_stopped_label_text,
        "pool_stopped_shown": bool(model.pool_stopped_label_text),
        "pool_stopped_style": POOL_STOPPED_STYLE,
        "pool_stopped_tooltip": POOL_STOPPED_TOOLTIP,
        "access_wait_text": model.access_wait_label_text,
        "access_wait_shown": bool(model.access_wait_label_text),
        "access_wait_style": ACCESS_WAIT_STYLE,
        "access_wait_tooltip": ACCESS_WAIT_TOOLTIP,
        "pull_rate_initial_text": PULL_RATE_INITIAL_TEXT,
        "pull_rate_style": PULL_RATE_STYLE,
        "pull_rate_tooltip": PULL_RATE_TOOLTIP,
        "pull_rate_interval_ms": PULL_RATE_INTERVAL_MS,
        "pull_rate_idle_text": PULL_RATE_IDLE_TEXT,
        "pull_rate_awaiting_format": PULL_RATE_AWAITING_FORMAT,
        "pull_rate_full_format": PULL_RATE_FULL_FORMAT,
        "percent_scale": PERCENT_SCALE,
        "no_slots": NO_SLOTS,
        "no_hits": NO_HITS,
        "scrum_table_stretch": SCRUM_TABLE_STRETCH,
        "extractor_table_stretch": EXTRACTOR_TABLE_STRETCH,
        "scrum_section_label": SCRUM_SECTION_LABEL,
        "scrum_section_style": SCRUM_SECTION_STYLE,
        "scrum_section_visible": model.scrum_section_visible,
        "extractor_section_label": EXTRACTOR_SECTION_LABEL,
        "extractor_section_style": EXTRACTOR_SECTION_STYLE,
        "extractor_section_visible": model.extractor_section_visible,
        "command_buttons": [list(pair) for pair in COMMAND_BUTTONS],
        "command_tooltips": dict(COMMAND_TOOLTIPS),
        "danger_command_label": DANGER_COMMAND_LABEL,
        "fleet_commands": {key: list(pair) for key, pair in FLEET_COMMANDS.items()},
        "commands_sent": [list(sent) for sent in model.commands_sent],
        "fleet_commands_sent": list(model.fleet_commands_sent),
        "scrum_table": table_view(model.scrum_table),
        "extractor_table": table_view(model.extractor_table),
        "last_clicked_table": model.last_clicked_table,
        "default_table": DEFAULT_TABLE,
        "table_scrumming": TABLE_SCRUMMING,
        "table_extractor": TABLE_EXTRACTOR,
        "table_neither": TABLE_NEITHER,
        "mode_scrumming": MODE_SCRUMMING,
        "mode_extractor": MODE_EXTRACTOR,
        "no_mode": NO_MODE,
        "default_exchange_id": DEFAULT_EXCHANGE_ID,
        "default_exchange_name": DEFAULT_EXCHANGE_NAME,
        "no_selection_row": NO_SELECTION_ROW,
        "no_selection_bot_id": NO_SELECTION_BOT_ID,
        "no_bot_id": NO_BOT_ID,
        "no_number": NO_NUMBER,
        "select_first_message": SELECT_FIRST_MESSAGE,
        "select_first_level": SELECT_FIRST_LEVEL,
        "logged": [list(line) for line in model.logged],
        "bot_opens": list(model.bot_opens),
        "pins": [dict(pin) for pin in model.pins],
        "pin_command_routed": PIN_COMMAND_ROUTED,
        "pin_every_bot_drawn": PIN_EVERY_BOT_DRAWN,
        "pin_selection_survives": PIN_SELECTION_SURVIVES,
        "pin_privacy_applied": PIN_PRIVACY_APPLIED,
        "pin_privacy_button": PIN_PRIVACY_BUTTON,
        "refresh_every_s": REFRESH_EVERY_S,
        "no_every": NO_EVERY,
        "no_selection_moved": NO_SELECTION_MOVED,
        "row_checks": {
            kind: [list(pair) for pair in checks] for kind, checks in ROW_CHECKS.items()
        },
        "checks_before_first_cell": list(CHECKS_BEFORE_FIRST_CELL),
        "number_fields": list(NUMBER_FIELDS),
        "check_stats": CHECK_STATS,
        "check_numbers": CHECK_NUMBERS,
        "check_symbol": CHECK_SYMBOL,
        "check_state": CHECK_STATE,
        "refusal_types": sorted(REFUSAL_TYPES),
        "skin": dict(SKIN),
        "style_sheet": STYLE_SHEET,
        "timers": dict(TIMERS),
        "timer_delays_ms": list(TIMER_DELAYS_MS),
        "bus_topics": list(BUS_TOPICS),
        "actions": dict(ACTIONS),
        "reset_param": RESET_PARAM,
        "scrum_table_exchange_param": SCRUM_TABLE_EXCHANGE_PARAM,
        "extractor_table_exchange_param": EXTRACTOR_TABLE_EXCHANGE_PARAM,
        "exchange_id_param": EXCHANGE_ID_PARAM,
        "exchange_name_param": EXCHANGE_NAME_PARAM,
        "statuses_param": STATUSES_PARAM,
        "pool_summary_param": POOL_SUMMARY_PARAM,
        "select_scrum_param": SELECT_SCRUM_PARAM,
        "select_extractor_param": SELECT_EXTRACTOR_PARAM,
        "pull_rate_param": PULL_RATE_PARAM,
        "command_param": COMMAND_PARAM,
        "shift_param": SHIFT_PARAM,
        "new_bot_param": NEW_BOT_PARAM,
        "close_bot_wizard_param": CLOSE_BOT_WIZARD_PARAM,
        "privacy_param": PRIVACY_PARAM,
        "logger_name": LOGGER_NAME,
        "calls": [list(call) for call in model.calls],
    }


def drive(model: ExchangeTabModel, params: dict) -> dict:
    """Apply one request to ``model``, reading each ``*_PARAM`` field.

    ``view_model`` and ``live_view_model`` both run their request here.
    """
    statuses = params.get(STATUSES_PARAM)
    if statuses is not None:
        model.update_bots(statuses)
    if params.get(SELECT_SCRUM_PARAM) is not None:
        model.select_scrum_row(params[SELECT_SCRUM_PARAM])
    if params.get(SELECT_EXTRACTOR_PARAM) is not None:
        model.select_extractor_row(params[SELECT_EXTRACTOR_PARAM])
    if params.get(POOL_SUMMARY_PARAM) is not None:
        summary = params[POOL_SUMMARY_PARAM]
        model.pool_reader = lambda: summary
        model.update_pull_rate_label()
    if params.get(PULL_RATE_PARAM, False):
        model.update_pull_rate_label()
    if params.get(COMMAND_PARAM) is not None:
        model.cmd(params[COMMAND_PARAM], bool(params.get(SHIFT_PARAM, False)))
    if params.get(NEW_BOT_PARAM, False):
        model.on_new_bot_clicked()
    if params.get(NEW_FLEET_PARAM, False):
        model.on_new_fleet_clicked()
    if params.get(ADD_EXCHANGE_PARAM, False):
        model.on_add_exchange_clicked()
    if params.get(CLOSE_BOT_WIZARD_PARAM, False):
        model.close_bot_wizard()
    if params.get(PRIVACY_PARAM, False):
        model.on_global_privacy_clicked()
    return build_view_model(model)


def requested_venue(params: Any) -> tuple:
    """The venue id and name one request names, empty where it names none, the name falling back to the id."""
    asked = params if isinstance(params, dict) else {}
    exchange_id = str(asked.get(EXCHANGE_ID_PARAM) or DEFAULT_EXCHANGE_ID)
    return exchange_id, str(asked.get(EXCHANGE_NAME_PARAM) or exchange_id)


def view_model(params: dict) -> dict:
    """Bridge handler reading each request field a ``*_PARAM`` constant names."""
    global PANE_MODEL
    if params.get(RESET_PARAM, False):
        PANE_MODEL = screen(*requested_venue(params))
    return drive(pane_model(), params)


def live_view_model(params: dict, live: Any) -> dict:
    """Build the screen ``requested_venue`` names from the running fleet.

    ``live.bot_manager.list_bots_by_exchange`` lists the bots of a named venue
    alone, marked by ``mark_api_access``; ``view_model`` answers while no manager
    is bound.
    """
    manager = getattr(live, "bot_manager", None)
    if manager is None or not hasattr(manager, "list_bots_by_exchange"):
        return view_model(params)
    asked = dict(params or {})
    exchange_id, exchange_name = requested_venue(asked)
    if asked.pop(RESET_PARAM, False):
        PANE_MODELS.pop(exchange_id, None)
    if asked.get(STATUSES_PARAM) is None:
        statuses = (
            list(manager.list_bots_by_exchange(exchange_id)) if exchange_id else []
        )
        settings = getattr(live, "settings_manager", None)
        if settings is not None:
            from ...exchange.api_access import mark_api_access

            statuses = mark_api_access(statuses, settings)
        asked[STATUSES_PARAM] = statuses
    return drive(pane_model_for(exchange_id, exchange_name), asked)


def bind_live(live: Any) -> Any:
    """Return an ``exchange_tab.state`` handler reading ``live``.

    ``build_registry`` calls this when the running program serves the bridge.
    """

    def handler(params: dict) -> dict:
        return live_view_model(params or {}, live)

    return handler
