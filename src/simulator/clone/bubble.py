"""``SimulatorRefusal``, ``simulator_home``, the run's name and the run's clock, which each modified file in the Simulator's copy imports."""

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
NO_RUN = "a run's files go into the Simulator's logs, and no run is held"
MS_PER_S = 1000
NS_PER_S = 1_000_000_000
UUID_BYTES = 16
LOG_ROOT_NAME = ".acervator_logs"
#: The key ``run_stamped`` adds to each JSON line the copy writes.
RUN_KEY = "run_id"
#: What ``run_named`` adds to the end of each text line.
RUN_SUFFIX = " (run {name})"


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


_RUN_NAMES: list[str] = []


def run_name() -> Optional[str]:
    """The name ``held_run_name`` holds, None while no run is held."""
    return _RUN_NAMES[-1] if _RUN_NAMES else None


@contextmanager
def held_run_name(name: str) -> Iterator[str]:
    """Hold ``name`` as the name ``run_name`` answers inside the ``with`` block."""
    _RUN_NAMES.append(name)
    try:
        yield name
    finally:
        _RUN_NAMES.remove(name)


def run_stamped(record: dict) -> dict:
    """``record`` with ``RUN_KEY`` set to ``run_name``, or ``record`` itself while no run is held."""
    name = run_name()
    return record if name is None else {**record, RUN_KEY: name}


def run_seen(record: Any) -> Any:
    """``record``, or an empty dict where ``record`` holds a ``RUN_KEY`` naming a run other than ``run_name``."""
    name = run_name()
    if name is None or not isinstance(record, dict):
        return record
    return record if record.get(RUN_KEY) in (None, name) else {}


def run_named(line: str) -> str:
    """``line`` with ``RUN_SUFFIX`` naming ``run_name`` after it, or ``line`` itself while no run is held."""
    name = run_name()
    return line if name is None else line + RUN_SUFFIX.format(name=name)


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


class RunNamedFormatter(logging.Formatter):
    """A ``logging.Formatter`` whose each line ``run_named`` ends with the held run's name."""

    def formatMessage(self, record: logging.LogRecord) -> str:
        """``run_named`` of the line ``logging.Formatter`` makes of ``record``."""
        return run_named(super().formatMessage(record))


class RunClockFormatter(logging.Formatter):
    """A ``logging.Formatter`` whose ``asctime`` reads ``run_clock`` and whose each line ``run_named`` ends with the held run's name."""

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

    def formatMessage(self, record: logging.LogRecord) -> str:
        """``run_named`` of the line ``logging.Formatter`` makes of ``record``."""
        return run_named(super().formatMessage(record))


clock_time = ClockTime()
run_ids = RunIds()
