"""Pause Live During Simulations: ``HOLD`` keeps the Live bots Simulator runs paused, through the ``LiveFleet`` calls it is given."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from .sim_options import pause_live

logger = logging.getLogger("acervator.simulator.live_pause")

PAUSED_FORMAT = "Pause Live During Simulations: the {run} run paused Live bots {bots}."
RESUMED_FORMAT = (
    "Pause Live During Simulations: the {run} run ended, and Live bots {bots} resumed."
)
NONE_RESUMED_FORMAT = (
    "Pause Live During Simulations: the {run} run ended, and no Live bot it paused "
    "was still paused."
)
BOT_JOIN = ", "
UNFINISHED_LOG = "Pause Live During Simulations did not finish for the %s run: %s"


def log_raised(run: str, done: Any) -> None:
    """Log ``UNFINISHED_LOG`` with what the finished future ``done`` of ``run`` raised, when it raised."""
    if not done.cancelled() and done.exception() is not None:
        logger.warning(UNFINISHED_LOG, run, done.exception())


@dataclass(frozen=True)
class LiveFleet:
    """Live's own calls by bot id; ``pause`` and ``resume`` answer whether the bot moved."""

    bot_ids: Callable[[], Sequence[str]]
    pause: Callable[[str], Awaitable[bool]]
    resume: Callable[[str], Awaitable[bool]]
    schedule: Callable[[Awaitable[Any]], Any]
    tell: Callable[[str], Any]


def paused_line(run: str, bots: Sequence[str]) -> str:
    """The line ``PAUSED_FORMAT`` writes when ``run`` pauses ``bots``."""
    return PAUSED_FORMAT.format(run=run, bots=BOT_JOIN.join(bots))


def resumed_line(run: str, bots: Sequence[str]) -> str:
    """The line written when ``run`` ends having resumed ``bots``, or ``NONE_RESUMED_FORMAT`` for none."""
    if not bots:
        return NONE_RESUMED_FORMAT.format(run=run)
    return RESUMED_FORMAT.format(run=run, bots=BOT_JOIN.join(bots))


class LivePause:
    """The Live bot ids paused for Simulator runs, changed only on Live's loop through ``LiveFleet.schedule``."""

    def __init__(self, ticked: Callable[[], bool]) -> None:
        self._ticked = ticked
        self._fleet: Optional[LiveFleet] = None
        self._runs = 0
        self._held: list[str] = []
        self._paused_any = False

    def attach(self, fleet: LiveFleet) -> None:
        """Take Live's calls; until then ``began`` pauses nothing."""
        self._fleet = fleet

    def began(self, run: str) -> bool:
        """Schedule ``_pause`` for ``run`` when ``_ticked`` reads True; answers whether ``run`` holds Live paused."""
        fleet = self._fleet
        if fleet is None or not self._ticked():
            return False
        self._schedule(run, fleet, self._pause(run, fleet))
        return True

    def ended(self, run: str) -> None:
        """Schedule ``_resume`` for ``run``, a run ``began`` answered True for."""
        fleet = self._fleet
        if fleet is not None:
            self._schedule(run, fleet, self._resume(run, fleet))

    @staticmethod
    def _schedule(run: str, fleet: LiveFleet, work: Awaitable[Any]) -> None:
        """``fleet.schedule`` of ``work``, with ``log_raised`` on the future it answers."""
        done = fleet.schedule(work)
        if done is not None:
            done.add_done_callback(lambda finished: log_raised(run, finished))

    def release(self, bot_id: str) -> bool:
        """Let ``bot_id`` go unresumed, as Live paused or resumed it elsewhere; answers whether it was held."""
        if bot_id not in self._held:
            return False
        self._held.remove(bot_id)
        return True

    async def _pause(self, run: str, fleet: LiveFleet) -> list[str]:
        """Count ``run`` in and pause each unheld bot ``fleet.pause`` takes, writing ``paused_line``."""
        self._runs += 1
        paused = []
        for bot_id in list(fleet.bot_ids()):
            if bot_id not in self._held and await fleet.pause(bot_id):
                self._held.append(bot_id)
                paused.append(bot_id)
        if paused:
            self._paused_any = True
            self._report(fleet, paused_line(run, paused))
        return paused

    async def _resume(self, run: str, fleet: LiveFleet) -> list[str]:
        """Count ``run`` out; with no holding run left, resume every held bot and write ``resumed_line``."""
        self._runs = max(0, self._runs - 1)
        if self._runs or not self._paused_any:
            return []
        held, self._held, self._paused_any = self._held, [], False
        resumed = [bot_id for bot_id in held if await fleet.resume(bot_id)]
        self._report(fleet, resumed_line(run, resumed))
        return resumed

    @staticmethod
    def _report(fleet: LiveFleet, line: str) -> None:
        """Write ``line`` to ``logger`` and through ``fleet.tell``."""
        logger.info("%s", line)
        fleet.tell(line)


HOLD = LivePause(pause_live)
