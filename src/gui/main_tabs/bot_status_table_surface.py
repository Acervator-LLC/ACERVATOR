"""bot_status_table_surface.py -- the scrumming-bot dashboard table.

Describes the table the operator's running bots are listed in. Ten
columns per bot: the target asset's logo, its pair, what its holdings
are worth at the exchange's own price, how many trades it has done, the
target balance in dollars and restated in BTC and in ETH, the Ammo
figure that says how far the position sits from that target, a Manual
Fire button and a Detail button.

The logo cell opens its asset's own organisation in the system browser
when it is clicked, and ``opening_address`` refuses any address that is
not https with a host. A cell whose asset resolves no address is not a
link and its tooltip says so.

The Symbol cell carries the state colour and names the mode and the
state in its tooltip. The Current Position Value cell is blank whenever
no fresh exchange price exists, and its tooltip names what is missing;
it never falls back to a last-known figure or to a ledger value.

Every column header wraps its own label inside its own column's width,
and a maskable column carries one dot centred beneath that label, which
the operator clicks to hide or show the column. The Fire button changes
its colour, its border and its tooltip with what the engine would do
next, and with the risk controls the bot reports.

``src.core.desktop_bridge`` registers ``view_model`` as the handler for
the ``bot_status_table.state`` method, which is how the Electron
renderer reaches it. Nothing here imports Qt.
"""

from __future__ import annotations

import base64
import logging
import urllib.parse
from typing import Any, Dict, Optional

from ...core.asset_logos import LogoCache, image_extension
from ...core.privacy_mask_registry import get_privacy_mask_registry, mask_or
from ...core.price_age import past_age_limit
from ...core.safe_url import NO_ADDRESS_REASON, openable_url
from ...exchange.crypto_assets import AssetManager
from ...exchange.history_store import TRADES_FILLS_WORDS
from ...exchange.exchange_chart_urls import chart_url
from ...trading.ata_asset_maps import organisation_page
from ...trading.container.config import DETONATION_CONFIDENCE_MIN_DEFAULT
from ...trading.target_bands import (
    ammo_target,
    ammo_units,
    at_target_dust_band,
    manual_fire_dust_band,
)
from .. import design_system as ds
from ..descriptions import DESCRIPTION_WORD_LIMIT, fitted
from .table_cells_surface import (
    NO_TARGET_TEXT,
    POSITION_BLANK_TEXT,
    POSITION_PATHS,
    TableCellsModel,
    magnitude,
    priced_position,
)

logger = logging.getLogger("acervator.gui")

METHOD = "bot_status_table.state"

LOGGER_NAME = "acervator.gui"
SKIP_LOGGER_NAME = __name__

COLUMN_LABELS = (
    "Asset",
    "Symbol",
    "Value",
    TRADES_FILLS_WORDS,
    "Target",
    "Target BTC",
    "Target ETH",
    "Ammo",
    "Fire",
    "",
)

COLUMN_COUNT = len(COLUMN_LABELS)

COLUMN_TOOLTIPS = {
    0: "The asset this bot accumulates. A mark opens its organisation.",
    1: "The trading pair, coloured by this bot's state.",
    2: "What the holdings are worth now, priced from the exchange.",
    3: "Trades, then fills after a slash where they differ.",
    4: "The balance this bot trades against, and its hard cap.",
    5: "Target balance in BTC. Blank when the pair is unlisted.",
    6: "Target balance in ETH. Blank when the pair is unlisted.",
    7: "The distance from Target. Green sells, red buys.",
    8: "Manual Fire — force immediate scrum/fold evaluation on next tick",
    9: "Click for full bot detail and status explanation",
}

FIXED_WIDTHS = {8: ds.TABLE_COL_FIRE_W, 9: ds.TABLE_COL_DETAIL_W}

ACCESSIBLE_NAME = ""

STATE_COLORS = {
    "running": ds.SUCCESS,
    "idle": ds.CARD_METRIC_LABEL,
    "paused": ds.WARNING,
    "error": ds.ERROR,
    "cooldown": ds.WARNING_STRONG,
    "stopped": ds.TEXT_MUTED,
    "starting": ds.STATE_STARTING,
    "held": ds.ERROR,
}

DEFAULT_STATE_COLOR = ds.TEXT_HIGH

PRIVACY_FIELD_BY_COL = {
    0: "bot_table.bot_id",
    1: "bot_table.symbol",
    2: "bot_table.ammo",  # position value reuses the ammo mask
    3: "bot_table.trades",
    4: "bot_table.target",
    5: "bot_table.target",
    6: "bot_table.target",
    7: "bot_table.ammo",
    8: "bot_table.fire",
}

FIRE_COLUMN = 8
DETAIL_COLUMN = 9
BUTTON_COLUMNS = (FIRE_COLUMN, DETAIL_COLUMN)
BOT_ID_COLUMN = 0
SYMBOL_COLUMN = 1
POSITION_VALUE_COLUMN = 2
TRADES_COLUMN = 3
TARGET_COLUMN = 4
TARGET_BTC_COLUMN = 5
TARGET_ETH_COLUMN = 6
AMMO_COLUMN = 7
#: The columns whose figures ``fitted_font_px`` shrinks to fit their cells.
FIT_COLUMNS = (
    POSITION_VALUE_COLUMN,
    TRADES_COLUMN,
    TARGET_COLUMN,
    TARGET_BTC_COLUMN,
    TARGET_ETH_COLUMN,
    AMMO_COLUMN,
)
#: The smallest pixel size ``fitted_font_px`` gives a figure; each digit and mark reads apart at 4.5:1 there.
CELL_MIN_FONT_PX = 9
#: The pixels a fitted figure keeps clear of each cell edge; two or fewer reads as cramped.
CELL_TEXT_PAD_PX = 3

#: The cell field a click on each column opens. A column absent from it opens
#: nothing, and both surfaces read this one map rather than naming a column.
LINK_FIELD_BY_COLUMN: Dict[int, str] = {
    BOT_ID_COLUMN: "link_url",
    SYMBOL_COLUMN: "chart_url",
}

REVEALED_GLYPH = "●"
MASKED_GLYPH = "○"
STATE_MASKED = "MASKED"
STATE_REVEALED = "REVEALED"
HEADER_DOT_TIP_FORMAT = "{field_id}: {state}. Click to {action}."
HEADER_DOT_ACTION_MASK = "mask"
HEADER_DOT_ACTION_REVEAL = "reveal"

HEADER_LABEL_WRAP = False
HEADER_LABEL_FONT_PX = ds.TYPE_SMALL
HEADER_LABEL_MIN_FONT_PX = ds.TYPE_CAPTION
HEADER_DOT_FONT_PX = ds.TYPE_BODY
HEADER_DOT_ROW_PX = ds.TYPE_BODY + ds.SPACE_XS
HEADER_CELL_PAD_PX = ds.SPACE_XXS
HEADER_CELL_GAP_PX = ds.SPACE_XXS
# The skin carries no size, because a Qt style sheet's font-size outranks
# the font a widget is given, and the label's size is chosen per column.
HEADER_LABEL_SKIN = f"color: {ds.MAIN_TABLE_HEADER}; font-weight: bold;"
HEADER_LABEL_SIZE_FORMAT = " font-size: {px}px;"
HEADER_LABEL_STYLE = HEADER_LABEL_SKIN + HEADER_LABEL_SIZE_FORMAT.format(
    px=HEADER_LABEL_FONT_PX
)
HEADER_DOT_STYLE = (
    f"color: {ds.PRIMARY_BRIGHT}; "
    "background: transparent; "
    "border: none; "
    "padding: 0; "
    f"font-size: {HEADER_DOT_FONT_PX}px;"
)

# The mark sits in the header cell's own top-right corner, over the label,
# so neither the wrap nor the dot's centring moves when a column sorts.
HEADER_SORT_MARK_FONT_PX = ds.TYPE_CAPTION
HEADER_SORT_MARK_STYLE = (
    f"color: {ds.PRIMARY_BRIGHT}; "
    "background: transparent; "
    f"font-size: {HEADER_SORT_MARK_FONT_PX}px;"
)
HEADER_SORT_MARK_BOX_PX = ds.TYPE_CAPTION + ds.SPACE_XS

ALIGNMENT = "AlignCenter"
ALIGNMENT_VALUE = 132

MODE_SCRUMMING = "scrumming"
ACTIVE_STATES = ("running", "paused")
UNKNOWN_STATE_TEXT = "UNKNOWN"
MODE_TIP_FORMAT = "Mode: {mode}\nState: {state}"
TOOLTIP_LINE_GAP = "\n"
#: The ``BotContainer.get_status`` key naming why a bot sends no order.
HOLD_REASON_KEY = "hold_reason"
HELD_LINE_FORMAT = "HELD: {cause}."
#: What ``shown_state`` answers for a bot whose ``HOLD_REASON_KEY`` names a hold.
STATE_HELD = "held"
#: The ``BotContainer.get_status`` key naming why a bot's first buy waits.
FIRST_BUY_HOLD_KEY = "first_buy_hold"
FIRST_BUY_LINE_FORMAT = "FIRST BUY WAITS: {cause}."

SKIP_LOG_FORMAT = (
    "BotStatusTable.update_bots received non-scrumming "
    "status (mode=%r bot=%r) — should have been routed "
    "to ExtractorBotTable. Skipping row."
)
SKIP_BOT_ID_LENGTH = 8
SKIP_BOT_ID_MISSING = "?"

ROW_REFUSED_LOG = "Bot table row %d refused for bot %r: %s: %s"

#: The size the first column draws a kept logo at, and the row that fits it.
LOGO_SIZE_PX = 32
#: The room a row keeps above and below its content, ``PM_FocusFrameVMargin``.
ROW_LOGO_MARGIN_PX = 2
ROW_HEIGHT_PX = LOGO_SIZE_PX + 2 * ROW_LOGO_MARGIN_PX

LOGO_TIP_FORMAT = "{asset}, the asset this bot accumulates."
NO_LOGO_TIP_FORMAT = "{asset}. No logo is kept for it yet."
LOGO_DATA_FORMAT = "data:image/{extension};base64,{body}"
LOGO_READ_FAILED_LOG = "Logo read failed for %r: %s: %s"
LOGO_READ_ERRORS = (OSError, ValueError, TypeError)

#: The only scheme ``opening_address`` answers an address for. It narrows
#: ``openable_url``, which allows http as well, and never widens it.
OPENING_SCHEMES: tuple[str, ...] = ("https",)

ORGANISATION_TIP_FORMAT = "Open {host} in default browser: {address}"
NO_ORGANISATION_TIP_FORMAT = "No web address is known, so this mark opens nothing."
#: What a mark's tooltip reads when an address was known and refused.
REFUSED_ORGANISATION_TIP_FORMAT = "{asset} opens nothing: {reason}"
ORGANISATION_READ_FAILED_LOG = "Organisation address read failed for %r: %s: %s"
ORGANISATION_REFUSED_LOG = "Organisation address refused for %r: %s"
OPENING_REFUSED_LOG = "Cell address refused for %r: %s"

#: What ``opening_refusal`` answers for an address carrying no host.
OPENING_NO_HOST_REASON = "the address names no host"
ORGANISATION_READ_ERRORS = (AttributeError, KeyError, TypeError, ValueError)

#: One ``LogoCache`` reader over the kept directory; ``resolve`` is never called.
KEPT_LOGOS = LogoCache()
#: One ``AssetManager`` over the same directory; only ``organisation_url`` is asked.
CRYPTO_RECORDS = AssetManager()
_LOGO_PATHS: Dict[str, str] = {}
_LOGO_DATA: Dict[str, str] = {}
_ORGANISATION_ADDRESSES: Dict[str, str] = {}
_ORGANISATION_REFUSALS: Dict[str, str] = {}

LINK_COLOR = ds.TEXT_INFO_SOFT
LINK_UNDERLINE = True
LINK_TIP_FORMAT = "Open chart on {exchange_id} " "in default browser: {url}"
CHART_URL_SKIPPED_LOG = "Chart-URL decoration skipped: %s: %s"
CHART_OPEN_FAILED_LOG = "Chart URL open failed for %r: %s"
BROWSER_NEW_WINDOW = 2

FIRE_LABEL = "Fire"
#: The word the button carries where ``manual_fire_verdict`` refuses with no hold.
FIRE_LABEL_MANUAL_NOOP = "No Trade"
#: The word the button carries while ``hold_of`` names a hold.
FIRE_LABEL_HELD = "Held"
FIRE_MASK_FIELD = "bot_table.fire"
DETAIL_LABEL = "Detail"
#: Fire and Detail fill their cell, so a row press paints no band around them.
BUTTON_HEIGHT_PX = ROW_HEIGHT_PX
FOCUS_POLICY = "NoFocus"

GLOW_BLUR_RADIUS = 18
GLOW_OFFSET = (0, 0)

FIRE_STYLE_HEAD = "font-size: 10px; padding: 1px 6px; "

FIRE_STYLE_SCRUM_SOLID = (
    FIRE_STYLE_HEAD + f"color: {ds.TEXT_MAX}; font-weight: bold; "
    f"background-color: {ds.MAIN_ALERT_SURFACE}; "
    f"border: 1px solid {ds.ERROR};"
)
FIRE_STYLE_SCRUM_OUTLINE = (
    FIRE_STYLE_HEAD + f"color: {ds.ERROR}; font-weight: bold; "
    "background-color: transparent; "
    f"border: 1px dashed {ds.ERROR};"
)
FIRE_STYLE_FOLD_CEILING = (
    FIRE_STYLE_HEAD + f"color: {ds.TEXT_NEUTRAL}; font-weight: bold; "
    f"background-color: {ds.STATE_ENGAGED_DIM}; "
    f"border: 1px dashed {ds.CARD_METRIC_LABEL};"
)
FIRE_STYLE_FOLD_SOLID = (
    FIRE_STYLE_HEAD + f"color: {ds.TEXT_MAX}; font-weight: bold; "
    f"background-color: {ds.STATE_ENGAGED_DIM}; "
    f"border: 1px solid {ds.STATE_ARMED};"
)
FIRE_STYLE_FOLD_OUTLINE = (
    FIRE_STYLE_HEAD + f"color: {ds.STATE_ARMED}; font-weight: bold; "
    "background-color: transparent; "
    f"border: 1px dashed {ds.STATE_ARMED};"
)
FIRE_STYLE_PHASE_FIRE = (
    FIRE_STYLE_HEAD + f"color: {ds.TEXT_ON_LIGHT}; font-weight: bold; "
    f"background-color: {ds.WARNING}; "
    f"border: 1px solid {ds.STATE_PENDING};"
)
FIRE_STYLE_PHASE_TRACK = FIRE_STYLE_HEAD + f"color: {ds.WARNING}; font-weight: bold;"
FIRE_STYLE_PHASE_SEARCH = FIRE_STYLE_HEAD + f"color: {ds.ERROR}; font-weight: bold;"
FIRE_STYLE_MANUAL_NOOP = (
    FIRE_STYLE_HEAD + f"color: {ds.TEXT_NEUTRAL}; font-weight: bold; "
    "background-color: transparent; "
    f"border: 1px dotted {ds.TEXT_PLACEHOLDER};"
)
FIRE_STYLE_DISABLED = FIRE_STYLE_HEAD + f"color: {ds.TEXT_PLACEHOLDER};"
DETAIL_STYLE = FIRE_STYLE_HEAD.rstrip()

FIRE_PATH_SCRUM_SOLID = "scrum_armed"
FIRE_PATH_SCRUM_OUTLINE = "scrum_override"
FIRE_PATH_FOLD_CEILING = "fold_ceiling"
FIRE_PATH_FOLD_SOLID = "fold_armed"
FIRE_PATH_FOLD_OUTLINE = "fold_override"
FIRE_PATH_PHASE_FIRE = "phase_fire"
FIRE_PATH_PHASE_TRACK = "phase_track"
FIRE_PATH_PHASE_SEARCH = "phase_search"
FIRE_PATH_MANUAL_NOOP = "manual_noop"
FIRE_PATH_HELD = "held"
FIRE_PATH_NOT_SCRUMMING = "not_scrumming"
FIRE_PATH_INACTIVE = "inactive"

FIRE_PATHS = (
    FIRE_PATH_SCRUM_SOLID,
    FIRE_PATH_SCRUM_OUTLINE,
    FIRE_PATH_FOLD_CEILING,
    FIRE_PATH_FOLD_SOLID,
    FIRE_PATH_FOLD_OUTLINE,
    FIRE_PATH_PHASE_FIRE,
    FIRE_PATH_PHASE_TRACK,
    FIRE_PATH_PHASE_SEARCH,
    FIRE_PATH_MANUAL_NOOP,
    FIRE_PATH_HELD,
    FIRE_PATH_NOT_SCRUMMING,
    FIRE_PATH_INACTIVE,
)

FIRE_STYLES = {
    FIRE_PATH_SCRUM_SOLID: FIRE_STYLE_SCRUM_SOLID,
    FIRE_PATH_SCRUM_OUTLINE: FIRE_STYLE_SCRUM_OUTLINE,
    FIRE_PATH_FOLD_CEILING: FIRE_STYLE_FOLD_CEILING,
    FIRE_PATH_FOLD_SOLID: FIRE_STYLE_FOLD_SOLID,
    FIRE_PATH_FOLD_OUTLINE: FIRE_STYLE_FOLD_OUTLINE,
    FIRE_PATH_PHASE_FIRE: FIRE_STYLE_PHASE_FIRE,
    FIRE_PATH_PHASE_TRACK: FIRE_STYLE_PHASE_TRACK,
    FIRE_PATH_PHASE_SEARCH: FIRE_STYLE_PHASE_SEARCH,
    FIRE_PATH_MANUAL_NOOP: FIRE_STYLE_MANUAL_NOOP,
    FIRE_PATH_HELD: FIRE_STYLE_MANUAL_NOOP,
    FIRE_PATH_NOT_SCRUMMING: FIRE_STYLE_DISABLED,
    FIRE_PATH_INACTIVE: FIRE_STYLE_DISABLED,
}

#: The word each path draws; every path promising an order keeps ``FIRE_LABEL``.
FIRE_LABELS = {
    FIRE_PATH_SCRUM_SOLID: FIRE_LABEL,
    FIRE_PATH_SCRUM_OUTLINE: FIRE_LABEL,
    FIRE_PATH_FOLD_CEILING: FIRE_LABEL,
    FIRE_PATH_FOLD_SOLID: FIRE_LABEL,
    FIRE_PATH_FOLD_OUTLINE: FIRE_LABEL,
    FIRE_PATH_PHASE_FIRE: FIRE_LABEL,
    FIRE_PATH_PHASE_TRACK: FIRE_LABEL,
    FIRE_PATH_PHASE_SEARCH: FIRE_LABEL,
    FIRE_PATH_MANUAL_NOOP: FIRE_LABEL_MANUAL_NOOP,
    FIRE_PATH_HELD: FIRE_LABEL_HELD,
    FIRE_PATH_NOT_SCRUMMING: FIRE_LABEL,
    FIRE_PATH_INACTIVE: FIRE_LABEL,
}

NO_GLOW = ""
FIRE_GLOWS = {
    FIRE_PATH_SCRUM_SOLID: ds.ERROR,
    FIRE_PATH_SCRUM_OUTLINE: NO_GLOW,
    FIRE_PATH_FOLD_CEILING: ds.STATE_ENGAGED_GLOW,
    FIRE_PATH_FOLD_SOLID: ds.STATE_ARMED,
    FIRE_PATH_FOLD_OUTLINE: NO_GLOW,
    FIRE_PATH_PHASE_FIRE: ds.STATE_PENDING,
    FIRE_PATH_PHASE_TRACK: NO_GLOW,
    FIRE_PATH_PHASE_SEARCH: NO_GLOW,
    FIRE_PATH_MANUAL_NOOP: NO_GLOW,
    FIRE_PATH_HELD: NO_GLOW,
    FIRE_PATH_NOT_SCRUMMING: NO_GLOW,
    FIRE_PATH_INACTIVE: NO_GLOW,
}

FIRE_TIP_SCRUM_SOLID = (
    "Trade Now: the venue answered this bot's order to sell back to target on "
    "its newest read."
)
#: What a press on an armed sale does, after the line naming why automatic fire is held.
FIRE_PRESS_SELLS = " Pressing sells back to target at once anyway."
#: What a press on an armed buy does, after the line naming why automatic fire is held.
FIRE_PRESS_BUYS = " Pressing buys back to target at once anyway."
FIRE_TIP_SCRUM_OUTLINE = "Auto-scrum is held." + FIRE_PRESS_SELLS
#: The Fire mouse-over of an armed sale whose send was refused, over its cause.
FIRE_TIP_SCRUM_REFUSED_FORMAT = "Auto-scrum refused: {cause}."
FIRE_TIP_FOLD_CEILING = (
    "Fold stopped at the position ceiling. Pressing still rebalances past it."
)
FIRE_TIP_FOLD_SOLID = (
    "Trade Now: the venue answered this bot's order to buy back to target on "
    "its newest read."
)
FIRE_TIP_FOLD_OUTLINE = "Auto-fold is held." + FIRE_PRESS_BUYS
#: The Fire mouse-over of an armed buy whose send was refused, over its cause.
FIRE_TIP_FOLD_REFUSED_FORMAT = "Auto-fold refused: {cause}."
FIRE_TIP_PHASE_FIRE = (
    "At the band, but within the dust band of target. Pressing does nothing."
)
FIRE_TIP_PHASE_TRACK = (
    "Tracking toward the band, within the dust band of target. Pressing does "
    "nothing."
)
FIRE_TIP_PHASE_SEARCH = "Within the dust band of target. Pressing does nothing."
#: The one headline every Fire refusal opens with, on both build variants.
MANUAL_FIRE_HEADLINE = "MANUAL FIRE WILL NOT ACT"
FIRE_TIP_MANUAL_NOOP_FORMAT = (
    MANUAL_FIRE_HEADLINE + ": ${magnitude:,.4f} is inside its ${dust_band:,.2f} "
    "band. The engine acts from ${tick_band:,.2f}."
)
FIRE_TIP_MANUAL_DISPUTED_FORMAT = (
    MANUAL_FIRE_HEADLINE + ": the exchange holds {venue_units:,.6f} units, this "
    "bot {bot_units:,.6f}. The next audit settles it."
)
FIRE_TIP_NOT_SCRUMMING = "Manual Fire is scrumming-only."
FIRE_TIP_INACTIVE_FORMAT = "Bot is {state}; start or resume to enable Fire."
DETAIL_TIP = "View full bot status, configuration, and error details"

BLOCKERS_TIP_FORMAT = "\nHeld by: {blockers}."
BLOCKERS_SEPARATOR = ", "
#: How many gate labels the held-by line names before it counts the rest.
BLOCKERS_SHOWN = 3
BLOCKERS_MORE_FORMAT = " +{count}"
#: The label a blocker with no text reads as.
OTHER_BLOCKER_LABEL = "other"
NO_BLOCKERS_TEXT = ""

CEILING_HARD_STOP_RATIO = 1.0
CEILING_APPROACH_RATIO = 0.5
PERCENT_SCALE = 100

CEILING_REACHED_FORMAT = "\nCeiling reached ({pct:.0f}%): folds stopped."
CEILING_APPROACH_FORMAT = (
    "\nNear ceiling ({pct:.0f}%): folds tapered to {taper_pct:.0f}%."
)
CEILING_NORMAL_FORMAT = "\nCeiling {pct:.0f}% used; fold size {taper_pct:.0f}%."
DETONATION_FORMAT = (
    "\nDetonation armed: {timeframe}, confidence {confidence:.2f} or above."
)

FOLD_TAPER_FIELD = "fold_size_taper"
FOLD_TAPER_FIELD_RETIRED = "fold_rate_taper"
DEFAULT_FOLD_TAPER = 1.0
DEFAULT_DETONATION_TIMEFRAME = "1d"
DEFAULT_DETONATION_CONFIDENCE = DETONATION_CONFIDENCE_MIN_DEFAULT
DEFAULT_QUOTE_TO_USD = 1.0
NO_TARGET_VALUE = 0.0
NO_PRICE = 0.0
NO_HOLDINGS = 0.0
NO_DELTA = 0.0
NO_TRADES = 0

#: The three answers ``manual_fire_verdict`` returns, named once for its readers.
MANUAL_FIRE_ACTS = "acts"
MANUAL_FIRE_REFUSES = "refuses"
MANUAL_FIRE_PARKED = "parked"
VENUE_UNITS_FIELD = "audited_venue_units"
VENUE_REFUSAL_FIELD = "venue_units_refusal"
LOT_UNITS_FIELD = "lot_book_units"
SYMBOL_SEPARATOR = "/"
QUOTE_BTC = "BTC"
QUOTE_ETH = "ETH"
EMPTY_TEXT = ""
NO_SELECTION_ROW = -1
NO_SELECTION_BOT_ID = ""

SORT_KIND_TEXT = "text"
SORT_KIND_NUMBER = "number"
SORT_KIND_NONE = "none"

# The Detail column holds one identical button a row, so it carries no
# value to order by and is the one column a press does not sort.
SORT_KIND_BY_COL = {
    BOT_ID_COLUMN: SORT_KIND_TEXT,
    SYMBOL_COLUMN: SORT_KIND_TEXT,
    POSITION_VALUE_COLUMN: SORT_KIND_NUMBER,
    TRADES_COLUMN: SORT_KIND_NUMBER,
    TARGET_COLUMN: SORT_KIND_NUMBER,
    TARGET_BTC_COLUMN: SORT_KIND_NUMBER,
    TARGET_ETH_COLUMN: SORT_KIND_NUMBER,
    AMMO_COLUMN: SORT_KIND_NUMBER,
    FIRE_COLUMN: SORT_KIND_NUMBER,
    DETAIL_COLUMN: SORT_KIND_NONE,
}

SORTABLE_COLUMNS = tuple(
    column
    for column, kind in sorted(SORT_KIND_BY_COL.items())
    if kind != SORT_KIND_NONE
)

NO_SORT_COLUMN = -1
SORT_ASCENDING = "ascending"
SORT_DESCENDING = "descending"
SORT_UNSORTED = ""
SORT_MARK_ASCENDING = "▲"
SORT_MARK_DESCENDING = "▼"
SORT_MARK_NONE = ""

SORT_TIP_BY_KIND = {
    SORT_KIND_TEXT: {
        SORT_ASCENDING: "\n\nSorted A to Z. Press the label to reverse.",
        SORT_DESCENDING: "\n\nSorted Z to A. Press the label to reverse.",
        SORT_UNSORTED: "\n\nPress the label to sort this column A to Z.",
    },
    SORT_KIND_NUMBER: {
        SORT_ASCENDING: "\n\nSorted lowest first. Press the label to reverse.",
        SORT_DESCENDING: "\n\nSorted highest first. Press the label to reverse.",
        SORT_UNSORTED: "\n\nPress the label to sort this column lowest first.",
    },
    SORT_KIND_NONE: {
        SORT_ASCENDING: EMPTY_TEXT,
        SORT_DESCENDING: EMPTY_TEXT,
        SORT_UNSORTED: EMPTY_TEXT,
    },
}

# Armed first, then the two organic phases, then idle, then the rows whose
# Fire button is disabled.
FIRE_SORT_RANK = {"scrum": 0.0, "fold": 1.0, "fire": 2.0, "track": 3.0}
FIRE_SORT_IDLE = 4.0
FIRE_SORT_DISABLED = 5.0

SORTING_ENABLED = True
SELECTION_BEHAVIOR = "SelectRows"
EDIT_TRIGGERS = "NoEditTriggers"
ALTERNATING_ROW_COLORS = True
VERTICAL_HEADER_VISIBLE = False
HEADER_RESIZE_MODE = "Stretch"
FIXED_RESIZE_MODE = "Fixed"

SKIN: dict[str, str] = {}
STYLE_SHEET = ""
TIMERS: dict[str, int] = {}
TIMER_DELAYS_MS: tuple[int, ...] = ()
BUS_TOPICS: tuple[str, ...] = ()

ACTIONS = {
    "privacy_toggled": "on_privacy_toggled",
    "header_sorted": "on_header_sorted",
    "cell_clicked": "on_cell_clicked",
    "fire_clicked": "on_fire",
    "detail_clicked": "on_detail",
    "row_pressed": "on_row_pressed",
    "view_scrolled": "on_view_scrolled",
}

ROW_COUNT_SET = "rows.count"
ROW_SKIPPED = "row.skipped"
ROW_REFUSED = "row.refused"
ROW_BUILT = "row.built"
ROW_TARGET = "row.target"
ROW_SYMBOL_LINK = "row.link"
ROW_SYMBOL_LINK_FAILED = "row.link_failed"
ROW_LOGO = "row.logo"
FIRE_BUILT = "fire.built"
FIRE_GLOW = "fire.glow"
DETAIL_BUILT = "detail.built"
HEADER_REFRESHED = "header.refreshed"
HEADER_TOGGLED = "header.toggled"
SORT_APPLIED = "sort.applied"
SORT_IGNORED = "sort.ignored"
HEADER_IGNORED = "header.ignored"
HEADER_FAILED = "header.failed"
SELECTION_READ = "selection.read"
SELECTION_ANCHORED = "selection.anchored"
SELECTION_CLEARED = "selection.cleared"
SELECTION_RELEASED = "selection.released"
SELECTION_ROW = "selection.row"
ROW_PRESSED = "row.pressed"
ROW_HIGHLIGHTED = "row.highlighted"
DETAIL_CLICKED = "detail.clicked"
FIRE_CLICKED = "fire.clicked"
CELL_IGNORED = "cell.ignored"
CELL_OPENED = "cell.opened"
CELL_REFUSED = "cell.refused"

CellCall = list


def header_glyph(masked: bool) -> str:
    """The dot under a maskable column's label: filled shown, hollow hidden."""
    return MASKED_GLYPH if masked else REVEALED_GLYPH


def header_state(masked: bool) -> str:
    """The word the header tooltip names this column's privacy state with."""
    return STATE_MASKED if masked else STATE_REVEALED


def header_tooltip(column: int, direction: str) -> str:
    """One column header's tooltip: its ``COLUMN_TOOLTIPS`` sentence and its sort line.

    The dot under the label carries the privacy state, in ``header_dot_tooltip``.
    """
    tip = COLUMN_TOOLTIPS.get(column, EMPTY_TEXT)
    return (tip + sort_tooltip(column, direction)).strip()


def header_dot_tooltip(field_id: str, masked: bool) -> str:
    """The tooltip the dot under one column's label carries."""
    return HEADER_DOT_TIP_FORMAT.format(
        field_id=field_id,
        state=header_state(masked),
        action=HEADER_DOT_ACTION_REVEAL if masked else HEADER_DOT_ACTION_MASK,
    )


def header_view(
    column: int,
    label: str,
    masked: Optional[bool],
    sort_column: int = NO_SORT_COLUMN,
    descending: bool = False,
) -> dict:
    """One column header: its label, its sort mark, and the dot beneath it.

    A ``masked`` of None names a column ``PRIVACY_FIELD_BY_COL`` does not
    carry, which draws its label with no dot under it.
    """
    field_id = PRIVACY_FIELD_BY_COL.get(column, EMPTY_TEXT)
    direction = sort_direction(column, sort_column, descending)
    found = {
        "text": label,
        "tooltip": header_tooltip(column, direction),
        "field_id": EMPTY_TEXT,
        "masked": False,
        "dot_text": EMPTY_TEXT,
        "dot_tooltip": EMPTY_TEXT,
        "sortable": column in SORTABLE_COLUMNS,
        "sort_kind": SORT_KIND_BY_COL.get(column, SORT_KIND_NONE),
        "sort_direction": direction,
        "sort_mark": sort_mark(direction),
    }
    if field_id and masked is not None:
        found["field_id"] = field_id
        found["masked"] = bool(masked)
        found["dot_text"] = header_glyph(masked)
        found["dot_tooltip"] = header_dot_tooltip(field_id, masked)
    return found


def target_text(target_val: float) -> str:
    """The Target figure without its sign, or dashes when there is no target."""
    return magnitude(target_val) if target_val > 0 else NO_TARGET_TEXT


def fitted_font_px(width_at: Any, room_px: float, start_px: int) -> int:
    """The largest size from ``start_px`` down to ``CELL_MIN_FONT_PX`` whose ``width_at`` fits ``room_px``, else ``CELL_MIN_FONT_PX``."""
    if start_px <= CELL_MIN_FONT_PX:
        return start_px
    for size in range(start_px, CELL_MIN_FONT_PX, -1):
        if width_at(size) <= room_px:
            return size
    return CELL_MIN_FONT_PX


def state_color(state: Any) -> str:
    """The colour the Symbol cell is drawn in for one bot state."""
    return STATE_COLORS.get(state, DEFAULT_STATE_COLOR)


def mode_tooltip(mode: Any, state: Any) -> str:
    """The Symbol cell tooltip, which names the mode and the state in full."""
    shown = state.upper() if state else UNKNOWN_STATE_TEXT
    return MODE_TIP_FORMAT.format(mode=mode, state=shown)


def hold_of(status: Any) -> str:
    """Why a bot's orders are held, read off ``BotContainer.get_status``."""
    return str(status.get(HOLD_REASON_KEY) or EMPTY_TEXT)


def shown_state(status: Any) -> str:
    """The state every screen draws for one bot: ``STATE_HELD`` during a hold."""
    return STATE_HELD if hold_of(status) else status.get("state", EMPTY_TEXT)


def held_tooltip(tooltip: Any, status: Any) -> str:
    """``tooltip`` with no hold, else ``HELD_LINE_FORMAT`` over the hold and ``tooltip`` under it while ``fitted`` has room."""
    hold = hold_of(status)
    if not hold:
        return str(tooltip)
    line = cause_fitted(HELD_LINE_FORMAT, hold)
    return fitted(line, TOOLTIP_LINE_GAP + str(tooltip)) if tooltip else line


def first_buy_hold_of(status: Any) -> str:
    """Why a bot's first buy waits, read off ``BotContainer.get_status``."""
    return str(status.get(FIRST_BUY_HOLD_KEY) or EMPTY_TEXT)


def first_buy_line(words: Any) -> str:
    """``FIRST_BUY_LINE_FORMAT`` over ``words``, empty while no first-buy hold stands."""
    return FIRST_BUY_LINE_FORMAT.format(cause=words) if words else EMPTY_TEXT


def symbol_tooltip(tooltip: Any, status: Any) -> str:
    """``held_tooltip`` of ``tooltip``, then the first-buy hold cut to the words left, on its own line."""
    held = held_tooltip(tooltip, status)
    words = first_buy_hold_of(status)
    if not words:
        return held
    left = DESCRIPTION_WORD_LIMIT - len(held.split())
    line = cause_fitted(FIRST_BUY_LINE_FORMAT, words, budget=left)
    return fitted(held, TOOLTIP_LINE_GAP + line)


#: The line under the Detail window's header naming what became of the newest press.
PRESS_LINE_FORMAT = "LAST FIRE PRESS {at}, {kind}: {words}."
#: The Fire mouse-over's first line after a press, within ``DESCRIPTION_WORD_LIMIT``.
PRESS_BRIEF_FORMAT = "Last press {at}: {kind}."
#: The Fire mouse-over's first line after a refused press, over its cause.
PRESS_REFUSED_BRIEF_FORMAT = "Last press {at} refused: {cause}."
#: How ``press_parts`` writes the moment a press ended.
PRESS_TIME_FORMAT = "%H:%M:%S"
#: What ``press_parts`` writes where the moment is not a number.
PRESS_TIME_UNREAD = "?"


def press_parts(reading: Any) -> Optional[tuple]:
    """The moment, the kind and the words of one ``PressOutcome.reading``, None for
    a reading whose ``kind`` ``PRESS_KINDS`` does not hold."""
    import time

    from ...trading.container.press_outcome import PRESS_KINDS

    held = reading if isinstance(reading, dict) else {}
    kind = held.get("kind")
    if kind not in PRESS_KINDS:
        return None
    try:
        at = time.strftime(PRESS_TIME_FORMAT, time.localtime(float(held["at_s"])))
    except (KeyError, TypeError, ValueError, OverflowError, OSError):
        at = PRESS_TIME_UNREAD
    return at, str(kind), str(held.get("words", EMPTY_TEXT))


def press_line(reading: Any) -> str:
    """``PRESS_LINE_FORMAT`` over ``press_parts`` of ``reading``, empty for none."""
    parts = press_parts(reading)
    if parts is None:
        return EMPTY_TEXT
    at, kind, words = parts
    return PRESS_LINE_FORMAT.format(at=at, kind=kind.upper(), words=words)


def press_tooltip(tooltip: Any, status: Any) -> str:
    """``PRESS_BRIEF_FORMAT`` of ``status``'s ``PRESS_OUTCOME_FIELD`` first, or for a
    refused press ``PRESS_REFUSED_BRIEF_FORMAT`` over its words' ``first_sentence``,
    and ``tooltip`` on its own line while ``fitted`` keeps both within
    ``DESCRIPTION_WORD_LIMIT``; ``tooltip`` unchanged before the bot's first press."""
    from ...trading.container.order_path import first_sentence
    from ...trading.container.press_outcome import PRESS_OUTCOME_FIELD, PRESS_REFUSED

    parts = press_parts(status.get(PRESS_OUTCOME_FIELD))
    if parts is None:
        return str(tooltip)
    at, kind, words = parts
    if kind == PRESS_REFUSED:
        brief = cause_fitted(PRESS_REFUSED_BRIEF_FORMAT, first_sentence(words), at=at)
    else:
        brief = PRESS_BRIEF_FORMAT.format(at=at, kind=kind)
    return fitted(brief, TOOLTIP_LINE_GAP + str(tooltip)) if tooltip else brief


#: The title of the box a press asks through while an earlier open order holds it.
FIRE_CANCEL_TITLE = "Manual Fire: an earlier open order"
#: The question that box asks, over ``resting_words``.
FIRE_CANCEL_QUESTION_FORMAT = (
    "This bot has an earlier open order at the venue: {order}.\n\n"
    "Yes cancels it at the venue and sends this press at the bot's next tick.\n"
    "No sends nothing, and the open order stays."
)


def fire_cancel_question(record: Any) -> str:
    """``FIRE_CANCEL_QUESTION_FORMAT`` over ``resting_words`` of ``record``."""
    from ...trading.container.press_outcome import resting_words

    return FIRE_CANCEL_QUESTION_FORMAT.format(order=resting_words(record))


def base_asset_of(symbol: Any) -> str:
    """The traded asset's name, taken from the left of the pair."""
    if SYMBOL_SEPARATOR in symbol:
        return symbol.split(SYMBOL_SEPARATOR)[0].upper()
    return EMPTY_TEXT


def icon_asset_of(text: str) -> str:
    """The asset whose logo the first column asks for, masked text included."""
    return text.split(SYMBOL_SEPARATOR)[0] if SYMBOL_SEPARATOR in text else text


def kept_logo_path(symbol: str) -> str:
    """``KEPT_LOGOS.kept_path`` for ``symbol``'s base asset, then for the whole pair.

    A crypto record is kept under its base and a currency pair under the
    pair, so both keys are asked and a hit is held in ``_LOGO_PATHS``.
    """
    if not symbol:
        return EMPTY_TEXT
    held = _LOGO_PATHS.get(symbol)
    if held:
        return held
    for asked in (icon_asset_of(symbol), symbol):
        if not asked:
            continue
        try:
            found = KEPT_LOGOS.kept_path(asked)
        except LOGO_READ_ERRORS as exc:
            logger.debug(LOGO_READ_FAILED_LOG, asked, type(exc).__name__, exc)
            continue
        if found is not None:
            _LOGO_PATHS[symbol] = str(found)
            return str(found)
    return EMPTY_TEXT


def address_refusal(reason: str) -> str:
    """``reason`` when it refuses an address that was there, empty for an absent one.

    ``NO_ADDRESS_REASON`` answers a value carrying no address at all, which
    ``NO_ORGANISATION_TIP_FORMAT`` names already.
    """
    text = str(reason or EMPTY_TEXT)
    return EMPTY_TEXT if text == NO_ADDRESS_REASON else text


def opening_refusal(value: Any) -> tuple[str, str]:
    """``value`` when it is an ``https`` address carrying a host, and why it is not.

    ``opening_address`` answers the address alone, and ``organisation_address``
    reads the refusal text for a mark's tooltip.
    """
    address, refused = openable_url(
        str(value or EMPTY_TEXT), allowed_schemes=OPENING_SCHEMES
    )
    if not address:
        return EMPTY_TEXT, refused
    try:
        host = urllib.parse.urlsplit(address).hostname
    except ValueError as malformed:
        return EMPTY_TEXT, str(malformed)
    if not host:
        return EMPTY_TEXT, OPENING_NO_HOST_REASON
    return address, EMPTY_TEXT


def opening_address(value: Any) -> str:
    """``value`` when it is an ``https`` address carrying a host, empty for every other.

    Both surfaces read a cell's stored address through this before any
    browser is asked to open it, so an http, file, javascript, data or
    scheme-less value never reaches one.
    """
    address, refused = opening_refusal(value)
    named = address_refusal(refused)
    if not address and named:
        logger.warning(OPENING_REFUSED_LOG, str(value), named)
    return address


#: What the log reads when the system browser refuses a cell's address.
CELL_OPEN_FAILED_LOG = "Cell address open failed for %r: %s"


def open_in_browser(url: str) -> bool:
    """Hand ``url`` to ``webbrowser.open``, answering whether it went."""
    if not url:
        return False
    import webbrowser

    try:
        webbrowser.open(url, new=BROWSER_NEW_WINDOW)
    except (webbrowser.Error, OSError) as exc:
        logger.warning(CELL_OPEN_FAILED_LOG, url, exc)
        return False
    return True


def organisation_address(symbol: str) -> str:
    """``symbol``'s own organisation address, empty for an asset resolving none.

    A crypto base answers its record's own site and a listed name answers
    ``organisation_page``; the regulator's company-search page is not an
    organisation's own site and is never answered. Each answer is held in
    ``_ORGANISATION_ADDRESSES``.
    """
    if not symbol:
        return EMPTY_TEXT
    held = _ORGANISATION_ADDRESSES.get(symbol)
    if held is not None:
        return held
    found = EMPTY_TEXT
    stored = EMPTY_TEXT
    for asked in (icon_asset_of(symbol), symbol):
        if not asked:
            continue
        try:
            site, refused = CRYPTO_RECORDS.organisation_url(asked)
            found = site or organisation_page(asked)
            stored = EMPTY_TEXT if found else (stored or address_refusal(refused))
        except ORGANISATION_READ_ERRORS as exc:
            logger.debug(ORGANISATION_READ_FAILED_LOG, asked, type(exc).__name__, exc)
            continue
        if found:
            break
    address, refused = opening_refusal(found)
    named = EMPTY_TEXT if address else (address_refusal(refused) or stored)
    _ORGANISATION_ADDRESSES[symbol] = address
    for key in (symbol, icon_asset_of(symbol)):
        if key:
            _ORGANISATION_REFUSALS[key] = named
    if named:
        logger.warning(ORGANISATION_REFUSED_LOG, symbol, named)
    return address


def organisation_refusal(symbol: str) -> str:
    """Why ``symbol`` resolves no organisation address, empty for one that resolves one.

    ``organisation_address`` records it under both the pair and
    ``icon_asset_of``, and ``organisation_tooltip`` names it on the mark.
    """
    if not symbol:
        return EMPTY_TEXT
    return _ORGANISATION_REFUSALS.get(symbol, EMPTY_TEXT)


def organisation_tooltip(asset: str, address: str, refused: str = EMPTY_TEXT) -> str:
    """The line a mark's tooltip carries: where a click goes, or that it is not a link.

    An empty ``refused`` reads ``organisation_refusal`` on ``asset``, and a
    named refusal replaces ``NO_ORGANISATION_TIP_FORMAT``.
    """
    if not address:
        named = address_refusal(refused) or organisation_refusal(asset)
        if named:
            return REFUSED_ORGANISATION_TIP_FORMAT.format(asset=asset, reason=named)
        return NO_ORGANISATION_TIP_FORMAT.format(asset=asset)
    host = urllib.parse.urlsplit(address).hostname or address
    return ORGANISATION_TIP_FORMAT.format(host=host, address=address)


def logo_data_address(path: str) -> str:
    """``path``'s bytes in ``LOGO_DATA_FORMAT``, held in ``_LOGO_DATA`` after one read."""
    if not path:
        return EMPTY_TEXT
    held = _LOGO_DATA.get(path)
    if held is not None:
        return held
    try:
        with open(path, "rb") as handle:
            body = handle.read()
    except LOGO_READ_ERRORS as exc:
        logger.debug(LOGO_READ_FAILED_LOG, path, type(exc).__name__, exc)
        _LOGO_DATA[path] = EMPTY_TEXT
        return EMPTY_TEXT
    extension = image_extension(body)
    found = (
        LOGO_DATA_FORMAT.format(
            extension=extension, body=base64.b64encode(body).decode("ascii")
        )
        if extension
        else EMPTY_TEXT
    )
    _LOGO_DATA[path] = found
    return found


def logo_cell(
    asset: str,
    shown: str,
    path: str,
    link: str = EMPTY_TEXT,
    refused: str = EMPTY_TEXT,
) -> dict:
    """The first column's cell: ``asset``'s logo at ``path``, its ticker, or ``shown``.

    ``link`` is the organisation address a click opens and ``refused`` is what
    ``organisation_refusal`` answers for one that opens nothing.
    """
    if shown != asset or not asset:
        return cell(shown)
    mark_tip = organisation_tooltip(asset, link, refused)
    address = logo_data_address(path)
    if path and address:
        return cell(
            EMPTY_TEXT,
            tooltip=LOGO_TIP_FORMAT.format(asset=asset) + TOOLTIP_LINE_GAP + mark_tip,
            logo_path=path,
            logo_image=address,
            logo_size=LOGO_SIZE_PX,
            link_url=link,
        )
    return cell(
        asset,
        tooltip=NO_LOGO_TIP_FORMAT.format(asset=asset) + TOOLTIP_LINE_GAP + mark_tip,
        link_url=link,
    )


def fold_taper_of(status: Any) -> float:
    """``FOLD_TAPER_FIELD`` of ``status``, falling back to
    ``FOLD_TAPER_FIELD_RETIRED`` so a record saved under the old key still
    reads, then to ``DEFAULT_FOLD_TAPER``."""
    if not isinstance(status, dict):
        return DEFAULT_FOLD_TAPER
    for field in (FOLD_TAPER_FIELD, FOLD_TAPER_FIELD_RETIRED):
        if field in status and status[field] is not None:
            try:
                return float(status[field])
            except (TypeError, ValueError):
                return DEFAULT_FOLD_TAPER
    return DEFAULT_FOLD_TAPER


def blockers_text(blockers: list) -> str:
    """The line naming, by gate label, the gates that hold automatic fire back.

    ``gate_for_blocker`` names each refusal phrase, and ``bare_gate_name`` one no gate
    names, such as ``PRICE_BLOCKER``; the first ``BLOCKERS_SHOWN`` labels print and
    ``BLOCKERS_MORE_FORMAT`` counts the rest. The first ``open_order_holds`` hold
    prints alone, so ``fitted`` keeps it within ``DESCRIPTION_WORD_LIMIT``.
    """
    from ...trading.gate_vocabulary import (
        bare_gate_name,
        gate_for_blocker,
        open_order_holds,
    )

    holds = open_order_holds(blockers)
    if holds:
        return BLOCKERS_TIP_FORMAT.format(blockers=holds[0])
    labels: list = []
    for one in blockers or []:
        named = gate_for_blocker(one) or bare_gate_name(one) or OTHER_BLOCKER_LABEL
        if named not in labels:
            labels.append(named)
    if not labels:
        return NO_BLOCKERS_TEXT
    shown = BLOCKERS_SEPARATOR.join(labels[:BLOCKERS_SHOWN])
    if len(labels) > BLOCKERS_SHOWN:
        shown += BLOCKERS_MORE_FORMAT.format(count=len(labels) - BLOCKERS_SHOWN)
    return BLOCKERS_TIP_FORMAT.format(blockers=shown)


#: What ``cause_fitted`` ends a cause with where it cuts it short.
CAUSE_CUT_MARK = "…"


def cause_fitted(
    head_format: str, cause: Any, budget: int = DESCRIPTION_WORD_LIMIT, **fields: Any
) -> str:
    """``head_format`` over ``fields`` and ``cause``, cut to the words ``budget`` leaves, ending ``CAUSE_CUT_MARK`` where cut."""
    room = budget + 1 - len(head_format.format(cause=CAUSE_CUT_MARK, **fields).split())
    words = str(cause).split()
    if len(words) <= room:
        return head_format.format(cause=" ".join(words), **fields)
    cut = " ".join(words[: max(room, 1)]) + CAUSE_CUT_MARK
    return head_format.format(cause=cut, **fields).replace(
        CAUSE_CUT_MARK + ".", CAUSE_CUT_MARK
    )


def held_fire_tip(
    head: str, refused_format: str, press: str, blockers: list, risk: list
) -> str:
    """The Fire mouse-over of an armed side ``blockers`` hold: ``refused_format`` over
    the first ``blocker_refusal`` cause, then ``press``, where a blocker names one,
    else ``head`` and ``blockers_text``; ``risk`` follows while ``fitted`` has room."""
    from ...trading.gate_vocabulary import blocker_refusal

    for one in blockers or []:
        cause = blocker_refusal(one)
        if cause:
            return fitted(cause_fitted(refused_format, cause), press, *risk)
    return fitted(head, blockers_text(blockers), *risk)


def risk_lines(
    ceiling_enabled: Any,
    ceiling_ratio: Any,
    fold_taper: float,
    fold_blocked: bool,
    detonation_enabled: Any,
    detonation_tf: Any,
    detonation_bar: Any = DEFAULT_DETONATION_CONFIDENCE,
) -> list:
    """The ceiling line and the detonation line a Fire tooltip may add, in that order."""
    lines: list = []
    if ceiling_enabled and ceiling_ratio is not None:
        pct = ceiling_ratio * PERCENT_SCALE
        taper_pct = fold_taper * PERCENT_SCALE
        if fold_blocked:
            lines.append(CEILING_REACHED_FORMAT.format(pct=pct))
        elif ceiling_ratio >= CEILING_APPROACH_RATIO:
            lines.append(CEILING_APPROACH_FORMAT.format(pct=pct, taper_pct=taper_pct))
        else:
            lines.append(CEILING_NORMAL_FORMAT.format(pct=pct, taper_pct=taper_pct))
    if detonation_enabled:
        lines.append(
            DETONATION_FORMAT.format(
                timeframe=str(detonation_tf).upper(),
                confidence=float(detonation_bar),
            )
        )
    return lines


def target_value(status: Any) -> float:
    """The target the engine re-zeros to, or the configured target_balance.

    ``ammo_target`` holds the rule, so the header strip's AMMO total reads
    the same target this row's Ammo cell is measured against.
    """
    return ammo_target(
        status.get("live_target_balance", NO_TARGET_VALUE),
        status.get("target_balance", NO_TARGET_VALUE),
    )


def quote_rate_of(status: Any) -> float:
    """The quote_to_usd rate that turns this bot's quote asset into dollars."""
    return float(
        status.get("quote_to_usd", DEFAULT_QUOTE_TO_USD) or DEFAULT_QUOTE_TO_USD
    )


def holdings_of(status: Any) -> float:
    """The current_holdings of the target asset this bot reports."""
    return float(status.get("current_holdings", NO_HOLDINGS) or NO_HOLDINGS)


def venue_units_of(status: Any) -> Any:
    """The ``VENUE_UNITS_FIELD`` reading this bot reports, uncoerced for ``ammo_units``."""
    return status.get(VENUE_UNITS_FIELD)


def lot_units_of(status: Any) -> Any:
    """The ``LOT_UNITS_FIELD`` lot total this bot reports, uncoerced for ``ammo_units_note``."""
    return status.get(LOT_UNITS_FIELD)


def venue_refusal_of(status: Any) -> Any:
    """The ``VENUE_REFUSAL_FIELD`` reason this bot reports, or None where none is.

    A reason reaches ``venue_held_note``, so ``_ammo_cell`` wears
    ``VENUE_HELD_MARKER`` over the ``VENUE_UNITS_FIELD`` reading it holds.
    """
    return status.get(VENUE_REFUSAL_FIELD)


def measured_units_of(status: Any) -> float:
    """``holdings_of``, the count Current Position Value prices; ``ammo_reading``
    and ``ammo_sort_value`` measure the Ammo figure from it."""
    return holdings_of(status)


def venue_reading_of(status: Any) -> float:
    """The ``ammo_units`` pick over ``holdings_of`` and ``venue_units_of``, the
    exchange's last count that ``manual_fire_dispute`` compares with holdings."""
    return ammo_units(holdings_of(status), venue_units_of(status))[0]


def ammo_reading(status: Any) -> tuple:
    """One row's position value and its two targets, the triple ``fleet_ammo``
    sums.

    The position is recomputed from ``measured_units_of`` and ``current_price``
    wherever both are above zero and falls back to the stored
    ``position_value``, which is what this row's own Ammo cell does, so the
    header strip's AMMO total sums the figures the rows beside it draw.
    """
    stats = status.get("stats") or {}
    units = measured_units_of(status)
    price = float(stats.get("current_price", NO_PRICE) or NO_PRICE)
    stored = float(stats.get("position_value", NO_TARGET_VALUE) or NO_TARGET_VALUE)
    fresh = units > NO_HOLDINGS and price > NO_PRICE
    position = priced_position(units, price, quote_rate_of(status)) if fresh else stored
    return (
        position,
        status.get("live_target_balance", NO_TARGET_VALUE),
        status.get("target_balance", NO_TARGET_VALUE),
    )


def manual_fire_dispute(
    ammo: Any,
    status: Any,
    target_balance: float,
    price: float,
    quote_rate: float,
) -> Optional[Dict[str, float]]:
    """The two counts a Fire press would refuse on, or None where none is.

    None without the Ammo cell's own ``two_reads``, which covers a row holding
    no exchange reading and a row off the priced path, and None where the gap
    sits inside ``manual_fire_dust_band``, the band
    ``_execute_manual_rebalance`` refuses on.
    """
    reading = ammo if isinstance(ammo, dict) else {}
    if not reading.get("two_reads", False):
        return None
    bot_units = holdings_of(status)
    venue_units = venue_reading_of(status)
    bot_usd = priced_position(bot_units, price, quote_rate)
    venue_usd = priced_position(venue_units, price, quote_rate)
    gap = abs(venue_usd - bot_usd)
    dust_band = manual_fire_dust_band(target_balance)
    if gap <= dust_band:
        return None
    return {
        "venue_units": venue_units,
        "venue_usd": venue_usd,
        "bot_units": bot_units,
        "bot_usd": bot_usd,
        "gap": gap,
        "dust_band": dust_band,
    }


#: The Fire tooltip for a press that would send nothing, naming the bot's own refusal.
FIRE_TIP_MANUAL_PRESS_FORMAT = MANUAL_FIRE_HEADLINE + ": {cause}."


def manual_press_refusal_of(status: Any) -> str:
    """The ``MANUAL_PRESS_REFUSAL_FIELD`` text a bot's ``status`` carries, empty where it carries none."""
    from ...trading.container.config import MANUAL_PRESS_REFUSAL_FIELD

    reading = status if isinstance(status, dict) else {}
    return str(reading.get(MANUAL_PRESS_REFUSAL_FIELD, "") or "")


def manual_fire_verdict(
    ammo: Any,
    target_balance: float,
    hold: str,
    dispute: Optional[Dict[str, float]] = None,
    press_refusal: str = "",
) -> str:
    """What a Fire press would do, read from ``hold``, ``dispute``, ``press_refusal`` and the Ammo cell.

    ``MANUAL_FIRE_REFUSES`` while ``hold`` names a hold, on a ``dispute`` or a
    ``press_refusal``, or on ``manual_fire_noop`` outside ``at_target_dust_band``,
    ``MANUAL_FIRE_PARKED`` inside both bands, ``MANUAL_FIRE_ACTS`` otherwise,
    and the Qt table and this model read this one answer.
    """
    if hold or dispute is not None or press_refusal:
        return MANUAL_FIRE_REFUSES
    reading = ammo if isinstance(ammo, dict) else {}
    if not reading.get("manual_fire_noop", False):
        return MANUAL_FIRE_ACTS
    magnitude = abs(float(reading.get("delta", NO_DELTA) or NO_DELTA))
    if magnitude > at_target_dust_band(target_balance):
        return MANUAL_FIRE_REFUSES
    return MANUAL_FIRE_PARKED


def manual_fire_noop_tooltip(
    ammo: Any,
    target_balance: float,
    dispute: Optional[Dict[str, float]] = None,
    press_refusal: str = "",
) -> str:
    """The Fire tooltip for a press ``manual_fire_verdict`` calls refused.

    A ``dispute`` names both counts, both dollar figures and the gap, a
    ``press_refusal`` takes ``FIRE_TIP_MANUAL_PRESS_FORMAT``, and
    ``FIRE_TIP_MANUAL_NOOP_FORMAT`` names the distance,
    ``manual_fire_dust_band`` and ``at_target_dust_band``.
    """
    if dispute is not None:
        return FIRE_TIP_MANUAL_DISPUTED_FORMAT.format(**dispute)
    if press_refusal:
        return cause_fitted(FIRE_TIP_MANUAL_PRESS_FORMAT, press_refusal)
    reading = ammo if isinstance(ammo, dict) else {}
    return FIRE_TIP_MANUAL_NOOP_FORMAT.format(
        magnitude=abs(float(reading.get("delta", NO_DELTA) or NO_DELTA)),
        dust_band=manual_fire_dust_band(target_balance),
        tick_band=at_target_dust_band(target_balance),
    )


def refused_fire(
    ammo: Any,
    target_balance: float,
    hold: str,
    dispute: Optional[Dict[str, float]],
    risk: list,
    press_refusal: str = "",
) -> tuple:
    """``FIRE_PATH_HELD`` and no line while ``hold`` names a hold, else
    ``FIRE_PATH_MANUAL_NOOP`` and its tooltip."""
    if hold:
        return FIRE_PATH_HELD, EMPTY_TEXT
    tip = manual_fire_noop_tooltip(ammo, target_balance, dispute, press_refusal)
    return FIRE_PATH_MANUAL_NOOP, fitted(tip, *risk)


#: Each solid Fire path's tooltip, and what a press on it does when ``manual_fire_verdict`` acts.
TRADE_NOW_TIPS = {
    FIRE_PATH_SCRUM_SOLID: (
        FIRE_TIP_SCRUM_SOLID,
        "Pressing sells back to target at once.",
    ),
    FIRE_PATH_FOLD_SOLID: (
        FIRE_TIP_FOLD_SOLID,
        "Pressing buys back to target at once.",
    ),
}


def trade_now_path(status: Any) -> str:
    """The solid Fire path of the side a bot's ``zone_phase.count_fields`` counts in Trade Now, else ""."""
    from ...trading.vote_boost import FOLD_SIDE, SCRUM_SIDE, ZONE_TRADE_NOW
    from ...trading.zone_phase import ZONE_COUNT_KEY

    counted = status.get(ZONE_COUNT_KEY)
    if not isinstance(counted, dict) or counted.get("count") != ZONE_TRADE_NOW:
        return EMPTY_TEXT
    solid = {SCRUM_SIDE: FIRE_PATH_SCRUM_SOLID, FOLD_SIDE: FIRE_PATH_FOLD_SOLID}
    return solid.get(str(counted.get("side") or EMPTY_TEXT), EMPTY_TEXT)


def phase_fire(scrum_phase: Any, risk: list) -> tuple:
    """The Fire path and tooltip by ``scrum_phase`` for a press that does nothing."""
    if scrum_phase == "fire":
        return FIRE_PATH_PHASE_FIRE, fitted(FIRE_TIP_PHASE_FIRE, *risk)
    if scrum_phase == "track":
        return FIRE_PATH_PHASE_TRACK, FIRE_TIP_PHASE_TRACK
    return FIRE_PATH_PHASE_SEARCH, FIRE_TIP_PHASE_SEARCH


def armed_fire(
    status: Any,
    ammo: Any,
    target_val: float,
    dispute: Optional[Dict[str, float]] = None,
) -> tuple:
    """``armed_path_and_tip`` with its tooltip under ``press_tooltip``, the one
    reading both build variants draw on an enabled Fire button."""
    path, tip = armed_path_and_tip(status, ammo, target_val, dispute)
    return path, press_tooltip(tip, status)


def armed_path_and_tip(
    status: Any,
    ammo: Any,
    target_val: float,
    dispute: Optional[Dict[str, float]] = None,
) -> tuple:
    """The path and tooltip of an enabled Fire button, solid only on ``trade_now_path``."""
    ceiling_enabled = status.get("position_ceiling_enabled", False)
    ceiling_ratio = status.get("ceiling_ratio")
    fold_blocked = (
        ceiling_enabled
        and ceiling_ratio is not None
        and ceiling_ratio >= CEILING_HARD_STOP_RATIO
    )
    risk = risk_lines(
        ceiling_enabled,
        ceiling_ratio,
        fold_taper_of(status),
        fold_blocked,
        status.get("detonation_enabled", False),
        status.get("detonation_timeframe", DEFAULT_DETONATION_TIMEFRAME),
        status.get("detonation_confidence_min", DEFAULT_DETONATION_CONFIDENCE),
    )
    hold = hold_of(status)
    press_refusal = manual_press_refusal_of(status)
    verdict = manual_fire_verdict(ammo, target_val, hold, dispute, press_refusal)
    scrum_phase = status.get("scrum_target_mode")
    solid = trade_now_path(status)
    if solid:
        said, press = TRADE_NOW_TIPS[solid]
        if verdict == MANUAL_FIRE_REFUSES:
            press = refused_fire(ammo, target_val, hold, dispute, [], press_refusal)[1]
        elif verdict != MANUAL_FIRE_ACTS:
            press = phase_fire(scrum_phase, [])[1]
        details = [" " + press] if press else []
        return solid, fitted(said, *details, *risk)
    if verdict == MANUAL_FIRE_REFUSES:
        return refused_fire(ammo, target_val, hold, dispute, risk, press_refusal)
    acts = verdict == MANUAL_FIRE_ACTS
    auto_fire = status.get("auto_fire", {}) or {}
    armed_action = status.get("armed_action")
    if armed_action == "scrum" and acts:
        blockers = list(auto_fire.get("scrum_blockers", []) or [])
        return (
            FIRE_PATH_SCRUM_OUTLINE,
            held_fire_tip(
                FIRE_TIP_SCRUM_OUTLINE,
                FIRE_TIP_SCRUM_REFUSED_FORMAT,
                FIRE_PRESS_SELLS,
                blockers,
                risk,
            ),
        )
    if armed_action == "fold" and acts:
        if fold_blocked:
            return FIRE_PATH_FOLD_CEILING, fitted(FIRE_TIP_FOLD_CEILING, *risk)
        blockers = list(auto_fire.get("fold_blockers", []) or [])
        return (
            FIRE_PATH_FOLD_OUTLINE,
            held_fire_tip(
                FIRE_TIP_FOLD_OUTLINE,
                FIRE_TIP_FOLD_REFUSED_FORMAT,
                FIRE_PRESS_BUYS,
                blockers,
                risk,
            ),
        )
    return phase_fire(scrum_phase, risk)


class SortLookups:
    """The two live readings ``sort_value`` needs, one pair per build variant.

    ``price`` answers one bot's price and its age in seconds, and
    ``denom_text`` answers what a Target-BTC or Target-ETH cell would draw.
    """

    def __init__(self, price, denom_text) -> None:
        self.price = price
        self.denom_text = denom_text


def surface_lookups() -> SortLookups:
    """The ``SortLookups`` the page's own ``TableCellsModel`` answers.

    The recorder is a throwaway ``TableCellsModel``, which keeps the
    ordering pass out of the table's own ``calls`` list.
    """
    cells = TableCellsModel()

    def price(status: Any) -> tuple:
        stats = status.get("stats") or {}
        return cells.fresh_price(
            cells.price_pool(),
            str(status.get("exchange", EMPTY_TEXT) or EMPTY_TEXT),
            str(status.get("symbol", EMPTY_TEXT) or EMPTY_TEXT),
            float(stats.get("current_price", NO_PRICE) or NO_PRICE),
        )

    def denom_text(quote: str, base: str, exchange_id: str, target: float) -> str:
        return cells.target_denom_cell(quote, base, exchange_id, target)[0]

    return SortLookups(price, denom_text)


def position_sort_value(status: Any, lookups: SortLookups):
    """The figure the Position Value cell draws, or None where it is blank.

    The cell blanks on no holdings, on no price, on a price ``lookups``
    did not age, and on an age ``past_age_limit`` refuses.
    """
    holdings = holdings_of(status)
    if holdings <= NO_HOLDINGS:
        return None
    price, age_s = lookups.price(status)
    if float(price or NO_PRICE) <= NO_PRICE:
        return None
    if age_s is None or past_age_limit(float(age_s)):
        return None
    return priced_position(holdings, float(price), quote_rate_of(status))


def ammo_sort_value(status: Any, lookups: SortLookups):
    """The figure the Ammo cell draws, or None where that cell is blank.

    ``ammo_text`` writes that distance from target without its sign, so
    ``ammo_sort_value`` answers it without its sign too.
    """
    stats = status.get("stats") or {}
    units = measured_units_of(status)
    price, _age_s = lookups.price(status)
    price = float(price or NO_PRICE)
    stats_pv = float(stats.get("position_value", NO_TARGET_VALUE) or NO_TARGET_VALUE)
    fresh = units > NO_HOLDINGS and price > NO_PRICE
    position = (
        priced_position(units, price, quote_rate_of(status)) if fresh else stats_pv
    )
    target = target_value(status)
    if position <= NO_TARGET_VALUE and units > NO_HOLDINGS:
        return None
    if target <= NO_TARGET_VALUE:
        return None
    if position <= NO_TARGET_VALUE:
        return abs(NO_TARGET_VALUE - target)
    return abs(position - target)


def denom_sort_value(column: int, status: Any, lookups: SortLookups):
    """The target a denom column orders by, or None where the cell is blank.

    Every row divides its target by one quote price, so ordering on the
    target orders on the units ``denom_text`` draws.
    """
    target = target_value(status)
    if target <= NO_TARGET_VALUE:
        return None
    quote = QUOTE_BTC if column == TARGET_BTC_COLUMN else QUOTE_ETH
    base = base_asset_of(status.get("symbol", EMPTY_TEXT) or EMPTY_TEXT)
    if not base or base == quote:
        return None
    drawn = lookups.denom_text(
        quote, base, str(status.get("exchange", EMPTY_TEXT) or EMPTY_TEXT), target
    )
    return target if drawn else None


def fire_sort_value(status: Any) -> float:
    """Where one bot ranks in FIRE_SORT_RANK: armed first, disabled last."""
    if status.get("mode", EMPTY_TEXT) != MODE_SCRUMMING:
        return FIRE_SORT_DISABLED
    if status.get("state", EMPTY_TEXT) not in ACTIVE_STATES:
        return FIRE_SORT_DISABLED
    armed = status.get("armed_action")
    if armed in FIRE_SORT_RANK:
        return FIRE_SORT_RANK[armed]
    phase = status.get("scrum_target_mode")
    if phase in FIRE_SORT_RANK:
        return FIRE_SORT_RANK[phase]
    return FIRE_SORT_IDLE


def sort_value(column: int, status: Any, lookups: SortLookups):
    """What one bot sorts by in one column, or None where its cell is blank.

    A SORT_KIND_NUMBER column answers the figure its cell was computed
    from, never the text the cell draws.
    """
    if SORT_KIND_BY_COL.get(column, SORT_KIND_NONE) == SORT_KIND_NONE:
        return None
    if column == BOT_ID_COLUMN:
        return icon_asset_of(
            str(status.get("symbol", EMPTY_TEXT) or EMPTY_TEXT)
        ).casefold()
    if column == SYMBOL_COLUMN:
        return str(status.get("symbol", EMPTY_TEXT) or EMPTY_TEXT).casefold()
    if column == POSITION_VALUE_COLUMN:
        return position_sort_value(status, lookups)
    if column == TRADES_COLUMN:
        stats = status.get("stats") or {}
        return float(stats.get("total_trades", NO_TRADES) or NO_TRADES)
    if column == TARGET_COLUMN:
        target = target_value(status)
        return target if target > NO_TARGET_VALUE else None
    if column in (TARGET_BTC_COLUMN, TARGET_ETH_COLUMN):
        return denom_sort_value(column, status, lookups)
    if column == AMMO_COLUMN:
        return ammo_sort_value(status, lookups)
    return fire_sort_value(status)


def order_statuses(
    statuses: list, column: int, descending: bool, lookups: SortLookups
) -> list:
    """One fleet ordered by one column, every blank cell beneath the figures.

    A column outside SORTABLE_COLUMNS answers the list unchanged, and the
    bot's own id breaks a tie so one fleet always lands one way.
    """
    if column not in SORTABLE_COLUMNS:
        return list(statuses)
    drawn = []
    blank = []
    for status in statuses:
        found = sort_value(column, status, lookups)
        if found is None:
            blank.append(status)
        else:
            drawn.append(
                (found, str(status.get("bot_id", EMPTY_TEXT) or EMPTY_TEXT), status)
            )
    drawn.sort(key=lambda row: (row[0], row[1]), reverse=descending)
    return [row[2] for row in drawn] + blank


def sort_direction(
    column: int,
    sort_column: int,
    descending: bool,
    sortable: tuple = SORTABLE_COLUMNS,
) -> str:
    """Which way one column is ordered, or SORT_UNSORTED when it is not sorted."""
    if column != sort_column or column not in sortable:
        return SORT_UNSORTED
    return SORT_DESCENDING if descending else SORT_ASCENDING


def sort_mark(direction: str) -> str:
    """The arrow one column's heading carries for its own sort_direction."""
    if direction == SORT_ASCENDING:
        return SORT_MARK_ASCENDING
    if direction == SORT_DESCENDING:
        return SORT_MARK_DESCENDING
    return SORT_MARK_NONE


def sort_tooltip(
    column: int, direction: str, kinds: dict[int, str] | None = None
) -> str:
    """The line one column's tooltip carries from SORT_TIP_BY_KIND."""
    kind = (SORT_KIND_BY_COL if kinds is None else kinds).get(column, SORT_KIND_NONE)
    return SORT_TIP_BY_KIND[kind][direction]


def selection_after_press(pressed_bot_id: str, shown_bot_id: str) -> str:
    """The bot a press on one row leaves selected.

    A press naming the bot already shown answers no bot, so the second
    press on one row turns the Voting Panel off; a press naming another
    bot answers that bot. ``BotStatusTable.mousePressEvent`` and
    ``BotStatusTableModel.on_row_pressed`` both decide it here, so the
    two build variants cannot drift apart.
    """
    pressed = str(pressed_bot_id or "")
    if not pressed or pressed == str(shown_bot_id or ""):
        return NO_SELECTION_BOT_ID
    return pressed


def selection_after_view_moved(
    selected_row: int, first_drawn_row: int, last_drawn_row: int
) -> int:
    """The row that keeps the highlight once the rows or the scroll moved.

    A ``selected_row`` outside the drawn band answers ``NO_SELECTION_ROW``, so
    a bot list releases its highlight rather than scroll to it.
    ``BotStatusTable.release_selection_off_view`` and
    ``BotStatusTableModel.on_view_scrolled`` both decide it here.
    """
    row = int(selected_row)
    first = int(first_drawn_row)
    last = int(last_drawn_row)
    if row < 0 or first < 0 or last < first:
        return NO_SELECTION_ROW
    if first <= row <= last:
        return row
    return NO_SELECTION_ROW


def cell(
    text: str, color: str = EMPTY_TEXT, tooltip: str = EMPTY_TEXT, **extra
) -> dict:
    """One table cell: its text, its colour, its tooltip and its alignment."""
    found = {
        "text": text,
        "color": color,
        "tooltip": tooltip,
        "alignment": ALIGNMENT,
        "alignment_value": ALIGNMENT_VALUE,
        "logo_path": EMPTY_TEXT,
        "logo_image": EMPTY_TEXT,
        "logo_size": LOGO_SIZE_PX,
        "link_url": EMPTY_TEXT,
        "chart_url": EMPTY_TEXT,
        "underline": False,
    }
    found.update(extra)
    return found


def blank_row() -> dict:
    """One row the rewrite made room for and has not written into yet.

    Ten empty cells and no buttons, which is what a table holds for a
    row it has counted and not filled.
    """
    return {"cells": [None] * COLUMN_COUNT, "fire": None, "detail": None}


class BotStatusTableModel:
    """The bot table: its headers, its rows, its buttons and its selection.

    ``update_bots`` rewrites every row from one list of bot statuses.
    ``refresh_header_dots`` rebuilds the ten column headers from the
    privacy register. ``on_privacy_toggled``, ``on_cell_clicked``,
    ``on_fire``, ``on_detail`` and ``on_row_pressed`` are the five things
    the operator can press. ``highlight_bot`` is the one the window calls
    instead, when the Voting Panel moved the selection. Every step is
    appended to ``calls`` in the order the shipped table makes it.
    """

    def __init__(
        self, on_bot_clicked=None, on_fire_clicked=None, on_bot_selected=None
    ) -> None:
        self.on_bot_clicked = on_bot_clicked
        self.on_fire_clicked = on_fire_clicked
        self.on_bot_selected = on_bot_selected
        self.exchange_id = ""
        self.bot_ids: list = []
        self.last_statuses: list = []
        self.rows: list = []
        self.skipped_rows: list = []
        self.headers: list = []
        self.calls: list[CellCall] = []
        self.current_row = NO_SELECTION_ROW
        self.has_selection = False
        self.opened_urls: list = []
        self.detail_clicks: list = []
        self.fire_clicks: list = []
        self.glows: list = []
        self.cells = TableCellsModel()
        self.sort_column = NO_SORT_COLUMN
        self.sort_descending = False
        self.refresh_header_dots()

    def refresh_header_dots(self) -> None:
        """Rebuild the ten column headers, each with its own dot's state."""
        try:
            registry = get_privacy_mask_registry()
        except Exception:
            self.calls.append([HEADER_FAILED])
            return
        found = []
        for column, label in enumerate(COLUMN_LABELS):
            field_id = PRIVACY_FIELD_BY_COL.get(column)
            masked = registry.is_masked(field_id) if field_id else None
            found.append(
                header_view(
                    column, label, masked, self.sort_column, self.sort_descending
                )
            )
        self.headers = found
        self.calls.append([HEADER_REFRESHED, len(found)])

    def on_header_sorted(self, column: int) -> None:
        """Order the rows by one column, reversing when it is already the one.

        A column outside SORTABLE_COLUMNS is recorded and changes nothing.
        """
        if column not in SORTABLE_COLUMNS:
            self.calls.append([SORT_IGNORED, column])
            return
        if column == self.sort_column:
            self.sort_descending = not self.sort_descending
        else:
            self.sort_column = column
            self.sort_descending = False
        self.calls.append([SORT_APPLIED, column, self.sort_descending])
        self.refresh_header_dots()
        if self.last_statuses:
            self.update_bots(self.last_statuses)

    def on_privacy_toggled(self, column: int) -> None:
        """Hide or show one column, then repaint the rows under the new state."""
        field_id = PRIVACY_FIELD_BY_COL.get(column)
        if not field_id:
            self.calls.append([HEADER_IGNORED, column])
            return
        try:
            registry = get_privacy_mask_registry()
            registry.set_masked(field_id, not registry.is_masked(field_id))
        except Exception:
            self.calls.append([HEADER_FAILED])
            return
        self.calls.append([HEADER_TOGGLED, column, field_id])
        self.refresh_header_dots()
        if self.last_statuses:
            self.update_bots(self.last_statuses)

    def set_row_count(self, count: int) -> None:
        """Make room for `count` rows, keeping the rows that already fit.

        A shrink drops the rows off the end and a growth adds empty ones,
        which is what the table itself does. A rewrite that stops part
        way therefore leaves the rows it did not reach as they were.
        """
        while len(self.rows) > count:
            self.rows.pop()
        while len(self.rows) < count:
            self.rows.append(blank_row())
        self.calls.append([ROW_COUNT_SET, count])

    def _sort_lookups(self) -> SortLookups:
        """The two readings ``order_statuses`` orders this model's rows by."""
        return surface_lookups()

    def update_bots(self, bot_statuses: list) -> None:
        """Rewrite every row from one list of bot statuses.

        The order is recomputed here, on every rewrite, so a column whose
        figures keep moving keeps the order the operator pressed for.
        """
        self.last_statuses = list(bot_statuses)
        bot_statuses = order_statuses(
            self.last_statuses,
            self.sort_column,
            self.sort_descending,
            self._sort_lookups(),
        )
        selected_before = self.get_selected_bot_id()
        self.set_row_count(len(bot_statuses))
        self.bot_ids = []
        self.skipped_rows = []
        for row, status in enumerate(bot_statuses):
            stats = status.get("stats", {})
            bot_id = status.get("bot_id", EMPTY_TEXT)
            self.bot_ids.append(bot_id)
            state = status.get("state", EMPTY_TEXT)
            mode = status.get("mode", EMPTY_TEXT)
            if mode != MODE_SCRUMMING:
                logging.getLogger(SKIP_LOGGER_NAME).warning(
                    SKIP_LOG_FORMAT,
                    mode,
                    bot_id[:SKIP_BOT_ID_LENGTH] if bot_id else SKIP_BOT_ID_MISSING,
                )
                self.rows[row] = blank_row()
                self.skipped_rows.append(row)
                self.calls.append([ROW_SKIPPED, row, mode])
                continue
            try:
                self._write_row(row, status, stats, state, mode)
            except Exception as exc:
                # One bad field stops one row; every other bot still paints.
                logger.warning(
                    ROW_REFUSED_LOG,
                    row,
                    bot_id[:SKIP_BOT_ID_LENGTH] if bot_id else SKIP_BOT_ID_MISSING,
                    type(exc).__name__,
                    exc,
                )
                self.rows[row] = blank_row()
                self.skipped_rows.append(row)
                self.calls.append([ROW_REFUSED, row, type(exc).__name__])
                continue
            self.calls.append([ROW_BUILT, row, bot_id])
        self.reanchor_selection(selected_before)

    def set_cell(self, row: int, column: int, found: dict) -> None:
        """Put one cell in one place, replacing whatever was there."""
        self.rows[row]["cells"][column] = found

    def cell_at(self, row: int, column: int) -> Optional[dict]:
        """The cell in one place, or None where the table holds none."""
        if not 0 <= row < len(self.rows):
            return None
        return self.rows[row]["cells"][column]

    def _write_row(self, row, status, stats, state, mode) -> None:
        """Write one row's eight cells and its two buttons, in paint order.

        Every value the row needs is computed before the first cell is
        written, and each cell is written as it is made, so a value that
        refuses part way leaves exactly the cells the table would keep.
        """
        target_val = self._target_value(status)
        price, price_age_s, quote_rate = self._price_reading(status, stats)
        holdings = float(status.get("current_holdings", NO_HOLDINGS))
        position = self.cells.position_value_cell(
            holdings, price, quote_rate, price_age_s, venue_units_of(status)
        )
        ammo = self._ammo_cell(
            stats,
            target_val,
            holdings,
            price,
            quote_rate,
            price_age_s,
            venue_units_of(status),
            venue_refusal_of(status),
            lot_units_of(status),
        )
        symbol = status.get("symbol", EMPTY_TEXT) or EMPTY_TEXT
        base_asset = base_asset_of(symbol)
        exchange_id = status.get("exchange", EMPTY_TEXT) or EMPTY_TEXT
        btc_text, btc_color = self.cells.target_denom_cell(
            QUOTE_BTC, base_asset, exchange_id, target_val
        )
        eth_text, eth_color = self.cells.target_denom_cell(
            QUOTE_ETH, base_asset, exchange_id, target_val
        )
        from ...exchange.history_store import stats_figure

        logo_asset = icon_asset_of(symbol)
        texts = [
            mask_or(logo_asset, PRIVACY_FIELD_BY_COL[0]),
            mask_or(status.get("symbol", EMPTY_TEXT), PRIVACY_FIELD_BY_COL[1]),
            mask_or(position["text"], PRIVACY_FIELD_BY_COL[2]),
            mask_or(stats_figure(stats), PRIVACY_FIELD_BY_COL[3]),
            mask_or(target_text(target_val), PRIVACY_FIELD_BY_COL[4]),
            mask_or(btc_text, PRIVACY_FIELD_BY_COL[5]),
            mask_or(eth_text, PRIVACY_FIELD_BY_COL[6]),
            mask_or(ammo["text"], PRIVACY_FIELD_BY_COL[7]),
        ]
        colors = {
            TARGET_BTC_COLUMN: btc_color,
            TARGET_ETH_COLUMN: eth_color,
            AMMO_COLUMN: ammo["color"],
        }
        for column, text in enumerate(texts):
            if column == BOT_ID_COLUMN:
                found = self._logo_cell(symbol, text)
            elif column == SYMBOL_COLUMN:
                found = self._symbol_cell(text, status, exchange_id, state, mode)
            elif column == POSITION_VALUE_COLUMN:
                found = cell(text, position["color"], position["tip"])
            elif column == AMMO_COLUMN:
                found = cell(text, colors[column], ammo["tip"])
            elif column in colors:
                found = cell(text, colors[column])
            else:
                found = cell(text)
            self.set_cell(row, column, found)
        self.rows[row]["fire"] = self._fire_button(
            status,
            state,
            mode,
            ammo,
            target_val,
            manual_fire_dispute(ammo, status, target_val, price, quote_rate),
        )
        self.rows[row]["detail"] = self._detail_button()

    def _target_value(self, status) -> float:
        """The ``target_value`` of one status, recorded as the row reads it."""
        found = target_value(status)
        self.calls.append([ROW_TARGET, found])
        return found

    def _price_reading(self, status, stats) -> tuple:
        """One price for this row, its age in seconds, and the quote rate.

        Read once per row, so the Position Value cell and the Ammo cell
        are priced from the same lookup rather than from two of them.
        """
        price, price_age_s = self.cells.fresh_price(
            self.cells.price_pool(),
            str(status.get("exchange", EMPTY_TEXT) or EMPTY_TEXT),
            str(status.get("symbol", EMPTY_TEXT) or EMPTY_TEXT),
            float(stats.get("current_price", NO_PRICE)),
        )
        quote_rate = float(
            status.get("quote_to_usd", DEFAULT_QUOTE_TO_USD) or DEFAULT_QUOTE_TO_USD
        )
        return price, price_age_s, quote_rate

    def _ammo_cell(
        self,
        stats,
        target_val,
        holdings,
        price,
        quote_rate,
        price_age_s,
        venue_units,
        venue_refusal=None,
        lot_units=None,
    ) -> dict:
        """The Ammo cell ``TableCellsModel.ammo_cell`` measures from ``holdings``, the
        count ``position_value_cell`` prices, with ``venue_units`` in its tooltip."""
        stats_pv = float(stats.get("position_value", NO_TARGET_VALUE))
        return self.cells.ammo_cell(
            stats_pv,
            holdings,
            price,
            quote_rate,
            target_val,
            price_age_s=price_age_s,
            venue_units=venue_units,
            venue_refusal=venue_refusal,
            lot_units=lot_units,
        )

    def _logo_cell(self, symbol, shown) -> dict:
        """The first column's cell, ``logo_cell`` over ``symbol``'s kept file and address."""
        asset = icon_asset_of(symbol)
        path = kept_logo_path(symbol)
        link = organisation_address(symbol)
        refused = organisation_refusal(symbol)
        self.calls.append([ROW_LOGO, asset, LOGO_SIZE_PX, bool(path), bool(link)])
        return logo_cell(asset, shown, path, link, refused)

    def _symbol_cell(self, text, status, exchange_id, state, mode) -> dict:
        """The Symbol cell: the state colour, the mode tooltip, and the chart link."""
        if not text:
            return cell(text)
        shown = shown_state(status) or state
        found = cell(
            text, state_color(shown), symbol_tooltip(mode_tooltip(mode, shown), status)
        )
        try:
            url = chart_url(exchange_id, status.get("symbol", EMPTY_TEXT) or EMPTY_TEXT)
        except Exception as exc:
            logger.debug(CHART_URL_SKIPPED_LOG, type(exc).__name__, exc)
            self.calls.append([ROW_SYMBOL_LINK_FAILED, type(exc).__name__])
            return found
        if url:
            found["chart_url"] = url
            found["underline"] = LINK_UNDERLINE
            found["tooltip"] = (
                found["tooltip"]
                + TOOLTIP_LINE_GAP
                + LINK_TIP_FORMAT.format(exchange_id=exchange_id, url=url)
            )
            self.calls.append([ROW_SYMBOL_LINK, url])
        return found

    def _fire_button(self, status, state, mode, ammo, target_val, dispute) -> dict:
        """The Manual Fire button: its word, its look, its tooltip and its glow.

        ``ammo`` is this row's own Ammo cell, already built, so the button
        reads the same distance the cell beside it drew. The word comes from
        ``FIRE_LABELS`` on the path the chain chose, so a refused press cannot
        draw a word that promises an order. ``armed_fire`` opens an enabled
        button's tooltip with the bot's newest press.
        """
        is_scrumming = mode == MODE_SCRUMMING
        is_active = state in ACTIVE_STATES
        enabled = is_scrumming and is_active
        if enabled:
            path, tip = self._armed_fire(status, ammo, target_val, dispute)
        elif not is_scrumming:
            path, tip = FIRE_PATH_NOT_SCRUMMING, FIRE_TIP_NOT_SCRUMMING
        else:
            path = FIRE_PATH_INACTIVE
            tip = FIRE_TIP_INACTIVE_FORMAT.format(state=state)
        glow = FIRE_GLOWS[path]
        if glow:
            self.glows.append(
                {
                    "color": glow,
                    "blur_radius": GLOW_BLUR_RADIUS,
                    "offset": list(GLOW_OFFSET),
                }
            )
            self.calls.append([FIRE_GLOW, glow])
        self.calls.append([FIRE_BUILT, path, enabled])
        return {
            "text": mask_or(FIRE_LABELS[path], FIRE_MASK_FIELD),
            "enabled": enabled,
            "height": BUTTON_HEIGHT_PX,
            "focus_policy": FOCUS_POLICY,
            "style_sheet": FIRE_STYLES[path],
            "tooltip": held_tooltip(tip, status),
            "path": path,
            "glow": glow,
            "glow_blur_radius": GLOW_BLUR_RADIUS if glow else 0,
            "glow_offset": list(GLOW_OFFSET),
        }

    def _armed_fire(self, status, ammo, target_val, dispute=None) -> tuple:
        """The path and the tooltip an enabled Fire button carries, from ``armed_fire``."""
        return armed_fire(status, ammo, target_val, dispute)

    def _detail_button(self) -> dict:
        """The Detail button, which is the same on every row."""
        self.calls.append([DETAIL_BUILT])
        return {
            "text": DETAIL_LABEL,
            "enabled": True,
            "height": BUTTON_HEIGHT_PX,
            "style_sheet": DETAIL_STYLE,
            "tooltip": DETAIL_TIP,
        }

    def get_selected_bot_id(self) -> str:
        """The bot the highlight is on, or nothing when none is highlighted."""
        if not self.has_selection:
            self.calls.append([SELECTION_READ, NO_SELECTION_BOT_ID])
            return NO_SELECTION_BOT_ID
        row = self.current_row
        found = (
            self.bot_ids[row] if 0 <= row < len(self.bot_ids) else NO_SELECTION_BOT_ID
        )
        self.calls.append([SELECTION_READ, found])
        return found

    def select_row(self, row: int) -> None:
        """Put the highlight on one row."""
        self.current_row = row
        self.has_selection = True
        self.calls.append([SELECTION_ROW, row])

    def clear_selection(self) -> None:
        """Take the highlight off every row."""
        self.has_selection = False
        self.calls.append([SELECTION_CLEARED])

    def _row_has_first_cell(self, row: int) -> bool:
        """Whether one row carries a first cell, so the highlight can rest on it."""
        return 0 <= row < len(self.rows) and self.rows[row]["cells"][0] is not None

    def reanchor_selection(self, previous_bot_id: str) -> None:
        """Put the highlight back on the BOT it was on, not on its row."""
        if not previous_bot_id:
            return
        if self.get_selected_bot_id() == previous_bot_id:
            return
        target = None
        for row, bot_id in enumerate(self.bot_ids):
            if bot_id == previous_bot_id:
                target = row
                break
        if target is not None and not self._row_has_first_cell(target):
            target = None
        self.clear_selection()
        if target is None:
            self.current_row = NO_SELECTION_ROW
        else:
            self.select_row(target)
        self.calls.append([SELECTION_ANCHORED, previous_bot_id, target])

    def select_row_for_bot(self, bot_id: str) -> None:
        """Put the highlight on the row whose Detail button was pressed."""
        if not bot_id:
            return
        target = None
        for row, found in enumerate(self.bot_ids):
            if found == bot_id:
                target = row
                break
        if target is None:
            return
        if not self._row_has_first_cell(target):
            return
        self.select_row(target)

    def highlight_bot(self, bot_id: str) -> str:
        """Put the highlight on the bot the Voting Panel draws, and answer it.

        The window calls this when the panel's own dropdown or an arrow
        moved the selection, so it tells nobody back.
        """
        wanted = str(bot_id or "")
        if wanted:
            self.select_row_for_bot(wanted)
        else:
            self.clear_selection()
            self.current_row = NO_SELECTION_ROW
        found = self.get_selected_bot_id()
        self.calls.append([ROW_HIGHLIGHTED, wanted, found])
        return found

    def on_row_pressed(self, bot_id: str) -> str:
        """Answer a press on one row and report the bot it leaves selected.

        ``selection_after_press`` decides it, so a press on the row already
        shown clears the selection instead of setting it again.
        """
        wanted = selection_after_press(str(bot_id or ""), self.get_selected_bot_id())
        if wanted:
            self.select_row_for_bot(wanted)
        else:
            self.clear_selection()
            self.current_row = NO_SELECTION_ROW
        self.calls.append([ROW_PRESSED, str(bot_id or ""), wanted])
        if self.on_bot_selected:
            self.on_bot_selected(wanted)
        return wanted

    def on_view_scrolled(self, band: Any) -> str:
        """Release the highlight when the rows drawn no longer carry it.

        ``band`` is the first and last drawn row. ``on_bot_selected`` is not
        called, so the Voting Panel keeps the bot it is drawing.
        """
        first, last = band
        if not self.has_selection:
            return NO_SELECTION_BOT_ID
        kept = selection_after_view_moved(self.current_row, first, last)
        self.calls.append([SELECTION_RELEASED, int(first), int(last), kept])
        if kept != NO_SELECTION_ROW:
            return self.get_selected_bot_id()
        self.clear_selection()
        self.current_row = NO_SELECTION_ROW
        return NO_SELECTION_BOT_ID

    def on_detail(self, bot_id: str) -> None:
        """Select the row, then hand the bot to whatever opens the detail."""
        self.select_row_for_bot(bot_id)
        self.detail_clicks.append(bot_id)
        self.calls.append([DETAIL_CLICKED, bot_id])
        if self.on_bot_clicked:
            self.on_bot_clicked(bot_id)

    def on_fire(self, bot_id: str) -> None:
        """Hand the bot to whatever runs Manual Fire."""
        self.fire_clicks.append(bot_id)
        self.calls.append([FIRE_CLICKED, bot_id])
        if self.on_fire_clicked:
            self.on_fire_clicked(bot_id)

    def on_cell_clicked(self, row: int, column: int) -> str:
        """The address a click on one cell asks to be opened, empty for every other cell.

        ``LINK_FIELD_BY_COLUMN`` names the field each column's click reads,
        and ``opening_address`` refuses one that is not https with a host.
        """
        field = LINK_FIELD_BY_COLUMN.get(int(column))
        if field is None:
            self.calls.append([CELL_IGNORED, column])
            return EMPTY_TEXT
        found = self.cell_at(row, column)
        if found is None:
            self.calls.append([CELL_IGNORED, column])
            return EMPTY_TEXT
        held = found.get(field, EMPTY_TEXT)
        if not held:
            self.calls.append([CELL_IGNORED, column])
            return EMPTY_TEXT
        url, refused = opening_refusal(held)
        if not url:
            named = address_refusal(refused)
            logger.warning(OPENING_REFUSED_LOG, str(held), named or refused)
            self.calls.append([CELL_REFUSED, column, held, named])
            return EMPTY_TEXT
        self.opened_urls.append(url)
        self.calls.append([CELL_OPENED, url])
        return url


PANE_MODEL: Optional[BotStatusTableModel] = None

PANE_MODELS: Dict[str, BotStatusTableModel] = {}


def pane_model() -> BotStatusTableModel:
    """The one ``BotStatusTableModel`` the bridge keeps between calls.

    ``BotStatusTableModel`` is built on the first call and never at import,
    since ``refresh_header_dots`` reads the privacy register.
    """
    global PANE_MODEL
    if PANE_MODEL is None:
        PANE_MODEL = BotStatusTableModel()
    return PANE_MODEL


RESET_PARAM = "reset"
STATUSES_PARAM = "statuses"
# The Simulator and the Paper forks still send a header press under this name.
HEADER_CLICK_PARAM = "header_click"
PRIVACY_TOGGLE_PARAM = "privacy_toggle"
SORT_COLUMN_PARAM = "sort_column"
CELL_CLICK_PARAM = "cell_click"
# The three request names below differ from the row keys ``fire``, ``detail``
# and ``exchange_id`` the payload already carries.
FIRE_PARAM = "fire_bot"
DETAIL_PARAM = "detail_bot"
SELECT_BOT_PARAM = "select_bot"
VIEW_BAND_PARAM = "view_band"
EXCHANGE_ID_PARAM = "for_exchange"


def pane_model_for(exchange_id: str) -> BotStatusTableModel:
    """The table ``PANE_MODELS`` keeps for one exchange.

    One ``BotStatusTableModel`` per exchange id, so two screens on the
    same page do not share rows or a highlight.
    """
    held = PANE_MODELS.get(exchange_id)
    if held is None:
        held = BotStatusTableModel()
        PANE_MODELS[exchange_id] = held
    held.exchange_id = exchange_id
    return held


def build_model(statuses: Optional[list] = None) -> BotStatusTableModel:
    """One model driven from a list of bot statuses."""
    model = BotStatusTableModel()
    if statuses is not None:
        model.update_bots(statuses)
    return model


def build_view_model(model: BotStatusTableModel) -> dict:
    """Return the whole surface state as one serialisable dict."""
    return {
        "method": METHOD,
        "accessible_name": ACCESSIBLE_NAME,
        "columns": list(COLUMN_LABELS),
        "column_count": COLUMN_COUNT,
        "column_tooltips": dict(COLUMN_TOOLTIPS),
        "fixed_widths": dict(FIXED_WIDTHS),
        "privacy_field_by_col": dict(PRIVACY_FIELD_BY_COL),
        "state_colors": dict(STATE_COLORS),
        "default_state_color": DEFAULT_STATE_COLOR,
        "revealed_glyph": REVEALED_GLYPH,
        "masked_glyph": MASKED_GLYPH,
        "state_masked": STATE_MASKED,
        "state_revealed": STATE_REVEALED,
        "headers": [dict(found) for found in model.headers],
        "rows": [
            {
                "bot_id": (
                    model.bot_ids[index]
                    if index < len(model.bot_ids)
                    else NO_SELECTION_BOT_ID
                ),
                "skipped": index in model.skipped_rows,
                "cells": [
                    dict(found) if found is not None else None for found in row["cells"]
                ],
                "fire": dict(row["fire"]) if row["fire"] else None,
                "detail": dict(row["detail"]) if row["detail"] else None,
            }
            for index, row in enumerate(model.rows)
        ],
        "row_count": len(model.rows),
        "skipped_rows": list(model.skipped_rows),
        "bot_ids": list(model.bot_ids),
        "selected_bot_id": (
            model.bot_ids[model.current_row]
            if model.has_selection and 0 <= model.current_row < len(model.bot_ids)
            else NO_SELECTION_BOT_ID
        ),
        "current_row": model.current_row,
        "has_selection": model.has_selection,
        "alignment": ALIGNMENT,
        "alignment_value": ALIGNMENT_VALUE,
        "fire_column": FIRE_COLUMN,
        "detail_column": DETAIL_COLUMN,
        "button_columns": list(BUTTON_COLUMNS),
        "bot_id_column": BOT_ID_COLUMN,
        "symbol_column": SYMBOL_COLUMN,
        "position_value_column": POSITION_VALUE_COLUMN,
        "position_blank_text": POSITION_BLANK_TEXT,
        "position_paths": list(POSITION_PATHS),
        "target_btc_column": TARGET_BTC_COLUMN,
        "target_eth_column": TARGET_ETH_COLUMN,
        "ammo_column": AMMO_COLUMN,
        "fire_paths": list(FIRE_PATHS),
        "fire_styles": dict(FIRE_STYLES),
        "fire_glows": dict(FIRE_GLOWS),
        "fire_label": FIRE_LABEL,
        "fire_mask_field": FIRE_MASK_FIELD,
        "detail_label": DETAIL_LABEL,
        "detail_style": DETAIL_STYLE,
        "detail_tooltip": DETAIL_TIP,
        "button_height": BUTTON_HEIGHT_PX,
        "focus_policy": FOCUS_POLICY,
        "glow_blur_radius": GLOW_BLUR_RADIUS,
        "glow_offset": list(GLOW_OFFSET),
        "glows": [dict(found) for found in model.glows],
        "logo_size": LOGO_SIZE_PX,
        "row_height": ROW_HEIGHT_PX,
        "link_color": LINK_COLOR,
        "link_underline": LINK_UNDERLINE,
        "link_field_by_column": {
            str(column): field for column, field in LINK_FIELD_BY_COLUMN.items()
        },
        "opening_schemes": list(OPENING_SCHEMES),
        "browser_new_window": BROWSER_NEW_WINDOW,
        "opened_urls": list(model.opened_urls),
        "detail_clicks": list(model.detail_clicks),
        "fire_clicks": list(model.fire_clicks),
        "mode_scrumming": MODE_SCRUMMING,
        "active_states": list(ACTIVE_STATES),
        "unknown_state_text": UNKNOWN_STATE_TEXT,
        "no_target_text": NO_TARGET_TEXT,
        "skip_bot_id_length": SKIP_BOT_ID_LENGTH,
        "skip_bot_id_missing": SKIP_BOT_ID_MISSING,
        "ceiling_hard_stop_ratio": CEILING_HARD_STOP_RATIO,
        "ceiling_approach_ratio": CEILING_APPROACH_RATIO,
        "percent_scale": PERCENT_SCALE,
        "default_fold_taper": DEFAULT_FOLD_TAPER,
        "fold_taper_field": FOLD_TAPER_FIELD,
        "fold_taper_field_retired": FOLD_TAPER_FIELD_RETIRED,
        "default_detonation_timeframe": DEFAULT_DETONATION_TIMEFRAME,
        "default_detonation_confidence": DEFAULT_DETONATION_CONFIDENCE,
        "default_quote_to_usd": DEFAULT_QUOTE_TO_USD,
        "fire_tooltips": {
            FIRE_PATH_SCRUM_SOLID: FIRE_TIP_SCRUM_SOLID,
            FIRE_PATH_SCRUM_OUTLINE: FIRE_TIP_SCRUM_OUTLINE,
            FIRE_PATH_FOLD_CEILING: FIRE_TIP_FOLD_CEILING,
            FIRE_PATH_FOLD_SOLID: FIRE_TIP_FOLD_SOLID,
            FIRE_PATH_FOLD_OUTLINE: FIRE_TIP_FOLD_OUTLINE,
            FIRE_PATH_PHASE_FIRE: FIRE_TIP_PHASE_FIRE,
            FIRE_PATH_PHASE_TRACK: FIRE_TIP_PHASE_TRACK,
            FIRE_PATH_PHASE_SEARCH: FIRE_TIP_PHASE_SEARCH,
            FIRE_PATH_NOT_SCRUMMING: FIRE_TIP_NOT_SCRUMMING,
        },
        "fire_inactive_tooltip_format": FIRE_TIP_INACTIVE_FORMAT,
        "fire_manual_noop_tooltip_format": FIRE_TIP_MANUAL_NOOP_FORMAT,
        "header_dot_tip_format": HEADER_DOT_TIP_FORMAT,
        "header_dot_action_mask": HEADER_DOT_ACTION_MASK,
        "header_dot_action_reveal": HEADER_DOT_ACTION_REVEAL,
        "header_label_wrap": HEADER_LABEL_WRAP,
        "header_label_font_px": HEADER_LABEL_FONT_PX,
        "header_label_min_font_px": HEADER_LABEL_MIN_FONT_PX,
        "header_label_style": HEADER_LABEL_STYLE,
        "header_dot_font_px": HEADER_DOT_FONT_PX,
        "header_dot_row_px": HEADER_DOT_ROW_PX,
        "header_dot_style": HEADER_DOT_STYLE,
        "header_cell_pad_px": HEADER_CELL_PAD_PX,
        "header_cell_gap_px": HEADER_CELL_GAP_PX,
        "fit_columns": list(FIT_COLUMNS),
        "cell_min_font_px": CELL_MIN_FONT_PX,
        "cell_text_pad_px": CELL_TEXT_PAD_PX,
        "mode_tip_format": MODE_TIP_FORMAT,
        "link_tip_format": LINK_TIP_FORMAT,
        "blockers_tip_format": BLOCKERS_TIP_FORMAT,
        "blockers_separator": BLOCKERS_SEPARATOR,
        "ceiling_reached_format": CEILING_REACHED_FORMAT,
        "ceiling_approach_format": CEILING_APPROACH_FORMAT,
        "ceiling_normal_format": CEILING_NORMAL_FORMAT,
        "detonation_format": DETONATION_FORMAT,
        "skip_log_format": SKIP_LOG_FORMAT,
        "row_refused_log": ROW_REFUSED_LOG,
        "chart_url_skipped_log": CHART_URL_SKIPPED_LOG,
        "chart_open_failed_log": CHART_OPEN_FAILED_LOG,
        "fire_style_head": FIRE_STYLE_HEAD,
        "no_glow": NO_GLOW,
        "no_blockers_text": NO_BLOCKERS_TEXT,
        "empty_text": EMPTY_TEXT,
        "symbol_separator": SYMBOL_SEPARATOR,
        "quote_btc": QUOTE_BTC,
        "quote_eth": QUOTE_ETH,
        "no_selection_row": NO_SELECTION_ROW,
        "no_selection_bot_id": NO_SELECTION_BOT_ID,
        "no_target_value": NO_TARGET_VALUE,
        "no_price": NO_PRICE,
        "no_holdings": NO_HOLDINGS,
        "venue_units_field": VENUE_UNITS_FIELD,
        "venue_refusal_field": VENUE_REFUSAL_FIELD,
        "no_trades": NO_TRADES,
        "sorting_enabled": SORTING_ENABLED,
        "sortable_columns": list(SORTABLE_COLUMNS),
        "sort_kind_by_col": dict(SORT_KIND_BY_COL),
        "sort_column": model.sort_column,
        "sort_descending": model.sort_descending,
        "no_sort_column": NO_SORT_COLUMN,
        "sort_ascending": SORT_ASCENDING,
        "sort_descending_word": SORT_DESCENDING,
        "sort_unsorted": SORT_UNSORTED,
        "sort_mark_ascending": SORT_MARK_ASCENDING,
        "sort_mark_descending": SORT_MARK_DESCENDING,
        "sort_mark_none": SORT_MARK_NONE,
        "sort_column_param": SORT_COLUMN_PARAM,
        "header_sort_mark_style": HEADER_SORT_MARK_STYLE,
        "header_sort_mark_box_px": HEADER_SORT_MARK_BOX_PX,
        "selection_behavior": SELECTION_BEHAVIOR,
        "edit_triggers": EDIT_TRIGGERS,
        "alternating_row_colors": ALTERNATING_ROW_COLORS,
        "vertical_header_visible": VERTICAL_HEADER_VISIBLE,
        "header_resize_mode": HEADER_RESIZE_MODE,
        "fixed_resize_mode": FIXED_RESIZE_MODE,
        "skin": dict(SKIN),
        "style_sheet": STYLE_SHEET,
        "timers": dict(TIMERS),
        "timer_delays_ms": list(TIMER_DELAYS_MS),
        "bus_topics": list(BUS_TOPICS),
        "actions": dict(ACTIONS),
        "exchange_id": model.exchange_id,
        "reset_param": RESET_PARAM,
        "statuses_param": STATUSES_PARAM,
        "exchange_id_param": EXCHANGE_ID_PARAM,
        "header_click_param": HEADER_CLICK_PARAM,
        "privacy_toggle_param": PRIVACY_TOGGLE_PARAM,
        "cell_click_param": CELL_CLICK_PARAM,
        "fire_param": FIRE_PARAM,
        "detail_param": DETAIL_PARAM,
        "select_bot_param": SELECT_BOT_PARAM,
        "view_band_param": VIEW_BAND_PARAM,
        "logger_name": LOGGER_NAME,
        "skip_logger_name": SKIP_LOGGER_NAME,
        "calls": [list(call) for call in model.calls],
    }


def drive(model: BotStatusTableModel, params: dict) -> dict:
    """Apply one request to ``model``, reading each ``*_PARAM`` field.

    ``view_model`` and ``live_view_model`` both run their request here.
    """
    statuses = params.get(STATUSES_PARAM)
    if statuses is not None:
        model.update_bots(statuses)
    if params.get(PRIVACY_TOGGLE_PARAM) is not None:
        model.on_privacy_toggled(params[PRIVACY_TOGGLE_PARAM])
    if params.get(SORT_COLUMN_PARAM) is not None:
        model.on_header_sorted(int(params[SORT_COLUMN_PARAM]))
    if params.get(CELL_CLICK_PARAM) is not None:
        row, column = params[CELL_CLICK_PARAM]
        model.on_cell_clicked(row, column)
    if params.get(FIRE_PARAM) is not None:
        model.on_fire(params[FIRE_PARAM])
    if params.get(DETAIL_PARAM) is not None:
        model.on_detail(params[DETAIL_PARAM])
    if params.get(SELECT_BOT_PARAM) is not None:
        model.on_row_pressed(str(params[SELECT_BOT_PARAM]))
    if params.get(VIEW_BAND_PARAM) is not None:
        model.on_view_scrolled(params[VIEW_BAND_PARAM])
    return build_view_model(model)


def view_model(params: dict) -> dict:
    """Bridge handler for ``bot_status_table.state``.

    Reads each request field a ``*_PARAM`` constant names. The table keeps
    its rows and its highlight between calls because the shipped table
    does; ``RESET_PARAM`` is what a fresh paint sends.
    """
    global PANE_MODEL
    if params.get(RESET_PARAM, False):
        PANE_MODEL = BotStatusTableModel()
    held = pane_model()
    held.exchange_id = str(params.get(EXCHANGE_ID_PARAM) or "")
    return drive(held, params)


def scrumming_statuses(statuses: Any) -> list:
    """The records of ``statuses`` whose mode is ``MODE_SCRUMMING``.

    ``update_bots`` skips and logs any other mode, so the Scrumming table
    is only ever handed the bots that belong in it.
    """
    return [
        found
        for found in statuses or []
        if isinstance(found, dict) and found.get("mode") == MODE_SCRUMMING
    ]


def live_view_model(params: dict, live: Any) -> dict:
    """Build the table ``EXCHANGE_ID_PARAM`` names from the running fleet.

    ``live.bot_manager.list_bots_by_exchange`` names the bots, filtered to
    ``MODE_SCRUMMING``; ``view_model`` answers while no manager is bound.
    """
    manager = getattr(live, "bot_manager", None)
    if manager is None or not hasattr(manager, "list_bots_by_exchange"):
        return view_model(params)
    asked = dict(params or {})
    exchange_id = str(asked.get(EXCHANGE_ID_PARAM) or "")
    if asked.pop(RESET_PARAM, False):
        PANE_MODELS.pop(exchange_id, None)
    if asked.get(STATUSES_PARAM) is None:
        asked[STATUSES_PARAM] = scrumming_statuses(
            manager.list_bots_by_exchange(exchange_id)
        )
    return drive(pane_model_for(exchange_id), asked)


def bind_live(live: Any) -> Any:
    """Return a ``bot_status_table.state`` handler reading ``live``.

    ``build_registry`` calls this when the running program serves the bridge.
    """

    def handler(params: dict) -> dict:
        return live_view_model(params or {}, live)

    return handler
