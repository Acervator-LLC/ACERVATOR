"""The Stack Tranches tab, without Qt.

``StackTranchesTabModel.build`` fills the summary rows, the two clear
buttons and the ``stack_table`` rows, while ``refresh``,
``settle_after_clear``, ``clear_tranches`` and
``clear_lifetime_counters`` run the paths the two buttons run.
``BotConfig``, ``BotSource``, ``TabHost`` and ``StateSaver`` stand in
for the bot, its config, the dialog's tab strip and the fleet save.
``src.core.desktop_bridge`` registers ``view_model`` under ``METHOD``,
and ``build`` takes the epoch second it ages tranches against.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from ...trading.extractor_credits import held_credit_usd
from ...trading.otd_math import fold_rebuy_price
from ...trading.scrumming.sizing import (
    estimated_fee_usd,
    priced_usd,
    sale_proceeds_usd,
    tranche_surplus_usd,
)
from ...trading.stack_math import holds_live_order, rung_open_units
from ...trading.tranche_budget import (
    LISTED_FORMAT,
    bot_dollar_rate,
    bot_tranche_budget,
    stack_tranche_usd,
)
from .. import design_system as ds
from ..descriptions import STACK_TRANCHES_TAB_DESCRIPTIONS
from .fold_tranches_tab_surface import (
    DELETE_COLUMN_HEADER,
    FIRE_COLUMN_HEADER,
    FOLD_TRANCHE_BG_HEX,
    NO_CELL_COLOR,
    PROJECTED_COLUMN_HEADER,
    PROJECTED_NO_SETTINGS,
    PROJECTION_COLUMNS,
    REZERO_COLUMN_HEADER,
    STATUS_COLUMN_HEADER,
    TRANCHE_ROW_BORDER_PX,
    TRANCHE_ROW_HEIGHT_PX,
    Projection,
    ProjectionReading,
    held_projection,
    projection_cells,
    projection_reading,
    rezero_distance_pct,
    row_border_hex,
    shown_price,
    tranche_budget_rows,
)

#: The Extractor Credits row the Stack window's health box draws.
EXTRACTOR_CREDITS_ROW_LABEL = "Extractor Credits:"

#: The Extractor Credits row's text: the dollars credited and the Stack Tranches holding them.
EXTRACTOR_CREDITS_FORMAT = "{usd} on {count} Stack Tranche(s)"

#: The Extractor Credits row's text while no Stack Tranche holds a credit.
EXTRACTOR_CREDITS_NONE_TEXT = (
    "none yet: an Extractor's profit raises the Target Balance and spreads here"
)

#: The Extractor Credits row's mouse-over.
EXTRACTOR_CREDITS_TOOLTIP = (
    "Each Extractor profit raises the Target Balance by its dollar value, and the "
    "Extractor Credit Spread setting spreads it across the pending Stack Tranches. "
    "A credit is a figure: it sizes, prices and sends no order."
)


def extractor_credit_totals(bot: Any) -> tuple[float, int]:
    """The ``held_credit_usd`` dollars across ``bot``'s Stack Tranches, and how many hold a credit."""
    held = [
        held_credit_usd(rung) for rung in getattr(bot, TRANCHES_ATTRIBUTE, None) or []
    ]
    return sum(held), sum(1 for usd in held if usd > 0.0)


def extractor_credits_text(bot: Any) -> str:
    """``EXTRACTOR_CREDITS_FORMAT`` of ``extractor_credit_totals``, else ``EXTRACTOR_CREDITS_NONE_TEXT``."""
    usd, count = extractor_credit_totals(bot)
    if count == 0:
        return EXTRACTOR_CREDITS_NONE_TEXT
    return EXTRACTOR_CREDITS_FORMAT.format(
        usd=LISTED_FORMAT.format(usd=usd), count=count
    )


def stack_budget_rows(bot: Any) -> list:
    """The Stack window's ``[label, text, style, tooltip]`` bucket rows: ``tranche_budget_rows``, then ``extractor_credits_text``."""
    return [
        *tranche_budget_rows(bot_tranche_budget(bot)),
        [
            EXTRACTOR_CREDITS_ROW_LABEL,
            extractor_credits_text(bot),
            NO_CELL_COLOR,
            EXTRACTOR_CREDITS_TOOLTIP,
        ],
    ]


def credit_cell(rung: dict) -> str:
    """One Stack Tranche's ``held_credit_usd`` in ``LISTED_FORMAT``, else ``NO_VALUE`` while it holds none."""
    usd = held_credit_usd(rung)
    return LISTED_FORMAT.format(usd=usd) if usd > 0.0 else NO_VALUE


def stack_fire_allowed(rung: dict) -> bool:
    """True where ``rung`` holds ``rung_open_units`` and no ``holds_live_order`` venue order, so its Fire is on."""
    return not holds_live_order(rung) and rung_open_units(rung) > 0.0


def stack_delete_allowed(rung: dict) -> bool:
    """True where ``clear_stack_tranches`` discards ``rung``: it holds no ``holds_live_order`` venue order."""
    return not holds_live_order(rung)


def stack_dollar_cell(rung: dict, bot: Any) -> str:
    """One Stack Tranche's dollar cell: ``stack_tranche_usd`` at ``bot_dollar_rate`` of ``bot`` in ``LISTED_FORMAT``, else ``NO_VALUE``."""
    usd = stack_tranche_usd(rung, bot_dollar_rate(bot))
    return NO_VALUE if usd is None else LISTED_FORMAT.format(usd=usd)


PROJECTED_STACK_TOOLTIP_FORMAT = (
    "Sale nets ${dollars:,.4f}. Re-zero ${price:.8f}, {fee:g}% fee, leaves "
    "${surplus:,.4f}, buying {gain:,.8f}; Max Growth Per Cycle leaves "
    "${room_usd:,.4f}, buying {room:,.8f}."
)
PROJECTED_CANCELLED = "No figure: this Stack Tranche is cancelled and sells nothing."
PROJECTED_NO_SIZE = "No figure: this Stack Tranche holds no readable size."
PROJECTED_NO_STACK_PRICE = "No figure: this Stack Tranche holds no readable price."
PROJECTED_SHADOW_ROW_TOOLTIP = (
    "No figure: a Shadow Tranche holds its units, and no sale may sell them."
)

STACK_PROJECTION_COLUMNS = (PROJECTED_COLUMN_HEADER, REZERO_COLUMN_HEADER)

#: The column ``credit_cell`` fills with each Stack Tranche's Extractor Credits.
CREDIT_COLUMN_HEADER = "Extractor Credits"
STACK_COLUMNS = (
    "#",
    "Target Price",
    "Size",
    "USD",
    "Mode",
    STATUS_COLUMN_HEADER,
    "Fill Price",
    "Age",
    *STACK_PROJECTION_COLUMNS,
    CREDIT_COLUMN_HEADER,
    FIRE_COLUMN_HEADER,
    DELETE_COLUMN_HEADER,
)
STACK_FIRE_COLUMN_INDEX = STACK_COLUMNS.index(FIRE_COLUMN_HEADER)
STACK_DELETE_COLUMN_INDEX = STACK_COLUMNS.index(DELETE_COLUMN_HEADER)

#: The mouse-over of a Stack row's Fire button.
STACK_FIRE_TOOLTIP = (
    "Sell this tranche's open units now, held to the units above the Target. "
    "Moves real money."
)

#: The mouse-over of a Fire button drawn off because its tranche sells nothing.
STACK_FIRE_OFF_TOOLTIP = (
    "This tranche holds no open units, or a venue order a read cancels first."
)

#: The mouse-over of a Stack row's delete button.
STACK_DELETE_TOOLTIP = (
    "Clear this one tranche, as Clear Stack Tranches does. Places no order."
)

#: The mouse-over of a delete button drawn off because the clear keeps its tranche.
STACK_DELETE_KEPT_TOOLTIP = "The clear keeps a tranche that holds a venue order."

#: The Stack Fire confirmation's title and question.
STACK_FIRE_CONFIRM_TITLE = "Stack Tranche Fire — confirm"
STACK_FIRE_CONFIRM_FORMAT = (
    "Fire Stack Tranche #{number}?\n\n"
    "  Sell:          {units:.8f} units\n"
    "  Target price:  ${price:.8f}\n\n"
    "This sells at MARKET now, past the TA and Target Delta gates. It sells only "
    "the units above the Target Balance, less this bot's open sales."
)

#: The box a Stack Fire shows once its press leaves the window.
STACK_FIRE_DISPATCHED_TITLE = "Stack Fire dispatched"
STACK_FIRE_DISPATCHED_FORMAT = (
    "Stack Tranche #{number}'s sale is dispatched.\n\n"
    "The result box appears here when {venue} answers the sale. Orders on "
    "{venue} may take several seconds at busy times."
)

#: The boxes a Stack Fire's answer shows, filled, open at the venue or refused.
STACK_FIRE_FILLED_TITLE = "Stack Fire filled"
STACK_FIRE_PLACED_TITLE = "Stack Fire placed"
STACK_FIRE_REFUSED_TITLE = "Stack Fire refused"
STACK_FIRE_RESULT_FORMAT = "Stack Tranche #{number}: {reason}."

#: What a Stack Fire or delete shows when its tranche left the list.
STACK_TRANCHE_GONE_FORMAT = (
    "Stack Tranche #{number} is no longer in this bot's Stack Tranches. Refresh "
    "the tab."
)
STACK_COLUMN_TOOLTIPS = (
    "This Stack Tranche's place on the ladder its buy opened.",
    "Price this Stack Tranche sells at.",
    "This Stack Tranche's size in units, with the units of any order joined to it.",
    (
        "This Stack Tranche's dollars at the bot's dollar rate: unfilled units at "
        "its Target Price, none once filled or cancelled."
    ),
    (
        "VISIBLE if the bot traded in Order Book visibility as this Stack Tranche "
        "opened; INVISIBLE if Internal."
    ),
    (
        "pending until a sale spends it, then filled; cancelled once a read cancels "
        "it. A Shadow Tranche reads holding."
    ),
    "Price the sale that filled this Stack Tranche was booked at.",
    "Time since this Stack Tranche opened.",
    (
        "Tokens this sale gains buying its units again at Re-zero $, after both fees, "
        "held to Max Growth Per Cycle."
    ),
    (
        "Price the sale's dollars buy its units again at: the sale price less the "
        "distance the bot re-zeros at."
    ),
    (
        "The dollars of Extractor profit spread onto this Stack Tranche. The profit "
        "raised the Target Balance; the credit sends no order."
    ),
    "Sell this tranche's open units now. Moves real money.",
    "Clear this one tranche, as Clear Stack Tranches does. Places no order.",
)
STATUS_COLUMN_INDEX = STACK_COLUMNS.index(STATUS_COLUMN_HEADER)
CELL_INDEX_FORMAT = "{value}"
CELL_PRICE_FORMAT = "${value:.8f}"
CELL_SIZE_FORMAT = "{value:.6f}"


def rung_sale_price(rung: dict) -> Optional[float]:
    """A filled ``rung``'s readable ``FILL_PRICE_KEY``, else its ``PRICE_KEY``, read by ``as_finite_float``."""
    if str(rung.get(STATUS_KEY)) == STATUS_FILLED:
        fill = as_finite_float(rung.get(FILL_PRICE_KEY))
        if fill is not None and fill > 0.0:
            return fill
    return as_finite_float(rung.get(PRICE_KEY))


def stack_projected_accumulation(rung: dict, reading: ProjectionReading) -> Projection:
    """``held_projection`` of ``tranche_surplus_usd`` of ``rung``'s sale, bought back at ``fold_rebuy_price`` of ``rezero_distance_pct``."""
    if reading.distance is None:
        return Projection(reason=reading.reason or PROJECTED_NO_SETTINGS)
    if str(rung.get(STATUS_KEY)) == STATUS_CANCELLED:
        return Projection(reason=PROJECTED_CANCELLED)
    size = tranche_size(rung)
    if size is None or size <= 0.0:
        return Projection(reason=PROJECTED_NO_SIZE)
    sale = rung_sale_price(rung)
    if sale is None or sale <= 0.0:
        return Projection(reason=PROJECTED_NO_STACK_PRICE)
    fee = reading.distance.fee_pct
    gross = priced_usd(size, sale)
    dollars = sale_proceeds_usd(gross, estimated_fee_usd(gross, fee))
    price = shown_price(fold_rebuy_price(sale, rezero_distance_pct(reading)))
    surplus = tranche_surplus_usd(dollars, size, price, fee)
    return held_projection(reading, [dollars, size, sale], price, surplus)


def stack_projection_cells(rung: dict, reading: ProjectionReading) -> list:
    """The ``STACK_PROJECTION_COLUMNS`` pairs of ``projection_cells`` of one Stack Tranche's ``stack_projected_accumulation``."""
    cells = projection_cells(
        stack_projected_accumulation(rung, reading), PROJECTED_STACK_TOOLTIP_FORMAT
    )
    return [cells[PROJECTION_COLUMNS.index(name)] for name in STACK_PROJECTION_COLUMNS]


def stack_row_cells(rung: dict, now_ts: float, projection: list, bot: Any) -> list:
    """The ``STACK_COLUMNS`` cell texts of one Stack Tranche of ``bot``, with its ``projection`` pairs in their places."""
    index = as_finite_float(rung.get(INDEX_KEY, 0))
    price = as_finite_float(rung.get(PRICE_KEY, 0))
    size = tranche_size(rung)
    stored_fill = rung.get(FILL_PRICE_KEY)
    fill = as_finite_float(stored_fill) if stored_fill else None
    opened = as_finite_float(rung.get(OPENED_TS_KEY))
    return [
        NO_VALUE if index is None else CELL_INDEX_FORMAT.format(value=int(index)),
        NO_VALUE if price is None else CELL_PRICE_FORMAT.format(value=price),
        NO_VALUE if size is None else CELL_SIZE_FORMAT.format(value=size),
        stack_dollar_cell(rung, bot),
        MODE_VISIBLE if rung.get(VISIBLE_KEY) else MODE_INVISIBLE,
        str(rung.get(STATUS_KEY, STATUS_UNKNOWN)),
        NO_VALUE if fill is None else FILL_FORMAT.format(value=fill),
        (
            format_age(now_ts - opened)
            if opened is not None and opened > 0
            else NO_VALUE
        ),
        *[text for text, _tip in projection],
        credit_cell(rung),
        BLANK_LINE,
        BLANK_LINE,
    ]


def shadow_row_cells(bot: Any, now_ts: float) -> list:
    """The ``STACK_COLUMNS`` cell texts of each Shadow Tranche ``bot`` holds: its sale floor, its units and what it paid."""
    from ...trading.bot_container import as_finite_float as admitted
    from ...trading.otd_math import DistanceSettingUnreadable, opposing_sale_price

    rows = list(getattr(bot, SHADOW_ATTRIBUTE, None) or [])
    if not rows:
        return []
    try:
        otd_pct = float(bot.opposing_trade_distance_pct())
    except (AttributeError, DistanceSettingUnreadable):
        otd_pct = None
    cells = []
    for number, row in enumerate(rows, start=1):
        units = admitted(row.get("units", 0)) or 0.0
        paid = admitted(row.get("price", 0)) or 0.0
        created = admitted(row.get("created_ts"))
        cells.append(
            [
                SHADOW_INDEX_FORMAT.format(number=number),
                (
                    NO_VALUE
                    if otd_pct is None
                    else CELL_PRICE_FORMAT.format(
                        value=opposing_sale_price(paid, otd_pct)
                    )
                ),
                CELL_SIZE_FORMAT.format(value=units),
                NO_VALUE,
                SHADOW_MODE,
                SHADOW_STATUS,
                FILL_FORMAT.format(value=paid),
                (
                    format_age(now_ts - created)
                    if created is not None and created > 0
                    else NO_VALUE
                ),
                *[NO_VALUE for _name in STACK_PROJECTION_COLUMNS],
                NO_VALUE,
                NO_VALUE,
                NO_VALUE,
            ]
        )
    return cells


def status_colour(rung: dict) -> Optional[str]:
    """The ``STATUS_COLOURS`` entry of ``rung``'s ``STATUS_KEY``, else ``NO_CELL_COLOR``."""
    return STATUS_COLOURS.get(str(rung.get(STATUS_KEY, STATUS_UNKNOWN)), NO_CELL_COLOR)


def row_marks(tooltip: str, colour: Optional[str]) -> tuple:
    """One row's cell tooltips, ``tooltip`` in each ``STACK_PROJECTION_COLUMNS`` cell, and cell colours, ``colour`` at ``STATUS_COLUMN_INDEX``."""
    tooltips = tuple(
        tooltip if name in STACK_PROJECTION_COLUMNS else None for name in STACK_COLUMNS
    )
    colours = tuple(
        colour if at == STATUS_COLUMN_INDEX else NO_CELL_COLOR
        for at in range(len(STACK_COLUMNS))
    )
    return tooltips, colours


@dataclass(frozen=True)
class StackTable:
    """The Stack table one draw shows: its ``rows`` of ``STACK_COLUMNS`` texts, each cell's ``tooltips`` and ``colours``, and each row's buttons."""

    rows: tuple
    tooltips: tuple
    colours: tuple
    numbers: tuple = ()
    fire_on: tuple = ()
    delete_on: tuple = ()


def stack_table(bot: Any, tranches: list, now_ts: float) -> StackTable:
    """Each Stack Tranche's ``stack_row_cells`` and each ``shadow_row_cells`` row, at one ``projection_reading`` of ``bot``."""
    reading = projection_reading(bot)
    rows: list = []
    marks: list = []
    buttons: list = []
    for place, rung in enumerate(tranches, start=1):
        projection = stack_projection_cells(rung, reading)
        rows.append(tuple(stack_row_cells(rung, now_ts, projection, bot)))
        marks.append(row_marks(projection[0][1], status_colour(rung)))
        buttons.append((place, stack_fire_allowed(rung), stack_delete_allowed(rung)))
    for cells in shadow_row_cells(bot, now_ts):
        rows.append(tuple(cells))
        marks.append(row_marks(PROJECTED_SHADOW_ROW_TOOLTIP, NO_CELL_COLOR))
        buttons.append((None, False, False))
    return StackTable(
        tuple(rows),
        tuple(tips for tips, _colours in marks),
        tuple(colours for _tips, colours in marks),
        tuple(one[0] for one in buttons),
        tuple(one[1] for one in buttons),
        tuple(one[2] for one in buttons),
    )


METHOD = "stack_tranches_tab.state"

TAB_LABEL = "Stack Tranches"

ACCESSIBLE_NAME = ""
CONTENT_SPACING_PX = 8
CONTENT_MARGINS_SET = False

TRANCHES_ATTRIBUTE = "_stack_tranches"
SHADOW_ATTRIBUTE = "_shadow_tranches"
CREATED_ATTRIBUTE = "_stack_created"
DISCARDED_ATTRIBUTE = "_stack_discarded"
RESET_TS_ATTRIBUTE = "_stack_counters_reset_ts"
CLEAR_TRANCHES_ATTRIBUTE = "clear_stack_tranches"
CLEAR_COUNTERS_ATTRIBUTE = "clear_stack_lifetime_counters"

CLEAR_REASON = "operator (GUI)"

STATUS_PENDING = "pending"
STATUS_FILLED = "filled"
STATUS_CANCELLED = "cancelled"
STATUS_UNKNOWN = "unknown"

# On FOLD_TRANCHE_BG_HEX: SUCCESS reads 8.65:1, EXTRACTOR_TRANCHE_BORDER 6.63:1, ERROR 3.27:1.
STATUS_COLOURS = {
    STATUS_FILLED: ds.SUCCESS,
    STATUS_CANCELLED: ds.EXTRACTOR_TRANCHE_BORDER,
}

SIZE_KEY = "size"
INDEX_KEY = "index"
PRICE_KEY = "price"
FILL_PRICE_KEY = "fill_price"
OPENED_TS_KEY = "opened_ts"
STATUS_KEY = "status"
VISIBLE_KEY = "visible"
ORDER_ID_KEY = "order_id"

SUMMARY_GROUP_TITLE = "Stack-Tranche Cycle Health"
SUMMARY_FORM_CONFIGURED_BY_HOST = True

PENDING_ROW_LABEL = "Pending tranches:"
FILLED_ROW_LABEL = "Filled tranches:"
CANCELLED_ROW_LABEL = "Cancelled tranches:"
PENDING_SIZE_ROW_LABEL = "Pending size (unfilled):"
OLDEST_AGE_ROW_LABEL = "Oldest pending age:"
OPENED_ROW_LABEL = "Lifetime tranches opened:"
FILL_RATIO_ROW_LABEL = "Fill ratio (filled/opened):"
DISCARDED_ROW_LABEL = "Lifetime tranches discarded (removed, not filled):"
ALIGNMENT_ROW_LABEL = "Open size vs the events that produced it:"
SHADOW_ROW_LABEL = "Shadow Tranches:"

EVENT_ID_KEY = "opposing_event_id"
EVENT_UNITS_KEY = "opposing_event_units"

ALIGNMENT_FORMAT = "{open_size:,.6f} open / {produced:,.6f} produced"
ALIGNMENT_NO_EVENT_TEXT = "no tranche names an opposing event"
ALIGNMENT_OVER_SUFFIX = "  (over by {over:,.6f})"
ALIGNMENT_UNNAMED_SUFFIX = "  (+{unnamed} naming no event)"

COUNT_FORMAT = "{count}"
PENDING_SIZE_FORMAT = "{size_total:,.6f} base units"
UNREADABLE_SUFFIX_FORMAT = "  (+{unreadable} unreadable)"
PENDING_SIZE_STYLE = (
    f"font-weight: bold; font-size: 13px; color: {ds.FOLD_RATIO_AMBER};"
)

NO_VALUE = "—"
NO_TIMESTAMP_TEXT = "— (no timestamp)"
NO_PENDING_TEXT = "no pending tranches"

FILL_RATIO_FORMAT = "{ratio:.1%}  ({filled}/{created})"
FILL_RATIO_CLEARED_TEXT = "—  (counters cleared)"
FILL_RATIO_NEVER_OPENED_TEXT = "—  (no stacks opened yet)"
FILL_RATIO_UNREADABLE_TEXT = "—  (opened count unreadable)"

RATIO_STYLE_FORMAT = "color: {colour};"
RATIO_NO_STYLE = ""
RATIO_MIN_OPENED = 3
RATIO_RED_BELOW = 0.3
RATIO_AMBER_BELOW = 0.7
RATIO_RED = ds.ERROR
RATIO_AMBER = ds.FOLD_RATIO_AMBER
RATIO_GREEN = ds.SUCCESS

CLEAR_BUTTON_COUNTED_FORMAT = "Clear {droppable} Stack Tranche(s)"
CLEAR_BUTTON_PLAIN_TEXT = "Clear Stack Tranches"
CLEAR_BUTTON_TOOLTIP = STACK_TRANCHES_TAB_DESCRIPTIONS["stack_clear_btn"]

COUNTERS_BUTTON_COUNTED_FORMAT = "Clear Lifetime Counters ({created} opened)"
COUNTERS_BUTTON_PLAIN_TEXT = "Clear Lifetime Counters"
COUNTERS_BUTTON_TOOLTIP = STACK_TRANCHES_TAB_DESCRIPTIONS["stack_counters_btn"]

DANGER_BUTTON_STYLE = (
    f"QPushButton {{ background: {ds.SETTINGS_DANGER_SURFACE}; "
    f"color: {ds.FOLD_RATIO_AMBER}; "
    f"border: 1px solid {ds.ERROR}; padding: 6px 12px; }} "
    f"QPushButton:disabled {{ color: {ds.TEXT_MUTED}; "
    f"border-color: {ds.BORDER_DISABLED}; }}"
)

EMPTY_TEXT = (
    "No stack tranches yet. When Stack Mode is enabled "
    "and a SCRUM fires or a buy fills, tranches will appear here."
)
EMPTY_STYLE = f"color: {ds.CARD_METRIC_LABEL}; padding: 12px;"
EMPTY_WORD_WRAP = True

DETAIL_GROUP_TITLE_FORMAT = "Tranches ({count})"

FILL_FORMAT = "${value:.8f}"

SHADOW_SUMMARY_FORMAT = "{count} holding {units:,.6f} base units"
SHADOW_INDEX_FORMAT = "S{number}"
SHADOW_MODE = "SHADOW"
SHADOW_STATUS = "holding"

MODE_VISIBLE = "VISIBLE"
MODE_INVISIBLE = "INVISIBLE"

AGE_SECONDS_MINUTE = 60
AGE_SECONDS_HOUR = 3600
AGE_SECONDS_DAY = 86400
AGE_SECONDS_FORMAT = "{whole}s"
AGE_MINUTES_FORMAT = "{whole}m"
AGE_HOURS_FORMAT = "{value:.1f}h"
AGE_DAYS_FORMAT = "{value:.1f}d"

REFRESHED = "refreshed"
NO_TAB_INSTALLED = "not refreshed: this dialog has no Stack " "Tranches tab installed"
TAB_NOT_LOCATED_FORMAT = "not refreshed: the tab could not be located ({error})"
TAB_GONE = "not refreshed: the Stack Tranches tab is no " "longer in this dialog"
REBUILD_RAISED_FORMAT = "not refreshed: rebuilding the tab raised {error}: {detail}"

REBUILT_LINE = (
    "The panel behind this message has been rebuilt " "and now shows the new state."
)
NOT_REBUILT_LINE_FORMAT = (
    "The panel was {refresh}. Close and reopen this " "dialog to see the new state."
)
SAVED_LINE = "Saved to disk."
NOT_SAVED_LINE_FORMAT = (
    "NOT SAVED TO DISK - {why}. The change holds in "
    "memory, and the platform's rolling save should "
    "write it within 60 seconds; a restart before "
    "that would bring it back."
)

CLEAR_TRANCHES_TITLE = "Clear stack tranches"
NOTHING_TO_DISCARD_TEXT = "This bot has no stack tranche this clear may " "discard."
KEPT_LIVE_NOTE_FORMAT = (
    "\n\n{live} tranche(s) hold resting " "exchange orders and are never removed."
)
NO_CLEAR_SUPPORT_TEXT = "This bot type does not support clearing stack " "tranches."
CONFIRM_DISCARD_FORMAT = "Discard {droppable} stack tranche(s) for {symbol}?"
CONFIRM_NO_ORDER_TEXT = (
    "This places NO order and cancels NO order. Holdings, "
    "cost basis and target balance are untouched - only the "
    "queued intent to sell is discarded."
)
CONFIRM_UNDONE_TEXT = "This cannot be undone."
CONFIRM_LIVE_NOTE_FORMAT = (
    "NOTE - {live} tranche(s) hold resting "
    "exchange orders and are KEPT. Removing a record "
    "that owns a live order would leave that order on "
    "the book with nothing tracking it."
)
CLEAR_FAILED_FORMAT = "Nothing was cleared - the call failed:\n\n{detail}"
DISCARDED_RESULT_FORMAT = (
    "Discarded {count} stack tranche(s) covering {size:.8f} base units."
)
KEPT_RESULT_FORMAT = (
    "No order was placed or cancelled. "
    "{kept} tranche(s) holding resting exchange "
    "orders were kept, and every holding, cost "
    "basis and target balance is unchanged."
)

CLEAR_COUNTERS_TITLE = "Clear stack lifetime counters"
COUNTERS_ALREADY_ZERO_TEXT = "This bot's lifetime stack counters already read " "zero."
NO_COUNTER_SUPPORT_TEXT = (
    "This bot type does not support clearing stack " "lifetime counters."
)
CONFIRM_COUNTERS_FORMAT = "Set the two lifetime stack counters for {symbol} to zero?"
CONFIRM_OPENED_LINE_FORMAT = "    opened    {opened}"
CONFIRM_DISCARDED_LINE_FORMAT = "    discarded {discarded}"
CONFIRM_COUNTERS_NO_ORDER_TEXT = (
    "This places NO order and removes NO tranche. Open "
    "stack tranches, holdings, cost basis and target balance "
    "are all unchanged - this clears the record of what "
    "happened, not what the bot holds."
)
CONFIRM_STILL_HOLDS_FORMAT = (
    "NOTE - this bot still holds {open_now} stack "
    "tranche(s). The panel reconciles opened minus "
    "discarded against that count, so it will read 0 "
    "against {open_now} until the next stack opens. No "
    "tranche is lost."
)
COUNTERS_RESULT_FORMAT = (
    "Cleared {cleared} counted stack event(s): opened "
    "{opened} and discarded {discarded}."
)
COUNTERS_BOTH_ZERO_TEXT = "Both now read 0 for this bot."
COUNTERS_KEPT_FORMAT = (
    "No order was placed and no tranche was removed. "
    "This bot still holds {open_now} stack tranche(s) and "
    "every holding it had."
)

BLANK_LINE = ""
BODY_JOIN = "\n"
RESULT_JOIN = "\n\n"

REPORT_COUNT_KEY = "count"
REPORT_SIZE_KEY = "size"
REPORT_KEPT_KEY = "kept_live_order"
REPORT_CLEARED_KEY = "cleared"
REPORT_BEFORE_KEY = "before"
REPORT_CREATED_KEY = "created"
REPORT_DISCARDED_KEY = "discarded"

INFORMATION_ICON = "information"
WARNING_ICON = "warning"
CRITICAL_ICON = "critical"
QUESTION_ICON = "warning_dialog"

YES_ANSWER = "yes"
NO_ANSWER = "cancel"
CONFIRM_DEFAULT_ANSWER = NO_ANSWER

ACTIONS = {
    "clear_button.clicked": "clear_tranches",
    "counters_button.clicked": "clear_lifetime_counters",
}

TIMERS: dict = {}
TIMER_DELAYS_MS: tuple = ()
BUS_TOPICS: tuple = ()
THREADS: tuple = ()
SIGNALS: tuple = ()
BUS_EMITS: tuple = ()

STEP_READ_BOT = "read_bot"
STEP_SUMMARY = "summary"
STEP_BUTTONS = "buttons"
STEP_EMPTY = "empty"
STEP_DETAIL = "detail"
STEP_NOTHING_TO_DISCARD = "nothing_to_discard"
STEP_NO_CLEAR_SUPPORT = "no_clear_support"
STEP_CONFIRM = "confirm"
STEP_DECLINED = "declined"
STEP_CALL_FAILED = "call_failed"
STEP_CLEARED = "cleared"
STEP_COUNTERS_ZERO = "counters_zero"
STEP_NO_COUNTER_SUPPORT = "no_counter_support"
STEP_COUNTERS_CLEARED = "counters_cleared"
STEP_SETTLED = "settled"
STEP_COUNTER_REFUSED = "counter_refused"

CALL_NAMES = (
    STEP_READ_BOT,
    STEP_SUMMARY,
    STEP_BUTTONS,
    STEP_EMPTY,
    STEP_DETAIL,
    STEP_NOTHING_TO_DISCARD,
    STEP_NO_CLEAR_SUPPORT,
    STEP_CONFIRM,
    STEP_DECLINED,
    STEP_CALL_FAILED,
    STEP_CLEARED,
    STEP_COUNTERS_ZERO,
    STEP_NO_COUNTER_SUPPORT,
    STEP_COUNTERS_CLEARED,
    STEP_SETTLED,
    STEP_COUNTER_REFUSED,
)

OUTCOME_NOTHING_TO_DISCARD = STEP_NOTHING_TO_DISCARD
OUTCOME_UNSUPPORTED = "unsupported"
OUTCOME_DECLINED = STEP_DECLINED
OUTCOME_FAILED = "failed"
OUTCOME_CLEARED = STEP_CLEARED
OUTCOME_ALREADY_ZERO = "already_zero"
OUTCOME_COUNTERS_CLEARED = STEP_COUNTERS_CLEARED

OUTCOMES = (
    OUTCOME_NOTHING_TO_DISCARD,
    OUTCOME_UNSUPPORTED,
    OUTCOME_DECLINED,
    OUTCOME_FAILED,
    OUTCOME_CLEARED,
    OUTCOME_ALREADY_ZERO,
    OUTCOME_COUNTERS_CLEARED,
)


def as_finite_float(value) -> Optional[float]:
    """`value` as a float when it is EXACTLY int or float AND finite.

    Delegates to ``src.trading.bot_container.as_finite_float``, imported
    inside the call.
    """
    from ...trading.bot_container import as_finite_float as admitted

    return admitted(value)


def tranche_size(record: dict) -> Optional[float]:
    """``record``'s ``SIZE_KEY`` plus the ``joined_units`` of the open orders joined to it, None where its own is unreadable."""
    from ...trading.stack_math import joined_units

    size = as_finite_float(record.get(SIZE_KEY, 0))
    return None if size is None else size + joined_units(record)


def pending_size_reading(tranches: list) -> tuple[float, int]:
    """The summed ``SIZE_KEY`` of each pending order ``order_records`` names across ``tranches``, and how many held no readable size."""
    from ...trading.stack_math import order_records

    total = 0.0
    unreadable = 0
    for order in (
        one
        for tranche in tranches
        if isinstance(tranche, dict)
        for one in order_records(tranche)
        if one.get(STATUS_KEY) == STATUS_PENDING
    ):
        size = as_finite_float(order.get(SIZE_KEY, 0))
        if size is None:
            unreadable += 1
        else:
            total += size
    return total, unreadable


def droppable_count(tranches: list) -> int:
    """How many of ``tranches`` ``holds_live_order`` does not read: the ones ``clear_stack_tranches`` discards."""
    from ...trading.stack_math import holds_live_order

    return sum(1 for row in tranches if not holds_live_order(row))


def compose_event_alignment_row(tranches: list) -> tuple:
    """``(text, style)`` for the alignment row: the open size against what
    the events that produced it acquired, red while the first exceeds the
    second.

    A tranche naming no event is counted in the suffix and never added to
    either figure, and the style is RATIO_NO_STYLE while the two agree. The
    ``held_cycle_profit`` units a buy's cycle profit added count as produced.
    """
    from ...trading.scrumming.sizing import CYCLE_PROFIT_UNITS_KEY, held_cycle_profit

    produced: dict = {}
    grown = 0.0
    open_size = 0.0
    unnamed = 0
    for record in list(tranches or []):
        if not isinstance(record, dict):
            unnamed += 1
            continue
        size = tranche_size(record)
        event_id = str(record.get(EVENT_ID_KEY, "") or "")
        event_units = as_finite_float(record.get(EVENT_UNITS_KEY))
        if size is None or not event_id or event_units is None:
            unnamed += 1
            continue
        open_size += size
        produced[event_id] = event_units
        grown += held_cycle_profit(record, CYCLE_PROFIT_UNITS_KEY)
    if not produced:
        text = ALIGNMENT_NO_EVENT_TEXT
        if unnamed:
            text += ALIGNMENT_UNNAMED_SUFFIX.format(unnamed=unnamed)
        return (text, RATIO_NO_STYLE)
    total_produced = sum(produced.values()) + grown
    text = ALIGNMENT_FORMAT.format(open_size=open_size, produced=total_produced)
    if unnamed:
        text += ALIGNMENT_UNNAMED_SUFFIX.format(unnamed=unnamed)
    if open_size - total_produced > 1e-9:
        text += ALIGNMENT_OVER_SUFFIX.format(over=open_size - total_produced)
        return (text, RATIO_STYLE_FORMAT.format(colour=RATIO_RED))
    return (text, RATIO_NO_STYLE)


def lifetime_counter(bot, field: str) -> Optional[int]:
    """One stored lifetime stack counter as a whole count, or None where
    ``as_whole_count`` refuses it.

    ``as_whole_count`` is the one admission both counters read, the same rule
    ``StackTranchesTabMixin`` reads in the Qt build: a stored flag, a text
    number, a not-a-number, an endless number and a whole number too large
    for a float each answer None, and every caller draws ``NO_VALUE``.
    """
    from ...trading.container.config import as_whole_count

    return as_whole_count(getattr(bot, field, 0))


def counter_text(counted: Optional[int]) -> str:
    """One lifetime counter as a count, or ``NO_VALUE`` where
    ``lifetime_counter`` refused it."""
    if counted is None:
        return NO_VALUE
    return COUNT_FORMAT.format(count=counted)


def counters_stand_on(created: Optional[int], discarded: Optional[int]) -> bool:
    """True where either lifetime counter is non-zero or was refused.

    Keeps the Clear Lifetime Counters button live on a counter
    ``lifetime_counter`` refused, so an unreadable count never costs the
    operator the control that would zero it.
    """
    if created is None or discarded is None:
        return True
    return bool(created + discarded)


def format_age(seconds: float) -> str:
    """`seconds` as the age string the dialog prints beside a tranche.

    ``AGE_SECONDS_MINUTE``, ``AGE_SECONDS_HOUR`` and ``AGE_SECONDS_DAY``
    bound the four bands ``format_age`` returns.
    """
    if seconds < AGE_SECONDS_MINUTE:
        return AGE_SECONDS_FORMAT.format(whole=int(seconds))
    if seconds < AGE_SECONDS_HOUR:
        return AGE_MINUTES_FORMAT.format(whole=int(seconds / AGE_SECONDS_MINUTE))
    if seconds < AGE_SECONDS_DAY:
        return AGE_HOURS_FORMAT.format(value=seconds / AGE_SECONDS_HOUR)
    return AGE_DAYS_FORMAT.format(value=seconds / AGE_SECONDS_DAY)


class BotConfig:
    """The bot config the tab reads its symbol from."""

    def __init__(self, symbol: str = ""):
        self.symbol = symbol


class BotSource:
    """The bot the tab reads its stack ledger and its counters from."""

    def __init__(
        self,
        tranches=None,
        created: Any = 0,
        discarded: Any = 0,
        reset_ts: Any = 0.0,
        symbol: str = "",
        clear_report=None,
        counters_report=None,
        clear_raises=None,
        counters_raises=None,
        with_config: bool = True,
        supports_clear: bool = True,
        supports_counters: bool = True,
    ):
        if with_config:
            self.config = BotConfig(symbol)
        setattr(self, TRANCHES_ATTRIBUTE, list(tranches or []))
        setattr(self, CREATED_ATTRIBUTE, created)
        setattr(self, DISCARDED_ATTRIBUTE, discarded)
        setattr(self, RESET_TS_ATTRIBUTE, reset_ts)
        self.clear_report = clear_report or {}
        self.counters_report = counters_report or {}
        self.clear_raises = clear_raises
        self.counters_raises = counters_raises
        self.cleared_with: list = []
        self.counters_cleared_with: list = []
        if supports_clear:
            self.clear_stack_tranches = self._discard_tranches
        if supports_counters:
            self.clear_stack_lifetime_counters = self._zero_counters

    def _discard_tranches(self, reason: str = ""):
        """Discard the pending stack tranches and report what went."""
        self.cleared_with.append(reason)
        if self.clear_raises is not None:
            raise self.clear_raises
        return self.clear_report

    def _zero_counters(self, reason: str = ""):
        """Zero the two lifetime counters and report what they held."""
        self.counters_cleared_with.append(reason)
        if self.counters_raises is not None:
            raise self.counters_raises
        return self.counters_report


class StateSaver:
    """The fleet save the clear paths run before they rebuild."""

    def __init__(self, saved: bool = True, why: str = ""):
        self.saved = saved
        self.why = why
        self.asked: list = []

    def save(self, what: str):
        """Persist the fleet and report ``(saved, reason)``."""
        self.asked.append(what)
        return (self.saved, self.why)


class TabHost:
    """The dialog's tab strip, as the refresh path uses it."""

    def __init__(
        self,
        installed: bool = True,
        index: int = 0,
        label: str = TAB_LABEL,
        current: int = 0,
        index_raises=None,
        rebuild_raises=None,
    ):
        self.installed = installed
        self.index = index
        self.label = label
        self.current = current
        self.index_raises = index_raises
        self.rebuild_raises = rebuild_raises
        self.removed: list = []
        self.inserted: list = []
        self.made_current: list = []
        self.deleted: list = []
        self.builds = 0

    def index_of(self) -> int:
        """Return ``index``, or raise whatever ``index_raises`` holds."""
        if self.index_raises is not None:
            raise self.index_raises
        return self.index

    def tab_text(self, index: int) -> str:
        """Return ``label``, whatever ``index`` names."""
        return self.label

    def current_index(self) -> int:
        """Return ``current``, the index of the tab at the front."""
        return self.current

    def rebuild(self):
        """Count a build in ``builds``, or raise whatever ``rebuild_raises`` holds."""
        if self.rebuild_raises is not None:
            raise self.rebuild_raises
        self.builds += 1
        return "page %d" % self.builds

    def remove_tab(self, index: int) -> None:
        """Record ``index`` in ``removed``."""
        self.removed.append(index)

    def insert_tab(self, index: int, page, label: str) -> None:
        """Record ``index``, ``page`` and ``label`` in ``inserted``."""
        self.inserted.append((index, page, label))

    def set_current_index(self, index: int) -> None:
        """Record ``index`` in ``made_current``."""
        self.made_current.append(index)

    def delete_page(self, page) -> None:
        """Record the dropped page in ``deleted``; ``refresh`` passes its index."""
        self.deleted.append(page)


class TabState:
    """Everything one build of the tab puts on the screen.

    ``StackTranchesTabModel.build`` replaces the whole ``TabState``,
    never a field of the one before it.
    """

    def __init__(self):
        self.calls: list = []
        self.boxes: list = []
        self.summary_rows: list = []
        self.summary_styles: list = []
        self.summary_tooltips: list = []
        self.table_numbers: list = []
        self.table_fire_on: list = []
        self.table_delete_on: list = []
        self.pending_count = 0
        self.filled_count = 0
        self.cancelled_count = 0
        self.pending_size_total = 0.0
        self.pending_size_unreadable = 0
        self.created_lifetime = 0
        self.discarded_lifetime = 0
        self.reset_ts = 0.0
        self.droppable = 0
        self.live_order_count = 0
        self.clear_button_text = CLEAR_BUTTON_PLAIN_TEXT
        self.clear_button_enabled = False
        self.counters_button_text = COUNTERS_BUTTON_PLAIN_TEXT
        self.counters_button_enabled = False
        self.table_rows: list = []
        self.table_tooltips: list = []
        self.table_colours: list = []
        self.detail_title = DETAIL_GROUP_TITLE_FORMAT.format(count=0)
        self.empty_shown = False
        self.detail_shown = False
        self.forms_configured = 0
        self.outcome: Optional[str] = None
        self.settled_lines: list = []
        self.refresh_status = ""


class StackTranchesTabModel:
    """The Stack Tranches tab, as values.

    ``build`` fills the rows the operator reads, and ``clear_tranches``
    and ``clear_lifetime_counters`` run the two button paths.
    """

    def __init__(self, bot=None, saver=None, host=None):
        self.bot = bot
        self.saver = saver
        self.host = host
        self.state = TabState()

    def _record(self, name: str) -> None:
        self.state.calls.append(name)

    def _box(self, icon: str, title: str, text: str) -> None:
        self.state.boxes.append({"icon": icon, "title": title, "text": text})

    def _tranches(self) -> list:
        return list(getattr(self.bot, TRANCHES_ATTRIBUTE, []) or [])

    def _symbol(self) -> str:
        return getattr(getattr(self.bot, "config", None), "symbol", "")

    def _droppable_of(self, tranches: list) -> tuple:
        droppable = droppable_count(tranches)
        return (droppable, len(tranches) - droppable)

    def build(self, now_ts: float):
        """Fill every row, button and line the tab shows.

        ``now_ts`` is the epoch second every pending age is measured
        against, and ``build`` reads no clock.
        """
        self.state = TabState()
        self._record(STEP_READ_BOT)
        tranches = self._tranches()
        self.state.created_lifetime = lifetime_counter(self.bot, CREATED_ATTRIBUTE)
        self.state.discarded_lifetime = lifetime_counter(self.bot, DISCARDED_ATTRIBUTE)
        if self.state.created_lifetime is None or self.state.discarded_lifetime is None:
            self._record(STEP_COUNTER_REFUSED)
        self.state.reset_ts = (
            as_finite_float(getattr(self.bot, RESET_TS_ATTRIBUTE, 0.0)) or 0.0
        )
        self.state.forms_configured = 1

        pending = [row for row in tranches if row.get(STATUS_KEY) == STATUS_PENDING]
        filled = [row for row in tranches if row.get(STATUS_KEY) == STATUS_FILLED]
        cancelled = [row for row in tranches if row.get(STATUS_KEY) == STATUS_CANCELLED]
        self.state.pending_count = len(pending)
        self.state.filled_count = len(filled)
        self.state.cancelled_count = len(cancelled)

        (
            self.state.pending_size_total,
            self.state.pending_size_unreadable,
        ) = pending_size_reading(tranches)

        self._record(STEP_SUMMARY)
        self._add_row(PENDING_ROW_LABEL, COUNT_FORMAT.format(count=len(pending)))
        self._add_row(FILLED_ROW_LABEL, COUNT_FORMAT.format(count=len(filled)))
        self._add_row(CANCELLED_ROW_LABEL, COUNT_FORMAT.format(count=len(cancelled)))
        for label, text, style, tooltip in stack_budget_rows(self.bot):
            self._add_row(label, text, style, tooltip)

        size_text = PENDING_SIZE_FORMAT.format(size_total=self.state.pending_size_total)
        if self.state.pending_size_unreadable:
            size_text += UNREADABLE_SUFFIX_FORMAT.format(
                unreadable=self.state.pending_size_unreadable
            )
        self._add_row(PENDING_SIZE_ROW_LABEL, size_text, PENDING_SIZE_STYLE)

        _alignment_text, _alignment_style = compose_event_alignment_row(tranches)
        self._add_row(ALIGNMENT_ROW_LABEL, _alignment_text, _alignment_style)

        ages = []
        for row in pending:
            opened = as_finite_float(row.get(OPENED_TS_KEY))
            if opened is not None and opened > 0:
                ages.append(now_ts - opened)
        if ages:
            oldest = format_age(max(ages))
        elif pending:
            oldest = NO_TIMESTAMP_TEXT
        else:
            oldest = NO_PENDING_TEXT
        self._add_row(OLDEST_AGE_ROW_LABEL, oldest)

        self._add_row(OPENED_ROW_LABEL, counter_text(self.state.created_lifetime))
        self._add_row(
            FILL_RATIO_ROW_LABEL,
            self._ratio_text(len(filled)),
            self._ratio_style(len(filled), len(pending)),
        )
        # A refused counter shows the row with NO_VALUE; a zero still hides it.
        if self.state.discarded_lifetime is None or self.state.discarded_lifetime:
            self._add_row(
                DISCARDED_ROW_LABEL,
                counter_text(self.state.discarded_lifetime),
            )
        shadow_text, shadow_lines = compose_shadow_rows(self.bot, now_ts)
        if shadow_text:
            self._add_row(SHADOW_ROW_LABEL, shadow_text)

        self._record(STEP_BUTTONS)
        self.state.droppable = droppable_count(tranches)
        self.state.clear_button_text = (
            CLEAR_BUTTON_COUNTED_FORMAT.format(droppable=self.state.droppable)
            if self.state.droppable
            else CLEAR_BUTTON_PLAIN_TEXT
        )
        self.state.clear_button_enabled = bool(self.state.droppable)
        counters_stand = counters_stand_on(
            self.state.created_lifetime, self.state.discarded_lifetime
        )
        self.state.counters_button_text = (
            COUNTERS_BUTTON_COUNTED_FORMAT.format(created=self.state.created_lifetime)
            if counters_stand and self.state.created_lifetime is not None
            else COUNTERS_BUTTON_PLAIN_TEXT
        )
        self.state.counters_button_enabled = counters_stand

        if not tranches and not shadow_lines:
            self._record(STEP_EMPTY)
            self.state.empty_shown = True
            return self

        self._record(STEP_DETAIL)
        self.state.detail_shown = True
        self.state.detail_title = DETAIL_GROUP_TITLE_FORMAT.format(
            count=len(tranches) + len(shadow_lines)
        )
        table = stack_table(self.bot, tranches, now_ts)
        self.state.table_rows = [list(row) for row in table.rows]
        self.state.table_tooltips = [list(row) for row in table.tooltips]
        self.state.table_colours = [list(row) for row in table.colours]
        self.state.table_numbers = list(table.numbers)
        self.state.table_fire_on = list(table.fire_on)
        self.state.table_delete_on = list(table.delete_on)
        return self

    def _add_row(
        self, label: str, value: str, style: str = RATIO_NO_STYLE, tooltip: str = ""
    ) -> None:
        self.state.summary_rows.append([label, value])
        self.state.summary_styles.append(style)
        self.state.summary_tooltips.append(tooltip)

    def _ratio_text(self, filled: int) -> str:
        if self.state.created_lifetime is None:
            return FILL_RATIO_UNREADABLE_TEXT
        if self.state.created_lifetime > 0:
            return FILL_RATIO_FORMAT.format(
                ratio=filled / self.state.created_lifetime,
                filled=filled,
                created=self.state.created_lifetime,
            )
        if self.state.reset_ts > 0:
            return FILL_RATIO_CLEARED_TEXT
        return FILL_RATIO_NEVER_OPENED_TEXT

    def _ratio_style(self, filled: int, pending: int) -> str:
        if self.state.created_lifetime is None:
            return RATIO_NO_STYLE
        if self.state.created_lifetime < RATIO_MIN_OPENED or pending <= 0:
            return RATIO_NO_STYLE
        opened = self.state.created_lifetime
        if filled < opened * RATIO_RED_BELOW:
            return RATIO_STYLE_FORMAT.format(colour=RATIO_RED)
        if filled < opened * RATIO_AMBER_BELOW:
            return RATIO_STYLE_FORMAT.format(colour=RATIO_AMBER)
        return RATIO_STYLE_FORMAT.format(colour=RATIO_GREEN)

    def refresh(self) -> str:
        """Rebuild the tab in place and report why it could not."""
        host = self.host
        if host is None or not host.installed:
            self.state.refresh_status = NO_TAB_INSTALLED
            return self.state.refresh_status
        try:
            index = host.index_of()
        except Exception as exc:
            self.state.refresh_status = TAB_NOT_LOCATED_FORMAT.format(
                error=type(exc).__name__
            )
            return self.state.refresh_status
        if index < 0:
            self.state.refresh_status = TAB_GONE
            return self.state.refresh_status
        label = host.tab_text(index)
        was_current = host.current_index() == index
        try:
            fresh = host.rebuild()
        except Exception as exc:
            self.state.refresh_status = REBUILD_RAISED_FORMAT.format(
                error=type(exc).__name__, detail=exc
            )
            return self.state.refresh_status
        host.remove_tab(index)
        host.insert_tab(index, fresh, label)
        if was_current:
            host.set_current_index(index)
        host.delete_page(index)
        self.state.refresh_status = REFRESHED
        return self.state.refresh_status

    def settle_after_clear(self, what: str) -> list:
        """Save, rebuild the tab, and report the two lines it produced."""
        self._record(STEP_SETTLED)
        saved, why = (
            self.saver.save(what) if self.saver is not None else (False, "no saver")
        )
        status = self.refresh()
        lines = []
        if status == REFRESHED:
            lines.append(REBUILT_LINE)
        else:
            lines.append(NOT_REBUILT_LINE_FORMAT.format(refresh=status))
        if saved:
            lines.append(SAVED_LINE)
        else:
            lines.append(NOT_SAVED_LINE_FORMAT.format(why=why))
        self.state.settled_lines = lines
        return lines

    def clear_tranches(self, answer: str = NO_ANSWER) -> str:
        """Run the Clear Stack Tranches path and report where it stopped."""
        tranches = self._tranches()
        droppable, live = self._droppable_of(tranches)
        self.state.droppable = droppable
        self.state.live_order_count = live
        if not droppable:
            self._record(STEP_NOTHING_TO_DISCARD)
            self._box(
                INFORMATION_ICON,
                CLEAR_TRANCHES_TITLE,
                NOTHING_TO_DISCARD_TEXT
                + (KEPT_LIVE_NOTE_FORMAT.format(live=live) if live else BLANK_LINE),
            )
            self.state.outcome = OUTCOME_NOTHING_TO_DISCARD
            return self.state.outcome
        discard = getattr(self.bot, CLEAR_TRANCHES_ATTRIBUTE, None)
        if not callable(discard):
            self._record(STEP_NO_CLEAR_SUPPORT)
            self._box(WARNING_ICON, CLEAR_TRANCHES_TITLE, NO_CLEAR_SUPPORT_TEXT)
            self.state.outcome = OUTCOME_UNSUPPORTED
            return self.state.outcome

        body = [
            CONFIRM_DISCARD_FORMAT.format(droppable=droppable, symbol=self._symbol()),
            BLANK_LINE,
            CONFIRM_NO_ORDER_TEXT,
            BLANK_LINE,
            CONFIRM_UNDONE_TEXT,
        ]
        if live:
            body += [BLANK_LINE, CONFIRM_LIVE_NOTE_FORMAT.format(live=live)]
        self._record(STEP_CONFIRM)
        self._box(QUESTION_ICON, CLEAR_TRANCHES_TITLE, BODY_JOIN.join(body))
        if answer != YES_ANSWER:
            self._record(STEP_DECLINED)
            self.state.outcome = OUTCOME_DECLINED
            return self.state.outcome

        try:
            report = discard(reason=CLEAR_REASON)
        except Exception as exc:
            self._record(STEP_CALL_FAILED)
            self._box(
                CRITICAL_ICON,
                CLEAR_TRANCHES_TITLE,
                CLEAR_FAILED_FORMAT.format(detail=exc),
            )
            self.state.outcome = OUTCOME_FAILED
            return self.state.outcome

        settled = self.settle_after_clear(CLEAR_TRANCHES_TITLE)
        kept = int(report.get(REPORT_KEPT_KEY, 0))
        self._record(STEP_CLEARED)
        self._box(
            INFORMATION_ICON,
            CLEAR_TRANCHES_TITLE,
            RESULT_JOIN.join(
                [
                    DISCARDED_RESULT_FORMAT.format(
                        count=int(report.get(REPORT_COUNT_KEY, 0)),
                        size=float(report.get(REPORT_SIZE_KEY, 0.0)),
                    ),
                    BODY_JOIN.join(settled),
                    KEPT_RESULT_FORMAT.format(kept=kept),
                ]
            ),
        )
        self.state.outcome = OUTCOME_CLEARED
        return self.state.outcome

    def clear_lifetime_counters(self, answer: str = NO_ANSWER) -> str:
        """Run the Clear Lifetime Counters path and report where it stopped."""
        opened = lifetime_counter(self.bot, CREATED_ATTRIBUTE)
        discarded = lifetime_counter(self.bot, DISCARDED_ATTRIBUTE)
        if opened is None or discarded is None:
            self._record(STEP_COUNTER_REFUSED)
        if not counters_stand_on(opened, discarded):
            self._record(STEP_COUNTERS_ZERO)
            self._box(
                INFORMATION_ICON, CLEAR_COUNTERS_TITLE, COUNTERS_ALREADY_ZERO_TEXT
            )
            self.state.outcome = OUTCOME_ALREADY_ZERO
            return self.state.outcome
        zero = getattr(self.bot, CLEAR_COUNTERS_ATTRIBUTE, None)
        if not callable(zero):
            self._record(STEP_NO_COUNTER_SUPPORT)
            self._box(WARNING_ICON, CLEAR_COUNTERS_TITLE, NO_COUNTER_SUPPORT_TEXT)
            self.state.outcome = OUTCOME_UNSUPPORTED
            return self.state.outcome

        open_now = len(self._tranches())
        body = [
            CONFIRM_COUNTERS_FORMAT.format(symbol=self._symbol()),
            BLANK_LINE,
            CONFIRM_OPENED_LINE_FORMAT.format(opened=counter_text(opened)),
            CONFIRM_DISCARDED_LINE_FORMAT.format(discarded=counter_text(discarded)),
            BLANK_LINE,
            CONFIRM_COUNTERS_NO_ORDER_TEXT,
            BLANK_LINE,
            CONFIRM_UNDONE_TEXT,
        ]
        if open_now:
            body += [
                BLANK_LINE,
                CONFIRM_STILL_HOLDS_FORMAT.format(open_now=open_now),
            ]
        self._record(STEP_CONFIRM)
        self._box(QUESTION_ICON, CLEAR_COUNTERS_TITLE, BODY_JOIN.join(body))
        if answer != YES_ANSWER:
            self._record(STEP_DECLINED)
            self.state.outcome = OUTCOME_DECLINED
            return self.state.outcome

        try:
            report = zero(reason=CLEAR_REASON)
        except Exception as exc:
            self._record(STEP_CALL_FAILED)
            self._box(
                CRITICAL_ICON,
                CLEAR_COUNTERS_TITLE,
                CLEAR_FAILED_FORMAT.format(detail=exc),
            )
            self.state.outcome = OUTCOME_FAILED
            return self.state.outcome

        settled = self.settle_after_clear(CLEAR_COUNTERS_TITLE)
        before = report.get(REPORT_BEFORE_KEY, {}) or {}
        self._record(STEP_COUNTERS_CLEARED)
        self._box(
            INFORMATION_ICON,
            CLEAR_COUNTERS_TITLE,
            RESULT_JOIN.join(
                [
                    COUNTERS_RESULT_FORMAT.format(
                        cleared=int(report.get(REPORT_CLEARED_KEY, 0)),
                        opened=int(before.get(REPORT_CREATED_KEY, 0)),
                        discarded=int(before.get(REPORT_DISCARDED_KEY, 0)),
                    ),
                    COUNTERS_BOTH_ZERO_TEXT,
                    BODY_JOIN.join(settled),
                    COUNTERS_KEPT_FORMAT.format(open_now=len(self._tranches())),
                ]
            ),
        )
        self.state.outcome = OUTCOME_COUNTERS_CLEARED
        return self.state.outcome


PANE_MODEL: Optional[StackTranchesTabModel] = None


def pane_model() -> StackTranchesTabModel:
    """The tab state the bridge keeps, built on the first request."""
    global PANE_MODEL
    if PANE_MODEL is None:
        PANE_MODEL = StackTranchesTabModel()
    return PANE_MODEL


def compose_shadow_rows(bot: Any, now_ts: float) -> tuple:
    """The ``SHADOW_ROW_LABEL`` text and ``shadow_row_cells`` of ``bot``; ``""`` and no rows answer a bot with no Shadow Tranche."""
    from ...trading.bot_container import as_finite_float as admitted

    rows = list(getattr(bot, SHADOW_ATTRIBUTE, None) or [])
    if not rows:
        return "", []
    total = sum(admitted(row.get("units", 0)) or 0.0 for row in rows)
    return (
        SHADOW_SUMMARY_FORMAT.format(count=len(rows), units=total),
        shadow_row_cells(bot, now_ts),
    )


def row_button_bag(tooltip: str, off_tooltip: str) -> dict:
    """One Stack row button's ``tooltip``, ``off_tooltip``, the Fold Fire's ``fire_button_style`` and its inset."""
    from .fold_tranches_tab_surface import (
        TRANCHE_FIRE_BTN_INSET_PX,
        fire_button_style,
    )

    return {
        "tooltip": tooltip,
        "kept_tooltip": off_tooltip,
        "style_sheet": fire_button_style(),
        "inset_px": TRANCHE_FIRE_BTN_INSET_PX,
    }


def payload_labels() -> dict:
    """The summary row labels, keyed by the row they name."""
    from .fold_tranches_tab_surface import (
        FOLD_BUDGET_ROW,
        STACK_BUDGET_ROW,
        TOTAL_BUDGET_ROW,
    )

    return {
        "shadow": SHADOW_ROW_LABEL,
        "pending": PENDING_ROW_LABEL,
        "filled": FILLED_ROW_LABEL,
        "cancelled": CANCELLED_ROW_LABEL,
        "pending_size": PENDING_SIZE_ROW_LABEL,
        "alignment": ALIGNMENT_ROW_LABEL,
        "oldest_age": OLDEST_AGE_ROW_LABEL,
        "opened": OPENED_ROW_LABEL,
        "fill_ratio": FILL_RATIO_ROW_LABEL,
        "discarded": DISCARDED_ROW_LABEL,
        "fold_budget": FOLD_BUDGET_ROW,
        "stack_budget": STACK_BUDGET_ROW,
        "total_budget": TOTAL_BUDGET_ROW,
        "extractor_credits": EXTRACTOR_CREDITS_ROW_LABEL,
    }


def payload_texts() -> dict:
    """The fixed strings ``build_view_model`` carries under ``texts``."""
    return {
        "no_value": NO_VALUE,
        "no_timestamp": NO_TIMESTAMP_TEXT,
        "no_pending": NO_PENDING_TEXT,
        "ratio_cleared": FILL_RATIO_CLEARED_TEXT,
        "ratio_never_opened": FILL_RATIO_NEVER_OPENED_TEXT,
        "clear_button_plain": CLEAR_BUTTON_PLAIN_TEXT,
        "counters_button_plain": COUNTERS_BUTTON_PLAIN_TEXT,
        "nothing_to_discard": NOTHING_TO_DISCARD_TEXT,
        "no_clear_support": NO_CLEAR_SUPPORT_TEXT,
        "no_counter_support": NO_COUNTER_SUPPORT_TEXT,
        "counters_already_zero": COUNTERS_ALREADY_ZERO_TEXT,
        "confirm_no_order": CONFIRM_NO_ORDER_TEXT,
        "confirm_undone": CONFIRM_UNDONE_TEXT,
        "confirm_counters_no_order": CONFIRM_COUNTERS_NO_ORDER_TEXT,
        "counters_both_zero": COUNTERS_BOTH_ZERO_TEXT,
        "rebuilt": REBUILT_LINE,
        "saved": SAVED_LINE,
        "refreshed": REFRESHED,
        "no_tab_installed": NO_TAB_INSTALLED,
        "tab_gone": TAB_GONE,
        "blank_line": BLANK_LINE,
        "body_join": BODY_JOIN,
        "result_join": RESULT_JOIN,
        "mode_visible": MODE_VISIBLE,
        "mode_invisible": MODE_INVISIBLE,
        "status_unknown": STATUS_UNKNOWN,
        "clear_reason": CLEAR_REASON,
    }


def payload_titles() -> dict:
    """The two message box titles."""
    return {
        "clear_tranches": CLEAR_TRANCHES_TITLE,
        "clear_counters": CLEAR_COUNTERS_TITLE,
    }


def payload_formats() -> dict:
    """Every format string the tab fills in."""
    return {
        "count": COUNT_FORMAT,
        "pending_size": PENDING_SIZE_FORMAT,
        "unreadable_suffix": UNREADABLE_SUFFIX_FORMAT,
        "fill_ratio": FILL_RATIO_FORMAT,
        "ratio_style": RATIO_STYLE_FORMAT,
        "clear_button_counted": CLEAR_BUTTON_COUNTED_FORMAT,
        "counters_button_counted": COUNTERS_BUTTON_COUNTED_FORMAT,
        "detail_group_title": DETAIL_GROUP_TITLE_FORMAT,
        "index": CELL_INDEX_FORMAT,
        "price": CELL_PRICE_FORMAT,
        "size": CELL_SIZE_FORMAT,
        "fill": FILL_FORMAT,
        "age_seconds": AGE_SECONDS_FORMAT,
        "age_minutes": AGE_MINUTES_FORMAT,
        "age_hours": AGE_HOURS_FORMAT,
        "age_days": AGE_DAYS_FORMAT,
        "tab_not_located": TAB_NOT_LOCATED_FORMAT,
        "rebuild_raised": REBUILD_RAISED_FORMAT,
        "not_rebuilt_line": NOT_REBUILT_LINE_FORMAT,
        "not_saved_line": NOT_SAVED_LINE_FORMAT,
        "kept_live_note": KEPT_LIVE_NOTE_FORMAT,
        "confirm_discard": CONFIRM_DISCARD_FORMAT,
        "confirm_live_note": CONFIRM_LIVE_NOTE_FORMAT,
        "clear_failed": CLEAR_FAILED_FORMAT,
        "discarded_result": DISCARDED_RESULT_FORMAT,
        "kept_result": KEPT_RESULT_FORMAT,
        "confirm_counters": CONFIRM_COUNTERS_FORMAT,
        "confirm_opened_line": CONFIRM_OPENED_LINE_FORMAT,
        "confirm_discarded_line": CONFIRM_DISCARDED_LINE_FORMAT,
        "confirm_still_holds": CONFIRM_STILL_HOLDS_FORMAT,
        "counters_result": COUNTERS_RESULT_FORMAT,
        "counters_kept": COUNTERS_KEPT_FORMAT,
    }


def payload_styles() -> dict:
    """Every style sheet the tab applies."""
    return {
        "pending_size": PENDING_SIZE_STYLE,
        "ratio_none": RATIO_NO_STYLE,
        "danger_button": DANGER_BUTTON_STYLE,
        "empty": EMPTY_STYLE,
    }


def payload_colours() -> dict:
    """The three fill-ratio colours."""
    return {
        "ratio_red": RATIO_RED,
        "ratio_amber": RATIO_AMBER,
        "ratio_green": RATIO_GREEN,
    }


def payload_thresholds() -> dict:
    """The numbers the ratio colour and the age wording turn on."""
    return {
        "ratio_min_opened": RATIO_MIN_OPENED,
        "ratio_red_below": RATIO_RED_BELOW,
        "ratio_amber_below": RATIO_AMBER_BELOW,
        "age_minute_s": AGE_SECONDS_MINUTE,
        "age_hour_s": AGE_SECONDS_HOUR,
        "age_day_s": AGE_SECONDS_DAY,
    }


def payload_keys() -> dict:
    """The stored keys the tab and the clear reports read."""
    return {
        "size": SIZE_KEY,
        "index": INDEX_KEY,
        "price": PRICE_KEY,
        "fill_price": FILL_PRICE_KEY,
        "opened_ts": OPENED_TS_KEY,
        "status": STATUS_KEY,
        "visible": VISIBLE_KEY,
        "order_id": ORDER_ID_KEY,
        "report_count": REPORT_COUNT_KEY,
        "report_size": REPORT_SIZE_KEY,
        "report_kept": REPORT_KEPT_KEY,
        "report_cleared": REPORT_CLEARED_KEY,
        "report_before": REPORT_BEFORE_KEY,
        "report_created": REPORT_CREATED_KEY,
        "report_discarded": REPORT_DISCARDED_KEY,
    }


def payload_statuses() -> dict:
    """The three tranche statuses the tab groups by."""
    return {
        "pending": STATUS_PENDING,
        "filled": STATUS_FILLED,
        "cancelled": STATUS_CANCELLED,
    }


def payload_attributes() -> dict:
    """The bot attributes the tab reads."""
    return {
        "tranches": TRANCHES_ATTRIBUTE,
        "created": CREATED_ATTRIBUTE,
        "discarded": DISCARDED_ATTRIBUTE,
        "reset_ts": RESET_TS_ATTRIBUTE,
        "clear_tranches": CLEAR_TRANCHES_ATTRIBUTE,
        "clear_counters": CLEAR_COUNTERS_ATTRIBUTE,
    }


def payload_icons() -> dict:
    """The four message box icons."""
    return {
        "information": INFORMATION_ICON,
        "warning": WARNING_ICON,
        "critical": CRITICAL_ICON,
        "question": QUESTION_ICON,
    }


def payload_answers() -> dict:
    """The confirm answers and the default."""
    return {
        "yes": YES_ANSWER,
        "no": NO_ANSWER,
        "default": CONFIRM_DEFAULT_ANSWER,
    }


def build_view_model(model: StackTranchesTabModel) -> dict:
    """Every value the renderer needs to paint the tab, as plain data."""
    return {
        "method": METHOD,
        "accessible_name": ACCESSIBLE_NAME,
        "tab_label": TAB_LABEL,
        "actions": ACTIONS,
        "bus_topics": list(BUS_TOPICS),
        "timers": TIMERS,
        "timer_delays_ms": list(TIMER_DELAYS_MS),
        "threads": list(THREADS),
        "signals": list(SIGNALS),
        "bus_emits": list(BUS_EMITS),
        "call_names": list(CALL_NAMES),
        "outcomes": list(OUTCOMES),
        "calls": list(model.state.calls),
        "boxes": list(model.state.boxes),
        "outcome": model.state.outcome,
        "settled_lines": list(model.state.settled_lines),
        "refresh_status": model.state.refresh_status,
        "container": {
            "spacing_px": CONTENT_SPACING_PX,
            "margins_set": CONTENT_MARGINS_SET,
        },
        "summary_group": {
            "title": SUMMARY_GROUP_TITLE,
            "configured_by_host": SUMMARY_FORM_CONFIGURED_BY_HOST,
            "forms_configured": model.state.forms_configured,
        },
        "summary_rows": [list(row) for row in model.state.summary_rows],
        "summary_styles": list(model.state.summary_styles),
        "summary_tooltips": list(model.state.summary_tooltips),
        "counts": {
            "pending": model.state.pending_count,
            "filled": model.state.filled_count,
            "cancelled": model.state.cancelled_count,
            "created_lifetime": model.state.created_lifetime,
            "discarded_lifetime": model.state.discarded_lifetime,
            "droppable": model.state.droppable,
            "live_orders": model.state.live_order_count,
            "pending_size_unreadable": model.state.pending_size_unreadable,
        },
        "pending_size_total": model.state.pending_size_total,
        "reset_ts": model.state.reset_ts,
        "clear_button": {
            "text": model.state.clear_button_text,
            "enabled": model.state.clear_button_enabled,
            "tooltip": CLEAR_BUTTON_TOOLTIP,
            "style_sheet": DANGER_BUTTON_STYLE,
        },
        "counters_button": {
            "text": model.state.counters_button_text,
            "enabled": model.state.counters_button_enabled,
            "tooltip": COUNTERS_BUTTON_TOOLTIP,
            "style_sheet": DANGER_BUTTON_STYLE,
        },
        "empty_label": {
            "shown": model.state.empty_shown,
            "text": EMPTY_TEXT,
            "style_sheet": EMPTY_STYLE,
            "word_wrap": EMPTY_WORD_WRAP,
        },
        "table": {
            "shown": model.state.detail_shown,
            "title": model.state.detail_title,
            "columns": list(STACK_COLUMNS),
            "column_count": len(STACK_COLUMNS),
            "column_tooltips": list(STACK_COLUMN_TOOLTIPS),
            "rows": [list(row) for row in model.state.table_rows],
            "cell_tooltips": [list(row) for row in model.state.table_tooltips],
            "row_colors": [list(row) for row in model.state.table_colours],
            "row_backgrounds": [FOLD_TRANCHE_BG_HEX for _row in model.state.table_rows],
            "row_borders": [
                row_border_hex(FOLD_TRANCHE_BG_HEX) for _row in model.state.table_rows
            ],
            "row_height_px": TRANCHE_ROW_HEIGHT_PX,
            "row_count": len(model.state.table_rows),
            "fire_column": STACK_FIRE_COLUMN_INDEX,
            "delete_column": STACK_DELETE_COLUMN_INDEX,
            "numbers": list(model.state.table_numbers),
            "fire_enabled": list(model.state.table_fire_on),
            "delete_enabled": list(model.state.table_delete_on),
            "fire_button": row_button_bag(STACK_FIRE_TOOLTIP, STACK_FIRE_OFF_TOOLTIP),
            "delete_button": row_button_bag(
                STACK_DELETE_TOOLTIP, STACK_DELETE_KEPT_TOOLTIP
            ),
        },
        "border_px": TRANCHE_ROW_BORDER_PX,
        "no_cell_color": NO_CELL_COLOR,
        "labels": payload_labels(),
        "texts": payload_texts(),
        "titles": payload_titles(),
        "formats": payload_formats(),
        "styles": payload_styles(),
        "colours": payload_colours(),
        "thresholds": payload_thresholds(),
        "keys": payload_keys(),
        "statuses": payload_statuses(),
        "attributes": payload_attributes(),
        "icons": payload_icons(),
        "answers": payload_answers(),
    }


def view_model(params: dict) -> dict:
    """Answer the bridge with the tab's state.

    ``reset`` starts a fresh ``PANE_MODEL``, ``bot`` seeds the readings
    and builds against ``now_ts``, and ``clear`` and ``clear_counters``
    run the two button paths with ``answer``.
    """
    params = params or {}
    global PANE_MODEL
    if params.get("reset"):
        PANE_MODEL = StackTranchesTabModel()
    model = pane_model()
    described = params.get("bot")
    if described is not None:
        model.bot = BotSource(
            tranches=described.get("tranches"),
            created=described.get("created", 0),
            discarded=described.get("discarded", 0),
            reset_ts=described.get("reset_ts", 0.0),
            symbol=described.get("symbol", ""),
            clear_report=described.get("clear_report"),
            counters_report=described.get("counters_report"),
        )
        model.saver = StateSaver(
            saved=bool(described.get("saved", True)),
            why=str(described.get("save_why", "")),
        )
        model.host = TabHost()
        model.build(float(params.get("now_ts", 0.0)))
    if params.get("clear"):
        model.clear_tranches(str(params.get("answer", NO_ANSWER)))
    if params.get("clear_counters"):
        model.clear_lifetime_counters(str(params.get("answer", NO_ANSWER)))
    return build_view_model(model)
