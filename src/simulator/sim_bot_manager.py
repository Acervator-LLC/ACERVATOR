"""The Simulator's bot manager: the parts of ``BotManager`` that hold and move
bots, forked over the ``SimBot`` records ``FleetSource`` holds from the sim
fleet file, imported and wizard-created alike.

``SimBotManager`` answers ``get_bot``, ``start``, ``pause``, ``stop``,
``restart`` and ``unregister``, the verbs the command bar's handler asks of the
live bot manager and the live bot. Each verb moves ``state_when_saved`` on one
held record through ``FleetSource.set_state`` under ``BotContainer``'s own rule
for that verb, and ``unregister`` drops the record through
``FleetSource.remove``. ``SimBotManager`` holds one ``FleetSource`` and no
venue, no connector, no event bus and no coroutine.
"""

from __future__ import annotations

import logging
from typing import Optional

from ..trading.coin_holder import RESTART_PATH, START_PATH, CoinHeld
from ..trading.container.config import BotState
from .fleet_source import FleetSource, SimBot

logger = logging.getLogger("acervator.simulator.fleet")

#: The states ``BotContainer.start`` refuses to start from.
ALREADY_RUNNING_STATES = (BotState.RUNNING.value, BotState.STARTING.value)


class SimBotManager:
    """The registry and the state moves of the sim fleet, over one
    ``FleetSource``."""

    def __init__(self, fleet_source: FleetSource) -> None:
        self._fleet = fleet_source

    def get_bot(self, bot_id: str) -> Optional[SimBot]:
        """The held ``SimBot`` under ``bot_id``, imported or wizard-created, or
        None, as ``BotManager.get_bot`` answers None for an unregistered id."""
        return self._fleet.sim_bot_for(bot_id)

    def bots(self) -> list[SimBot]:
        """Every held ``SimBot``, the registry ``BotManager._bots`` holds on
        Live: what ``FleetSource.bots`` answers, whatever each record's origin."""
        return list(self._fleet.bots())

    def _require(self, bot_id: str) -> SimBot:
        bot = self.get_bot(bot_id)
        if bot is None:
            raise KeyError(f"no sim bot is held under {str(bot_id)!r}")
        return bot

    def _refuse_held(self, bot: SimBot, path: str) -> None:
        """Raise ``CoinHeld`` with ``FleetSource.held_line`` when another sim bot runs ``bot``'s coin on its exchange."""
        line = self._fleet.held_line(path, bot)
        if line:
            raise CoinHeld(line)

    def start(self, bot_id: str, path: str = START_PATH) -> str:
        """``BotContainer.start``'s rule: a bot in ``ALREADY_RUNNING_STATES``
        keeps its state and logs one warning, every other state clears
        ``stats.last_error`` and lands on ``running``. Answers the state
        after; ``_refuse_held`` under ``path`` raises before the move."""
        bot = self._require(bot_id)
        if bot.state in ALREADY_RUNNING_STATES:
            logger.warning("Bot %s already running", bot_id)
            return bot.state
        self._refuse_held(bot, path)
        return self._fleet.set_state(bot_id, BotState.RUNNING.value, clear_error=True)

    def pause(self, bot_id: str) -> str:
        """``BotContainer.pause``'s rule: any state lands on ``paused``."""
        self._require(bot_id)
        return self._fleet.set_state(bot_id, BotState.PAUSED.value)

    def stop(self, bot_id: str) -> str:
        """``BotContainer.stop``'s rule: any state lands on ``stopped``."""
        self._require(bot_id)
        return self._fleet.set_state(bot_id, BotState.STOPPED.value)

    def restart(self, bot_id: str, path: str = RESTART_PATH) -> str:
        """The window's restart sequence with no reconnect: ``stop`` then
        ``start``, so the bot lands on ``running``; ``_refuse_held`` under
        ``path`` raises before the ``stop``."""
        self._refuse_held(self._require(bot_id), path)
        self.stop(bot_id)
        return self.start(bot_id, path)

    def unregister(self, bot_id: str) -> bool:
        """Drop the held record through ``FleetSource.remove``, as
        ``BotManager.unregister`` drops a bot from its registry and its state
        file; answers whether one was held."""
        return self._fleet.remove(bot_id)


__all__ = ["ALREADY_RUNNING_STATES", "SimBotManager"]
