"""``BotManager.start_all``, ``_await_running``, ``cancel_start_all`` and ``START_ALL_GAP_SECONDS``, which nothing calls; ``BotManagerStartAll`` restores them."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Callable, Optional

from src.trading.container.config import BotState

if TYPE_CHECKING:
    from src.core.event_bus import EventBus
    from src.trading.bot_container import BotContainer

logger = logging.getLogger("acervator.bot")

#: Seconds `BotManager.start_all` waits between bots. 0.6 drew HTTP 429 on three
#: of 38 starts.
START_ALL_GAP_SECONDS: float = 3.5


class BotManagerStartAll:
    """The three ``BotManager`` methods ``start_all`` needs, mixed into ``BotManager`` to restore them."""

    _bots: dict[str, BotContainer]
    _bus: EventBus
    _start_all_cancel: bool

    async def _await_running(self, bot, timeout_seconds: float) -> bool:
        """Poll ``bot.start_settled`` every 0.25 s and return True when it answers
        True, False on ``timeout_seconds`` or on a ``cancel_start_all``."""
        poll_interval = 0.25
        elapsed = 0.0
        while elapsed < timeout_seconds:
            if getattr(self, "_start_all_cancel", False):
                return False
            if bot.start_settled():
                return True
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval
        return False

    async def start_all(
        self,
        verify_timeout_seconds: float = 10.0,
        min_gap_seconds: float = START_ALL_GAP_SECONDS,
        eligible_filter: Optional[Callable[["BotContainer"], bool]] = None,
    ) -> None:
        """Start each eligible bot in turn, waiting up to
        ``verify_timeout_seconds`` for RUNNING and ``min_gap_seconds``
        between bots, retrying a bot that does not reach RUNNING exactly
        once, and emitting ``bot_manager.start_all_progress``."""
        eligible = [
            b
            for b in self._bots.values()
            if b.state in (BotState.IDLE, BotState.STOPPED)
            and (eligible_filter is None or eligible_filter(b))
        ]
        total = len(eligible)
        self._start_all_cancel = False
        self._bus.emit(
            "bot_manager.start_all_progress", phase="begin", total=total, started=0
        )
        if total == 0:
            self._bus.emit(
                "bot_manager.start_all_progress", phase="done", total=0, started=0
            )
            return
        for i, bot in enumerate(eligible):
            if getattr(self, "_start_all_cancel", False):
                self._bus.emit(
                    "bot_manager.start_all_progress",
                    phase="cancelled",
                    total=total,
                    started=i,
                )
                return
            self._bus.emit(
                "bot_manager.start_all_progress",
                phase="bot_starting",
                total=total,
                started=i,
                bot_id=bot.bot_id,
            )
            await bot.start()
            verified = await self._await_running(bot, verify_timeout_seconds)
            if not verified and not getattr(self, "_start_all_cancel", False):
                logger.warning(
                    "Bot %s did not reach RUNNING in %.1fs; retrying once",
                    bot.bot_id,
                    verify_timeout_seconds,
                )
                # stop() first: start() on a STARTING bot returns without
                # replacing the task, so a bare second start does nothing.
                await asyncio.sleep(min_gap_seconds)
                await bot.stop()
                await bot.start()
                verified = await self._await_running(bot, verify_timeout_seconds)
            if verified:
                self._bus.emit(
                    "bot_manager.start_all_progress",
                    phase="bot_started",
                    total=total,
                    started=i + 1,
                    bot_id=bot.bot_id,
                )
            else:
                # A timed-out bot may still come up; move to the next one.
                logger.warning(
                    "Bot %s is not RUNNING after %.1fs; start_all moved on",
                    bot.bot_id,
                    verify_timeout_seconds,
                )
                self._bus.emit(
                    "bot_manager.start_all_progress",
                    phase="bot_timeout",
                    total=total,
                    started=i + 1,
                    bot_id=bot.bot_id,
                    timeout_seconds=verify_timeout_seconds,
                )
            if i < len(eligible) - 1:
                await asyncio.sleep(min_gap_seconds)
        self._bus.emit(
            "bot_manager.start_all_progress", phase="done", total=total, started=total
        )

    def cancel_start_all(self) -> None:
        """Abort an in-flight ``start_all`` after the current bot's
        start."""
        self._start_all_cancel = True
