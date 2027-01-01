"""bot_wizard_surface.py -- the screen that creates a trading bot.

Describes the wizard the operator uses to create one bot. The wizard
opens on the mode page, which offers the variants ``offered_variants``
reads from ``bot_variants.sector_offers`` through ``mode_offer`` and
``variants_line``. ``mode_offered`` names every
engine one sector offers, and ``mode_refusal`` says why a sector whose
variant ``sizing.VARIANTS_BUILT`` lacks offers none, worded as
``sizing.UNTRADEABLE_REASON_FORMAT`` words a market's refusal.
Accumulation goes on to the pair page, the
trading-parameter page and the phantom page. The extractor goes on to
the pool page and the trading-parameter page, and ends there.

``PAGE_IDS`` names the five pages and the number each is registered
under. ``NEXT_PAGE`` is the route the wizard takes out of each page, and
``FINAL_PAGES`` names the pages the route ends on. The route depends on
the mode, so ``next_page_id`` takes it as an argument.

Each wizard field is one entry in ``NUMBER_FIELDS``, ``CHECK_FIELDS``,
``COMBO_FIELDS``, ``TEXT_FIELDS``, ``DETAILS_NUMBER_FIELDS`` or
``DETAILS_CHECK_FIELDS``, keyed by name. A number field carries its lowest and highest value, its decimal
places, its step, its prefix or suffix and the value it opens on. The
row label each field sits against is in ``ROW_LABELS`` and the hover
text in ``TOOL_TIPS``, read from ``src.gui.descriptions``.

``BotWizardModel`` holds every page. ``select_mode`` picks the sector's
variant or the extractor and re-lays the parameter page around the choice,
and it refuses a mode the sector does not offer.
``set_market_groups`` shows ``whole_unit_group`` for a market sizing in
whole units and ``expiry_group`` for one the venue expires on a date, and
``offered_rows`` answers every row the parameter page offers.
``picked_variant`` names the picked market's variant, so the Whole-Unit
group shows for Whole Unit Scrumming alone.
``set_number``, ``set_check``, ``set_combo_index`` and ``set_text`` take
what the operator types. ``go_next``, ``go_back``, ``cancel`` and
``finish`` walk the pages. ``validate_page`` is the one refusal the
wizard makes: leaving the phantom page with more timeframes than the
venue's call budget allows. ``get_bot_config`` returns the settings the
new bot is created from.

The venue's market list and the call-budget answer are both parameters,
so nothing here opens a connection, reads a credential or touches
stored state. ``set_number`` follows the number a Qt spin box keeps
rather than the number it was handed: out of range clamps, not-a-number
and plus-infinity both settle on the highest value, minus-infinity on
the lowest, and text is refused.

``src.core.desktop_bridge`` registers ``view_model`` as the handler for
the ``bot_wizard.state`` method, which is how the Electron renderer
reaches it, and ``bind_live`` replaces that handler while the program is
running. ``live_view_model`` is the one place that reads the running
program's ``settings_manager``: it puts the stored defaults into the
request the frontend sends without them, and reaches no disk of its own.
``PHANTOM_TIMEFRAMES`` is ``src.exchange.timeframes.ALL_TIMEFRAMES``, the
one ranked declaration ``src.trading.phantom_balance`` also reads. Every
other value below is written out here rather than read from
``src.gui.bot_wizard``, from ``src.gui.design_system`` or from
``src.trading.bot_container``. Nothing here imports Qt.
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Optional

from ...core.settings import DEFAULT_ENABLE_PHANTOMS, DEFAULT_LOCK_CANDLE_COUNT
from ...exchange.timeframes import ALL_TIMEFRAMES
from ...trading.container.config import (
    BOOST_PCT_MAX,
    CARTRIDGE_BOOST_PCT_DEFAULT,
    CEILING_MULTIPLE_MAX,
    CEILING_MULTIPLE_MIN,
    DETONATION_BAR_MAX,
    DETONATION_BAR_MIN,
    DETONATION_CONFIDENCE_MIN_DEFAULT,
    LANDING_STRIP_BOOST_PCT_DEFAULT,
    MAX_CARTRIDGE_SMART_DEFAULT,
    POSITION_CEILING_MULTIPLE_DEFAULT,
    PROXIMITY_BOOST_PCT_DEFAULT,
    STACK_MODE_DEFAULT,
    BotConfig,
)
from ..descriptions import BOT_WIZARD_DESCRIPTIONS
from . import live_settings_tab_surface as details
from .indicator_panel_surface import ABSENT_CELL_TEXT

#: Each Details control the parameter page also offers, by its
#: ``details.CONTROL_SPECS`` name, beside the ``GROUP_ROWS`` group it ends.
DETAILS_OPTIONS: tuple = (
    ("profit_folding_active", "scrum_group"),
    ("tranche_despawn_days", "adv_group"),
    ("hunger_enabled", "gates_group"),
    ("hunger_pace", "gates_group"),
    ("shadow_enabled", "gates_group"),
)
DETAILS_OPTION_NAMES: tuple = tuple(name for name, _group in DETAILS_OPTIONS)


def details_field(name: str) -> str:
    """The ``BotConfig`` field the Details control ``name`` writes."""
    return str(details.spec_for(name)["field"])


def details_number_spec(name: str) -> dict:
    """The ``NUMBER_FIELDS`` spec of the Details control ``name``, opening on the
    ``BotConfig`` default of the field ``details_field`` names."""
    spec = details.spec_for(name)
    low, high = spec["range"]
    held = {
        "kind": SPIN_INT if spec["kind"] == details.SPIN else SPIN_DOUBLE,
        "minimum": low,
        "maximum": high,
        "value": getattr(BotConfig, details_field(name)),
    }
    for key in ("decimals", "step", "prefix", "suffix", SPECIAL_VALUE_KEY):
        if key in spec:
            held[key] = spec[key]
    return held


#: Each zone boost field's ``BotConfig`` default, in percent from 0 to ``BOOST_PCT_MAX``.
BOOST_DEFAULTS: dict[str, float] = {
    "proximity_boost": PROXIMITY_BOOST_PCT_DEFAULT,
    "landing_strip_boost": LANDING_STRIP_BOOST_PCT_DEFAULT,
    "cartridge_boost": CARTRIDGE_BOOST_PCT_DEFAULT,
}
BOOST_SPAN: tuple[float, float] = (0.0, BOOST_PCT_MAX)

#: The spec key the React field reads for the words it draws in place of a
#: number, and the one Qt's own `setSpecialValueText` draws.
SPECIAL_VALUE_KEY = "special_value_text"

#: What a wizard field draws in place of a stored figure `as_box_figure`
#: refuses. The dash the indicator panel's absent cells draw.
REFUSED_FIGURE_TEXT: str = ABSENT_CELL_TEXT

REFUSED_FIGURE_LOG = "Wizard refused the stored %s (%r); the field shows %s"

METHOD = "bot_wizard.state"

LOGGER_NAME = "acervator.gui"

EMPTY_TEXT = ""

WINDOW_TITLE = "Create Auto Trader"
ACCESSIBLE_NAME = "Create Auto Trader"
ACCESSIBLE_DESCRIPTION = (
    "Creates one bot. Pick the mode, then the pair or the "
    "pool, then the trading parameters."
)
MINIMUM_SIZE_PX = (700, 550)
OPENING_SIZE_PX = (1100, 750)

ASSET = "asset"
MODE = "mode"
PARAMS = "params"
PHANTOM = "phantom"
EXTRACTOR_POOL = "extractor_pool"

PAGES = (ASSET, MODE, PARAMS, PHANTOM, EXTRACTOR_POOL)
PAGE_IDS = {
    ASSET: 0,
    MODE: 1,
    PARAMS: 2,
    PHANTOM: 3,
    EXTRACTOR_POOL: 4,
}
PAGE_NAMES = {number: name for name, number in PAGE_IDS.items()}
PAGE_REGISTER_ORDER = (ASSET, MODE, EXTRACTOR_POOL, PARAMS, PHANTOM)
START_PAGE = MODE
START_PAGE_ID = PAGE_IDS[MODE]
NO_PAGE_ID = -1

SCRUMMING_MODE = "scrumming"
EXTRACTOR_MODE = "extractor"
MODES = (SCRUMMING_MODE, EXTRACTOR_MODE)

SCRUMMING_ROUTE = {
    MODE: ASSET,
    ASSET: PARAMS,
    EXTRACTOR_POOL: PARAMS,
    PARAMS: PHANTOM,
    PHANTOM: None,
}
EXTRACTOR_ROUTE = {
    MODE: EXTRACTOR_POOL,
    ASSET: PARAMS,
    EXTRACTOR_POOL: PARAMS,
    PARAMS: None,
    PHANTOM: None,
}
NEXT_PAGE = {SCRUMMING_MODE: SCRUMMING_ROUTE, EXTRACTOR_MODE: EXTRACTOR_ROUTE}
FINAL_PAGES = {SCRUMMING_MODE: (PHANTOM,), EXTRACTOR_MODE: (PARAMS,)}
GRID_IS_SELECTABLE = False

PAGE_TITLES = {
    ASSET: "Select Asset Pair",
    MODE: "Trading Mode",
    PARAMS: "Trading Parameters",
    PHANTOM: "Phantom Bots",
    EXTRACTOR_POOL: "Extractor Pool",
}
PAGE_SUBTITLES = {
    ASSET: "Choose the exchange and trading pair.",
    MODE: "Select the trading engine for this bot.",
    PARAMS: EMPTY_TEXT,
    PHANTOM: "One shadow bot, on a timeframe above this bot's own.",
    EXTRACTOR_POOL: (
        "Choose the base currency the pool accumulates and "
        "select target alt pairs from the market record. "
        "Leave all unchecked to use auto-scan (top-N by volume)."
    ),
}
PARAMS_SUBTITLE_SCRUMMING = (
    "Configure target balance, scrumming interval, and compounding."
)
PARAMS_SUBTITLE_EXTRACTOR = (
    "Configure base-currency chunk, artillery sizing, " "and compounding-tier policy."
)
PARAMS_SUBTITLE_GRID = "Grid mode is retired; no configurable fields on this page."

SPIN_DOUBLE = "double"
SPIN_INT = "int"

NUMBER_FIELDS: dict[str, dict] = {
    "split_distance": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.1,
        "maximum": 20.0,
        "decimals": 2,
        "suffix": " %",
        "value": 1.0,
    },
    "stack_count": {"kind": SPIN_INT, "minimum": 2, "maximum": 20, "value": 3},
    details.WHOLE_UNIT_CONTROL: details_number_spec(details.WHOLE_UNIT_CONTROL),
    "expiry_lead_fraction": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.00,
        "maximum": 1.00,
        "decimals": 2,
        "step": 0.05,
        "value": 0.20,
    },
    "expiry_lead_days": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 36500.0,
        "decimals": 1,
        "step": 1.0,
        "suffix": " days",
        "value": 11.0,
    },
    "expiry_horizon": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 36500.0,
        "decimals": 1,
        "step": 30.0,
        "suffix": " days",
        "value": 365.0,
    },
    "scrumming_interval": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.1,
        "maximum": 20.0,
        "decimals": 2,
        "suffix": " %",
        "value": 1.0,
    },
    "bb_tolerance": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.25,
        "maximum": 5.0,
        "decimals": 2,
        "suffix": " %",
        "value": 1.0,
    },
    "proximity_boost": {
        "kind": SPIN_DOUBLE,
        "minimum": BOOST_SPAN[0],
        "maximum": BOOST_SPAN[1],
        "decimals": 2,
        "suffix": " %",
        "value": BOOST_DEFAULTS["proximity_boost"],
    },
    "ls_candles": {
        "kind": SPIN_INT,
        "minimum": 2,
        "maximum": 10,
        "value": 3,
        "suffix": " candles",
    },
    "landing_strip_boost": {
        "kind": SPIN_DOUBLE,
        "minimum": BOOST_SPAN[0],
        "maximum": BOOST_SPAN[1],
        "decimals": 2,
        "suffix": " %",
        "value": BOOST_DEFAULTS["landing_strip_boost"],
    },
    "target_balance": {
        "kind": SPIN_DOUBLE,
        "minimum": 1.0,
        "maximum": 1000000.0,
        "decimals": 2,
        "prefix": "$ ",
        "value": 200.0,
    },
    "max_entry_px": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 10_000_000.0,
        "decimals": 8,
        "prefix": "$ ",
        "value": 0.0,
    },
    "min_entry_px": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 10_000_000.0,
        "decimals": 8,
        "prefix": "$ ",
        "value": 0.0,
    },
    "trading_fee": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 5.0,
        "decimals": 2,
        "step": 0.05,
        "suffix": " %",
        "value": 0.6,
    },
    "max_target_growth_pct": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 100.0,
        "decimals": 2,
        "step": 0.25,
        "suffix": " %",
        "value": 1.0,
    },
    "band_travel_pct": {
        "kind": SPIN_INT,
        "minimum": 0,
        "maximum": 100,
        "value": 70,
        "suffix": " %",
    },
    "hedge_amount": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 999999999.0,
        "decimals": 2,
        "prefix": "$ ",
        "value": BotConfig.hedge_balance,
    },
    "cb_soft_pct": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 100.0,
        "decimals": 1,
        "suffix": " %",
        "value": 25.0,
    },
    "cb_hard_pct": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 100.0,
        "decimals": 1,
        "suffix": " %",
        "value": 35.0,
    },
    "cb_cooldown": {"kind": SPIN_INT, "minimum": 1, "maximum": 100, "value": 3},
    "max_cartridge_pct": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.0,
        "maximum": 200.0,
        "decimals": 1,
        "suffix": " %",
        "value": 10.0,
    },
    "cartridge_boost": {
        "kind": SPIN_DOUBLE,
        "minimum": BOOST_SPAN[0],
        "maximum": BOOST_SPAN[1],
        "decimals": 2,
        "suffix": " %",
        "value": BOOST_DEFAULTS["cartridge_boost"],
    },
    "cartridge_smart_ceiling": {
        "kind": SPIN_DOUBLE,
        "minimum": 1.0,
        "maximum": 100.0,
        "decimals": 1,
        "suffix": " %",
        "value": 30.0,
    },
    "position_ceiling_multiple": {
        "kind": SPIN_DOUBLE,
        "minimum": CEILING_MULTIPLE_MIN,
        "maximum": CEILING_MULTIPLE_MAX,
        "decimals": 1,
        "step": 0.5,
        "suffix": "x anchor",
        "value": POSITION_CEILING_MULTIPLE_DEFAULT,
    },
    "detonation_confidence_min": {
        "kind": SPIN_DOUBLE,
        "minimum": DETONATION_BAR_MIN,
        "maximum": DETONATION_BAR_MAX,
        "decimals": 2,
        "step": 0.05,
        "value": DETONATION_CONFIDENCE_MIN_DEFAULT,
    },
    "ext_chunk_size_usd": {
        "kind": SPIN_DOUBLE,
        "minimum": 10.0,
        "maximum": 10_000_000.0,
        "decimals": 2,
        "prefix": "$",
        "value": 100.0,
    },
    "ext_artillery_size_usd": {
        "kind": SPIN_DOUBLE,
        "minimum": 0.5,
        "maximum": 100_000.0,
        "decimals": 2,
        "prefix": "$",
        "value": 5.0,
    },
    "ext_scan_top_n": {"kind": SPIN_INT, "minimum": 5, "maximum": 10, "value": 8},
    "ext_scan_refresh": {
        "kind": SPIN_INT,
        "minimum": 10,
        "maximum": 240,
        "value": 60,
        "suffix": " candles",
    },
    "ext_exit_pct": {
        "kind": SPIN_DOUBLE,
        "minimum": 10.0,
        "maximum": 100.0,
        "decimals": 1,
        "suffix": "%",
        "value": 100.0,
    },
    "lock_candles": {
        "kind": SPIN_INT,
        "minimum": 1,
        "maximum": 10,
        "value": DEFAULT_LOCK_CANDLE_COUNT,
    },
}

CHECK_FIELDS: dict[str, bool] = {
    "stack_mode": STACK_MODE_DEFAULT,
    "hedge_rebalance": True,
    "cartridge_smart_chk": MAX_CARTRIDGE_SMART_DEFAULT,
    "position_ceiling_enabled": False,
    "detonation_enabled": False,
    "gate_scrum_ta_chk": True,
    "gate_scrum_uptrend_chk": True,
    "gate_scrum_htf_chk": True,
    "gate_fold_ta_chk": True,
    "gate_fold_htf_chk": True,
    "phantom_enable": DEFAULT_ENABLE_PHANTOMS,
}

#: The ``DETAILS_OPTIONS`` number boxes, each spec read by ``details_number_spec``.
DETAILS_NUMBER_FIELDS: dict[str, dict] = {
    name: details_number_spec(name)
    for name in DETAILS_OPTION_NAMES
    if details.spec_for(name)["kind"] != details.CHECK
}

#: The ``DETAILS_OPTIONS`` check boxes, each opening on its ``BotConfig`` default.
DETAILS_CHECK_FIELDS: dict[str, bool] = {
    name: bool(getattr(BotConfig, details_field(name)))
    for name in DETAILS_OPTION_NAMES
    if details.spec_for(name)["kind"] == details.CHECK
}

RADIO_FIELDS: dict[str, bool] = {
    "scrumming": True,
    "extractor": False,
}

COMBO_FIELDS: dict[str, tuple] = {
    "base": (
        ("USDT", None),
        ("USDC", None),
        ("BTC", None),
        ("ETH", None),
        ("BNB", None),
        ("EUR", None),
        ("USD", None),
    ),
    "pool_base": (
        ("BTC", None),
        ("ETH", None),
        ("USDT", None),
        ("USDC", None),
        ("BNB", None),
    ),
    "visibility": (
        ("Order Book (Visible)", "orderbook"),
        ("Internal (Invisible)", "internal"),
    ),
    "stack_spacing": details.SPACING_ITEMS,
    "ta_timeframe": (
        ("1m", "1m"),
        ("5m", "5m"),
        ("15m", "15m"),
        ("30m", "30m"),
        ("1h", "1h"),
        ("4h", "4h"),
        ("1d", "1d"),
    ),
    "detonation_timeframe": (("1d", "1d"), ("1w", "1w")),
    "expiry_close": (
        ("Finish the sell ladder", "finish_ladder"),
        ("Sell the whole position", "sell_all"),
    ),
    "expiry_lead_mode": (
        ("Share of the contract's life", "fraction"),
        ("A number of days", "absolute"),
    ),
}
COMBO_DEFAULT_INDEX: dict[str, int] = {
    "base": 0,
    "pool_base": 0,
    "visibility": 0,
    "stack_spacing": 0,
    "ta_timeframe": 4,
    "detonation_timeframe": 0,
    "expiry_close": 0,
    "expiry_lead_mode": 0,
}
POOL_BASES = tuple(label for label, _value in COMBO_FIELDS["pool_base"])
BASE_CURRENCIES = tuple(label for label, _value in COMBO_FIELDS["base"])
TA_TIMEFRAMES = tuple(value for _label, value in COMBO_FIELDS["ta_timeframe"])
TA_TIMEFRAME_DEFAULT = "1h"
TA_COMBO_NAME = "ta_timeframe"


def read_items(exchange_id: str, ta_timeframe: str) -> list:
    """``[timeframe, timeframe]`` for each of ``read_timeframes(exchange_id, ta_timeframe)``, the Read Rate entries."""
    from ...exchange.timeframes import read_timeframes

    return [[found, found] for found in read_timeframes(exchange_id, ta_timeframe)]


#: The Read Rate drop-down, refilled from ``read_items`` whenever the venue or TA timeframe moves.
READ_COMBO_NAME = "scrum_read_timeframe"
COMBO_FIELDS[READ_COMBO_NAME] = tuple(
    (label, data) for label, data in read_items("", TA_TIMEFRAME_DEFAULT)
)
COMBO_DEFAULT_INDEX[READ_COMBO_NAME] = len(COMBO_FIELDS[READ_COMBO_NAME]) - 1

#: The drop-down naming the money a bot funds its position in, which
#: ``base_items_for`` refills off the picked venue's own market rows.
BASE_COMBO_NAME = "base"

#: The first row of the asset page for a sector with groups, which ``sub_sector_items`` fills.
SUB_SECTOR_COMBO = "sub_sector"
ALL_SUB_SECTORS_TEXT = "All sub-sectors"
SUB_SECTOR_TOOLTIP = "Narrows Target Asset to the markets of one sub-sector."
COMBO_FIELDS[SUB_SECTOR_COMBO] = ((ALL_SUB_SECTORS_TEXT, ""),)
COMBO_DEFAULT_INDEX[SUB_SECTOR_COMBO] = 0


def sub_sector_items(sector: Any) -> list:
    """``ALL_SUB_SECTORS_TEXT``, then each of ``class_groups(sector)``, empty for a sector with no groups."""
    from .asset_class_surface import class_groups

    groups = class_groups(normalise_sector(sector))
    if not groups:
        return []
    return [[ALL_SUB_SECTORS_TEXT, EMPTY_TEXT]] + [[one, one] for one in groups]


def sub_sector_pick(sector: Any) -> str:
    """The group ``active_group`` holds while ``sector`` is the active class, else empty."""
    from .class_filter_surface import active, active_group

    return active_group() if normalise_sector(sector) == active() else EMPTY_TEXT


def opening_sub_sector_index(sector: Any) -> int:
    """The ``sub_sector_items`` position of ``sub_sector_pick``, else 0 for ``ALL_SUB_SECTORS_TEXT``."""
    picked = sub_sector_pick(sector)
    values = [value for _label, value in sub_sector_items(sector)]
    return values.index(picked) if picked and picked in values else 0


def market_row_symbol(row: Any) -> str:
    """One market row's ``MARKET_SYMBOL_KEY``, else its base and quote joined by a slash."""
    held = bag_text(row, MARKET_SYMBOL_KEY)
    if held:
        return held
    return f"{bag_text(row, MARKET_BASE_KEY)}/{bag_text(row, MARKET_QUOTE_KEY)}"


def markets_in_sub_sector(rows: Any, sector: Any, sub_sector: Any) -> list:
    """The market ``rows`` whose ``market_row_symbol`` is ``in_group`` of ``sub_sector``, every row for none."""
    from .class_filter_surface import in_group

    held = [row for row in (readable_list(rows) or []) if isinstance(row, dict)]
    picked = str(sub_sector or EMPTY_TEXT)
    if not picked:
        return held
    kept = in_group(normalise_sector(sector), picked)
    return [row for row in held if kept(market_row_symbol(row))]


def read_sub_sectors(sector: Any) -> int:
    """``read_groups`` of ``sector`` while ``groups_unread`` holds, answering the rows filed."""
    from .class_filter_surface import groups_unread, read_groups

    asked = normalise_sector(sector)
    return read_groups(asked) if groups_unread(asked) else 0


def page_rows(page: Any, offered: Any) -> tuple:
    """``PAGE_ROWS`` of ``page``, the asset page opening on ``SUB_SECTOR_COMBO`` where ``offered`` holds any entry."""
    rows = tuple(PAGE_ROWS.get(page, ()))
    if page == ASSET and offered:
        return (SUB_SECTOR_COMBO,) + rows
    return rows


TEXT_FIELDS: dict[str, str] = {}
PLACEHOLDERS: dict[str, str] = {}

PHANTOM_TIMEFRAMES = ALL_TIMEFRAMES
PHANTOM_TIMEFRAME_DEFAULT = False
#: Reached only by a wizard built with no settings; the store declares the
#: same value and always carries the key the page reads.
PHANTOM_TIMEFRAME_STORED_DEFAULT = "1d"


def is_higher_timeframe(timeframe: Any, parent: Any) -> bool:
    """Say whether ``timeframe`` sits above ``parent`` in ``PHANTOM_TIMEFRAMES``.

    The tuple's order is the rank order, matching ``TIMEFRAME_ORDER`` in
    ``phantom_balance``, which the Comp field reads.
    """
    order = list(PHANTOM_TIMEFRAMES)
    if timeframe not in order or parent not in order:
        return False
    return order.index(timeframe) > order.index(parent)


#: The row an Extractor's own group offers for the Trading Fee its engine reads.
EXTRACTOR_FEE_FIELD = "ext_trading_fee"
NUMBER_FIELDS[EXTRACTOR_FEE_FIELD] = NUMBER_FIELDS["trading_fee"]

#: The page figures a market's variant reads, so a change to either re-gates the market groups.
VARIANT_FIGURES = ("target_balance", "scrumming_interval")

#: The ``VARIANT_FIGURES`` values a wizard holds before its parameter page sets them.
VARIANT_FIGURE_DEFAULTS = tuple(
    NUMBER_FIELDS[name]["value"] for name in VARIANT_FIGURES
)


GROUP_TITLES = {
    "mode_group": "Trading Parameters",
    "scrum_group": "Scrumming Settings",
    "adv_group": "Advanced Scrumming",
    "hedge_group": "Hedge Rebalance",
    "cb_group": "Circuit Breakers",
    "risk_group": "Risk Controls",
    "gates_group": "Strategy Gate Flags",
    "whole_unit_group": "Whole-Unit Market",
    "expiry_group": "Contract Expiry",
    "extractor_group": "Extractor — Pool & Artillery",
    "lock_group": "Higher-TF Lock Duration",
}
GROUP_ROWS = {
    "mode_group": (
        "visibility",
        "stack_mode",
        "split_distance",
        "stack_count",
        "stack_spacing",
    ),
    "scrum_group": (
        "scrumming_interval",
        "bb_tolerance",
        "proximity_boost",
        "ls_candles",
        "landing_strip_boost",
        "ta_timeframe",
        "target_balance",
        "max_entry_px",
        "min_entry_px",
        "trading_fee",
        "max_target_growth_pct",
    ),
    "adv_group": (
        "scrum_read_timeframe",
        "band_travel_pct",
    ),
    "hedge_group": ("hedge_rebalance", "hedge_amount"),
    "cb_group": (
        "cb_soft_pct",
        "cb_hard_pct",
        "cb_cooldown",
        "max_cartridge_pct",
        "cartridge_boost",
        "cartridge_smart_chk",
        "cartridge_smart_ceiling",
    ),
    "risk_group": (
        "position_ceiling_enabled",
        "position_ceiling_multiple",
        "detonation_enabled",
        "detonation_timeframe",
        "detonation_confidence_min",
    ),
    "gates_group": (
        "gate_scrum_ta_chk",
        "gate_scrum_uptrend_chk",
        "gate_scrum_htf_chk",
        "gate_fold_ta_chk",
        "gate_fold_htf_chk",
    ),
    "whole_unit_group": ("whole_unit_open_units",),
    "expiry_group": (
        "expiry_close",
        "expiry_lead_mode",
        "expiry_lead_fraction",
        "expiry_lead_days",
        "expiry_horizon",
    ),
    "extractor_group": (
        "ext_trading_fee",
        "ext_chunk_size_usd",
        "ext_artillery_size_usd",
        "ext_scan_top_n",
        "ext_scan_refresh",
        "ext_exit_pct",
    ),
    "lock_group": ("lock_candles",),
}

SCRUM_GROUPS = (
    "mode_group",
    "scrum_group",
    "adv_group",
    "hedge_group",
    "cb_group",
    "risk_group",
    "gates_group",
)
#: The groups the picked market decides, not the mode. ``set_market_groups``
#: shows one only while the market's own rules call for it.
MARKET_GROUPS = ("whole_unit_group", "expiry_group")
EXTRACTOR_GROUPS = ("extractor_group",)
PHANTOM_GROUPS = ("lock_group",)

PAGE_GROUPS = {
    ASSET: (),
    MODE: (),
    PARAMS: SCRUM_GROUPS + MARKET_GROUPS + EXTRACTOR_GROUPS,
    PHANTOM: PHANTOM_GROUPS,
    EXTRACTOR_POOL: (),
}
PAGE_ROWS = {
    ASSET: ("exchange", "base", "target"),
    MODE: MODES,
    PARAMS: (),
    PHANTOM: ("phantom_enable",),
    EXTRACTOR_POOL: ("exchange", "pool_base"),
}

ROW_LABELS = {
    "exchange": "Exchange:",
    "base": "Base Currency:",
    "target": "Target Asset:",
    "variant": "Bot Variant:",
    "pool_base": "Pool Base Currency:",
    "visibility": "Order Visibility:",
    "split_distance": "Split Distance:",
    "stack_count": "Tranche Count:",
    "stack_spacing": "Spacing:",
    details.WHOLE_UNIT_CONTROL: details.spec_for(details.WHOLE_UNIT_CONTROL)[
        "row_label"
    ],
    "expiry_close": "Expiry Close:",
    "expiry_lead_mode": "Expiry Lead Mode:",
    "expiry_lead_fraction": "Lead Fraction:",
    "expiry_lead_days": "Lead Days:",
    "expiry_horizon": "Expiry Horizon:",
    "scrumming_interval": "Opposing Trade Interval:",
    "bb_tolerance": "BB Tolerance:",
    "proximity_boost": "BB Proximity Boost:",
    "ls_candles": "Landing Strip Candles:",
    "landing_strip_boost": "Landing Strip Boost:",
    "ta_timeframe": "TA Timeframe:",
    "target_balance": "Target Balance:",
    "max_entry_px": "Max Entry Price:",
    "min_entry_px": "Min Entry Price:",
    "trading_fee": "Trading Fee %:",
    "max_target_growth_pct": "Max Target Growth %:",
    "scrum_read_timeframe": "Read Rate:",
    "band_travel_pct": "Band Travel:",
    "hedge_amount": "Hedge Balance:",
    "cb_soft_pct": "Soft CB Threshold:",
    "cb_hard_pct": "Hard CB Threshold:",
    "cb_cooldown": "Soft CB Cooldown:",
    "max_cartridge_pct": "Max Cartridge Size:",
    "cartridge_boost": "Cartridge Boost:",
    "cartridge_smart_chk": "Smart Cartridge:",
    "cartridge_smart_ceiling": "Smart Ceiling:",
    "position_ceiling_multiple": "Ceiling Multiple:",
    "detonation_timeframe": "Detonation TF:",
    "detonation_confidence_min": "Min Confidence:",
    "ext_chunk_size_usd": "Chunk size (USD):",
    "ext_artillery_size_usd": "Artillery size (USD):",
    "ext_scan_top_n": "Watch list top-N:",
    "ext_scan_refresh": "Watch list refresh:",
    "ext_exit_pct": "Exit %:",
    "lock_candles": "Candles to lock:",
    **{name: details.spec_for(name)["row_label"] for name in DETAILS_NUMBER_FIELDS},
}
ROW_LABELS[EXTRACTOR_FEE_FIELD] = ROW_LABELS["trading_fee"]
ROW_LABELS[SUB_SECTOR_COMBO] = "Sub-sector:"

CHECK_TEXTS = {
    "stack_mode": BOT_WIZARD_DESCRIPTIONS["stack_mode"],
    "hedge_rebalance": "Hedge Rebalance Active",
    "cartridge_smart_chk": "Calibrate to BB range",
    "position_ceiling_enabled": "Enable Position Ceiling",
    "detonation_enabled": "Enable Detonation (auto-harvest on bullish TF)",
    "gate_scrum_ta_chk": "SCRUM requires bullish TA",
    "gate_scrum_uptrend_chk": "SCRUM holds in sustained uptrend",
    "gate_scrum_htf_chk": "SCRUM defers to higher-TF bullish",
    "gate_fold_ta_chk": "FOLD requires bearish TA",
    "gate_fold_htf_chk": "FOLD defers to higher-TF bearish",
    "phantom_enable": "Enable Phantom Bots",
    **{name: details.spec_for(name)["text"] for name in DETAILS_CHECK_FIELDS},
}

RADIO_TEXTS = {
    "scrumming": "Accumulation Trading (Scrumming)",
    "extractor": "Base Currency Extractor (Multi-Target)",
}

BUTTON_TEXTS = {
    "info": " ℹ ",
}

LABEL_TEXTS = {
    "alt_list_heading": "Compatible alt pairs (auto-scanned):",
    "phantom_timeframes_heading": (
        "Active Timeframe — pick one, above this bot's TA Timeframe:"
    ),
    "scrumming_description": (
        "The core trading engine. Uses 12-indicator TA voting to optimize "
        "scrum-fold cycles relative to a Target Balance. Supports multi-timeframe "
        "Phantom Bot coordination, Landing Strip detection, MR Inspector "
        "Boosted Fold, and Smart Wire cross-compounding."
    ),
    "extractor_description": (
        "Grows a base-currency pool by extracting volatility from "
        "top-N */<base> alt pairs. Fires small artillery rounds into "
        "bearish alt signals; closes on bullish signals only if the "
        "exit nets MORE base units than it started with (double-layer "
        "valuation). Multi-pair by design — no spawn cascades, no "
        "phantoms. Per-position Manual Fire in the bot's detail "
        "dialog (Positions Held tab)."
    ),
}
MUTED_PROPERTY = "muted"
MUTED_VALUE = True
MUTED_LABELS = ("scrumming_description", "extractor_description")
WORD_WRAPPED_LABELS = (
    "asset_status",
    "pool_status",
    "scrumming_description",
    "extractor_description",
    "mode_refusal",
)

#: Each field's hover text, the ``DETAILS_OPTIONS`` and Open Position At rows
#: reading the text their Details controls show.
TOOL_TIPS = {
    **BOT_WIZARD_DESCRIPTIONS,
    EXTRACTOR_FEE_FIELD: BOT_WIZARD_DESCRIPTIONS["trading_fee"],
    **{
        name: details.TOOLTIPS[name]
        for name in (*DETAILS_OPTION_NAMES, details.WHOLE_UNIT_CONTROL)
    },
    SUB_SECTOR_COMBO: SUB_SECTOR_TOOLTIP,
}

INFO_BUTTON_COLOR = "#00ccff"
INFO_BUTTON_STYLE = (
    f"color: {INFO_BUTTON_COLOR}; font-weight: bold; "
    f"border: 1px solid {INFO_BUTTON_COLOR}; "
    "border-radius: 10px; padding: 2px 6px; margin-left: 4px; "
    "max-width: 28px;"
)
SKIN = {"info_button": INFO_BUTTON_COLOR}

TARGET_COMBO_MINIMUM_WIDTH_PX = 400
TARGET_COMBO_ICON_SIZE_PX = (20, 20)
ALT_LIST_MINIMUM_HEIGHT_PX = 280
ALT_LIST_ACCESSIBLE_NAME = "Target alt pairs"
ALT_LIST_SELECTION_MODE = "NoSelection"
SCROLL_FRAME_SHAPE = "NoFrame"
SCROLL_HORIZONTAL_POLICY = "ScrollBarAlwaysOff"
SCROLL_VERTICAL_POLICY = "ScrollBarAsNeeded"
SCROLL_WIDGET_RESIZABLE = True
OUTER_MARGINS = (0, 0, 0, 0)
OUTER_SPACING_PX = 0
GROUPS_MARGINS = (12, 12, 12, 12)
GROUPS_SPACING_PX = 10
FORM_HORIZONTAL_SPACING_PX = 18
FORM_VERTICAL_SPACING_PX = 8
FORM_LABEL_ALIGNMENT = "AlignRight|AlignVCenter"
FORM_FIELD_GROWTH = "AllNonFixedFieldsGrow"

ICON_SIZE_PX = 20
ICON_HUE_WHEEL = 360
ICON_SATURATION = 120
ICON_VALUE = 180
ICON_TEXT_COLOR = "#ffffff"
ICON_FONT_FAMILY = "Segoe UI"
ICON_FONT_SCALE = 0.45

VOLUME_BILLION = 1e9
VOLUME_MILLION = 1e6
VOLUME_THOUSAND = 1e3
VOLUME_BILLION_FORMAT = "${value:.1f}B"
VOLUME_MILLION_FORMAT = "${value:.1f}M"
VOLUME_THOUSAND_FORMAT = "${value:.0f}K"
NO_VOLUME_TEXT = EMPTY_TEXT
VOLUME_PART_FORMAT = "Vol: {text}"
VOLATILITY_PART_FORMAT = "Volat: {value:.1f}%"
LABEL_WITH_PARTS_FORMAT = "{base}  ({parts})"
PART_SEPARATOR = ", "
ALT_LABEL_WITH_VOLUME_FORMAT = "{base}  ({text})"

LOADING_FORMAT = "Loading from {exchange}..."
POOL_LOADING_FORMAT = "Loading {exchange} markets..."
FETCH_FAILED_FORMAT = "Failed to load markets: {error}"
FETCH_ERROR_LIMIT = 50
PAIR_COUNT_FORMAT = "{count} {base} pairs"
SORTED_BY_VOLUME_SUFFIX = " (sorted by volume)"
POOL_PAIR_COUNT_FORMAT = (
    "{count} */{base} pairs available. Leave all unchecked for "
    "auto-scan (top-N by volume)."
)
NO_PAIRS_DATA = EMPTY_TEXT

#: What the Target Asset row draws in place of a market, one ground each. The
#: first names the money leg the Base Currency row is on, the second names the
#: venue that recorded no market in the sector at all.
NO_PAIRS_IN_BASE_FORMAT = "No {sector} market quoted in {base}"
NO_SECTOR_MARKET_FORMAT = "No {sector} market recorded for {exchange}"
#: What the Target Asset row draws where no venue is named.
NO_VENUE_MARKET_FORMAT = "No venue is named, so no {sector} market is listed"
#: What the Target Asset row draws where the picked sub-sector holds no listed market.
NO_SUB_SECTOR_MARKET_FORMAT = "No {sector} market in {sub_sector} is quoted in {base}"
POOL_SIGIL = "*"

#: What a market no built bot variant trades carries beside its own entry. The
#: market keeps its place in the list and Finish refuses it.
UNTRADEABLE_LABEL_FORMAT = "{label} — no bot yet: {reason}"
UNTRADEABLE_COUNT_FORMAT = " ({count} cannot carry a bot)"
NO_CREATABLE_PAIR_TEXT = "No pair on this venue can carry a bot yet."

#: What the wizard says when Finish is pressed on a market one refusal names.
UNTRADEABLE_TITLE = "No bot can be created on this market"
UNTRADEABLE_FORMAT = (
    "This market is scanned and charted, and no bot can be created on it: "
    "{reason}.\n\nPick another market. Where the reason names a variant, the "
    "bot can be created once that variant is built."
)
UNTRADEABLE_REFUSAL_FORMAT = "No bot can be created on this market: {reason}."
#: The refusal each wizard check answers where no venue is picked.
NO_VENUE_REASON = "no venue is named, so no venue's rules can be read"

#: The asset page row naming the picked market's variant, keyed in ``ROW_LABELS``.
VARIANT_ROW = "variant"

#: What the variant row draws while the picked market's row carries no price.
NO_PRICE_TEXT = "No price is read for this market yet, so no variant is named."

#: Why ``picked_price`` reads no price on a venue no held connection serves.
NO_CONNECTION_FORMAT = (
    "No bot holds a connection to {venue}, so its price is not read and no "
    "variant is named."
)

#: Why ``picked_price`` reads no price where the venue's answer carried none.
NO_PRICE_ANSWER_FORMAT = (
    "{venue} answered no price for this market, so no variant is named: {why}"
)

#: The ``NO_PRICE_ANSWER_FORMAT`` reason for an answer carrying no last price.
NO_LAST_PRICE = "its answer carried no last price"

#: What a ``VenueWait`` asking ``picked_price`` names on the status line while it waits.
PRICE_READ_DOING = "Reading the picked market's price"

NO_INFO_FORMAT = "No info available for {symbol}"
INFO_TOOL_TIP_FORMAT = "Press to read what {symbol} is."


def info_tool_tip(symbol: Any, described: Any) -> str:
    """The info button's description for ``symbol``; the box ``show_info`` opens holds the full text."""
    if described:
        return INFO_TOOL_TIP_FORMAT.format(symbol=symbol)
    return NO_INFO_FORMAT.format(symbol=symbol)


INFO_TITLE_FORMAT = "Asset Info — {symbol}"
NO_DESCRIPTION_FORMAT = "{symbol}\nNo detailed description available for this asset."
INFO_BOX_ICON = "Information"

PHANTOM_SUPPORTED_TEXT = "supported"
PHANTOM_UNSUPPORTED_FORMAT = "NOT supported by {exchange}"
PHANTOM_UNKNOWN_EXCHANGE = "this exchange"
PHANTOM_TOOL_TIP_FORMAT = "Timeframe {timeframe}: {state}"
PHANTOM_CHECK_FORMAT = (
    "Tick to run the phantom on the {timeframe} timeframe. Ticking it clears the "
    "others."
)
PHANTOM_NOT_HIGHER_FORMAT = (
    "Timeframe {timeframe}: REFUSED, a phantom must sit above the bot's own "
    "TA Timeframe of {parent}"
)
PHANTOM_NOT_OFFERED_FORMAT = (
    "Timeframe {timeframe}: REFUSED, {exchange} does not offer it"
)

API_WARNING_TITLE = "Phantom Bots — API load warning"
API_WARNING_FORMAT = (
    "Enabling {count} phantom(s) on "
    "{exchange} may exceed the API-load safety "
    "threshold.\n\n{reason}"
)
API_WARNING_INFORMATIVE = (
    "Choose Back to reduce timeframes or disable phantoms. "
    "Choose Continue to proceed anyway (the bot will still "
    "be created; individual API calls may throttle)."
)
API_WARNING_ICON = "Warning"
API_WARNING_BACK_TEXT = "Back to adjust"
API_WARNING_CONTINUE_TEXT = "Continue anyway"
API_WARNING_BACK_ROLE = "RejectRole"
API_WARNING_CONTINUE_ROLE = "AcceptRole"

SAFE_EVENTS_REASON = "legacy processEvents site"

DEFAULT_TARGET_BALANCE_KEY = "default_target_balance"
DEFAULT_ENABLE_PHANTOMS_KEY = "default_enable_phantoms"
DEFAULT_PHANTOM_TIMEFRAME_KEY = "default_phantom_timeframe"
DEFAULT_LOCK_CANDLE_COUNT_KEY = "default_lock_candle_count"
BOT_VISIBILITY_KEY = "bot_visibility"
EXCHANGE_DISPLAY_KEY = "display_name"
EXCHANGE_ID_KEY = "exchange_id"
MARKET_SYMBOL_KEY = "symbol"
MARKET_BASE_KEY = "base"
MARKET_QUOTE_KEY = "quote"
MARKET_VOLUME_KEY = "volume"
MARKET_VOLATILITY_KEY = "volatility"

#: The last traded price a market row carries. `market_reason` measures the
#: venue's smallest order against it.
MARKET_PRICE_KEY = "price"

#: Why a market row carries no price, written by the caller that asked for one.
MARKET_PRICE_NOTE_KEY = "price_note"

#: The price of a market row's ``sizing.rate_symbol``, which ``picked_reads`` writes beside its price.
MARKET_RATE_KEY = "quote_rate"

#: What divides the base from the quote in a recorded market symbol.
MARKET_SYMBOL_SEPARATOR = "/"

#: The sector a wizard opened with no sector holds: the crypto product list.
SECTOR_DEFAULT = "crypto"

#: What the unit rule line says for each rule, naming the smallest move.
UNIT_RULE_FRACTIONAL_TEXT = (
    "This market divides, so the bot sizes in fractions of a unit."
)
UNIT_RULE_WHOLE_TEXT = "This market does not divide, so the bot sizes in whole units."
UNIT_RULE_UNREAD_TEXT = (
    "This venue published no size step for this market, so the smallest move is "
    "unread."
)

#: What the two-unit minimum says where one unit's price is unread.
POSITION_MINIMUM_NOTE_FORMAT = "A whole-unit position opens at {minimum} units."

#: What the two-unit minimum says where one unit's price is read.
POSITION_MINIMUM_COST_FORMAT = (
    "A whole-unit position opens at {minimum} units, which cost "
    "${needed:,.2f} at ${price:,.8f} a unit."
)

#: What the interval line says where ``100 / interval_pct`` is a whole number.
INTERVAL_UNITS_FORMAT = "One unit equals one {interval:g}% interval at {units:g} units."

#: What the interval line says where that figure carries a fraction, naming the
#: next whole unit a whole-unit position can hold.
INTERVAL_UNITS_PART_FORMAT = (
    "One unit equals one {interval:g}% interval at {units:g} units, so a "
    "whole-unit position reaches that interval at {whole} units."
)

#: What a position below the interval-matched size costs, said and not refused.
COARSE_POSITION_FORMAT = (
    "${balance:,.2f} buys {units:g} units, so one unit moves {share:g}% of the "
    "position against a {interval:g}% interval. The bot still trades; every "
    "move is coarser than the interval it was given."
)

#: What the Single Unit Tolerance line says, at one unit's price in dollars.
SINGLE_UNIT_TOLERANCE_FORMAT = (
    "Single Unit Tolerance: ${tolerance:,.2f}, one unit at the current price. "
    "The bot trades only once the position is this far from the Target "
    "Balance, and each trade takes whole units that leave the position within "
    "this amount of the Target, never past it."
)

#: The part each unit note is drawn under, one name per line.
UNIT_RULE_NOTE = "unit_rule_note"
UNIT_TOLERANCE_NOTE = "unit_tolerance_note"
UNIT_MINIMUM_NOTE = "unit_minimum_note"
UNIT_INTERVAL_NOTE = "unit_interval_note"
UNIT_COARSE_NOTE = "unit_coarse_note"
UNIT_NOTES = (
    UNIT_RULE_NOTE,
    UNIT_TOLERANCE_NOTE,
    UNIT_MINIMUM_NOTE,
    UNIT_INTERVAL_NOTE,
    UNIT_COARSE_NOTE,
)

REFUSAL_WRONG_NUMBER = "a number field takes a number, not {kind}"
REFUSAL_WRONG_CHECK = "a check box takes a whole number, not {kind}"
REFUSAL_WRONG_TEXT = "a text field takes text, not {kind}"
REFUSAL_TOO_LARGE = "this number is too large for the field to hold"
REFUSAL_NOT_A_WHOLE_NUMBER = "a whole-number field cannot hold {kind}"
REFUSAL_UNKNOWN_FIELD = "no field is named {name}"
REFUSAL_UNKNOWN_PAGE = "no page is named {name}"

INT32_MIN = -2147483648
INT32_MAX = 2147483647

OUTCOME_OPEN = "open"
OUTCOME_CANCELLED = "cancelled"
OUTCOME_FINISHED = "finished"
OUTCOMES = (OUTCOME_OPEN, OUTCOME_CANCELLED, OUTCOME_FINISHED)

REFUSAL_NONE = EMPTY_TEXT
REFUSAL_API_LOAD = "api_load"
REFUSAL_NOT_FINAL = "not_final_page"
REFUSAL_NO_ROUTE = "no_next_page"
REFUSAL_NO_HISTORY = "no_previous_page"
REFUSAL_PHANTOM_NOT_HIGHER = "phantom_not_higher"
REFUSAL_PHANTOM_NOT_OFFERED = "phantom_not_offered"
REFUSAL_UNTRADEABLE = "market_untradeable"
REFUSAL_NO_VARIANT = "sector_variant_unbuilt"
REFUSAL_TYPES = (
    REFUSAL_NONE,
    REFUSAL_API_LOAD,
    REFUSAL_NOT_FINAL,
    REFUSAL_NO_ROUTE,
    REFUSAL_NO_HISTORY,
    REFUSAL_PHANTOM_NOT_HIGHER,
    REFUSAL_PHANTOM_NOT_OFFERED,
    REFUSAL_UNTRADEABLE,
    REFUSAL_NO_VARIANT,
)

WIZARD_SET_WINDOW_TITLE = "wizard.setWindowTitle"
WIZARD_SET_ACCESSIBLE_NAME = "wizard.setAccessibleName"
WIZARD_SET_ACCESSIBLE_DESCRIPTION = "wizard.setAccessibleDescription"
WIZARD_SET_MINIMUM_SIZE = "wizard.setMinimumSize"
WIZARD_RESIZE = "wizard.resize"
WIZARD_SET_PAGE = "wizard.setPage"
WIZARD_SET_START_ID = "wizard.setStartId"
WIZARD_REJECT = "wizard.reject"
WIZARD_ACCEPT = "wizard.accept"
WIZARD_NEXT = "wizard.next"
WIZARD_BACK = "wizard.back"
PAGE_SET_TITLE = "page.setTitle"
PAGE_SET_SUB_TITLE = "page.setSubTitle"
PAGE_ENTERED = "page.entered"
GROUP_SET_VISIBLE = "group.setVisible"
NUMBER_SET_VALUE = "number.setValue"
CHECK_SET_CHECKED = "check.setChecked"
RADIO_SET_CHECKED = "radio.setChecked"
RADIO_SET_TEXT = "radio.setText"
RADIO_SET_VISIBLE = "radio.setVisible"
COMBO_SET_CURRENT_INDEX = "combo.setCurrentIndex"
COMBO_CLEAR = "combo.clear"
COMBO_ADD_ITEM = "combo.addItem"
COMBO_SET_ITEM_TEXT = "combo.setItemText"
TEXT_SET_TEXT = "line.setText"
LIST_CLEAR = "list.clear"
LIST_ADD_ITEM = "list.addItem"
LABEL_SET_TEXT = "label.setText"
CHECK_SET_ENABLED = "check.setEnabled"
CHECK_SET_TOOL_TIP = "check.setToolTip"
BUTTON_SET_TOOL_TIP = "button.setToolTip"
SAFE_PROCESS_EVENTS = "wizard.safeProcessEvents"
MARKET_FETCH = "wizard.fetchMarkets"
LOAD_MONITOR_CALL = "wizard.shouldAllowPhantomSet"
MESSAGE_BOX_INFORMATION = "messageBox.information"
MESSAGE_BOX_WARNING = "messageBox.warning"

CALL_NAMES = (
    WIZARD_SET_WINDOW_TITLE,
    WIZARD_SET_ACCESSIBLE_NAME,
    WIZARD_SET_ACCESSIBLE_DESCRIPTION,
    WIZARD_SET_MINIMUM_SIZE,
    WIZARD_RESIZE,
    WIZARD_SET_PAGE,
    WIZARD_SET_START_ID,
    WIZARD_REJECT,
    WIZARD_ACCEPT,
    WIZARD_NEXT,
    WIZARD_BACK,
    PAGE_SET_TITLE,
    PAGE_SET_SUB_TITLE,
    PAGE_ENTERED,
    GROUP_SET_VISIBLE,
    NUMBER_SET_VALUE,
    CHECK_SET_CHECKED,
    RADIO_SET_CHECKED,
    RADIO_SET_TEXT,
    RADIO_SET_VISIBLE,
    COMBO_SET_CURRENT_INDEX,
    COMBO_CLEAR,
    COMBO_ADD_ITEM,
    COMBO_SET_ITEM_TEXT,
    TEXT_SET_TEXT,
    LIST_CLEAR,
    LIST_ADD_ITEM,
    LABEL_SET_TEXT,
    CHECK_SET_ENABLED,
    CHECK_SET_TOOL_TIP,
    BUTTON_SET_TOOL_TIP,
    SAFE_PROCESS_EVENTS,
    MARKET_FETCH,
    LOAD_MONITOR_CALL,
    MESSAGE_BOX_INFORMATION,
    MESSAGE_BOX_WARNING,
)

ACTIONS = {
    "asset_exchange.currentIndexChanged": "on_exchange_changed",
    "asset_base.currentIndexChanged": "filter_assets",
    "asset_target.currentIndexChanged": "update_info",
    "info_button.clicked": "show_info",
    "pool_exchange.currentIndexChanged": "on_pool_exchange_changed",
    "pool_base.currentIndexChanged": "refresh_alt_list",
    "visibility.currentIndexChanged": "on_visibility_changed",
    "wizard.currentIdChanged": "on_page_changed",
}
RUNTIME_CONNECT_TOTAL = 8
SOURCE_CONNECT_TOTAL = 8

SIGNAL_NAMES: tuple[str, ...] = ()
SIGNAL_EMIT_TOTAL = 0
TIMERS: dict[str, int] = {}
TIMERS_STARTED: tuple[str, ...] = ()
TIMER_DELAYS_MS: tuple[int, ...] = ()
THREADS_BUILT: tuple[str, ...] = ()
THREADS_STARTED: tuple[str, ...] = ()
BUS_TOPICS: tuple[str, ...] = ()
BUS_EMITS: tuple[str, ...] = ()

STEP_NAMES = (
    "mode",
    "numbers",
    "checks",
    "radios",
    "combo_indexes",
    "texts",
    "exchange_index",
    "asset_sector",
    "grid_pages",
    "pool_exchange_index",
    "markets",
    "target_index",
    "show_info",
    "descriptions",
    "phantom_timeframes",
    "exchange_id",
    "api_load",
    "walk",
)

WALK_NEXT = "next"
WALK_BACK = "back"
WALK_CANCEL = "cancel"
WALK_FINISH = "finish"
WALK_STEPS = (WALK_NEXT, WALK_BACK, WALK_CANCEL, WALK_FINISH)
WALK_TOOLTIPS = {
    WALK_NEXT: "Go to the next page.",
    WALK_BACK: "Go back to the previous page.",
    WALK_CANCEL: "Close the wizard without creating a bot.",
    WALK_FINISH: "Create the bot from the choices on these pages.",
}

C_LONG_MIN = -9223372036854775808
C_LONG_MAX = 9223372036854775807


def as_plain_number(value: Any) -> float:
    """Give back `value` as the number a Qt spin box is handed.

    Exact types only, so a bool or a float subclass cannot slip through
    a subclass test and be coerced as something it is not. Text and
    nothing are refused; a whole number outside what the platform holds
    overflows.
    """
    if type(value) is bool:
        return float(value)
    if type(value) is int:
        if not C_LONG_MIN <= value <= C_LONG_MAX:
            raise OverflowError(REFUSAL_TOO_LARGE)
        return float(value)
    if type(value) is float:
        return value
    raise TypeError(REFUSAL_WRONG_NUMBER.format(kind=type(value).__name__))


def _held_in_range(number: float, spec: dict) -> float:
    """`number` held inside the field's range, then rounded to its decimals.

    The range is applied first: a number with more digits than the
    decimal arithmetic holds is out of range anyway, and rounding it
    first raises where the spin box simply clamps.
    """
    lowest = spec["minimum"]
    highest = spec["maximum"]
    if spec["kind"] == SPIN_INT:
        return max(int(lowest), min(int(highest), int(number)))
    held = max(float(lowest), min(float(highest), number))
    return float(
        Decimal(held).quantize(
            Decimal(1).scaleb(-spec["decimals"]), rounding=ROUND_HALF_UP
        )
    )


def stored_number(value: Any, spec: dict) -> Optional[float]:
    """The stored figure one wizard field may hold, or None for one it may not.

    `as_box_figure` is the admission, the rule the bot's own money path reads,
    so a stored flag, a text number, a not-a-number, an endless number, an
    integer too large for a float and a figure outside the field's own span
    each answer None.
    """
    from ...trading.container.config import as_box_figure

    return as_box_figure(value, spec["minimum"], spec["maximum"])


def number_value(value: Any, spec: dict) -> float:
    """Give back the number a Qt spin box keeps for `value`.

    Text is refused. A whole number too large for the field to hold is
    refused. On a decimal field not-a-number and plus-infinity both
    settle on the field's highest value and minus-infinity on its
    lowest; a whole-number field refuses all three. Anything else is
    rounded to the field's decimal places, half away from zero, then
    held inside the range.
    """
    number = as_plain_number(value)
    whole_only = spec["kind"] == SPIN_INT
    if math.isnan(number) or math.isinf(number):
        if whole_only:
            raise OverflowError(REFUSAL_TOO_LARGE)
        if math.isnan(number) or number > 0:
            return float(spec["maximum"])
        return float(spec["minimum"])
    return _held_in_range(number, spec)


def check_value(value: Any) -> bool:
    """Give back the state a Qt check box keeps for `value`.

    Exact types only. A whole number becomes on or off. Text, nothing
    and a fraction are refused, and a whole number too large to hold
    overflows.
    """
    if type(value) is bool:
        return value
    if type(value) is float:
        raise TypeError(REFUSAL_NOT_A_WHOLE_NUMBER.format(kind=type(value).__name__))
    if type(value) is int:
        if not C_LONG_MIN <= value <= C_LONG_MAX:
            raise OverflowError(REFUSAL_TOO_LARGE)
        return bool(value)
    raise TypeError(REFUSAL_WRONG_CHECK.format(kind=type(value).__name__))


def text_value(value: Any) -> str:
    """Give back the text a Qt text field keeps for `value`."""
    if value is None:
        return EMPTY_TEXT
    if type(value) is str:
        return value
    raise TypeError(REFUSAL_WRONG_TEXT.format(kind=type(value).__name__))


def list_position(index: Any, count: int) -> int:
    """The position a Qt drop-down settles on for `index` in `count` items.

    Exact types only. A fraction is cut towards zero, and a position
    outside the list leaves no entry selected, which the drop-down
    reports as -1 whatever number it was given.
    """
    if type(index) is float:
        if not math.isfinite(index):
            raise OverflowError(REFUSAL_TOO_LARGE)
        whole = int(index)
    elif type(index) is int:
        whole = index
    else:
        raise TypeError(REFUSAL_WRONG_NUMBER.format(kind=type(index).__name__))
    if not INT32_MIN <= whole <= INT32_MAX:
        raise OverflowError(REFUSAL_TOO_LARGE)
    if 0 <= whole < count:
        return whole
    return -1


def readable_list(value: Any) -> Optional[list]:
    """The entries a list carries, nothing where the value is not a list."""
    if isinstance(value, (list, tuple)):
        return list(value)
    return None


def readable_bag(value: Any) -> dict:
    """The pairs a bag carries, empty where the value is not a bag."""
    return dict(value) if isinstance(value, dict) else {}


def readable_markets(markets: Any) -> dict:
    """Every venue's market rows, with anything that is not a row left out."""
    return {
        name: [readable_bag(one) for one in (readable_list(rows) or [])]
        for name, rows in readable_bag(markets).items()
    }


def bag_text(bag: Any, key: str) -> str:
    """The text one bag carries at ``key``, empty where it carries none."""
    found = readable_bag(bag).get(key, EMPTY_TEXT)
    return found if type(found) is str else EMPTY_TEXT


def bag_number(bag: Any, key: str) -> Optional[float]:
    """The number one bag carries at ``key``, nothing where it carries none.

    ``as_finite_float`` is the admission, so a stored flag, a not-a-number, an
    endless number and an integer too large for a float each answer nothing.
    """
    from ...trading.container.config import as_finite_float

    return as_finite_float(readable_bag(bag).get(key))


def recorded_venue_rows(venue: Any, asset_class: Any = "") -> dict:
    """Every market rule row recorded for ``venue`` by symbol, read through ``class_rows`` for ``asset_class`` with no venue call."""
    from ...exchange.market_rules_store import class_rows

    return class_rows(str(venue or ""), str(asset_class or ""))


def rules_from_row(row: Any) -> Any:
    """The ``MarketRules`` one recorded row describes, ``read`` False for a row
    the recording does not hold.

    The numeric, the text and the mark rule groups are each read with the
    store's own reader, so a mark the recording holds reaches
    ``clearing_refusal`` on this page exactly as it reaches the order path.
    """
    from ...exchange.base import MarketRules
    from ...exchange.market_rules_store import (
        FLAG_RULE_FIELDS,
        RULE_FIELDS,
        TEXT_RULE_FIELDS,
        rule_flag,
        rule_text,
        rule_value,
    )

    if not isinstance(row, dict):
        return MarketRules(read=False)
    # market_reason holds no venue name, so the recorded declaration is the only
    # order-type source here.
    return MarketRules(
        read=True,
        **{name: rule_value(row.get(name)) for name in RULE_FIELDS},
        **{name: rule_text(row.get(name)) for name in TEXT_RULE_FIELDS},
        **{name: rule_flag(row.get(name)) for name in FLAG_RULE_FIELDS},
    )


def quote_currency(symbol: Any) -> str:
    """``market_rules_store.quote_currency`` read for one recorded symbol: the
    money leg, with the settle leg and the expiry date stripped.

    The store owns the reading, so the base drop-down here and
    ``execution._venue_quote_currency`` on the order path cannot name one market
    two different currencies.
    """
    from ...exchange.market_rules_store import quote_currency as money_leg

    return money_leg(symbol)


def market_is_contract(symbol: Any) -> bool:
    """``market_rules_store.is_contract`` read for one recorded symbol, True for
    a perpetual and a dated contract and False for a spot pair."""
    from ...exchange.market_rules_store import is_contract

    return is_contract(symbol)


def asked_venue_first(exchanges: Any, exchange_id: Any) -> list:
    """``exchanges`` with the row naming ``exchange_id`` first, in their own
    order where ``exchange_id`` is empty."""
    asked = str(exchange_id or "")
    rows = list(exchanges or [])
    if not asked:
        return rows
    return sorted(rows, key=lambda one: str(one.get("exchange_id", "")) != asked)


def venue_offered(exchanges: Any, exchange_id: Any) -> bool:
    """True when ``exchange_id`` is empty or a row of ``exchanges`` names it."""
    asked = str(exchange_id or "")
    return not asked or any(
        str(one.get("exchange_id", "")) == asked for one in exchanges or []
    )


def recorded_market_rows(venue: Any, asset_class: Any = "") -> list:
    """One market row per pair the recording holds for ``venue``, in symbol
    order, each carrying its symbol, base and quote and no traded figure.

    Both builds' asset and pool pages list these, and ``asset_class`` keeps only
    the rows recorded under that class. The quote is the money leg
    ``quote_currency`` reads, so a contract row carries the currency it settles
    in rather than the settle leg joined to it.
    """
    asked = str(asset_class or "").strip().lower()
    rows = recorded_venue_rows(venue, asked)
    found = []
    for symbol in sorted(rows):
        if asked:
            from ...exchange.market_rules_store import CLASS_FIELD

            held = rows.get(symbol) or {}
            if str(held.get(CLASS_FIELD, "") or "").lower() != asked:
                continue
        base = str(symbol).partition(MARKET_SYMBOL_SEPARATOR)[0]
        quote = quote_currency(symbol)
        if not base or not quote:
            continue
        found.append(
            {
                MARKET_SYMBOL_KEY: symbol,
                MARKET_BASE_KEY: base,
                MARKET_QUOTE_KEY: quote,
                MARKET_VOLUME_KEY: 0,
                MARKET_VOLATILITY_KEY: 0,
            }
        )
    return found


def base_items_for(rows: Any) -> list:
    """Every entry the base drop-down offers over one venue's market rows:
    ``COMBO_FIELDS["base"]`` in its declared order, then every further
    ``MARKET_QUOTE_KEY`` the rows hold, in name order.

    A market whose money leg no entry names cannot be reached through
    ``filter_assets``, so the rows decide the entries beyond the declared ones.
    """
    declared = list(COMBO_FIELDS["base"])
    named = {label for label, _value in declared}
    held = money_legs_held(rows)
    return declared + [[quote, None] for quote in sorted(held - named)]


def money_legs_held(rows: Any) -> set:
    """Every money leg one venue's market rows quote a market in, upper-cased.

    ``base_items_for`` offers these entries and ``opening_base_index`` picks the
    one the Base Currency row opens on, so one reading decides both.
    """
    return {
        quote.strip().upper()
        for row in readable_list(rows) or []
        if (quote := bag_text(row, MARKET_QUOTE_KEY))
    }


def opening_base_index(labels: Any, rows: Any, picked: Any = "") -> int:
    """The position in ``labels`` of the money leg the Base Currency row opens
    on: ``picked`` where ``rows`` quote a market in it, else the first label they
    quote a market in, else 0.

    ``base_items_for`` keeps the declared legs in their declared order, so a
    sector quoting a market in the first declared leg still opens on it, and a
    sector quoting a market in none of them opens on a leg it does quote rather
    than on an empty Target Asset row. One reading serves the Qt page and the
    surface the React page reads, so neither opens on a leg the other does not.
    """
    offered = [str(one or "").strip().upper() for one in (readable_list(labels) or [])]
    held = money_legs_held(rows)
    asked = str(picked or "").strip().upper()
    if asked in held and asked in offered:
        return offered.index(asked)
    for at, one in enumerate(offered):
        if one in held:
            return at
    return 0


def no_pairs_reason(
    rows: Any, base: Any, sector: Any, venue: Any, sub_sector: Any = EMPTY_TEXT
) -> str:
    """Why the Target Asset row draws no market: ``NO_VENUE_MARKET_FORMAT`` where ``venue`` names no venue.

    ``NO_SECTOR_MARKET_FORMAT`` where the venue recorded no market in the sector,
    and ``NO_PAIRS_IN_BASE_FORMAT`` where the picked money leg quotes none of its markets.
    """
    from .asset_class_surface import display_name

    named = display_name(normalise_sector(sector))
    if not str(venue or EMPTY_TEXT):
        return NO_VENUE_MARKET_FORMAT.format(sector=named)
    if not readable_list(rows):
        return NO_SECTOR_MARKET_FORMAT.format(
            sector=named, exchange=str(venue).capitalize()
        )
    if str(sub_sector or EMPTY_TEXT):
        return NO_SUB_SECTOR_MARKET_FORMAT.format(
            sector=named,
            sub_sector=sub_sector,
            base=str(base or "").strip().upper(),
        )
    return NO_PAIRS_IN_BASE_FORMAT.format(
        sector=named, base=str(base or "").strip().upper()
    )


def normalise_sector(name: Any) -> str:
    """``asset_class_surface.normalise`` read for ``name``, ``SECTOR_DEFAULT``
    where it is empty, so a wizard opened with no sector lists crypto."""
    from .asset_class_surface import normalise

    held = normalise(name)
    return held or SECTOR_DEFAULT


def market_unit_rule(rows: Any, market: Any, sector: Any = "", venue: Any = "") -> str:
    """The unit rule governing one market, through ``sizing.market_unit_rule``.

    The market's own recorded ``amount_increment`` answers first and the
    ``sector`` row answers only where the venue published no step, so a
    tokenised metal in a whole-unit sector still reads as fractional.
    """
    from ...trading.scrumming.sizing import market_unit_rule as rule_for

    symbol = bag_text(market, MARKET_SYMBOL_KEY)
    if not symbol:
        return EMPTY_TEXT
    rules = rules_from_row(readable_bag(rows).get(symbol))
    held = rule_for(
        rules,
        normalise_sector(sector),
        str(venue or EMPTY_TEXT),
    )
    return str(held or EMPTY_TEXT)


def sector_variant_name(sector: Any) -> str:
    """The Scrumming variant one sector names, through ``sizing.sector_variant``.

    ``sector`` is read as given, so a sector ``sizing.SECTOR_VARIANTS`` holds no
    row for answers the unbuilt name ``variant_offered`` then refuses.
    """
    from ...trading.scrumming.sizing import quote_rate, sector_variant

    return str(sector_variant(str(sector or ""), rate=quote_rate("", None)))


def offered_variants(sector: Any) -> tuple:
    """``bot_variants.sector_offers`` of ``sector``: every variant Create Bot lists under it."""
    from ...trading.bot_variants import sector_offers

    return sector_offers(str(sector or ""))


def scrumming_offers(sector: Any) -> tuple:
    """The ``offered_variants`` of ``sector`` that ``sizing.variant_built`` holds, ``VARIANT_EXTRACTOR`` left out."""
    from ...trading.bot_variants import VARIANT_EXTRACTOR
    from ...trading.scrumming.sizing import variant_built

    return tuple(
        one
        for one in offered_variants(sector)
        if one != VARIANT_EXTRACTOR and variant_built(one)
    )


def variant_offered(sector: Any) -> bool:
    """True while ``scrumming_offers`` of ``sector`` holds a variant."""
    return bool(scrumming_offers(sector))


def extractor_offered(sector: Any) -> bool:
    """True while ``offered_variants`` of ``sector`` holds ``bot_variants.VARIANT_EXTRACTOR``."""
    from ...trading.bot_variants import VARIANT_EXTRACTOR

    return VARIANT_EXTRACTOR in offered_variants(sector)


def extractor_sectors() -> list:
    """The sectors ``bot_variants.EXTRACTOR_SECTORS`` names, sorted."""
    from ...trading.bot_variants import EXTRACTOR_SECTORS as held

    return sorted(held)


#: The mode page's line under the Scrumming row, naming every ``scrumming_offers`` variant.
VARIANTS_LINE_FORMAT = (
    "Variants under {sector}: {names}. The Select Asset Pair page names the one "
    "the picked market trades under."
)

#: Why the asset page refuses a market whose variant ``offered_variants`` of its sector lacks.
NOT_OFFERED_FORMAT = (
    "{variant} is not offered under {sector}, so no bot is made on this market"
)


def variants_line(sector: Any) -> str:
    """``VARIANTS_LINE_FORMAT`` naming every ``scrumming_offers`` variant of ``sector``, empty for none."""
    from .asset_class_surface import display_name

    held = scrumming_offers(sector)
    if not held:
        return EMPTY_TEXT
    return VARIANTS_LINE_FORMAT.format(
        sector=display_name(sector), names=", ".join(held)
    )


def mode_offer(sector: Any) -> dict:
    """The text each engine row carries on the mode page for one sector, and
    ``EMPTY_TEXT`` for a row that sector does not offer.

    The Scrumming row carries the first ``scrumming_offers`` variant, the
    sector's own, and the Extractor row reaches ``extractor_offered`` sectors.
    """
    offered = scrumming_offers(sector)
    return {
        SCRUMMING_MODE: offered[0] if offered else EMPTY_TEXT,
        EXTRACTOR_MODE: (
            RADIO_TEXTS[EXTRACTOR_MODE] if extractor_offered(sector) else EMPTY_TEXT
        ),
    }


def mode_offered(sector: Any) -> list:
    """Every engine name the mode page offers for one sector, in page order."""
    offer = mode_offer(sector)
    return [name for name in MODES if offer[name]]


def mode_refusal(sector: Any) -> str:
    """Why the mode page offers no Scrumming variant for one sector, worded as
    ``sizing.UNTRADEABLE_REASON_FORMAT`` words a market's refusal.

    Empty while the variant is built, so a sector naming a built variant draws
    no refusal line.
    """
    if variant_offered(sector):
        return EMPTY_TEXT
    from ...trading.scrumming.sizing import (
        SECTOR_MARKET_FORMAT,
        UNTRADEABLE_REASON_FORMAT,
    )

    return UNTRADEABLE_REASON_FORMAT.format(
        variant=sector_variant_name(sector),
        market=SECTOR_MARKET_FORMAT.format(sector=str(sector or "")),
    )


#: The grids the asset page draws, top to bottom, each by the name a press reports.
EXCHANGE_GRID = "exchange"
SECTOR_GRID = "sector"
GROUP_GRID = SUB_SECTOR_COMBO
BASE_GRID = BASE_COMBO_NAME
TARGET_GRID = "target"
ASSET_GRIDS = (EXCHANGE_GRID, SECTOR_GRID, GROUP_GRID, BASE_GRID, TARGET_GRID)
GRID_HEADINGS = {
    EXCHANGE_GRID: "Exchange",
    SECTOR_GRID: "Sector",
    GROUP_GRID: "Sub-sector",
    BASE_GRID: "Base Currency",
    TARGET_GRID: "Target Asset",
}

#: What a grid holding no entry draws in place of its buttons.
GRID_EMPTY_NOTES = {
    EXCHANGE_GRID: (
        "No exchange's API is active. An exchange joins this grid once its "
        "venue answers a call."
    ),
    SECTOR_GRID: "Press an exchange above to list its sectors.",
    GROUP_GRID: EMPTY_TEXT,
    BASE_GRID: "This exchange quotes no market in this sector.",
    TARGET_GRID: EMPTY_TEXT,
}
#: The row label beside the asset page's information button, under the grids.
INFO_ROW_LABEL = "Asset Info:"
EXCHANGE_GRID_TOOLTIP = "{name}: its API answered. Press it to list its markets."
SECTOR_GRID_TOOLTIP = "List the {name} markets of this exchange."
BASE_GRID_TOOLTIP = "List the markets quoted in {name}."

#: The ``picked`` an ``asset_grid`` reads while no entry carries the picked value.
NO_GRID_PICK = -1


def venue_active(venue: Any, states: Any) -> bool:
    """True while ``states`` is None, or ``settings_dialog_surface.venue_state`` of ``venue`` reads ``VENUE_STATE_VALIDATED``."""
    if states is None:
        return True
    from .settings_dialog_surface import VENUE_STATE_VALIDATED, venue_state

    return venue_state(venue, states) == VENUE_STATE_VALIDATED


def active_index(items: Any, at: Any, states: Any) -> int:
    """``at`` while the ``items`` venue there is ``venue_active``, else the first active one, else ``NO_GRID_PICK``."""
    held = readable_list(items) or []
    venues = [str(one[1]) if isinstance(one, (list, tuple)) else "" for one in held]
    shown = at if type(at) is int and 0 <= at < len(venues) else NO_GRID_PICK
    if shown != NO_GRID_PICK and venue_active(venues[shown], states):
        return shown
    return next(
        (index for index, one in enumerate(venues) if venue_active(one, states)),
        NO_GRID_PICK,
    )


def exchange_grid_entries(items: Any, states: Any) -> list:
    """One ``[text, value, tooltip, accent]`` entry per ``items`` venue ``venue_active`` holds, its value the venue's place in ``items``."""
    from .settings_dialog_surface import VENUE_STATE_VALIDATED, venue_state_colour

    accent = venue_state_colour(VENUE_STATE_VALIDATED)
    found = []
    for at, one in enumerate(readable_list(items) or []):
        text, venue = str(one[0]), str(one[1])
        if venue and venue_active(venue, states):
            found.append([text, at, EXCHANGE_GRID_TOOLTIP.format(name=text), accent])
    return found


def sector_grid_entries(venue: Any, current: Any) -> list:
    """One entry per sector ``asset_class_surface.venue_classes`` gives ``venue``, in ``asset_classes`` order, ``current`` first where ``venue`` serves none of it."""
    from . import asset_class_surface as acs

    served = acs.venue_classes(venue)
    keys = [one for one in acs.asset_classes() if one in served]
    held = normalise_sector(current)
    if held not in keys:
        keys.insert(0, held)
    found = []
    for one in keys:
        name = acs.display_name(one)
        found.append(
            [name, one, SECTOR_GRID_TOOLTIP.format(name=name), acs.accent(one)]
        )
    return found


def listed_grid_entries(items: Any, accent: Any, tooltip: Any = EMPTY_TEXT) -> list:
    """One entry per ``items`` pair: its label, its place in ``items``, ``tooltip`` formatted with the label, and ``accent``."""
    return [
        [str(one[0]), at, str(tooltip).format(name=one[0]), accent]
        for at, one in enumerate(readable_list(items) or [])
        if isinstance(one, (list, tuple))
    ]


def target_grid_entries(names: Any, labels: Any, reasons: Any, accent: Any) -> list:
    """One entry per listed market: its ``names`` text, its place, its ``labels`` line with any ``reasons`` refusal as tooltip, ``ds.ERROR`` while refused."""
    from .. import design_system as ds

    held_labels = readable_list(labels) or []
    held_reasons = readable_list(reasons) or []
    found = []
    for at, name in enumerate(readable_list(names) or []):
        line = str(held_labels[at]) if at < len(held_labels) else str(name)
        reason = str(held_reasons[at] or EMPTY_TEXT) if at < len(held_reasons) else ""
        tip = (
            UNTRADEABLE_LABEL_FORMAT.format(label=line, reason=reason)
            if reason
            else line
        )
        found.append([str(name), at, tip, ds.ERROR if reason else accent])
    return found


def asset_grid(
    name: Any,
    entries: Any,
    picked: Any,
    page: Any = None,
    accent: Any = EMPTY_TEXT,
    note: Any = None,
) -> dict:
    """One asset page grid: the ``grid_cells`` page of ``entries`` holding the entry valued ``picked``, or ``page`` where named, and ``grid_pages`` in ``accent``.

    Every Create Bot grid reads this, as the Exchange Status array reads ``grid_cells`` and ``grid_pages``.
    """
    from .asset_class_surface import button_style
    from .settings_dialog_surface import (
        VENUE_BUTTON_LINES,
        grid_cells,
        grid_pages,
        venue_page_holding,
    )

    held = [list(one) for one in readable_list(entries) or []]
    at = next(
        (index for index, one in enumerate(held) if one[1] == picked), NO_GRID_PICK
    )
    shown = venue_page_holding(max(at, 0)) if page is None else page
    cells = []
    for index, cell in grid_cells(len(held), shown):
        text, value, tooltip, colour = held[index][:4]
        one = {
            "at": index,
            "text": text,
            "value": value,
            "tooltip": tooltip,
            "accent": colour,
            "checked": index == at,
            "style_sheet": button_style(colour, cell),
        }
        one.update(cell)
        cells.append(one)
    empty = GRID_EMPTY_NOTES.get(name, EMPTY_TEXT) if note is None else str(note)
    return {
        "name": name,
        "heading": GRID_HEADINGS.get(name, EMPTY_TEXT),
        "note": EMPTY_TEXT if held else empty,
        "count": len(held),
        "picked": at,
        "lines": VENUE_BUTTON_LINES,
        "cells": cells,
        "pages": grid_pages(len(held), shown, accent),
    }


def recorded_market_rules(rows: Any, market: Any) -> Any:
    """The ``MarketRules`` the recording holds for one market, through ``rules_from_row``; None with no symbol."""
    symbol = bag_text(market, MARKET_SYMBOL_KEY)
    if not symbol:
        return None
    return rules_from_row(readable_bag(rows).get(symbol))


def picked_variant(
    rules: Any,
    sector: Any,
    price: Any,
    balance_usd: Any,
    interval_pct: Any,
    rate: Any,
) -> str:
    """``bot_variants.bot_variant`` of a Scrumming bot at ``price``, ``rate``, Target Balance and interval."""
    from ...trading.bot_variants import bot_variant
    from ...trading.scrumming.sizing import bot_scrum_excess_usd

    held = float(price) if type(price) in (int, float) and price > 0 else None
    return bot_variant(
        SCRUMMING_MODE,
        normalise_sector(sector),
        rules,
        held,
        bot_scrum_excess_usd(balance_usd, interval_pct),
        rate=rate,
    )


def whole_unit_offered(variant: Any) -> bool:
    """True while ``variant`` owns ``bot_variants.OPEN_POSITION_AT``, the Whole-Unit group's one option."""
    from ...trading.bot_variants import OPEN_POSITION_AT, owns

    return owns(variant, OPEN_POSITION_AT)


def market_expires(rows: Any, market: Any) -> bool:
    """True while the recording holds an expiry epoch for one market, read
    through ``MarketRules.expires``.

    The expiry is the market's own, so a sector holding both dated contracts
    and undated ones answers per market.
    """
    symbol = bag_text(market, MARKET_SYMBOL_KEY)
    if not symbol:
        return False
    rules = rules_from_row(readable_bag(rows).get(symbol))
    return bool(getattr(rules, "expires", False))


def sizes_in_whole_units(rule: Any) -> bool:
    """True while ``rule`` is ``sizing.WHOLE_UNITS``."""
    from ...trading.scrumming.sizing import WHOLE_UNITS

    return str(rule) == WHOLE_UNITS


def whole_unit_minimum() -> int:
    """``sizing.WHOLE_UNIT_POSITION_MINIMUM``, the units a whole-unit position
    opens at, read from the engine so the wizard states no second figure."""
    from ...trading.scrumming.sizing import WHOLE_UNIT_POSITION_MINIMUM

    return int(WHOLE_UNIT_POSITION_MINIMUM)


def interval_unit_count(interval_pct: Any) -> Optional[float]:
    """The units at which one unit equals one scrumming interval:
    ``100 / interval_pct``.

    None where ``interval_pct`` is not a positive finite number, which is the
    same unknown the position lines answer for an unread figure.
    """
    if type(interval_pct) not in (int, float):
        return None
    held = float(interval_pct)
    if not math.isfinite(held) or held <= 0.0:
        return None
    return 100.0 / held


def whole_interval_units(interval_pct: Any) -> Optional[int]:
    """``interval_unit_count`` raised to the next whole unit, because a
    whole-unit position cannot hold a fraction of one."""
    held = interval_unit_count(interval_pct)
    if held is None:
        return None
    return int(math.ceil(held))


def position_unit_count(balance_usd: Any, price: Any) -> Optional[float]:
    """The units ``balance_usd`` buys at ``price``, None for either figure
    unread or a price at or below zero."""
    if type(balance_usd) not in (int, float) or type(price) not in (int, float):
        return None
    held, each = float(balance_usd), float(price)
    if not math.isfinite(held) or not math.isfinite(each) or each <= 0.0:
        return None
    if held < 0.0:
        return None
    return held / each


def unit_share_pct(units: Any) -> Optional[float]:
    """The share of a position one unit moves: ``100 / units``.

    None for a unit count that is not a positive finite number.
    """
    if type(units) not in (int, float):
        return None
    held = float(units)
    if not math.isfinite(held) or held <= 0.0:
        return None
    return 100.0 / held


def position_minimum_note(price: Any) -> str:
    """The two-unit minimum a whole-unit position opens at, carrying what it
    costs where ``price`` is read and the count alone where it is not."""
    from ...trading.scrumming.sizing import (
        WHOLE_UNIT_POSITION_MINIMUM,
        whole_unit_position_usd,
    )

    needed = whole_unit_position_usd(price)
    if needed is None:
        return POSITION_MINIMUM_NOTE_FORMAT.format(minimum=WHOLE_UNIT_POSITION_MINIMUM)
    return POSITION_MINIMUM_COST_FORMAT.format(
        minimum=WHOLE_UNIT_POSITION_MINIMUM,
        needed=needed,
        price=float(price),
    )


def interval_units_note(interval_pct: Any) -> str:
    """The position at which one unit equals one interval, empty where
    ``interval_unit_count`` reads no figure."""
    units = interval_unit_count(interval_pct)
    whole = whole_interval_units(interval_pct)
    if units is None or whole is None:
        return EMPTY_TEXT
    shown = round(units, 2)
    if float(whole) == shown:
        return INTERVAL_UNITS_FORMAT.format(interval=float(interval_pct), units=shown)
    return INTERVAL_UNITS_PART_FORMAT.format(
        interval=float(interval_pct), units=shown, whole=whole
    )


def coarse_position_note(balance_usd: Any, price: Any, interval_pct: Any) -> str:
    """What a position below the interval-matched size costs, empty at or above
    it and empty while either figure is unread.

    The note states the coarseness and never refuses a coarse position.
    """
    units = position_unit_count(balance_usd, price)
    wanted = interval_unit_count(interval_pct)
    if units is None or wanted is None:
        return EMPTY_TEXT
    if units + 1e-9 >= wanted:
        return EMPTY_TEXT
    share = unit_share_pct(units)
    if share is None:
        return EMPTY_TEXT
    return COARSE_POSITION_FORMAT.format(
        balance=float(balance_usd),
        units=round(units, 4),
        share=round(share, 2),
        interval=float(interval_pct),
    )


def tolerance_note(rule: Any, price: Any) -> str:
    """``SINGLE_UNIT_TOLERANCE_FORMAT`` at ``sizing.single_unit_tolerance_usd``, empty while that reads 0.0."""
    from ...trading.scrumming.sizing import single_unit_tolerance_usd

    tolerance = single_unit_tolerance_usd(rule, price)
    if tolerance <= 0.0:
        return EMPTY_TEXT
    return SINGLE_UNIT_TOLERANCE_FORMAT.format(tolerance=tolerance)


def unit_rule_note(rule: Any, market_picked: Any = True) -> str:
    """The sentence naming the smallest move one market's rule allows.

    Empty while ``market_picked`` is false, so a bot picking no single market
    draws no unit line at all.
    """
    from ...trading.scrumming.sizing import FRACTIONAL_UNITS, WHOLE_UNITS

    if str(rule) == WHOLE_UNITS:
        return UNIT_RULE_WHOLE_TEXT
    if str(rule) == FRACTIONAL_UNITS:
        return UNIT_RULE_FRACTIONAL_TEXT
    return UNIT_RULE_UNREAD_TEXT if market_picked else EMPTY_TEXT


def unit_notes(
    rule: Any,
    price: Any,
    balance_usd: Any,
    interval_pct: Any,
    market_picked: Any = True,
    whole_variant: Any = True,
) -> dict[str, str]:
    """Every unit line the params page draws, keyed by the name it draws under.

    A market sizing in fractions carries the rule line alone, so the two-unit
    minimum and the interval figures reach no bot that never quantises.
    """
    held = {name: EMPTY_TEXT for name in UNIT_NOTES}
    held[UNIT_RULE_NOTE] = unit_rule_note(rule, market_picked)
    if not sizes_in_whole_units(rule) or not whole_variant:
        return held
    held[UNIT_TOLERANCE_NOTE] = tolerance_note(rule, price)
    held[UNIT_MINIMUM_NOTE] = position_minimum_note(price)
    held[UNIT_INTERVAL_NOTE] = interval_units_note(interval_pct)
    held[UNIT_COARSE_NOTE] = coarse_position_note(balance_usd, price, interval_pct)
    return held


def unnamed_venue_reason(venue: Any) -> str:
    """``NO_VENUE_REASON`` where ``venue`` names no venue, and empty where it names one."""
    return EMPTY_TEXT if str(venue or EMPTY_TEXT) else NO_VENUE_REASON


def row_rate(market: Any) -> Any:
    """``sizing.quote_rate`` of one market row's symbol at the ``MARKET_RATE_KEY`` price it carries."""
    from ...trading.scrumming.sizing import quote_rate

    return quote_rate(
        bag_text(market, MARKET_SYMBOL_KEY), bag_number(market, MARKET_RATE_KEY)
    )


def rules_reason(
    rules: Any,
    price: Any,
    sector: Any,
    venue: Any,
    excess_usd: Any = None,
    *,
    rate: Any,
) -> str:
    """Why no bot trades a market of ``rules`` at ``price``, through ``variant_holds_market``, ``untradeable_reason`` and ``offer_reason``."""
    from ...trading.scrumming.sizing import (
        REFERENCE_SCRUM_EXCESS_USD,
        clearing_refusal,
        untradeable_reason,
        variant_holds_market,
    )

    unnamed = unnamed_venue_reason(venue)
    if unnamed:
        return unnamed
    named = str(venue)
    held = clearing_refusal(rules, named)
    if held:
        return held
    excess = REFERENCE_SCRUM_EXCESS_USD if excess_usd is None else excess_usd
    sector_held = normalise_sector(sector)
    if not variant_holds_market(rules, sector_held, named, price, excess, rate=rate):
        return untradeable_reason(
            rules, price, excess, asset_class=sector_held, venue=named, rate=rate
        )
    return offer_reason(rules, price, sector_held, excess, rate=rate)


def offer_reason(
    rules: Any, price: Any, sector: Any, excess_usd: Any = None, *, rate: Any
) -> str:
    """``NOT_OFFERED_FORMAT`` while ``offered_variants`` of ``sector`` lacks the market's ``sizing.sector_variant``, else empty."""
    from ...trading.scrumming.sizing import REFERENCE_SCRUM_EXCESS_USD, sector_variant
    from .asset_class_surface import display_name

    held = normalise_sector(sector)
    excess = REFERENCE_SCRUM_EXCESS_USD if excess_usd is None else excess_usd
    variant = sector_variant(held, rules, price, excess, rate=rate)
    if variant in offered_variants(held):
        return EMPTY_TEXT
    return NOT_OFFERED_FORMAT.format(variant=variant, sector=display_name(held))


def market_offer_reason(
    venue: Any, market: Any, sector: Any, excess_usd: Any = None
) -> str:
    """``offer_reason`` of one market row, its rules from ``recorded_venue_rows`` of ``venue`` and its price from the row."""
    symbol = bag_text(market, MARKET_SYMBOL_KEY)
    if not symbol:
        return EMPTY_TEXT
    rules = rules_from_row(recorded_venue_rows(venue, sector).get(symbol))
    price = bag_number(market, MARKET_PRICE_KEY)
    return offer_reason(rules, price, sector, excess_usd, rate=row_rate(market))


def market_reason(
    rows: Any, market: Any, sector: Any = "", venue: Any = "", excess_usd: Any = None
) -> str:
    """``rules_reason`` of one market row, its rules read from ``rows`` and its price from the row."""
    symbol = bag_text(market, MARKET_SYMBOL_KEY)
    if not symbol:
        return EMPTY_TEXT
    unnamed = unnamed_venue_reason(venue)
    if unnamed:
        return unnamed
    rules = rules_from_row(readable_bag(rows).get(symbol))
    price = bag_number(market, MARKET_PRICE_KEY)
    return rules_reason(rules, price, sector, venue, excess_usd, rate=row_rate(market))


def variant_line(
    rules: Any,
    market: Any,
    sector: Any,
    venue: Any,
    balance_usd: Any,
    interval_pct: Any,
) -> str:
    """The variant a picked market trades under at its row's price and the bot's figures, else why none does."""
    from ...trading.scrumming.sizing import bot_scrum_excess_usd

    if not bag_text(market, MARKET_SYMBOL_KEY):
        return EMPTY_TEXT
    price = bag_number(market, MARKET_PRICE_KEY)
    held = price if price is not None and price > 0.0 else None
    excess = bot_scrum_excess_usd(balance_usd, interval_pct)
    rate = row_rate(market)
    reason = rules_reason(rules, held, sector, venue, excess, rate=rate)
    if reason:
        return reason
    if held is None:
        return bag_text(market, MARKET_PRICE_NOTE_KEY) or NO_PRICE_TEXT
    return picked_variant(rules, sector, held, balance_usd, interval_pct, rate)


def asset_status_text(rows: Any, reasons: Any, base: Any) -> str:
    """The asset page's status line over the listed market ``rows`` and each one's reason."""
    kept = readable_list(rows) or []
    held = readable_list(reasons) or []
    refused = sum(1 for one in held[: len(kept)] if one)
    volumes = (bag_number(row, MARKET_VOLUME_KEY) or 0.0 for row in kept)
    sorted_note = SORTED_BY_VOLUME_SUFFIX if any(one > 0 for one in volumes) else ""
    if kept and refused == len(kept):
        sorted_note = f"{sorted_note} {NO_CREATABLE_PAIR_TEXT}".rstrip()
    counted = UNTRADEABLE_COUNT_FORMAT.format(count=refused) if refused else EMPTY_TEXT
    named = str(base or EMPTY_TEXT).strip().upper()
    return PAIR_COUNT_FORMAT.format(count=len(kept), base=named) + counted + sorted_note


def picked_price(venue: Any, symbol: Any, connectors: Any, schedule: Any) -> tuple:
    """One market's price and why none: the pool's fresh slot, else one ``get_ticker`` on the held connection."""
    from ...exchange.data_pool import get_data_pool
    from ...exchange.public_market import ConnectorMarket, VenueRefused
    from ...trading.container.config import as_finite_float

    named = str(venue or EMPTY_TEXT)
    asked = str(symbol or EMPTY_TEXT)
    slot = get_data_pool().get_ticker(named, asked)
    if slot is not None and slot.is_fresh:
        return float(slot.last), EMPTY_TEXT
    held = readable_bag(connectors)
    shown = named.capitalize()
    if held.get(named) is None:
        return None, NO_CONNECTION_FORMAT.format(venue=shown)
    read = ConnectorMarket(named, lambda: held, schedule).ticker_read(asked)
    try:
        answered = read.run()
    except VenueRefused as exc:
        return None, NO_PRICE_ANSWER_FORMAT.format(venue=shown, why=exc.message)
    last = as_finite_float(answered.last)
    if last is None or last <= 0.0:
        return None, NO_PRICE_ANSWER_FORMAT.format(venue=shown, why=NO_LAST_PRICE)
    return last, EMPTY_TEXT


def picked_reads(venue: Any, symbol: Any, connectors: Any, schedule: Any) -> dict:
    """The row keys one pick writes: ``picked_price`` of the market, then of its ``sizing.rate_symbol`` where one is named."""
    from ...trading.scrumming.sizing import rate_quote, rate_symbol

    price, note = picked_price(venue, symbol, connectors, schedule)
    if price is None:
        return {MARKET_PRICE_NOTE_KEY: note}
    held: dict = {MARKET_PRICE_KEY: price}
    quote = rate_quote(str(symbol or EMPTY_TEXT))
    if quote:
        rate, _unread = picked_price(venue, rate_symbol(quote), connectors, schedule)
        if rate is not None:
            held[MARKET_RATE_KEY] = rate
    return held


def volume_text(volume: Any) -> str:
    """The short volume the pair list shows, empty below one thousand or unread."""
    if type(volume) not in (int, float):
        return NO_VOLUME_TEXT
    if volume >= VOLUME_BILLION:
        return VOLUME_BILLION_FORMAT.format(value=volume / VOLUME_BILLION)
    if volume >= VOLUME_MILLION:
        return VOLUME_MILLION_FORMAT.format(value=volume / VOLUME_MILLION)
    if volume >= VOLUME_THOUSAND:
        return VOLUME_THOUSAND_FORMAT.format(value=volume / VOLUME_THOUSAND)
    return NO_VOLUME_TEXT


def market_name(market: dict) -> str:
    """What one market's entry is called on the asset page: its
    ``MARKET_BASE_KEY`` for a spot pair and its ``MARKET_SYMBOL_KEY`` for a
    market ``market_is_contract`` holds.

    One ``MARKET_BASE_KEY`` carries several contracts, so it names none of them
    on its own.
    """
    symbol = bag_text(market, MARKET_SYMBOL_KEY)
    if symbol and market_is_contract(symbol):
        return symbol
    return bag_text(market, MARKET_BASE_KEY)


def pair_label(market: dict) -> str:
    """One pair's entry on the asset page, named by ``market_name``, with
    volume and volatility."""
    text = volume_text(bag_number(market, MARKET_VOLUME_KEY))
    parts = [VOLUME_PART_FORMAT.format(text=text)] if text else []
    swing = bag_number(market, MARKET_VOLATILITY_KEY)
    if swing is not None and swing > 0:
        parts.append(VOLATILITY_PART_FORMAT.format(value=swing))
    named = market_name(market)
    if not parts:
        return named
    return LABEL_WITH_PARTS_FORMAT.format(base=named, parts=PART_SEPARATOR.join(parts))


def alt_label(market: dict) -> str:
    """One alt's entry on the pool page, named by ``market_name``, with its
    volume."""
    text = volume_text(bag_number(market, MARKET_VOLUME_KEY))
    named = market_name(market)
    if not text:
        return named
    return ALT_LABEL_WITH_VOLUME_FORMAT.format(base=named, text=text)


def icon_hue(symbol: str) -> int:
    """The hue of the lettered circle shown when a logo cannot be read."""
    return sum(ord(letter) for letter in symbol) % ICON_HUE_WHEEL


def offered_timeframes(exchange_id: Any, supported: Any = None) -> tuple:
    """``supported`` as a tuple, or the venue's own ``available_timeframes`` where the caller named none."""
    from ...exchange.timeframes import available_timeframes as venue_timeframes

    offered = readable_list(supported)
    if offered is None:
        return venue_timeframes(str(exchange_id or ""))
    return tuple(offered)


def next_page_id(page_id: Any, mode: str) -> int:
    """The page number the wizard goes to next, -1 where the route ends."""
    name = PAGE_NAMES.get(page_id)
    if name is None:
        return int(page_id) + 1
    goes_to = NEXT_PAGE[mode][name]
    if goes_to is None:
        return NO_PAGE_ID
    return PAGE_IDS[goes_to]


class BotWizardModel:
    """Every page, field and refusal the bot-creation wizard carries.

    The build follows the wizard it replaces call for call, and each
    call is appended to ``calls`` so a caller can replay the sequence on
    pages it owns. The venue's market list and the call-budget answer
    are handed in, so nothing here opens a connection or reads a
    credential.
    """

    def __init__(
        self,
        exchanges: Any = None,
        defaults: Any = None,
        markets: Any = None,
        timeframes: Any = None,
        sector: Any = "",
        details_options: Any = DETAILS_OPTION_NAMES,
        variant_row: Any = False,
        sub_sector_row: Any = False,
        group_sector: Any = "",
        venue_states: Any = None,
        reads_record: Any = False,
    ) -> None:
        """Lay out the five pages from ``exchanges`` and ``defaults``, the targets
        kept to ``sector``'s products, the layer New Bot was pressed on.

        ``details_options`` names the ``DETAILS_OPTIONS`` rows the parameter page
        offers, ``group_sector`` the sector whose groups the Sub-sector row offers,
        ``venue_states`` the recorded states ``venue_active`` reads, and
        ``reads_record`` whether another sector's rows come from the market record.
        """
        self.variant_row = bool(variant_row)
        self.sub_sector_row = bool(sub_sector_row)
        self.group_sector = normalise_sector(group_sector or sector)
        self.variant_text = EMPTY_TEXT
        self.calls: list[list] = []
        named = readable_list(details_options) or []
        self.details_options = tuple(
            name for name in DETAILS_OPTION_NAMES if name in named
        )
        self.sector = normalise_sector(sector)
        self.opened_sector = self.sector
        self.venue_states = None if venue_states is None else readable_bag(venue_states)
        self.reads_record = bool(reads_record)
        self.grid_pages: dict[str, int] = {}
        self.variants_text = variants_line(self.sector)
        self.exchanges = [readable_bag(one) for one in (readable_list(exchanges) or [])]
        self.defaults = readable_bag(defaults)
        self.markets = readable_markets(markets)
        self.handed_markets = dict(self.markets)
        self.timeframes = {
            name: offered
            for name, found in readable_bag(timeframes).items()
            if (offered := readable_list(found)) is not None
        }
        self.descriptions: dict[str, str] = {}
        self.mode_texts = mode_offer(self.sector)
        self.offered_modes = mode_offered(self.sector)
        self.variant_refusal = mode_refusal(self.sector)
        self.mode = self.offered_modes[0] if self.offered_modes else SCRUMMING_MODE
        self.params_is_extractor = False
        self.closed_page = False
        self.numbers = {
            name: spec["value"] for name, spec in self.number_fields().items()
        }
        self.number_specs = {
            name: dict(spec) for name, spec in self.number_fields().items()
        }
        #: One entry per field whose stored default `as_box_figure` refused,
        #: carrying what was stored. A named field draws `REFUSED_FIGURE_TEXT`
        #: and `get_config` carries no figure for it.
        self.refused: dict = {}
        self.checks = self.check_fields()
        self.radios = {
            name: name == self.mode and name in self.offered_modes
            for name in RADIO_FIELDS
        }
        self.combo_indexes = dict(COMBO_DEFAULT_INDEX)
        self.texts = dict(TEXT_FIELDS)
        self.phantom_checks: dict[str, bool] = dict.fromkeys(
            PHANTOM_TIMEFRAMES, PHANTOM_TIMEFRAME_DEFAULT
        )
        self.phantom_enabled_timeframes: dict[str, bool] = dict.fromkeys(
            PHANTOM_TIMEFRAMES, True
        )
        self.phantom_tool_tips: dict[str, str] = {
            one: PHANTOM_CHECK_FORMAT.format(timeframe=one)
            for one in PHANTOM_TIMEFRAMES
        }
        self.ta_timeframe_items = list(COMBO_FIELDS["ta_timeframe"])
        self.ta_served = True
        self.ta_notice = EMPTY_TEXT
        self.read_timeframe_items = list(COMBO_FIELDS[READ_COMBO_NAME])
        self.base_items = list(COMBO_FIELDS["base"])
        self.sub_sector_items = (
            sub_sector_items(self.group_sector) if self.sub_sector_row else []
        )
        if self.sub_sector_items:
            self.combo_indexes[SUB_SECTOR_COMBO] = opening_sub_sector_index(
                self.group_sector
            )
        self.exchange_index = active_index(self.exchange_items(), 0, self.venue_states)
        self.pool_exchange_index = 0 if self.exchanges else -1
        self.target_symbols: list[str] = []
        self.target_items: list[list] = []
        self.target_hues: list[int] = []
        self.target_reasons: list[str] = []
        self.target_unit_rules: list[str] = []
        self.target_prices: list[Optional[float]] = []
        self.target_expiries: list[bool] = []
        self.target_rules: list = []
        self.target_rows: list[dict] = []
        self.target_index = -1
        self.alt_items: list[list] = []
        self.asset_status = EMPTY_TEXT
        self.pool_status = EMPTY_TEXT
        self.info_tool_tip = EMPTY_TEXT
        self.info_box: Optional[list] = None
        self.warning_box: Optional[list] = None
        self.group_visible: dict[str, bool] = dict.fromkeys(SCRUM_GROUPS, True)
        self.group_visible["extractor_group"] = False
        for name in MARKET_GROUPS:
            self.group_visible[name] = False
        self.params_subtitle = EMPTY_TEXT
        self.current_page = START_PAGE
        self.history: list[str] = []
        self.outcome = OUTCOME_OPEN
        self.refusal = REFUSAL_NONE
        self.refusals: list[str] = []
        self.exchange_id: Optional[str] = None
        self.fetched: list[str] = []
        self._build()

    def _build(self) -> None:
        """Record the calls that lay out the wizard and its five pages."""
        self.calls.append([WIZARD_SET_WINDOW_TITLE, WINDOW_TITLE])
        self.calls.append([WIZARD_SET_ACCESSIBLE_NAME, ACCESSIBLE_NAME])
        self.calls.append([WIZARD_SET_ACCESSIBLE_DESCRIPTION, ACCESSIBLE_DESCRIPTION])
        self.calls.append([WIZARD_SET_MINIMUM_SIZE, list(MINIMUM_SIZE_PX)])
        self.calls.append([WIZARD_RESIZE, list(OPENING_SIZE_PX)])
        for name in PAGES:
            self.calls.append([PAGE_SET_TITLE, name, PAGE_TITLES[name]])
            self.calls.append([PAGE_SET_SUB_TITLE, name, PAGE_SUBTITLES[name]])
        for name in RADIO_FIELDS:
            text = self.mode_texts.get(name, EMPTY_TEXT)
            self.calls.append([RADIO_SET_TEXT, name, text])
            self.calls.append([RADIO_SET_VISIBLE, name, bool(text)])
            self.calls.append([RADIO_SET_CHECKED, name, self.radios[name]])
        self.calls.append([LABEL_SET_TEXT, "mode_refusal", self.variant_refusal])
        for name, checked in self.check_fields().items():
            self.calls.append([CHECK_SET_CHECKED, name, checked])
        for name, spec in self.number_fields().items():
            self.calls.append([NUMBER_SET_VALUE, name, spec["value"]])
        for name, items in COMBO_FIELDS.items():
            for label, data in items:
                self.calls.append([COMBO_ADD_ITEM, name, label, data])
            self.calls.append(
                [COMBO_SET_CURRENT_INDEX, name, COMBO_DEFAULT_INDEX[name]]
            )
        if self.sub_sector_items:
            self.calls.append([COMBO_CLEAR, SUB_SECTOR_COMBO])
            for label, data in self.sub_sector_items:
                self.calls.append([COMBO_ADD_ITEM, SUB_SECTOR_COMBO, label, data])
            self.calls.append(
                [
                    COMBO_SET_CURRENT_INDEX,
                    SUB_SECTOR_COMBO,
                    self.combo_indexes[SUB_SECTOR_COMBO],
                ]
            )
        for name, text in TEXT_FIELDS.items():
            self.calls.append([TEXT_SET_TEXT, name, text])
        self._apply_stored_target_balance()
        self._apply_stored_visibility()
        self._apply_stored_phantom_enable()
        self._apply_stored_lock_candles()
        for found in PHANTOM_TIMEFRAMES:
            self.calls.append([CHECK_SET_CHECKED, found, PHANTOM_TIMEFRAME_DEFAULT])
        for name in PAGE_REGISTER_ORDER:
            self.calls.append([WIZARD_SET_PAGE, name, PAGE_IDS[name]])
        self.calls.append([WIZARD_SET_START_ID, START_PAGE_ID])
        self.calls.append([PAGE_ENTERED, START_PAGE, START_PAGE_ID])
        if self.exchanges:
            self.on_exchange_changed()
            self.on_pool_exchange_changed()

    def _apply_stored_target_balance(self) -> None:
        """Put the stored target balance into the field, as the wizard does.

        A figure ``stored_number`` refuses leaves the field at the bottom of
        its span showing ``REFUSED_FIGURE_TEXT`` and names itself under
        ``refused``, so Finish carries no figure the operator never chose.
        """
        spec = NUMBER_FIELDS["target_balance"]
        stored = self.defaults.get(DEFAULT_TARGET_BALANCE_KEY, spec["value"])
        read = stored_number(stored, spec)
        if read is None:
            self.refused["target_balance"] = stored
            self.numbers["target_balance"] = float(spec["minimum"])
            self.number_specs["target_balance"] = {
                **self.number_specs["target_balance"],
                SPECIAL_VALUE_KEY: REFUSED_FIGURE_TEXT,
            }
        else:
            self.refused.pop("target_balance", None)
            self.numbers["target_balance"] = read
        self.calls.append(
            [NUMBER_SET_VALUE, "target_balance", self.numbers["target_balance"]]
        )

    def _apply_stored_visibility(self) -> None:
        """Open the visibility drop-down on the stored ``BOT_VISIBILITY_KEY`` value,
        which no Settings page writes, else its first entry."""
        stored = self.defaults.get(BOT_VISIBILITY_KEY)
        items = self._combo_items("visibility")
        for at, one in enumerate(items):
            if one[1] == stored:
                self.combo_indexes["visibility"] = at
                break
        self.calls.append(
            [COMBO_SET_CURRENT_INDEX, "visibility", self.combo_indexes["visibility"]]
        )

    def _apply_stored_lock_candles(self) -> None:
        """Open the lock spin box on the stored default, as the wizard does.

        The Settings dialog writes ``default_lock_candle_count``, and the box
        holds whatever that figure settles on inside its own range.
        """
        stored = self.defaults.get(
            DEFAULT_LOCK_CANDLE_COUNT_KEY, NUMBER_FIELDS["lock_candles"]["value"]
        )
        self.numbers["lock_candles"] = number_value(
            stored, NUMBER_FIELDS["lock_candles"]
        )
        self.calls.append(
            [NUMBER_SET_VALUE, "lock_candles", self.numbers["lock_candles"]]
        )

    def _apply_stored_phantom_enable(self) -> None:
        """Open the phantom enable box on the stored default, as the wizard does.

        The Settings dialog's phantom master box writes
        ``default_enable_phantoms``, and this is the only place it reaches a
        new bot. A bot already on disk keeps its own stored flag.
        """
        stored = self.defaults.get(
            DEFAULT_ENABLE_PHANTOMS_KEY, CHECK_FIELDS["phantom_enable"]
        )
        self.checks["phantom_enable"] = bool(stored)
        self.calls.append(
            [CHECK_SET_CHECKED, "phantom_enable", self.checks["phantom_enable"]]
        )

    def number_fields(self) -> dict:
        """``NUMBER_FIELDS`` with each ``DETAILS_NUMBER_FIELDS`` box ``details_options`` names."""
        return {
            **NUMBER_FIELDS,
            **{
                name: spec
                for name, spec in DETAILS_NUMBER_FIELDS.items()
                if name in self.details_options
            },
        }

    def check_fields(self) -> dict:
        """``CHECK_FIELDS`` with each ``DETAILS_CHECK_FIELDS`` box ``details_options`` names."""
        return {
            **CHECK_FIELDS,
            **{
                name: checked
                for name, checked in DETAILS_CHECK_FIELDS.items()
                if name in self.details_options
            },
        }

    def group_rows(self) -> dict:
        """``GROUP_ROWS`` with each row ``details_options`` names added to the
        end of its ``DETAILS_OPTIONS`` group."""
        held = {name: list(found) for name, found in GROUP_ROWS.items()}
        for name, group in DETAILS_OPTIONS:
            if name in self.details_options:
                held[group].append(name)
        return held

    def set_number(self, name: str, value: Any) -> None:
        """Type a number into one field, held to the spec the picked market
        leaves that field under."""
        spec = self.number_specs.get(name)
        if spec is None:
            raise KeyError(REFUSAL_UNKNOWN_FIELD.format(name=name))
        self.numbers[name] = number_value(value, spec)
        self.calls.append([NUMBER_SET_VALUE, name, self.numbers[name]])
        if name in VARIANT_FIGURES:
            self.set_market_groups()

    def set_check(self, name: str, value: Any) -> None:
        """Tick or clear one check box."""
        if name not in self.checks:
            raise KeyError(REFUSAL_UNKNOWN_FIELD.format(name=name))
        self.checks[name] = check_value(value)
        self.calls.append([CHECK_SET_CHECKED, name, self.checks[name]])

    def set_radio(self, name: str, value: Any) -> None:
        """Pick one radio button."""
        if name not in RADIO_FIELDS:
            raise KeyError(REFUSAL_UNKNOWN_FIELD.format(name=name))
        self.radios[name] = check_value(value)
        self.calls.append([RADIO_SET_CHECKED, name, self.radios[name]])
        if name in ("scrumming", "extractor"):
            self.mode = EXTRACTOR_MODE if self.radios["extractor"] else SCRUMMING_MODE

    def set_combo_index(self, name: str, value: Any) -> None:
        """Pick one entry in a drop-down by its position."""
        items = self._served_items(name)
        if items is None:
            if name not in COMBO_FIELDS:
                raise KeyError(REFUSAL_UNKNOWN_FIELD.format(name=name))
            items = list(COMBO_FIELDS[name])
        self.combo_indexes[name] = list_position(value, len(items))
        self.calls.append([COMBO_SET_CURRENT_INDEX, name, self.combo_indexes[name]])
        if name == TA_COMBO_NAME:
            self._refill_read_items()
        if name in (BASE_COMBO_NAME, SUB_SECTOR_COMBO):
            self.filter_assets()
        elif name == "pool_base":
            self.refresh_alt_list()

    def set_text(self, name: str, value: Any) -> None:
        """Type text into one field."""
        if name not in TEXT_FIELDS:
            raise KeyError(REFUSAL_UNKNOWN_FIELD.format(name=name))
        self.texts[name] = text_value(value)
        self.calls.append([TEXT_SET_TEXT, name, self.texts[name]])

    def _served_items(self, name: str) -> Optional[list]:
        """The entries the venue's own list put into one drop-down, and nothing
        for a drop-down ``COMBO_FIELDS`` alone fills."""
        if name == TA_COMBO_NAME:
            return self.ta_timeframe_items
        if name == READ_COMBO_NAME:
            return self.read_timeframe_items
        if name == BASE_COMBO_NAME:
            return self.base_items
        if name == SUB_SECTOR_COMBO and self.sub_sector_items:
            return self.sub_sector_items
        return None

    def _refill_read_items(self) -> None:
        """Lay ``read_items`` of the picked TA timeframe into ``READ_COMBO_NAME``, keeping its pick where offered."""
        from ...exchange.timeframes import read_timeframe

        exchange = str(self.exchange_id or "")
        ta = str(self.combo_data(TA_COMBO_NAME) or TA_TIMEFRAME_DEFAULT)
        kept = read_timeframe(exchange, ta, str(self.combo_data(READ_COMBO_NAME) or ""))
        self.read_timeframe_items = read_items(exchange, ta)
        self.calls.append([COMBO_CLEAR, READ_COMBO_NAME])
        for label, data in self.read_timeframe_items:
            self.calls.append([COMBO_ADD_ITEM, READ_COMBO_NAME, label, data])
        index = next(
            (
                at
                for at, pair in enumerate(self.read_timeframe_items)
                if pair[1] == kept
            ),
            -1,
        )
        self.combo_indexes[READ_COMBO_NAME] = index
        self.calls.append([COMBO_SET_CURRENT_INDEX, READ_COMBO_NAME, index])

    def _combo_items(self, name: str) -> list:
        """The entries one drop-down currently holds."""
        served = self._served_items(name)
        if served is not None:
            return served
        return [list(one) for one in COMBO_FIELDS[name]]

    def combo_data(self, name: str) -> Any:
        """The value behind the entry a drop-down currently shows."""
        items = self._combo_items(name)
        index = self.combo_indexes[name]
        if 0 <= index < len(items):
            return items[index][1]
        return None

    def combo_text(self, name: str) -> str:
        """The entry a drop-down currently shows.

        The two base-currency lists carry no value behind an entry, so
        the pages that use them read the entry itself.
        """
        items = self._combo_items(name)
        index = self.combo_indexes[name]
        if 0 <= index < len(items):
            return items[index][0]
        return EMPTY_TEXT

    def select_mode(self, is_extractor: Any) -> None:
        """Pick the sector's Scrumming variant or the Extractor on the mode page.

        A mode ``offered_modes`` does not hold leaves the page as it stands, so
        a sector drawing no Extractor row cannot be put into Extractor mode by a
        replayed step.
        """
        wanted = EXTRACTOR_MODE if bool(is_extractor) else SCRUMMING_MODE
        if wanted not in self.offered_modes:
            return
        for name in MODES:
            self.radios[name] = name == wanted
            self.calls.append([RADIO_SET_CHECKED, name, name == wanted])
        self.mode = wanted

    def is_extractor(self) -> bool:
        """Say whether the operator picked the extractor."""
        return self.mode == EXTRACTOR_MODE

    def is_grid(self) -> bool:
        """Say whether the operator picked grid trading. It cannot be picked."""
        return GRID_IS_SELECTABLE

    def exchange_items(self) -> list:
        """Every venue drop-down entry, its wording beside the id behind it."""
        return [
            [
                bag_text(one, EXCHANGE_DISPLAY_KEY) or bag_text(one, EXCHANGE_ID_KEY),
                bag_text(one, EXCHANGE_ID_KEY),
            ]
            for one in self.exchanges
        ]

    def exchange_id_at(self, index: int) -> Optional[str]:
        """The venue id at one position in the venue list."""
        if 0 <= index < len(self.exchanges):
            return bag_text(self.exchanges[index], EXCHANGE_ID_KEY)
        return None

    def set_exchange_index(self, value: Any) -> None:
        """Pick one venue on the asset page, the first ``venue_active`` one where that venue is not."""
        self.exchange_index = active_index(
            self.exchange_items(),
            list_position(value, len(self.exchanges)),
            self.venue_states,
        )
        self.calls.append(
            [COMBO_SET_CURRENT_INDEX, "asset_exchange", self.exchange_index]
        )
        self.on_exchange_changed()

    def on_exchange_changed(self) -> None:
        """Load the picked venue's markets and refill the pair list."""
        found = self.exchange_id_at(self.exchange_index)
        if not found:
            return
        self.asset_status = LOADING_FORMAT.format(exchange=found.capitalize())
        self.calls.append([LABEL_SET_TEXT, "asset_status", self.asset_status])
        self.calls.append([SAFE_PROCESS_EVENTS, SAFE_EVENTS_REASON])
        if found not in self.markets:
            self.calls.append([MARKET_FETCH, found])
            self.fetched.append(found)
            self.markets[found] = self.fetch_rows(found)
        self.refill_base_items()
        self.filter_assets()

    def fetch_rows(self, venue: str) -> list:
        """``recorded_market_rows`` of ``venue`` in ``sector`` while ``sector`` is ``opened_sector`` or ``reads_record`` holds, else no row."""
        if self.sector == self.opened_sector or self.reads_record:
            return recorded_market_rows(venue, self.sector)
        return []

    def offer_modes(self) -> None:
        """Lay the mode page's texts, offers, refusal and ``variants_line`` out for ``sector``, keeping an offered mode."""
        self.mode_texts = mode_offer(self.sector)
        self.offered_modes = mode_offered(self.sector)
        self.variant_refusal = mode_refusal(self.sector)
        self.variants_text = variants_line(self.sector)
        if self.mode not in self.offered_modes and self.offered_modes:
            self.mode = self.offered_modes[0]
        self.radios = {
            name: name == self.mode and name in self.offered_modes
            for name in RADIO_FIELDS
        }

    def set_sector(self, value: Any) -> None:
        """Move the asset page to a ``sector_grid_entries`` sector: its groups, its market rows and the mode page's offers follow it."""
        venue = self.exchange_id_at(self.exchange_index) or EMPTY_TEXT
        keys = [one[1] for one in sector_grid_entries(venue, self.sector)]
        wanted = normalise_sector(value)
        if wanted not in keys or wanted == self.sector:
            return
        self.sector = wanted
        self.group_sector = wanted
        self.markets = dict(self.handed_markets) if wanted == self.opened_sector else {}
        self.sub_sector_items = sub_sector_items(wanted) if self.sub_sector_row else []
        self.combo_indexes[SUB_SECTOR_COMBO] = (
            opening_sub_sector_index(wanted) if self.sub_sector_items else 0
        )
        self.offer_modes()
        self.on_exchange_changed()

    def set_grid_page(self, name: Any, page: Any) -> None:
        """Show page ``page`` of the ``ASSET_GRIDS`` grid ``name``."""
        if name in ASSET_GRIDS and type(page) is int:
            self.grid_pages[str(name)] = page

    def asset_grids(self) -> list:
        """The ``ASSET_GRIDS`` the asset page draws, each through ``asset_grid``; the Sub-sector grid only for a sector with groups."""
        from .asset_class_surface import accent
        from .settings_dialog_surface import VENUE_STATE_VALIDATED, venue_state_colour

        tint = accent(self.sector)
        venue = self.exchange_id_at(self.exchange_index) or EMPTY_TEXT
        pages = self.grid_pages
        held = [
            asset_grid(
                EXCHANGE_GRID,
                exchange_grid_entries(self.exchange_items(), self.venue_states),
                self.exchange_index,
                pages.get(EXCHANGE_GRID),
                venue_state_colour(VENUE_STATE_VALIDATED),
            ),
            asset_grid(
                SECTOR_GRID,
                sector_grid_entries(venue, self.sector),
                self.sector,
                pages.get(SECTOR_GRID),
                tint,
            ),
        ]
        if self.sub_sector_items:
            held.append(
                asset_grid(
                    GROUP_GRID,
                    listed_grid_entries(
                        self.sub_sector_items, tint, SUB_SECTOR_TOOLTIP
                    ),
                    self.combo_indexes[SUB_SECTOR_COMBO],
                    pages.get(GROUP_GRID),
                    tint,
                )
            )
        held.append(
            asset_grid(
                BASE_GRID,
                listed_grid_entries(self.base_items, tint, BASE_GRID_TOOLTIP),
                self.combo_indexes[BASE_COMBO_NAME],
                pages.get(BASE_GRID),
                tint,
            )
        )
        listed = [row for row in self.target_rows if bag_text(row, MARKET_SYMBOL_KEY)]
        absence = self.target_items[0][0] if self.target_items and not listed else None
        held.append(
            asset_grid(
                TARGET_GRID,
                target_grid_entries(
                    [market_name(row) for row in listed],
                    [pair_label(row) for row in listed],
                    self.target_reasons,
                    tint,
                ),
                self.target_index,
                pages.get(TARGET_GRID),
                tint,
                absence if venue else NO_VENUE_REASON,
            )
        )
        return held

    def refill_base_items(self) -> None:
        """Refill the base drop-down from the picked venue's market rows,
        through ``base_items_for``, and open it on a leg those rows quote.

        The declared entries keep their positions, and ``opening_base_index``
        keeps the entry already shown while the rows quote a market in it, so a
        sector quoting none of the declared legs draws a list rather than an
        empty Target Asset row.
        """
        found = self.exchange_id_at(self.exchange_index)
        rows = self.markets.get(found, [])
        picked = self.combo_text(BASE_COMBO_NAME)
        self.base_items = base_items_for(rows)
        self.calls.append([COMBO_CLEAR, "base"])
        for label, data in self.base_items:
            self.calls.append([COMBO_ADD_ITEM, "base", label, data])
        self.combo_indexes["base"] = opening_base_index(
            [label for label, _data in self.base_items], rows, picked
        )
        self.calls.append([COMBO_SET_CURRENT_INDEX, "base", self.combo_indexes["base"]])

    def filter_assets(self) -> None:
        """Refill the pair list with the markets quoted in the picked base."""
        found = self.exchange_id_at(self.exchange_index)
        base = self.combo_text(BASE_COMBO_NAME).strip().upper()
        rows = self.markets.get(found, [])
        self.calls.append([COMBO_CLEAR, "asset_target"])
        picked = str(self.combo_data(SUB_SECTOR_COMBO) or EMPTY_TEXT)
        kept = markets_in_sub_sector(
            [
                row
                for row in rows
                if row.get(MARKET_QUOTE_KEY) == base and bag_text(row, MARKET_BASE_KEY)
            ],
            self.group_sector,
            picked,
        )
        kept.sort(
            key=lambda row: bag_number(row, MARKET_VOLUME_KEY) or 0.0, reverse=True
        )
        self.target_items = []
        self.target_symbols = []
        self.target_hues = []
        self.target_reasons = []
        self.target_unit_rules = []
        self.target_prices = []
        self.target_expiries = []
        self.target_rules = []
        self.target_rows = list(kept)
        recorded = recorded_venue_rows(found, self.sector)
        excess = self.bot_excess_usd() if self.variant_row else None
        for row in kept:
            label = pair_label(row)
            named = bag_text(row, MARKET_BASE_KEY)
            reason = market_reason(recorded, row, self.sector, found, excess)
            if reason:
                label = UNTRADEABLE_LABEL_FORMAT.format(label=label, reason=reason)
            self.target_items.append([label, named])
            self.target_symbols.append(bag_text(row, MARKET_SYMBOL_KEY))
            self.target_hues.append(icon_hue(named))
            self.target_reasons.append(reason)
            self.target_unit_rules.append(
                market_unit_rule(recorded, row, self.sector, found)
            )
            self.target_prices.append(bag_number(row, MARKET_PRICE_KEY))
            self.target_expiries.append(market_expires(recorded, row))
            self.target_rules.append(recorded_market_rules(recorded, row))
            self.calls.append([COMBO_ADD_ITEM, "asset_target", label, named])
        if not kept:
            absence = no_pairs_reason(rows, base, self.sector, found, picked)
            self.target_items.append([absence, NO_PAIRS_DATA])
            self.target_symbols.append(EMPTY_TEXT)
            self.target_reasons.append(unnamed_venue_reason(found))
            self.target_unit_rules.append(EMPTY_TEXT)
            self.target_prices.append(None)
            self.target_expiries.append(False)
            self.target_rules.append(None)
            self.target_rows.append({})
            self.calls.append([COMBO_ADD_ITEM, "asset_target", absence, NO_PAIRS_DATA])
        self.target_index = 0 if self.target_items else -1
        self.asset_status = asset_status_text(kept, self.target_reasons, base)
        self.calls.append([LABEL_SET_TEXT, "asset_status", self.asset_status])
        self.update_info()
        self.set_market_groups()

    def bot_excess_usd(self) -> float:
        """``sizing.bot_scrum_excess_usd`` at the page's Target Balance and Opposing Trade Interval."""
        from ...trading.scrumming.sizing import bot_scrum_excess_usd

        return bot_scrum_excess_usd(
            self.numbers["target_balance"], self.numbers["scrumming_interval"]
        )

    def read_variant_line(self) -> None:
        """Write ``variant_text`` and the picked entry's reason at the page's figures, while ``variant_row`` holds."""
        at = self.target_index
        row = self.target_rows[at] if 0 <= at < len(self.target_rows) else {}
        if not self.variant_row or not bag_text(row, MARKET_SYMBOL_KEY):
            self.variant_text = EMPTY_TEXT
            return
        venue = self.exchange_id_at(self.exchange_index) or EMPTY_TEXT
        rules = self.target_rules[at]
        price = bag_number(row, MARKET_PRICE_KEY)
        reason = rules_reason(
            rules, price, self.sector, venue, self.bot_excess_usd(), rate=row_rate(row)
        )
        label = pair_label(row)
        if reason:
            label = UNTRADEABLE_LABEL_FORMAT.format(label=label, reason=reason)
        self.target_reasons[at] = reason
        self.target_items[at][0] = label
        self.calls.append([COMBO_SET_ITEM_TEXT, "asset_target", at, label])
        kept = [one for one in self.target_rows if bag_text(one, MARKET_SYMBOL_KEY)]
        self.asset_status = asset_status_text(
            kept, self.target_reasons, self.combo_text(BASE_COMBO_NAME)
        )
        self.calls.append([LABEL_SET_TEXT, "asset_status", self.asset_status])
        self.variant_text = variant_line(
            rules,
            row,
            self.sector,
            venue,
            self.numbers["target_balance"],
            self.numbers["scrumming_interval"],
        )
        self.calls.append([LABEL_SET_TEXT, "variant_line", self.variant_text])

    def target_reason(self) -> str:
        """Why no built variant trades the shown pair, empty while one does; ``unnamed_venue_reason`` with no row."""
        if 0 <= self.target_index < len(self.target_reasons):
            return self.target_reasons[self.target_index]
        return unnamed_venue_reason(self.exchange_id_at(self.exchange_index))

    def target_unit_rule(self) -> str:
        """The unit rule the pair the target list shows demands, empty while no
        pair is picked."""
        if 0 <= self.target_index < len(self.target_unit_rules):
            return self.target_unit_rules[self.target_index]
        return EMPTY_TEXT

    def target_price(self) -> Optional[float]:
        """One unit's price for the pair the target list shows, None where the
        list carries no price for it."""
        if 0 <= self.target_index < len(self.target_prices):
            return self.target_prices[self.target_index]
        return None

    def is_whole_unit(self) -> bool:
        """True while the picked pair sizes in whole units."""
        return sizes_in_whole_units(self.target_unit_rule())

    def target_expires(self) -> bool:
        """True while the recording holds an expiry epoch for the picked pair."""
        if 0 <= self.target_index < len(self.target_expiries):
            return self.target_expiries[self.target_index]
        return False

    def target_variant(self) -> str:
        """``picked_variant`` of the shown pair at the page's Target Balance and interval."""
        at = self.target_index
        held = self.target_rules
        rules = held[at] if 0 <= at < len(held) else None
        row = self.target_rows[at] if 0 <= at < len(self.target_rows) else {}
        return picked_variant(
            rules,
            self.sector,
            self.target_price(),
            self.numbers["target_balance"],
            self.numbers["scrumming_interval"],
            row_rate(row),
        )

    def set_market_groups(self) -> None:
        """Show ``whole_unit_group`` and ``expiry_group`` as the picked market needs, then run ``read_variant_line``."""
        picked = bool(self.target_data()) and not self.is_extractor()
        whole = picked and whole_unit_offered(self.target_variant())
        dated = picked and self.target_expires()
        for name, shown in (("whole_unit_group", whole), ("expiry_group", dated)):
            self.group_visible[name] = shown
            self.calls.append([GROUP_SET_VISIBLE, name, shown])
        self.read_variant_line()

    def offered_rows(self) -> list:
        """Every parameter-page row the menu offers for the picked market, in
        page order.

        Reads ``group_visible``, so a group the mode or the market hides offers
        none of its rows.
        """
        held: list = []
        rows = self.group_rows()
        for name in PAGE_GROUPS[PARAMS]:
            if not self.group_visible.get(name):
                continue
            held.extend(rows[name])
        return held

    def unit_notes(self) -> dict:
        """The unit lines the parameter page draws for the picked pair, read at
        the target balance and the interval the page holds."""
        return unit_notes(
            self.target_unit_rule(),
            self.target_price(),
            self.numbers["target_balance"],
            self.numbers["scrumming_interval"],
            bool(self.target_data()) and not self.is_extractor(),
            whole_unit_offered(self.target_variant()),
        )

    def creatable(self) -> bool:
        """Whether a bot can be created on the pair the target list shows."""
        return bool(self.target_data()) and not self.target_reason()

    def refusal_text(self) -> str:
        """The sentence the refusal line carries, empty for a refusal the page
        draws by its own name."""
        if self.refusal == REFUSAL_UNTRADEABLE:
            return UNTRADEABLE_REFUSAL_FORMAT.format(reason=self.target_reason())
        if self.refusal == REFUSAL_NO_VARIANT:
            return self.variant_refusal
        return EMPTY_TEXT

    def set_target_index(self, value: Any) -> None:
        """Pick one pair in the target list."""
        self.target_index = list_position(value, len(self.target_items))
        self.calls.append([COMBO_SET_CURRENT_INDEX, "asset_target", self.target_index])
        self.update_info()
        self.set_market_groups()

    def target_data(self) -> Any:
        """The asset behind the pair the target list shows."""
        if 0 <= self.target_index < len(self.target_items):
            return self.target_items[self.target_index][1]
        return None

    def target_symbol(self) -> str:
        """The recorded symbol of the market the target list shows, empty while
        no market is picked.

        ``asset_config`` carries it so ``BotConfig`` keeps the market the
        operator picked rather than rebuilding one from the two legs.
        """
        if 0 <= self.target_index < len(self.target_symbols):
            return self.target_symbols[self.target_index]
        return EMPTY_TEXT

    def update_info(self) -> None:
        """Put the picked asset's description on the info button."""
        symbol = self.target_data()
        described = self.descriptions.get(symbol, EMPTY_TEXT)
        self.info_tool_tip = info_tool_tip(symbol, described)
        self.calls.append([BUTTON_SET_TOOL_TIP, "info_button", self.info_tool_tip])

    def show_info(self) -> None:
        """Open the box describing the picked asset."""
        symbol = self.target_data()
        if not symbol:
            return
        described = self.descriptions.get(symbol, EMPTY_TEXT)
        if not described:
            described = NO_DESCRIPTION_FORMAT.format(symbol=symbol)
        self.info_box = [INFO_TITLE_FORMAT.format(symbol=symbol), described]
        self.calls.append([MESSAGE_BOX_INFORMATION, *self.info_box])

    def asset_config(self) -> dict:
        """The venue, base, target, symbol, sector and unit rule the asset page
        collected, so the bot is created under the rule its market demands.

        ``symbol`` is the recorded symbol ``target_symbol`` answers, which
        ``BotConfig.__post_init__`` keeps instead of joining the two legs.
        """
        return {
            "exchange_id": self.exchange_id_at(self.exchange_index),
            "base_currency": self.combo_text(BASE_COMBO_NAME).strip().upper(),
            "target_asset": self.target_data() or EMPTY_TEXT,
            "symbol": self.target_symbol(),
            "asset_class": self.sector,
            "sizing_mode": self.target_unit_rule(),
        }

    def pool_exchange_id(self) -> Optional[str]:
        """The venue id the pool page shows."""
        if 0 <= self.pool_exchange_index < len(self.exchanges):
            return bag_text(self.exchanges[self.pool_exchange_index], EXCHANGE_ID_KEY)
        return None

    def set_pool_exchange_index(self, value: Any) -> None:
        """Pick one venue on the pool page."""
        self.pool_exchange_index = list_position(value, len(self.exchanges))
        self.calls.append(
            [COMBO_SET_CURRENT_INDEX, "pool_exchange", self.pool_exchange_index]
        )
        self.on_pool_exchange_changed()

    def on_pool_exchange_changed(self) -> None:
        """Load the picked venue's markets and refill the alt list."""
        found = self.pool_exchange_id()
        if not found:
            return
        self.pool_status = POOL_LOADING_FORMAT.format(exchange=found.capitalize())
        self.calls.append([LABEL_SET_TEXT, "pool_status", self.pool_status])
        self.calls.append([SAFE_PROCESS_EVENTS, SAFE_EVENTS_REASON])
        if found not in self.markets:
            self.calls.append([MARKET_FETCH, found])
            self.fetched.append(found)
            self.markets[found] = recorded_market_rows(found, self.sector)
        self.refresh_alt_list()

    def refresh_alt_list(self) -> None:
        """Refill the alt list with the pairs quoted in the pool's base."""
        found = self.pool_exchange_id()
        base = self.combo_text("pool_base").strip().upper()
        rows = self.markets.get(found, [])
        self.calls.append([LIST_CLEAR, "alt_list"])
        kept = [
            row
            for row in rows
            if row.get(MARKET_QUOTE_KEY) == base
            and bag_text(row, MARKET_BASE_KEY)
            and bag_text(row, MARKET_SYMBOL_KEY)
        ]
        kept.sort(
            key=lambda row: bag_number(row, MARKET_VOLUME_KEY) or 0.0, reverse=True
        )
        self.alt_items = []
        for row in kept:
            label = alt_label(row)
            named = bag_text(row, MARKET_SYMBOL_KEY)
            self.alt_items.append([label, named])
            self.calls.append([LIST_ADD_ITEM, "alt_list", label, named])
        self.pool_status = POOL_PAIR_COUNT_FORMAT.format(count=len(kept), base=base)
        self.calls.append([LABEL_SET_TEXT, "pool_status", self.pool_status])

    def pool_config(self) -> dict:
        """The venue and pool base the pool page collected."""
        return {
            "exchange_id": self.pool_exchange_id(),
            "base_currency": self.combo_text("pool_base").strip().upper(),
            "target_asset": POOL_SIGIL,
        }

    def set_mode_groups(self) -> None:
        """Show the groups the picked mode uses and hide the rest."""
        extractor = self.is_extractor()
        grid = self.is_grid()
        self.params_is_extractor = extractor
        scrum_visible = not grid and not extractor
        for name in SCRUM_GROUPS:
            self.group_visible[name] = scrum_visible
            self.calls.append([GROUP_SET_VISIBLE, name, scrum_visible])
        self.group_visible["extractor_group"] = extractor
        self.calls.append([GROUP_SET_VISIBLE, "extractor_group", extractor])
        self.set_market_groups()
        if extractor:
            self.params_subtitle = PARAMS_SUBTITLE_EXTRACTOR
        elif grid:
            self.params_subtitle = PARAMS_SUBTITLE_GRID
        else:
            self.params_subtitle = PARAMS_SUBTITLE_SCRUMMING
        self.calls.append([PAGE_SET_SUB_TITLE, PARAMS, self.params_subtitle])

    def set_exchange_id(self, exchange_id: Any, supported: Any = None) -> None:
        """Keep only the picked venue's timeframes, else the current one, greyed."""
        from ...exchange.timeframes import unserved_timeframe_notice

        self.exchange_id = exchange_id
        current = self.combo_data("ta_timeframe") or TA_TIMEFRAME_DEFAULT
        offered = offered_timeframes(exchange_id, supported)
        self.ta_served = bool(offered)
        allowed = offered or (current,)
        self.calls.append([COMBO_CLEAR, "ta_timeframe"])
        self.ta_timeframe_items = [[found, found] for found in allowed]
        for found in allowed:
            self.calls.append([COMBO_ADD_ITEM, "ta_timeframe", found, found])
        index = next(
            (
                at
                for at, pair in enumerate(self.ta_timeframe_items)
                if pair[1] == current
            ),
            -1,
        )
        if index < 0:
            index = next(
                (
                    at
                    for at, pair in enumerate(self.ta_timeframe_items)
                    if pair[1] == TA_TIMEFRAME_DEFAULT
                ),
                -1,
            )
        index = max(index, 0)
        self.combo_indexes["ta_timeframe"] = index
        self.calls.append([COMBO_SET_CURRENT_INDEX, "ta_timeframe", index])
        self.ta_notice = unserved_timeframe_notice(
            str(exchange_id or ""), current, str(self.combo_data("ta_timeframe") or "")
        )
        self._refill_read_items()

    def set_phantom_exchange_id(self, exchange_id: Any, supported: Any = None) -> None:
        """Grey out the phantom timeframes the picked venue does not offer."""
        self.exchange_id = exchange_id
        allowed = set(offered_timeframes(exchange_id, supported))
        named = exchange_id or PHANTOM_UNKNOWN_EXCHANGE
        for found in PHANTOM_TIMEFRAMES:
            offered = found in allowed
            self.phantom_enabled_timeframes[found] = offered
            self.calls.append([CHECK_SET_ENABLED, found, offered])
            if not offered and self.phantom_checks[found]:
                self.phantom_checks[found] = False
                self.calls.append([CHECK_SET_CHECKED, found, False])
            state = (
                PHANTOM_SUPPORTED_TEXT
                if offered
                else PHANTOM_UNSUPPORTED_FORMAT.format(exchange=named)
            )
            self.phantom_tool_tips[found] = self.phantom_refusal(
                found
            ) or PHANTOM_TOOL_TIP_FORMAT.format(timeframe=found, state=state)
            self.calls.append(
                [CHECK_SET_TOOL_TIP, found, self.phantom_tool_tips[found]]
            )

    def apply_stored_phantom_timeframe(self) -> None:
        """Tick the one stored phantom timeframe, refusing one the bot cannot use.

        The Settings dialog writes ``default_phantom_timeframe`` and this is
        where it reaches a new bot. A timeframe at or below the bot's own TA
        Timeframe, or one the venue does not offer, stays clear and its box
        carries the refusal. A box the operator has already ticked keeps his
        choice.
        """
        wanted = str(
            self.defaults.get(
                DEFAULT_PHANTOM_TIMEFRAME_KEY, PHANTOM_TIMEFRAME_STORED_DEFAULT
            )
        )
        if any(self.phantom_checks.values()):
            return
        if wanted not in self.phantom_checks:
            return
        self.set_phantom_timeframe(wanted, True)

    def phantom_refusal(self, timeframe: str) -> str:
        """The line refusing ``timeframe`` as a phantom, empty when it runs.

        A timeframe at or below the bot's own TA Timeframe, or one the venue
        does not offer, can never reach the Comp field.
        """
        parent = str(self.combo_data(TA_COMBO_NAME) or EMPTY_TEXT)
        if not is_higher_timeframe(timeframe, parent):
            return PHANTOM_NOT_HIGHER_FORMAT.format(timeframe=timeframe, parent=parent)
        if not self.phantom_enabled_timeframes[timeframe]:
            return PHANTOM_NOT_OFFERED_FORMAT.format(
                timeframe=timeframe,
                exchange=self.exchange_id or PHANTOM_UNKNOWN_EXCHANGE,
            )
        return EMPTY_TEXT

    def set_phantom_timeframe(self, timeframe: str, value: Any) -> None:
        """Tick or clear one phantom timeframe, keeping the selection at one.

        Ticking clears every other box. A timeframe ``phantom_refusal``
        names stays clear and carries the reason in its tool tip.
        """
        if timeframe not in self.phantom_checks:
            raise KeyError(REFUSAL_UNKNOWN_FIELD.format(name=timeframe))
        wanted = check_value(value)
        if not wanted:
            self.phantom_checks[timeframe] = False
            self.calls.append([CHECK_SET_CHECKED, timeframe, False])
            return
        refused = self.phantom_refusal(timeframe)
        if refused:
            why = (
                REFUSAL_PHANTOM_NOT_OFFERED
                if not self.phantom_enabled_timeframes[timeframe]
                else REFUSAL_PHANTOM_NOT_HIGHER
            )
            self.refusal = why
            self.refusals.append(why)
            self.phantom_tool_tips[timeframe] = refused
            self.calls.append([CHECK_SET_TOOL_TIP, timeframe, refused])
            self.calls.append([CHECK_SET_CHECKED, timeframe, False])
            return
        for found in PHANTOM_TIMEFRAMES:
            if found != timeframe and self.phantom_checks[found]:
                self.phantom_checks[found] = False
                self.calls.append([CHECK_SET_CHECKED, found, False])
        self.phantom_checks[timeframe] = True
        self.calls.append([CHECK_SET_CHECKED, timeframe, True])

    def phantom_selection(self) -> list:
        """The one ticked phantom timeframe that the venue offers and that
        outranks the bot's own TA Timeframe."""
        return [
            found
            for found in PHANTOM_TIMEFRAMES
            if self.phantom_checks[found] and not self.phantom_refusal(found)
        ]

    def params_config(self) -> dict:
        """The settings the parameter page collected, per mode."""
        if self.params_is_extractor:
            return dict(
                {
                    "extractor_chunk_size_usd": self.numbers["ext_chunk_size_usd"],
                    "extractor_artillery_size_usd": self.numbers[
                        "ext_artillery_size_usd"
                    ],
                    "extractor_scan_top_n": int(self.numbers["ext_scan_top_n"]),
                    "extractor_scan_refresh_candles": int(
                        self.numbers["ext_scan_refresh"]
                    ),
                    "extractor_exit_pct": self.numbers["ext_exit_pct"],
                    "trading_fee_pct": self.numbers[EXTRACTOR_FEE_FIELD],
                }
            )
        config = {"visibility": self.combo_data("visibility")}
        highest_entry = self.numbers["max_entry_px"]
        lowest_entry = self.numbers["min_entry_px"]
        config.update(
            {
                "stack_mode": self.checks["stack_mode"],
                "split_distance": self.numbers["split_distance"],
                "stack_tranche_count_target": int(self.numbers["stack_count"]),
                "stack_spacing_mode": self.combo_data("stack_spacing"),
                "scrumming_interval_pct": self.numbers["scrumming_interval"],
                "bb_tolerance_pct": self.numbers["bb_tolerance"],
                "proximity_boost_pct": self.numbers["proximity_boost"],
                "bb_landing_strip_candles": int(self.numbers["ls_candles"]),
                "landing_strip_boost_pct": self.numbers["landing_strip_boost"],
                "ta_timeframe": self.combo_data("ta_timeframe"),
                "target_balance": self.numbers["target_balance"],
                "max_entry_price": (
                    float(highest_entry) if highest_entry > 0 else None
                ),
                "min_entry_price": (float(lowest_entry) if lowest_entry > 0 else None),
                "trading_fee_pct": self.numbers["trading_fee"],
                "max_target_growth_pct": self.numbers["max_target_growth_pct"],
                "scrum_read_timeframe": str(self.combo_data(READ_COMBO_NAME) or ""),
                "band_travel_pct": int(self.numbers["band_travel_pct"]),
                "hedge_rebalance_active": self.checks["hedge_rebalance"],
                "hedge_balance": self.numbers["hedge_amount"],
                "circuit_breaker_soft_pct": self.numbers["cb_soft_pct"],
                "circuit_breaker_hard_pct": self.numbers["cb_hard_pct"],
                "circuit_breaker_cooldown_candles": int(self.numbers["cb_cooldown"]),
                "max_cartridge_size_pct": self.numbers["max_cartridge_pct"],
                "cartridge_boost_pct": self.numbers["cartridge_boost"],
                "max_cartridge_smart": self.checks["cartridge_smart_chk"],
                "max_cartridge_smart_ceiling_pct": self.numbers[
                    "cartridge_smart_ceiling"
                ],
                "position_ceiling_enabled": self.checks["position_ceiling_enabled"],
                "position_ceiling_multiple": self.numbers["position_ceiling_multiple"],
                "detonation_enabled": self.checks["detonation_enabled"],
                "detonation_timeframe": self.combo_data("detonation_timeframe"),
                "detonation_confidence_min": self.numbers["detonation_confidence_min"],
                "scrum_require_ta_bullish": self.checks["gate_scrum_ta_chk"],
                "scrum_hold_in_uptrend": self.checks["gate_scrum_uptrend_chk"],
                "scrum_defer_to_htf": self.checks["gate_scrum_htf_chk"],
                "fold_require_ta_bearish": self.checks["gate_fold_ta_chk"],
                "fold_defer_to_htf": self.checks["gate_fold_htf_chk"],
            }
        )
        for name in self.details_options:
            spec = DETAILS_NUMBER_FIELDS.get(name)
            if spec is None:
                config[details_field(name)] = self.checks[name]
            elif spec["kind"] == SPIN_INT:
                config[details_field(name)] = int(self.numbers[name])
            else:
                config[details_field(name)] = float(self.numbers[name])
        if self.group_visible.get("whole_unit_group"):
            config["whole_unit_opening_units"] = int(
                self.numbers["whole_unit_open_units"]
            )
        if self.group_visible.get("expiry_group"):
            config.update(
                {
                    "expiry_close_action": self.combo_data("expiry_close"),
                    "expiry_lead_mode": self.combo_data("expiry_lead_mode"),
                    "expiry_lead_fraction": self.numbers["expiry_lead_fraction"],
                    "expiry_lead_days": self.numbers["expiry_lead_days"],
                    "expiry_horizon_days": self.numbers["expiry_horizon"],
                }
            )
        return config

    def phantom_config(self) -> dict:
        """The phantom settings the phantom page collected."""
        return {
            "enable_phantoms": self.checks["phantom_enable"],
            "phantom_timeframes": self.phantom_selection(),
            "lock_candle_count": int(self.numbers["lock_candles"]),
        }

    def validate_page(self, answer: Any = None, keep_going: Any = False) -> bool:
        """Say whether the wizard may leave the page it is on.

        The phantom page is the only one that refuses. ``answer`` is the
        call-budget verdict, a pair of whether the set is allowed and
        the line to show. ``keep_going`` is the operator pressing
        Continue anyway on the warning box.
        """
        self.warning_box = None
        if self.current_page != PHANTOM:
            return True
        if not self.checks["phantom_enable"]:
            return True
        chosen = self.phantom_selection()
        if not chosen:
            return True
        named = self.exchange_id or EMPTY_TEXT
        if not named:
            return True
        if answer is None:
            return True
        self.calls.append([LOAD_MONITOR_CALL, named, len(chosen)])
        allowed, reason = answer
        if allowed:
            return True
        self.warning_box = [
            API_WARNING_TITLE,
            API_WARNING_FORMAT.format(count=len(chosen), exchange=named, reason=reason),
            API_WARNING_INFORMATIVE,
        ]
        self.calls.append([MESSAGE_BOX_WARNING, *self.warning_box])
        return bool(keep_going)

    def current_page_id(self) -> int:
        """The page the wizard is on, or -1 once it has been closed."""
        if self.closed_page:
            return NO_PAGE_ID
        return PAGE_IDS[self.current_page]

    def next_page(self) -> int:
        """The page number the wizard goes to next, -1 where the route ends."""
        return next_page_id(self.current_page_id(), self.mode)

    def is_final_page(self) -> bool:
        """Say whether the page the wizard is on offers Finish."""
        return self.next_page() == NO_PAGE_ID

    def go_next(self, answer: Any = None, keep_going: Any = False) -> bool:
        """Leave the page forwards, unless the page refuses."""
        self.refusal = REFUSAL_NONE
        if self.current_page == MODE and not self.offered_modes:
            self.refusal = REFUSAL_NO_VARIANT
            self.refusals.append(REFUSAL_NO_VARIANT)
            return False
        if not self.validate_page(answer, keep_going):
            self.refusal = REFUSAL_API_LOAD
            self.refusals.append(REFUSAL_API_LOAD)
            return False
        goes_to = self.next_page()
        if goes_to == NO_PAGE_ID:
            self.refusal = REFUSAL_NO_ROUTE
            self.refusals.append(REFUSAL_NO_ROUTE)
            return False
        self.calls.append([WIZARD_NEXT, self.current_page])
        self.history.append(self.current_page)
        self.current_page = PAGE_NAMES[goes_to]
        self.calls.append([PAGE_ENTERED, self.current_page, goes_to])
        self.on_page_changed()
        return True

    def go_back(self) -> bool:
        """Leave the page backwards, unless nothing came before it."""
        self.refusal = REFUSAL_NONE
        if not self.history:
            self.refusal = REFUSAL_NO_HISTORY
            self.refusals.append(REFUSAL_NO_HISTORY)
            return False
        self.calls.append([WIZARD_BACK, self.current_page])
        self.current_page = self.history.pop()
        self.calls.append(
            [PAGE_ENTERED, self.current_page, PAGE_IDS[self.current_page]]
        )
        self.on_page_changed()
        return True

    def on_page_changed(self) -> None:
        """Re-lay the page the wizard just entered around the picked mode.

        The venue's timeframe support reaches the pages only here, which
        is where the shipped wizard applies it: a page never entered
        keeps every timeframe.
        """
        venue = self.exchange_id_at(self.exchange_index)
        offered = self.timeframes.get(venue)
        if self.current_page == PARAMS:
            self.set_mode_groups()
            self.set_exchange_id(venue, offered)
        elif self.current_page == PHANTOM:
            self.set_phantom_exchange_id(venue, offered)
            self.apply_stored_phantom_timeframe()

    def cancel(self) -> None:
        """Close the wizard without creating a bot.

        The wizard is left on no page at all, which is what it reports
        after a reject, so the route out of it starts from nothing.
        """
        self.outcome = OUTCOME_CANCELLED
        self.calls.append([WIZARD_REJECT, self.current_page])
        self.closed_page = True

    def finish(self) -> bool:
        """Create the bot if the page offers Finish and the market is tradeable.

        An accumulation bot on a market ``target_reason`` names is refused under
        ``REFUSAL_UNTRADEABLE``.
        """
        self.refusal = REFUSAL_NONE
        if not self.is_final_page():
            self.refusal = REFUSAL_NOT_FINAL
            self.refusals.append(REFUSAL_NOT_FINAL)
            return False
        if not self.is_extractor() and self.target_reason():
            self.refusal = REFUSAL_UNTRADEABLE
            self.refusals.append(REFUSAL_UNTRADEABLE)
            return False
        self.outcome = OUTCOME_FINISHED
        self.calls.append([WIZARD_ACCEPT, self.current_page])
        return True

    def walk(self, steps: Any) -> None:
        """Take one sequence of forward, back, cancel and finish steps."""
        for step in list(steps or []):
            name = step[0] if isinstance(step, (list, tuple)) else step
            rest = list(step[1:]) if isinstance(step, (list, tuple)) else []
            if name == WALK_NEXT:
                self.go_next(*rest)
            elif name == WALK_BACK:
                self.go_back()
            elif name == WALK_CANCEL:
                self.cancel()
            elif name == WALK_FINISH:
                self.finish()
            else:
                raise KeyError(REFUSAL_UNKNOWN_PAGE.format(name=name))

    def get_bot_config(self) -> dict:
        """The settings the new bot is created from."""
        config: dict = {}
        if self.is_extractor():
            config["mode"] = EXTRACTOR_MODE
            config.update(self.pool_config())
        else:
            config["mode"] = SCRUMMING_MODE
            config.update(self.asset_config())
        config.update(self.params_config())
        if config["mode"] == EXTRACTOR_MODE:
            config["enable_phantoms"] = False
            config["profit_folding_active"] = False
        else:
            config.update(self.phantom_config())
        return config


def with_new_bot_weights(config: dict) -> dict:
    """``config`` with ``own_ta_weights`` at ``new_bot_weights`` when ``mode`` is
    ``SCRUMMING_MODE``."""
    if config.get("mode") == SCRUMMING_MODE:
        from ...trading.ta_engine import new_bot_weights

        config["own_ta_weights"] = new_bot_weights()
    return config


CONFIG_FIELDS = (
    "mode",
    "exchange_id",
    "base_currency",
    "target_asset",
    "symbol",
    "asset_class",
    "sizing_mode",
    "visibility",
)


def _apply_venue_steps(model: BotWizardModel, steps: dict) -> None:
    """Take the mode, the venue list and the venue each page shows."""
    if steps.get("descriptions") is not None:
        model.descriptions = readable_bag(steps["descriptions"])
    if steps.get("mode") is not None:
        model.select_mode(steps["mode"] == EXTRACTOR_MODE)
    if steps.get("markets") is not None:
        model.markets.update(readable_markets(steps["markets"]))
    if steps.get("exchange_index") is not None:
        model.set_exchange_index(steps["exchange_index"])
    if steps.get("asset_sector") is not None:
        model.set_sector(steps["asset_sector"])
    for name, page in readable_bag(steps.get("grid_pages")).items():
        model.set_grid_page(name, page)
    if steps.get("pool_exchange_index") is not None:
        model.set_pool_exchange_index(steps["pool_exchange_index"])


def _lay_venue_timeframes(model: BotWizardModel, steps: dict) -> None:
    """Lay the ``set_exchange_id`` entries the page drew for TA Timeframe and Read
    Rate before ``_apply_field_steps`` takes a pick from them."""
    picked = readable_bag(steps.get("combo_indexes"))
    if TA_COMBO_NAME in picked or READ_COMBO_NAME in picked:
        venue = model.exchange_id_at(model.exchange_index)
        model.set_exchange_id(venue, model.timeframes.get(venue))


def _apply_field_steps(model: BotWizardModel, steps: dict) -> None:
    """Take every value the operator types or picks on a page."""
    setters = (
        ("numbers", model.set_number),
        ("checks", model.set_check),
        ("radios", model.set_radio),
        ("combo_indexes", model.set_combo_index),
        ("texts", model.set_text),
        ("phantom_timeframes", model.set_phantom_timeframe),
    )
    for key, setter in setters:
        for name, value in readable_bag(steps.get(key)).items():
            setter(name, value)
    if steps.get("target_index") is not None:
        model.set_target_index(steps["target_index"])


def drive_model(model: BotWizardModel, steps: dict) -> BotWizardModel:
    """Run one set of steps over the model, in the order a person works."""
    _apply_venue_steps(model, steps)
    _lay_venue_timeframes(model, steps)
    _apply_field_steps(model, steps)
    if steps.get("exchange_id") is not None:
        model.set_exchange_id(steps["exchange_id"])
    if steps.get("show_info"):
        model.show_info()
    if steps.get("walk") is not None:
        model.walk(steps["walk"])
    return model


def field_catalogue(model: BotWizardModel) -> dict:
    """Every field ``model`` carries, with its wording and its default."""
    return {
        "numbers": {name: dict(spec) for name, spec in model.number_fields().items()},
        "checks": model.check_fields(),
        "radios": dict(RADIO_FIELDS),
        "combos": {
            name: [list(one) for one in items] for name, items in COMBO_FIELDS.items()
        },
        "combo_default_index": dict(COMBO_DEFAULT_INDEX),
        "texts": dict(TEXT_FIELDS),
        "placeholders": dict(PLACEHOLDERS),
        "row_labels": dict(ROW_LABELS),
        "check_texts": dict(CHECK_TEXTS),
        "radio_texts": dict(RADIO_TEXTS),
        "button_texts": dict(BUTTON_TEXTS),
        "label_texts": dict(LABEL_TEXTS),
        "tool_tips": dict(TOOL_TIPS),
        "stack_mode_default": STACK_MODE_DEFAULT,
    }


def layout_catalogue() -> dict:
    """The spacing, margins and scroll settings the pages are laid out with."""
    return {
        "outer_margins": list(OUTER_MARGINS),
        "outer_spacing_px": OUTER_SPACING_PX,
        "groups_margins": list(GROUPS_MARGINS),
        "groups_spacing_px": GROUPS_SPACING_PX,
        "form_horizontal_spacing_px": FORM_HORIZONTAL_SPACING_PX,
        "form_vertical_spacing_px": FORM_VERTICAL_SPACING_PX,
        "form_label_alignment": FORM_LABEL_ALIGNMENT,
        "form_field_growth": FORM_FIELD_GROWTH,
        "scroll_frame_shape": SCROLL_FRAME_SHAPE,
        "scroll_horizontal_policy": SCROLL_HORIZONTAL_POLICY,
        "scroll_vertical_policy": SCROLL_VERTICAL_POLICY,
        "scroll_widget_resizable": SCROLL_WIDGET_RESIZABLE,
        "muted_property": [MUTED_PROPERTY, MUTED_VALUE],
        "muted_labels": list(MUTED_LABELS),
        "word_wrapped_labels": list(WORD_WRAPPED_LABELS),
    }


def format_catalogue() -> dict:
    """Every wording the wizard builds a line of text from."""
    return {
        "volume_billion": VOLUME_BILLION_FORMAT,
        "volume_million": VOLUME_MILLION_FORMAT,
        "volume_thousand": VOLUME_THOUSAND_FORMAT,
        "volume_part": VOLUME_PART_FORMAT,
        "volatility_part": VOLATILITY_PART_FORMAT,
        "label_with_parts": LABEL_WITH_PARTS_FORMAT,
        "alt_label_with_volume": ALT_LABEL_WITH_VOLUME_FORMAT,
        "loading": LOADING_FORMAT,
        "pool_loading": POOL_LOADING_FORMAT,
        "fetch_failed": FETCH_FAILED_FORMAT,
        "pair_count": PAIR_COUNT_FORMAT,
        "pool_pair_count": POOL_PAIR_COUNT_FORMAT,
        "no_info": NO_INFO_FORMAT,
        "info_title": INFO_TITLE_FORMAT,
        "no_description": NO_DESCRIPTION_FORMAT,
        "phantom_tool_tip": PHANTOM_TOOL_TIP_FORMAT,
        "phantom_unsupported": PHANTOM_UNSUPPORTED_FORMAT,
    }


def threshold_catalogue() -> dict:
    """The numbers and fixed words the wizard compares and falls back to."""
    return {
        "volume_billion": VOLUME_BILLION,
        "volume_million": VOLUME_MILLION,
        "volume_thousand": VOLUME_THOUSAND,
        "fetch_error_limit": FETCH_ERROR_LIMIT,
        "part_separator": PART_SEPARATOR,
        "no_volume_text": NO_VOLUME_TEXT,
        "no_pairs_in_base_format": NO_PAIRS_IN_BASE_FORMAT,
        "no_sector_market_format": NO_SECTOR_MARKET_FORMAT,
        "no_venue_market_format": NO_VENUE_MARKET_FORMAT,
        "no_venue_reason": NO_VENUE_REASON,
        "no_pairs_data": NO_PAIRS_DATA,
        "sorted_by_volume_suffix": SORTED_BY_VOLUME_SUFFIX,
        "phantom_supported_text": PHANTOM_SUPPORTED_TEXT,
        "phantom_unknown_exchange": PHANTOM_UNKNOWN_EXCHANGE,
        "info_box_icon": INFO_BOX_ICON,
    }


def refusal_catalogue() -> dict:
    """Every refusal the wizard can make, by name."""
    return {
        "wrong_number": REFUSAL_WRONG_NUMBER,
        "wrong_check": REFUSAL_WRONG_CHECK,
        "wrong_text": REFUSAL_WRONG_TEXT,
        "too_large": REFUSAL_TOO_LARGE,
        "not_a_whole_number": REFUSAL_NOT_A_WHOLE_NUMBER,
        "unknown_field": REFUSAL_UNKNOWN_FIELD,
        "unknown_page": REFUSAL_UNKNOWN_PAGE,
        "none": REFUSAL_NONE,
        "api_load": REFUSAL_API_LOAD,
        "not_final": REFUSAL_NOT_FINAL,
        "no_route": REFUSAL_NO_ROUTE,
        "no_history": REFUSAL_NO_HISTORY,
        "untradeable": REFUSAL_UNTRADEABLE,
        "no_variant": REFUSAL_NO_VARIANT,
    }


def counter_catalogue() -> dict:
    """What the shipped wizard connects, builds and starts, by count."""
    return {
        "actions": dict(ACTIONS),
        "runtime_connect_total": RUNTIME_CONNECT_TOTAL,
        "source_connect_total": SOURCE_CONNECT_TOTAL,
        "signal_names": list(SIGNAL_NAMES),
        "signal_emit_total": SIGNAL_EMIT_TOTAL,
        "timers": dict(TIMERS),
        "timers_started": list(TIMERS_STARTED),
        "timer_delays_ms": list(TIMER_DELAYS_MS),
        "threads_built": list(THREADS_BUILT),
        "threads_started": list(THREADS_STARTED),
        "bus_topics": list(BUS_TOPICS),
        "bus_emits": list(BUS_EMITS),
    }


def page_state(model: BotWizardModel) -> dict:
    """Where the wizard is, where it came from and where it can go."""
    return {
        "names": list(PAGES),
        "ids": dict(PAGE_IDS),
        "register_order": list(PAGE_REGISTER_ORDER),
        "start": START_PAGE,
        "start_id": START_PAGE_ID,
        "no_page_id": NO_PAGE_ID,
        "titles": dict(PAGE_TITLES),
        "subtitles": dict(PAGE_SUBTITLES),
        "groups": {name: list(found) for name, found in PAGE_GROUPS.items()},
        "rows": {
            name: list(page_rows(name, model.sub_sector_items)) for name in PAGE_ROWS
        },
        "current": model.current_page,
        "current_id": model.current_page_id(),
        "history": list(model.history),
        "is_final": model.is_final_page(),
        "next_id": model.next_page(),
    }


def mode_state(model: BotWizardModel) -> dict:
    """Which engine is picked, which the sector offers, and the route each takes."""
    return {
        "names": list(MODES),
        "offered": list(model.offered_modes),
        "texts": dict(model.mode_texts),
        "refusal": model.variant_refusal,
        "variants_line": model.variants_text,
        "extractor_sectors": extractor_sectors(),
        "selected": model.mode,
        "is_extractor": model.is_extractor(),
        "params_is_extractor": model.params_is_extractor,
        "is_grid": model.is_grid(),
        "grid_is_selectable": GRID_IS_SELECTABLE,
        "next_page": {
            name: {page: route[page] for page in PAGES}
            for name, route in NEXT_PAGE.items()
        },
        "final_pages": {name: list(found) for name, found in FINAL_PAGES.items()},
    }


def asset_page_state(model: BotWizardModel) -> dict:
    """The venue, the base drop-down, the pair list and the info button on the
    asset page.

    ``base_items`` is what ``refill_base_items`` put into the drop-down the
    ``base_combo`` name points at, which ``comboItems`` draws ahead of
    ``COMBO_FIELDS``.
    """
    return {
        "exchange_index": model.exchange_index,
        "exchange_items": model.exchange_items(),
        "sector": model.sector,
        "grid_names": list(ASSET_GRIDS),
        "grids": model.asset_grids(),
        "base_combo": BASE_COMBO_NAME,
        "base_items": [list(one) for one in model.base_items],
        "sub_sector_combo": SUB_SECTOR_COMBO,
        "sub_sector_items": [list(one) for one in model.sub_sector_items],
        "target_items": [list(one) for one in model.target_items],
        "target_symbols": list(model.target_symbols),
        "target_symbol": model.target_symbol(),
        "target_hues": list(model.target_hues),
        "target_reasons": list(model.target_reasons),
        "target_unit_rules": list(model.target_unit_rules),
        "target_index": model.target_index,
        "target_data": model.target_data(),
        "target_reason": model.target_reason(),
        "creatable": model.creatable(),
        "status": model.asset_status,
        "variant_label": ROW_LABELS[VARIANT_ROW],
        "variant_line": model.variant_text,
        "info_tool_tip": model.info_tool_tip,
        "info_box": model.info_box,
        "target_minimum_width_px": TARGET_COMBO_MINIMUM_WIDTH_PX,
        "target_icon_size_px": list(TARGET_COMBO_ICON_SIZE_PX),
        "info_button_style": INFO_BUTTON_STYLE,
        "config": model.asset_config(),
    }


def unit_page_state(model: BotWizardModel) -> dict:
    """The sector the wizard holds, the picked market's unit rule and every
    unit line the parameter page draws."""
    return {
        "sector": model.sector,
        "variant": model.target_variant(),
        "rule": model.target_unit_rule(),
        "whole": model.is_whole_unit(),
        "expires": model.target_expires(),
        "price": model.target_price(),
        "notes": model.unit_notes(),
        "note_names": list(UNIT_NOTES),
        "minimum": whole_unit_minimum(),
        "interval_units": interval_unit_count(model.numbers["scrumming_interval"]),
        "whole_interval_units": whole_interval_units(
            model.numbers["scrumming_interval"]
        ),
    }


def pool_page_state(model: BotWizardModel) -> dict:
    """The venue, the pool base and the alt list on the pool page."""
    return {
        "exchange_index": model.pool_exchange_index,
        "exchange_items": model.exchange_items(),
        "alt_items": [list(one) for one in model.alt_items],
        "status": model.pool_status,
        "pool_bases": list(POOL_BASES),
        "alt_list_minimum_height_px": ALT_LIST_MINIMUM_HEIGHT_PX,
        "alt_list_accessible_name": ALT_LIST_ACCESSIBLE_NAME,
        "alt_list_selection_mode": ALT_LIST_SELECTION_MODE,
        "pool_sigil": POOL_SIGIL,
        "config": model.pool_config(),
    }


def phantom_page_state(model: BotWizardModel) -> dict:
    """The phantom timeframes and the call-budget warning box."""
    return {
        "timeframes": list(PHANTOM_TIMEFRAMES),
        "checked": dict(model.phantom_checks),
        "enabled": dict(model.phantom_enabled_timeframes),
        "tool_tips": dict(model.phantom_tool_tips),
        "default": PHANTOM_TIMEFRAME_DEFAULT,
        "selection": model.phantom_selection(),
        "config": model.phantom_config(),
        "warning_box": model.warning_box,
        "warning_title": API_WARNING_TITLE,
        "warning_format": API_WARNING_FORMAT,
        "warning_informative": API_WARNING_INFORMATIVE,
        "warning_icon": API_WARNING_ICON,
        "warning_back_text": API_WARNING_BACK_TEXT,
        "warning_continue_text": API_WARNING_CONTINUE_TEXT,
        "warning_back_role": API_WARNING_BACK_ROLE,
        "warning_continue_role": API_WARNING_CONTINUE_ROLE,
    }


def build_view_model(
    exchanges: Any = None,
    defaults: Any = None,
    markets: Any = None,
    steps: Optional[dict] = None,
    timeframes: Any = None,
    sector: Any = "",
    details_options: Any = DETAILS_OPTION_NAMES,
    variant_row: Any = False,
    sub_sector_row: Any = False,
    group_sector: Any = "",
    venue_states: Any = None,
    reads_record: Any = False,
) -> dict:
    """Give back the whole wizard state as one serialisable dict, ``sector``
    deciding both the target list and the unit rule the pages state.

    ``details_options``, ``group_sector``, ``venue_states`` and
    ``reads_record`` reach ``BotWizardModel`` unchanged.
    """
    model = drive_model(
        BotWizardModel(
            exchanges,
            defaults,
            markets,
            timeframes,
            sector,
            details_options,
            variant_row,
            sub_sector_row,
            group_sector,
            venue_states,
            reads_record,
        ),
        dict(steps or {}),
    )
    return {
        "method": METHOD,
        "window": {
            "title": WINDOW_TITLE,
            "accessible_name": ACCESSIBLE_NAME,
            "accessible_description": ACCESSIBLE_DESCRIPTION,
            "minimum_size_px": list(MINIMUM_SIZE_PX),
            "opening_size_px": list(OPENING_SIZE_PX),
        },
        "pages": page_state(model),
        "modes": mode_state(model),
        # ``radio_texts`` carries the sector's own variant name here, and an
        # empty text for an engine the sector does not offer, which is the row
        # ``bot_wizard.js`` then draws no radio for.
        "fields": {**field_catalogue(model), "radio_texts": dict(model.mode_texts)},
        "values": {
            "numbers": dict(model.numbers),
            "number_specs": {
                name: dict(spec) for name, spec in model.number_specs.items()
            },
            "refused": {str(name): True for name in model.refused},
            "refused_text": REFUSED_FIGURE_TEXT,
            "checks": dict(model.checks),
            "radios": dict(model.radios),
            "combo_indexes": dict(model.combo_indexes),
            "texts": dict(model.texts),
        },
        "groups": {
            "titles": dict(GROUP_TITLES),
            "scrum": list(SCRUM_GROUPS),
            "market": list(MARKET_GROUPS),
            "extractor": list(EXTRACTOR_GROUPS),
            "phantom": list(PHANTOM_GROUPS),
            "rows": model.group_rows(),
            "visible": dict(model.group_visible),
            "offered": model.offered_rows(),
            "params_subtitle": model.params_subtitle,
            "params_subtitle_scrumming": PARAMS_SUBTITLE_SCRUMMING,
            "params_subtitle_extractor": PARAMS_SUBTITLE_EXTRACTOR,
            "params_subtitle_grid": PARAMS_SUBTITLE_GRID,
        },
        "asset_page": asset_page_state(model),
        "unit_page": unit_page_state(model),
        "pool_page": pool_page_state(model),
        "phantom_page": phantom_page_state(model),
        "timeframes": {
            "offered": {name: list(found) for name, found in model.timeframes.items()},
            "ta": list(TA_TIMEFRAMES),
            "ta_default": TA_TIMEFRAME_DEFAULT,
            "ta_combo": TA_COMBO_NAME,
            "ta_items": [list(one) for one in model.ta_timeframe_items],
            "ta_served": model.ta_served,
            "ta_notice": model.ta_notice,
            "read_combo": READ_COMBO_NAME,
            "read_items": [list(one) for one in model.read_timeframe_items],
            "base_currencies": list(BASE_CURRENCIES),
        },
        "layout": layout_catalogue(),
        "icon": {
            "size_px": ICON_SIZE_PX,
            "hue_wheel": ICON_HUE_WHEEL,
            "saturation": ICON_SATURATION,
            "value": ICON_VALUE,
            "text_color": ICON_TEXT_COLOR,
            "font_family": ICON_FONT_FAMILY,
            "font_scale": ICON_FONT_SCALE,
        },
        "formats": format_catalogue(),
        "thresholds": threshold_catalogue(),
        "walk": {
            "outcome": model.outcome,
            "closed": model.closed_page,
            "open_outcome": OUTCOME_OPEN,
            "outcomes": list(OUTCOMES),
            "refusal": model.refusal,
            "refusal_text": model.refusal_text(),
            "refusals": list(model.refusals),
            "refusal_types": list(REFUSAL_TYPES),
            "steps": list(WALK_STEPS),
            "step_tooltips": dict(WALK_TOOLTIPS),
        },
        "config": model.get_bot_config(),
        "config_fields": list(CONFIG_FIELDS),
        "keys": {
            "default_target_balance": DEFAULT_TARGET_BALANCE_KEY,
            "exchange_display": EXCHANGE_DISPLAY_KEY,
            "exchange_id": EXCHANGE_ID_KEY,
            "market_symbol": MARKET_SYMBOL_KEY,
            "market_base": MARKET_BASE_KEY,
            "market_quote": MARKET_QUOTE_KEY,
            "market_volume": MARKET_VOLUME_KEY,
            "market_volatility": MARKET_VOLATILITY_KEY,
            "market_price": MARKET_PRICE_KEY,
        },
        "refusals": refusal_catalogue(),
        **counter_catalogue(),
        "safe_events_reason": SAFE_EVENTS_REASON,
        "logger_name": LOGGER_NAME,
        "skin": dict(SKIN),
        "info_button_color": INFO_BUTTON_COLOR,
        "empty_text": EMPTY_TEXT,
        "int32_min": INT32_MIN,
        "int32_max": INT32_MAX,
        "spin_double": SPIN_DOUBLE,
        "spin_int": SPIN_INT,
        "muted_value": MUTED_VALUE,
        "step_names": list(STEP_NAMES),
        "call_names": list(CALL_NAMES),
        "fetched": list(model.fetched),
        "calls": [list(one) for one in model.calls],
    }


def view_model(
    params: dict,
    details_options: Any = DETAILS_OPTION_NAMES,
    variant_row: Any = False,
    sub_sector_row: Any = False,
    group_sector: Any = "",
    reads_record: Any = False,
) -> dict:
    """Answer the ``bot_wizard.state`` request through ``build_view_model``,
    which lays out fresh pages from ``params`` on every call.

    ``params`` carries ``venue_states`` where the host reads them, and the
    other arguments reach ``build_view_model`` unchanged.
    """
    steps = {name: params.get(name) for name in STEP_NAMES}
    return build_view_model(
        params.get("exchanges"),
        params.get("defaults"),
        params.get("markets"),
        steps,
        params.get("timeframes"),
        params.get("sector"),
        details_options,
        variant_row,
        sub_sector_row,
        group_sector,
        params.get("venue_states"),
        reads_record,
    )


def live_venue_states() -> dict:
    """``credential_state.recorded_states``, the states the Exchange Status array colours by."""
    from ...exchange.credential_state import recorded_states

    return recorded_states()


def live_view_model(params: dict, live: Any) -> dict:
    """Answer the request with the running program's stored settings and ``live_venue_states`` in it.

    A request carrying its own defaults bag or states keeps them.
    """
    asked = dict(params or {})
    manager = getattr(live, "settings_manager", None)
    if asked.get("defaults") is None and hasattr(manager, "get_all"):
        asked["defaults"] = manager.get_all()
    if asked.get("venue_states") is None:
        asked["venue_states"] = live_venue_states()
    return view_model(asked, sub_sector_row=True, reads_record=True)


def bind_live(live: Any) -> Any:
    """Return a ``bot_wizard.state`` handler reading ``live``.

    ``build_registry`` calls this when the running program serves the bridge.
    """

    def handler(params: dict) -> dict:
        return live_view_model(params or {}, live)

    return handler
