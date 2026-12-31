"""``LiveCode.mark`` names the build Live ran at a moment and whether its gate and indicator code is the copy's."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

logger = logging.getLogger("acervator.simulator.live_code")

#: The record ``tools/spec_common.py`` writes at each build, shipped beside this module.
RECORD_FILE = "gate_code_record.json"
COMMIT_KEY = "commit"
CODE_KEY = "code"
UNKNOWN_KEY = "unknown"
PATHS_KEY = "paths"
COMMITS_KEY = "commits"

#: A build's commit id after a ``g``, then the mark a build of uncommitted changes carries.
BUILD_ID = re.compile(r"[.+-]g([0-9a-f]{7,40})(?![0-9a-f])([.-]dirty)?")

#: Live's console launch logs in Live's log folder, and the first line each one opens with.
CONSOLE_LOG_GLOB = "console_*.log"
CONSOLE_LAUNCH = re.compile(r"^=== Acervator launched (\S+) cmd=")
#: The most bytes ``console_launches`` reads of a console launch log's first line.
FIRST_LINE_BYTES = 4096
CONSOLE_SOURCE = "console launch log"
MS_PER_S = 1000

#: What ``CodeMark.status`` reads.
OTHER_CODE = "other"
SAME_CODE = "same"
UNKNOWN_CODE = "not known"
CODE_STATUSES = (OTHER_CODE, SAME_CODE, UNKNOWN_CODE)

OTHER_FORMAT = (
    "Live ran build {build} here, and its gate and indicator code differs from "
    "the copy's"
)
SAME_FORMAT = (
    "Live ran build {build} here, and its gate and indicator code is the copy's"
)
UNKNOWN_FORMAT = "Live's code here is not known: {why}"
NO_LAUNCH_TEXT = "no launch record before this candle names a build"
NO_BUILD_FORMAT = "Live's launch of {at} UTC names no build"
NOT_HELD_FORMAT = "build {build} is not in this program's record of code changes"
DIRTY_FORMAT = "build {build} was built from changes no commit holds"
NO_RECORD_TEXT = "this program carries no record of code changes"


@dataclass(frozen=True)
class Launch:
    """One record of the build Live ran from ``at_ms``: its commit id, empty where none is named, and its source."""

    at_ms: int
    commit: str
    dirty: bool
    source: str


@dataclass(frozen=True)
class CodeMark:
    """What ``LiveCode.mark`` reads at one moment: a ``CODE_STATUSES`` status, its text, and the launch behind it."""

    status: str
    text: str
    build: str = ""
    launch_ms: int = 0
    source: str = ""

    def row(self) -> dict:
        """The mark as a row of the Simulator's own log holds it."""
        from .validation import iso_stamp

        return {
            "status": self.status,
            "text": self.text,
            "build": self.build,
            "launch_at": iso_stamp(self.launch_ms),
            "source": self.source,
        }


@dataclass(frozen=True)
class CodeRecord:
    """A build's record: its own ``code`` digest, why it holds none, and each commit's digest by its first digits."""

    commit: str = ""
    code: str = ""
    unknown: str = NO_RECORD_TEXT
    commits: Mapping[str, str] = field(default_factory=dict)

    def digest_of(self, commit: str) -> str:
        """The one digest every ``commits`` key that ``commit`` and it share a start with holds; empty for none or two."""
        found = {
            digest
            for key, digest in self.commits.items()
            if key.startswith(commit) or commit.startswith(key)
        }
        return found.pop() if len(found) == 1 else ""


def record_path() -> Path:
    """``RECORD_FILE`` in this module's own folder, where the bundle carries it."""
    return Path(__file__).resolve().parent / RECORD_FILE


def read_record(path: Path) -> CodeRecord:
    """The ``CodeRecord`` at ``path``; ``CodeRecord()`` where it is absent or malformed."""
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return CodeRecord()
    if not isinstance(held, dict) or not isinstance(held.get(COMMITS_KEY), dict):
        return CodeRecord()
    commits = {
        str(key): str(value)
        for key, value in held[COMMITS_KEY].items()
        if isinstance(value, str) and value
    }
    code = held.get(CODE_KEY)
    return CodeRecord(
        commit=str(held.get(COMMIT_KEY) or ""),
        code=code if isinstance(code, str) else "",
        unknown=str(held.get(UNKNOWN_KEY) or ""),
        commits=commits,
    )


def build_of(text: str, at_ms: int, source: str) -> Launch:
    """The ``Launch`` from ``at_ms`` that ``text`` names through ``BUILD_ID``, its commit empty where none matches."""
    held = BUILD_ID.search(text)
    if held is None:
        return Launch(at_ms, "", False, source)
    return Launch(at_ms, held.group(1), held.group(2) is not None, source)


def local_ms(stamp: str) -> int:
    """``stamp``, an ISO moment in the computer's own time, in epoch milliseconds; zero where it does not parse."""
    try:
        moment = datetime.fromisoformat(stamp)
    except ValueError:
        return 0
    return int(round(moment.astimezone(timezone.utc).timestamp() * MS_PER_S))


def console_launches(log_root: Path) -> list[Launch]:
    """Each launch the first line of a console launch log under ``log_root`` names, oldest first."""
    found: list[Launch] = []
    for path in sorted(log_root.glob(CONSOLE_LOG_GLOB)):
        try:
            with open(path, "rb") as handle:
                first = handle.readline(FIRST_LINE_BYTES)
        except OSError as exc:
            logger.warning("Live's console launch log %s was not read (%s)", path, exc)
            continue
        line = first.decode("utf-8", errors="replace")
        held = CONSOLE_LAUNCH.match(line)
        at_ms = local_ms(held.group(1)) if held else 0
        if at_ms > 0:
            found.append(build_of(line[held.end() :], at_ms, CONSOLE_SOURCE))
    return sorted(found, key=lambda one: one.at_ms)


def snapshot_launches(records: Sequence[Any]) -> list[Launch]:
    """Each ``ytd_snapshot.BUILD_VALUE`` record of ``records`` as a ``Launch`` from its moment."""
    from .ytd_snapshot import BUILD_VALUE

    return [
        build_of(str(one.value), int(one.at_ms), str(one.source))
        for one in records
        if one.kind == BUILD_VALUE and isinstance(one.value, str)
    ]


class LiveCode:
    """The ``CodeRecord`` and Live's launches that ``mark`` reads: console launches for every bot, snapshot builds by bot."""

    def __init__(
        self,
        record: CodeRecord,
        launches: Sequence[Launch],
        bot_launches: Mapping[str, Sequence[Launch]],
    ) -> None:
        self.record = record
        self._launches = list(launches)
        self._bots = {str(bot): list(held) for bot, held in bot_launches.items()}

    @classmethod
    def read(cls, log_root: Path, records: Mapping[str, Sequence[Any]]) -> "LiveCode":
        """``read_record`` of ``record_path``, ``console_launches`` under ``log_root``, and ``snapshot_launches`` of each bot's ``records``."""
        return cls(
            read_record(record_path()),
            console_launches(log_root),
            {bot: snapshot_launches(held) for bot, held in records.items()},
        )

    def launch_at(self, bot_id: str, at_ms: int) -> Optional[Launch]:
        """The newest launch at or before ``at_ms``, ``bot_id``'s own record over a console launch of one moment; None with none."""
        held = sorted(
            [*self._launches, *self._bots.get(str(bot_id), [])],
            key=lambda one: one.at_ms,
        )
        before = [one for one in held if one.at_ms <= at_ms]
        return before[-1] if before else None

    def mark(self, bot_id: str, at_ms: int) -> CodeMark:
        """The ``CodeMark`` at ``at_ms`` for ``bot_id``: ``SAME_CODE`` only where the record holds both digests equal."""
        from .validation import iso_stamp

        launch = self.launch_at(bot_id, at_ms)
        if launch is None:
            return CodeMark(UNKNOWN_CODE, UNKNOWN_FORMAT.format(why=NO_LAUNCH_TEXT))
        named = {
            "build": launch.commit,
            "launch_ms": launch.at_ms,
            "source": launch.source,
        }
        if not launch.commit:
            why = NO_BUILD_FORMAT.format(at=iso_stamp(launch.at_ms))
        elif launch.dirty:
            why = DIRTY_FORMAT.format(build=launch.commit)
        elif not self.record.code:
            why = self.record.unknown or NO_RECORD_TEXT
        elif not self.record.digest_of(launch.commit):
            why = NOT_HELD_FORMAT.format(build=launch.commit)
        elif self.record.digest_of(launch.commit) == self.record.code:
            return CodeMark(SAME_CODE, SAME_FORMAT.format(build=launch.commit), **named)
        else:
            return CodeMark(
                OTHER_CODE, OTHER_FORMAT.format(build=launch.commit), **named
            )
        return CodeMark(UNKNOWN_CODE, UNKNOWN_FORMAT.format(why=why), **named)
