"""The trading variables log: one line per change to a variable a Live bot trades by, never pruned."""

from __future__ import annotations

import json
import logging
from threading import Lock
from typing import Any, Optional

from .log_paths import VARIABLES_LOG_NAME, get_trade_dir
from .logging_engine import LogCategory, LogEntry, NDJSONWriter, backups_kept

logger = logging.getLogger("acervator.trading_variables")

#: The key each line's ``LogEntry.data`` names its kind under.
KIND_KEY = "kind"

#: One line at each launch: the build and the Dynamic ReWire group.
LAUNCH_LINE = "launch"
#: One line for each bot at launch: its settings A, B and C as loaded.
LOADED_LINE = "loaded"
#: One line at each save that finds a bot's settings changed.
SETTINGS_LINE = "settings"
#: One line at launch and at each push of the fleet's TA Weights.
TA_WEIGHTS_LINE = "ta_weights"
#: One line at each change of the Dynamic ReWire group.
REWIRE_LINE = "rewire"
#: One line at each save that finds the Smart Wires or their ledgers changed.
WIRES_LINE = "wires"
#: One line at each save that finds a bot's ledger changed.
LEDGER_LINE = "ledger"
#: One line at each save that finds a bot's run state changed.
RUN_STATE_LINE = "run_state"
#: One line at each venue balance answer that moved its currency's figure.
BALANCE_LINE = "balance"
#: One line at each bot's first read of its market's rules in a session.
RULES_LINE = "rules"


def plain_value(value: Any) -> Any:
    """A set as its sorted list, and any other value JSON cannot hold as its text."""
    if isinstance(value, (set, frozenset)):
        return sorted(value, key=str)
    return str(value)


def plain(value: Any) -> Any:
    """``value`` as plain JSON values, through ``plain_value`` where JSON cannot hold one."""
    return json.loads(json.dumps(value, default=plain_value))


class VariablesLog:
    """The one ``NDJSONWriter`` of ``VARIABLES_LOG_NAME`` and the venue figures ``keep_balance`` last wrote."""

    def __init__(self) -> None:
        self._writer: Optional[NDJSONWriter] = None
        self._lock = Lock()
        self._balances: dict[tuple[str, str], tuple] = {}

    def writer(self) -> NDJSONWriter:
        """The writer of ``VARIABLES_LOG_NAME`` under ``get_trade_dir``, built at its first line."""
        with self._lock:
            if self._writer is None:
                self._writer = NDJSONWriter(
                    get_trade_dir() / VARIABLES_LOG_NAME,
                    backup_count=backups_kept(VARIABLES_LOG_NAME),
                )
            return self._writer

    def keep(self, kind: str, data: dict, exchange: str = "", bot_id: str = "") -> bool:
        """Append one ``kind`` line holding ``data``; False, with one warning, where it was not written."""
        try:
            entry = LogEntry(
                category=LogCategory.VARIABLE.value,
                exchange=str(exchange or ""),
                bot_id=str(bot_id or ""),
                data=plain({KIND_KEY: kind, **data}),
            )
            self.writer().write(entry)
        except (OSError, TypeError, ValueError, RecursionError) as exc:
            logger.warning(
                "A %s line was not written to %s: %s", kind, VARIABLES_LOG_NAME, exc
            )
            return False
        return True

    def keep_balance(self, exchange: str, currency: str, balance: Any) -> bool:
        """Keep ``balance`` of ``currency`` on ``exchange`` where its free, used, total or absent moved."""
        figures = tuple(
            getattr(balance, name, None) for name in ("free", "used", "total", "absent")
        )
        held = (str(exchange or ""), str(currency or ""))
        with self._lock:
            if self._balances.get(held) == figures:
                return False
            self._balances[held] = figures
        return self.keep(
            BALANCE_LINE,
            {
                "currency": held[1],
                "free": figures[0],
                "used": figures[1],
                "total": figures[2],
                "absent": figures[3],
            },
            exchange=held[0],
        )


#: The ``VariablesLog`` every Live writer of ``VARIABLES_LOG_NAME`` appends through.
VARIABLES_LOG = VariablesLog()


def keep_variable(kind: str, data: dict, exchange: str = "", bot_id: str = "") -> bool:
    """``VARIABLES_LOG.keep`` of one ``kind`` line holding ``data``."""
    return VARIABLES_LOG.keep(kind, data, exchange=exchange, bot_id=bot_id)


def keep_balance(exchange: str, currency: str, balance: Any) -> bool:
    """``VARIABLES_LOG.keep_balance`` of one venue answer for ``currency``."""
    return VARIABLES_LOG.keep_balance(exchange, currency, balance)
