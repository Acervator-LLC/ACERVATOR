"""The Simulator's emitter network, ``RunEmitter``, and its one set of logs, ``RunLogs``.

``held_run`` holds one run's name and clock over the copy's log root, where the
copy's ``LogManager`` and signal sink write Live's logs with each line naming the
run, and the Simulator's own lines go under ``SIMULATOR_DIR``.
``RunEmitter`` is the run context each runner emits Live's topics through,
each row while the run's clock reads the row's candle. ``scrum_fixture``,
``fold_fixture``, ``tranche_snapshot`` and ``compounding_snapshot`` spell the
shapes ``ScrummingBot`` writes at fire time, and ``fill_line`` is Live's fill
message for one ``SimTrade``.
"""

from __future__ import annotations

import logging
import threading
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Iterator, Optional, Sequence

from .clone.core.emit_contracts import FILL_TOPIC
from .validation import iso_stamp

if TYPE_CHECKING:
    from ..core.emit_contracts import EmitContract
    from ..core.signal_contract import SignalSink
    from ..trading.gate_chain import GateContext
    from .back_test import SimPosition, SimTrade
    from .clone.core.event_bus import EventBus
    from .fleet_source import SimBot

GATE_TOPIC = "bot.gate_decision"
TRADE_TOPIC = FILL_TOPIC
VOTING_TOPIC = "bot.voting_panel_snapshot"
BOT_LOG_TOPIC = "bot.log"

#: The topics ``CONTRACTS`` declares among the four the Simulator emits.
SIM_TOPICS = (TRADE_TOPIC, GATE_TOPIC)

#: The subfolder of the copy's log root holding the Simulator's own logs, beside Live's.
SIMULATOR_DIR = "simulator"
#: The Simulator's own log, under ``SIMULATOR_DIR``.
RUN_LOG_FILE = "run.log"
#: The logger whose records ``held_run`` writes to ``RUN_LOG_FILE``, not ``system.log``.
SIMULATOR_LOGGER = "acervator.simulator"
#: The logger the copy's ``LogManager`` writes to the copy's ``system.log``.
SYSTEM_LOGGER = "acervator"
#: Live's ``system.log`` line, which each ``RUN_LOG_FILE`` line takes.
RUN_LINE_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"
#: The Trading Gate Activity line ``run_job`` writes at each run's start.
LOGS_LINE_FORMAT = "{run} logs: {path}, each line naming run {name}"
MS_PER_S = 1000

#: The mode each run's name opens with.
VALIDATION = "validation"
BACK_TEST = "back_test"
PORTFOLIO_BATTERY = "portfolio_battery"
#: The ``strftime`` format ``utc_stamp`` writes.
STAMP_FORMAT = "%Y%m%dT%H%M%S%fZ"


def utc_stamp(moment: Optional[datetime] = None) -> str:
    """``moment`` in UTC as ``STAMP_FORMAT``; now when None."""
    when = moment if moment is not None else datetime.now(timezone.utc)
    return when.astimezone(timezone.utc).strftime(STAMP_FORMAT)


def safe_name(text: object) -> str:
    """``text`` with every character outside letters, digits, dot, dash and
    underscore replaced by a dash."""
    return (
        "".join(ch if ch.isalnum() or ch in "._-" else "-" for ch in str(text or ""))
        or "none"
    )


def new_run_id(mode: str) -> str:
    """The held run's ``run_name`` while a run is held, else
    ``<mode>-<utc_stamp()>``, taken when a run starts, before its first row."""
    from .clone.bubble import run_name

    held = run_name()
    return held if held is not None else f"{safe_name(mode)}-{utc_stamp()}"


SCRUM_SIDE = "sell"
FOLD_SIDE = "buy"
SCRUM_ACTION = "SCRUM"
FOLD_ACTION = "FOLD"

#: Live's ``SELL FILLED`` and ``BUY FILLED`` bot line, the dollars as
#: ``_execute_sell`` prints them, without the window's ``[asset/id]`` prefix.
FILL_LINE_FORMAT = (
    "{word}: {units:.6f} {asset} @ ${price:.8f} ({usd_word} ${usd:.5f}, fee ${fee:.5f})"
)
SCRUM_FILL_WORD = "SELL FILLED"
FOLD_FILL_WORD = "BUY FILLED"
SCRUM_USD_WORD = "gross"
FOLD_USD_WORD = "spent"

#: ``_on_bot_log_bus`` writes ``symbol`` and ``message`` only, so a
#: diagnostics row names its run and candle inside the message.
BOT_LINE_FORMAT = "{message} (run {run_id}, candle {candle_at})"

#: The sim signal sink's file under ``get_sim_dir``: ``sim/signals/session.jsonl``.
SIGNALS_DIR = "signals"
SIGNALS_FILE = "session.jsonl"

#: The run name the replay layer's tablet retrieval routes under.
RETRIEVAL_RUN = "retrieval"

#: The row ``routed_run`` writes into the sim signal sink at each block's end.
SINK_ROUTED_SIGNAL = "sim.sink.routed"

#: The Trading Gate Activity line ``routed_run`` writes at each block's start.
SINK_LINE_FORMAT = "{run} signals: {path}"

_SIGNAL_SINK: Optional[SignalSink] = None
_SIGNAL_SINK_LOCK = threading.Lock()


def sim_signal_sink() -> SignalSink:
    """The one ``SignalSink`` per process at ``SIGNALS_FILE`` under
    ``SIGNALS_DIR`` of ``get_sim_dir``, built as ``install_process_sink``
    builds the process sink and opened on the first call."""
    from ..core.log_paths import get_sim_dir
    from ..core.signal_contract import PROCESS_SINK_FLUSH_EVERY, SignalSink

    global _SIGNAL_SINK
    with _SIGNAL_SINK_LOCK:
        if _SIGNAL_SINK is None:
            sink = SignalSink(flush_every=PROCESS_SINK_FLUSH_EVERY)
            sink.path = get_sim_dir() / SIGNALS_DIR / SIGNALS_FILE
            _SIGNAL_SINK = sink
        return _SIGNAL_SINK


@contextmanager
def routed_run(run: str, line: Callable[[str], None]) -> Iterator[SignalSink]:
    """Route the calling thread's emits to ``sim_signal_sink`` for the block,
    hand ``line`` the ``SINK_LINE_FORMAT`` line on entry, and on exit unroute,
    write ``SINK_ROUTED_SIGNAL`` into that sink and flush it."""
    from ..core.signal_contract import get_sink, route_thread, unroute_thread

    sink = sim_signal_sink()
    thread = threading.get_ident()
    rows_before = int(sink.health()["emitted"])
    route_thread(sink)
    try:
        line(SINK_LINE_FORMAT.format(run=run, path=sink.path))
        yield sink
    finally:
        routed = get_sink() is sink
        unroute_thread()
        restored = get_sink() is not sink
        sink.emit(
            SINK_ROUTED_SIGNAL,
            actual={
                "thread": thread,
                "run": run,
                "path": str(sink.path),
                "routed": routed,
                "restored": restored,
                "rows": int(sink.health()["emitted"]) - rows_before,
            },
            expected={"routed": True, "restored": True},
            ok=routed and restored,
            module=__name__,
        )
        sink.flush()


@dataclass(frozen=True)
class RunLogs:
    """The Simulator's logs while one run is held: ``root`` holds Live's logs and
    ``SIMULATOR_DIR``, ``sink`` is the copy's signal sink, and ``marks`` is
    ``file_marks`` of ``root`` at the run's start."""

    root: Path
    sink: Any
    marks: dict


_RUN_LOGS: list[RunLogs] = []


def run_logs() -> Optional[RunLogs]:
    """The ``RunLogs`` ``held_run`` holds, None while no run is held."""
    return _RUN_LOGS[-1] if _RUN_LOGS else None


def file_marks(root: Path) -> dict[str, tuple[int, int]]:
    """Each file under ``root`` outside ``SIMULATOR_DIR``, keyed by its path in
    ``root``, with its size and its modification time in nanoseconds."""
    marks: dict[str, tuple[int, int]] = {}
    for one in sorted(root.rglob("*")):
        place = one.relative_to(root)
        if place.parts[0] == SIMULATOR_DIR or not one.is_file():
            continue
        held = one.stat()
        marks[place.as_posix()] = (held.st_size, held.st_mtime_ns)
    return marks


@contextmanager
def held_run(
    name: str,
    bus: Any,
    symbol_of: Callable[[str], str],
    start_s: Optional[float] = None,
) -> Iterator[RunLogs]:
    """Hold the run's name ``name`` and its clock at ``start_s``, or at
    ``time.time()`` when it is None, attach the copy's ``LogManager`` to ``bus``
    with ``symbol_of``, install the copy's signal sink, and write
    ``SIMULATOR_LOGGER`` records to ``RUN_LOG_FILE`` under ``SIMULATOR_DIR`` of
    the copy's log root at the system log's sizes. On exit, flush the sink and
    close every handler the block opened."""
    from .clone.bubble import RunClock, RunNamedFormatter, held_clock, held_run_name
    from .clone.core.log_paths import get_log_root
    from .clone.core.logging_engine import (
        SYSTEM_LOG_BACKUP_COUNT,
        SYSTEM_LOG_MAX_BYTES,
        LogManager,
        SizeBoundedFileHandler,
    )
    from .clone.core.signal_contract import install_process_sink, set_sink

    system = logging.getLogger(SYSTEM_LOGGER)
    simulator = logging.getLogger(SIMULATOR_LOGGER)
    clock = RunClock(time.time() if start_s is None else start_s)
    with held_run_name(name), held_clock(clock):
        root = get_log_root()
        marks = file_marks(root)
        own = root / SIMULATOR_DIR
        own.mkdir(exist_ok=True)
        before = list(system.handlers)
        manager = LogManager()
        opened = [one for one in system.handlers if one not in before]
        manager.set_symbol_resolver(symbol_of)
        manager.attach_to_bus(bus)
        sink = install_process_sink()
        own_log = SizeBoundedFileHandler(
            own / RUN_LOG_FILE,
            maxBytes=SYSTEM_LOG_MAX_BYTES,
            backupCount=SYSTEM_LOG_BACKUP_COUNT,
            encoding="utf-8",
            errors="replace",
        )
        own_log.setFormatter(RunNamedFormatter(RUN_LINE_FORMAT))
        simulator.addHandler(own_log)
        simulator.propagate = False
        logs = RunLogs(root, sink, marks)
        _RUN_LOGS.append(logs)
        try:
            yield logs
        finally:
            _RUN_LOGS.remove(logs)
            simulator.propagate = True
            simulator.removeHandler(own_log)
            own_log.close()
            if sink is not None:
                sink.flush()
            set_sink(None)
            for one in opened:
                system.removeHandler(one)
                one.close()


def run_log_paths() -> dict[str, str]:
    """Each file under ``run_logs().root`` whose ``file_marks`` entry the held run
    added or changed, keyed by its path in the root, read after the run's signal
    sink flushes; empty while no run is held."""
    held = run_logs()
    if held is None:
        return {}
    if held.sink is not None:
        held.sink.flush()
    return {
        place: str(held.root / place)
        for place, mark in file_marks(held.root).items()
        if held.marks.get(place) != mark
    }


def new_sim_bus() -> EventBus:
    """A private copy ``EventBus`` for one run, never ``get_event_bus``."""
    from .clone.core.event_bus import EventBus

    return EventBus()


def sim_contracts() -> tuple[EmitContract, ...]:
    """The ``CONTRACTS`` entries whose topic is in ``SIM_TOPICS``."""
    from ..core.emit_contracts import CONTRACTS

    return tuple(one for one in CONTRACTS if one.topic in SIM_TOPICS)


def sim_asset_class(symbol: str, exchange_id: str) -> str:
    """The sector ``portfolios.asset_class`` answers for one sim market.

    A market it answers None for takes the copy's ``default_gate_sector``,
    the same fallback ``migrate_legacy_gate_logs`` files an unlabelled
    record under.
    """
    from .clone.core.logging_engine import default_gate_sector
    from .portfolios import asset_class

    return str(asset_class(symbol, exchange_id) or "") or default_gate_sector()


def fill_line(trade: SimTrade) -> str:
    """``FILL_LINE_FORMAT`` over one ``SimTrade``: ``SCRUM_FILL_WORD`` and
    ``SCRUM_USD_WORD`` for a scrum, the fold words otherwise."""
    from .back_test import SCRUM

    asset = str(trade.symbol).split("/")[0]
    is_scrum = trade.side == SCRUM
    return FILL_LINE_FORMAT.format(
        word=SCRUM_FILL_WORD if is_scrum else FOLD_FILL_WORD,
        units=float(trade.units),
        asset=asset,
        price=float(trade.price),
        usd_word=SCRUM_USD_WORD if is_scrum else FOLD_USD_WORD,
        usd=float(trade.usd),
        fee=float(trade.fee_usd),
    )


def _landing(reading: Any) -> dict:
    """The three ``landing_strip`` keys both fixtures carry, off ``reading``."""
    return {
        "landing_strip": bool(getattr(reading, "landing_strip", False)),
        "landing_strip_side": str(getattr(reading, "landing_strip_side", "") or ""),
        "landing_strip_candles": int(getattr(reading, "landing_strip_candles", 0) or 0),
    }


def scrum_fixture(
    context: GateContext,
    reading: Any = None,
    overrides_applied: Sequence[str] = (),
) -> dict:
    """The ``scrum_fixture`` keys ``ScrummingBot.tick`` writes, read off
    ``context`` and ``reading``, with each refusal an override replaced."""
    from ..trading.gate_chain import OVERRIDES_APPLIED_KEY

    return {
        OVERRIDES_APPLIED_KEY: [str(one) for one in overrides_applied],
        "delta": float(context.delta),
        "below_interval": bool(context.below_interval),
        "ticker_last": float(context.ticker_last),
        "bb_pos": float(context.bb_pos),
        **_landing(reading),
        "bb_upper_dt": float(context.bb_upper_dt),
        "bb_lower_dt": float(context.bb_lower_dt),
        "is_bullish": bool(context.is_bullish),
        "trend_hold": bool(context.trend_hold),
        "eff_direction": str(context.eff_direction_name or ""),
        "trend_strength": float(context.trend_strength),
        "scrum_ok": bool(context.scrum_ok),
        "target_fires": bool(context.target_fires),
        "bb_above_upper_dt": bool(context.bb_above_upper_dt),
        "bb_upper_zone": bool(context.bb_upper_zone),
        "zone_deeper": bool(context.zone_deeper),
        "cb_blocks_scrum": bool(context.cb_blocks_scrum),
        "htf_bias_dir": context.htf_bias_name,
        "htf_blocks_scrum": bool(context.htf_blocks_scrum),
        "flag_require_ta_bullish": bool(context.flag_require_ta_bullish),
        "flag_hold_in_uptrend": bool(context.flag_hold_in_uptrend),
        "flag_defer_to_htf": bool(context.flag_defer_to_htf),
        "eff_is_bullish": bool(context.eff_is_bullish),
        "eff_trend_hold": bool(context.eff_trend_hold),
        "eff_htf_blocks": bool(context.eff_htf_blocks_scrum),
        "hyst_ok_scrum_side": bool(context.hyst_ok_scrum_side),
        "hyst_armed_scrum_side": bool(context.hyst_armed_scrum_side),
        "hyst_ref_scrum_side": float(context.hyst_ref_scrum_side),
    }


def fold_fixture(
    context: GateContext,
    reading: Any = None,
    overrides_applied: Sequence[str] = (),
) -> dict:
    """The ``fold_fixture`` keys ``ScrummingBot.tick`` writes, read off
    ``context`` and ``reading``, with each refusal an override replaced."""
    from ..trading.gate_chain import OVERRIDES_APPLIED_KEY

    return {
        OVERRIDES_APPLIED_KEY: [str(one) for one in overrides_applied],
        **_landing(reading),
        "is_bearish": bool(context.is_bearish),
        "eff_direction": str(context.eff_direction_name or ""),
        "fold_ok_midline": bool(context.fold_ok_midline),
        "mem253_at_ceiling": bool(context.mem253_at_ceiling),
        "mem253_smart_ceiling_usd": float(context.mem253_smart_ceiling_usd),
        "mem253_current_pos": float(context.mem253_current_pos),
        "bb_below_lower_dt": bool(context.bb_below_lower_dt),
        "bb_lower_zone": bool(context.bb_lower_zone),
        "zone_deeper": bool(context.zone_deeper),
        "cb_blocks_fold": bool(context.cb_blocks_fold),
        "htf_blocks_fold": bool(context.htf_blocks_fold),
        "flag_fold_require_ta_bearish": bool(context.flag_fold_require_ta_bearish),
        "flag_fold_defer_to_htf": bool(context.flag_fold_defer_to_htf),
        "eff_is_bearish": bool(context.eff_is_bearish),
        "eff_htf_blocks_fold": bool(context.eff_htf_blocks_fold),
        "hyst_ok_fold_side": bool(context.hyst_ok_fold_side),
        "hyst_armed_fold_side": bool(context.hyst_armed_fold_side),
        "hyst_ref_fold_side": float(context.hyst_ref_fold_side),
    }


def tranche_snapshot(position: Optional[SimPosition]) -> dict:
    """The ``_tranche_snapshot`` keys over ``position.fold_tranches``; a walk
    holds no stack, so the stack figures read zero."""
    from ..trading.tranche_budget import tranche_budget

    fold = list(position.fold_tranches) if position is not None else []
    budget = tranche_budget(fold, [], 1.0)
    refs = [
        float(one.get("ref", 0) or 0)
        for one in fold
        if float(one.get("ref", 0) or 0) > 0
    ]
    return {
        "fold_count": len(fold),
        "fold_total_usd": (
            None if budget.fold_usd is None else round(budget.fold_usd, 6)
        ),
        "fold_total_units": round(
            sum((float(one.get("units", 0) or 0) for one in fold), 0.0), 8
        ),
        "fold_ref_min": round(min(refs), 8) if refs else 0.0,
        "fold_ref_max": round(max(refs), 8) if refs else 0.0,
        "stack_count": 0,
        "stack_total_usd": budget.stack_usd,
        "stack_price_min": 0.0,
        "stack_price_max": 0.0,
    }


def compounding_snapshot(bot: SimBot, position: Optional[SimPosition]) -> dict:
    """The ``_compounding_snapshot`` keys for ``bot``: the anchor is the
    target, and ``fold_cycle_cap_consumed`` is ``position.cycle_cap_consumed_usd``."""
    target = float(bot.target_usd or 0.0)
    growth_pct = float(bot.max_target_growth_pct or 0.0)
    consumed = float(position.cycle_cap_consumed_usd) if position is not None else 0.0
    return {
        "target_balance": round(target, 6),
        "anchor_target_balance": round(target, 6),
        "accrued_growth_usd": 0.0,
        "max_target_growth_pct": growth_pct,
        "cycle_growth_budget_usd": round(target * growth_pct / 100.0, 6),
        "fold_cycle_cap_consumed": round(consumed, 6),
        "profit_folding_active": False,
    }


class RunEmitter:
    """One run's emitter over ``bus``: every row carries ``run_id`` and
    ``mode``, ``emitted`` counts each topic, and ``close`` reads the
    ``EmitObserver`` subscribed to ``sim_contracts`` for the run."""

    def __init__(self, bus: Optional[EventBus], run_id: str, mode: str) -> None:
        from ..core.emit_contracts import EmitObserver

        self.bus = bus
        self.run_id = str(run_id)
        self.mode = str(mode)
        self.emitted: dict[str, int] = {}
        self._observer = EmitObserver(contracts=sim_contracts())
        self._unsubscribe: list = []
        self._read: Optional[dict] = None
        self._held_ms = 0
        self._held_clocks: list = []
        if bus is not None:
            for contract in sim_contracts():
                self._unsubscribe.append(
                    bus.subscribe(contract.topic, self._observe_as(contract.topic))
                )

    def _observe_as(self, topic: str) -> Callable[[Any], None]:
        """A subscriber handing ``event.data`` to ``EmitObserver.observe``
        under ``topic``."""

        def handler(event: Any) -> None:
            self._observer.observe(topic, getattr(event, "data", None) or {})

        return handler

    @property
    def live(self) -> bool:
        """True while ``bus`` is held and ``close`` has not run."""
        return self.bus is not None and self._read is None

    def stamp(self, candle_ts_ms: int) -> dict:
        """The four keys every row adds: ``run_id``, ``mode``,
        ``candle_ts_ms`` and ``candle_at``."""
        return {
            "run_id": self.run_id,
            "mode": self.mode,
            "candle_ts_ms": int(candle_ts_ms),
            "candle_at": iso_stamp(candle_ts_ms),
        }

    def _hold_moment(self, moment_ms: int) -> None:
        """Hold the run's clock at ``moment_ms`` until another moment is held,
        so each line between two rows reads the newest candle."""
        from .clone.bubble import RunClock, held_clock

        if moment_ms == self._held_ms:
            return
        self._release_clock()
        self._held_ms = moment_ms
        holding = held_clock(RunClock(moment_ms / MS_PER_S))
        holding.__enter__()
        self._held_clocks.append(holding)

    def _release_clock(self) -> None:
        """Stop holding each clock ``_hold_moment`` holds."""
        while self._held_clocks:
            self._held_clocks.pop().__exit__(None, None, None)
        self._held_ms = 0

    def _send(self, topic: str, moment_ms: int, **fields: Any) -> None:
        """Emit ``topic`` with ``fields`` on ``bus``; a ``moment_ms`` above
        zero is a candle's time, which ``_hold_moment`` holds the run's clock at."""
        if not self.live:
            return
        self.emitted[topic] = self.emitted.get(topic, 0) + 1
        if moment_ms > 0:
            self._hold_moment(moment_ms)
        self.bus.emit(topic, **fields)

    def gate_decision(
        self,
        bot: SimBot,
        context: GateContext,
        armed: dict,
        candle_ts_ms: int,
        *,
        reading: Any = None,
        position: Optional[SimPosition] = None,
        tick: int = 0,
        trade_action: str = "",
        side: str = "",
        extra: Optional[dict] = None,
    ) -> None:
        """Emit ``GATE_TOPIC`` for ``bot`` with the fields
        ``_emit_gate_decision_at_fire`` puts in the event, the fixtures read
        off ``context`` and ``reading``, ``evaluated_at_tick`` as ``tick``, and
        ``extra`` merged beside them.

        ``asset_class`` comes from ``sim_asset_class``, so a sim decision is
        filed under the sector its live twin is filed under."""
        self._send(
            GATE_TOPIC,
            candle_ts_ms,
            bot_id=bot.bot_id,
            exchange=bot.exchange_id,
            asset_class=sim_asset_class(bot.symbol, bot.exchange_id),
            symbol=bot.symbol,
            side=str(side or "").upper(),
            trade_action=str(trade_action or ""),
            scrum_armed=bool(armed.get("scrum_armed", False)),
            fold_armed=bool(armed.get("fold_armed", False)),
            scrum_blockers=list(armed.get("scrum_blockers") or []),
            fold_blockers=list(armed.get("fold_blockers") or []),
            evaluated_at_tick=int(tick),
            scrum_fixture=scrum_fixture(
                context, reading, armed.get("scrum_overrides_applied") or []
            ),
            fold_fixture=fold_fixture(
                context, reading, armed.get("fold_overrides_applied") or []
            ),
            tranche_snapshot=tranche_snapshot(position),
            compounding_snapshot=compounding_snapshot(bot, position),
            **self.stamp(candle_ts_ms),
            **(extra or {}),
        )

    def trade_filled(self, trade: SimTrade, exchange: str = "") -> None:
        """Emit ``TRADE_TOPIC`` for ``trade`` on ``exchange`` as the ``SettledFill`` a
        live scrum or fold announces, with the run's ``stamp`` beside it.

        ``usd`` is a scrum's proceeds after ``fee_usd``, or a fold's spend."""
        from ..core.emit_contracts import FILL_BUY, FILL_SELL, SettledFill
        from ..trading.scrumming.sizing import sale_proceeds_usd
        from .back_test import SCRUM

        is_scrum = trade.side == SCRUM
        fill = SettledFill(
            bot_id=str(trade.bot_id),
            side=FILL_SELL if is_scrum else FILL_BUY,
            type=SCRUM_ACTION if is_scrum else FOLD_ACTION,
            amount=float(trade.units),
            price=float(trade.price),
            usd=(
                sale_proceeds_usd(float(trade.usd), float(trade.fee_usd))
                if is_scrum
                else float(trade.usd)
            ),
            profit=0.0,
            operator_initiated=False,
            symbol=str(trade.symbol),
            exchange=str(exchange or ""),
            fee_usd=float(trade.fee_usd),
        )
        self._send(
            TRADE_TOPIC, trade.ts_ms, **fill.payload(), **self.stamp(trade.ts_ms)
        )

    def voting_snapshot(
        self,
        bot: SimBot,
        summary: Any,
        candle_ts_ms: int,
        trade_action: str = "",
        side: str = "",
    ) -> None:
        """Emit ``VOTING_TOPIC`` for ``bot`` with ``summary`` as
        ``_emit_voting_panel_snapshot_at_fire`` puts it: ``asdict`` of the
        ``VotingSummary``, or ``{}`` when it is None.

        Each signal's ``timestamp`` reads ``candle_ts_ms`` in seconds, the run's clock.
        """
        panel: dict = {}
        if summary is not None:
            panel = asdict(summary)
            for signal in panel.get("signals") or []:
                if candle_ts_ms > 0 and isinstance(signal, dict):
                    signal["timestamp"] = candle_ts_ms / MS_PER_S
        self._send(
            VOTING_TOPIC,
            candle_ts_ms,
            bot_id=bot.bot_id,
            exchange=bot.exchange_id,
            symbol=bot.symbol,
            side=str(side or "").upper(),
            trade_action=str(trade_action or ""),
            panel=panel,
            **self.stamp(candle_ts_ms),
        )

    def bot_line(self, bot_id: str, message: str, candle_ts_ms: int = 0) -> None:
        """Emit ``BOT_LOG_TOPIC`` for ``bot_id`` with ``message`` under
        ``BOT_LINE_FORMAT``."""
        self._send(
            BOT_LOG_TOPIC,
            candle_ts_ms,
            bot_id=str(bot_id),
            message=BOT_LINE_FORMAT.format(
                message=message,
                run_id=self.run_id,
                candle_at=iso_stamp(candle_ts_ms) or "none",
            ),
        )

    def close(self) -> dict:
        """Finish the ``EmitObserver``, remove its subscriptions, stop holding
        the run's clock and answer ``to_dict`` with ``emitted`` beside it; a
        second call answers the same."""
        if self._read is not None:
            return self._read
        self._release_clock()
        for remove in self._unsubscribe:
            remove()
        self._unsubscribe = []
        self._observer.finish()
        self._read = {
            "emitted": dict(self.emitted),
            "observer": self._observer.to_dict(),
        }
        return self._read


__all__ = [
    "BACK_TEST",
    "BOT_LINE_FORMAT",
    "BOT_LOG_TOPIC",
    "FILL_LINE_FORMAT",
    "FOLD_ACTION",
    "FOLD_FILL_WORD",
    "FOLD_SIDE",
    "FOLD_USD_WORD",
    "GATE_TOPIC",
    "LOGS_LINE_FORMAT",
    "PORTFOLIO_BATTERY",
    "RETRIEVAL_RUN",
    "RUN_LINE_FORMAT",
    "RUN_LOG_FILE",
    "SCRUM_ACTION",
    "SCRUM_FILL_WORD",
    "SCRUM_SIDE",
    "SCRUM_USD_WORD",
    "SIGNALS_DIR",
    "SIGNALS_FILE",
    "SIMULATOR_DIR",
    "SIMULATOR_LOGGER",
    "SIM_TOPICS",
    "SINK_LINE_FORMAT",
    "SINK_ROUTED_SIGNAL",
    "STAMP_FORMAT",
    "SYSTEM_LOGGER",
    "TRADE_TOPIC",
    "VALIDATION",
    "VOTING_TOPIC",
    "RunEmitter",
    "RunLogs",
    "compounding_snapshot",
    "file_marks",
    "fill_line",
    "fold_fixture",
    "held_run",
    "new_run_id",
    "new_sim_bus",
    "routed_run",
    "run_log_paths",
    "run_logs",
    "safe_name",
    "scrum_fixture",
    "sim_contracts",
    "sim_asset_class",
    "sim_signal_sink",
    "tranche_snapshot",
    "utc_stamp",
]
