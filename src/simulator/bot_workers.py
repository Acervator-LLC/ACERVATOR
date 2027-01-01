"""A run's seated bots side by side: ``run_side_by_side`` runs each job in a worker process of its own, and ``SetWriter`` writes every line into the one log set."""

from __future__ import annotations

import ctypes
import inspect
import logging
import multiprocessing
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass, replace
from multiprocessing import connection
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, Sequence

logger = logging.getLogger("acervator.simulator.bot_workers")

#: What the interpreter runs as a worker's process when started from the source files.
WORKER_CODE = "from src.simulator.bot_workers import serve_worker; raise SystemExit(serve_worker())"
#: A piece of bytes a writer appended to a file of the log set.
CHUNK = "chunk"
#: A file of the log set its writer replaces whole.
WHOLE = "whole"
PROGRESS = "progress"
DONE = "done"
#: Seconds of the computer's clock between two ``PROGRESS`` messages of one worker.
WORKER_BEAT_S = 1.0
#: Seconds of the computer's clock between two ships of the run's own process.
SHIP_EVERY_S = 1.0
#: Seconds ``run_side_by_side`` waits on its workers' pipes before it reads the stop and the time.
WAIT_S = 0.5
#: The share of the computer's memory a further worker may not take it past.
MEMORY_CEILING = 0.75
#: How far below normal a worker's process runs on a computer that sets a niceness.
WORKER_NICENESS = 10
#: The suffix the copy's rotated backups carry: ``.1`` and every higher number.
BACKUP = re.compile(r"\.[1-9][0-9]*$")
#: The folders of the set whose files Live's writers never rotate.
UNROTATED = ("trade/history/", "trade/pnl/")
SYSTEM_LOG_FILE = "system.log"
#: A worker's line when its process ended before it sent ``DONE``.
LOST_FORMAT = "its worker process ended with exit code {code} before its run ended"
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


@dataclass(frozen=True)
class WorkerJob:
    """What one bot's worker runs: the run's name, the bot's seated ``record`` and recorded ``trades``, its tablets, Live's gate rows at its fills, and the run's budget."""

    run_name: str
    record: dict
    trades: tuple
    tablet_root: str
    live_rows: tuple
    start_s: Optional[float]
    budget_usd: float
    #: True for a Directed Back Test, whose seat's venue fills an order in a candle the record holds no fill in.
    fills_beyond_record: bool = False

    @property
    def key(self) -> str:
        """The bot id of ``record``, which names this job's ``Worker``."""
        return str(self.record.get("bot_id") or "")

    @property
    def bot_ids(self) -> tuple[str, ...]:
        """``key`` alone, the one bot this job's ``Worker`` runs."""
        return (self.key,)

    @property
    def worker_names(self) -> tuple[str, ...]:
        """``bot_ids``, the names this job's ``Worker`` sends ``PROGRESS`` under."""
        return self.bot_ids


#: One bot of one path among a run's workers: the bot id, then the path's number.
PATH_NAME_FORMAT = "{bot_id} path {number}"


@dataclass(frozen=True)
class BackTestJob:
    """What one User Directed Back Test worker runs: the run's name, each bot's ``records``, their tablets, ``funding``, ``wires`` and ``path``."""

    run_name: str
    records: tuple
    tablet_root: str
    start_s: Optional[float]
    funding: str
    budget_usd: float
    stats_every_s: float
    #: The ``run_process.WireRows`` that name a bot of ``records``, None for a bot that runs alone.
    wires: Any = None
    #: ``RunJob.weights``, the TA Weights each Scrumming bot of ``records`` votes at.
    weights: Optional[dict] = None
    #: The ``price_paths.PricePath`` each seat plays; None plays each tablet forward alone.
    path: Any = None
    #: True where this job's worker sends its bots' fills, votes and figures to the tab.
    shown: bool = True

    @property
    def bot_ids(self) -> tuple[str, ...]:
        """The bot id of each of ``records``, in their order."""
        return tuple(str(one.get("bot_id") or "") for one in self.records)

    @property
    def path_number(self) -> int:
        """The number of ``path``, 0 with none."""
        return int(self.path.number) if self.path is not None else 0

    def named(self, bot_id: str) -> str:
        """``bot_id`` under ``PATH_NAME_FORMAT`` with ``path_number``; ``bot_id`` alone with no ``path``."""
        if self.path is None:
            return str(bot_id)
        return PATH_NAME_FORMAT.format(bot_id=bot_id, number=self.path_number)

    @property
    def worker_names(self) -> tuple[str, ...]:
        """``named`` of each of ``bot_ids``, the names this job's ``Worker`` sends ``PROGRESS`` under."""
        return tuple(self.named(one) for one in self.bot_ids)

    @property
    def key(self) -> str:
        """The first of ``worker_names``, which names this job's ``Worker``."""
        return self.worker_names[0] if self.bot_ids else ""


@dataclass(frozen=True)
class BotEnd:
    """One bot of a ``BackTestJob`` at its worker's end: its span, its own fills summed, its refused orders, or ``reason``."""

    bot_id: str
    symbol: str
    mode: str = ""
    start_ms: int = 0
    reached_ms: int = 0
    end_line: str = ""
    sales: int = 0
    buys: int = 0
    units_sold: float = 0.0
    units_bought: float = 0.0
    #: Each sale's proceeds less each buy's cost and every fee, in the market's quote currency.
    cash_moved: float = 0.0
    fees: float = 0.0
    refusals: tuple = ()
    #: Why the bot did not run, empty where it ran.
    reason: str = ""
    #: The number of the ``price_paths.PricePath`` the bot played, 0 with none.
    path: int = 0
    #: The units ``SeatRun.fund`` deposited: the bot's asset, or an Extractor's base currency.
    units_opened: float = 0.0
    #: ``units_opened`` and the bot's own fills: its asset's units, or an Extractor's base currency.
    units_held: float = 0.0


@dataclass(frozen=True)
class BackTestResult:
    """What one ``BackTestJob``'s worker sends back: each bot's ``BotEnd``, the clock it reached, its ``run_process.WireRows`` and each ``MarketReading``."""

    bots: tuple
    reached_ms: int
    wires: Any = None
    #: One ``user_back_test.MarketReading`` for each market the worker's venue accounts hold.
    markets: tuple = ()


@dataclass(frozen=True)
class SeatResult:
    """What one bot's worker sends back: its end line, its clock at the end, its fills, its ``BotBaseline`` and its ``rezero_misses.BotMisses``."""

    bot_id: str
    end_line: str
    reached_ms: int
    fills: int
    baseline: Any
    misses: Any = None
    #: Each ``rezero_misses.Fill`` of the account, booked recorded fills among them, where ``fills_beyond_record``.
    made: tuple = ()
    #: Each ``rezero_misses.Fill`` of ``TabletVenue.beyond``, filled in a candle the record holds no fill in.
    beyond: tuple = ()
    #: The units ``TabletVenue.units_held`` reads: held before the account's first fill.
    units_opened: float = 0.0
    #: The units ``TabletVenue.units_held`` reads: held at the run's end.
    units_held: float = 0.0


@dataclass(frozen=True)
class Ladder:
    """How Live's writer of one file rotates it: ``max_bytes`` and ``backups``, a signal file's ``max_age_s``, and whether it checks per line or per handler record."""

    max_bytes: int = 0
    backups: Optional[int] = 0
    max_age_s: float = 0.0
    per_line: bool = False
    handler: bool = False


def ladders() -> dict[str, Ladder]:
    """Each file of the set whose writer is not an ``NDJSONWriter``, by its path in the set, with that writer's ``Ladder``."""
    from .clone.core import logging_engine, signal_contract
    from .clone.core.log_paths import get_console_dir, resolve_log_root
    from .sim_bus import RUN_LOG_FILE, SIGNALS_DIR, SIGNALS_FILE, SIMULATOR_DIR

    system = Ladder(
        logging_engine.SYSTEM_LOG_MAX_BYTES,
        logging_engine.SYSTEM_LOG_BACKUP_COUNT,
        handler=True,
    )
    signals = signal_contract.SignalSink(path=Path(SIGNALS_DIR) / SIGNALS_FILE)
    digest = signals.digest_path
    console = get_console_dir().relative_to(resolve_log_root()).as_posix()
    held = {
        f"{console}/{SYSTEM_LOG_FILE}": system,
        f"{SIMULATOR_DIR}/{RUN_LOG_FILE}": system,
        f"{SIGNALS_DIR}/{SIGNALS_FILE}": Ladder(
            signal_contract.MAX_FILE_BYTES,
            signal_contract.FILE_BACKUP_COUNT,
            signal_contract.MAX_FILE_AGE_SECONDS,
        ),
    }
    if digest is not None:
        held[digest.as_posix()] = Ladder(
            signal_contract.DIGEST_FILE_BYTES,
            signal_contract.DIGEST_BACKUP_COUNT,
            signal_contract.MAX_FILE_AGE_SECONDS,
        )
    return held


def ndjson_ladder(place: str) -> Ladder:
    """The ``Ladder`` of the ``NDJSONWriter`` of ``place``: its default ``max_bytes`` and the copy's ``backups_kept``."""
    from .clone.core.logging_engine import NDJSONWriter, backups_kept

    defaults = inspect.signature(NDJSONWriter).parameters
    return Ladder(
        int(defaults["max_bytes"].default),
        backups_kept(Path(place).name),
        per_line=True,
    )


def roll(path: Path, ladder: Ladder) -> None:
    """Rotate ``path`` with the copy's ``rotate_log`` per line, else as its ``SignalSink`` rotates, at the ``ladder``'s figures."""
    from .clone.core.logging_engine import rotate_log
    from .clone.core.signal_contract import SignalSink

    if ladder.per_line:
        rotate_log(path, ladder.max_bytes, ladder.backups)
        return
    SignalSink._roll(path, ladder.max_bytes, int(ladder.backups or 0), ladder.max_age_s)


class SetWriter:
    """The one writer of the log set under ``root``: ``write`` appends each shipped piece as Live's writer of that file rotates it."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self._ladders: Optional[dict[str, Ladder]] = None
        self._handlers: dict[str, logging.Handler] = {}

    def ladder_of(self, place: str) -> Ladder:
        """The ``Ladder`` of the file at ``place`` in the set."""
        if self._ladders is None:
            self._ladders = ladders()
        held = self._ladders.get(place)
        if held is not None:
            return held
        if place.startswith(UNROTATED):
            return Ladder()
        return ndjson_ladder(place)

    def write(self, kind: str, place: str, data: bytes) -> None:
        """Replace the file at ``place`` with ``data`` for a ``WHOLE`` piece, else append ``data`` to it; a refused write goes to ``logger``."""
        from .clone.core.io_utils import atomic_write_bytes

        path = self.root / place
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            if kind == WHOLE:
                atomic_write_bytes(path, data)
            else:
                self._append(place, path, data)
        except OSError as exc:
            logger.warning("the Simulator's log set refused %s: %s", place, exc)

    def _append(self, place: str, path: Path, data: bytes) -> None:
        """Append ``data`` to ``path``, rolling it first as its ``Ladder`` says."""
        ladder = self.ladder_of(place)
        if ladder.handler:
            handler = self._handler(place, path, ladder)
            for line in data.decode("utf-8", errors="replace").split("\n")[:-1]:
                record = logging.makeLogRecord({"msg": line.removesuffix("\r")})
                handler.handle(record)
            return
        pieces = data.splitlines(keepends=True) if ladder.per_line else [data]
        for piece in pieces:
            if ladder.max_bytes:
                roll(path, ladder)
            with open(path, "ab") as handle:
                handle.write(piece)

    def _handler(self, place: str, path: Path, ladder: Ladder) -> logging.Handler:
        """The copy's ``SizeBoundedFileHandler`` of ``path``, opened once, writing each shipped line as it came."""
        from .clone.core.logging_engine import SizeBoundedFileHandler

        held = self._handlers.get(place)
        if held is None:
            held = SizeBoundedFileHandler(
                path,
                maxBytes=ladder.max_bytes,
                backupCount=ladder.backups,
                encoding="utf-8",
                errors="replace",
            )
            held.setFormatter(logging.Formatter("%(message)s"))
            self._handlers[place] = held
        return held

    def close(self) -> None:
        """Close each handler ``_handler`` opened."""
        for handler in self._handlers.values():
            handler.close()
        self._handlers.clear()


class LogShipper:
    """Sends ``send`` each piece the writers under ``root`` added since the last ``ship``, and removes each rotated backup once its lines are sent."""

    def __init__(self, root: Path, send: Callable[[str, str, bytes], None]) -> None:
        self.root = Path(root)
        self._send = send
        self._tails: dict[str, tuple[int, int]] = {}
        self._wholes: dict[str, tuple[int, int, int]] = {}
        self._due = 0.0

    def ship_due(self) -> None:
        """``ship`` once ``SHIP_EVERY_S`` has passed since the last ship."""
        if time.monotonic() >= self._due:
            self.ship()
            self._due = time.monotonic() + SHIP_EVERY_S

    def ship(self) -> None:
        """Send every new piece of every file under ``root``."""
        from .clone.exchange.history_store import READS_SUFFIX

        if not self.root.is_dir():
            return
        for path in sorted(self.root.rglob("*")):
            if path.name.startswith(".") or BACKUP.search(path.name):
                continue
            if not path.is_file():
                continue
            place = path.relative_to(self.root).as_posix()
            if path.name.endswith(READS_SUFFIX):
                self._ship_whole(place, path)
            else:
                self._ship_tail(place, path)

    def _ship_whole(self, place: str, path: Path) -> None:
        """Send ``path`` whole when its id, size or time moved since it was last sent."""
        held = path.stat()
        mark = (held.st_ino, held.st_size, held.st_mtime_ns)
        if self._wholes.get(place) != mark:
            self._send(WHOLE, place, path.read_bytes())
            self._wholes[place] = mark

    def _ship_tail(self, place: str, path: Path) -> None:
        """Send what ``path`` gained, first sending the rest of each file its writer rotated away, then remove ``path``'s backups."""
        held = path.stat()
        file_id, offset = self._tails.get(place, (0, 0))
        if place not in self._tails or held.st_ino != file_id or held.st_size < offset:
            for older in self._rotated(path, file_id):
                self._send_from(place, older, offset, whole_lines=False)
                offset = 0
            offset = 0
        offset += self._send_from(place, path, offset, whole_lines=True)
        self._tails[place] = (held.st_ino, offset)
        for older in self._backups(path):
            older.unlink(missing_ok=True)

    @staticmethod
    def _backups(path: Path) -> list[Path]:
        """Each rotated file of ``path`` the copy's ``numbered_backups`` lists, ``.1`` first."""
        from .clone.core.logging_engine import numbered_backups

        return [
            path.with_name(f"{path.name}.{number}")
            for number in sorted(numbered_backups(path))
        ]

    @staticmethod
    def _rotated(path: Path, file_id: int) -> list[Path]:
        """The backups of ``path`` from the one holding ``file_id`` to ``.1``, oldest first; every backup where none holds ``file_id``."""
        present = LogShipper._backups(path)
        for at, one in enumerate(present):
            if file_id and one.stat().st_ino == file_id:
                return list(reversed(present[: at + 1]))
        return list(reversed(present))

    def _send_from(self, place: str, path: Path, offset: int, whole_lines: bool) -> int:
        """Send ``path`` from ``offset``, to its last newline where ``whole_lines``; answer the bytes sent."""
        with open(path, "rb") as handle:
            handle.seek(offset)
            data = handle.read()
        if whole_lines:
            data = data[: data.rfind(b"\n") + 1]
        if data:
            self._send(CHUNK, place, data)
        return len(data)


@contextmanager
def private_log_root() -> Iterator[Path]:
    """A new folder in the computer's temporary folder for one process's log writers, removed with all it holds at the block's end."""
    root = Path(tempfile.mkdtemp(prefix="acervator-sim-logs-"))
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def worker_environment(root: Path) -> dict[str, str]:
    """``run_environment`` with the copy's ``LOG_ROOT_ENV`` naming ``root``, so a worker's copy writes its logs under ``root``."""
    from .clone.core.log_paths import LOG_ROOT_ENV
    from .run_process import run_environment

    held = run_environment()
    held[LOG_ROOT_ENV] = str(root)
    return held


class MemoryStatus(ctypes.Structure):
    """``MEMORYSTATUSEX``, which Windows' ``GlobalMemoryStatusEx`` fills."""

    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class ProcessMemory(ctypes.Structure):
    """``PROCESS_MEMORY_COUNTERS``, which Windows' ``GetProcessMemoryInfo`` fills."""

    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def meminfo_bytes(fields: Sequence[str]) -> dict[str, int]:
    """Each of ``fields`` that ``/proc/meminfo`` holds, in bytes; empty where it does not read."""
    try:
        lines = Path("/proc/meminfo").read_text(encoding="ascii").splitlines()
    except OSError:
        return {}
    found: dict[str, int] = {}
    for line in lines:
        name, _colon, value = line.partition(":")
        if name.strip() in fields and value.split():
            found[name.strip()] = int(value.split()[0]) * 1024
    return found


def memory_bytes() -> Optional[tuple[int, int]]:
    """The computer's total and free memory in bytes, from Windows or ``/proc/meminfo``; None where neither reads."""
    if sys.platform == "win32":
        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return int(status.ullTotalPhys), int(status.ullAvailPhys)
        return None
    held = meminfo_bytes(("MemTotal", "MemAvailable"))
    if "MemTotal" in held and "MemAvailable" in held:
        return held["MemTotal"], held["MemAvailable"]
    return None


def process_bytes(pid: int) -> Optional[int]:
    """The working set of the process ``pid`` in bytes, from Windows or ``/proc``; None where neither reads."""
    if sys.platform == "win32":
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return None
        try:
            counters = ProcessMemory()
            counters.cb = ctypes.sizeof(ProcessMemory)
            if not ctypes.windll.psapi.GetProcessMemoryInfo(
                handle, ctypes.byref(counters), counters.cb
            ):
                return None
            return int(counters.WorkingSetSize)
        finally:
            kernel.CloseHandle(handle)
    try:
        lines = Path(f"/proc/{pid}/status").read_text(encoding="ascii").splitlines()
    except OSError:
        return None
    for line in lines:
        name, _colon, value = line.partition(":")
        if name == "VmRSS" and value.split():
            return int(value.split()[0]) * 1024
    return None


def room_for_one(memory: Optional[tuple[int, int]], largest: int) -> bool:
    """True where one more worker of ``largest`` bytes keeps the computer's memory under ``MEMORY_CEILING``, or where ``memory`` does not read."""
    if memory is None:
        return True
    total, free = memory
    return (total - free) + largest <= total * MEMORY_CEILING


def worker_count(bots: int) -> int:
    """How many of ``bots`` run at once: ``sim_options.simultaneous_bots``, at least one and at most ``bots``."""
    from .sim_options import simultaneous_bots

    return max(1, min(bots, simultaneous_bots()))


class Worker:
    """One job's worker process: ``start`` launches it on its own log folder ``root`` and sends its ``WorkerJob`` or ``BackTestJob``."""

    def __init__(self, job: WorkerJob | BackTestJob, root: Path) -> None:
        self.job = job
        self.root = root
        self.bot_id = job.key
        self.bot_ids = job.worker_names
        self.process: Any = None
        self.control: Any = None
        self.messages: Any = None

    def start(self) -> None:
        """Make the two pipes, launch the worker below normal priority on their far ends, and send ``job``."""
        from .run_process import WORKER_FLAG, launch, run_command

        control_far, self.control = multiprocessing.Pipe(duplex=False)
        self.messages, messages_far = multiprocessing.Pipe(duplex=False)
        handles = (control_far.fileno(), messages_far.fileno())
        try:
            self.process = launch(
                run_command(handles, WORKER_FLAG, WORKER_CODE),
                handles,
                worker_environment(self.root),
                below_normal=True,
            )
        finally:
            control_far.close()
            messages_far.close()
        self.control.send(self.job)

    def working_set(self) -> int:
        """``process_bytes`` of this worker's process, 0 where it does not read."""
        return process_bytes(int(self.process.pid)) or 0

    def stop(self) -> None:
        """Send ``STOP_REQUEST``; a closed pipe means the worker already ended."""
        from .run_process import STOP_REQUEST

        try:
            self.control.send((STOP_REQUEST,))
        except (OSError, ValueError):
            logger.debug("the worker of %s took no stop request", self.bot_id)

    def close(self) -> int:
        """Wait for the process, close both pipes and remove ``root``; answer its exit code."""
        code = int(self.process.wait())
        self.messages.close()
        self.control.close()
        shutil.rmtree(self.root, ignore_errors=True)
        return code


class SideProgress:
    """Each running bot's newest clock and fills, told as one line through ``tell`` once per ``every_s``."""

    def __init__(self, tell: Callable[[str], None], total: int, every_s: float) -> None:
        self._tell = tell
        self._total = total
        self._every_s = float(every_s)
        self._sent_at = time.monotonic()
        self.clocks: dict[str, float] = {}
        self.fills: dict[str, int] = {}

    def take(self, bot_id: str, now_s: float, fills: int) -> None:
        """Hold ``now_s`` and ``fills`` as ``bot_id``'s newest."""
        self.clocks[bot_id] = float(now_s)
        self.fills[bot_id] = int(fills)

    def beat(self, done: int, running: Sequence[str]) -> None:
        """Tell the ``SIDE_PROGRESS_FORMAT`` line once ``every_s`` has passed since the last one."""
        from .run_process import SIDE_PROGRESS_FORMAT
        from .tablet_check import iso_minute

        if time.monotonic() - self._sent_at < self._every_s:
            return
        self._sent_at = time.monotonic()
        clocks = [self.clocks[one] for one in running if one in self.clocks]
        if not clocks:
            return
        self._tell(
            SIDE_PROGRESS_FORMAT.format(
                done=done,
                total=self._total,
                running=len(running),
                low=iso_minute(int(min(clocks) * 1000)),
                high=iso_minute(int(max(clocks) * 1000)),
                fills=sum(self.fills.values()),
            )
        )


def run_side_by_side(
    jobs: Sequence[WorkerJob | BackTestJob],
    count: int,
    writer: SetWriter,
    tell: Callable[[str, str], None],
    stop: threading.Event,
    shipper: LogShipper,
    progress: SideProgress,
    relay: Callable[..., None],
) -> dict[str, Any]:
    """Run each of ``jobs`` in its own ``Worker``, at most ``count`` at once, starting the next once each running worker sent ``PROGRESS`` and ``room_for_one`` holds; write each piece they ship through ``writer``, and answer each job's result under its ``key``, or the text of why its worker failed."""
    from .run_feed import FEED_KINDS
    from .run_process import FAILED, LINE, STATS

    queued = deque(jobs)
    running: dict[Any, Worker] = {}
    found: dict[str, Any] = {}
    sizes = {job.key: len(job.bot_ids) for job in jobs}
    stopped = False
    while running or (queued and not stop.is_set()):
        while queued and not stop.is_set() and len(running) < count:
            begun = all(one.bot_id in progress.clocks for one in running.values())
            largest = max((one.working_set() for one in running.values()), default=0)
            if running and not (begun and room_for_one(memory_bytes(), largest)):
                break
            worker = Worker(
                queued.popleft(), Path(tempfile.mkdtemp(prefix="acervator-sim-worker-"))
            )
            worker.start()
            running[worker.messages] = worker
        if stop.is_set() and not stopped:
            stopped = True
            for worker in running.values():
                worker.stop()
        for end in connection.wait(list(running), timeout=WAIT_S):
            worker = running[end]
            try:
                message = worker.messages.recv()
            except EOFError:
                code = worker.close()
                found.setdefault(worker.bot_id, LOST_FORMAT.format(code=code))
                del running[end]
                continue
            kind, *args = message
            if kind in (CHUNK, WHOLE):
                writer.write(kind, *args)
            elif kind == LINE:
                tell(*args)
            elif kind == PROGRESS:
                progress.take(*args)
            elif kind in FEED_KINDS or kind == STATS:
                relay(kind, *args)
            elif kind == DONE:
                found[worker.bot_id] = args[0]
            elif kind == FAILED:
                found[worker.bot_id] = str(args[0])
        shipper.ship_due()
        progress.beat(
            sum(sizes[key] for key in found),
            [bot_id for one in running.values() for bot_id in one.bot_ids],
        )
    return found


def run_jobs(
    jobs: Sequence[WorkerJob | BackTestJob],
    bots: int,
    writer: SetWriter,
    tell: Callable[..., None],
    stop: threading.Event,
    shipper: LogShipper,
    relay: Callable[..., None],
) -> dict[str, Any]:
    """``run_side_by_side`` of ``jobs`` at ``worker_count``, after the ``COPY_WORKERS_FORMAT`` line, with a ``SideProgress`` over ``bots`` bots."""
    from .run_process import COPY_PROGRESS_EVERY_S, COPY_WORKERS_FORMAT

    count = worker_count(len(jobs))
    tell(COPY_WORKERS_FORMAT.format(count=count, ceiling=MEMORY_CEILING))
    progress = SideProgress(tell, bots, COPY_PROGRESS_EVERY_S)
    return run_side_by_side(jobs, count, writer, tell, stop, shipper, progress, relay)


def copy_votes(bot: Any, at_s: float) -> Any:
    """The copy ``bot``'s newest ``RunVotes`` at ``at_s``, its phantoms' rows beside its own; None before its first vote."""
    from .clone.trading.phantom_balance import summary_row
    from .run_feed import run_votes

    summary = getattr(bot, "_last_summary", None)
    if summary is None:
        return None
    config = bot.config
    timeframe = str(config.ta_timeframe or summary.timeframe or "")
    rows: dict = {timeframe: {**summary_row(summary), "locks": []}}
    if getattr(bot, "_phantoms_enabled", False):
        for phantom_tf, row in bot.get_multi_tf_summary().items():
            rows.setdefault(phantom_tf, row)
    return run_votes(bot.bot_id, config.symbol, timeframe, at_s, rows)


def copy_stats(bot: Any, at_s: float, state: str, zone_count: Any) -> Any:
    """The ``CopyStats`` of the copy ``bot`` at ``at_s``, from its own ``get_full_state``, with ``state`` and ``zone_count``."""
    from .run_feed import MS_PER_S, CopyStats, plain

    held = bot.get_full_state()
    config = bot.config
    return CopyStats(
        bot_id=str(bot.bot_id),
        symbol=str(config.symbol),
        timeframe=str(config.ta_timeframe or ""),
        ts_ms=int(round(float(at_s) * MS_PER_S)),
        state=str(state),
        stats=plain(held.get("stats") or {}),
        scrumming_state=plain(held.get("scrumming_state") or {}),
        extractor_state=plain(held.get("extractor_state")),
        zone_count=zone_count,
        zone_state=getattr(bot, "zone_state", None),
    )


def hold_run_registry(run_name: str) -> None:
    """``set_registry`` of a ``CapitalReservationRegistry`` on a state file named for ``run_name``, with no autosave."""
    from .clone.trading.capital_reservation import (
        _DEFAULT_STATE_FILE,
        CapitalReservationRegistry,
        set_registry,
    )

    set_registry(
        CapitalReservationRegistry(
            _DEFAULT_STATE_FILE.with_name(
                f"{_DEFAULT_STATE_FILE.stem}.{run_name}{_DEFAULT_STATE_FILE.suffix}"
            ),
            autosave=False,
        )
    )


class CopyFeed:
    """Sends ``VOTES``, ``STATS`` and ``RUN_CANDLES`` for each copy bot ``hold`` keeps, and one ``COPY_FILL`` for each fill notice ``take_fill`` reads."""

    def __init__(self, send: Callable[..., None]) -> None:
        self._send = send
        self.bots: list = []
        self.zone_counts: dict[str, Any] = {}
        self.started: set[str] = set()
        #: The index of the newest candle ``send_candles`` sent, by venue and symbol.
        self.charted: dict[tuple[str, str], int] = {}

    def hold(self, bots: list) -> None:
        """Keep ``bots``, the copy's bots ``run_window`` built, for ``send_votes``."""
        self.bots.extend(bots)

    def send_candles(self) -> None:
        """Send each open market of the held bots' accounts as ``RUN_CANDLES``: its candles closed since the last send, the newest ``CHART_CANDLES``."""
        from .run_feed import CHART_CANDLES, RUN_CANDLES, RunCandles

        accounts = {id(bot.exchange.account): bot.exchange.account for bot in self.bots}
        for account in accounts.values():
            for market in account.markets():
                key = (account.exchange_id, market.symbol)
                index = market.closed_index()
                sent = self.charted.get(key, -1)
                if index <= sent:
                    continue
                first = max(sent + 1, index + 1 - CHART_CANDLES)
                rows = tuple(
                    tuple(float(value) for value in row)
                    for row in market.rows[first : index + 1]
                )
                self._send(
                    RUN_CANDLES,
                    RunCandles(account.exchange_id, market.base, market.symbol, rows),
                )
                self.charted[key] = index

    def read_zone_counts(self) -> None:
        """Hold each held bot's ``zone_count`` in ``zone_counts``, None for a bot with none."""
        for bot in self.bots:
            self.zone_counts[str(bot.bot_id)] = getattr(bot, "zone_count", None)

    def send_stats(self, at_s: float, ended: bool = False) -> None:
        """Send ``copy_stats`` of each bot in ``started`` as ``STATS``: marked running at its first running read, stopped where ``ended``."""
        from .clone.trading.container.config import BotState
        from .run_process import STATS

        for bot in self.bots:
            bot_id = str(bot.bot_id)
            mark = BotState.STOPPED.value if ended else ""
            if bot_id not in self.started:
                if ended or bot.state is not BotState.RUNNING:
                    continue
                self.started.add(bot_id)
                mark = BotState.RUNNING.value
            count = self.zone_counts.get(bot_id)
            self._send(STATS, copy_stats(bot, at_s, mark, count))

    def send_votes(self, at_s: float) -> None:
        """Send ``copy_votes`` at ``at_s`` of each held bot that has voted."""
        from .run_feed import VOTES

        for bot in self.bots:
            votes = copy_votes(bot, at_s)
            if votes is not None:
                self._send(VOTES, votes)

    def take_fill(self, event: Any) -> None:
        """Send the ``CopyFill`` that ``fill_of`` reads off one fill notice ``event``."""
        from .run_feed import COPY_FILL, fill_of

        fill = fill_of(event.data, event.timestamp)
        if fill is not None:
            self._send(COPY_FILL, fill)


def run_worker(
    job: WorkerJob, send: Callable[..., None], stop: threading.Event
) -> SeatResult:
    """Run ``job``'s bot on the copy, as one bot of a Validation run, under ``held_run`` in this worker's own log folder, shipping each line through ``send``."""
    from . import rezero_misses, validation
    from .clone.core.emit_contracts import FILL_TOPIC
    from .clone.core.event_bus import get_event_bus
    from .clone.core.log_paths import get_log_root
    from .clone.venue import MS_PER_S, run_window
    from .run_process import (
        LINE,
        WARNING_LEVEL,
        CopyProgress,
        copy_end_lines,
        copy_seated,
        copy_seats,
    )
    from .sim_bus import held_run, new_sim_bus
    from .tablet_check import iso_minute
    from .ytd_snapshot import (
        bot_records,
        snapshot_path,
        value_stretches,
        window_points,
    )

    bot_id, _exchange_id, symbol = validation.record_market(job.record)
    trades = {bot_id: list(job.trades)}
    recorded = () if job.fills_beyond_record else bot_records(snapshot_path(), bot_id)
    shipper = LogShipper(get_log_root(), send)
    try:
        with held_run(job.run_name, new_sim_bus(), lambda _bot_id: symbol, job.start_s):
            hold_run_registry(job.run_name)
            held_seats, unseated = copy_seats(
                [job.record], Path(job.tablet_root), trades
            )
            seats = [
                replace(
                    seat,
                    budget_usd=job.budget_usd,
                    fills_beyond_record=job.fills_beyond_record,
                    points=window_points(recorded, seat.start_ms, seat.end_ms),
                )
                for seat in held_seats
            ]
            rows = validation.CopyRows()
            bots: list = []
            reached_ms = 0
            if seats:
                feed = CopyFeed(send)

                def beat(now_s: float, fills: int) -> None:
                    send(PROGRESS, bot_id, now_s, fills)
                    feed.send_votes(now_s)
                    shipper.ship()

                progress = CopyProgress(
                    beat, WORKER_BEAT_S, seats[0].start_ms / MS_PER_S
                )
                bus = get_event_bus()
                held = [
                    bus.subscribe(topic, rows.take) for topic in validation.READ_TOPICS
                ]
                held.append(bus.subscribe(FILL_TOPIC, feed.take_fill))
                try:
                    bots = run_window(
                        seats,
                        line=lambda text: send(LINE, text, WARNING_LEVEL),
                        stop=stop.is_set,
                        progress=progress.take,
                        on_bots=feed.hold,
                    )
                finally:
                    for remove in held:
                        remove()
                reached_ms = round(progress.last_s * MS_PER_S)
                feed.send_votes(progress.last_s)
            end_lines = copy_end_lines(seats, bots, reached_ms, iso_minute)
            gate_rows = rows.gates.get(bot_id, [])
            baseline = None
            made: tuple = ()
            beyond: tuple = ()
            units_opened = units_held = 0.0
            if not job.fills_beyond_record:
                seated = copy_seated([job.record], trades, seats, bots, unseated)[0]
                if seats and bots:
                    seated = replace(
                        seated,
                        points=seats[0].points,
                        stretches=value_stretches(
                            seats[0].points,
                            seats[0].start_ms,
                            min(seats[0].end_ms, reached_ms),
                        ),
                    )
                baseline = validation.bot_baseline(
                    seated, rows, job.live_rows, reached_ms
                )
                misses = rezero_misses.seat_misses(
                    baseline, seats, bots, gate_rows, reached_ms
                )
            else:
                handles = [bot.exchange for bot in bots]
                made = tuple(
                    rezero_misses.venue_fills(
                        [fill for one in handles for fill in one.account_trades()]
                    )
                )
                beyond = tuple(
                    rezero_misses.venue_fills(
                        [fill for one in handles for fill in one.beyond]
                    )
                )
                if handles:
                    units_opened, units_held = handles[0].units_held()
                misses = rezero_misses.free_misses(
                    bot_id,
                    symbol,
                    seats if bots else [],
                    made,
                    gate_rows,
                    reached_ms,
                    unseated.get(bot_id, ""),
                )
            fills = sum(len(bot.exchange.fills) for bot in bots)
    finally:
        shipper.ship()
    return SeatResult(
        bot_id,
        end_lines[0] if end_lines else "",
        reached_ms,
        fills,
        baseline,
        misses,
        made,
        beyond,
        units_opened,
        units_held,
    )


def bot_end(seat: Any, bot: Any, reached_ms: int, end_line: str, path: int) -> BotEnd:
    """The ``BotEnd`` of ``bot`` on ``seat`` at ``reached_ms`` on path ``path``, from its venue handle's own fills and refusals."""
    from .clone.exchange.base import OrderSide

    fills = list(bot.exchange.fills)
    sales = [one for one in fills if one.side == OrderSide.SELL]
    buys = [one for one in fills if one.side == OrderSide.BUY]
    fees = sum(float(one.fee) for one in fills)
    sold_usd = sum(float(one.amount) * float(one.price) for one in sales)
    bought_usd = sum(float(one.amount) * float(one.price) for one in buys)
    units_sold = sum(float(one.amount) for one in sales)
    units_bought = sum(float(one.amount) for one in buys)
    cash_moved = sold_usd - bought_usd - fees
    opened = float(bot.exchange.opened_units)
    return BotEnd(
        bot_id=seat.bot_id,
        symbol=str(seat.config.symbol),
        mode=str(seat.config.mode.value),
        start_ms=seat.start_ms,
        reached_ms=min(reached_ms, seat.end_ms),
        end_line=end_line,
        sales=len(sales),
        buys=len(buys),
        units_sold=units_sold,
        units_bought=units_bought,
        cash_moved=cash_moved,
        fees=fees,
        refusals=tuple(sorted(bot.exchange.refusals.items())),
        path=path,
        units_opened=opened,
        units_held=opened + (units_bought - units_sold if seat.rows else cash_moved),
    )


def unsent(*_message: Any) -> None:
    """Take one message of a worker whose ``BackTestJob.shown`` is False, and send nothing."""


def run_back_test_worker(
    job: BackTestJob, send: Callable[..., None], stop: threading.Event
) -> BackTestResult:
    """Run ``job``'s bots on the copy with no fill laid over, under ``held_run`` in this worker's own log folder."""
    from . import user_back_test
    from .clone.core.emit_contracts import FILL_TOPIC
    from .clone.core.event_bus import get_event_bus
    from .clone.core.log_paths import get_log_root
    from .clone.venue import MS_PER_S, run_window
    from .run_process import LINE, UNOPENED_TEXT, WARNING_LEVEL, CopyProgress
    from .run_process import copy_end_lines
    from .sim_bus import held_run, new_sim_bus
    from .tablet_check import iso_minute

    symbols: dict[str, str] = {}
    shipper = LogShipper(get_log_root(), send)
    try:
        with held_run(
            job.run_name,
            new_sim_bus(),
            lambda bot_id: symbols.get(str(bot_id), ""),
            job.start_s,
        ):
            hold_run_registry(job.run_name)
            seats, unseated = user_back_test.free_seats(
                job.records,
                Path(job.tablet_root),
                user_back_test.seat_terms(job.funding, job.budget_usd, job.weights),
                job.path,
            )
            symbols.update({seat.bot_id: str(seat.config.symbol) for seat in seats})
            feed = CopyFeed(send if job.shown else unsent)
            joined: list = []
            sent_at = [time.monotonic() - job.stats_every_s]

            def hold(bots: list) -> None:
                feed.hold(bots)
                if len(job.records) > 1:
                    joined.append(user_back_test.join_bots(bots, job.wires))

            def beat(now_s: float, _fills: int) -> None:
                for bot in feed.bots:
                    name = job.named(str(bot.bot_id))
                    send(PROGRESS, name, now_s, len(bot.exchange.fills))
                if job.shown:
                    feed.send_candles()
                feed.send_votes(now_s)
                if time.monotonic() - sent_at[0] >= job.stats_every_s:
                    feed.send_stats(now_s)
                    sent_at[0] = time.monotonic()
                shipper.ship()

            start_s = min((seat.start_ms for seat in seats), default=0) / MS_PER_S
            progress = CopyProgress(beat, WORKER_BEAT_S, start_s)

            def step(now_s: float, fills: int) -> None:
                feed.read_zone_counts()
                progress.take(now_s, fills)

            bots: list = []
            if seats:
                remove = get_event_bus().subscribe(FILL_TOPIC, feed.take_fill)
                try:
                    bots = run_window(
                        seats,
                        line=lambda text: send(LINE, text, WARNING_LEVEL),
                        stop=stop.is_set,
                        progress=step,
                        on_bots=hold,
                    )
                finally:
                    remove()
                if job.shown:
                    feed.send_candles()
                feed.send_votes(progress.last_s)
                feed.send_stats(progress.last_s, ended=True)
            reached_ms = round(progress.last_s * MS_PER_S)
            markets = user_back_test.market_readings(
                bots, job.path, Path(job.tablet_root), feed.charted
            )
            lines = copy_end_lines(seats, bots, reached_ms, iso_minute)
            ran = {str(bot.bot_id): (bot, line) for bot, line in zip(bots, lines)}
            number = job.path_number
            ends = [
                BotEnd(bot_id=bot_id, symbol="", reason=reason, path=number)
                for bot_id, reason in unseated.items()
            ]
            for seat in seats:
                held = ran.get(seat.bot_id)
                if held is None:
                    symbol = str(seat.config.symbol)
                    ends.append(
                        BotEnd(seat.bot_id, symbol, reason=UNOPENED_TEXT, path=number)
                    )
                else:
                    ends.append(bot_end(seat, held[0], reached_ms, held[1], number))
            wires = user_back_test.joined_wires(joined[0] if joined else None)
    finally:
        shipper.ship()
    return BackTestResult(tuple(ends), reached_ms, wires, markets)


def serve_worker() -> int:
    """Take a ``WorkerJob`` or ``BackTestJob`` on the pipe the last two arguments name, run it, and send its result back."""
    from .run_process import FAILED, MessageSender, pipe_end, watch_stop

    control = pipe_end(int(sys.argv[-2]), readable=True)
    messages = pipe_end(int(sys.argv[-1]), readable=False)
    job = control.recv()
    if not isinstance(job, (WorkerJob, BackTestJob)):
        return 2
    if sys.platform != "win32":
        os.nice(WORKER_NICENESS)
    stop = threading.Event()
    threading.Thread(target=watch_stop, args=(control, stop), daemon=True).start()
    send = MessageSender(messages).send
    result: Any
    try:
        if isinstance(job, BackTestJob):
            result = run_back_test_worker(job, send, stop)
        else:
            result = run_worker(job, send, stop)
    except Exception as exc:
        logger.exception("the worker of %s failed: %s", job.key, exc)
        send(FAILED, str(exc))
        return 1
    send(DONE, result)
    return 0
