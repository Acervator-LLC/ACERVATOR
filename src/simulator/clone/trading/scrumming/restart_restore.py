"""The one-time restore of the Stack Tranches a restart cancelled before ``_tick_initialise`` counted the held units."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta
from src.simulator.clone.bubble import ClockDatetime as datetime
from pathlib import Path
from typing import Any, Iterable, Optional

from ...core.log_paths import get_trade_dir
from ..bot_container import as_finite_float
from ..stack_math import (
    STACK_ORDER_ID_KEY,
    STACK_PRICE_KEY,
    STACK_STATUS_KEY,
    STACK_STATUS_PENDING,
    order_records,
    rung_open_units,
)
from .sizing import RestingSale, sales_past_target

RESTART_CANCEL_WINDOW = (
    datetime.fromisoformat("2026-12-16T23:25:10+00:00"),
    datetime.fromisoformat("2026-12-16T23:30:00+00:00"),
)
READ_STOP_MARGIN = timedelta(minutes=1)
STAMP_FIELD = '{"timestamp":"'
STAMP_TEXT_FORMAT = "%Y-%m-%dT%H:%M:%S"
WINDOW_FIRST_TEXT = RESTART_CANCEL_WINDOW[0].strftime(STAMP_TEXT_FORMAT)
STAMP_TEXT_LENGTH = len(WINDOW_FIRST_TEXT)
READ_STOP_TEXT = (RESTART_CANCEL_WINDOW[1] + READ_STOP_MARGIN).strftime(
    STAMP_TEXT_FORMAT
)
DIAGNOSTICS_FILES = "diagnostics.log*"
BOT_LOG_CATEGORY = "bot_log"
RESTART_CANCEL_LINE = re.compile(
    r"^STACK TRANCHE \d+ CANCELLED: (?P<units>\d+\.\d{8}) units at "
    r"\$(?P<price>\d+\.\d{8}), because (?P<reason>its fill at \$(?P=price) would "
    r"take the held units below the Target)\. Its units stay in the position\.$"
)
FIGURE_FORMAT = "{:.8f}"
CANCELLED_STATUS = "cancelled"
CANCEL_REASON_KEY = "cancel_reason"
RESTORE_DONE_KEY = "restart_restore_done"
RESTORE_DONE_ATTRIBUTE = "_restart_restore_done"

RESTORED_FORMAT = (
    "STACK TRANCHE {index} RESTORED: {units} units at ${price} read pending again, "
    "matched to its restart cancel line at {stamp}; its fill keeps the held units "
    "at or above the Target."
)
KEPT_FORMAT = (
    "STACK TRANCHE {index} STAYS CANCELLED: {units} units at ${price}, matched to its "
    "restart cancel line at {stamp}, would take the held units below the Target."
)
UNMATCHED_FORMAT = (
    "RESTART CANCEL LINE MATCHES NO STACK TRANCHE: {units} units at ${price}, logged "
    "at {stamp}; nothing is restored for it."
)
CROWDED_RECORD_FORMAT = (
    "STACK TRANCHE {index} LEFT CANCELLED: {count} restart cancel lines match its "
    "{units} units at ${price}, so the restore leaves it alone."
)
CROWDED_LINE_FORMAT = (
    "RESTART CANCEL LINE MATCHES {count} STACK TRANCHES: {units} units at ${price}, "
    "logged at {stamp}, so the restore leaves them alone."
)
SUMMARY_FORMAT = (
    "RESTART RESTORE DONE: {restored} restored, {kept} stay cancelled, {unmatched} "
    "line(s) match no Stack Tranche, {crowded} left alone; it runs once, and the "
    "bot's saved state records it under {key}."
)
WAITS_FORMAT = (
    "RESTART RESTORE WAITS: no diagnostics file under {trade_dir} could be read, so "
    "nothing changed and the restore runs at the next launch."
)

_LINES_READ: dict[str, dict[str, list[CancelLine]]] = {}


@dataclass(frozen=True)
class CancelLine:
    """One diagnostics cancel line's ``stamp``, ``units``, ``price`` and ``reason``, as ``_cancel_sales`` wrote them."""

    stamp: str
    units: str
    price: str
    reason: str


@dataclass(frozen=True)
class RestorePair:
    """A cancelled ``record``, its ``line``, and the ``sale`` ``passing_pairs`` weighs."""

    record: dict
    line: CancelLine
    sale: RestingSale


@dataclass
class Pairing:
    """``pair_restart_cancels``' pairs, unmatched lines, and the records and lines it leaves alone."""

    pairs: list[RestorePair] = field(default_factory=list)
    unmatched: list[CancelLine] = field(default_factory=list)
    crowded_records: list[tuple[dict, int]] = field(default_factory=list)
    crowded_lines: list[tuple[CancelLine, int]] = field(default_factory=list)


def cancel_line(entry: Any) -> Optional[tuple[str, CancelLine]]:
    """The bot id and ``CancelLine`` of a diagnostics ``entry`` inside ``RESTART_CANCEL_WINDOW``, else None."""
    if not isinstance(entry, dict) or entry.get("category") != BOT_LOG_CATEGORY:
        return None
    stamp = str(entry.get("timestamp", ""))
    try:
        moment = datetime.fromisoformat(stamp)
    except ValueError:
        return None
    if moment.tzinfo is None or not (
        RESTART_CANCEL_WINDOW[0] <= moment < RESTART_CANCEL_WINDOW[1]
    ):
        return None
    data = entry.get("data")
    message = str(data.get("message", "")) if isinstance(data, dict) else ""
    found = RESTART_CANCEL_LINE.match(message)
    if found is None:
        return None
    line = CancelLine(stamp, found["units"], found["price"], found["reason"])
    return str(entry.get("bot_id", "")), line


def read_cancel_lines(paths: Iterable[Path]) -> dict[str, list[CancelLine]]:
    """Each ``cancel_line`` of ``paths`` by bot id, skipping a file last written before ``RESTART_CANCEL_WINDOW`` opens."""
    lines: dict[str, list[CancelLine]] = defaultdict(list)
    for path in paths:
        if path.stat().st_mtime < RESTART_CANCEL_WINDOW[0].timestamp():
            continue
        with path.open(encoding="utf-8", errors="replace") as handle:
            for text in handle:
                if not text.startswith(STAMP_FIELD):
                    continue
                stamp = text[len(STAMP_FIELD) : len(STAMP_FIELD) + STAMP_TEXT_LENGTH]
                if stamp >= READ_STOP_TEXT:
                    break
                if stamp < WINDOW_FIRST_TEXT:
                    continue
                try:
                    found = cancel_line(json.loads(text))
                except ValueError:
                    continue
                if found is not None:
                    lines[found[0]].append(found[1])
    return dict(lines)


def restart_cancel_lines(trade_dir: Path) -> Optional[dict[str, list[CancelLine]]]:
    """``read_cancel_lines`` of ``trade_dir``'s ``DIAGNOSTICS_FILES``, once per run, or None where none can be read."""
    cached = _LINES_READ.get(str(trade_dir))
    if cached is not None:
        return cached
    paths = sorted(trade_dir.glob(DIAGNOSTICS_FILES))
    if not paths:
        return None
    try:
        lines = read_cancel_lines(paths)
    except OSError:
        return None
    _LINES_READ[str(trade_dir)] = lines
    return lines


def record_figures(record: dict) -> tuple[float, float]:
    """``record``'s open units and price as ``_open_stack_sales`` read them while it was pending."""
    units = rung_open_units({**record, STACK_STATUS_KEY: STACK_STATUS_PENDING})
    return units, as_finite_float(record.get(STACK_PRICE_KEY)) or 0.0


def cancelled_records(tranches: Any) -> list[dict]:
    """Each ``order_records`` entry of ``tranches`` that reads ``CANCELLED_STATUS`` and holds no venue order."""
    found = []
    for rung in tranches or ():
        if not isinstance(rung, dict):
            continue
        for record in order_records(rung):
            if record.get(STACK_STATUS_KEY) == CANCELLED_STATUS and not record.get(
                STACK_ORDER_ID_KEY
            ):
                found.append(record)
    return found


def pair_restart_cancels(records: list[dict], lines: list[CancelLine]) -> Pairing:
    """Match ``records`` one to one to ``lines`` by units, price and reason, and name the rest."""
    lines_by_key: dict[tuple[str, str], list[CancelLine]] = defaultdict(list)
    for line in lines:
        lines_by_key[(line.units, line.price)].append(line)
    records_by_key: dict[tuple[str, str], list[tuple[dict, float, float]]] = (
        defaultdict(list)
    )
    for record in records:
        units, price = record_figures(record)
        key = (FIGURE_FORMAT.format(units), FIGURE_FORMAT.format(price))
        records_by_key[key].append((record, units, price))
    pairing = Pairing()
    for key, key_lines in lines_by_key.items():
        matched = [
            one
            for one in records_by_key.get(key, [])
            if one[0].get(CANCEL_REASON_KEY) == key_lines[0].reason
        ]
        if not matched:
            pairing.unmatched.extend(key_lines)
        elif len(key_lines) > 1:
            pairing.crowded_records.extend((one[0], len(key_lines)) for one in matched)
        elif len(matched) > 1:
            pairing.crowded_lines.append((key_lines[0], len(matched)))
        else:
            record, units, price = matched[0]
            sale = RestingSale(price, units, record)
            pairing.pairs.append(RestorePair(record, key_lines[0], sale))
    return pairing


def passing_pairs(
    pending: list,
    pairs: list[RestorePair],
    held_units: float,
    target_usd: float,
    quote_to_usd: float,
) -> tuple[list[RestorePair], list[RestorePair]]:
    """``pairs``, lowest price first, that ``sales_past_target`` admits beside ``pending`` with no new failure, and the rest."""
    base = list(pending)
    failing = {
        id(sale)
        for sale in sales_past_target(base, held_units, target_usd, quote_to_usd)
    }
    passed: list[RestorePair] = []
    kept: list[RestorePair] = []
    for pair in sorted(pairs, key=lambda one: one.sale.price):
        trial = [*base, pair.sale]
        past = sales_past_target(trial, held_units, target_usd, quote_to_usd)
        if all(id(sale) in failing for sale in past):
            base = trial
            passed.append(pair)
        else:
            kept.append(pair)
    return passed, kept


def pair_text(template: str, pair: RestorePair) -> str:
    """``template`` filled with ``pair``'s record index and its line's units, price and stamp."""
    line = pair.line
    return template.format(
        index=pair.record.get("index"),
        units=line.units,
        price=line.price,
        stamp=line.stamp,
    )


def restore_restart_cancels(bot: Any, trade_dir: Optional[Path] = None) -> None:
    """Once per bot, read pending again each restart cancel ``passing_pairs`` admits, writing one ``bot.log`` line per decision."""
    if getattr(bot, RESTORE_DONE_ATTRIBUTE, False) is True:
        return
    folder = trade_dir if trade_dir is not None else get_trade_dir()
    lines = restart_cancel_lines(folder)
    messages: list[str] = []
    if lines is None:
        messages.append(WAITS_FORMAT.format(trade_dir=folder))
    else:
        bot_lines = lines.get(str(bot.bot_id), [])
        pairing = pair_restart_cancels(
            cancelled_records(bot._stack_tranches), bot_lines
        )
        passed, kept = passing_pairs(
            bot._split_stack_sales()[2],
            pairing.pairs,
            float(bot._current_holdings),
            float(bot._target_balance),
            float(bot._quote_to_usd or 1.0),
        )
        for pair in passed:
            pair.record[STACK_STATUS_KEY] = STACK_STATUS_PENDING
            pair.record.pop(CANCEL_REASON_KEY, None)
            messages.append(pair_text(RESTORED_FORMAT, pair))
        messages.extend(pair_text(KEPT_FORMAT, pair) for pair in kept)
        for line in pairing.unmatched:
            messages.append(
                UNMATCHED_FORMAT.format(
                    units=line.units, price=line.price, stamp=line.stamp
                )
            )
        for record, count in pairing.crowded_records:
            units, price = record_figures(record)
            messages.append(
                CROWDED_RECORD_FORMAT.format(
                    index=record.get("index"),
                    count=count,
                    units=FIGURE_FORMAT.format(units),
                    price=FIGURE_FORMAT.format(price),
                )
            )
        for line, count in pairing.crowded_lines:
            messages.append(
                CROWDED_LINE_FORMAT.format(
                    count=count, units=line.units, price=line.price, stamp=line.stamp
                )
            )
        if bot_lines:
            messages.append(
                SUMMARY_FORMAT.format(
                    restored=len(passed),
                    kept=len(kept),
                    unmatched=len(pairing.unmatched),
                    crowded=len(pairing.crowded_records) + len(pairing.crowded_lines),
                    key=RESTORE_DONE_KEY,
                )
            )
        setattr(bot, RESTORE_DONE_ATTRIBUTE, True)
    for message in messages:
        bot._bus.emit("bot.log", bot_id=bot.bot_id, message=message)
