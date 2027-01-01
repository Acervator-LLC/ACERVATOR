"""header_strip_surface.py -- the header stat strip view model served to a frontend."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any, Optional

from ...core.privacy_mask_registry import (
    ABSENT_TEXT as _ABSENT_TEXT,
    get_privacy_mask_registry,
    mask_or,
)
from ...core.settings import LOCAL_CURRENCY_SETTING, AppSettings
from ...exchange.currency_rate_monitor import COIN_RATES_KEY, NO_RATE_CAUSE
from ...exchange.history_start import history_start_words
from ...exchange.history_store import TRADES_FILLS_WORDS
from ...trading.ata_spm import MINUTES_PER_HOUR, SECONDS_PER_MINUTE
from ...trading.container.aggregation import (
    CASH_BY_EXCHANGE_KEY,
    CYCLE_LENGTHS_KEY,
    TRADES_FIGURE_KEY,
    TRADES_TODAY_FIGURE_KEY,
    ZONE_BOTS_KEY,
)
from ...trading.container.config import (
    CASH_CURRENCIES,
    UNREADABLE_TOTALS_KEY,
    as_finite_float,
    as_whole_count,
)
from ...trading.market_cycles import mean_cycle_s
from ...trading.pnl_periods import (
    FIAT_RATES_KEY,
    NOTES_KEY,
    SINCE_NOTE,
    WINDOW_KEYS,
    YTD_WINDOW,
)
from ...trading.target_bands import ammo_target, fleet_ammo
from ...trading.tranche_budget import (
    FOLD_BUDGET_KEY,
    STACK_BUDGET_KEY,
    TOTAL_BUDGET_KEY,
)
from ...trading.vote_boost import ZONE_OUTSIDE, ZONE_TRADE_NOW, ZONE_WAITING
from ...trading.zone_phase import PHASES

from .. import design_system as ds
from ..color_alpha import css_colours, rgba
from ..descriptions import DESCRIPTION_WORD_LIMIT
from . import (
    asset_class_surface,
    class_filter_surface,
    indicator_panel_surface,
    main_window_surface,
    privacy_dot_surface,
)
from .bot_status_table_surface import ammo_reading
from .indicator_panel_surface import selector_labels
from .table_cells_surface import DENOM_QUOTES, QUOTE_USD, held_figure_text, units_text

#: Each coin total's ``KPI_LINES`` key, by the coin the bot list's Target column divides by.
COIN_TOTAL_KEYS = {code: f"total_{code.lower()}" for code in DENOM_QUOTES}

#: The ``KPI_LINES`` key of the total in the local currency, the one line a press steps.
LOCAL_TOTAL_KEY = "total_local"

#: Each total's caption, naming the coin or the currency it is drawn in.
TOTAL_CAPTION = "TOTAL {code}"

#: The local currency ``settings_currency`` answers where the store holds no usable one.
LOCAL_CURRENCY_DEFAULT = AppSettings().local_currency

#: The local total's figure format, two places with a thousands mark; its caption names the currency.
LOCAL_FORMAT = ",.2f"

#: The payload fields ``profits_payload`` fills: SPENDABLE plus LOCKED, why it holds none, and the Settings currency.
ACCOUNT_TOTAL_KEY = "account_total"
ACCOUNT_TOTAL_CAUSE_KEY = "account_total_cause"
SETTINGS_CURRENCY_KEY = "settings_currency"

COIN_TOTAL_TOOLTIP = (
    "SPENDABLE plus LOCKED, in {code} at the rate the bot list's Target {code} "
    "column divides by."
)
LOCAL_TOTAL_TOOLTIP = (
    "SPENDABLE plus LOCKED in the local currency. A press steps to the next "
    "currency the portfolio scans find."
)

#: A total's mouse-over while SPENDABLE or LOCKED draws no figure, and the two causes.
NO_TOTAL_WORDS = "No total: {cause}."
NO_SPENDABLE_CAUSE = "SPENDABLE has no reading"
NO_LOCKED_CAUSE = "LOCKED has no reading"

#: A coin total's mouse-over over its figure, beside a held rate, and while its rate is missing.
COIN_TOTAL_WORDS = "{dollars} at {rate} to one {code}, from {source}."
HELD_RATE_WORDS = "The rate is the last read before the feed stopped."
NO_COIN_RATE_WORDS = "No {code} rate: {cause}."
NO_RATE_FIGURE_CAUSE = "this fleet reports no coin rates"

#: The local total's mouse-over over its figure, and each cause while its rate is missing.
LOCAL_TOTAL_WORDS = (
    "{dollars} at {rate} dollars to one {code}, from the portfolio scan."
)
DOLLAR_TOTAL_WORDS = "{dollars}, SPENDABLE plus LOCKED, in dollars."
NO_SCAN_CAUSE = "this fleet reads no portfolio scan"
NOT_FOUND_CAUSE = "no portfolio scan holds {code}"
NO_BALANCE_CAUSE = "the scan holds no {code} balance to read one from"
UNREAD_SCAN_CAUSE = "{venues} gave no portfolio breakdown"

#: What the local total's mouse-over ends on: the code a press shows next, or that none is found.
NEXT_WORDS = "Press for {code}."
ALONE_WORDS = "No other fiat currency found by the portfolio scans."

#: The rate the local total's mouse-over draws, four places.
RATE_FORMAT = ",.4f"


def account_total(spendable: Any, locked: Any) -> tuple:
    """SPENDABLE plus LOCKED as the strip draws them and an empty cause, or None and ``NO_SPENDABLE_CAUSE`` or ``NO_LOCKED_CAUSE``."""
    cash = money_amount(spendable)
    if cash is None:
        return None, NO_SPENDABLE_CAUSE
    held = money_amount(locked)
    if held is None:
        return None, NO_LOCKED_CAUSE
    return cash + held, ""


def coin_total_cell(code: str, data: dict, field_id: Any) -> dict:
    """``code``'s total: ``ACCOUNT_TOTAL_KEY`` over its ``COIN_RATES_KEY`` rate in ``units_text``, marked by ``held_figure_text``; else the dash and why."""
    total = money_amount(data.get(ACCOUNT_TOTAL_KEY))
    if total is None:
        cause = data.get(ACCOUNT_TOTAL_CAUSE_KEY) or NO_SPENDABLE_CAUSE
        return skinned(
            EMPTY_TEXT, VALUE_SKIN_DEFAULT, NO_TOTAL_WORDS.format(cause=cause)
        )
    figure = data.get(COIN_RATES_KEY)
    if not isinstance(figure, dict):
        words = NO_COIN_RATE_WORDS.format(code=code, cause=NO_RATE_FIGURE_CAUSE)
        return skinned(EMPTY_TEXT, VALUE_SKIN_DEFAULT, words)
    rates = figure.get("rates") if isinstance(figure.get("rates"), dict) else {}
    rate = money_amount(rates.get(code))
    if rate is None or rate <= 0:
        cause = str(figure.get("cause") or NO_RATE_CAUSE)
        words = NO_COIN_RATE_WORDS.format(code=code, cause=cause)
        return skinned(EMPTY_TEXT, VALUE_SKIN_DEFAULT, words)
    held = figure.get("held") is True
    words = COIN_TOTAL_WORDS.format(
        dollars=mask_or(money_text(total), field_id),
        rate=money_text(rate),
        code=code,
        source=str(figure.get("source") or NO_RATE_CAUSE),
    )
    if held:
        words = f"{words} {HELD_RATE_WORDS}"
    coin_units = total / rate
    text = held_figure_text(units_text(coin_units), held)
    return skinned(mask_or(text, field_id), VALUE_SKIN_DEFAULT, words)


def settings_currency(settings: Any) -> str:
    """The ``LOCAL_CURRENCY_SETTING`` code ``settings`` holds, upper-cased, or ``LOCAL_CURRENCY_DEFAULT`` where it holds no ``FIAT_CURRENCY_CODES`` code."""
    from ...exchange.ccxt_connector import FIAT_CURRENCY_CODES

    reader = getattr(settings, "get", None)
    held = (
        reader(LOCAL_CURRENCY_SETTING, LOCAL_CURRENCY_DEFAULT)
        if callable(reader)
        else ""
    )
    code = str(held or "").strip().upper()
    return code if code in FIAT_CURRENCY_CODES else LOCAL_CURRENCY_DEFAULT


def local_cycle(data: dict) -> tuple:
    """The local total's codes in press order: ``SETTINGS_CURRENCY_KEY``, then each other code the ``FIAT_RATES_KEY`` scans hold, in name order."""
    first = str(data.get(SETTINGS_CURRENCY_KEY) or LOCAL_CURRENCY_DEFAULT)
    figure = data.get(FIAT_RATES_KEY)
    found = figure.get("rates") if isinstance(figure, dict) else None
    codes = {str(code) for code in found} if isinstance(found, dict) else set()
    return (first, *sorted(codes - {first}))


def shown_local(data: dict, shown: Any) -> str:
    """``shown`` where ``local_cycle`` holds it, else the cycle's first code, the Settings currency."""
    cycle = local_cycle(data)
    return shown if shown in cycle else cycle[0]


def stepped_local(data: dict, shown: Any) -> str:
    """The code a press on the local total shows next: the one after ``shown_local`` in ``local_cycle``, the first after the last."""
    cycle = local_cycle(data)
    at = cycle.index(shown_local(data, shown))
    return cycle[(at + 1) % len(cycle)]


def local_rate(data: dict, code: str) -> tuple:
    """The dollars one ``code`` is worth and an empty cause, or None and why: ``QUOTE_USD`` is 1.0, and every other code reads ``FIAT_RATES_KEY``."""
    if code == QUOTE_USD:
        return 1.0, ""
    figure = data.get(FIAT_RATES_KEY)
    if not isinstance(figure, dict):
        return None, NO_SCAN_CAUSE
    rates = figure.get("rates") if isinstance(figure.get("rates"), dict) else {}
    if code in rates:
        rate = money_amount(rates.get(code))
        if rate is None or rate <= 0:
            return None, NO_BALANCE_CAUSE.format(code=code)
        return rate, ""
    unread = [str(one).capitalize() for one in figure.get("unread") or ()]
    if unread:
        return None, UNREAD_SCAN_CAUSE.format(venues=", ".join(unread))
    return None, NOT_FOUND_CAUSE.format(code=code)


def local_total_cell(data: dict, shown: Any, field_id: Any) -> dict:
    """The total in ``shown_local``'s currency with that caption: ``ACCOUNT_TOTAL_KEY`` over ``local_rate``, else the dash and why, then the code a press shows next."""
    code = shown_local(data, shown)
    after = (
        NEXT_WORDS.format(code=stepped_local(data, code))
        if len(local_cycle(data)) > 1
        else ALONE_WORDS
    )
    total = money_amount(data.get(ACCOUNT_TOTAL_KEY))
    rate, cause = local_rate(data, code)
    if total is None:
        why = NO_TOTAL_WORDS.format(
            cause=data.get(ACCOUNT_TOTAL_CAUSE_KEY) or NO_SPENDABLE_CAUSE
        )
        cell = skinned(EMPTY_TEXT, VALUE_SKIN_DEFAULT, f"{why} {after}")
    elif rate is None:
        why = NO_COIN_RATE_WORDS.format(code=code, cause=cause)
        cell = skinned(EMPTY_TEXT, VALUE_SKIN_DEFAULT, f"{why} {after}")
    else:
        dollars = mask_or(money_text(total), field_id)
        words = (
            DOLLAR_TOTAL_WORDS.format(dollars=dollars)
            if code == QUOTE_USD
            else LOCAL_TOTAL_WORDS.format(
                dollars=dollars, rate=f"{rate:{RATE_FORMAT}}", code=code
            )
        )
        local_amount = total / rate
        text = mask_or(f"{local_amount:{LOCAL_FORMAT}}", field_id)
        cell = skinned(text, VALUE_SKIN_DEFAULT, f"{words} {after}")
    return {**cell, "label": TOTAL_CAPTION.format(code=code), "shown": code}


METHOD = "header.strip"

#: The published figures held per bot id, read for the selected bot or, with none, the active sector's bots.
PER_BOT_SOURCES = (CYCLE_LENGTHS_KEY,)

#: The published figures the three cycle lines read, through ``cycle_amount`` alone.
CYCLE_SOURCES = ("cycles_today", "total_cycles", CYCLE_LENGTHS_KEY)

#: The payload keys ``profits_payload`` fills for the tranche trio, and the aggregate key each reads.
TRANCHE_FOLD_KEY = "tranche_fold"
TRANCHE_STACK_KEY = "tranche_stack"
TRANCHE_TOTAL_KEY = "tranche_total"
TRANCHE_SOURCES = {
    TRANCHE_FOLD_KEY: FOLD_BUDGET_KEY,
    TRANCHE_STACK_KEY: STACK_BUDGET_KEY,
    TRANCHE_TOTAL_KEY: TOTAL_BUDGET_KEY,
}

#: The mark a trade line's mouse-over holds where ``start_filled`` names the History start.
START_MARK = "{start}"

#: The words each trade line's mouse-over names its window by, keyed by the ``published_figure`` it draws.
TRADE_WINDOW_WORDS = {
    TRADES_FIGURE_KEY: "since " + START_MARK,
    TRADES_TODAY_FIGURE_KEY: "since 00:00",
}


def start_filled(text: str) -> str:
    """``text`` with each ``START_MARK`` replaced by ``history_start_words``."""
    return text.replace(START_MARK, history_start_words())


def panel_bot() -> str:
    """The bot ``indicator_panel_surface.PANEL_MODEL`` holds, the one the page's Bot selector draws."""
    return str(
        getattr(indicator_panel_surface.PANEL_MODEL, "selected_bot_id", "") or ""
    )


EMPTY_TEXT = _ABSENT_TEXT
MONEY_PREFIX = "$"
MONEY_FORMAT = ",.2f"
COUNT_FORMAT = "str"

#: The format a ``COUNTER_CARDS`` entry names to draw ``timer_text`` of its figure.
TIMER_FORMAT = "timer"

#: The format a ``COUNTER_CARDS`` entry names to draw ``duration_text`` of its seconds.
DURATION_FORMAT = "duration"

#: The format a ``COUNTER_CARDS`` entry names to draw ``trades_text`` of its ``published_figure``.
TRADE_COUNT_FORMAT = "trades"

#: Each ZONE line's ``ZONE_BOTS_KEY`` count, by its ``COUNTER_CARDS`` key.
ZONE_LINE_COUNTS = {
    "zone_trade_now": ZONE_TRADE_NOW,
    "zone_waiting": ZONE_WAITING,
    "zone_outside": ZONE_OUTSIDE,
}

#: The phases a ZONE mouse-over lists, in ``PHASES`` order, then a read with no phase.
ZONE_LISTED_PHASES = (*PHASES, "")

#: The words a ZONE mouse-over names a read with no phase by.
NO_PHASE_WORDS = "No phase"


def words_in(text: str) -> int:
    """The words of ``text`` as ``DESCRIPTION_WORD_LIMIT`` counts them, split on white space."""
    return len(str(text).split())


def zone_listing(bots: list, field_id: str) -> str:
    """One line per phase of ``bots``: the phase, its count and labels, within ``DESCRIPTION_WORD_LIMIT`` words; masked, no label."""
    groups = []
    for phase in ZONE_LISTED_PHASES:
        labels = [bot["label"] for bot in bots if bot["phase"] == phase]
        if labels:
            groups.append((phase or NO_PHASE_WORDS, labels))
    heads = [
        f"{phase} {mask_or(str(len(labels)), field_id)}" for phase, labels in groups
    ]
    if is_masked(field_id):
        return "\n".join(heads)
    left = DESCRIPTION_WORD_LIMIT - sum(words_in(head) for head in heads)
    lines = []
    for head, (_phase, labels) in zip(heads, groups):
        shown: list = []
        for at, label in enumerate(labels):
            if words_in(label) + (1 if at < len(labels) - 1 else 0) > left:
                break
            shown.append(label)
            left -= words_in(label)
        rest = len(labels) - len(shown)
        if shown and rest:
            shown.append(f"+{rest}")
            left -= 1
        lines.append(f"{head}: {', '.join(shown)}" if shown else head)
    return "\n".join(lines)


def trades_text(figure: Any) -> str:
    """``published_text`` of a trade line's ``figure``, or ``EMPTY_TEXT`` where ``published_counts`` refuses it."""
    from ...exchange.history_store import published_text

    text = published_text(figure)
    return EMPTY_TEXT if text is None else text


def trades_listing(card: dict, figure: Any) -> str:
    """A trade line's mouse-over within ``DESCRIPTION_WORD_LIMIT`` words: ``figure``'s trades, fills, trades no bot made and markets still counting.

    A masked line, or a ``figure`` ``published_counts`` refuses, answers ``start_filled(card["tooltip"])``.
    """
    from ...exchange.history_read_contract import counted
    from ...exchange.history_store import COUNTING_KEY, published_counts

    held = published_counts(figure)
    if held is None or is_masked(card["field_id"]):
        return start_filled(card["tooltip"])
    window = start_filled(TRADE_WINDOW_WORDS[card["source_key"]])
    text = f"{counted(held.orders, 'trade')} in {counted(held.fills, 'fill')} {window}."
    if held.orders_no_bot:
        text += f" {counted(held.orders_no_bot, 'trade')} no bot made."
    counting = [str(one) for one in figure.get(COUNTING_KEY) or ()]
    if not counting:
        return text
    text += " Still counting:"
    left = DESCRIPTION_WORD_LIMIT - words_in(text)
    shown: list = []
    for at, market in enumerate(counting):
        if words_in(market) + (1 if at < len(counting) - 1 else 0) > left:
            break
        shown.append(market)
        left -= words_in(market)
    if len(shown) < len(counting):
        shown.append(f"+{len(counting) - len(shown)}")
    return f"{text} {', '.join(shown)}."


def counter_tooltip(card: dict, stats: Optional[dict]) -> str:
    """One ``COUNTER_CARDS`` line's mouse-over: a trade line's ``trades_listing``, a ZONE line's ``zone_listing`` of its bots, else its ``tooltip``."""
    if card["source_key"] in TRADE_WINDOW_WORDS:
        return trades_listing(card, aggregate_amount(stats, card["source_key"]))
    count = ZONE_LINE_COUNTS.get(card["key"])
    held = aggregate_amount(stats, ZONE_BOTS_KEY)
    if count is None or not isinstance(held, list):
        return card["tooltip"]
    rows = [one for one in held if isinstance(one, dict)]
    bots = [
        {
            "label": label,
            "phase": one.get("phase") if one.get("phase") in PHASES else "",
        }
        for one, label in zip(rows, selector_labels(rows))
        if one.get("count") == count
    ]
    return zone_listing(bots, card["field_id"]) if bots else card["tooltip"]


def duration_text(seconds: Any) -> str:
    """Whole hours, minutes and seconds of ``seconds``, or ``EMPTY_TEXT`` for a figure ``as_finite_float`` refuses."""
    held = as_finite_float(seconds)
    if held is None:
        return EMPTY_TEXT
    elapsed = max(int(held), 0)
    hours, within = divmod(elapsed, SECONDS_PER_MINUTE * MINUTES_PER_HOUR)
    minutes, whole_s = divmod(within, SECONDS_PER_MINUTE)
    return f"{hours}:{minutes:02d}:{whole_s:02d}"


def timer_text(last_s: Any, now_s: Any = None) -> str:
    """``duration_text`` from ``last_s`` to ``now_s``, or ``EMPTY_TEXT`` with no fill on record.

    A ``now_s`` of None reads ``time.time``.
    """
    held = as_finite_float(last_s)
    if held is None or held <= 0:
        return EMPTY_TEXT
    now = time.time() if now_s is None else float(now_s)
    return duration_text(now - held)


def timer_skin(sector: Any) -> str:
    """The Trading Timer figure's flash: ``asset_class_surface.accent`` of ``sector`` on its pressed button's tint."""
    tint = asset_class_surface.accent(sector)
    shade = rgba(tint, asset_class_surface.CHECKED_TINT_ALPHA)
    return f"color: {tint}; background: {shade};"


def timer_cell(last_s: Any, sector: Any, now_s: Any = None, seen_s: Any = None) -> dict:
    """The Trading Timer's ``text``, its flash ``skin``, and the newest fill time ``seen`` after this draw.

    ``skin`` is ``timer_skin`` only while ``last_s`` is newer than ``seen_s``,
    and a ``seen_s`` of None is a first draw, which never flashes.
    """
    held = as_finite_float(last_s)
    shown = held if held is not None and held > 0 else 0.0
    seen = as_finite_float(seen_s)
    newer = seen is not None and shown > seen
    return {
        "text": timer_text(last_s, now_s),
        "skin": timer_skin(sector) if newer else "",
        "seen": shown if seen is None else max(shown, seen),
    }


#: ``CASH_CURRENCIES`` as the SPENDABLE caption's hover text names them.
CASH_CURRENCY_NAMES = " and ".join(CASH_CURRENCIES)

#: How one ``KPI_LINES`` cell is rendered, named per line so no cell is
#: drawn from its position in the declaration.
RENDER_SPENDABLE = "spendable"
RENDER_MONEY = "money"
RENDER_BUYERS = "buyers"
RENDER_SELLERS = "sellers"
RENDER_AMMO_TOTAL = "ammo_total"
RENDER_INACTIVE = "inactive"
RENDER_PNL = "pnl"
RENDER_TRANCHE_FOLD = "tranche_fold"
RENDER_COIN_TOTAL = "coin_total"
RENDER_LOCAL_TOTAL = "local_total"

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

#: The share the grey counter panel takes of the spare width.
COUNTER_STRETCH = 1

#: The window's own tuple, so a tab renamed there renames here too.
ISOLATED_TABS = main_window_surface.ISOLATED_TABS

#: The money strip's skin: its gradient and border, and no padding, so its rows fill it.
SPENDABLE_SKIN = (
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
    "stop:0 rgba(0,40,30,200), stop:1 rgba(0,60,45,200)); "
    "border: 1px solid rgba(0,255,180,80); padding: 0px;"
)

#: The Qt strip's sheet; the theme's ``QFrame[frameShape="6"]`` rule draws its corner.
SPENDABLE_STYLE = f"SpendableProfitsWidget {{ {SPENDABLE_SKIN} }}"


def panel_corner_style() -> str:
    """Return the frame rule's ``border-radius``, ``applied_tokens().radius_md``."""
    from ..theme_engine import applied_tokens

    return f"border-radius: {applied_tokens().radius_md};"


def spendable_page_style() -> str:
    """Return the money page sheet: ``SPENDABLE_SKIN`` and ``panel_corner_style``."""
    return f"SpendableProfitsWidget {{ {SPENDABLE_SKIN} {panel_corner_style()} }}"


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


def caption_style(colour: Any) -> str:
    """A caption's style sheet: ``colour`` with ``LABEL_FONT``."""
    return f"color: {colour}; {LABEL_FONT}"


def value_style(skin: Any) -> str:
    """A figure's style sheet: its colour ``skin`` with ``VALUE_FONT``."""
    return f"{skin} {VALUE_FONT}"


#: Each money strip figure's colour alone, the skin a Qt figure draws in.
VALUE_SKIN_DEFAULT = f"color: {ds.TEXT_NEUTRAL};"
VALUE_SKIN_HIGHLIGHT = f"color: {ds.SUCCESS};"
VALUE_SKIN_NEGATIVE = f"color: {ds.ERROR};"
VALUE_SKIN_MUTED = f"color: {ds.CARD_METRIC_LABEL};"
VALUE_SKIN_INACTIVE = f"color: {ds.TEXT_DISABLED};"

#: The rule glyph's size, and the margin either side of it.
SEPARATOR_FONT_PX = 24
SEPARATOR_MARGIN_PX = 2

SEPARATOR_STYLE = (
    f"color: {ds.MAIN_SEPARATOR}; font-size: {SEPARATOR_FONT_PX}px; "
    f"margin: 0 {SEPARATOR_MARGIN_PX}px;"
)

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

#: The payload field ``profits_payload`` fills with SPENDABLE's figure.
SPENDABLE_PAYLOAD_KEY = "spendable"

#: The payload field ``profits_payload`` fills with each exchange's cash.
SPENDABLE_BY_EXCHANGE = "spendable_by_exchange"

#: What ``exchange_cash_lines`` writes for an exchange whose balance is not read yet.
SPENDABLE_UNREAD_TEXT = "no balance read yet"

AMMO_UNKNOWN_TOOLTIP = (
    "This fleet reports no Target Delta total, so nothing is shown for it."
)

#: The Ammo total's own format: whole dollars, with a thousands mark.
AMMO_FORMAT = ",.0f"

AMMO_TOTAL_LABEL = "AMMO TOTAL"
AMMO_BUYERS_LABEL = "BUYERS"
AMMO_SELLERS_LABEL = "SELLERS"
AMMO_TOTAL_TOOLTIP = (
    "BUYERS plus SELLERS, in whole dollars. Green when more bots sit above "
    "their Target, red when more sit below."
)
BUYERS_TOOLTIP = (
    "Dollars the bots below their Target are short, added together, "
    "in whole dollars."
)
SELLERS_TOOLTIP = (
    "Dollars the bots above their Target hold over it, added together, "
    "in whole dollars."
)
NO_BUYERS_TOOLTIP = "No bot sits below its Target."
NO_SELLERS_TOOLTIP = "No bot sits above its Target."

#: The ``fleet_ammo`` keys the AMMO column reads, in one answer.
AMMO_KEYS = (
    "total_target_delta_usd",
    "buyers_short_usd",
    "sellers_over_usd",
    "buyer_bots",
    "seller_bots",
)

#: The payload keys ``profits_payload`` fills for the AMMO column's three lines.
AMMO_READ_KEY = "ammo_read"
AMMO_TOTAL_KEY = "ammo_total"
AMMO_BUYERS_KEY = "ammo_buyers"
AMMO_SELLERS_KEY = "ammo_sellers"
AMMO_MAJORITY_KEY = "ammo_majority"

QUINT_LABEL = "QUINT"
QUINT_TOOLTIP = (
    "The Quint balance. This field is inactive and reads no balance until "
    "the Quint chain and its token are live."
)

#: Every P/L figure's format: signed, to the cent.
PNL_FORMAT = "+,.2f"

#: One P/L window's mouse-over, naming the span it covers.
PNL_WINDOW_TOOLTIP = (
    "The fleet's P/L {window}: the change in its exchanges' saved total value; "
    "deposits show as rises."
)

#: Each ``WINDOW_KEYS`` window's caption and the span ``PNL_WINDOW_TOOLTIP`` names, in drawing order.
PNL_WINDOW_LINES = (
    ("hour", "P/L 1 HOUR", "over the last hour"),
    ("day", "P/L 1 DAY", "over the last 24 hours"),
    ("week", "P/L 1 WEEK", "over the last 7 days"),
    ("month", "P/L 1 MONTH", "over the last 30 days"),
    ("year", "P/L 1 YEAR", "over the last 365 days"),
    (YTD_WINDOW, "P/L YTD", "since 1 January"),
)

ACCUMULATED_LABEL = "ACCUMULATED"
ACCUMULATED_TOOLTIP = (
    "Every bot's live Target Balance less the anchor it was set from, added "
    "together."
)

FOLD_TRANCHES_LABEL = "FOLD TRANCHES"
STACK_TRANCHES_LABEL = "STACK TRANCHES"
TOTAL_TRANCHE_BUDGET_LABEL = "TOTAL TRANCHE BUDGET"
FOLD_TRANCHES_TOOLTIP = (
    "The Fold Tranche Budget: dollars every bot's open Fold Tranches mark, added "
    "together, drawn red while over SPENDABLE."
)
STACK_TRANCHES_TOOLTIP = (
    "The Stack Tranche Budget: each Stack Tranche's dollars, as its window row "
    "lists them, added over every bot."
)
TOTAL_TRANCHE_BUDGET_TOOLTIP = "FOLD TRANCHES plus STACK TRANCHES."
OVER_SPENDABLE_TOOLTIP = (
    "Over SPENDABLE: the Fold Tranches mark more dollars than the cash the "
    "exchanges report."
)


def kpi_line(spec: dict) -> dict:
    """One ``KPI_LINES`` entry: ``spec`` from ``EMPTY_TEXT``, with the style sheets its two colours draw and whether a press steps it."""
    return {
        **spec,
        "initial_text": spec.get("initial_text", EMPTY_TEXT),
        "label_style": caption_style(spec["caption_colour"]),
        "initial_style": value_style(spec["initial_skin"]),
        "press": spec.get("press", False) is True,
    }


#: Every caption and figure the money strip draws, one entry each.
KPI_LINES = tuple(
    kpi_line(spec)
    for spec in (
        {
            "key": "spendable",
            "label": "SPENDABLE",
            "caption_colour": ds.PRIMARY,
            "label_tooltip": SPENDABLE_TOOLTIP,
            "initial_skin": VALUE_SKIN_MUTED,
            "source_key": SPENDABLE_PAYLOAD_KEY,
            "render": RENDER_SPENDABLE,
        },
        *(
            {
                "key": WINDOW_KEYS[name],
                "label": label,
                "caption_colour": ds.CARD_METRIC_LABEL,
                "label_tooltip": PNL_WINDOW_TOOLTIP.format(window=span),
                "initial_skin": VALUE_SKIN_DEFAULT,
                "source_key": WINDOW_KEYS[name],
                "render": RENDER_PNL,
            }
            for name, label, span in PNL_WINDOW_LINES
        ),
        {
            "key": "locked",
            "label": "LOCKED",
            "caption_colour": ds.CARD_METRIC_LABEL,
            "label_tooltip": "",
            "initial_skin": VALUE_SKIN_DEFAULT,
            "source_key": "locked",
            "render": RENDER_MONEY,
        },
        {
            "key": "mature",
            "label": "MATURE",
            "caption_colour": ds.CARD_METRIC_LABEL,
            "label_tooltip": "",
            "initial_skin": VALUE_SKIN_DEFAULT,
            "source_key": "mature",
            "render": RENDER_MONEY,
        },
        {
            "key": AMMO_TOTAL_KEY,
            "label": AMMO_TOTAL_LABEL,
            "caption_colour": ds.CARD_METRIC_LABEL,
            "label_tooltip": AMMO_TOTAL_TOOLTIP,
            "initial_skin": VALUE_SKIN_MUTED,
            "source_key": AMMO_TOTAL_KEY,
            "render": RENDER_AMMO_TOTAL,
        },
        {
            "key": AMMO_BUYERS_KEY,
            "label": AMMO_BUYERS_LABEL,
            "caption_colour": ds.CARD_METRIC_LABEL,
            "label_tooltip": BUYERS_TOOLTIP,
            "initial_skin": VALUE_SKIN_NEGATIVE,
            "source_key": AMMO_BUYERS_KEY,
            "render": RENDER_BUYERS,
        },
        {
            "key": AMMO_SELLERS_KEY,
            "label": AMMO_SELLERS_LABEL,
            "caption_colour": ds.CARD_METRIC_LABEL,
            "label_tooltip": SELLERS_TOOLTIP,
            "initial_skin": VALUE_SKIN_HIGHLIGHT,
            "source_key": AMMO_SELLERS_KEY,
            "render": RENDER_SELLERS,
        },
        {
            "key": "quint",
            "label": QUINT_LABEL,
            "caption_colour": ds.TEXT_DISABLED,
            "label_tooltip": QUINT_TOOLTIP,
            "initial_skin": VALUE_SKIN_INACTIVE,
            "source_key": "quint",
            "render": RENDER_INACTIVE,
        },
        {
            "key": TRANCHE_FOLD_KEY,
            "label": FOLD_TRANCHES_LABEL,
            "caption_colour": ds.CARD_METRIC_LABEL,
            "label_tooltip": FOLD_TRANCHES_TOOLTIP,
            "initial_skin": VALUE_SKIN_DEFAULT,
            "source_key": TRANCHE_FOLD_KEY,
            "render": RENDER_TRANCHE_FOLD,
        },
        {
            "key": TRANCHE_STACK_KEY,
            "label": STACK_TRANCHES_LABEL,
            "caption_colour": ds.CARD_METRIC_LABEL,
            "label_tooltip": STACK_TRANCHES_TOOLTIP,
            "initial_skin": VALUE_SKIN_DEFAULT,
            "source_key": TRANCHE_STACK_KEY,
            "render": RENDER_MONEY,
        },
        {
            "key": TRANCHE_TOTAL_KEY,
            "label": TOTAL_TRANCHE_BUDGET_LABEL,
            "caption_colour": ds.CARD_METRIC_LABEL,
            "label_tooltip": TOTAL_TRANCHE_BUDGET_TOOLTIP,
            "initial_skin": VALUE_SKIN_DEFAULT,
            "source_key": TRANCHE_TOTAL_KEY,
            "render": RENDER_MONEY,
        },
        *(
            {
                "key": key,
                "label": TOTAL_CAPTION.format(code=code),
                "caption_colour": ds.CARD_METRIC_LABEL,
                "label_tooltip": COIN_TOTAL_TOOLTIP.format(code=code),
                "initial_skin": VALUE_SKIN_DEFAULT,
                "source_key": ACCOUNT_TOTAL_KEY,
                "render": RENDER_COIN_TOTAL,
                "coin": code,
            }
            for code, key in COIN_TOTAL_KEYS.items()
        ),
        {
            "key": LOCAL_TOTAL_KEY,
            "label": TOTAL_CAPTION.format(code=LOCAL_CURRENCY_DEFAULT),
            "caption_colour": ds.CARD_METRIC_LABEL,
            "label_tooltip": LOCAL_TOTAL_TOOLTIP,
            "initial_skin": VALUE_SKIN_DEFAULT,
            "source_key": ACCOUNT_TOTAL_KEY,
            "render": RENDER_LOCAL_TOTAL,
            "press": True,
        },
    )
)

#: The money strip's columns, left to right: each names its ``KPI_LINES`` and its dot's field; QUINT names none.
KPI_COLUMNS = (
    {
        "key": "spendable",
        "field_id": "kpi.spendable",
        "lines": ("spendable", "locked", "mature"),
    },
    {
        "key": "ammo",
        "field_id": "kpi.ammo",
        "lines": (AMMO_TOTAL_KEY, AMMO_BUYERS_KEY, AMMO_SELLERS_KEY),
    },
    {"key": "quint", "field_id": "", "lines": ("quint",)},
    {
        "key": "tranches",
        "field_id": "kpi.tranches",
        "lines": (TRANCHE_FOLD_KEY, TRANCHE_STACK_KEY, TRANCHE_TOTAL_KEY),
    },
    {
        "key": "totals",
        "field_id": "kpi.totals",
        "lines": (*COIN_TOTAL_KEYS.values(), LOCAL_TOTAL_KEY),
    },
    {
        "key": "pnl_hour_day_week",
        "field_id": "kpi.pnl",
        "lines": (WINDOW_KEYS["hour"], WINDOW_KEYS["day"], WINDOW_KEYS["week"]),
    },
    {
        "key": "pnl_month_year_ytd",
        "field_id": "kpi.pnl",
        "lines": (WINDOW_KEYS["month"], WINDOW_KEYS["year"], WINDOW_KEYS[YTD_WINDOW]),
    },
)


def strip_lines(column: dict) -> list:
    """The ``KPI_LINES`` entries one ``KPI_COLUMNS`` column draws, top to bottom."""
    held = {line["key"]: line for line in KPI_LINES}
    return [held[key] for key in column["lines"]]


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

#: How far a ``StatCard`` privacy dot centres above its card's inner bottom edge.
DOT_CENTRE_FROM_BOTTOM_PX = 8

#: The rows each header panel divides its height into, inside its border: six
#: text rows, then the row every privacy dot of the panel centres on.
PANEL_ROWS = 7

#: The rows a caption and its figure draw on, above ``DOT_ROW``.
TEXT_ROWS = PANEL_ROWS - 1

#: The row every privacy dot of a header panel centres on, counted from 0.
DOT_ROW = PANEL_ROWS - 1

#: What a segment's text keeps from its panel's outer edge on either side: the
#: theme frame's inset and the strip's own side margin.
PANEL_TEXT_INSET_PX = PANEL_FRAME_INSET_PX + SPENDABLE_SIDE_MARGIN_PX

#: The room one rule takes between two segments: the rule and its gap either side.
SEGMENT_RULE_PX = SPENDABLE_RULE_W_PX + 2 * SPENDABLE_COLUMN_GAP_PX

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

#: The narrowest one counter card draws at. ``MONEY_CELL_MIN_W`` plus
#: ``COUNTER_TEXT_PAD`` reads 22 px narrower, so a card at this floor holds
#: ``WIDEST_AMOUNT`` whole.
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
    f"Trades filled since {START_MARK} on the fleet's markets, then fills "
    "where they differ; + while still counting."
)
TRADES_TODAY_TOOLTIP = (
    "Trades filled since 00:00 on this computer's clock, then fills where they "
    "differ; + while still counting."
)
TIMER_TOOLTIP = (
    "Counts up each second from the newest verified fill on any venue, "
    "flashing in that fill's Market Sector colour."
)

ZONE_TRADE_NOW_TOOLTIP = (
    "Running bots whose order to re-zero the venue answered on their newest read. "
    "Their Fire buttons glow solid."
)
ZONE_WAITING_TOOLTIP = (
    "Running bots in Zone Travel with no order sent, kept until price leaves the "
    "zone or falls back inside MOTD."
)
ZONE_OUTSIDE_TOOLTIP = (
    "Running bots whose MOTD + BBEx is unmet, in Zone Approach, or with no phase "
    "on their last read."
)
CYCLES_TODAY_TOOLTIP = (
    "Cycles ended since local 00:00: each band-touch run is a point; three points "
    "a cycle, the third opening the next."
)
CYCLES_TOOLTIP = (
    "Cycles since each bot was created, from candles of its TA Timeframe "
    "touching its Bollinger Bands, never from its trades."
)
CYCLE_TIME_TOOLTIP = (
    "Mean cycle length of the selected bot; with none selected, of the selected "
    "Market Sector's bots."
)

#: The ``COUNTER_CARDS`` key of the Trading Timer line, which ``timer_cell`` draws each tick.
TIMER_KEY = "trading_timer"

#: The ``COUNTER_CARDS`` key of the CYCLE TIME line, which ``cycle_time_text`` draws.
CYCLE_TIME_KEY = "cycle_time"

#: The lines the window draws at each ``TIMER_TICK_MS`` tick rather than at each refresh.
TICKED_KEYS = (TIMER_KEY,)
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


#: The request field, and the EXCHANGES line's figure key, carrying how many exchanges the window counts.
EXCHANGE_COUNT_PARAM = "exchange_count"


def counter_caption_colour(card: dict) -> str:
    """The caption colour a ``COUNTER_CARDS`` entry names, else ``ds.MAIN_CAPTION``."""
    return str(card.get("caption_colour", ds.MAIN_CAPTION))


def counter_value_skin(card: dict) -> str:
    """The figure skin a ``COUNTER_CARDS`` entry names, else empty, which draws ``ds.PRIMARY``."""
    return str(card.get("value_skin", ""))


COUNTER_CARDS = (
    {
        "key": "scrummed",
        "label": "SCRUMMED",
        "initial_text": "$0.00",
        "tooltip": SCRUMMED_TOOLTIP,
        "field_id": "counter.scrummed",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "total_scrummed_usd",
        "format": MONEY_FORMAT,
    },
    {
        "key": "folded",
        "label": "FOLDED",
        "initial_text": "$0.00",
        "tooltip": FOLDED_TOOLTIP,
        "field_id": "counter.folded",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "total_folded_usd",
        "format": MONEY_FORMAT,
    },
    {
        "key": "accumulated",
        "label": ACCUMULATED_LABEL,
        "initial_text": "$0.00",
        "tooltip": ACCUMULATED_TOOLTIP,
        "field_id": "counter.accumulated",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "total_accrued_usd",
        "format": MONEY_FORMAT,
    },
    {
        "key": "zone_trade_now",
        "label": "TRADE NOW",
        "initial_text": "0",
        "tooltip": ZONE_TRADE_NOW_TOOLTIP,
        "field_id": "counter.zone",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "bots_trade_now",
        "format": COUNT_FORMAT,
    },
    {
        "key": "zone_waiting",
        "label": "WAITING",
        "initial_text": "0",
        "tooltip": ZONE_WAITING_TOOLTIP,
        "field_id": "counter.zone",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "bots_waiting",
        "format": COUNT_FORMAT,
    },
    {
        "key": "zone_outside",
        "label": "OUTSIDE",
        "initial_text": "0",
        "tooltip": ZONE_OUTSIDE_TOOLTIP,
        "field_id": "counter.zone",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "bots_outside_zone",
        "format": COUNT_FORMAT,
    },
    {
        "key": "cycles_today",
        "label": "CYCLES TODAY",
        "initial_text": "0",
        "tooltip": CYCLES_TODAY_TOOLTIP,
        "field_id": "counter.cycles",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "cycles_today",
        "format": COUNT_FORMAT,
    },
    {
        "key": "cycles",
        "label": "TOTAL CYCLES",
        "initial_text": "0",
        "tooltip": CYCLES_TOOLTIP,
        "field_id": "counter.cycles",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "total_cycles",
        "format": COUNT_FORMAT,
    },
    {
        "key": CYCLE_TIME_KEY,
        "label": "CYCLE TIME",
        "initial_text": EMPTY_TEXT,
        "tooltip": CYCLE_TIME_TOOLTIP,
        "field_id": "counter.cycles",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": CYCLE_LENGTHS_KEY,
        "format": DURATION_FORMAT,
    },
    {
        "key": "trades_today",
        "label": f"{TRADES_FILLS_WORDS.upper()} PER DAY",
        "initial_text": "0",
        "tooltip": TRADES_TODAY_TOOLTIP,
        "field_id": "counter.trades",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": TRADES_TODAY_FIGURE_KEY,
        "format": TRADE_COUNT_FORMAT,
    },
    {
        "key": "trades",
        "label": f"TOTAL {TRADES_FILLS_WORDS.upper()}",
        "initial_text": "0",
        "tooltip": TRADES_TOOLTIP,
        "field_id": "counter.trades",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": TRADES_FIGURE_KEY,
        "format": TRADE_COUNT_FORMAT,
    },
    {
        "key": TIMER_KEY,
        "label": "TRADING TIMER",
        "initial_text": EMPTY_TEXT,
        "tooltip": TIMER_TOOLTIP,
        "field_id": "counter.trades",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": "last_trade_time",
        "format": TIMER_FORMAT,
    },
    {
        "key": "exchanges",
        "label": "EXCHANGES",
        "initial_text": EMPTY_TEXT,
        "tooltip": "",
        "field_id": "kpi.exch",
        "clickable": True,
        "cursor": "pointing_hand",
        "source_key": EXCHANGE_COUNT_PARAM,
        "format": COUNT_FORMAT,
        "caption_colour": ds.CARD_METRIC_LABEL,
        "value_skin": VALUE_SKIN_DEFAULT,
    },
    {
        "key": "bots",
        "label": "BOTS",
        "initial_text": "0",
        "tooltip": BOTS_TOOLTIP,
        "field_id": "counter.bots",
        "clickable": True,
        "cursor": "pointing_hand",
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

#: The grey panel's segments, left to right. Each names the ``COUNTER_CARDS``
#: keys it draws as lines, caption over figure; a segment naming none is empty.
COUNTER_SEGMENTS = (
    {"key": "totals", "lines": ("scrummed", "folded", "accumulated")},
    {"key": "zone", "lines": ("zone_trade_now", "zone_waiting", "zone_outside")},
    {"key": "cycles", "lines": ("cycles_today", "cycles", CYCLE_TIME_KEY)},
    {"key": "trades", "lines": ("trades_today", "trades", TIMER_KEY)},
    {"key": "bots", "lines": ("exchanges", "bots", "errors")},
    {"key": "market_fear", "lines": ()},
)

#: The right half of the top row: the grey panel of ``COUNTER_SEGMENTS``, then
#: the class group square against the row's right edge.
COUNTERS_SLOT = "counters"

#: The top row's two halves, in the order the row adds them.
TOP_ROW_ORDER = [SPENDABLE_SLOT, COUNTERS_SLOT]

#: One share each, so the two halves draw equal and their edge sits at the
#: row's centre.
TOP_ROW_STRETCH = [1, 1]

TOP_ROW = {
    "margins_px": [0, 0, 0, 0],
    "spacing_px": TOP_ROW_SPACING_PX,
    "child_stretch": TOP_ROW_STRETCH,
}

#: `get_aggregate_stats` counts the bots the venue has answered for. At zero
#: neither exchange figure is a reading, so both columns stay absent.
EXCHANGE_FRESHNESS_KEY = "bots_with_fresh_exchange_data"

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

#: The request fields naming the class whose group layer shows, and its group.
LAYER_PARAM = "layer"
GROUP_PARAM = "group"
PAGE_PARAM = "page"

#: The request field carrying ``BotManager.get_aggregate_stats``.
STATS_PARAM = "stats"

#: The request field carrying ``BotManager.list_bots``, which ``sector_ammo``
#: narrows to the active sector.
STATUSES_PARAM = "statuses"

MODE_BUTTON = {
    "horizontal_policy": "Preferred",
    "vertical_policy": "Expanding",
    "checkable": True,
    "tooltip": "Pick the asset class every tab filters to",
}

#: The window method a press on ERRORS runs: the Error Log.
ERROR_LOG_ACTION = "show_error_log_dialog"

#: The window method a press on any other ``COUNTER_CARDS`` line runs: the Exchanges window.
VENUE_TREE_ACTION = "show_venue_tree"

ACTIONS = {
    **{
        f"{card['key']}.clicked": (
            ERROR_LOG_ACTION if card["key"] == "errors" else VENUE_TREE_ACTION
        )
        for card in COUNTER_CARDS
    },
    "mode_button.clicked": "select_asset_class",
}


def panel_rows(height: Any) -> list:
    """``PANEL_ROWS`` (top, bottom) pairs of equal height inside ``PANEL_FRAME_BORDER_PX``."""
    inner = max(int(height) - 2 * PANEL_FRAME_BORDER_PX, 0)
    edges = [
        PANEL_FRAME_BORDER_PX + round(inner * at / PANEL_ROWS)
        for at in range(PANEL_ROWS + 1)
    ]
    return [(edges[at], edges[at + 1]) for at in range(PANEL_ROWS)]


def line_rows(count: Any) -> list:
    """The caption row and figure row of each of ``count`` lines, centred in ``TEXT_ROWS``."""
    held = max(0, min(int(count), TEXT_ROWS // 2))
    first = TEXT_ROWS // 2 - held
    return [(first + 2 * at, first + 2 * at + 1) for at in range(held)]


def segment_holds_money(segment: dict) -> bool:
    """Whether a ``COUNTER_SEGMENTS`` entry draws a ``MONEY_FORMAT`` line."""
    formats = {card["key"]: card["format"] for card in COUNTER_CARDS}
    return any(formats.get(key) == MONEY_FORMAT for key in segment["lines"])


def segment_floor_w(segment: dict) -> int:
    """The least text room a segment gets: ``KPI_COLUMN_W`` where it draws money, else ``MONEY_CELL_MIN_W``."""
    return KPI_COLUMN_W if segment_holds_money(segment) else MONEY_CELL_MIN_W


#: The grey panel's least text room with no window or no installed font: each segment's widest caption at ``LABEL_FONT_PX``, measured in DejaVu Serif Bold.
COUNTER_TEXT_FLOOR_W = 473


def counter_text_floor_w() -> int:
    """Each ``COUNTER_SEGMENTS`` widest caption as a ``LABEL_FONT`` label asks for it, summed.

    ``COUNTER_TEXT_FLOOR_W`` while no ``QApplication`` runs or ``QFontDatabase`` holds no family.
    """
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication, QLabel

    if (
        not isinstance(QApplication.instance(), QApplication)
        or not QFontDatabase.families()
    ):
        return COUNTER_TEXT_FLOOR_W
    labels = {card["key"]: card["label"] for card in COUNTER_CARDS}
    probe = QLabel()
    probe.setStyleSheet(LABEL_FONT)
    probe.ensurePolished()
    widest = []
    for segment in COUNTER_SEGMENTS:
        widths = []
        for key in segment["lines"]:
            probe.setText(labels[key])
            widths.append(probe.sizeHint().width())
        widest.append(max(widths, default=0))
    probe.deleteLater()
    return sum(widest)


def counters_floor_w() -> int:
    """The narrowest the grey panel draws: its text floor, the rules between and its inset.

    The text floor is each ``segment_floor_w`` summed, and never under ``counter_text_floor_w``.
    """
    floors = max(
        sum(segment_floor_w(segment) for segment in COUNTER_SEGMENTS),
        counter_text_floor_w(),
    )
    rules = max(len(COUNTER_SEGMENTS) - 1, 0) * SEGMENT_RULE_PX
    return floors + rules + 2 * PANEL_TEXT_INSET_PX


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

    ``react_spendable_profits`` reads ``spendable_natural_w`` for its own sizeHint.
    """
    name = str(slot or "")
    if name == SPENDABLE_SLOT:
        return spendable_natural_w()
    return slot_min_w(name)


def slot_stretch(slot: Any) -> int:
    """The stretch one ``TOP_ROW_ORDER`` slot takes of the row."""
    name = str(slot or "")
    if name not in TOP_ROW_ORDER:
        return 0
    return int(TOP_ROW_STRETCH[TOP_ROW_ORDER.index(name)])


def slot_min_w(slot: Any) -> int:
    """The narrowest one slot's own content draws at.

    Every slot declares a floor, so ``top_row_min_w`` never reads the width
    of the text a slot happens to hold.
    """
    name = str(slot or "")
    if name == SPENDABLE_SLOT:
        return spendable_min_w()
    if name == CLASS_GROUP_SLOT:
        return asset_class_surface.group_side_px()
    if name == COUNTERS_SLOT:
        return counters_floor_w() + TOP_ROW_SPACING_PX + slot_min_w(CLASS_GROUP_SLOT)
    return 0


def half_floor_w() -> int:
    """The floor both ``TOP_ROW_ORDER`` halves share: the wider of ``spendable_min_w`` and the ``COUNTERS_SLOT`` half's ``slot_min_w``."""
    return max(spendable_min_w(), slot_min_w(COUNTERS_SLOT))


def slot_floor_w(slot: Any) -> int:
    """The width both hosts floor one slot at: ``half_floor_w`` for each half."""
    name = str(slot or "")
    if name in TOP_ROW_ORDER:
        return half_floor_w()
    return slot_min_w(name)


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


def spendable_w_at(row_w: Any) -> float:
    """The money strip's width in a top row ``row_w`` wide.

    Its right edge sits half a ``TOP_ROW_SPACING_PX`` left of the row's centre,
    and never narrower than its ``slot_floor_w``.
    """
    half = (float(row_w) - TOP_ROW_SPACING_PX) / 2
    return max(float(slot_floor_w(SPENDABLE_SLOT)), half)


def row_w_from(panel_w: Any) -> float:
    """The top row's width when the grey panel is ``panel_w`` wide, by ``spendable_w_at``."""
    beside = float(panel_w) + TOP_ROW_SPACING_PX + asset_class_surface.group_side_px()
    return 2 * beside + TOP_ROW_SPACING_PX


def anchor_room(row_w: Any) -> float:
    """The width the row's text places share in a row ``row_w`` wide.

    The row less the class group and a ``TOP_ROW_SPACING_PX`` between each two
    of the money strip, every ``COUNTER_SEGMENTS`` place and the class group.
    """
    gaps = (len(COUNTER_SEGMENTS) + 1) * TOP_ROW_SPACING_PX
    return float(row_w) - asset_class_surface.group_side_px() - gaps


def anchor_span_w(row_w: Any) -> float:
    """The room ``counter_anchors`` leaves the money strip: half the ``anchor_room``, never under ``spendable_min_w``."""
    return max(float(spendable_min_w()), anchor_room(row_w) / 2)


def kpi_widths(room: Any, needs: list) -> list:
    """Each column's width in ``room``: an equal share, and a column whose ``needs`` entry passes the share left takes that entry."""
    widths = [0.0] * len(needs)
    left = float(room)
    shared = list(range(len(needs)))
    while shared:
        count = len(shared)
        share = left / count
        wider = [at for at in shared if float(needs[at]) > share]
        if not wider:
            for at in shared:
                widths[at] = share
            break
        for at in wider:
            widths[at] = float(needs[at])
            left -= widths[at]
        shared = [at for at in shared if at not in wider]
    return widths


def kpi_places(panel_w: Any, needs: Optional[list] = None) -> dict:
    """Each ``KPI_COLUMNS`` column's (left, right) in pixels, at ``kpi_widths`` of its text room, equal shares with no ``needs``."""
    count = len(KPI_COLUMNS)
    room = float(panel_w) - 2 * PANEL_TEXT_INSET_PX - (count - 1) * SEGMENT_RULE_PX
    widths = kpi_widths(room, list(needs) if needs is not None else [0.0] * count)
    lefts = []
    left = float(PANEL_TEXT_INSET_PX)
    for width in widths:
        lefts.append(left)
        left += width + SEGMENT_RULE_PX
    return {"columns": [(at, at + width) for at, width in zip(lefts, widths)]}


def counter_anchors(panel_w: Any) -> list:
    """Each ``COUNTER_SEGMENTS`` place as (left, right), in the grey panel's own pixels.

    Equal shares of the ``anchor_room`` right of ``anchor_span_w``, a
    ``TOP_ROW_SPACING_PX`` apart.
    """
    row_w = row_w_from(panel_w)
    span = anchor_span_w(row_w)
    count = len(COUNTER_SEGMENTS)
    share = (anchor_room(row_w) - span) / count
    origin = span - spendable_w_at(row_w)
    step = share + TOP_ROW_SPACING_PX
    return [(origin + at * step, origin + at * step + share) for at in range(count)]


def counter_places(panel_w: Any, needs: Optional[list] = None) -> dict:
    """Each segment's text room, each rule's centre and each place's centre, in the grey panel's own pixels.

    A rule starts midway between two ``counter_anchors`` and moves the least
    distance that gives every segment its ``needs`` entry.
    """
    anchors = counter_anchors(panel_w)
    held = (
        [float(one) for one in needs]
        if needs is not None
        else [float(segment_floor_w(one)) for one in COUNTER_SEGMENTS]
    )
    half = SEGMENT_RULE_PX / 2
    left_edge = float(PANEL_TEXT_INSET_PX)
    right_edge = float(panel_w) - PANEL_TEXT_INSET_PX
    rules = [(anchors[at - 1][1] + anchors[at][0]) / 2 for at in range(1, len(anchors))]
    last = len(rules) - 1
    for at in range(len(rules)):
        start = left_edge if at == 0 else rules[at - 1] + half
        rules[at] = max(rules[at], start + held[at] + half)
    for at in range(last, -1, -1):
        end = right_edge if at == last else rules[at + 1] - half
        rules[at] = min(rules[at], end - held[at + 1] - half)
    lefts = [left_edge] + [rule + half for rule in rules]
    rights = [rule - half for rule in rules] + [right_edge]
    return {
        "segments": list(zip(lefts, rights)),
        "rules": rules,
        "anchors": [(left + right) / 2 for left, right in anchors],
    }


def segment_needs(panel_w: Any, floors: list, boxes: list) -> list:
    """Each segment's text room in a grey panel ``panel_w`` wide: its floor, and never under its box.

    Where the panel is short of every floor, the rightmost segment's floor above its box gives the shortfall back first, so every box keeps its width.
    """
    wanted = [max(float(floor), float(box)) for floor, box in zip(floors, boxes)]
    rules = max(len(wanted) - 1, 0) * SEGMENT_RULE_PX
    short = sum(wanted) + rules + 2 * PANEL_TEXT_INSET_PX - float(panel_w)
    held = list(wanted)
    for at in range(len(held) - 1, -1, -1):
        if short <= 0:
            break
        given = min(short, held[at] - float(boxes[at]))
        held[at] -= given
        short -= given
    return held


def pixel_rooms(rooms: list) -> list:
    """Each (left, right) room on whole pixels, every edge rounded half up, so a room keeps its width."""
    return [
        (int((float(left) + 0.5) // 1), int((float(right) + 0.5) // 1))
        for left, right in rooms
    ]


def text_centre(anchor: Any, box_w: Any, segment: Any) -> float:
    """``anchor`` moved the least distance that keeps a text ``box_w`` wide inside ``segment``.

    A text wider than ``segment`` centres on it.
    """
    left, right = float(segment[0]), float(segment[1])
    width = float(box_w)
    if width >= right - left:
        return (left + right) / 2
    return min(max(float(anchor), left + width / 2), right - width / 2)


def panel_grid() -> dict:
    """The numbers every renderer places a header panel's rows, segments, text and dots from."""
    return {
        "rows": PANEL_ROWS,
        "dot_row": DOT_ROW,
        "border_px": PANEL_FRAME_BORDER_PX,
        "inset_px": PANEL_TEXT_INSET_PX,
        "rule_px": SEGMENT_RULE_PX,
        "rule_w_px": SPENDABLE_RULE_W_PX,
        "gap_px": TOP_ROW_SPACING_PX,
        "group_side_px": asset_class_surface.group_side_px(),
        "kpi_columns": len(KPI_COLUMNS),
        "kpi_least_w": spendable_min_w(),
        "spendable_floor_w": slot_floor_w(SPENDABLE_SLOT),
        "counter_segments": len(COUNTER_SEGMENTS),
        "money_w": KPI_COLUMN_W,
        "money_min_w": money_cell_w(VALUE_FONT_MIN_PX),
        "segment_floor_w": MONEY_CELL_MIN_W,
        "label_font_px": LABEL_FONT_PX,
        "value_font_px": VALUE_FONT_PX,
        "value_font_min_px": VALUE_FONT_MIN_PX,
    }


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


def card_text(card: dict, raw: Any, now_s: Any = None) -> str:
    """Render one ``COUNTER_CARDS`` entry's value by the format it declares, ``now_s`` reaching ``timer_text``.

    Both renderers of the counter cards call this, so the Qt window and the
    React page cannot read one card by two rules.
    """
    if card["format"] == COUNT_FORMAT:
        return count_text(raw)
    if card["format"] == TIMER_FORMAT:
        return timer_text(raw, now_s)
    if card["format"] == DURATION_FORMAT:
        return duration_text(raw)
    if card["format"] == TRADE_COUNT_FORMAT:
        return trades_text(raw)
    return money_text(raw)


def pnl_text(value: Any) -> str:
    """Render the P/L card's amount with its sign, or the strip's empty marker."""
    amount = money_amount(value)
    if amount is None:
        return EMPTY_TEXT
    return f"{MONEY_PREFIX}{amount:{PNL_FORMAT}}"


#: The note ``pnl_notes`` gives a P/L window the fleet aggregate holds no key for.
ABSENT_NOTE = "absent"

#: A P/L window's mouse-over for a fleet that publishes no window, as Paper and Sim do.
PNL_ABSENT_WORDS = "This fleet reports no P/L by window, so nothing is shown for it."

#: The ``strftime`` format a P/L mouse-over names a moment in, on this computer's clock.
PNL_TIME_FORMAT = "%d %b %Y %H:%M"

#: The words a P/L mouse-over joins for a figure's start, a waiting window, a gap and exchanges with no total.
PNL_SINCE_WORDS = "Since {start}."
PNL_FILLS_WORDS = "Fills {fills}; saved values start {oldest}."
PNL_GAP_WORDS = "No value was saved near this window's start, {start}."
PNL_NO_TOTAL_WORDS = "No total from {venues}."


def pnl_moment(value: Any) -> str:
    """``value`` as unix seconds in ``PNL_TIME_FORMAT``, empty where it is no finite number."""
    stamp = as_finite_float(value)
    if stamp is None:
        return ""
    return datetime.fromtimestamp(stamp).strftime(PNL_TIME_FORMAT)


def pnl_waits_text(waits: dict) -> str:
    """A waiting window's ``PNL_FILLS_WORDS`` where its note names when it fills, else ``PNL_GAP_WORDS``."""
    from ...trading.pnl_periods import FILLS_KEY, OLDEST_KEY, START_KEY

    fills = pnl_moment(waits.get(FILLS_KEY))
    oldest = pnl_moment(waits.get(OLDEST_KEY))
    if fills and oldest:
        return PNL_FILLS_WORDS.format(fills=fills, oldest=oldest)
    return PNL_GAP_WORDS.format(start=pnl_moment(waits.get(START_KEY)))


def pnl_note_text(note: Any, masked: bool) -> str:
    """One P/L figure's mouse-over from its ``NOTES_KEY`` note, within ``DESCRIPTION_WORD_LIMIT``; ``masked`` counts the exchanges it names."""
    from ...exchange.history_read_contract import counted
    from ...trading.pnl_periods import NO_TOTAL_NOTE, WAITS_NOTE

    held = note if isinstance(note, dict) else {}
    if ABSENT_NOTE in held:
        return PNL_ABSENT_WORDS
    parts = []
    start = pnl_moment(held.get(SINCE_NOTE))
    if start:
        parts.append(PNL_SINCE_WORDS.format(start=start))
    waits = held.get(WAITS_NOTE)
    if isinstance(waits, dict):
        parts.append(pnl_waits_text(waits))
    silent = [str(one).capitalize() for one in held.get(NO_TOTAL_NOTE) or ()]
    if silent:
        named = PNL_NO_TOTAL_WORDS.format(venues=", ".join(silent))
        if masked or words_in(" ".join([*parts, named])) > DESCRIPTION_WORD_LIMIT:
            named = PNL_NO_TOTAL_WORDS.format(venues=counted(len(silent), "exchange"))
        parts.append(named)
    return " ".join(parts)


def skinned(text: Any, skin: Any, tooltip: Any) -> dict:
    """One money strip cell: ``text`` in ``skin``, the ``value_style`` a page draws, and ``tooltip``."""
    return {
        "text": text,
        "skin": skin,
        "style_sheet": value_style(skin),
        "tooltip": tooltip,
    }


#: Each AMMO line's skin, and the tooltip its dash carries while no bot sits on its side.
AMMO_SIDES = {
    RENDER_BUYERS: (VALUE_SKIN_NEGATIVE, NO_BUYERS_TOOLTIP),
    RENDER_SELLERS: (VALUE_SKIN_HIGHLIGHT, NO_SELLERS_TOOLTIP),
}


def ammo_side_cell(kind: Any, value: Any, read: Any, field_id: Any) -> dict:
    """One ``AMMO_SIDES`` line: its whole dollars, or the dash with its empty tooltip or ``AMMO_UNKNOWN_TOOLTIP``."""
    skin, empty_tooltip = AMMO_SIDES[kind]
    if not read:
        return skinned(EMPTY_TEXT, skin, AMMO_UNKNOWN_TOOLTIP)
    dollars = whole_count(value)
    if dollars is None:
        return skinned(EMPTY_TEXT, skin, empty_tooltip)
    text = f"{MONEY_PREFIX}{dollars:{AMMO_FORMAT}}"
    return skinned(mask_or(text, field_id), skin, "")


def ammo_sides(held: Any) -> Optional[tuple]:
    """BUYERS and SELLERS in whole dollars from one ``fleet_ammo`` answer: None for a side with no bot, or None with no answer.

    Each side keeps its whole dollars, and the dollars left to reach ``round`` of the total go one each to the larger fraction first.
    """
    data = held if isinstance(held, dict) else {}
    total = money_amount(data.get("total_target_delta_usd"))
    short = money_amount(data.get("buyers_short_usd"))
    over = money_amount(data.get("sellers_over_usd"))
    buyers = whole_count(data.get("buyer_bots"))
    sellers = whole_count(data.get("seller_bots"))
    if None in (total, short, over, buyers, sellers):
        return None
    dollars = (abs(float(short)), abs(float(over)))
    bots = (buyers, sellers)
    shares = [int(usd) if count else 0 for usd, count in zip(dollars, bots)]
    left = abs(round(float(total))) - sum(shares)
    larger_first = sorted(
        (at for at, count in enumerate(bots) if count),
        key=lambda at: dollars[at] - shares[at],
        reverse=True,
    )
    for at in larger_first[: max(left, 0)]:
        shares[at] += 1
    return tuple(share if count else None for share, count in zip(shares, bots))


def majority_side(buyer_bots: int, seller_bots: int) -> str:
    """``RENDER_SELLERS`` or ``RENDER_BUYERS`` for the side holding more bots, or ``""`` where both hold as many."""
    if seller_bots > buyer_bots:
        return RENDER_SELLERS
    if buyer_bots > seller_bots:
        return RENDER_BUYERS
    return ""


def ammo_column(held: Any) -> Optional[dict]:
    """AMMO TOTAL, BUYERS, SELLERS and ``majority_side`` from one ``fleet_ammo`` answer, or None where ``ammo_sides`` reads none."""
    sides = ammo_sides(held)
    if sides is None:
        return None
    buyers, sellers = sides
    return {
        AMMO_TOTAL_KEY: (buyers or 0) + (sellers or 0),
        AMMO_BUYERS_KEY: buyers,
        AMMO_SELLERS_KEY: sellers,
        AMMO_MAJORITY_KEY: majority_side(
            whole_count(held.get("buyer_bots")) or 0,
            whole_count(held.get("seller_bots")) or 0,
        ),
    }


def ammo_total_cell(value: Any, read: Any, side: Any, field_id: Any) -> dict:
    """AMMO TOTAL's whole dollars in ``side``'s ``AMMO_SIDES`` skin, ``VALUE_SKIN_DEFAULT`` on a tie, or the muted dash."""
    dollars = whole_count(value) if read else None
    if dollars is None:
        return skinned(EMPTY_TEXT, VALUE_SKIN_MUTED, AMMO_UNKNOWN_TOOLTIP)
    held = AMMO_SIDES.get(side) if isinstance(side, str) else None
    skin = VALUE_SKIN_DEFAULT if held is None else held[0]
    text = f"{MONEY_PREFIX}{dollars:{AMMO_FORMAT}}"
    return skinned(mask_or(text, field_id), skin, "")


def is_masked(field_id: Any) -> bool:
    """Whether the privacy registry currently hides one field."""
    try:
        return bool(get_privacy_mask_registry().is_masked(field_id))
    except Exception:
        return False


def privacy_dot(field_id: str, masked: Optional[bool] = None) -> dict:
    """The glyph, tooltip, skin and press behaviour one privacy dot carries.

    ``flat``, ``focus_policy``, ``cursor_shape`` and the tooltip come from
    ``privacy_dot_surface``, which is where the Qt ``PrivacyDot`` reads them.
    """
    hidden = is_masked(field_id) if masked is None else bool(masked)
    glyph = DOT_MASKED_GLYPH if hidden else DOT_REVEALED_GLYPH
    return {
        "field_id": field_id,
        "masked": hidden,
        "text": glyph,
        "tooltip": privacy_dot_surface.tooltip(field_id, hidden),
        "style_sheet": DOT_STYLE,
        "flat": privacy_dot_surface.FLAT,
        "focus_policy": privacy_dot_surface.FOCUS_POLICY,
        "cursor_shape": privacy_dot_surface.CURSOR_SHAPE,
    }


def exchange_cash_text(cash: Any) -> str:
    """One exchange's ``cash`` by ``money_text`` through ``mask_or`` under ``kpi.spendable``, or ``SPENDABLE_UNREAD_TEXT`` where ``money_amount`` refuses it."""
    amount = money_amount(cash)
    if amount is None:
        return SPENDABLE_UNREAD_TEXT
    return mask_or(money_text(amount), "kpi.spendable")


def exchange_cash_lines(by_exchange: Any) -> str:
    """One line per exchange in ``by_exchange``, its name and its ``exchange_cash_text``, in name order."""
    held = by_exchange if isinstance(by_exchange, dict) else {}
    return "\n".join(
        f"{str(exchange_id).capitalize()} {exchange_cash_text(held[exchange_id])}"
        for exchange_id in sorted(held, key=str)
    )


def spendable_cell(value: Any, by_exchange: Any = None) -> dict:
    """The SPENDABLE cell's text, skin and tooltip for one amount.

    A drawn amount's tooltip is ``exchange_cash_lines`` of ``by_exchange``.
    """
    if value is None:
        return skinned(
            mask_or(EMPTY_TEXT, "kpi.spendable"),
            VALUE_SKIN_MUTED,
            SPENDABLE_UNKNOWN_TOOLTIP,
        )
    amount = money_amount(value)
    if amount is None:
        return skinned(
            mask_or(EMPTY_TEXT, "kpi.spendable"), VALUE_SKIN_MUTED, UNREADABLE_TOOLTIP
        )
    skin = VALUE_SKIN_HIGHLIGHT if amount >= 0 else VALUE_SKIN_NEGATIVE
    return skinned(
        mask_or(money_text(amount), "kpi.spendable"),
        skin,
        exchange_cash_lines(by_exchange),
    )


#: The payload field ``profits_payload`` fills with ``tranche_check``'s answer.
TRANCHE_CHECK_KEY = "tranche_check"

#: The payload field ``profits_payload`` fills with ``tranche_unread``'s answer.
TRANCHE_UNREAD_KEY = "tranche_unread"


def tranche_unread(stats: dict) -> dict:
    """The aggregate's ``FOLD_UNREAD_KEY`` and ``STACK_UNREAD_KEY`` names, under ``TRANCHE_FOLD_KEY`` and ``TRANCHE_STACK_KEY``."""
    from ...trading.tranche_budget import FOLD_UNREAD_KEY, STACK_UNREAD_KEY

    return {
        TRANCHE_FOLD_KEY: list(aggregate_amount(stats, FOLD_UNREAD_KEY) or ()),
        TRANCHE_STACK_KEY: list(aggregate_amount(stats, STACK_UNREAD_KEY) or ()),
    }


def tranche_note(key: str, unread: Any) -> str:
    """``unread_note`` of the tranches ``unread`` names that the header line ``key`` leaves out."""
    from ...trading.tranche_budget import (
        FOLD_KINDS,
        STACK_KINDS,
        TOTAL_KINDS,
        TrancheBudget,
        unread_note,
    )

    held = unread if isinstance(unread, dict) else {}
    left = TrancheBudget(
        None,
        None,
        tuple(held.get(TRANCHE_FOLD_KEY) or ()),
        tuple(held.get(TRANCHE_STACK_KEY) or ()),
    )
    if key == TRANCHE_FOLD_KEY:
        return unread_note(FOLD_KINDS, left.fold_unread)
    if key == TRANCHE_STACK_KEY:
        return unread_note(STACK_KINDS, left.stack_unread)
    return unread_note(TOTAL_KINDS, left.total_unread)


def tranche_fold_cell(value: Any, verdict: Any, field_id: Any, note: str) -> dict:
    """FOLD TRANCHES' money text, in ``VALUE_SKIN_NEGATIVE`` with ``OVER_SPENDABLE_TOOLTIP`` where ``verdict`` is ``OVER_SPENDABLE``, else with ``note``."""
    from ...trading.tranche_budget import OVER_SPENDABLE

    text = mask_or(money_text(value), field_id)
    if verdict == OVER_SPENDABLE:
        return skinned(text, VALUE_SKIN_NEGATIVE, OVER_SPENDABLE_TOOLTIP)
    return skinned(text, VALUE_SKIN_DEFAULT, note)


def kpi_cell(
    line: dict, field_id: Any, profits: Optional[dict], shown: Any = None
) -> dict:
    """One ``KPI_LINES`` cell's text, skin and tooltip by its own ``render``, masked under ``field_id``; ``shown`` is the local total's currency."""
    data = profits if isinstance(profits, dict) else {}
    raw = data.get(line["source_key"])
    kind = line["render"]
    if kind == RENDER_SPENDABLE:
        return spendable_cell(raw, data.get(SPENDABLE_BY_EXCHANGE))
    if kind == RENDER_TRANCHE_FOLD:
        return tranche_fold_cell(
            raw,
            data.get(TRANCHE_CHECK_KEY),
            field_id,
            tranche_note(line["key"], data.get(TRANCHE_UNREAD_KEY)),
        )
    if line["key"] in TRANCHE_SOURCES:
        return skinned(
            mask_or(money_text(raw), field_id),
            VALUE_SKIN_DEFAULT,
            tranche_note(line["key"], data.get(TRANCHE_UNREAD_KEY)),
        )
    if kind == RENDER_COIN_TOTAL:
        return coin_total_cell(str(line["coin"]), data, field_id)
    if kind == RENDER_LOCAL_TOTAL:
        return local_total_cell(data, shown, field_id)
    if kind == RENDER_AMMO_TOTAL:
        return ammo_total_cell(
            raw, data.get(AMMO_READ_KEY), data.get(AMMO_MAJORITY_KEY), field_id
        )
    if kind in AMMO_SIDES:
        return ammo_side_cell(kind, raw, data.get(AMMO_READ_KEY), field_id)
    if kind == RENDER_INACTIVE:
        return skinned(EMPTY_TEXT, VALUE_SKIN_INACTIVE, QUINT_TOOLTIP)
    if kind == RENDER_PNL:
        note = (data.get(NOTES_KEY) or {}).get(line["source_key"])
        return skinned(
            mask_or(pnl_text(raw), field_id),
            VALUE_SKIN_DEFAULT,
            pnl_note_text(note, is_masked(field_id)),
        )
    return skinned(mask_or(money_text(raw), field_id), VALUE_SKIN_DEFAULT, "")


def kpi_cells(profits: Optional[dict], shown: Any = None) -> dict:
    """Every ``KPI_COLUMNS`` line's ``kpi_cell`` for one payload, the local total in ``shown``, an empty tooltip filled with the line's ``label_tooltip``."""
    cells = {}
    for column in KPI_COLUMNS:
        for line in strip_lines(column):
            cell = kpi_cell(line, column["field_id"], profits, shown)
            cells[line["key"]] = {
                **cell,
                "tooltip": cell["tooltip"] or line["label_tooltip"],
            }
    return cells


def strip_column_views(cells: dict) -> list:
    """Each ``KPI_COLUMNS`` column with its lines' ``cells``, and the dot its field carries or None."""
    views = []
    for column in KPI_COLUMNS:
        field_id = column["field_id"]
        views.append(
            {
                **column,
                "lines": [
                    {**line, **cells[line["key"]]} for line in strip_lines(column)
                ],
                "dot": privacy_dot(field_id) if field_id else None,
            }
        )
    return views


def cycle_bots(bot_id: Any = "", statuses: Any = None) -> list:
    """The bots CYCLE TIME reads: ``bot_id`` where ``statuses`` holds it, else each ``bots_of_class`` row."""
    rows = [row for row in (statuses or []) if isinstance(row, dict)]
    chosen = str(bot_id or "")
    if chosen and (
        statuses is None or chosen in {str(row.get("bot_id")) for row in rows}
    ):
        return [chosen]
    return [str(row.get("bot_id")) for row in class_filter_surface.bots_of_class(rows)]


def cycle_amount(figures: Any, source_key: str, bot_ids: Any = None) -> Any:
    """A ``CYCLE_SOURCES`` figure of ``figures``: a count as summed, else ``mean_cycle_s`` of the lengths ``bot_ids`` name."""
    held = aggregate_amount(figures, source_key)
    if source_key not in PER_BOT_SOURCES:
        return held
    lengths = held if isinstance(held, dict) else {}
    named = list(lengths) if bot_ids is None else [str(one) for one in bot_ids]
    return mean_cycle_s(lengths[name] for name in named if name in lengths)


def counter_amount(
    stats: Optional[dict], card: dict, bot_id: Any = "", statuses: Any = None
) -> Any:
    """The figure one ``COUNTER_CARDS`` entry reads, or ``None``; a ``CYCLE_SOURCES`` line reads ``cycle_amount`` over ``cycle_bots``."""
    key = card["source_key"]
    if key in CYCLE_SOURCES:
        return cycle_amount(stats, key, cycle_bots(bot_id, statuses))
    return aggregate_amount(stats, key)


def counter_figures(stats: Optional[dict], exchange_count: Any) -> dict:
    """``stats`` with ``EXCHANGE_COUNT_PARAM`` set to ``exchange_count``, the one ``COUNTER_CARDS`` figure the window counts itself."""
    data = dict(stats) if isinstance(stats, dict) else {}
    data[EXCHANGE_COUNT_PARAM] = exchange_count
    return data


def counter_cells(
    stats: Optional[dict], now_s: Any = None, bot_id: Any = "", statuses: Any = None
) -> dict:
    """Each ``COUNTER_CARDS`` entry's ``card_text`` of ``counter_amount`` at ``now_s``, ``bot_id`` naming the selected bot."""
    return {
        card["key"]: mask_or(
            card_text(card, counter_amount(stats, card, bot_id, statuses), now_s),
            card["field_id"],
        )
        for card in COUNTER_CARDS
    }


def cycle_time_text(stats: Optional[dict], bot_id: Any, statuses: Any = None) -> str:
    """CYCLE TIME's text: ``card_text`` of its ``counter_amount`` for ``bot_id`` over ``statuses``, unmasked."""
    card = next(one for one in COUNTER_CARDS if one["key"] == CYCLE_TIME_KEY)
    return card_text(card, counter_amount(stats, card, bot_id, statuses))


#: The ``COUNTER_CARDS`` keys counted from 00:00, the two figures a Daily Summary carries.
DAY_CARD_KEYS = ("cycles_today", "trades_today")

#: One Daily Summary figure, its caption then its text, and the join between two.
DAY_FIGURE_FORMAT = "{label} {text}"
DAY_FIGURE_JOIN = ", "


def day_summary(stats: Optional[dict]) -> Optional[tuple[float, str]]:
    """The day ``stats`` counted from, with each ``DAY_CARD_KEYS`` card's unmasked text; None without a ``VenueTree``."""
    from ...trading.container.aggregation import VENUE_TREE_KEY, VenueTree

    data = stats if isinstance(stats, dict) else {}
    tree = data.get(VENUE_TREE_KEY)
    if not isinstance(tree, VenueTree):
        return None
    _history_start_s, day_start_s = tree.starts
    words = DAY_FIGURE_JOIN.join(
        DAY_FIGURE_FORMAT.format(
            label=card["label"], text=card_text(card, counter_amount(data, card))
        )
        for card in COUNTER_CARDS
        if card["key"] in DAY_CARD_KEYS
    )
    return day_start_s, words


def exchange_amount(stats: Optional[dict], key: str) -> Any:
    """One exchange-sourced figure from ``stats``, or ``None`` when
    ``EXCHANGE_FRESHNESS_KEY`` counts no answered bot.
    """
    data = stats if isinstance(stats, dict) else {}
    answered = as_finite_float(aggregate_amount(data, EXCHANGE_FRESHNESS_KEY, 0))
    if answered is None or answered <= 0:
        return None
    return money_amount(aggregate_amount(data, key))


def pnl_notes(stats: Optional[dict]) -> dict:
    """The fleet's ``NOTES_KEY`` notes by P/L line ``source_key``, ``ABSENT_NOTE`` for each window key ``stats`` lacks."""
    held = aggregate_amount(stats, NOTES_KEY)
    notes = dict(held) if isinstance(held, dict) else {}
    data = stats if isinstance(stats, dict) else {}
    for key in WINDOW_KEYS.values():
        if key not in data:
            notes[key] = {ABSENT_NOTE: True}
    return notes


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


def ammo_figures(stats: Optional[dict], statuses: Any = None) -> Optional[dict]:
    """``ammo_column`` over ``sector_ammo`` of ``statuses`` where given, else over the ``AMMO_KEYS`` the fleet published."""
    if statuses is not None:
        return ammo_column(sector_ammo(statuses))
    data = stats if isinstance(stats, dict) else {}
    return ammo_column({key: aggregate_amount(data, key) for key in AMMO_KEYS})


def tranche_check(stats: dict) -> str:
    """``fold_check`` of the aggregate's ``FOLD_BUDGET_KEY`` and ``FOLD_UNREAD_KEY`` against its ``wallet_cash_usd``, the cash ``spendable_usd`` reads."""
    from ...trading.tranche_budget import FOLD_UNREAD_KEY, fold_check

    return fold_check(
        aggregate_amount(stats, FOLD_BUDGET_KEY),
        aggregate_amount(stats, FOLD_UNREAD_KEY),
        aggregate_amount(stats, "wallet_cash_usd"),
    )


def profits_payload(
    stats: Optional[dict],
    statuses: Any = None,
    settings_code: Any = LOCAL_CURRENCY_DEFAULT,
) -> dict:
    """The payload the spendable panel receives for one snapshot, ``settings_code`` the local total's first currency.

    ``money_amount`` and ``whole_count`` admit each figure on its own, so an
    unreadable ``wallet_cash_usd`` reaches ``spendable_cell`` alone and
    ``ammo_figures`` reads the AMMO column's three lines.
    """
    data = stats if isinstance(stats, dict) else {}
    cash_published = aggregate_amount(data, "wallet_cash_usd")
    locked_published = aggregate_amount(data, "crypto_position_value_usd")
    wallet_cash = money_amount(cash_published)
    position_value = money_amount(locked_published)
    known = (wallet_cash or 0.0) > 0 or (position_value or 0.0) > 0
    spendable = cash_published if known else None
    locked = locked_published if known else None
    total, cause = account_total(spendable, locked)
    column = ammo_figures(data, statuses)
    held = column if column is not None else {}
    return {
        SPENDABLE_PAYLOAD_KEY: spendable,
        **{
            key: aggregate_amount(data, source)
            for key, source in TRANCHE_SOURCES.items()
        },
        TRANCHE_CHECK_KEY: tranche_check(data),
        TRANCHE_UNREAD_KEY: tranche_unread(data),
        SPENDABLE_BY_EXCHANGE: aggregate_amount(data, CASH_BY_EXCHANGE_KEY),
        "locked": locked,
        **{key: aggregate_amount(data, key) for key in WINDOW_KEYS.values()},
        NOTES_KEY: pnl_notes(data),
        "mature": exchange_amount(data, "total_mature_exchange"),
        AMMO_READ_KEY: column is not None,
        AMMO_TOTAL_KEY: held.get(AMMO_TOTAL_KEY),
        AMMO_BUYERS_KEY: held.get(AMMO_BUYERS_KEY),
        AMMO_SELLERS_KEY: held.get(AMMO_SELLERS_KEY),
        AMMO_MAJORITY_KEY: held.get(AMMO_MAJORITY_KEY, ""),
        ACCOUNT_TOTAL_KEY: total,
        ACCOUNT_TOTAL_CAUSE_KEY: cause,
        COIN_RATES_KEY: aggregate_amount(data, COIN_RATES_KEY),
        FIAT_RATES_KEY: aggregate_amount(data, FIAT_RATES_KEY),
        SETTINGS_CURRENCY_KEY: str(settings_code or LOCAL_CURRENCY_DEFAULT),
    }


def next_mode(mode: Any) -> str:
    """The class the group steps to, so a frontend spells no class name."""
    classes = asset_class_surface.asset_classes()
    if not classes:
        return DEFAULT_MODE
    here = classes.index(asset_class_surface.normalise(mode))
    return classes[(here + 1) % len(classes)]


def open_layer(mode: Any, layer: Any = "") -> str:
    """The class whose group layer the square shows: ``mode`` where ``layer`` names it and it has groups."""
    asked = str(layer or "").strip()
    key = asset_class_surface.normalise(mode)
    if not asked or asset_class_surface.normalise(asked) != key:
        return ""
    return key if asset_class_surface.has_group_layer(key) else ""


def pressed_request(mode: Any, layer: Any = "", group: Any = "", page: Any = 0) -> dict:
    """The ``header.strip`` request one press of the square sends."""
    return {
        MODE_PARAM: str(mode),
        LAYER_PARAM: str(layer or ""),
        GROUP_PARAM: str(group or ""),
        PAGE_PARAM: page if type(page) is int else 0,
    }


def arrow_press(key: str, group: str, arrow: dict) -> Optional[dict]:
    """One arrow's ``pressed_request``: the sectors for ``ARROW_BACK``, its ``page`` for a live arrow, none greyed."""
    if arrow["role"] == asset_class_surface.ARROW_BACK:
        return pressed_request(key)
    if not arrow["enabled"]:
        return None
    return pressed_request(key, key, group, arrow["page"])


def square_buttons(key: str, layer: str, group: str, page: Any = 0) -> list:
    """The cells the square draws, each carrying its ``pressed_request``: ``group_buttons`` of ``page`` while ``layer`` is open."""
    if not layer:
        return [
            {**button, "press": pressed_request(button["class"], button["class"])}
            for button in asset_class_surface.class_buttons(key)
        ]
    cells = []
    for cell in asset_class_surface.group_buttons(key, group, page):
        if "arrows" in cell:
            arrows = [
                {**arrow, "press": arrow_press(key, group, arrow)}
                for arrow in cell["arrows"]
            ]
            cells.append({**cell, "arrows": arrows})
        else:
            cells.append(
                {**cell, "press": pressed_request(key, key, cell["group"], page)}
            )
    return cells


def mode_card(mode: Any, layer: Any = "", group: Any = "", page: Any = 0) -> dict:
    """The whole segmented group, its cells and their grid, as ``square_buttons`` answers them for ``layer`` and ``page``."""
    key = asset_class_surface.normalise(mode)
    opened = open_layer(key, layer)
    held = str(group or "")
    picked = held if held in asset_class_surface.class_groups(opened) else ""
    at = asset_class_surface.layer_page_at(opened, page) if opened else 0
    count = (
        asset_class_surface.LAYER_CELLS
        if opened
        else len(asset_class_surface.asset_classes())
    )
    rows, columns = asset_class_surface.grid_shape(count)
    segment_w, segment_h = asset_class_surface.segment_size_px(count)
    return {
        "mode": key,
        "next_mode": next_mode(key),
        "mode_param": MODE_PARAM,
        "layer": opened,
        "layer_param": LAYER_PARAM,
        "group": picked,
        "group_param": GROUP_PARAM,
        "page": at,
        "page_param": PAGE_PARAM,
        "buttons": square_buttons(key, opened, picked, at),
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


#: How often the Trading Timer counts up, one second.
TIMER_TICK_MS = 1000

#: The ``header.strip`` request field naming the newest fill time the page last drew.
SEEN_PARAM = "seen_trade_time"

#: The ``header.strip`` request field naming the bot CYCLE TIME reads.
SELECTED_BOT_PARAM = "selected_bot_id"


def build_view_model(
    stats: Optional[dict] = None,
    exchange_count: int = 0,
    mode: Any = DEFAULT_MODE,
    tab_name: Any = None,
    profits: Optional[dict] = None,
    statuses: Any = None,
    seen_trade_time: Any = None,
    selected_bot_id: Any = "",
    settings_code: Any = LOCAL_CURRENCY_DEFAULT,
    layer: Any = "",
    group: Any = "",
    page: Any = 0,
) -> dict:
    """Return the whole strip state as one serialisable dict.

    The style sheets are written the way the Qt widget carries them, with
    the alpha byte Qt reads. The payload leaves under
    `src.gui.color_alpha.css_colours`, so the renderer receives the share
    a browser reads and no style sheet is written out twice.
    """
    payload = (
        profits_payload(stats, statuses, settings_code) if profits is None else profits
    )
    cells = kpi_cells(payload)
    now = time.time()
    values = counter_cells(
        counter_figures(stats, exchange_count), now, selected_bot_id, statuses
    )
    timer = timer_cell(
        aggregate_amount(stats, "last_trade_time"),
        aggregate_amount(stats, "last_trade_class"),
        now,
        seen_trade_time,
    )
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
            "columns": strip_column_views(cells),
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
                "tooltip": counter_tooltip(card, stats),
                "text": values[card["key"]],
                "caption_colour": counter_caption_colour(card),
                "value_skin": (
                    timer["skin"]
                    if card["key"] == TIMER_KEY
                    else counter_value_skin(card)
                ),
                "dot": privacy_dot(card["field_id"]),
            }
            for card in COUNTER_CARDS
        ],
        "counter_segments": [
            {"key": segment["key"], "lines": list(segment["lines"])}
            for segment in COUNTER_SEGMENTS
        ],
        "grid": panel_grid(),
        "mode_button": mode_card(mode, layer, group, page),
        "actions": dict(ACTIONS),
        "tick": {
            "interval_ms": TIMER_TICK_MS,
            "param": SEEN_PARAM,
            "seen": timer["seen"],
        },
    }
    return css_colours(strip)


def view_model(params: dict) -> dict:
    """Bridge handler for ``header.strip``."""
    return build_view_model(
        stats=params.get("stats") or {},
        exchange_count=int(params.get(EXCHANGE_COUNT_PARAM) or 0),
        mode=params.get(MODE_PARAM, DEFAULT_MODE),
        tab_name=params.get("tab_name"),
        seen_trade_time=params.get(SEEN_PARAM),
        profits=params.get("profits"),
        statuses=params.get(STATUSES_PARAM),
        selected_bot_id=params.get(SELECTED_BOT_PARAM, ""),
        settings_code=params.get(SETTINGS_CURRENCY_KEY) or LOCAL_CURRENCY_DEFAULT,
        layer=params.get(LAYER_PARAM, ""),
        group=params.get(GROUP_PARAM, ""),
        page=params.get(PAGE_PARAM, 0),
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

    ``fleet_aggregate`` fills ``STATS_PARAM``, ``configured_exchange_count``
    fills ``EXCHANGE_COUNT_PARAM`` and ``settings_currency`` fills
    ``SETTINGS_CURRENCY_KEY`` when the request names none, so the shell draws
    the same figures the Qt strip draws. No figure is derived here.
    """
    asked = dict(params or {})
    if asked.get(SETTINGS_CURRENCY_KEY) is None:
        asked[SETTINGS_CURRENCY_KEY] = settings_currency(
            getattr(live, "settings_manager", None)
        )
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
    if asked.get(SELECTED_BOT_PARAM) is None:
        asked[SELECTED_BOT_PARAM] = panel_bot()
    return view_model(asked)


def bind_live(live: Any) -> Any:
    """Return a ``header.strip`` handler reading ``live``.

    ``build_registry`` calls this when the running program serves the bridge.
    """

    def handler(params: dict) -> dict:
        return live_view_model(params or {}, live)

    return handler
