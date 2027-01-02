"""The Paper Trader's fleet path, forked from the Simulator's ``FleetSource``:
the records the paper fleet file holds under ``PAPER_ROOT``, and the bots
Load Live Fleet copies out of a saved fleet file, read only.

``PaperFleetSource`` answers ``READ_NAMES``, holds one fleet and no run mode,
writes ``paper_path`` alone, and ``__getattr__`` raises ``SendRefused`` for
every other name. ``wire_manager`` builds the ``PaperWireManager`` a run routes
over from the ``WIRES_KEY`` and ``WIRE_LEDGERS_KEY`` rows the paper fleet file
holds at its top level, Paper having no run mode to nest them under, and
``hold_wire_manager`` takes a run's manager back for the next ``save``.
``push_candidate`` spawns one held bot per market a pushed Market Inspector
candidate names and registers the wires between them, Paper having no run mode
for a push to leave in force. ``bots``, ``exchanges``, ``statuses`` and ``aggregate`` read
the held records alone; ``load_live_fleet`` reads a saved fleet file and
replaces the held map with every record whole under its own id with
``LIVE_ORIGIN``, each written ``loaded_idle``, ``clear`` empties the fleet for
Reset and for that load, and ``add_venue`` holds a venue with no bot for the
session. ``PaperBot`` is a read-only record forked from
the live bot's config, its stats and its saved state, ``row_status`` answers
one as the status dict the two bot tables read, ``aggregate_stats`` answers the
header strip's figures over a list of them, and ``strip_aggregate`` lays the
paper ledger's four money figures over it.
"""

from __future__ import annotations

import copy
import json
import logging
import math
import time
import uuid
from dataclasses import asdict, dataclass
from dataclasses import fields as dataclass_fields
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Sequence

from ..core.io_utils import atomic_write_json
from ..core.log_paths import FLEET_FILE_NAME, resolve_fleet_path
from ..trading.container.config import (
    DETONATION_CONFIDENCE_MIN_DEFAULT,
    HUNGER_PACE_NONE,
    HUNGER_SKEW_MAX_DEFAULT,
    LANDING_STRIP_BOOST_PCT_DEFAULT,
    POSITION_CEILING_MULTIPLE_DEFAULT,
    PROXIMITY_BOOST_PCT_DEFAULT,
    PUSHED_TARGET_DEFAULT,
    STACK_MODE_DEFAULT,
    TARGET_GROWTH_PCT_DEFAULT,
    BotConfig,
    BotMode,
    BotState,
    as_finite_float,
    bot_config_kwargs,
    make_bot_config,
    pushed_target_usd,
    stored_list,
)
from ..trading.scrumming.sizing import DRAWDOWN_STATE, priced_usd, quote_rate
from ..trading.scrumming.target_ramp import RAMP_MODES
from ..trading.smart_wire import mature_profit_usd
from ..trading.target_bands import fleet_ammo
from ..trading.tranche_budget import (
    TrancheBudget,
    budget_figures,
    fleet_tranche_budget,
    tranche_budget,
)
from ..trading.wallet_reservations import wallet_currency, wallet_key
from .live_feed_source import SendRefused
from .paper_paths import PAPER_FLEET_NAME, get_paper_root
from .paper_wire import PaperWireManager

logger = logging.getLogger("acervator.paper.fleet")

BOT_STATE_NAME = FLEET_FILE_NAME

#: The ``saved_at_human`` format ``StateManager.save_state`` writes.
SAVED_AT_HUMAN_FORMAT = "%Y-%m-%d %H:%M:%S"

#: The paper fleet file's key holding the wire rows, the name ``bot_state.json``
#: uses. Paper has no run mode, so it sits at the top level beside ``bots``.
WIRES_KEY = "smart_wires"

#: The paper fleet file's key holding the wire ledger rows, the name
#: ``bot_state.json`` uses.
WIRE_LEDGERS_KEY = "smart_wire_ledgers"

#: Every name ``PaperFleetSource`` answers. ``__getattr__`` refuses the rest.
READ_NAMES = (
    "root",
    "path",
    "saved_at",
    "bots",
    "bot_for",
    "record_for",
    "exchanges",
    "symbols",
    "statuses",
    "aggregate",
    "create",
    "paper_bot_for",
    "set_state",
    "set_config_field",
    "write_stats",
    "remove",
    "clear",
    "add_venue",
    "load_live_fleet",
    "paper_dir",
    "paper_path",
    "save",
    "wire_rows",
    "wire_ledger_rows",
    "wire_manager",
    "hold_wire_manager",
    "push_candidate",
)

#: Every field ``BotConfig`` declares, the names a paper record's ``config``
#: may hold.
CONFIG_FIELD_NAMES = frozenset(one.name for one in dataclass_fields(BotConfig))

#: ``ta_timeframe`` a pushed market takes, read off ``BotConfig``'s own field
#: default so the push and the bot wizard cannot name two different timeframes.
PUSHED_TIMEFRAME_DEFAULT = str(
    next(
        one.default for one in dataclass_fields(BotConfig) if one.name == "ta_timeframe"
    )
)

#: The Bot Settings window's three non-``BotConfig`` fields and the record key
#: each one is stored under.
RECORD_FIELDS = {
    "enable_phantoms": "phantoms_enabled",
    "phantom_timeframes": "phantom_timeframes",
    "lock_candle_count": "lock_candle_count",
}

LIVE_ORIGIN = "live"
NEW_ORIGIN = "new"

#: The cause ``load_live_fleet`` names for an entry that is not a bot record.
LOAD_NOT_RECORD_CAUSE = "not a bot record"
#: The cause ``load_live_fleet`` names for a record whose config names no market.
LOAD_NO_MARKET_CAUSE = "names no market"

SCRUMMING_MODE = "scrumming"
EXTRACTOR_MODE = "extractor"

#: The quote a pushed market takes when its symbol names none.
DEFAULT_QUOTE = "USD"

#: The characters of ``uuid4`` a live bot keeps as its ``bot_id``.
BOT_ID_LENGTH = 8

#: The Trading Gate Activity lines a Push to Paper press leaves. Paper declares no run
#: mode, so no line names one: a push spawns the bots and nothing else moves.
PUSH_NO_CANDIDATE_TEXT = "Push to Paper: nothing is on show to push."
PUSH_NO_VENUE_TEXT = (
    "Push to Paper: the candidate names no venue its markets were read from, "
    "so no bot is made and no venue is read."
)
PUSH_SPAWNED_FORMAT = (
    "Pushed {count} paper bot(s) on {venue}, trading the venue's own data: " "{assets}."
)
PUSH_WIRE_UNNAMED_TEXT = "a wire names no market at one of its ends"
PUSH_WIRE_SELF_FORMAT = (
    "{source} to {target}: both ends are the one bot pushed for {source}"
)
PUSH_WIRE_UNHELD_FORMAT = "{source} to {target}: nothing was pushed for {asset}"
PUSH_WIRE_TWICE_FORMAT = (
    "{source} to {target} is named twice, and one pair holds one rate"
)
PUSH_WIRE_RATE_FORMAT = (
    "{source} to {target}: {pct} is not a rate in (0, 100], so no wire "
    "could carry it"
)
PUSH_WIRE_REFUSED_FORMAT = (
    "Push to Paper refused: {count} wire(s) cannot travel - {reasons}. "
    "No paper bot was spawned."
)
PUSH_WIRE_FORMAT = "{source} to {target} at {pct:.2f}%"
PUSH_WIRED_FORMAT = "Wired {count} of them: {wires}."
PUSH_TARGET_FORMAT = "{asset}: {target} is not a Target Balance a bot can trade"
PUSH_TARGET_REFUSED_FORMAT = (
    "Push to Paper refused: {count} market(s) name no usable Target Balance - "
    "{reasons}. No paper bot was spawned."
)

#: The ``state`` an ``ExtractorBot`` writes on a position below its entry value,
#: the one ``DRAWDOWN_STATE`` that ``POSITION_STATE_DRAWDOWN`` also reads.
EXTRACTOR_DRAWDOWN_STATE = DRAWDOWN_STATE

#: The three names ``ExtractorBot.pool_color`` answers.
POOL_GREEN = "green"
POOL_YELLOW = "yellow"
POOL_RED = "red"

#: What a live bot's ``get_status`` answers for ``auto_fire`` before its first
#: tick; a stored record holds no gate state, so every paper row reads this.
PRE_TICK_AUTO_FIRE = {
    "scrum_armed": False,
    "fold_armed": False,
    "scrum_blockers": ["pre-tick"],
    "fold_blockers": ["pre-tick"],
    "evaluated_at_tick": 0,
}

#: ``phantoms_enabled`` for a record without the key, as the restore reads it.
PHANTOMS_ENABLED_DEFAULT = True

#: The keys of ``PaperLedger.figures`` laid over the aggregate's money keys.
LEDGER_TO_AGGREGATE = (
    ("spendable_usd", "wallet_cash_usd"),
    ("locked_usd", "crypto_position_value_usd"),
    ("realized_profit_usd", "total_realized_exchange"),
    ("mature_profit_usd", "total_mature_exchange"),
)


@dataclass(frozen=True)
class PaperBot:
    """One paper bot: its ids, its symbol, the config the gates read, and the
    figures the Scrumming Bots table, the Extractor Bots table and the Status
    tab draw. ``chunk_size_usd``, ``chunk_size_base``, ``chunk_free_base``,
    ``n_positions_open`` and ``n_positions_drawdown`` are the Extractor's pool
    figures and stay zero on a scrumming bot."""

    bot_id: str
    symbol: str
    exchange_id: str
    base_currency: str
    origin: str
    target_usd: Optional[float] = None
    ta_timeframe: str = ""
    scrumming_interval_pct: float = 0.0
    scrum_read_timeframe: str = ""
    trading_fee_pct: float = 0.0
    bb_tolerance_pct: float = 1.0
    proximity_boost_pct: float = PROXIMITY_BOOST_PCT_DEFAULT
    bb_landing_strip_candles: int = 2
    landing_strip_boost_pct: float = LANDING_STRIP_BOOST_PCT_DEFAULT
    scrum_require_ta_bullish: bool = True
    scrum_hold_in_uptrend: bool = True
    scrum_defer_to_htf: bool = True
    fold_require_ta_bearish: bool = True
    fold_defer_to_htf: bool = True
    hunger_enabled: bool = False
    hunger_pace_candles: int = HUNGER_PACE_NONE
    hunger_skew_max: float = HUNGER_SKEW_MAX_DEFAULT
    stack_mode: bool = STACK_MODE_DEFAULT
    mode: str = SCRUMMING_MODE
    state: str = ""
    current_price: float = 0.0
    holdings: float = 0.0
    position_value_usd: float = 0.0
    quote_to_usd: Optional[float] = None
    live_target_usd: float = 0.0
    total_trades: int = 0
    active_buys: int = 0
    active_sells: int = 0
    total_scrummed_usd: float = 0.0
    total_folded_usd: float = 0.0
    realised_pnl_usd: float = 0.0
    unrealised_pnl_usd: float = 0.0
    total_errors: int = 0
    last_error: str = ""
    uptime_s: float = 0.0
    realized_pnl_exchange_usd: float = 0.0
    avg_entry_exchange: float = 0.0
    cost_basis_exchange_usd: float = 0.0
    fees_paid_exchange_usd: float = 0.0
    exchange_trade_count: int = 0
    exchange_data_fresh_ts: float = 0.0
    scrum_target_mode: Optional[str] = None
    position_ceiling_enabled: bool = False
    position_ceiling_multiple: float = POSITION_CEILING_MULTIPLE_DEFAULT
    max_target_growth_pct: float = TARGET_GROWTH_PCT_DEFAULT
    detonation_enabled: bool = False
    detonation_timeframe: str = "1d"
    detonation_confidence_min: float = DETONATION_CONFIDENCE_MIN_DEFAULT
    chunk_size_usd: float = 0.0
    chunk_size_base: float = 0.0
    chunk_free_base: float = 0.0
    n_positions_open: int = 0
    n_positions_drawdown: int = 0
    phantoms_enabled: bool = PHANTOMS_ENABLED_DEFAULT
    phantom_timeframes: tuple = ()
    cash_balance_usd: float = 0.0
    ytd_scrummed_usd: float = 0.0
    ytd_folded_usd: float = 0.0
    profit_folding_active: bool = True
    tranche_budget: TrancheBudget = TrancheBudget(0.0, 0.0)

    @property
    def asset(self) -> str:
        """The base of ``symbol``, ``BTC`` for ``BTC/USD``."""
        return self.symbol.split("/")[0] if self.symbol else ""


#: Units, dollars and counts a record draws when as_finite_float refuses them.
REFUSED_FIGURE: float = 0.0


def _lots_units(lots: Any) -> float:
    """The units held across ``lots``, which is how the live bot sets
    ``_current_holdings`` from ``_main_lots``."""
    if not isinstance(lots, list):
        return REFUSED_FIGURE
    reads = [as_finite_float(lot.get("units")) for lot in lots if isinstance(lot, dict)]
    return sum(REFUSED_FIGURE if read is None else read for read in reads)


def _extractor_figures(config: dict, record: dict) -> dict:
    """The five pool figures of an extractor record, keyed as ``PaperBot`` names
    them, every figure zero when ``config`` is not in extractor mode.
    ``extractor_state`` is what ``ExtractorBot.export_state`` wrote, and a
    record holding none reads the base size and the free base equal to the
    dollar size with no position."""
    if str(config.get("mode") or SCRUMMING_MODE) != EXTRACTOR_MODE:
        return {
            "chunk_size_usd": 0.0,
            "chunk_size_base": 0.0,
            "chunk_free_base": 0.0,
            "n_positions_open": 0,
            "n_positions_drawdown": 0,
        }
    state = record.get("extractor_state")
    state = state if isinstance(state, dict) else {}
    configured_size = as_finite_float(config.get("extractor_chunk_size_usd"))
    configured_size = REFUSED_FIGURE if configured_size is None else configured_size
    size_usd = as_finite_float(state.get("chunk_size_usd"))
    chunk_size_usd = configured_size if size_usd is None else size_usd
    size_base = as_finite_float(state.get("chunk_size_base"))
    chunk_size_base = chunk_size_usd if size_base is None else size_base
    free_base = as_finite_float(state.get("chunk_free_base"))
    chunk_free_base = chunk_size_base if free_base is None else free_base
    positions = state.get("positions")
    positions = (
        [one for one in positions if isinstance(one, dict)]
        if isinstance(positions, list)
        else []
    )
    return {
        "chunk_size_usd": chunk_size_usd,
        "chunk_size_base": chunk_size_base,
        "chunk_free_base": chunk_free_base,
        "n_positions_open": len(positions),
        "n_positions_drawdown": sum(
            1 for one in positions if one.get("state") == EXTRACTOR_DRAWDOWN_STATE
        ),
    }


def extractor_pool_color(n_positions_open: int, n_positions_drawdown: int) -> str:
    """The Liquid cell's colour name for one extractor, the rule of
    ``ExtractorBot.pool_color``: ``POOL_GREEN`` with no position open,
    ``POOL_RED`` with one in drawdown, ``POOL_YELLOW`` otherwise."""
    if n_positions_open <= 0:
        return POOL_GREEN
    if n_positions_drawdown > 0:
        return POOL_RED
    return POOL_YELLOW


def paper_bot_from_record(
    bot_id: str, record: dict, origin: str = LIVE_ORIGIN
) -> Optional[PaperBot]:
    """One ``PaperBot`` from a stored bot record, or None when it names no
    symbol. ``config`` gives the ids and the gate fields, ``stats`` the
    figures, ``scrumming_state`` the grown target, the quote rate and the
    lots, ``extractor_state`` the pool figures, ``state_when_saved`` the
    state, and ``phantoms_enabled`` and ``phantom_timeframes`` the phantom
    set, read as the restore path reads them. A stored ``scrum_target_mode``
    outside ``RAMP_MODES`` reads as None and is named in one warning line."""
    config = record.get("config")
    if not isinstance(config, dict):
        return None
    symbol = str(config.get("symbol") or "")
    if not symbol:
        return None
    stats = record.get("stats")
    stats = stats if isinstance(stats, dict) else {}
    saved = record.get("scrumming_state")
    saved = saved if isinstance(saved, dict) else {}
    raw_target = config.get("target_balance")
    target_read = None if raw_target is None else as_finite_float(raw_target)
    config_target = (
        None
        if raw_target is None
        else (REFUSED_FIGURE if target_read is None else target_read)
    )
    pool = _extractor_figures(config, record)
    phantom_tfs = tuple(
        str(one) for one in stored_list(record.get("phantom_timeframes"))
    )
    from ..exchange.timeframes import read_timeframe

    interval_pct = as_finite_float(config.get("scrumming_interval_pct"))
    read_tf = read_timeframe(
        str(config.get("exchange_id") or ""),
        str(config.get("ta_timeframe") or ""),
        str(config.get("scrum_read_timeframe") or ""),
    )
    fee_pct = as_finite_float(config.get("trading_fee_pct"))
    tolerance_pct = as_finite_float(config.get("bb_tolerance_pct"))
    landing_candles = as_finite_float(config.get("bb_landing_strip_candles"))
    price = as_finite_float(stats.get("current_price"))
    position_value = as_finite_float(stats.get("position_value"))
    saved_rate = as_finite_float(saved.get("quote_to_usd"))
    quote = saved_rate if saved_rate is not None and saved_rate > 0.0 else None
    grown_target = as_finite_float(saved.get("target_balance"))
    trades = as_finite_float(stats.get("total_trades"))
    buys = as_finite_float(stats.get("active_buy_orders"))
    sells = as_finite_float(stats.get("active_sell_orders"))
    scrummed = as_finite_float(stats.get("total_scrummed_usd"))
    folded = as_finite_float(stats.get("total_folded_usd"))
    realised = as_finite_float(stats.get("realised_pnl"))
    unrealised = as_finite_float(stats.get("unrealised_pnl"))
    errors = as_finite_float(stats.get("total_errors"))
    uptime = as_finite_float(stats.get("uptime_seconds"))
    venue_realised = as_finite_float(stats.get("realized_pnl_exchange"))
    venue_entry = as_finite_float(stats.get("avg_entry_exchange"))
    venue_basis = as_finite_float(stats.get("cost_basis_total_exchange"))
    venue_fees = as_finite_float(stats.get("fees_paid_exchange"))
    venue_trades = as_finite_float(stats.get("exchange_trade_count"))
    venue_fresh_ts = as_finite_float(stats.get("exchange_data_fresh_ts"))
    ceiling_multiple = as_finite_float(config.get("position_ceiling_multiple"))
    growth_cap_pct = as_finite_float(config.get("max_target_growth_pct"))
    detonation_bar = as_finite_float(config.get("detonation_confidence_min"))
    cash = as_finite_float(stats.get("cash_balance_usd"))
    ytd_scrummed = as_finite_float(stats.get("ytd_scrummed_usd"))
    ytd_folded = as_finite_float(stats.get("ytd_folded_usd"))
    scrum_mode = None
    if saved.get("scrum_target_mode") is not None:
        scrum_mode = str(saved["scrum_target_mode"])
        if scrum_mode not in RAMP_MODES:
            logger.warning(
                "paper record %s stored an unusable scrum_target_mode (%r); "
                "it reads as no phase",
                bot_id,
                scrum_mode,
            )
            scrum_mode = None
    proximity_pct = as_finite_float(config.get("proximity_boost_pct"))
    strip_pct = as_finite_float(config.get("landing_strip_boost_pct"))
    return PaperBot(
        bot_id=str(bot_id),
        symbol=symbol,
        exchange_id=str(config.get("exchange_id") or ""),
        base_currency=str(config.get("base_currency") or ""),
        origin=origin,
        target_usd=config_target,
        ta_timeframe=str(config.get("ta_timeframe") or ""),
        scrumming_interval_pct=(
            REFUSED_FIGURE if interval_pct is None else interval_pct
        ),
        scrum_read_timeframe=read_tf,
        trading_fee_pct=REFUSED_FIGURE if fee_pct is None else fee_pct,
        bb_tolerance_pct=1.0 if tolerance_pct is None else tolerance_pct,
        proximity_boost_pct=(
            PROXIMITY_BOOST_PCT_DEFAULT if proximity_pct is None else proximity_pct
        ),
        bb_landing_strip_candles=int(2 if landing_candles is None else landing_candles),
        landing_strip_boost_pct=(
            LANDING_STRIP_BOOST_PCT_DEFAULT if strip_pct is None else strip_pct
        ),
        scrum_require_ta_bullish=bool(config.get("scrum_require_ta_bullish", True)),
        scrum_hold_in_uptrend=bool(config.get("scrum_hold_in_uptrend", True)),
        scrum_defer_to_htf=bool(config.get("scrum_defer_to_htf", True)),
        fold_require_ta_bearish=bool(config.get("fold_require_ta_bearish", True)),
        fold_defer_to_htf=bool(config.get("fold_defer_to_htf", True)),
        hunger_enabled=config.get("hunger_enabled") is True,
        hunger_pace_candles=config.get("hunger_pace_candles", HUNGER_PACE_NONE),
        hunger_skew_max=config.get("hunger_skew_max", HUNGER_SKEW_MAX_DEFAULT),
        stack_mode=bool(config.get("stack_mode", STACK_MODE_DEFAULT)),
        mode=str(config.get("mode") or SCRUMMING_MODE),
        state=str(record.get("state_when_saved") or ""),
        current_price=REFUSED_FIGURE if price is None else price,
        holdings=_lots_units(saved.get("main_lots")),
        position_value_usd=(
            REFUSED_FIGURE if position_value is None else position_value
        ),
        quote_to_usd=quote,
        live_target_usd=(
            (config_target or REFUSED_FIGURE) if grown_target is None else grown_target
        ),
        total_trades=int(REFUSED_FIGURE if trades is None else trades),
        active_buys=int(REFUSED_FIGURE if buys is None else buys),
        active_sells=int(REFUSED_FIGURE if sells is None else sells),
        total_scrummed_usd=REFUSED_FIGURE if scrummed is None else scrummed,
        total_folded_usd=REFUSED_FIGURE if folded is None else folded,
        realised_pnl_usd=REFUSED_FIGURE if realised is None else realised,
        unrealised_pnl_usd=REFUSED_FIGURE if unrealised is None else unrealised,
        total_errors=int(REFUSED_FIGURE if errors is None else errors),
        last_error=str(stats.get("last_error") or ""),
        uptime_s=REFUSED_FIGURE if uptime is None else uptime,
        realized_pnl_exchange_usd=(
            REFUSED_FIGURE if venue_realised is None else venue_realised
        ),
        avg_entry_exchange=REFUSED_FIGURE if venue_entry is None else venue_entry,
        cost_basis_exchange_usd=(
            REFUSED_FIGURE if venue_basis is None else venue_basis
        ),
        fees_paid_exchange_usd=REFUSED_FIGURE if venue_fees is None else venue_fees,
        exchange_trade_count=int(
            REFUSED_FIGURE if venue_trades is None else venue_trades
        ),
        exchange_data_fresh_ts=(
            REFUSED_FIGURE if venue_fresh_ts is None else venue_fresh_ts
        ),
        scrum_target_mode=scrum_mode,
        position_ceiling_enabled=bool(config.get("position_ceiling_enabled", False)),
        position_ceiling_multiple=(
            POSITION_CEILING_MULTIPLE_DEFAULT
            if ceiling_multiple is None
            else ceiling_multiple
        ),
        max_target_growth_pct=(
            TARGET_GROWTH_PCT_DEFAULT if growth_cap_pct is None else growth_cap_pct
        ),
        detonation_enabled=bool(config.get("detonation_enabled", False)),
        detonation_timeframe=str(config.get("detonation_timeframe") or "1d"),
        detonation_confidence_min=(
            DETONATION_CONFIDENCE_MIN_DEFAULT
            if detonation_bar is None
            else detonation_bar
        ),
        chunk_size_usd=pool["chunk_size_usd"],
        chunk_size_base=pool["chunk_size_base"],
        chunk_free_base=pool["chunk_free_base"],
        n_positions_open=pool["n_positions_open"],
        n_positions_drawdown=pool["n_positions_drawdown"],
        phantoms_enabled=bool(record.get("phantoms_enabled", PHANTOMS_ENABLED_DEFAULT)),
        phantom_timeframes=phantom_tfs,
        cash_balance_usd=REFUSED_FIGURE if cash is None else cash,
        ytd_scrummed_usd=REFUSED_FIGURE if ytd_scrummed is None else ytd_scrummed,
        ytd_folded_usd=REFUSED_FIGURE if ytd_folded is None else ytd_folded,
        profit_folding_active=bool(config.get("profit_folding_active", True)),
        tranche_budget=tranche_budget(
            saved.get("fold_tranches"), saved.get("stack_tranches"), quote, symbol
        ),
    )


def _held_bot(bot_id: str, record: dict) -> Optional[PaperBot]:
    """One ``PaperBot`` from a held record, its ``origin`` the record's own
    ``origin`` key, ``NEW_ORIGIN`` when the record carries none."""
    return paper_bot_from_record(
        bot_id, record, origin=str(record.get("origin") or NEW_ORIGIN)
    )


def market_parts(symbol: Any) -> tuple[str, str]:
    """The base and the quote of ``symbol`` upper-cased, ``("BTC", "USD")`` for
    ``BTC/USD``; a symbol naming no pair answers two empty strings and a pair
    naming no quote takes ``DEFAULT_QUOTE``."""
    text = str(symbol or "")
    if "/" not in text:
        return "", ""
    base, _, quote = text.partition("/")
    return base.strip().upper(), (quote.strip().upper() or DEFAULT_QUOTE)


def pushed_config(
    asset: str,
    exchange_id: str,
    ta_timeframe: str,
    target_usd: float,
    base_currency: str = DEFAULT_QUOTE,
) -> dict:
    """The ``create`` config for one asset a pushed candidate names.

    Both candidate shapes reduce to this, so ``symbol``, ``target_balance`` and
    ``ta_timeframe`` are spelled in one place, as the Simulator's own
    ``pushed_config`` spells them for a Back Test push.
    """
    base = str(asset or "").upper()
    quote = str(base_currency or DEFAULT_QUOTE).upper()
    return {
        "symbol": f"{base}/{quote}",
        "target_asset": base,
        "base_currency": quote,
        "exchange_id": str(exchange_id or ""),
        "ta_timeframe": str(ta_timeframe or ""),
        "target_balance": float(target_usd),
        "mode": SCRUMMING_MODE,
    }


def push_payload(candidate: Any) -> tuple:
    """``(bots, wires)`` of one pushed candidate, each the rows it holds.

    Both Inspector producers answer ``{"bots", "wires"}``; anything else reads
    as no bot and no wire, and every row is kept so ``undeliverable_wires``
    names a wire row it cannot read.
    """
    held = candidate if isinstance(candidate, dict) else {}
    return _row_list(held.get("bots")), _row_list(held.get("wires"))


def _row_list(held: Any) -> list:
    """``held`` as a list of rows; a mapping, a string and anything outside a
    list or a tuple all read as no row."""
    return list(held) if isinstance(held, (list, tuple)) else []


def _row(held: Any) -> dict:
    """``held`` as one payload row; a row that is not a dict reads as an empty
    one, which names no market and no wire end."""
    return held if isinstance(held, dict) else {}


def push_configs(candidates: Any, exchange_id: str, ta_timeframe: str) -> tuple:
    """``(configs, refused)`` for the distinct markets ``candidates`` names,
    every config on ``exchange_id`` at ``ta_timeframe``.

    Each candidate is a ``{"symbol", "target_usd"}`` row, and a market whose
    ``pushed_target_usd`` is None lands in ``refused`` so ``push_candidate``
    can decline the whole push.
    """
    configs: list[dict] = []
    refused: list[str] = []
    seen: set[str] = set()
    for candidate in candidates or []:
        row = _row(candidate)
        base, quote = market_parts(row.get("symbol"))
        if not base or base in seen:
            continue
        seen.add(base)
        target_usd = pushed_target_usd(row.get("target_usd"))
        if target_usd is None:
            refused.append(
                PUSH_TARGET_FORMAT.format(asset=base, target=row.get("target_usd"))
            )
            continue
        configs.append(
            pushed_config(
                base,
                exchange_id,
                ta_timeframe,
                target_usd,
                base_currency=quote,
            )
        )
    return configs, refused


def push_target_refused_line(reasons: Any) -> str:
    """The Trading Gate Activity line for a push whose markets ``push_configs`` refused
    a Target Balance for, listing each reason."""
    named = [str(one) for one in (reasons or []) if str(one)]
    return PUSH_TARGET_REFUSED_FORMAT.format(count=len(named), reasons="; ".join(named))


def _is_wire_rate(pct: Any) -> bool:
    """Whether ``pct`` reads as a real number in ``0 < pct <= 100``, the range
    ``PaperWireManager.register_wire`` accepts.

    A bool and any value outside ``int``, ``float`` and ``str`` read as no
    rate, so no ``__float__`` of a pushed wire's own is ever called by
    ``undeliverable_wires``.
    """
    if isinstance(pct, bool) or not isinstance(pct, (int, float, str)):
        return False
    try:
        rate = float(pct)
    except (TypeError, ValueError, OverflowError):
        return False
    return math.isfinite(rate) and 0.0 < rate <= 100.0


def undeliverable_wires(wires: Any, configs: Any) -> list:
    """One line per wire of a pushed topology that cannot be registered over
    ``configs``, and an empty list when every wire travels.

    A wire is undeliverable when ``push_configs`` built no config for one of
    its markets, when both its ends name the one market, when ``wires`` names
    one pair twice, or when its ``pct`` is outside the range ``register_wire``
    takes.
    """
    held = {str(_row(one).get("target_asset") or "").upper() for one in (configs or [])}
    out: list = []
    named: set = set()
    for wire in wires or []:
        row = _row(wire)
        source = str(row.get("source_asset") or "").upper()
        target = str(row.get("target_asset") or "").upper()
        if not source or not target:
            out.append(PUSH_WIRE_UNNAMED_TEXT)
            continue
        if source == target:
            out.append(PUSH_WIRE_SELF_FORMAT.format(source=source, target=target))
            continue
        if (source, target) in named:
            out.append(PUSH_WIRE_TWICE_FORMAT.format(source=source, target=target))
            continue
        named.add((source, target))
        absent = [one for one in (source, target) if one not in held]
        if absent:
            out.append(
                PUSH_WIRE_UNHELD_FORMAT.format(
                    source=source, target=target, asset=absent[0]
                )
            )
            continue
        pct = row.get("pct")
        if not _is_wire_rate(pct):
            out.append(
                PUSH_WIRE_RATE_FORMAT.format(source=source, target=target, pct=pct)
            )
    return out


def push_spawned_line(symbols: Any, exchange_id: Any) -> str:
    """The Trading Gate Activity line for the paper bots a push spawned on
    ``exchange_id``."""
    named = [str(one) for one in (symbols or []) if str(one)]
    return PUSH_SPAWNED_FORMAT.format(
        count=len(named), venue=str(exchange_id or ""), assets=", ".join(named)
    )


def push_wire_refused_line(reasons: Any) -> str:
    """The Trading Gate Activity line for a push whose wires ``undeliverable_wires``
    named, listing each reason."""
    named = [str(one) for one in (reasons or []) if str(one)]
    return PUSH_WIRE_REFUSED_FORMAT.format(count=len(named), reasons="; ".join(named))


def push_wired_line(registered: Any) -> str:
    """The Trading Gate Activity line for the wires a push registered between the paper
    bots it spawned, each as ``PUSH_WIRE_FORMAT``."""
    rows = [
        PUSH_WIRE_FORMAT.format(
            source=str((one or {}).get("source_asset") or ""),
            target=str((one or {}).get("target_asset") or ""),
            pct=float((one or {}).get("pct") or 0.0),
        )
        for one in (registered or [])
    ]
    return PUSH_WIRED_FORMAT.format(count=len(rows), wires=", ".join(rows))


def register_pushed_wires(manager: Any, wires: Any, bot_ids: Any) -> list:
    """Register each of ``wires`` on ``manager`` between the paper bot ids
    ``bot_ids`` names per asset, and answer the wire rows that applied.

    ``undeliverable_wires`` has already refused every wire this cannot place,
    so a short answer says a wire ``register_wire`` was expected to take was
    declined and the count the push reports falls below the wire count.
    """
    ids = {str(key).upper(): str(value) for key, value in (bot_ids or {}).items()}
    out: list = []
    for wire in wires or []:
        row = _row(wire)
        source_asset = str(row.get("source_asset") or "").upper()
        target_asset = str(row.get("target_asset") or "").upper()
        source_id = ids.get(source_asset, "")
        target_id = ids.get(target_asset, "")
        if not source_id or not target_id:
            continue
        pct = float(row.get("pct") or 0.0)
        answer = manager.register_wire(source_id, target_id, pct)
        if not answer.get("applied"):
            logger.warning(
                "push to paper: %s to %s was declined: %s",
                source_asset,
                target_asset,
                answer.get("reason", ""),
            )
            continue
        out.append(
            {
                "source_asset": source_asset,
                "target_asset": target_asset,
                "pct": pct,
            }
        )
    return out


def wizard_record(config: dict) -> dict:
    """The stored-record shape ``get_full_state`` writes, built from the bot
    wizard's ``get_bot_config`` dict through ``bot_config_kwargs`` and
    ``make_bot_config``, with ``state_when_saved`` idle, no stats,
    ``phantoms_enabled`` from the wizard's ``enable_phantoms`` and
    ``phantom_timeframes`` from ``wizard_phantom_timeframes``.
    A ``lock_candle_count`` the wizard set is carried, clamped at 1, which is
    what ``PaperBotView`` reads to build the bot's ``PhantomLock``.
    ``make_bot_config`` raises ``ValueError`` on a mode-foreign key or a bad
    shape and ``TypeError`` on a value a ``BotConfig`` field cannot hold."""
    collected = dict(config or {})
    mode = (
        BotMode.EXTRACTOR
        if collected.get("mode") == EXTRACTOR_MODE
        else BotMode.SCRUMMING
    )
    kwargs = bot_config_kwargs(
        mode, collected, exchange_id=str(collected.get("exchange_id") or "")
    )
    built = make_bot_config(mode, **kwargs)
    stored = asdict(built)
    stored["mode"] = built.mode.value
    scrumming = mode == BotMode.SCRUMMING
    record = {
        "config": stored,
        "stats": {},
        "scrumming_state": {},
        "state_when_saved": BotState.IDLE.value,
        "phantoms_enabled": scrumming and bool(collected.get("enable_phantoms", False)),
    }
    timeframes = (
        wizard_phantom_timeframes(
            collected.get("phantom_timeframes"), built.ta_timeframe, built.exchange_id
        )
        if scrumming
        else []
    )
    if timeframes:
        record["phantom_timeframes"] = timeframes
    lock_candles = collected.get("lock_candle_count") if scrumming else None
    if isinstance(lock_candles, (int, float)) and not isinstance(lock_candles, bool):
        record["lock_candle_count"] = max(1, int(lock_candles))
    return record


def wizard_phantom_timeframes(
    typed: Any, ta_timeframe: str, exchange_id: str
) -> list[str]:
    """The one phantom timeframe ``ScrummingBot.__init__`` gives a new bot:
    ``typed`` through ``one_active_phantom_timeframe``, or
    ``default_phantom_timeframes`` over ``ta_timeframe`` when ``typed`` is
    empty, kept to what ``available_timeframes`` lists for ``exchange_id``."""
    from ..exchange.timeframes import available_timeframes
    from ..trading.phantom_balance import (
        default_phantom_timeframes,
        one_active_phantom_timeframe,
    )

    offered = list(available_timeframes(exchange_id))
    chosen = [str(one) for one in (typed or []) if str(one)]
    if not chosen:
        chosen = default_phantom_timeframes(str(ta_timeframe or ""), offered)
    served = [one for one in chosen if one in offered]
    active, _set_aside = one_active_phantom_timeframe(served)
    return active


def _extractor_status(bot: PaperBot) -> dict:
    """The keys ``ExtractorBot.get_status`` adds over the base status, which
    the Extractor Bots table reads: the base currency, the three pool figures,
    the two position counts and ``extractor_pool_color`` over them."""
    return {
        "base_currency": bot.base_currency,
        "chunk_size_usd": bot.chunk_size_usd,
        "chunk_size_base": bot.chunk_size_base,
        "chunk_free_base": bot.chunk_free_base,
        "n_positions_open": bot.n_positions_open,
        "n_positions_drawdown": bot.n_positions_drawdown,
        "pool_color": extractor_pool_color(
            bot.n_positions_open, bot.n_positions_drawdown
        ),
    }


def row_status(bot: PaperBot) -> dict:
    """``bot`` as the status dict a live bot's ``get_status`` answers, in the
    keys the Scrumming Bots table, the Extractor Bots table and the Status tab
    read, an extractor's carrying ``_extractor_status`` over the base keys.
    ``armed_action``, ``position_ceiling_usd``, ``ceiling_ratio`` and
    ``fold_size_taper`` are runtime values a stored record does not hold and
    read as they do on a live bot before its first tick."""
    status = {
        "bot_id": bot.bot_id,
        "state": bot.state,
        "exchange": bot.exchange_id,
        "symbol": bot.symbol,
        "mode": bot.mode,
        "scrum_target_mode": bot.scrum_target_mode,
        "armed_action": None,
        "position_ceiling_enabled": bot.position_ceiling_enabled,
        "position_ceiling_multiple": bot.position_ceiling_multiple,
        "position_ceiling_usd": None,
        "ceiling_ratio": None,
        "fold_size_taper": 1.0,
        "detonation_enabled": bot.detonation_enabled,
        "detonation_timeframe": bot.detonation_timeframe,
        "detonation_confidence_min": bot.detonation_confidence_min,
        "target_balance": bot.target_usd or 0.0,
        "live_target_balance": bot.live_target_usd,
        "ta_timeframe": bot.ta_timeframe or "1h",
        "current_holdings": bot.holdings,
        "lot_book_units": bot.holdings,
        "quote_to_usd": bot.quote_to_usd,
        "stats": {
            "total_trades": bot.total_trades,
            "realised_pnl": bot.realised_pnl_usd,
            "unrealised_pnl": bot.unrealised_pnl_usd,
            "active_buys": bot.active_buys,
            "active_sells": bot.active_sells,
            "current_price": bot.current_price,
            "position_value": bot.position_value_usd,
            "uptime": bot.uptime_s,
            "last_error": bot.last_error,
            "total_scrummed_usd": bot.total_scrummed_usd,
            "total_folded_usd": bot.total_folded_usd,
            "total_errors": bot.total_errors,
            "realized_pnl_exchange": bot.realized_pnl_exchange_usd,
            "avg_entry_exchange": bot.avg_entry_exchange,
            "cost_basis_total_exchange": bot.cost_basis_exchange_usd,
            "fees_paid_exchange": bot.fees_paid_exchange_usd,
            "exchange_trade_count": bot.exchange_trade_count,
            "exchange_data_fresh_ts": bot.exchange_data_fresh_ts,
        },
        "auto_fire": dict(PRE_TICK_AUTO_FIRE),
    }
    if bot.mode == EXTRACTOR_MODE:
        status.update(_extractor_status(bot))
    return status


def aggregate_stats(bots: Sequence[PaperBot]) -> dict:
    """The header strip's figures over ``bots``, keyed as
    ``FleetAggregationMixin.get_aggregate_stats`` keys the live fleet's and
    summed by its arithmetic: the wallet is the largest ``cash_balance_usd``,
    a position is ``priced_usd`` of ``holdings``, ``current_price`` and
    ``quote_rate`` when each is positive and ``position_value_usd``
    otherwise, maturity is read only where ``exchange_data_fresh_ts`` is
    positive, and each YTD sum falls back to the lifetime sum at zero. The AMMO
    total and the two territory counts are ``fleet_ammo`` over one reading per
    bot, the same call the live aggregate publishes them from."""
    total_pnl = 0.0
    total_trades = 0
    running = 0
    errored = 0
    total_scrummed = 0.0
    total_folded = 0.0
    total_scrummed_ytd = 0.0
    total_folded_ytd = 0.0
    total_errors_lifetime = 0
    total_realized_exchange = 0.0
    total_fees_exchange = 0.0
    bots_with_fresh_exchange_data = 0
    wallet_cash_usd = 0.0
    crypto_position_value_usd = 0.0
    total_mature_exchange = 0.0
    mature_positions = 0
    ammo_readings: list = []

    for bot in bots:
        total_pnl += bot.realised_pnl_usd
        total_trades += bot.total_trades
        total_scrummed += bot.total_scrummed_usd
        total_folded += bot.total_folded_usd
        total_scrummed_ytd += bot.ytd_scrummed_usd
        total_folded_ytd += bot.ytd_folded_usd
        total_errors_lifetime += bot.total_errors
        total_realized_exchange += bot.realized_pnl_exchange_usd
        total_fees_exchange += bot.fees_paid_exchange_usd
        fresh = bot.exchange_data_fresh_ts > 0
        if fresh:
            bots_with_fresh_exchange_data += 1
        if bot.cash_balance_usd > wallet_cash_usd:
            wallet_cash_usd = bot.cash_balance_usd
        position_value = bot.position_value_usd
        rate = quote_rate(bot.symbol, bot.quote_to_usd).usd
        if bot.holdings > 0 and bot.current_price > 0 and rate is not None:
            position_value = priced_usd(bot.holdings, bot.current_price, rate)
        crypto_position_value_usd += position_value
        # The Ammo cells read the grown target, so the total reads it too.
        ammo_readings.append((position_value, bot.live_target_usd, bot.target_usd))
        if fresh:
            mature = mature_profit_usd(bot.cost_basis_exchange_usd, position_value)
            if mature > 0:
                total_mature_exchange += mature
                mature_positions += 1
        if bot.state == BotState.RUNNING.value:
            running += 1
        if bot.state == BotState.ERROR.value:
            errored += 1
    ammo = fleet_ammo(ammo_readings)
    from ..trading.tranche_budget import log_unread_change

    tranches = fleet_tranche_budget(bot.tranche_budget for bot in bots)
    log_unread_change("Paper", tranches)

    return {
        "total_bots": len(bots),
        "running": running,
        "errored": errored,
        "total_errors_lifetime": total_errors_lifetime,
        "total_realized_exchange": round(total_realized_exchange, 4),
        "total_fees_exchange": round(total_fees_exchange, 4),
        "total_mature_exchange": round(total_mature_exchange, 4),
        "mature_positions": mature_positions,
        "bots_with_fresh_exchange_data": bots_with_fresh_exchange_data,
        "wallet_cash_usd": round(wallet_cash_usd, 4),
        "crypto_position_value_usd": round(crypto_position_value_usd, 4),
        "total_account_value_usd": round(
            wallet_cash_usd + crypto_position_value_usd, 4
        ),
        **budget_figures(tranches),
        "total_realised_pnl": round(total_pnl, 4),
        # The header strip's AMMO column draws this: each bot's Ammo
        # WITHOUT its sign, as the bot list's Ammo column draws it, so a
        # bot above target cannot cancel one below.
        "total_target_delta_usd": ammo["total_target_delta_usd"],
        "bots_scrum_territory": ammo["bots_scrum_territory"],
        "bots_fold_territory": ammo["bots_fold_territory"],
        "total_trades": total_trades,
        "total_scrummed_usd": round(
            total_scrummed_ytd if total_scrummed_ytd > 0 else total_scrummed, 4
        ),
        "total_folded_usd": round(
            total_folded_ytd if total_folded_ytd > 0 else total_folded, 4
        ),
        "total_scrummed_usd_ytd": round(total_scrummed_ytd, 4),
        "total_folded_usd_ytd": round(total_folded_ytd, 4),
        "total_scrummed_usd_lifetime": round(total_scrummed, 4),
        "total_folded_usd_lifetime": round(total_folded, 4),
    }


def strip_aggregate(bots: Sequence[PaperBot], figures: Optional[dict] = None) -> dict:
    """``aggregate_stats`` over ``bots`` with the paper ledger's four money
    figures laid over it: ``figures`` is ``PaperLedger.figures``, its keys
    mapped by ``LEDGER_TO_AGGREGATE``, ``bots_open`` standing for the bots the
    venue has answered and ``mature_positions`` its own count. With no
    ``figures`` the four money keys read zero and the strip draws an em dash
    for each, the ledger before a run."""
    out = aggregate_stats(bots)
    held = dict(figures or {})
    for ledger_key, aggregate_key in LEDGER_TO_AGGREGATE:
        read = as_finite_float(held.get(ledger_key))
        out[aggregate_key] = round(REFUSED_FIGURE if read is None else read, 4)
    out["total_account_value_usd"] = round(
        out["wallet_cash_usd"] + out["crypto_position_value_usd"], 4
    )
    open_read = as_finite_float(held.get("bots_open"))
    mature_read = as_finite_float(held.get("mature_positions"))
    out["bots_with_fresh_exchange_data"] = int(
        REFUSED_FIGURE if open_read is None else open_read
    )
    out["mature_positions"] = int(
        REFUSED_FIGURE if mature_read is None else mature_read
    )
    return out


#: The header strip's figures for a fleet holding no bot, ``aggregate_stats``
#: over none.
EMPTY_AGGREGATE = aggregate_stats(())


def loaded_idle(record: dict) -> dict:
    """``record`` with its ``state_when_saved`` written ``BotState.IDLE``, as
    ``restore_bots_from_state`` recreates every persisted bot in IDLE until
    the operator starts it; a loaded bot never reads ``running`` with no run."""
    record["state_when_saved"] = BotState.IDLE.value
    return record


def _records_of(stored: dict, path: Path) -> dict[str, dict]:
    """The records of one ``bots`` map ``stored``, by ``bot_id``, each read as
    ``loaded_idle``, a record that names no symbol kept and named in one
    warning line with ``path``."""
    records = {
        str(bot_id): loaded_idle(record)
        for bot_id, record in stored.items()
        if bot_id and isinstance(record, dict)
    }
    unread = [
        bot_id
        for bot_id, record in records.items()
        if _held_bot(bot_id, record) is None
    ]
    if unread:
        logger.warning(
            "paper fleet file %s: %d record(s) name no symbol and are not drawn: %s",
            path,
            len(unread),
            ", ".join(unread),
        )
    return records


def _rows_under(loaded: Any, key: str) -> list[dict]:
    """The dict rows ``loaded`` holds under ``key``, or an empty list."""
    if not isinstance(loaded, dict):
        return []
    stored = loaded.get(key)
    if not isinstance(stored, list):
        return []
    return [dict(one) for one in stored if isinstance(one, dict)]


def _read_paper_wires(path: Path) -> tuple[list[dict], list[dict]]:
    """The ``WIRES_KEY`` rows and the ``WIRE_LEDGERS_KEY`` rows of the paper
    fleet file at ``path``.

    A file that is absent, unreadable, malformed or carries neither key answers
    two empty lists.
    """
    if not path.exists():
        return [], []
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return [], []
    return _rows_under(loaded, WIRES_KEY), _rows_under(loaded, WIRE_LEDGERS_KEY)


def _read_paper_records(path: Path) -> dict[str, dict]:
    """The ``bots`` map of the paper fleet file at ``path``, each record read
    through ``_records_of``. An absent, empty or malformed file answers an
    empty map, the malformed one named in one warning line with ``path``."""
    if not path.exists():
        return {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        logger.warning("paper fleet file %s unreadable: %s", path, exc)
        return {}
    if not text.strip():
        return {}
    try:
        loaded = json.loads(text)
    except json.JSONDecodeError as exc:
        logger.warning("paper fleet file %s malformed: %s", path, exc)
        return {}
    stored = loaded.get("bots") if isinstance(loaded, dict) else None
    if not isinstance(stored, dict):
        logger.warning("paper fleet file %s malformed: no bots object", path)
        return {}
    return _records_of(stored, path)


class PaperFleetSource:
    """The records the paper fleet file holds as ``PaperBot`` records, and the
    read of a saved fleet file that ``load_live_fleet`` copies them from."""

    def __init__(
        self, root: Optional[Path] = None, paper_dir: Optional[Path] = None
    ) -> None:
        """Read the paper fleet file from ``paper_dir``, or from
        ``get_paper_root`` when it is None. The fleet file
        ``resolve_fleet_path`` names for ``root`` is read on
        ``load_live_fleet`` alone."""
        self._fleet_path = resolve_fleet_path(root)
        self._paper_dir = Path(paper_dir) if paper_dir is not None else get_paper_root()
        self._records: dict[str, dict] = _read_paper_records(self.paper_path())
        self._wires, self._wire_ledgers = _read_paper_wires(self.paper_path())
        self._venues: list[str] = []
        self.on_held: Any = None

    def note_held(self, line: str) -> None:
        """Log ``line`` and hand it to ``on_held``, the tab's pop-up, where one is set."""
        logger.warning(line)
        if self.on_held is not None:
            self.on_held(line)

    def held_line(self, path: str, bot: Any) -> str:
        """The noted ``refusal_line`` when ``running_holder`` finds a paper bot running ``bot``'s coin on its exchange; else empty."""
        from ..trading.coin_holder import refusal_line, running_holder

        holder = running_holder(self.bots(), bot)
        if holder is None:
            return ""
        line = refusal_line(path, bot, holder)
        self.note_held(line)
        return line

    def root(self) -> Path:
        """The directory holding the ``bot_state.json`` this source reads."""
        return self._fleet_path.parent

    def path(self) -> Path:
        """The ``bot_state.json`` file itself."""
        return self._fleet_path

    def paper_dir(self) -> Path:
        """The directory holding the paper fleet file, ``get_paper_root`` by default."""
        return self._paper_dir

    def paper_path(self) -> Path:
        """The paper fleet file, ``PAPER_FLEET_NAME`` under ``paper_dir``."""
        return self._paper_dir / PAPER_FLEET_NAME

    def _state(self, path: Optional[Path] = None) -> dict:
        """The state file's dict at ``path``, else ``path()``, with its sealed fleet payload opened.

        ``load_state_file`` opens the payload, so the master key this session
        holds reaches this reader at the same moment it reaches every other
        reader of that file. A payload no key opens answers the latch and no
        ``bots`` key, which ``fleet_sealed`` is True for and an absent file is
        not, so a caller tells a sealed fleet from no fleet and from an empty
        one. An absent or unreadable file answers an empty dict.
        """
        from ..core.state_manager import (
            FLEET_SEALED_NOTE,
            fleet_sealed,
            load_state_file,
        )

        loaded = load_state_file(path if path is not None else self.path())
        if fleet_sealed(loaded):
            logger.warning("paper fleet: %s", FLEET_SEALED_NOTE)
        return loaded if isinstance(loaded, dict) else {}

    def saved_at(self) -> str:
        """The ``saved_at_human`` stamp the live process last wrote.

        A sealed file carries the stamp in plain text beside its latch, so this
        answers it whether the payload opens or not.
        """
        return str(self._state().get("saved_at_human") or "")

    def bots(self) -> list[PaperBot]:
        """Every held record as a ``PaperBot``, by exchange_id then symbol then
        bot_id; a record read from ``bot_state.json`` is not held until
        ``load_live_fleet`` copies it."""
        out: list[PaperBot] = []
        for bot_id, record in self._records.items():
            bot = _held_bot(bot_id, record)
            if bot is not None:
                out.append(bot)
        return sorted(out, key=lambda one: (one.exchange_id, one.symbol, one.bot_id))

    def load_live_fleet(self, path: Optional[Path] = None) -> dict:
        """Replace the held fleet with every bot record of the saved fleet file at ``path``, else ``path()``.

        Each record is copied whole under its own ``bot_id`` with ``origin``
        ``LIVE_ORIGIN`` and its state ``loaded_idle``. A read that copies a
        record first runs ``clear``, so the held fleet is the copied records
        alone; a read that copies none leaves the held fleet as it was.
        ``load_state_file`` reads the file and nothing writes it. Answers
        ``path``, ``copied`` (each ``PaperBot`` by exchange, symbol and id),
        ``refused`` (each ``(bot_id, cause)``), ``cleared``, the count ``clear``
        answered, and ``sealed``, True when no key this session holds opens the
        file. After the ``clear``, each copied bot is held only where ``held_line``
        finds no paper bot running its coin, else refused with that line.
        """
        from ..core.state_manager import FLEET_SEALED_NOTE, fleet_sealed
        from ..trading.coin_holder import LOAD_LIVE_FLEET_PATH

        source = Path(path) if path is not None else self.path()
        loaded = self._state(source)
        read: dict[str, dict] = {}
        copied: list[PaperBot] = []
        refused: list[tuple[str, str]] = []
        sealed = fleet_sealed(loaded)
        if sealed:
            refused.append(("", FLEET_SEALED_NOTE))
        stored = loaded.get("bots")
        for bot_id, record in (stored if isinstance(stored, dict) else {}).items():
            named = str(bot_id or "")
            if not named or not isinstance(record, dict):
                refused.append((named, LOAD_NOT_RECORD_CAUSE))
                continue
            held = copy.deepcopy(record)
            bot = paper_bot_from_record(named, held, origin=LIVE_ORIGIN)
            if bot is None:
                refused.append((named, LOAD_NO_MARKET_CAUSE))
                continue
            held["bot_id"] = named
            held["origin"] = LIVE_ORIGIN
            read[named] = loaded_idle(held)
            copied.append(_held_bot(named, held) or bot)
        cleared = self.clear() if read else 0
        for bot in copied:
            line = self.held_line(LOAD_LIVE_FLEET_PATH, bot)
            if line:
                refused.append((bot.bot_id, line))
            else:
                self._records[bot.bot_id] = read[bot.bot_id]
        copied = [bot for bot in copied if bot.bot_id in self._records]
        copied.sort(key=lambda one: (one.exchange_id, one.symbol, one.bot_id))
        return {
            "path": source,
            "copied": copied,
            "refused": refused,
            "cleared": cleared,
            "sealed": sealed,
        }

    def add_venue(self, exchange_id: str) -> bool:
        """Hold ``exchange_id`` as a paper venue with no bot for this session; answers whether it was new."""
        named = str(exchange_id or "")
        if not named or named in self.exchanges():
            return False
        self._venues.append(named)
        return True

    def create(self, config: dict, path: str = "") -> PaperBot:
        """Hold one record built from the bot wizard's config through
        ``wizard_record`` and answer its ``PaperBot``, its ``bot_id`` the first
        ``BOT_ID_LENGTH`` characters of a ``uuid4`` as a live bot draws its own.

        Raises ``CoinHeld`` when ``held_line`` under ``path``, else ``CREATE_BOT_PATH``, refuses the bot.
        """
        from ..trading.coin_holder import CREATE_BOT_PATH, CoinHeld

        record = wizard_record(config)
        bot_id = str(uuid.uuid4())[:BOT_ID_LENGTH]
        record["bot_id"] = bot_id
        record["origin"] = NEW_ORIGIN
        bot = _held_bot(bot_id, record)
        if bot is None:
            raise ValueError("the wizard config names no symbol")
        line = self.held_line(path or CREATE_BOT_PATH, bot)
        if line:
            raise CoinHeld(line)
        self._records[bot_id] = record
        return bot

    def push_candidate(
        self,
        candidate: Any,
        exchange_id: str = "",
        ta_timeframe: str = "",
    ) -> dict:
        """Spawn one idle paper scrumming bot per market the ``{"bots", "wires"}``
        ``candidate`` names, on ``exchange_id``, else ``candidate_venue`` of it,
        at ``ta_timeframe``, else ``PUSHED_TIMEFRAME_DEFAULT``, register its
        wires, and answer ``{"held", "wires", "wired", "refused", "symbols",
        "venue"}``.

        No venue named, a payload naming no market, a Target Balance
        ``push_configs`` refused, or a wire ``undeliverable_wires`` refused
        declines the whole push, and the wires that applied reach the paper
        fleet file through ``hold_wire_manager`` on the next ``save``.
        """
        from ..trading.ata_spm import candidate_venue
        from ..trading.coin_holder import PUSH_TO_PAPER_PATH

        bots, wires = push_payload(candidate)
        venue = str(exchange_id or candidate_venue(candidate))
        timeframe = str(ta_timeframe or PUSHED_TIMEFRAME_DEFAULT)
        answer = {
            "held": 0,
            "wires": 0,
            "wired": [],
            "symbols": [],
            "venue": venue,
        }
        if not venue:
            return {**answer, "refused": PUSH_NO_VENUE_TEXT}
        configs, refused_targets = push_configs(bots, venue, timeframe)
        if refused_targets:
            return {**answer, "refused": push_target_refused_line(refused_targets)}
        if not configs:
            return {**answer, "refused": PUSH_NO_CANDIDATE_TEXT}
        undeliverable = undeliverable_wires(wires, configs)
        if undeliverable:
            return {**answer, "refused": push_wire_refused_line(undeliverable)}
        held = [
            line
            for config in configs
            if (line := self.held_line(PUSH_TO_PAPER_PATH, config))
        ]
        if held:
            return {**answer, "refused": " ".join(held)}
        manager = self.wire_manager()
        bot_ids: dict[str, str] = {}
        symbols: list[str] = []
        for config in configs:
            bot = self.create(config, PUSH_TO_PAPER_PATH)
            asset = str(config.get("target_asset") or "").upper()
            bot_ids[asset] = bot.bot_id
            symbols.append(bot.symbol)
            manager.register_bot(
                bot.bot_id, asset, float(config.get("target_balance") or 0.0)
            )
        registered = register_pushed_wires(manager, wires, bot_ids)
        self.hold_wire_manager(manager)
        logger.info(
            "push to paper: spawned %d bot(s) on %s and wired %d of %d",
            len(symbols),
            venue,
            len(registered),
            len(wires),
        )
        return {
            "held": len(symbols),
            "wires": len(registered),
            "wired": registered,
            "symbols": symbols,
            "venue": venue,
            "refused": "",
        }

    def paper_bot_for(self, bot_id: str) -> Optional[PaperBot]:
        """The ``PaperBot`` of the held record under ``bot_id``, or None; a
        record in ``bot_state.json`` that ``load_live_fleet`` has not copied
        is not held and answers None."""
        record = self._records.get(str(bot_id))
        if not isinstance(record, dict):
            return None
        return _held_bot(str(bot_id), record)

    def set_state(self, bot_id: str, state: str, clear_error: bool = False) -> str:
        """Write ``state`` into the held record's ``state_when_saved`` and answer
        it, ``clear_error`` emptying ``stats.last_error`` and zeroing
        ``stats.consecutive_errors`` as ``BotContainer.start`` does before it
        moves the state. Raises ``KeyError`` when no record is held under
        ``bot_id``."""
        wanted = str(bot_id)
        record = self._records.get(wanted)
        if not isinstance(record, dict):
            raise KeyError(f"no paper record is held under {wanted!r}")
        record["state_when_saved"] = str(state)
        if clear_error:
            stats = record.get("stats")
            if not isinstance(stats, dict):
                stats = {}
                record["stats"] = stats
            stats["last_error"] = ""
            stats["consecutive_errors"] = 0
        return str(state)

    def set_config_field(self, bot_id: str, field: str, value: Any) -> Any:
        """Write ``field`` into the held record under ``bot_id`` and answer the
        value stored, a ``BotConfig`` name landing in the record's ``config``
        and a ``RECORD_FIELDS`` name at the record's top level."""
        wanted = str(bot_id)
        record = self._records.get(wanted)
        if not isinstance(record, dict):
            raise KeyError(f"no paper record is held under {wanted!r}")
        name = str(field)
        if name in RECORD_FIELDS:
            record[RECORD_FIELDS[name]] = value
            return value
        if name not in CONFIG_FIELD_NAMES:
            raise SendRefused(
                f"BotConfig declares no {name!r}, so no paper record holds it."
            )
        config = record.get("config")
        if not isinstance(config, dict):
            config = {}
            record["config"] = config
        config[name] = value
        return value

    def write_stats(
        self,
        bot_id: str,
        stats: Optional[dict] = None,
        scrumming_state: Optional[dict] = None,
        state: str = "",
    ) -> dict:
        """Write a run's figures into the held record under ``bot_id``, ``stats``
        merged into the record's ``stats``, ``scrumming_state`` into its
        ``scrumming_state`` and ``state`` into ``state_when_saved`` when given,
        and answer the keys written per part. Raises ``KeyError`` when no
        record is held under ``bot_id``."""
        wanted = str(bot_id)
        record = self._records.get(wanted)
        if not isinstance(record, dict):
            raise KeyError(f"no paper record is held under {wanted!r}")
        written: dict[str, list[str]] = {
            "stats": [],
            "scrumming_state": [],
            "state": [],
        }
        for part, fields in (("stats", stats), ("scrumming_state", scrumming_state)):
            if not fields:
                continue
            held = record.get(part)
            if not isinstance(held, dict):
                held = {}
                record[part] = held
            for key, value in fields.items():
                held[str(key)] = value
                written[part].append(str(key))
        if state:
            record["state_when_saved"] = str(state)
            written["state"].append(str(state))
        return written

    def remove(self, bot_id: str) -> bool:
        """Drop the held record under ``bot_id``, its wire ledger row and every
        wire row naming it, as ``StateManager.remove_bot`` drops a live bot's,
        and answer whether a record was held; the paper fleet file loses them
        on the next ``save``."""
        wanted = str(bot_id)
        held = self._records.pop(wanted, None) is not None
        self._wire_ledgers = [
            one for one in self._wire_ledgers if str(one.get("bot_id")) != wanted
        ]
        self._wires = [
            one
            for one in self._wires
            if wanted not in (str(one.get("source_id")), str(one.get("target_id")))
        ]
        return held

    def clear(self) -> int:
        """Drop every held record on every exchange, every wire row, every
        wire ledger row and every ``add_venue`` venue, and answer how many
        records were held; the paper fleet file loses them on the next
        ``save``. Reset and ``load_live_fleet`` both clear through it."""
        count = len(self._records)
        self._records = {}
        self._wires = []
        self._wire_ledgers = []
        self._venues = []
        return count

    def wire_rows(self) -> list[dict]:
        """The ``WIRES_KEY`` rows the paper fleet holds, each a copy."""
        return [dict(one) for one in self._wires]

    def wire_ledger_rows(self) -> list[dict]:
        """The ``WIRE_LEDGERS_KEY`` rows the paper fleet holds, each a copy."""
        return [dict(one) for one in self._wire_ledgers]

    def wire_manager(self) -> PaperWireManager:
        """A ``PaperWireManager`` holding the fleet's wire rows and ledger rows,
        through ``import_wires`` and ``import_ledgers``."""
        manager = PaperWireManager()
        manager.import_wires(self.wire_rows())
        manager.import_ledgers(self.wire_ledger_rows())
        for bot in self.bots():
            manager.note_wallet(
                bot.bot_id,
                wallet_key(
                    str(bot.exchange_id),
                    wallet_currency(bot.symbol, bot.base_currency),
                ),
            )
        return manager

    def hold_wire_manager(self, manager: PaperWireManager) -> dict[str, int]:
        """Take ``manager``'s ``export_wires`` and ``export_ledgers`` onto the
        fleet and answer how many rows of each were held.

        The paper fleet file carries them on the next ``save``, under
        ``WIRES_KEY`` and ``WIRE_LEDGERS_KEY`` at its top level.
        """
        wires = list(manager.export_wires())
        ledgers = list(manager.export_ledgers())
        self._wires = wires
        self._wire_ledgers = ledgers
        return {"wires": len(wires), "ledgers": len(ledgers)}

    def save(self) -> Optional[Path]:
        """Write the held records to ``paper_path`` through
        ``atomic_write_json`` under the keys ``StateManager.save_state``
        writes, ``saved_at``, ``saved_at_human``, ``bot_count``, ``bots``,
        ``WIRES_KEY`` and ``WIRE_LEDGERS_KEY``, and answer the path, or None
        when the write fails."""
        payload = {
            "saved_at": time.time(),
            "saved_at_human": datetime.now().strftime(SAVED_AT_HUMAN_FORMAT),
            "bot_count": len(self._records),
            "bots": dict(self._records),
            WIRES_KEY: [dict(one) for one in self._wires],
            WIRE_LEDGERS_KEY: [dict(one) for one in self._wire_ledgers],
        }
        path = self.paper_path()
        try:
            atomic_write_json(path, payload, indent=2, default=str)
        except (OSError, TypeError, ValueError) as exc:
            logger.error("paper fleet save failed: %s: %s", path, exc)
            return None
        logger.info("paper fleet saved to %s: %d bot(s)", path, len(self._records))
        return path

    def bot_for(self, bot_id: str) -> Optional[PaperBot]:
        """The ``PaperBot`` whose ``bot_id`` is ``bot_id``, or None."""
        for bot in self.bots():
            if bot.bot_id == str(bot_id):
                return bot
        return None

    def record_for(self, bot_id: str) -> Optional[dict]:
        """A copy of the held record whose ``bot_id`` is ``bot_id``, or None."""
        held = self._records.get(str(bot_id))
        if isinstance(held, dict):
            return copy.deepcopy(held)
        return None

    def exchanges(self) -> list[str]:
        """Every distinct ``exchange_id`` the held bots name and every venue ``add_venue`` held, sorted."""
        named = {bot.exchange_id for bot in self.bots() if bot.exchange_id}
        return sorted(named | set(self._venues))

    def symbols(self, exchange_id: Optional[str] = None) -> list[str]:
        """The symbols the held bots trade, narrowed to ``exchange_id`` when
        given."""
        return sorted(
            {
                bot.symbol
                for bot in self.bots()
                if exchange_id is None or bot.exchange_id == exchange_id
            }
        )

    def statuses(self, exchange_id: str = "") -> list[dict]:
        """One ``row_status`` per held bot, narrowed to ``exchange_id`` when
        given; the list a venue page's ``update_bots`` takes."""
        return [
            row_status(bot)
            for bot in self.bots()
            if not exchange_id or bot.exchange_id == exchange_id
        ]

    def aggregate(self) -> dict:
        """The header strip's figures over every held record,
        ``aggregate_stats`` of ``bots``."""
        return aggregate_stats(self.bots())

    def __getattr__(self, name: str):
        """Refuse every name outside ``READ_NAMES``."""
        raise SendRefused(
            f"PaperFleetSource answers {READ_NAMES} and cannot {name!r}. "
            "The Paper Trader receives and asks; it sends nothing."
        )


def exchange_choice(exchanges: list[str], chosen: str = "") -> dict:
    """Whether the operator must pick an exchange, and which one is in force;
    ``prompt`` is True while more than one exchange is active and ``chosen``
    names none of them."""
    options = [str(one) for one in exchanges]
    picked = str(chosen or "")
    if picked not in options:
        picked = options[0] if len(options) == 1 else ""
    return {
        "options": options,
        "chosen": picked,
        "prompt": len(options) > 1 and not picked,
        "count": len(options),
    }


__all__ = [
    "BOT_ID_LENGTH",
    "BOT_STATE_NAME",
    "CONFIG_FIELD_NAMES",
    "EMPTY_AGGREGATE",
    "EXTRACTOR_DRAWDOWN_STATE",
    "EXTRACTOR_MODE",
    "LEDGER_TO_AGGREGATE",
    "LIVE_ORIGIN",
    "NEW_ORIGIN",
    "DEFAULT_QUOTE",
    "PHANTOMS_ENABLED_DEFAULT",
    "POOL_GREEN",
    "POOL_RED",
    "POOL_YELLOW",
    "PRE_TICK_AUTO_FIRE",
    "PUSHED_TARGET_DEFAULT",
    "PUSHED_TIMEFRAME_DEFAULT",
    "PUSH_NO_CANDIDATE_TEXT",
    "PUSH_SPAWNED_FORMAT",
    "PUSH_TARGET_FORMAT",
    "PUSH_TARGET_REFUSED_FORMAT",
    "PUSH_WIRED_FORMAT",
    "PUSH_WIRE_FORMAT",
    "PUSH_WIRE_RATE_FORMAT",
    "PUSH_WIRE_REFUSED_FORMAT",
    "PUSH_WIRE_SELF_FORMAT",
    "PUSH_WIRE_TWICE_FORMAT",
    "PUSH_WIRE_UNHELD_FORMAT",
    "PUSH_WIRE_UNNAMED_TEXT",
    "READ_NAMES",
    "RECORD_FIELDS",
    "SAVED_AT_HUMAN_FORMAT",
    "SCRUMMING_MODE",
    "PaperBot",
    "PaperFleetSource",
    "SendRefused",
    "aggregate_stats",
    "exchange_choice",
    "extractor_pool_color",
    "loaded_idle",
    "market_parts",
    "paper_bot_from_record",
    "push_configs",
    "push_payload",
    "push_spawned_line",
    "push_target_refused_line",
    "push_wire_refused_line",
    "push_wired_line",
    "pushed_config",
    "pushed_target_usd",
    "register_pushed_wires",
    "row_status",
    "strip_aggregate",
    "undeliverable_wires",
    "wizard_phantom_timeframes",
    "wizard_record",
]
