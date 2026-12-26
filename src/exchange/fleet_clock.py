"""The fleet clock: 5-second blocks on the UTC grid that a venue's shared reads and every bot's check share.

``BotManager._refresh_exchange`` lands each block on its venue's ``FleetClock`` after the block's shared
reads, ``BotContainer._run_with_guard`` waits on ``FleetClock.next_block`` before each check, and every
rate a bot reads at starts on a boundary of this same grid.
"""

from __future__ import annotations

import asyncio
import math
import time
from dataclasses import dataclass, field
from typing import Optional

BLOCK_S = 5.0
"""Seconds in one block: the 5-second read of Current Position Value and Target Delta."""

BLOCK_WAIT_S = 2.0 * BLOCK_S
"""Longest a bot waits for its venue's block to land before it checks on the figures in hand."""

SETTLE_SHARE = 0.8
"""Share of a block the refresher waits for every bot's check before it reports the block refreshed."""

FLEET_REFRESHED_TOPIC = "fleet.refreshed"
"""The bus topic a venue's refresher emits once every bot's check of a block is done, which the window redraws on."""


def boundary_before(wall_s: float, period_s: float) -> float:
    """The latest start of a ``period_s`` interval on the UTC grid at or before ``wall_s``."""
    return math.floor(wall_s / period_s) * period_s


def block_start(wall_s: float) -> float:
    """The start of the block holding ``wall_s``."""
    return boundary_before(wall_s, BLOCK_S)


def next_boundary(wall_s: float, period_s: float) -> float:
    """The first start of a ``period_s`` interval on the UTC grid after ``wall_s``."""
    return boundary_before(wall_s, period_s) + period_s


def boundary_at_or_after(wall_s: float, period_s: float) -> float:
    """The first start of a ``period_s`` interval on the UTC grid at or after ``wall_s``."""
    return math.ceil(wall_s / period_s) * period_s


def opens_interval(block_s: float, period_s: float) -> bool:
    """True where the block starting at ``block_s`` also starts a ``period_s`` interval on the UTC grid."""
    return period_s > 0.0 and boundary_before(block_s, period_s) == block_s


def block_runs_full(
    first: bool, in_zone: bool, last_full_s: float, block_s: float, period_s: float
) -> bool:
    """True where the block at ``block_s`` runs a bot's full check: its first, price in the zone, or the first
    ``period_s`` boundary on the UTC grid after its last full check at ``last_full_s``.
    """
    if first or in_zone:
        return True
    return period_s > 0.0 and last_full_s < boundary_before(block_s, period_s)


def utc_clock(wall_s: float) -> str:
    """``wall_s`` as the UTC time of day, HH:MM:SS, that a log line names."""
    return time.strftime("%H:%M:%S", time.gmtime(wall_s))


@dataclass
class FleetClock:
    """One venue's latest landed block, the bots waiting for the next one, and the checks still running."""

    landed_s: float = 0.0
    waiters: list = field(default_factory=list)
    checking: int = 0
    settled: Optional[asyncio.Event] = None

    def land(self, block_s: float) -> int:
        """Record the block at ``block_s`` landed, wake each waiting bot with it, and answer how many woke."""
        self.landed_s = block_s
        waiting, self.waiters = self.waiters, []
        woken = [waiter for waiter in waiting if not waiter.done()]
        for waiter in woken:
            waiter.set_result(block_s)
        self.checking = len(woken)
        self.settled = asyncio.Event()
        if not woken:
            self.settled.set()
        return len(woken)

    def checked(self, block_s: float) -> None:
        """Count one bot's check of the landed block at ``block_s`` done."""
        if block_s != self.landed_s or self.settled is None or self.checking <= 0:
            return
        self.checking -= 1
        if self.checking == 0:
            self.settled.set()

    async def all_checked(self, limit_s: float) -> bool:
        """Wait until every bot checking the landed block is done, ``limit_s`` at most; True where all were."""
        if self.settled is None:
            return True
        try:
            await asyncio.wait_for(self.settled.wait(), limit_s)
        except asyncio.TimeoutError:
            return False
        return True

    async def next_block(self, after_s: float, attended: bool) -> float:
        """The first landed block after ``after_s``, counted among its checks; the wall clock's next block where
        no refresher ``attended`` the venue or none landed inside ``BLOCK_WAIT_S``."""
        if self.landed_s > after_s:
            self.checking += 1
            return self.landed_s
        if not attended:
            due = next_boundary(time.time(), BLOCK_S)
            await asyncio.sleep(max(0.0, due - time.time()))
            return block_start(time.time())
        waiter = asyncio.get_running_loop().create_future()
        self.waiters.append(waiter)
        try:
            return await asyncio.wait_for(waiter, BLOCK_WAIT_S)
        except asyncio.TimeoutError:
            return block_start(time.time())


_CLOCKS: dict[str, FleetClock] = {}


def venue_clock(exchange_id: str) -> FleetClock:
    """The one ``FleetClock`` of ``exchange_id``, made at its first ask: its refresher lands each block on it."""
    from ..core.sim_run import current_run

    run = current_run()
    if run is not None:
        return run.block_clock
    return _CLOCKS.setdefault(str(exchange_id), FleetClock())
