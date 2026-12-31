"""Each bot's settings, ledger and run state, and the fleet's Smart Wires, compared at each save and kept on change."""

from __future__ import annotations

import logging
from typing import Any, Optional

from ...core.trading_variables import (
    LEDGER_LINE,
    LOADED_LINE,
    RUN_STATE_LINE,
    SETTINGS_LINE,
    WIRES_LINE,
    keep_variable,
    plain,
)
from ...exchange.history_store import FACTS_KEY
from .config import as_finite_float

logger = logging.getLogger("acervator.bot")

#: The saved bot record's key for its settings A, B and C, the newest first.
SETTINGS_HISTORY_KEY = "settings_history"

#: How many settings sets a bot keeps: A, the current, B, the one before, C, two changes old.
SETTINGS_HELD = 3

#: The key of one history entry holding its settings.
SETTINGS_KEY = "settings"

#: The key of one history entry holding the epoch second it took effect, None where unknown.
SINCE_KEY = "since"

#: The ``scrumming_state`` keys a ledger line holds.
LEDGER_KEYS = (
    "target_balance",
    "anchor_target_balance",
    "fold_cycle_cap_consumed",
    "surplus_past_cap_usd",
    "main_lots",
    "entry_price",
    "first_buy_made",
    "fold_tranches",
    "stack_tranches",
    "pending_wire_credits",
    "pending_wire_ledger",
    "hedge_bal",
    "scrum_target_mode",
    "scrum_target_side",
    "cb_hard_tripped",
    "cb_soft_active_side",
    "detonation_last_signal_bullish",
    "opposing_anchor_due",
    "opposing_fill_price",
    "resting_orders",
)

#: The ``extractor_state`` keys a ledger line holds.
EXTRACTOR_LEDGER_KEYS = ("positions", "chunk_free_base", "watch_list", "resting_orders")

#: The keys of an Extractor position that move with each price read, which a ledger line leaves out.
POSITION_PRICE_KEYS = ("last_price_base_per_alt", "last_priced_at")

#: The run state a line names for a bot no longer in the fleet.
REMOVED_STATE = "removed"


def flat_settings(record: dict) -> dict:
    """``config`` of a ``BotContainer.settings_record`` with the phantom values beside it, as plain JSON."""
    held = dict(record.get("config") or {})
    held.update({name: value for name, value in record.items() if name != "config"})
    return plain(held)


def settings_entry(settings: dict, since: Optional[float]) -> dict:
    """One history entry: ``settings`` and the epoch second ``since`` it took effect."""
    return {SETTINGS_KEY: settings, SINCE_KEY: since}


def loaded_history(saved: Any, settings: dict) -> list:
    """The A, B and C a saved record holds, else ``settings`` as A dated unknown."""
    entries = [
        one
        for one in (saved if isinstance(saved, list) else [])
        if isinstance(one, dict) and isinstance(one.get(SETTINGS_KEY), dict)
    ]
    if not entries:
        return [settings_entry(settings, None)]
    return [
        settings_entry(one[SETTINGS_KEY], as_finite_float(one.get(SINCE_KEY)))
        for one in entries[:SETTINGS_HELD]
    ]


def shifted_history(history: list, settings: dict, since: float) -> list:
    """``settings`` as A dated ``since``, the old A as B and the old B as C."""
    return [settings_entry(settings, since), *history][:SETTINGS_HELD]


def changed_settings(before: dict, after: dict) -> dict:
    """Each setting whose value differs between ``before`` and ``after``, as those two values."""
    return {
        name: [before.get(name), after.get(name)]
        for name in sorted(set(before) | set(after))
        if before.get(name) != after.get(name)
    }


def without_facts(records: Any) -> list:
    """Each resting order record of ``records`` without its ``FACTS_KEY``."""
    return [
        {name: value for name, value in one.items() if name != FACTS_KEY}
        for one in (records if isinstance(records, list) else [])
        if isinstance(one, dict)
    ]


def extractor_ledger(saved: dict) -> dict:
    """``EXTRACTOR_LEDGER_KEYS`` of an Extractor's saved state, each position without ``POSITION_PRICE_KEYS``."""
    row = {name: saved.get(name) for name in EXTRACTOR_LEDGER_KEYS}
    positions = saved.get("positions")
    if isinstance(positions, dict):
        row["positions"] = {
            pair: {
                name: value
                for name, value in held.items()
                if name not in POSITION_PRICE_KEYS
            }
            for pair, held in positions.items()
            if isinstance(held, dict)
        }
    return row


def ledger_of(state: dict) -> dict:
    """The ledger row of one saved bot ``state``, as plain JSON; empty where it holds no runtime state."""
    scrumming = state.get("scrumming_state")
    extractor = state.get("extractor_state")
    if isinstance(scrumming, dict):
        row = {name: scrumming.get(name) for name in LEDGER_KEYS}
    elif isinstance(extractor, dict):
        row = extractor_ledger(extractor)
    else:
        return {}
    row["resting_orders"] = without_facts(row.get("resting_orders"))
    return plain(row)


class FleetChanges:
    """The ledgers, run states and Smart Wires the last fleet save kept, compared at the next."""

    def __init__(self) -> None:
        self._ledgers: dict[str, dict] = {}
        self._run_states: dict[str, str] = {}
        self._wires: Optional[dict] = None

    def keep_loaded(self, bot: Any, record: dict) -> None:
        """Set ``bot.settings_history`` from its saved ``record`` and write its loaded line."""
        try:
            settings = flat_settings(bot.settings_record())
            bot.settings_history = loaded_history(
                record.get(SETTINGS_HISTORY_KEY), settings
            )
        except (AttributeError, TypeError, ValueError, RecursionError) as exc:
            logger.warning(
                "Bot %s loaded with no settings history: %s",
                getattr(bot, "bot_id", "?"),
                exc,
            )
            return
        keep_variable(
            LOADED_LINE,
            {SETTINGS_HISTORY_KEY: bot.settings_history},
            exchange=bot.config.exchange_id,
            bot_id=bot.bot_id,
        )

    def keep_bot(self, bot: Any, state: dict, now: float) -> None:
        """Keep each change ``state`` shows since this bot's last save, and put its A, B and C on ``state``."""
        try:
            self._keep_settings(bot, now)
            self._keep_row(bot, LEDGER_LINE, self._ledgers, ledger_of(state))
            self._keep_row(
                bot,
                RUN_STATE_LINE,
                self._run_states,
                str(state.get("state_when_saved") or ""),
            )
        except (AttributeError, TypeError, ValueError, RecursionError) as exc:
            logger.warning(
                "Bot %s: its changes at this save were not kept: %s",
                getattr(bot, "bot_id", "?"),
                exc,
            )
        state[SETTINGS_HISTORY_KEY] = list(getattr(bot, "settings_history", []) or [])

    @staticmethod
    def _keep_settings(bot: Any, now: float) -> None:
        """Make ``bot``'s settings its A where they differ from its A, and write the settings line."""
        settings = flat_settings(bot.settings_record())
        history = list(bot.settings_history or [])
        if history and history[0].get(SETTINGS_KEY) == settings:
            return
        if history:
            before = history[0].get(SETTINGS_KEY) or {}
            since = now
        else:
            before = {}
            since = as_finite_float(getattr(bot.stats, "created_s", None)) or now
        bot.settings_history = shifted_history(history, settings, since)
        keep_variable(
            SETTINGS_LINE,
            {
                "changed": changed_settings(before, settings),
                SETTINGS_HISTORY_KEY: bot.settings_history,
            },
            exchange=bot.config.exchange_id,
            bot_id=bot.bot_id,
        )

    @staticmethod
    def _keep_row(bot: Any, kind: str, kept: dict, row: Any) -> None:
        """Write ``row`` as a ``kind`` line where it differs from what ``kept`` holds for ``bot``."""
        if kept.get(bot.bot_id) == row:
            return
        kept[bot.bot_id] = row
        keep_variable(
            kind,
            {kind: row},
            exchange=bot.config.exchange_id,
            bot_id=bot.bot_id,
        )

    def keep_fleet(self, bot_ids: set) -> None:
        """Write a removed run state line for each bot a save kept before and ``bot_ids`` no longer holds."""
        for gone in sorted(set(self._run_states) - set(bot_ids)):
            self._run_states.pop(gone, None)
            self._ledgers.pop(gone, None)
            keep_variable(RUN_STATE_LINE, {RUN_STATE_LINE: REMOVED_STATE}, bot_id=gone)

    def keep_wires(self, wires: list, ledgers: list) -> None:
        """Write the Smart Wires and their ledgers where either differs from the last save's."""
        try:
            held = plain({"wires": wires, "ledgers": ledgers})
        except (TypeError, ValueError, RecursionError) as exc:
            logger.warning("The Smart Wires at this save were not kept: %s", exc)
            return
        if held == self._wires:
            return
        self._wires = held
        keep_variable(WIRES_LINE, held)
