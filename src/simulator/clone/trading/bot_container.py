"""
# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
``BotContainer`` runs one bot's asyncio tick loop; ``BotManager``
registers the containers and drives start, stop, pause and resume.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import math
from src.simulator.clone.bubble import clock_time as time
from src.simulator.clone.bubble import run_ids as uuid
import weakref
from dataclasses import replace
from functools import partial
from typing import Any, Awaitable, Callable, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.emit_contracts import TargetGrowth
    from ..exchange.base import (
        ExchangeInterface,
        MarketRules,
        Order,
        OrderSide,
        OrderType,
        Ticker,
    )
    from .scrumming.sizing import QuoteRate

from ..core.emit_contracts import FILL_BUY, FILL_TOPIC, TRADE_TYPES, SettledFill
from ..core.event_bus import get_event_bus
from ..core.price_age import PriceRead, ReadMoment
from ..exchange.base import OrderRefused, OrderStatus, order_turn
from ..exchange.history_store import DUST_UNITS
from ..exchange.timeframes import ALL_TIMEFRAMES
from .container import (
    BotRegistryMixin,
    FleetAggregationMixin,
    StateRestoreMixin,
)
from .container.config import (
    DESPAWN_MAX_DAYS,
    DESPAWN_PREVIEW_WINDOWS,
    DETONATION_CONFIDENCE_MIN_DEFAULT,
    DOLLAR_PEGGED_CURRENCIES,
    EXPIRY_CLOSE_ACTIONS,
    EXPIRY_CLOSE_FINISH_LADDER,
    EXPIRY_CLOSE_SELL_ALL,
    EXPIRY_HORIZON_DAYS_DEFAULT,
    EXPIRY_LEAD_ABSOLUTE,
    EXPIRY_LEAD_DAYS_DEFAULT,
    EXPIRY_LEAD_FRACTION,
    EXPIRY_LEAD_FRACTION_DEFAULT,
    EXPIRY_LEAD_MODES,
    FIRE_NEEDS_A_TICK,
    HOLD_PASSED,
    LIVE_FLEET_STATES,
    PRESS_AGAIN,
    STACK_MODE_DEFAULT,
    BotConfig,
    BotMode,
    BotState,
    BotStats,
    _BOT_CONFIG_EXTRACTOR_ONLY_FIELDS,
    _BOT_CONFIG_SCRUMMING_ONLY_FIELDS,
    _BOT_CONFIG_SHARED_FIELDS,
    _DEPRECATED_KWARGS,
    _sanitize_deprecated_kwargs,
    as_finite_float,
    bot_config_kwargs,
    ceiling_multiple,
    despawn_preview,
    despawn_threshold_days,
    expiry_close_decision,
    fleet_takes,
    make_bot_config,
    phantom_init_kwargs,
    whole_position_units,
    whole_unit_opening_units,
)
from .container.order_watch import OrderWatch

logger = logging.getLogger("acervator.bot")

#: Shortest rest ``_refresh_exchange`` takes after a turn that overran its period.
REFRESH_MIN_SLEEP_S = 0.1

#: Units below which an unfilled remainder or a newly filled piece counts as none, ``history_store.DUST_UNITS``.
FILL_DUST_UNITS = DUST_UNITS

#: Times ``_read_settled_order`` re-reads an order the venue has not settled.
SETTLE_REREADS = 3

#: Seconds ``BotContainer._read_settled_order`` waits before each re-read.
SETTLE_REREAD_DELAY_S = 0.2

#: Sent orders whose placement facts ``BotContainer._order_facts`` keeps, the newest kept.
ORDER_FACTS_HELD = 16

#: ``OrderStatus`` values after which the venue fills nothing more of an order.
CLOSED_ORDER_STATUSES = frozenset(
    {OrderStatus.FILLED.value, OrderStatus.CANCELLED.value, OrderStatus.FAILED.value}
)

#: The ``side`` a ``_resting_orders`` buy record carries.
RESTING_BUY = "buy"

#: The ``side`` values a ``_resting_orders`` record carries.
RESTING_SIDES = (RESTING_BUY, "sell")

#: The ``CircuitBreakerMixin.reset_circuit_breaker`` scope that clears both breakers.
RESET_ALL_SCOPE = "all"

#: What ``PriceRead.what`` calls the price of the market a decision is on.
MARKET_PRICE = "the price"

#: ``BotContainer._get_ohlcv`` as a callable: symbol, timeframe, row count and a keyword ``since`` to candles.
CandleRead = Callable[..., Awaitable[list]]


class HeldOrderUnread(RuntimeError):
    """``_reconcile_resting_orders`` raises this after booking, naming the held orders the venue left unread."""


def order_status_text(order: object) -> str:
    """The lower-case status text ``order`` carries, read off an ``OrderStatus`` or a
    string.
    """
    status = getattr(order, "status", None)
    return str(getattr(status, "value", status) or "").strip().lower()


def finite_reading(value: Any) -> float:
    """``value`` as a float, 0.0 when it is absent or not a finite number."""
    try:
        reading = float(value or 0)
    except (TypeError, ValueError):
        return 0.0
    return reading if math.isfinite(reading) else 0.0


def order_filled_and_average(order: object) -> tuple[float, float]:
    """``order``'s ``filled`` count and ``average`` price, each read through
    ``finite_reading``.
    """
    return (
        finite_reading(getattr(order, "filled", 0)),
        finite_reading(getattr(order, "average", 0)),
    )


def resting_piece(record: dict, body: object) -> tuple[float, float, float, float]:
    """``body``'s ``filled`` count, the units past ``record['booked']``, their own
    price, and the order's cost so far; zero units where ``FILL_DUST_UNITS`` covers it.
    """
    filled, average = order_filled_and_average(body)
    units = filled - float(record.get("booked", 0.0) or 0.0)
    held_cost = float(record.get("booked_cost", 0.0) or 0.0)
    if units <= FILL_DUST_UNITS:
        return filled, 0.0, 0.0, held_cost
    limit = float(record.get("price", 0.0) or 0.0)
    cost = filled * average if average > 0.0 else held_cost + units * limit
    fill_price = (cost - held_cost) / units
    if not math.isfinite(fill_price) or fill_price <= 0.0:
        fill_price = average or limit
    return filled, units, fill_price, cost


def held_order_side(record: dict) -> str:
    """The upper-case ``side`` of a ``_resting_orders`` record, or "ORDER" when it is
    not one of ``RESTING_SIDES``.
    """
    side = record.get("side")
    return side.upper() if side in RESTING_SIDES else "ORDER"


def farthest_from_market(orders: list[dict], side: str) -> Optional[dict]:
    """The order of ``orders`` farthest from the market on ``side``: the highest-priced
    sale or the lowest-priced buy, None for none.
    """
    if not orders:
        return None

    def priced(one: dict) -> float:
        return as_finite_float(one.get("price")) or 0.0

    return max(orders, key=priced) if side == "sell" else min(orders, key=priced)


def booker_keywords(method: Callable[..., Any]) -> Optional[frozenset]:
    """The parameter names ``method`` takes, None where it takes ``**`` keywords."""
    held = inspect.signature(method).parameters.values()
    if any(one.kind is inspect.Parameter.VAR_KEYWORD for one in held):
        return None
    return frozenset(one.name for one in held)


__all__ = [
    "DESPAWN_MAX_DAYS",
    "DESPAWN_PREVIEW_WINDOWS",
    "DOLLAR_PEGGED_CURRENCIES",
    "EXPIRY_CLOSE_ACTIONS",
    "EXPIRY_CLOSE_FINISH_LADDER",
    "EXPIRY_CLOSE_SELL_ALL",
    "EXPIRY_HORIZON_DAYS_DEFAULT",
    "EXPIRY_LEAD_ABSOLUTE",
    "EXPIRY_LEAD_DAYS_DEFAULT",
    "EXPIRY_LEAD_FRACTION",
    "EXPIRY_LEAD_FRACTION_DEFAULT",
    "EXPIRY_LEAD_MODES",
    "STACK_MODE_DEFAULT",
    "BotConfig",
    "BotContainer",
    "BotManager",
    "BotMode",
    "BotState",
    "BotStats",
    "_BOT_CONFIG_EXTRACTOR_ONLY_FIELDS",
    "_BOT_CONFIG_SCRUMMING_ONLY_FIELDS",
    "_BOT_CONFIG_SHARED_FIELDS",
    "_DEPRECATED_KWARGS",
    "_sanitize_deprecated_kwargs",
    "as_finite_float",
    "bot_config_kwargs",
    "despawn_preview",
    "despawn_threshold_days",
    "expiry_close_decision",
    "make_bot_config",
    "phantom_init_kwargs",
    "whole_position_units",
]


class BotContainer:
    """One bot's isolated asyncio container; ``ScrummingBot`` and
    ``ExtractorBot`` subclass it and implement ``tick``."""

    MAX_CONSECUTIVE_ERRORS = 5
    COOLDOWN_SECONDS = 60

    #: When the venue answered ``stats.current_price``, None before the first read.
    _price_read_at: Optional[ReadMoment] = None
    #: The fills ``_announce_fill`` holds between ``_hold_fill_sends`` and ``_send_held_fills``.
    _held_fills: Optional[list[SettledFill]] = None
    #: The worked reads this bot has begun; ``zone_phase.sent_side`` compares ``rezero_read`` to it.
    zone_reads: int = 0
    #: ``zone_reads`` when the venue last answered a ``zone_phase.REZERO_PURPOSES`` order.
    rezero_read: int = -1
    #: The side of that order, ``vote_boost.SCRUM_SIDE`` or ``vote_boost.FOLD_SIDE``.
    rezero_side: str = ""

    def __init__(
        self,
        config: BotConfig,
        exchange: ExchangeInterface,
    ) -> None:
        from .market_cycles import MarketCycles

        self.bot_id: str = str(uuid.uuid4())[:8]
        self.config = config
        self.exchange = exchange
        self.stats = BotStats(created_s=time.time())
        # CycleReader.read_bot replaces this at each read of the bot's tablet.
        self.market_cycles = MarketCycles()
        self.state = BotState.IDLE
        self._task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # Not paused initially
        self._cb_hard_trips: int = 0
        self._start_time: float = 0.0
        self._bus = get_event_bus()
        self._data_pool = None  # set by BotManager.set_data_pool
        # The fleet-clock block this pass checks, 0.0 before the first.
        self._fleet_block_s: float = 0.0
        self._market_rules_cache: dict[str, "MarketRules"] = {}
        self._asset_class_cache: dict[str, str] = {}
        # Declared so get_full_state always finds the key. ScrummingBot and
        # ExtractorBot each assign the operator's value after this runs, so
        # this False reaches no saved record.
        self._phantoms_enabled: bool = False
        # Wall-clock second start() stamped, which the fraction lead mode
        # measures a contract's remaining life at. 0 until the bot starts.
        self._expiry_start_s: float = 0.0
        # Units the last expiry close sent. ``_tick_expiry_close`` refuses a
        # second send while the held count still equals this figure.
        self._expiry_close_sent_units: float = 0.0
        # Orders the venue may still fill more of, read by _reconcile_resting_orders.
        self._resting_orders: list[dict] = []
        # Each sent order's placement facts by venue id, which _store_piece writes.
        self._order_facts: dict[str, dict] = {}
        # Settings A, B and C, newest first, which FleetChanges sets and save_all_state saves.
        self.settings_history: list[dict] = []
        # The queued tranches each held order settles, by order id, never saved.
        self._resting_sources: dict[str, list] = {}
        # The newest order body read for a booking, which _write_fill_figures reads.
        self._last_settled_order: object = None
        # (order_hold_reason, side) pairs _report_held_order has already logged.
        self._held_orders_named: set[tuple[str, str]] = set()
        # The newest Manual Fire press's PressOutcome, which get_status carries.
        self._press_outcome: Any = None
        # Each sale's dollars and moment, which unsettled_usd reads.
        self._sale_settlements: list[dict] = []
        # Each fill's signed units and moment until a balance reading counts it.
        self._uncounted_fills: list[dict] = []
        # The cause_key of the newest REFUSED step on each side, which refusal_step reads.
        self._refusal_keys: dict[str, str] = {}
        # The newest open-order read's ids on each symbol, which _note_listing reads.
        self._listing_keys: dict[str, tuple] = {}

    def order_step(
        self,
        step: str,
        side: str,
        symbol: str,
        words: str,
        order_id: Any = "",
        client_id: Any = "",
        screen: bool = False,
    ) -> str:
        """Write ``step_line`` of one order step to ``ORDER_STEP_TOPIC``, which
        ``LogManager`` files in the order log, and to the console log; on the bot log
        too where ``screen``. Answers the line.

        Any step but ``STEP_REFUSED`` ends the refusal ``refusal_step`` holds for
        ``side``.
        """
        from ..core.emit_contracts import ORDER_STEP_TOPIC
        from .container.order_path import STEP_REFUSED, step_line

        side_text = str(side or "").upper()
        line = step_line(step, side_text, symbol, words, order_id, client_id)
        if step != STEP_REFUSED:
            self._refusal_keys.pop(side_text, None)
        bot_id = getattr(self, "bot_id", "?")
        logger.info("Bot %s %s", bot_id, line)
        bus = getattr(self, "_bus", None)
        if bus is None:
            return line
        try:
            bus.emit(
                ORDER_STEP_TOPIC,
                bot_id=bot_id,
                exchange=str(self.config.exchange_id),
                symbol=symbol,
                step=step,
                side=side_text,
                order_id=str(order_id or ""),
                client_id=str(client_id or ""),
                words=str(words),
                line=line,
            )
            if screen:
                bus.emit("bot.log", bot_id=bot_id, message=line)
        except Exception as exc:
            logger.debug("order step emit for %s raised: %s", step, exc)
        return line

    def refusal_step(
        self,
        side: str,
        symbol: str,
        cause: str,
        watch: Optional[OrderWatch] = None,
        client_id: Any = "",
    ) -> None:
        """Write ``cause`` as one ``STEP_REFUSED`` step on ``side``, unless ``watch``
        already logged it or the newest step on ``side`` refused for the same
        ``cause_key``; ``watch.logged`` keeps it."""
        from .container.order_path import STEP_REFUSED, cause_key

        key = cause_key(cause)
        if watch is not None and cause_key(watch.logged) == key and watch.logged:
            return
        side_text = str(side or "").upper()
        if watch is not None:
            watch.logged = str(cause)
        if self._refusal_keys.get(side_text) == key:
            return
        self.order_step(STEP_REFUSED, side_text, symbol, cause, client_id=client_id)
        self._refusal_keys[side_text] = key

    def force_fire(
        self, aggressive: bool = False, cancel_resting: bool = False
    ) -> None:
        """Manual fire hook; the base implementation does nothing."""
        del aggressive, cancel_resting

    def note_press(
        self, kind: str, words: str, watch: Optional[OrderWatch] = None
    ) -> None:
        """Keep ``kind`` and ``words``, its closing period dropped, as the newest
        Manual Fire press's ``PressOutcome``, stamped now.

        A ``PRESS_REFUSED`` press also writes its ``first_sentence`` through
        ``refusal_step`` on the side ``press_buys`` names, with ``watch``, and through
        ``_note_press_refusal_row``.
        """
        from .container.order_path import first_sentence
        from .container.press_outcome import PRESS_REFUSED, PressOutcome

        self._press_outcome = PressOutcome(
            kind=kind, words=str(words).rstrip(". "), at_s=time.time()
        )
        if kind != PRESS_REFUSED:
            return
        side = "BUY" if self.press_buys() else "SELL"
        cause = first_sentence(words)
        self.refusal_step(side, self.config.symbol, cause, watch)
        self._note_press_refusal_row(side, cause)

    def _note_press_refusal_row(self, side: str, cause: str) -> None:
        """Write a refused press's gate row; this base class writes no gate log."""
        del side, cause

    def press_reading(self) -> dict:
        """``PressOutcome.reading`` of the newest press, empty before the first."""
        outcome = self._press_outcome
        return {} if outcome is None else dict(outcome.reading())

    def press_buys(self) -> bool:
        """True while ``stats.position_value`` sits more than ``manual_fire_dust_band``
        under ``_target_balance``, where a Manual Fire press buys."""
        from .scrumming.sizing import target_delta_usd
        from .target_bands import manual_fire_dust_band

        target = float(getattr(self, "_target_balance", 0.0) or 0.0)
        position = float(getattr(self.stats, "position_value", 0.0) or 0.0)
        return target_delta_usd(position, target) < -manual_fire_dust_band(target)

    def order_holding_press(self, buys: bool) -> Optional[dict]:
        """The ``_resting_orders`` record a Manual Fire press waits on: an earlier
        press's order a ``PRESS_BOOKERS`` booker books, else ``press_covering_order``
        on the side a press that ``buys`` trades."""
        from .container.press_outcome import PRESS_BOOKERS

        held = self._resting_order_for(*PRESS_BOOKERS)
        return held if held is not None else self.press_covering_order(buys)

    def press_covering_order(
        self, buys: bool, price: Optional[float] = None
    ) -> Optional[dict]:
        """The open order of this bot that covers all a press that ``buys`` would
        trade at ``price``, None for a container that sizes no press against its open
        orders."""
        del buys, price
        return None

    def hold_press(self, record: dict) -> str:
        """Write the ``PRESS_HELD`` outcome naming ``record``, the earlier order that
        holds the press, and answer its words."""
        from .container.press_outcome import (
            PRESS_HELD,
            PRESS_HELD_FORMAT,
            resting_words,
        )

        words = PRESS_HELD_FORMAT.format(order=resting_words(record))
        self.note_press(PRESS_HELD, words)
        return words

    def order_hold_reason(self) -> str:
        """Why ``guarded_place_order`` sends nothing now, empty while it may send;
        ``CircuitBreakerMixin`` answers the hard breaker."""
        return ""

    def manual_press_refusal(self) -> str:
        """Why a Fire press now sends nothing, empty here; ``ScrummingBot`` answers its own."""
        return ""

    def tick_stop_reason(self) -> str:
        """Why a send no press made stops now, empty while it may go; ``ScrummingBot``
        answers its pause and its stop."""
        return ""

    def first_buy_hold(self) -> str:
        """Why the first buy waits, empty while none waits; ``TickPhaseMixin`` answers a Scrumming bot's."""
        return ""

    def note_price(self, ticker: Ticker) -> None:
        """Keep ``ticker.last`` above zero as ``stats.current_price`` with the moment it
        was read, unless a later read is held."""
        held = self._price_read_at
        if finite_reading(ticker.last) <= 0.0:
            return
        if held is not None and ticker.read_at.before(held):
            return
        self._price_read_at = ticker.read_at
        self.stats.current_price = ticker.last

    def market_read(self, ticker: Optional[Ticker] = None) -> PriceRead:
        """The read of ``ticker``, or of ``stats.current_price`` where it is None."""
        at = self._price_read_at if ticker is None else ticker.read_at
        return PriceRead(MARKET_PRICE, at)

    def price_reads(self, ticker: Optional[Ticker] = None) -> tuple[PriceRead, ...]:
        """Every price a decision on ``ticker`` stands on, ``market_read`` alone here."""
        return (self.market_read(ticker),)

    def order_watch(
        self, ticker: Optional[Ticker] = None, press: bool = False
    ) -> OrderWatch:
        """The ``OrderWatch`` of a decision on ``ticker`` that starts now."""
        reads = self.price_reads(ticker)
        return OrderWatch(trips=self._cb_hard_trips, reads=reads, press=press)

    def exit_watch(self, press: bool = False) -> OrderWatch:
        """The ``OrderWatch`` of a decision no market price sizes or allows, which the age
        of a price never stops."""
        return OrderWatch(trips=self._cb_hard_trips, reads=(), press=press)

    def order_refusal(self, watch: OrderWatch) -> str:
        """Why the decision ``watch`` follows sends nothing now: ``order_hold_reason``,
        ``HOLD_PASSED`` for a trip since ``watch`` began, ``tick_stop_reason``, or the age
        of a price it stands on, kept on ``OrderWatch.aged``."""
        hold = self.order_hold_reason()
        if hold:
            return hold
        if self._cb_hard_trips != watch.trips:
            return HOLD_PASSED
        stop = "" if watch.press else self.tick_stop_reason()
        if stop:
            return stop
        watch.aged = watch.price_wait()
        return watch.aged

    def start_settled(self) -> bool:
        """True once a start has nothing left to wait for: RUNNING, or held by
        ``order_hold_reason``."""
        return self.state == BotState.RUNNING or bool(self.order_hold_reason())

    def _invalidate_balance(
        self,
        currency: Optional[str] = None,
    ) -> None:
        """End the ``MarketDataPool`` balance window for this exchange and
        currency, so the next ``_get_balance`` re-fetches.

        A ``currency`` of None clears every slot this exchange holds.
        """
        if self._data_pool is None:
            return
        try:
            self._data_pool.invalidate_balance(self.config.exchange_id, currency)
        except Exception as _inv_exc:  # noqa: BLE001
            logger.debug("Bot %s balance invalidate failed: %s", self.bot_id, _inv_exc)

    def _invalidate_symbol_balances(self, symbol: str) -> None:
        """End the balance window of each currency a trade on ``symbol`` moves: its
        asset and ``quote_currency`` legs, its ``settle_currency`` leg and its
        ``wallet_currency``.

        A ``symbol`` naming no leg clears every slot this exchange holds.
        """
        from ..exchange.market_rules_store import (
            SYMBOL_SEPARATOR,
            quote_currency,
            settle_currency,
        )
        from .wallet_reservations import wallet_currency

        if self._data_pool is None:
            return
        held = symbol if isinstance(symbol, str) else ""
        legs = {
            held.partition(SYMBOL_SEPARATOR)[0],
            quote_currency(held),
            settle_currency(held),
        } - {""}
        if not legs:
            logger.debug(
                "Bot %s invalidating every balance slot: %r names no currency",
                self.bot_id,
                symbol,
            )
            self._invalidate_balance()
            return
        legs.add(wallet_currency(held, self.config.base_currency))
        for leg in sorted(legs - {""}):
            self._invalidate_balance(leg)

    async def _get_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 100,
        since: Optional[int] = None,
    ) -> list:
        """The newest ``limit`` candles of ``symbol``, or ``limit`` from ``since``, through ``MarketDataPool`` when wired, else ``exchange``."""
        if self._data_pool is not None and since is not None:
            return await self._data_pool.get_ohlcv_since(
                self.exchange,
                self.config.exchange_id,
                symbol,
                timeframe,
                since=since,
                limit=limit,
            )
        if self._data_pool is not None:
            return await self._data_pool.get_or_fetch_ohlcv(
                self.exchange,
                self.config.exchange_id,
                symbol,
                timeframe,
                limit=limit,
            )
        return await self.exchange.get_ohlcv(
            symbol, timeframe, limit=limit, since=since
        )

    def _settled_order_id(self) -> str:
        """The venue id of ``_last_settled_order``, empty where it names none."""
        return str(getattr(self._last_settled_order, "id", "") or "")

    def _announce_fill(
        self,
        *,
        kind: str,
        side: str,
        units: float,
        price: float,
        usd: float,
        profit: float,
        operator_initiated: bool,
        fee: dict,
        spent_event_ids: tuple[str, ...],
        opened_event_ids: tuple[str, ...],
        growth: Optional[TargetGrowth] = None,
        symbol: str = "",
    ) -> None:
        """Write one booked piece's figures through ``_write_fill_figures`` and its
        ``STEP_FILLED`` step, then send it on ``FILL_TOPIC`` as a ``SettledFill`` naming
        this bot, ``config.exchange_id`` and ``_settled_order_id``.

        ``fee`` holds one of the two ``SettledFill`` fee fields, and a ``kind``
        outside ``TRADE_TYPES`` is logged and still sent. While ``_held_fills`` is a
        list the figures are written at once and the send waits for ``_send_held_fills``.
        """
        from .container.order_path import STEP_FILLED
        from .container.press_outcome import count_text

        if kind not in TRADE_TYPES:
            logger.error(
                "Bot %s announces a %s fill, a kind TRADE_TYPES does not name",
                self.bot_id,
                kind,
            )
        fill = SettledFill(
            bot_id=str(self.bot_id),
            side=side,
            type=kind,
            amount=float(units),
            price=float(price),
            usd=float(usd),
            profit=float(profit),
            operator_initiated=bool(operator_initiated),
            symbol=str(symbol or self.config.symbol),
            exchange=str(self.config.exchange_id),
            venue_order_id=self._settled_order_id(),
            spent_event_ids=tuple(spent_event_ids),
            opened_event_ids=tuple(opened_event_ids),
            target_growth=growth,
            **fee,
        )
        if side != FILL_BUY:
            self._note_sale_settlement(fill.usd)
        self.order_step(
            STEP_FILLED,
            fill.side,
            fill.symbol,
            f"{count_text(fill.amount)} units at ${count_text(fill.price)}, booked as "
            f"{fill.type}",
            order_id=fill.venue_order_id,
        )
        try:
            self._write_fill_figures(fill)
        except Exception:
            logger.exception(
                "Bot %s %s fill of %.8f: writing its figures raised, and the "
                "fill is still announced",
                self.bot_id,
                kind,
                fill.amount,
            )
        if self._held_fills is not None:
            self._held_fills.append(fill)
            return
        self._bus.emit(FILL_TOPIC, **fill.payload())

    def _note_sale_settlement(self, usd: float) -> None:
        """Add a sale of ``usd`` at this moment to ``_sale_settlements``, keeping only what ``kept_sale_settlements`` keeps."""
        from .scrumming.sizing import kept_sale_settlements, sale_settlement

        now = time.time()
        settled = sale_settlement(usd, now)
        if settled is not None:
            self._sale_settlements = kept_sale_settlements(
                [*self._sale_settlements, settled], now
            )

    def _hold_fill_sends(self) -> Optional[list[SettledFill]]:
        """Start holding ``_announce_fill`` sends on ``_held_fills``, and return the holder ``_send_held_fills`` restores."""
        outer, self._held_fills = self._held_fills, []
        return outer

    def _send_held_fills(
        self, outer: Optional[list[SettledFill]], opened: tuple[str, ...]
    ) -> None:
        """Restore ``outer``, then send each held fill once with ``opened`` added to its ``opened_event_ids``."""
        held, self._held_fills = self._held_fills or [], outer
        for fill in held:
            sent = replace(
                fill,
                opened_event_ids=tuple(
                    dict.fromkeys((*fill.opened_event_ids, *opened))
                ),
            )
            if outer is not None:
                outer.append(sent)
            else:
                self._bus.emit(FILL_TOPIC, **sent.payload())

    def _write_fill_figures(self, fill: SettledFill) -> None:
        """Store ``fill`` through ``_store_piece``, count it into the trade tally once per order, stamp ``last_trade_time``,
        then call ``_write_clock_figures`` and each sibling's ``_join_walk_readings``.

        ``_last_settled_order`` is the order body that settled ``fill``, and
        ``fill.venue_order_id`` its id.
        """
        order = self._last_settled_order
        units = float(fill.amount)
        filled = max(order_filled_and_average(order)[0], units)
        now = time.time()
        order_id = fill.venue_order_id
        self._store_piece(fill, filled, now)
        if filled - units <= FILL_DUST_UNITS:
            self.stats.total_trades += 1
            if fill.side == FILL_BUY:
                self.stats.total_buys += 1
            else:
                self.stats.total_sells += 1
        self.stats.last_trade_time = now
        rests = self._order_rests(order, filled, filled)
        self._write_clock_figures(fill, order_id, filled, rests)
        for sibling in self._symbol_siblings(fill.symbol):
            sibling._join_walk_readings(fill, order_id, filled, rests)

    def _placement_facts(self) -> dict:
        """The ``FACTS_KEY`` map of an order sent now: source, moment, build, settings and ``_tick_facts``."""
        from .. import __version__
        from ..exchange.history_store import (
            BUILD_KEY,
            PLACEMENT_SOURCE,
            READ_AT_KEY,
            SETTINGS_KEY,
            SOURCE_KEY,
        )
        from .container.fleet_changes import flat_settings

        facts = {
            SOURCE_KEY: PLACEMENT_SOURCE,
            READ_AT_KEY: time.time(),
            BUILD_KEY: __version__,
            SETTINGS_KEY: flat_settings(self.settings_record()),
        }
        facts.update(self._tick_facts())
        return facts

    def _tick_facts(self) -> dict:
        """The gate fields, tranches and wire credits ``_placement_facts`` adds; this base class holds none."""
        return {}

    def _hold_order_facts(self, order: object) -> None:
        """Keep ``_placement_facts`` for ``order``'s venue id in ``_order_facts``, at most ``ORDER_FACTS_HELD`` orders."""
        from ..exchange.history_store import plain_facts

        order_id = str(getattr(order, "id", "") or "")
        if not order_id:
            return
        try:
            facts = plain_facts(self._placement_facts())
        except Exception:
            logger.exception(
                "Bot %s order %s: its placement facts were not read",
                self.bot_id,
                order_id,
            )
            return
        if facts is None:
            return
        self._order_facts.pop(order_id, None)
        self._order_facts[order_id] = facts
        while len(self._order_facts) > ORDER_FACTS_HELD:
            self._order_facts.pop(next(iter(self._order_facts)))

    def _fill_facts(self, order_id: str) -> Optional[dict]:
        """The placement facts ``_order_facts`` or a ``_resting_orders`` record keeps for ``order_id``, else None."""
        from ..exchange.history_store import FACTS_KEY

        if not order_id:
            return None
        held = self._order_facts.get(order_id)
        if held is not None:
            return held
        for record in self._resting_orders:
            facts = record.get(FACTS_KEY)
            if record.get("order_id") == order_id and isinstance(facts, dict):
                return facts
        return None

    def _store_piece(self, fill: SettledFill, filled: float, at: float) -> None:
        """Append ``fill`` with its ``_fill_facts`` to ``history_store``, its order ``filled`` units in at ``at``."""
        from ..exchange.history_store import get_store

        try:
            get_store().record_piece(
                fill, filled, at, self._fill_facts(fill.venue_order_id)
            )
        except (OSError, ValueError, TypeError) as exc:
            logger.warning(
                "Bot %s %s fill of %.8f was not stored in the trade record: %s",
                self.bot_id,
                fill.side,
                fill.amount,
                exc,
            )

    def _symbol_siblings(self, symbol: str) -> list:
        """The other bots ``_bot_manager`` holds on ``config.exchange_id`` and ``symbol``."""
        lookup = getattr(getattr(self, "_bot_manager", None), "bots_on_symbol", None)
        if not callable(lookup):
            return []
        return [
            bot for bot in lookup(self.config.exchange_id, symbol) if bot is not self
        ]

    def stored_trade_stats(self) -> dict:
        """This bot's ``market_of`` counts in ``history_store`` since ``history_start_s``, under ``ORDERS_KEY``, ``FILLS_KEY`` and ``COMPLETE_KEY``.

        A bot ``market_of`` names no market for keeps ``stats.total_trades`` under both counts.
        """
        from ..exchange.history_helpers import market_of
        from ..exchange.history_start import history_start_s
        from ..exchange.history_store import (
            COMPLETE_KEY,
            FILLS_KEY,
            ORDERS_KEY,
            get_store,
        )

        market = market_of(self)
        if market is None:
            booked = int(self.stats.total_trades)
            return {ORDERS_KEY: booked, FILLS_KEY: booked, COMPLETE_KEY: True}
        store = get_store()
        start = history_start_s()
        exchange, symbol = market
        counted = store.counts(exchange, symbol, start)
        return {
            ORDERS_KEY: counted.orders,
            FILLS_KEY: counted.fills,
            COMPLETE_KEY: store.read_whole_since_open(exchange, symbol, start),
        }

    def cycle_spans(self) -> tuple:
        """Each market cycle of ``market_cycles``, as (start ms, end ms)."""
        return self.market_cycles.spans

    def cycle_fill_times(self) -> Optional[tuple]:
        """The fill times a market cycle is matched against; a bot that runs no exchange walk holds none."""
        return None

    def realised_since(self, start_s: float) -> Optional[float]:
        """Realised profit of the sells at or after ``start_s``; a bot that runs no exchange walk holds no reading."""
        del start_s
        return None

    def _write_clock_figures(
        self, fill: SettledFill, order_id: str, filled: float, rests: bool
    ) -> None:
        """The figures the exchange walk and the worked tick own; this base class runs
        neither.
        """
        return

    def _join_walk_readings(
        self, fill: SettledFill, order_id: str, filled: float, rests: bool
    ) -> None:
        """Add ``fill`` to the readings the exchange walk holds; this base class holds
        none.
        """
        return

    def _order_rests(self, order: object, filled: float, requested: float) -> bool:
        """True while ``order`` reads open and asks more than ``FILL_DUST_UNITS`` past ``filled``."""
        return (
            order is not None
            and order_status_text(order) not in CLOSED_ORDER_STATUSES
            and self._order_asked_units(order, requested) - filled > FILL_DUST_UNITS
        )

    def _note_open_order(
        self, order_id: str, side: str, symbol: str, rests: bool
    ) -> None:
        """Call ``_join_open_order`` on this bot and on each bot ``_symbol_siblings`` names."""
        for bot in (self, *self._symbol_siblings(symbol)):
            try:
                bot._join_open_order(order_id, side, symbol, rests)
            except Exception:
                logger.exception(
                    "Bot %s open-order count for order %s raised, and the order "
                    "stands as the venue answered it",
                    bot.bot_id,
                    order_id,
                )

    def _join_open_order(
        self, order_id: str, side: str, symbol: str, rests: bool
    ) -> None:
        """Move an open-order count where ``order_id`` starts or stops resting; this base class keeps none."""
        return

    def _count_trade_volume(
        self, units: float, price: float, usd_rate: Optional[float] = None
    ) -> float:
        """Add one settled piece's ``units`` times ``price`` times ``usd_rate`` to
        ``stats.trade_volume``, and return it.

        ``usd_rate`` defaults to ``_quote_to_usd``, and a product that is not a finite
        positive number adds nothing.
        """
        rate = usd_rate
        if rate is None:
            rate = getattr(self, "_quote_to_usd", 1.0) or 1.0
        try:
            notional = float(units) * float(price) * float(rate)
        except (TypeError, ValueError):
            return 0.0
        if not math.isfinite(notional) or notional <= 0.0:
            return 0.0
        self.stats.trade_volume += notional
        return notional

    @staticmethod
    def _order_asked_units(order: object, requested: float) -> float:
        """The count ``order`` asked the venue for, or ``requested`` when its ``amount``
        is not a finite positive number.
        """
        amount = finite_reading(getattr(order, "amount", 0))
        if amount > 0.0:
            return amount
        return float(requested or 0.0)

    @order_turn
    async def _read_settled_order(
        self, order: object, symbol: str
    ) -> tuple[float, float, object, object]:
        """Re-read ``order`` up to ``SETTLE_REREADS`` times until the venue reports a
        filled count and an average price.

        Returns ``(filled, average, settled, last)``, ``settled`` being the body
        carrying both or None, keeps ``last`` on ``_last_settled_order``, and ends
        the balance window of ``symbol`` through ``_invalidate_symbol_balances``
        after a re-read.
        """
        filled, average = order_filled_and_average(order)
        self._last_settled_order = order
        if filled > 0.0 and average > 0.0:
            return filled, average, order, order
        last = order
        order_id = str(getattr(order, "id", "") or "")
        if order_id:
            from ..exchange.api_logger import asked_because

            try:
                for _attempt in range(SETTLE_REREADS):
                    try:
                        await asyncio.sleep(SETTLE_REREAD_DELAY_S)
                        with asked_because(
                            f"the filled count and average price of order {order_id}",
                            f"{SETTLE_REREAD_DELAY_S:g}s passed since an answer that "
                            "named no filled count and average price",
                        ):
                            fetched = await self.exchange.get_order(order_id, symbol)
                    except Exception as exc:
                        logger.debug(
                            "settled-fill re-read failed for %s: %s", order_id, exc
                        )
                        break
                    last = fetched
                    self._last_settled_order = fetched
                    read_filled, read_average = order_filled_and_average(fetched)
                    if read_filled > 0.0 and read_average > 0.0:
                        return read_filled, read_average, fetched, fetched
                    filled = read_filled or filled
                    average = read_average or average
            finally:
                self._invalidate_symbol_balances(symbol)
        return filled, average, None, last

    def _hold_resting_order(
        self,
        order: object,
        booker: str,
        side: str,
        booked_units: float,
        booked_price: float,
        context: Optional[dict] = None,
        sources: Optional[list] = None,
    ) -> Optional[dict]:
        """Keep ``order`` on ``_resting_orders`` while the venue may still fill more of
        it than ``booked_units``.

        ``_reconcile_resting_orders`` books each later piece through the method
        ``booker`` names, called with ``context``. An order kept, or one the venue
        named no id for, writes its ``STEP_OPEN`` step on the bot log too.
        """
        from .container.order_path import STEP_OPEN
        from .container.press_outcome import count_text

        last = self._last_settled_order or order
        asked = self._order_asked_units(last, self._order_asked_units(order, 0.0))
        booked = float(booked_units or 0.0)
        order_id = str(getattr(order, "id", "") or "")
        symbol = str(getattr(order, "symbol", "") or self.config.symbol)
        rests = self._order_rests(last, booked, asked)
        self._note_open_order(order_id, side, symbol, rests)
        if not rests:
            return None
        unfilled = asked - booked
        limit = float(getattr(order, "price", 0.0) or booked_price or 0.0)
        if not order_id:
            self.order_step(
                STEP_OPEN,
                side,
                symbol,
                f"{unfilled:.8f} of {asked:.8f} units stand unfilled, and with no "
                f"venue id a later fill reaches the books through the holdings audit "
                f"alone",
                screen=True,
            )
            return None
        self.order_step(
            STEP_OPEN,
            side,
            symbol,
            f"{unfilled:.8f} of {asked:.8f} units stand unfilled at "
            f"${count_text(limit)}; each later fill books when the venue reports it, "
            f"at the next worked tick or holdings audit",
            order_id=order_id,
            screen=True,
        )
        record = {
            "order_id": order_id,
            "symbol": symbol,
            "side": side,
            "booker": booker,
            "asked": asked,
            "booked": booked,
            "booked_cost": booked * float(booked_price or 0.0),
            "booked_fee": float(getattr(last, "fee", 0.0) or 0.0) if booked else 0.0,
            "price": limit,
            "placed_ts": time.time(),
            "context": dict(context or {}),
        }
        facts = self._order_facts.get(order_id)
        if facts is not None:
            from ..exchange.history_store import FACTS_KEY

            record[FACTS_KEY] = facts
        self._resting_orders.append(record)
        if sources is not None:
            self._resting_sources[order_id] = list(sources)
        return record

    def holds_resting_buy(self) -> bool:
        """True while ``_resting_orders`` keeps a ``RESTING_BUY`` record, whose fill the venue's cash answer can count before this bot books it."""
        return any(record.get("side") == RESTING_BUY for record in self._resting_orders)

    def _resting_order_for(self, *bookers: str) -> Optional[dict]:
        """The first ``_resting_orders`` record whose ``booker`` is one of ``bookers``,
        or None.
        """
        for record in self._resting_orders:
            if record.get("booker") in bookers:
                return record
        return None

    def _sent_orders(self, side: str) -> list[dict]:
        """Each ``_resting_orders`` record on ``side`` with ``unfilled_units`` left and
        no ``CANCEL_SENT_KEY``.
        """
        from .container.press_outcome import unfilled_units
        from .scrumming.sizing import CANCEL_SENT_KEY

        return [
            held
            for held in self._resting_orders
            if str(held.get("side", "")).lower() == side
            and unfilled_units(held) > 0.0
            and not held.get(CANCEL_SENT_KEY)
        ]

    def _open_orders_of(self, side: str) -> list[dict]:
        """Each ``_sent_orders`` order on ``side`` that holds an ``order_id``."""
        return [one for one in self._sent_orders(side) if one.get("order_id")]

    def _open_order_units(self, side: str) -> float:
        """The units ``_open_orders_of`` ``side`` still holds, whatever their prices."""
        from .container.press_outcome import unfilled_units

        return math.fsum(unfilled_units(one) for one in self._open_orders_of(side))

    def _farthest_open_order(self, side: str) -> Optional[dict]:
        """``farthest_from_market`` of ``_open_orders_of`` ``side``."""
        return farthest_from_market(self._open_orders_of(side), side)

    def _recorded_open_ids(self, symbol: str) -> set:
        """The venue ids of each ``_open_orders_of`` order on either side on ``symbol``."""
        return {
            str(one.get("order_id"))
            for side in RESTING_SIDES
            for one in self._open_orders_of(side)
            if str(one.get("symbol") or self.config.symbol) == symbol
        }

    def _take_listing(self, symbol: str, listed: list) -> None:
        """Count the venue's open orders ``listed`` on ``symbol`` where a subclass keeps
        the count; this base class keeps none."""
        del symbol, listed

    def _note_listing(self, symbol: str, listed: Any, reader: str) -> None:
        """Hand the orders ``listed`` on ``symbol`` to ``_take_listing``, and write one
        ``STEP_READ`` step, named for ``reader``, where they or their match against
        ``_recorded_open_ids`` differ from the last read of ``symbol``.

        A read where the two differ writes its step on the bot log too.
        """
        from .container.order_path import STEP_READ, listed_words

        on_symbol = [
            one
            for one in (listed or [])
            if str(getattr(one, "symbol", "") or symbol) == symbol
        ]
        self._take_listing(symbol, on_symbol)
        ids = {str(getattr(one, "id", "") or "") for one in on_symbol} - {""}
        recorded = self._recorded_open_ids(symbol)
        unrecorded = sorted(ids - recorded)
        unlisted = sorted(recorded - ids)
        key = (tuple(sorted(ids)), tuple(unrecorded), tuple(unlisted))
        if self._listing_keys.get(symbol) == key:
            return
        self._listing_keys[symbol] = key
        named = "; ".join(listed_words(one) for one in on_symbol) or "none"
        words = f"{reader} lists {len(on_symbol)} open order(s): {named}"
        if unrecorded:
            words += (
                f"; open at the venue and not in this bot's record: "
                f"{', '.join(unrecorded)}"
            )
        if unlisted:
            words += (
                f"; in this bot's record and not listed: {', '.join(unlisted)}, "
                f"each read next by its id"
            )
        if not unrecorded and not unlisted:
            words += "; this bot's record holds the same open orders"
        self.order_step(
            STEP_READ, "", symbol, words, screen=bool(unrecorded or unlisted)
        )

    def _note_unread_listing(self, symbol: str, reader: str, exc: Exception) -> None:
        """Write one ``STEP_READ`` step naming ``exc``, the error ``reader`` raised on
        ``symbol``, unless the last read of ``symbol`` raised the same kind."""
        from .container.order_path import STEP_READ

        key = ("raised", type(exc).__name__)
        if self._listing_keys.get(symbol) == key:
            return
        self._listing_keys[symbol] = key
        self.order_step(
            STEP_READ,
            "",
            symbol,
            f"{reader} raised {type(exc).__name__}: {exc}; this bot's record keeps "
            f"its {len(self._recorded_open_ids(symbol))} open order(s) until a read "
            f"answers",
            screen=True,
        )

    @order_turn
    async def cancel_resting_press(self) -> str:
        """Cancel at the venue the order ``order_holding_press`` names over
        ``press_buys``, book what it filled through ``_book_resting_progress``, and drop
        it once the venue reads it closed.

        Answers why it may still be open, empty once it is not or no order holds the
        press. The cancel writes its ``STEP_CANCEL_SENT`` or ``STEP_CANCEL_REFUSED``
        step on the bot log too.
        """
        from .container.order_path import STEP_CANCEL_REFUSED, STEP_CANCEL_SENT
        from .container.press_outcome import resting_words

        record = self.order_holding_press(self.press_buys())
        if record is None:
            return ""
        order_id = str(record["order_id"])
        symbol = str(record.get("symbol") or self.config.symbol)
        side = held_order_side(record)
        try:
            await self.exchange.cancel_order(order_id, symbol)
            self.order_step(
                STEP_CANCEL_SENT,
                side,
                symbol,
                "the venue took the cancel his press asked for; the read of the order "
                "books what it filled",
                order_id=order_id,
                screen=True,
            )
            body = await self.exchange.get_order(order_id, symbol)
        except Exception as exc:
            refused = (
                f"the cancel of {resting_words(record)} raised "
                f"{type(exc).__name__}: {exc}, so it may still be open"
            )
            self.order_step(
                STEP_CANCEL_REFUSED, side, symbol, refused, order_id, screen=True
            )
            return refused
        await self._book_resting_progress(record, body)
        if order_status_text(body) not in CLOSED_ORDER_STATUSES:
            return f"the venue still reads {resting_words(record)} open"
        self._retire_resting_order(record)
        return ""

    @order_turn
    async def _read_resting_orders(
        self, records: list[dict]
    ) -> list[tuple[dict, object]]:
        """Each of ``records`` with the order body the venue answers for it now, None
        where no read answered.

        Asks ``get_open_orders`` once per symbol, hands its answer to ``_note_listing``,
        and asks ``get_order`` for each record that list no longer names.
        """
        from ..exchange.api_logger import asked_because

        reader = "the read of the orders this bot holds"
        answers: list[tuple[dict, object]] = []
        for symbol in sorted({str(r.get("symbol", "")) for r in records}):
            held = [r for r in records if r.get("symbol") == symbol]
            try:
                with asked_because(
                    f"the fills of {len(held)} order(s) of ours resting on {symbol}",
                    "an order of ours held unfilled units at the venue's last answer",
                ):
                    listed = await self.exchange.get_open_orders(symbol)
            except Exception as exc:
                logger.warning(
                    "Bot %s held orders on %s: get_open_orders raised %s: %s",
                    self.bot_id,
                    symbol,
                    type(exc).__name__,
                    exc,
                )
                self._note_unread_listing(symbol, reader, exc)
                answers.extend((record, None) for record in held)
                continue
            self._note_listing(symbol, listed, reader)
            open_by_id = {str(getattr(o, "id", "") or ""): o for o in (listed or [])}
            for record in held:
                body = open_by_id.get(record["order_id"])
                if body is None:
                    try:
                        with asked_because(
                            f"the fills of order {record['order_id']}",
                            "the open-order answer no longer lists it",
                        ):
                            body = await self.exchange.get_order(
                                record["order_id"], symbol
                            )
                    except Exception as exc:
                        logger.warning(
                            "Bot %s held order %s: get_order raised %s: %s",
                            self.bot_id,
                            record["order_id"],
                            type(exc).__name__,
                            exc,
                        )
                answers.append((record, body))
        return answers

    async def _reconcile_resting_orders(self) -> int:
        """Book each piece of a ``_resting_orders`` order the venue filled since the
        last read, and drop each order the venue closed.

        ``_read_resting_orders`` reads every held order once, before any piece books, and
        ``HeldOrderUnread`` follows the bookings where a read answered nothing.
        """
        booked = 0
        unread = 0
        for record, body in await self._read_resting_orders(list(self._resting_orders)):
            if body is None:
                unread += 1
                continue
            booked += await self._book_resting_progress(record, body)
            if order_status_text(body) in CLOSED_ORDER_STATUSES:
                self._retire_resting_order(record)
        if unread:
            raise HeldOrderUnread(f"{unread} held order(s) could not be read")
        return booked

    async def _book_resting_progress(self, record: dict, body: object) -> int:
        """Book the units ``body`` reports filled beyond ``record['booked']``, at those
        units' own price, and return 1 when it booked.

        Each piece ends the balance window of ``record['symbol']`` through
        ``_invalidate_symbol_balances`` before it books.
        """
        filled, units, fill_price, cost = resting_piece(record, body)
        if units <= 0.0:
            return 0
        held = float(record.get("booked", 0.0) or 0.0)
        fee_total = finite_reading(getattr(body, "fee", 0))
        held_fee = float(record.get("booked_fee", 0.0) or 0.0)
        fee = max(0.0, fee_total - held_fee)
        first = held <= FILL_DUST_UNITS
        record["booked"] = filled
        record["booked_cost"] = cost
        record["booked_fee"] = max(fee_total, held_fee)
        self._last_settled_order = body
        self._invalidate_symbol_balances(
            str(record.get("symbol") or self.config.symbol)
        )
        try:
            await self._book_resting_delta(
                record,
                units,
                fill_price,
                fee,
                str(getattr(body, "fee_currency", "") or ""),
                first,
            )
        except Exception as exc:
            logger.exception(
                "Bot %s held order %s booking raised", self.bot_id, record["order_id"]
            )
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"HELD FILL NOT BOOKED: {held_order_side(record)} "
                    f"{record.get('symbol')} order {record['order_id']} filled "
                    f"{units:.8f} more @ ${fill_price:.8f}, and booking it raised "
                    f"{type(exc).__name__}: {exc}. The holdings audit reconciles "
                    f"the held count."
                ),
            )
        return 1

    async def _book_resting_delta(
        self,
        record: dict,
        units: float,
        price: float,
        fee: float,
        fee_currency: str,
        first: bool,
    ) -> None:
        """Book one later piece of a held order through the method ``record['booker']``
        names.
        """
        self._note_resting_fee(record, units, price, fee, fee_currency)
        await self._run_booker(
            str(record.get("booker", "")),
            units,
            price,
            float(record.get("asked", 0.0) or 0.0),
            first,
            record.get("context"),
            self._resting_sources.get(record["order_id"]),
        )

    def _note_resting_fee(
        self,
        record: dict,
        units: float,
        price: float,
        fee: float,
        fee_currency: str,
    ) -> None:
        """Hold the venue fee of one later piece for its booker; this base class books
        no fee.
        """
        return

    async def _run_booker(
        self,
        booker: str,
        units: float,
        price: float,
        asked: float,
        first: bool,
        context: Optional[dict],
        sources: Optional[list] = None,
    ):
        """Call the method ``booker`` names with ``units``, ``price``, ``asked``, ``first`` and the ``context`` keys ``booker_keywords`` takes, and return what it returns.

        An empty ``booker`` books nothing, ``sources`` reaches the method only when it is not None, and each dropped ``context`` key writes one bot log line.
        """
        if not booker:
            return None
        method = getattr(self, booker, None)
        if not callable(method):
            logger.error(
                "Bot %s has no booker %r for a settled fill", self.bot_id, booker
            )
            return None
        kwargs = dict(context or {})
        if sources is not None:
            kwargs["sources"] = sources
        taken = booker_keywords(method)
        dropped = [] if taken is None else sorted(set(kwargs) - taken)
        for name in dropped:
            kwargs.pop(name)
        if dropped:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"BOOKING KEYS DROPPED: {booker} takes no "
                    f"{', '.join(dropped)}, so this order's booking passes "
                    f"them no further."
                ),
            )
        result = method(units, price, asked, first, **kwargs)
        if inspect.isawaitable(result):
            result = await result
        return result

    def _retire_resting_order(self, record: dict) -> None:
        """Drop ``record`` from ``_resting_orders`` and write its ``STEP_CLOSED`` step on
        the bot log too.
        """
        from .container.order_path import STEP_CLOSED

        self._resting_orders = [r for r in self._resting_orders if r is not record]
        self._resting_sources.pop(record["order_id"], None)
        symbol = str(record.get("symbol") or self.config.symbol)
        self._note_open_order(
            str(record["order_id"]),
            str(record.get("side") or ""),
            symbol,
            False,
        )
        booked = float(record.get("booked", 0.0) or 0.0)
        if booked <= FILL_DUST_UNITS:
            words = "closed at the venue with nothing filled, and nothing was booked"
        else:
            words = (
                f"closed with {booked:.8f} of "
                f"{float(record.get('asked', 0.0) or 0.0):.8f} filled, every piece "
                f"booked"
            )
        self.order_step(
            STEP_CLOSED,
            held_order_side(record),
            symbol,
            words,
            order_id=record["order_id"],
            screen=True,
        )

    def _export_resting_orders(self) -> list[dict]:
        """``_resting_orders`` as plain records for a saved state."""
        return [
            dict(r, context=dict(r.get("context") or {})) for r in self._resting_orders
        ]

    def _import_resting_orders(self, stored: object) -> None:
        """Restore ``_resting_orders`` from a saved list, keeping each record that names
        an ``order_id`` and a ``booker``, and write each one's ``STEP_RESTORED`` step on
        the bot log too.
        """
        from .container.order_path import STEP_RESTORED
        from .container.press_outcome import count_text, unfilled_units

        self._resting_orders = [
            dict(r)
            for r in (stored if isinstance(stored, list) else [])
            if isinstance(r, dict)
            and r.get("order_id")
            and r.get("booker")
            and r.get("side") in RESTING_SIDES
        ]
        self._resting_sources = {}
        for record in self._resting_orders:
            self.order_step(
                STEP_RESTORED,
                held_order_side(record),
                str(record.get("symbol") or self.config.symbol),
                f"the saved record holds {count_text(unfilled_units(record))} of "
                f"{count_text(record.get('asked'))} units unfilled at "
                f"${count_text(record.get('price'))}; the next read checks it at the "
                f"venue",
                order_id=record["order_id"],
                screen=True,
            )

    @property
    def sector(self) -> str:
        """The sector this bot trades ``config.symbol`` under, which
        ``_asset_class`` answers.

        ``MainWindow._connect_exchange_for_bot`` reads this to pick which
        transport the bot's venue reaches.
        """
        return self._asset_class(self.config.symbol)

    # The recording is the venue's own product record, so it answers before
    # the sector ``BotConfig`` declares.
    def _asset_class(self, symbol: str) -> str:
        """The sector this bot trades ``symbol`` under, cached for the
        container's life: ``recorded_class`` with ``config.asset_class``
        declared, else ``config.asset_class``, else ``CLASS_CRYPTO``.

        A ``symbol`` that ``is_contract`` holds passes through ``contract_class``.
        """
        from ..exchange.market_rules_store import is_contract
        from .ata_spm import contract_class
        from .scrumming.sizing import CLASS_CRYPTO

        held = self._asset_class_cache.get(symbol)
        if held is not None:
            return held
        declared = str(getattr(self.config, "asset_class", "") or "")
        named = ""
        try:
            from ..exchange.market_rules_store import recorded_class

            named = recorded_class(self.config.exchange_id, symbol, declared)
        except Exception as exc:
            logger.debug(
                "Bot %s could not read the recorded class for %s: %s",
                self.bot_id,
                symbol,
                exc,
            )
        resolved = named or declared or CLASS_CRYPTO
        if is_contract(symbol):
            resolved = contract_class(resolved)
        self._asset_class_cache[symbol] = resolved
        return resolved

    def _held_market_rules(self) -> Optional["MarketRules"]:
        """The rules ``_get_market_rules`` cached for ``config.symbol``, else
        ``recorded_rules`` of its ``_asset_class``, None where that read raises."""
        symbol = self.config.symbol
        rules = self._market_rules_cache.get(symbol)
        if rules is not None:
            return rules
        try:
            from ..exchange.market_rules_store import recorded_rules

            return recorded_rules(
                self.config.exchange_id, symbol, self._asset_class(symbol)
            )
        except Exception as exc:
            logger.debug(
                "Bot %s could not read the recorded rules for %s: %s",
                self.bot_id,
                symbol,
                exc,
            )
            return None

    def market_expires(self) -> bool:
        """True while ``MarketRules.expires`` holds for the rules
        ``_held_market_rules`` answers."""
        return bool(getattr(self._held_market_rules(), "expires", False))

    def market_leverage_max(self) -> Optional[float]:
        """``MarketRules.leverage_max`` of the rules ``_held_market_rules`` answers, None where unpublished."""
        return getattr(self._held_market_rules(), "leverage_max", None)

    def quote_rate(self) -> QuoteRate:
        """``sizing.quote_rate`` of ``config.symbol`` at ``_quote_to_usd``, unread until ``_quote_rate_read_at`` names this run's read."""
        from .scrumming.sizing import quote_rate

        read = getattr(self, "_quote_rate_read_at", None) is not None
        held = getattr(self, "_quote_to_usd", None) if read else None
        return quote_rate(self.config.symbol, held)

    def bot_variant(self, price: Optional[float] = None, rules: Any = None) -> str:
        """``bot_variants.bot_variant`` at ``price``, ``rules`` and ``quote_rate``, else the last price and ``_held_market_rules``."""
        from .bot_variants import bot_variant
        from .scrumming.sizing import bot_scrum_excess_usd

        held = (
            price if price is not None else getattr(self.stats, "current_price", None)
        )
        return bot_variant(
            self.config.mode,
            self._asset_class(self.config.symbol),
            rules if rules is not None else self._held_market_rules(),
            held if type(held) in (int, float) and held > 0 else None,
            bot_scrum_excess_usd(
                getattr(self, "_target_balance", None),
                getattr(self.config, "scrumming_interval_pct", None),
            ),
            rate=self.quote_rate(),
        )

    def variant_reaches(self, item: str, price: Optional[float] = None) -> bool:
        """``bot_variants.variant_reaches`` of ``item`` for ``bot_variant`` at ``price``, naming this bot."""
        from .bot_variants import variant_reaches

        return variant_reaches(self.bot_variant(price), item, bot_id=self.bot_id)

    async def _get_market_rules(self, symbol: str) -> "MarketRules":
        """Return the venue's published ``MarketRules`` for ``symbol``, cached,
        and an all-``None`` record when the lookup fails or the venue lists no
        such market."""
        from ..exchange.base import MarketRules
        from .scrumming.sizing import (
            order_types_for,
            session_for,
            venue_settlement_days,
        )

        cached = self._market_rules_cache.get(symbol)
        if cached is not None:
            return cached
        # One venue connector serves several sectors, so the class is read per symbol.
        asset_class = self._asset_class(symbol)
        # No record was read here, so only the cited table can answer.
        session = session_for(None, asset_class, self.config.exchange_id)
        order_types = order_types_for(None, asset_class, self.config.exchange_id)
        settlement = venue_settlement_days(asset_class, self.config.exchange_id)
        unread = MarketRules(
            read=False,
            session=session,
            order_types=order_types,
            settlement_days=settlement,
        )
        try:
            markets = await self.exchange.get_markets()
        except Exception as exc:
            logger.warning(
                "Bot %s could not fetch markets for %s, so its order limits "
                "are unknown: %s",
                self.bot_id,
                symbol,
                exc,
            )
            # A failure is not cached: caching it left the guard blind for the
            # container's life after one transient error.
            return unread
        for m in markets or []:
            if getattr(m, "symbol", None) == symbol:
                rules = getattr(m, "rules", None)
                if not isinstance(rules, MarketRules):
                    rules = unread
                else:
                    rules = replace(
                        rules,
                        # The venue's own session rode in on this record.
                        session=session_for(
                            rules, asset_class, self.config.exchange_id
                        ),
                        # The venue's own declaration rode in on this record.
                        order_types=order_types_for(
                            rules, asset_class, self.config.exchange_id
                        ),
                        settlement_days=settlement,
                    )
                self._market_rules_cache[symbol] = rules
                self._keep_market_rules(symbol, rules)
                return rules
        logger.warning(
            "Bot %s: %s is absent from the venue's market list, so its order "
            "limits are unknown",
            self.bot_id,
            symbol,
        )
        return unread

    def _keep_market_rules(self, symbol: str, rules: "MarketRules") -> None:
        """Write ``rules``, which ``_market_rules_cache`` now holds for ``symbol``, as a rules line."""
        from dataclasses import asdict

        from ..core.trading_variables import RULES_LINE, keep_variable

        try:
            held = asdict(rules)
        except (TypeError, ValueError, RecursionError) as exc:
            logger.warning(
                "Bot %s: the %s rules were not kept: %s", self.bot_id, symbol, exc
            )
            return
        keep_variable(
            RULES_LINE,
            {"symbol": symbol, "rules": held},
            exchange=self.config.exchange_id,
            bot_id=self.bot_id,
        )

    def _warn_order(self, message: str) -> None:
        """Put ``message`` on the Console through ``bot.log`` and in the log,
        so an order the guard could not check is read where the operator
        watches."""
        logger.warning("Bot %s %s", getattr(self, "bot_id", "?"), message)
        bus = getattr(self, "_bus", None)
        if bus is None:
            return
        try:
            bus.emit("bot.log", bot_id=getattr(self, "bot_id", "?"), message=message)
        except Exception as exc:
            logger.debug("bot.log emit for an unchecked order raised: %s", exc)

    def _refuse_order(
        self,
        message: str,
        *,
        watch: OrderWatch,
        side: str,
        symbol: str,
        cause: str,
    ) -> None:
        """Put ``message`` on the Console through ``bot.log``, log it, keep ``cause`` on
        ``watch.refusal`` and write it through ``refusal_step``, then raise ``message``,
        so a refused order is read where the operator watches."""
        logger.error("Bot %s %s", getattr(self, "bot_id", "?"), message)
        watch.refusal = cause
        self.refusal_step(side, symbol, cause, watch)
        bus = getattr(self, "_bus", None)
        if bus is not None:
            try:
                bus.emit(
                    "bot.log",
                    bot_id=getattr(self, "bot_id", "?"),
                    message=message,
                )
            except Exception as exc:
                logger.debug("bot.log emit for a refused order raised: %s", exc)
        raise OrderRefused(message)

    def _report_held_order(
        self, watch: OrderWatch, side: str, symbol: str, reason: str
    ) -> None:
        """Keep ``reason`` on ``watch`` for the caller and write it through
        ``refusal_step``, and put one ``HELD`` line on the Console per ``side`` and
        ``reason``, and one per order an old price held."""
        watch.refusal = reason
        self.refusal_step(side, symbol, reason, watch)
        if reason != watch.aged:
            key = (reason, side)
            if key in self._held_orders_named:
                return
            self._held_orders_named.add(key)
        self._warn_order(
            f"HELD: {side} {symbol} is refused: {reason}. Nothing is submitted "
            f"and nothing is booked. API not called."
        )

    def held_by_age(self, watch: OrderWatch, side: str, symbol: str = "") -> bool:
        """True where an old price stops the decision ``watch`` follows, read between its
        waits; ``symbol`` is ``config.symbol`` where empty."""
        watch.aged = watch.price_wait()
        if not watch.aged:
            return False
        self._report_held_order(watch, side, symbol or self.config.symbol, watch.aged)
        return True

    @order_turn
    async def _book_taker_price(
        self, symbol: str, side: str, units: float, tick: Any
    ) -> tuple[Optional[float], str]:
        """``taker_limit_price`` of ``units`` over ``symbol``'s book, read once now: its
        offers for ``SIDE_BUY`` and its bids for ``SIDE_SELL``, with the words naming
        the read.

        The price is None, and the words name why, where the read raised or answered
        no level on that side.
        """
        from ..exchange.api_logger import asked_because
        from ..exchange.ccxt_connector import SYNC_CALL_TIMEOUT_SEC
        from .scrumming.sizing import SIDE_BUY, taker_limit_price

        named = "offer" if side == SIDE_BUY else "bid"
        try:
            with asked_because(
                f"the limit price of an order of {units:.8f} units of {symbol}",
                f"the order prices at the book's {named}s at its send",
            ):
                book = await asyncio.wait_for(
                    self.exchange.get_orderbook(symbol), timeout=SYNC_CALL_TIMEOUT_SEC
                )
        except Exception as exc:
            return None, (
                f"the venue's book could not be read ({type(exc).__name__}: {exc})"
            )
        levels = list(getattr(book, "asks" if side == SIDE_BUY else "bids", None) or [])
        price = taker_limit_price(levels, units, tick, side)
        if price is None:
            return None, f"the venue's book answered no {named}"
        return price, (
            f"the price the venue's {named}s reach for that size across the "
            f"{len(levels)} level(s) read"
        )

    @order_turn
    async def guarded_place_order(
        self,
        symbol: str,
        side: "OrderSide",
        order_type: "OrderType",
        amount: float,
        price: Optional[float] = None,
        purpose: str = "trade",
        watch: Optional[OrderWatch] = None,
    ) -> Optional[Order]:
        """Place an order through ``exchange.send_order``, with ``amount`` floored onto
        the market's own step by ``sized_order`` and a non-finite, non-positive or
        sub-minimum size refused with ``PRE-FLIGHT REJECTED``.

        A market order the venue cannot take as one, sized in units, goes as
        ``OrderType.IOC_LIMIT`` at the ``_book_taker_price`` of its size, and
        ``OrderWatch.sent`` names the order handed the venue.

        Answers None and keeps the text on ``OrderWatch.refusal`` while ``order_refusal``
        of ``watch`` answers, read here and after the waits below, with the send taken back.
        Answers None for a second send under an id ``IdempotencyLayer.in_flight`` names,
        and an ``id_refused`` id reads ``get_order_by_client_id`` and sends nothing.
        A send ``order_stayed_home`` proves refused goes back through ``withdraw_send``.
        ``order_step`` writes ``STEP_SENT`` before the send and ``STEP_ANSWERED`` or
        ``STEP_UNANSWERED`` after it, and ``refusal_step`` writes each refusal's cause.
        """
        from ..exchange.base import OrderHeld, OrderSide, OrderType

        # Exact type test: ``isinstance`` would admit bool, and every
        # comparison against NaN below is False.
        _side_str = "BUY" if side == OrderSide.BUY else "SELL"
        _watch = watch or self.order_watch()
        _watch.refusal = ""
        _hold = self.order_refusal(_watch)
        if _hold:
            self._report_held_order(_watch, _side_str, symbol, _hold)
            return None
        _amt_is_number = type(amount) in (int, float)
        _amt = 0.0
        if _amt_is_number:
            try:
                _amt = float(amount)
            except (TypeError, ValueError, OverflowError):
                # An int too large for a float has no usable size.
                _amt_is_number = False
                _amt = 0.0
        if not _amt_is_number or not math.isfinite(_amt) or _amt <= 0.0:
            # ``math.isfinite`` runs before the positivity test because
            # ``nan <= 0.0`` is False.
            self._refuse_order(
                f"PRE-FLIGHT REJECTED: {_side_str} {symbol} amount is not "
                f"a finite positive number: {amount!r} "
                f"(type {type(amount).__name__}). An amount that is not a "
                f"number cannot be sized, compared or sent, and this one "
                f"means an upstream value is already corrupt. "
                f"API not called.",
                watch=_watch,
                side=_side_str,
                symbol=symbol,
                cause="the order size is not a finite positive number",
            )

        # The market's own published rules. A rule the venue did not publish is
        # None, and None never satisfies a comparison the way 0.0 did.
        try:
            _rules = await self._get_market_rules(symbol)
        except Exception:
            from ..exchange.base import MarketRules as _MarketRules

            _rules = _MarketRules(read=False)

        if not _rules.read:
            self._warn_order(
                f"LIMITS NOT READ: {symbol} market record could not be "
                f"obtained, so no minimum size or cost is known for this "
                f"{_side_str} of {_amt:.10f}. The venue enforces its own; "
                f"Acervator checks nothing here."
            )

        # The bot's own expiry close, read before the venue's step below so a
        # raised size is stepped and its notional measured like any other.
        _expiry = expiry_close_decision(
            self.config, _rules, time.time(), self._expiry_start_s
        )
        if _expiry["acts"] and side == OrderSide.BUY:
            self._refuse_order(
                f"PRE-FLIGHT REJECTED: BUY {symbol} {_amt:.10f} is refused "
                f"{_expiry['days_left']:.2f} days before the venue expires "
                f"this contract, inside this bot's lead time of "
                f"{_expiry['lead_days']:.2f} days "
                f"({_expiry['mode']} mode, horizon "
                f"{_expiry['horizon_days']:.2f} days). The expiry close is "
                f"{_expiry['action']}, so nothing buys this contract again. "
                f"API not called.",
                watch=_watch,
                side=_side_str,
                symbol=symbol,
                cause=(
                    f"the contract expires in {_expiry['days_left']:.2f} days, inside "
                    f"the {_expiry['lead_days']:.2f}-day lead"
                ),
            )
        if (
            _expiry["acts"]
            and side == OrderSide.SELL
            and _expiry["action"] == EXPIRY_CLOSE_SELL_ALL
        ):
            # ``_current_holdings`` is the count itself. The fallback inverts
            # ``priced_usd``, which wrote ``position_value`` at
            # ``current_price``; the order's own price is a ladder rung and
            # sizes a fraction of the position out of the close.
            _position_usd = getattr(self.stats, "position_value", 0.0)
            _held = getattr(self, "_current_holdings", 0.0)
            _whole: Optional[float] = None
            _units_source = "the position value"
            if type(_held) in (int, float) and math.isfinite(_held) and _held > 0.0:
                _whole = float(_held)
                _units_source = "the held unit count"
            if _whole is None:
                _mark_usd = getattr(self.stats, "current_price", 0.0)
                _quote_usd = getattr(self, "_quote_to_usd", 1.0)
                if type(_mark_usd) in (int, float) and type(_quote_usd) in (int, float):
                    _mark_usd = float(_mark_usd) * (float(_quote_usd) or 1.0)
                _whole = whole_position_units(_position_usd, _mark_usd)
            from .gate_vocabulary import open_order_hold
            from .scrumming.sizing import SIDE_SELL

            _open_sale_units = self._open_order_units(SIDE_SELL)
            _open_sale_words = ""
            if _whole is not None and _open_sale_units > 0.0:
                _whole = max(0.0, _whole - _open_sale_units)
                _open_sale_words = (
                    f", past the {_open_sale_units:.10f} units in open sales this "
                    f"bot sent, the farthest "
                    f"{open_order_hold(self._farthest_open_order(SIDE_SELL))}"
                )
            if _whole is not None and _whole > _amt:
                self._warn_order(
                    f"EXPIRY CLOSE, SELL ALL: SELL {symbol} raised from "
                    f"{_amt:.10f} to {_whole:.10f}, counted from "
                    f"{_units_source}{_open_sale_words}, the whole position worth "
                    f"${_position_usd:.4f}, {_expiry['days_left']:.2f} days "
                    f"before expiry. One order, not a ladder rung."
                )
                _amt = _whole
                amount = _whole

        # Every live order passes here, so the venue's own step is applied at
        # the one submitting site and not at each composing site.
        from .scrumming.sizing import (
            BELOW_MINIMUM_AMOUNT,
            BELOW_ONE_UNIT,
            HELD_OUTSIDE_SESSION,
            MARKET_BUY_NAMES_CASH,
            SIDE_BUY,
            SIDE_SELL,
            booked_price,
            clearing_refusal,
            contract_count_note,
            contracts_for_units,
            market_unit_rule,
            outside_session,
            permitted_order_shape,
            position_minimum_refusal,
            session_unit_rule,
            size_shape_refusal,
            sized_order,
            units_for_contracts,
            bot_scrum_excess_usd,
            market_permits_close,
            market_replaces_market_order,
            untradeable_reason,
            variant_holds_market,
            venue_variant,
            whole_unit_buy_needs_limit,
        )

        _class = self._asset_class(symbol)
        # The market's own session overrides its step outside its normal hours,
        # so the moment is read here and not at a composing site.
        _now = time.time()
        # The venue names a permission per side, so the side is read here too.
        _side_name = SIDE_BUY if side == OrderSide.BUY else SIDE_SELL
        _rule = market_unit_rule(
            _rules, _class, self.config.exchange_id, _now, _side_name
        )

        # The clearing venue is read before the size shape and before the step,
        # at the one point every live order passes.
        _clearing_refusal = clearing_refusal(_rules, self.config.exchange_id)
        if _clearing_refusal:
            self._refuse_order(
                f"PRE-FLIGHT REJECTED: {_side_str} {symbol} {_amt:.10f}: "
                f"{_clearing_refusal}. The market is still read and still "
                f"charted. "
                f"API not called.",
                watch=_watch,
                side=_side_str,
                symbol=symbol,
                cause=_clearing_refusal,
            )

        # The product's own permission set names which size shapes each side may
        # take, so a shape it refuses is refused here and never at the step.
        _shape_refusal = size_shape_refusal(_rules, _side_name, _now)
        if _shape_refusal:
            self._refuse_order(
                f"PRE-FLIGHT REJECTED: {_side_str} {symbol} {_amt:.10f}: "
                f"{_shape_refusal}. The market is still read and still "
                f"charted. "
                f"API not called.",
                watch=_watch,
                side=_side_str,
                symbol=symbol,
                cause=_shape_refusal,
            )
        _shape = permitted_order_shape(_rules, _side_name, _now)
        # The permission sized the amount where it answers, so the refusal and
        # the notice name the shape it left. Empty otherwise.
        _shape_note = (
            ""
            if _shape is None
            else (
                f" The venue permits this {_side_name} as {_shape} at this "
                f"hour, so the order names that shape."
            )
        )
        # The venue's size field names contracts on a contract market, and its
        # step is a step in contracts, so the unit count divides before it.
        _contracts = contracts_for_units(_amt, _rules.contract_size)
        _sized = sized_order(_contracts, _rule, _rules)
        # The contract size named the amount where the venue published one, so
        # every size line carries both counts. Empty otherwise.
        _contract_note = contract_count_note(_amt, _rules.contract_size)
        if _contract_note:
            _contract_note = f" {_contract_note}"
        # The session sized the amount where it answers, so the refusal and the
        # notice name it rather than the step it overrode. Empty otherwise.
        _session_note = (
            ""
            if session_unit_rule(getattr(_rules, "session", None), _now) is None
            else (
                f" The venue's {_rules.session} session takes a whole unit "
                f"alone at this hour, so the step did not size it."
            )
        )

        if _sized.refusal == BELOW_MINIMUM_AMOUNT:
            self._refuse_order(
                f"PRE-FLIGHT REJECTED: {_side_str} {symbol} amount "
                f"{_amt:.10f} is below min_amount {_rules.min_amount} "
                f"on a size increment of {_rules.amount_increment}. "
                f"{BELOW_MINIMUM_AMOUNT}.{_shape_note}{_session_note}"
                f"{_contract_note} "
                f"API not called.",
                watch=_watch,
                side=_side_str,
                symbol=symbol,
                cause=f"{_amt:.10f} units is {BELOW_MINIMUM_AMOUNT}",
            )

        if _sized.refusal == BELOW_ONE_UNIT:
            self._refuse_order(
                f"PRE-FLIGHT REJECTED: {_side_str} {symbol} amount "
                f"{_amt:.10f} floors to nothing on a size increment of "
                f"{_rules.amount_increment}. {BELOW_ONE_UNIT}.{_shape_note}"
                f"{_session_note}{_contract_note} "
                f"API not called.",
                watch=_watch,
                side=_side_str,
                symbol=symbol,
                cause=f"{_amt:.10f} units floors to nothing on the venue's step",
            )

        if _sized.refusal:
            self._refuse_order(
                f"PRE-FLIGHT REJECTED: {_side_str} {symbol} amount "
                f"{_amt:.10f} cannot be sized to this market: "
                f"{_sized.refusal}. The venue published a size increment of "
                f"{_rules.amount_increment} and a minimum size of "
                f"{_rules.min_amount}, and no rule is cited for "
                f"{_class} on {self.config.exchange_id}. The market is still "
                f"read and still charted.{_shape_note}{_session_note}"
                f"{_contract_note} "
                f"API not called.",
                watch=_watch,
                side=_side_str,
                symbol=symbol,
                cause=f"the size cannot be sized to this market: {_sized.refusal}",
            )

        # A venue that published no step and a pair with no cited rule both
        # leave the amount as it came in, and neither refuses on that ground.
        if 0.0 < _sized.units < _contracts:
            self._warn_order(
                f"SIZED ON THE VENUE'S STEP: {_side_str} {symbol} "
                f"{_contracts:.10f} to {_sized.units:.10f} on a size increment "
                f"of {_rules.amount_increment} ({_sized.source})."
                f"{_shape_note}{_session_note}{_contract_note}"
            )
            _contracts = _sized.units
            _amt = units_for_contracts(_contracts, _rules.contract_size)
            amount = _amt

        # The venue books a price on its own tick, so the order carries the
        # price it would book. The library steps it again at the submitting
        # site, onto the same step, and agrees over every tick measured.
        if price is not None:
            _named_px = price
            price = booked_price(_rules, price)
            if price != _named_px:
                self._warn_order(
                    f"PRICED ON THE VENUE'S TICK: {_side_str} {symbol} "
                    f"{_amt:.10f} at ${float(_named_px):.8f} books at "
                    f"${float(price):.8f} on a price tick of "
                    f"{_rules.price_step(float(_named_px))}."
                )

        if _rules.min_cost is not None and price is not None:
            try:
                _px = float(price)
            except (TypeError, ValueError):
                _px = 0.0
            if _px > 0:
                # The venue books a price on its own tick, so min_cost is
                # compared against the notional at that price.
                _booked_px = _rules.price_on_tick(_px)
                if _booked_px is None or _booked_px <= 0.0:
                    _booked_px = _px
                _notional = _amt * _booked_px
                if _notional < _rules.min_cost:
                    self._refuse_order(
                        f"PRE-FLIGHT REJECTED: {_side_str} {symbol} notional "
                        f"${_notional:.4f} ({_amt:.10f} \u00d7 ${_px:.8f}) "
                        f"is below min_cost ${_rules.min_cost:.4f}. "
                        f"Priced at ${_booked_px:.8f} on a price tick of "
                        f"{_rules.price_step(_px)}. "
                        f"API not called.",
                        watch=_watch,
                        side=_side_str,
                        symbol=symbol,
                        cause=(
                            f"the order's ${_notional:.4f} is below the venue's "
                            f"${_rules.min_cost:.4f} minimum"
                        ),
                    )

        # Last point before any venue contact, so a hold can only stop an order
        # that every check above already passed.
        if outside_session(_rules.session, time.time()):
            _watch.refusal = f"the market is {HELD_OUTSIDE_SESSION} ({_rules.session})"
            self.refusal_step(_side_str, symbol, _watch.refusal, _watch)
            self._warn_order(
                f"HELD: {_side_str} {symbol} {_amt:.10f} is "
                f"{HELD_OUTSIDE_SESSION} ({_rules.session}). Nothing is "
                f"submitted and no state changes; the next tick decides "
                f"again. API not called."
            )
            return None

        from .bot_variants import (
            EXTRACTOR_EXCESS_USD,
            OPENING_MINIMUM,
            SCRUMMING_PREFLIGHT,
            owns,
        )

        _ref_px = 0.0
        if price is not None and type(price) in (int, float):
            _ref_px = float(price)
        if not math.isfinite(_ref_px) or _ref_px <= 0.0:
            _ref_px = float(getattr(self.stats, "current_price", 0.0) or 0.0)
        if not math.isfinite(_ref_px) or _ref_px <= 0.0:
            _ref_px = 0.0
        _variant = self.bot_variant(_ref_px or None, _rules)
        _scrumming = owns(_variant, SCRUMMING_PREFLIGHT)
        # A Scrumming bot's own Target Balance and interval give the excess a scrum submits.
        _excess = (
            bot_scrum_excess_usd(
                getattr(self, "_target_balance", None),
                getattr(self.config, "scrumming_interval_pct", None),
            )
            if _scrumming
            else EXTRACTOR_EXCESS_USD
        )
        _rate = self.quote_rate()
        _mechanic = venue_variant(_rules, _ref_px or None, _excess, rate=_rate)

        # A position open in an expiring market must still close, so a SELL passes where a BUY refuses.
        _closing = (
            market_permits_close(_rules, _ref_px or None, _excess, rate=_rate)
            and side == OrderSide.SELL
        )

        _held = not _scrumming or variant_holds_market(
            _rules,
            _class,
            self.config.exchange_id,
            _ref_px or None,
            _excess,
            rate=_rate,
        )
        if not _held and not _closing:
            self._refuse_order(
                f"PRE-FLIGHT REJECTED: {_side_str} {symbol} needs a bot "
                f"variant the program does not hold. "
                f"{untradeable_reason(_rules, _ref_px or None, _excess, asset_class=_class, venue=self.config.exchange_id, rate=_rate)}. "
                f"The market is still read and still charted. "
                f"API not called.",
                watch=_watch,
                side=_side_str,
                symbol=symbol,
                cause="the market needs a bot variant the program does not hold",
            )

        # Whole Unit Scrumming opens at two units, so one unit can go back and leave a position.
        _whole = owns(_variant, OPENING_MINIMUM)
        _opening = position_minimum_refusal(
            symbol,
            _amt,
            _ref_px,
            _rule if _whole else None,
            getattr(self.stats, "position_value", 0.0),
            whole_unit_opening_units(self.config),
        )
        if (
            _opening
            and side == OrderSide.BUY
            and self.variant_reaches(OPENING_MINIMUM, _ref_px or None)
        ):
            self._refuse_order(
                f"PRE-FLIGHT REJECTED: BUY {_opening} API not called.",
                watch=_watch,
                side=_side_str,
                symbol=symbol,
                cause=_opening,
            )

        if _closing:
            _left = _rules.days_to_expiry(time.time())
            _left_text = "an unreadable number of" if _left is None else f"{_left:.2f}"
            _lead = _expiry["lead_days"]
            _lead_text = "no" if _lead is None else f"{_lead:.2f}"
            # The BUY refusal above fires only while the close acts, so the
            # notice claims it only then.
            _rebuy_text = (
                "A BUY is refused and nothing rebuys it"
                if _expiry["acts"]
                else "A BUY into it still passes until the lead time is reached"
            )
            self._warn_order(
                f"CLOSING AN EXPIRING MARKET: SELL {symbol} {_amt:.10f} is "
                f"submitted, and the venue expires this contract in "
                f"{_left_text} days ({_variant}, {_mechanic}). {_rebuy_text}. The bot's "
                f"expiry close is {_expiry['action']} at {_lead_text} days of "
                f"lead ({_expiry['mode']} mode, horizon "
                f"{_expiry['horizon_days']:.2f} days); {_expiry['reason']}."
            )

        # A market order the venue cannot take as one, sized in units, goes as an
        # immediate-or-cancel limit order priced off the venue's own book.
        _taker_reason = ""
        if order_type == OrderType.MARKET:
            from .scrumming.sizing import NO_MARKET_ORDER

            if market_replaces_market_order(
                _rules, _ref_px or None, _excess, moment_s=_now, rate=_rate
            ):
                _taker_reason = NO_MARKET_ORDER
            elif side == OrderSide.BUY and whole_unit_buy_needs_limit(
                symbol, self.config.exchange_id, _rule
            ):
                _taker_reason = MARKET_BUY_NAMES_CASH
        if _taker_reason:
            _taker_px, _book_read = await self._book_taker_price(
                symbol, _side_name, _contracts, _rules.price_increment
            )
            if _taker_px is None:
                self._refuse_order(
                    f"PRE-FLIGHT REJECTED: {_side_str} {symbol} {_contracts:.10f} "
                    f"goes as an immediate-or-cancel limit order, because "
                    f"{_taker_reason}, and {_book_read}. "
                    f"API not called.",
                    watch=_watch,
                    side=_side_str,
                    symbol=symbol,
                    cause=_book_read,
                )
            order_type = OrderType.IOC_LIMIT
            price = _taker_px
            self._warn_order(
                f"IMMEDIATE-OR-CANCEL LIMIT: {_side_str} {symbol} "
                f"{_contracts:.10f} at ${_taker_px:.8f}, {_book_read}, on a price "
                f"tick of {_rules.price_increment}, because {_taker_reason} "
                f"({_variant}, {_mechanic}). The venue fills it at once and "
                f"cancels any part it cannot fill."
            )

        # The venue's size field names contracts, so the count it receives is
        # the contract count and the unit count is what the bot holds.
        _submit_note = contract_count_note(_amt, _rules.contract_size)
        if _submit_note:
            self._warn_order(
                f"SIZED IN CONTRACTS: {_side_str} {symbol} names "
                f"{_contracts:.10f} contracts on a size step of "
                f"{_rules.amount_increment}. {_submit_note}"
            )
        amount = _contracts

        # An order in hand ends the coid; a send with no answer keeps it for a resend.
        from ..exchange.ccxt_connector import order_stayed_home
        from ..exchange.idempotency import (
            TradeIntent,
            get_idempotency_layer,
            refuses_used_id,
        )

        _idem = get_idempotency_layer()
        _intent = TradeIntent(
            symbol=symbol,
            side="buy" if side == OrderSide.BUY else "sell",
            amount=float(amount),
            price=float(price) if price is not None else None,
            bot_id=getattr(self, "bot_id", "?"),
            purpose=purpose,
        )
        if _idem.in_flight(_intent):
            _watch.refusal = (
                "an order under this decision still waits on the venue's answer"
            )
            self.refusal_step(_side_str, symbol, _watch.refusal, _watch)
            self._warn_order(
                f"SECOND SEND REFUSED: {_side_str} {symbol} {_amt:.10f} is held: an "
                f"order under this decision still waits on the venue's answer. "
                f"API not called."
            )
            return None
        _repeated = _idem.holds(_intent)
        _read_only = _idem.id_refused(_intent)
        _price_read = float(price or self.stats.current_price or 0.0)
        _coid = _idem.derive_coid(_intent, _price_read, _amt)

        from ..exchange.api_logger import asked_because
        from .container.config import contract_margin
        from .container.order_path import (
            STEP_ANSWERED,
            STEP_SENT,
            STEP_UNANSWERED,
            answered_words,
        )
        from .container.order_watch import sent_phrase
        from .scrumming.sizing import market_buy_names_cash

        _watch.sent = (
            sent_phrase(
                _side_name,
                order_type,
                float(amount),
                None if price is None else float(price),
                "contracts" if _submit_note else "units",
                order_type == OrderType.MARKET
                and side == OrderSide.BUY
                and market_buy_names_cash(symbol, self.config.exchange_id),
            )
            + _watch.reentry
        )
        if not _read_only:
            self.order_step(STEP_SENT, _side_str, symbol, _watch.sent, client_id=_coid)

        try:
            if _read_only:
                with asked_because(
                    f"the answer of the send under {_coid}",
                    "the venue refused this decision's id as used, so the decision "
                    "reads that order in place of a send",
                ):
                    order = await self.exchange.get_order_by_client_id(
                        _coid, symbol, _idem.issued_at(_coid)
                    )
            else:
                with asked_because(
                    f"the {_side_str} of {symbol} under {_coid}",
                    f"the {purpose.split(':')[-1]} decision fired",
                ):
                    order = await self.exchange.send_order(
                        symbol,
                        side,
                        order_type,
                        amount,
                        price,
                        client_order_id=_coid,
                        hold_reason=partial(self.order_refusal, _watch),
                        margin=contract_margin(self.config),
                    )
        except OrderHeld as _held:
            _idem.withdraw_send(_intent, _price_read, _amt)
            self._report_held_order(_watch, _side_str, symbol, str(_held))
            return None
        except (asyncio.CancelledError, Exception) as _refused:
            _said = f"{type(_refused).__name__}: {_refused}"
            if refuses_used_id(_refused):
                _idem.note_id_refused(_intent)
                self._warn_order(
                    f"USED ID HELD: the venue refused id {_coid} as used and its "
                    f"order could not be read. Nothing more goes out under this "
                    f"{_side_str} decision: each try reads that order, and the "
                    f"holdings audit can end the id."
                )
                _watch.refusal = (
                    f"the venue holds client id {_coid} as used, and its order could "
                    f"not be read"
                )
                self.refusal_step(_side_str, symbol, _watch.refusal, _watch, _coid)
            elif not _read_only and order_stayed_home(_refused):
                _idem.withdraw_send(_intent, _price_read, _amt)
                _watch.refusal = (
                    str(_refused)
                    if isinstance(_refused, OrderRefused)
                    else f"the venue refused it: {_said}"
                )
                self.refusal_step(_side_str, symbol, _watch.refusal, _watch, _coid)
            else:
                from ..exchange.ccxt_connector import send_unanswered

                if not _read_only:
                    _lost = _idem.held_send(_intent)
                    if _lost is not None:
                        self._warn_order(_lost.lost_line(_refused))
                _silent = send_unanswered(_refused)
                _watch.refusal = _watch.logged = (
                    f"the venue gave no answer: {_said}"
                    if _silent
                    else f"the venue answered with an error: {_said}"
                )
                self.order_step(
                    STEP_UNANSWERED if _silent else STEP_ANSWERED,
                    _side_str,
                    symbol,
                    f"{_watch.refusal}; no order is known, so the client id stays held "
                    f"and the next send of this decision reads the venue under it",
                    client_id=_coid,
                )
            raise
        finally:
            _idem.end_flight(_intent)
            # Every live order passes here, answered or not, so its balance window ends here.
            self._invalidate_symbol_balances(symbol)
        _ended = _idem.end_retry(_intent)
        if _repeated:
            if _ended is not None:
                self._warn_order(
                    _ended.ended_line(
                        "a read of its used id found its order"
                        if _read_only
                        else f"the venue answered send {len(_ended.sizes)}"
                    )
                )
                self._return_audit_adoption(_ended, finite_reading(order.filled))
            self._audit_next_tick()
        # A create reply can name no amount, and _hold_resting_order reads this one.
        if finite_reading(order.amount) <= 0.0:
            order.amount = float(amount)
        _answer = answered_words(order, finite_reading(order.amount))
        self.order_step(
            STEP_ANSWERED,
            _side_str,
            symbol,
            f"the order read under its used id: {_answer}" if _read_only else _answer,
            order_id=getattr(order, "id", ""),
            client_id=_coid,
        )
        self._note_open_order(
            str(getattr(order, "id", "") or ""),
            "buy" if side == OrderSide.BUY else "sell",
            symbol,
            self._order_rests(order, finite_reading(order.filled), float(amount)),
        )
        self._note_rezero_send(purpose, side == OrderSide.BUY)
        self._hold_order_facts(order)
        return order

    def _note_rezero_send(self, purpose: str, buys: bool) -> None:
        """Stamp ``rezero_read`` and ``rezero_side``, and log ``TRADE_NOW_LINE``, for an answered ``REZERO_PURPOSES`` order."""
        from .vote_boost import FOLD_SIDE, SCRUM_SIDE
        from .zone_phase import REZERO_PURPOSES, TRADE_NOW_LINE, TRADE_NOW_SIDE_WORDS

        if purpose not in REZERO_PURPOSES:
            return
        self.rezero_read = self.zone_reads
        self.rezero_side = FOLD_SIDE if buys else SCRUM_SIDE
        bus = getattr(self, "_bus", None)
        if bus is None:
            return
        line = TRADE_NOW_LINE.format(side=TRADE_NOW_SIDE_WORDS[self.rezero_side])
        try:
            bus.emit("bot.log", bot_id=getattr(self, "bot_id", "?"), message=line)
        except Exception as exc:
            logger.debug("bot.log emit for a Trade Now line raised: %s", exc)

    def _audit_next_tick(self) -> None:
        """Ask for a holdings audit at the top of the next tick, where a subclass runs
        one: this answer may hold units an earlier audit already adopted."""

    def _return_audit_adoption(self, send: Any, filled_units: float) -> None:
        """Undo up to ``filled_units`` of what audits moved on their own while ``send``
        was held, where a subclass keeps a lot book; the caller books the answer."""
        del send, filled_units

    def tick_loop_alive(self) -> bool:
        """True while ``_run_with_guard`` runs in ``_task``."""
        return bool(self._task and not self._task.done())

    async def start(self) -> None:
        """Leave one live ``_run_with_guard`` task: launch one, or ``resume`` the one the
        bot already has, in any state."""
        _loop_alive = self.tick_loop_alive()
        if _loop_alive and self.state not in (BotState.PAUSED, BotState.ERROR):
            logger.warning("Bot %s already running", self.bot_id)
            return
        _hold = self.order_hold_reason()
        if _hold:
            _tail = " Its tick loop is still running." if _loop_alive else ""
            self._warn_order(f"START WAITS: {_hold}.{_tail}")
        if _hold and _loop_alive:
            return

        # A fresh start reports no error from the previous run.
        self.stats.last_error = ""
        self.stats.consecutive_errors = 0
        if getattr(self, "_manual_fire_pending", False):
            from .container.press_outcome import PRESS_REFUSED

            self._manual_fire_pending = False
            self.note_press(PRESS_REFUSED, FIRE_NEEDS_A_TICK)
            self._warn_order(f"MANUAL FIRE DROPPED: {FIRE_NEEDS_A_TICK}.")

        if _loop_alive:
            await self.resume()
            return

        self.state = BotState.STARTING
        self._stop_event.clear()
        self._pause_event.set()
        self._start_time = time.monotonic()
        self._expiry_start_s = time.time()
        if self._data_pool:
            self._data_pool.register(
                self.config.exchange_id,
                self.config.symbol,
                getattr(self.config, "ta_timeframe", "1h"),
            )
        self._task = asyncio.create_task(self._run_with_guard())
        from ..core.notifications import BOT_STARTED_TOPIC

        self._bus.emit(BOT_STARTED_TOPIC, bot_id=self.bot_id, config=self.config)
        logger.info("Bot %s starting on %s", self.bot_id, self.config.symbol)

    async def restart(self) -> None:
        """``stop``, then ``start`` once the loop has ended."""
        await self.stop()
        await self.start()

    async def stop(self) -> None:
        """Stop the trading loop task and unregister from the data pool."""
        from ..core.notifications import BOT_STOPPED_TOPIC

        self._stop_event.set()
        self._pause_event.set()  # Unpause so the loop can exit
        while self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._stop_event.set()
        self.state = BotState.STOPPED
        self.stats.uptime_seconds = time.monotonic() - self._start_time
        if self._data_pool:
            self._data_pool.unregister(
                self.config.exchange_id,
                self.config.symbol,
                getattr(self.config, "ta_timeframe", "1h"),
            )
        self._bus.emit(BOT_STOPPED_TOPIC, bot_id=self.bot_id, config=self.config)
        logger.info("Bot %s stopped", self.bot_id)

    async def pause(self) -> None:
        """Suspend the trading loop and set state PAUSED."""
        self._pause_event.clear()
        self.state = BotState.PAUSED
        self._bus.emit("bot.paused", bot_id=self.bot_id)

    async def resume(self) -> None:
        """Resume from paused state."""
        self._pause_event.set()
        self.state = BotState.RUNNING
        self._bus.emit("bot.resumed", bot_id=self.bot_id)

    async def _run_with_guard(self) -> None:
        """Run ``tick`` once per fleet-clock block of this bot's venue until stopped,
        emitting ``bot.error`` on failure and cooling down after
        ``MAX_CONSECUTIVE_ERRORS``."""
        from ..core.notifications import BOT_ERROR_TOPIC
        from ..exchange.fleet_clock import venue_clock

        if self.state == BotState.STARTING:
            self.state = BotState.RUNNING
        clock = venue_clock(str(getattr(self.config, "exchange_id", "") or ""))
        try:
            while not self._stop_event.is_set():
                try:
                    await self._pause_event.wait()
                    if self._stop_event.is_set():
                        break

                    block_s = await clock.next_block(
                        self._fleet_block_s, self._venue_attended()
                    )
                    self._fleet_block_s = block_s
                    try:
                        await self.tick()
                    finally:
                        clock.checked(block_s)

                    self.stats.consecutive_errors = 0
                    # Only ERROR is cleared; COOLDOWN and PAUSED own
                    # their own transitions.
                    if self.state == BotState.ERROR:
                        self.state = BotState.RUNNING

                    # Heartbeat so uptime_seconds moves while running.
                    if self._start_time:
                        self.stats.uptime_seconds = time.monotonic() - self._start_time

                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    self.stats.consecutive_errors += 1
                    self.stats.total_errors += 1  # Cumulative; never reset.
                    self.stats.last_error = f"{type(exc).__name__}: {exc}"
                    # ERROR is set on the first failed tick, not the fifth.
                    self.state = BotState.ERROR
                    logger.error(
                        "Bot %s error (%d/%d, lifetime %d): %s",
                        self.bot_id,
                        self.stats.consecutive_errors,
                        self.MAX_CONSECUTIVE_ERRORS,
                        self.stats.total_errors,
                        exc,
                    )
                    self._bus.emit(
                        BOT_ERROR_TOPIC,
                        bot_id=self.bot_id,
                        error=str(exc),
                        consecutive=self.stats.consecutive_errors,
                        config=self.config,
                    )

                    if self.stats.consecutive_errors >= self.MAX_CONSECUTIVE_ERRORS:
                        self.state = BotState.COOLDOWN
                        self._bus.emit("bot.cooldown", bot_id=self.bot_id)
                        logger.warning(
                            "Bot %s entering cooldown for %ds",
                            self.bot_id,
                            self.COOLDOWN_SECONDS,
                        )
                        await asyncio.sleep(self.COOLDOWN_SECONDS)
                        self.stats.consecutive_errors = 0
                        if self.state == BotState.COOLDOWN:
                            self.state = (
                                BotState.RUNNING
                                if self._pause_event.is_set()
                                else BotState.PAUSED
                            )

        except asyncio.CancelledError:
            pass
        finally:
            self.stats.uptime_seconds = time.monotonic() - self._start_time

    def _venue_attended(self) -> bool:
        """True while a ``BotManager._refresh_exchange`` attends this bot's venue, so its blocks land on the
        venue's clock."""
        pool = self._data_pool
        if pool is None:
            return False
        exch_id = str(getattr(self.config, "exchange_id", "") or "")
        return pool.shared_reads(exch_id).attendant is not None

    async def tick(self) -> None:
        """One iteration of the trading loop; subclasses must override."""
        raise NotImplementedError("Subclasses must implement tick()")

    def get_status(self) -> dict:
        """Return a snapshot of the bot's state and stats."""
        from .container.press_outcome import PRESS_OUTCOME_FIELD
        from .zone_phase import ZONE_COUNT_KEY, count_fields

        scrum_mode = getattr(self, "scrum_target_mode", None)
        armed_action = getattr(self, "armed_action", None)
        anchor_tb = getattr(self, "_anchor_target_balance", None)
        ceiling_usd = getattr(self, "position_ceiling_usd", None)
        ceiling_ratio = getattr(self, "ceiling_ratio", None)
        fold_taper = getattr(self, "fold_size_taper", 1.0)
        lot_book_total = getattr(self, "_lot_book_total", None)

        return {
            ZONE_COUNT_KEY: count_fields(getattr(self, "zone_count", None)),
            "bot_id": self.bot_id,
            "state": self.state.value,
            "hold_reason": self.order_hold_reason(),
            "first_buy_hold": self.first_buy_hold(),
            PRESS_OUTCOME_FIELD: self.press_reading(),
            "exchange": self.config.exchange_id,
            "symbol": self.config.symbol,
            "asset_class": self._asset_class(self.config.symbol),
            "mode": self.config.mode.value,
            "scrum_target_mode": scrum_mode,
            "armed_action": armed_action,
            "anchor_target_balance": anchor_tb,
            "position_ceiling_enabled": getattr(
                self.config, "position_ceiling_enabled", False
            ),
            "position_ceiling_multiple": ceiling_multiple(self.config),
            "position_ceiling_usd": ceiling_usd,
            "ceiling_ratio": ceiling_ratio,
            "fold_size_taper": fold_taper,
            "detonation_enabled": getattr(self.config, "detonation_enabled", False),
            "detonation_timeframe": getattr(self.config, "detonation_timeframe", "1d"),
            "detonation_confidence_min": float(
                getattr(
                    self.config,
                    "detonation_confidence_min",
                    DETONATION_CONFIDENCE_MIN_DEFAULT,
                )
            ),
            "target_balance": self.config.target_balance,
            # Runtime values the bot trades against; config.target_balance
            # above is the operator's unchanged input.
            "live_target_balance": float(getattr(self, "_target_balance", 0.0) or 0.0),
            "surplus_past_cap_usd": float(
                getattr(self, "_surplus_past_cap_usd", 0.0) or 0.0
            ),
            "fold_cycle_cap_consumed": float(
                getattr(self, "_fold_cycle_cap_consumed", 0.0) or 0.0
            ),
            "cycle_growth_budget_usd": round(
                float(getattr(self, "cycle_growth_cap_usd", 0.0) or 0.0), 8
            ),
            "ta_timeframe": getattr(self.config, "ta_timeframe", "1h") or "1h",
            "current_holdings": float(getattr(self, "_current_holdings", 0.0)),
            # The last venue reading an audit recorded, net of the personal
            # hold and of sibling bots. Zero until an audit has run.
            "audited_venue_units": float(
                getattr(self, "_audited_venue_units", 0.0) or 0.0
            ),
            # The lot total the holdings audit compares; None where none is read.
            "lot_book_units": lot_book_total() if callable(lot_book_total) else None,
            # Why the last fill-fired venue read refused, empty while the
            # reading above is the one that read landed.
            "venue_units_refusal": str(getattr(self, "_venue_units_refusal", "") or ""),
            # 1.0 for USD-quoted pairs.
            "quote_to_usd": float(getattr(self, "_quote_to_usd", 1.0) or 1.0),
            "stats": {
                **self.stored_trade_stats(),
                "trade_volume": round(self.stats.trade_volume, 2),
                "realised_pnl": round(self.stats.realised_pnl, 4),
                "unrealised_pnl": round(self.stats.unrealised_pnl, 4),
                "active_buys": self.stats.active_buy_orders,
                "active_sells": self.stats.active_sell_orders,
                "current_price": self.stats.current_price,
                "position_value": round(getattr(self.stats, "position_value", 0.0), 4),
                "extended_positions": self.stats.extended_positions_created,
                # Live elapsed time while RUNNING or STARTING; the
                # stored value otherwise.
                "uptime": round(
                    (
                        (time.monotonic() - self._start_time)
                        if (
                            self._start_time
                            and self.state in (BotState.RUNNING, BotState.STARTING)
                        )
                        else self.stats.uptime_seconds
                    ),
                    1,
                ),
                "last_error": self.stats.last_error,
                # This bot's own accumulators, from self.stats.
                "total_scrummed_usd": round(
                    getattr(self.stats, "total_scrummed_usd", 0.0), 4
                ),
                "total_folded_usd": round(
                    getattr(self.stats, "total_folded_usd", 0.0), 4
                ),
                "ytd_scrummed_usd": round(
                    getattr(self.stats, "ytd_scrummed_usd", 0.0), 4
                ),
                "ytd_folded_usd": round(getattr(self.stats, "ytd_folded_usd", 0.0), 4),
                # Exchange-pulled. The Swarm locust reads these three to place
                # a bot in a growth stage; a zero fresh_ts means no reading.
                "realized_pnl_exchange": round(
                    float(getattr(self.stats, "realized_pnl_exchange", 0.0) or 0.0), 4
                ),
                "cost_basis_total_exchange": round(
                    float(getattr(self.stats, "cost_basis_total_exchange", 0.0) or 0.0),
                    4,
                ),
                "exchange_data_fresh_ts": float(
                    getattr(self.stats, "exchange_data_fresh_ts", 0.0) or 0.0
                ),
                # Saved beside the figure it describes, so a restart draws the
                # last complete reading instead of recomputing a short one.
                "fill_history_complete": bool(
                    getattr(self.stats, "fill_history_complete", False)
                ),
            },
            # A single bot's portfolio contribution is its position
            # value.
            "portfolio_value": round(
                getattr(self.stats, "position_value", 0.0) or 0.0, 4
            ),
            # Defaults stand in until a tick writes _last_gate_state.
            "auto_fire": dict(
                getattr(
                    self,
                    "_last_gate_state",
                    {
                        "scrum_armed": False,
                        "fold_armed": False,
                        "scrum_blockers": ["pre-tick"],
                        "fold_blockers": ["pre-tick"],
                        "evaluated_at_tick": 0,
                    },
                )
            ),
        }

    def settings_record(self) -> dict:
        """This bot's saved settings: ``config`` with its mode, and the phantom values no ``BotConfig`` field carries."""
        from .container.config import saved_config

        state: dict = {"config": saved_config(self.config)}
        state["config"]["mode"] = self.config.mode.value

        # Persist the phantom flag so an explicit OFF survives restart.
        if hasattr(self, "_phantoms_enabled"):
            state["phantoms_enabled"] = bool(self._phantoms_enabled)

        # The key spells the field and the attribute: phantom_timeframes.
        # Every name the bot holds is written, however many, so a set of
        # several survives a restart instead of falling back to a default.
        # The one active name and the names the limit set aside are both
        # written, so a save never loses a timeframe the operator chose.
        _phantom_held = list(getattr(self, "_phantom_timeframes", None) or []) + list(
            getattr(self, "_phantom_tf_set_aside", None) or []
        )
        _phantom_tfs = sorted(
            {str(one) for one in _phantom_held if str(one) in ALL_TIMEFRAMES},
            key=list(ALL_TIMEFRAMES).index,
        )
        if _phantom_tfs:
            state["phantom_timeframes"] = _phantom_tfs

        # The coordinator owns the count; no BotConfig field carries it.
        _coordinator = getattr(self, "_coordinator", None)
        _lock_candles = getattr(_coordinator, "lock_candle_count", None)
        if _lock_candles is not None:
            state["lock_candle_count"] = int(_lock_candles)
        return state

    def get_full_state(self) -> dict:
        """Export config, stats and per-mode runtime state for persistence."""
        from dataclasses import asdict

        settings = self.settings_record()
        state = {
            "bot_id": self.bot_id,
            "state_when_saved": self.state.value,
            "config": settings.pop("config"),
            "stats": asdict(self.stats),
            "saved_at": time.time(),
        }
        state.update(settings)

        # Fetched by name: this parent does not define the exporter.
        _export_scrumming = getattr(self, "export_scrumming_state", None)
        if _export_scrumming is not None:
            try:
                state["scrumming_state"] = _export_scrumming()
            except Exception as exc:
                logger.warning(
                    "export_scrumming_state failed on %s: %s", self.bot_id, exc
                )

        # Fetched by name; the mode check comes first.
        _export_extractor = getattr(self, "export_state", None)
        if self.config.mode == BotMode.EXTRACTOR and _export_extractor is not None:
            try:
                state["extractor_state"] = _export_extractor()
            except Exception as exc:
                logger.warning(
                    "export_state (extractor) failed on %s: %s", self.bot_id, exc
                )

        return state


def _listed_count(value: Any) -> int:
    """The length of ``value`` when it is a list or a tuple, else 0."""
    return len(value) if isinstance(value, (list, tuple)) else 0


def saved_record_sizes(records: Any) -> tuple[int, int]:
    """The main lots and fold tranches the saved ``records`` map carries, a record,
    a ``scrumming_state`` or a list of another type counting as none."""
    lots = 0
    tranches = 0
    for record in records.values() if isinstance(records, dict) else ():
        saved = record.get("scrumming_state") if isinstance(record, dict) else None
        if not isinstance(saved, dict):
            continue
        lots += _listed_count(saved.get("main_lots"))
        tranches += _listed_count(saved.get("fold_tranches"))
    return lots, tranches


class BotManager(StateRestoreMixin, BotRegistryMixin, FleetAggregationMixin):
    """Registry for every ``BotContainer``: register, start, stop, pause,
    aggregate fleet stats, and save or restore state."""

    def __init__(self, bus=None) -> None:
        """Subscribe two handlers on ``bus``, defaulting to the
        process-wide bus."""
        self._bots: dict[str, BotContainer] = {}
        # Retained so detach_bus can retract them.
        self._bus_unsubs: list = []
        self._restore_ledger: dict[str, str] = {}  # bot_id -> reason
        self._boot_state_records: dict = {}  # bot_id -> record
        self._restore_completed: bool = False
        from .container.fleet_changes import FleetChanges

        self._fleet_changes = FleetChanges()
        self._bus = bus if bus is not None else get_event_bus()
        self._state_manager = None
        self._ta_weights: Optional[dict] = None  # set from the settings store
        self._venue_class_of: Optional[Callable[[Any], str]] = None
        self._data_pool = None  # one MarketDataPool shared by every bot
        self._ticker_refresh_task = None
        self._ticker_refresh_stop = False
        from .pnl_periods import PnlReader

        self._pnl_reader = PnlReader()
        self._pnl_readings: dict = {}
        self._live_monitor = None  # AI feedback loop (LiveMonitor)
        self._connector = None  # CcxtConnector — set via set_connector()
        # Bot ids already registered on a connector object, keyed by that object.
        self._connector_registrations: weakref.WeakKeyDictionary[object, set[str]] = (
            weakref.WeakKeyDictionary()
        )
        # Set by set_async_loop(); shared by _dispatch_bootstrap.
        self._async_loop = None
        from .smart_wire import SmartWireManager

        self._smart_wire_mgr = SmartWireManager(bus=self._bus)
        self._bus_unsubs.append(
            self._bus.subscribe("wire.created", self._on_wire_created_mgr)
        )
        self._bus_unsubs.append(
            self._bus.subscribe("wire.removed", self._on_wire_removed_mgr)
        )

    def detach_bus(self) -> int:
        """Retract every subscription this manager made and return the
        count; never raises, and idempotent."""
        removed = 0
        for _off in list(self._bus_unsubs):
            try:
                _off()
                removed += 1
            except Exception as exc:
                logger.debug("bus detach skipped one handler: %s", exc)
        self._bus_unsubs = []
        return removed

    @property
    def smart_wire_manager(self):
        """Return the shared ``SmartWireManager``."""
        return self._smart_wire_mgr

    def _on_wire_created_mgr(self, event) -> None:
        """Register a drawn wire with ``SmartWireManager``, logging a
        refusal or an overwritten pct."""
        from .smart_wire import MAKER_KEY, read_maker

        try:
            src = event.data.get("source_id", "")
            tgt = event.data.get("target_id", "")
            pct = event.data.get("pct", 0)
            maker = read_maker(event.data.get(MAKER_KEY))
            if src and tgt:
                res = (
                    self._smart_wire_mgr.register_wire(src, tgt, pct, maker=maker) or {}
                )
                if not res.get("applied"):
                    logger.warning(
                        "BotManager wire.created: engine REFUSED %s -> %s "
                        "@ %r (%s); anything drawing this wire is showing "
                        "a routing that will never carry profit",
                        src,
                        tgt,
                        pct,
                        res.get("reason", "no reason given"),
                    )
                elif res.get("replaced_pct") is not None:
                    logger.warning(
                        "BotManager wire.created: %s -> %s OVERWROTE an "
                        "existing %.2f%% with %.2f%%",
                        src,
                        tgt,
                        res["replaced_pct"],
                        res.get("pct", 0.0),
                    )
        except Exception as exc:
            logger.warning("BotManager wire.created handler raised: %s", exc)

    def _on_wire_removed_mgr(self, event) -> None:
        """Unregister the wire named by the event."""
        from .smart_wire import MAKER_KEY, read_maker

        try:
            src = event.data.get("source_id", "")
            tgt = event.data.get("target_id", "")
            maker = read_maker(event.data.get(MAKER_KEY))
            if src and tgt:
                self._smart_wire_mgr.unregister_wire(src, tgt, maker=maker)
        except Exception as exc:
            logger.warning("BotManager wire.removed handler raised: %s", exc)

    def set_state_manager(self, sm) -> None:
        """Attach a StateManager for persistence."""
        self._state_manager = sm

    def restore_bots_from_state(self, state: dict) -> list[str]:
        """Restore the saved fleet and log the seconds and the record sizes behind them.

        The line names the records read, the bots restored, the bots
        ``_restore_ledger`` skipped and the lots and tranches carried, so a slow
        restore segment states its own size.
        """
        records = state.get("bots", {}) if isinstance(state, dict) else {}
        lots, tranches = saved_record_sizes(records)
        restored: list[str] = []
        started = time.perf_counter()
        try:
            restored = super().restore_bots_from_state(state)
        finally:
            logger.info(
                "Restore took %.3fs: %d record(s) read, %d bot(s) restored, "
                "%d skipped, %d lot(s) and %d tranche(s) carried",
                time.perf_counter() - started,
                len(records),
                len(restored),
                len(self._restore_ledger),
                lots,
                tranches,
            )
        return restored

    def set_ta_weights(self, weights) -> None:
        """Hold the indicator weights every bot built from here votes with.

        Set before ``restore_bots_from_state`` so a restored bot carries the
        figures the Settings dialog stored. None leaves each bot on
        ``ta_engine.DEFAULT_WEIGHTS``.
        """
        from ..core.trading_variables import TA_WEIGHTS_LINE, keep_variable
        from .ta_engine import DEFAULT_WEIGHTS

        self._ta_weights = dict(weights) if weights else None
        logger.info(
            "TA weights attached to BotManager (%d names)",
            0 if not self._ta_weights else len(self._ta_weights),
        )
        keep_variable(
            TA_WEIGHTS_LINE, {"weights": self._ta_weights or dict(DEFAULT_WEIGHTS)}
        )

    def set_venue_class_reader(self, reader: Callable[[Any], str]) -> None:
        """Hold ``reader``, the class ``restored_config`` gives a saved config that names none, read off its venue."""
        self._venue_class_of = reader

    @property
    def ta_weights(self):
        """The indicator weights a new bot is built with, or None."""
        return None if self._ta_weights is None else dict(self._ta_weights)

    def push_ta_weights(self, weights) -> int:
        """Hold ``weights`` and hand them to every bot already built.

        ``set_ta_weights`` holds without pushing, which is what the launch path
        wants: a restored bot is built with the figures rather than given them
        afterwards. This one is for a weight the operator saves while bots run,
        and it returns how many bots took it.
        """
        self.set_ta_weights(weights)
        reached = 0
        for bot in list(self._bots.values()):
            taker = getattr(bot, "set_ta_weights", None)
            if taker is None:
                continue
            taker(self._ta_weights)
            reached += 1
        logger.info(
            "TA weights pushed to %d of %d running bots", reached, len(self._bots)
        )
        return reached

    def force_fire(
        self, bot_id: str, aggressive: bool = False, cancel_resting: bool = False
    ) -> bool:
        """Call ``force_fire`` on ``bot_id`` and answer ``scrum_target_mode``'s presence, False
        if unknown; refusals note ``PRESS_REFUSED`` and raise ``RuntimeError``."""
        from .container.press_outcome import PRESS_REFUSED

        bot = self._bots.get(bot_id)
        if bot is None:
            return False
        hold = bot.order_hold_reason()
        if hold:
            bot.note_press(PRESS_REFUSED, f"{hold}. {PRESS_AGAIN}")
            raise RuntimeError(f"refused: {hold}. {PRESS_AGAIN}")
        if not bot.tick_loop_alive() or bot.tick_stop_reason():
            bot.note_press(PRESS_REFUSED, FIRE_NEEDS_A_TICK)
            raise RuntimeError(f"refused: {FIRE_NEEDS_A_TICK}")
        refusal = bot.manual_press_refusal()
        if refusal:
            bot.note_press(PRESS_REFUSED, refusal)
            raise RuntimeError(f"refused: {refusal}")
        try:
            bot.force_fire(aggressive=aggressive, cancel_resting=cancel_resting)
        except Exception as exc:
            words = f"the press raised {type(exc).__name__}: {exc}"
            bot.note_press(PRESS_REFUSED, words)
            raise RuntimeError(f"refused: {words}") from exc
        return hasattr(bot, "scrum_target_mode")

    def order_holding_press(self, bot_id: str) -> Optional[dict]:
        """``BotContainer.order_holding_press`` of ``bot_id`` over its ``press_buys``,
        None for an unknown bot."""
        bot = self._bots.get(bot_id)
        return None if bot is None else bot.order_holding_press(bot.press_buys())

    def hold_press(self, bot_id: str, record: dict) -> str:
        """``BotContainer.hold_press`` of ``bot_id`` over ``record``, empty for an
        unknown bot."""
        bot = self._bots.get(bot_id)
        return "" if bot is None else bot.hold_press(record)

    def held_bot_ids(self) -> list[str]:
        """Every bot whose ``order_hold_reason`` names a hold, in fleet order."""
        return [bot_id for bot_id, bot in self._bots.items() if bot.order_hold_reason()]

    def reset_all_breakers(self) -> dict[str, list[str]]:
        """Call ``reset_circuit_breaker`` on every bot that carries it, and answer
        each bot id with what that call cleared."""
        cleared: dict[str, list[str]] = {}
        for bot_id, bot in list(self._bots.items()):
            reset = getattr(bot, "reset_circuit_breaker", None)
            if callable(reset):
                cleared[bot_id] = list(reset(RESET_ALL_SCOPE).get("applied", []))
        return cleared

    def set_data_pool(self, pool) -> None:
        """Attach shared MarketDataPool for efficient API usage."""
        self._data_pool = pool
        for bot in self._bots.values():
            bot._data_pool = pool
        logger.info(
            "DataPool attached to BotManager (%d existing bots)", len(self._bots)
        )

    def _connectors_by_exchange(self) -> dict:
        """One live connector per distinct ``exchange_id`` in the fleet."""
        out: dict = {}
        for bot_id, bot in self._bots.items():
            try:
                exch_id = getattr(bot.config, "exchange_id", None)
                conn = getattr(bot, "exchange", None)
            except Exception as exc:
                # Skip a container whose handles cannot be read, and say which.
                logger.warning(
                    "Ticker refresh: cannot read exchange handle for %s "
                    "(%s); that bot keeps its own fetch path.",
                    bot_id,
                    exc,
                )
                continue
            if exch_id and conn is not None and exch_id not in out:
                out[exch_id] = conn
        return out

    async def read_market_block(self, connector: Any, exch_id: str) -> None:
        """Read ``exch_id``'s prices and due account over ``connector``, then run ``fit_fold_budget``."""
        pool = self._data_pool
        for refresh in (pool.refresh_all_tickers, pool.refresh_all_balances):
            try:
                await refresh(connector, exch_id)
            except Exception as exc:
                kind = type(exc).__name__
                logger.warning("Market refresh of %s failed: %s", exch_id, kind)
        try:
            self.fit_fold_budget()
        except Exception as exc:
            logger.warning(
                "Fold Tranche Budget fit after the %s read raised %s: %s",
                exch_id,
                type(exc).__name__,
                exc,
            )

    async def _refresh_exchange(self, exch_id: str) -> None:
        """At each fleet-clock block, ``read_market_block`` of ``exch_id``, land the block on
        ``venue_clock``, wait up to ``SETTLE_SHARE`` of a block for every bot's check of it,
        then emit ``FLEET_REFRESHED_TOPIC``; a slowed ``SharedReads`` skips blocks."""
        from ..exchange.fleet_clock import (
            BLOCK_S,
            FLEET_REFRESHED_TOPIC,
            SETTLE_SHARE,
            block_start,
            boundary_at_or_after,
            venue_clock,
        )

        pool = self._data_pool
        reads = pool.shared_reads(exch_id)
        clock = venue_clock(exch_id)
        token = reads.attend(BLOCK_S, REFRESH_MIN_SLEEP_S)
        wake = boundary_at_or_after(time.time(), BLOCK_S)
        try:
            while not self._ticker_refresh_stop:
                await asyncio.sleep(max(0.0, wake - time.time()))
                connector = self._connectors_by_exchange().get(exch_id)
                if connector is None:
                    return
                block_s = block_start(time.time())
                reads.open_read()
                await self.read_market_block(connector, exch_id)
                blocks = max(1, math.ceil(reads.period_s() / BLOCK_S - 1e-9))
                rest = reads.rest_s()
                wake = block_s + blocks * BLOCK_S
                if reads.slowed():
                    wake = max(wake, boundary_at_or_after(time.time() + rest, BLOCK_S))
                woken = clock.land(block_s)
                settled = await clock.all_checked(BLOCK_S * SETTLE_SHARE)
                self._bus.emit(
                    FLEET_REFRESHED_TOPIC,
                    exchange_id=exch_id,
                    block_s=block_s,
                    bots=woken,
                    settled=settled,
                )
        except Exception as exc:
            logger.warning("Market refresher of %s ended: %s", exch_id, exc)
        finally:
            reads.leave(token)

    def _round_bots(self, connector: Any) -> list:
        """The bots on ``connector`` whose tick loop runs and that carry ``ytd_walk_due``."""
        return [
            bot
            for bot in self._bots.values()
            if getattr(bot, "exchange", None) is connector
            and callable(getattr(bot, "ytd_walk_due", None))
            and bot.tick_loop_alive()
        ]

    async def _walk_round(self, connector: Any) -> None:
        """Name each of ``_round_bots`` to ``connector``'s round, and run
        ``walk_ytd_together`` once one bot's YTD walk is due."""
        from .scrumming.reconciliation import walk_ytd_together

        shares = getattr(connector, "shares_fill_calls", None)
        if shares is None or not shares():
            return
        now = time.time()
        bots = self._round_bots(connector)
        for bot in bots:
            bot.note_ytd_round(now)
        if any(bot.ytd_walk_due(now) for bot in bots):
            await walk_ytd_together(connector, bots, now)

    async def _walk_exchange_fills(self, exch_id: str) -> None:
        """Run ``_walk_round`` for ``exch_id``'s connector once each
        ``EXCHANGE_HEALTH_REFRESH_COOLDOWN_SEC``."""
        from .scrumming.reconciliation import ReconciliationEngineMixin

        look_s = ReconciliationEngineMixin.EXCHANGE_HEALTH_REFRESH_COOLDOWN_SEC
        while not self._ticker_refresh_stop:
            connector = self._connectors_by_exchange().get(exch_id)
            if connector is None:
                return
            try:
                await self._walk_round(connector)
            except Exception as exc:
                logger.warning(
                    "Fill round of %s failed: %s: %s", exch_id, type(exc).__name__, exc
                )
            await asyncio.sleep(look_s)

    async def _read_pnl(self, exch_id: str) -> None:
        """Each ``BLOCK_S``, ``PnlReader.read`` of ``exch_id`` into ``_pnl_readings`` and ``write_bot_unrealised``, unread where it raises."""
        from ..exchange.fleet_clock import BLOCK_S
        from .pnl_periods import VenuePnl, write_bot_unrealised

        while not self._ticker_refresh_stop:
            connector = self._connectors_by_exchange().get(exch_id)
            if connector is None:
                self._pnl_readings.pop(exch_id, None)
                return
            bots = list(self._bots.values())
            try:
                reading = await self._pnl_reader.read(connector, exch_id, bots)
            except Exception as exc:
                reading = VenuePnl(exch_id, unread=True)
                logger.warning(
                    "P/L figures of %s not read (%s: %s); its breakdown and total value wait for the next read.",
                    exch_id,
                    type(exc).__name__,
                    exc,
                )
            self._pnl_readings[exch_id] = reading
            write_bot_unrealised(bots, reading)
            await asyncio.sleep(BLOCK_S)

    async def _ticker_refresh_loop(self) -> None:
        """Keep one ``_refresh_exchange``, ``_walk_exchange_fills`` and ``_read_pnl`` task for
        each exchange of the fleet, looking once per fleet-clock block."""
        from ..exchange.fleet_clock import BLOCK_S

        logger.info("Bulk market refresher started (every %.1fs block)", BLOCK_S)
        lanes: dict[str, asyncio.Task] = {}
        rounds: dict[str, asyncio.Task] = {}
        figures: dict[str, asyncio.Task] = {}
        async with asyncio.TaskGroup() as group:
            while not self._ticker_refresh_stop:
                try:
                    fleet = self._connectors_by_exchange() if self._data_pool else {}
                    for exch_id in fleet:
                        lane = lanes.get(exch_id)
                        if lane is None or lane.done():
                            lanes[exch_id] = group.create_task(
                                self._refresh_exchange(exch_id)
                            )
                        walk = rounds.get(exch_id)
                        if walk is None or walk.done():
                            rounds[exch_id] = group.create_task(
                                self._walk_exchange_fills(exch_id)
                            )
                        read = figures.get(exch_id)
                        if read is None or read.done():
                            figures[exch_id] = group.create_task(
                                self._read_pnl(exch_id)
                            )
                except Exception as exc:
                    logger.warning("Market refresher scan failed: %s", exc)
                await asyncio.sleep(BLOCK_S)
        logger.info("Bulk market refresher stopped.")

    def start_ticker_refresher(self) -> bool:
        """Launch the refresher on the manager's loop; idempotent."""
        if getattr(self, "_ticker_refresh_task", None) is not None:
            return False
        loop = getattr(self, "_async_loop", None)
        if loop is None:
            logger.warning("Bulk market refresher not started: no async loop attached.")
            return False
        self._ticker_refresh_stop = False
        self._ticker_refresh_task = asyncio.run_coroutine_threadsafe(
            self._ticker_refresh_loop(), loop
        )
        return True

    def stop_ticker_refresher(self) -> None:
        task = getattr(self, "_ticker_refresh_task", None)
        self._ticker_refresh_stop = True
        if task is not None:
            task.cancel()
            self._ticker_refresh_task = None

    def start_cycle_reader(self) -> bool:
        """Run ``CycleReader.run`` over the fleet on the manager's loop; idempotent."""
        from .market_cycles import CycleReader

        if getattr(self, "_cycle_reader_task", None) is not None:
            return False
        loop = getattr(self, "_async_loop", None)
        if loop is None:
            logger.warning("Market cycle reader not started: no async loop attached.")
            return False
        self._cycle_reader = CycleReader()
        self._cycle_reader_task = asyncio.run_coroutine_threadsafe(
            self._cycle_reader.run(lambda: list(self._bots.values())), loop
        )
        return True

    def stop_cycle_reader(self) -> None:
        """Stop ``CycleReader.run`` and cancel its task."""
        reader = getattr(self, "_cycle_reader", None)
        if reader is not None:
            reader.stop()
        task = getattr(self, "_cycle_reader_task", None)
        if task is not None:
            task.cancel()
            self._cycle_reader_task = None

    def set_async_loop(self, loop) -> None:
        """Attach the persistent asyncio loop used for BotManager
        coroutines."""
        self._async_loop = loop
        logger.info(
            "AsyncLoop attached to BotManager (id=%s)",
            id(loop) if loop is not None else "None",
        )

    def _dispatch_bootstrap(self, bot, source: str) -> None:
        """Run ``bot.bootstrap_exchange_state()`` on the persistent
        loop, or in a daemon thread when no loop is attached."""
        coro = bot.bootstrap_exchange_state()
        loop = self._async_loop
        if loop is not None and not loop.is_closed():
            try:
                fut = asyncio.run_coroutine_threadsafe(coro, loop)

                def _on_done(_fut, _bid=bot.bot_id, _src=source):
                    try:
                        _exc = _fut.exception()
                    except Exception as _probe_exc:
                        logger.debug(
                            "Bot %s bootstrap (%s) future probe raised %s",
                            _bid,
                            _src,
                            _probe_exc,
                        )
                        return
                    if _exc is not None:
                        logger.warning(
                            "Bot %s bootstrap dispatch (%s) raised: %s",
                            _bid,
                            _src,
                            _exc,
                        )

                fut.add_done_callback(_on_done)
            except Exception as exc:
                logger.warning(
                    "Bot %s bootstrap scheduling (%s) failed: %s",
                    bot.bot_id,
                    source,
                    exc,
                )
            return
        # Close the coroutine before starting a fresh one; an unawaited
        # coroutine raises RuntimeWarning.
        try:
            coro.close()
        except Exception as _close_exc:
            logger.debug(
                "Bot %s could not close the unused start-up job from "
                "%s (%s). Carrying on to start a fresh one.",
                bot.bot_id,
                source,
                _close_exc,
            )
        try:
            import threading
            import asyncio as _aio

            def _boot(_b=bot, _src=source):
                try:
                    _aio.run(_b.bootstrap_exchange_state())
                except Exception as _exc:
                    logger.warning(
                        "Bot %s bootstrap dispatch (%s, fallback) failed: %s",
                        _b.bot_id,
                        _src,
                        _exc,
                    )

            threading.Thread(
                target=_boot,
                daemon=True,
                name=f"bot-bootstrap-{source[:6]}-{bot.bot_id[:8]}",
            ).start()
        except Exception as exc:
            logger.warning(
                "Bot %s bootstrap scheduling (%s, fallback) failed: %s",
                bot.bot_id,
                source,
                exc,
            )

    def set_live_monitor(self, monitor) -> None:
        """Attach LiveMonitor for AI feedback loop."""
        self._live_monitor = monitor
        logger.info(
            "LiveMonitor attached to BotManager (enabled=%s)",
            monitor.enabled if monitor else False,
        )

    def configure_live_monitor(self, settings: dict) -> None:
        """Create or clear the LiveMonitor from ``settings``, reading
        enabled, api_key, interval_hours, connect_phrase and
        confirm_phrase. ``LiveMonitor.wait_hours`` refuses an interval
        ``should_check`` cannot count."""
        if not settings.get("enabled") or not settings.get("api_key"):
            self._live_monitor = None
            logger.info("LiveMonitor disabled")
            return
        from .live_monitor import LiveMonitor, TradeJournal

        journal = TradeJournal()
        self._live_monitor = LiveMonitor(
            api_key=settings["api_key"],
            journal=journal,
            interval_hours=settings.get(
                "interval_hours", LiveMonitor.DEFAULT_INTERVAL_HOURS
            ),
            connect_phrase=settings.get("connect_phrase", ""),
            confirm_phrase=settings.get("confirm_phrase", ""),
        )
        # interval_hours is the figure wait_hours kept, not the stored one.
        logger.info(
            "LiveMonitor configured (interval=%.1fh, phrase='%s')",
            self._live_monitor.interval_hours,
            settings.get("connect_phrase", "")[:20],
        )

    async def check_live_monitor(self) -> dict | None:
        """Return the AI feedback dict when a check is due, else None."""
        if not self._live_monitor or not self._live_monitor.enabled:
            return None
        if not self._live_monitor.should_check:
            return None
        total_port = 0.0
        contributing = 0
        for bot in self._bots.values():
            try:
                s = bot.get_status()
            except Exception as exc:
                logger.warning(
                    "live monitor: get_status failed for a bot (%s); it "
                    "is excluded from the portfolio total",
                    exc,
                )
                continue
            if "portfolio_value" in s:
                total_port += float(s.get("portfolio_value") or 0.0)
                contributing += 1
        if contributing < len(self._bots):
            logger.warning(
                "live monitor: only %d of %d bots reported a portfolio "
                "value; the figure sent for analysis is PARTIAL",
                contributing,
                len(self._bots),
            )
        result = await self._live_monitor.analyze(
            portfolio=total_port, passive=None, bots=len(self._bots)
        )
        if result.get("feedback"):
            self._bus.emit("ai.feedback", data=result)
            logger.info("AI feedback received: %s", result.get("feedback", "")[:80])
        return result

    @property
    def live_monitor_info(self) -> dict:
        """Return current LiveMonitor connection status."""
        if not self._live_monitor:
            return {"enabled": False, "authenticated": False, "checks": 0}
        return self._live_monitor.connection_info

    def set_connector(self, connector) -> None:
        """Attach the CcxtConnector and register each bot on its exchange once.

        A bot on another exchange is skipped, and a bot this connector object has
        already registered is not registered or bootstrapped a second time.
        """
        self._connector = connector
        eid = getattr(connector, "exchange_id", None)
        registered = self._connector_registrations.setdefault(connector, set())
        candidates = 0
        newly = 0
        for bot in self._bots.values():
            if eid is not None and getattr(bot.config, "exchange_id", eid) != eid:
                continue
            candidates += 1
            if bot.bot_id in registered:
                continue
            registered.add(bot.bot_id)
            connector.add_scan_symbol(bot.config.symbol)
            # Only fill an empty exchange handle; an existing one
            # is left alone.
            if not getattr(bot, "exchange", None) or bot.exchange is None:
                try:
                    bot.exchange = connector
                except Exception as _attach_exc:
                    logger.error(
                        "Bot %s would not accept the exchange connector "
                        "(%s). It has no connector and cannot trade "
                        "until one is attached.",
                        getattr(bot, "bot_id", "<unknown bot>"),
                        _attach_exc,
                    )
            if hasattr(bot, "bootstrap_exchange_state"):
                self._dispatch_bootstrap(bot, "set_connector")
            newly += 1
        logger.info(
            "Connector attached to BotManager — %d of %d bot(s) on %s newly "
            "registered for history scanning + bootstrap",
            newly,
            candidates,
            eid or "the attached venue",
        )

    async def stop_all(self) -> None:
        tasks = [
            bot.stop()
            for bot in self._bots.values()
            if fleet_takes(LIVE_FLEET_STATES, "stop", bot.state)
        ]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def pause_all(self) -> None:
        for bot in self._bots.values():
            if fleet_takes(LIVE_FLEET_STATES, "pause", bot.state):
                await bot.pause()

    async def resume_all(self) -> None:
        for bot in self._bots.values():
            if bot.state == BotState.PAUSED:
                await bot.resume()
