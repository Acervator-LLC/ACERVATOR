"""Live's own Scrumming bots over the Stone Tablets, together in Live's BotManager: the run's clock, its event loop, its own objects and its logs."""

from __future__ import annotations

import asyncio
import logging
import selectors
import threading
import time
from bisect import bisect_right
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Callable, Iterator, Optional, Sequence

from ..core.log_paths import get_sim_dir
from ..core.logging_engine import (
    SYSTEM_LOG_BACKUP_COUNT,
    SYSTEM_LOG_MAX_BYTES,
    SizeBoundedFileHandler,
)
from ..core.notifications import NotificationManager
from ..core.sim_run import current_run, entered
from ..exchange.api_access import venue_class
from ..exchange.base import OrderSide
from ..exchange.fleet_clock import FleetClock
from ..exchange.history_store import HistoryStore
from ..exchange.idempotency import IdempotencyLayer
from ..exchange.market_pairs_scout import MarketPairsScout
from ..trading.bot_container import BotManager
from ..trading.candle_feed import READ_CANDLES
from ..trading.capital_reservation import CapitalReservationRegistry
from ..trading.otd_math import trading_fee_pct_from_config
from ..trading.scrumming.sizing import (
    RULE_SOURCE_CITED,
    RULE_SOURCE_RECORDED,
    quote_rate,
    recorded_size_rules,
)
from ..trading.scrumming_bot import ScrummingBot
from ..trading.smart_wire import CARRY_KEY
from ..trading.stone_tablets.registry import (
    READ_TIMEFRAMES,
    StoneTabletsRegistry,
    _rollup,
    stored_timeframe,
)
from ..trading.stone_tablets.registry import step_ms as candle_ms
from ..trading.ta_engine import weights_in_force
from ..trading.wallet_reservations import WalletReservations
from .back_test import (
    BACK_TESTED,
    BOT_OUTCOMES,
    FOLD,
    FUNDED_BY_PROCEEDS,
    NO_TABLET,
    RUNNING_STATE,
    SCRUM,
    SHORT_TABLET,
    SNAPSHOT_END,
    SNAPSHOT_FILL,
    SNAPSHOT_START,
    SNAPSHOT_TICK,
    STOPPED_STATE,
    UNCITED_RULE,
    BotResult,
    BotStatsSnapshot,
    SimTrade,
    TradeSink,
    bot_timeframe,
    cited_rule_for,
    emit_stats,
    missing_pairs,
    no_tablet_line,
    rule_source_line,
    run_budget_usd,
    sim_scrum_excess_usd,
    stored_entries,
    tablet_key_of,
    uncited_rule_line,
    unserved_text,
    variant_line,
    venue_rules_for,
    weighting_line,
)
from .fleet_source import WIRE_LEDGERS_KEY, WIRES_KEY
from .sim_bus import RunEmitter, new_sim_bus
from .tablet_venue import TabletAccount, TabletVenue
from .validation import candle_interval_ms, iso_stamp

logger = logging.getLogger("acervator.simulator.live_run")

MS_PER_S = 1000

#: Real seconds the run's event loop polls for when nothing is scheduled.
IDLE_POLL_S = 0.05

#: Closes between two progress lines: about 31 seconds apart at ``RUN_SECONDS_PER_THOUSAND``, 123.6 seconds per 1,000.
PROGRESS_EVERY_CLOSES = 250

#: The Simulator's folders and files a run writes under ``get_sim_dir``.
SIM_CONSOLE_DIR = "console"
SYSTEM_LOG_NAME = "system.log"
SIM_HISTORY_DIR = "history"
RESERVATION_STATE_NAME = "reservation_state.json"

#: Live's ``system.log`` line format, as ``LogManager`` sets it.
SYSTEM_LINE_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"

#: The ``bot.log`` line an alert becomes in a run, which sends none.
ALERT_KEPT_FORMAT = "ALERT NOT SENT, BACK TEST: {event}: {title}: {message}"

#: The Trading Gate Activity lines a run writes.
TOGETHER_LINE_FORMAT = (
    "The run ticks {bots} bot(s) together on one clock in Live's bot manager, "
    "over one account at each exchange: {exchanges}."
)
RUN_STARTED_LINE_FORMAT = (
    "Running {bot_id} ({symbol}) on {exchange_id} as Live's Scrumming bot: "
    "{files} file(s), {steps:,} close(s) of the tablet's {native} candles from "
    "{start_at}, the first after {read} closed {timeframe} candles."
)
RUN_OPENED_LINE_FORMAT = (
    "{bot_id}: the {exchange_id} account takes in {units:.8f} {asset}, worth the "
    "Target Balance of ${target:,.2f} at the {open_at} close of ${price:.8f}, "
    "and ${cash:,.2f} of cash."
)
RUN_PROGRESS_LINE_FORMAT = (
    "{bot_id}: close {step:,} of {steps:,} ({candle_at}), {checks:,} check(s), "
    "{sells} sale(s), {buys} buy(s), {seconds:.1f} s of the run's time."
)
RUN_ENDED_LINE_FORMAT = (
    "{bot_id} ran as Live's Scrumming bot: {checks:,} check(s) over {steps:,} "
    "close(s), {seconds:.1f} s of the run's time; {sells} sale(s), {buys} buy(s)."
)
SHORT_RUN_LINE_FORMAT = (
    "{bot_id}: the Stone Tablet builds {candles} {timeframe} candles, under "
    "the {read} a Live read asks for; nothing ran."
)
WIRES_HELD_LINE_FORMAT = (
    "The run's bot manager holds {wires} Smart Wire(s) of the sim fleet file, each "
    "carrying nothing at the start; each sale sends each wire its share of that "
    "sale's Profit."
)

#: The error a run raises where an opening bot waits on no block when its close lands.
UNPARKED_FORMAT = (
    "Back Test stopped at the {close} close: bot(s) {bots} did not wait on the "
    "run's block clock before that close landed, so a running bot could read the "
    "account first."
)


def seconds_of(ms: float) -> float:
    """``ms`` milliseconds in seconds."""
    return ms / MS_PER_S


class RunClock:
    """The run's clock: ``origin_s`` epoch seconds plus ``elapsed_s``, moved only forward."""

    def __init__(self, start_s: float) -> None:
        self.origin_s = float(start_s)
        self.elapsed_s = 0.0

    @property
    def now_s(self) -> float:
        """The run's clock in epoch seconds, ``origin_s`` plus ``elapsed_s``."""
        return self.origin_s + self.elapsed_s

    def advance(self, seconds: float) -> None:
        """Move ``elapsed_s`` forward by ``seconds`` when it is positive."""
        if seconds > 0.0:
            self.elapsed_s += float(seconds)


class RunSelector(selectors.BaseSelector):
    """A selector that moves ``clock`` by each wait it is asked for, and never waits on the wall clock."""

    def __init__(self, clock: RunClock) -> None:
        self._clock = clock
        self._inner = selectors.DefaultSelector()

    def register(self, fileobj: Any, events: int, data: Any = None) -> Any:
        return self._inner.register(fileobj, events, data)

    def unregister(self, fileobj: Any) -> Any:
        return self._inner.unregister(fileobj)

    def modify(self, fileobj: Any, events: int, data: Any = None) -> Any:
        return self._inner.modify(fileobj, events, data)

    def select(self, timeout: Optional[float] = None) -> list:
        if timeout is None:
            return self._inner.select(IDLE_POLL_S)
        self._clock.advance(timeout)
        return self._inner.select(0)

    def get_map(self) -> Any:
        return self._inner.get_map()

    def close(self) -> None:
        self._inner.close()


class RunLoop(asyncio.SelectorEventLoop):
    """An event loop timed by ``clock.elapsed_s``, so each Live sleep and timeout passes in run time."""

    def __init__(self, clock: RunClock) -> None:
        self._run_clock = clock
        super().__init__(RunSelector(clock))

    def time(self) -> float:
        return float(self._run_clock.elapsed_s)


@dataclass
class SimRun:
    """One run: its clock and the objects Live's process-wide accessors answer while it is current."""

    clock: RunClock
    event_bus: Any
    history_store: Any = None
    idempotency_layer: Any = None
    wallet_reservations: Any = None
    capital_registry: Any = None
    notification_manager: Any = None
    block_clock: Any = None
    chart_turns: dict = field(default_factory=dict)
    pairs_scout: Any = field(default_factory=MarketPairsScout)

    def iso_now(self) -> str:
        """The run's clock as an ISO time in UTC, the shape ``LogEntry`` stamps."""
        return datetime.fromtimestamp(self.clock.now_s, timezone.utc).isoformat()

    def day_now(self) -> str:
        """The run's clock as a UTC date, the name ``PnLCascade.record_daily`` files by."""
        return datetime.fromtimestamp(self.clock.now_s, timezone.utc).strftime(
            "%Y-%m-%d"
        )


class RunAlerts(NotificationManager):
    """Live's alert rules over a run's bots, each alert a ``bot.log`` line on the run's bus and none delivered."""

    def __init__(self, bus: Any) -> None:
        super().__init__()
        self._run_bus = bus

    def send(self, event: Any, title: str, message: str, force: bool = False) -> None:
        """Write one alert as a ``bot.log`` line naming no bot on the run's bus, and deliver nothing."""
        del force
        self._run_bus.emit(
            "bot.log",
            bot_id="",
            message=ALERT_KEPT_FORMAT.format(
                event=getattr(event, "value", event), title=title, message=message
            ),
        )


_WALL_CLOCK: Callable[[], float] = time.time


def run_time() -> float:
    """The current run's clock in epoch seconds, else the wall clock ``time.time`` reads."""
    run = current_run()
    if run is None:
        return _WALL_CLOCK()
    return float(run.clock.now_s)


@contextmanager
def clock_follows_runs() -> Iterator[None]:
    """``time.time`` answers ``run_time`` for the block, so each read inside a run takes its clock."""
    held = time.time
    setattr(time, "time", run_time)
    try:
        yield
    finally:
        setattr(time, "time", held)


class RunRecordGate(logging.Filter):
    """Pass a record where coming from a run, by ``current_run`` or from ``run_thread``, matches ``keep_runs``."""

    def __init__(self, keep_runs: bool, run_thread: int) -> None:
        super().__init__()
        self._keep_runs = keep_runs
        self._run_thread = run_thread

    def filter(self, record: logging.LogRecord) -> bool:
        in_run = current_run() is not None or record.thread == self._run_thread
        return in_run == self._keep_runs


class RunClockFormatter(logging.Formatter):
    """``SYSTEM_LINE_FORMAT`` with each time read off the current run's clock."""

    def formatTime(
        self, record: logging.LogRecord, datefmt: Optional[str] = None
    ) -> str:
        del datefmt
        run = current_run()
        moment_s = float(run.clock.now_s) if run is not None else record.created
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(moment_s))


@contextmanager
def run_lines_routed() -> Iterator[Any]:
    """Send each record a run or its thread makes to the Simulator's ``console/system.log``, and off Live's handlers."""
    path = get_sim_dir() / SIM_CONSOLE_DIR / SYSTEM_LOG_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = SizeBoundedFileHandler(
        path,
        maxBytes=SYSTEM_LOG_MAX_BYTES,
        backupCount=SYSTEM_LOG_BACKUP_COUNT,
        encoding="utf-8",
        errors="replace",
    )
    handler.setFormatter(RunClockFormatter(SYSTEM_LINE_FORMAT))
    run_thread = threading.get_ident()
    handler.addFilter(RunRecordGate(keep_runs=True, run_thread=run_thread))
    off_runs = RunRecordGate(keep_runs=False, run_thread=run_thread)
    owners = [logging.getLogger()]
    acervator = logging.getLogger("acervator")
    if not acervator.propagate:
        owners.append(acervator)
    guarded = [one for owner in owners for one in owner.handlers]
    for one in guarded:
        one.addFilter(off_runs)
    for owner in owners:
        owner.addHandler(handler)
    try:
        yield path
    finally:
        for owner in owners:
            owner.removeHandler(handler)
        for one in guarded:
            one.removeFilter(off_runs)
        handler.close()


def native_rows(registry: StoneTabletsRegistry, files: Sequence[Any], bot: Any) -> list:
    """Every row across ``files`` at the size ``bot``'s timeframe is stored at, in time order; none where unserved."""
    timeframe = bot_timeframe(bot)
    if not files or timeframe not in READ_TIMEFRAMES or unserved_text(bot):
        return []
    since = min(int(one.first_ts_ms) for one in files)
    until = max(int(one.last_ts_ms) for one in files)
    return registry.get_candles(
        bot.asset,
        since,
        until,
        timeframe=stored_timeframe(timeframe),
        exchange_id=bot.exchange_id,
    )


def candle_starts(rows: Sequence[Any], native: str, timeframe: str) -> list[int]:
    """The start of each ``timeframe`` candle ``rows`` of ``native`` build, through ``_rollup``."""
    native_ms = candle_ms(native)
    bucket_ms = candle_ms(timeframe)
    if bucket_ms == native_ms:
        return [int(row[0]) for row in rows]
    return [
        int(row[0]) for row in _rollup(list(rows), bucket_ms // native_ms, bucket_ms)
    ]


def first_close_ms(starts: Sequence[int], timeframe: str) -> Optional[int]:
    """The close of the ``READ_CANDLES``th candle of ``starts``, None where there are fewer."""
    if len(starts) < READ_CANDLES:
        return None
    return int(starts[READ_CANDLES - 1]) + candle_ms(timeframe)


def bot_snapshot(
    bot: Any, live: ScrummingBot, ts_ms: int, tick: int, event: str, state: str = ""
) -> BotStatsSnapshot:
    """One ``BotStatsSnapshot`` of ``live``, its figures the record ``get_full_state`` writes."""
    record = live.get_full_state()
    return BotStatsSnapshot(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        timeframe=bot_timeframe(bot),
        ts_ms=int(ts_ms),
        tick=int(tick),
        event=event,
        state=state,
        stats=dict(record.get("stats") or {}),
        scrumming_state=dict(record.get("scrumming_state") or {}),
        zone_count=live.zone_count,
        zone_state=live.zone_state,
    )


def fill_trade(
    bot: Any, fill: Any, rate: float, target_usd: float, rule_source: str
) -> SimTrade:
    """One venue fill as the ``SimTrade`` the tab marks: a sale as ``SCRUM``, a buy as ``FOLD``."""
    return SimTrade(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        side=SCRUM if fill.side == OrderSide.SELL else FOLD,
        ts_ms=int(round(float(fill.timestamp) * MS_PER_S)),
        price=float(fill.price),
        units=float(fill.amount),
        usd=float(fill.amount) * float(fill.price) * rate,
        fee_usd=float(fill.fee) * rate,
        timeframe=bot_timeframe(bot),
        target_usd_after=float(target_usd),
        rule_source=rule_source,
    )


@dataclass
class TabletBlocks(FleetClock):
    """The ``FleetClock`` ``venue_clock`` answers in a run: ``land`` wakes the checks of named bot tasks at a close."""

    admitted: Optional[set] = None

    async def next_block(self, after_s: float, attended: bool) -> float:
        """The landed block after ``after_s`` where this task is ``admitted``, else this task's wait for ``land``."""
        del attended
        task = asyncio.current_task()
        if self.landed_s > after_s and (self.admitted is None or task in self.admitted):
            self.checking += 1
            return self.landed_s
        waiter = asyncio.get_running_loop().create_future()
        self.waiters.append((task, waiter))
        return await waiter

    def land(self, block_s: float, tasks: Optional[set] = None) -> int:
        """Land ``block_s`` for the waits of ``tasks``, every wait where None, and answer how many woke."""
        self.landed_s = block_s
        self.admitted = tasks
        woken: list = []
        kept: list = []
        for task, waiter in self.waiters:
            if waiter.done():
                continue
            if tasks is None or task in tasks:
                woken.append(waiter)
            else:
                kept.append((task, waiter))
        self.waiters = kept
        for waiter in woken:
            waiter.set_result(block_s)
        self.checking = len(woken)
        self.settled = asyncio.Event()
        if not woken:
            self.settled.set()
        return len(woken)

    def unparked(self, tasks: set) -> set:
        """Each task of ``tasks`` that has not ended and waits for no landing."""
        parked = {task for task, waiter in self.waiters if not waiter.done()}
        return {task for task in tasks if not task.done() and task not in parked}

    def waiting(self, tasks: set) -> bool:
        """True where each task of ``tasks`` waits for a landing or has ended."""
        return not self.unparked(tasks)

    async def checks_done(self) -> None:
        """Wait, on no timer, until each check of the landed block is done."""
        if self.settled is not None:
            await self.settled.wait()


def _line(
    emitter: Optional[RunEmitter],
    say: Callable[[str], None],
    bot_id: str,
    line: str,
    ts_ms: int = 0,
) -> None:
    """Write ``line`` on the run's bus as ``bot_id``'s and on the Trading Gate Activity."""
    if emitter is not None:
        emitter.bot_line(bot_id, line, ts_ms)
    say(line)


@dataclass
class TabletRun:
    """One bot's tablet, ready to run: its rows, files, steps, rules and the price the venue opens at."""

    rows: list
    keys: tuple
    native: str
    timeframe: str
    steps_ms: list
    opening_ms: int
    open_price: float
    rules: Any
    class_name: str
    venue_name: str
    rule: str


def _prepared(
    bot: Any,
    entries: Sequence[Any],
    registry: StoneTabletsRegistry,
    emitter: Optional[RunEmitter],
    say: Callable[[str], None],
) -> tuple[Optional[TabletRun], Optional[BotResult]]:
    """``bot``'s ``TabletRun``, or the ``BotResult`` of a bot that runs nothing, with its line written."""
    class_name, venue_name, rule = cited_rule_for(bot.asset, bot.exchange_id)
    skipped = BotResult(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        tablet_key="",
        outcome=UNCITED_RULE,
        asset_class=class_name,
        venue=venue_name,
    )
    if rule is None:
        _line(emitter, say, bot.bot_id, uncited_rule_line(skipped))
        return None, skipped
    timeframe = bot_timeframe(bot)
    files = stored_entries(entries, bot.asset, bot.exchange_id, timeframe)
    rows = native_rows(registry, files, bot)
    if not rows:
        _line(emitter, say, bot.bot_id, no_tablet_line(bot, timeframe))
        return None, BotResult(
            bot_id=bot.bot_id,
            symbol=bot.symbol,
            tablet_key="",
            outcome=NO_TABLET,
            asset_class=class_name,
            venue=venue_name,
            unit_rule=rule,
            timeframe=timeframe,
        )
    native = stored_timeframe(timeframe)
    native_ms = candle_ms(native)
    starts = candle_starts(rows, native, timeframe)
    opening_ms = first_close_ms(starts, timeframe)
    steps_ms = (
        []
        if opening_ms is None
        else list(range(opening_ms, int(rows[-1][0]) + native_ms + 1, native_ms))
    )
    if opening_ms is None or not steps_ms:
        _line(
            emitter,
            say,
            bot.bot_id,
            SHORT_RUN_LINE_FORMAT.format(
                bot_id=bot.bot_id,
                candles=len(starts),
                timeframe=timeframe,
                read=READ_CANDLES,
            ),
        )
        return None, BotResult(
            bot_id=bot.bot_id,
            symbol=bot.symbol,
            tablet_key="",
            outcome=SHORT_TABLET,
            candles_read=len(starts),
            asset_class=class_name,
            venue=venue_name,
            unit_rule=rule,
            timeframe=timeframe,
        )
    ts_list = [int(row[0]) for row in rows]
    return (
        TabletRun(
            rows=rows,
            keys=tuple(tablet_key_of(one) for one in files),
            native=native,
            timeframe=timeframe,
            steps_ms=steps_ms,
            opening_ms=opening_ms,
            open_price=float(
                rows[bisect_right(ts_list, opening_ms - native_ms) - 1][4]
            ),
            rules=venue_rules_for(bot.asset, bot.exchange_id, bot.symbol),
            class_name=class_name,
            venue_name=venue_name,
            rule=rule,
        ),
        None,
    )


def opening_record(record: dict) -> dict:
    """``record`` with empty ``stats`` and ``scrumming_state``, the saved record a new bot carries."""
    return {**record, "stats": {}, "scrumming_state": {}}


def opening_wire(row: dict) -> dict:
    """``row`` with nothing under ``CARRY_KEY``, the carry a new wire starts with."""
    return {**row, CARRY_KEY: 0.0}


def opening_state(fleet: Sequence[FleetBot], wires: Any) -> dict:
    """``fleet``'s opening records, ``wires``' rows through ``opening_wire`` and no ledger row, keyed as the live fleet file keys them."""
    rows = [] if wires is None else list(wires.export_wires())
    return {
        "bots": {one.bot.bot_id: opening_record(one.record) for one in fleet},
        WIRES_KEY: [opening_wire(dict(row)) for row in rows],
        WIRE_LEDGERS_KEY: [],
    }


@dataclass
class RunTally:
    """What one bot's run counted at each check, read off Live's bot and the venue."""

    checks: int = 0
    evaluated: int = 0
    scrum_latched: int = 0
    fold_latched: int = 0
    fills_seen: int = 0
    start_units: float = 0.0
    seconds: float = 0.0
    bias_counts: dict = field(default_factory=dict)
    trades: list = field(default_factory=list)
    target_path: list = field(default_factory=list)


@dataclass
class FleetBot:
    """One bot of a run: its record, tablet, account, handle, Live's bot, its counts and its result."""

    bot: Any
    record: dict
    tablet: TabletRun
    account: Any = None
    venue: Any = None
    live: Any = None
    cash: float = 0.0
    tally: RunTally = field(default_factory=RunTally)
    checked: Optional[Callable[[int, int], None]] = None
    result: Optional[BotResult] = None


def _checker(
    one: FleetBot,
    emitter: Optional[RunEmitter],
    say: Callable[[str], None],
    on_trade: Optional[TradeSink],
) -> Callable[[int, int], None]:
    """The callback the run calls after each check: ``_last_gate_state`` counts, fills, snapshots and progress lines."""
    bot, live, venue, tablet, tally = (
        one.bot,
        one.live,
        one.venue,
        one.tablet,
        one.tally,
    )
    rule_source = (
        RULE_SOURCE_RECORDED if recorded_size_rules(tablet.rules) else RULE_SOURCE_CITED
    )

    def checked(step: int, step_ms: int) -> None:
        tally.checks += 1
        if tally.checks == 1:
            tally.start_units = float(live._current_holdings)
            emit_stats(
                emitter,
                bot_snapshot(bot, live, step_ms, 0, SNAPSHOT_START, RUNNING_STATE),
            )
        gate = live._last_gate_state
        evaluated = int(gate.get("evaluated_at_tick", 0) or 0)
        if evaluated != tally.evaluated:
            tally.evaluated = evaluated
            tally.scrum_latched += int(bool(gate.get("scrum_armed")))
            tally.fold_latched += int(bool(gate.get("fold_armed")))
        bias, _detail = live.coordinator.get_higher_tf_bias(
            live.bot_id, tablet.timeframe
        )
        name = getattr(bias, "name", str(bias))
        tally.bias_counts[name] = tally.bias_counts.get(name, 0) + 1
        rate = float(live._quote_to_usd or 1.0)
        fresh = venue.fills[tally.fills_seen :]
        tally.fills_seen = len(venue.fills)
        for fill in fresh:
            trade = fill_trade(bot, fill, rate, live._target_balance, rule_source)
            tally.trades.append(trade)
            if on_trade is not None:
                on_trade(trade)
        if fresh:
            tally.target_path.append(
                {"ts_ms": int(step_ms), "target_usd": float(live._target_balance)}
            )
        progress = step % PROGRESS_EVERY_CLOSES == 0
        if fresh or progress:
            event = SNAPSHOT_FILL if fresh else SNAPSHOT_TICK
            emit_stats(emitter, bot_snapshot(bot, live, step_ms, tally.checks, event))
        if progress and step < len(tablet.steps_ms):
            say(
                RUN_PROGRESS_LINE_FORMAT.format(
                    bot_id=bot.bot_id,
                    step=step,
                    steps=len(tablet.steps_ms),
                    candle_at=iso_stamp(step_ms) or "none",
                    checks=tally.checks,
                    sells=sum(1 for trade in tally.trades if trade.side == SCRUM),
                    buys=sum(1 for trade in tally.trades if trade.side == FOLD),
                    seconds=tally.seconds,
                )
            )

    return checked


def _result(one: FleetBot, closing: BotStatsSnapshot, halted: bool) -> BotResult:
    """The ``BotResult`` of one bot's run, each figure read off Live's bot or its handle."""
    bot, live, venue, tablet, tally = (
        one.bot,
        one.live,
        one.venue,
        one.tablet,
        one.tally,
    )
    rate = float(live._quote_to_usd or 1.0)
    last_index = max(venue.closed_index(), 0)
    trades = tuple(tally.trades)
    return BotResult(
        bot_id=bot.bot_id,
        symbol=bot.symbol,
        tablet_key=", ".join(tablet.keys),
        outcome=BACK_TESTED,
        candles_read=last_index + 1,
        ticks=tally.checks,
        scrum_latched=tally.scrum_latched,
        fold_latched=tally.fold_latched,
        trades=trades,
        start_units=tally.start_units,
        end_units=float(live._current_holdings),
        start_price=tablet.open_price,
        end_price=float(tablet.rows[last_index][4]),
        cash_usd=venue.cash_total() * rate,
        fees_usd=sum(trade.fee_usd for trade in trades),
        first_ts_ms=int(tablet.rows[0][0]),
        last_ts_ms=int(tablet.rows[last_index][0]),
        asset_class=tablet.class_name,
        venue=tablet.venue_name,
        unit_rule=tablet.rule,
        stopped=halted,
        end_target_usd=float(live._target_balance),
        stats=dict(closing.stats),
        target_path=tuple(tally.target_path),
        htf={
            "phantoms_enabled": bool(live._phantoms_enabled),
            "named": list(live._phantom_timeframes),
            "evaluated": (
                list(live._phantom_timeframes) if live._phantoms_enabled else []
            ),
            "refused": {
                dropped: "the venue serves no candle of that size"
                for dropped in live._phantom_tf_dropped
            },
            "bias_counts": dict(tally.bias_counts),
        },
        tablet_files=tablet.keys,
        order_refusals=dict(venue.refusals),
        timeframe=tablet.timeframe,
        bars=len(tablet.rows),
        evaluations_expected=len(tablet.steps_ms),
        walk_seconds=tally.seconds,
    )


def _opening_lines(
    one: FleetBot,
    units: float,
    target_usd: float,
    emitter: Optional[RunEmitter],
    say: Callable[[str], None],
) -> None:
    """Write ``one``'s rule source, variant, started and opened lines at its opening close."""
    bot, tablet = one.bot, one.tablet
    rate_reading = quote_rate(bot.symbol, bot.quote_to_usd)
    for line in (
        rule_source_line(
            bot.bot_id, bot.symbol, tablet.venue_name, tablet.rules, tablet.rule
        ),
        variant_line(
            bot.bot_id,
            bot.symbol,
            tablet.rules,
            tablet.open_price,
            tablet.class_name,
            tablet.venue_name,
            sim_scrum_excess_usd(bot),
            rate=rate_reading,
        ),
    ):
        _line(emitter, say, bot.bot_id, line, tablet.opening_ms)
    say(
        RUN_STARTED_LINE_FORMAT.format(
            bot_id=bot.bot_id,
            symbol=bot.symbol,
            exchange_id=bot.exchange_id,
            files=len(tablet.keys),
            steps=len(tablet.steps_ms),
            native=tablet.native,
            start_at=iso_stamp(tablet.opening_ms) or "none",
            read=READ_CANDLES,
            timeframe=tablet.timeframe,
        )
    )
    _line(
        emitter,
        say,
        bot.bot_id,
        RUN_OPENED_LINE_FORMAT.format(
            bot_id=bot.bot_id,
            exchange_id=bot.exchange_id,
            units=units,
            asset=bot.asset,
            target=target_usd,
            open_at=iso_stamp(tablet.opening_ms) or "none",
            price=tablet.open_price,
            cash=one.cash,
        ),
        tablet.opening_ms,
    )


def _fill_scope(scope: SimRun) -> None:
    """Give ``scope`` the run's own History store, layers, registry, alert keeper and block clock."""
    scope.history_store = HistoryStore(get_sim_dir() / SIM_HISTORY_DIR)
    scope.idempotency_layer = IdempotencyLayer()
    scope.wallet_reservations = WalletReservations()
    scope.capital_registry = CapitalReservationRegistry(
        state_path=get_sim_dir() / RESERVATION_STATE_NAME, autosave=False
    )
    scope.notification_manager = RunAlerts(scope.event_bus)
    scope.block_clock = TabletBlocks()


def _restored_manager(
    fleet: Sequence[FleetBot], scope: SimRun, state: dict
) -> BotManager:
    """Live's ``BotManager`` on the run's bus, holding each bot of ``fleet`` as ``restore_bots_from_state`` restores it from ``state``."""
    manager = BotManager(bus=scope.event_bus)
    manager.set_venue_class_reader(venue_class)
    manager.set_ta_weights(weights_in_force())
    manager.restore_bots_from_state(state)
    for one in fleet:
        live = manager.get_bot(one.bot.bot_id)
        if live is None:
            manager.detach_bus()
            raise ValueError(
                f"Live's restore loaded no bot {one.bot.bot_id}: "
                f"{manager._restore_ledger.get(one.bot.bot_id, 'no reason recorded')}"
            )
        if live._bus is not scope.event_bus:
            manager.detach_bus()
            raise RuntimeError(
                f"bot {one.bot.bot_id} holds a bus that is not the run's"
            )
        one.live = live
    return manager


async def _open_bot(
    one: FleetBot, emitter: Optional[RunEmitter], say: Callable[[str], None]
) -> None:
    """Put ``one``'s units worth its Target Balance into its account, write its opening lines, and start it."""
    target_usd = float(one.live.config.target_balance or 0.0)
    price = one.tablet.open_price
    units = target_usd / price if price > 0.0 else 0.0
    one.account.deposit(one.venue.base, units)
    if one.cash:
        one.account.deposit(one.venue.quote, one.cash)
    _opening_lines(one, units, target_usd, emitter, say)
    await one.live.start()


async def _close_bot(
    one: FleetBot,
    halted: bool,
    emitter: Optional[RunEmitter],
    say: Callable[[str], None],
) -> None:
    """Stop ``one`` as Live does, emit its closing snapshot, and write its result and its end line."""
    await one.live.stop()
    closing = bot_snapshot(
        one.bot,
        one.live,
        one.venue.now_ms(),
        one.tally.checks,
        SNAPSHOT_END,
        STOPPED_STATE,
    )
    emit_stats(emitter, closing)
    result = _result(one, closing, halted)
    one.result = result
    if result.stopped:
        say(result.stopped_at)
        return
    say(
        RUN_ENDED_LINE_FORMAT.format(
            bot_id=result.bot_id,
            checks=result.ticks,
            steps=len(one.tablet.steps_ms),
            seconds=result.walk_seconds,
            sells=result.scrum_trades,
            buys=result.fold_trades,
        )
    )


def _tasks(fleet: Sequence[FleetBot]) -> set:
    """The tick-loop task of each bot of ``fleet`` that has one."""
    return {one.live._task for one in fleet if one.live._task is not None}


async def _parked(blocks: TabletBlocks, tasks: set) -> None:
    """Yield to the loop until each task of ``tasks`` waits on ``blocks``, one yield per task at most."""
    for _ in range(len(tasks) + 1):
        if blocks.waiting(tasks):
            return
        await asyncio.sleep(0)


async def _run_together(
    fleet: Sequence[FleetBot],
    accounts: Sequence[TabletAccount],
    clock: RunClock,
    blocks: TabletBlocks,
    steps_ms: Sequence[int],
    stop: Optional[Callable[[], bool]],
    emitter: Optional[RunEmitter],
    say: Callable[[str], None],
) -> bool:
    """Tick ``fleet`` at each close of ``steps_ms``, landing each close for its opening bots before the rest; True where stopped."""
    pending = list(fleet)
    running: list[FleetBot] = []
    halted = False
    mark = time.perf_counter()
    try:
        for step_ms in steps_ms:
            if stop is not None and stop():
                halted = True
                break
            block_s = seconds_of(step_ms)
            if block_s < clock.now_s:
                continue
            await asyncio.sleep(block_s - clock.now_s)
            for account in accounts:
                account.settle()
            openers = [one for one in pending if one.tablet.opening_ms <= step_ms]
            for one in openers:
                pending.remove(one)
                await _open_bot(one, emitter, say)
                running.append(one)
            opening = _tasks(openers)
            await _parked(blocks, opening)
            late = blocks.unparked(opening)
            if late:
                raise RuntimeError(
                    UNPARKED_FORMAT.format(
                        close=iso_stamp(step_ms) or "none",
                        bots=", ".join(
                            one.bot.bot_id for one in openers if one.live._task in late
                        ),
                    )
                )
            if opening:
                blocks.land(block_s, opening)
                await blocks.checks_done()
            blocks.land(block_s, _tasks([one for one in running if one not in openers]))
            await blocks.checks_done()
            checked = [one for one in running if one.live._fleet_block_s == block_s]
            now = time.perf_counter()
            for one in checked:
                one.tally.seconds += (now - mark) / len(checked)
                if one.checked is not None:
                    one.checked(bisect_right(one.tablet.steps_ms, step_ms), step_ms)
            mark = now
            ended = [held for held in running if held.tablet.steps_ms[-1] <= step_ms]
            for one in ended:
                running.remove(one)
                await _close_bot(one, False, emitter, say)
            if not pending and not running:
                break
    finally:
        for one in running:
            await _close_bot(one, halted, emitter, say)
    return halted


def _tick_together(
    fleet: Sequence[FleetBot],
    funding: str,
    stop: Optional[Callable[[], bool]],
    emitter: Optional[RunEmitter],
    on_trade: Optional[TradeSink],
    say: Callable[[str], None],
    wires: Any,
) -> bool:
    """Run ``fleet`` and ``wires`` in Live's ``BotManager`` over shared accounts on one ``RunClock``; True where ``stop`` ended it."""
    steps_ms = sorted({step for one in fleet for step in one.tablet.steps_ms})
    clock = RunClock(seconds_of(steps_ms[0]))
    accounts: dict[str, TabletAccount] = {}
    for one in fleet:
        last_ms = one.tablet.steps_ms[-1]
        one.tablet = replace(
            one.tablet,
            steps_ms=[
                step for step in steps_ms if one.tablet.opening_ms <= step <= last_ms
            ],
        )
        exchange_id = str(one.bot.exchange_id)
        if exchange_id not in accounts:
            accounts[exchange_id] = TabletAccount(exchange_id=exchange_id, clock=clock)
        one.account = accounts[exchange_id]
        one.account.market(
            one.bot.symbol, one.tablet.rows, one.tablet.native, one.tablet.rules
        )
    bus = (
        emitter.bus
        if emitter is not None and emitter.bus is not None
        else new_sim_bus()
    )
    scope = SimRun(clock=clock, event_bus=bus)
    with entered(scope):
        _fill_scope(scope)
        state = opening_state(fleet, wires)
        manager = _restored_manager(fleet, scope, state)
        try:
            wired = manager.restore_smart_wires_from_state(state)
            for one in fleet:
                config = one.live.config
                one.venue = TabletVenue(
                    account=one.account,
                    symbol=one.bot.symbol,
                    timeframe=one.tablet.native,
                    fee_pct=trading_fee_pct_from_config(config),
                )
                one.live.exchange = one.venue
                if funding != FUNDED_BY_PROCEEDS:
                    one.cash = float(config.target_balance or 0.0)
                one.checked = _checker(one, emitter, say, on_trade)
            say(
                TOGETHER_LINE_FORMAT.format(
                    bots=len(fleet), exchanges=", ".join(sorted(accounts))
                )
            )
            if wired:
                say(WIRES_HELD_LINE_FORMAT.format(wires=wired))
            loop = RunLoop(clock)
            asyncio.set_event_loop(loop)
            try:
                halted = loop.run_until_complete(
                    _run_together(
                        fleet,
                        list(accounts.values()),
                        clock,
                        scope.block_clock,
                        steps_ms,
                        stop,
                        emitter,
                        say,
                    )
                )
                loop.run_until_complete(loop.shutdown_asyncgens())
            finally:
                asyncio.set_event_loop(None)
                loop.close()
        finally:
            manager.detach_bus()
    return halted


@dataclass(frozen=True)
class FleetRun:
    """What ``run_fleet`` ran: each ``BotResult``, the outcome counts, the candle interval, the budget and the stop."""

    results: tuple
    bot_outcomes: dict
    missing: tuple
    interval_ms: int
    budget_usd: Optional[float]
    stopped: bool


def run_fleet(
    bots: Sequence[Any],
    tablets: Any,
    funding: str,
    records: Optional[Callable[[str], Optional[dict]]] = None,
    on_trade: Optional[TradeSink] = None,
    stop: Optional[Callable[[], bool]] = None,
    emitter: Optional[RunEmitter] = None,
    progress: Optional[Callable[[str], None]] = None,
    wires: Any = None,
) -> FleetRun:
    """Run ``bots`` together as Live's ``ScrummingBot`` in Live's ``BotManager``, each from its opening close to its tablet's last."""
    budget = run_budget_usd(bots) if funding != FUNDED_BY_PROCEEDS else None

    def say(line: str) -> None:
        if progress is not None:
            progress(line)

    say(weighting_line())
    skipped: dict[str, BotResult] = {}
    fleet: list[FleetBot] = []
    halted = False
    with clock_follows_runs(), run_lines_routed():
        entries = tablets.entries()
        registry = StoneTabletsRegistry(tablets.root())
        for bot in bots:
            tablet, result = _prepared(bot, entries, registry, emitter, say)
            if tablet is None:
                skipped[bot.bot_id] = (
                    result
                    if result is not None
                    else BotResult(bot.bot_id, bot.symbol, "", NO_TABLET)
                )
                continue
            record = records(bot.bot_id) if records is not None else None
            if record is None or not isinstance(record.get("config"), dict):
                raise ValueError(
                    f"the sim fleet holds no saved record for bot {bot.bot_id}"
                )
            fleet.append(FleetBot(bot=bot, record=record, tablet=tablet))
        if fleet:
            halted = _tick_together(fleet, funding, stop, emitter, on_trade, say, wires)
    ran = {one.bot.bot_id: one.result for one in fleet if one.result is not None}
    results = [
        skipped.get(bot.bot_id) or ran[bot.bot_id]
        for bot in bots
        if bot.bot_id in skipped or bot.bot_id in ran
    ]
    outcomes: dict[str, int] = {name: 0 for name in BOT_OUTCOMES}
    for result in results:
        outcomes[result.outcome] += 1
    tested = [one for one in fleet if one.result is not None]
    interval_ms = (
        candle_interval_ms([int(row[0]) for row in tested[0].tablet.rows[:2]])
        if tested
        else 0
    )
    return FleetRun(
        results=tuple(results),
        bot_outcomes=outcomes,
        missing=tuple(missing_pairs(bots, entries)),
        interval_ms=interval_ms,
        budget_usd=budget,
        stopped=halted or any(one.stopped for one in results),
    )
