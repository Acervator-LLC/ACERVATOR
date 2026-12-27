"""``SimulatorRefusal``, ``simulator_home``, the run's folder and the run's clock, which each modified file in the Simulator's copy imports."""

import hashlib
import logging
import time as wall
import uuid as wall_uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone, tzinfo
from pathlib import Path
from typing import Any, Optional, Self

NO_RUN_CLOCK = "the copy reads the run's clock, and no run holds one"
NO_RUN_FOLDER = "a run's files go into the run's own folder, and no run holds one"
MS_PER_S = 1000
NS_PER_S = 1_000_000_000
UUID_BYTES = 16
RUNS_DIR_NAME = "runs"
LOG_ROOT_NAME = ".acervator_logs"


class SimulatorRefusal(RuntimeError):
    """What each refused call in the copy raises; ``str(SimulatorRefusal)`` says what it refuses."""

    def __init__(self, reason: str, *asked: object, **named: object) -> None:
        """``reason`` is the message; ``asked`` and ``named`` hold the refused call's arguments."""
        super().__init__(reason)
        self.asked = asked
        self.named = named


def simulator_folder() -> Path:
    """The Simulator's own folder, ``sim`` under ``LOG_ROOT_NAME`` in the home folder."""
    return Path.home() / LOG_ROOT_NAME / "sim"


def simulator_home() -> Path:
    """The folder each ``Path.home()`` in the copy names, inside ``simulator_folder``."""
    return simulator_folder() / "clone"


_RUN_FOLDERS: list[Path] = []


def run_folder() -> Optional[Path]:
    """The folder ``held_run_folder`` holds, None while no run holds one."""
    return _RUN_FOLDERS[-1] if _RUN_FOLDERS else None


def simulator_logs() -> Path:
    """The copy's log root: ``run_folder`` while a run holds one, else ``LOG_ROOT_NAME`` under ``simulator_home``."""
    held = run_folder()
    return held if held is not None else simulator_home() / LOG_ROOT_NAME


@contextmanager
def held_run_folder(name: str) -> Iterator[Path]:
    """Make ``name`` a new folder under ``RUNS_DIR_NAME`` of ``simulator_folder`` and hold it; a taken name gains ``-2``, ``-3`` and on."""
    runs = simulator_folder() / RUNS_DIR_NAME
    runs.mkdir(parents=True, exist_ok=True)
    folder, taken = runs / name, 1
    while True:
        try:
            folder.mkdir()
            break
        except FileExistsError:
            taken += 1
            folder = runs / f"{name}-{taken}"
    _RUN_FOLDERS.append(folder)
    try:
        yield folder
    finally:
        _RUN_FOLDERS.remove(folder)


class RunClock:
    """A run's clock in epoch seconds, moved only forward by ``advance``, and the run's own id draw."""

    def __init__(self, start_s: float) -> None:
        """``start_s`` is the epoch second the run starts at, which also names its ids."""
        self.now_s = float(start_s)
        self.start_ms = int(round(self.now_s * MS_PER_S))
        self.ids_drawn = 0

    def advance(self, seconds: float) -> None:
        """Move ``now_s`` forward by ``seconds`` when ``seconds`` is positive."""
        if seconds > 0.0:
            self.now_s += float(seconds)

    def next_id(self) -> wall_uuid.UUID:
        """The next version 4 ``UUID``: the SHA-256 of ``start_ms`` and ``ids_drawn``."""
        self.ids_drawn += 1
        digest = hashlib.sha256(f"{self.start_ms}:{self.ids_drawn}".encode()).digest()
        return wall_uuid.UUID(bytes=digest[:UUID_BYTES], version=4)


_HELD: list[RunClock] = []


def run_clock() -> RunClock:
    """The ``RunClock`` ``held_clock`` holds; ``SimulatorRefusal`` with ``NO_RUN_CLOCK`` while none is held."""
    if not _HELD:
        raise SimulatorRefusal(NO_RUN_CLOCK)
    return _HELD[-1]


@contextmanager
def held_clock(clock: RunClock) -> Iterator[RunClock]:
    """Hold ``clock`` as the clock ``run_clock`` answers inside the ``with`` block."""
    _HELD.append(clock)
    try:
        yield clock
    finally:
        _HELD.remove(clock)


class ClockTime:
    """The ``time`` module each copied module binds, every clock read answered by ``run_clock``."""

    struct_time = wall.struct_time
    timezone = wall.timezone
    altzone = wall.altzone
    daylight = wall.daylight

    def mktime(self, moment: Any) -> float:
        """``moment``, a local ``struct_time`` or 9-tuple, in epoch seconds."""
        return wall.mktime(moment)

    def time(self) -> float:
        """``run_clock`` in epoch seconds."""
        return run_clock().now_s

    def time_ns(self) -> int:
        """``run_clock`` in epoch nanoseconds."""
        return int(round(run_clock().now_s * NS_PER_S))

    def monotonic(self) -> float:
        """``run_clock`` in seconds, which only moves forward."""
        return run_clock().now_s

    def perf_counter(self) -> float:
        """``run_clock`` in seconds, so a span measured inside one block reads zero."""
        return run_clock().now_s

    def localtime(self, secs: Optional[float] = None) -> wall.struct_time:
        """``secs`` as local time, ``run_clock`` where ``secs`` is None."""
        return wall.localtime(self.time() if secs is None else secs)

    def gmtime(self, secs: Optional[float] = None) -> wall.struct_time:
        """``secs`` as UTC, ``run_clock`` where ``secs`` is None."""
        return wall.gmtime(self.time() if secs is None else secs)

    def strftime(self, fmt: str, moment: Optional[wall.struct_time] = None) -> str:
        """``moment`` in ``fmt``, ``localtime`` where ``moment`` is None."""
        return wall.strftime(fmt, self.localtime() if moment is None else moment)

    def sleep(self, seconds: float) -> None:
        """Move ``run_clock`` forward by ``seconds`` and wait on no wall clock."""
        run_clock().advance(seconds)


class ClockDatetime(datetime):
    """The ``datetime`` class each copied module binds, ``now``, ``today`` and ``utcnow`` answered by ``run_clock``."""

    @classmethod
    def now(cls, tz: Optional[tzinfo] = None) -> Self:
        """``run_clock`` in ``tz``, local time where ``tz`` is None."""
        return cls.fromtimestamp(run_clock().now_s, tz)

    @classmethod
    def today(cls) -> Self:
        """``run_clock`` in local time."""
        return cls.fromtimestamp(run_clock().now_s)

    @classmethod
    def utcnow(cls) -> Self:
        """``run_clock`` in UTC with no ``tzinfo``."""
        return cls.fromtimestamp(run_clock().now_s, timezone.utc).replace(tzinfo=None)


class RunIds:
    """The ``uuid`` module each copied module binds, ``uuid4`` drawn by ``run_clock``'s ``next_id``."""

    def uuid4(self) -> wall_uuid.UUID:
        """``run_clock``'s ``next_id``."""
        return run_clock().next_id()


class RunClockFormatter(logging.Formatter):
    """A ``logging.Formatter`` whose ``asctime`` reads ``run_clock``, never the record's wall clock."""

    def formatTime(
        self, record: logging.LogRecord, datefmt: Optional[str] = None
    ) -> str:
        """``run_clock`` as local time in ``datefmt``, else ``default_time_format`` with milliseconds."""
        del record
        moment_s = run_clock().now_s
        stamp = wall.strftime(
            datefmt or self.default_time_format, wall.localtime(moment_s)
        )
        if datefmt:
            return stamp
        return self.default_msec_format % (stamp, int(moment_s * MS_PER_S) % MS_PER_S)


clock_time = ClockTime()
run_ids = RunIds()
