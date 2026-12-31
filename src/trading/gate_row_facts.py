"""``write_once`` writes each gate row's facts onto the stored piece its booking wrote, where that call sent its order."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..core.io_utils import atomic_write_json
from ..core.log_paths import ORDER_LOG_NAME, gate_log_files
from ..exchange.history_store import (
    GATE_ROW_FACT_FIELDS,
    GATE_ROW_SOURCE,
    READ_AT_KEY,
    SOURCE_KEY,
    HistoryStore,
    piece_key,
)
from .container.order_path import STEP_ANSWERED, STEP_FILLED, STEP_OPEN

logger = logging.getLogger("acervator.trading.gate_row_facts")

#: The file under the History store folder whose presence marks the write done.
DONE_FILE = "gate_row_facts.json"

#: Seconds one booking's gate row, its FILLED step and its piece line lie within.
BOOKING_SPAN_S = 2.0

#: The bytes a gate row written at a fill holds, and those every order log step holds.
FIRE_MARK = b'"trade_action":"'
STEP_MARK = b'"step":"'

#: The gate row field a quiet tick and a refused press carry, and a booking's row does not.
TICK_EXIT_KEY = "tick_exit"


@dataclass(frozen=True)
class OrderStep:
    """One order log line of one bot: its moment, step, side, market and venue order id."""

    at_s: float
    step: str
    side: str
    symbol: str
    order_id: str


@dataclass(frozen=True)
class FireRow:
    """One gate row a booking wrote: its moment, side, market and ``data``."""

    at_s: float
    side: str
    symbol: str
    data: dict


@dataclass
class FilledStep:
    """One FILLED step of an order, the facts its gate row gives, and whether a piece took it."""

    at_s: float
    facts: Optional[dict]
    taken: bool = False


def moment_s(text: Any) -> Optional[float]:
    """The unix seconds of one log line's ISO ``timestamp``, None where it holds none."""
    try:
        return datetime.fromisoformat(str(text)).timestamp()
    except ValueError:
        return None


def order_log_files(trade_dir: Path) -> list:
    """``ORDER_LOG_NAME`` under ``trade_dir`` and its numbered backups, oldest first."""
    active = trade_dir / ORDER_LOG_NAME
    backups = [
        one
        for one in trade_dir.glob(ORDER_LOG_NAME + ".*")
        if one.suffix.lstrip(".").isascii() and one.suffix.lstrip(".").isdigit()
    ]
    backups.sort(key=lambda one: int(one.suffix.lstrip(".")), reverse=True)
    return backups + ([active] if active.is_file() else [])


def marked_rows(path: Path, mark: bytes) -> list:
    """Each JSON object line of ``path`` holding ``mark``; a file the disk refuses gives none."""
    rows: list = []
    try:
        with open(path, "rb") as handle:
            for line in handle:
                if mark not in line:
                    continue
                try:
                    held = json.loads(line)
                except ValueError:
                    continue
                if isinstance(held, dict):
                    rows.append(held)
    except OSError as exc:
        logger.warning("Gate row facts: %s could not be read (%s)", path.name, exc)
    return rows


def bot_of(row: dict) -> tuple:
    """The exchange and bot id one log line names."""
    return (str(row.get("exchange") or ""), str(row.get("bot_id") or ""))


def order_steps(trade_dir: Path) -> dict:
    """Each bot's ``OrderStep`` lines by ``bot_of``, oldest first."""
    steps: dict = {}
    for path in order_log_files(trade_dir):
        for row in marked_rows(path, STEP_MARK):
            data = row.get("data")
            at = moment_s(row.get("timestamp"))
            if not isinstance(data, dict) or at is None:
                continue
            steps.setdefault(bot_of(row), []).append(
                OrderStep(
                    at,
                    str(data.get("step") or ""),
                    str(data.get("side") or ""),
                    str(data.get("symbol") or ""),
                    str(data.get("order_id") or ""),
                )
            )
    for held in steps.values():
        held.sort(key=lambda one: one.at_s)
    return steps


def fire_rows(trade_dir: Path, since_s: float) -> dict:
    """Each bot's ``FireRow`` lines by ``bot_of``, oldest first, from gate logs written since ``since_s``."""
    rows: dict = {}
    for path in gate_log_files(trade_dir):
        try:
            if path.stat().st_mtime < since_s:
                continue
        except OSError:
            continue
        for row in marked_rows(path, FIRE_MARK):
            data = row.get("data")
            at = moment_s(row.get("timestamp"))
            if not isinstance(data, dict) or at is None or TICK_EXIT_KEY in data:
                continue
            rows.setdefault(bot_of(row), []).append(
                FireRow(
                    at, str(data.get("side") or ""), str(data.get("symbol") or ""), data
                )
            )
    for held in rows.values():
        held.sort(key=lambda one: one.at_s)
    return rows


def sent_in_call(steps: list, at: int) -> bool:
    """True where ``steps[at]`` follows its order's ANSWERED step with only that order's OPEN steps between."""
    order = steps[at].order_id
    for step in reversed(steps[:at]):
        if step.order_id != order or step.step not in (STEP_OPEN, STEP_ANSWERED):
            return False
        if step.step == STEP_ANSWERED:
            return True
    return False


def booked_rows(steps: list, fires: list) -> dict:
    """Each FILLED step's index with the bot's last ``FireRow`` since the previous FILLED step, on its side and market."""
    merged = sorted(
        [(row.at_s, 0, at) for at, row in enumerate(fires)]
        + [
            (step.at_s, 1, at)
            for at, step in enumerate(steps)
            if step.step == STEP_FILLED
        ]
    )
    paired: dict = {}
    last: Optional[FireRow] = None
    for at_s, kind, at in merged:
        if kind == 0:
            last = fires[at]
            continue
        row, last = last, None
        step = steps[at]
        if row is None or (row.side, row.symbol) != (step.side, step.symbol):
            continue
        if at_s - row.at_s <= BOOKING_SPAN_S:
            paired[at] = row
    return paired


def gate_facts(row: FireRow) -> dict:
    """The ``GATE_ROW_FACT_FIELDS`` ``row`` holds, its moment under ``READ_AT_KEY`` and ``GATE_ROW_SOURCE``."""
    facts = {name: row.data[name] for name in GATE_ROW_FACT_FIELDS if name in row.data}
    facts[SOURCE_KEY] = GATE_ROW_SOURCE
    facts[READ_AT_KEY] = row.at_s
    return facts


def filled_steps(steps: dict, fires: dict) -> dict:
    """Each order's ``FilledStep`` list by exchange, bot and order, holding ``gate_facts`` where ``sent_in_call``."""
    held: dict = {}
    for bot, bot_steps in steps.items():
        paired = booked_rows(bot_steps, fires.get(bot, []))
        for at, step in enumerate(bot_steps):
            if step.step != STEP_FILLED or not step.order_id:
                continue
            row = paired.get(at)
            facts = (
                gate_facts(row)
                if row is not None and sent_in_call(bot_steps, at)
                else None
            )
            held.setdefault((*bot, step.order_id), []).append(
                FilledStep(step.at_s, facts)
            )
    return held


def piece_facts(pieces: list, held: dict) -> dict:
    """``gate_facts`` by ``piece_key`` for each of ``pieces`` its nearest earlier untaken ``FilledStep`` gives."""
    found: dict = {}
    for piece in pieces:
        stamp = float(piece["timestamp"])
        chosen: Optional[FilledStep] = None
        for one in held.get(
            (piece["exchange"], piece["bot_id"], piece["order_id"]), []
        ):
            if one.taken or not one.at_s <= stamp <= one.at_s + BOOKING_SPAN_S:
                continue
            if chosen is None or one.at_s > chosen.at_s:
                chosen = one
        if chosen is None:
            continue
        chosen.taken = True
        if chosen.facts is not None:
            found[piece_key(piece)] = chosen.facts
    return found


def write_once(store: HistoryStore, trade_dir: Path) -> Optional[dict]:
    """Write ``piece_facts`` into each stored market unless ``DONE_FILE`` exists; answers the counts, None where skipped."""
    root = Path(store.root)
    done = root / DONE_FILE
    if not root.is_dir() or done.exists():
        return None
    steps = order_steps(trade_dir)
    first = min((held[0].at_s for held in steps.values() if held), default=None)
    fires = fire_rows(trade_dir, first - BOOKING_SPAN_S) if first is not None else {}
    held = filled_steps(steps, fires)
    fills = markets = 0
    for exchange, symbol in store.markets():
        found = piece_facts(store.market_pieces(exchange, symbol), held)
        written = store.add_piece_facts(exchange, symbol, found) if found else 0
        fills += written
        markets += int(written > 0)
    counts = {
        "written_s": time.time(),
        "fills": fills,
        "markets": markets,
        "gate_rows": sum(len(rows) for rows in fires.values()),
    }
    try:
        atomic_write_json(done, counts)
    except OSError as exc:
        logger.warning("Gate row facts: %s was not written (%s)", DONE_FILE, exc)
    return counts


def counts_line(counts: dict) -> str:
    """The launch log line naming what ``write_once`` wrote."""
    return (
        f"History store: the gate facts of {counts['fills']} stored fill(s) written "
        f"into {counts['markets']} market file(s), from {counts['gate_rows']} gate "
        f"row(s) at a fill; this write runs once"
    )


__all__ = [
    "BOOKING_SPAN_S",
    "DONE_FILE",
    "FilledStep",
    "FireRow",
    "OrderStep",
    "booked_rows",
    "counts_line",
    "filled_steps",
    "fire_rows",
    "gate_facts",
    "order_steps",
    "piece_facts",
    "sent_in_call",
    "write_once",
]
