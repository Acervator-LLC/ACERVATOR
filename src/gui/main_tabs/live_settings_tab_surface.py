"""live_settings_tab_surface.py -- the Settings tab of the Live Bot
Settings window, without Qt.

Describes the editable tab the operator opens on Detail for a running
bot. The tab holds one note line, then up to eleven boxed groups:
Trading Parameters, a second group whose title changes with the bot's
mode, Advanced Scrumming, Hedge Rebalance, Circuit Breakers, the
Self-Destruct danger box, Risk Controls, Strategy Gate Flags, Profit
Routing, and the two Extractor groups an Extractor bot alone shows.

``LiveSettingsTabModel`` holds the tab's state. ``build`` reads the bot
and its config and fills every control, every read-only row and every
group. ``mark_changed`` records one operator edit. ``reset_breakers``
runs the Reset All Breakers button and reports which of its four
outcomes it took. ``self_destruct`` runs the danger button and reports
which of its six outcomes it took. ``refresh_denom_rows`` repaints the
two cross-pair rows the shipped tab repaints every 5 s.

``BotConfigSource``, ``BotSource``, ``PairSource``, ``ScoutSource``,
``RateSource`` and ``LoopSink`` are plain stand-ins for the bot, its
config, the market-pair scout, the currency-rate monitor and the loop
the self-destruct is dispatched on, so the tab can be driven over the
bridge from values alone.

``src.core.desktop_bridge`` registers ``view_model`` as the handler for
the ``live_settings_tab.state`` method, which is how the Electron
renderer reaches it. Every value below is written out here rather than
read from ``src.gui.live_settings.settings_tab``, and nothing compares
the two copies. Nothing here imports Qt, and nothing runs at import
time that reads a clock, opens a file or reaches a network.
"""

from __future__ import annotations

from typing import Any, Optional

from ...trading.container.config import (
    BOOST_PCT_MAX,
    CEILING_MULTIPLE_MAX,
    CEILING_MULTIPLE_MIN,
    DESPAWN_MAX_DAYS,
    DETONATION_BAR_MAX,
    DETONATION_BAR_MIN,
    DETONATION_CONFIDENCE_MIN_DEFAULT,
    HUNGER_PACE_MAX_CANDLES,
    HUNGER_PACE_NONE,
    POSITION_CEILING_MULTIPLE_DEFAULT,
    PRESS_AGAIN,
    SPIN_BOX_MAX,
    as_box_figure,
    as_whole_count,
    hunger_pace,
    hunger_switched_on,
    leverage_held,
    shadow_switched_on,
    stored_contract_leverage,
)
from ...exchange.base import CONSERVATIVE_LEVERAGE, MARGIN_CROSS, MARGIN_ISOLATED
from .. import design_system as ds
from ..descriptions import SETTINGS_TAB_DESCRIPTIONS
from .indicator_panel_surface import ABSENT_CELL_TEXT

#: The Leverage row, which writes ``BotConfig.contract_leverage``.
CONTRACT_LEVERAGE_CONTROL = "contract_leverage"

#: The Margin Mode row, which writes ``BotConfig.contract_margin_mode``.
MARGIN_MODE_CONTROL = "contract_margin_mode"

#: The Override row, which writes ``BotConfig.leverage_override``.
LEVERAGE_OVERRIDE_CONTROL = "leverage_override"

#: The Risk Controls rows both builds draw only while ``bot_market_is_contract`` answers True.
CONTRACT_CONTROL_NAMES = (
    CONTRACT_LEVERAGE_CONTROL,
    MARGIN_MODE_CONTROL,
    LEVERAGE_OVERRIDE_CONTROL,
)

#: The Margin Mode row's words and the ``BotConfig.contract_margin_mode`` code each stores.
MARGIN_MODE_ITEMS = (("Isolated", MARGIN_ISOLATED), ("Cross", MARGIN_CROSS))

#: The span the Leverage spec declares; each bot's box tops out at ``leverage_box_top``.
LEVERAGE_SPAN = (CONSERVATIVE_LEVERAGE, SPIN_BOX_MAX)

#: The Override row's words, which the Qt tab and the React page both draw.
LEVERAGE_OVERRIDE_TEXT = "Override the 1x hold at 5m and shorter"

#: The Leverage tooltip's sentence for a market whose venue publishes a maximum.
LEVERAGE_PUBLISHED_FORMAT = "Venue maximum: {top:g}x."

#: The Leverage tooltip's sentence for a market whose venue publishes no maximum.
LEVERAGE_UNPUBLISHED_TEXT = "No venue maximum is published, so 1x."

#: The Leverage tooltip's sentence while ``leverage_held`` answers True.
LEVERAGE_HELD_TEXT = "Held at 1x until Override."

#: The row naming the venue's own leverage setting, drawn in place of the Leverage box.
VENUE_LEVERAGE_ROW = "venue_leverage_lbl"

#: The row naming the venue's own margin mode setting, drawn in place of the Margin Mode box.
VENUE_MARGIN_ROW = "venue_margin_lbl"

#: Each contract control a venue setting replaces, with its row and the payload field holding its words.
VENUE_SETTING_ROWS = {
    CONTRACT_LEVERAGE_CONTROL: (VENUE_LEVERAGE_ROW, "venue_leverage_row"),
    MARGIN_MODE_CONTROL: (VENUE_MARGIN_ROW, "venue_margin_row"),
}


def bot_market_is_contract(bot: Any) -> bool:
    """True while ``bot`` answers ``market_leverage_max`` and its symbol is one ``market_rules_store.is_contract`` holds."""
    from ...exchange.market_rules_store import is_contract

    if not callable(getattr(bot, "market_leverage_max", None)):
        return False
    return is_contract(getattr(getattr(bot, "config", None), "symbol", ""))


def venue_setting_text(bot: Any, name: str) -> str:
    """The ``VenueOrderForm`` setting of ``bot``'s venue that contract control ``name`` gives way to, else empty."""
    if name not in CONTRACT_CONTROL_NAMES:
        return ""
    from ...exchange.ccxt_connector import venue_order_form

    venue = str(getattr(getattr(bot, "config", None), "exchange_id", "") or "")
    form = venue_order_form(venue)
    if name in (CONTRACT_LEVERAGE_CONTROL, LEVERAGE_OVERRIDE_CONTROL):
        return form.venue_leverage_setting
    if name == MARGIN_MODE_CONTROL:
        return form.venue_margin_setting
    return ""


def bot_leverage_max(bot: Any) -> Optional[float]:
    """The leverage maximum ``bot.market_leverage_max`` answers, None where unpublished or unread."""
    asked = getattr(bot, "market_leverage_max", None)
    return as_finite_float(asked()) if callable(asked) else None


def leverage_box_top(bot: Any) -> int:
    """The Leverage box's top: the market's published maximum, floored, never under the stored leverage."""
    published = bot_leverage_max(bot)
    top = CONSERVATIVE_LEVERAGE
    if published is not None and published >= CONSERVATIVE_LEVERAGE:
        top = min(int(published), SPIN_BOX_MAX)
    return max(top, stored_contract_leverage(getattr(bot, "config", None)))


def leverage_tooltip(bot: Any) -> str:
    """The Leverage row's tooltip, naming the market's published maximum and any 1x hold."""
    published = bot_leverage_max(bot)
    said = [TOOLTIPS[CONTRACT_LEVERAGE_CONTROL]]
    said.append(
        LEVERAGE_UNPUBLISHED_TEXT
        if published is None
        else LEVERAGE_PUBLISHED_FORMAT.format(top=published)
    )
    if leverage_held(getattr(bot, "config", None)):
        said.append(LEVERAGE_HELD_TEXT)
    return " ".join(said)


METHOD = "live_settings_tab.state"

#: The span every zone boost box takes, in percent.
BOOST_RANGE: tuple[float, float] = (0.0, BOOST_PCT_MAX)

ACCESSIBLE_NAME = ""

CONTENT_SPACING_PX = 6
CONTENT_MARGINS_SET = False
FORM_CONFIGURED_BY_HOST = True
FORM_COUNT_BASE = 8
TRAILING_STRETCH = True

INFO_TEXT = (
    "Changes take effect immediately when Apply is clicked. "
    "The bot does not need to be restarted."
)
INFO_STYLE = f"color: {ds.CARD_METRIC_LABEL}; font-size: 11px; margin-bottom: 4px;"
INFO_WORD_WRAP = True

MODE_GROUP_TITLE = "Trading Parameters"
SCRUM_GROUP_TITLE = "Scrumming Settings"
ADVANCED_GROUP_TITLE = "Advanced Scrumming"
HEDGE_GROUP_TITLE = "Hedge Rebalance"
BREAKER_GROUP_TITLE = "Circuit Breakers"
DANGER_GROUP_TITLE = "DANGER ZONE — Self-Destruct"
RISK_GROUP_TITLE = "Risk Controls"
GATES_GROUP_TITLE = "Strategy Gate Flags"
EXTRACTOR_GROUP_TITLE = "Extractor — Pool & Artillery"

SCRUMMING_MODE = "scrumming"
EXTRACTOR_MODE = "extractor"

VISIBILITY_ITEMS = (
    ("Order Book (Visible)", "orderbook"),
    ("Internal (Invisible)", "internal"),
)
#: Each Spacing entry's words, and the mode ``level_multipliers`` names.
SPACING_ENTRIES = (
    ("Linear", "linear"),
    ("Quadratic", "quadratic"),
    ("Exponential", "exponential"),
)

#: How many ``level_multipliers`` figures each Spacing entry names.
SPACING_SHOWN_LEVELS = 4


def spacing_items() -> tuple:
    """Each ``SPACING_ENTRIES`` row's words with the first ``SPACING_SHOWN_LEVELS`` figures ``level_multipliers`` gives its mode, beside that mode."""
    from ...trading.stack_math import level_multipliers

    held = []
    for words, mode in SPACING_ENTRIES:
        figures = level_multipliers(mode, SPACING_SHOWN_LEVELS)
        named = ", ".join(f"{one:g}" for one in figures)
        held.append((f"{words} ({named}…)", mode))
    return tuple(held)


#: The Spacing entries every Spacing drop-down draws, on both pages and in both builds.
SPACING_ITEMS = spacing_items()
DETONATION_ITEMS = ("1d", "1w")
EXPIRY_CLOSE_ITEMS = (
    ("Finish the sell ladder", "finish_ladder"),
    ("Sell the whole position", "sell_all"),
)
EXPIRY_LEAD_ITEMS = (
    ("Share of the contract's life", "fraction"),
    ("A number of days", "absolute"),
)
FALLBACK_TIMEFRAMES = (
    "1m",
    "5m",
    "15m",
    "30m",
    "1h",
    "2h",
    "4h",
    "6h",
    "12h",
    "1d",
)
TIMEFRAME_FALLBACK_CHOICE = "1h"
FIRST_INDEX = 0
NO_MATCH_INDEX = -1

SPACING_DEFAULT = "linear"
DETONATION_TF_DEFAULT = "1d"
EXPIRY_CLOSE_DEFAULT = "finish_ladder"
EXPIRY_LEAD_MODE_DEFAULT = "fraction"
EXPIRY_LEAD_FRACTION_DEFAULT = 0.20
EXPIRY_LEAD_DAYS_DEFAULT = 11.0
EXPIRY_HORIZON_DAYS_DEFAULT = 365.0

DENOM_PLACEHOLDER = "—"
DENOM_NOT_LISTED = "(not listed on exchange)"
DENOM_PENDING = "pending…"
DENOM_BTC = "BTC"
DENOM_ETH = "ETH"
DENOM_USD = "USD"
DENOM_USDC = "USDC"
DENOM_FLAT_BAND_PCT = 0.1
DENOM_WHOLE_UNIT = 1
DENOM_SMALL_UNIT = 0.01
DENOM_WHOLE_FORMAT = "{units:.4f}"
DENOM_SMALL_FORMAT = "{units:.5f}"
DENOM_TINY_FORMAT = "{units:.6f}"
DENOM_ROW_FORMAT = "{units} {quote}  (Δ24h vs USD: {sign}{delta:.2f} %)"
DENOM_POSITIVE_SIGN = "+"
DENOM_NO_SIGN = ""
DENOM_BTC_ROW_LABEL = "Target BTC:"
DENOM_ETH_ROW_LABEL = "Target ETH:"
DENOM_REFRESH_INTERVAL_MS = 5000

COMPOUND_ROW_LABEL = "Live target (traded against):"
COMPOUND_TEXT_FORMAT = "${live:,.4f}   (anchor ${anchor:,.2f}, accrued {accrued:+,.4f})"
COMPOUND_FLAT_FORMAT = "${live:,.4f}   (anchor ${anchor:,.2f} — never compounded)"
COMPOUND_FLAT_EPSILON = 1e-9
SURPLUS_ROW_LABEL = "Surplus past the Cap Room:"
SURPLUS_TEXT_FORMAT = "${surplus:,.4f}"
SURPLUS_HOT_EPSILON = 1e-9
BUDGET_ROW_LABEL = "Cycle growth budget:"
BUDGET_TEXT_FORMAT = "${budget:,.4f} — consumed ${consumed:,.4f}"
BUDGET_ROUND_PLACES = 8
OVER_CAP_ROW_LABEL = "Over-cap tranches:"
OVER_CAP_TEXT_FORMAT = "{over} of {total} (${usd:,.4f})"
TRANCHE_USD_KEY = "usd"
TRANCHE_USD_DEFAULT = 0

STYLE_FORMAT = "color: {color};"
SUCCESS_COLOR = ds.SUCCESS
AMBER_COLOR = ds.FOLD_RATIO_AMBER
ERROR_COLOR = ds.ERROR
GREY_COLOR = ds.TEXT_MED
LABEL_COLOR = ds.CARD_METRIC_LABEL
NO_STYLE = ""

DANGER_GROUP_STYLE = (
    f"QGroupBox{{border:1px solid {ds.ERROR};color:{ds.ERROR};}}"
    f"QGroupBox::title{{color:{ds.ERROR};font-weight:bold;}}"
)
DANGER_HINT_TEXT = (
    "AGGRESSIVE FULL-POSITION EXIT. Market-sells the "
    "entire holdings of this bot's target asset and "
    "PAUSES the bot. State (lots, fold tranches) is "
    "cleared. Auto gates bypassed (operator override); "
    "a tripped hard breaker refuses it until reset.\n\n"
    "Confirmation required."
)
DANGER_HINT_STYLE = f"color:{ds.TEXT_INACTIVE};font-size:10px;"
DANGER_HINT_WORD_WRAP = True
DANGER_BUTTON_TEXT = "\U0001f4a5  SELF-DESTRUCT  \U0001f4a5"
DANGER_BUTTON_STYLE = (
    f"QPushButton{{background:{ds.SETTINGS_DESTRUCTIVE_SURFACE};color:{ds.ERROR};"
    f"border:2px solid {ds.ERROR};border-radius:4px;"
    "padding:8px 12px;font-weight:bold;}"
    f"QPushButton:hover{{background:{ds.SETTINGS_DESTRUCTIVE_HOVER};"
    f"color:{ds.TEXT_MAX};}}"
)

RESET_BUTTON_TEXT = "Reset All Breakers"
RESET_APPLIED_TEXT = "Reset applied"
RESET_NOTHING_TEXT = "Nothing to reset"
RESET_FAILED_TEXT = "Reset failed"
RESET_ALL_SCOPE = "all"
RESET_APPLIED_KEY = "applied"
RESET_RESTORE_DELAY_MS = 2000
FLEET_RESET_TITLE = "Reset every bot"
FLEET_RESET_FORMAT = (
    "Clear the circuit breakers on all {bots} bot(s)?\n\n"
    "{held} bot(s) held by a hard breaker run again and can send orders. "
    "A bot paused by hand stays paused."
)

SELF_DESTRUCT_PHRASE = "SELF-DESTRUCT"
SELF_DESTRUCT_METHOD = "self_destruct"
HOLD_METHOD = "order_hold_reason"
UNAVAILABLE_TITLE = "Self-Destruct Unavailable"
UNAVAILABLE_TEXT = "This bot type does not support self-destruct."
CONFIRM_TITLE = "Confirm SELF-DESTRUCT"
CONFIRM_PROMPT_FORMAT = (
    "This will MARKET-SELL the entire {symbol} position "
    "on bot {bot_id} and PAUSE the bot.\n\n"
    "State (lots, tranches, fold queue) will be CLEARED.\n"
    "All auto gates (BB threshold, hysteresis, soft circuit\n"
    "breaker, higher-TF bias) BYPASSED. A tripped hard circuit\n"
    "breaker refuses this until Reset All Breakers.\n\n"
    "To confirm, type SELF-DESTRUCT (case-sensitive):"
)
CONFIRM_ECHO_MODE = "Normal"
CONFIRM_INITIAL_TEXT = ""
CANCELLED_TITLE = "Self-Destruct Cancelled"
CANCELLED_TEXT = "Confirmation token did not match. No action taken."
REFUSED_TITLE = "Self-Destruct Refused"
REFUSED_FORMAT = f"Nothing was sold and nothing changed: {{reason}}. {PRESS_AGAIN}."
DISPATCHED_TITLE = "Self-Destruct Dispatched"
DISPATCHED_TEXT_FORMAT = (
    "Self-destruct dispatched for bot {bot_id} — "
    "check the Trading Gate Activity for SELF-DESTRUCT FIRING "
    "or SELF-DESTRUCT FAILED to confirm outcome.\n"
    "Bot will be PAUSED on completion."
)
BOT_ID_PREFIX_LEN = 8
MISSING_SYMBOL = "?"
MISSING_BOT_ID = "?"

WARNING_ICON = "warning"
INFORMATION_ICON = "information"

OUTCOME_UNAVAILABLE = "unavailable"
OUTCOME_REFUSED = "refused"
OUTCOME_CANCELLED = "cancelled"
OUTCOME_PHRASE_MISMATCH = "phrase_mismatch"
OUTCOME_DISPATCHED = "dispatched"
NO_OUTCOME: Optional[str] = None

RESET_OUTCOME_APPLIED = "applied"
RESET_OUTCOME_NOTHING = "nothing"
RESET_OUTCOME_FAILED = "failed"
RESET_OUTCOME_UNSUPPORTED = "unsupported"

TARGET_ASSET_FIELD = "target_asset"
EXCHANGE_ID_FIELD = "exchange_id"
TARGET_BALANCE_FIELD = "target_balance"
LIVE_TARGET_ATTRIBUTE = "_target_balance"
ANCHOR_TARGET_ATTRIBUTE = "_anchor_target_balance"
SURPLUS_ATTRIBUTE = "_surplus_past_cap_usd"
BUDGET_ATTRIBUTE = "cycle_growth_cap_usd"
CONSUMED_ATTRIBUTE = "_fold_cycle_cap_consumed"
TRANCHES_ATTRIBUTE = "_fold_tranches"
RESET_BREAKER_METHOD = "reset_circuit_breaker"

FLOAT_SAFE_INT = 2**1023
DESPAWN_FIELD = "tranche_despawn_days"
DESPAWN_OFF = 0
#: The Open Position At control, which writes ``BotConfig.whole_unit_opening_units``.
WHOLE_UNIT_CONTROL = "whole_unit_open_units"

#: The Hunger rows' words, which the Qt tab and the React page both draw.
HUNGER_SWITCH_TEXT = "Hunger (idle candles ease the TA floor)"
HUNGER_PACE_LABEL = "Hunger Pace:"
#: The Accumulation Shadow row's words, which the Qt tab and the React page both draw.
SHADOW_SWITCH_TEXT = "Accumulation Shadow (holds a bearish scrum's buy-back gains)"
HUNGER_PACE_SUFFIX = " candles"
#: What the Hunger Pace box draws while ``hunger_pace`` reads ``HUNGER_PACE_NONE``.
HUNGER_PACE_NONE_TEXT: str = ABSENT_CELL_TEXT

#: The row tooltips, read from ``SETTINGS_TAB_DESCRIPTIONS``, the dict the Qt tabs read.
TOOLTIPS = dict(SETTINGS_TAB_DESCRIPTIONS)
TOOLTIPS["cb_reset_all_btn"] += " Hold SHIFT to clear every bot."
TOOLTIPS[CONTRACT_LEVERAGE_CONTROL] = "Set on the venue before each contract order."
TOOLTIPS[MARGIN_MODE_CONTROL] = (
    "Isolated keeps this position's collateral apart. Cross shares the account's "
    "collateral across positions."
)
TOOLTIPS[LEVERAGE_OVERRIDE_CONTROL] = (
    "Lets a bot whose TA Timeframe is 5m or shorter take the Leverage above 1x."
)
TOOLTIPS[VENUE_LEVERAGE_ROW] = (
    "This venue's order names no leverage, so the venue's own setting applies. Each "
    "order is sized from this bot's money."
)
TOOLTIPS[VENUE_MARGIN_ROW] = (
    "This venue's order names no margin mode, so the venue's own setting applies."
)


def as_finite_float(value: Any) -> Optional[float]:
    """`value` as a float when it is exactly int or float and finite.

    Reads `as_finite_float` in `src.trading.container.config`.
    """
    from ...trading.container.config import as_finite_float as admitted

    return admitted(value)


def despawn_days(config: Any) -> int:
    """The tranche despawn threshold in whole days, 0 meaning off.

    Reads `despawn_threshold_days` in `src.trading.container.config`.
    """
    from ...trading.container.config import despawn_threshold_days as armed

    return armed(config)


def style_for(color: Optional[str]) -> str:
    """One colour rule, or no rule at all where the row sets none."""
    if color is None:
        return NO_STYLE
    return STYLE_FORMAT.format(color=color)


def index_of_data(items: Any, wanted: Any) -> int:
    """Where `wanted` sits among the items' data values, -1 when absent."""
    for at, pair in enumerate(items):
        if pair[1] == wanted:
            return at
    return NO_MATCH_INDEX


def index_of_text(texts: Any, wanted: Any) -> int:
    """Where `wanted` sits among the items' texts, -1 when absent."""
    for at, text in enumerate(texts):
        if text == wanted:
            return at
    return NO_MATCH_INDEX


def combo_index(items: Any, wanted: Any) -> int:
    """The index a data-carrying combo lands on, staying at 0 when absent."""
    at = index_of_data(items, wanted)
    return at if at >= FIRST_INDEX else FIRST_INDEX


def timeframe_index(timeframes: Any, wanted: Any) -> int:
    """Where the TA timeframe combo lands.

    The saved timeframe when this exchange still offers it, else the
    one-hour entry, else the first entry.
    """
    at = index_of_text(timeframes, wanted)
    if at >= FIRST_INDEX:
        return at
    fallback = index_of_text(timeframes, TIMEFRAME_FALLBACK_CHOICE)
    return fallback if fallback >= FIRST_INDEX else FIRST_INDEX


def denom_units_text(units: float) -> str:
    """The unit figure of one cross-pair row, at the width its size needs."""
    if units >= DENOM_WHOLE_UNIT:
        return DENOM_WHOLE_FORMAT.format(units=units)
    if units >= DENOM_SMALL_UNIT:
        return DENOM_SMALL_FORMAT.format(units=units)
    return DENOM_TINY_FORMAT.format(units=units)


def denom_row(
    quote: str,
    target_usd: float,
    quote_usd: float,
    pair_pct_24h: float,
    usd_pair_pct_24h: float,
) -> list:
    """One cross-pair row as its text and its colour.

    Grey and a waiting line while the quote rate is not yet known. Green
    above a tenth of a percent of divergence, red below minus that, grey
    inside the band.
    """
    if quote_usd <= 0:
        return [DENOM_PENDING, GREY_COLOR]
    units = target_usd / quote_usd
    delta = pair_pct_24h - usd_pair_pct_24h
    if abs(delta) < DENOM_FLAT_BAND_PCT:
        color = GREY_COLOR
        sign = DENOM_NO_SIGN
    elif delta > 0:
        color = SUCCESS_COLOR
        sign = DENOM_POSITIVE_SIGN
    else:
        color = ERROR_COLOR
        sign = DENOM_NO_SIGN
    text = DENOM_ROW_FORMAT.format(
        units=denom_units_text(units), quote=quote, sign=sign, delta=delta
    )
    return [text, color]


def compound_text(live: float, anchor: float, accrued: float) -> str:
    """The live-target line, saying so plainly when nothing has accrued."""
    if abs(accrued) < COMPOUND_FLAT_EPSILON:
        return COMPOUND_FLAT_FORMAT.format(live=live, anchor=anchor)
    return COMPOUND_TEXT_FORMAT.format(live=live, anchor=anchor, accrued=accrued)


def compound_color(accrued: float) -> str:
    """Amber while the target has never compounded, green once it has."""
    if abs(accrued) < COMPOUND_FLAT_EPSILON:
        return AMBER_COLOR
    return SUCCESS_COLOR


def surplus_color(surplus: float) -> Optional[str]:
    """Amber while surplus is parked above the cap, no colour at zero."""
    return AMBER_COLOR if surplus > SURPLUS_HOT_EPSILON else None


def over_cap_usd(tranches: Any, budget: float) -> list:
    """The dollars of every fold tranche larger than the whole cycle budget.

    Empty while the budget is zero, because nothing can exceed a budget
    that is not set.
    """
    found = []
    for tranche in tranches:
        if not isinstance(tranche, dict):
            continue
        if budget <= 0:
            continue
        usd = float(tranche.get(TRANCHE_USD_KEY, TRANCHE_USD_DEFAULT) or 0)
        if usd > budget:
            found.append(usd)
    return found


def confirm_prompt(symbol: Any, bot_id: Any) -> str:
    """The question the operator answers before the position is sold."""
    return CONFIRM_PROMPT_FORMAT.format(symbol=symbol, bot_id=bot_id)


def fleet_reset_question(bots: Any, held: Any) -> str:
    """The question SHIFT on Reset All Breakers asks before it clears every bot."""
    return FLEET_RESET_FORMAT.format(bots=bots, held=held)


def dispatched_text(bot_id: Any) -> str:
    """The line shown once the self-destruct is handed to its loop."""
    return DISPATCHED_TEXT_FORMAT.format(bot_id=bot_id)


def message_box(icon: str, title: str, text: str) -> dict:
    """One message box the tab raises, as plain values."""
    return {"icon": icon, "title": title, "text": text}


def unavailable_box() -> dict:
    """The box shown when this bot type has no self-destruct."""
    return message_box(WARNING_ICON, UNAVAILABLE_TITLE, UNAVAILABLE_TEXT)


def refused_box(reason: Any) -> dict:
    """The box shown when ``order_hold_reason`` holds the press."""
    return message_box(
        WARNING_ICON, REFUSED_TITLE, REFUSED_FORMAT.format(reason=reason)
    )


def cancelled_box() -> dict:
    """The box shown when the typed phrase did not match."""
    return message_box(INFORMATION_ICON, CANCELLED_TITLE, CANCELLED_TEXT)


def dispatched_box(bot_id: Any) -> dict:
    """The box shown once the self-destruct is on its way."""
    return message_box(INFORMATION_ICON, DISPATCHED_TITLE, dispatched_text(bot_id))


BARE_READING = "bare"
INT_READING = "int"
FLOAT_READING = "float"
FLOAT_OR_ZERO_READING = "float_or_zero"
FLOAT_OR_DEFAULT_READING = "float_or_default"
DESPAWN_READING = "despawn_days"
ADMITTED_READING = "admitted"
HUNGER_SWITCH_READING = "hunger_switch"
HUNGER_PACE_READING = "hunger_pace"
SHADOW_SWITCH_READING = "shadow_switch"
WHOLE_UNIT_READING = "whole_unit_opening"
CONTRACT_LEVERAGE_READING = "contract_leverage"
CONTRACT_MARGIN_READING = "contract_margin_mode"
LEVERAGE_OVERRIDE_READING = "leverage_override"

#: What a dollar box draws in place of a stored figure `as_box_figure`
#: refuses. The dash the indicator panel's absent cells draw, so one
#: unreadable figure says so the one way the platform has always said it.
REFUSED_FIGURE_TEXT: str = ABSENT_CELL_TEXT

#: The colour a refused dollar box prints its dash in.
REFUSED_FIGURE_COLOR: str = ds.TEXT_MUTED

REFUSED_FIGURE_TOOLTIP = (
    "Stored {label} is unusable, so {dash} shows. Type a figure; Apply skips it "
    "until then."
)

REFUSED_FIGURE_LOG = "Bot %s: stored %s is not a figure the box can hold (%r)"


SPECIAL_VALUE_KEY = "special_value_text"


def refused_spec(spec: dict, refused: Any) -> dict:
    """`spec` as the page receives it, carrying the dash when it was refused.

    A control named in `refused` is at the bottom of its own span, which is
    where `special_value_text` draws, so the React page prints the dash the Qt
    box prints and neither draws a figure nobody stored.
    """
    copied = dict(spec)
    if str(spec.get("name")) in (refused or {}):
        copied[SPECIAL_VALUE_KEY] = REFUSED_FIGURE_TEXT
    return copied


def drawn_spec(spec: dict, model: Any) -> dict:
    """``spec`` as one bot's page receives it, with its read sizes or its ``leverage_top`` put in."""
    if spec["reading"] == READ_TIMEFRAME_READING:
        return {**spec, "items": list(model.read_timeframe_items)}
    if spec["name"] == CONTRACT_LEVERAGE_CONTROL:
        return {**spec, "range": (spec["range"][0], model.leverage_top)}
    return spec


def drawn_range_spec(spec: dict, drawn: Any) -> dict:
    """``spec`` with the range the ``drawn`` payload gave its name, else ``spec`` as declared."""
    held = drawn.get("control_specs") if isinstance(drawn, dict) else None
    for one in held or ():
        if isinstance(one, dict) and one.get("name") == spec["name"]:
            low, high = one.get("range") or spec["range"]
            return {**spec, "range": (low, high)}
    return spec


def refused_figure_tooltip(spec: dict) -> str:
    """The sentence a refused dollar box shows in place of its own description."""
    label = str(spec.get("row_label") or spec.get("field") or "").rstrip(":")
    return REFUSED_FIGURE_TOOLTIP.format(label=label, dash=REFUSED_FIGURE_TEXT)


def admitted_figure(config: Any, spec: dict) -> Optional[float]:
    """The stored figure one bounded control may hold, or None for one it may not.

    Reads `spec`'s field off `config` through `as_box_figure`, the one
    admission the bot's own money path uses, so the figure the Qt box holds
    and the figure the React page draws are decided by the same rule.
    """
    from ...trading.container.config import as_box_figure

    field = str(spec["field"])
    raw = getattr(config, field, None)
    low, high = spec["range"]
    return as_box_figure(raw, low, high)


def read_config_field(config: Any, field: str, default: Any, no_default: bool) -> Any:
    """`field` off `config`, with `default` unless `no_default` refuses one.

    `read_number` and `LiveSettingsTabModel._read_control` both seed a drawn
    row through this, so one row cannot be read two ways.
    """
    return getattr(config, field) if no_default else getattr(config, field, default)


def read_number(
    config: Any, field: str, default: Any, kind: str, no_default: bool = False
) -> Any:
    """The value one numeric control is seeded with, coerced as it is.

    Reproduces what the shipped tab does, coercion for coercion, so a
    stored value that fails on one side fails on the other with the same
    type of refusal. `no_default` reads the field as a plain attribute,
    which is what the shipped tab does where it names no fallback.
    """
    if kind == DESPAWN_READING:
        return despawn_days(config)
    if kind == HUNGER_PACE_READING:
        return hunger_pace(config)
    if kind == WHOLE_UNIT_READING:
        from ...trading.container.config import whole_unit_opening_units

        return whole_unit_opening_units(config)
    if kind == CONTRACT_LEVERAGE_READING:
        return stored_contract_leverage(config)
    raw = read_config_field(config, field, default, no_default)
    if kind == BARE_READING:
        return raw
    if kind == INT_READING:
        return int(raw)
    if kind == FLOAT_READING:
        return float(raw)
    if kind == FLOAT_OR_ZERO_READING:
        return float(raw) if raw else 0.0
    return float(raw or default)


COMBO_DATA = "combo_data"
COMBO_TEXT = "combo_text"
CHECK = "check"
DOUBLE_SPIN = "double_spin"
SPIN = "spin"
LINE = "line"
BUTTON = "button"

BOOL_READING = "bool"
TEXT_READING = "text"
TIMEFRAME_READING = "timeframe"
#: A ``COMBO_TEXT`` box listing ``read_timeframes`` of the bot's TA timeframe.
READ_TIMEFRAME_READING = "read_timeframe"

MODE_GROUP = "mode"
SCRUM_GROUP = "scrum"
ADVANCED_GROUP = "advanced"
HEDGE_GROUP = "hedge"
BREAKER_GROUP = "breaker"
DANGER_GROUP = "danger"
RISK_GROUP = "risk"
GATES_GROUP = "gates"
EXTRACTOR_GROUP = "extractor"

NO_ROW_LABEL: Optional[str] = None
NO_FIELD: Optional[str] = None

SIGNAL_FOR_KIND = {
    COMBO_DATA: "currentIndexChanged",
    COMBO_TEXT: "currentTextChanged",
    CHECK: "toggled",
    DOUBLE_SPIN: "valueChanged",
    SPIN: "valueChanged",
    LINE: "editingFinished",
    BUTTON: "clicked",
}

TIMER_ACTION = "denom_refresh_timer.timeout"
TIMER_HANDLER = "refresh_denom_rows"
RESET_HANDLER = "reset_breakers"
DESTRUCT_HANDLER = "self_destruct"


def credit_spread_choices() -> tuple:
    """The Extractor Credit Spread and log-end drop-down entries, each word beside its ``extractor_credits`` name, then each drop-down's default."""
    from ...trading import extractor_credits as credits

    spread = (
        ("Evenly", credits.SPREAD_EVENLY),
        ("Log", credits.SPREAD_LOG),
        ("Lowest priced", credits.SPREAD_LOWEST),
        ("Highest priced", credits.SPREAD_HIGHEST),
    )
    toward = (
        ("Shrink toward highest", credits.TOWARD_HIGHEST),
        ("Shrink toward lowest", credits.TOWARD_LOWEST),
    )
    return spread, toward, credits.DEFAULT_SPREAD_MODE, credits.DEFAULT_LOG_DIRECTION


#: The two Extractor Credit drop-downs a Live bot's Settings tab draws, in both builds.
(
    CREDIT_SPREAD_ITEMS,
    CREDIT_TOWARD_ITEMS,
    CREDIT_SPREAD_DEFAULT,
    CREDIT_TOWARD_DEFAULT,
) = credit_spread_choices()

#: The ``CONTROL_SPECS`` names of the two Extractor Credit drop-downs, in their drawn order.
CREDIT_SPREAD_CONTROLS = ("extractor_credit_spread", "extractor_credit_log_toward")

CONTROL_SPECS = (
    {
        "name": "vis",
        "kind": COMBO_DATA,
        "group": MODE_GROUP,
        "row_label": "Order Visibility:",
        "field": "visibility",
        "reading": BARE_READING,
        "default": None,
        "no_default": True,
        "items": VISIBILITY_ITEMS,
    },
    {
        "name": "stack_mode",
        "kind": CHECK,
        "group": MODE_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": SETTINGS_TAB_DESCRIPTIONS["stack_mode"],
        "field": "stack_mode",
        "reading": BARE_READING,
        "default": False,
    },
    {
        "name": "split_distance",
        "kind": DOUBLE_SPIN,
        "group": MODE_GROUP,
        "row_label": "Split Distance:",
        "field": "split_distance",
        "reading": BARE_READING,
        "default": 1.0,
        "range": (0.1, 20.0),
        "decimals": 2,
        "suffix": " %",
    },
    {
        "name": "stack_count",
        "kind": SPIN,
        "group": MODE_GROUP,
        "row_label": "Tranche Count:",
        "field": "stack_tranche_count_target",
        "reading": INT_READING,
        "default": 3,
        "range": (2, 20),
    },
    {
        "name": "stack_spacing",
        "kind": COMBO_DATA,
        "group": MODE_GROUP,
        "row_label": "Spacing:",
        "field": "stack_spacing_mode",
        "reading": BARE_READING,
        "default": SPACING_DEFAULT,
        "items": SPACING_ITEMS,
    },
    {
        "name": "extractor_credit_spread",
        "kind": COMBO_DATA,
        "group": MODE_GROUP,
        "row_label": "Extractor Credit Spread:",
        "field": "extractor_credit_spread",
        "reading": BARE_READING,
        "default": CREDIT_SPREAD_DEFAULT,
        "items": CREDIT_SPREAD_ITEMS,
        "extractor_credit_only": True,
    },
    {
        "name": "extractor_credit_log_toward",
        "kind": COMBO_DATA,
        "group": MODE_GROUP,
        "row_label": "Log Spread:",
        "field": "extractor_credit_log_toward",
        "reading": BARE_READING,
        "default": CREDIT_TOWARD_DEFAULT,
        "items": CREDIT_TOWARD_ITEMS,
        "extractor_credit_only": True,
    },
    {
        "name": "scrum_interval",
        "kind": DOUBLE_SPIN,
        "group": SCRUM_GROUP,
        "row_label": "Opposing Trade Interval:",
        "field": "scrumming_interval_pct",
        "reading": BARE_READING,
        "default": None,
        "no_default": True,
        "range": (0.1, 20.0),
        "decimals": 2,
        "suffix": " %",
    },
    {
        "name": "bb_tol",
        "kind": DOUBLE_SPIN,
        "group": SCRUM_GROUP,
        "row_label": "BB Tolerance:",
        "field": "bb_tolerance_pct",
        "reading": BARE_READING,
        "default": None,
        "no_default": True,
        "range": (0.25, 5.0),
        "decimals": 2,
        "suffix": " %",
    },
    {
        "name": "proximity_boost",
        "kind": DOUBLE_SPIN,
        "group": SCRUM_GROUP,
        "row_label": "BB Proximity Boost:",
        "field": "proximity_boost_pct",
        "reading": BARE_READING,
        "default": None,
        "no_default": True,
        "range": BOOST_RANGE,
        "decimals": 2,
        "suffix": " %",
    },
    {
        "name": "landing",
        "kind": SPIN,
        "group": SCRUM_GROUP,
        "row_label": "Landing Strip Candles:",
        "field": "bb_landing_strip_candles",
        "reading": BARE_READING,
        "default": None,
        "no_default": True,
        "range": (2, 10),
    },
    {
        "name": "landing_strip_boost",
        "kind": DOUBLE_SPIN,
        "group": SCRUM_GROUP,
        "row_label": "Landing Strip Boost:",
        "field": "landing_strip_boost_pct",
        "reading": BARE_READING,
        "default": None,
        "no_default": True,
        "range": BOOST_RANGE,
        "decimals": 2,
        "suffix": " %",
    },
    {
        "name": "ta_tf",
        "kind": COMBO_TEXT,
        "group": SCRUM_GROUP,
        "row_label": "TA Timeframe:",
        "field": "ta_timeframe",
        "reading": TIMEFRAME_READING,
        "default": None,
        "no_default": True,
    },
    {
        "name": "target_bal",
        "kind": DOUBLE_SPIN,
        "group": SCRUM_GROUP,
        "row_label": "Target Balance:",
        "field": "target_balance",
        "reading": ADMITTED_READING,
        "default": None,
        "no_default": True,
        "range": (1.0, 1000000.0),
        "decimals": 2,
        "prefix": "$ ",
    },
    {
        "name": "max_entry_px",
        "kind": DOUBLE_SPIN,
        "group": SCRUM_GROUP,
        "row_label": "Max Entry Price:",
        "field": "max_entry_price",
        "reading": FLOAT_OR_ZERO_READING,
        "default": None,
        "range": (0.0, 10_000_000.0),
        "decimals": 8,
        "prefix": "$ ",
    },
    {
        "name": "min_entry_px",
        "kind": DOUBLE_SPIN,
        "group": SCRUM_GROUP,
        "row_label": "Min Entry Price:",
        "field": "min_entry_price",
        "reading": FLOAT_OR_ZERO_READING,
        "default": None,
        "range": (0.0, 10_000_000.0),
        "decimals": 8,
        "prefix": "$ ",
    },
    {
        "name": "trading_fee",
        "kind": DOUBLE_SPIN,
        "group": SCRUM_GROUP,
        "row_label": "Trading Fee %:",
        "field": "trading_fee_pct",
        "reading": FLOAT_OR_DEFAULT_READING,
        "default": 0.6,
        "range": (0.0, 5.0),
        "decimals": 2,
        "suffix": "%",
        "step": 0.05,
    },
    {
        "name": "max_target_growth",
        "kind": DOUBLE_SPIN,
        "group": SCRUM_GROUP,
        "row_label": "Max Target Growth %:",
        "field": "max_target_growth_pct",
        "reading": FLOAT_READING,
        "default": 1.0,
        "range": (0.0, 100.0),
        "decimals": 2,
        "suffix": "%",
        "step": 0.25,
    },
    {
        "name": "profit_folding_active",
        "kind": CHECK,
        "group": SCRUM_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": "Profit Folding Active",
        "field": "profit_folding_active",
        "reading": BOOL_READING,
        "default": True,
    },
    {
        "name": "scrum_read_timeframe",
        "kind": COMBO_TEXT,
        "group": ADVANCED_GROUP,
        "row_label": "Read Rate:",
        "field": "scrum_read_timeframe",
        "reading": READ_TIMEFRAME_READING,
        "default": None,
        "no_default": True,
    },
    {
        "name": "band_travel",
        "kind": SPIN,
        "group": ADVANCED_GROUP,
        "row_label": "Band Travel:",
        "field": "band_travel_pct",
        "reading": INT_READING,
        "default": None,
        "no_default": True,
        "range": (0, 100),
        "suffix": " %",
    },
    {
        "name": "tranche_despawn_days",
        "kind": SPIN,
        "group": ADVANCED_GROUP,
        "row_label": "Tranche Despawn Timer:",
        "field": DESPAWN_FIELD,
        "reading": DESPAWN_READING,
        "default": DESPAWN_OFF,
        "range": (0, 365),
        "suffix": " days",
        "special_value_text": "Off",
    },
    {
        "name": "hedge_active",
        "kind": CHECK,
        "group": HEDGE_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": "Hedge Rebalance Active",
        "field": "hedge_rebalance_active",
        "reading": BOOL_READING,
        "default": None,
        "no_default": True,
    },
    {
        "name": "hedge_balance",
        "kind": DOUBLE_SPIN,
        "group": HEDGE_GROUP,
        "row_label": "Hedge Balance:",
        "field": "hedge_balance",
        "reading": ADMITTED_READING,
        "default": None,
        "no_default": True,
        "range": (0.0, 999999999.0),
        "decimals": 2,
        "prefix": "$ ",
    },
    {
        "name": "cb_soft_pct",
        "kind": DOUBLE_SPIN,
        "group": BREAKER_GROUP,
        "row_label": "Soft CB Threshold:",
        "field": "circuit_breaker_soft_pct",
        "reading": FLOAT_READING,
        "default": 25.0,
        "range": (0.0, 100.0),
        "decimals": 1,
        "suffix": " %",
    },
    {
        "name": "cb_hard_pct",
        "kind": DOUBLE_SPIN,
        "group": BREAKER_GROUP,
        "row_label": "Hard CB Threshold:",
        "field": "circuit_breaker_hard_pct",
        "reading": FLOAT_READING,
        "default": 35.0,
        "range": (0.0, 100.0),
        "decimals": 1,
        "suffix": " %",
    },
    {
        "name": "cb_cooldown",
        "kind": SPIN,
        "group": BREAKER_GROUP,
        "row_label": "Soft CB Cooldown:",
        "field": "circuit_breaker_cooldown_candles",
        "reading": INT_READING,
        "default": 3,
        "range": (1, 100),
    },
    {
        "name": "max_cartridge_pct",
        "kind": DOUBLE_SPIN,
        "group": BREAKER_GROUP,
        "row_label": "Max Cartridge Size:",
        "field": "max_cartridge_size_pct",
        "reading": FLOAT_READING,
        "default": 10.0,
        "range": (0.0, 200.0),
        "decimals": 1,
        "suffix": " %",
    },
    {
        "name": "cartridge_boost",
        "kind": DOUBLE_SPIN,
        "group": BREAKER_GROUP,
        "row_label": "Cartridge Boost:",
        "field": "cartridge_boost_pct",
        "reading": BARE_READING,
        "default": None,
        "no_default": True,
        "range": BOOST_RANGE,
        "decimals": 2,
        "suffix": " %",
    },
    {
        "name": "cartridge_smart_chk",
        "kind": CHECK,
        "group": BREAKER_GROUP,
        "row_label": "Smart Cartridge:",
        "text": "Calibrate to BB range",
        "field": "max_cartridge_smart",
        "reading": BOOL_READING,
        "default": False,
    },
    {
        "name": "cartridge_smart_ceiling",
        "kind": DOUBLE_SPIN,
        "group": BREAKER_GROUP,
        "row_label": "Smart Ceiling:",
        "field": "max_cartridge_smart_ceiling_pct",
        "reading": FLOAT_READING,
        "default": 30.0,
        "range": (1.0, 100.0),
        "decimals": 1,
        "suffix": " %",
    },
    {
        "name": "ceiling_enabled",
        "kind": CHECK,
        "group": RISK_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": "Enable Position Ceiling",
        "field": "position_ceiling_enabled",
        "reading": BOOL_READING,
        "default": False,
    },
    {
        "name": "ceiling_mult",
        "kind": DOUBLE_SPIN,
        "group": RISK_GROUP,
        "row_label": "Ceiling Multiple:",
        "field": "position_ceiling_multiple",
        "reading": FLOAT_READING,
        "default": POSITION_CEILING_MULTIPLE_DEFAULT,
        "range": (CEILING_MULTIPLE_MIN, CEILING_MULTIPLE_MAX),
        "decimals": 1,
        "suffix": "x anchor",
        "step": 0.5,
    },
    {
        "name": "deto_enabled",
        "kind": CHECK,
        "group": RISK_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": "Enable Detonation (auto-harvest on bullish TF)",
        "field": "detonation_enabled",
        "reading": BOOL_READING,
        "default": False,
    },
    {
        "name": "deto_tf",
        "kind": COMBO_TEXT,
        "group": RISK_GROUP,
        "row_label": "Detonation TF:",
        "field": "detonation_timeframe",
        "reading": TEXT_READING,
        "default": DETONATION_TF_DEFAULT,
        "items": DETONATION_ITEMS,
    },
    {
        "name": "deto_conf",
        "kind": DOUBLE_SPIN,
        "group": RISK_GROUP,
        "row_label": "Min Confidence:",
        "field": "detonation_confidence_min",
        "reading": FLOAT_READING,
        "default": DETONATION_CONFIDENCE_MIN_DEFAULT,
        "range": (DETONATION_BAR_MIN, DETONATION_BAR_MAX),
        "decimals": 2,
        "step": 0.05,
    },
    {
        "name": WHOLE_UNIT_CONTROL,
        "kind": SPIN,
        "group": RISK_GROUP,
        "row_label": "Open Position At:",
        "field": "whole_unit_opening_units",
        "reading": WHOLE_UNIT_READING,
        "default": None,
        "no_default": True,
        "range": (0, 1000),
        "suffix": " units",
    },
    {
        "name": "expiry_action",
        "kind": COMBO_DATA,
        "group": RISK_GROUP,
        "row_label": "Expiry Close:",
        "field": "expiry_close_action",
        "reading": BARE_READING,
        "default": EXPIRY_CLOSE_DEFAULT,
        "items": EXPIRY_CLOSE_ITEMS,
    },
    {
        "name": "expiry_lead_mode",
        "kind": COMBO_DATA,
        "group": RISK_GROUP,
        "row_label": "Expiry Lead Mode:",
        "field": "expiry_lead_mode",
        "reading": BARE_READING,
        "default": EXPIRY_LEAD_MODE_DEFAULT,
        "items": EXPIRY_LEAD_ITEMS,
    },
    {
        "name": "expiry_lead_fraction",
        "kind": DOUBLE_SPIN,
        "group": RISK_GROUP,
        "row_label": "Lead Fraction:",
        "field": "expiry_lead_fraction",
        "reading": FLOAT_READING,
        "default": EXPIRY_LEAD_FRACTION_DEFAULT,
        "range": (0.00, 1.00),
        "decimals": 2,
        "step": 0.05,
    },
    {
        "name": "expiry_lead_days",
        "kind": DOUBLE_SPIN,
        "group": RISK_GROUP,
        "row_label": "Lead Days:",
        "field": "expiry_lead_days",
        "reading": FLOAT_READING,
        "default": EXPIRY_LEAD_DAYS_DEFAULT,
        "range": (0.0, 36500.0),
        "decimals": 1,
        "step": 1.0,
        "suffix": " days",
    },
    {
        "name": "expiry_horizon",
        "kind": DOUBLE_SPIN,
        "group": RISK_GROUP,
        "row_label": "Expiry Horizon:",
        "field": "expiry_horizon_days",
        "reading": FLOAT_READING,
        "default": EXPIRY_HORIZON_DAYS_DEFAULT,
        "range": (0.0, 36500.0),
        "decimals": 1,
        "step": 30.0,
        "suffix": " days",
    },
    {
        "name": CONTRACT_LEVERAGE_CONTROL,
        "kind": SPIN,
        "group": RISK_GROUP,
        "row_label": "Leverage:",
        "field": "contract_leverage",
        "reading": CONTRACT_LEVERAGE_READING,
        "default": CONSERVATIVE_LEVERAGE,
        "range": LEVERAGE_SPAN,
        "suffix": "x",
    },
    {
        "name": MARGIN_MODE_CONTROL,
        "kind": COMBO_DATA,
        "group": RISK_GROUP,
        "row_label": "Margin Mode:",
        "field": "contract_margin_mode",
        "reading": CONTRACT_MARGIN_READING,
        "default": MARGIN_ISOLATED,
        "items": MARGIN_MODE_ITEMS,
    },
    {
        "name": LEVERAGE_OVERRIDE_CONTROL,
        "kind": CHECK,
        "group": RISK_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": LEVERAGE_OVERRIDE_TEXT,
        "field": "leverage_override",
        "reading": LEVERAGE_OVERRIDE_READING,
        "default": False,
    },
    {
        "name": "gate_scrum_ta",
        "kind": CHECK,
        "group": GATES_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": "SCRUM requires bullish TA",
        "field": "scrum_require_ta_bullish",
        "reading": BOOL_READING,
        "default": True,
    },
    {
        "name": "gate_scrum_uptrend",
        "kind": CHECK,
        "group": GATES_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": "SCRUM holds in sustained uptrend",
        "field": "scrum_hold_in_uptrend",
        "reading": BOOL_READING,
        "default": True,
    },
    {
        "name": "gate_scrum_htf",
        "kind": CHECK,
        "group": GATES_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": "SCRUM defers to higher-TF bullish",
        "field": "scrum_defer_to_htf",
        "reading": BOOL_READING,
        "default": True,
    },
    {
        "name": "gate_fold_ta",
        "kind": CHECK,
        "group": GATES_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": "FOLD requires bearish TA",
        "field": "fold_require_ta_bearish",
        "reading": BOOL_READING,
        "default": True,
    },
    {
        "name": "gate_fold_htf",
        "kind": CHECK,
        "group": GATES_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": "FOLD defers to higher-TF bearish",
        "field": "fold_defer_to_htf",
        "reading": BOOL_READING,
        "default": True,
    },
    {
        "name": "hunger_enabled",
        "kind": CHECK,
        "group": GATES_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": HUNGER_SWITCH_TEXT,
        "field": "hunger_enabled",
        "reading": HUNGER_SWITCH_READING,
        "default": False,
    },
    {
        "name": "hunger_pace",
        "kind": SPIN,
        "group": GATES_GROUP,
        "row_label": HUNGER_PACE_LABEL,
        "field": "hunger_pace_candles",
        "reading": HUNGER_PACE_READING,
        "default": HUNGER_PACE_NONE,
        "range": (HUNGER_PACE_NONE, HUNGER_PACE_MAX_CANDLES),
        "suffix": HUNGER_PACE_SUFFIX,
        "special_value_text": HUNGER_PACE_NONE_TEXT,
    },
    {
        "name": "shadow_enabled",
        "kind": CHECK,
        "group": GATES_GROUP,
        "row_label": NO_ROW_LABEL,
        "text": SHADOW_SWITCH_TEXT,
        "field": "shadow_enabled",
        "reading": SHADOW_SWITCH_READING,
        "default": False,
        "shadow_only": True,
    },
    {
        "name": "ext_chunk_size",
        "kind": DOUBLE_SPIN,
        "group": EXTRACTOR_GROUP,
        "row_label": "Chunk size (USD):",
        "field": "extractor_chunk_size_usd",
        "reading": FLOAT_READING,
        "default": 100.0,
        "range": (10.0, 10_000_000.0),
        "decimals": 2,
        "prefix": "$",
    },
    {
        "name": "ext_artillery_size",
        "kind": DOUBLE_SPIN,
        "group": EXTRACTOR_GROUP,
        "row_label": "Artillery size (USD):",
        "field": "extractor_artillery_size_usd",
        "reading": FLOAT_READING,
        "default": 5.0,
        "range": (0.5, 100_000.0),
        "decimals": 2,
        "prefix": "$",
    },
    {
        "name": "ext_scan_top_n",
        "kind": SPIN,
        "group": EXTRACTOR_GROUP,
        "row_label": "Watch list top-N:",
        "field": "extractor_scan_top_n",
        "reading": INT_READING,
        "default": 8,
        "range": (5, 10),
    },
    {
        "name": "ext_scan_refresh",
        "kind": SPIN,
        "group": EXTRACTOR_GROUP,
        "row_label": "Watch list refresh:",
        "field": "extractor_scan_refresh_candles",
        "reading": INT_READING,
        "default": 60,
        "range": (10, 240),
        "suffix": " candles",
    },
    {
        "name": "ext_exit_pct",
        "kind": DOUBLE_SPIN,
        "group": EXTRACTOR_GROUP,
        "row_label": "Exit %:",
        "field": "extractor_exit_pct",
        "reading": FLOAT_READING,
        "default": 100.0,
        "range": (10.0, 100.0),
        "decimals": 1,
        "suffix": " %",
    },
)

CONTROL_NAMES = tuple(spec["name"] for spec in CONTROL_SPECS)

#: The groups ``build`` draws, in the shipped order.
GROUP_ORDER = (
    MODE_GROUP,
    SCRUM_GROUP,
    ADVANCED_GROUP,
    HEDGE_GROUP,
    BREAKER_GROUP,
    DANGER_GROUP,
    RISK_GROUP,
    GATES_GROUP,
    EXTRACTOR_GROUP,
)

#: The groups a Scrumming bot draws for their buttons as well as their rows.
SCRUMMING_BUTTON_GROUPS = (BREAKER_GROUP, DANGER_GROUP)

#: The Risk Controls rows ``build`` and ``SettingsTabMixin`` draw only while
#: ``bot_market_expires`` answers True.
EXPIRY_CONTROL_NAMES = (
    "expiry_action",
    "expiry_lead_mode",
    "expiry_lead_fraction",
    "expiry_lead_days",
    "expiry_horizon",
)


def bot_market_expires(bot: Any) -> bool:
    """True while ``bot`` answers ``market_expires`` with True, and False for a
    ``bot`` carrying no such method."""
    asked = getattr(bot, "market_expires", None)
    return bool(asked()) if callable(asked) else False


def bot_variant_name(bot: Any) -> str:
    """The variant ``bot`` answers through ``bot_variant``, else ``bot_variants.bot_variant`` of its config's mode and sector."""
    from ...trading.bot_variants import bot_variant
    from ...trading.scrumming.sizing import quote_rate

    asked = getattr(bot, "bot_variant", None)
    held = str(asked() or "") if callable(asked) else ""
    if held:
        return held
    config = getattr(bot, "config", None)
    return bot_variant(
        getattr(config, "mode", ""),
        str(getattr(config, "asset_class", "") or ""),
        rate=quote_rate(getattr(config, "symbol", ""), None),
    )


#: The rows an Extractor's engine reads beside its own group.
EXTRACTOR_READ_CONTROLS = ("trading_fee",)


def control_owners(spec: dict) -> frozenset:
    """The variants owning one ``CONTROL_SPECS`` row, read from ``bot_variants``."""
    from ...trading.bot_variants import (
        EVERY_VARIANT,
        ITEM_OWNERS,
        OPEN_POSITION_AT,
        SCRUMMING_VARIANTS,
        VARIANT_EXTRACTOR,
    )

    if spec["group"] == EXTRACTOR_GROUP:
        return frozenset({VARIANT_EXTRACTOR})
    if spec["name"] == WHOLE_UNIT_CONTROL:
        return ITEM_OWNERS[OPEN_POSITION_AT]
    if spec["name"] in EXTRACTOR_READ_CONTROLS:
        return EVERY_VARIANT
    return SCRUMMING_VARIANTS


#: The title the settings group carries, naming the bot's variant.
SETTINGS_GROUP_TITLE_FORMAT = "{variant} Settings"


def reading_kinds() -> dict:
    """How each numeric control admits the value stored for it.

    ``bare`` hands the stored value to the control untouched. The rest
    name the coercion the shipped tab applies before it does.
    """
    return {
        spec["field"]: spec["reading"]
        for spec in CONTROL_SPECS
        if spec["kind"] in (DOUBLE_SPIN, SPIN)
    }


def bare_number_fields() -> tuple:
    """The stored numbers this tab hands to a control with no coercion."""
    return tuple(
        spec["field"]
        for spec in CONTROL_SPECS
        if spec["kind"] in (DOUBLE_SPIN, SPIN) and spec["reading"] == BARE_READING
    )


def spec_for(name: str) -> dict:
    """The one control spec carrying `name`."""
    for spec in CONTROL_SPECS:
        if spec["name"] == name:
            return spec
    raise KeyError(name)


def _admitted_choice(spec: dict, raw: Any, timeframes: Any) -> tuple:
    """Return ``(True, item)`` for row ``raw`` of the list ``spec`` draws, the
    data for a ``COMBO_DATA`` box."""
    items = list(spec.get("items") or timeframes or ())
    at = as_whole_count(raw)
    if at is None or not 0 <= at < len(items):
        return (False, None)
    chosen = items[at]
    return (True, chosen[1] if spec["kind"] == COMBO_DATA else chosen)


def _admitted_number(spec: dict, raw: Any) -> tuple:
    """Return ``(True, raw)`` inside ``spec``'s range, whole for a ``SPIN`` box and
    rounded to its decimals otherwise."""
    low, high = spec["range"]
    read = as_box_figure(raw, low, high)
    if read is None:
        return (False, None)
    if spec["kind"] == SPIN:
        whole = as_whole_count(raw)
        return (False, None) if whole is None else (True, whole)
    return (True, round(read, int(spec.get("decimals", 2))))


def admitted_edit(name: str, raw: Any, drawn: Any = None) -> tuple:
    """Return ``(True, value)`` for a page edit of control ``name`` that its Qt
    control could hold, given the ``drawn`` Settings payload."""
    try:
        spec = spec_for(name)
    except KeyError:
        return (False, None)
    kind = spec["kind"]
    if kind == CHECK:
        return (True, raw) if type(raw) is bool else (False, None)
    if kind in (COMBO_DATA, COMBO_TEXT):
        bag = drawn if isinstance(drawn, dict) else {}
        listed = (
            "read_timeframe_items"
            if spec["reading"] == READ_TIMEFRAME_READING
            else "timeframe_items"
        )
        return _admitted_choice(spec, raw, bag.get(listed))
    if kind in (SPIN, DOUBLE_SPIN):
        return _admitted_number(drawn_range_spec(spec, drawn), raw)
    if kind == LINE and isinstance(raw, str):
        return (True, raw)
    return (False, None)


def actions() -> dict:
    """Every signal the tab connects, and what each one runs."""
    wired = {}
    for spec in CONTROL_SPECS:
        signal = SIGNAL_FOR_KIND[spec["kind"]]
        wired[f"{spec['name']}.{signal}"] = spec["field"]
    wired[TIMER_ACTION] = TIMER_HANDLER
    wired[f"cb_reset_all_btn.{SIGNAL_FOR_KIND[BUTTON]}"] = RESET_HANDLER
    wired[f"self_destruct_btn.{SIGNAL_FOR_KIND[BUTTON]}"] = DESTRUCT_HANDLER
    return wired


TIMERS = {"denom_refresh_timer": DENOM_REFRESH_INTERVAL_MS}
TIMERS_STARTED = ("denom_refresh_timer",)
TIMER_DELAYS_MS = (RESET_RESTORE_DELAY_MS,)
THREADS: tuple = ()
BUS_SUBSCRIBES: tuple = ()
BUS_EMITS: tuple = ()
SIGNALS_DECLARED: tuple = ()


BUILD_START = "build.start"
BUILD_INFO = "build.info"
BUILD_GROUP = "build.group"
BUILD_FORM = "build.form"
BUILD_CONTROL = "build.control"
BUILD_ROW = "build.row"
BUILD_COMPOUND = "build.compound"
BUILD_SURPLUS = "build.surplus"
BUILD_BUDGET = "build.budget"
BUILD_OVER_CAP = "build.over_cap"
BUILD_DENOM_ROWS = "build.denom_rows"
BUILD_VENUE_SETTING = "build.venue_setting"
BUILD_TIMER = "build.timer"
BUILD_RESET_BUTTON = "build.reset_button"
BUILD_DANGER = "build.danger"
BUILD_STRETCH = "build.stretch"
BUILD_RETURN = "build.return"
DENOM_START = "denom.start"
DENOM_NO_LABELS = "denom.no_labels"
DENOM_NO_BOT = "denom.no_bot"
DENOM_NO_CONFIG = "denom.no_config"
DENOM_HIDDEN = "denom.hidden"
DENOM_NOT_LISTED_CALL = "denom.not_listed"
DENOM_ROW_CALL = "denom.row"
DENOM_FAILED = "denom.failed"
RESET_START = "reset.start"
RESET_UNSUPPORTED = "reset.unsupported"
RESET_APPLIED = "reset.applied"
RESET_NOTHING = "reset.nothing"
RESET_FAILED = "reset.failed"
RESET_RESTORED = "reset.restored"
DESTRUCT_START = "destruct.start"
DESTRUCT_UNAVAILABLE = "destruct.unavailable"
DESTRUCT_REFUSED = "destruct.refused"
DESTRUCT_PROMPT = "destruct.prompt"
DESTRUCT_CANCELLED = "destruct.cancelled"
DESTRUCT_MISMATCH = "destruct.mismatch"
DESTRUCT_SCHEDULED = "destruct.scheduled"
DESTRUCT_DISPATCHED = "destruct.dispatched"
CHANGED = "changed"

CALL_NAMES = (
    BUILD_START,
    BUILD_INFO,
    BUILD_GROUP,
    BUILD_FORM,
    BUILD_CONTROL,
    BUILD_ROW,
    BUILD_COMPOUND,
    BUILD_SURPLUS,
    BUILD_BUDGET,
    BUILD_OVER_CAP,
    BUILD_DENOM_ROWS,
    BUILD_VENUE_SETTING,
    BUILD_TIMER,
    BUILD_RESET_BUTTON,
    BUILD_DANGER,
    BUILD_STRETCH,
    BUILD_RETURN,
    DENOM_START,
    DENOM_NO_LABELS,
    DENOM_NO_BOT,
    DENOM_NO_CONFIG,
    DENOM_HIDDEN,
    DENOM_NOT_LISTED_CALL,
    DENOM_ROW_CALL,
    DENOM_FAILED,
    RESET_START,
    RESET_UNSUPPORTED,
    RESET_APPLIED,
    RESET_NOTHING,
    RESET_FAILED,
    RESET_RESTORED,
    DESTRUCT_START,
    DESTRUCT_UNAVAILABLE,
    DESTRUCT_REFUSED,
    DESTRUCT_PROMPT,
    DESTRUCT_CANCELLED,
    DESTRUCT_MISMATCH,
    DESTRUCT_SCHEDULED,
    DESTRUCT_DISPATCHED,
    CHANGED,
)

ModelCall = list


class PairSource:
    """One market pair the scout hands back, with its day's move."""

    def __init__(self, pct_24h: Any = 0.0) -> None:
        self.pct_24h = pct_24h


class ScoutSource:
    """The market-pair scout, answering from a plain table of pairs.

    ``pairs`` is keyed by base and quote. A key that is absent answers
    None, which is how the tab's not-listed row is driven.
    """

    def __init__(self, pairs: Any = None, raises: Optional[BaseException] = None):
        self.pairs = dict(pairs or {})
        self.raises = raises
        self.asked: list = []

    def get_pair(self, base: Any, quote: Any, exchange_id: Any = None) -> Any:
        if self.raises is not None:
            raise self.raises
        self.asked.append([base, quote, exchange_id])
        found = self.pairs.get((base, quote))
        return PairSource(found) if found is not None else None


class RateSource:
    """The currency-rate monitor, holding one BTC and one ETH price."""

    def __init__(self, btc_usd: Any = 0.0, eth_usd: Any = 0.0) -> None:
        self.btc_usd = btc_usd
        self.eth_usd = eth_usd

    def snapshot(self) -> "RateSource":
        return self


class LoopSink:
    """Where the self-destruct is handed, and what it records.

    ``schedule`` records the bot id it was given, and raises when the
    caller asked for a failing hand-off.
    """

    def __init__(self, raises: Optional[BaseException] = None) -> None:
        self.raises = raises
        self.scheduled: list = []

    def schedule(self, bot_id: Any) -> int:
        if self.raises is not None:
            raise self.raises
        self.scheduled.append(bot_id)
        return len(self.scheduled)


class BotConfigSource:
    """The bot's config, built from a plain mapping of field to value.

    Every field the tab reads is set as an attribute, so a field left
    out of the mapping is genuinely absent and the tab's own default
    decides. ``mode`` carries a ``value`` the way the shipped enum does.
    """

    def __init__(self, mode: Any = SCRUMMING_MODE, **fields: Any) -> None:
        self.mode = _Mode(mode)
        for name, value in fields.items():
            setattr(self, name, value)


class _Mode:
    """The bot mode, reachable through ``value`` as the shipped enum is."""

    def __init__(self, value: Any) -> None:
        self.value = value


class BotSource:
    """The running bot the tab reads, taken from plain data.

    ``self_destruct`` is present only when ``has_self_destruct`` is
    true, which is how the tab's unavailable path is driven.
    ``reset_circuit_breaker`` records the scope it was asked for and
    raises when the caller asked for a failing reset.
    """

    def __init__(
        self,
        config: Any = None,
        bot_id: Any = None,
        symbol: Any = None,
        live_target: Any = 0.0,
        anchor_target: Any = 0.0,
        surplus: Any = 0.0,
        budget: Any = 0.0,
        consumed: Any = 0.0,
        tranches: Any = None,
        has_self_destruct: bool = True,
        has_reset: bool = True,
        reset_applied: Any = None,
        reset_raises: Optional[BaseException] = None,
        expires: bool = False,
        variant: Any = "",
    ) -> None:
        self.config = config if config is not None else BotConfigSource()
        self.bot_id = bot_id
        self._expires = bool(expires)
        self._variant = str(variant or "")
        if symbol is not None:
            self.config.symbol = symbol
        setattr(self, LIVE_TARGET_ATTRIBUTE, live_target)
        setattr(self, ANCHOR_TARGET_ATTRIBUTE, anchor_target)
        setattr(self, SURPLUS_ATTRIBUTE, surplus)
        setattr(self, BUDGET_ATTRIBUTE, budget)
        setattr(self, CONSUMED_ATTRIBUTE, consumed)
        setattr(self, TRANCHES_ATTRIBUTE, list(tranches or []))
        self.reset_applied = reset_applied
        self.reset_raises = reset_raises
        self.reset_scopes: list = []
        self.destruct_phrases: list = []
        if has_self_destruct:
            self.self_destruct = self._self_destruct
        if has_reset:
            self.reset_circuit_breaker = self._reset_circuit_breaker

    def market_expires(self) -> bool:
        """The ``expires`` flag this bot was built with."""
        return self._expires

    def bot_variant(self) -> str:
        """The ``variant`` this bot was built with."""
        return self._variant

    def _self_destruct(self, confirmation_token: Any = None) -> Any:
        self.destruct_phrases.append(confirmation_token)
        return [SELF_DESTRUCT_METHOD, confirmation_token]

    def _reset_circuit_breaker(self, scope: Any) -> Any:
        if self.reset_raises is not None:
            raise self.reset_raises
        self.reset_scopes.append(scope)
        return {RESET_APPLIED_KEY: list(self.reset_applied or [])}


class LiveSettingsTabModel:
    """The Settings tab's controls, read-only rows, groups and buttons.

    ``build`` reads the bot and fills every control the bot's mode
    shows. ``refresh_denom_rows`` repaints the two cross-pair rows.
    ``reset_breakers`` and ``self_destruct`` run the tab's two buttons.
    Every step is appended to ``calls`` in the order the shipped tab
    makes it, so a run that refuses part way keeps what it recorded.
    """

    #: False where the bot's engine opens no Shadow Tranche; ``_shows`` then drops
    #: each ``shadow_only`` row.
    runs_shadow: bool = True

    #: False where the bot's engine books no Extractor profit; ``_variant_shows`` then
    #: drops each ``extractor_credit_only`` row.
    books_extractor_credits: bool = True

    def __init__(
        self,
        bot: Any = None,
        scout: Any = None,
        rates: Any = None,
        loop: Any = None,
        timeframes: Any = None,
    ) -> None:
        self.bot = bot
        self.scout = scout
        self.rates = rates
        self.loop = loop if loop is not None else LoopSink()
        self.timeframes = timeframes
        self.accessible_name = ACCESSIBLE_NAME
        self.forms_configured = 0
        self.groups: list = []
        self.rows: list = []
        self.values: dict = {}
        self.combo_index: dict = {}
        self.tooltips_applied: dict = {}
        #: One entry per control whose stored figure `as_box_figure` refused,
        #: keyed by control name and carrying what was stored. A named control
        #: draws `REFUSED_FIGURE_TEXT` and `mark_changed` is the only thing
        #: that can put a figure of its own back into it.
        self.refused: dict = {}
        #: The Leverage box's top ``build`` read through ``leverage_box_top``.
        self.leverage_top = CONSERVATIVE_LEVERAGE
        #: The variant ``build`` read off the bot, and the settings group title naming it.
        self.variant = ""
        self.settings_title = SCRUM_GROUP_TITLE
        self.forms_expected = FORM_COUNT_BASE
        self.timeframe_items: list = []
        self.timeframe_notice = ""
        self.read_timeframe_items: list = []
        self.read_timeframe_notice = ""
        self.compound_row: list = []
        self.surplus_row: list = []
        self.budget_row: list = []
        self.over_cap_row: list = []
        self.denom_rows: dict = {}
        self.denom_visible: dict = {}
        #: The words of each ``VENUE_SETTING_ROWS`` row ``build`` drew, keyed by its payload field.
        self.venue_rows: dict = {field: [] for _, field in VENUE_SETTING_ROWS.values()}
        self.timer_started = False
        self.built = False
        self.changed: list = []
        self.boxes: list = []
        self.prompts: list = []
        self.reset_button_text = RESET_BUTTON_TEXT
        self.reset_outcome: Optional[str] = None
        self.destruct_outcome: Optional[str] = NO_OUTCOME
        self.calls: list[ModelCall] = []

    def mark_changed(self, field: str, value: Any) -> None:
        """Record one operator edit the way the shipped tab records it."""
        self.changed.append([field, value])
        self.calls.append([CHANGED, field, value])

    def _config(self) -> Any:
        return getattr(self.bot, "config", None)

    def _variant_shows(self, spec: dict, expires: bool, contract: bool) -> bool:
        """True while ``variant`` owns ``spec`` by ``control_owners`` and the engine and market it needs are present."""
        from ...trading.bot_variants import owns

        if not owns(self.variant, spec["name"], control_owners(spec)):
            return False
        if spec.get("shadow_only") and not self.runs_shadow:
            return False
        if spec.get("extractor_credit_only") and not self.books_extractor_credits:
            return False
        if spec["name"] in CONTRACT_CONTROL_NAMES and not contract:
            return False
        return spec["name"] not in EXPIRY_CONTROL_NAMES or expires

    def _read_admitted(self, config: Any, spec: dict) -> Any:
        """The figure one dollar box holds, or the box bottom beside a refusal.

        A stored figure `as_box_figure` refuses is recorded in `refused` and
        the box is left at the bottom of its own span, which is where the dash
        draws. Never a zero substituted for a figure nobody stored.
        """
        name = str(spec["name"])
        read = admitted_figure(config, spec)
        if read is None:
            self.refused[name] = getattr(config, str(spec["field"]), None)
            return float(spec["range"][0])
        self.refused.pop(name, None)
        return read

    def _read_control(self, config: Any, spec: dict) -> Any:
        """The value one control is seeded with, coerced as the tab does."""
        kind = spec["kind"]
        reading = spec["reading"]
        field = str(spec["field"])
        default = spec["default"]
        no_default = spec.get("no_default", False)
        if reading == ADMITTED_READING:
            return self._read_admitted(config, spec)
        if reading == HUNGER_SWITCH_READING:
            return hunger_switched_on(config)
        if reading == SHADOW_SWITCH_READING:
            return shadow_switched_on(config)
        if reading == CONTRACT_MARGIN_READING:
            from ...trading.container.config import stored_margin_mode

            return stored_margin_mode(config)
        if reading == LEVERAGE_OVERRIDE_READING:
            from ...trading.container.config import leverage_override_on

            return leverage_override_on(config)
        if reading == READ_TIMEFRAME_READING:
            from ...trading.container.config import bot_read_timeframe

            return bot_read_timeframe(config)
        if kind in (DOUBLE_SPIN, SPIN):
            return read_number(config, field, default, reading, no_default)
        raw = read_config_field(config, field, default, no_default)
        if kind == CHECK:
            return raw if reading == BARE_READING else bool(raw)
        if kind == LINE:
            return str(raw or default)
        if kind == COMBO_DATA:
            return raw
        if reading == TIMEFRAME_READING:
            return raw
        return raw or default

    def _timeframe_list(self, config: Any) -> list:
        """The TA combo's sizes, from ``timeframes`` or ``available_timeframes``."""
        from ...exchange.timeframes import available_timeframes

        reader = self.timeframes or available_timeframes
        try:
            return list(reader(getattr(config, EXCHANGE_ID_FIELD, None)))
        except Exception:
            return list(FALLBACK_TIMEFRAMES)

    def _timeframe_notice(self, config: Any) -> str:
        """``ta_timeframe_notice`` of the bot's exchange, its replaced and saved timeframes, and the one the TA combo shows."""
        from ...exchange.timeframes import ta_timeframe_notice

        chosen = str(getattr(config, "ta_timeframe", "") or "")
        at = timeframe_index(self.timeframe_items, chosen)
        shown = self.timeframe_items[at] if 0 <= at < len(self.timeframe_items) else ""
        return ta_timeframe_notice(
            getattr(config, EXCHANGE_ID_FIELD, None),
            str(getattr(config, "ta_timeframe_unserved", "") or ""),
            chosen,
            str(shown),
        )

    def _add_group(self, group: str, title: str) -> None:
        self.groups.append([group, title])
        self.calls.append([BUILD_GROUP, group, title])

    def _add_form(self) -> None:
        self.forms_configured += 1
        self.calls.append([BUILD_FORM, self.forms_configured])

    def _add_row(self, group: str, label: Optional[str], name: str) -> None:
        self.rows.append([group, label, name])
        self.calls.append([BUILD_ROW, group, label, name])

    def _add_venue_setting(self, spec: dict, setting: str) -> None:
        """Record the ``VENUE_SETTING_ROWS`` row naming ``setting`` in place of ``spec``'s control, and none for Override."""
        row = VENUE_SETTING_ROWS.get(spec["name"])
        if row is None:
            return
        name, field = row
        self.venue_rows[field] = [setting]
        self.tooltips_applied[name] = TOOLTIPS[name]
        self.calls.append([BUILD_VENUE_SETTING, setting])
        self._add_row(spec["group"], spec["row_label"], name)

    def _add_control(self, config: Any, spec: dict) -> None:
        from ...trading.bot_variants import variant_reaches

        if not variant_reaches(self.variant, spec["name"], control_owners(spec)):
            return
        setting = venue_setting_text(self.bot, spec["name"])
        if setting:
            self._add_venue_setting(spec, setting)
            return
        value = self._read_control(config, spec)
        name = spec["name"]
        self.values[name] = value
        if spec["kind"] == COMBO_DATA:
            self.combo_index[name] = combo_index(spec["items"], value)
        elif spec["reading"] == TIMEFRAME_READING:
            self.combo_index[name] = timeframe_index(self.timeframe_items, value)
        elif spec["reading"] == READ_TIMEFRAME_READING:
            self.combo_index[name] = max(
                index_of_text(self.read_timeframe_items, value), FIRST_INDEX
            )
        elif spec["kind"] == COMBO_TEXT:
            at = index_of_text(spec["items"], value)
            self.combo_index[name] = at if at >= FIRST_INDEX else FIRST_INDEX
        if name in TOOLTIPS:
            self.tooltips_applied[name] = TOOLTIPS[name]
        if name == CONTRACT_LEVERAGE_CONTROL:
            self.tooltips_applied[name] = leverage_tooltip(self.bot)
        if name in self.refused:
            self.tooltips_applied[name] = refused_figure_tooltip(spec)
        self.calls.append([BUILD_CONTROL, name, value])
        self._add_row(spec["group"], spec["row_label"], name)

    def build(self) -> None:
        """Fill every group holding a row the bot's variant owns, in the shipped order, the settings group named for it."""
        from ...trading.bot_variants import SCRUMMING_CONTROLS, owns

        self.calls.append([BUILD_START])
        config = self._config()
        self.variant = bot_variant_name(self.bot)
        self.settings_title = SETTINGS_GROUP_TITLE_FORMAT.format(variant=self.variant)
        scrumming = owns(self.variant, SCRUMMING_CONTROLS)
        expires = bot_market_expires(self.bot)
        contract = bot_market_is_contract(self.bot)
        self.leverage_top = leverage_box_top(self.bot)
        owned = {
            group: [
                spec
                for spec in CONTROL_SPECS
                if spec["group"] == group
                and self._variant_shows(spec, expires, contract)
            ]
            for group in GROUP_ORDER
        }
        drawn = [
            group
            for group in GROUP_ORDER
            if owned[group] or (scrumming and group in SCRUMMING_BUTTON_GROUPS)
        ]
        self.forms_expected = len([group for group in drawn if group != DANGER_GROUP])
        self.calls.append([BUILD_INFO, INFO_TEXT])

        if MODE_GROUP in drawn:
            self._add_group(MODE_GROUP, MODE_GROUP_TITLE)
            self._add_form()
            for spec in owned[MODE_GROUP]:
                self._add_control(config, spec)

        self.timeframe_items = self._timeframe_list(config)
        self.timeframe_notice = self._timeframe_notice(config)
        from ...exchange.timeframes import read_rate_notice, read_timeframes

        exchange_id = str(getattr(config, "exchange_id", "") or "")
        ta_timeframe = str(getattr(config, "ta_timeframe", "") or "")
        self.read_timeframe_items = list(read_timeframes(exchange_id, ta_timeframe))
        self.read_timeframe_notice = read_rate_notice(
            exchange_id,
            ta_timeframe,
            str(getattr(config, "scrum_read_timeframe_unserved", "") or ""),
        )
        if SCRUM_GROUP in drawn:
            self._add_group(SCRUM_GROUP, self.settings_title)
            self._add_form()
            for spec in owned[SCRUM_GROUP]:
                if spec["name"] == "max_entry_px":
                    self._add_read_only_rows(config)
                self._add_control(config, spec)

        for group, title in (
            (ADVANCED_GROUP, ADVANCED_GROUP_TITLE),
            (HEDGE_GROUP, HEDGE_GROUP_TITLE),
            (BREAKER_GROUP, BREAKER_GROUP_TITLE),
        ):
            if group not in drawn:
                continue
            self._add_group(group, title)
            self._add_form()
            for spec in owned[group]:
                self._add_control(config, spec)
        if scrumming:
            self.tooltips_applied["cb_reset_all_btn"] = TOOLTIPS["cb_reset_all_btn"]
            self.calls.append([BUILD_RESET_BUTTON, RESET_BUTTON_TEXT])
            self._add_row(BREAKER_GROUP, NO_ROW_LABEL, "cb_reset_all_btn")
            self._add_group(DANGER_GROUP, DANGER_GROUP_TITLE)
            self.tooltips_applied["self_destruct_btn"] = TOOLTIPS["self_destruct_btn"]
            self.calls.append([BUILD_DANGER, DANGER_BUTTON_TEXT])
            self._add_row(DANGER_GROUP, NO_ROW_LABEL, "self_destruct_btn")

        for group, title in (
            (RISK_GROUP, RISK_GROUP_TITLE),
            (GATES_GROUP, GATES_GROUP_TITLE),
            (EXTRACTOR_GROUP, EXTRACTOR_GROUP_TITLE),
        ):
            if group not in drawn:
                continue
            self._add_group(group, title)
            self._add_form()
            for spec in owned[group]:
                self._add_control(config, spec)

        for control, notice in (
            (TIMEFRAME_CONTROL, self.timeframe_notice),
            (READ_TIMEFRAME_CONTROL, self.read_timeframe_notice),
        ):
            if notice and control in self.tooltips_applied:
                self.tooltips_applied[control] += f"\n{notice}"

        self.built = True
        self.calls.append([BUILD_STRETCH])
        self.calls.append([BUILD_RETURN, len(self.rows)])

    def _add_read_only_rows(self, config: Any) -> None:
        """The five rows between Target Balance and Max Entry Price.

        Live target, Surplus past the Cap Room, cycle growth budget, the over-cap
        count when there is one, and the two cross-pair rows.
        """
        live = float(getattr(self.bot, LIVE_TARGET_ATTRIBUTE, 0.0) or 0.0)
        anchor = float(getattr(self.bot, ANCHOR_TARGET_ATTRIBUTE, 0.0) or 0.0)
        accrued = live - anchor
        self.compound_row = [
            compound_text(live, anchor, accrued),
            compound_color(accrued),
        ]
        self.tooltips_applied["live_lbl"] = TOOLTIPS["live_lbl"]
        self.calls.append([BUILD_COMPOUND, self.compound_row[0]])
        self._add_row(SCRUM_GROUP, COMPOUND_ROW_LABEL, "live_lbl")

        surplus = float(getattr(self.bot, SURPLUS_ATTRIBUTE, 0.0) or 0.0)
        self.surplus_row = [
            SURPLUS_TEXT_FORMAT.format(surplus=surplus),
            surplus_color(surplus),
        ]
        if surplus > SURPLUS_HOT_EPSILON:
            self.tooltips_applied["surplus_lbl"] = TOOLTIPS["surplus_lbl"]
        self.calls.append([BUILD_SURPLUS, self.surplus_row[0]])
        self._add_row(SCRUM_GROUP, SURPLUS_ROW_LABEL, "surplus_lbl")

        budget = round(
            float(getattr(self.bot, BUDGET_ATTRIBUTE, 0.0) or 0.0),
            BUDGET_ROUND_PLACES,
        )
        consumed = float(getattr(self.bot, CONSUMED_ATTRIBUTE, 0.0) or 0.0)
        self.budget_row = [BUDGET_TEXT_FORMAT.format(budget=budget, consumed=consumed)]
        self.calls.append([BUILD_BUDGET, self.budget_row[0]])
        self._add_row(SCRUM_GROUP, BUDGET_ROW_LABEL, "budget_lbl")

        tranches = list(getattr(self.bot, TRANCHES_ATTRIBUTE, []) or [])
        over = over_cap_usd(tranches, budget)
        if over:
            self.over_cap_row = [
                OVER_CAP_TEXT_FORMAT.format(
                    over=len(over), total=len(tranches), usd=sum(over)
                ),
                ERROR_COLOR,
            ]
            self.tooltips_applied["over_lbl"] = TOOLTIPS["over_lbl"]
            self.calls.append([BUILD_OVER_CAP, self.over_cap_row[0]])
            self._add_row(SCRUM_GROUP, OVER_CAP_ROW_LABEL, "over_lbl")

        self._add_row(SCRUM_GROUP, DENOM_BTC_ROW_LABEL, "target_btc_lbl")
        self._add_row(SCRUM_GROUP, DENOM_ETH_ROW_LABEL, "target_eth_lbl")
        self.tooltips_applied["target_btc_lbl"] = TOOLTIPS["target_btc_lbl"]
        self.tooltips_applied["target_eth_lbl"] = TOOLTIPS["target_eth_lbl"]
        self.denom_rows = {
            DENOM_BTC: [DENOM_PLACEHOLDER, None],
            DENOM_ETH: [DENOM_PLACEHOLDER, None],
        }
        self.denom_visible = {DENOM_BTC: True, DENOM_ETH: True}
        self.calls.append([BUILD_DENOM_ROWS])
        self.refresh_denom_rows()
        self.timer_started = True
        self.calls.append([BUILD_TIMER, DENOM_REFRESH_INTERVAL_MS])

    def refresh_denom_rows(self) -> None:
        """Repaint the Target-BTC and Target-ETH rows. Never raises.

        A row is hidden when the target asset is the quote itself, and
        reads not-listed when the exchange does not carry the pair.
        """
        self.calls.append([DENOM_START])
        try:
            if not self.denom_rows:
                self.calls.append([DENOM_NO_LABELS])
                return
            if self.bot is None:
                self.calls.append([DENOM_NO_BOT])
                return
            config = self._config()
            if config is None:
                self.calls.append([DENOM_NO_CONFIG])
                return
            asset = str(getattr(config, TARGET_ASSET_FIELD, "") or "").upper()
            exchange_id = str(getattr(config, EXCHANGE_ID_FIELD, "") or "")
            target_usd = float(getattr(config, TARGET_BALANCE_FIELD, 0.0) or 0.0)
            rates = self.rates.snapshot()
            usd_pair = self.scout.get_pair(
                asset, DENOM_USD, exchange_id=(exchange_id or None)
            )
            if usd_pair is None:
                usd_pair = self.scout.get_pair(
                    asset, DENOM_USDC, exchange_id=(exchange_id or None)
                )
            usd_pct = float(usd_pair.pct_24h) if usd_pair else 0.0
            for quote, rate in (
                (DENOM_BTC, rates.btc_usd),
                (DENOM_ETH, rates.eth_usd),
            ):
                if asset == quote:
                    self.denom_visible[quote] = False
                    self.calls.append([DENOM_HIDDEN, quote])
                    continue
                self.denom_visible[quote] = True
                pair = self.scout.get_pair(
                    asset, quote, exchange_id=(exchange_id or None)
                )
                if pair is None:
                    self.denom_rows[quote] = [DENOM_NOT_LISTED, LABEL_COLOR]
                    self.calls.append([DENOM_NOT_LISTED_CALL, quote])
                    continue
                self.denom_rows[quote] = denom_row(
                    quote, target_usd, rate, pair.pct_24h, usd_pct
                )
                self.calls.append([DENOM_ROW_CALL, quote, self.denom_rows[quote][0]])
        except Exception as exc:
            self.calls.append([DENOM_FAILED, type(exc).__name__])

    def reset_breakers(self) -> str:
        """Run Reset All Breakers and report which outcome it took.

        The button's own text carries the outcome for 2 s and is then
        restored, which is the only thing the operator sees.
        """
        self.calls.append([RESET_START])
        status = RESET_FAILED_TEXT
        outcome = RESET_OUTCOME_UNSUPPORTED
        if hasattr(self.bot, RESET_BREAKER_METHOD):
            try:
                result = self.bot.reset_circuit_breaker(RESET_ALL_SCOPE)
                applied = (
                    result.get(RESET_APPLIED_KEY, [])
                    if isinstance(result, dict)
                    else []
                )
                if applied:
                    status = RESET_APPLIED_TEXT
                    outcome = RESET_OUTCOME_APPLIED
                    self.calls.append([RESET_APPLIED, len(applied)])
                else:
                    status = RESET_NOTHING_TEXT
                    outcome = RESET_OUTCOME_NOTHING
                    self.calls.append([RESET_NOTHING])
            except Exception as exc:
                outcome = RESET_OUTCOME_FAILED
                self.calls.append([RESET_FAILED, type(exc).__name__])
        else:
            self.calls.append([RESET_UNSUPPORTED])
        self.reset_button_text = status
        self.reset_outcome = outcome
        return outcome

    def restore_reset_button(self) -> None:
        """Put the Reset All Breakers text back after its 2 s flash."""
        self.reset_button_text = RESET_BUTTON_TEXT
        self.calls.append([RESET_RESTORED])

    def self_destruct(self, typed: Any = None, confirmed: bool = True) -> Optional[str]:
        """Run the danger button and report which outcome it took.

        `confirmed` is False when the operator closed the prompt, and
        `typed` is what the operator typed into it. Only the exact
        phrase dispatches.
        """
        self.calls.append([DESTRUCT_START])
        if not hasattr(self.bot, SELF_DESTRUCT_METHOD):
            self.boxes.append(unavailable_box())
            self.destruct_outcome = OUTCOME_UNAVAILABLE
            self.calls.append([DESTRUCT_UNAVAILABLE])
            return self.destruct_outcome
        reader = getattr(self.bot, HOLD_METHOD, None)
        hold = reader() if callable(reader) else ""
        if hold:
            self.boxes.append(refused_box(hold))
            self.destruct_outcome = OUTCOME_REFUSED
            self.calls.append([DESTRUCT_REFUSED])
            return self.destruct_outcome
        symbol = getattr(self.bot.config, "symbol", MISSING_SYMBOL)
        raw_id = getattr(self.bot, "bot_id", None)
        bot_id = raw_id[:BOT_ID_PREFIX_LEN] if raw_id else MISSING_BOT_ID
        self.prompts.append(
            [CONFIRM_TITLE, confirm_prompt(symbol, bot_id), CONFIRM_ECHO_MODE]
        )
        self.calls.append([DESTRUCT_PROMPT, bot_id])
        if not confirmed:
            self.destruct_outcome = OUTCOME_CANCELLED
            self.calls.append([DESTRUCT_CANCELLED])
            return self.destruct_outcome
        if (typed or "").strip() != SELF_DESTRUCT_PHRASE:
            self.boxes.append(cancelled_box())
            self.destruct_outcome = OUTCOME_PHRASE_MISMATCH
            self.calls.append([DESTRUCT_MISMATCH])
            return self.destruct_outcome
        self.loop.schedule(bot_id)
        self.calls.append([DESTRUCT_SCHEDULED, bot_id])
        self.boxes.append(dispatched_box(bot_id))
        self.destruct_outcome = OUTCOME_DISPATCHED
        self.calls.append([DESTRUCT_DISPATCHED, bot_id])
        return self.destruct_outcome


#: The control the TA timeframe notice draws under, the one ``CONTROL_SPECS`` reads as ``TIMEFRAME_READING``.
TIMEFRAME_CONTROL = next(
    spec["name"] for spec in CONTROL_SPECS if spec.get("reading") == TIMEFRAME_READING
)

#: The control the Read Rate notice draws under, the one ``CONTROL_SPECS`` reads as ``READ_TIMEFRAME_READING``.
READ_TIMEFRAME_CONTROL = next(
    spec["name"]
    for spec in CONTROL_SPECS
    if spec.get("reading") == READ_TIMEFRAME_READING
)

#: The style the Qt settings tabs give the TA timeframe notice.
TIMEFRAME_NOTICE_SHEET = f"color: {ds.WARNING}; font-size: 11px;"


def build_view_model(
    model: LiveSettingsTabModel,
    build_now: bool = False,
    changes: Any = None,
    reset_now: bool = False,
    destruct_typed: Any = None,
    destruct_confirmed: bool = True,
    destruct_now: bool = False,
) -> dict:
    """Return every value the Settings tab holds as one dict.

    `build_now` reads the bot and fills every group. `changes` is a list
    of field and value pairs, each recorded as one operator edit.
    `reset_now` runs Reset All Breakers, and `destruct_now` runs the
    danger button with `destruct_typed` and `destruct_confirmed`.
    """
    if build_now:
        model.build()
    for field, value in changes or []:
        model.mark_changed(field, value)
    if reset_now:
        model.reset_breakers()
    if destruct_now:
        model.self_destruct(destruct_typed, destruct_confirmed)
    return {
        "accessible_name": model.accessible_name,
        "container": {
            "spacing_px": CONTENT_SPACING_PX,
            "margins_set": CONTENT_MARGINS_SET,
            "trailing_stretch": TRAILING_STRETCH,
        },
        "info_label": {
            "text": INFO_TEXT,
            "style_sheet": INFO_STYLE,
            "word_wrap": INFO_WORD_WRAP,
        },
        "forms": {
            "configured_by_host": FORM_CONFIGURED_BY_HOST,
            "expected": model.forms_expected,
            "configured": model.forms_configured,
        },
        "groups": [list(one) for one in model.groups],
        "group_titles": {
            "mode": MODE_GROUP_TITLE,
            "scrumming": model.settings_title,
            "advanced": ADVANCED_GROUP_TITLE,
            "hedge": HEDGE_GROUP_TITLE,
            "breaker": BREAKER_GROUP_TITLE,
            "danger": DANGER_GROUP_TITLE,
            "risk": RISK_GROUP_TITLE,
            "gates": GATES_GROUP_TITLE,
            "extractor": EXTRACTOR_GROUP_TITLE,
        },
        "rows": [list(one) for one in model.rows],
        "row_count": len(model.rows),
        "control_names": list(CONTROL_NAMES),
        "control_specs": [
            refused_spec(drawn_spec(spec, model), model.refused)
            for spec in CONTROL_SPECS
        ],
        "refused": dict(model.refused),
        "refused_text": REFUSED_FIGURE_TEXT,
        "refused_color": REFUSED_FIGURE_COLOR,
        "values": dict(model.values),
        "combo_index": dict(model.combo_index),
        "timeframe_items": list(model.timeframe_items),
        "timeframe_notice": {
            "row": TIMEFRAME_CONTROL,
            "text": model.timeframe_notice,
            "style_sheet": TIMEFRAME_NOTICE_SHEET,
        },
        "read_timeframe_items": list(model.read_timeframe_items),
        "read_timeframe_notice": {
            "row": READ_TIMEFRAME_CONTROL,
            "text": model.read_timeframe_notice,
            "style_sheet": TIMEFRAME_NOTICE_SHEET,
        },
        "timeframe_fallback": list(FALLBACK_TIMEFRAMES),
        "timeframe_fallback_choice": TIMEFRAME_FALLBACK_CHOICE,
        "tooltips": dict(TOOLTIPS),
        "tooltips_applied": dict(model.tooltips_applied),
        "compound_row": list(model.compound_row),
        "surplus_row": list(model.surplus_row),
        "budget_row": list(model.budget_row),
        "over_cap_row": list(model.over_cap_row),
        "venue_leverage_row": list(model.venue_rows["venue_leverage_row"]),
        "venue_margin_row": list(model.venue_rows["venue_margin_row"]),
        "denom_rows": {key: list(row) for key, row in model.denom_rows.items()},
        "denom_visible": dict(model.denom_visible),
        "denom_labels": {
            "btc_row": DENOM_BTC_ROW_LABEL,
            "eth_row": DENOM_ETH_ROW_LABEL,
            "placeholder": DENOM_PLACEHOLDER,
            "not_listed": DENOM_NOT_LISTED,
            "pending": DENOM_PENDING,
        },
        "read_only_labels": {
            "compound": COMPOUND_ROW_LABEL,
            "surplus": SURPLUS_ROW_LABEL,
            "budget": BUDGET_ROW_LABEL,
            "over_cap": OVER_CAP_ROW_LABEL,
        },
        "reset_button": {
            "text": RESET_BUTTON_TEXT,
            "current_text": model.reset_button_text,
            "applied_text": RESET_APPLIED_TEXT,
            "nothing_text": RESET_NOTHING_TEXT,
            "failed_text": RESET_FAILED_TEXT,
            "scope": RESET_ALL_SCOPE,
            "restore_delay_ms": RESET_RESTORE_DELAY_MS,
            "outcome": model.reset_outcome,
        },
        "danger_button": {
            "text": DANGER_BUTTON_TEXT,
            "hint_text": DANGER_HINT_TEXT,
            "hint_word_wrap": DANGER_HINT_WORD_WRAP,
            "phrase": SELF_DESTRUCT_PHRASE,
            "bot_id_prefix_len": BOT_ID_PREFIX_LEN,
            "outcome": model.destruct_outcome,
        },
        "boxes": [dict(one) for one in model.boxes],
        "prompts": [list(one) for one in model.prompts],
        "changed": [list(one) for one in model.changed],
        "built": model.built,
        "timer_started": model.timer_started,
        "timers": dict(TIMERS),
        "timers_started": list(TIMERS_STARTED),
        "timer_delays_ms": list(TIMER_DELAYS_MS),
        "threads": list(THREADS),
        "bus_subscribes": list(BUS_SUBSCRIBES),
        "bus_emits": list(BUS_EMITS),
        "signals_declared": list(SIGNALS_DECLARED),
        "actions": actions(),
        "modes": {"scrumming": SCRUMMING_MODE, "extractor": EXTRACTOR_MODE},
        "items": {
            "visibility": [list(one) for one in VISIBILITY_ITEMS],
            "spacing": [list(one) for one in SPACING_ITEMS],
            "detonation": list(DETONATION_ITEMS),
            "expiry_close": [list(one) for one in EXPIRY_CLOSE_ITEMS],
            "expiry_lead_mode": [list(one) for one in EXPIRY_LEAD_ITEMS],
        },
        "defaults": {
            "spacing": SPACING_DEFAULT,
            "detonation_tf": DETONATION_TF_DEFAULT,
            "expiry_close": EXPIRY_CLOSE_DEFAULT,
            "expiry_lead_mode": EXPIRY_LEAD_MODE_DEFAULT,
            "expiry_lead_fraction": EXPIRY_LEAD_FRACTION_DEFAULT,
            "expiry_lead_days": EXPIRY_LEAD_DAYS_DEFAULT,
            "expiry_horizon_days": EXPIRY_HORIZON_DAYS_DEFAULT,
        },
        "reading_kinds": reading_kinds(),
        "bare_number_fields": list(bare_number_fields()),
        "outcomes": {
            "unavailable": OUTCOME_UNAVAILABLE,
            "refused": OUTCOME_REFUSED,
            "cancelled": OUTCOME_CANCELLED,
            "phrase_mismatch": OUTCOME_PHRASE_MISMATCH,
            "dispatched": OUTCOME_DISPATCHED,
            "none": NO_OUTCOME,
            "reset_applied": RESET_OUTCOME_APPLIED,
            "reset_nothing": RESET_OUTCOME_NOTHING,
            "reset_failed": RESET_OUTCOME_FAILED,
            "reset_unsupported": RESET_OUTCOME_UNSUPPORTED,
        },
        "titles": {
            "unavailable": UNAVAILABLE_TITLE,
            "confirm": CONFIRM_TITLE,
            "cancelled": CANCELLED_TITLE,
            "dispatched": DISPATCHED_TITLE,
        },
        "texts": {
            "unavailable": UNAVAILABLE_TEXT,
            "cancelled": CANCELLED_TEXT,
        },
        "formats": {
            "compound": COMPOUND_TEXT_FORMAT,
            "compound_flat": COMPOUND_FLAT_FORMAT,
            "surplus": SURPLUS_TEXT_FORMAT,
            "budget": BUDGET_TEXT_FORMAT,
            "over_cap": OVER_CAP_TEXT_FORMAT,
            "denom_row": DENOM_ROW_FORMAT,
            "denom_whole": DENOM_WHOLE_FORMAT,
            "denom_small": DENOM_SMALL_FORMAT,
            "denom_tiny": DENOM_TINY_FORMAT,
            "confirm_prompt": CONFIRM_PROMPT_FORMAT,
            "dispatched": DISPATCHED_TEXT_FORMAT,
            "style": STYLE_FORMAT,
        },
        "colors": {
            "success": SUCCESS_COLOR,
            "amber": AMBER_COLOR,
            "error": ERROR_COLOR,
            "grey": GREY_COLOR,
            "label": LABEL_COLOR,
        },
        "thresholds": {
            "compound_flat": COMPOUND_FLAT_EPSILON,
            "surplus_hot": SURPLUS_HOT_EPSILON,
            "denom_flat_band_pct": DENOM_FLAT_BAND_PCT,
            "denom_whole_unit": DENOM_WHOLE_UNIT,
            "denom_small_unit": DENOM_SMALL_UNIT,
            "budget_round_places": BUDGET_ROUND_PLACES,
            "despawn_max_days": DESPAWN_MAX_DAYS,
            "float_safe_int": FLOAT_SAFE_INT,
        },
        "attributes": {
            "live_target": LIVE_TARGET_ATTRIBUTE,
            "anchor_target": ANCHOR_TARGET_ATTRIBUTE,
            "surplus": SURPLUS_ATTRIBUTE,
            "budget": BUDGET_ATTRIBUTE,
            "consumed": CONSUMED_ATTRIBUTE,
            "tranches": TRANCHES_ATTRIBUTE,
            "tranche_usd_key": TRANCHE_USD_KEY,
            "despawn_field": DESPAWN_FIELD,
        },
        "call_names": list(CALL_NAMES),
        "calls": [list(call) for call in model.calls],
    }


PANE_MODEL = LiveSettingsTabModel()


def view_model(params: dict) -> dict:
    """Bridge handler for ``live_settings_tab.state``.

    Reads ``reset``, ``bot``, ``config``, ``scout``, ``rates``,
    ``build``, ``changes``, ``reset_breakers``, ``self_destruct``,
    ``typed`` and ``confirmed`` from the request parameters. The tab's
    last state persists between calls because the tab does; ``reset`` is
    what a fresh paint sends.
    """
    global PANE_MODEL
    if params.get("reset", False):
        PANE_MODEL = LiveSettingsTabModel()
    bot = params.get("bot")
    if bot is not None:
        config = BotConfigSource(
            mode=bot.get("mode", SCRUMMING_MODE), **(params.get("config") or {})
        )
        PANE_MODEL.bot = BotSource(
            config=config,
            bot_id=bot.get("bot_id"),
            symbol=bot.get("symbol"),
            live_target=bot.get("live_target", 0.0),
            anchor_target=bot.get("anchor_target", 0.0),
            surplus=bot.get("surplus", 0.0),
            budget=bot.get("budget", 0.0),
            consumed=bot.get("consumed", 0.0),
            tranches=bot.get("tranches"),
            has_self_destruct=bot.get("has_self_destruct", True),
            has_reset=bot.get("has_reset", True),
            reset_applied=bot.get("reset_applied"),
            expires=bot.get("market_expires", False),
            variant=bot.get("variant", ""),
        )
    scout = params.get("scout")
    if scout is not None:
        PANE_MODEL.scout = ScoutSource(
            {(one[0], one[1]): one[2] for one in scout.get("pairs", [])}
        )
    rates = params.get("rates")
    if rates is not None:
        PANE_MODEL.rates = RateSource(
            rates.get("btc_usd", 0.0), rates.get("eth_usd", 0.0)
        )
    return build_view_model(
        PANE_MODEL,
        params.get("build", bot is not None),
        params.get("changes"),
        params.get("reset_breakers", False),
        params.get("typed"),
        params.get("confirmed", True),
        params.get("self_destruct", False),
    )
