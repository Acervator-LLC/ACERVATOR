"""Fleet-wide sums for BotManager.

Two of them: what the other bots have claimed of a shared pool, and the
dashboard aggregate.
"""

from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass
from typing import Any, Optional, Sequence

from ...exchange.history_store import TradeCounts, line_counts, published_figure
from ...exchange.idempotency import get_idempotency_layer
from ..market_cycles import cycle_figures, cycle_lengths
from ..smart_wire import is_mature, mature_profit_usd
from ..target_bands import fleet_ammo
from ..vote_boost import ZONE_OUTSIDE, ZONE_TRADE_NOW, ZONE_WAITING
from .config import (
    CASH_CURRENCIES,
    DOLLAR_PEGGED_CURRENCIES,
    UNREADABLE_TOTALS_KEY,
    BotState,
    as_finite_float,
    as_whole_count,
)

logger = logging.getLogger("acervator.bot")

#: The published count each ``zone_phase.ZoneCount`` count feeds; the header strip's ZONE segment draws the three.
ZONE_TOTALS = {
    ZONE_TRADE_NOW: "bots_trade_now",
    ZONE_WAITING: "bots_waiting",
    ZONE_OUTSIDE: "bots_outside_zone",
}

#: The published list of each running Scrumming bot's symbol, ZONE count and phase, for the ZONE mouse-overs.
ZONE_BOTS_KEY = "zone_bots"


def zone_figures(counted: list) -> dict:
    """The ``ZONE_TOTALS`` counts and the ``ZONE_BOTS_KEY`` list of each ``(symbol, zone_phase.ZoneCount)`` pair in ``counted``."""
    totals = dict.fromkeys(ZONE_TOTALS.values(), 0)
    listed = []
    for symbol, held in counted:
        totals[ZONE_TOTALS[held.count]] += 1
        listed.append({"symbol": str(symbol), "count": held.count, "phase": held.phase})
    return {**totals, ZONE_BOTS_KEY: listed}


#: The published map of each bot id to its ``cycle_lengths``; the header strip's CYCLE TIME reads the selected bot's or the sector's.
CYCLE_LENGTHS_KEY = "cycle_lengths"

#: The published ``published_figure`` of the fleet's markets from ``year_start_s``; the header strip's TOTAL TRADES / FILLS draws it.
TRADES_FIGURE_KEY = "trades_figure"

#: The published ``published_figure`` of the fleet's markets from ``local_day_start_s``; TRADES / FILLS PER DAY draws it.
TRADES_TODAY_FIGURE_KEY = "trades_today_figure"

#: The published id of the bot holding the newest fill, whose asset class ``last_trade_class`` names.
LAST_TRADE_BOT_KEY = "last_trade_bot"

#: The published ``VenueTree`` the Exchanges window draws its rows from.
VENUE_TREE_KEY = "venue_tree"

#: The published ``exchange_cash`` answer, each exchange's cash by its id.
CASH_BY_EXCHANGE_KEY = "wallet_cash_by_exchange"


def local_day_start_s(now_s: float) -> float:
    """Unix seconds of 00:00 on ``now_s``'s date, in the time zone ``time.localtime`` reads from the system clock."""
    held = time.localtime(now_s)
    return time.mktime((held.tm_year, held.tm_mon, held.tm_mday, 0, 0, 0, 0, 0, -1))


#: The published total every bot's ``accrued_growth_usd`` feeds.
ACCRUED_TOTAL = "total_accrued_usd"

#: The three Scrummed totals. The published pair falls back from the
#: year-to-date sum to the lifetime one, so either refusal marks all three.
SCRUMMED_TOTALS = (
    "total_scrummed_usd",
    "total_scrummed_usd_ytd",
    "total_scrummed_usd_lifetime",
)

#: The three Folded totals, read the same way as SCRUMMED_TOTALS.
FOLDED_TOTALS = (
    "total_folded_usd",
    "total_folded_usd_ytd",
    "total_folded_usd_lifetime",
)

#: The totals one exchange's cash answer feeds.
CASH_TOTALS = ("wallet_cash_usd", "total_account_value_usd")

#: The totals one bot's maturity reading feeds.
MATURE_TOTALS = ("total_mature_exchange", "mature_positions")

#: The totals one bot's Ammo reading feeds, each a key ``fleet_ammo`` answers.
AMMO_TOTALS = (
    "total_target_delta_usd",
    "buyers_short_usd",
    "sellers_over_usd",
    "buyer_bots",
    "seller_bots",
    "bots_scrum_territory",
    "bots_fold_territory",
)

#: The totals one bot's position value feeds: the Locked column, the account
#: value, the maturity reading taken against it and the Ammo distance.
POSITION_TOTALS = (
    (
        "crypto_position_value_usd",
        "total_account_value_usd",
    )
    + MATURE_TOTALS
    + AMMO_TOTALS
)

#: The totals one bot's exchange-freshness stamp gates.
FRESHNESS_TOTALS = (
    "bots_with_fresh_exchange_data",
    "realised_history_complete",
) + MATURE_TOTALS

#: The counts one bot's run state feeds.
STATE_TOTALS = ("running", "errored")

#: Every total one bot's ``stats`` feeds, marked together when ``stats``
#: itself cannot be reached.
STATS_TOTALS = tuple(
    dict.fromkeys(
        SCRUMMED_TOTALS
        + FOLDED_TOTALS
        + POSITION_TOTALS
        + FRESHNESS_TOTALS
        + (
            "total_realised_pnl",
            "total_errors_lifetime",
            "total_realized_exchange",
            "total_fees_exchange",
        )
    )
)


@dataclass(frozen=True)
class PositionFigures:
    """One bot's part of the counters panel as ``FleetTotals`` admitted it, None for a refused figure, with its ``OrderLine`` values since the year start."""

    bot_id: str
    venue: str
    label: str = ""
    running: Optional[bool] = False
    zone: tuple = ()
    scrummed: tuple = (0.0, 0.0)
    folded: tuple = (0.0, 0.0)
    accrued: Optional[float] = 0.0
    errors: Optional[int] = 0
    spans: tuple = ()
    last_fill_s: Optional[float] = None
    orders: tuple = ()
    counting: tuple = ((), ())


@dataclass(frozen=True)
class VenueTree:
    """Each bot's ``PositionFigures``, each venue's ``OTHER_HOLDER`` orders, the year and day ``starts``, and which of SCRUMMED and FOLDED read the year."""

    positions: tuple
    others: tuple
    starts: tuple
    year_totals: tuple


def known_sum(figures: list, keys: tuple, unreadable: set) -> Any:
    """The sum of ``figures`` that are not None, naming ``keys`` in ``unreadable`` where one is None."""
    if any(one is None for one in figures):
        unreadable.update(keys)
    return sum(one for one in figures if one is not None)


def figure_sums(
    parts: Sequence[PositionFigures], starts: tuple, year_totals: tuple
) -> dict:
    """The counters panel's figures over ``parts`` under the aggregate's keys, each total a None figure left out named under ``UNREADABLE_TOTALS_KEY``.

    ``starts`` holds the year and day starts, and ``year_totals`` whether SCRUMMED and FOLDED read the year's sums.
    """
    unreadable: set = set()
    scrummed = [
        known_sum([part.scrummed[at] for part in parts], SCRUMMED_TOTALS, unreadable)
        for at in range(len(year_totals))
    ]
    folded = [
        known_sum([part.folded[at] for part in parts], FOLDED_TOTALS, unreadable)
        for at in range(len(year_totals))
    ]
    accrued = known_sum([part.accrued for part in parts], (ACCRUED_TOTAL,), unreadable)
    errors = known_sum(
        [part.errors for part in parts], ("total_errors_lifetime",), unreadable
    )
    running = known_sum(
        [None if part.running is None else int(part.running) for part in parts],
        ("running",),
        unreadable,
    )
    year_start_s, day_start_s = starts
    cycles_today, total_cycles = cycle_figures(
        [span for part in parts for span in part.spans], day_start_s
    )
    year = day = TradeCounts()
    newest: Optional[float] = None
    newest_bot = ""
    for part in parts:
        year = year + line_counts(part.orders, year_start_s)
        day = day + line_counts(part.orders, day_start_s)
        if part.last_fill_s is not None and (
            newest is None or part.last_fill_s > newest
        ):
            newest, newest_bot = part.last_fill_s, part.bot_id
    return {
        "running": running,
        **zone_figures([pair for part in parts for pair in part.zone]),
        "cycles_today": cycles_today,
        "total_cycles": total_cycles,
        CYCLE_LENGTHS_KEY: {
            part.bot_id: cycle_lengths(part.spans) for part in parts if part.spans
        },
        "total_errors_lifetime": errors,
        ACCRUED_TOTAL: round(accrued, 4),
        "total_trades": year.orders,
        "trades_today": day.orders,
        TRADES_FIGURE_KEY: published_figure(
            year, [market for part in parts for market in part.counting[0]]
        ),
        TRADES_TODAY_FIGURE_KEY: published_figure(
            day, [market for part in parts for market in part.counting[1]]
        ),
        "last_trade_time": newest,
        LAST_TRADE_BOT_KEY: newest_bot,
        "total_scrummed_usd": round(scrummed[0] if year_totals[0] else scrummed[1], 4),
        "total_folded_usd": round(folded[0] if year_totals[1] else folded[1], 4),
        "total_scrummed_usd_ytd": round(scrummed[0], 4),
        "total_folded_usd_ytd": round(folded[0], 4),
        "total_scrummed_usd_lifetime": round(scrummed[1], 4),
        "total_folded_usd_lifetime": round(folded[1], 4),
        UNREADABLE_TOTALS_KEY: sorted(unreadable),
    }


def exchange_cash(pool: Any, totals: FleetTotals) -> dict[str, Optional[float]]:
    """Each exchange's ``CASH_CURRENCIES`` totals from ``MarketDataPool.answered_totals``
    added, each admitted by ``totals``; None where one holds no answer or no number."""
    if pool is None:
        return {}
    found = pool.answered_totals(CASH_CURRENCIES)
    cash: dict[str, Optional[float]] = {}
    for exchange_id in sorted(found):
        figures = list(found[exchange_id].values())
        if None in figures:
            cash[exchange_id] = None
            continue
        admitted = [totals.money(total, *CASH_TOTALS) for total in figures]
        known = [usd for usd in admitted if usd is not None]
        cash[exchange_id] = (
            round(sum(known), 4) if len(known) == len(admitted) else None
        )
    return cash


def wallet_cash(cash_by_exchange: dict) -> Optional[float]:
    """SPENDABLE: the answered figures of ``cash_by_exchange`` added to four places, None where no exchange answered."""
    answered = [usd for usd in cash_by_exchange.values() if usd is not None]
    return round(sum(answered), 4) if answered else None


def accrued_growth_usd(
    target_balance: Any, anchor_target_balance: Any
) -> Optional[float]:
    """One bot's compounded growth: its live target less its anchor target.

    ``as_finite_float`` admits both figures, and a refused figure answers ``None``.
    """
    target = as_finite_float(target_balance)
    anchor = as_finite_float(anchor_target_balance)
    if target is None or anchor is None:
        return None
    return target - anchor


class FleetTotals:
    """The admissions one aggregate pass reads by, and the totals it marked.

    ``money``, ``count`` and ``flag`` each name every published total a refused
    figure feeds, which ``get_aggregate_stats`` publishes under
    ``UNREADABLE_TOTALS_KEY``.
    """

    def __init__(self) -> None:
        self.unreadable: set[str] = set()

    def money(self, value: Any, *totals: str) -> Optional[float]:
        """One stored dollar figure, or ``None`` after marking ``totals``."""
        amount = as_finite_float(value)
        if amount is None:
            self.unreadable.update(totals)
        return amount

    def count(self, value: Any, *totals: str) -> Optional[int]:
        """One stored whole count, or ``None`` after marking ``totals``."""
        counted = as_whole_count(value)
        if counted is None:
            self.unreadable.update(totals)
        return counted

    def flag(self, value: Any, *totals: str) -> bool:
        """One stored true or false; any other kind marks ``totals`` and is False."""
        if type(value) is bool:
            return value
        self.unreadable.update(totals)
        return False


class FleetAggregationMixin:
    """Aggregation half of ``BotManager``: totals computed across ``_bots``.

    Composed into ``BotManager``; ``self`` is the manager instance.
    """

    # Annotation only, supplied by BotManager at runtime: no attribute is
    # created and the runtime base stays `object`.
    _boot_state_records: dict
    _bots: dict
    _data_pool: Any
    _pnl_readings: dict

    #: The marked totals the last pass logged. The dashboard asks every two
    #: seconds, and an unchanged list is not logged again.
    _last_unreadable_totals: Optional[list] = None

    def _log_unreadable_totals(self, unreadable_totals: list) -> None:
        """Log the totals one pass could not sum whole, once per change.

        ``_last_unreadable_totals`` holds the last logged list, and an
        unchanged one is not logged again.
        """
        if unreadable_totals == self._last_unreadable_totals:
            return
        self._last_unreadable_totals = list(unreadable_totals)
        if not unreadable_totals:
            logger.info("Fleet totals: every dashboard total sums whole again.")
            return
        logger.warning(
            "Fleet totals: %d of the dashboard's totals could not be summed "
            "whole: %s. A stored figure for each of them was not a "
            "number. The header strip draws a dash for each and every other "
            "cell still carries its figure.",
            len(unreadable_totals),
            ", ".join(unreadable_totals),
        )

    def sum_sibling_tracked_units(
        self, bot_id: str, target_asset: str, exchange_id: str
    ) -> float:
        """Sum the ``_main_lots`` and ``_shadow_tranches`` units of every other bot on
        ``target_asset`` at ``exchange_id``, with the units of its unanswered buys.

        ``ReconciliationEngineMixin._claimable_exchange_units`` takes it off a balance
        reading of that venue, a paused bot's units included.
        """
        from ..scrumming.sizing import SIDE_BUY

        target_norm = (target_asset or "").upper()
        total = 0.0
        for other_id, other_bot in self._bots.items():
            if other_id == bot_id:
                continue
            try:
                if (other_bot.config.target_asset or "").upper() != target_norm:
                    continue
                if other_bot.config.exchange_id != exchange_id:
                    continue
            except Exception as _read_exc:
                logger.warning(
                    "Tracked-units total for %s skipped bot %s: its "
                    "coin setting could not be read (%s). None of that "
                    "bot's %s is counted in the total.",
                    bot_id,
                    other_id,
                    _read_exc,
                    target_norm or "coin",
                )
                continue
            try:
                lots = getattr(other_bot, "_main_lots", []) or []
                held = getattr(other_bot, "_shadow_tranches", []) or []
                for lot in (*lots, *held):
                    total += float(lot.get("units", 0) or 0)
                total += get_idempotency_layer().unanswered_units(
                    other_id, other_bot.config.symbol, SIDE_BUY
                )
            except Exception as _lot_exc:
                # Units added before the raise stay in the running total.
                logger.warning(
                    "Tracked-units total for %s stopped part-way "
                    "through bot %s: one of its purchase records "
                    "could not be read (%s). The total is short by "
                    "that bot's remaining %s.",
                    bot_id,
                    other_id,
                    _lot_exc,
                    target_norm or "coin",
                )
                continue
        return total

    def sibling_unanswered_units(
        self, bot_id: str, target_asset: str, exchange_id: str
    ) -> float:
        """The units every other bot's ``IdempotencyLayer.unanswered_units`` on ``target_asset`` at ``exchange_id`` may have moved, buys and sales together.

        A bot whose settings cannot be read raises, so no unanswered sale drops out of the total.
        """
        from ..scrumming.sizing import SIDE_BUY, SIDE_SELL

        target_norm = (target_asset or "").upper()
        layer = get_idempotency_layer()
        return math.fsum(
            layer.unanswered_units(other_id, other_bot.config.symbol, side)
            for other_id, other_bot in self._bots.items()
            if other_id != bot_id
            and (other_bot.config.target_asset or "").upper() == target_norm
            and other_bot.config.exchange_id == exchange_id
            for side in (SIDE_BUY, SIDE_SELL)
        )

    def sibling_fill_moves(
        self,
        bot_id: str,
        target_asset: str,
        exchange_id: str,
        moment_s: float,
    ) -> tuple[list, float, float]:
        """Every other bot's ``_uncounted_fills`` on ``target_asset`` at ``exchange_id`` as ``(booked_s, units)``, and the units of its open sales and buys."""
        from ..scrumming.reconciliation import kept_uncounted_fills
        from ..scrumming.sizing import SIDE_BUY, SIDE_SELL

        target_norm = (target_asset or "").upper()
        fills: list = []
        sold = 0.0
        bought = 0.0
        for other_id, other_bot in self._bots.items():
            if other_id == bot_id:
                continue
            try:
                if (other_bot.config.target_asset or "").upper() != target_norm:
                    continue
                if other_bot.config.exchange_id != exchange_id:
                    continue
                kept = kept_uncounted_fills(
                    getattr(other_bot, "_uncounted_fills", ()), moment_s
                )
                open_units = getattr(other_bot, "_open_order_units", None)
                other_sold = open_units(SIDE_SELL) if callable(open_units) else 0.0
                other_bought = open_units(SIDE_BUY) if callable(open_units) else 0.0
            except Exception as _read_exc:
                logger.warning(
                    "Fill moves for %s skipped bot %s: its fills or open orders "
                    "could not be read (%s). A balance reading is matched without "
                    "that bot's fills.",
                    bot_id,
                    other_id,
                    _read_exc,
                )
                continue
            fills += [(one["booked_s"], one["units"]) for one in kept]
            sold += other_sold
            bought += other_bought
        return fills, sold, bought

    def _one_sibling_claim(
        self,
        other_bot: Any,
        other_cfg: Any,
        dollar_pegged: bool,
        rate_bot: Any = None,
    ) -> tuple[Optional[float], str]:
        """What one other bot has claimed from the shared pool.

        The answer is in units of the pool's currency. Returns the claim
        and an empty reason, or ``None`` and the reason when it cannot be
        worked out. ``None`` is never zero: zero means
        the bot claims none of the pool, ``None`` means we do not know
        what it claims, and a bot that does not know must not guess low.

        Two kinds of claim are added together. A dollar allocation is
        turned into pool units with the cached rate of ``rate_bot``, its own
        where that is None. An allocated chunk is already in pool units and
        is added as it stands.
        """
        claim = 0.0
        try:
            target_usd = float(getattr(other_cfg, "target_balance", 0) or 0)
        except Exception as _t_exc:
            return None, f"its dollar allocation could not be read ({_t_exc})"
        if not math.isfinite(target_usd):
            return None, "its dollar allocation is not a number"
        if target_usd < 0:
            return None, (
                f"its dollar allocation is negative ({target_usd}), which "
                f"cannot be an amount of money"
            )
        if target_usd > 0:
            rate, why = self._sibling_pool_rate(
                other_bot if rate_bot is None else rate_bot, dollar_pegged
            )
            if rate is None:
                return None, why
            claim += target_usd / rate
        try:
            chunk_base = float(getattr(other_bot, "_chunk_size_base", 0) or 0)
        except Exception as _c_exc:
            return None, f"its allocated chunk could not be read ({_c_exc})"
        if not math.isfinite(chunk_base):
            return None, "its allocated chunk is not a number"
        if chunk_base < 0:
            return None, (
                f"its allocated chunk is negative ({chunk_base}), which "
                f"cannot be an amount held"
            )
        return claim + chunk_base, ""

    def _sibling_pool_rate(
        self,
        other_bot: Any,
        dollar_pegged: bool,
    ) -> tuple[Optional[float], str]:
        """How many dollars one unit of the pool currency is worth, read
        from the other bot's own cached ``_quote_to_usd``.

        Returns the rate and an empty reason, or ``None`` and the reason.
        A pool of a coin meant to be worth one dollar falls back to 1.0
        whenever the cached rate is unusable. No other pool does: on a
        Bitcoin pool that fallback reads a bot's $1,000 allocation as a
        claim on 1,000 Bitcoin.
        """
        raw: Any = None
        rate: Optional[float] = None
        try:
            # A missing rate is not the only failure here: the read itself
            # can raise, which a default value does not catch.
            raw = getattr(other_bot, "_quote_to_usd", None)
            if raw is not None:
                rate = float(raw)
        except Exception as _r_exc:
            if dollar_pegged:
                return 1.0, ""
            return None, f"its cached rate could not be read ({_r_exc})"
        if rate is not None and math.isfinite(rate) and rate > 0:
            return rate, ""
        if dollar_pegged:
            return 1.0, ""
        return None, (
            f"its cached rate is {raw!r}, so its dollar allocation "
            f"cannot be turned into pool units"
        )

    def sum_sibling_base_currency_claims(
        self,
        bot_id: str,
        exchange_id: str,
        currency: str,
    ) -> Optional[float]:
        """Sum of base-currency (quote-currency) claims by OTHER bots on
        the same exchange, in base-currency units.

        A "claim" is operator-allocated capital a bot OWNS even when it is
        not actively deployed:

          * **ScrummingBot** whose ``config.base_currency == currency``:
            its ``target_balance``, converted through the asking bot's
            ``_quote_to_usd``, whose age that bot's ``price_reads`` holds, and
            through its own where the asking bot has read none. That rate reads
            "1 unit of quote currency = N USD", so ``USD / _quote_to_usd``
            yields quote units. A pool of a coin meant to be worth one dollar
            needs no rate; any other pool with no usable rate counts as
            unreadable.
          * **ExtractorBot** whose ``config.base_currency == currency``:
            its ``_chunk_size_base``, the operator-allocated base-unit
            chunk, already in base units.

        Includes bots in every run state — a paused bot still owns its
        allocation, and restarting it must not surprise the active bot by
        un-reserving its funds. Excludes the querying bot, whose own claim
        is implicit, and bots on other exchanges, which are other pools.

        Returns ``None``, never a partial sum, when any bot in the pool
        cannot be read, and logs one warning naming every unreadable bot,
        its reason, and the incomplete total. A short total tells the
        asking bot money is free that another bot has already claimed,
        which is how two bots spend the same money. A caller that gets
        ``None`` must refuse to act and must not read it as zero claims.

        On success the caller subtracts the sum from the raw exchange
        balance to get its claim-aware free balance.
        """
        currency_norm = (currency or "").upper()
        if not currency_norm:
            logger.warning(
                "Asked what the other bots have claimed on %s, but no "
                "currency was named. Returning no total rather than "
                "zero, because zero would say the whole pool is free.",
                exchange_id,
            )
            return None
        dollar_pegged = currency_norm in DOLLAR_PEGGED_CURRENCIES
        asker = self._bots.get(bot_id)
        rate_read = getattr(asker, "_quote_rate_read_at", None) is not None
        rate_bot = asker if rate_read and not dollar_pegged else None
        total = 0.0
        unread: list[str] = []
        for other_id, other_bot in self._bots.items():
            if other_id == bot_id:
                continue
            try:
                other_cfg = other_bot.config
                same_exchange = other_cfg.exchange_id == exchange_id
                other_base = (getattr(other_cfg, "base_currency", "") or "").upper()
            except Exception as _cfg_exc:
                # Pool membership is unknown after a failed read, so
                # skipping this bot could hide a real claim.
                unread.append(
                    f"{other_id} (its settings could not be read: " f"{_cfg_exc})"
                )
                continue
            if not same_exchange or other_base != currency_norm:
                continue
            claim, why = self._one_sibling_claim(
                other_bot, other_cfg, dollar_pegged, rate_bot
            )
            if claim is None:
                unread.append(f"{other_id} ({why})")
                continue
            total += claim
        if unread:
            logger.warning(
                "Could not read what %d of the other bots on %s have "
                "claimed of the %s pool: %s. Leaving them out would "
                "have reported %.8f %s, which is lower than the truth "
                "and would let a bot spend money another bot has "
                "already claimed. Returning no total instead.",
                len(unread),
                exchange_id,
                currency_norm,
                "; ".join(unread),
                total,
                currency_norm,
            )
            return None
        return total

    def _bot_position_usd(self, bot: Any, stats: Any, totals: FleetTotals) -> float:
        """One bot's position value in dollars, from its holdings and price.

        ``stats.position_value`` stands where ``_current_holdings`` or
        ``stats.current_price`` is not above zero, and every figure is admitted
        through ``totals``.
        """
        cached = totals.money(getattr(stats, "position_value", 0.0), *POSITION_TOTALS)
        holdings = totals.money(
            getattr(bot, "_current_holdings", 0.0), *POSITION_TOTALS
        )
        price = totals.money(getattr(stats, "current_price", 0.0), *POSITION_TOTALS)
        rate = totals.money(getattr(bot, "_quote_to_usd", 1.0), *POSITION_TOTALS)
        if holdings is not None and price is not None and rate is not None:
            if holdings > 0 and price > 0:
                return holdings * price * (rate or 1.0)
        return cached if cached is not None else 0.0

    def _read_one_bot(self, bot: Any, totals: FleetTotals, carry: dict) -> None:
        """Add one bot's admitted figures into ``carry``, and its ``market_of`` with its ``PositionFigures`` fields to ``carry["positions"]``.

        A figure ``totals`` refuses adds nothing and marks every total it feeds,
        and an unreachable ``stats`` marks ``STATS_TOTALS``.
        """
        from ...exchange.history_helpers import market_of
        from ...exchange.history_read_contract import row_bot_label
        from ...exchange.history_store import BOT_KEY

        bot_id = str(getattr(bot, "bot_id", ""))
        cfg = getattr(bot, "config", None)
        market = market_of(bot)
        if market is not None:
            carry["markets"].setdefault(market, []).append(bot_id)
        part: dict = {
            "bot_id": bot_id,
            "venue": str(getattr(cfg, "exchange_id", "") or ""),
            "label": row_bot_label(
                self, {BOT_KEY: bot_id, "symbol": str(getattr(cfg, "symbol", ""))}
            ),
            "scrummed": (None, None),
            "folded": (None, None),
            "errors": None,
            "accrued": self._bot_accrued(bot, totals),
            "spans": self._cycle_spans(bot),
            "last_fill_s": self._fill_stamp(bot),
        }
        carry["positions"].append((market, part))
        try:
            stats = bot.stats
        except Exception as _stats_exc:  # noqa: BLE001 - one bot, not the fleet
            totals.unreadable.update(STATS_TOTALS)
            logger.warning(
                "Fleet totals: bot %s's own figures could not be read (%s). "
                "Every total it feeds is marked unreadable and the header "
                "strip draws a dash for each.",
                getattr(bot, "bot_id", "?"),
                _stats_exc,
            )
            stats = None
        if stats is not None:
            part.update(self._add_bot_stats(bot, stats, totals, carry))
        try:
            state = bot.state
        except Exception as _state_exc:  # noqa: BLE001 - one bot, not the fleet
            totals.unreadable.update(STATE_TOTALS)
            part["running"] = None
            logger.warning(
                "Fleet totals: bot %s's run state could not be read (%s). "
                "The running and errored counts are marked unreadable.",
                getattr(bot, "bot_id", "?"),
                _state_exc,
            )
            return
        part["running"] = state == BotState.RUNNING
        if part["running"]:
            part["zone"] = self._zone_reading(bot)
        if state == BotState.ERROR:
            carry["errored"] += 1

    @staticmethod
    def _cycle_spans(bot: Any) -> tuple:
        """``bot``'s ``cycle_spans``, or none for a bot that reads no market cycles."""
        reader = getattr(bot, "cycle_spans", None)
        return tuple(reader()) if callable(reader) else ()

    @staticmethod
    def _zone_reading(bot: Any) -> tuple:
        """One running bot's symbol and ``zone_count`` as one pair, or none where it holds no ``zone_count``."""
        counted = getattr(bot, "zone_count", None)
        if counted is None:
            return ()
        symbol = str(getattr(getattr(bot, "config", None), "symbol", ""))
        return ((symbol, counted),)

    @staticmethod
    def _bot_accrued(bot: Any, totals: FleetTotals) -> Optional[float]:
        """``accrued_growth_usd`` of ``bot``, its ``_target_balance`` standing in for a missing anchor.

        A target or anchor that cannot be read answers None and names ``ACCRUED_TOTAL`` in ``totals``.
        """
        try:
            target = getattr(bot, "_target_balance", 0.0)
            growth = accrued_growth_usd(
                target, getattr(bot, "_anchor_target_balance", target)
            )
        except Exception as _read_exc:
            totals.unreadable.add(ACCRUED_TOTAL)
            logger.warning(
                "Accumulated total: bot %s's target balance could not be "
                "read (%s). The total is marked unreadable and the "
                "ACCUMULATED card draws a dash.",
                getattr(bot, "bot_id", "?"),
                _read_exc,
            )
            return None
        if growth is None:
            totals.unreadable.add(ACCRUED_TOTAL)
        return growth

    @staticmethod
    def _fill_stamp(bot: Any) -> Optional[float]:
        """``bot``'s ``stats.last_trade_time`` where it is a number above zero, else None."""
        try:
            stamped = as_finite_float(getattr(bot.stats, "last_trade_time", None))
        except AttributeError:
            return None
        return stamped if stamped is not None and stamped > 0 else None

    def fill_times(self) -> dict:
        """Each bot id in ``_bots`` to its ``_fill_stamp``, where it holds one."""
        times = {}
        for bot_id, bot in list(self._bots.items()):
            stamped = self._fill_stamp(bot)
            if stamped is not None:
                times[str(bot_id)] = stamped
        return times

    def _fill_class(self, bot_id: str) -> str:
        """The asset class the bot ``bot_id`` names in ``_bots`` trades its symbol under, or "" where it holds none."""
        bot = self._bots.get(bot_id)
        return "" if bot is None else bot._asset_class(bot.config.symbol)

    def newest_fill(self, times: Optional[dict] = None) -> tuple:
        """The newest time of ``times``, ``fill_times`` where None, and that bot's ``_fill_class``, or ``(None, "")`` while no bot holds a fill."""
        held = self.fill_times() if times is None else times
        newest: Optional[float] = None
        holder = ""
        for bot_id, stamped in held.items():
            if newest is None or stamped > newest:
                newest, holder = stamped, str(bot_id)
        if newest is None:
            return (None, "")
        return (newest, self._fill_class(holder))

    def _add_bot_stats(
        self, bot: Any, stats: Any, totals: FleetTotals, carry: dict
    ) -> dict:
        """Add one bot's ``stats`` P/L, position, maturity and Ammo readings into ``carry``, each admitted first.

        Answers the bot's ``PositionFigures`` scrummed, folded and errors figures.
        """
        for field, name, keys in (
            ("realised_pnl", "pnl", ("total_realised_pnl",)),
            (
                "realized_pnl_exchange",
                "realized_exchange",
                ("total_realized_exchange",),
            ),
            ("fees_paid_exchange", "fees_exchange", ("total_fees_exchange",)),
        ):
            amount = totals.money(getattr(stats, field, 0.0), *keys)
            if amount is not None:
                carry[name] += amount
        figures = {
            "scrummed": tuple(
                totals.money(getattr(stats, field, 0.0), *SCRUMMED_TOTALS)
                for field in ("ytd_scrummed_usd", "total_scrummed_usd")
            ),
            "folded": tuple(
                totals.money(getattr(stats, field, 0.0), *FOLDED_TOTALS)
                for field in ("ytd_folded_usd", "total_folded_usd")
            ),
            "errors": totals.count(
                getattr(stats, "total_errors", 0), "total_errors_lifetime"
            ),
        }
        position_usd = self._bot_position_usd(bot, stats, totals)
        carry["position_value"] += position_usd
        self._add_ammo_reading(bot, position_usd, totals, carry)
        fresh_ts = totals.money(
            getattr(stats, "exchange_data_fresh_ts", 0.0), *FRESHNESS_TOTALS
        )
        # The cost basis is exchange-pulled, so a bot the venue has not
        # answered for contributes no maturity reading either way.
        if fresh_ts is None or fresh_ts <= 0:
            return figures
        carry["fresh_bots"] += 1
        if totals.flag(
            getattr(stats, "fill_history_complete", False),
            "realised_history_complete",
        ):
            carry["complete_history_bots"] += 1
        basis = totals.money(
            getattr(stats, "cost_basis_total_exchange", 0.0), *MATURE_TOTALS
        )
        if basis is not None and is_mature(basis, position_usd):
            carry["mature_usd"] += mature_profit_usd(basis, position_usd)
            carry["mature_positions"] += 1
        return figures

    def _add_ammo_reading(
        self, bot: Any, position_usd: float, totals: FleetTotals, carry: dict
    ) -> None:
        """Append one bot's Ammo reading to ``carry["ammo_readings"]``.

        ``fleet_ammo`` reads the grown ``_target_balance`` first and
        ``config.target_balance`` as the fallback, and a refused target appends
        no reading.
        """
        live_target = totals.money(getattr(bot, "_target_balance", 0.0), *AMMO_TOTALS)
        try:
            configured = totals.money(
                getattr(bot.config, "target_balance", 0.0), *AMMO_TOTALS
            )
        except Exception as _cfg_exc:  # noqa: BLE001 - one bot, not the fleet
            totals.unreadable.update(AMMO_TOTALS)
            logger.warning(
                "Fleet Ammo total: bot %s's target balance setting could not "
                "be read (%s). The AMMO column is marked unreadable.",
                getattr(bot, "bot_id", "?"),
                _cfg_exc,
            )
            return
        if live_target is None or configured is None:
            return
        carry["ammo_readings"].append((position_usd, live_target, configured))

    def spendable_usd(self) -> Optional[float]:
        """SPENDABLE as ``get_aggregate_stats`` publishes it: ``wallet_cash`` of ``exchange_cash`` over ``_data_pool``."""
        return wallet_cash(exchange_cash(self._data_pool, FleetTotals()))

    def current_spendable_usd(self) -> Optional[float]:
        """``spendable_usd`` while ``_data_pool`` reads ``answers_current`` for ``CASH_CURRENCIES``, else None."""
        pool = self._data_pool
        if pool is None or not pool.answers_current(CASH_CURRENCIES):
            return None
        return self.spendable_usd()

    def fit_fold_budget(self) -> int:
        """Remove the fleet's Fold Tranches ``oldest_over_spendable`` names against ``current_spendable_usd``, leaving out each bot whose ``holds_resting_buy`` reads True; answer how many went."""
        from ..tranche_budget import (
            QUOTE_RATE_ATTRIBUTE,
            held_folds,
            oldest_over_spendable,
        )

        spendable = self.current_spendable_usd()
        if spendable is None:
            return 0
        bots = [
            bot
            for bot in self._bots.values()
            if callable(getattr(bot, "retire_tranches_over_spendable", None))
        ]
        resting = {
            id(bot): bot
            for bot in bots
            if callable(getattr(bot, "holds_resting_buy", None))
            and bot.holds_resting_buy()
        }
        held = [
            one
            for bot in bots
            if id(bot) not in resting
            for one in held_folds(
                bot,
                getattr(bot, "_fold_tranches", None),
                getattr(bot, QUOTE_RATE_ATTRIBUTE, 1.0),
            )
        ]
        gone = oldest_over_spendable(held, spendable)
        if not gone:
            return 0
        budget = math.fsum(float(one.usd or 0.0) for one in held)
        left_out = sum(
            1 for bot in resting.values() if getattr(bot, "_fold_tranches", None)
        )
        owners: dict = {}
        for one in gone:
            owners.setdefault(id(one.owner), (one.owner, []))[1].append(one.record)
        for owner, records in owners.values():
            owner.retire_tranches_over_spendable(records, budget, spendable, left_out)
        return len(gone)

    @staticmethod
    def _venue_tree(carry: dict) -> VenueTree:
        """``carry``'s positions with each bot's ``HistoryStore.market_orders``, and each venue's ``OTHER_HOLDER`` orders, as one ``VenueTree``."""
        from ...exchange.history_store import OTHER_HOLDER, get_store, year_start_s

        store = get_store()
        starts = (year_start_s(), carry["day_start_s"])
        held: dict = {}
        counting: dict = {}
        for market, bots in carry["markets"].items():
            for line in store.market_orders(*market, min(starts), tuple(bots)):
                held.setdefault((market, line.holder), []).append(line)
            counting[market] = tuple(
                not store.read_whole_since_open(*market, start) for start in starts
            )
        positions = tuple(
            PositionFigures(
                **part,
                orders=tuple(held.get((market, part["bot_id"]), ())),
                counting=tuple(
                    (market,) if flag else ()
                    for flag in counting.get(market, (False,) * len(starts))
                ),
            )
            for market, part in carry["positions"]
        )
        venues: dict = {}
        for market in counting:
            venues.setdefault(market[0], []).append(market)
        others = []
        for venue, markets in venues.items():
            lines = sorted(
                (
                    line
                    for market in markets
                    for line in held.get((market, OTHER_HOLDER), ())
                ),
                key=lambda line: line.stamps[-1],
                reverse=True,
            )
            if lines:
                others.append(
                    PositionFigures(
                        bot_id=OTHER_HOLDER,
                        venue=venue,
                        orders=tuple(lines),
                        counting=tuple(
                            tuple(market for market in markets if counting[market][at])
                            for at in range(len(starts))
                        ),
                    )
                )
        year_totals = tuple(
            sum(one for one in figures if one is not None) > 0
            for figures in (
                [part.scrummed[0] for part in positions],
                [part.folded[0] for part in positions],
            )
        )
        return VenueTree(positions, tuple(others), starts, year_totals)

    def _pnl_figures(self) -> dict:
        """``fleet_figures`` of ``_pnl_readings`` over every exchange a bot in ``_bots`` names."""
        from ..pnl_periods import fleet_figures

        venues = {
            str(getattr(getattr(bot, "config", None), "exchange_id", "") or "")
            for bot in self._bots.values()
        }
        return fleet_figures(getattr(self, "_pnl_readings", {}), venues - {""})

    def get_aggregate_stats(self) -> dict:
        """Compute totals across all bots for the main dashboard.

        Every stored figure is admitted through ``FleetTotals``, the counters panel's figures are ``figure_sums`` of the ``VenueTree`` published under ``VENUE_TREE_KEY``, and each total a refused figure left out is named under ``UNREADABLE_TOTALS_KEY``.
        """
        totals = FleetTotals()
        carry: dict = {
            "pnl": 0.0,
            "markets": {},
            "positions": [],
            "day_start_s": local_day_start_s(time.time()),
            "errored": 0,
            # Exchange-pulled, not the synthetic stats.realised_pnl accumulator.
            "realized_exchange": 0.0,
            "fees_exchange": 0.0,
            "fresh_bots": 0,
            "complete_history_bots": 0,
            "position_value": 0.0,
            "mature_usd": 0.0,
            "mature_positions": 0,
            "ammo_readings": [],
        }

        for bot in self._bots.values():
            self._read_one_bot(bot, totals, carry)

        tree = self._venue_tree(carry)
        counters = figure_sums(
            tree.positions + tree.others, tree.starts, tree.year_totals
        )
        total_pnl = carry["pnl"]
        errored = carry["errored"]
        total_realized_exchange = carry["realized_exchange"]
        total_fees_exchange = carry["fees_exchange"]
        bots_with_fresh_exchange_data = carry["fresh_bots"]
        bots_with_complete_fill_history = carry["complete_history_bots"]
        crypto_position_value_usd = carry["position_value"]
        total_mature_exchange = carry["mature_usd"]
        mature_positions = carry["mature_positions"]
        from ...exchange.currency_rate_monitor import COIN_RATES_KEY, live_coin_rates
        from ..tranche_budget import (
            bot_tranche_budget,
            budget_figures,
            fleet_tranche_budget,
        )

        cash_by_exchange = exchange_cash(self._data_pool, totals)
        wallet_cash_usd = wallet_cash(cash_by_exchange)
        tranche_figures = budget_figures(
            fleet_tranche_budget(bot_tranche_budget(bot) for bot in self._bots.values())
        )

        ammo = fleet_ammo(carry["ammo_readings"])
        unreadable_totals = sorted(totals.unreadable)
        self._log_unreadable_totals(unreadable_totals)
        return {
            "total_bots": len(self._bots),
            # The header strip's counters panel and the Exchanges window read these.
            **counters,
            "last_trade_class": self._fill_class(counters[LAST_TRADE_BOT_KEY]),
            VENUE_TREE_KEY: tree,
            "errored": errored,  # CURRENT-state bots in ERROR
            "total_realized_exchange": round(total_realized_exchange, 4),
            # The header strip's six P/L figures, their mouse-overs and the fiat rates.
            **self._pnl_figures(),
            # The header strip's two coin totals divide by these rates.
            COIN_RATES_KEY: live_coin_rates(),
            "total_fees_exchange": round(total_fees_exchange, 4),
            # `SpendableProfitsWidget` renders this as mature; it is absent,
            # not zero, while bots_with_fresh_exchange_data is 0.
            "total_mature_exchange": round(total_mature_exchange, 4),
            "mature_positions": mature_positions,
            "bots_with_fresh_exchange_data": bots_with_fresh_exchange_data,
            # False while any answered bot's fill history was cut short, so the
            # realised sum is never drawn from part of a history.
            "realised_history_complete": (
                bots_with_fresh_exchange_data > 0
                and bots_with_complete_fill_history == bots_with_fresh_exchange_data
            ),
            # `SpendableProfitsWidget` renders these two as spendable and locked.
            "wallet_cash_usd": wallet_cash_usd,
            "crypto_position_value_usd": round(crypto_position_value_usd, 4),
            "total_account_value_usd": (
                None
                if wallet_cash_usd is None
                else round(wallet_cash_usd + crypto_position_value_usd, 4)
            ),
            CASH_BY_EXCHANGE_KEY: cash_by_exchange,
            # The header strip's tranche trio draws these three.
            **tranche_figures,
            "total_realised_pnl": round(total_pnl, 4),
            # The header strip's AMMO column draws BUYERS and SELLERS from these.
            **{key: ammo[key] for key in AMMO_TOTALS},
            # Every total above that an unreadable figure left out. The
            # header strip draws a dash for each one it names.
            UNREADABLE_TOTALS_KEY: unreadable_totals,
        }
