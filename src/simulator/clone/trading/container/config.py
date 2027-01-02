"""Bot modes, states, the ``BotConfig`` dataclass and ``make_bot_config``.

``BotConfig`` carries every operator setting and ``BotStats`` carries the
runtime counters. ``make_bot_config`` refuses a kwarg foreign to the given
``BotMode``. This module imports nothing from the trading package.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field, fields
from enum import Enum
from typing import Any, Callable, Optional

from ...core.settings import DEFAULT_ENABLE_PHANTOMS, DEFAULT_LOCK_CANDLE_COUNT
from ...exchange.base import (
    CONSERVATIVE_LEVERAGE,
    MARGIN_ISOLATED,
    MARGIN_MODES,
    ContractMargin,
)
from ..extractor_credits import DEFAULT_LOG_DIRECTION, DEFAULT_SPREAD_MODE
from ..stack_math import is_shadow

logger = logging.getLogger("acervator.bot")


def leverage_override_on(config) -> bool:
    """True only while ``config.leverage_override`` is the boolean True, the Override box's ticked state."""
    return getattr(config, "leverage_override", False) is True


def stored_contract_leverage(config) -> int:
    """``config.contract_leverage`` where ``as_whole_count`` admits it from ``CONSERVATIVE_LEVERAGE``, else ``CONSERVATIVE_LEVERAGE``."""
    held = as_whole_count(getattr(config, "contract_leverage", CONSERVATIVE_LEVERAGE))
    if held is None or held < CONSERVATIVE_LEVERAGE:
        return CONSERVATIVE_LEVERAGE
    return held


def stored_margin_mode(config) -> str:
    """``config.contract_margin_mode`` where ``MARGIN_MODES`` holds it, else ``MARGIN_ISOLATED``."""
    held = getattr(config, "contract_margin_mode", MARGIN_ISOLATED)
    return held if held in MARGIN_MODES else MARGIN_ISOLATED


def leverage_held(config) -> bool:
    """True while ``config.ta_timeframe`` is ``LEVERAGE_HOLD_TIMEFRAME`` or shorter, or unknown, and the Override box is off."""
    from ...exchange.timeframes import ALL_TIMEFRAMES

    if leverage_override_on(config):
        return False
    named = str(getattr(config, "ta_timeframe", "") or "")
    if named not in ALL_TIMEFRAMES:
        return True
    return ALL_TIMEFRAMES.index(named) <= ALL_TIMEFRAMES.index(LEVERAGE_HOLD_TIMEFRAME)


def contract_margin(config) -> ContractMargin:
    """The ``ContractMargin`` every contract order of ``config``'s bot carries, at 1x while ``leverage_held``."""
    leverage = (
        CONSERVATIVE_LEVERAGE
        if leverage_held(config)
        else stored_contract_leverage(config)
    )
    return ContractMargin(leverage=leverage, mode=stored_margin_mode(config))


# DOLLAR_PEGGED_CURRENCIES count as 1.00 USD; no market price is read for them.
DOLLAR_PEGGED_CURRENCIES = frozenset(
    {
        "USD",
        "USDC",
        "USDT",
        "DAI",
        "BUSD",
        "PYUSD",
        "FDUSD",
    }
)

#: The exchange balance currencies counted as cash, each one of DOLLAR_PEGGED_CURRENCIES.
CASH_CURRENCIES = ("USD", "USDC")


class BotState(str, Enum):
    IDLE = "idle"
    STARTING = "starting"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"
    COOLDOWN = "cooldown"
    STOPPED = "stopped"


class BotMode(str, Enum):
    SCRUMMING = "scrumming"
    EXTRACTOR = "extractor"


#: The bot states the all-bots form of each command takes on Live; a command absent here takes every bot.
LIVE_FLEET_STATES = {
    "start": (BotState.IDLE, BotState.STOPPED),
    "pause": (BotState.RUNNING,),
}

#: The bot states the all-bots form of each command takes on Paper; a command absent here takes every bot.
PAPER_FLEET_STATES = {"pause": (BotState.RUNNING,)}


def fleet_takes(fleet_states: dict, command: str, state: Any) -> bool:
    """Whether the all-bots form of ``command`` takes a bot in ``state``, as ``fleet_states`` lists it."""
    wanted = fleet_states.get(command)
    return wanted is None or state in wanted


#: Default for ``BotConfig.stack_mode`` and the wizard's checkbox.
STACK_MODE_DEFAULT: bool = True

#: Default ``BotConfig.cartridge_boost_pct``: % the bar for waiting rises with the Target Delta at Max Cartridge Size.
CARTRIDGE_BOOST_PCT_DEFAULT: float = 0.0

#: Default ``BotConfig.proximity_boost_pct``: % the bar for waiting rises with price at the band edge.
PROXIMITY_BOOST_PCT_DEFAULT: float = 0.0

#: Default ``BotConfig.landing_strip_boost_pct``: % the bar for waiting rises per tapering Landing Strip candle.
LANDING_STRIP_BOOST_PCT_DEFAULT: float = 0.13

#: Indicators the TA panel votes with; ``three_indicator_floor`` never answers under two of them, 2 / 12.
PANEL_INDICATOR_COUNT: int = 12

#: The largest boost percent: past it the bar, line times one plus share, tops confidence 1.0 at that lowest line.
BOOST_PCT_MAX: float = 100.0 * (PANEL_INDICATOR_COUNT / 2 - 1)

#: ``BotConfig.expiry_close_action``: stop buying and let the sell ladder run.
EXPIRY_CLOSE_FINISH_LADDER: str = "finish_ladder"
#: ``BotConfig.expiry_close_action``: one order for the whole remaining position.
EXPIRY_CLOSE_SELL_ALL: str = "sell_all"
#: The two close meanings, in the order the control offers them.
EXPIRY_CLOSE_ACTIONS: tuple = (EXPIRY_CLOSE_FINISH_LADDER, EXPIRY_CLOSE_SELL_ALL)

#: ``BotConfig.expiry_lead_mode``: a share of the contract's life at bot start.
EXPIRY_LEAD_FRACTION: str = "fraction"
#: ``BotConfig.expiry_lead_mode``: a figure in days read from the contract's end.
EXPIRY_LEAD_ABSOLUTE: str = "absolute"
#: The two lead modes, in the order the control offers them.
EXPIRY_LEAD_MODES: tuple = (EXPIRY_LEAD_FRACTION, EXPIRY_LEAD_ABSOLUTE)

#: Default ``expiry_lead_fraction``. The recorded Coinbase ladder steps 11 days
#: between expiry dates over a median contract life of 51.17 days, which is
#: 0.2150, taken to the nearest 0.05 step the control offers.
EXPIRY_LEAD_FRACTION_DEFAULT: float = 0.20

#: Default ``expiry_lead_days``, read in absolute mode. The recorded ladder's
#: median step between consecutive expiry dates.
EXPIRY_LEAD_DAYS_DEFAULT: float = 11.0

#: Default ``expiry_horizon_days``. The recorded dated ladder's longest contract
#: runs 264.21 days and the next expiry date is 1,534.42 days out, so one
#: calendar year holds the whole ladder and nothing beyond it.
EXPIRY_HORIZON_DAYS_DEFAULT: float = 365.0

#: ``expiry_close_decision``'s answer when the market publishes no expiry.
EXPIRY_NOT_EXPIRING: str = "the venue publishes no expiry for this market"
#: ``expiry_close_decision``'s answer when the epoch cannot be read as days.
EXPIRY_UNREADABLE: str = "the expiry epoch cannot be read as a number of days"
#: ``expiry_close_decision``'s answer beyond ``expiry_horizon_days``.
EXPIRY_BEYOND_HORIZON: str = "the expiry is beyond the horizon"
#: ``expiry_close_decision``'s answer when ``expiry_horizon_days`` is zero.
EXPIRY_HORIZON_OFF: str = "the horizon is off"
#: ``expiry_close_decision``'s answer when the resolved lead is zero or less.
EXPIRY_LEAD_OFF: str = "the lead time is off"
#: ``expiry_close_decision``'s answer before the lead time is reached.
EXPIRY_OUTSIDE_LEAD: str = "the expiry is outside the lead time"
#: ``expiry_close_decision``'s answer when the close acts.
EXPIRY_INSIDE_LEAD: str = "the expiry is inside the lead time"

#: Default ``asset_class``, what ``BotContainer._asset_class`` answers for a
#: market the recording holds no class for.
ASSET_CLASS_DEFAULT: str = "crypto"

#: ``whole_unit_opening_units`` reading OFF, where the engine's own
#: ``sizing.WHOLE_UNIT_POSITION_MINIMUM`` decides the opening size.
WHOLE_UNIT_OPENING_ENGINE: int = 0

#: ``BotConfig.max_cartridge_smart`` opening figure: a new bot starts with
#: Smart Cartridge on, its "Calibrate to BB range" box ticked.
MAX_CARTRIDGE_SMART_DEFAULT: bool = True

#: ``restored_config``'s ``max_cartridge_smart`` for a saved bot naming none,
#: the figure that bot was saved under.
MAX_CARTRIDGE_SMART_UNSAVED: bool = False

#: ``BotConfig.max_cartridge_smart_ceiling_pct`` opening figure, read by
#: ``smart_cartridge_ceiling_pct``.
MAX_CARTRIDGE_SMART_CEILING_PCT_DEFAULT: float = 30.0

#: ``smart_cartridge_ceiling_pct`` reading OFF, where no ceiling holds the band
#: range down.
SMART_CARTRIDGE_CEILING_OFF: float = 0.0

#: What the Console line prints in place of a figure for
#: ``SMART_CARTRIDGE_CEILING_OFF``.
SMART_CARTRIDGE_CEILING_OFF_TEXT: str = "off"

#: ``BotConfig.detonation_confidence_min`` opening figure, the BULLISH
#: confidence a detonation must reach.
DETONATION_CONFIDENCE_MIN_DEFAULT: float = 0.75

#: The span every Min Confidence box offers, the span ``VotingEngine`` gives a
#: consensus confidence.
DETONATION_BAR_MIN: float = 0.0
DETONATION_BAR_MAX: float = 1.0

#: ``BotConfig.position_ceiling_multiple`` opening figure, in anchor multiples,
#: read by ``ceiling_multiple``.
POSITION_CEILING_MULTIPLE_DEFAULT: float = 5.0

#: The span every Ceiling Multiple box offers and ``position_ceiling`` clamps
#: ``BotConfig.position_ceiling_multiple`` to, in anchor multiples.
CEILING_MULTIPLE_MIN: float = 1.0
CEILING_MULTIPLE_MAX: float = 10.0

#: ``hunger_pace_candles`` holding no typed pace; ``hunger_gain_per_candle`` then
#: reads 0.0.
HUNGER_PACE_NONE: int = 0

#: The largest whole number a spin box holds.
SPIN_BOX_MAX: int = 2**31 - 1

#: The span every Hunger Pace box offers and ``hunger_pace`` admits, up to ``SPIN_BOX_MAX``.
HUNGER_PACE_MIN_CANDLES: int = 1
HUNGER_PACE_MAX_CANDLES: int = SPIN_BOX_MAX

#: ``hunger_skew_max`` for a record that stores none.
HUNGER_SKEW_MAX_DEFAULT: float = 0.20

#: The longest TA Timeframe whose bot holds ``CONSERVATIVE_LEVERAGE`` until ``leverage_override`` is ticked.
LEVERAGE_HOLD_TIMEFRAME: str = "5m"


@dataclass
class BotConfig:
    """Immutable configuration snapshot for a bot instance."""

    exchange_id: str
    base_currency: str  # e.g. "USDT"
    target_asset: str  # e.g. "BTC"
    symbol: str = ""  # Derived: "BTC/USDT"
    mode: BotMode = BotMode.SCRUMMING
    # The sector this bot's market belongs to; the wizard's asset page sets it.
    asset_class: str = ASSET_CLASS_DEFAULT

    profit_folding_active: bool = True

    target_balance: float = 200.0  # Balance the bot trades relative to
    scrumming_interval_pct: float = 1.0  # % market move between actions

    # Read via despawn_threshold_days() below, never raw; 0 = off.
    tranche_despawn_days: int = 0  # 0 = off; else remove at >= N days

    # Caps per-cycle target_balance growth as a % of the cycle's anchor; 1-100.
    max_target_growth_pct: float = 1.0

    bb_tolerance_pct: float = 1.0  # 0.25% to 5% of price from either band edge
    proximity_boost_pct: float = PROXIMITY_BOOST_PCT_DEFAULT
    # Small-body HA candles the band check needs, and the shortest tapering run
    # the Landing Strip boost counts.
    bb_landing_strip_candles: int = 3
    landing_strip_boost_pct: float = LANDING_STRIP_BOOST_PCT_DEFAULT
    ta_timeframe: str = "1h"  # Timeframe for TA indicator calculations
    # The length exchange_id does not serve, which _snap_ta_timeframe replaced.
    ta_timeframe_unserved: str = ""
    # Weights this bot votes at; empty votes at the stored ta_indicator_weights.
    own_ta_weights: dict = field(default_factory=dict)

    # The TA-IVP refreshes once per candle of it outside the zone;
    # bot_read_timeframe gives the one size it takes.
    scrum_read_timeframe: str = ""
    # The saved length exchange_id does not serve, which _resolve_read_timeframe replaced.
    scrum_read_timeframe_unserved: str = ""
    # % of BB band width price must travel since the last fold; 0 is off.
    band_travel_pct: int = 70
    # A separate USD reserve for buying sharp drawdowns.
    hedge_rebalance_active: bool = True
    # Hedge reserve in USD; not taken from target_balance.
    hedge_balance: float = 200.0

    # Trip % is (high - low) / open x 100; the soft trip re-opens after the cooldown.
    circuit_breaker_soft_pct: float = 25.0
    circuit_breaker_hard_pct: float = 35.0
    circuit_breaker_cooldown_candles: int = 3

    # 0 disables; past target_balance x pct/100 the bot reads faster and the
    # vote boost's cartridge term starts.
    max_cartridge_size_pct: float = 10.0
    cartridge_boost_pct: float = CARTRIDGE_BOOST_PCT_DEFAULT

    # Derives the threshold from the BB range, clamped by
    # max_cartridge_smart_ceiling_pct.
    max_cartridge_smart: bool = MAX_CARTRIDGE_SMART_DEFAULT
    max_cartridge_smart_ceiling_pct: float = MAX_CARTRIDGE_SMART_CEILING_PCT_DEFAULT

    # SCRUM-side (sell at top):
    scrum_require_ta_bullish: bool = True  # Requires is_bullish for auto-scrum
    scrum_hold_in_uptrend: bool = (
        True  # trend_hold blocks scrum during sustained uptrend
    )
    scrum_defer_to_htf: bool = True  # Refuses scrum when higher-TF phantom is BULLISH
    # FOLD-side (buy at bottom); scrum_hold_in_uptrend has no fold twin.
    fold_require_ta_bearish: bool = True  # Requires is_bearish for auto-fold
    fold_defer_to_htf: bool = True  # Refuses fold when higher-TF phantom is BEARISH

    # Read through hunger_switched_on(); False keeps every floor unskewed by hunger.
    hunger_enabled: bool = False
    # Idle candles to full hunger, read through hunger_pace().
    hunger_pace_candles: int = HUNGER_PACE_NONE
    # ScrummingBot marks a sale's fold tranche in a bearish regime, read through
    # shadow_switched_on().
    shadow_enabled: bool = False
    # The most hunger_gain_per_candle may add to the floor skew.
    hunger_skew_max: float = HUNGER_SKEW_MAX_DEFAULT

    visibility: str = "orderbook"  # "orderbook" or "internal"

    # Opens Stack Tranches above each filled buy; no Stack Tranche sends an order.
    stack_mode: bool = STACK_MODE_DEFAULT
    # Percent spacing between tranches, scaled by stack_spacing_mode.
    split_distance: float = 1.0
    # Target level count; actual count may drop for exchange min-order-size or
    # 0.1% merge.
    stack_tranche_count_target: int = 3
    # Cumulative distance from anchor in units of split_distance: linear 1,2,3,4;
    # quadratic 1,4,9,16; exponential 1,2,4,8.
    stack_spacing_mode: str = "linear"
    # How spread_extractor_credit spreads an Extractor profit across pending Stack Tranches.
    extractor_credit_spread: str = DEFAULT_SPREAD_MODE
    extractor_credit_log_toward: str = DEFAULT_LOG_DIRECTION

    # max_entry_price refuses auto-buy above it and min_entry_price below it;
    # Manual Fire bypasses both.
    max_entry_price: Optional[float] = None
    min_entry_price: Optional[float] = None

    # Effective hysteresis deviation is scrumming_interval_pct + trading_fee_pct;
    # 0.6 is the Coinbase max tier.
    trading_fee_pct: float = 0.6

    # Caps accumulation at position_ceiling_multiple x the anchor target_balance;
    # fold_size_taper shrinks the fold's USD size 100%->10% over ratio 0.5->1.0.
    position_ceiling_enabled: bool = False
    # Range [1.0, 10.0].
    position_ceiling_multiple: float = POSITION_CEILING_MULTIPLE_DEFAULT
    # A BULLISH reversal on detonation_timeframe at or above detonation_confidence_min,
    # where three_agree holds, market-sells above the anchor once per reversal.
    # position_ceiling_enabled gates none of the three: detonation fires on the
    # anchor, not on the ceiling.
    detonation_enabled: bool = False
    detonation_timeframe: str = "1d"  # "1d", "1w"
    # Every Min Confidence box offers DETONATION_BAR_MIN to DETONATION_BAR_MAX.
    detonation_confidence_min: float = DETONATION_CONFIDENCE_MIN_DEFAULT

    # Read through expiry_close_decision() below, never raw. The close acts only
    # inside the resolved lead time and inside expiry_horizon_days.
    expiry_close_action: str = EXPIRY_CLOSE_FINISH_LADDER
    expiry_lead_mode: str = EXPIRY_LEAD_FRACTION
    # Share of the contract's remaining life at bot start; 0 is off.
    expiry_lead_fraction: float = EXPIRY_LEAD_FRACTION_DEFAULT
    # Days before expiry, read in absolute mode; 0 is off.
    expiry_lead_days: float = EXPIRY_LEAD_DAYS_DEFAULT
    # A contract expiring beyond this reads as non-expiring and gains no action.
    expiry_horizon_days: float = EXPIRY_HORIZON_DAYS_DEFAULT

    # Read through whole_unit_opening_units() below, never raw. Whole units a
    # position on a market that places no fraction opens at; 0 is the engine's.
    whole_unit_opening_units: int = WHOLE_UNIT_OPENING_ENGINE

    # Read through contract_margin() above, never raw; every contract order carries both.
    contract_leverage: int = CONSERVATIVE_LEVERAGE
    contract_margin_mode: str = MARGIN_ISOLATED
    # Lifts the LEVERAGE_HOLD_TIMEFRAME hold, so a short-timeframe bot takes contract_leverage.
    leverage_override: bool = False

    # BotMode.EXTRACTOR anchors to a base-asset pool and sends chunks into ALT
    # pairs; it spawns no child bots.

    extractor_chunk_size_usd: float = 100.0
    # USD-equivalent base currency owned; converted to base units at creation, then
    # tracked in base units.
    extractor_artillery_size_usd: float = 5.0
    # Top-N */<base> pairs by 24h volume kept on the watch list.
    extractor_scan_top_n: int = 8
    # Re-ranks the top-N every N ticks.
    extractor_scan_refresh_candles: int = 60
    # % of the alt position sold on a bullish trigger; 100 is a full exit.
    extractor_exit_pct: float = 100.0

    def __post_init__(self) -> None:
        if not self.symbol:
            if self.mode == BotMode.EXTRACTOR:
                # Pool sigil; not a tradeable exchange symbol on its own.
                self.symbol = f"*/{self.base_currency}"
            else:
                self.symbol = f"{self.target_asset}/{self.base_currency}"
        self._snap_ta_timeframe()
        self._resolve_read_timeframe()

    def _resolve_read_timeframe(self) -> None:
        """Set ``scrum_read_timeframe`` to ``bot_read_timeframe``, recording a saved length the venue does not serve in ``scrum_read_timeframe_unserved``."""
        from ...exchange.timeframes import is_supported

        saved = self.scrum_read_timeframe
        self.scrum_read_timeframe = bot_read_timeframe(self)
        if saved and saved != self.scrum_read_timeframe:
            if not is_supported(self.exchange_id, saved):
                self.scrum_read_timeframe_unserved = saved

    def _snap_ta_timeframe(self) -> None:
        """Replace a ``ta_timeframe`` the venue does not serve with the longest
        length it does serve below it, recording the replaced length in
        ``ta_timeframe_unserved``.

        Leaves both fields alone where ``snapped_timeframe`` answers empty,
        which covers a served length, an unlisted venue, and a length with
        nothing shorter on the venue's list.
        """
        from ...exchange.timeframes import snapped_timeframe

        shorter = snapped_timeframe(self.exchange_id, self.ta_timeframe)
        if not shorter:
            return
        unserved = self.ta_timeframe
        self.ta_timeframe = shorter
        self.ta_timeframe_unserved = unserved
        logger.warning(
            "%s does not serve the %s candle; ta_timeframe forced to %s on %s",
            self.exchange_id,
            unserved,
            shorter,
            self.symbol,
        )

    def validate_mode_shape(self) -> list:
        """Return mode-shape violations as human-readable strings.

        Empty list means the config matches its mode. Extractor requires
        target_asset == "*" and extractor_chunk_size_usd > 0. Scrumming
        requires target_asset != "*", and both target_asset and
        base_currency non-empty.
        """
        violations: list = []
        if self.mode == BotMode.EXTRACTOR:
            if self.target_asset != "*":
                violations.append(
                    f"Extractor config has target_asset="
                    f"{self.target_asset!r}; expected '*' (pool "
                    f"sigil). This is likely a stale "
                    f"wizard write or a mode-tag drift bug — the "
                    f"value will leak into the startup notification "
                    f"as an unrelated wallet balance."
                )
            if self.extractor_chunk_size_usd <= 0:
                violations.append(
                    f"Extractor config has "
                    f"extractor_chunk_size_usd="
                    f"{self.extractor_chunk_size_usd}; must be "
                    f"positive (bot needs a pool to deploy)."
                )
        elif self.mode == BotMode.SCRUMMING:
            if self.target_asset == "*":
                violations.append(
                    "Scrumming config has target_asset='*' (the "
                    "Extractor pool sigil); Scrumming is "
                    "single-pair and needs a real ticker."
                )
            if not self.target_asset:
                violations.append(
                    "Scrumming config has empty target_asset; "
                    "needs a real ticker (e.g. 'BTC')."
                )
            if not self.base_currency:
                violations.append(
                    "Scrumming config has empty base_currency; "
                    "needs a real quote currency (e.g. 'USDC')."
                )
        return violations


# These sets mark which fields are valid per mode; make_bot_config raises on a
# foreign field.

#: Fields valid for either mode's make_bot_config(...) call, unmodified.
_BOT_CONFIG_SHARED_FIELDS: frozenset = frozenset(
    {
        "exchange_id",
        "base_currency",
        "target_asset",
        "symbol",
        "mode",
        # A bot in either mode trades a market belonging to one sector.
        "asset_class",
        "target_balance",  # mode-overloaded but always required
        "ta_timeframe",
        "ta_timeframe_unserved",
        "trading_fee_pct",
        "visibility",
        "stack_mode",
        "split_distance",
        "stack_tranche_count_target",
        "stack_spacing_mode",
        "max_entry_price",
        "min_entry_price",
        # Every order path reads the expiry close, so both modes carry it.
        "expiry_close_action",
        "expiry_lead_mode",
        "expiry_lead_fraction",
        "expiry_lead_days",
        "expiry_horizon_days",
        # Every order path is sized by the market's unit rule, so both modes
        # carry the opening size a whole-unit market takes.
        "whole_unit_opening_units",
        # Every contract order carries the leverage and margin mode, so both modes carry them.
        "contract_leverage",
        "contract_margin_mode",
        "leverage_override",
    }
)

#: Fields meaningful only for ScrummingBot; make_bot_config(mode=EXTRACTOR, ...)
#: raises ValueError if any of these is passed.
_BOT_CONFIG_SCRUMMING_ONLY_FIELDS: frozenset = frozenset(
    {
        "profit_folding_active",
        # ScrummingBot alone votes at own_ta_weights.
        "own_ta_weights",
        # Scrumming-specific accumulation
        "scrumming_interval_pct",
        "max_target_growth_pct",
        # tranche_despawn_days sweeps the fold and stack ledgers, both
        # ScrummingBot-only.
        "tranche_despawn_days",
        "bb_tolerance_pct",
        "proximity_boost_pct",
        "bb_landing_strip_candles",
        "landing_strip_boost_pct",
        "scrum_read_timeframe",
        "scrum_read_timeframe_unserved",
        "band_travel_pct",
        "hedge_rebalance_active",
        "hedge_balance",
        "circuit_breaker_soft_pct",
        "circuit_breaker_hard_pct",
        "circuit_breaker_cooldown_candles",
        "max_cartridge_size_pct",
        "cartridge_boost_pct",
        "max_cartridge_smart",
        "max_cartridge_smart_ceiling_pct",
        # strategy toggle fields
        "scrum_require_ta_bullish",
        "scrum_hold_in_uptrend",
        "scrum_defer_to_htf",
        "fold_require_ta_bearish",
        "fold_defer_to_htf",
        # ScrummingBot.tick alone counts idle candles into its floor skew.
        "hunger_enabled",
        "hunger_pace_candles",
        "hunger_skew_max",
        # ScrummingBot alone opens Shadow Tranches.
        "shadow_enabled",
        # ScrummingBot alone holds the Stack Tranches an Extractor profit credits.
        "extractor_credit_spread",
        "extractor_credit_log_toward",
        # risk-control fields
        "position_ceiling_enabled",
        "position_ceiling_multiple",
        "detonation_enabled",
        "detonation_timeframe",
        "detonation_confidence_min",
    }
)

#: Fields meaningful only for ExtractorBot; make_bot_config(mode=SCRUMMING, ...)
#: raises ValueError if any of these is passed.
_BOT_CONFIG_EXTRACTOR_ONLY_FIELDS: frozenset = frozenset(
    {
        "extractor_chunk_size_usd",
        "extractor_artillery_size_usd",
        "extractor_scan_top_n",
        "extractor_scan_refresh_candles",
        "extractor_exit_pct",
    }
)


#: A retirement record, not a setting set. Each name is a setting removed from
#: the product, kept so a config stored before its removal still builds;
#: `_sanitize_deprecated_kwargs` drops each before `BotConfig.__init__`.
#: A name joins it only when its setting leaves the product. Only
#: `bulk_trading` is read, by `bot_config_kwargs`.
_DEPRECATED_KWARGS: frozenset = frozenset(
    {
        "bulk_trading",  # renamed to stack_mode
        "bulk_partial_on_return",
        "market_check_interval",
        "position_count",
        "position_distance_pct",
        "fold_mode",
        "fold_target",
        "fold_target_count",
        "profit_fold_pct",
        "distribute_target",
        "distribute_target_count",
        "personal_hold_qty",
        "wire_inflow_stack_pct",
        "scrum_fold_pct",
        "scrum_detect_pct",
        "scrum_fire_pct",
        "bb_midline_gate",
        "scrum_read_rate_min",
        "bb_bullseye_check",
        "aggressive_trading",
    }
)


#: Bound for `as_finite_float`'s int branch; 2**1023 is under the float max.
_FLOAT_SAFE_INT: int = 2**1023

#: Saturation cap for `despawn_threshold_days`, 10,000 years in whole days.
DESPAWN_MAX_DAYS: int = 3_650_000


def as_finite_float(value) -> Optional[float]:
    """Return `value` as a float when its exact type is int or float and it is
    finite.

    A bool is refused, and so is an int outside +/-`_FLOAT_SAFE_INT`.

    Args:
      value: anything, including a value read from a JSON-decoded state file.

    Returns:
      The finite float, or None when `value` is not a usable number.
    """
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is int and -_FLOAT_SAFE_INT <= value <= _FLOAT_SAFE_INT:
        return float(value)
    return None


SURPLUS_PAST_CAP_KEY = "surplus_past_cap_usd"
"""The ``scrumming_state`` key ``export_scrumming_state`` saves ``_surplus_past_cap_usd`` under."""

PRIOR_SURPLUS_PAST_CAP_KEY = "standing_surplus_usd"
"""The key saves made before ``SURPLUS_PAST_CAP_KEY`` hold the figure under; read, never written."""


def saved_surplus_past_cap(saved: Any) -> float:
    """``SURPLUS_PAST_CAP_KEY`` of ``saved``, else ``PRIOR_SURPLUS_PAST_CAP_KEY``, through ``as_finite_float``, never below 0.0."""
    if not isinstance(saved, dict):
        return 0.0
    held = saved.get(SURPLUS_PAST_CAP_KEY, saved.get(PRIOR_SURPLUS_PAST_CAP_KEY))
    return max(0.0, as_finite_float(held) or 0.0)


def as_box_figure(value, low, high) -> Optional[float]:
    """Return `value` as the figure a bounded control may hold, or None.

    `as_finite_float` is the admission, so a stored flag, a text number, a
    not-a-number, an endless number and an integer too large for a float each
    answer None. A finite figure outside `low`..`high` answers None as well: a
    bounded control holds such a figure to its own bound and then prints that
    bound as though the operator had set it. The Live Bot Settings dollar
    boxes, the Settings window's numeric controls and the creation wizard's
    Target Balance box all read this one rule, so a figure one screen draws as
    a dash is never a figure another screen draws as money.

    Args:
      value: anything, including a value read from a JSON-decoded state file.
      low: the lowest figure the control holds.
      high: the highest figure the control holds.

    Returns:
      The figure the control may hold, or None when it may hold none.
    """
    read = as_finite_float(value)
    if read is None:
        return None
    bottom = as_finite_float(low)
    top = as_finite_float(high)
    if bottom is None or top is None:
        return None
    if not bottom <= read <= top:
        return None
    return read


def as_whole_count(value) -> Optional[int]:
    """Return `value` as an int when its exact type is int and `as_finite_float`
    admits it.

    A bool, a float, a text number and a not-a-number each answer None. The
    header strip's count cells and `FleetAggregationMixin.get_aggregate_stats`
    read this one rule, so a count the screen draws as a dash is never summed
    into a fleet total.

    Args:
      value: anything, including a value read from a JSON-decoded state file.

    Returns:
      The whole count, or None when `value` is not a usable count.
    """
    if type(value) is int and as_finite_float(value) is not None:
        return value
    return None


#: The Target Balance a pushed market takes when its candidate names no dollar
#: figure, read off `BotConfig`'s own `target_balance` field default.
PUSHED_TARGET_DEFAULT: float = float(
    next(one.default for one in fields(BotConfig) if one.name == "target_balance")
)

#: The per-cycle Target Balance growth cap every box opens at and
#: `target_growth_pct` answers for an object carrying no such field.
TARGET_GROWTH_PCT_DEFAULT: float = float(
    next(
        one.default for one in fields(BotConfig) if one.name == "max_target_growth_pct"
    )
)


def pushed_target_usd(value) -> Optional[float]:
    """Return the Target Balance one pushed market takes, or None when no bot
    can trade against it.

    `PUSHED_TARGET_DEFAULT` stands in for a `value` naming no figure and for
    one naming zero, while a stored flag, a not-a-number, an endless number, a
    negative number and a value `float` cannot read each answer None; text is
    read, which `as_finite_float` refuses, and Push to Paper and Push to Sim
    both read this one rule.
    """
    if isinstance(value, bool):
        return None
    if value is None:
        return PUSHED_TARGET_DEFAULT
    if not isinstance(value, (int, float, str)):
        return None
    try:
        wanted = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(wanted) or wanted < 0.0:
        return None
    return PUSHED_TARGET_DEFAULT if wanted == 0.0 else wanted


#: The aggregate key naming every fleet total one bot's unreadable figure left
#: out. `get_aggregate_stats` writes it and the header strip draws a dash for
#: each total it names.
UNREADABLE_TOTALS_KEY: str = "unreadable_totals"


def smart_cartridge_ceiling_pct(config) -> float:
    """`config.max_cartridge_smart_ceiling_pct` as a float, where
    `SMART_CARTRIDGE_CEILING_OFF` holds no band range down.

    `_tick_smart_cartridge_pct` calls it, and an absent field reads
    `MAX_CARTRIDGE_SMART_CEILING_PCT_DEFAULT`.
    """
    return float(
        getattr(
            config,
            "max_cartridge_smart_ceiling_pct",
            MAX_CARTRIDGE_SMART_CEILING_PCT_DEFAULT,
        )
    )


def smart_cartridge_on(config) -> bool:
    """`config.max_cartridge_smart` as a bool, an absent field reading
    `MAX_CARTRIDGE_SMART_DEFAULT`; `_tick_smart_cartridge_pct` calls it."""
    return bool(getattr(config, "max_cartridge_smart", MAX_CARTRIDGE_SMART_DEFAULT))


def hunger_switched_on(config) -> bool:
    """True only while ``config.hunger_enabled`` is the boolean True, the Hunger
    tick box's ticked state."""
    return getattr(config, "hunger_enabled", False) is True


def shadow_switched_on(config) -> bool:
    """True only while ``config.shadow_enabled`` is the boolean True, the Accumulation
    Shadow tick box's ticked state."""
    return getattr(config, "shadow_enabled", False) is True


def hunger_pace(config) -> int:
    """Return ``config.hunger_pace_candles`` when ``as_whole_count`` admits it
    inside the Hunger Pace span, else ``HUNGER_PACE_NONE``."""
    pace = as_whole_count(getattr(config, "hunger_pace_candles", HUNGER_PACE_NONE))
    if pace is None or not HUNGER_PACE_MIN_CANDLES <= pace <= HUNGER_PACE_MAX_CANDLES:
        return HUNGER_PACE_NONE
    return pace


def hunger_gain_per_candle(config) -> float:
    """Return one float step above ``hunger_skew_max`` over ``hunger_pace``, so
    that many candles reach it; 0.0 while off."""
    pace = hunger_pace(config)
    ceiling = as_finite_float(
        getattr(config, "hunger_skew_max", HUNGER_SKEW_MAX_DEFAULT)
    )
    if not hunger_switched_on(config) or pace == HUNGER_PACE_NONE:
        return 0.0
    if ceiling is None or ceiling <= 0.0:
        return 0.0
    return math.nextafter(ceiling / pace, math.inf)


def target_growth_pct(config):
    """`config.max_target_growth_pct` as the record holds it, uncoerced.

    `TARGET_GROWTH_PCT_DEFAULT` answers an object carrying no such field, which
    `BotConfig`, `PaperFleetBot` and `SimFleetBot` all declare, so each caller
    keeps its own `float` and `or` coercion.
    """
    return getattr(config, "max_target_growth_pct", TARGET_GROWTH_PCT_DEFAULT)


def bot_read_timeframe(config) -> str:
    """``read_timeframe`` of ``config.exchange_id``, ``config.ta_timeframe`` and ``config.scrum_read_timeframe``; Live, Paper and Simulator bots read it."""
    from ...exchange.timeframes import read_timeframe

    return read_timeframe(
        str(getattr(config, "exchange_id", "") or ""),
        str(getattr(config, "ta_timeframe", "") or ""),
        str(getattr(config, "scrum_read_timeframe", "") or ""),
    )


def ceiling_multiple(config) -> float:
    """`config.position_ceiling_multiple` as a float, in anchor multiples.

    `import_scrumming_state`, `_tick_initial_entry` and both `ScrummingBot`
    ceiling checks call it, and an absent field reads
    `POSITION_CEILING_MULTIPLE_DEFAULT`.
    """
    return float(
        getattr(config, "position_ceiling_multiple", POSITION_CEILING_MULTIPLE_DEFAULT)
    )


def whole_despawn_days(value) -> int:
    """`value` as whole despawn days under `as_finite_float`, saturated at `DESPAWN_MAX_DAYS`.

    `despawn_threshold_days`, `despawn_preview` and both screen readings call it.
    """
    days = as_finite_float(value)
    if days is None:
        return 0
    return min(DESPAWN_MAX_DAYS, max(0, int(days)))


def despawn_threshold_days(config) -> int:
    """Return the tranche despawn threshold in whole days; 0 means OFF.

    Reads `config.tranche_despawn_days` through `as_finite_float`, truncates
    toward zero and saturates at `DESPAWN_MAX_DAYS`. A non-numeric,
    non-finite or negative setting reads as OFF.

    Args:
      config: any object; the field is read with `getattr`.

    Returns:
      Whole days in [0, DESPAWN_MAX_DAYS]. 0 means the timer is off.
    """
    return whole_despawn_days(getattr(config, "tranche_despawn_days", 0))


#: Candidate windows the Fold Tranches panel offers when the timer is OFF.
DESPAWN_PREVIEW_WINDOWS: tuple[int, ...] = (7, 14, 30, 60)

#: The seconds of a tranche's age a hard hold covered, which its despawn age leaves out.
TRANCHE_HELD_SECONDS_KEY = "held_seconds"

#: What every line and box that refuses a press during a hold says last.
PRESS_AGAIN = "Nothing is kept, so press it again after Reset All Breakers"

#: What ``BotContainer.order_refusal`` answers for a hard trip that came and went.
HOLD_PASSED = "a hard breaker trip landed while this order waited"

#: What ``ScrummingBot.tick_stop_reason`` answers once ``pause`` or ``stop`` has run.
TICK_STOPPED = "the bot is paused or stopped, so this tick sends nothing"

#: What ``BotManager.force_fire`` answers for a bot no tick will run.
FIRE_NEEDS_A_TICK = (
    "no tick would fire it, so nothing is kept. Press it again after Start"
)

#: What a line says of a send that came back None with no ``OrderWatch.refusal``.
NO_ORDER_BACK = "exchange returned no order"

#: The ``get_status`` key holding why a Fire press would send nothing.
MANUAL_PRESS_REFUSAL_FIELD = "manual_press_refusal"


def despawn_age_seconds(tranche: object, field: str, now: float) -> Optional[float]:
    """Return one tranche's age in seconds, or None when it has no usable timestamp.

    `as_finite_float` refuses a stored bool and a non-positive stamp reads as
    unset. The age leaves out `TRANCHE_HELD_SECONDS_KEY`.

    Args:
      tranche: one fold or stack tranche record.
      field: `created_ts` on the fold side, `opened_ts` on the stack side.
      now: the wall-clock second to measure against.

    Returns:
      Age in seconds, negative for a future-dated stamp, or None.
    """
    if not isinstance(tranche, dict):
        return None
    _ts = as_finite_float(tranche.get(field))
    if _ts is None or _ts <= 0:
        return None
    return now - _ts - (as_finite_float(tranche.get(TRANCHE_HELD_SECONDS_KEY)) or 0.0)


def _despawn_preview_fold(fold: list, cutoff: float, now: float, report: dict) -> None:
    """Count the fold ledger into `report` by age against `cutoff`; removes nothing.

    An ageless record counts as `ageless_kept`, never as removable.
    """
    for _t in fold:
        if is_shadow(_t):
            continue
        _age = despawn_age_seconds(_t, "created_ts", now)
        if _age is None:
            report["ageless_kept"] += 1
            continue
        if _age < cutoff:
            continue
        report["fold_removed"] += 1
        _usd = as_finite_float(_t.get("usd", 0))
        if _usd is not None:
            report["usd_removed"] += _usd
        _units = as_finite_float(_t.get("units", 0))
        if _units is not None:
            report["units_removed"] += _units


def _despawn_preview_stack(
    stack: list, cutoff: float, now: float, report: dict
) -> None:
    """Count the stack ledger into `report` by age against `cutoff`; removes nothing.

    A tranche `holds_live_order` reads counts as `stack_kept_live_order`,
    never as removable.
    """
    from ..stack_math import holds_live_order

    for _t in stack:
        _age = despawn_age_seconds(_t, "opened_ts", now)
        if _age is None:
            report["ageless_kept"] += 1
        elif _age < cutoff:
            continue
        elif holds_live_order(_t):
            report["stack_kept_live_order"] += 1
        else:
            report["stack_removed"] += 1


def despawn_preview(
    fold_tranches: Optional[list],
    stack_tranches: Optional[list],
    days: object,
    now: object,
) -> dict:
    """Report what a despawn sweep at `days` would remove; mutates nothing.

    Reads `fold_tranches` and `stack_tranches` without changing either list
    or any bot state. Applies the same predicate as
    `ScrummingBot._despawn_aged_tranches`: age >= days is removable, an
    ageless record is kept, a stack tranche holding a live exchange
    order is kept, and an `is_shadow` record is kept.

    Args:
      fold_tranches: this bot's fold ledger, or None.
      stack_tranches: this bot's stack ledger, or None.
      days: whole days, or a candidate window; anything not a finite number
        reads as OFF.
      now: the wall-clock second to age against; anything not finite
        reports nothing removable.

    Returns:
      A dict of counts: `fold_removed` + `stack_removed` is what a sweep at
      `days` would take; `usd_removed` and `units_removed` are what those
      records held.
    """
    _fold = list(fold_tranches or [])
    _stack = list(stack_tranches or [])
    report = {
        "threshold_days": 0,
        "fold_open": len(_fold),
        "stack_open": len(_stack),
        "fold_removed": 0,
        "stack_removed": 0,
        "stack_kept_live_order": 0,
        "ageless_kept": 0,
        "usd_removed": 0.0,
        "units_removed": 0.0,
    }
    _days = whole_despawn_days(days)
    report["threshold_days"] = _days
    if _days <= 0:
        return report
    _now = as_finite_float(now)
    if _now is None:
        return report
    _cutoff = _days * 86400.0
    _despawn_preview_fold(_fold, _cutoff, _now, report)
    _despawn_preview_stack(_stack, _cutoff, _now, report)
    return report


def expiry_close_action(config) -> str:
    """Return this bot's close meaning: `finish_ladder` or `sell_all`.

    A stored value `EXPIRY_CLOSE_ACTIONS` does not hold reads as
    `EXPIRY_CLOSE_FINISH_LADDER`, which leaves the bot's own sell ladder running.

    Args:
      config: any object; the field is read with `getattr`.

    Returns:
      One name out of `EXPIRY_CLOSE_ACTIONS`.
    """
    held = getattr(config, "expiry_close_action", EXPIRY_CLOSE_FINISH_LADDER)
    return held if held in EXPIRY_CLOSE_ACTIONS else EXPIRY_CLOSE_FINISH_LADDER


def expiry_lead_mode(config) -> str:
    """Return this bot's lead-time mode: `fraction` or `absolute`.

    A stored value `EXPIRY_LEAD_MODES` does not hold reads as
    `EXPIRY_LEAD_FRACTION`.

    Args:
      config: any object; the field is read with `getattr`.

    Returns:
      One name out of `EXPIRY_LEAD_MODES`.
    """
    held = getattr(config, "expiry_lead_mode", EXPIRY_LEAD_FRACTION)
    return held if held in EXPIRY_LEAD_MODES else EXPIRY_LEAD_FRACTION


def expiry_horizon_days(config) -> float:
    """Return this bot's expiry horizon in whole and fractional days; 0 is OFF.

    Reads `config.expiry_horizon_days` through `as_finite_float`. A non-numeric
    or non-finite setting reads as `EXPIRY_HORIZON_DAYS_DEFAULT` and a negative
    one reads as 0.

    Args:
      config: any object; the field is read with `getattr`.

    Returns:
      Days in [0.0, inf). 0.0 means no contract gets an expiry action.
    """
    days = as_finite_float(
        getattr(config, "expiry_horizon_days", EXPIRY_HORIZON_DAYS_DEFAULT)
    )
    if days is None:
        return EXPIRY_HORIZON_DAYS_DEFAULT
    return max(0.0, days)


def expiry_lead_resolved_days(config, life_days) -> Optional[float]:
    """Return the lead time in days this bot acts at, or None when it is off.

    In `fraction` mode the lead is `expiry_lead_fraction` of `life_days`, which
    is the contract's remaining life at the bot's own start, so one setting
    covers contracts whose lives differ by orders of magnitude. In `absolute`
    mode the lead is `expiry_lead_days` and `life_days` is not read.

    Args:
      config: any object; the fields are read with `getattr`.
      life_days: the contract's remaining life in days at the bot's start.

    Returns:
      A positive number of days, or None when the figure is unusable or zero.
    """
    if expiry_lead_mode(config) == EXPIRY_LEAD_ABSOLUTE:
        days = as_finite_float(
            getattr(config, "expiry_lead_days", EXPIRY_LEAD_DAYS_DEFAULT)
        )
        return days if days is not None and days > 0.0 else None
    share = as_finite_float(
        getattr(config, "expiry_lead_fraction", EXPIRY_LEAD_FRACTION_DEFAULT)
    )
    life = as_finite_float(life_days)
    if share is None or share <= 0.0 or life is None or life <= 0.0:
        return None
    return share * life


def whole_unit_opening_units(config) -> int:
    """Return the whole units this bot opens a position at on a market that
    places no fraction of a unit; `WHOLE_UNIT_OPENING_ENGINE` means the
    engine's own minimum decides.

    Reads `config.whole_unit_opening_units` through `as_finite_float` and
    truncates toward zero, so a non-numeric, non-finite or negative setting
    leaves `sizing.WHOLE_UNIT_POSITION_MINIMUM` deciding the opening size.

    Args:
      config: any object; the field is read with `getattr`.

    Returns:
      Whole units in [0, inf). 0 reads the engine's own minimum, and
      `sizing.opening_position_minimum` floors every other figure at it.
    """
    units = as_finite_float(
        getattr(config, "whole_unit_opening_units", WHOLE_UNIT_OPENING_ENGINE)
    )
    if units is None:
        return WHOLE_UNIT_OPENING_ENGINE
    return max(WHOLE_UNIT_OPENING_ENGINE, int(units))


def saved_config(config) -> dict:
    """``asdict`` of ``config``, without ``whole_unit_opening_units`` while ``whole_unit_opening_units`` reads ``WHOLE_UNIT_OPENING_ENGINE``."""
    from dataclasses import asdict

    held = asdict(config)
    if whole_unit_opening_units(config) == WHOLE_UNIT_OPENING_ENGINE:
        held.pop("whole_unit_opening_units", None)
    return held


def whole_position_units(position_value_usd, price) -> Optional[float]:
    """Return the base units a position worth `position_value_usd` holds at `price`.

    None when either figure is not a finite positive number, so an unread
    position and a price of zero both size no order at all.

    Args:
      position_value_usd: the position's value in quote currency.
      price: quote currency per base unit.

    Returns:
      Base units, or None.
    """
    value = as_finite_float(position_value_usd)
    at = as_finite_float(price)
    if value is None or value <= 0.0 or at is None or at <= 0.0:
        return None
    return value / at


def expiry_close_decision(config, rules, moment_s, start_s=0.0) -> dict:
    """Report what this bot's expiry close does for one market at `moment_s`.

    `acts` is True only while the contract's expiry is inside
    `expiry_horizon_days` AND inside the lead time
    `expiry_lead_resolved_days` returns. The horizon is read first, so a
    contract dated beyond it never acts whatever its lead time resolves to.
    Decides nothing about permission: a sale out of an expiring market already
    passes the order path's own pre-flight and a purchase into one already
    refuses.

    Args:
      config: the bot's `BotConfig`.
      rules: the market's `MarketRules`, or None.
      moment_s: the wall-clock second the decision is taken at.
      start_s: the wall-clock second the bot started, which `fraction` mode
        measures the contract's life at; 0 reads `moment_s` instead.

    Returns:
      A dict carrying `acts`, `action`, `mode`, `lead_days`, `days_left`,
      `life_days`, `horizon_days` and `reason`. `reason` names why `acts` is
      False, and `EXPIRY_INSIDE_LEAD` when it is True.
    """
    answer: dict = {
        "acts": False,
        "action": None,
        "mode": None,
        "lead_days": None,
        "days_left": None,
        "life_days": None,
        "horizon_days": None,
        "reason": EXPIRY_NOT_EXPIRING,
    }
    if rules is None or not getattr(rules, "expires", False):
        return answer
    answer["action"] = expiry_close_action(config)
    answer["mode"] = expiry_lead_mode(config)
    answer["horizon_days"] = expiry_horizon_days(config)
    moment = as_finite_float(moment_s)
    if moment is None:
        answer["reason"] = EXPIRY_UNREADABLE
        return answer
    left = as_finite_float(_days_to_expiry(rules, moment))
    if left is None:
        answer["reason"] = EXPIRY_UNREADABLE
        return answer
    answer["days_left"] = left
    horizon = answer["horizon_days"]
    if horizon <= 0.0:
        answer["reason"] = EXPIRY_HORIZON_OFF
        return answer
    if left > horizon:
        answer["reason"] = EXPIRY_BEYOND_HORIZON
        return answer
    start = as_finite_float(start_s)
    if start is None or start <= 0.0:
        start = moment
    answer["life_days"] = as_finite_float(_days_to_expiry(rules, start))
    lead = expiry_lead_resolved_days(config, answer["life_days"])
    if lead is None:
        answer["reason"] = EXPIRY_LEAD_OFF
        return answer
    answer["lead_days"] = lead
    if left > lead:
        answer["reason"] = EXPIRY_OUTSIDE_LEAD
        return answer
    answer["acts"] = True
    answer["reason"] = EXPIRY_INSIDE_LEAD
    return answer


def _days_to_expiry(rules, moment: float):
    """Return `rules.days_to_expiry(moment)`, or None when the call cannot answer."""
    try:
        return rules.days_to_expiry(moment)
    except (AttributeError, TypeError, ValueError):
        return None


def _sanitize_deprecated_kwargs(kwargs: dict) -> dict:
    """Return `kwargs` with deprecated keys dropped and legacy values normalized.

    Drops every key in `_DEPRECATED_KWARGS` and promotes
    `stack_spacing_mode="logarithmic"` to `"quadratic"`. Callers must pass
    the returned dict, not the original, to BotConfig.__init__ or
    make_bot_config.
    """
    out = {k: v for k, v in kwargs.items() if k not in _DEPRECATED_KWARGS}
    if out.get("stack_spacing_mode") == "logarithmic":
        out["stack_spacing_mode"] = "quadratic"
    return out


def make_bot_config(mode, **kwargs) -> BotConfig:
    """Construct and validate a BotConfig for `mode`; the canonical build path.

    Raises before construction if any kwarg is foreign to `mode`
    (Scrumming-only fields under EXTRACTOR, or the reverse). Applies the
    mode-aware `target_asset` default when the caller omits it (Extractor:
    "*"; Scrumming: "BTC"), then re-raises any violation
    `validate_mode_shape()` reports on the constructed instance.

    Args:
        mode: BotMode.EXTRACTOR or BotMode.SCRUMMING.
        **kwargs: BotConfig dataclass field values.

    Raises:
        TypeError: `mode` is not a BotMode.
        ValueError: a mode-foreign kwarg, or a validate_mode_shape
            violation surviving construction.

    Returns:
        A BotConfig instance with mode set and shape validated.
    """
    if not isinstance(mode, BotMode):
        raise TypeError(
            f"make_bot_config(): mode must be BotMode enum, got "
            f"{type(mode).__name__}={mode!r}"
        )

    kwargs = _sanitize_deprecated_kwargs(kwargs)

    foreign: list = []
    if mode == BotMode.EXTRACTOR:
        for key in kwargs:
            if key in _BOT_CONFIG_SCRUMMING_ONLY_FIELDS:
                foreign.append(key)
    elif mode == BotMode.SCRUMMING:
        for key in kwargs:
            if key in _BOT_CONFIG_EXTRACTOR_ONLY_FIELDS:
                foreign.append(key)
    if foreign:
        raise ValueError(
            f"make_bot_config(mode={mode.value}): mode-foreign "
            f"kwargs {sorted(foreign)} cannot be passed to a "
            f"{mode.value} bot config. These are "
            f"{'Scrumming-only' if mode == BotMode.EXTRACTOR else 'Extractor-only'} "
            f"fields — passing them on a {mode.value} config "
            f"would silently store nonsense values that leak into "
            f"downstream display/persistence. See "
            f"_BOT_CONFIG_SCRUMMING_ONLY_FIELDS / "
            f"_BOT_CONFIG_EXTRACTOR_ONLY_FIELDS in bot_container.py."
        )

    if "target_asset" not in kwargs:
        kwargs["target_asset"] = "*" if mode == BotMode.EXTRACTOR else "BTC"

    cfg = BotConfig(mode=mode, **kwargs)
    violations = cfg.validate_mode_shape()
    if violations:
        raise ValueError(
            f"make_bot_config(mode={mode.value}): construction "
            f"produced an invalid config. Violations:\n  " + "\n  ".join(violations)
        )
    return cfg


def bot_config_kwargs(mode, collected: dict, *, exchange_id: str = "") -> dict:
    """Return the `make_bot_config` kwargs for `mode` out of `collected`.

    `exchange_id` names the venue when `collected` carries no `exchange_id`.
    """
    foreign = (
        _BOT_CONFIG_SCRUMMING_ONLY_FIELDS
        if mode == BotMode.EXTRACTOR
        else _BOT_CONFIG_EXTRACTOR_ONLY_FIELDS
    )
    # make_bot_config sets mode itself and raises on a foreign field.
    carried = {f.name for f in fields(BotConfig)} - foreign - {"mode"}
    kwargs = {
        key: value
        for key, value in _sanitize_deprecated_kwargs(collected).items()
        if key in carried
    }
    # BotConfig declares no default for either, and make_bot_config defaults
    # target_asset itself.
    kwargs.setdefault("exchange_id", exchange_id)
    kwargs.setdefault("base_currency", "USDT")
    # An Extractor's parameter page offers no target_balance row; its pool is
    # the figure the bot trades against.
    kwargs.setdefault(
        "target_balance",
        (
            collected.get("extractor_chunk_size_usd", 200.0)
            if mode == BotMode.EXTRACTOR
            else 200.0
        ),
    )
    kwargs.setdefault("stack_mode", collected.get("bulk_trading", STACK_MODE_DEFAULT))
    return kwargs


def stored_list(value: Any) -> list:
    """The entries a stored list field holds, a stored word answering one entry
    and never one entry per letter."""
    if isinstance(value, str):
        return [value] if value else []
    if isinstance(value, (list, tuple)):
        return list(value)
    return []


def _restored_phantom_flag(record: dict, bot_id: str) -> bool:
    """``phantoms_enabled`` off a saved bot `record`, as the enable flag."""
    return bool(record.get("phantoms_enabled", DEFAULT_ENABLE_PHANTOMS))


def _restored_phantom_timeframes(record: dict, bot_id: str) -> Optional[list]:
    """``phantom_timeframes`` off a saved bot `record`, or None for the length
    above the bot's own."""
    names = [str(one) for one in stored_list(record.get("phantom_timeframes"))]
    if not names:
        names = [str(one) for one in stored_list(record.get("phantom_timeframe"))]
    return names or None


def _restored_lock_count(record: dict, bot_id: str) -> Optional[int]:
    """``lock_candle_count`` off a saved bot `record`, or None to keep
    ``TimeframeCoordinator``'s own count."""
    held = record.get("lock_candle_count")
    if held is None:
        return None
    try:
        return int(held)
    except (TypeError, ValueError):
        logger.warning(
            "Bot %s saved lock_candle_count %r is not a number. The "
            "coordinator keeps its own count of %s and the bot is still "
            "loaded.",
            str(bot_id)[:8],
            held,
            DEFAULT_LOCK_CANDLE_COUNT,
        )
        return None


@dataclass(frozen=True)
class PhantomArgument:
    """One phantom value a Scrumming bot takes as a constructor argument, with
    its wizard default and its saved-record reader."""

    keyword: str
    wizard_absent: Any
    read_record: Callable[[dict, str], Any]


#: One declaration of every phantom value that reaches a Scrumming bot outside
#: ``BotConfig``. ``phantom_init_kwargs`` and ``phantom_restore_kwargs`` both
#: read it, so neither the wizard path nor the restore path names a key. A
#: keyword answering None leaves ``ScrummingBot``'s own default in place.
PHANTOM_ARGUMENTS: tuple = (
    PhantomArgument("enable_phantoms", False, _restored_phantom_flag),
    PhantomArgument("phantom_timeframes", (), _restored_phantom_timeframes),
    PhantomArgument("lock_candle_count", None, _restored_lock_count),
)


def phantom_init_kwargs(collected: dict) -> dict:
    """The phantom constructor kwargs for a Scrumming bot out of the wizard's
    `collected` mapping, every keyword read from `PHANTOM_ARGUMENTS`."""
    return {
        one.keyword: collected.get(one.keyword, one.wizard_absent)
        for one in PHANTOM_ARGUMENTS
    }


def phantom_restore_kwargs(record: dict, bot_id: str = "") -> dict:
    """The phantom constructor kwargs for a Scrumming bot out of a saved bot
    `record`, every keyword read from `PHANTOM_ARGUMENTS`."""
    return {one.keyword: one.read_record(record, bot_id) for one in PHANTOM_ARGUMENTS}


@dataclass
class BotStats:
    """Mutable runtime statistics — updated by the bot during operation."""

    total_trades: int = 0
    total_buys: int = 0
    total_sells: int = 0
    trade_volume: float = 0.0  # Cumulative USD volume traded
    realised_pnl: float = 0.0
    unrealised_pnl: float = 0.0
    active_buy_orders: int = 0
    active_sell_orders: int = 0
    current_price: float = 0.0
    position_value: float = 0.0
    accumulated_fold: float = 0.0  # Tracks toward extended position
    # Fold tranches discarded by ScrummingBot.clear_fold_tranches, never folded.
    tranches_discarded_lifetime: int = 0
    # USD of parked wire credit an operator clear discarded, lifetime total.
    wire_credits_discarded_lifetime: float = 0.0
    extended_positions_created: int = 0
    consecutive_errors: int = 0
    last_error: str = ""
    last_trade_time: float = 0.0
    uptime_seconds: float = 0.0
    # Order-verification sample counters (clean / adjusted / canceled / total).
    verify_clean: int = 0
    verify_adjusted: int = 0
    verify_canceled: int = 0
    verify_samples: int = 0
    # Per-bot SCRUM (sell) and FOLD (buy) USD; the header sums these across
    # all running bots.
    total_scrummed_usd: float = 0.0
    total_folded_usd: float = 0.0
    # USD since YTD_TRADE_ANCHOR_UTC, refreshed by sync_ytd_trade_count.
    ytd_scrummed_usd: float = 0.0
    ytd_folded_usd: float = 0.0
    # Never resets, unlike consecutive_errors, which clears on success.
    total_errors: int = 0
    # Exchange-truth values from the connector's get_my_trades; 0 until
    # exchange_data_fresh_ts is set.
    realized_pnl_exchange: float = 0.0  # FIFO-matched realized P/L
    avg_entry_exchange: float = 0.0  # weighted-avg cost basis
    cost_basis_total_exchange: float = 0.0  # qty x avg_entry
    fees_paid_exchange: float = 0.0
    # Distinct venue ORDERS, which is what one trade means on the TRADES card.
    exchange_trade_count: int = 0
    # Distinct venue FILLS behind those orders; one order can fill in pieces.
    exchange_fill_count: int = 0
    exchange_data_fresh_ts: float = 0.0  # unix-seconds of last refresh
    # True when realized_pnl_exchange and fees_paid_exchange were computed
    # over every fill the venue holds, not a walk that stopped short.
    fill_history_complete: bool = False
    # Exchange wallet USD + USDC cash; the aggregator takes the max across bots.
    cash_balance_usd: float = 0.0
    # Unix seconds BotContainer.__init__ built the bot at; 0.0 on a record saved without one.
    created_s: float = 0.0
    # End of the newest market cycle market_cycles.write_missed judged, epoch ms.
    missed_cycles_through_ms: float = 0.0

    # Fold Surplus past the Cap Room; mirrors ScrummingBot._surplus_past_cap_usd.
    surplus_past_cap_usd: float = 0.0
