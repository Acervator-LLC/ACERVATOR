"""Holdings reconciliation for ScrummingBot: the venue is authoritative.

``ReconciliationEngineMixin`` pulls the balance, the trade count and the
position health from the exchange, then books any difference into
``_main_lots`` without placing an order.
"""

from __future__ import annotations

import logging
import math
from src.simulator.clone.bubble import clock_time as time
from dataclasses import dataclass
from typing import Any, Callable, Optional

from ...core.emit_contracts import FILL_BUY, SettledFill
from ...exchange.base import OrderSide, Trade, order_turn, read_turn
from ...exchange.history_store import SETTLE_LAG_S, unread_units
from ...exchange.idempotency import get_idempotency_layer
from ..bot_container import FILL_DUST_UNITS
from .sizing import (
    SAME_SIZE_REL,
    SELF_DESTRUCT_SALE,
    SIDE_BUY,
    SIDE_SELL,
    booked_at_audit,
    priced_usd,
)

logger = logging.getLogger("acervator.scrumming")

# The values the venue-sourced trade counters and the YTD dollar sums draw when
# the walk finished without counting every window.
TRADE_COUNT_NO_READING = 0
YTD_USD_NO_READING = 0.0


@dataclass
class YtdTally:
    """One whole ``sync_ytd_trade_count`` walk's tally, which ``_join_ytd_tally`` adds
    each later booked piece to.
    """

    seen_ids: set
    # Each counted order key to its first fill's unix seconds.
    order_keys: dict
    usd: list
    order_units: dict
    quote_to_usd: float


# Seconds a booked fill waits for the balance to count it, about five times the 57.9 s longest lag measured.
FILL_COUNT_WAIT_S = 300.0

# Percent of the booked units inside which a balance reading matches them.
AUDIT_TOLERANCE_PCT = 0.5


@dataclass(frozen=True)
class FillMoves:
    """Each fill booked and not yet counted, as ``(booked_s, units)`` oldest first, and the open orders' unfilled units."""

    fills: tuple = ()
    open_sold: float = 0.0
    open_bought: float = 0.0


@dataclass(frozen=True)
class VenueShare:
    """One balance ``reading`` of a coin at a venue, the ``siblings`` units the other bots there track, and the ``moving`` units their unanswered sends may have moved."""

    reading: float
    siblings: float
    moving: float

    @property
    def least(self) -> float:
        """The units of ``reading`` past ``siblings``, the fewest that are this bot's."""
        return max(0.0, self.reading - self.siblings)

    @property
    def most(self) -> float:
        """The units of ``reading`` past ``siblings`` with ``moving`` added back, the most that can be this bot's."""
        return max(0.0, self.reading - self.siblings + self.moving)


def kept_uncounted_fills(fills: Any, moment_s: float) -> list[dict]:
    """The ``fills`` with finite non-zero ``units`` booked under ``FILL_COUNT_WAIT_S`` before ``moment_s``."""
    kept: list[dict] = []
    for one in fills or ():
        if not isinstance(one, dict):
            continue
        units = one.get("units")
        booked = one.get("booked_s")
        if type(units) not in (int, float) or type(booked) not in (int, float):
            continue
        if not (math.isfinite(units) and math.isfinite(booked)) or units == 0:
            continue
        if moment_s - booked < FILL_COUNT_WAIT_S:
            kept.append({"units": float(units), "booked_s": float(booked)})
    return kept


def fills_left_out(
    reading: float, booked: float, moves: FillMoves, tolerance: float
) -> Optional[int]:
    """How many of the newest ``moves.fills`` the balance ``reading`` leaves out: the count landing nearest ``booked`` inside ``tolerance``, else None."""
    units = [one[1] for one in moves.fills]
    best: Optional[tuple[float, int]] = None
    for left_out in range(len(units), -1, -1):
        gap = abs(reading + math.fsum(units[len(units) - left_out :]) - booked)
        if gap <= tolerance and (best is None or gap < best[0]):
            best = (gap, left_out)
    return None if best is None else best[1]


def open_orders_explain(
    reading: float, booked: float, moves: FillMoves, tolerance: float
) -> bool:
    """True where ``reading`` lies from ``booked`` less ``moves.open_sold`` to ``booked`` plus ``moves.open_bought``, ``tolerance`` wide."""
    return (
        booked - moves.open_sold - tolerance
        <= reading
        <= booked + moves.open_bought + tolerance
    )


class ReconciliationEngineMixin:
    """Reconcile ``_current_holdings`` and ``_main_lots`` against the exchange.

    A disagreement no fill of the fleet's own explains is settled by adopting the
    exchange reading; ``_book_reconciliation_lot`` writes the difference as a lot
    flagged ``reconciled_to_exchange``.
    """

    # Supplied by ScrummingBot at runtime; annotations only, no attribute
    # is created.
    _audit_next_tick: Callable[..., None]
    market_read: Callable[..., Any]
    _book_manual_purchase: Callable[..., Any]
    _book_manual_sale: Callable[..., Any]
    _book_self_destruct: Callable[..., Any]
    _earlier_order_booking: Callable[..., dict]
    _bus: Any
    _current_holdings: float
    _fill_history: Any
    _get_balance: Callable[..., Any]
    _get_ticker: Callable[..., Any]
    _land_pending_wire_credits: Callable[..., float]
    _main_lots: list[dict]
    _open_order_units: Callable[..., float]
    _order_asked_units: Callable[..., float]
    _quote_to_usd: float
    _uncounted_fills: list[dict]
    _reconcile_resting_orders: Callable[..., Any]
    _record_venue_fee: Callable[..., None]
    _settle_venue_fee: Callable[..., Any]
    _refresh_quote_to_usd: Callable[..., Any]
    _return_shadows_to_lots: Callable[..., float]
    _shadow_held_units: Callable[..., float]
    _warn_order: Callable[..., None]
    _note_listing: Callable[..., None]
    _note_unread_listing: Callable[..., None]
    bot_id: Any
    config: Any
    exchange: Any
    stats: Any

    # Written by the YTD walk itself on its first complete reading; nothing is
    # held on disk, so a restart walks every window again.
    _ytd_settled_segments: list[dict]

    # Class-level default; every write lands on the instance. Holds the last
    # audited venue reading as claimable units, for readers off the tick path.
    _audited_venue_units: float = 0.0

    # Why the last fill-fired venue read refused, empty while the stored
    # reading is the one that read landed. The bot tables draw the mark.
    _venue_units_refusal: str = ""

    # Unix seconds the audit began holding a reading open orders explain, 0.0 while none is held.
    _venue_hold_since: float = 0.0

    # The venue's last gross reading of config.target_asset, None until one lands.
    _venue_gross_units: Optional[float] = None

    # The (reading, fills left out) pair the last VENUE BEHIND line named.
    _venue_behind_named: tuple = ()

    # The last whole YTD walk's tally, None until one lands or after a short walk.
    _ytd_tally: Optional[YtdTally] = None

    # Pieces booked since the walk last read the fill history, each a Trade.
    _fills_since_walk: tuple = ()

    # The (unix seconds, side, order key) of each fill ``cycle_fill_times`` reads: the walk's once one lands, else each piece since launch.
    _cycle_fills: tuple = ()

    # True while the last walk wrote the average entry from the fill history.
    _avg_from_history: bool = False

    # True while the last walk wrote the cost basis from the fill history.
    _basis_from_history: bool = False

    # True once refresh_exchange_position_health wrote stats.avg_entry_exchange in this run.
    _vwap_read: bool = False

    # The newest open-order read's orders on config.symbol, order id to "buy" or "sell".
    _open_order_sides: Optional[dict] = None

    # Unix seconds of the last position read whose fill page and YTD walk both answered.
    _fill_walk_ts: float = 0.0

    # Unix seconds of the last sync_ytd_trade_count that answered a reading.
    _ytd_walk_ts: float = 0.0

    # Unix seconds a venue round last named this bot in note_ytd_round.
    _ytd_round_ts: float = 0.0

    EXCHANGE_HEALTH_REFRESH_COOLDOWN_SEC = 300.0

    # Seconds after note_ytd_round in which the venue round alone walks the YTD windows.
    YTD_ROUND_HOLD_SEC = 2 * EXCHANGE_HEALTH_REFRESH_COOLDOWN_SEC

    def ytd_walk_due(self, now: float) -> bool:
        """True once ``FILL_WALK_REFRESH_SEC`` has passed since ``_ytd_walk_ts``."""
        return now - self._ytd_walk_ts >= self.FILL_WALK_REFRESH_SEC

    def note_ytd_round(self, now: float) -> None:
        """Hold ``now`` as ``_ytd_round_ts``, the moment a venue round last named this bot."""
        self._ytd_round_ts = now

    async def fetch_fill_history(self) -> Optional[list]:
        """Every fill for ``config.symbol`` from ``_fill_history``, refreshed and passed to ``_store_walk_page``; None when the exchange answers None."""
        if self._fill_history is None:
            from ...exchange.fill_history import FillHistory

            self._fill_history = FillHistory(self.config.symbol)
        asked_s = time.time()
        fills = await self._fill_history.refresh(self.exchange)
        if fills is not None:
            whole = bool(self._fill_history.complete)
            self._store_walk_page(fills, (0.0, asked_s) if whole else None)
        return fills

    def _store_walk_page(self, page: list, span: Optional[tuple]) -> None:
        """Store ``page`` under ``market_of`` this bot with ``span`` answered whole; a refusal is logged and stores nothing."""
        from ...exchange.history_helpers import market_of, store_reads

        market = market_of(self)
        if market is None:
            return
        try:
            store_reads(market[0], market[1], page, span)
        except (OSError, ValueError, TypeError) as exc:
            logger.warning(
                "Bot %s: %d fills read from the venue were not stored in the "
                "trade record: %s",
                self.bot_id,
                len(page),
                exc,
            )

    async def fetch_spot_positions(self) -> Optional[dict]:
        """The venue's open spot positions keyed by asset from ``exchange.get_spot_positions``, or None when the venue did not answer.

        An empty mapping is an answer: the venue holds no open spot position. None
        is the absence of an answer, so ``refresh_exchange_position_health`` can
        tell a flat position from a venue it could not read.
        """
        _get = getattr(self.exchange, "get_spot_positions", None)
        if _get is None:
            return None
        try:
            _positions = await _get()
        except Exception as _exc:
            logger.warning(
                "Bot %s %s: get_spot_positions raised, so the venue's "
                "basis has no reading this refresh: %s",
                self.bot_id,
                self.config.symbol,
                _exc,
            )
            return None
        if _positions is None:
            return None
        return dict(_positions)

    def _log_basis_check(self, venue_basis: float, health: Any) -> str:
        """Log ``venue_basis`` against ``health.open_lot_basis_usd`` and ``health.cost_basis_total_usd``; returns the closer method's name."""
        _fifo = float(health.open_lot_basis_usd)
        _avg = float(health.cost_basis_total_usd)
        _scale = max(abs(float(venue_basis)), 1e-9)
        _fifo_gap = abs(_fifo - float(venue_basis)) / _scale
        _avg_gap = abs(_avg - float(venue_basis)) / _scale
        _closer = "fifo" if _fifo_gap <= _avg_gap else "average"
        logger.info(
            "Bot %s basis check %s: venue=%.4f fifo_open_lots=%.4f (%.2f%% off) "
            "average=%.4f (%.2f%% off) closer=%s",
            self.bot_id,
            self.config.symbol,
            float(venue_basis),
            _fifo,
            _fifo_gap * 100.0,
            _avg,
            _avg_gap * 100.0,
            _closer,
        )
        return _closer

    def venue_vwap(self) -> Optional[float]:
        """``vwap_figure`` of ``stats.avg_entry_exchange`` once ``_vwap_read`` is True, else None."""
        from .sizing import vwap_figure

        if not self._vwap_read:
            return None
        return vwap_figure(getattr(self.stats, "avg_entry_exchange", None))

    async def refresh_exchange_position_health(self, force: bool = False) -> bool:
        """Refresh the exchange-pulled fields on ``stats``.

        The fill-derived fields are written only when ``FillHistory.complete``
        reads True, so a walk that stopped short leaves the last complete
        reading in place and ``stats.fill_history_complete`` False.

        Returns True when the refresh runs to its end. Returns False when
        ``EXCHANGE_HEALTH_REFRESH_COOLDOWN_SEC`` throttles the call without
        ``force``, when ``self.exchange`` cannot serve ``get_my_trades``, when
        ``fetch_fill_history`` answers None, and when the refresh raises.

        ``fetch_fill_history`` and ``sync_ytd_trade_count`` run once each
        ``FILL_WALK_REFRESH_SEC`` or on ``force``; between them the fill-derived
        fields stand as ``_join_walk_readings`` wrote them at each fill. Without
        ``force``, ``sync_ytd_trade_count`` is left to ``walk_ytd_together`` for
        ``YTD_ROUND_HOLD_SEC`` after ``note_ytd_round``.
        """
        from src.simulator.clone.bubble import clock_time as _t

        _now = _t.time()
        _cooldown = self.EXCHANGE_HEALTH_REFRESH_COOLDOWN_SEC
        if not force and (_now - self.stats.exchange_data_fresh_ts) < _cooldown:
            return False

        if self.exchange is None:
            return False
        if not hasattr(self.exchange, "get_my_trades"):
            return False

        try:
            from ...exchange.position_health import compute_position_health

            _walks = force or _now - self._fill_walk_ts >= self.FILL_WALK_REFRESH_SEC
            if _walks:
                from ...exchange.api_logger import asked_because

                with asked_because(
                    f"the realised P/L and fees of bot {self.bot_id} from its fills",
                    (
                        "its connector attached, and its saved figures predate this "
                        "connection"
                        if force
                        else f"{self.FILL_WALK_REFRESH_SEC:g}s passed since the last "
                        "fill walk"
                    ),
                ):
                    _trades = await self.fetch_fill_history()
                if _trades is None:
                    return False
                self._fills_since_walk = ()
            else:
                _held = getattr(self._fill_history, "trades", None) or []
                _trades = [*_held, *self._fills_since_walk]
            _complete = bool(getattr(self._fill_history, "complete", False))
            self.stats.fill_history_complete = _complete
            _asset_base = self.config.symbol.split("/")[0]
            _ph = compute_position_health(_trades, _asset_base)

            if _complete:
                self.stats.realized_pnl_exchange = self.stats.realised_pnl = float(
                    _ph.realized_pnl_usd
                )
                self.stats.fees_paid_exchange = float(_ph.fees_paid_total)
            else:
                logger.warning(
                    "Bot %s %s: %d fills, history incomplete; realised P/L and "
                    "fees keep their last complete reading of %.4f and %.4f",
                    self.bot_id,
                    self.config.symbol,
                    len(_trades),
                    float(self.stats.realized_pnl_exchange),
                    float(self.stats.fees_paid_exchange),
                )
            from ..container.config import as_finite_float

            _positions = await self.fetch_spot_positions()
            _venue = None if _positions is None else _positions.get(_asset_base)
            _venue_avg = as_finite_float(getattr(_venue, "avg_entry_price", None))
            _venue_basis = as_finite_float(getattr(_venue, "cost_basis_usd", None))
            if _venue_avg is not None:
                self.stats.avg_entry_exchange = _venue_avg
                self._vwap_read = True
            elif _complete:
                self.stats.avg_entry_exchange = float(_ph.avg_entry)
                self._vwap_read = True
            if _venue_basis is not None:
                self.stats.cost_basis_total_exchange = _venue_basis
                self._log_basis_check(_venue_basis, _ph)
            elif _complete:
                self.stats.cost_basis_total_exchange = float(_ph.cost_basis_total_usd)
            self._avg_from_history = _venue_avg is None and _complete
            self._basis_from_history = _venue_basis is None and _complete
            self._land_pending_wire_credits()
            if _walks:
                try:
                    if (
                        not force
                        and _now - self._ytd_round_ts < self.YTD_ROUND_HOLD_SEC
                    ):
                        self._fill_walk_ts = _now
                    elif await self.sync_ytd_trade_count() is not None:
                        self._fill_walk_ts = _now
                except Exception as _ytd_exc:
                    logger.debug(
                        "Bot %s YTD sync inside health-refresh raised: %s",
                        self.bot_id,
                        _ytd_exc,
                    )
            self.stats.exchange_data_fresh_ts = _now

            try:
                _cash_usd = 0.0
                _bal_usd = await self._get_balance("USD")
                if _bal_usd is not None:
                    _cash_usd += float(getattr(_bal_usd, "free", 0) or 0)
                try:
                    _bal_usdc = await self._get_balance("USDC")
                    if _bal_usdc is not None:
                        _cash_usd += float(getattr(_bal_usdc, "free", 0) or 0)
                except Exception as _sup:
                    logger.debug(
                        "suppressed in %s: %s: %s",
                        "refresh_exchange_position_health",
                        type(_sup).__name__,
                        _sup,
                    )
                self.stats.cash_balance_usd = _cash_usd
            except Exception as _cash_exc:
                logger.debug(
                    "Bot %s cash balance refresh failed (non-fatal): %s",
                    self.bot_id,
                    _cash_exc,
                )

            _reader = "the position health read"
            try:
                if hasattr(self.exchange, "get_open_orders"):
                    _open = await self.exchange.get_open_orders(self.config.symbol)
                    if _open is not None:
                        self._note_listing(self.config.symbol, _open, _reader)
            except Exception as _oo_exc:
                logger.debug(
                    "Bot %s open-orders refresh failed (non-fatal): %s",
                    self.bot_id,
                    _oo_exc,
                )
                self._note_unread_listing(self.config.symbol, _reader, _oo_exc)

            return True
        except Exception as _exc:
            logger.warning(
                "Bot %s exchange position-health refresh failed: %s", self.bot_id, _exc
            )
            return False

    YTD_TRADE_ANCHOR_UTC = 1_775_001_600.0
    YTD_TRADE_PAGE_LIMIT = 500
    YTD_TRADE_WINDOW_SEC = 30 * 24 * 3600.0

    YTD_BULK_READ_ATTEMPTS = 2

    YTD_SETTLE_LAG_SEC = SETTLE_LAG_S

    # Seconds between two fill walks of refresh_exchange_position_health.
    FILL_WALK_REFRESH_SEC = 3600.0

    async def _await_ytd_read_slot(self) -> float:
        """Seconds ``exchange.await_bulk_read_slot`` waited before this window's call.

        The walk is a bulk reader on the connector every bot of a venue shares,
        so each window's request waits here for a free call queue. An exchange
        without the method, and a wait that raises, both answer 0.0 and the
        request goes ahead, so a connector that does not serialise its calls is
        unaffected.
        """
        _slot = getattr(self.exchange, "await_bulk_read_slot", None)
        if _slot is None:
            return 0.0
        try:
            _waited = float(await _slot())
        except (AttributeError, TypeError, ValueError) as _slot_exc:
            logger.debug(
                "Bot %s YTD bulk-read slot wait skipped: %s: %s",
                self.bot_id,
                type(_slot_exc).__name__,
                _slot_exc,
            )
            return 0.0
        if _waited > 0:
            logger.debug(
                "Bot %s YTD walk waited %.3fs for a free venue call queue",
                self.bot_id,
                _waited,
            )
        return _waited

    @staticmethod
    def _is_bulk_queue_full(exc: BaseException) -> bool:
        """True when ``exc`` is a connector's refusal at its call-queue cap."""
        try:
            from ...exchange.ccxt_connector import CCXTQueueFullError
        except ImportError:
            return False
        return isinstance(exc, CCXTQueueFullError)

    async def _ytd_window_page(
        self, cursor: float, end_ms: int, served: Optional[dict] = None
    ) -> list:
        """One window's ``get_my_trades`` rows, each attempt behind ``_await_ytd_read_slot``.

        The rows, their order and their count are the connector's own answer to
        the same request the walk made before the wait was added.
        ``YTD_BULK_READ_ATTEMPTS`` bounds the attempts and
        ``_is_bulk_queue_full`` decides which refusal earns another; every other
        exception, and a refusal on the last attempt, propagate, so
        ``sync_ytd_trade_count`` reports no reading rather than count this
        window short. A window ``served`` holds under ``(cursor, end_ms)``
        answers those rows with no venue call.
        """
        _held = None if served is None else served.get((cursor, end_ms))
        if _held is not None:
            return list(_held)
        _attempt = 0
        while True:
            await self._await_ytd_read_slot()
            _attempt += 1
            try:
                return list(
                    await self.exchange.get_my_trades(
                        self.config.symbol,
                        since=cursor,
                        limit=self.YTD_TRADE_PAGE_LIMIT,
                        params={"paginate": True, "until": end_ms},
                    )
                    or []
                )
            except Exception as _page_exc:
                if _attempt < self.YTD_BULK_READ_ATTEMPTS and self._is_bulk_queue_full(
                    _page_exc
                ):
                    logger.debug(
                        "Bot %s YTD window ending %d refused at the call-queue "
                        "cap on attempt %d; waiting for room again",
                        self.bot_id,
                        end_ms,
                        _attempt,
                    )
                    continue
                raise

    @staticmethod
    def _venue_order_key(trade: Any, fill_key: Any) -> tuple:
        """The venue's order identifier for one fill, or the fill's own key when the venue gave none.

        ccxt sets the unified ``order`` key on every ``fetch_my_trades`` row and
        ``CCXTConnector.get_my_trades`` keeps the row in ``Trade.raw``, so the
        several fills of one order share one key here. A fill the venue did not
        group counts as an order of its own. The leading tag keeps an order
        identifier from ever colliding with a fill identifier.
        """
        _raw = getattr(trade, "raw", None)
        if isinstance(_raw, dict):
            _oid = _raw.get("order")
            if _oid:
                return ("order", str(_oid))
        return ("fill", fill_key)

    @staticmethod
    def _ytd_fill_row(trade: Any, fill_key: Any, order_key: tuple) -> tuple:
        """One fill as the walk accounts it: its keys and the venue's own amount, price, side and time.

        The venue's figures are carried unconverted, so a replayed row and a
        freshly read one reach ``_ytd_tally_fill`` in the same form and a row
        the venue sent uncoercible still counts as a fill.
        """
        return (
            fill_key,
            order_key,
            getattr(trade, "amount", 0),
            getattr(trade, "price", 0),
            getattr(trade, "side", None),
            getattr(trade, "timestamp", 0),
        )

    def _ytd_tally_fill(
        self,
        row: tuple,
        seen_ids: set,
        order_keys: dict,
        scrum_fold_usd: list,
        quote_to_usd: float,
        order_units: Optional[dict] = None,
        cycle_fills: Optional[list] = None,
    ) -> bool:
        """Count one ``_ytd_fill_row``, replayed or freshly read, into the walk's running figures; False when ``seen_ids`` holds its fill key.

        The fill joins ``seen_ids``, its order key joins ``order_keys`` at the earliest finite fill time read for it (else 0.0)
        and ``order_units`` by its amount, its time, side and order key join ``cycle_fills``, and
        ``amount * price * quote_to_usd`` adds to index 0 of ``scrum_fold_usd`` for a sale and index 1 for a buy.
        """
        _fill_key, _order_key, _amount, _price, _side, _time = row
        if _fill_key in seen_ids:
            return False
        seen_ids.add(_fill_key)
        try:
            _at = float(_time or 0.0)
        except (TypeError, ValueError):
            _at = 0.0
        if not math.isfinite(_at):
            _at = 0.0
        order_keys[_order_key] = min(order_keys.get(_order_key, _at), _at)
        _side_str = str(getattr(_side, "value", _side) or "").lower()
        if cycle_fills is not None:
            cycle_fills.append((_at, _side_str, _order_key))
        try:
            _usd = float(_amount or 0) * float(_price or 0) * quote_to_usd
            if order_units is not None:
                order_units[_order_key] = order_units.get(_order_key, 0.0) + float(
                    _amount or 0
                )
            if "sell" in _side_str:
                scrum_fold_usd[0] += _usd
            elif "buy" in _side_str:
                scrum_fold_usd[1] += _usd
        except (TypeError, ValueError) as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "_ytd_tally_fill",
                type(_sup).__name__,
                _sup,
            )
        return True

    def _ytd_resume_point(self, now: float) -> tuple[list, float]:
        """The settled windows this walk replays, and the span start it must read from.

        A window is settled when its own request counted it whole and its end
        is older than ``YTD_SETTLE_LAG_SEC``, so a fill the venue reports or
        amends inside that lag is read again rather than replayed, and every
        window before it, which no fill can still reach, is never asked again.
        The held windows live as long as the process, so a restart walks every
        window from the anchor. The lag is positive, so the replayed span never
        reaches ``now`` and every walk still makes at least one request; a venue
        refusing that request raises as before.
        """
        _segments = list(getattr(self, "_ytd_settled_segments", ()) or ())
        if not _segments:
            return [], self.YTD_TRADE_ANCHOR_UTC
        _settle_horizon = now - self.YTD_SETTLE_LAG_SEC
        _replayed: list = []
        for _segment in _segments:
            if float(_segment["end"]) > _settle_horizon:
                break
            _replayed.append(_segment)
        if not _replayed:
            return [], self.YTD_TRADE_ANCHOR_UTC
        return _replayed, float(_replayed[-1]["next_cursor"])

    def _ytd_settled_cache(
        self, replayed: list, read: list, settle_horizon: float
    ) -> list:
        """The windows the next walk may replay: ``replayed`` plus the settled leading run of ``read``.

        The run stops at the first window that read short. A whole window
        ending after ``settle_horizon`` ends the run with its fills timed before
        the horizon, held as a window ending there, so what is held stays one
        contiguous span starting at the anchor and the next walk reads only from
        the horizon on.
        """
        _cache = list(replayed)
        for _segment in read:
            if not _segment["whole"]:
                break
            if float(_segment["end"]) <= settle_horizon:
                _cache.append(
                    {
                        "cursor": _segment["cursor"],
                        "end": _segment["end"],
                        "next_cursor": _segment["next_cursor"],
                        "rows": _segment["rows"],
                    }
                )
                continue
            if float(_segment["cursor"]) < settle_horizon:
                _cache.append(
                    {
                        "cursor": _segment["cursor"],
                        "end": settle_horizon,
                        "next_cursor": settle_horizon,
                        "rows": tuple(
                            row
                            for row in _segment["rows"]
                            if _fill_time_before(row, settle_horizon)
                        ),
                    }
                )
            break
        return _cache

    def _ytd_next_cursor(
        self, page: list, cursor: float, end: float
    ) -> tuple[float, bool]:
        """Where the next request starts, and whether this window was counted whole.

        A page holding ``YTD_TRADE_PAGE_LIMIT`` rows means the venue had more
        inside the window than it would serve, so the walk resumes at the newest
        fill instead of stepping past the remainder. A full page carrying no
        timestamp later than ``cursor`` cannot be resumed; that window's
        remainder goes uncounted, the walk logs a warning naming it, and the
        second element comes back False.
        """
        if len(page) < self.YTD_TRADE_PAGE_LIMIT:
            return end, True
        _newest = cursor
        for _tr in page:
            try:
                _ts = float(getattr(_tr, "timestamp", 0.0) or 0.0)
            except (TypeError, ValueError) as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "_ytd_next_cursor",
                    type(_sup).__name__,
                    _sup,
                )
                continue
            if _ts > _newest:
                _newest = _ts
        if cursor < _newest < end:
            return _newest, True
        logger.warning(
            "Bot %s YTD walk truncated inside window [%.0f..%.0f]: the venue "
            "served %d rows at its page limit and none carries a timestamp "
            "later than the window start, so the rest of that window is "
            "not counted",
            self.bot_id,
            cursor,
            end,
            len(page),
        )
        return end, False

    async def sync_ytd_trade_count(
        self, now: Optional[float] = None, served: Optional[dict] = None
    ) -> Optional[int]:
        """Walk ``get_my_trades`` from the YTD anchor to ``now``, else the present, in 30-day windows.

        The accounted span always starts at the anchor, but only the windows
        ``_ytd_resume_point`` leaves unsettled are requested; the settled ones
        are replayed from the fills the last walk read, so the request count
        follows the unsettled tail and not the distance from the anchor. One
        trade is one order the venue filled, so the walk counts distinct venue
        order identifiers and returns that figure; the distinct fill count goes
        to ``stats.exchange_fill_count`` beside it. Every request goes through
        ``_ytd_window_page``, which waits for a free venue call queue first, so
        the walk does not hold the connector's worker against the balance,
        ticker, open-order and candle reads the running platform polls.

        Each fill, replayed or freshly read, is counted by ``_ytd_tally_fill``
        in window order, so the five figures are the same whichever windows
        this walk requested. ``served`` holds the rows ``walk_ytd_together``
        read for this bot's market, which ``_ytd_window_page`` answers first.
        With ``now`` given, ``stats.exchange_data_fresh_ts`` is left to
        ``refresh_exchange_position_health``, whose cooldown it times.

        A walk that counted every window writes the venue's own numbers over
        ``stats.exchange_trade_count``, ``stats.total_trades``,
        ``stats.ytd_scrummed_usd`` and ``stats.ytd_folded_usd``, upwards or
        downwards. A walk that skipped a window's remainder has no complete
        reading, so all five figures drop to their no-reading markers rather
        than leave the stored numbers standing as current.

        ``None`` comes back when ``self.exchange`` cannot serve
        ``get_my_trades``, when the walk raises, or when the walk read short.
        """
        if self.exchange is None:
            return None
        if not hasattr(self.exchange, "get_my_trades"):
            return None
        _persisted = int(getattr(self.stats, "total_trades", 0) or 0)
        from src.simulator.clone.bubble import clock_time as _t

        _now = _t.time() if now is None else float(now)
        _window_s = self.YTD_TRADE_WINDOW_SEC
        _settle_horizon = _now - self.YTD_SETTLE_LAG_SEC
        _replayed, _cursor = self._ytd_resume_point(_now)
        _read_from = _cursor
        _seen_ids: set = set()
        _order_keys: dict = {}
        _every_window_whole = True
        _requests = 0
        _scrum_fold_usd = [0.0, 0.0]
        _order_units: dict = {}
        _cycle_fills: list = []
        _qrate = float(getattr(self, "_quote_to_usd", 1.0) or 1.0)
        for _segment in _replayed:
            for _row in _segment["rows"]:
                self._ytd_tally_fill(
                    _row,
                    _seen_ids,
                    _order_keys,
                    _scrum_fold_usd,
                    _qrate,
                    _order_units,
                    _cycle_fills,
                )
        _read: list = []
        from ...exchange.api_logger import asked_because

        _feeds = f"the YTD trade count and dollars of {self.config.symbol}"
        try:
            while _cursor < _now:
                _end = min(_cursor + _window_s, _now)
                _end_ms = int(_end * 1000)
                with asked_because(_feeds, ytd_walk_cause(_read_from)):
                    _page = await self._ytd_window_page(_cursor, _end_ms, served)
                _rows: list = []
                _new = 0
                for _index, _tr in enumerate(_page):
                    _tid = getattr(_tr, "id", None) or ("unkeyed", _cursor, _index)
                    _row = self._ytd_fill_row(
                        _tr, _tid, self._venue_order_key(_tr, _tid)
                    )
                    _rows.append(_row)
                    if self._ytd_tally_fill(
                        _row,
                        _seen_ids,
                        _order_keys,
                        _scrum_fold_usd,
                        _qrate,
                        _order_units,
                        _cycle_fills,
                    ):
                        _new += 1
                logger.debug(
                    "Bot %s YTD request %d: [%.0f..%.0f] returned=%d "
                    "new=%d cumulative_unique=%d",
                    self.bot_id,
                    _requests + 1,
                    _cursor,
                    _end,
                    len(_page),
                    _new,
                    len(_seen_ids),
                )
                _requests += 1
                _next_cursor, _window_whole = self._ytd_next_cursor(
                    _page, _cursor, _end
                )
                self._store_walk_page(
                    _page, (_cursor, _next_cursor) if _window_whole else None
                )
                _every_window_whole = _every_window_whole and _window_whole
                _read.append(
                    {
                        "cursor": _cursor,
                        "end": _end,
                        "next_cursor": _next_cursor,
                        "rows": tuple(_rows),
                        "whole": _window_whole,
                    }
                )
                _cursor = _next_cursor
            _fill_count = len(_seen_ids)
            _order_count = len(_order_keys)
            _ytd_scrum_usd, _ytd_fold_usd = _scrum_fold_usd
            logger.info(
                "Bot %s YTD sync via chunked-window walk: "
                "symbol=%s returned %d unique fills in %d venue orders "
                "over %d requests spanning [%.0f..%.0f] "
                "(replayed_windows=%d read_from=%.0f scrummed=$%.2f "
                "folded=$%.2f every_window_whole=%s)",
                self.bot_id,
                self.config.symbol,
                _fill_count,
                _order_count,
                _requests,
                self.YTD_TRADE_ANCHOR_UTC,
                _cursor,
                len(_replayed),
                _read_from,
                _ytd_scrum_usd,
                _ytd_fold_usd,
                _every_window_whole,
            )
        except Exception as _exc:
            logger.warning(
                "Bot %s sync_ytd_trade_count fetch failed: %s "
                "(persisted counter %d retained)",
                self.bot_id,
                _exc,
                _persisted,
            )
            return None
        _prev_exc = int(getattr(self.stats, "exchange_trade_count", 0) or 0)
        if not _every_window_whole:
            logger.warning(
                "Bot %s YTD walk skipped a window's remainder, so it holds no "
                "complete reading; the trade count and the YTD dollars drop "
                "their last reading of %d and $%.2f/$%.2f rather than stand "
                "as current",
                self.bot_id,
                _prev_exc,
                float(getattr(self.stats, "ytd_scrummed_usd", 0.0) or 0.0),
                float(getattr(self.stats, "ytd_folded_usd", 0.0) or 0.0),
            )
            self.stats.exchange_trade_count = TRADE_COUNT_NO_READING
            self.stats.exchange_fill_count = TRADE_COUNT_NO_READING
            self.stats.total_trades = TRADE_COUNT_NO_READING
            self.stats.ytd_scrummed_usd = YTD_USD_NO_READING
            self.stats.ytd_folded_usd = YTD_USD_NO_READING
            self._ytd_tally = None
            self._hold_cycle_fills(())
            return None
        self.stats.exchange_trade_count = _order_count
        self.stats.exchange_fill_count = _fill_count
        self.stats.total_trades = _order_count
        self.stats.ytd_scrummed_usd = _ytd_scrum_usd
        self.stats.ytd_folded_usd = _ytd_fold_usd
        self._ytd_tally = YtdTally(
            seen_ids=_seen_ids,
            order_keys=_order_keys,
            usd=_scrum_fold_usd,
            order_units=_order_units,
            quote_to_usd=_qrate,
        )
        self._hold_cycle_fills(_cycle_fills)
        self._ytd_settled_segments = self._ytd_settled_cache(
            _replayed, _read, _settle_horizon
        )
        self._ytd_walk_ts = _now
        from src.simulator.clone.bubble import clock_time as _t

        if now is None:
            self.stats.exchange_data_fresh_ts = _t.time()
        logger.info(
            "Bot %s YTD trade-count sync: venue_orders=%d venue_fills=%d "
            "platform_tally=%d prev_venue_orders=%d",
            self.bot_id,
            _order_count,
            _fill_count,
            _persisted,
            _prev_exc,
        )
        return _order_count

    async def bootstrap_exchange_state(self) -> None:
        """``_pull_exchange_state`` with each read naming the connector's attach."""
        from ...exchange.api_logger import asked_because

        with asked_because(
            f"the start-up holdings, price and open orders of bot {self.bot_id}",
            "its connector attached, and its saved state predates this connection",
        ):
            await self._pull_exchange_state()

    async def _pull_exchange_state(self) -> None:
        """One-shot live pull of exchange state after the connector attaches, which sets
        ``_current_holdings`` to ``VenueShare.most`` up to the lot total, sets
        ``stats.current_price`` and ``stats.position_value``, and calls
        ``_bootstrap_adopt_from_exchange``.

        ``HeldOrderUnread`` leaves ``_current_holdings`` and the lots as they were,
        ``_adoption_hold`` sets ``_current_holdings`` to the lot total, holdings below
        the lot total call ``_audit_next_tick``, and every exception is logged without
        raising.
        """
        from ..bot_container import HeldOrderUnread

        _unread = ""
        if (
            self.exchange is None
            or not hasattr(self.exchange, "get_balance")
            or type(self.exchange).__name__ == "_PlaceholderExchangeForRestore"
        ):
            logger.debug(
                "Bot %s bootstrap_exchange_state: exchange not ready "
                "(placeholder or missing); will retry once real "
                "connector attaches.",
                self.bot_id,
            )
            return
        try:
            await self._reconcile_resting_orders()
        except HeldOrderUnread as _held_unread:
            _unread = str(_held_unread)
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"BOOTSTRAP HOLDINGS KEPT: {_unread}, so a fill it holds may not be "
                    f"booked yet. Holdings and lots stay as saved, and the next "
                    f"holdings audit compares them with the venue."
                ),
            )
        except Exception as _rest_exc:
            logger.warning(
                "Bot %s held-order reconcile before the bootstrap raised: %s",
                self.bot_id,
                _rest_exc,
            )
        try:
            symbol = self.config.symbol
            target_asset = self.config.target_asset
            _bal = await self._get_balance(target_asset)
            _units = float(getattr(_bal, "total", 0) or _bal.free or 0)
            _ticker = await self._get_ticker(symbol)
            _price = float(getattr(_ticker, "last", 0) or 0)
            try:
                await self._refresh_quote_to_usd()
            except Exception as _sup:
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "bootstrap_exchange_state",
                    type(_sup).__name__,
                    _sup,
                )

            _tracked_units_bootstrap = sum(
                float(lot.get("units", 0) or 0) for lot in self._main_lots
            )
            self._record_audited_venue_units(_units)
            _hold = (
                self._adoption_hold(max(0.0, _units), _tracked_units_bootstrap)
                if _units >= 0 and not _unread and _tracked_units_bootstrap > 0
                else ""
            )
            if _hold:
                self._current_holdings = _tracked_units_bootstrap
                self._emit_adoption_held(
                    "bootstrap", _hold, _tracked_units_bootstrap, max(0.0, _units)
                )
                self._audit_next_tick()
            elif _units >= 0 and not _unread:
                _share = self._venue_share(max(0.0, _units))
                _venue = max(0.0, _units) if _share is None else _share.most
                self._current_holdings = (
                    min(_venue, _tracked_units_bootstrap)
                    if _tracked_units_bootstrap > 0
                    else 0.0
                )
                if self._current_holdings < _tracked_units_bootstrap:
                    self._audit_next_tick()
                self._bootstrap_adopt_from_exchange(
                    max(0.0, _units),
                    _tracked_units_bootstrap,
                    _price,
                    target_asset,
                    self.market_read(_ticker).wait(),
                )
            if _price > 0 and self._current_holdings > 0:
                self.stats.position_value = priced_usd(
                    self._current_holdings, _price, float(self._quote_to_usd or 1.0)
                )
            else:
                self.stats.position_value = 0.0
            logger.info(
                "Bot %s bootstrap_exchange_state: %s units=%.8f @ $%.8f "
                "quote_to_usd=%.4f (position_usd=$%.4f)",
                self.bot_id,
                target_asset,
                _units,
                _price,
                self._quote_to_usd,
                _units * _price * float(self._quote_to_usd or 1.0),
            )

            from ...exchange.api_logger import asked_because

            try:
                with asked_because(
                    f"the P/L, cost basis, cash and open-order counts of bot {self.bot_id}",
                    "its connector attached, and its saved figures predate this "
                    "connection",
                ):
                    _refreshed = await self.refresh_exchange_position_health(force=True)
                if _refreshed:
                    logger.info(
                        "Bot %s bootstrap_exchange_state: position health "
                        "refreshed (realized=$%.4f, avg_entry=$%.8f, "
                        "trades=%d)",
                        self.bot_id,
                        self.stats.realized_pnl_exchange,
                        self.stats.avg_entry_exchange,
                        self.stats.exchange_trade_count,
                    )
            except Exception as _ph_exc:
                logger.warning(
                    "Bot %s bootstrap position-health refresh failed: %s "
                    "(will retry on first action tick)",
                    self.bot_id,
                    _ph_exc,
                )
            try:
                await self.sync_ytd_trade_count()
            except Exception as _ytd_exc:
                logger.warning(
                    "Bot %s bootstrap YTD trade-count sync failed: %s "
                    "(persisted counter retained)",
                    self.bot_id,
                    _ytd_exc,
                )
        except Exception as exc:
            logger.warning(
                "Bot %s bootstrap_exchange_state raised %s: %s "
                "(GUI will show pending until first tick)",
                self.bot_id,
                type(exc).__name__,
                exc,
            )

    @staticmethod
    def _reconcilable_units(value: Any, label: str) -> tuple[float | None, str | None]:
        """One units reading as a finite, non-negative float, or a reason.

        Returns ``(number, None)`` when usable and ``(None, reason)`` when
        refused; ``-0.0`` normalises to ``0.0``, and ``OverflowError`` from
        ``float`` is caught by name alongside ``TypeError`` and ``ValueError``.
        """
        if type(value) is not int and type(value) is not float:
            return None, (
                f"{label} must be exactly an int or a float, "
                f"not a {type(value).__name__}; got {value!r}"
            )
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError):
            return None, f"{label} is not a number; got {value!r}"
        if not math.isfinite(number):
            return None, f"{label} must be finite; got {number!r}"
        if number < 0.0:
            return None, f"{label} must be >= 0; got {number!r}"
        return number + 0.0, None

    def _reconcilable_lot_book(self) -> tuple[list[float] | None, str | None]:
        """Every lot's units, coerced, in book order — or a reason.

        One lot that ``_reconcilable_units`` refuses returns ``(None, reason)``
        for the whole book; a lot with no ``units`` key counts as zero, and
        ``_reconcile_holdings`` totals the returned list with ``sum``.
        """
        per_lot: list[float] = []
        for _index, _lot in enumerate(self._main_lots):
            if not isinstance(_lot, dict):
                return None, (
                    f"_main_lots[{_index}] must be a lot dict; "
                    f"got a {type(_lot).__name__}"
                )
            _raw = _lot.get("units", 0.0)
            _units, _why = self._reconcilable_units(
                _raw if _raw else 0.0, f"_main_lots[{_index}]['units']"
            )
            if _units is None:
                return None, _why
            per_lot.append(_units)
        return per_lot, None

    def _claimable_exchange_units(self, exchange_units: float) -> tuple[float, float]:
        """``(claimable, sibling_tracked)``: ``exchange_units`` less ``sum_sibling_tracked_units`` at ``config.exchange_id``, and that total.

        A total that raises or is not finite becomes ``inf``, which drives ``claimable`` negative and claims nothing.
        """
        _sib_units = 0.0
        _mgr = getattr(self, "_bot_manager", None)
        if _mgr is not None:
            try:
                _sib_units = float(
                    _mgr.sum_sibling_tracked_units(
                        self.bot_id, self.config.target_asset, self.config.exchange_id
                    )
                )
                if not math.isfinite(_sib_units):
                    raise ValueError(f"the total reads {_sib_units}")
                _sib_units = max(0.0, _sib_units)
            except Exception as _sib_exc:
                logger.warning(
                    "Bot %s claimable units: sibling total unreadable "
                    "(%s) — claiming nothing this pass.",
                    self.bot_id,
                    _sib_exc,
                )
                _sib_units = float("inf")
        return (exchange_units - _sib_units, _sib_units)

    def _venue_share(self, exchange_units: float) -> Optional[VenueShare]:
        """The ``VenueShare`` of ``exchange_units`` at ``config.exchange_id``, or None where ``_claimable_exchange_units`` or ``sibling_unanswered_units`` cannot read the other bots."""
        _claimable, siblings = self._claimable_exchange_units(exchange_units)
        if not math.isfinite(siblings):
            return None
        moving = 0.0
        manager = getattr(self, "_bot_manager", None)
        if manager is not None:
            try:
                moving = float(
                    manager.sibling_unanswered_units(
                        self.bot_id, self.config.target_asset, self.config.exchange_id
                    )
                )
            except Exception as exc:
                logger.warning(
                    "Bot %s venue share: the other bots' unanswered sends could not "
                    "be read (%s)",
                    self.bot_id,
                    exc,
                )
                return None
        if not math.isfinite(moving):
            return None
        return VenueShare(exchange_units, siblings, max(0.0, moving))

    def _store_audited_venue_units(self, claimable_units: float) -> float:
        """Assign ``_audited_venue_units`` from one claimable figure and return it.

        ``_record_audited_venue_units`` reaches it with a venue reading and
        ``_record_venue_units_after_fill`` with the units a fill settled.
        """
        self._audited_venue_units = max(0.0, claimable_units)
        return self._audited_venue_units

    def _record_venue_units_after_fill(self, units_delta: float) -> float:
        """Store ``_audited_venue_units`` after a settled fill or Shadow Tranche move of
        ``units_delta``: ``_refresh_venue_units`` while ``_venue_gross_units`` holds a
        reading, else ``units_delta`` added, and return it.

        With no reading held, a delta that is not finite, or a positive delta while
        ``_audited_venue_units`` holds no reading, leaves it as it was, and no venue is
        read.
        """
        if self._venue_gross_units is not None:
            return self._refresh_venue_units()
        try:
            _delta = float(units_delta)
        except (TypeError, ValueError):
            return self._audited_venue_units
        if not math.isfinite(_delta):
            return self._audited_venue_units
        if _delta > 0.0 and self._audited_venue_units <= 0.0:
            return self._audited_venue_units
        return self._store_audited_venue_units(self._audited_venue_units + _delta)

    def _record_audited_venue_units(self, exchange_units: float) -> float:
        """Store one venue reading as claimable units in ``_audited_venue_units``.

        Called by every path that already holds a balance reading, so a reader
        off the tick path — ``ScrummingBot._check_detonation_trigger`` — has a
        venue figure to compare without fetching one. A reading that is not
        finite leaves the stored figure untouched. ``_claimable_exchange_units``
        reads the fleet in memory and asks no venue for anything.
        """
        try:
            _reading = float(exchange_units)
        except (TypeError, ValueError):
            return self._audited_venue_units
        if not math.isfinite(_reading) or _reading < 0.0:
            return self._audited_venue_units
        _claimable = self._claimable_exchange_units(_reading)[0]
        return self._store_audited_venue_units(min(_reading, _claimable))

    def _note_uncounted_fill(self, units: float) -> None:
        """Add ``units`` one fill moved at the venue, signed, to ``_uncounted_fills`` at this moment, then ``_refresh_venue_units``."""
        if not math.isfinite(units) or units == 0.0:
            return
        now = time.time()
        self._uncounted_fills = [
            *kept_uncounted_fills(self._uncounted_fills, now),
            {"units": float(units), "booked_s": now},
        ]
        self._refresh_venue_units()

    def _fill_moves(self) -> FillMoves:
        """``FillMoves`` of this bot and of every other bot on ``config.target_asset`` at ``config.exchange_id``."""
        now = time.time()
        self._uncounted_fills = kept_uncounted_fills(self._uncounted_fills, now)
        fills = [(one["booked_s"], one["units"]) for one in self._uncounted_fills]
        sold = self._open_order_units(SIDE_SELL)
        bought = self._open_order_units(SIDE_BUY)
        manager = getattr(self, "_bot_manager", None)
        if manager is not None:
            other_fills, other_sold, other_bought = manager.sibling_fill_moves(
                self.bot_id, self.config.target_asset, self.config.exchange_id, now
            )
            fills += other_fills
            sold += other_sold
            bought += other_bought
        return FillMoves(tuple(sorted(fills)), sold, bought)

    def _booked_units(self) -> float:
        """The larger of ``_current_holdings`` and ``_lot_book_total``, the units ``_audit_holdings`` compares."""
        return max(self._lot_book_total() or 0.0, float(self._current_holdings or 0.0))

    def _units_caught_up(self, units: float) -> float:
        """``units`` of ``config.target_asset`` plus each fill ``fills_left_out`` finds the reading leaves out, dropping each fill it counts."""
        moves = self._fill_moves()
        if not moves.fills or not math.isfinite(units):
            return units
        own = self._booked_units()
        _claimable, siblings = self._claimable_exchange_units(units)
        left_out = fills_left_out(
            units, own + siblings, moves, own * AUDIT_TOLERANCE_PCT / 100.0
        )
        if left_out is None:
            return units
        counted = moves.fills[: len(moves.fills) - left_out]
        if counted:
            self._uncounted_fills = [
                one for one in self._uncounted_fills if one["booked_s"] > counted[-1][0]
            ]
        shift = math.fsum(one[1] for one in moves.fills[len(moves.fills) - left_out :])
        if shift:
            self._name_venue_behind(units, left_out, shift)
        return units + shift

    def _name_venue_behind(self, units: float, left_out: int, shift: float) -> None:
        """Write one VENUE BEHIND line for a reading of ``units`` that leaves ``left_out`` fills out, once per pair."""
        named = (round(units, 8), left_out)
        if named == self._venue_behind_named:
            return
        self._venue_behind_named = named
        asset = self.config.target_asset
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"VENUE BEHIND: the venue's balance reads {units:.8f} {asset} and "
                f"does not count {left_out} fill(s) booked in the last "
                f"{FILL_COUNT_WAIT_S:.0f}s yet, {shift:+.8f} {asset}. Every check "
                f"reads {units + shift:.8f} {asset}, the units as booked."
            ),
        )

    def _held_units(self, gross: float) -> float:
        """``gross`` venue units of ``config.target_asset`` less ``_shadow_held_units`` and moved by ``_units_caught_up``, holding ``gross`` as ``_venue_gross_units``."""
        self._venue_gross_units = gross
        return self._units_caught_up(max(0.0, gross - self._shadow_held_units()))

    def _held_balance(self, currency: str, balance: Any) -> Any:
        """``balance`` as ``_held_units`` reads it for ``config.target_asset``; ``balance`` itself for another or an absent currency."""
        from dataclasses import replace

        from ..container.config import as_finite_float

        if currency != self.config.target_asset or getattr(balance, "absent", False):
            return balance
        total = as_finite_float(getattr(balance, "total", None)) or 0.0
        free = as_finite_float(getattr(balance, "free", None)) or 0.0
        units = total or free
        shift = self._held_units(units) - units
        if not shift:
            return balance
        return replace(
            balance,
            free=max(0.0, free + shift),
            total=max(0.0, total + shift) if total else total,
        )

    def _refresh_venue_units(self) -> float:
        """Store ``_audited_venue_units`` from ``_venue_gross_units`` as ``_held_units`` reads it now; unchanged while no reading is held."""
        if self._venue_gross_units is None:
            return self._audited_venue_units
        return self._record_audited_venue_units(
            self._held_units(self._venue_gross_units)
        )

    def _adoption_hold(self, reading: float, internal: float) -> str:
        """Why the audit keeps ``internal`` against the venue's ``reading`` instead of adopting it, or an empty string."""
        tolerance = internal * AUDIT_TOLERANCE_PCT / 100.0
        _claimable, siblings = self._claimable_exchange_units(reading)
        if abs(reading - siblings - internal) <= tolerance:
            self._venue_hold_since = 0.0
            return ""
        now = time.time()
        moves = self._fill_moves()
        if moves.fills:
            return (
                f"a fill of {moves.fills[-1][1]:+.8f} on this coin at this venue was "
                f"booked {now - moves.fills[-1][0]:.0f}s ago, and the reading does "
                f"not match the units as booked with or without it"
            )
        if not open_orders_explain(reading, internal + siblings, moves, tolerance):
            self._venue_hold_since = 0.0
            return ""
        if not self._venue_hold_since:
            self._venue_hold_since = now
        if now - self._venue_hold_since >= FILL_COUNT_WAIT_S:
            return ""
        return (
            f"an open order may have filled before its order read reports it: "
            f"{moves.open_sold:.8f} units in open sales and {moves.open_bought:.8f} in "
            f"open buys on this coin at this venue"
        )

    def _emit_adoption_held(
        self, reason: str, hold: str, internal: float, reading: float
    ) -> None:
        """Write one ADOPTION HELD line naming ``hold`` to ``bot.log``."""
        asset = self.config.target_asset
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"ADOPTION HELD ({reason}): {hold}. Holdings stay {internal:.8f} "
                f"{asset} as booked against the venue's {reading:.8f}, and the next "
                f"audit compares again."
            ),
        )

    async def _venue_claimable_units(self) -> tuple[float | None, str | None]:
        """This bot's sellable units of ``config.target_asset`` at the venue, or a reason.

        Reads the balance through ``_get_balance`` and prefers ``total`` over
        ``free``, the route ``_reconcile_holdings`` takes, then subtracts the
        sibling bots through
        ``_claimable_exchange_units``. Returns ``(None, reason)`` when the fetch
        raises, when ``Balance.absent`` marks the currency missing from the
        response, when ``_reconcilable_units`` refuses the reading, or when
        nothing on the asset is this bot's to sell. ``_execute_detonation``
        sizes its sale from the returned figure.
        """
        _asset = self.config.target_asset
        try:
            _balance = await self._get_balance(_asset)
            _absent = bool(getattr(_balance, "absent", False))
            _raw = getattr(_balance, "total", 0) or _balance.free or 0.0
        except Exception as _exc:  # noqa: BLE001
            return None, (
                f"the {_asset} balance could not be read from the exchange "
                f"({type(_exc).__name__}: {_exc})"
            )
        if _absent:
            return None, (
                f"the exchange OMITTED {_asset} from its balance response, so "
                f"the venue holding is UNKNOWN, not zero"
            )
        _units, _why = self._reconcilable_units(
            _raw, f"exchange balance ({_asset} total)"
        )
        if _units is None:
            return None, _why
        _claimable, _sib = self._claimable_exchange_units(_units)
        self._record_audited_venue_units(_units)
        if _claimable <= 0.0:
            return None, (
                f"the exchange holds {_units:.8f} {_asset} and none of it is "
                f"this bot's to sell (siblings {_sib:.8f})"
            )
        return min(_units, _claimable), None

    def _bootstrap_adopt_from_exchange(
        self,
        exchange_units: float,
        book_units: float,
        price: float,
        asset: str,
        wait: str = "",
    ) -> float | None:
        """Raise a restored book to the wallet at startup, once.

        Calls ``_claimable_exchange_units`` and ``_book_reconciliation_lot``,
        the pair ``_reconcile_holdings`` also uses, and returns the units
        added or ``None``. A ``wait`` books nothing at ``price`` and asks the next
        tick's audit instead.
        """
        if book_units <= 0:
            return None
        _claimable, _sib = self._claimable_exchange_units(exchange_units)
        _adopt = min(exchange_units, _claimable)
        if wait and _adopt - book_units > 1e-9:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"DRIFT UP (bootstrap): {_adopt - book_units:.8f} {asset} on "
                    f"exchange is this bot's. ADOPTION DEFERRED — {wait}, and no lot "
                    f"is booked at it. Retrying at the next tick's audit."
                ),
            )
            self._audit_next_tick()
            return None
        _gain = self._book_reconciliation_lot(_adopt, book_units, price)
        if _gain is None:
            return None
        _foreign = max(0.0, exchange_units - self._current_holdings)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"DRIFT UP (bootstrap): adopted the exchange balance. "
                f"internal={book_units:.8f} -> "
                f"{self._current_holdings:.8f} {asset} "
                f"(exchange={exchange_units:.8f}). Booked {_gain:.8f} "
                f"units as a reconciliation lot at ${float(price):.8f}. "
                + (
                    f"{_foreign:.8f} units left unclaimed (siblings {_sib:.8f})."
                    if _foreign > 1e-9
                    else "No units on this asset are spoken for elsewhere."
                )
            ),
        )
        logger.warning(
            "Bot %s bootstrap adopted %.8f %s from the exchange "
            "(book %.8f -> holdings %.8f, foreign %.8f)",
            self.bot_id,
            _gain,
            asset,
            book_units,
            self._current_holdings,
            _foreign,
        )
        return _gain

    async def _lot_price(self) -> tuple[float, str]:
        """The price a lot is booked at, read again where the stored one is past the age
        limit, and 0.0 with why where neither is inside it."""
        wait = self.market_read().wait()
        if wait:
            from ...exchange.api_logger import asked_because

            try:
                with asked_because(
                    f"the price a lot of {self.config.symbol} is booked at", wait
                ):
                    await self._get_ticker(self.config.symbol)
            except Exception as exc:
                return 0.0, (
                    f"{wait}, and a fresh one could not be read "
                    f"({type(exc).__name__}: {exc})"
                )
            wait = self.market_read().wait()
        if wait:
            return 0.0, wait
        price = float(getattr(self.stats, "current_price", 0.0) or 0.0)
        return price, f"stats.current_price reads {price:.8f}"

    def _book_moved(self, lot_each: list[float]) -> bool:
        """True where ``_main_lots`` no longer holds the units ``lot_each`` listed."""
        return self._reconcilable_lot_book()[0] != lot_each

    def _book_reconciliation_lot(
        self, adopt_units: float, book_units: float, price: float
    ) -> float | None:
        """Write the top-up as a lot, then re-derive ``_current_holdings``.

        The lot holds ``adopt_units`` less ``book_units`` at a ``price`` that
        must be finite and above zero, and ``_current_holdings`` is then
        re-summed from ``_main_lots``.
        """
        # nan compares False against every bound, so both readings go
        # through math.isfinite.
        for _reading in (adopt_units, book_units):
            try:
                if not math.isfinite(float(_reading)):
                    return None
            except (TypeError, ValueError):
                return None
        if adopt_units - book_units <= 1e-9:
            return None
        try:
            _basis = float(price)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(_basis) or _basis <= 0.0:
            return None
        _gain = adopt_units - book_units
        self._main_lots.append(
            {
                "units": _gain,
                "initial_buy_price": _basis,
                "operator_initiated": False,
                "reconciled_to_exchange": True,
            }
        )
        self._current_holdings = sum(
            float(lot.get("units", 0) or 0) for lot in self._main_lots
        )
        return _gain

    @read_turn
    async def refresh_priced_figures_after_fill(self, reason: str = "fill") -> bool:
        """Read ``_venue_claimable_units`` once after a sale's booking; True once it landed, else ``_venue_units_refusal`` names why."""
        from ...exchange.api_logger import asked_because

        try:
            with asked_because(
                f"the sellable units of bot {self.bot_id}",
                f"a {reason} was booked, and the venue's units moved",
            ):
                _units, _why = await self._venue_claimable_units()
        except Exception as exc:
            _units, _why = None, (f"the venue read raised {type(exc).__name__}: {exc}")
        if _why is None and _units is not None:
            self._venue_units_refusal = ""
            logger.debug(
                "Bot %s post-%s venue read: %.8f claimable units",
                self.bot_id,
                reason,
                self._audited_venue_units,
            )
            return True
        self._venue_units_refusal = str(_why or "the venue could not be read")
        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"VENUE READ REFUSED (post {reason}): "
                    f"{self._venue_units_refusal}. Target Delta keeps its last "
                    f"reading of {self._audited_venue_units:.8f} units and the "
                    f"row marks it as held. The order and the fill are "
                    f"unaffected."
                ),
            )
        except Exception as _sup:
            logger.debug(
                "suppressed in %s: %s: %s",
                "refresh_priced_figures_after_fill",
                type(_sup).__name__,
                _sup,
            )
        logger.warning(
            "Bot %s post-%s venue read refused — %s. Holding %.8f units.",
            self.bot_id,
            reason,
            self._venue_units_refusal,
            self._audited_venue_units,
        )
        return False

    def _write_clock_figures(
        self, fill: SettledFill, order_id: str, filled: float, rests: bool
    ) -> None:
        """Price ``stats.position_value`` at ``fill``, then call ``_join_walk_readings``."""
        price = float(fill.price)
        if math.isfinite(price) and price > 0.0:
            self.stats.position_value = priced_usd(
                self._current_holdings, price, float(self._quote_to_usd or 1.0)
            )
        self._join_walk_readings(fill, order_id, filled, rests)

    def _join_walk_readings(
        self, fill: SettledFill, order_id: str, filled: float, rests: bool
    ) -> None:
        """Add ``fill`` to each reading the exchange walk holds for ``config.symbol``."""
        if fill.symbol != self.config.symbol:
            return
        self._join_ytd_tally(fill, order_id, filled)
        self._join_fill_history(fill, order_id, filled)
        self._join_open_order(order_id, fill.side.lower(), fill.symbol, rests)

    def cycle_fill_times(self) -> Optional[tuple]:
        """The unix seconds of each fill in ``_cycle_fills`` once a whole walk set ``_ytd_tally``, else None."""
        if self._ytd_tally is None:
            return None
        return tuple(float(at) for at, _side, _key in self._cycle_fills)

    def realised_since(self, start_s: float) -> Optional[float]:
        """Realised profit of the sells at or after ``start_s``, matched first in first out over ``_fill_history``.

        None while ``FillHistory.complete`` reads False, and for a figure ``math.isfinite`` refuses.
        """
        from ...exchange.position_health import compute_position_health

        history = self._fill_history
        if history is None or not history.complete:
            return None
        held = [*history.trades, *self._fills_since_walk]
        asset = self.config.symbol.split("/")[0]
        earlier = [one for one in held if float(one.timestamp or 0.0) < start_s]
        whole = compute_position_health(held, asset).realized_pnl_usd
        before = compute_position_health(earlier, asset).realized_pnl_usd
        gained = float(whole) - float(before)
        return gained if math.isfinite(gained) else None

    def _hold_cycle_fills(self, fills: Any) -> None:
        """Hold ``fills`` as ``_cycle_fills``, the fills ``cycle_fill_times`` reads."""
        self._cycle_fills = tuple(fills)

    def _join_ytd_tally(self, fill: SettledFill, order_id: str, filled: float) -> None:
        """Tally the part of ``fill`` ``_ytd_tally`` lacks, write that tally's trade
        count and YTD dollars, and hold the piece in ``_cycle_fills``.
        """
        tally = self._ytd_tally
        if tally is None:
            key = ("order", order_id) if order_id else ("piece", len(self._cycle_fills))
            self._hold_cycle_fills(
                (*self._cycle_fills, (time.time(), str(fill.side).lower(), key))
            )
            return
        fill_key = ("piece", len(tally.seen_ids))
        order_key = ("order", order_id) if order_id else fill_key
        units = unread_units(fill.amount, filled, tally.order_units.get(order_key, 0.0))
        if units > FILL_DUST_UNITS:
            joined: list = []
            self._ytd_tally_fill(
                (fill_key, order_key, units, fill.price, fill.side, time.time()),
                tally.seen_ids,
                tally.order_keys,
                tally.usd,
                tally.quote_to_usd,
                tally.order_units,
                joined,
            )
            self._hold_cycle_fills((*self._cycle_fills, *joined))
        self.stats.exchange_trade_count = len(tally.order_keys)
        self.stats.total_trades = len(tally.order_keys)
        self.stats.ytd_scrummed_usd, self.stats.ytd_folded_usd = tally.usd

    def _join_fill_history(
        self, fill: SettledFill, order_id: str, filled: float
    ) -> None:
        """Add the part of ``fill`` the fill history lacks to ``_fills_since_walk``, and
        recompute realised, fees and basis from both.
        """
        from ...exchange.position_health import compute_position_health

        history = self._fill_history
        if history is None or not history.complete:
            return
        held = [*history.trades, *self._fills_since_walk]
        order_key = ("order", order_id)
        held_units = sum(
            float(t.amount)
            for t in held
            if order_id and self._venue_order_key(t, None) == order_key
        )
        units = unread_units(fill.amount, filled, held_units)
        if units > FILL_DUST_UNITS:
            rate = float(self._quote_to_usd or 0.0)
            fee = (
                float(fill.fee_usd) / rate
                if fill.fee_usd is not None and rate > 0.0
                else 0.0
            )
            piece = Trade(
                id="",
                symbol=self.config.symbol,
                side=OrderSide.BUY if fill.side == FILL_BUY else OrderSide.SELL,
                amount=units,
                price=float(fill.price),
                fee=fee * units / float(fill.amount),
                timestamp=time.time(),
                raw={"order": order_id},
            )
            self._fills_since_walk = (*self._fills_since_walk, piece)
            held.append(piece)
        health = compute_position_health(held, self.config.symbol.split("/")[0])
        self.stats.realized_pnl_exchange = float(health.realized_pnl_usd)
        self.stats.realised_pnl = float(health.realized_pnl_usd)
        self.stats.fees_paid_exchange = float(health.fees_paid_total)
        if self._avg_from_history:
            self.stats.avg_entry_exchange = float(health.avg_entry)
        if self._basis_from_history:
            self.stats.cost_basis_total_exchange = float(health.cost_basis_total_usd)

    def _take_listing(self, symbol: str, listed: list) -> None:
        """Set ``stats.active_buy_orders``, ``active_sell_orders`` and ``_open_order_sides``
        from ``listed``, the venue's open orders on ``symbol``, where it is
        ``config.symbol``."""
        from ...exchange.base import OrderSide

        if symbol != self.config.symbol:
            return
        sides = [getattr(one, "side", None) for one in listed]
        self.stats.active_buy_orders = sides.count(OrderSide.BUY)
        self.stats.active_sell_orders = sides.count(OrderSide.SELL)
        self._open_order_sides = {
            str(one.id): ("buy" if one.side == OrderSide.BUY else "sell")
            for one in listed
            if getattr(one, "id", None)
            and getattr(one, "side", None) in (OrderSide.BUY, OrderSide.SELL)
        }

    def _join_open_order(
        self, order_id: str, side: str, symbol: str, rests: bool
    ) -> None:
        """Move ``stats.active_buy_orders`` or ``active_sell_orders`` by one where ``order_id``
        enters or leaves ``_open_order_sides``.
        """
        sides = self._open_order_sides
        if (
            sides is None
            or not order_id
            or symbol != self.config.symbol
            or (order_id in sides) == rests
        ):
            return
        if rests:
            sides[order_id] = side
            step = 1
        else:
            side = sides.pop(order_id)
            step = -1
        if side == "buy":
            self.stats.active_buy_orders = max(
                0, int(self.stats.active_buy_orders) + step
            )
        else:
            self.stats.active_sell_orders = max(
                0, int(self.stats.active_sell_orders) + step
            )

    def _emit_reconcile_refused(self, reason: str, why: str) -> None:
        """Write one ``RECONCILE REFUSED`` line naming ``why`` to ``bot.log``."""
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"RECONCILE REFUSED ({reason}): {why}. No lot was rescaled and "
                f"no holdings were reset. Retrying next interval."
            ),
        )

    def _lot_book_total(self) -> float | None:
        """The ``_main_lots`` total ``_reconcile_holdings`` compares, or None.

        None where ``_reconcilable_lot_book`` refuses a lot or the sum is not
        finite; ``BotContainer.get_status`` serves it as ``lot_book_units``.
        """
        _lot_each, _why = self._reconcilable_lot_book()
        if _lot_each is None:
            return None
        _total = sum(_lot_each)
        return _total if math.isfinite(_total) else None

    async def _settle_lost_order(
        self, side: str, units: float, exchange_units: float
    ) -> bool:
        """Book ``units`` the audit read past the book as the order ``_lost_order_read``
        finds under the id of an unanswered ``booked_at_audit`` decision on ``side``, at
        that order's own price with its fee through ``_record_venue_fee``, end the id,
        and answer True where one booked.

        ``_book_manual_purchase``, ``_book_manual_sale`` and, for ``SELF_DESTRUCT_SALE``
        with ``_shadow_held_units``, ``_book_self_destruct`` book it after
        ``UnansweredSend.ended_line``, and each send left unbooked writes
        ``UnansweredSend.unmatched_line`` and adds to ``unmatched_audits``.
        """
        layer = get_idempotency_layer()
        unmatched = []
        for send in layer.unanswered_sends(self.bot_id, self.config.symbol, side):
            whole_sale = send.intent.decision == SELF_DESTRUCT_SALE
            sent = units + self._shadow_held_units() if whole_sale else units
            if not booked_at_audit(send.intent.decision):
                unmatched.append(
                    (send, sent, "the audit books no order of this decision")
                )
                continue
            read, why = await self._lost_order_read(send, side, sent)
            if read is None:
                unmatched.append((send, sent, why))
                continue
            order, filled, price, moved = read
            booked = moved if side == SIDE_BUY else filled
            self._record_venue_fee(order, filled, price)
            await self._settle_venue_fee(order, filled, price)
            ended = layer.end_retry(send.intent)
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"LOST ORDER BOOKED: the audit read {sent:.8f} "
                    f"{self.config.target_asset} past the book, the units the venue's "
                    f"{side} order under id {send.coid} moved, so it books that order: "
                    f"{booked:.8f} at the venue's ${price:.8f}, with the fee it "
                    f"charged."
                ),
            )
            if ended is not None:
                self._warn_order(
                    ended.ended_line(
                        f"the holdings audit booked {booked:.8f} at the venue's "
                        f"${price:.8f}"
                    )
                )
            if whole_sale:
                self._return_shadows_to_lots("self-destruct")
                await self._book_self_destruct(
                    filled,
                    price,
                    filled,
                    True,
                    keep_running=False,
                    venue_units=exchange_units + sent,
                )
            elif side == SIDE_BUY:
                await self._book_manual_purchase(
                    booked,
                    price,
                    booked,
                    True,
                    label="FOLD",
                    operator_initiated=False,
                    venue_units=exchange_units - units,
                    **self._earlier_order_booking(send, price),
                )
            else:
                await self._book_manual_sale(
                    filled,
                    price,
                    filled,
                    True,
                    label="SCRUM",
                    operator_initiated=False,
                    price=price,
                    venue_units=exchange_units + units,
                )
            return True
        for send, sent, why in unmatched:
            layer.note_unmatched(send.intent)
            self._warn_order(send.unmatched_line(sent, why))
        return False

    @order_turn
    async def _lost_order_read(
        self, send: Any, side: str, units: float
    ) -> tuple[Optional[tuple[Any, float, float, float]], str]:
        """``((order, filled, average, moved), "")`` for the order
        ``get_order_by_client_id`` reads under ``send.coid`` since ``send.issued_at``,
        closed at a price, whose ``order_units_moved`` on ``side`` matches ``units``;
        else ``(None, why)``."""
        from ..bot_container import (
            CLOSED_ORDER_STATUSES,
            finite_reading,
            order_filled_and_average,
            order_status_text,
        )
        from ...exchange.api_logger import asked_because
        from .sizing import order_units_moved

        try:
            with asked_because(
                f"the answer of a send under {send.coid} whose answer was lost",
                f"the holdings audit found {units:.8f} units moved on the {side} "
                "side, and that send may hold them",
            ):
                order = await self.exchange.get_order_by_client_id(
                    send.coid, self.config.symbol, send.issued_at
                )
        except Exception as exc:
            return None, (
                f"the venue's order under this id could not be read "
                f"({type(exc).__name__}: {exc})"
            )
        filled, price = order_filled_and_average(order)
        moved = order_units_moved(
            side,
            filled,
            finite_reading(getattr(order, "fee", 0.0)),
            str(getattr(order, "fee_currency", "") or ""),
            self.config.target_asset,
        )
        if (
            order_status_text(order) not in CLOSED_ORDER_STATUSES
            and self._order_asked_units(order, filled) - filled > FILL_DUST_UNITS
        ):
            return None, f"its order still rests at the venue with {filled:.8f} filled"
        if price <= 0.0:
            return None, "the venue's order names no fill price"
        if not math.isclose(moved, units, rel_tol=SAME_SIZE_REL):
            return None, f"the venue's order moved {moved:.8f}"
        return (order, filled, price, moved), ""

    def _note_audit_adoption(self, lots_before: float) -> None:
        """Hand the units this audit moved ``_main_lots`` by from ``lots_before`` to
        ``IdempotencyLayer.note_adopted``: a rise as ``SIDE_BUY``, a fall as
        ``SIDE_SELL``."""
        moved = (
            math.fsum(float(lot.get("units", 0.0) or 0.0) for lot in self._main_lots)
            - lots_before
        )
        if abs(moved) > 1e-12:
            get_idempotency_layer().note_adopted(
                self.bot_id,
                self.config.symbol,
                SIDE_BUY if moved > 0.0 else SIDE_SELL,
                abs(moved),
            )

    def _return_audit_adoption(self, send: Any, filled_units: float) -> None:
        """Undo up to ``filled_units`` of what audits moved ``_main_lots`` by on their own
        while ``send`` was held, before the caller books the venue's answer.

        A buy takes the units off ``reconciled_to_exchange`` lots, newest first, and a
        sell scales every lot back up; a book ``_reconcilable_lot_book`` refuses is left.
        """
        lot_each, _why = self._reconcilable_lot_book()
        if lot_each is None:
            return
        lots = list(zip(self._main_lots, lot_each, strict=True))
        layer = get_idempotency_layer()
        if send.intent.side == SIDE_BUY:
            spare = math.fsum(u for lot, u in lots if lot.get("reconciled_to_exchange"))
            units = layer.take_adopted(send, min(filled_units, spare))
            left = units
            for lot, u in reversed(lots):
                if left > 0.0 and lot.get("reconciled_to_exchange"):
                    cut = min(left, u)
                    lot["units"] = u - cut
                    left -= cut
            self._main_lots = [
                lot
                for lot in self._main_lots
                if not (
                    lot.get("reconciled_to_exchange")
                    and float(lot.get("units", 0.0) or 0.0) <= 1e-12
                )
            ]
            self._current_holdings -= units
        else:
            book = math.fsum(lot_each)
            if book <= 0.0:
                return
            units = layer.take_adopted(send, filled_units)
            for lot, u in lots:
                lot["units"] = u * (book + units) / book
            self._current_holdings += units
        if units > 1e-12:
            self._warn_order(send.returned_line(units))

    def _adopt_drift_down(
        self,
        share: VenueShare,
        lot_each: list[float],
        scalar_units: float,
        reason: str,
        lot_price: tuple[float, str],
    ) -> None:
        """Set ``_current_holdings`` and the ``_main_lots`` total to ``share.most``.

        A lot book above it scales every lot by the ratio; one below it books the gap
        up to ``share.least`` through ``_book_reconciliation_lot`` at what
        ``_lot_price`` answered.
        """
        _asset = self.config.target_asset
        _venue = share.most
        _lots_before = sum(lot_each)
        _short_why = ""
        _basis, _no_basis = lot_price
        if _lots_before > _venue:
            _ratio = _venue / _lots_before
            for _lot, _units in zip(self._main_lots, lot_each, strict=True):
                _lot["units"] = _units * _ratio
            self._main_lots = [l for l in self._main_lots if l["units"] > 1e-12]
        elif _venue - _lots_before > 1e-9:
            _written = (
                self._book_reconciliation_lot(share.least, _lots_before, _basis)
                if share.least - _lots_before > 1e-9
                else None
            )
            if share.least - _lots_before > 1e-9 and _written is None:
                _short_why = f"no usable price to book it at ({_no_basis})"
            elif _venue - share.least > 1e-9:
                _short_why = (
                    f"other bots' sends of {share.moving:.8f} {_asset} on this "
                    f"exchange have no answer yet"
                )
        self._current_holdings = _venue
        _lots_after = sum(
            float(_lot.get("units", 0.0) or 0.0) for _lot in self._main_lots
        )
        _message = (
            f"DRIFT DOWN ({reason}): adopted the exchange balance of "
            f"{_venue:.8f} {_asset}. Lots {_lots_before:.8f} -> "
            f"{_lots_after:.8f}, holdings {scalar_units:.8f} -> "
            f"{_venue:.8f}."
        )
        if share.siblings > 1e-9:
            _message += (
                f" The exchange holds {share.reading:.8f}, and the other bots on it "
                f"track {share.siblings:.8f}."
            )
        if _short_why:
            _message += (
                f" The lot book stays {_venue - _lots_after:.8f} short: "
                f"{_short_why}. Retrying next cycle."
            )
        self._bus.emit("bot.log", bot_id=self.bot_id, message=_message)
        logger.info(
            "Bot %s drift DOWN (%s): lots %.8f -> %.8f, holdings %.8f -> %.8f%s",
            self.bot_id,
            reason,
            _lots_before,
            _lots_after,
            scalar_units,
            _venue,
            f"; lot book short: {_short_why}" if _short_why else "",
        )

    @read_turn
    async def _reconcile_holdings(self, reason: str = "periodic") -> bool:
        """``_audit_holdings`` for ``reason``, each read naming why the audit runs now."""
        from ...exchange.api_logger import asked_because

        because = (
            f"{getattr(self, '_reconcile_interval', 0)} checks passed since the last "
            "holdings audit"
            if reason == "periodic"
            else "a send failed, and the venue may hold units the books do not"
        )
        with asked_because(
            f"the holdings audit of bot {self.bot_id} against the venue", because
        ):
            return await self._audit_holdings(reason)

    async def _audit_holdings(self, reason: str) -> bool:
        """Compare ``_current_holdings`` and the ``_main_lots`` total against this bot's
        ``_venue_share`` of the venue, and on drift down ``_adopt_drift_down`` sets both
        to ``VenueShare.most``.

        ``reason`` tags every log line with ``periodic`` or ``post_failure``,
        and the return is True once the comparison completes, False when a send of
        this bot is in flight, when ``HeldOrderUnread`` leaves a held order unbooked,
        when the balance fetch raises, when ``Balance.absent``
        marks the currency missing from the response, when
        ``_reconcilable_lot_book``, ``_reconcilable_units`` or ``_venue_share`` refuses
        an input, or when ``_adoption_hold`` keeps the booked units against the reading.
        """
        from ..bot_container import HeldOrderUnread

        if get_idempotency_layer().sending(self.bot_id, self.config.symbol):
            return False
        try:
            await self._reconcile_resting_orders()
        except HeldOrderUnread as _unread:
            self._emit_reconcile_refused(
                reason,
                f"{_unread}, so a fill it holds may not be booked yet and the venue "
                f"balance is not compared",
            )
            return False
        except Exception as _rest_exc:
            logger.warning(
                "Bot %s held-order reconcile before the %s audit raised: %s",
                self.bot_id,
                reason,
                _rest_exc,
            )
        try:
            balance = await self._get_balance(self.config.target_asset)

            _venue_absent = bool(getattr(balance, "absent", False))
            _venue_raw = getattr(balance, "total", 0) or balance.free or 0.0
        except Exception as exc:
            logger.debug(
                "Bot %s reconcile fetch failed (%s): %s", self.bot_id, reason, exc
            )
            self._emit_reconcile_refused(
                reason,
                f"the {self.config.target_asset} balance could not be read "
                f"({type(exc).__name__}: {exc})",
            )
            return False

        if _venue_absent:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"RECONCILE REFUSED ({reason}): exchange OMITTED "
                    f"{self.config.target_asset} from the balance "
                    f"response, so the venue holding is UNKNOWN, not "
                    f"zero. No lot was rescaled and no holdings were "
                    f"reset. Retrying next interval."
                ),
            )
            logger.warning(
                "Bot %s reconcile (%s) REFUSED — %s absent from exchange "
                "response; venue holding UNKNOWN, not zero. No lot was "
                "rescaled and no holdings were reset.",
                self.bot_id,
                reason,
                self.config.target_asset,
            )
            return False

        _lot_each, _why = self._reconcilable_lot_book()
        _readings: list[float] = []
        if _lot_each is not None:
            for _value, _label in (
                (_venue_raw, "exchange balance (total)"),
                (self._current_holdings, "_current_holdings"),
                (sum(_lot_each), "_main_lots total"),
            ):
                _number, _why = self._reconcilable_units(_value, _label)
                if _number is None:
                    break
                _readings.append(_number)
        if _lot_each is None or len(_readings) != 3:
            logger.warning(
                "Bot %s reconcile (%s) REFUSED — %s. No lot was "
                "rescaled and no holdings were reset.",
                self.bot_id,
                reason,
                _why,
            )
            self._emit_reconcile_refused(reason, str(_why))
            return False
        exchange_units, _scalar_units, _lot_units = _readings
        self._record_audited_venue_units(exchange_units)
        share = self._venue_share(exchange_units)
        if share is None:
            self._emit_reconcile_refused(
                reason,
                f"the {self.config.target_asset} the other bots on this exchange "
                f"hold could not be read",
            )
            return False
        internal_units = _lot_units if _lot_units > _scalar_units else _scalar_units

        _drift_down = share.most <= internal_units
        venue_units = share.most if _drift_down else share.least
        drift_units = venue_units - internal_units
        if internal_units > 0:
            drift_pct = abs(drift_units) / internal_units * 100.0
        elif venue_units > 0:
            drift_pct = float("inf")
        else:
            drift_pct = 0.0

        _tolerance_units = abs(internal_units) * AUDIT_TOLERANCE_PCT / 100.0
        _widest_units = (
            max(abs(venue_units - _lot_units), abs(venue_units - _scalar_units))
            if _drift_down
            else max(0.0, drift_units)
        )

        if _widest_units <= _tolerance_units or (_drift_down and _widest_units <= 1e-9):
            logger.debug(
                "Bot %s reconcile (%s) aligned: internal=%.6f exchange=%.6f "
                "drift=%.4f (%.3f%%)",
                self.bot_id,
                reason,
                internal_units,
                venue_units,
                drift_units,
                drift_pct,
            )
            self._venue_hold_since = 0.0
            return True

        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"BALANCE DRIFT ({reason}): internal={internal_units:.6f} "
                f"exchange={venue_units:.6f} "
                f"drift={drift_units:+.6f} ({drift_pct:.2f}%)."
                + (
                    f" The exchange holds {exchange_units:.6f}, and the other bots "
                    f"on it track {share.siblings:.6f}."
                    if share.siblings > 1e-9
                    else ""
                )
            ),
        )
        # Observation only; each branch below logs what it did.
        logger.warning(
            "Bot %s balance drift (%s): internal=%.6f exchange=%.6f "
            "drift=%+.6f (%.3f%%)",
            self.bot_id,
            reason,
            internal_units,
            venue_units,
            drift_units,
            drift_pct,
        )

        if _drift_down:
            if await self._settle_lost_order(
                SIDE_SELL, internal_units - venue_units, exchange_units
            ):
                return True
            _hold = self._adoption_hold(exchange_units, internal_units)
            if _hold:
                self._emit_adoption_held(reason, _hold, internal_units, exchange_units)
                return False
            _lot_px = (0.0, "")
            if share.least - _lot_units > 1e-9:
                _lot_px = await self._lot_price()
                if self._book_moved(_lot_each):
                    return False
            self._adopt_drift_down(share, _lot_each, _scalar_units, reason, _lot_px)
            self._note_audit_adoption(_lot_units)
            self._venue_hold_since = 0.0
            return True
        if drift_units <= 1e-9:
            return True
        # Measured from _lot_units; internal_units is
        # max(scalar, book) and would write a short lot.
        _gain = venue_units - _lot_units
        if await self._settle_lost_order(SIDE_BUY, _gain, exchange_units):
            return True
        _hold = self._adoption_hold(exchange_units, internal_units)
        if _hold:
            self._emit_adoption_held(reason, _hold, internal_units, exchange_units)
            return False
        _basis, _no_basis = await self._lot_price()
        if self._book_moved(_lot_each):
            return False
        # _book_reconciliation_lot returns the units it wrote; the
        # DRIFT UP line reads that, not _basis.
        _written = self._book_reconciliation_lot(venue_units, _lot_units, _basis)
        if _written is None:
            # A lot at a zero basis reads as unlimited profit
            # against every price and can arm a sell.
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"DRIFT UP ({reason}): {_gain:.8f} "
                    f"{self.config.target_asset} on exchange is "
                    f"this bot's, but there is no usable price "
                    f"to book it at (internal={internal_units:.8f} "
                    f"exchange={exchange_units:.8f}). ADOPTION "
                    f"DEFERRED — {_no_basis}, and a lot booked without a "
                    f"real basis claims unlimited profit against "
                    f"every price. Retrying next cycle."
                ),
            )
            logger.warning(
                "Bot %s drift UP (%s): adoption of %.8f deferred — %s",
                self.bot_id,
                reason,
                _gain,
                _no_basis,
            )
            return True
        # Booked at this pass's price and flagged
        # reconciled_to_exchange; no fill is invented.
        self._note_audit_adoption(_lot_units)
        self._venue_hold_since = 0.0
        _adopt = self._current_holdings
        _foreign = max(0.0, exchange_units - _adopt)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"DRIFT UP ({reason}): adopted the exchange "
                f"balance. internal={internal_units:.8f} -> "
                f"{_adopt:.8f} {self.config.target_asset} "
                f"(exchange={exchange_units:.8f}). Booked "
                f"{_written:.8f} units as a reconciliation lot "
                f"at ${_basis:.8f}. "
                + (
                    f"{_foreign:.8f} units left unclaimed "
                    f"(siblings {share.siblings:.8f})."
                    if _foreign > 1e-9
                    else "No units on this asset are spoken for elsewhere."
                )
            ),
        )
        logger.info(
            "Bot %s drift UP (%s): adopted %.8f (was %.8f, "
            "exchange %.8f, siblings %.8f)",
            self.bot_id,
            reason,
            _adopt,
            internal_units,
            exchange_units,
            share.siblings,
        )
        return True


def ytd_walk_cause(start: float) -> str:
    """Why a YTD walk asks the venue for fills from ``start`` on: none held yet, or fills still inside
    ``YTD_SETTLE_LAG_SEC``."""
    walk = ReconciliationEngineMixin
    if start <= walk.YTD_TRADE_ANCHOR_UTC:
        return "no fill of these markets is held yet"
    stamp = time.strftime("%Y-%m-%d %H:%M", time.gmtime(start))
    lag_days = walk.YTD_SETTLE_LAG_SEC / 86400.0
    return (
        f"fills from {stamp} UTC on can still arrive or change inside the "
        f"{lag_days:g}-day settle lag"
    )


def _fill_time_before(row: tuple, horizon: float) -> bool:
    """True where the ``_ytd_fill_row`` ``row`` carries a finite positive fill time before ``horizon``."""
    try:
        stamp = float(row[5])
    except (IndexError, TypeError, ValueError):
        return False
    return math.isfinite(stamp) and 0.0 < stamp < horizon


async def walk_ytd_together(exchange: Any, bots: list, now: float) -> None:
    """Read each YTD window once through ``exchange.get_fills`` for every market ``bots`` trade, from the start
    each bot's ``_ytd_resume_point`` leaves unsettled, then run each bot's ``sync_ytd_trade_count`` over those
    rows at ``now``; a window every bot holds settled is not asked for."""
    from ...exchange.api_logger import asked_because

    walk = ReconciliationEngineMixin
    starts: dict[float, set] = {}
    for bot in bots:
        start = float(bot._ytd_resume_point(now)[1])
        starts.setdefault(start, set()).add(str(bot.config.symbol))
    served: dict[str, dict] = {str(bot.config.symbol): {} for bot in bots}
    for start, held in sorted(starts.items()):
        markets = sorted(held)
        feeds = f"the YTD trade counts and dollars of {len(markets)} market(s)"
        because = ytd_walk_cause(start)
        cursor = start
        while cursor < now:
            end = min(cursor + walk.YTD_TRADE_WINDOW_SEC, now)
            end_ms = int(end * 1000)
            await exchange.await_bulk_read_slot()
            with asked_because(feeds, because):
                answered = await exchange.get_fills(
                    markets,
                    cursor,
                    walk.YTD_TRADE_PAGE_LIMIT,
                    {"paginate": True, "until": end_ms},
                )
            for market, trades in answered.items():
                served.setdefault(market, {})[(cursor, end_ms)] = trades
            cursor = end
    for bot in bots:
        try:
            await bot.sync_ytd_trade_count(
                now=now, served=served[str(bot.config.symbol)]
            )
        except Exception as exc:
            logger.warning(
                "Bot %s YTD walk in its venue round raised: %s: %s",
                bot.bot_id,
                type(exc).__name__,
                exc,
            )
