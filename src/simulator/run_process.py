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
#: The argument the downloaded build's executable takes to run ``bot_workers.serve_worker``.
WORKER_FLAG = "--simulator-worker"
#: Every environment setting Live's code reads starts with this.
LIVE_SETTING_PREFIX = "ACERVATOR_"
#: What the interpreter runs as the run's process when started from the source files.
SERVE_CODE = "from src.simulator.run_process import serve; raise SystemExit(serve())"
READER_THREAD_NAME = "sim-run-reader"
STOP_THREAD_NAME = "sim-run-stop-watch"

VALIDATION_RUNNER = "validation"
BACK_TEST_RUNNER = "back_test"
BATTERY_RUNNER = "battery"
#: The runner of a Validation Directed Back Test, whose ``RunJob.plan`` is an ``ExperimentalConfiguration``.
DIRECTED_RUNNER = "directed_back_test"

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

#: Seconds of the computer's clock between two ``SIDE_PROGRESS_FORMAT`` lines.
COPY_PROGRESS_EVERY_S = 60.0
COPY_START_FORMAT = (
    "Simulator copy: {count} seated bot(s) run on the Simulator's copy of Live's "
    "bots, each over its own Stone Tablet in {root}, from {start} to {end} UTC."
)
COPY_WORKERS_FORMAT = (
    "Simulator copy: up to {count} bot(s) run side by side, each in a worker "
    "process of its own below Live's priority; a further worker starts only while "
    "the computer's memory stays under {ceiling:.0%}."
)
SIDE_PROGRESS_FORMAT = (
    "Simulator copy: {done} of {total} bot(s) done and {running} running; their "
    "clocks read {low} to {high} UTC; {fills} fill(s) so far."
)
COPY_END_FORMAT = (
    "Simulator copy: {bot_id} ({symbol}) ran from {start} to {end} UTC: "
    "{sales} sale(s) and {buys} buy(s), {refused} order(s) refused."
)
COPY_UNSTARTED_FORMAT = (
    "Simulator copy: {bot_id} ({symbol}) did not start: the run ended at {end} UTC, "
    "before its tablet's first candle closed at {start} UTC."
)
COPY_UNFINISHED_FORMAT = (
    "Simulator copy: {bot_id} ({symbol}) did not run to its end: {reason}."
)
COPY_UNSEATED_FORMAT = "Simulator copy: {bot_id} does not run: {reason}."
NO_SETTINGS_TEXT = "its seated record holds no settings the copy's restore reads"
NO_COPY_TABLET_FORMAT = "no 5-minute Stone Tablet of {asset} on {venue} in {root}"
NO_FILL_TEXT = "the History data books it no fill over its tablet"
NO_LATER_FILL_TEXT = (
    "the History data books it no fill after the candle of its first fill"
)
UNOPENED_TEXT = "its market did not open on the Simulator's venue"
UNLAUNCHED_TEXT = "Stop ended the run before its worker started"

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
    #: The TA Weights a Back Test's Scrumming bots vote at, under each bot's own weights.
    weights: Optional[dict] = None
    #: The ``price_paths.PathSetting`` of a Back Test: its count of price paths and its noise range.
    paths: Any = None
    #: The name of the saved ``BackTestConfiguration`` a Back Test runs; empty for the bots on show.
    configuration: str = ""
    #: The ``RunJob`` of the second configuration a Back Test sets side by side with this one; None for a run of one.
    second: Optional["RunJob"] = None


@dataclass(frozen=True)
class RunBot:
    """One bot of a Validation ``RunJob`` as its process reads it: the id, symbol, exchange and asset ``bring_current`` and ``job_symbols`` read."""

    bot_id: str
    symbol: str
    exchange_id: str
    asset: str


#: ``RunJob.funding`` of a Back Test: each seat opens with no cash, so a buy spends sale money only.
FUNDED_BY_PROCEEDS = "proceeds"
#: ``RunJob.funding`` of Validation and the Portfolio Battery: the budget is the sum of the held Target Balances.
FUNDED_BY_TARGETS = "targets"
FUNDINGS = (FUNDED_BY_PROCEEDS, FUNDED_BY_TARGETS)


@dataclass(frozen=True)
class WireRows:
    """A fleet's Smart Wires in plain rows: ``wires`` as ``export_wires`` gives them and ``ledgers`` as ``export_ledgers`` does."""

    wires: tuple = ()
    ledgers: tuple = ()


def sendable(job: RunJob) -> RunJob:
    """``job`` as its process takes it: a Validation or Back Test job's bots as ``RunBot``, which unpickle with no module beside this one."""
    if job.runner not in (VALIDATION_RUNNER, BACK_TEST_RUNNER):
        return job
    bots = tuple(
        RunBot(str(bot.bot_id), str(bot.symbol), str(bot.exchange_id), str(bot.asset))
        for bot in job.bots
    )
    second = None if job.second is None else sendable(job.second)
    return replace(job, bots=bots, second=second)


def job_bots(job: RunJob) -> tuple:
    """``job``'s bots, its plan bots and the bots of its ``second``, the bots whose tablets and symbols a run reads."""
    plan_bots = tuple(getattr(job.plan, "bots", ()) or ())
    second_bots = () if job.second is None else job_bots(job.second)
    return (*job.bots, *plan_bots, *second_bots)


def program_root() -> Path:
    """The folder holding ``src``: the working folder of a run's process started from the source files."""
    return Path(__file__).resolve().parents[2]


def run_command(
    handles: tuple[int, int], flag: str = RUN_FLAG, code: str = SERVE_CODE
) -> list[str]:
    """The frozen executable with ``flag``, else this interpreter on ``code``, then both pipe ``handles``."""
    tail = [str(one) for one in handles]
    if getattr(sys, "frozen", False):
        return [sys.executable, flag, *tail]
    return [sys.executable, "-c", code, *tail]


def run_environment(environ: Optional[dict] = None) -> dict[str, str]:
    """``environ``, else this process's environment, without any setting whose name starts with ``LIVE_SETTING_PREFIX``."""
    held = os.environ if environ is None else environ
    return {
        str(name): str(value)
        for name, value in held.items()
        if not str(name).upper().startswith(LIVE_SETTING_PREFIX)
    }


def launch(
    command: list[str],
    handles: tuple[int, int],
    environment: dict[str, str],
    below_normal: bool = False,
) -> subprocess.Popen:
    """Start ``command`` with ``environment``, the process inheriting both pipe ``handles`` and nothing else, below normal priority on Windows where ``below_normal``."""
    frozen = getattr(sys, "frozen", False)
    options: dict[str, Any] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "env": environment,
        "cwd": None if frozen else str(program_root()),
    }
    if sys.platform == "win32":
        for handle in handles:
            os.set_handle_inheritable(handle, True)
        startup = subprocess.STARTUPINFO()
        startup.lpAttributeList = {"handle_list": list(handles)}
        options["startupinfo"] = startup
        options["creationflags"] = subprocess.CREATE_NO_WINDOW | (
            subprocess.BELOW_NORMAL_PRIORITY_CLASS if below_normal else 0
        )
    else:
        options["pass_fds"] = handles
    return subprocess.Popen(command, **options)


def pipe_end(handle: int, readable: bool) -> Any:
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
        self._holds_live = False

    @property
    def pid(self) -> Optional[int]:
        """The process id of ``_process``, None before ``start``."""
        return None if self._process is None else self._process.pid

    def start(self) -> None:
        """Make the two pipes, ``HOLD.began``, launch the process on their far ends and start the ``READER_THREAD_NAME`` thread."""
        from .live_pause import HOLD

        if getattr(sys, "frozen", False) and not FROZEN_HOOK_LOADED:
            self._call(LOST, NO_HOOK_TEXT)
            return
        control_far, self._control = multiprocessing.Pipe(duplex=False)
        self._messages, messages_far = multiprocessing.Pipe(duplex=False)
        handles = (control_far.fileno(), messages_far.fileno())
        self._holds_live = HOLD.began(self.job.run)
        try:
            self._process = launch(run_command(handles), handles, run_environment())
        except BaseException:
            self._end_live_hold()
            raise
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

    def _end_live_hold(self) -> None:
        """``HOLD.ended`` once, for a run ``start`` made ``HOLD.began`` answer True."""
        from .live_pause import HOLD

        if self._holds_live:
            self._holds_live = False
            HOLD.ended(self.job.run)

    def _read(self) -> None:
        """``_read_messages``, then ``_end_live_hold`` however the reading ends."""
        try:
            self._read_messages()
        finally:
            self._end_live_hold()

    def _read_messages(self) -> None:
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
    votes: Callable[[Any], Any],
    copy_fill: Callable[[Any], Any],
    candles: Optional[Callable[[Any], Any]] = None,
) -> dict[str, Callable[..., Any]]:
    """The handlers of a Validation or Back Test ``RunProcess``; ``held["wires"]`` takes the ``WireRows`` sent back, and ``candles`` each ``RunCandles``."""
    from .run_feed import COPY_FILL, RUN_CANDLES, VOTES

    def done(outcome: Any, wires: Any) -> None:
        held["wires"] = wires
        finished(outcome)

    def broke(text: str, wires: Any = None) -> None:
        if wires is not None:
            held["wires"] = wires
        line(failed_line(text), "error")
        finished(None)

    handlers: dict[str, Callable[..., Any]] = {
        LINE: line,
        TRADE: trade,
        STATS: stats,
        VOTES: votes,
        COPY_FILL: copy_fill,
        FINISHED: done,
        FAILED: broke,
        LOST: broke,
    }
    if candles is not None:
        handlers[RUN_CANDLES] = candles
    return handlers


def battery_handlers(
    line: Callable[[str, str], Any],
    trade: Callable[[Any], Any],
    stats: Callable[[Any], Any],
    started: Callable[[str, Any], Any],
    portfolio_finished: Callable[[str, Any], Any],
    venue_call: Callable[[Any], Any],
    finished: Callable[[Any], Any],
    failed_line: Callable[[str], str],
    votes: Callable[[Any], Any],
) -> dict[str, Callable[..., Any]]:
    """The handlers of a Portfolio Battery ``RunProcess``; a failed or lost run writes ``failed_line`` only."""
    from .run_feed import VOTES

    def done(outcome: Any, _wires: Any) -> None:
        finished(outcome)

    def broke(text: str, _wires: Any = None) -> None:
        line(failed_line(text), "error")

    return {
        LINE: line,
        TRADE: trade,
        STATS: stats,
        VOTES: votes,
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
    """Each bot id of ``job_bots`` and its symbol, for the sim log writer."""
    return {str(bot.bot_id): str(bot.symbol) for bot in job_bots(job)}


def seat_config(record: Any) -> tuple[str, Any]:
    """``record``'s bot id, and its settings as the copy's ``restored_config``, None where the restore reads none."""
    from .clone.trading.container.restore import restored_config, restored_mode

    held = record if isinstance(record, dict) else {}
    bot_id = str(held.get("bot_id") or "")
    settings = held.get("config")
    mode = restored_mode(settings) if isinstance(settings, dict) else None
    try:
        config = None if mode is None else restored_config(mode, settings)
    except (ValueError, TypeError):
        config = None
    return bot_id, config


def asset_rows(
    entries: Sequence[Any], root: Path, exchange_id: str, asset: str
) -> list:
    """Every candle of ``asset``'s 5-minute tablets on ``exchange_id`` under ``root``, by year; empty where one does not read."""
    from .clone.venue import tablet_rows
    from .tablet_check import native_entries

    try:
        return [
            row
            for entry in native_entries(entries, exchange_id, asset)
            for row in tablet_rows(root, entry.asset, entry.year, entry.exchange_id)
        ]
    except ValueError:
        return []


def seat_kwargs(record: Any, bot_id: str, config: Any) -> dict:
    """The copy's ``phantom_restore_kwargs`` of ``record`` for a Scrumming ``config``, and none for any other."""
    from .clone.trading.container.config import BotMode, phantom_restore_kwargs

    held = record if isinstance(record, dict) else {}
    if config.mode is BotMode.SCRUMMING:
        return phantom_restore_kwargs(held, bot_id)
    return {}


def copy_seats(
    records: Sequence[Any], root: Path, trades: dict
) -> tuple[list, dict[str, str]]:
    """Each of ``records`` as the copy's ``Seat`` over its market's 5-minute tablets under ``root``, with the fills ``trades`` holds for its bot after its opening laid over it, and why each bot it cannot seat does not run."""
    from .clone.trading.stone_tablets.storage import read_manifest
    from .clone.venue import RecordFill, Seat
    from .validation import trade_plan

    entries = read_manifest(root)
    seats: list = []
    unseated: dict[str, str] = {}
    for record in records:
        bot_id, config = seat_config(record)
        if config is None:
            unseated[bot_id] = NO_SETTINGS_TEXT
            continue
        asset = str(config.target_asset).upper()
        rows = asset_rows(entries, root, config.exchange_id, asset)
        if not rows:
            unseated[bot_id] = NO_COPY_TABLET_FORMAT.format(
                asset=asset, venue=config.exchange_id, root=root
            )
            continue
        plan = trade_plan(trades.get(bot_id, []), int(rows[0][0]))
        if not plan.answered:
            unseated[bot_id] = NO_LATER_FILL_TEXT if plan.opening else NO_FILL_TEXT
            continue
        kwargs = seat_kwargs(record, bot_id, config)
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


@dataclass(frozen=True)
class SeatSpan:
    """One seated bot as the run's process plans it: its market, its tablet's first candle, its span and its Target Balance, without the tablet's rows."""

    bot_id: str
    exchange_id: str
    symbol: str
    asset_class: str
    first_ms: int
    start_ms: int
    end_ms: int
    target_usd: float


def seat_spans(
    records: Sequence[Any], root: Path, trades: dict
) -> tuple[list[SeatSpan], dict[str, str]]:
    """``copy_seats`` of each of ``records`` one at a time, each seat kept as its ``SeatSpan``, and why each bot it cannot seat does not run."""
    spans: list[SeatSpan] = []
    unseated: dict[str, str] = {}
    for record in records:
        seats, missed = copy_seats([record], root, trades)
        unseated.update(missed)
        spans.extend(
            SeatSpan(
                bot_id=seat.bot_id,
                exchange_id=str(seat.config.exchange_id),
                symbol=str(seat.config.symbol),
                asset_class=str(seat.config.asset_class),
                first_ms=int(seat.rows[0][0]),
                start_ms=seat.start_ms,
                end_ms=seat.end_ms,
                target_usd=float(seat.config.target_balance or 0.0),
            )
            for seat in seats
        )
    return spans, unseated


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


def worker_jobs(
    job: RunJob,
    spans: Sequence[SeatSpan],
    trades: dict,
    live: dict,
    root: Path,
    run_name: str,
) -> list:
    """One ``bot_workers.WorkerJob`` for each of ``spans``, longest span first, each bot's cash the sum of the Target Balances of ``spans``."""
    from .bot_workers import WorkerJob
    from .validation import record_market

    records = {record_market(record)[0]: record for record in job.records}
    budget_usd = spans_budget_usd(spans)
    start_s = tape_start_s(job)
    return [
        WorkerJob(
            run_name=run_name,
            record=records[span.bot_id],
            trades=tuple(trades.get(span.bot_id, [])),
            tablet_root=str(root),
            live_rows=tuple(live.get(span.bot_id, [])),
            start_s=start_s,
            budget_usd=budget_usd,
        )
        for span in sorted(
            spans, key=lambda one: one.end_ms - one.start_ms, reverse=True
        )
    ]


def copy_baselines(
    records: Sequence[Any],
    trades: dict,
    spans: Sequence[SeatSpan],
    unseated: dict[str, str],
    outcomes: dict[str, Any],
) -> list:
    """One ``validation.BotBaseline`` for each of ``records``: the one its worker sent back in ``outcomes``, else its candles read as not run, with why."""
    from .bot_workers import SeatResult
    from .validation import CopyRows, Seated, TradePlan, bot_baseline, record_market
    from .validation import trade_plan

    by_id = {span.bot_id: span for span in spans}
    found = []
    for record in records:
        bot_id, _exchange_id, symbol = record_market(record)
        outcome = outcomes.get(bot_id)
        if isinstance(outcome, SeatResult):
            found.append(outcome.baseline)
            continue
        recorded = trades.get(bot_id, [])
        span = by_id.get(bot_id)
        if span is None:
            plan = TradePlan(before=tuple(recorded))
            reason = unseated.get(bot_id, NO_SETTINGS_TEXT)
        else:
            plan = trade_plan(recorded, span.first_ms)
            reason = str(outcome or UNOPENED_TEXT)
        found.append(
            bot_baseline(Seated(bot_id, symbol, plan, reason=reason), CopyRows(), (), 0)
        )
    return found


def run_on_copy(
    job: RunJob,
    root: Path,
    send: Callable[..., None],
    stop: threading.Event,
    history: Any,
    writer: Any,
    shipper: Any,
    collated: Optional[dict] = None,
) -> Any:
    """Run each seated bot of ``job.records`` in a worker, mark each difference, and write its rows, miss report and proposals."""
    from . import bot_workers, directed_back_test, rezero_misses, validation
    from .live_code import LiveCode
    from .market_rules_reader import fill_record
    from .sim_bus import SYSTEM_LOGGER, VALIDATION, new_run_id
    from .tablet_check import iso_minute

    def tell(text: str, level: str = LINE_LEVEL) -> None:
        send(LINE, text, level)

    run_id = new_run_id(VALIDATION)
    trades = validation.bot_trades(history, job.records)
    spans, unseated = seat_spans(job.records, root, trades)
    for bot_id, reason in unseated.items():
        tell(COPY_UNSEATED_FORMAT.format(bot_id=bot_id, reason=reason), WARNING_LEVEL)
    unread: dict = {}
    if spans:
        tell(
            COPY_START_FORMAT.format(
                count=len(spans),
                root=root,
                start=iso_minute(min(span.start_ms for span in spans)),
                end=iso_minute(max(span.end_ms for span in spans)),
            )
        )
        unread = fill_record(
            [(span.exchange_id, span.symbol, span.asset_class) for span in spans]
        )
        for text in unread.values():
            logging.getLogger(SYSTEM_LOGGER).warning("%s", text)
            tell(text, WARNING_LEVEL)
    opened = [span for span in spans if (span.exchange_id, span.symbol) not in unread]
    outcomes: dict[str, Any] = {span.bot_id: UNOPENED_TEXT for span in spans}
    if opened:
        live = validation.live_fire_rows(
            Path(history.root()).parent, {span.bot_id for span in opened}
        )
        found = bot_workers.run_jobs(
            worker_jobs(job, opened, trades, live, root, run_id),
            len(opened),
            writer,
            tell,
            stop,
            shipper,
            send,
        )
        for span in opened:
            outcome = found.get(span.bot_id, UNLAUNCHED_TEXT)
            outcomes[span.bot_id] = outcome
            if not isinstance(outcome, bot_workers.SeatResult):
                tell(
                    COPY_UNFINISHED_FORMAT.format(
                        bot_id=span.bot_id, symbol=span.symbol, reason=outcome
                    ),
                    WARNING_LEVEL,
                )
            elif outcome.end_line:
                tell(outcome.end_line)
    code = LiveCode.read(Path(history.trade_dir()).parent, collated or {})
    baselines = [
        validation.marked(one, code.mark)
        for one in copy_baselines(job.records, trades, spans, unseated, outcomes)
    ]
    misses = rezero_misses.run_misses(baselines, outcomes)
    proposals = rezero_misses.run_proposals(misses)
    tapes = run_tapes(job, root, opened, outcomes, misses, proposals)
    report = write_miss_report(writer, run_id, misses, code.mark, stop.is_set())
    tell(*directed_back_test.keep(run_id, proposals, tapes))
    run = validation.ValidationRun(
        bots=tuple(baselines),
        run_id=run_id,
        stopped=stop.is_set(),
        miss_lines=(*rezero_misses.run_lines(run_id, misses), report),
    )
    validation.log_list(run)
    rezero_misses.log_rows(run_id, misses, code.mark)
    return run


def write_miss_report(
    writer: Any, run_id: str, misses: Sequence[Any], mark: Any, stopped: bool
) -> str:
    """Write ``rezero_misses.report_text`` whole through ``writer``; answer the line naming its file, or that it was not written."""
    from . import bot_workers, rezero_misses
    from .validation import MS_PER_S

    place = rezero_misses.report_place(run_id)
    path = Path(writer.root) / place
    data = rezero_misses.report_text(
        run_id, misses, mark, stopped, int(time.time() * MS_PER_S)
    ).encode("utf-8")
    writer.write(bot_workers.WHOLE, place, data)
    if path.is_file() and path.read_bytes() == data:
        return rezero_misses.REPORT_LINE_FORMAT.format(run_id=run_id, path=path)
    return rezero_misses.UNWRITTEN_FORMAT.format(run_id=run_id, path=path)


def spans_budget_usd(spans: Sequence[SeatSpan]) -> float:
    """The sum of ``target_usd`` over ``spans``, the cash each bot of a run holds."""
    return sum(span.target_usd for span in spans)


def run_tapes(
    job: RunJob,
    root: Path,
    opened: Sequence[SeatSpan],
    outcomes: dict[str, Any],
    misses: Sequence[Any],
    proposals: Sequence[Any],
) -> Any:
    """The ``RunTapes`` of ``proposals``: each proposed bot's record, span and ``BotMisses.row``, or None with none."""
    from .directed_back_test import RunTapes
    from .validation import record_market

    proposed = {one.bot_id for one in proposals}
    if not proposed:
        return None
    records = {record_market(record)[0]: record for record in job.records}
    return RunTapes(
        tablet_root=str(root),
        start_s=tape_start_s(job),
        budget_usd=spans_budget_usd(opened),
        records={bot_id: records[bot_id] for bot_id in proposed if bot_id in records},
        spans={
            span.bot_id: (
                span.start_ms,
                min(span.end_ms, int(outcomes[span.bot_id].reached_ms)),
            )
            for span in opened
            if span.bot_id in proposed
        },
        read={one.bot_id: one.row() for one in misses if one.bot_id in proposed},
    )


def validate(
    job: RunJob,
    send: Callable[..., None],
    stop: threading.Event,
    writer: Any,
    shipper: Any,
) -> Any:
    """Validation: ``bring_current`` over ``job``'s bots, ``ytd_snapshot.collate`` of their records, then ``run_on_copy`` with the collated records."""
    from . import ytd_snapshot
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
    shipper.ship()
    collated = ytd_snapshot.collate(
        history,
        list(job.records),
        ytd_snapshot.snapshot_path(),
        lambda text: send(LINE, text, LINE_LEVEL),
        stop.is_set,
    )
    shipper.ship()
    return run_on_copy(
        job, checked.root, send, stop, history, writer, shipper, collated
    )


def _outcome(
    job: RunJob,
    bus: Any,
    send: Callable[..., None],
    stop: threading.Event,
    symbols: dict[str, str],
) -> Any:
    """Run ``portfolio_battery.run_battery`` over ``job``'s tablets, plan and span."""
    from . import portfolio_battery
    from .read_only_connector import ReadOnlyConnector
    from .tablet_source import TabletSource

    tablets = TabletSource(Path(job.tablet_root))

    def trade(one: Any) -> None:
        send(TRADE, one)

    def progress(text: str) -> None:
        send(LINE, text, LINE_LEVEL)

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
    """The first candle, in epoch seconds, of the tablets under ``job.tablet_root`` that ``job_bots`` read; None where they read none."""
    from .clone.trading.stone_tablets.storage import read_manifest
    from .sim_bus import MS_PER_S

    wanted = {(str(bot.asset).upper(), str(bot.exchange_id)) for bot in job_bots(job)}
    firsts = [
        int(entry.first_ts_ms)
        for entry in read_manifest(Path(job.tablet_root))
        if (str(entry.asset).upper(), str(entry.exchange_id)) in wanted
        and int(entry.first_ts_ms) > 0
    ]
    return min(firsts) / MS_PER_S if firsts else None


def walk_votes(data: Any) -> Any:
    """The ``RunVotes`` of one walk's ``VOTING_TOPIC`` event ``data``, its panel rebuilt for ``summary_row``; None with no panel."""
    from ..trading.indicators.types import Signal, VotingSummary
    from ..trading.phantom_balance import summary_row
    from .run_feed import MS_PER_S, run_votes

    held = data if isinstance(data, dict) else {}
    panel = dict(held.get("panel") or {})
    if not panel:
        return None
    signals = [
        Signal(**one) for one in panel.pop("signals", []) if isinstance(one, dict)
    ]
    summary = VotingSummary(signals=signals, **panel)
    return run_votes(
        held.get("bot_id"),
        held.get("symbol"),
        summary.timeframe,
        int(held.get("candle_ts_ms") or 0) / MS_PER_S,
        {summary.timeframe: {**summary_row(summary), "locks": []}},
    )


class VotesRelay:
    """Sends each bot's newest ``walk_votes`` as ``VOTES`` once per ``every_s``, and every held one on ``flush``."""

    def __init__(self, send: Callable[..., None], every_s: float) -> None:
        self._send = send
        self._every_s = float(every_s)
        self._pending: dict[str, Any] = {}
        self._sent_at = time.monotonic()

    def take(self, event: Any) -> None:
        """Hold the ``walk_votes`` of ``event`` as its bot's newest, then ``flush`` once ``every_s`` has passed."""
        votes = walk_votes(getattr(event, "data", None))
        if votes is None:
            return
        self._pending[votes.bot_id] = votes
        if time.monotonic() - self._sent_at >= self._every_s:
            self.flush()

    def flush(self) -> None:
        """Send every held ``RunVotes`` through ``_send`` and empty ``_pending``."""
        from .run_feed import VOTES

        for votes in self._pending.values():
            self._send(VOTES, votes)
        self._pending.clear()
        self._sent_at = time.monotonic()


def live_routes(
    sink: Any, bus: Any, relay: StatsRelay, votes: VotesRelay
) -> Callable[[], None]:
    """Hand ``set_sink`` the run's ``sink``, ``relay`` each ``STATS_TOPIC`` event and ``votes`` each ``VOTING_TOPIC`` event; answers the call undoing it."""
    from ..core.signal_contract import set_sink
    from .back_test import STATS_TOPIC
    from .sim_bus import VOTING_TOPIC

    set_sink(sink)
    bus.subscribe(STATS_TOPIC, relay.take)
    bus.subscribe(VOTING_TOPIC, votes.take)
    return lambda: set_sink(None)


def run_copy(
    job: RunJob,
    send: Callable[..., None],
    stop: threading.Event,
    kind: str,
    start_s: Optional[float],
    symbols: dict[str, str],
    body: Callable[..., Any],
    opening: Optional[Callable[[], str]] = None,
) -> None:
    """Run ``body`` under ``held_run`` and ``held_trade_dir``, after ``opening``'s line; ship logs through ``SetWriter``; send ``FINISHED`` with the outcome's ``wires``, else the job's, or ``FAILED``."""
    from . import bot_workers
    from .clone.bubble import RunClock, held_clock
    from .clone.core.log_paths import LOG_ROOT_ENV, get_log_root
    from .sim_bus import LOGS_LINE_FORMAT, held_run, new_run_id, new_sim_bus
    from .ytd_trade_source import held_trade_dir, live_trade_dir

    tell = logged(send)
    name = new_run_id(kind)
    writer = bot_workers.SetWriter(get_log_root())
    outcome: Any = None
    failure: Optional[str] = None
    with held_trade_dir(live_trade_dir()), bot_workers.private_log_root() as own:
        os.environ[LOG_ROOT_ENV] = str(own)
        shipper = bot_workers.LogShipper(own, writer.write)
        try:
            with held_run(
                name,
                new_sim_bus(),
                lambda bot_id: symbols.get(str(bot_id), ""),
                start_s,
            ):
                try:
                    if opening is not None:
                        tell(LINE, opening(), LINE_LEVEL)
                    tell(
                        LINE,
                        LOGS_LINE_FORMAT.format(
                            run=job.run, path=writer.root, name=name
                        ),
                        LINE_LEVEL,
                    )
                    outcome = body(job, tell, stop, writer, shipper)
                except Exception as exc:
                    logger.exception("%s run failed: %s", job.run, exc)
                    failure = str(exc)
        finally:
            os.environ.pop(LOG_ROOT_ENV, None)
            with held_clock(RunClock(time.time() if start_s is None else start_s)):
                shipper.ship()
            writer.close()
    if failure is not None:
        tell(FAILED, failure, job.wires)
        return
    wires = getattr(outcome, "wires", None)
    tell(FINISHED, outcome, job.wires if wires is None else wires)


def run_validation(
    job: RunJob, send: Callable[..., None], stop: threading.Event
) -> None:
    """Run ``validate`` through ``run_copy`` from ``tape_start_s``, its first line the History data's ``span_line``."""
    from .sim_bus import VALIDATION
    from .ytd_trade_source import YtdTradeSource, span_line

    run_copy(
        job,
        send,
        stop,
        VALIDATION,
        tape_start_s(job),
        job_symbols(job),
        validate,
        lambda: span_line(YtdTradeSource().named_span()),
    )


def run_directed(job: RunJob, send: Callable[..., None], stop: threading.Event) -> None:
    """Run ``job.plan`` through ``directed_back_test.run`` under ``run_copy``; send ``FAILED`` where it is no ``ExperimentalConfiguration``."""
    from . import directed_back_test
    from .sim_bus import BACK_TEST

    configuration = job.plan
    if not isinstance(configuration, directed_back_test.ExperimentalConfiguration):
        send(FAILED, directed_back_test.NO_CONFIGURATION_TEXT, job.wires)
        return
    proposal = configuration.proposal
    run_copy(
        job,
        send,
        stop,
        BACK_TEST,
        configuration.start_s,
        {proposal.bot_id: proposal.symbol},
        directed_back_test.run,
    )


def run_back_test(
    job: RunJob, send: Callable[..., None], stop: threading.Event
) -> None:
    """Run ``user_back_test.run`` through ``run_copy`` from ``tape_start_s``, a User Directed Back Test of ``job.records``."""
    from . import user_back_test
    from .sim_bus import BACK_TEST

    run_copy(
        job,
        send,
        stop,
        BACK_TEST,
        tape_start_s(job),
        job_symbols(job),
        user_back_test.run,
    )


def run_job(job: RunJob, send: Callable[..., None], stop: threading.Event) -> None:
    """Run ``job`` on its own copy ``EventBus`` under the name ``new_run_id`` gives it, which ``held_run`` holds over the Simulator's logs, its clock starting at ``tape_start_s``.

    Validation runs through ``run_validation``, a Directed Back Test through ``run_directed`` and a Back Test through ``run_back_test``; a Portfolio Battery walk, which runs Live's modules, takes ``live_routes`` for the run.
    """
    from .sim_bus import LOGS_LINE_FORMAT, PORTFOLIO_BATTERY, held_run
    from .sim_bus import new_run_id, new_sim_bus

    if job.runner == VALIDATION_RUNNER:
        run_validation(job, send, stop)
        return
    if job.runner == DIRECTED_RUNNER:
        run_directed(job, send, stop)
        return
    if job.runner == BACK_TEST_RUNNER:
        run_back_test(job, send, stop)
        return
    symbols = job_symbols(job)
    bus = new_sim_bus()
    tell = logged(send)
    name = new_run_id(PORTFOLIO_BATTERY)
    with held_run(
        name, bus, lambda bot_id: symbols.get(str(bot_id), ""), tape_start_s(job)
    ) as run:
        relay = StatsRelay(tell, job.stats_every_s)
        votes = VotesRelay(tell, job.stats_every_s)
        unroute = live_routes(run.sink, bus, relay, votes)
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
            votes.flush()
            tell(FAILED, str(exc), job.wires)
            return
        finally:
            unroute()
        relay.flush()
        votes.flush()
        tell(FINISHED, outcome, job.wires)


def watch_stop(control: Any, stop: threading.Event) -> None:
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
    control = pipe_end(int(sys.argv[-2]), readable=True)
    messages = pipe_end(int(sys.argv[-1]), readable=False)
    job = control.recv()
    if not isinstance(job, RunJob):
        return 2
    stop = threading.Event()
    threading.Thread(
        target=watch_stop, args=(control, stop), name=STOP_THREAD_NAME, daemon=True
    ).start()
    try:
        run_job(job, MessageSender(messages).send, stop)
    except OSError:
        return 1
    return 0
