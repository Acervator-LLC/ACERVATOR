"""header_strip_surface.py -- the header stat strip view model served to a frontend."""

from __future__ import annotations

from typing import Any, Optional

from ...core.privacy_mask_registry import (
    ABSENT_TEXT as _ABSENT_TEXT,
    get_privacy_mask_registry,
    mask_or,
)
from ...trading.container.config import (
    CASH_CURRENCIES,
    UNREADABLE_TOTALS_KEY,
    as_finite_float,
    as_whole_count,
)
from ...trading.target_bands import (
    TERRITORY_AT_TARGET,
    TERRITORY_FOLD,
    TERRITORY_SCRUM,
    ammo_target,
    fleet_ammo,
)

from .. import design_system as ds
from ..color_alpha import css_colours
from . import (
    asset_class_surface,
    class_filter_surface,
    main_window_surface,
    privacy_dot_surface,
)
from .bot_status_table_surface import ammo_reading

METHOD = "header.strip"

EMPTY_TEXT = _ABSENT_TEXT
MONEY_PREFIX = "$"
MONEY_FORMAT = ",.2f"
COUNT_FORMAT = "str"

#: ``CASH_CURRENCIES`` as the SPENDABLE caption's hover text names them.
CASH_CURRENCY_NAMES = " and ".join(CASH_CURRENCIES)

#: How one ``KPI_COLUMNS`` cell is rendered, named per column so no cell is
#: drawn from its position in the declaration.
RENDER_SPENDABLE = "spendable"
RENDER_MONEY = "money"
RENDER_COUNT = "count"
RENDER_AMMO = "ammo"
RENDER_PNL = "pnl"

#: What the central layout leaves either side of the top row.
CENTRAL_SIDE_MARGIN_PX = 6

#: The gap the top row leaves between two of its slots.
TOP_ROW_SPACING_PX = 4

CENTRAL_LAYOUT = {
    "margins_px": [CENTRAL_SIDE_MARGIN_PX, 4, CENTRAL_SIDE_MARGIN_PX, 4],
    "spacing_px": 4,
    "child_stretch": [0],
}

#: The slot the money strip takes, first in the row.
SPENDABLE_SLOT = "spendable"

#: The slot the asset class square takes, last in the row.
CLASS_GROUP_SLOT = "mode_button"

#: The share the class group's slot takes of the spare width: none, so it
#: shrinks to the square and the square sits against the row's right edge.
CLASS_GROUP_STRETCH = 0

#: The share one counter card takes of the spare width.
COUNTER_STRETCH = 1

#: The window's own tuple, so a tab renamed there renames here too.
ISOLATED_TABS = main_window_surface.ISOLATED_TABS

SPENDABLE_STYLE = (
    "SpendableProfitsWidget { "
    "  background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
    "    stop:0 rgba(0,40,30,200), stop:1 rgba(0,60,45,200)); "
    "  border: 1px solid rgba(0,255,180,80); border-radius: 4px; }"
)

#: What the theme's ``QFrame[frameShape="6"]`` rule insets on each side of a
#: StyledPanel: 12 px of padding and a 1 px border. The strip and every counter
#: card wear that frame, so their text room is this much narrower than the
#: widget, and neither pad below can be read off the margins alone.
PANEL_FRAME_INSET_PX = 13

#: The border of that same rule, which a panel's padding sits inside and which
#: ``PANEL_FRAME_INSET_PX`` counts with the padding.
PANEL_FRAME_BORDER_PX = 1

#: The padding of that same rule, which a panel holding its own sheet declares
#: again for itself.
PANEL_FRAME_PAD_PX = PANEL_FRAME_INSET_PX - PANEL_FRAME_BORDER_PX

#: What the strip leaves either side of its own columns.
SPENDABLE_SIDE_MARGIN_PX = 6

#: What the strip's own frame and margins take off the room its text has.
SPENDABLE_TEXT_PAD = 2 * (SPENDABLE_SIDE_MARGIN_PX + PANEL_FRAME_INSET_PX)

#: The gap the strip leaves either side of a rule between two columns.
#: ``spendable_natural_w`` counts two per rule.
SPENDABLE_COLUMN_GAP_PX = 3

#: The width one rule between two columns draws at. Declared, not measured:
#: the glyph reads 52 px wide in a fallback font and ``spendable_natural_w``
#: counted none of it, so every column drew narrower than its own amount.
SPENDABLE_RULE_W_PX = 12

#: One share of the row each, so every column sits at one pitch.
SPENDABLE_COLUMN_STRETCH = 1

SPENDABLE_LAYOUT = {
    "margins_px": [SPENDABLE_SIDE_MARGIN_PX, 4, SPENDABLE_SIDE_MARGIN_PX, 4],
    "spacing_px": 0,
    "column_spacing_px": SPENDABLE_COLUMN_GAP_PX,
    "column_margins_px": [0, 0, 0, 0],
    "column_spacing": 2,
    "column_stretch": SPENDABLE_COLUMN_STRETCH,
    "rule_w_px": SPENDABLE_RULE_W_PX,
    "frame_shape": "StyledPanel",
    "separator_align": "vcenter",
    "label_align": "hcenter|bottom",
    "value_align": "hcenter|top",
    "dot_align": "hcenter",
}


#: One caption font for every panel in the strip, and one amount font under it.
LABEL_FONT_PX = 10
LABEL_FONT = f"font-size: {LABEL_FONT_PX}px; font-weight: 600;"

#: The smallest a caption shrinks to. A counter card is narrower than its own
#: longest caption at the narrowest window, and a caption that shrinks keeps
#: every letter where one that elides loses the end of the word.
LABEL_FONT_MIN_PX = 8

#: The size every money amount draws at where its column has the room.
VALUE_FONT_PX = 14

#: The smallest a money amount shrinks to, which is the caption's declared
#: size, so an amount never draws smaller than the caption above it.
VALUE_FONT_MIN_PX = LABEL_FONT_PX

VALUE_FONT = f"font-size: {VALUE_FONT_PX}px; font-weight: bold;"

#: The widest amount any money cell of the row draws: six figures to the cent,
#: carrying the sign ``PNL_FORMAT`` writes. Twelve characters.
WIDEST_AMOUNT = "$-999,999.99"

#: The room ``WIDEST_AMOUNT`` needs at ``VALUE_FONT_MIN_PX``, which is the
#: smallest type a money cell draws at. Measured in the application font: 64 px
#: at 10 px and 86 px at 14 px. Every money cell of the row — a strip column and
#: a counter card alike — floors at this room, so the cell that must shrink
#: still holds every digit.
MONEY_CELL_MIN_W = 64


def money_cell_w(size_px: Any) -> int:
    """The room ``WIDEST_AMOUNT`` needs at ``size_px``.

    A font's advance scales with its pixel size, so one measured reading at
    ``VALUE_FONT_MIN_PX`` answers every size the cell draws at.
    """
    return round(MONEY_CELL_MIN_W * int(size_px) / VALUE_FONT_MIN_PX)


#: The room one money cell needs for ``WIDEST_AMOUNT`` at its declared size.
KPI_COLUMN_W = money_cell_w(VALUE_FONT_PX)


def value_font(size_px: Any) -> str:
    """The amount font declaration at ``size_px``."""
    return f"font-size: {int(size_px)}px; font-weight: bold;"


def fitted_value_px(advance_at: Any, room_px: Any) -> int:
    """The largest size from ``VALUE_FONT_PX`` down to ``VALUE_FONT_MIN_PX``
    whose ``advance_at`` reading fits ``room_px``.

    Answers ``VALUE_FONT_MIN_PX`` where no size fits, and the caller elides.
    """
    room = int(room_px or 0)
    for size_px in range(VALUE_FONT_PX, VALUE_FONT_MIN_PX - 1, -1):
        if int(advance_at(size_px)) <= room:
            return size_px
    return VALUE_FONT_MIN_PX


KPI_LABEL_STYLE = f"color: {ds.CARD_METRIC_LABEL}; {LABEL_FONT}"
SPENDABLE_LABEL_STYLE = f"color: {ds.PRIMARY}; {LABEL_FONT}"
VALUE_STYLE_DEFAULT = f"color: {ds.TEXT_NEUTRAL}; {VALUE_FONT}"
VALUE_STYLE_HIGHLIGHT = f"color: {ds.SUCCESS}; {VALUE_FONT}"
VALUE_STYLE_NEGATIVE = f"color: {ds.ERROR}; {VALUE_FONT}"
VALUE_STYLE_MUTED = f"color: {ds.CARD_METRIC_LABEL}; {VALUE_FONT}"
SEPARATOR_STYLE = f"color: {ds.MAIN_SEPARATOR}; font-size: 24px; margin: 0 2px;"

SEPARATOR = {"text": "|", "style_sheet": SEPARATOR_STYLE}

SPENDABLE_TOOLTIP = (
    f"Cash each exchange reports in {CASH_CURRENCY_NAMES}, available and held, "
    "added across exchanges."
)
SPENDABLE_UNKNOWN_TOOLTIP = (
    "This amount is not in the data the strip was given for this refresh."
)
UNREADABLE_TOOLTIP = (
    "This amount did not arrive as a number, so nothing is shown for it."
)

#: The payload field ``profits_payload`` fills with each exchange's cash.
SPENDABLE_BY_EXCHANGE = "spendable_by_exchange"

#: What ``exchange_cash_lines`` writes for an exchange whose balance is not read yet.
SPENDABLE_UNREAD_TEXT = "no balance read yet"

AMMO_LABEL = "AMMO"
AMMO_TOOLTIP = (
    "Every bot's Target Delta summed, in whole dollars. Green when more bots sit "
    "above target, red when more sit below."
)
AMMO_UNKNOWN_TOOLTIP = (
    "This fleet reports no Target Delta total, so nothing is shown for it."
)

#: The Ammo total's own format: whole dollars, with a thousands mark.
AMMO_FORMAT = ",.0f"

#: The P/L card's format: the venue's unrealised figure, signed, to the cent.
PNL_FORMAT = "+,.2f"

PNL_TOOLTIP = (
    "Unrealised profit and loss across every bot's open position, as the "
    "exchange reports it."
)

ACCUMULATED_LABEL = "ACCUMULATED"
ACCUMULATED_TOOLTIP = (
    "Every bot's live Target Balance less the anchor it was set from, added "
    "together."
)

KPI_COLUMNS = (
    {
        "key": "spendable",
        "label": "SPENDABLE",
        "label_style": SPENDABLE_LABEL_STYLE,
        "label_tooltip": SPENDABLE_TOOLTIP,
        "field_id": "kpi.spendable",
        "initial_text": EMPTY_TEXT,
        "initial_style": VALUE_STYLE_MUTED,
        "source_key": "spendable",
        "render": RENDER_SPENDABLE,
    },
    {
        "key": "pnl",
        "label": "P/L",
        "label_style": KPI_LABEL_STYLE,
        "label_tooltip": PNL_TOOLTIP,
        "field_id": "kpi.pnl",
        "initial_text": EMPTY_TEXT,
        "initial_style": VALUE_STYLE_DEFAULT,
        "source_key": "unrealised",
        "render": RENDER_PNL,
    },
    {
        "key": "locked",
        "label": "LOCKED",
        "label_style": KPI_LABEL_STYLE,
        "label_tooltip": "",
        "field_id": "kpi.locked",
        "initial_text": EMPTY_TEXT,
        "initial_style": VALUE_STYLE_DEFAULT,
        "source_key": "locked",
        "render": RENDER_MONEY,
    },
    {
        "key": "mature",
        "label": "MATURE",
        "label_style": KPI_LABEL_STYLE,
        "label_tooltip": "",
        "field_id": "kpi.mature",
        "initial_text": EMPTY_TEXT,
        "initial_style": VALUE_STYLE_DEFAULT,
        "source_key": "mature",
        "render": RENDER_MONEY,
    },
    {
        "key": "exchanges",
        "label": "EXCH",
        "label_style": KPI_LABEL_STYLE,
        "label_tooltip": "",
        "field_id": "kpi.exch",
        "initial_text": EMPTY_TEXT,
        "initial_style": VALUE_STYLE_DEFAULT,
        "source_key": "exchange_count",
        "render": RENDER_COUNT,
    },
    {
        "key": "total_ammo",
        "label": AMMO_LABEL,
        "label_style": KPI_LABEL_STYLE,
        "label_tooltip": AMMO_TOOLTIP,
        "field_id": "kpi.ammo",
        "initial_text": EMPTY_TEXT,
        "initial_style": VALUE_STYLE_MUTED,
        "source_key": "total_ammo",
        "render": RENDER_AMMO,
    },
)

#: What the Qt card leaves either side of its caption and its amount, inside the
#: ``PANEL_FRAME_INSET_PX`` its own frame already holds them off the border by.
#: Zero: the frame's inset is the card's margin, and a second one either side
#: costs the amount the digits ``MONEY_CELL_MIN_W`` reserves room for.
CARD_SIDE_MARGIN_PX = 0

#: What the page's card leaves either side of the same text. The page writes
#: ``CARD_LAYOUT`` as the card's own padding, which replaces
#: ``PANEL_FRAME_INSET_PX`` rather than sitting inside it, and the page's slot
#: width follows that padding where no Qt slot width follows its margin. Held at
#: the figure the row already drew, so no slot on either host moves.
CARD_PAGE_SIDE_MARGIN_PX = 4

#: What the Qt card's own frame insets either side of its amount, in place of
#: the ``PANEL_FRAME_PAD_PX`` the theme paints on every StyledPanel. Zero: a
#: card draws ``COUNTER_MIN_W`` wide at its floor, ``KPI_COLUMN_W`` of that is
#: what ``WIDEST_AMOUNT`` needs at ``VALUE_FONT_PX``, and the floor is already
#: narrower than that figure. So the whole room inside the border is the
#: amount's, and the theme's 12 px either side is room the amount needs.
CARD_FRAME_SIDE_PX = 0

#: The Qt card's own frame, over the theme's ``QFrame[frameShape="6"]`` rule.
#: A sheet on the card itself wins for the card alone, so the strip and every
#: other StyledPanel keep the theme's padding and no slot's width moves.
CARD_STYLE = f"StatCard {{ padding: {PANEL_FRAME_PAD_PX}px {CARD_FRAME_SIDE_PX}px; }}"

#: How far every privacy dot in the row centres above its panel's inner bottom edge.
DOT_CENTRE_FROM_BOTTOM_PX = 8

#: What a lines panel leaves either side of each line, inside its border.
LINE_SIDE_MARGIN_PX = 4

#: The gap one line leaves between its caption and its figure.
LINE_GAP_PX = 3

#: The gap between a caption and the figure stacked under it, where one row cannot hold both.
LINE_STACK_GAP_PX = 2

#: A lines panel's own frame: the theme's border, and no padding over its rows.
LINES_STYLE = "StatLinesCard { padding: 0px; }"

#: What a card's own frame and margins take off the room its text has.
COUNTER_TEXT_PAD = 2 * (
    CARD_SIDE_MARGIN_PX + CARD_FRAME_SIDE_PX + PANEL_FRAME_BORDER_PX
)

#: The width one counter card asks for, held at the width the row draws it at.
#: ``CARD_SIDE_MARGIN_PX`` released 8 px either side and the amount took it, so
#: the card asks for the same width and gives its amount more of it. The React
#: card reads this for its own sizeHint, so moving it moves the drawn slot.
COUNTER_NATURAL_W = 144

#: The room one counter card gives its own amount at ``VALUE_FONT_PX``: its own
#: width less what its frame and margins take.
COUNTER_TEXT_W = COUNTER_NATURAL_W - COUNTER_TEXT_PAD

#: The narrowest one counter card draws at, held at the width the row draws it
#: at: raising this floor moves every counter slot. ``MONEY_CELL_MIN_W`` plus
#: ``COUNTER_TEXT_PAD`` reads 22 px narrower, so a card at this floor holds
#: ``WIDEST_AMOUNT`` whole, and ``CARD_FRAME_SIDE_PX`` is what gives it that
#: room rather than a wider floor.
COUNTER_MIN_W = 88

CARD_LAYOUT = {
    "margins_px": [
        CARD_PAGE_SIDE_MARGIN_PX,
        4,
        CARD_PAGE_SIDE_MARGIN_PX,
        4,
    ],
    "spacing_px": 2,
    "frame_shape": "StyledPanel",
    "label_align": "hcenter|bottom",
    "value_align": "hcenter|top",
    "dot_align": "hcenter",
}
CARD_LABEL_ROW = {
    "margins_px": [0, 0, 0, 0],
    "spacing_px": 4,
    "order": ["stretch", "label", "stretch"],
}
CARD_LABEL_STYLE = f"color: {ds.MAIN_CAPTION}; {LABEL_FONT}"
CARD_VALUE_STYLE = f"color: {ds.PRIMARY}; {VALUE_FONT}"
CARD_LABEL_PROPERTY = "muted"
CARD_VALUE_PROPERTY = "heading"

SCRUMMED_TOOLTIP = (
    "Dollars every bot has sold this year, read from the exchange's own trade "
    "history. It survives a restart."
)
FOLDED_TOOLTIP = (
    "Dollars every bot has bought this year, read from the exchange's own trade "
    "history. It survives a restart."
)
TRADES_TOOLTIP = (
    "Orders filled for every bot this year, one per order. A bot the exchange "
    "has not fully answered counts nothing."
)
BOTS_TOOLTIP = "Bots currently in RUNNING state (actively trading)."
ERRORS_TOOLTIP = "Errors across all bots since the last reset."
ERRORS_CLICK_TOOLTIP = "Press to open the Error Log, where Reset clears them."


def click_tooltip(base: Any, suffix: Any) -> str:
    """Render the tooltip a card carries once it becomes clickable."""
    text = "" if base is None else str(base)
    tail = "" if suffix is None else str(suffix)
    if not tail or tail in text:
        return text
    return (text + "\n\n" + tail).strip()


COUNTER_CARDS = (
    {
        "key": "scrummed",
        "label": "SCRUMMED",
        "initial_text": "$0.00",
        "tooltip": SCRUMMED_TOOLTIP,
        "field_id": "counter.scrummed",
        "clickable": False,
        "cursor": "arrow",
        "source_key": "total_scrummed_usd",
        "format": MONEY_FORMAT,
    },
    {
        "key": "folded",
        "label": "FOLDED",
        "initial_text": "$0.00",
        "tooltip": FOLDED_TOOLTIP,
        "field_id": "counter.folded",
        "clickable": False,
        "cursor": "arrow",
        "source_key": "total_folded_usd",
        "format": MONEY_FORMAT,
    },
    {
        "key": "accumulated",
        "label": ACCUMULATED_LABEL,
        "initial_text": "$0.00",
        "tooltip": ACCUMULATED_TOOLTIP,
        "field_id": "counter.accumulated",
        "clickable": False,
        "cursor": "arrow",
        "source_key": "total_accrued_usd",
        "format": MONEY_FORMAT,
    },
    {
        "key": "trades",
        "label": "TRADES",
        "initial_text": "0",
        "tooltip": TRADES_TOOLTIP,
        "field_id": "counter.trades",
        "clickable": False,
        "cursor": "arrow",
        "source_key": "total_trades",
        "format": COUNT_FORMAT,
    },
    {
        "key": "bots",
        "label": "BOTS",
        "initial_text": "0",
        "tooltip": BOTS_TOOLTIP,
        "field_id": "counter.bots",
        "clickable": False,
        "cursor": "arrow",
        "source_key": "running",
        "format": COUNT_FORMAT,
    },
    {
        "key": "errors",
        "label": "ERRORS",
        "initial_text": "0",
        "tooltip": click_tooltip(ERRORS_TOOLTIP, ERRORS_CLICK_TOOLTIP),
        "field_id": "counter.errors",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "total_errors_lifetime",
        "format": COUNT_FORMAT,
    },
)

#: The panels that draw one line per ``COUNTER_CARDS`` key they name, in row
#: order. A panel naming no key draws an empty frame.
#: ``slot`` is the ``TOP_ROW_ORDER`` name of the place the panel takes.
LINE_PANELS = (
    {
        "key": "totals",
        "slot": "scrummed",
        "lines": ("scrummed", "folded", "accumulated"),
    },
    {"key": "zone", "slot": "accumulated", "lines": ()},
    {"key": "cycles", "slot": "folded", "lines": ()},
)

#: Every ``COUNTER_CARDS`` key a ``LINE_PANELS`` entry draws as one of its lines.
LINE_KEYS = tuple(key for panel in LINE_PANELS for key in panel["lines"])

#: The places the ``LINE_PANELS`` take, in row order.
PANEL_SLOTS = tuple(panel["slot"] for panel in LINE_PANELS)

#: The ``COUNTER_CARDS`` keys that draw as a card of their own, in row order.
CARD_SLOTS = tuple(
    card["key"] for card in COUNTER_CARDS if card["key"] not in LINE_KEYS
)

#: The slot names the top row gives a declared floor, in row order: every
#: ``PANEL_SLOTS`` name, then every ``CARD_SLOTS`` name. The class group is not
#: here; ``asset_class_surface.group_side_px`` answers it, because the group's
#: floor grows with the class count.
COUNTER_SLOTS = PANEL_SLOTS + CARD_SLOTS

#: Every slot of the top row, in the order the row adds them.
TOP_ROW_ORDER = [SPENDABLE_SLOT, *COUNTER_SLOTS, CLASS_GROUP_SLOT]

#: The share of the spare width each ``TOP_ROW_ORDER`` slot takes. The strip
#: takes one share per column it holds and a card takes one, so every money
#: cell of the row grows at one pitch and a column or a card added to its own
#: declaration changes no other slot's share.
TOP_ROW_STRETCH = [
    len(KPI_COLUMNS),
    *([COUNTER_STRETCH] * len(COUNTER_SLOTS)),
    CLASS_GROUP_STRETCH,
]

TOP_ROW = {
    "margins_px": [0, 0, 0, 0],
    "spacing_px": TOP_ROW_SPACING_PX,
    "child_stretch": TOP_ROW_STRETCH,
}

PROFITS_SOURCE_KEYS = (
    "wallet_cash_usd",
    "wallet_cash_by_exchange",
    "crypto_position_value_usd",
    "total_unrealized_exchange",
    "total_mature_exchange",
    "bots_with_fresh_exchange_data",
    "total_target_delta_usd",
    "bots_scrum_territory",
    "bots_fold_territory",
)

#: `get_aggregate_stats` counts the bots the venue has answered for. At zero
#: neither exchange figure is a reading, so both columns stay absent.
EXCHANGE_FRESHNESS_KEY = "bots_with_fresh_exchange_data"

STATS_KEYS = tuple(card["source_key"] for card in COUNTER_CARDS) + PROFITS_SOURCE_KEYS

DOT_STYLE = (
    "PrivacyDot { "
    f"  color: {ds.PRIMARY_BRIGHT}; "
    "  background: transparent; "
    "  border: none; "
    "  padding: 0 4px; "
    "  font-size: 14px; "
    "} "
    f"PrivacyDot:hover {{ color: {ds.TEXT_MAX}; }}"
)
DOT_REVEALED_GLYPH = "●"
DOT_MASKED_GLYPH = "○"

DEFAULT_MODE = "crypto"

#: The request field ``view_model`` reads the wing from.
MODE_PARAM = "mode"

#: The request field carrying ``BotManager.get_aggregate_stats``.
STATS_PARAM = "stats"

#: The request field carrying how many exchanges the program is configured for.
EXCHANGE_COUNT_PARAM = "exchange_count"

#: The request field carrying ``BotManager.list_bots``, which ``sector_ammo``
#: narrows to the active sector.
STATUSES_PARAM = "statuses"

MODE_BUTTON = {
    "horizontal_policy": "Preferred",
    "vertical_policy": "Expanding",
    "checkable": True,
    "tooltip": "Pick the asset class every tab filters to",
}

ACTIONS = {
    "errors.clicked": "show_error_log_dialog",
    "mode_button.clicked": "select_asset_class",
}


def line_rows() -> int:
    """The rows a lines panel shares its height between, one per Market Sector row.

    ``asset_class_surface.grid_shape`` answers the group's rows, and a panel
    naming more lines than that gets one row per line.
    """
    rows, _columns = asset_class_surface.grid_shape()
    named = max((len(panel["lines"]) for panel in LINE_PANELS), default=0)
    return max(int(rows), named)


def lines_layout() -> dict:
    """The numbers both hosts place a lines panel's rows, text and dots from."""
    return {
        "rows": line_rows(),
        "side_margin_px": LINE_SIDE_MARGIN_PX,
        "gap_px": LINE_GAP_PX,
        "stack_gap_px": LINE_STACK_GAP_PX,
        "frame_border_px": PANEL_FRAME_BORDER_PX,
        "dot_centre_from_bottom_px": DOT_CENTRE_FROM_BOTTOM_PX,
        "label_font_px": LABEL_FONT_PX,
        "label_font_min_px": LABEL_FONT_MIN_PX,
        "value_font_px": VALUE_FONT_PX,
        "value_font_min_px": VALUE_FONT_MIN_PX,
    }


def spendable_rules_w() -> int:
    """The room every rule between two ``KPI_COLUMNS`` takes.

    Each rule's own ``SPENDABLE_RULE_W_PX`` and the gap either side of it.
    """
    return max(len(KPI_COLUMNS) - 1, 0) * (
        SPENDABLE_RULE_W_PX + 2 * SPENDABLE_COLUMN_GAP_PX
    )


def spendable_w(column_w: Any) -> int:
    """The room the whole strip needs to give every ``KPI_COLUMNS`` column ``column_w``.

    ``spendable_rules_w`` for the rules and ``SPENDABLE_TEXT_PAD`` for the frame.
    """
    return len(KPI_COLUMNS) * int(column_w) + spendable_rules_w() + SPENDABLE_TEXT_PAD


def spendable_natural_w() -> int:
    """``spendable_w`` at ``KPI_COLUMN_W``, the room every amount needs at
    ``VALUE_FONT_PX``."""
    return spendable_w(KPI_COLUMN_W)


def spendable_min_w() -> int:
    """``spendable_w`` at ``MONEY_CELL_MIN_W``, the room every amount needs at
    ``VALUE_FONT_MIN_PX``.

    A column shrinks its type to ``VALUE_FONT_MIN_PX`` before it shortens
    ``WIDEST_AMOUNT``, so this room holds every digit.
    """
    return spendable_w(MONEY_CELL_MIN_W)


def slot_natural_w(slot: Any) -> int:
    """The width one slot draws at where the row can afford it.

    ``react_dashboard_stat_card`` and ``react_spendable_profits`` read
    ``COUNTER_NATURAL_W`` and ``spendable_natural_w`` for their own sizeHint.
    """
    name = str(slot or "")
    if name == SPENDABLE_SLOT:
        return spendable_natural_w()
    if name in COUNTER_SLOTS:
        return COUNTER_NATURAL_W
    return slot_min_w(name)


def slot_stretch(slot: Any) -> int:
    """The stretch one ``TOP_ROW_ORDER`` slot takes of the row."""
    name = str(slot or "")
    if name not in TOP_ROW_ORDER:
        return 0
    return int(TOP_ROW_STRETCH[TOP_ROW_ORDER.index(name)])


def slot_min_w(slot: Any) -> int:
    """The narrowest one ``TOP_ROW_ORDER`` slot draws at.

    Every slot declares a floor, so ``top_row_min_w`` never reads the width
    of the text a slot happens to hold.
    """
    name = str(slot or "")
    if name == SPENDABLE_SLOT:
        return spendable_min_w()
    if name == CLASS_GROUP_SLOT:
        return asset_class_surface.group_side_px()
    if name in COUNTER_SLOTS:
        return COUNTER_MIN_W
    return 0


def slot_floor_w(slot: Any) -> int:
    """The width both hosts floor one ``TOP_ROW_ORDER`` slot at.

    The spendable strip floors at ``slot_natural_w`` and every other slot at
    ``slot_min_w``: the page gives a stretching slot no basis but its floor, so
    a strip floored at ``spendable_min_w`` draws narrower there than the Qt row
    draws it.
    """
    name = str(slot or "")
    if name == SPENDABLE_SLOT:
        return slot_natural_w(name)
    return slot_min_w(name)


# OVERTAKEN, quoted whole: "The sum of every ``slot_min_w``, plus the
# ``TOP_ROW`` gap between two of them."
def top_row_min_w() -> int:
    """The narrowest the header top row draws at, holding every slot.

    The sum of every ``slot_floor_w``, the floor ``_build_header_strip`` sets on
    each slot, plus the ``TOP_ROW`` gap between two of them.
    """
    held = [slot for slot in TOP_ROW_ORDER if slot_floor_w(slot) > 0]
    gaps = max(len(held) - 1, 0) * TOP_ROW_SPACING_PX
    return sum(slot_floor_w(slot) for slot in held) + gaps


def window_min_w() -> int:
    """The narrowest the main window draws at, as ``top_row_min_w`` sets it."""
    return top_row_min_w() + 2 * CENTRAL_SIDE_MARGIN_PX


def width_budget() -> dict:
    """Every floor the top row holds, as one serialisable dict.

    ``slots`` carries the ``slot_floor_w`` both variants set on each slot:
    ``setMinimumWidth`` on the Qt row, ``min-width`` on the page's flex item.
    """
    return {
        "slots": {slot: slot_floor_w(slot) for slot in TOP_ROW_ORDER},
        "spendable_text_pad_px": SPENDABLE_TEXT_PAD,
        "counter_text_pad_px": COUNTER_TEXT_PAD,
        "top_row_min_w_px": top_row_min_w(),
        "window_min_w_px": window_min_w(),
    }


def money_amount(value: Any) -> Any:
    """The finite number a payload value carries, or ``None``.

    ``as_finite_float`` is the admission, so a money cell of the strip and
    the bot container's money path refuse the same values: a stored flag, a
    not-a-number, an endless number, and an integer too large for a float.
    """
    return as_finite_float(value)


def whole_count(value: Any) -> Optional[int]:
    """The whole number a count carries, or ``None`` for an unreadable one.

    ``as_whole_count`` is the admission, the one the fleet aggregate's counters
    read, and a stored flag, a text number and a not-a-number each answer ``None``.
    """
    return as_whole_count(value)


def aggregate_amount(stats: Optional[dict], key: str, absent: Any = None) -> Any:
    """One figure the fleet aggregate published for ``key``, or ``None``.

    ``get_aggregate_stats`` names under ``UNREADABLE_TOTALS_KEY`` every total a
    bot's unreadable figure left out, and a named total answers ``None`` so its
    cell draws the dash.
    """
    data = stats if isinstance(stats, dict) else {}
    if key in set(data.get(UNREADABLE_TOTALS_KEY) or ()):
        return None
    return data.get(key, absent)


def money_text(value: Any) -> str:
    """Render one KPI amount, or the strip's empty marker."""
    amount = money_amount(value)
    if amount is None:
        return EMPTY_TEXT
    return f"{MONEY_PREFIX}{amount:{MONEY_FORMAT}}"


def count_text(value: Any) -> str:
    """Render one whole count, or the strip's empty marker."""
    counted = whole_count(value)
    if counted is None:
        return EMPTY_TEXT
    return str(counted)


def exchange_count_text(value: Any) -> str:
    """Render a whole exchange count, or the strip's empty marker."""
    return count_text(value)


def card_text(card: dict, raw: Any) -> str:
    """Render one ``COUNTER_CARDS`` entry's value by the format it declares.

    Both renderers of the counter cards call this, so the Qt window and the
    React page cannot read one card by two rules.
    """
    if card["format"] == COUNT_FORMAT:
        return count_text(raw)
    return money_text(raw)


def pnl_text(value: Any) -> str:
    """Render the P/L card's amount with its sign, or the strip's empty marker."""
    amount = money_amount(value)
    if amount is None:
        return EMPTY_TEXT
    return f"{MONEY_PREFIX}{amount:{PNL_FORMAT}}"


def ammo_total_text(value: Any) -> str:
    """Render the fleet Ammo total in whole dollars, or the empty marker.

    ``AMMO_FORMAT`` drops the decimal part and the magnitude carries no sign;
    ``AMMO_LEAN_STYLES`` colours the cell by which territory holds more bots.
    """
    amount = money_amount(value)
    if amount is None:
        return EMPTY_TEXT
    return f"{MONEY_PREFIX}{abs(round(amount)):{AMMO_FORMAT}}"


def ammo_lean(above: Any, below: Any) -> str:
    """Which territory holds more bots, counted in bots and not in dollars.

    Answers ``TERRITORY_AT_TARGET`` where neither count is the larger, which
    is the one case the Ammo column draws in the strip's neutral text.
    """
    try:
        scrum, fold = int(above or 0), int(below or 0)
    except (TypeError, ValueError):
        return TERRITORY_AT_TARGET
    if scrum > fold:
        return TERRITORY_SCRUM
    if fold > scrum:
        return TERRITORY_FOLD
    return TERRITORY_AT_TARGET


#: The value skin each ``ammo_lean`` answer draws the Ammo total in.
AMMO_LEAN_STYLES = {
    TERRITORY_SCRUM: VALUE_STYLE_HIGHLIGHT,
    TERRITORY_FOLD: VALUE_STYLE_NEGATIVE,
    TERRITORY_AT_TARGET: VALUE_STYLE_DEFAULT,
}


def ammo_cell(value: Any, lean: Any) -> dict:
    """The AMMO column's text, skin and tooltip for one total and one lean."""
    text = ammo_total_text(value)
    if text == EMPTY_TEXT:
        return {
            "text": mask_or(EMPTY_TEXT, "kpi.ammo"),
            "style_sheet": VALUE_STYLE_MUTED,
            "tooltip": AMMO_UNKNOWN_TOOLTIP,
        }
    return {
        "text": mask_or(text, "kpi.ammo"),
        "style_sheet": AMMO_LEAN_STYLES[ammo_lean_key(lean)],
        "tooltip": "",
    }


def ammo_lean_key(lean: Any) -> str:
    """One ``AMMO_LEAN_STYLES`` key, defaulting to ``TERRITORY_AT_TARGET``."""
    name = str(lean or "")
    return name if name in AMMO_LEAN_STYLES else TERRITORY_AT_TARGET


def is_masked(field_id: Any) -> bool:
    """Whether the privacy registry currently hides one field."""
    try:
        return bool(get_privacy_mask_registry().is_masked(field_id))
    except Exception:
        return False


def privacy_dot(field_id: str, masked: Optional[bool] = None) -> dict:
    """The glyph, tooltip, skin and press behaviour one privacy dot carries.

    ``flat``, ``focus_policy`` and ``cursor_shape`` come from
    ``privacy_dot_surface``, which is where the Qt ``PrivacyDot`` reads them.
    """
    hidden = is_masked(field_id) if masked is None else bool(masked)
    glyph = DOT_MASKED_GLYPH if hidden else DOT_REVEALED_GLYPH
    state = "MASKED. Click to reveal." if hidden else "REVEALED. Click to mask."
    return {
        "field_id": field_id,
        "masked": hidden,
        "text": glyph,
        "tooltip": f"{field_id}: {state}",
        "style_sheet": DOT_STYLE,
        "flat": privacy_dot_surface.FLAT,
        "focus_policy": privacy_dot_surface.FOCUS_POLICY,
        "cursor_shape": privacy_dot_surface.CURSOR_SHAPE,
    }


def exchange_cash_lines(by_exchange: Any) -> str:
    """One line per exchange in ``by_exchange``, its name and its cash, in name order.

    ``SPENDABLE_UNREAD_TEXT`` stands for a figure ``money_amount`` refuses, and
    ``mask_or`` hides each figure while ``kpi.spendable`` is masked.
    """
    held = by_exchange if isinstance(by_exchange, dict) else {}
    lines = []
    for exchange_id in sorted(held, key=str):
        amount = money_amount(held[exchange_id])
        figure = (
            SPENDABLE_UNREAD_TEXT
            if amount is None
            else mask_or(money_text(amount), "kpi.spendable")
        )
        lines.append(f"{str(exchange_id).capitalize()} {figure}")
    return "\n".join(lines)


def spendable_cell(value: Any, by_exchange: Any = None) -> dict:
    """The SPENDABLE cell's text, skin and tooltip for one amount.

    A drawn amount's tooltip is ``exchange_cash_lines`` of ``by_exchange``.
    """
    if value is None:
        return {
            "text": mask_or(EMPTY_TEXT, "kpi.spendable"),
            "style_sheet": VALUE_STYLE_MUTED,
            "tooltip": SPENDABLE_UNKNOWN_TOOLTIP,
        }
    amount = money_amount(value)
    if amount is None:
        return {
            "text": mask_or(EMPTY_TEXT, "kpi.spendable"),
            "style_sheet": VALUE_STYLE_MUTED,
            "tooltip": UNREADABLE_TOOLTIP,
        }
    style = VALUE_STYLE_HIGHLIGHT if amount >= 0 else VALUE_STYLE_NEGATIVE
    return {
        "text": mask_or(money_text(amount), "kpi.spendable"),
        "style_sheet": style,
        "tooltip": exchange_cash_lines(by_exchange),
    }


def kpi_cell(column: dict, profits: Optional[dict]) -> dict:
    """One ``KPI_COLUMNS`` cell's text, skin and tooltip, by its own ``render``.

    ``RENDER_AMMO`` reads ``ammo_lean`` for its colour, ``RENDER_SPENDABLE`` reads
    ``SPENDABLE_BY_EXCHANGE`` for its tooltip, and every other renderer reads the
    column's own ``source_key`` alone.
    """
    data = profits if isinstance(profits, dict) else {}
    raw = data.get(column["source_key"])
    kind = column["render"]
    field_id = column["field_id"]
    if kind == RENDER_SPENDABLE:
        return spendable_cell(raw, data.get(SPENDABLE_BY_EXCHANGE))
    if kind == RENDER_AMMO:
        return ammo_cell(raw, data.get("ammo_lean"))
    if kind == RENDER_PNL:
        return {
            "text": mask_or(pnl_text(raw), field_id),
            "style_sheet": VALUE_STYLE_DEFAULT,
            "tooltip": "",
        }
    text = exchange_count_text(raw) if kind == RENDER_COUNT else money_text(raw)
    return {
        "text": mask_or(text, field_id),
        "style_sheet": VALUE_STYLE_DEFAULT,
        "tooltip": "",
    }


def kpi_cells(profits: Optional[dict]) -> dict:
    """Every KPI cell the spendable panel shows for one payload.

    Walked from ``KPI_COLUMNS``, so ``kpi_cell`` builds nothing for a column
    the strip does not draw and every column it draws carries a cell.
    """
    return {column["key"]: kpi_cell(column, profits) for column in KPI_COLUMNS}


def counter_amount(stats: Optional[dict], card: dict) -> Any:
    """The figure one ``COUNTER_CARDS`` entry reads, or ``None``.

    ``aggregate_amount`` is given no default, so a fleet publishing no
    ``source_key`` of its own answers ``None`` and the card draws ``EMPTY_TEXT``.
    """
    return aggregate_amount(stats, card["source_key"])


def counter_cells(stats: Optional[dict]) -> dict:
    """Every counter card's rendered value for one aggregate snapshot.

    Each ``COUNTER_CARDS`` entry is read through ``counter_amount`` and
    rendered on its own pass through ``card_text``, so one unreadable figure
    costs its own card.
    """
    return {
        card["key"]: mask_or(
            card_text(card, counter_amount(stats, card)),
            card["field_id"],
        )
        for card in COUNTER_CARDS
    }


def exchange_amount(stats: Optional[dict], key: str) -> Any:
    """One exchange-sourced figure from ``stats``, or ``None`` when
    ``EXCHANGE_FRESHNESS_KEY`` counts no answered bot.

    ``profits_payload`` reads it for ``total_realized_exchange`` and
    ``total_mature_exchange``.
    """
    data = stats if isinstance(stats, dict) else {}
    answered = as_finite_float(aggregate_amount(data, EXCHANGE_FRESHNESS_KEY, 0))
    if answered is None or answered <= 0:
        return None
    return money_amount(aggregate_amount(data, key))


def unrealised_amount(stats: Optional[dict]) -> Any:
    """The fleet's unrealised profit and loss, or ``None`` while it is no reading.

    ``reconciliation`` writes each bot's ``unrealised_pnl`` from the venue, and
    ``exchange_amount`` answers ``None`` while the venue has answered for no bot.
    """
    return exchange_amount(stats, "total_unrealized_exchange")


def sector_ammo(statuses: Any, sector: Any = None) -> Optional[dict]:
    """``fleet_ammo`` over the rows ``bots_of_class`` keeps for one sector, or
    ``None`` where no kept row carries a target above zero.

    ``ammo_reading`` is the reader those rows' own Ammo cells use and
    ``bots_of_class`` is the filter the bot list beside the strip narrows with,
    so the total and its column sum one fleet.
    """
    readings = [
        ammo_reading(row)
        for row in class_filter_surface.bots_of_class(statuses, sector)
    ]
    if not any(ammo_target(live, held) > 0 for _position, live, held in readings):
        return None
    return fleet_ammo(readings)


def ammo_figures(stats: Optional[dict], statuses: Any = None) -> tuple:
    """The AMMO column's total and its lean as one pair, scoped to the active
    sector by ``sector_ammo`` wherever ``statuses`` names the fleet's rows.

    A caller naming no rows reads the fleet-wide figures through
    ``aggregate_amount``, and a sector refused by ``sector_ammo`` carries
    ``None`` as its total so ``ammo_cell`` draws the dash.
    """
    if statuses is not None:
        scoped = sector_ammo(statuses)
        if scoped is None:
            return (None, TERRITORY_AT_TARGET)
        return (
            scoped["total_target_delta_usd"],
            ammo_lean(scoped["bots_scrum_territory"], scoped["bots_fold_territory"]),
        )
    data = stats if isinstance(stats, dict) else {}
    return (
        money_amount(aggregate_amount(data, "total_target_delta_usd")),
        ammo_lean(
            aggregate_amount(data, "bots_scrum_territory"),
            aggregate_amount(data, "bots_fold_territory"),
        ),
    )


def profits_payload(
    stats: Optional[dict], exchange_count: Any = 0, statuses: Any = None
) -> dict:
    """The payload the spendable panel receives for one snapshot.

    ``money_amount`` and ``whole_count`` admit each figure on its own, so an
    unreadable ``wallet_cash_usd`` reaches ``spendable_cell`` alone and
    ``ammo_figures`` reads the AMMO column's pair.
    """
    data = stats if isinstance(stats, dict) else {}
    cash_published = aggregate_amount(data, "wallet_cash_usd")
    locked_published = aggregate_amount(data, "crypto_position_value_usd")
    wallet_cash = money_amount(cash_published)
    position_value = money_amount(locked_published)
    known = (wallet_cash or 0.0) > 0 or (position_value or 0.0) > 0
    total_ammo, lean = ammo_figures(data, statuses)
    return {
        "spendable": cash_published if known else None,
        SPENDABLE_BY_EXCHANGE: aggregate_amount(data, "wallet_cash_by_exchange"),
        "locked": locked_published if known else None,
        "unrealised": unrealised_amount(data),
        "mature": exchange_amount(data, "total_mature_exchange"),
        "exchange_count": whole_count(exchange_count),
        "total_ammo": total_ammo,
        "ammo_lean": lean,
    }


def next_mode(mode: Any) -> str:
    """The class the group steps to, so a frontend spells no class name."""
    classes = asset_class_surface.asset_classes()
    if not classes:
        return DEFAULT_MODE
    here = classes.index(asset_class_surface.normalise(mode))
    return classes[(here + 1) % len(classes)]


def mode_card(mode: Any) -> dict:
    """The whole segmented group: one button per class, and the active one.

    ``asset_class_surface.class_buttons`` builds the buttons, so the group
    follows ``ASSET_CLASSES`` with no edit here.
    """
    key = asset_class_surface.normalise(mode)
    rows, columns = asset_class_surface.grid_shape()
    segment_w, segment_h = asset_class_surface.segment_size_px()
    return {
        "mode": key,
        "next_mode": next_mode(key),
        "mode_param": MODE_PARAM,
        "buttons": asset_class_surface.class_buttons(key),
        "text_pad_px": asset_class_surface.BUTTON_TEXT_PAD,
        "group_spacing_px": asset_class_surface.GROUP_SPACING_PX,
        "grid_rows": rows,
        "grid_columns": columns,
        "minimum_width_px": segment_w,
        "segment_height_px": segment_h,
        "side_px": asset_class_surface.group_side_px(),
        "window_title": asset_class_surface.window_title(key),
        "add_exchange": {
            "label": asset_class_surface.add_exchange_label(key),
            "tooltip": asset_class_surface.add_exchange_tooltip(key),
            "enabled": asset_class_surface.add_exchange_enabled(key),
        },
        **MODE_BUTTON,
    }


def strip_visible(tab_name: Any) -> bool:
    """Whether the strip shows while ``tab_name`` is the active tab."""
    return tab_name not in ISOLATED_TABS


def build_view_model(
    stats: Optional[dict] = None,
    exchange_count: int = 0,
    mode: Any = DEFAULT_MODE,
    tab_name: Any = None,
    profits: Optional[dict] = None,
    statuses: Any = None,
) -> dict:
    """Return the whole strip state as one serialisable dict.

    The style sheets are written the way the Qt widget carries them, with
    the alpha byte Qt reads. The payload leaves under
    `src.gui.color_alpha.css_colours`, so the renderer receives the share
    a browser reads and no style sheet is written out twice.
    """
    payload = (
        profits_payload(stats, exchange_count, statuses) if profits is None else profits
    )
    cells = kpi_cells(payload)
    values = counter_cells(stats)
    strip = {
        "central_layout": CENTRAL_LAYOUT,
        "top_row": TOP_ROW,
        "top_row_order": list(TOP_ROW_ORDER),
        "width_budget": width_budget(),
        "visible": strip_visible(tab_name),
        "isolated_tabs": list(ISOLATED_TABS),
        "spendable": {
            "style_sheet": SPENDABLE_STYLE,
            "layout": SPENDABLE_LAYOUT,
            "separator": SEPARATOR,
            "columns": [
                {
                    **column,
                    **cells[column["key"]],
                    "dot": privacy_dot(column["field_id"]),
                }
                for column in KPI_COLUMNS
            ],
        },
        "card_layout": CARD_LAYOUT,
        "card_label_row": CARD_LABEL_ROW,
        "card_label_style": CARD_LABEL_STYLE,
        "card_value_style": CARD_VALUE_STYLE,
        "card_label_property": CARD_LABEL_PROPERTY,
        "card_value_property": CARD_VALUE_PROPERTY,
        "counters": [
            {
                **card,
                "text": values[card["key"]],
                "dot": privacy_dot(card["field_id"]),
            }
            for card in COUNTER_CARDS
        ],
        "line_panels": [
            {"key": panel["key"], "slot": panel["slot"], "lines": list(panel["lines"])}
            for panel in LINE_PANELS
        ],
        "lines_layout": lines_layout(),
        "dot_centre_from_bottom_px": DOT_CENTRE_FROM_BOTTOM_PX,
        "mode_button": mode_card(mode),
        "actions": dict(ACTIONS),
    }
    return css_colours(strip)


def view_model(params: dict) -> dict:
    """Bridge handler for ``header.strip``."""
    return build_view_model(
        stats=params.get("stats") or {},
        exchange_count=int(params.get(EXCHANGE_COUNT_PARAM) or 0),
        mode=params.get(MODE_PARAM, DEFAULT_MODE),
        tab_name=params.get("tab_name"),
        profits=params.get("profits"),
        statuses=params.get(STATUSES_PARAM),
    )


def fleet_aggregate(live: Any) -> Optional[dict]:
    """``BotManager.get_aggregate_stats`` from ``live``, or None with no fleet."""
    manager = getattr(live, "bot_manager", None)
    reader = getattr(manager, "get_aggregate_stats", None)
    if not callable(reader):
        return None
    found = reader()
    return found if isinstance(found, dict) else None


def fleet_statuses(live: Any) -> Optional[list]:
    """``BotManager.list_bots`` from ``live``, or None with no fleet.

    ``sector_ammo`` narrows these rows to the active sector, so the shell's
    AMMO column reads the sector the Qt strip reads.
    """
    manager = getattr(live, "bot_manager", None)
    reader = getattr(manager, "list_bots", None)
    if not callable(reader):
        return None
    found = reader()
    return list(found) if isinstance(found, list) else None


def configured_exchange_count(live: Any) -> Optional[int]:
    """How many exchanges ``live.settings_manager`` lists, or None with none.

    The Qt window counts its own exchange sub-tabs, one per listed exchange.
    """
    settings = getattr(live, "settings_manager", None)
    listed = getattr(settings, "list_exchanges", None)
    if not callable(listed):
        return None
    return len(list(listed() or []))


def live_view_model(params: dict, live: Any) -> dict:
    """Answer ``header.strip`` with the fleet the running program holds.

    ``fleet_aggregate`` fills ``STATS_PARAM`` and ``configured_exchange_count``
    fills ``EXCHANGE_COUNT_PARAM`` when the request names neither, so the shell
    draws the same figures the Qt strip draws. Neither figure is derived here.
    """
    asked = dict(params or {})
    if asked.get(STATS_PARAM) is None:
        aggregate = fleet_aggregate(live)
        if aggregate is not None:
            asked[STATS_PARAM] = aggregate
    if asked.get(EXCHANGE_COUNT_PARAM) is None:
        counted = configured_exchange_count(live)
        if counted is not None:
            asked[EXCHANGE_COUNT_PARAM] = counted
    if asked.get(STATUSES_PARAM) is None:
        rows = fleet_statuses(live)
        if rows is not None:
            asked[STATUSES_PARAM] = rows
    return view_model(asked)


def bind_live(live: Any) -> Any:
    """Return a ``header.strip`` handler reading ``live``.

    ``build_registry`` calls this when the running program serves the bridge.
    """

    def handler(params: dict) -> dict:
        return live_view_model(params or {}, live)

    return handler
