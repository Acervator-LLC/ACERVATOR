# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""``PhantomBot`` read-only TA observers, one per timeframe.

Each ``PhantomBot._tick`` computes TA on its own timeframe and stores it
on ``last_summary``, constructing no order. ``TimeframeCoordinator`` weights
those summaries by ``tf_rank`` in ``get_higher_tf_bias`` and returns them per
timeframe in ``get_multi_tf_summary``. ``TIMEFRAME_ORDER`` runs 1m to 1w and
takes its names from ``src.exchange.timeframes.ALL_TIMEFRAMES``, the one
declaration every phantom surface ranks by. ``default_phantom_timeframes``
gives a bot with no stored selection the one timeframe above its own.
"""

from __future__ import annotations

import asyncio
import logging
from src.simulator.clone.bubble import clock_time as time
from dataclasses import dataclass, field
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .ata_gate_scan import GateScan
    from .container.config import BotConfig

from ..core.event_bus import get_event_bus
from ..core.settings import DEFAULT_LOCK_CANDLE_COUNT
from ..exchange.timeframes import ALL_TIMEFRAMES
from .bot_container import BotState, CandleRead
from .ta_engine import (
    MIN_CANDLES_FOR_TA,
    VotingEngine,
    VotingSummary,
    SignalDirection,
    candles_from_raw,
)

logger = logging.getLogger("acervator.phantom")


TIMEFRAME_ORDER: list[str] = list(ALL_TIMEFRAMES)

TIMEFRAME_SECONDS: dict[str, int] = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "2h": 7200,
    "4h": 14400,
    "6h": 21600,
    "12h": 43200,
    "1d": 86400,
    "1w": 604800,
}

MIN_TICK_CANDLES: int = MIN_CANDLES_FOR_TA

#: Written into ``get_higher_tf_bias`` contributors for a phantom ``tf_rank``
#: places at or below its parent, which the Comp field never weighs.
BELOW_PARENT_REASON: str = "at or below the parent timeframe"

#: ``set_aside_note`` fills this for the timeframes ``one_active_phantom_timeframe``
#: holds back, so a name the operator chose is never dropped in silence.
SET_ASIDE_NOTE_FORMAT: str = (
    "Phantom timeframes set aside: {set_aside} — one phantom timeframe is "
    "active per bot and this bot runs {active}."
)


def tf_rank(timeframe: str) -> int:
    """Return the index of ``timeframe`` in ``TIMEFRAME_ORDER``, or -1."""
    try:
        return TIMEFRAME_ORDER.index(timeframe)
    except ValueError:
        return -1


def is_higher_tf(a: str, b: str) -> bool:
    """Return True when ``tf_rank(a)`` exceeds ``tf_rank(b)``."""
    return tf_rank(a) > tf_rank(b)


def default_phantom_timeframes(
    parent_timeframe: str,
    offered: Optional[list[str]] = None,
) -> list[str]:
    """Return the one ``TIMEFRAME_ORDER`` name directly above
    ``parent_timeframe``, restricted to ``offered`` when given.

    Returns an empty list when nothing in ``offered`` outranks
    ``parent_timeframe``, so no phantom is built that ``is_higher_tf``
    would refuse.
    """
    allowed = TIMEFRAME_ORDER if offered is None else list(offered)
    above = [
        one
        for one in TIMEFRAME_ORDER
        if one in allowed and is_higher_tf(one, parent_timeframe)
    ]
    return above[:1]


def one_active_phantom_timeframe(
    timeframes: Optional[list[str]],
) -> tuple[list[str], list[str]]:
    """The one highest-``tf_rank`` name in ``timeframes``, and the rest set aside."""
    held = [str(one) for one in (timeframes or []) if str(one)]
    ranked = [one for one in held if tf_rank(one) >= 0]
    if not ranked:
        return [], [one for one in held if tf_rank(one) < 0]
    active = max(ranked, key=tf_rank)
    set_aside = sorted(
        [one for one in held if one != active],
        key=tf_rank,
    )
    return [active], set_aside


def set_aside_note(active: str, set_aside: list[str]) -> str:
    """The line naming the ``set_aside`` timeframes ``active`` runs in place of."""
    if not set_aside:
        return ""
    return SET_ASIDE_NOTE_FORMAT.format(
        set_aside=", ".join(set_aside), active=active or "none"
    )


def weigh_higher_tf_bias(
    higher: list[tuple[str, int, VotingSummary]],
    below_parent: list[str],
    min_confidence: float = 0.30,
) -> tuple[Optional[SignalDirection], dict]:
    """Weigh each ``(timeframe, rank, summary)`` in ``higher`` by ``rank``
    times ``consensus_confidence``, skipping any below ``min_confidence``;
    the weighing ``get_higher_tf_bias`` runs over the registered phantoms
    and the Simulator runs over the rolled-up tablet.

    Returns a ``SignalDirection`` with a detail dict, or None when ``higher``
    is empty. Every timeframe in ``below_parent`` is named in the detail
    rather than dropped in silence.
    """
    if not higher:
        return None, {
            "reason": "no higher-TF phantoms with summaries",
            "below_parent": below_parent,
        }

    bull_weight = 0.0
    bear_weight = 0.0
    contrib: list[dict] = [
        {"tf": one, "skipped": True, "reason": BELOW_PARENT_REASON}
        for one in below_parent
    ]
    for timeframe, rank, s in higher:
        if s.consensus_confidence < min_confidence:
            contrib.append(
                {
                    "tf": timeframe,
                    "skipped": True,
                    "conf": s.consensus_confidence,
                    "direction": s.consensus_direction.name,
                }
            )
            continue
        # A 4h phantom at rank 6 and confidence 0.5 contributes 3.0.
        weight = max(1, rank) * float(s.consensus_confidence)
        if s.consensus_direction == SignalDirection.BULLISH:
            bull_weight += weight
        elif s.consensus_direction == SignalDirection.BEARISH:
            bear_weight += weight
        contrib.append(
            {
                "tf": timeframe,
                "weight": round(weight, 3),
                "direction": s.consensus_direction.name,
                "conf": round(s.consensus_confidence, 3),
            }
        )

    if bull_weight == 0 and bear_weight == 0:
        return SignalDirection.NEUTRAL, {
            "bull_weight": 0.0,
            "bear_weight": 0.0,
            "contributors": contrib,
            "reason": "all higher-TF phantoms below confidence floor or NEUTRAL",
        }
    if bull_weight > bear_weight:
        direction = SignalDirection.BULLISH
    elif bear_weight > bull_weight:
        direction = SignalDirection.BEARISH
    else:
        direction = SignalDirection.NEUTRAL
    return direction, {
        "bull_weight": round(bull_weight, 3),
        "bear_weight": round(bear_weight, 3),
        "contributors": contrib,
    }


def summary_row(summary: VotingSummary) -> dict:
    """``summary`` as the Indicator Voting Panel row ``get_multi_tf_summary``
    writes for one timeframe, without its ``locks``."""
    return {
        "bullish": summary.bullish_count,
        "bearish": summary.bearish_count,
        "neutral": summary.neutral_count,
        "net_score": summary.net_score,
        "confidence": summary.consensus_confidence,
        "direction": summary.consensus_direction.name,
        "signals": [
            {
                "indicator": s.indicator,
                "direction": s.direction.name,
                "confidence": round(s.confidence, 3),
                "details": s.details,
            }
            for s in summary.signals
        ],
    }


@dataclass
class TradeLock:
    """One entry in ``TimeframeCoordinator._locks``.

    ``get_active_locks`` reports each unexpired entry to the Phantom Bots tab.
    No code on the coordinator appends one, so ``_locks`` stays empty and
    ``get_active_locks`` answers an empty list.
    """

    source_timeframe: str
    source_bot_id: str
    direction: SignalDirection  # The direction locked OUT, not the one allowed.
    candles_remaining: int
    created_at: float = field(default_factory=time.time)

    @property
    def is_expired(self) -> bool:
        return self.candles_remaining <= 0


class PhantomBot:
    """A read-only TA observer registered on one ``TimeframeCoordinator``.

    ``_tick`` refreshes ``last_summary`` for ``timeframe``. The observer runs no
    order and holds no position, so it computes no profit and ``get_status``
    carries no profit figure. ``target_balance`` and ``total_trades`` are
    reported by ``get_status`` and changed by nothing here.
    """

    def __init__(
        self,
        parent_bot_id: str,
        phantom_id: str,
        timeframe: str,
        target_balance: float,
        read_candles: CandleRead,
        symbol: str,
        coordinator: "TimeframeCoordinator",
        ta_weights: Optional[dict[str, float]] = None,
        bus=None,
        settings: Optional[BotConfig] = None,
    ) -> None:
        self.parent_bot_id = parent_bot_id
        self.phantom_id = phantom_id
        self.timeframe = timeframe
        self.target_balance = target_balance
        self.read_candles = read_candles
        self.symbol = symbol
        self.coordinator = coordinator
        self.voting_engine = VotingEngine(weights=ta_weights)
        self.settings = settings

        self._bus = bus if bus is not None else get_event_bus()
        self.state = BotState.IDLE
        self.last_summary: Optional[VotingSummary] = None
        self.last_gates: Optional[GateScan] = None
        self.last_action_time: float = 0.0
        self.total_trades: int = 0
        self._current_holdings: float = 0.0
        self._task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()

    @property
    def rank(self) -> int:
        return tf_rank(self.timeframe)

    @property
    def candle_seconds(self) -> int:
        return TIMEFRAME_SECONDS.get(self.timeframe, 3600)

    async def start(self) -> None:
        self.state = BotState.RUNNING
        self._stop_event.clear()
        self._task = asyncio.create_task(self._run_loop())
        self._bus.emit(
            "phantom.started",
            parent=self.parent_bot_id,
            phantom=self.phantom_id,
            timeframe=self.timeframe,
        )

    async def stop(self) -> None:
        self._stop_event.set()
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.state = BotState.STOPPED

    async def _run_loop(self) -> None:
        """Call ``_tick`` at once and then at each UTC boundary of its candle, one minute apart at most, until
        ``_stop_event`` is set, logging any exception."""
        from ..exchange.fleet_clock import next_boundary

        period_s = float(min(self.candle_seconds, 60))
        while not self._stop_event.is_set():
            try:
                await self._tick()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("Phantom %s error: %s", self.phantom_id, exc)
                self._bus.emit(
                    "phantom.error",
                    phantom=self.phantom_id,
                    error=str(exc),
                )
            now = time.time()
            await asyncio.sleep(next_boundary(now, period_s) - now)

    async def _tick(self) -> None:
        """Set ``last_summary`` from ``voting_engine`` and ``last_gates`` from
        ``timeframe_gates`` over the ``timeframe`` candles ``read_candles`` answers,
        at ``settings``.

        Returns without setting either below ``MIN_TICK_CANDLES``, and constructs
        no order on any path.
        """
        from .band_touch import MS_PER_S
        from .candle_feed import (
            READ_CANDLES,
            VOTE_CANDLES,
            fill_empty_intervals,
            history_candles,
            stop_history,
        )
        from .indicators.zscore import chart_turns

        raw = await self.read_candles(self.symbol, self.timeframe, READ_CANDLES)
        step_ms = self.candle_seconds * MS_PER_S
        candles = fill_empty_intervals(
            candles_from_raw(raw[-VOTE_CANDLES:]), step_ms, VOTE_CANDLES
        )
        if len(candles) < MIN_TICK_CANDLES:
            return

        history = fill_empty_intervals(history_candles(raw), step_ms, READ_CANDLES)
        venue = self.settings.exchange_id if self.settings is not None else ""
        turns = chart_turns(venue, self.symbol, self.timeframe)
        history = await stop_history(
            self.read_candles, self.symbol, self.timeframe, history, turns
        )
        summary = self.voting_engine.compute_all(
            candles,
            self.timeframe,
            history=history,
            turns=turns,
        )
        self.last_summary = summary
        self.last_gates = None

        self._bus.emit(
            "phantom.analysis",
            phantom=self.phantom_id,
            timeframe=self.timeframe,
            bullish=summary.bullish_count,
            bearish=summary.bearish_count,
            net_score=summary.net_score,
            confidence=summary.consensus_confidence,
        )
        from .ata_gate_scan import timeframe_gates

        self.last_gates = timeframe_gates(
            self.symbol, self.timeframe, candles, summary, self.settings
        )

    def get_status(self) -> dict:
        """The readings one phantom answers the Phantom Bots tab with.

        No profit figure is carried: the observer runs no order and holds no
        position, so the tab's P&L cell has nothing to read and draws its dash
        rather than a zero.
        """
        return {
            "phantom_id": self.phantom_id,
            "parent_bot_id": self.parent_bot_id,
            "timeframe": self.timeframe,
            "state": self.state.value,
            "target_balance": self.target_balance,
            "total_trades": self.total_trades,
            "last_summary": {
                "bullish": self.last_summary.bullish_count if self.last_summary else 0,
                "bearish": self.last_summary.bearish_count if self.last_summary else 0,
                "net_score": self.last_summary.net_score if self.last_summary else 0,
                "confidence": (
                    self.last_summary.consensus_confidence if self.last_summary else 0
                ),
            },
        }


class TimeframeCoordinator:
    """Registry of ``PhantomBot`` instances and their ``TradeLock`` list.

    ``get_higher_tf_bias`` and ``get_multi_tf_summary`` read the registered
    phantoms. ``get_active_locks`` reports the ``TradeLock`` list, which no
    method here appends to, and ``lock_candle_count`` is held for the Phantom
    Bots tab and the saved record with no reader on this class.
    """

    def __init__(
        self, lock_candle_count: int = DEFAULT_LOCK_CANDLE_COUNT, bus=None
    ) -> None:
        self.lock_candle_count = lock_candle_count
        self._locks: list[TradeLock] = []
        self._phantoms: dict[str, PhantomBot] = {}
        self._bus = bus if bus is not None else get_event_bus()

    def register_phantom(self, phantom: PhantomBot) -> None:
        self._phantoms[phantom.phantom_id] = phantom

    def unregister_phantom(self, phantom_id: str) -> None:
        self._phantoms.pop(phantom_id, None)

    def get_phantoms_for_parent(self, parent_bot_id: str) -> list[PhantomBot]:
        return [p for p in self._phantoms.values() if p.parent_bot_id == parent_bot_id]

    def get_phantom_by_timeframe(
        self,
        parent_bot_id: str,
        timeframe: str,
    ) -> Optional[PhantomBot]:
        for p in self._phantoms.values():
            if p.parent_bot_id == parent_bot_id and p.timeframe == timeframe:
                return p
        return None

    def get_active_locks(self) -> list[dict]:
        """Return each unexpired ``TradeLock`` as a dict."""
        self._cleanup_expired()
        return [
            {
                "source_tf": lk.source_timeframe,
                "source_bot": lk.source_bot_id,
                "locked_direction": lk.direction.name,
                "candles_remaining": lk.candles_remaining,
            }
            for lk in self._locks
        ]

    def active_lock_timeframe(self) -> str:
        """The highest-ranked ``source_tf`` among the active locks, else ``""``.

        ``ScrummingBot._refresh_phantom_lock`` reads this for the bot's
        ``_phantom_lock_timeframe``, which the Phantom Bots pages draw.
        """
        held = [str(one.get("source_tf") or "") for one in self.get_active_locks()]
        if not held:
            return ""
        return max(held, key=tf_rank)

    def _cleanup_expired(self) -> None:
        before = len(self._locks)
        self._locks = [lk for lk in self._locks if not lk.is_expired]
        removed = before - len(self._locks)
        if removed > 0:
            logger.debug("Cleaned up %d expired trade locks", removed)

    def get_higher_tf_bias(
        self,
        parent_bot_id: str,
        base_timeframe: str,
        min_confidence: float = 0.30,
    ) -> tuple[Optional[SignalDirection], dict]:
        """Weigh every registered phantom ranked above ``base_timeframe`` by
        ``rank`` times ``consensus_confidence``, skipping any below
        ``min_confidence``.

        Returns a ``SignalDirection`` with a detail dict, or None when no
        higher phantom has a ``last_summary``. Every phantom at or below
        ``base_timeframe`` is named in ``below_parent`` and in ``contributors``
        rather than dropped in silence.
        """
        base_rank = tf_rank(base_timeframe)
        registered = self.get_phantoms_for_parent(parent_bot_id)
        higher = [p for p in registered if p.rank > base_rank and p.last_summary]
        below_parent = [p.timeframe for p in registered if p.rank <= base_rank]
        if below_parent:
            logger.info(
                "Phantom %s: %s at or below the parent %s, so none of them "
                "reaches the Comp field",
                parent_bot_id,
                ", ".join(below_parent),
                base_timeframe,
            )
        return weigh_higher_tf_bias(
            [(p.timeframe, p.rank, p.last_summary) for p in higher],
            below_parent,
            min_confidence,
        )

    def get_multi_tf_summary(self, parent_bot_id: str) -> dict:
        """Return each registered phantom's ``last_summary`` for
        ``parent_bot_id``, keyed by timeframe in ``rank`` order.

        A phantom without a ``last_summary`` contributes no key.
        """
        phantoms = self.get_phantoms_for_parent(parent_bot_id)
        result = {}

        for p in sorted(phantoms, key=lambda x: x.rank):
            if p.last_summary:
                result[p.timeframe] = {
                    **summary_row(p.last_summary),
                    "locks": [
                        lk
                        for lk in self.get_active_locks()
                        if lk["source_tf"] == p.timeframe
                    ],
                }

        return result


class PhantomBalanceManager:
    """Owns one ``PhantomBot`` set per parent bot id.

    ``create_phantom_set`` builds and registers them on ``coordinator``, and
    ``start_all``, ``stop_all`` and ``remove_set`` act on a whole set.
    """

    def __init__(self, coordinator: TimeframeCoordinator) -> None:
        self.coordinator = coordinator
        self._sets: dict[str, list[PhantomBot]] = {}

    def create_phantom_set(
        self,
        parent_bot_id: str,
        timeframes: list[str],
        target_balance: float,
        read_candles: CandleRead,
        symbol: str,
        balance_scaling: str = "equal",
        ta_weights: Optional[dict[str, float]] = None,
        settings: Optional[BotConfig] = None,
    ) -> list[PhantomBot]:
        """Build one ``PhantomBot`` on the one timeframe
        ``one_active_phantom_timeframe`` names, at the parent's ``settings`` and
        ``read_candles``.

        ``balance_scaling`` of "weighted" scales ``target_balance`` by
        ``tf_rank``; any other value gives every phantom ``target_balance``.
        """
        active, set_aside = one_active_phantom_timeframe(list(timeframes))
        if set_aside:
            logger.info(
                "Phantom %s: %s",
                str(parent_bot_id)[:8],
                set_aside_note(active[0] if active else "", set_aside),
            )
        timeframes = active
        phantoms = []
        for i, tf in enumerate(sorted(timeframes, key=tf_rank)):
            if balance_scaling == "weighted":
                rank = tf_rank(tf)
                max_rank = tf_rank(timeframes[-1]) if timeframes else 1
                weight = 0.5 + 0.5 * (rank / (max_rank + 1))
                ptb = target_balance * weight
            else:
                ptb = target_balance

            phantom = PhantomBot(
                parent_bot_id=parent_bot_id,
                phantom_id=f"{parent_bot_id}_phantom_{tf}",
                timeframe=tf,
                target_balance=ptb,
                read_candles=read_candles,
                symbol=symbol,
                coordinator=self.coordinator,
                ta_weights=ta_weights,
                # Inherit the coordinator's bus; None falls back to the global.
                bus=getattr(self.coordinator, "_bus", None),
                settings=settings,
            )
            self.coordinator.register_phantom(phantom)
            phantoms.append(phantom)

        self._sets[parent_bot_id] = phantoms
        return phantoms

    async def start_all(self, parent_bot_id: str) -> None:
        for phantom in self._sets.get(parent_bot_id, []):
            await phantom.start()

    async def stop_all(self, parent_bot_id: str) -> None:
        for phantom in self._sets.get(parent_bot_id, []):
            await phantom.stop()

    def get_phantoms(self, parent_bot_id: str) -> list[PhantomBot]:
        return self._sets.get(parent_bot_id, [])

    def remove_set(self, parent_bot_id: str) -> None:
        for phantom in self._sets.pop(parent_bot_id, []):
            self.coordinator.unregister_phantom(phantom.phantom_id)
