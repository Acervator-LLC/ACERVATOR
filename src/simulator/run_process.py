"""Each Simulator run in an operating-system process of its own, started without Live's settings and read by the tab."""

from __future__ import annotations

import logging
import multiprocessing
import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, replace
from multiprocessing import connection
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

logger = logging.getLogger("acervator.simulator.run_process")

#: The argument the downloaded build's executable takes to run ``serve`` instead of ``main.py``.
RUN_FLAG = "--simulator-run"
#: Every environment setting Live's code reads starts with this.
LIVE_SETTING_PREFIX = "ACERVATOR_"
#: What the interpreter runs as the run's process when started from the source files.
SERVE_CODE = "from src.simulator.run_process import serve; raise SystemExit(serve())"
READER_THREAD_NAME = "sim-run-reader"
STOP_THREAD_NAME = "sim-run-stop-watch"

VALIDATION_RUNNER = "validation"
BACK_TEST_RUNNER = "back_test"
BATTERY_RUNNER = "battery"

LINE = "line"
TRADE = "trade"
STATS = "stats"
PORTFOLIO_STARTED = "portfolio_started"
PORTFOLIO_FINISHED = "portfolio_finished"
VENUE_CALL = "venue_call"
FINISHED = "finished"
FAILED = "failed"
LOST = "lost"
STOP_REQUEST = "stop"

#: The level of a run's line that names no fault, the level the runners' lines take on the tab.
LINE_LEVEL = "info"
#: The level of a run's line that names something the run could not do.
WARNING_LEVEL = "warning"
#: The error text of a run whose process ended before it sent ``FINISHED`` or ``FAILED``.
LOST_FORMAT = "its process ended with exit code {code} before the run ended"
#: The error text of a frozen build whose ``frozen_run_hook`` never set ``FROZEN_HOOK_LOADED``.
NO_HOOK_TEXT = "this build carries no Simulator run hook, so no run process starts"

#: Seconds of the computer's clock between two ``COPY_PROGRESS_FORMAT`` lines.
COPY_PROGRESS_EVERY_S = 60.0
COPY_START_FORMAT = (
    "Simulator copy: {count} seated bot(s) run on the Simulator's copy of Live's "
    "bots, each over its own Stone Tablet in {root}, from {start} to {end} UTC."
)
COPY_PROGRESS_FORMAT = (
    "Simulator copy: the run's clock reads {at} UTC; {fills} fill(s) so far."
)
COPY_END_FORMAT = (
    "Simulator copy: {bot_id} ({symbol}) ran from {start} to {end} UTC: "
    "{sales} sale(s) and {buys} buy(s), {refused} order(s) refused."
)
COPY_UNSTARTED_FORMAT = (
    "Simulator copy: {bot_id} ({symbol}) did not start: the run ended at {end} UTC, "
    "before its tablet's first candle closed at {start} UTC."
)
COPY_UNSEATED_FORMAT = "Simulator copy: {bot_id} does not run: {reason}."
NO_SETTINGS_TEXT = "its seated record holds no settings the copy's restore reads"
NO_COPY_TABLET_FORMAT = "no 5-minute Stone Tablet of {asset} on {venue} in {root}"
NO_FILL_TEXT = "the History data books it no fill over its tablet"
NO_LATER_FILL_TEXT = (
    "the History data books it no fill after the candle of its first fill"
)
UNOPENED_TEXT = "its market did not open on the Simulator's venue"

#: True once ``frozen_run_hook`` has run in this process.
FROZEN_HOOK_LOADED = False


@dataclass(frozen=True)
class RunJob:
    """What one run's process runs: ``runner`` names the runner, the rest are its arguments."""

    runner: str
    run: str
    tablet_root: str
    bots: tuple = ()
    exchange_id: str = ""
    funding: str = ""
    wires: Any = None
    plan: Any = None
    span: str = ""
    stats_every_s: float = 0.0
    records: tuple = ()


@dataclass(frozen=True)
class RunBot:
    """One bot of a Validation ``RunJob`` as its process reads it: the id, symbol, exchange and asset ``bring_current`` and ``job_symbols`` read."""

    bot_id: str
    symbol: str
    exchange_id: str
    asset: str


def sendable(job: RunJob) -> RunJob:
    """``job`` as its process takes it: a Validation job's bots as ``RunBot``, which unpickle with no module beside this one."""
    if job.runner != VALIDATION_RUNNER:
        return job
    bots = tuple(
        RunBot(str(bot.bot_id), str(bot.symbol), str(bot.exchange_id), str(bot.asset))
        for bot in job.bots
    )
    return replace(job, bots=bots)


def program_root() -> Path:
    """The folder holding ``src``: the working folder of a run's process started from the source files."""
    return Path(__file__).resolve().parents[2]


def run_command(handles: tuple[int, int]) -> list[str]:
    """The frozen executable with ``RUN_FLAG``, else this interpreter on ``SERVE_CODE``, then both pipe ``handles``."""
    tail = [str(one) for one in handles]
    if getattr(sys, "frozen", False):
        return [sys.executable, RUN_FLAG, *tail]
    return [sys.executable, "-c", SERVE_CODE, *tail]


def run_environment(environ: Optional[dict] = None) -> dict[str, str]:
    """``environ``, else this process's environment, without any setting whose name starts with ``LIVE_SETTING_PREFIX``."""
    held = os.environ if environ is None else environ
    return {
        str(name): str(value)
        for name, value in held.items()
        if not str(name).upper().startswith(LIVE_SETTING_PREFIX)
    }


def _launch(handles: tuple[int, int]) -> subprocess.Popen:
    """Start ``run_command`` with ``run_environment``, the process inheriting both pipe ``handles`` and nothing else."""
    frozen = getattr(sys, "frozen", False)
    options: dict[str, Any] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "env": run_environment(),
        "cwd": None if frozen else str(program_root()),
    }
    if sys.platform == "win32":
        for handle in handles:
            os.set_handle_inheritable(handle, True)
        startup = subprocess.STARTUPINFO()
        startup.lpAttributeList = {"handle_list": list(handles)}
        options["startupinfo"] = startup
        options["creationflags"] = subprocess.CREATE_NO_WINDOW
    else:
        options["pass_fds"] = handles
    return subprocess.Popen(run_command(handles), **options)


def _connection(handle: int, readable: bool) -> Any:
    """The pipe end ``handle`` names in this process: read-only when ``readable``, else write-only."""
    if sys.platform == "win32":
        return connection.PipeConnection(
            handle, readable=readable, writable=not readable
        )
    return connection.Connection(handle, readable=readable, writable=not readable)


class RunProcess:
    """One run's process: ``start`` launches it, and ``_read`` hands each message to its handler."""

    def __init__(self, job: RunJob, handlers: dict[str, Callable[..., Any]]) -> None:
        self.job = job
        self._handlers = dict(handlers)
        self._process: Optional[subprocess.Popen] = None
        self._control: Any = None
        self._messages: Any = None
        self._reader: Optional[threading.Thread] = None
        self._control_lock = threading.Lock()
        self._job_sent = False
        self._stop_asked = False
        self._ended = False

    @property
    def pid(self) -> Optional[int]:
        """The process id of ``_process``, None before ``start``."""
        return None if self._process is None else self._process.pid

    def start(self) -> None:
        """Make the two pipes, launch the process on their far ends and start the ``READER_THREAD_NAME`` thread."""
        if getattr(sys, "frozen", False) and not FROZEN_HOOK_LOADED:
            self._call(LOST, NO_HOOK_TEXT)
            return
        control_far, self._control = multiprocessing.Pipe(duplex=False)
        self._messages, messages_far = multiprocessing.Pipe(duplex=False)
        try:
            self._process = _launch((control_far.fileno(), messages_far.fileno()))
        finally:
            control_far.close()
            messages_far.close()
        self._reader = threading.Thread(
            target=self._read, name=READER_THREAD_NAME, daemon=True
        )
        self._reader.start()

    def running(self) -> bool:
        """True while ``_reader`` still reads the process."""
        reader = self._reader
        return reader is not None and reader.is_alive()

    def stop(self) -> None:
        """Send ``STOP_REQUEST`` now, or once ``_read`` has sent the ``RunJob``."""
        with self._control_lock:
            self._stop_asked = True
            if self._job_sent:
                self._send_stop()

    def _send_stop(self) -> None:
        """Send ``STOP_REQUEST`` on ``_control``; a closed pipe means the process already ended."""
        try:
            self._control.send((STOP_REQUEST,))
        except (OSError, ValueError):
            logger.debug("the run's process took no stop request: its pipe is closed")

    def _send_job(self) -> None:
        """Send ``sendable`` of ``job`` on ``_control``, then any ``STOP_REQUEST`` that ``stop`` asked for meanwhile."""
        try:
            self._control.send(sendable(self.job))
        except (OSError, ValueError):
            logger.warning("the run's process ended before it took its job")
        with self._control_lock:
            self._job_sent = True
            if self._stop_asked:
                self._send_stop()

    def _read(self) -> None:
        """Send ``job``, hand each message to ``_deliver`` until the pipe closes, then report ``LOST`` when no end came."""
        process = self._process
        if process is None:
            return
        self._send_job()
        clean = False
        try:
            while True:
                try:
                    message = self._messages.recv()
                except EOFError:
                    break
                self._deliver(message)
            clean = True
        finally:
            if not clean:
                process.kill()
            code = process.wait()
            self._messages.close()
            with self._control_lock:
                self._control.close()
            if not self._ended:
                self._call(LOST, LOST_FORMAT.format(code=code))

    def _deliver(self, message: Any) -> None:
        """Hand one ``(kind, *args)`` message to its handler, noting ``FINISHED`` and ``FAILED``."""
        kind, *args = message
        if kind in (FINISHED, FAILED):
            self._ended = True
        self._call(kind, *args)

    def _call(self, kind: str, *args: Any) -> None:
        """Call the handler ``kind`` names in ``_handlers`` with ``args``, when one is named."""
        handler = self._handlers.get(kind)
        if handler is not None:
            handler(*args)


def run_handlers(
    held: dict,
    line: Callable[[str, str], Any],
    trade: Callable[[Any], Any],
    stats: Callable[[Any], Any],
    finished: Callable[[Any], Any],
    failed_line: Callable[[str], str],
) -> dict[str, Callable[..., Any]]:
    """The handlers of a Validation or Back Test ``RunProcess``; ``held["wires"]`` takes the wire manager sent back."""

    def done(outcome: Any, wires: Any) -> None:
        held["wires"] = wires
        finished(outcome)

    def broke(text: str, wires: Any = None) -> None:
        if wires is not None:
            held["wires"] = wires
        line(failed_line(text), "error")
        finished(None)

    return {
        LINE: line,
        TRADE: trade,
        STATS: stats,
        FINISHED: done,
        FAILED: broke,
        LOST: broke,
    }


def battery_handlers(
    line: Callable[[str, str], Any],
    trade: Callable[[Any], Any],
    stats: Callable[[Any], Any],
    started: Callable[[str, Any], Any],
    portfolio_finished: Callable[[str, Any], Any],
    venue_call: Callable[[Any], Any],
    finished: Callable[[Any], Any],
    failed_line: Callable[[str], str],
) -> dict[str, Callable[..., Any]]:
    """The handlers of a Portfolio Battery ``RunProcess``; a failed or lost run writes ``failed_line`` only."""

    def done(outcome: Any, _wires: Any) -> None:
        finished(outcome)

    def broke(text: str, _wires: Any = None) -> None:
        line(failed_line(text), "error")

    return {
        LINE: line,
        TRADE: trade,
        STATS: stats,
        PORTFOLIO_STARTED: started,
        PORTFOLIO_FINISHED: portfolio_finished,
        VENUE_CALL: venue_call,
        FINISHED: done,
        FAILED: broke,
        LOST: broke,
    }


class StatsRelay:
    """Sends each bot's newest ``BotStatsSnapshot``: a start or end mark at once, the rest once per ``every_s``."""

    def __init__(self, send: Callable[..., None], every_s: float) -> None:
        self._send = send
        self._every_s = float(every_s)
        self._pending: dict[str, Any] = {}
        self._sent_at = time.monotonic()

    def take(self, event: Any) -> None:
        """Hold ``event``'s snapshot as its bot's newest, keeping the ``zone_state`` a dropped snapshot carried."""
        snapshot = (getattr(event, "data", None) or {}).get("snapshot")
        if snapshot is None:
            return
        bot_id = str(snapshot.bot_id)
        dropped = self._pending.pop(bot_id, None)
        if snapshot.zone_state is None and dropped is not None:
            snapshot = replace(snapshot, zone_state=dropped.zone_state)
        if snapshot.state:
            self._send(STATS, snapshot)
            return
        self._pending[bot_id] = snapshot
        if time.monotonic() - self._sent_at >= self._every_s:
            self.flush()

    def flush(self) -> None:
        """Send every held snapshot through ``_send`` and empty ``_pending``."""
        for snapshot in self._pending.values():
            self._send(STATS, snapshot)
        self._pending.clear()
        self._sent_at = time.monotonic()


class MessageSender:
    """Sends each message on one pipe end, one sender at a time."""

    def __init__(self, end: Any) -> None:
        self._end = end
        self._lock = threading.Lock()

    def send(self, *message: Any) -> None:
        """Send ``message`` as one tuple on ``_end``."""
        with self._lock:
            self._end.send(message)


def job_symbols(job: RunJob) -> dict[str, str]:
    """Each bot id of ``job``'s bots and plan bots, and its symbol, for the sim log writer."""
    plan_bots = tuple(getattr(job.plan, "bots", ()) or ())
    return {str(bot.bot_id): str(bot.symbol) for bot in (*job.bots, *plan_bots)}


def copy_seats(
    records: Sequence[Any], root: Path, trades: dict
) -> tuple[list, dict[str, str]]:
    """Each of ``records`` as the copy's ``Seat`` over its market's 5-minute tablets under ``root``, with the fills ``trades`` holds for its bot after its opening laid over it, and why each bot it cannot seat does not run."""
    from .clone.trading.container.config import BotMode, phantom_restore_kwargs
    from .clone.trading.container.restore import restored_config, restored_mode
    from .clone.trading.stone_tablets.storage import read_manifest
    from .clone.venue import RecordFill, Seat, tablet_rows
    from .tablet_check import native_entries
    from .validation import trade_plan

    entries = read_manifest(root)
    seats: list = []
    unseated: dict[str, str] = {}
    for record in records:
        held = record if isinstance(record, dict) else {}
        bot_id = str(held.get("bot_id") or "")
        settings = held.get("config")
        mode = restored_mode(settings) if isinstance(settings, dict) else None
        try:
            config = None if mode is None else restored_config(mode, settings)
        except (ValueError, TypeError):
            config = None
        if config is None:
            unseated[bot_id] = NO_SETTINGS_TEXT
            continue
        asset = str(config.target_asset).upper()
        try:
            rows = [
                row
                for entry in native_entries(entries, config.exchange_id, asset)
                for row in tablet_rows(root, entry.asset, entry.year, entry.exchange_id)
            ]
        except ValueError:
            rows = []
        if not rows:
            unseated[bot_id] = NO_COPY_TABLET_FORMAT.format(
                asset=asset, venue=config.exchange_id, root=root
            )
            continue
        plan = trade_plan(trades.get(bot_id, []), int(rows[0][0]))
        if not plan.answered:
            unseated[bot_id] = NO_LATER_FILL_TEXT if plan.opening else NO_FILL_TEXT
            continue
        kwargs = (
            phantom_restore_kwargs(held, bot_id) if mode is BotMode.SCRUMMING else {}
        )
        record_fills = tuple(
            RecordFill(
                one.ts_ms, one.candle_ms, one.side, one.units, one.price, one.fee_usd
            )
            for one in plan.answered
        )
        seats.append(
            Seat(
                bot_id=bot_id,
                config=config,
                rows=rows,
                kwargs=kwargs,
                record=record_fills,
                open_ms=plan.open_ms,
                close_ms=plan.close_ms,
                open_price=plan.open_price,
            )
        )
    return seats, unseated


class CopyProgress:
    """Hands ``beat`` the run's clock and fills once per ``every_s`` of the computer's clock, keeping the clock ``take`` last read."""

    def __init__(
        self, beat: Callable[[float, int], None], every_s: float, start_s: float
    ) -> None:
        self._beat = beat
        self._every_s = float(every_s)
        self._sent_at = time.monotonic()
        self.last_s = float(start_s)

    def take(self, now_s: float, fills: int) -> None:
        """Hold ``now_s`` as ``last_s``, and call ``beat`` once ``every_s`` has passed since its last call."""
        self.last_s = float(now_s)
        if time.monotonic() - self._sent_at < self._every_s:
            return
        self._beat(now_s, fills)
        self._sent_at = time.monotonic()


def copy_end_lines(
    seats: Sequence[Any], bots: Sequence[Any], end_ms: int, stamp: Callable[[int], str]
) -> list[str]:
    """One line for each of ``bots``: its span from its seat's ``start_ms`` to the earlier of its seat's ``end_ms`` and ``end_ms``, with its sales, buys and refused orders off its venue handle, or ``COPY_UNSTARTED_FORMAT``."""
    from .clone.exchange.base import OrderSide

    by_id = {seat.bot_id: seat for seat in seats}
    lines: list[str] = []
    for bot in bots:
        seat = by_id[str(bot.bot_id)]
        named = {
            "bot_id": seat.bot_id,
            "symbol": seat.config.symbol,
            "start": stamp(seat.start_ms),
            "end": stamp(min(end_ms, seat.end_ms)),
        }
        if end_ms < seat.start_ms:
            lines.append(COPY_UNSTARTED_FORMAT.format(**named))
            continue
        fills = list(bot.exchange.fills)
        lines.append(
            COPY_END_FORMAT.format(
                **named,
                sales=sum(1 for one in fills if one.side == OrderSide.SELL),
                buys=sum(1 for one in fills if one.side == OrderSide.BUY),
                refused=sum(bot.exchange.refusals.values()),
            )
        )
    return lines


def copy_seated(
    records: Sequence[Any],
    trades: dict,
    seats: Sequence[Any],
    bots: Sequence[Any],
    unseated: dict[str, str],
) -> list:
    """One ``validation.Seated`` for each of ``records``: its plan and its venue's asks off the bot ``run_window`` ran, else why it did not run."""
    from .validation import Seated, TradePlan, record_market, trade_plan

    by_seat = {seat.bot_id: seat for seat in seats}
    ran = {str(bot.bot_id): bot for bot in bots}
    found = []
    for record in records:
        bot_id, _exchange_id, symbol = record_market(record)
        recorded = trades.get(bot_id, [])
        seat = by_seat.get(bot_id)
        if seat is None:
            reason = unseated.get(bot_id, NO_SETTINGS_TEXT)
            found.append(
                Seated(bot_id, symbol, TradePlan(before=tuple(recorded)), reason=reason)
            )
            continue
        plan = trade_plan(recorded, int(seat.rows[0][0]))
        bot = ran.get(bot_id)
        if bot is None:
            found.append(Seated(bot_id, symbol, plan, reason=UNOPENED_TEXT))
            continue
        config = record.get("config") if isinstance(record, dict) else None
        found.append(
            Seated(
                bot_id,
                symbol,
                plan,
                config=dict(config) if isinstance(config, dict) else {},
                asks=list(bot.exchange.asks),
            )
        )
    return found


def run_on_copy(
    job: RunJob,
    root: Path,
    send: Callable[..., None],
    stop: threading.Event,
    history: Any,
) -> Any:
    """Seat ``job.records`` on the copy over the tablets under ``root``, with each bot's recorded fills from ``history`` laid over its venue and a ``CapitalReservationRegistry`` that reads and writes no file, run them through ``run_window``, answer their ``validation.baseline`` named by ``new_run_id``, and write it to the run's log through ``validation.log_list``."""
    from . import validation
    from .clone.core.event_bus import get_event_bus
    from .clone.trading.capital_reservation import (
        _DEFAULT_STATE_FILE,
        CapitalReservationRegistry,
        set_registry,
    )
    from .clone.venue import MS_PER_S, run_window
    from .sim_bus import VALIDATION, new_run_id
    from .tablet_check import iso_minute

    def tell(text: str, level: str = LINE_LEVEL) -> None:
        send(LINE, text, level)

    run_id = new_run_id(VALIDATION)
    claims_path = _DEFAULT_STATE_FILE.with_name(
        f"{_DEFAULT_STATE_FILE.stem}.{run_id}{_DEFAULT_STATE_FILE.suffix}"
    )
    set_registry(CapitalReservationRegistry(claims_path, autosave=False))
    trades = validation.bot_trades(history, job.records)
    seats, unseated = copy_seats(job.records, root, trades)
    for bot_id, reason in unseated.items():
        tell(COPY_UNSEATED_FORMAT.format(bot_id=bot_id, reason=reason), WARNING_LEVEL)
    rows = validation.CopyRows()
    bots: list = []
    end_ms = 0
    if seats:
        start_ms = min(seat.start_ms for seat in seats)
        tell(
            COPY_START_FORMAT.format(
                count=len(seats),
                root=root,
                start=iso_minute(start_ms),
                end=iso_minute(max(seat.end_ms for seat in seats)),
            )
        )

        def beat(now_s: float, fills: int) -> None:
            at = iso_minute(int(round(now_s * MS_PER_S)))
            tell(COPY_PROGRESS_FORMAT.format(at=at, fills=fills))

        progress = CopyProgress(beat, COPY_PROGRESS_EVERY_S, start_ms / MS_PER_S)
        bus = get_event_bus()
        held = [bus.subscribe(topic, rows.take) for topic in validation.READ_TOPICS]
        try:
            bots = run_window(
                seats,
                line=lambda text: tell(text, WARNING_LEVEL),
                stop=stop.is_set,
                progress=progress.take,
            )
        finally:
            for remove in held:
                remove()
        end_ms = int(round(progress.last_s * MS_PER_S))
        for text in copy_end_lines(seats, bots, end_ms, iso_minute):
            tell(text)
    outcome = validation.baseline(
        copy_seated(job.records, trades, seats, bots, unseated),
        rows,
        Path(history.root()).parent,
        end_ms,
        stop.is_set(),
        run_id,
    )
    validation.log_list(outcome)
    return outcome


def validate(job: RunJob, send: Callable[..., None], stop: threading.Event) -> Any:
    """Validation: ``bring_current`` over ``job``'s bots, then ``run_on_copy`` over the tablets it answers."""
    from .tablet_check import bring_current
    from .ytd_trade_source import YtdTradeSource

    history = YtdTradeSource()
    checked = bring_current(
        list(job.bots),
        Path(job.tablet_root),
        history,
        lambda text, level: send(LINE, text, level),
        stop.is_set,
    )
    return run_on_copy(job, checked.root, send, stop, history)


def _outcome(
    job: RunJob,
    bus: Any,
    send: Callable[..., None],
    stop: threading.Event,
    symbols: dict[str, str],
) -> Any:
    """Run the runner ``job.runner`` names over ``job``'s tablets; Validation runs ``validate``, which loads none of Live's modules."""
    if job.runner == VALIDATION_RUNNER:
        return validate(job, send, stop)
    from . import back_test, portfolio_battery
    from .read_only_connector import ReadOnlyConnector
    from .tablet_source import TabletSource

    tablets = TabletSource(Path(job.tablet_root))

    def trade(one: Any) -> None:
        send(TRADE, one)

    def progress(text: str) -> None:
        send(LINE, text, LINE_LEVEL)

    if job.runner == BACK_TEST_RUNNER:
        return back_test.run(
            list(job.bots),
            tablets,
            exchange_id=job.exchange_id,
            funding=job.funding,
            on_trade=trade,
            stop=stop.is_set,
            bus=bus,
            progress=progress,
            wires=job.wires,
        )

    def started(name: str, bots: list) -> None:
        symbols.update({str(bot.bot_id): str(bot.symbol) for bot in bots})
        send(PORTFOLIO_STARTED, name, bots)

    def portfolio_finished(name: str, run: Any) -> None:
        send(PORTFOLIO_FINISHED, name, run)

    def venue_call(call: Any) -> None:
        send(VENUE_CALL, call)

    return portfolio_battery.run_battery(
        tablets,
        names=job.plan.names,
        span=job.span,
        plan=job.plan,
        progress=progress,
        on_trade=trade,
        bus=bus,
        connector=ReadOnlyConnector(on_call=venue_call),
        stop=stop.is_set,
        on_portfolio_started=started,
        on_portfolio_finished=portfolio_finished,
    )


#: The ``logging`` level of each tab line level the run's log writes; any other level reads ``logging.INFO``.
LINE_LEVELS = {WARNING_LEVEL: logging.WARNING, "error": logging.ERROR}
#: The run's log line for one ``VENUE_CALL`` message.
VENUE_CALL_FORMAT = "venue call: %s"


def logged(send: Callable[..., None]) -> Callable[..., None]:
    """``send``, writing each ``LINE`` message's text at its ``LINE_LEVELS`` level, and each ``VENUE_CALL`` under ``VENUE_CALL_FORMAT``, to the run's log first."""

    def sender(*message: Any) -> None:
        if message[:1] == (LINE,):
            level = LINE_LEVELS.get(str(message[2]), logging.INFO)
            logger.log(level, "%s", message[1])
        elif message[:1] == (VENUE_CALL,):
            logger.info(VENUE_CALL_FORMAT, message[1])
        send(*message)

    return sender


def tape_start_s(job: RunJob) -> Optional[float]:
    """The first candle, in epoch seconds, of the tablets under ``job.tablet_root`` that ``job``'s bots and plan bots read; None where they read none."""
    from .clone.trading.stone_tablets.storage import read_manifest
    from .sim_bus import MS_PER_S

    plan_bots = tuple(getattr(job.plan, "bots", ()) or ())
    wanted = {
        (str(bot.asset).upper(), str(bot.exchange_id))
        for bot in (*job.bots, *plan_bots)
    }
    firsts = [
        int(entry.first_ts_ms)
        for entry in read_manifest(Path(job.tablet_root))
        if (str(entry.asset).upper(), str(entry.exchange_id)) in wanted
        and int(entry.first_ts_ms) > 0
    ]
    return min(firsts) / MS_PER_S if firsts else None


def live_routes(sink: Any, bus: Any, relay: StatsRelay) -> Callable[[], None]:
    """Hand Live's ``set_sink`` the run's ``sink`` and ``relay`` each ``STATS_TOPIC`` event on ``bus``; answers the call that hands ``set_sink`` None."""
    from ..core.signal_contract import set_sink
    from .back_test import STATS_TOPIC

    set_sink(sink)
    bus.subscribe(STATS_TOPIC, relay.take)
    return lambda: set_sink(None)


def run_job(job: RunJob, send: Callable[..., None], stop: threading.Event) -> None:
    """Run ``job`` on its own copy ``EventBus`` under the name ``new_run_id`` gives it, which ``held_run`` holds over the Simulator's logs, its clock starting at ``tape_start_s``.

    A Back Test or Portfolio Battery walk, which runs Live's modules, takes ``live_routes`` for the run.
    """
    from .sim_bus import (
        BACK_TEST,
        LOGS_LINE_FORMAT,
        PORTFOLIO_BATTERY,
        VALIDATION,
        held_run,
        new_run_id,
        new_sim_bus,
    )

    modes = {VALIDATION_RUNNER: VALIDATION, BACK_TEST_RUNNER: BACK_TEST}
    symbols = job_symbols(job)
    bus = new_sim_bus()
    tell = logged(send)
    name = new_run_id(modes.get(job.runner, PORTFOLIO_BATTERY))
    with held_run(
        name, bus, lambda bot_id: symbols.get(str(bot_id), ""), tape_start_s(job)
    ) as run:
        relay = StatsRelay(tell, job.stats_every_s)
        unroute = (
            None
            if job.runner == VALIDATION_RUNNER
            else live_routes(run.sink, bus, relay)
        )
        tell(
            LINE,
            LOGS_LINE_FORMAT.format(run=job.run, path=run.root, name=name),
            LINE_LEVEL,
        )
        try:
            outcome = _outcome(job, bus, tell, stop, symbols)
        except Exception as exc:
            logger.exception("%s run failed: %s", job.run, exc)
            relay.flush()
            tell(FAILED, str(exc), job.wires)
            return
        finally:
            if unroute is not None:
                unroute()
        relay.flush()
        tell(FINISHED, outcome, job.wires)


def _watch_stop(control: Any, stop: threading.Event) -> None:
    """Set ``stop`` at a ``STOP_REQUEST`` on ``control`` or when ``control`` closes."""
    while True:
        try:
            message = control.recv()
        except (EOFError, OSError):
            stop.set()
            return
        if tuple(message)[:1] == (STOP_REQUEST,):
            stop.set()


def serve() -> int:
    """Take the ``RunJob`` on the pipe the last two arguments name, run it through ``run_job`` and send each message back."""
    control = _connection(int(sys.argv[-2]), readable=True)
    messages = _connection(int(sys.argv[-1]), readable=False)
    job = control.recv()
    if not isinstance(job, RunJob):
        return 2
    stop = threading.Event()
    threading.Thread(
        target=_watch_stop, args=(control, stop), name=STOP_THREAD_NAME, daemon=True
    ).start()
    try:
        run_job(job, MessageSender(messages).send, stop)
    except OSError:
        return 1
    return 0
