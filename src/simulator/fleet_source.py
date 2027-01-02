"""The Simulator's fleet path: the records the sim fleet file holds under
``get_sim_dir``, the bots the wizard creates, the bots Import Live Fleet
copies out of the live bot_state record and the bots Generate From YTD seats
from the History data, both read only.

``FleetSource`` answers ``root``, ``path``, ``saved_at``, ``bots``, ``bot_for``,
``record_for``, ``exchanges``, ``symbols``, ``statuses``, ``aggregate``,
``create``, ``sim_bot_for``, ``set_state``, ``write_stats``, ``remove``, ``clear``,
``stored_records``, ``stored_exchanges``, ``import_live_fleet``, ``generate_from_ytd``,
``hold_battery_fleet``, ``mode``, ``set_mode``, ``held_by_mode``, ``sim_dir``,
``sim_path`` and ``save``; it holds no venue, writes ``sim_path``
alone and sends nothing, and ``__getattr__`` raises ``SendRefused`` for every
other name. It holds one fleet per run mode of ``MODES``, and ``set_mode``
names the one every other reader and act works on; the sim fleet file holds
all three under ``FLEETS_KEY``, names the mode in force under ``MODE_KEY``,
which ``__init__`` reads back so a chosen mode survives to the next draw, and
a file holding one ``bots`` map at the top
is read as the ``MODE_VALIDATION`` fleet. ``bots``, ``exchanges``,
``statuses`` and ``aggregate`` read the
held records alone, so the tab starts empty; ``stored_records`` and
``stored_exchanges`` read ``bot_state.json``, ``import_live_fleet`` copies its
records on one exchange into the held map under their own ids with
``LIVE_ORIGIN``, ``generate_from_ytd`` holds one ``history_record`` per bot
``YtdTradeSource.recorded_bots`` reads on one exchange under the bot's own id,
under ``MODE_VALIDATION`` the only way in, and ``sim_bot_for``, ``set_state``
and ``remove`` read and move the held records, which is what
``SimBotManager`` acts on; ``clear`` drops every held
record at once, which is what Clear Fleet asks. ``SimBot`` is a read-only
record forked from the live bot's config, its stats and its saved state, never
a ``ScrummingBot``; ``row_status`` answers one as the status dict the Scrumming
Bots table and the Extractor Bots table read; ``aggregate_stats`` answers the
header strip's figures over a list of them with ``get_aggregate_stats``'s
arithmetic; ``live_fleet`` builds one per stored bot, and ``wizard_record``
the stored-record shape from the bot wizard's config, its phantom keys from
``wizard_phantom_timeframes``.
"""

from __future__ import annotations

import copy
import json
import logging
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Sequence

from ..core.io_utils import atomic_write_json
from ..core.log_paths import FLEET_FILE_NAME, get_sim_dir, resolve_fleet_path
from ..trading.container.config import (
    DETONATION_CONFIDENCE_MIN_DEFAULT,
    HUNGER_PACE_NONE,
    HUNGER_SKEW_MAX_DEFAULT,
    LANDING_STRIP_BOOST_PCT_DEFAULT,
    POSITION_CEILING_MULTIPLE_DEFAULT,
    PROXIMITY_BOOST_PCT_DEFAULT,
    STACK_MODE_DEFAULT,
    TARGET_GROWTH_PCT_DEFAULT,
    BotMode,
    BotState,
    as_finite_float,
    bot_config_kwargs,
    make_bot_config,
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
from .sim_wire import SimWireManager
from .tablet_source import SendRefused
from .ytd_trade_source import HistoryMarket, RecordedBot

logger = logging.getLogger("acervator.simulator.fleet")

BOT_STATE_NAME = FLEET_FILE_NAME

#: The sim fleet file under ``get_sim_dir``, in ``bot_state.json``'s shape.
SIM_FLEET_NAME = "sim_fleet.json"

#: The ``saved_at_human`` format ``StateManager.save_state`` writes.
SAVED_AT_HUMAN_FORMAT = "%Y-%m-%d %H:%M:%S"

#: The three run modes; ``FleetSource`` holds one fleet under each name.
MODE_VALIDATION = "validation"
MODE_BACK_TEST = "back_test"
MODE_PORTFOLIO_BATTERY = "portfolio_battery"
MODES = (MODE_VALIDATION, MODE_BACK_TEST, MODE_PORTFOLIO_BATTERY)

#: The sim fleet file's key holding one entry per mode of ``MODES``.
FLEETS_KEY = "fleets"

#: The sim fleet file's key naming the mode in force, read back by ``__init__``.
MODE_KEY = "mode"

#: The key holding one mode's wire rows, the name ``bot_state.json`` uses.
WIRES_KEY = "smart_wires"

#: The key holding one mode's wire ledger rows, the name ``bot_state.json`` uses.
WIRE_LEDGERS_KEY = "smart_wire_ledgers"

#: Every name ``FleetSource`` answers. ``__getattr__`` refuses the rest.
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
    "sim_bot_for",
    "set_state",
    "write_stats",
    "remove",
    "clear",
    "stored_records",
    "stored_exchanges",
    "import_live_fleet",
    "generate_from_ytd",
    "hold_battery_fleet",
    "mode",
    "set_mode",
    "held_by_mode",
    "sim_dir",
    "sim_path",
    "save",
    "wire_rows",
    "wire_ledger_rows",
    "wire_manager",
    "hold_wire_manager",
)

LIVE_ORIGIN = "live"
YTD_ORIGIN = "ytd"
NEW_ORIGIN = "new"
BATTERY_ORIGIN = "battery"

#: The record key holding one History-seated bot's setting names under each ``SEAT_SOURCES`` source.
HISTORY_SEAT_KEY = "history_seat"
SEAT_FROM_RECORD = "from_record"
SEAT_SAVED = "saved"
SEAT_SAVED_MAJORITY = "saved_majority"
SEAT_BUILT_IN = "built_in"

#: The sources ``history_record`` names, in the order ``YtdGeneration.seat_counts`` counts them.
SEAT_SOURCES = (SEAT_FROM_RECORD, SEAT_SAVED, SEAT_SAVED_MAJORITY, SEAT_BUILT_IN)

#: The settings ``wizard_record`` writes beside ``config``; ``history_record`` names a source for each.
RECORD_SETTINGS = ("phantoms_enabled", "phantom_timeframes", "lock_candle_count")

#: The ``wizard_record`` input name of each ``RECORD_SETTINGS`` name that differs from it.
WIZARD_NAMES = {"phantoms_enabled": "enable_phantoms"}

#: Why ``create`` refuses and ``import_live_fleet`` holds nothing under ``MODE_VALIDATION``.
VALIDATION_SEAT_ONLY = (
    "Validation seats its bots from the History data alone, through Generate From YTD."
)

SCRUMMING_MODE = "scrumming"
EXTRACTOR_MODE = "extractor"

#: The characters of ``uuid4`` a live bot keeps as its ``bot_id``.
BOT_ID_LENGTH = 8

#: The ``state`` an ``ExtractorBot`` writes on a position below its entry value,
#: the one ``DRAWDOWN_STATE`` that ``POSITION_STATE_DRAWDOWN`` also reads.
EXTRACTOR_DRAWDOWN_STATE = DRAWDOWN_STATE

#: The three names ``ExtractorBot.pool_color`` answers.
POOL_GREEN = "green"
POOL_YELLOW = "yellow"
POOL_RED = "red"

#: What a live bot's ``get_status`` answers for ``auto_fire`` before its first
#: tick; a stored record holds no gate state, so every sim row reads this.
PRE_TICK_AUTO_FIRE = {
    "scrum_armed": False,
    "fold_armed": False,
    "scrum_blockers": ["pre-tick"],
    "fold_blockers": ["pre-tick"],
    "evaluated_at_tick": 0,
}

#: ``phantoms_enabled`` for a record without the key, as the restore reads it.
PHANTOMS_ENABLED_DEFAULT = True


@dataclass(frozen=True)
class SimBot:
    """One simulated bot: its ids, its symbol, the config the gates read, and
    the figures the Scrumming Bots table, the Extractor Bots table and the
    Status tab draw.

    ``chunk_size_usd``, ``chunk_size_base``, ``chunk_free_base``,
    ``n_positions_open`` and ``n_positions_drawdown`` are the Extractor's pool
    figures and stay zero on a scrumming bot.
    """

    bot_id: str
    symbol: str
    exchange_id: str
    base_currency: str
    origin: str
    target_usd: Optional[float] = None
    ta_timeframe: str = ""
    scrumming_interval_pct: float = 0.0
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
    asset_class: str = ""

    @property
    def asset(self) -> str:
        """The base of ``symbol``, the name a Stone Tablet is filed under."""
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
    """The five pool figures of an extractor record, keyed as ``SimBot`` names
    them; every figure is zero when ``config`` is not in extractor mode.

    ``extractor_state`` is what ``ExtractorBot.export_state`` wrote; a record
    holding none reads as ``ExtractorBot.__init__`` sets the chunk before a
    rate arrives, the base size and the free base both equal to the dollar
    size, with no position.
    """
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


def _sim_bot_from_record(
    bot_id: str, record: dict, origin: str = LIVE_ORIGIN
) -> Optional[SimBot]:
    """One ``SimBot`` from a stored record's ``config``, ``stats`` and saved state, None while ``config`` names no ``symbol``."""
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
    interval_pct = as_finite_float(config.get("scrumming_interval_pct"))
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
                "sim record %s stored an unusable scrum_target_mode (%r); "
                "it reads as no phase",
                bot_id,
                scrum_mode,
            )
            scrum_mode = None
    proximity_pct = as_finite_float(config.get("proximity_boost_pct"))
    strip_pct = as_finite_float(config.get("landing_strip_boost_pct"))
    return SimBot(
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
        asset_class=str(config.get("asset_class") or ""),
    )


def _held_bot(bot_id: str, record: dict) -> Optional[SimBot]:
    """One ``SimBot`` from a held record, its ``origin`` the record's own
    ``origin`` key, ``NEW_ORIGIN`` when the record carries none."""
    return _sim_bot_from_record(
        bot_id, record, origin=str(record.get("origin") or NEW_ORIGIN)
    )


def record_bot(record: Any) -> Optional[SimBot]:
    """``_held_bot`` of ``record`` under its own ``bot_id``; None where ``record`` is no dict."""
    if not isinstance(record, dict):
        return None
    return _held_bot(str(record.get("bot_id") or ""), record)


def pushed_config(
    asset: str,
    exchange_id: str,
    ta_timeframe: str,
    target_usd: float,
    base_currency: str = "USD",
) -> dict:
    """The ``create`` config for one asset a pushed candidate names.

    Both candidate shapes reduce to this, so ``symbol``, ``target_balance`` and
    ``ta_timeframe`` are spelled in one place.
    """
    base = str(asset or "").upper()
    quote = str(base_currency or "USD").upper()
    return {
        "symbol": f"{base}/{quote}",
        "target_asset": base,
        "base_currency": quote,
        "exchange_id": str(exchange_id or ""),
        "ta_timeframe": str(ta_timeframe or ""),
        "target_balance": float(target_usd),
        "mode": SCRUMMING_MODE,
    }


def wizard_record(config: dict) -> dict:
    """The stored-record shape ``get_full_state`` writes, built from the bot
    wizard's ``get_bot_config`` dict through ``bot_config_kwargs`` and
    ``make_bot_config``, with ``state_when_saved`` idle, no stats,
    ``phantoms_enabled`` from the wizard's ``enable_phantoms`` and
    ``phantom_timeframes`` from ``wizard_phantom_timeframes``.
    A ``lock_candle_count`` the wizard set is carried, clamped at 1, which is
    what ``SimBotView`` reads to build the bot's ``PhantomLock``.

    ``make_bot_config`` raises ``ValueError`` on a mode-foreign key or a bad
    shape and ``TypeError`` on a value a ``BotConfig`` field cannot hold.
    """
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


def saved_settings(record: Any) -> Optional[dict[str, Any]]:
    """Each setting a saved ``record``'s bot holds once the Simulator's copy of ``restored_config`` loads it, else None."""
    from .clone.core.settings import DEFAULT_LOCK_CANDLE_COUNT
    from .clone.trading.container.config import BotMode as CloneMode
    from .clone.trading.container.config import phantom_restore_kwargs
    from .clone.trading.container.restore import restored_config, restored_mode

    config = record.get("config") if isinstance(record, dict) else None
    if not isinstance(config, dict):
        return None
    mode = restored_mode(config)
    if mode is None:
        return None
    try:
        restored = restored_config(mode, config)
    except (ValueError, TypeError):
        return None
    held = asdict(restored)
    held["mode"] = restored.mode.value
    if mode is CloneMode.SCRUMMING:
        phantom = phantom_restore_kwargs(dict(record))
        lock_candles = phantom["lock_candle_count"]
        held["phantoms_enabled"] = phantom["enable_phantoms"]
        held["phantom_timeframes"] = list(phantom["phantom_timeframes"] or [])
        held["lock_candle_count"] = (
            DEFAULT_LOCK_CANDLE_COUNT if lock_candles is None else lock_candles
        )
    return held


def _vote_key(value: Any) -> str:
    """``value`` as key-sorted JSON, an ``int`` read as its float, one key per distinct value."""
    held = float(value) if type(value) is int else value
    return json.dumps(held, sort_keys=True, default=str)


@dataclass(frozen=True)
class SavedVote:
    """One setting across saved bots: the ``_vote_key`` keys ``tied`` at the top count, and each key's ``first`` value."""

    tied: tuple[str, ...]
    first: dict[str, Any]

    @classmethod
    def of(cls, values: Sequence[Any]) -> SavedVote:
        """The ``SavedVote`` of ``values``, read in their order."""
        counts: dict[str, int] = {}
        first: dict[str, Any] = {}
        for value in values:
            key = _vote_key(value)
            counts[key] = counts.get(key, 0) + 1
            first.setdefault(key, value)
        top = max(counts.values(), default=0)
        return cls(tuple(key for key, count in counts.items() if count == top), first)

    def winner(self, default: Any) -> Any:
        """The value most saved bots hold; ``default`` with no value or a tie holding it, else the tied value read first."""
        if not self.tied:
            return default
        if len(self.tied) > 1 and _vote_key(default) in self.tied:
            return default
        return self.first[self.tied[0]]


@dataclass(frozen=True)
class SavedFleet:
    """One read of the saved fleet file: each ``saved_settings`` and settings history by ``bot_id``, and per kind each ``SavedVote``."""

    held: dict[str, dict[str, Any]]
    votes: dict[str, dict[str, SavedVote]]
    histories: dict[str, list]


def read_saved_fleet(records: dict[str, dict]) -> SavedFleet:
    """The ``SavedFleet`` of ``records``, a ``FleetSource.stored_records`` map, keeping each record ``saved_settings`` loads."""
    from .clone.trading.container.fleet_changes import SETTINGS_HISTORY_KEY

    held = {
        bot_id: settings
        for bot_id, record in records.items()
        if (settings := saved_settings(record)) is not None
    }
    histories = {
        bot_id: list(record[SETTINGS_HISTORY_KEY])
        for bot_id, record in records.items()
        if bot_id in held and isinstance(record.get(SETTINGS_HISTORY_KEY), list)
    }
    kinds: dict[str, list[dict[str, Any]]] = {}
    for settings in held.values():
        kinds.setdefault(str(settings["mode"]), []).append(settings)
    votes = {
        kind: {
            name: SavedVote.of([one[name] for one in bots if name in one])
            for name in dict.fromkeys(name for one in bots for name in one)
        }
        for kind, bots in kinds.items()
    }
    return SavedFleet(held=held, votes=votes, histories=histories)


def history_record(bot: RecordedBot, saved: SavedFleet) -> dict:
    """``wizard_record`` of ``bot.settings`` and ``saved`` for the rest, its own id, its saved settings history, ``HISTORY_SEAT_KEY`` naming each source."""
    from .clone.trading.container.fleet_changes import SETTINGS_HISTORY_KEY

    from_record = {name: field for name, _value, field in bot.settings}
    recorded = {name: value for name, value, _field in bot.settings}
    bare = wizard_record(recorded)
    kind = str(bare["config"]["mode"])
    own = saved.held.get(bot.bot_id)
    if own is not None and own.get("mode") != kind:
        own = None
    votes = saved.votes.get(kind, {})
    taken: dict[str, Any] = {}
    named: dict[str, list[str]] = {
        SEAT_SAVED: [],
        SEAT_SAVED_MAJORITY: [],
        SEAT_BUILT_IN: [],
    }
    for name in (*bare["config"], *RECORD_SETTINGS):
        if name in from_record:
            continue
        if own is not None and name in own:
            taken[name] = own[name]
            named[SEAT_SAVED].append(name)
        elif name in votes:
            default = bare["config"][name] if name in bare["config"] else bare.get(name)
            taken[name] = votes[name].winner(default)
            named[SEAT_SAVED_MAJORITY].append(name)
        else:
            named[SEAT_BUILT_IN].append(name)
    record = wizard_record(
        {
            **{WIZARD_NAMES.get(name, name): value for name, value in taken.items()},
            **recorded,
        }
    )
    record["bot_id"] = bot.bot_id
    record["origin"] = YTD_ORIGIN
    if own is not None and bot.bot_id in saved.histories:
        record[SETTINGS_HISTORY_KEY] = copy.deepcopy(saved.histories[bot.bot_id])
    held = {*record["config"], *(key for key in RECORD_SETTINGS if key in record)}
    record[HISTORY_SEAT_KEY] = {
        SEAT_FROM_RECORD: from_record,
        **{
            source: sorted(name for name in names if name in held)
            for source, names in named.items()
        },
    }
    return record


def _seated_elsewhere(record: Any, exchange_id: str) -> bool:
    """True for a ``HISTORY_SEAT_KEY`` record whose ``config.exchange_id`` is not ``exchange_id``."""
    if not isinstance(record, dict) or HISTORY_SEAT_KEY not in record:
        return False
    config = record.get("config")
    held = config.get("exchange_id") if isinstance(config, dict) else None
    return str(held or "") != exchange_id


def battery_record(bot: SimBot) -> dict:
    """The stored-record shape for one generated Battery bot: ``wizard_record``
    over its exchange, quote, base, symbol, ``target_usd``, ``ta_timeframe``
    and ``scrumming_interval_pct``, ``bot_id`` its own and ``origin``
    ``BATTERY_ORIGIN``."""
    record = wizard_record(
        {
            "exchange_id": bot.exchange_id,
            "base_currency": bot.base_currency,
            "target_asset": bot.asset,
            "symbol": bot.symbol,
            "target_balance": float(bot.target_usd or 0.0),
            "ta_timeframe": bot.ta_timeframe,
            "scrumming_interval_pct": float(bot.scrumming_interval_pct),
        }
    )
    record["bot_id"] = bot.bot_id
    record["origin"] = BATTERY_ORIGIN
    return record


@dataclass(frozen=True)
class YtdGeneration:
    """What one ``generate_from_ytd`` held, read and left out; ``seat_counts`` counts its seated settings per ``SEAT_SOURCES`` source."""

    bots: tuple[SimBot, ...] = ()
    files_read: int = 0
    missing: tuple[HistoryMarket, ...] = ()
    files: tuple[str, ...] = ()
    trades_read: int = 0
    seat_counts: tuple[tuple[str, int], ...] = ()
    kindless: tuple[str, ...] = ()
    unbooked: tuple[str, ...] = ()


def _extractor_status(bot: SimBot) -> dict:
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


def row_status(bot: SimBot) -> dict:
    """``bot`` as the status dict a live bot's ``get_status`` answers, in the
    keys the Scrumming Bots table, the Extractor Bots table and the Status tab
    read; an extractor's carries ``_extractor_status`` over the base keys.

    ``armed_action``, ``position_ceiling_usd``, ``ceiling_ratio`` and
    ``fold_size_taper`` are runtime values a stored record does not hold; they
    read as they do on a live bot before its first tick.
    """
    status = {
        "bot_id": bot.bot_id,
        "state": bot.state,
        "exchange": bot.exchange_id,
        "symbol": bot.symbol,
        "asset_class": bot.asset_class,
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
        "quote_to_usd": float(bot.quote_to_usd or 1.0),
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


def aggregate_stats(bots: Sequence[SimBot], budget_usd: Optional[float] = None) -> dict:
    """The header strip's figures over ``bots``, keyed as
    ``FleetAggregationMixin.get_aggregate_stats`` keys the live fleet's and
    summed by its arithmetic: the wallet is ``budget_usd`` when a run names one
    and the largest ``cash_balance_usd`` otherwise, a position is ``priced_usd``
    of ``holdings``, ``current_price`` and ``quote_rate`` when each is
    positive and ``position_value_usd`` otherwise, maturity is read only where
    ``exchange_data_fresh_ts`` is positive, and each YTD sum falls back to the
    lifetime sum at zero. The AMMO total and the two territory counts are
    ``fleet_ammo`` over one reading per bot, the same call the live aggregate
    publishes them from."""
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
    if budget_usd is not None:
        wallet_cash_usd = float(budget_usd)
    ammo = fleet_ammo(ammo_readings)
    from ..trading.tranche_budget import log_unread_change

    tranches = fleet_tranche_budget(bot.tranche_budget for bot in bots)
    log_unread_change("Simulator", tranches)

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


#: The header strip's figures for a fleet holding no bot, ``aggregate_stats``
#: over none.
EMPTY_AGGREGATE = aggregate_stats(())


def loaded_idle(record: dict) -> dict:
    """``record`` with its ``state_when_saved`` written ``BotState.IDLE``, as
    ``restore_bots_from_state`` recreates every persisted bot in IDLE until
    the operator starts it; a loaded bot never reads ``running`` with no run."""
    record["state_when_saved"] = BotState.IDLE.value
    return record


def _records_of(stored: dict, path: Path, mode: str) -> dict[str, dict]:
    """The records of one ``bots`` map ``stored`` under ``mode``, by
    ``bot_id``, each read as ``loaded_idle``; a record that names no symbol is
    kept and named in one warning line with ``path``."""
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
            "sim fleet file %s, %s fleet: %d record(s) name no symbol "
            "and are not drawn: %s",
            path,
            mode,
            len(unread),
            ", ".join(unread),
        )
    return records


def _empty_fleets() -> dict[str, dict[str, dict]]:
    """One empty records map per mode of ``MODES``."""
    return {mode: {} for mode in MODES}


def _empty_wire_rows() -> dict[str, list[dict]]:
    """One empty row list per mode of ``MODES``."""
    return {mode: [] for mode in MODES}


def _rows_under(entry: Any, key: str) -> list[dict]:
    """The dict rows ``entry`` holds under ``key``, or an empty list."""
    if not isinstance(entry, dict):
        return []
    stored = entry.get(key)
    if not isinstance(stored, list):
        return []
    return [dict(one) for one in stored if isinstance(one, dict)]


def _read_sim_wires(path: Path) -> tuple[dict[str, list[dict]], dict[str, list[dict]]]:
    """One ``WIRES_KEY`` list and one ``WIRE_LEDGERS_KEY`` list per mode of
    ``MODES`` from the sim fleet file at ``path``.

    A file that is absent, unreadable, malformed or carries neither key answers
    empty lists under every mode of ``MODES``.
    """
    wires = _empty_wire_rows()
    ledgers = _empty_wire_rows()
    if not path.exists():
        return wires, ledgers
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return wires, ledgers
    if not isinstance(loaded, dict):
        return wires, ledgers
    stored_fleets = loaded.get(FLEETS_KEY)
    if not isinstance(stored_fleets, dict):
        return wires, ledgers
    for mode in MODES:
        entry = stored_fleets.get(mode)
        wires[mode] = _rows_under(entry, WIRES_KEY)
        ledgers[mode] = _rows_under(entry, WIRE_LEDGERS_KEY)
    return wires, ledgers


def _read_sim_mode(path: Path) -> str:
    """The mode named under ``MODE_KEY`` in the sim fleet file at ``path``.

    An absent, unreadable, malformed or unrecognised name answers ``MODES[0]``,
    and an unrecognised one is named in one warning line.
    """
    if not path.exists():
        return MODES[0]
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return MODES[0]
    if not isinstance(loaded, dict):
        return MODES[0]
    named = loaded.get(MODE_KEY)
    if named is None:
        return MODES[0]
    if named in MODES:
        return str(named)
    logger.warning(
        "sim fleet file %s names mode %r outside %s; %s is in force",
        path,
        named,
        MODES,
        MODES[0],
    )
    return MODES[0]


def _read_sim_records(path: Path) -> dict[str, dict[str, dict]]:
    """One ``bots`` map per mode of ``MODES`` from the sim fleet file at
    ``path``: each mode's entry under ``FLEETS_KEY``, a mode name outside
    ``MODES`` not read and named in one warning line, and a file holding one
    ``bots`` map at the top read as the ``MODE_VALIDATION`` fleet. An absent
    or empty file answers three empty maps and logs nothing, and a file of
    neither shape logs one warning naming ``path`` and answers the same."""
    fleets = _empty_fleets()
    if not path.exists():
        return fleets
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        logger.warning("sim fleet file %s unreadable: %s", path, exc)
        return fleets
    if not text.strip():
        return fleets
    try:
        loaded = json.loads(text)
    except json.JSONDecodeError as exc:
        logger.warning("sim fleet file %s malformed: %s", path, exc)
        return fleets
    if not isinstance(loaded, dict):
        logger.warning("sim fleet file %s malformed: no bots object", path)
        return fleets
    stored_fleets = loaded.get(FLEETS_KEY)
    if isinstance(stored_fleets, dict):
        unknown = [str(name) for name in stored_fleets if name not in MODES]
        if unknown:
            logger.warning(
                "sim fleet file %s names %d mode(s) outside %s and does not "
                "read them: %s",
                path,
                len(unknown),
                MODES,
                ", ".join(unknown),
            )
        for mode in MODES:
            entry = stored_fleets.get(mode)
            if entry is None:
                continue
            stored = entry.get("bots") if isinstance(entry, dict) else None
            if not isinstance(stored, dict):
                logger.warning(
                    "sim fleet file %s malformed: no bots object under %s",
                    path,
                    mode,
                )
                continue
            fleets[mode] = _records_of(stored, path, mode)
        return fleets
    stored = loaded.get("bots")
    if not isinstance(stored, dict):
        logger.warning("sim fleet file %s malformed: no bots object", path)
        return fleets
    fleets[MODE_VALIDATION] = _records_of(stored, path, MODE_VALIDATION)
    logger.info(
        "sim fleet file %s holds one fleet; read as the %s fleet",
        path,
        MODE_VALIDATION,
    )
    return fleets


def _seated_only(records: dict[str, dict], path: Path) -> dict[str, dict]:
    """The records of ``records`` holding ``HISTORY_SEAT_KEY``; one warning line names every other ``bot_id``."""
    kept = {bot_id: one for bot_id, one in records.items() if HISTORY_SEAT_KEY in one}
    dropped = sorted(set(records) - set(kept))
    if dropped:
        logger.warning(
            "sim fleet file %s, %s fleet: %d record(s) the History data did not "
            "seat are not held: %s",
            path,
            MODE_VALIDATION,
            len(dropped),
            ", ".join(dropped),
        )
    return kept


class FleetSource:
    """The records the sim fleet file holds, one fleet per mode of ``MODES``
    as ``SimBot`` records, and the read of ``bot_state.json`` that
    ``import_live_fleet`` copies them from and ``generate_from_ytd`` seats
    settings from; every act and reader works on the fleet of ``mode``."""

    def __init__(
        self, root: Optional[Path] = None, sim_dir: Optional[Path] = None
    ) -> None:
        """Read the sim fleet file from ``sim_dir``, or from ``get_sim_dir``
        when it is None, with the mode it names under ``MODE_KEY`` in force;
        the fleet file ``resolve_fleet_path`` names for ``root`` is read on
        ``stored_records`` alone."""
        self._fleet_path = resolve_fleet_path(root)
        self._sim_dir = Path(sim_dir) if sim_dir is not None else get_sim_dir()
        self._mode: str = _read_sim_mode(self.sim_path())
        self._fleets: dict[str, dict[str, dict]] = _read_sim_records(self.sim_path())
        self._fleets[MODE_VALIDATION] = _seated_only(
            self._fleets[MODE_VALIDATION], self.sim_path()
        )
        self._wires, self._wire_ledgers = _read_sim_wires(self.sim_path())
        self.on_held: Any = None

    def note_held(self, line: str) -> None:
        """Log ``line`` and hand it to ``on_held``, the tab's pop-up, where one is set."""
        logger.warning(line)
        if self.on_held is not None:
            self.on_held(line)

    def _mode_bots(self, mode: str) -> list[SimBot]:
        """Every record of ``mode``'s fleet that draws as a ``SimBot``."""
        return [
            bot
            for bot_id, record in self._fleets.get(mode, {}).items()
            if (bot := _held_bot(bot_id, record)) is not None
        ]

    def held_lines(self, bots: Sequence[Any], path: str, mode: str = "") -> list[str]:
        """The noted ``refusal_line`` of each of ``bots`` whose coin ``running_holder`` finds running in ``mode``'s fleet, else the fleet in force."""
        from ..trading.coin_holder import refusal_line, running_holder

        fleet = self._mode_bots(mode or self._mode)
        lines: list[str] = []
        for bot in bots:
            holder = running_holder(fleet, bot)
            if holder is not None:
                lines.append(refusal_line(path, bot, holder))
                self.note_held(lines[-1])
        return lines

    def held_line(self, path: str, bot: Any) -> str:
        """``held_lines`` for one ``bot`` in the fleet in force, or empty."""
        lines = self.held_lines([bot], path)
        return lines[0] if lines else ""

    def seated(self, bots: Sequence[SimBot], path: str) -> list[SimBot]:
        """``bots`` less each one ``split_starts`` refuses against the fleet in force, each refusal noted under ``path``."""
        from ..trading.coin_holder import refusal_line, split_starts

        kept, refused = split_starts(self.bots(), bots)
        for bot, holder in refused:
            self.note_held(refusal_line(path, bot, holder))
        return kept

    @property
    def _records(self) -> dict[str, dict]:
        """The records map of the fleet in force, ``_fleets`` under ``_mode``."""
        return self._fleets[self._mode]

    def mode(self) -> str:
        """The run mode in force, one of ``MODES``."""
        return self._mode

    def set_mode(self, mode: str) -> str:
        """Make ``mode`` the fleet every reader and act works on; a name
        outside ``MODES`` changes nothing. Answers the mode in force."""
        if mode in MODES:
            self._mode = str(mode)
        return self._mode

    def held_by_mode(self) -> dict[str, dict]:
        """Per mode of ``MODES``, ``held`` (how many records draw as a
        ``SimBot``) and ``venues`` (their distinct ``exchange_id`` values,
        sorted)."""
        out: dict[str, dict] = {}
        for mode, records in self._fleets.items():
            bots = [
                bot
                for bot_id, record in records.items()
                if (bot := _held_bot(bot_id, record)) is not None
            ]
            out[mode] = {
                "held": len(bots),
                "venues": sorted({bot.exchange_id for bot in bots if bot.exchange_id}),
            }
        return out

    def root(self) -> Path:
        """The directory holding the ``bot_state.json`` this source reads."""
        return self._fleet_path.parent

    def path(self) -> Path:
        """The ``bot_state.json`` file itself."""
        return self._fleet_path

    def sim_dir(self) -> Path:
        """The directory holding the sim fleet file, ``get_sim_dir`` by default."""
        return self._sim_dir

    def sim_path(self) -> Path:
        """The sim fleet file, ``SIM_FLEET_NAME`` under ``sim_dir``."""
        return self._sim_dir / SIM_FLEET_NAME

    def _state(self) -> dict:
        from ..core.state_manager import (
            FLEET_SEALED_NOTE,
            fleet_sealed,
            load_state_file,
        )

        path = self.path()
        if not path.exists():
            return {}
        try:
            loaded = load_state_file(path)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("fleet_source: %s unreadable: %s", path.name, exc)
            return {}
        if fleet_sealed(loaded):
            logger.warning("fleet_source: %s", FLEET_SEALED_NOTE)
            return {}
        return loaded if isinstance(loaded, dict) else {}

    def saved_at(self) -> str:
        """The ``saved_at_human`` stamp the live process last wrote."""
        return str(self._state().get("saved_at_human") or "")

    def bots(self) -> list[SimBot]:
        """Every held record as a ``SimBot``, by exchange_id then symbol then
        bot_id; a record read from ``bot_state.json`` is not held until
        ``import_live_fleet`` copies it."""
        out: list[SimBot] = []
        for bot_id, record in self._records.items():
            bot = _held_bot(bot_id, record)
            if bot is not None:
                out.append(bot)
        return sorted(out, key=lambda one: (one.exchange_id, one.symbol, one.bot_id))

    def stored_records(self) -> dict[str, dict]:
        """The ``bots`` map of ``bot_state.json`` as it lies on disk, by
        ``bot_id``, each a copy; the one read of that file with a caller."""
        stored = self._state().get("bots")
        if not isinstance(stored, dict):
            return {}
        return {
            str(bot_id): copy.deepcopy(record)
            for bot_id, record in stored.items()
            if bot_id and isinstance(record, dict)
        }

    def stored_exchanges(self) -> list[str]:
        """Every distinct ``exchange_id`` the bots in ``bot_state.json`` name,
        sorted; the options ``exchange_choice`` takes for Import Live Fleet."""
        return sorted({bot.exchange_id for bot in live_fleet(self) if bot.exchange_id})

    def import_live_fleet(self, exchange_id: str) -> list[SimBot]:
        """Copy ``bot_state.json`` bots on ``exchange_id`` in as ``loaded_idle`` ``LIVE_ORIGIN`` records; none under ``MODE_VALIDATION``.

        A bot whose coin ``held_line`` finds running in this mode's fleet is left out.
        """
        from ..trading.coin_holder import IMPORT_LIVE_FLEET_PATH

        wanted = str(exchange_id or "")
        if self._mode == MODE_VALIDATION:
            logger.warning("Import Live Fleet held no bot: %s", VALIDATION_SEAT_ONLY)
            return []
        if not wanted:
            return []
        imported: list[SimBot] = []
        for bot_id, record in self.stored_records().items():
            bot = _sim_bot_from_record(bot_id, record, origin=LIVE_ORIGIN)
            if bot is None or bot.exchange_id != wanted:
                continue
            if self.held_line(IMPORT_LIVE_FLEET_PATH, bot):
                continue
            record["bot_id"] = bot_id
            record["origin"] = LIVE_ORIGIN
            self._records[bot_id] = loaded_idle(record)
            imported.append(_held_bot(bot_id, record) or bot)
        return sorted(imported, key=lambda one: (one.symbol, one.bot_id))

    def generate_from_ytd(self, source: Any, exchange_id: str) -> YtdGeneration:
        """Hold ``history_record`` over one ``read_saved_fleet`` for each bot ``source.recorded_bots`` reads on ``exchange_id``, keeping ``_seated_elsewhere`` others.

        A bot whose coin ``held_line`` finds running in this mode's fleet is left out.
        """
        from ..trading.coin_holder import GENERATE_FROM_YTD_PATH

        wanted = str(exchange_id or "")
        if not wanted:
            return YtdGeneration()
        read = source.recorded_bots(wanted)
        saved = read_saved_fleet(self.stored_records())
        records = self._records
        if self._mode == MODE_VALIDATION:
            records = {
                bot_id: record
                for bot_id, record in records.items()
                if _seated_elsewhere(record, wanted)
            }
            self._fleets[self._mode] = records
        held: list[SimBot] = []
        seat_counts = dict.fromkeys(SEAT_SOURCES, 0)
        for bot in read.bots:
            record = history_record(bot, saved)
            made = _held_bot(bot.bot_id, record)
            if made is not None and self.held_line(GENERATE_FROM_YTD_PATH, made):
                continue
            records[bot.bot_id] = record
            for source_name in SEAT_SOURCES:
                seat_counts[source_name] += len(record[HISTORY_SEAT_KEY][source_name])
            if made is not None:
                held.append(made)
        return YtdGeneration(
            bots=tuple(sorted(held, key=lambda one: (one.symbol, one.bot_id))),
            files_read=len(read.files),
            missing=tuple(read.unread),
            files=tuple(sorted(read.files)),
            trades_read=int(read.fills),
            seat_counts=tuple(seat_counts.items()),
            kindless=tuple(read.kindless),
            unbooked=tuple(read.unbooked),
        )

    def hold_battery_fleet(self, bots: Sequence[SimBot]) -> list[SimBot]:
        """Make ``bots`` the held fleet of the mode in force: a bot already
        held under its ``bot_id`` on the same symbol, exchange and
        ``target_usd`` keeps its record, every other is held as
        ``battery_record``, and every held record outside ``bots`` is dropped;
        answers the ``SimBot`` of each record held, by exchange then symbol
        then id. The sim fleet file takes them on the next ``save``."""
        kept: dict[str, dict] = {}
        for bot in bots:
            record = self._records.get(bot.bot_id)
            held = _held_bot(bot.bot_id, record) if isinstance(record, dict) else None
            same = (
                held is not None
                and held.symbol == bot.symbol
                and held.exchange_id == bot.exchange_id
                and held.target_usd == bot.target_usd
            )
            kept[bot.bot_id] = (
                record if same and record is not None else battery_record(bot)
            )
        self._fleets[self._mode] = kept
        return self.bots()

    def create(self, config: dict, path: str = "") -> SimBot:
        """Hold ``wizard_record`` of ``config`` under a ``uuid4`` ``bot_id``; under ``MODE_VALIDATION`` raise ``ValueError`` naming ``VALIDATION_SEAT_ONLY``.

        Raises ``CoinHeld`` when ``held_line`` under ``path``, else ``CREATE_BOT_PATH``, refuses the bot.
        """
        from ..trading.coin_holder import CREATE_BOT_PATH, CoinHeld

        if self._mode == MODE_VALIDATION:
            raise ValueError(VALIDATION_SEAT_ONLY)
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

    def sim_bot_for(self, bot_id: str) -> Optional[SimBot]:
        """The ``SimBot`` of the held record under ``bot_id``, or None; a
        record in ``bot_state.json`` that ``import_live_fleet`` has not copied
        is not held and answers None."""
        record = self._records.get(str(bot_id))
        if not isinstance(record, dict):
            return None
        return _held_bot(str(bot_id), record)

    def set_state(self, bot_id: str, state: str, clear_error: bool = False) -> str:
        """Write ``state`` into the held record's ``state_when_saved`` and answer
        it; ``clear_error`` empties ``stats.last_error`` and zeroes
        ``stats.consecutive_errors``, as ``BotContainer.start`` does before it
        moves the state. Raises ``KeyError`` when no record is held under
        ``bot_id``."""
        wanted = str(bot_id)
        record = self._records.get(wanted)
        if not isinstance(record, dict):
            raise KeyError(f"no sim record is held under {wanted!r}")
        record["state_when_saved"] = str(state)
        if clear_error:
            stats = record.get("stats")
            if not isinstance(stats, dict):
                stats = {}
                record["stats"] = stats
            stats["last_error"] = ""
            stats["consecutive_errors"] = 0
        return str(state)

    def write_stats(
        self,
        bot_id: str,
        stats: Optional[dict] = None,
        scrumming_state: Optional[dict] = None,
        state: str = "",
        extractor_state: Optional[dict] = None,
    ) -> dict:
        """Write a run's figures into the held record under ``bot_id``:
        ``stats`` merged into the record's ``stats``, ``scrumming_state`` into
        its ``scrumming_state``, ``extractor_state`` into its
        ``extractor_state``, and ``state`` into ``state_when_saved`` when
        given, so ``bots`` and ``statuses`` read them on the next draw.
        Answers the keys written per part. Raises ``KeyError`` when no record
        is held under ``bot_id``."""
        wanted = str(bot_id)
        record = self._records.get(wanted)
        if not isinstance(record, dict):
            raise KeyError(f"no sim record is held under {wanted!r}")
        written: dict[str, list[str]] = {
            "stats": [],
            "scrumming_state": [],
            "extractor_state": [],
            "state": [],
        }
        for part, fields in (
            ("stats", stats),
            ("scrumming_state", scrumming_state),
            ("extractor_state", extractor_state),
        ):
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
        """Drop the held record under ``bot_id``; answers whether one was held.
        The sim fleet file loses it on the next ``save``."""
        return self._records.pop(str(bot_id), None) is not None

    def clear(self) -> int:
        """Drop every held record of the mode in force, on every exchange;
        answers how many were held. The sim fleet file loses them on the next
        ``save``."""
        count = len(self._records)
        self._fleets[self._mode] = {}
        self._wires[self._mode] = []
        self._wire_ledgers[self._mode] = []
        return count

    def wire_rows(self) -> list[dict]:
        """The ``WIRES_KEY`` rows of the mode in force, each a copy."""
        return [dict(one) for one in self._wires[self._mode]]

    def wire_ledger_rows(self) -> list[dict]:
        """The ``WIRE_LEDGERS_KEY`` rows of the mode in force, each a copy."""
        return [dict(one) for one in self._wire_ledgers[self._mode]]

    def wire_manager(self) -> SimWireManager:
        """A ``SimWireManager`` holding the mode in force's wire rows and
        ledger rows, through ``import_wires`` and ``import_ledgers``."""
        manager = SimWireManager()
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

    def hold_wire_manager(self, manager: SimWireManager) -> dict[str, int]:
        """Take ``manager``'s ``export_wires`` and ``export_ledgers`` onto the
        mode in force and answer how many rows of each were held.

        The sim fleet file carries them on the next ``save``, under
        ``WIRES_KEY`` and ``WIRE_LEDGERS_KEY`` of this mode's entry.
        """
        wires = list(manager.export_wires())
        ledgers = list(manager.export_ledgers())
        self._wires[self._mode] = wires
        self._wire_ledgers[self._mode] = ledgers
        return {"wires": len(wires), "ledgers": len(ledgers)}

    def save(self) -> Optional[Path]:
        """Write every mode's held records to ``sim_path`` through
        ``atomic_write_json``: ``saved_at``, ``saved_at_human``, ``bot_count``
        summed over ``MODES``, ``MODE_KEY`` naming the mode in force, and
        ``FLEETS_KEY`` holding one entry per mode
        under the keys ``StateManager.save_state`` writes, ``saved_at``,
        ``saved_at_human``, ``bot_count``, ``bots``, ``WIRES_KEY`` and
        ``WIRE_LEDGERS_KEY``; answers the path, or None when the write
        fails."""
        saved_at = time.time()
        saved_at_human = datetime.now().strftime(SAVED_AT_HUMAN_FORMAT)
        payload = {
            "saved_at": saved_at,
            "saved_at_human": saved_at_human,
            "bot_count": sum(len(records) for records in self._fleets.values()),
            MODE_KEY: self._mode,
            FLEETS_KEY: {
                mode: {
                    "saved_at": saved_at,
                    "saved_at_human": saved_at_human,
                    "bot_count": len(records),
                    "bots": dict(records),
                    WIRES_KEY: [dict(one) for one in self._wires[mode]],
                    WIRE_LEDGERS_KEY: [dict(one) for one in self._wire_ledgers[mode]],
                }
                for mode, records in self._fleets.items()
            },
        }
        path = self.sim_path()
        try:
            atomic_write_json(path, payload, indent=2, default=str)
        except (OSError, TypeError, ValueError) as exc:
            logger.error("sim fleet save failed: %s: %s", path, exc)
            return None
        logger.info(
            "sim fleet saved to %s: %s",
            path,
            ", ".join(
                f"{mode} {len(records)}" for mode, records in self._fleets.items()
            ),
        )
        return path

    def bot_for(self, bot_id: str) -> Optional[SimBot]:
        """The ``SimBot`` whose ``bot_id`` is ``bot_id``, or None."""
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
        """Every distinct ``exchange_id`` the held bots name, sorted; empty
        until a way in has loaded a fleet."""
        return sorted({bot.exchange_id for bot in self.bots() if bot.exchange_id})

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
            f"FleetSource answers {READ_NAMES} and cannot {name!r}. "
            "The Simulator receives and asks; it sends nothing."
        )


def exchange_choice(exchanges: list[str], chosen: str = "") -> dict:
    """Whether the operator must pick an exchange, and which one is in force.

    ``prompt`` is True while more than one exchange is active and ``chosen``
    names none of them.
    """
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


def live_fleet(source: FleetSource, exchange_id: str = "") -> list[SimBot]:
    """One ``SimBot`` per stored bot in ``source.stored_records()``, with
    ``LIVE_ORIGIN``, narrowed to ``exchange_id`` when given, by exchange_id
    then symbol then bot_id."""
    out: list[SimBot] = []
    for bot_id, record in source.stored_records().items():
        bot = _sim_bot_from_record(bot_id, record, origin=LIVE_ORIGIN)
        if bot is None or (exchange_id and bot.exchange_id != exchange_id):
            continue
        out.append(bot)
    return sorted(out, key=lambda one: (one.exchange_id, one.symbol, one.bot_id))


__all__ = [
    "BATTERY_ORIGIN",
    "BOT_ID_LENGTH",
    "BOT_STATE_NAME",
    "EMPTY_AGGREGATE",
    "EXTRACTOR_DRAWDOWN_STATE",
    "EXTRACTOR_MODE",
    "FLEETS_KEY",
    "HISTORY_SEAT_KEY",
    "LIVE_ORIGIN",
    "MODES",
    "MODE_BACK_TEST",
    "MODE_KEY",
    "MODE_PORTFOLIO_BATTERY",
    "MODE_VALIDATION",
    "NEW_ORIGIN",
    "PHANTOMS_ENABLED_DEFAULT",
    "POOL_GREEN",
    "POOL_RED",
    "POOL_YELLOW",
    "PRE_TICK_AUTO_FIRE",
    "READ_NAMES",
    "SAVED_AT_HUMAN_FORMAT",
    "SCRUMMING_MODE",
    "SEAT_BUILT_IN",
    "SEAT_FROM_RECORD",
    "SEAT_SAVED",
    "SEAT_SAVED_MAJORITY",
    "SEAT_SOURCES",
    "SIM_FLEET_NAME",
    "VALIDATION_SEAT_ONLY",
    "WIRES_KEY",
    "WIRE_LEDGERS_KEY",
    "YTD_ORIGIN",
    "FleetSource",
    "SavedFleet",
    "SavedVote",
    "SendRefused",
    "SimBot",
    "YtdGeneration",
    "aggregate_stats",
    "battery_record",
    "exchange_choice",
    "extractor_pool_color",
    "history_record",
    "live_fleet",
    "loaded_idle",
    "pushed_config",
    "read_saved_fleet",
    "row_status",
    "saved_settings",
    "wizard_phantom_timeframes",
    "wizard_record",
]
