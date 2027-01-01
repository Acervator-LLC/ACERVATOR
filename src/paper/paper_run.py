"""Paper Mode: ``PaperRunner`` checks each ``running`` paper bot at each ``TICK_INTERVAL_S`` block of the UTC grid on one worker thread, pricing it from one ``prices`` read per block, and its full check reads the adapter's ``ticker`` and ``candles`` and evaluates ``paper_tape_context`` with ``latch``.

``apply_scrum`` and ``apply_fold`` fill on ``run_market_rules`` through ``sized_order`` and a ``FakeBalance`` at the tick's ``best_bid`` and ``best_ask``, each ``PaperTrade`` carrying its ``rule_source``, and ``grow_target`` compounds a fold's surplus into the target.

``record`` files each ``PaperTick`` with one ``paper_log`` row, and ``post_stats`` hands ``on_stats`` the ``stats_snapshot`` a host writes into the held record.

A ``PaperWireManager`` moves each wire's share of a sale's Profit onto another paper bot's fold tranches, and ``land_wire_credits`` spreads a pool parked for a bot whose balance was not yet open.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Optional, Sequence

from ..simulator.back_test import (
    BEARISH,
    BULLISH,
    DEFAULT_TRADING_FEE_PCT,
    FOLD,
    FOLD_SIDE_WORD,
    MIN_CANDLES,
    SCRUM,
    SCRUM_SIDE_WORD,
    SNAPSHOT_END,
    SNAPSHOT_FILL,
    SNAPSHOT_START,
    SNAPSHOT_TICK,
    STOPPED_STATE,
    WINDOW_CANDLES,
    BotStatsSnapshot,
    bb_reading,
    grow_target,
    latch,
    paid_fold_plan,
    reset_growth_cycle,
    signal_detail,
    stats_snapshot,
    ta_direction,
    tape_band_touch,
    tape_delta,
    tape_hunger,
    tape_meter,
    trend_reading,
)
from ..exchange.base import MarketRules
from ..exchange.market_rules_store import recorded_rules
from ..trading.container.config import BotState
from ..trading.gate_chain import GateContext, effective_gate_flags
from ..trading.otd_math import BAND_TRAVEL_OFF_PCT, DistanceSettings
from ..trading.scrumming.sizing import (
    BELOW_POSITION_MINIMUM,
    CLASS_CRYPTO,
    HELD_OUTSIDE_SESSION,
    HELD_UNSETTLED_CASH,
    booked_price,
    estimated_fee_usd,
    fold_size_taper,
    market_unit_rule,
    bot_scrum_excess_usd,
    order_types_for,
    outside_session,
    plan_source_price,
    position_ceiling,
    position_minimum_refusal,
    priced_usd,
    quote_rate,
    ratio_to_ceiling,
    sale_profit_usd,
    sale_proceeds_usd,
    sale_settlement,
    settle_fold_plan,
    sized_order,
    spend_less_unsettled_usd,
    target_delta_pct,
    target_delta_usd,
    tranche_surplus_usd,
    unit_rule,
    unsettled_usd,
    untradeable_reason,
    variant_holds_market,
    variant_refuses_sale,
    venue_session,
    venue_settlement_days,
)
from . import paper_log
from .fake_balance import FakeBalance, PaperLedger, opening_ledger
from .fleet_source import PaperBot
from .paper_wire import PaperWireManager
from ..exchange.fleet_clock import BLOCK_S
from ..trading import vote_boost
from ..trading.vote_floor import HungerCount, hunger_skew

logger = logging.getLogger("acervator.paper.run")

NO_FEED_TEXT = "The live feed answered no candle."
NO_BOOK_TEXT = "The venue answered no ticker, so nothing can fill."
SHORT_FEED_FORMAT = "{symbol} holds {count} candles; {need} are needed."
NO_CANDLE_READ_FORMAT = (
    "{venue} publishes no candle read, and no other venue's candle stands in."
)
NO_SIZE_RULE_FORMAT = (
    "{asset_class} on {venue} has no cited unit rule and {symbol} has no "
    "recorded size rule, so nothing is sized."
)
#: The Trading Gate Activity line the runner writes when a bot's refusal changes.
REFUSAL_LINE_FORMAT = "Bot {bot_id} ({symbol} on {venue}): {refusal}"
REFUSAL_LINE_LEVEL = "warning"

STARTED = "started"
STOPPED = "stopped"
IDLE = "idle"
RUN_STATES = (IDLE, STARTED, STOPPED)

#: The seconds between two passes of the runner: one fleet-clock block, as each Live bot checks.
TICK_INTERVAL_S = BLOCK_S

#: The rate a record with no ``trading_fee_pct`` fills at on every venue;
#: ``DEFAULT_TRADING_FEE_PCT`` in the Simulator.
TAKER_FEE_PCT = DEFAULT_TRADING_FEE_PCT

#: The name of the worker thread one Start Run press starts.
RUN_THREAD_NAME = "paper-run"

#: The record state the runner ticks; every other state is skipped.
RUNNING_STATE = BotState.RUNNING.value

#: The paper log line ``PaperRunner.fit_fold_budget`` writes once when Paper Spendable falls below zero.
FIT_HELD_FORMAT = (
    "FOLD TRANCHE BUDGET FIT HELD: Paper Spendable reads ${spendable:,.2f}, below "
    "zero, so no Paper Fold Tranche is removed while it stays there."
)


def wall_clock_ms() -> int:
    """Wall-clock milliseconds now, the stamp every ``PaperTrade`` carries."""
    return int(time.time() * 1000)


class WallClock:
    """The one seam the runner reads time through: ``now`` in seconds and
    ``wait``, which sleeps ``seconds`` unless ``event`` is set first."""

    def now(self) -> float:
        """Seconds since the epoch, ``time.time``."""
        return time.time()

    def wait(self, event: threading.Event, seconds: float) -> bool:
        """``event.wait`` for ``seconds``; True when the event was set."""
        return event.wait(seconds)


WALL_CLOCK = WallClock()


@dataclass(frozen=True)
class PaperTrade:
    """One scrum sell or fold buy the tick produced against fake money:
    ``price`` is the ``bid`` on a scrum and the ``ask`` on a fold, ``last``
    the same read's last trade, ``delta_usd`` the Target Delta a scrum was
    sized on, ``eligible_usd`` the dollars of the Fold Tranches a fold paid and
    ``taper`` its Position Ceiling taper, ``realized_usd`` a fold's
    ``tranche_surplus_usd``, ``scrum_price`` the
    ``plan_source_price`` a fold re-entered against, and ``target_usd_after``
    the balance's target once ``grow_target`` has taken a fold's surplus."""

    bot_id: str
    symbol: str
    side: str
    candle_ts_ms: int
    wall_ms: int
    price: float
    units: float
    usd: float
    fee_usd: float
    realized_usd: float = 0.0
    bid: float = 0.0
    ask: float = 0.0
    last: float = 0.0
    rule: str = ""
    delta_usd: float = 0.0
    eligible_usd: float = 0.0
    taper: float = 0.0
    scrum_price: float = 0.0
    timeframe: str = ""
    target_usd_after: float = 0.0
    #: The ``sizing.RULE_SOURCE`` that sized ``units``: the market's own recorded
    #: rules, or the cited unit rule for its class and venue.
    rule_source: str = ""


@dataclass(frozen=True)
class PaperTick:
    """One gate-chain evaluation of one bot against the newest bar, with the
    ``bid``, ``ask`` and ``last`` of the ticker read that priced it, and the
    ``zone_state`` the evaluation acted on."""

    bot_id: str
    symbol: str
    wall_ms: int
    candles_read: int
    price: float
    scrum_armed: bool
    fold_armed: bool
    filled: Optional[PaperTrade] = None
    refusal: str = ""
    #: Why ``sized_order`` refused the latched order, empty when none latched or
    #: the order filled.
    order_refusal: str = ""
    scrum_blockers: tuple[str, ...] = ()
    fold_blockers: tuple[str, ...] = ()
    scrum_fixture: dict = field(default_factory=dict)
    fold_fixture: dict = field(default_factory=dict)
    bid: float = 0.0
    ask: float = 0.0
    last: float = 0.0
    zone_state: vote_boost.ZoneState = field(default_factory=vote_boost.ZoneState)
    hunger: HungerCount = field(default_factory=HungerCount)
    #: The ``VotingEngine.compute_all`` summary the full check voted on, None on a refusal.
    summary: Any = None


def taker_fee_pct(bot: PaperBot) -> float:
    """``bot.trading_fee_pct`` when set, else ``TAKER_FEE_PCT``."""
    return float(bot.trading_fee_pct or TAKER_FEE_PCT)


def paper_scrum_excess_usd(bot: PaperBot, balance: FakeBalance) -> float:
    """``bot_scrum_excess_usd`` over the bot's own grown target and
    ``scrumming_interval_pct``, the excess ``variant_refuses_sale`` and
    ``variant_holds_market`` measure this bot's market against.

    ``balance.target_usd`` is the grown target ``paper_tape_context`` reads,
    with ``bot.target_usd`` answering where it carries none.
    """
    target = float(getattr(balance, "target_usd", 0.0) or bot.target_usd or 0.0)
    return bot_scrum_excess_usd(target, bot.scrumming_interval_pct)


def fold_taper(bot: PaperBot, balance: FakeBalance) -> float:
    """``fold_size_taper`` over the balance's ``ratio_to_ceiling`` at its
    ``last_trade_price`` when the bot's ceiling is on and a trade has filled,
    one otherwise, the Simulator's ``fold_taper``."""
    if not bot.position_ceiling_enabled:
        return 1.0
    ceiling = position_ceiling(
        float(bot.target_usd or 0.0), bot.position_ceiling_multiple
    )
    if ceiling <= 0.0 or balance.last_trade_price <= 0.0:
        return 1.0
    value = balance.value_usd(balance.last_trade_price)
    return fold_size_taper(ratio_to_ceiling(value, ceiling))


def paper_zone_read(
    bot: PaperBot,
    balance: FakeBalance,
    window: Sequence[Any],
    summary: Any,
    ticker_last: float,
) -> vote_boost.ZoneRead:
    """``read_zone`` over ``window`` and ``summary``, with the Target Delta of the position priced at ``ticker_last``."""
    last = float(ticker_last)
    target_usd = float(getattr(balance, "target_usd", 0.0) or bot.target_usd or 0.0)
    return vote_boost.read_zone(
        summary.signals if summary is not None else [],
        summary.consensus_direction if summary is not None else None,
        float(summary.consensus_confidence) if summary is not None else 0.0,
        target_delta_usd(balance.value_usd(last), target_usd),
        window,
        tolerance_pct=float(bot.bb_tolerance_pct),
        taper_minimum=int(bot.bb_landing_strip_candles),
        figures=vote_boost.boost_figures(bot),
    )


def price_in_zone(
    bot: PaperBot,
    balance: FakeBalance,
    state: Optional[vote_boost.ZoneState],
    price: float,
) -> bool:
    """True where ``price`` sits in the zone of the panel band ``state`` holds from ``bot``'s last full check, at
    the Target Delta of ``balance`` priced at ``price``: ``band_zone_at``, the rule ``ScrummingBot`` reads each block.
    """
    from ..trading.indicators.bb_proximity import PanelBand, band_zone_at

    if state is None or not state.upper > state.lower:
        return False
    band = PanelBand(upper=state.upper, lower=state.lower, close=state.price)
    target_usd = float(getattr(balance, "target_usd", 0.0) or bot.target_usd or 0.0)
    delta = target_delta_usd(balance.value_usd(price), target_usd)
    return any(band_zone_at(band, price, delta, float(bot.bb_tolerance_pct)))


def read_period_s(bot: PaperBot) -> float:
    """Seconds of one candle of ``bot``'s Read Rate, the spacing of its full checks outside the zone."""
    from ..trading.phantom_balance import TIMEFRAME_SECONDS

    return float(TIMEFRAME_SECONDS.get(str(bot.scrum_read_timeframe or ""), 0))


def full_check_cause(bot: PaperBot, first: bool, in_zone: bool, block_s: float) -> str:
    """Why ``bot``'s full check runs in the block at ``block_s``: its first check, price in its zone, or a
    boundary of its Read Rate."""
    from ..exchange.fleet_clock import boundary_before, utc_clock

    if first:
        return "its first check since it started running"
    if in_zone:
        return f"price sits in its zone at the {utc_clock(block_s)} UTC block"
    period_s = read_period_s(bot)
    boundary = boundary_before(block_s, period_s) if period_s > 0.0 else block_s
    return (
        f"the {utc_clock(boundary)} UTC boundary of its "
        f"{bot.scrum_read_timeframe} Read Rate"
    )


def paper_tape_context(
    bot: PaperBot,
    balance: FakeBalance,
    window: Sequence[Any],
    reading: Any,
    summary: Any,
    ticker_last: float,
    htf_bias_name: Optional[str] = None,
    zone: Optional[vote_boost.ZoneRead] = None,
    hunger: float = 0.0,
) -> GateContext:
    """A ``GateContext`` for the newest candle of ``window`` with the position
    priced at ``ticker_last``.

    The Simulator's ``tape_context`` prices the position at the newest bar's
    close, the only price a tape carries. Live's tick prices it at the
    ticker's last each fleet-clock block and reads the candle window for the
    indicators alone, so this fork takes ``ticker_last`` for ``ticker_last``,
    for the ``delta`` against the position's grown ``target_usd`` and for
    ``mem253_current_pos``, and leaves ``reading``, ``summary`` and ``window``
    to drive ``bb_pos``, every indicator and ``trend_reading``. ``zone`` is the
    ``paper_zone_read`` the caller already holds, read here when None.
    """
    last = float(ticker_last)
    bb_pos = float(reading.bb_position) if reading is not None else 0.0
    upper_dt = reading.upper_line if reading is not None else 1.0
    lower_dt = reading.lower_line if reading is not None else 0.0
    target_usd, delta, below_interval = tape_delta(bot, balance, last)
    position_usd = balance.value_usd(last)
    if zone is None:
        zone = paper_zone_read(bot, balance, window, summary, last)
    touch = tape_band_touch(bot, window, last, delta)
    upper_zone = zone.upper or touch.side == vote_boost.SCRUM_SIDE
    lower_zone = zone.lower or touch.side == vote_boost.FOLD_SIDE
    htf_blocks_scrum = htf_bias_name == BULLISH
    htf_blocks_fold = htf_bias_name == BEARISH
    is_bullish, is_bearish, direction_name, confidence, floors = ta_direction(
        summary, bb_pos, window, hunger, upper_zone, lower_zone
    )
    trend_hold, trend_strength = trend_reading(window)
    effective = effective_gate_flags(
        bot,
        is_bullish=is_bullish,
        is_bearish=is_bearish,
        trend_hold=trend_hold,
        htf_blocks_scrum=htf_blocks_scrum,
        htf_blocks_fold=htf_blocks_fold,
    )
    return GateContext(
        symbol=bot.symbol,
        ticker_last=last,
        bb_pos=bb_pos,
        bb_upper_dt=upper_dt,
        bb_lower_dt=lower_dt,
        delta=delta,
        delta_pct=target_delta_pct(delta, target_usd),
        below_interval=below_interval,
        is_bullish=is_bullish,
        is_bearish=is_bearish,
        trend_hold=trend_hold,
        trend_strength=trend_strength,
        eff_direction_name=direction_name,
        eff_is_bullish=effective.eff_is_bullish,
        eff_is_bearish=effective.eff_is_bearish,
        eff_trend_hold=effective.eff_trend_hold,
        eff_htf_blocks_scrum=effective.eff_htf_blocks_scrum,
        eff_htf_blocks_fold=effective.eff_htf_blocks_fold,
        flag_require_ta_bullish=bot.scrum_require_ta_bullish,
        flag_hold_in_uptrend=bot.scrum_hold_in_uptrend,
        flag_defer_to_htf=bot.scrum_defer_to_htf,
        flag_fold_require_ta_bearish=bot.fold_require_ta_bearish,
        flag_fold_defer_to_htf=bot.fold_defer_to_htf,
        bb_above_upper_dt=upper_zone,
        bb_below_lower_dt=lower_zone,
        scrum_ok=True,
        fold_ok_midline=True,
        target_fires=True,
        cb_blocks_scrum=False,
        cb_blocks_fold=False,
        hyst_ok_scrum_side=True,
        hyst_ok_fold_side=True,
        hyst_armed_scrum_side=False,
        hyst_armed_fold_side=False,
        hyst_ref_scrum_side=0.0,
        hyst_ref_fold_side=0.0,
        mem253_at_ceiling=False,
        mem253_smart_ceiling_usd=0.0,
        mem253_current_pos=position_usd,
        htf_bias_name=htf_bias_name,
        htf_blocks_scrum=htf_blocks_scrum,
        htf_blocks_fold=htf_blocks_fold,
        scrumming_interval_pct=float(bot.scrumming_interval_pct),
        trading_fee_pct=float(bot.trading_fee_pct or DEFAULT_TRADING_FEE_PCT),
        adx=signal_detail(summary, "adx", "adx"),
        efficiency_ratio=signal_detail(summary, "kaufman_er", "er"),
        z_score=signal_detail(summary, "zscore", "z"),
        eff_confidence=confidence,
        scrum_conf_floor=floors.scrum,
        fold_conf_floor=floors.fold,
        bb_upper_zone=upper_zone,
        bb_lower_zone=lower_zone,
        zone_deeper=zone.scrum_deeper or zone.fold_deeper,
        **vote_boost.timing_fields(zone.scrum if upper_zone else zone.fold),
        band_touch=bool(touch.side),
        band_racing=bool(touch.racing),
        band_pace=float(touch.pace),
        band_walk=bool(touch.walk),
    )


def route_sale_profit(
    wires: Any,
    bot: PaperBot,
    proceeds_usd: float,
    units: float,
    price: float,
    figures: dict,
) -> float:
    """Hand one sale's Profit to ``wires.distribute_sale_profit``, as a live sale routes it, and answer the USD that left the sale, booked and carried.

    A ``wires`` call that raises answers 0.0, leaving every dollar with the sale.
    """
    profit = sale_profit_usd(
        proceeds_usd,
        units,
        price,
        DistanceSettings(
            bot.scrumming_interval_pct, taker_fee_pct(bot), BAND_TRAVEL_OFF_PCT
        ),
    )
    try:
        rows = wires.distribute_sale_profit(
            source_id=str(bot.bot_id),
            profit_usd=profit,
            ref=f"scrum@{float(price):.8f}",
            figures=figures,
        )
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        logger.warning(
            "%s: paper wire sale route raised: %s; the sale keeps its dollars",
            bot.bot_id,
            exc,
        )
        return 0.0
    return sum(float(row["share"]) for row in rows if row.get("applied"))


def paper_fold_distance(bot: PaperBot) -> DistanceSettings:
    """The ``DistanceSettings`` a paper fold reaches a Fold Tranche at: no band travel."""
    return DistanceSettings(
        bot.scrumming_interval_pct, taker_fee_pct(bot), BAND_TRAVEL_OFF_PCT
    )


def land_wire_credits(wires: Any, bot_id: str, balance: FakeBalance) -> float:
    """Hand ``balance`` to ``wires.land_parked_credits`` and answer the USD
    that landed in ``balance.fold_tranches``.

    A manager that raises is logged and answers 0.0, leaving the pool parked.
    """
    try:
        return float(wires.land_parked_credits(str(bot_id), balance))
    except Exception as exc:  # noqa: BLE001 - the pool stays parked
        logger.warning(
            "%s: paper wire credit landing raised: %s; the pool stays parked",
            bot_id,
            exc,
        )
        return 0.0


def apply_scrum(
    bot: PaperBot,
    balance: FakeBalance,
    price: float,
    now_s: float,
    candle_ts_ms: int,
    delta: float,
    rule: str,
    rules: Optional[MarketRules] = None,
    on_refusal: Optional[Callable[[str], None]] = None,
    wires: Any = None,
    band: Any = None,
) -> Optional[PaperTrade]:
    """Sell ``scrum_units`` at ``price``, queue Fold Tranches, mark and fund Standing ones, then ``land_wire_credits``."""
    from ..simulator.back_test import book_vwap_fill

    price = booked_price(rules, price)
    if outside_session(getattr(rules, "session", None), float(now_s)):
        logger.info(
            "%s: a scrum of $%.2f is %s; nothing fills and nothing changes",
            bot.bot_id,
            abs(float(delta)),
            HELD_OUTSIDE_SESSION,
        )
        if on_refusal is not None:
            on_refusal(HELD_OUTSIDE_SESSION)
        return None
    # A sale out of a market the venue expires still fills, because a position
    # that cannot be sold cannot close before its expiry.
    _excess = paper_scrum_excess_usd(bot, balance)
    _rate = quote_rate(bot.symbol, bot.quote_to_usd)
    if variant_refuses_sale(
        rules,
        CLASS_CRYPTO,
        str(bot.exchange_id or ""),
        float(price),
        _excess,
        rate=_rate,
    ):
        held = untradeable_reason(rules, float(price), _excess, rate=_rate)
        logger.info(
            "%s: a scrum of $%.2f is read and not traded: %s",
            bot.bot_id,
            abs(float(delta)),
            held,
        )
        if on_refusal is not None:
            on_refusal(held)
        return None
    order = sized_order(abs(float(delta)) / float(price), rule, rules)
    units = order.units
    if units <= 0.0:
        logger.info(
            "%s: a scrum of $%.2f at %.8f is %s; nothing fills",
            bot.bot_id,
            abs(float(delta)),
            float(price),
            order.refusal,
        )
        if on_refusal is not None:
            on_refusal(order.refusal)
        return None
    if units > balance.units:
        return None
    notional = priced_usd(units, float(price))
    fee = estimated_fee_usd(notional, taker_fee_pct(bot))
    proceeds = sale_proceeds_usd(notional, fee)
    if wires is not None:
        figures = {
            "settings": bot,
            "target_usd": balance.target_usd,
            "sale_price": float(price),
            "band": band,
            "cash_usd": balance.cash_usd,
            "retained_usd": balance.retained_this_cycle_usd,
        }
        proceeds -= route_sale_profit(
            wires, bot, proceeds, units, float(price), figures
        )
    balance.retained_this_cycle_usd += proceeds * (_rate.usd or 1.0)
    balance.units -= units
    book_vwap_fill(balance, units, float(price), bought=False)
    balance.cash_usd += proceeds
    settled = sale_settlement(proceeds, float(now_s))
    if settled is not None:
        balance.sale_settlements.append(settled)
    balance.last_trade_price = float(price)
    balance.last_trade_side = SCRUM_SIDE_WORD
    balance.main_lots.sort(
        key=lambda lot: float(lot.get("initial_buy_price", 0) or 0), reverse=True
    )
    remaining = units
    queued_before = len(balance.fold_tranches)
    for lot in list(balance.main_lots):
        if remaining <= 1e-12:
            break
        take = min(float(lot.get("units", 0) or 0), remaining)
        if take <= 1e-12:
            continue
        balance.fold_tranches.append(
            {
                "usd": (take / units) * proceeds,
                "units": take,
                "ref": float(price),
                "initial_buy_price": float(lot.get("initial_buy_price", 0) or 0),
                "created_ts": float(now_s),
            }
        )
        balance.tranches_created += 1
        lot["units"] = float(lot.get("units", 0) or 0) - take
        remaining -= take
        if lot["units"] <= 1e-12:
            balance.main_lots.remove(lot)
    from ..simulator.back_test import (
        fund_standing_tranches,
        mark_standing_tranches,
        variant_owns,
    )
    from ..trading.bot_variants import STANDING_TRANCHES
    from ..trading.scrumming.sizing import WHOLE_UNITS

    market_rule = market_unit_rule(rules, CLASS_CRYPTO, str(bot.exchange_id or ""))
    if market_rule == WHOLE_UNITS and variant_owns(
        STANDING_TRANCHES, rules, CLASS_CRYPTO, float(price), _excess, _rate
    ):
        distance = paper_fold_distance(bot)
        mark_standing_tranches(
            balance.fold_tranches[queued_before:], distance, taker_fee_pct(bot)
        )
        fund_standing_tranches(balance, distance, taker_fee_pct(bot))
    balance.total_trades += 1
    balance.total_sells += 1
    balance.scrum_sells += 1
    balance.total_scrummed_usd += notional
    balance.trade_volume += notional
    if wires is not None:
        land_wire_credits(wires, bot.bot_id, balance)
    return PaperTrade(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        side=SCRUM,
        candle_ts_ms=int(candle_ts_ms),
        wall_ms=int(now_s * 1000),
        price=float(price),
        units=units,
        usd=notional,
        fee_usd=fee,
        rule=rule,
        delta_usd=float(delta),
        scrum_price=float(price),
        timeframe=str(bot.ta_timeframe or ""),
        rule_source=order.source,
    )


def apply_fold(
    bot: PaperBot,
    balance: FakeBalance,
    price: float,
    ticker_last: float,
    now_s: float,
    candle_ts_ms: int,
    rule: str,
    rules: Optional[MarketRules] = None,
    on_refusal: Optional[Callable[[str], None]] = None,
    *,
    delta: float,
    below_interval: bool = False,
) -> Optional[PaperTrade]:
    """Buy the Target Delta ``delta`` times ``fold_taper`` at ``price`` and pay each Fold Tranche ``paid_fold_plan`` names at that ``price``."""
    from ..simulator.back_test import (
        book_vwap_fill,
        fund_standing_tranches,
        paid_split,
    )

    price = booked_price(rules, price)
    if not delta < 0.0 or below_interval:
        return None
    if outside_session(getattr(rules, "session", None), float(now_s)):
        logger.info("%s: a fold is %s; nothing fills", bot.bot_id, HELD_OUTSIDE_SESSION)
        if on_refusal is not None:
            on_refusal(HELD_OUTSIDE_SESSION)
        return None
    _excess = paper_scrum_excess_usd(bot, balance)
    _rate = quote_rate(bot.symbol, bot.quote_to_usd)
    if not variant_holds_market(
        rules,
        CLASS_CRYPTO,
        str(bot.exchange_id or ""),
        float(ticker_last),
        _excess,
        rate=_rate,
    ):
        held = untradeable_reason(rules, float(ticker_last), _excess, rate=_rate)
        logger.info("%s: a fold is read and not traded: %s", bot.bot_id, held)
        if on_refusal is not None:
            on_refusal(held)
        return None
    taper = fold_taper(bot, balance)
    if taper <= 0.0:
        return None
    fee_pct = taker_fee_pct(bot)
    spend = abs(float(delta)) * taper
    # The tick's own ``now_s``, never a real clock read here. A sale the venue
    # has not settled has not returned its cash, so the fold may not spend it.
    unsettled = unsettled_usd(
        balance.sale_settlements,
        float(now_s),
        getattr(rules, "settlement_days", None),
    )
    spend = spend_less_unsettled_usd(spend, balance.cash_usd, unsettled)
    if spend <= 0.0:
        if unsettled > 0.0:
            logger.info(
                "%s: a fold finds $%.4f of $%.4f cash unsettled at %s day(s); "
                "nothing fills",
                bot.bot_id,
                unsettled,
                balance.cash_usd,
                getattr(rules, "settlement_days", None),
            )
            if on_refusal is not None:
                on_refusal(HELD_UNSETTLED_CASH)
        return None
    order = sized_order(spend / float(price), rule, rules)
    units = order.units
    if units <= 0.0:
        logger.info(
            "%s: a fold of $%.2f at %.8f is %s; nothing fills",
            bot.bot_id,
            spend,
            float(price),
            order.refusal,
        )
        if on_refusal is not None:
            on_refusal(order.refusal)
        return None
    from ..simulator.back_test import variant_owns
    from ..trading.bot_variants import OPENING_MINIMUM

    whole = variant_owns(
        OPENING_MINIMUM, rules, CLASS_CRYPTO, float(ticker_last), _excess, _rate
    )
    opening = position_minimum_refusal(
        bot.symbol,
        units,
        float(price),
        (
            market_unit_rule(rules, CLASS_CRYPTO, str(bot.exchange_id or ""))
            if whole
            else None
        ),
        balance.value_usd(float(price)),
    )
    if opening:
        logger.info("%s: a fold is refused: %s", bot.bot_id, opening)
        if on_refusal is not None:
            on_refusal(BELOW_POSITION_MINIMUM)
        return None
    spend = min(spend, priced_usd(units, float(price)))
    fee = estimated_fee_usd(spend, fee_pct)
    balance.units += units
    balance.cash_usd -= spend + fee
    balance.retained_this_cycle_usd = 0.0
    balance.last_trade_price = float(price)
    balance.last_trade_side = FOLD_SIDE_WORD
    balance.main_lots.append({"units": units, "initial_buy_price": float(price)})
    distance = paper_fold_distance(bot)
    plan = paid_fold_plan(balance.fold_tranches, float(price), distance)
    scrum_price = plan_source_price(plan)
    eligible_usd = sum(take_usd for _one, take_usd, _units in plan)
    paid, standing_usd = paid_split(plan, distance)
    balance.fold_tranches, removed, _spent = settle_fold_plan(
        balance.fold_tranches, plan
    )
    balance.tranches_closed += int(removed)
    balance.total_trades += 1
    balance.total_buys += 1
    balance.total_folded_usd += spend
    balance.trade_volume += spend
    realized = (
        tranche_surplus_usd(eligible_usd, units, float(price), fee_pct) if plan else 0.0
    )
    if plan:
        grow_target(
            bot,
            balance,
            realized,
            int(candle_ts_ms),
            paid=paid,
            standing_usd=standing_usd,
        )
    fund_standing_tranches(balance, distance, fee_pct)
    book_vwap_fill(balance, units, float(price), bought=True)
    if bot.stack_mode:
        logger.info(
            "%s: FOLD STACK NOT OPENED: the Paper Trader opens no Stack Tranche. "
            "The fold at $%.8f (size %.6f) stands.",
            bot.bot_id,
            float(price),
            units,
        )
    return PaperTrade(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        side=FOLD,
        candle_ts_ms=int(candle_ts_ms),
        wall_ms=int(now_s * 1000),
        price=float(price),
        units=units,
        usd=spend,
        fee_usd=fee,
        realized_usd=realized,
        rule=rule,
        eligible_usd=eligible_usd,
        taper=taper,
        scrum_price=scrum_price,
        timeframe=str(bot.ta_timeframe or ""),
        rule_source=order.source,
    )


def refusal_for(
    bot: PaperBot,
    candles: Sequence[Any],
    book: Optional[dict] = None,
    candle_read: bool = True,
    sized: bool = True,
) -> str:
    """Why ``bot`` cannot tick ``candles`` and ``book``, empty when it can."""
    if not candle_read:
        return NO_CANDLE_READ_FORMAT.format(venue=bot.exchange_id)
    if not candles:
        return NO_FEED_TEXT
    if len(candles) < MIN_CANDLES:
        return SHORT_FEED_FORMAT.format(
            symbol=bot.symbol, count=len(candles), need=MIN_CANDLES
        )
    if book is None or not (book.get("best_bid") and book.get("best_ask")):
        return NO_BOOK_TEXT
    if not sized:
        return NO_SIZE_RULE_FORMAT.format(
            asset_class=CLASS_CRYPTO, venue=bot.exchange_id, symbol=bot.symbol
        )
    return ""


def opening_balance(
    bot: PaperBot, price: float, rule: str, rules: Optional[MarketRules] = None
) -> FakeBalance:
    """A ``FakeBalance`` of the units ``bot.target_usd`` buys as one lot at
    ``price``, plus ``cash_usd`` of the target, the bot's share of the unbounded
    budget.

    ``sized_order`` sizes those units on ``rules`` where the venue's step was
    recorded, and on ``rule`` where it was not.
    """
    target_usd = float(bot.target_usd or 0.0)
    units = (
        sized_order(target_usd / float(price), rule, rules).units
        if price > 0.0
        else 0.0
    )
    from ..simulator.back_test import book_vwap_fill

    lots = [{"units": units, "initial_buy_price": float(price)}] if units > 0 else []
    balance = FakeBalance(
        units=units,
        cash_usd=target_usd,
        opening_price=float(price),
        main_lots=lots,
        target_usd=target_usd,
        anchor_target_usd=target_usd,
        fold_distance=paper_fold_distance(bot),
    )
    if units > 0:
        book_vwap_fill(balance, units, float(price), bought=True)
    return balance


def paper_weights() -> dict[str, float]:
    """Paper's own twelve weights, ``paper_options.ta_weights`` seeded once from Live's ``weights_in_force``."""
    from ..trading.ta_engine import weights_in_force
    from .paper_options import ta_weights

    return ta_weights(weights_in_force)


def tick(
    bot: PaperBot,
    balance: FakeBalance,
    candles: Sequence[Any],
    book: Optional[dict],
    rule: str,
    now_s: float,
    engine: Any = None,
    rules: Optional[MarketRules] = None,
    wires: Any = None,
    turns: Any = None,
    candle_read: bool = True,
    sized: bool = True,
    hunger: Optional[HungerCount] = None,
) -> PaperTick:
    """Evaluate the shipped chains against ``book``'s last trade over the
    newest bar of ``candles`` and fill what latched at ``book``'s
    ``best_bid`` or ``best_ask``, ``engine`` the ``VotingEngine`` the window
    is voted by, its Z-Score beside the ``ChartTurns`` ``turns``; a refusal
    arms nothing.

    ``reset_growth_cycle`` reads the bar's band position before the context is
    built, as the Simulator's walk reads it, so the growth cycle and the gates
    see the same bar. ``wires`` reaches ``apply_scrum``
    unchanged.
    """
    from ..trading.ta_engine import VotingEngine

    held = dict(book or {})
    bid = float(held.get("best_bid") or 0.0)
    ask = float(held.get("best_ask") or 0.0)
    last = float(held.get("last") or 0.0)
    counted = hunger if hunger is not None else HungerCount()
    refusal = refusal_for(bot, candles, book, candle_read, sized)
    if refusal:
        close = float(candles[-1].close) if candles else 0.0
        return PaperTick(
            bot_id=bot.bot_id,
            symbol=bot.symbol,
            wall_ms=int(now_s * 1000),
            candles_read=len(candles),
            price=close,
            scrum_armed=False,
            fold_armed=False,
            refusal=refusal,
            bid=bid,
            ask=ask,
            last=last or close,
            hunger=counted,
        )
    window = list(candles[-WINDOW_CANDLES:])
    reading = bb_reading(window, bot)
    voter = engine if engine is not None else VotingEngine(weights=paper_weights())
    summary = voter.compute_all(
        window,
        bot.ta_timeframe,
        symbol=bot.symbol,
        history=list(candles),
        turns=turns,
    )
    close = float(window[-1].close)
    stamp = int(window[-1].timestamp)
    last = last or close
    reset_growth_cycle(balance, reading)
    counted = tape_hunger(bot, balance, window, reading, last, counted)
    zone = paper_zone_read(bot, balance, window, summary, last)
    context = paper_tape_context(
        bot,
        balance,
        window,
        reading,
        summary,
        last,
        zone=zone,
        hunger=hunger_skew(bot, counted.candles),
    )
    armed = latch(context)
    state = vote_boost.zone_state(
        zone,
        past_interval=not context.below_interval,
        late_side="",
        scrum=(bool(armed["scrum_armed"]), armed["scrum_held_by"]),
        fold=(bool(armed["fold_armed"]), armed["fold_held_by"]),
        meter=tape_meter(bot, balance, context, zone),
    )
    filled = None
    refused: list[str] = []
    if armed["scrum_armed"]:
        filled = apply_scrum(
            bot,
            balance,
            bid,
            now_s,
            stamp,
            context.delta,
            rule,
            rules,
            refused.append,
            wires,
            band=reading,
        )
    elif armed["fold_armed"]:
        filled = apply_fold(
            bot,
            balance,
            ask,
            last,
            now_s,
            stamp,
            rule,
            rules,
            refused.append,
            delta=context.delta,
            below_interval=context.below_interval,
        )
        if filled is not None and wires is not None:
            land_wire_credits(wires, bot.bot_id, balance)
    if filled is not None:
        counted = HungerCount()
        filled = replace(
            filled,
            bid=bid,
            ask=ask,
            last=last,
            target_usd_after=float(balance.target_usd),
        )
    return PaperTick(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        wall_ms=int(now_s * 1000),
        candles_read=len(window),
        price=close,
        scrum_armed=bool(armed["scrum_armed"]),
        fold_armed=bool(armed["fold_armed"]),
        filled=filled,
        order_refusal=refused[0] if refused else "",
        scrum_blockers=tuple(str(one) for one in armed["scrum_blockers"]),
        fold_blockers=tuple(str(one) for one in armed["fold_blockers"]),
        scrum_fixture=paper_log.scrum_fixture(
            context, armed["scrum_overrides_applied"]
        ),
        fold_fixture=paper_log.fold_fixture(context, armed["fold_overrides_applied"]),
        bid=bid,
        ask=ask,
        last=last,
        zone_state=state,
        hunger=counted,
        summary=summary,
    )


@dataclass
class PaperRun:
    """The fleet, its fake balances, its ledger and what the ticks produced.

    Every field lives in memory and the only file a run writes is the paper log
    under ``src.paper.paper_paths.PAPER_ROOT``.
    """

    bots: tuple[PaperBot, ...] = ()
    state: str = IDLE
    started_at_ms: int = 0
    ledger: PaperLedger = field(default_factory=PaperLedger)
    balances: dict[str, FakeBalance] = field(default_factory=dict)
    last_price: dict[str, float] = field(default_factory=dict)
    trades: list[PaperTrade] = field(default_factory=list)
    ticks: list[PaperTick] = field(default_factory=list)
    refusals: dict[str, str] = field(default_factory=dict)
    #: The newest ``PaperTick.zone_state`` for each bot, by ``bot_id``.
    zone_states: dict[str, vote_boost.ZoneState] = field(default_factory=dict)
    #: Each bot's ``zone_phase.ZoneCount`` after its newest Paper tick, by ``bot_id``.
    zone_counts: dict[str, Any] = field(default_factory=dict)
    #: The newest ``PaperTick.summary`` each bot's full check voted on, by ``bot_id``.
    summaries: dict[str, Any] = field(default_factory=dict)
    ticks_made: int = 0
    #: The ``MarketRules`` recorded for each bot's market, by ``bot_id``, read
    #: once at ``start`` and handed to every ``tick``.
    market_rules: dict[str, MarketRules] = field(default_factory=dict)
    #: The ``ChartTurns`` each ``tick`` joins, by ``(venue, symbol, timeframe)``.
    turns: dict[tuple[str, str, str], Any] = field(default_factory=dict)
    #: Each bot's ``HungerCount`` after its newest Paper tick, by ``bot_id``.
    hunger: dict[str, HungerCount] = field(default_factory=dict)

    @property
    def running(self) -> bool:
        """True while ``state`` reads ``STARTED``."""
        return self.state == STARTED

    def figures(self) -> dict:
        """``ledger.figures`` over ``balances`` at ``last_price``."""
        return self.ledger.figures(self.balances, self.last_price)

    @property
    def summary(self) -> dict:
        """The counts the Paper pane reports."""
        return {
            "bots": len(self.bots),
            "bots_open": len(self.balances),
            "ticks": self.ticks_made,
            "worked": len(self.ticks),
            "scrum_armed": sum(1 for one in self.ticks if one.scrum_armed),
            "fold_armed": sum(1 for one in self.ticks if one.fold_armed),
            "scrum_trades": sum(1 for one in self.trades if one.side == SCRUM),
            "fold_trades": sum(1 for one in self.trades if one.side == FOLD),
            "fees_usd": sum(one.fee_usd for one in self.trades),
            "realized_usd": sum(one.realized_usd for one in self.trades),
            "budget_usd": self.ledger.fleet_target_usd,
        }

    def bot_for(self, bot_id: str) -> Optional[PaperBot]:
        """The bot whose ``bot_id`` is ``bot_id``, or None."""
        for bot in self.bots:
            if bot.bot_id == str(bot_id):
                return bot
        return None


def candles_for(feed: Any, bot: PaperBot) -> list[Any]:
    """``bot``'s live read from ``feed``: ``READ_CANDLES`` intervals through ``fill_empty_intervals``, the newest ``WINDOW_CANDLES`` rows parsed by ``candles_from_raw`` and the older rows by ``history_candles``."""
    from ..trading.band_touch import MS_PER_S
    from ..trading.candle_feed import (
        READ_CANDLES,
        fill_empty_intervals,
        history_candles,
    )
    from ..trading.indicators.types import candles_from_raw
    from ..trading.phantom_balance import TIMEFRAME_SECONDS

    raw = feed.candles(bot.exchange_id, bot.symbol, bot.ta_timeframe, READ_CANDLES)
    if not raw:
        return []
    sent = history_candles(raw[:-WINDOW_CANDLES]) + candles_from_raw(
        raw[-WINDOW_CANDLES:]
    )
    seconds = TIMEFRAME_SECONDS.get(str(bot.ta_timeframe or ""), 0)
    return fill_empty_intervals(sent, seconds * MS_PER_S, READ_CANDLES)


def run_rule(venue: str) -> Optional[str]:
    """``unit_rule`` for ``CLASS_CRYPTO`` on ``venue``, None when uncited."""
    return unit_rule(CLASS_CRYPTO, str(venue or ""))


def run_market_rules(bots: Sequence[PaperBot]) -> dict[str, MarketRules]:
    """The ``MarketRules`` recorded for each bot's market, by ``bot_id``.

    Every bot's own ``exchange_id`` is the venue that would execute its order,
    and a market with nothing recorded answers a ``MarketRules`` whose ``read``
    is False.
    """
    found: dict[str, MarketRules] = {}
    for bot in bots:
        recorded = recorded_rules(bot.exchange_id, bot.symbol, CLASS_CRYPTO)
        found[bot.bot_id] = replace(
            recorded,
            session=venue_session(CLASS_CRYPTO, bot.exchange_id),
            order_types=order_types_for(recorded, CLASS_CRYPTO, bot.exchange_id),
            settlement_days=venue_settlement_days(CLASS_CRYPTO, bot.exchange_id),
        )
    return found


def start(bots: Sequence[PaperBot]) -> PaperRun:
    """Mark a run started over ``bots``, asking the feed for nothing yet;
    ``opening_ledger`` sets Paper Spendable and Paper Locked to the fleet's
    dollar target and each balance opens on its first worked tick."""
    return PaperRun(
        bots=tuple(bots),
        state=STARTED,
        started_at_ms=wall_clock_ms(),
        market_rules=run_market_rules(bots),
        ledger=opening_ledger(bots),
    )


def record(run: PaperRun, bot: PaperBot, seen: PaperTick) -> None:
    """File ``seen`` on ``run``, its ``zone_phase.next_zone_count`` among it, and append its row to the paper log."""
    from ..trading.zone_phase import (
        ZoneCount,
        fill_sent_side,
        next_zone_count,
        state_zone_phase,
    )

    run.ticks.append(seen)
    run.zone_states[bot.bot_id] = seen.zone_state
    run.hunger[bot.bot_id] = seen.hunger
    if seen.summary is not None:
        run.summaries[bot.bot_id] = seen.summary
    run.zone_counts[bot.bot_id] = next_zone_count(
        run.zone_counts.get(bot.bot_id) or ZoneCount(),
        seen.zone_state,
        fill_sent_side(seen.filled),
        state_zone_phase(seen.zone_state),
    )
    price = seen.last or seen.price
    if price > 0.0:
        run.last_price[bot.bot_id] = price
    if seen.filled is not None:
        run.trades.append(seen.filled)
        run.ledger.record_close(seen.filled.realized_usd)
    if seen.refusal:
        run.refusals[bot.bot_id] = seen.refusal
    else:
        run.refusals.pop(bot.bot_id, None)
    paper_log.append_row(paper_log.paper_row(seen, bot.exchange_id, run.figures()))


def stop(run: PaperRun) -> PaperRun:
    """Mark ``run`` stopped; its balances, ledger and trades stay readable."""
    run.state = STOPPED
    return run


class PaperRunner:
    """One worker thread checking ``run``'s bots over ``exchange`` on Live's
    5-second blocks and Read Rates: ``states`` answers each record's state so only
    ``RUNNING_STATE`` bots are checked, ``on_trade`` takes each ``PaperTrade``,
    ``on_tick`` each ``PaperTick``, ``on_stats`` each ``BotStatsSnapshot``,
    ``on_figures`` the ledger's figures after each pass that priced or worked a
    bot, ``on_finished`` the run when the
    loop ends, ``say`` each line, and ``clock`` is the one seam time is read
    through.

    ``wires`` is the ``PaperWireManager`` the run routes sale Profit over: each
    balance is held through ``attach_bot`` on the tick that opens it and given
    back through ``release_bot`` when the loop ends."""

    def __init__(
        self,
        run: PaperRun,
        exchange: Any,
        states: Callable[[], dict],
        on_trade: Optional[Callable[[PaperTrade], None]] = None,
        on_tick: Optional[Callable[[PaperTick], None]] = None,
        on_figures: Optional[Callable[[dict], None]] = None,
        on_finished: Optional[Callable[[PaperRun], None]] = None,
        on_stats: Optional[Callable[[BotStatsSnapshot], None]] = None,
        say: Optional[Callable[..., None]] = None,
        clock: Optional[WallClock] = None,
        tick_interval_s: float = TICK_INTERVAL_S,
        wires: Optional[PaperWireManager] = None,
    ) -> None:
        from ..trading.ta_engine import VotingEngine

        self._wires = wires
        self._run = run
        self._exchange = exchange
        self._states = states
        self._on_trade = on_trade
        self._on_tick = on_tick
        self._on_figures = on_figures
        self._on_finished = on_finished
        self._on_stats = on_stats
        self._say = say
        self._clock = clock if clock is not None else WALL_CLOCK
        self._tick_interval_s = float(tick_interval_s)
        self._fit_held_below_zero = False
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        #: The block of each running bot's last full check, by ``bot_id``.
        self._full_block: dict[str, float] = {}
        self._engine = VotingEngine(weights=paper_weights())

    @property
    def run(self) -> PaperRun:
        """The run this runner ticks."""
        return self._run

    @property
    def wires(self) -> Optional[PaperWireManager]:
        """The ``PaperWireManager`` this run routes sale Profit over, or None."""
        return self._wires

    @property
    def thread(self) -> Optional[threading.Thread]:
        """The worker thread, None before ``start``."""
        return self._thread

    def take_weights(self) -> dict[str, float]:
        """``paper_weights``, handed to ``_engine`` through ``set_weights`` where they differ from its own."""
        held = paper_weights()
        if held != self._engine.weights:
            self._engine.set_weights(held)
        return held

    def running(self) -> bool:
        """True while the worker thread is alive."""
        thread = self._thread
        return thread is not None and thread.is_alive()

    def start(self) -> threading.Thread:
        """Start the ``RUN_THREAD_NAME`` daemon thread over ``_loop``."""
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._loop, name=RUN_THREAD_NAME, daemon=True
        )
        self._thread.start()
        return self._thread

    def stop(self) -> None:
        """Set the event the loop reads before each tick and each wait."""
        self._stop.set()

    def _loop(self) -> None:
        from ..exchange.fleet_clock import next_boundary

        try:
            while not self._stop.is_set():
                self.advance()
                if self._stop.is_set():
                    break
                now = self._clock.now()
                due = next_boundary(now, self._tick_interval_s)
                self._clock.wait(self._stop, due - now)
        except Exception as exc:
            logger.exception("paper run failed: %s", exc)
            if self._say is not None:
                self._say(f"Paper run failed: {exc}")
        stop(self._run)
        self.close_stats()
        self.release_balances()
        if self._on_finished is not None:
            self._on_finished(self._run)

    def release_balances(self) -> int:
        """Give every attached balance back to ``_wires`` through
        ``release_bot`` and answer how many were held; the wires and the
        ledgers stay, so the next run routes over the same topology."""
        if self._wires is None:
            return 0
        released = 0
        for bot in self._run.bots:
            if self._wires.release_bot(bot.bot_id):
                released += 1
        return released

    def close_stats(self) -> int:
        """Post one ``SNAPSHOT_END`` snapshot per opened balance carrying
        ``STOPPED_STATE``, the mark the row reads after Stop Paper Run, and
        answer how many were posted."""
        posted = 0
        for bot in self._run.bots:
            balance = self._run.balances.get(bot.bot_id)
            if balance is None:
                continue
            price = self._run.last_price.get(bot.bot_id, balance.opening_price)
            if self.post_stats(
                bot, balance, float(price), None, SNAPSHOT_END, STOPPED_STATE
            ):
                posted += 1
        return posted

    def advance(self) -> list[PaperTick]:
        """One block's check of every bot whose state reads ``RUNNING_STATE``,
        as ``ScrummingBot.tick`` checks each block: ``work`` runs the full check
        where ``block_runs_full`` reads a first check, a new boundary of the
        bot's Read Rate, or the block's ``block_prices`` price in its zone, and
        that price lands in ``last_price``; ``on_figures`` is handed the ledger's
        figures after a pass that priced or worked a bot."""
        from ..exchange.fleet_clock import block_runs_full, block_start

        states = dict(self._states() or {})
        running = [
            bot for bot in self._run.bots if states.get(bot.bot_id) == RUNNING_STATE
        ]
        held = {bot.bot_id for bot in running}
        for bot_id in [one for one in self._full_block if one not in held]:
            del self._full_block[bot_id]
        block_s = block_start(self._clock.now())
        due = {
            bot.bot_id: block_runs_full(
                bot.bot_id not in self._full_block,
                False,
                self._full_block.get(bot.bot_id, 0.0),
                block_s,
                read_period_s(bot),
            )
            for bot in running
        }
        prices = self.block_prices(
            [bot for bot in running if not due[bot.bot_id]], block_s
        )
        made: list[PaperTick] = []
        for bot in running:
            self._run.ticks_made += 1
            in_zone = False
            if not due[bot.bot_id]:
                price = float(prices.get((bot.exchange_id, bot.symbol), 0.0))
                if price > 0.0:
                    self._run.last_price[bot.bot_id] = price
                balance = self._run.balances.get(bot.bot_id)
                state = self._run.zone_states.get(bot.bot_id)
                in_zone = balance is not None and price_in_zone(
                    bot, balance, state, price
                )
                if not in_zone:
                    continue
            first = bot.bot_id not in self._full_block
            made.append(self.work(bot, full_check_cause(bot, first, in_zone, block_s)))
            self._full_block[bot.bot_id] = block_s
            if self._stop.is_set():
                break
        if (made or prices) and self._on_figures is not None:
            self._on_figures(self._run.figures())
        return made

    def block_prices(
        self, bots: Sequence[PaperBot], block_s: float
    ) -> dict[tuple[str, str], float]:
        """One ``prices`` read of ``bots``' markets for the block at ``block_s``,
        by ``(venue, symbol)``; empty without a venue call where ``bots`` is."""
        from ..exchange.api_logger import asked_because
        from ..exchange.fleet_clock import utc_clock

        markets = sorted({(bot.exchange_id, bot.symbol) for bot in bots})
        if not markets:
            return {}
        feeds = (
            f"the 5-second check of {len(markets)} paper market(s): Current "
            "Position Value, Target Delta and the place against the bands"
        )
        because = f"the paper run's block at {utc_clock(block_s)} UTC began"
        with asked_because(feeds, because):
            return self._exchange.prices(markets)

    def fit_fold_budget(self) -> int:
        """``back_test.fit_fold_budget`` of the balances against Paper Spendable, each line on the paper log, and ``FIT_HELD_FORMAT`` once when Paper Spendable falls below zero, where the fit removes nothing."""
        from ..simulator.back_test import fit_fold_budget as fit

        spendable = self._run.figures().get("spendable_usd")
        below = float(spendable or 0.0) < 0.0
        if below and not self._fit_held_below_zero:
            logger.info(FIT_HELD_FORMAT.format(spendable=float(spendable or 0.0)))
        self._fit_held_below_zero = below
        rates = {one.bot_id: float(one.quote_to_usd or 1.0) for one in self._run.bots}
        lines = fit(self._run.balances, spendable, rates, self._clock.now())
        for bot_id, line in lines.items():
            logger.info("%s: %s", bot_id, line)
        return len(lines)

    def stop_candles(self, bot: PaperBot, candles: list[Any], turns: Any) -> list[Any]:
        """``candles`` led by the candles a stop left that ``turns`` has not judged, asked from ``_exchange`` through ``StopRead``."""
        from ..exchange.api_logger import asked_because
        from ..trading.band_touch import MS_PER_S
        from ..trading.candle_feed import StopRead
        from ..trading.phantom_balance import TIMEFRAME_SECONDS

        timeframe = str(bot.ta_timeframe or "")
        stop = StopRead(turns, candles, TIMEFRAME_SECONDS.get(timeframe, 0) * MS_PER_S)
        if stop.ask() is None:
            return stop.candles()
        with asked_because(*stop.cause(timeframe, bot.symbol)):
            while (since := stop.ask()) is not None:
                try:
                    rows = self._exchange.candles(
                        bot.exchange_id,
                        bot.symbol,
                        timeframe,
                        stop.limit(),
                        since_ms=since,
                    )
                except Exception as exc:
                    stop.fail(exc)
                else:
                    stop.answer(rows or [])
        return stop.finish(timeframe, bot.symbol)

    def work(self, bot: PaperBot, because: str) -> PaperTick:
        """One full check of ``bot``: the adapter's ``ticker`` and
        ``candles`` read on this thread for the cause ``because`` names, led by
        ``stop_candles``, the balance opened at ``last`` on the first,
        ``take_weights``, ``tick`` over them, ``record`` on the run,
        ``fit_fold_budget`` of the fleet, ``on_trade`` per fill and ``on_tick``
        after.

        ``post_stats`` carries the opening snapshot on the tick the balance
        opens, with ``SNAPSHOT_START`` and ``RUNNING_STATE``, and one snapshot
        after every tick, ``SNAPSHOT_FILL`` when it filled.

        The tick that opens a balance hands it to ``_wires.attach_bot`` and
        runs ``land_wire_credits`` once, so a share parked before this bot
        opened reaches the tranches it already holds.
        """
        from ..exchange.api_logger import asked_because
        from ..trading.indicators.zscore import ChartTurns
        from ..trading.scrumming.sizing import recorded_size_rules

        feeds = f"the full check of {bot.symbol}: its gates and its fill price"
        candle_read = self._exchange.publishes_candles(bot.exchange_id)
        with asked_because(feeds, because):
            book = self._exchange.ticker(bot.exchange_id, bot.symbol)
            candles = candles_for(self._exchange, bot) if candle_read else []
        turns = self._run.turns.setdefault(
            (bot.exchange_id, bot.symbol, str(bot.ta_timeframe or "")), ChartTurns()
        )
        if candle_read:
            candles = self.stop_candles(bot, candles, turns)
        balance = self._run.balances.get(bot.bot_id)
        market = self._run.market_rules.get(bot.bot_id)
        rule = run_rule(bot.exchange_id) or ""
        sized = bool(rule) or recorded_size_rules(market)
        opened = False
        if balance is None and not refusal_for(bot, candles, book, candle_read, sized):
            price = float((book or {}).get("last") or candles[-1].close)
            balance = opening_balance(bot, price, rule, market)
            self._run.balances[bot.bot_id] = balance
            opened = True
            if self._wires is not None:
                self._wires.attach_bot(bot.bot_id, balance)
                land_wire_credits(self._wires, bot.bot_id, balance)
        held = balance or FakeBalance()
        self.take_weights()
        seen = tick(
            bot,
            held,
            candles,
            book,
            rule,
            self._clock.now(),
            self._engine,
            market,
            self._wires,
            turns,
            candle_read,
            sized,
            self._run.hunger.get(bot.bot_id),
        )
        refused_before = self._run.refusals.get(bot.bot_id, "")
        record(self._run, bot, seen)
        if seen.refusal and seen.refusal != refused_before and self._say is not None:
            self._say(
                REFUSAL_LINE_FORMAT.format(
                    bot_id=bot.bot_id,
                    symbol=bot.symbol,
                    venue=bot.exchange_id,
                    refusal=seen.refusal,
                ),
                REFUSAL_LINE_LEVEL,
            )
        self.fit_fold_budget()
        priced = seen.last or seen.price
        if opened:
            self.post_stats(bot, held, priced, seen, SNAPSHOT_START, RUNNING_STATE)
        if seen.filled is not None and self._on_trade is not None:
            self._on_trade(seen.filled)
        if not seen.refusal:
            event = SNAPSHOT_FILL if seen.filled is not None else SNAPSHOT_TICK
            self.post_stats(bot, held, priced, seen, event)
        if self._on_tick is not None:
            self._on_tick(seen)
        return seen

    def post_stats(
        self,
        bot: PaperBot,
        balance: FakeBalance,
        price: float,
        seen: Optional[PaperTick],
        event: str,
        state: str = "",
    ) -> Optional[BotStatsSnapshot]:
        """Hand ``on_stats`` the ``stats_snapshot`` of ``balance`` at
        ``price``, the shape ``PaperFleetSource.write_stats`` writes into the
        held record; answers the snapshot, or None with no ``on_stats``.

        ``stats_snapshot`` is the Simulator's own builder over a duck-typed
        position, so a paper row and a simulated row carry the same keys.
        """
        if self._on_stats is None:
            return None
        stamp = int(seen.wall_ms) if seen is not None else int(self._clock.now() * 1000)
        snapshot = stats_snapshot(
            bot,
            balance,
            float(price),
            stamp,
            len(self._run.ticks),
            event,
            state=state,
            zone_count=self._run.zone_counts.get(bot.bot_id),
        )
        self._on_stats(snapshot)
        return snapshot


__all__ = [
    "IDLE",
    "MIN_CANDLES",
    "NO_BOOK_TEXT",
    "NO_FEED_TEXT",
    "SNAPSHOT_END",
    "SNAPSHOT_FILL",
    "SNAPSHOT_START",
    "SNAPSHOT_TICK",
    "STOPPED_STATE",
    "BotStatsSnapshot",
    "paper_tape_context",
    "paper_zone_read",
    "NO_CANDLE_READ_FORMAT",
    "NO_SIZE_RULE_FORMAT",
    "REFUSAL_LINE_FORMAT",
    "RUN_STATES",
    "RUN_THREAD_NAME",
    "RUNNING_STATE",
    "STARTED",
    "STOPPED",
    "TAKER_FEE_PCT",
    "TICK_INTERVAL_S",
    "WALL_CLOCK",
    "WINDOW_CANDLES",
    "PaperRun",
    "PaperRunner",
    "PaperTick",
    "PaperTrade",
    "WallClock",
    "apply_fold",
    "apply_scrum",
    "candles_for",
    "fold_taper",
    "land_wire_credits",
    "opening_balance",
    "paper_fold_distance",
    "paper_scrum_excess_usd",
    "record",
    "refusal_for",
    "route_sale_profit",
    "run_market_rules",
    "run_rule",
    "start",
    "stop",
    "taker_fee_pct",
    "tick",
    "wall_clock_ms",
]
