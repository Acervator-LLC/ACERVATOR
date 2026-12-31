"""Validation's baseline: each recorded trade's candle, answered by the Simulator's copy of the bot that made it.

``bot_trades`` reads the orders the History data books to each seated bot,
``trade_plan`` splits them at the bot's opening fill, ``CopyRows`` keeps the
gate rows and refusal lines the copy's bots emit, and ``bot_baseline`` lists
each recorded trade's candle of one bot as the copy answered it. ``log_list``
writes the list to the run's log, each row naming the run.
"""

from __future__ import annotations

import bisect
import json
import logging
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

from .clone.core.log_paths import gate_log_files
from .clone.exchange.history_store import read_lines
from .clone.trading.gate_vocabulary import gate_for_blocker, gate_light_row
from .clone.trading.stone_tablets.registry import NATIVE_TIMEFRAME, step_ms
from .ytd_snapshot import (
    LABELS,
    LEDGER_VALUE,
    OLDEST_SOURCE,
    RULES_VALUE,
    RUN_STATE_VALUE,
    SETTINGS_VALUE,
    TARGET_VALUE,
    TRANCHES_VALUE,
    WIRE_VALUE,
)
from .ytd_trade_source import ANCHOR_SETTING, ROW_FIGURES, ROW_FLAGS, moment_ms

logger = logging.getLogger("acervator.simulator.validation")

#: ``live_code.LiveCode.mark``: a bot id and a moment to the ``CodeMark`` of Live's build then.
CodeMarker = Callable[[str, int], Any]

#: What a stretch holds after the oldest settings set, and what venue rules hold with no record.
OLDEST_HOLDS = "the oldest set in Live's settings history"
RULES_HOLDS = "the rules of the Simulator's own record"
#: The values whose stretch with no earlier record holds the copy's own value.
COPY_VALUES = (TRANCHES_VALUE, WIRE_VALUE, LEDGER_VALUE, RUN_STATE_VALUE)
#: What ``held_text`` answers for a stretch whose newest earlier record or whose kind is named here.
HELD_BY_SOURCE = {OLDEST_SOURCE: OLDEST_HOLDS}
HELD_BY_KIND = {RULES_VALUE: RULES_HOLDS}

#: Used when a tablet holds too few rows for a gap to be measured.
FALLBACK_INTERVAL_MS = 300_000

#: The span of one candle of the copy's tablets, in milliseconds.
CANDLE_MS = step_ms(NATIVE_TIMEFRAME)
MS_PER_S = 1000

SNAPPED = "snapped"
NO_TABLET = "no_tablet"
BEFORE_FIRST_CANDLE = "before_first_candle"
AFTER_LAST_CANDLE = "after_last_candle"
INSIDE_GAP = "inside_gap"

BUY = "BUY"
SELL = "SELL"

#: What one listed candle reads.
OPENING = "opening"
AGREES = "agrees"
DIFFERS = "differs"
NOT_REACHED = "not reached"
NOT_RUN = "not run"
STATUSES = (OPENING, AGREES, DIFFERS, NOT_REACHED, NOT_RUN)

#: The topics of the copy's bus whose rows ``CopyRows`` keeps.
GATE_TOPIC = "bot.gate_decision"
LOG_TOPIC = "bot.log"
READ_TOPICS = (GATE_TOPIC, LOG_TOPIC)
#: A ``LOG_TOPIC`` line ``CopyRows`` keeps holds one of these words.
REFUSAL_WORDS = ("REFUSED", "ABORTED", "FAILED")

#: The marks a gate log line written at a fill carries.
FIRE_MARK = b'"trade_action":"'
BOT_MARK = b'"bot_id":"'
#: How far a recorded gate row may sit from a fill and still be its row.
GATE_MATCH_WINDOW_MS = 300_000

#: The gate label whose blocker holds the copy's indicator vote.
VOTE_LABEL = "TA"
SCRUM_BANK = "S"
FOLD_BANK = "F"
BLOCKED_STATE = "blocked"
#: The relative gap under which two recorded figures read the same.
FIGURE_TOLERANCE = 1e-9

#: One list row ``log_list`` writes: the run's id, the bot, the row's kind and its JSON.
ROW_LOG_FORMAT = "Validation baseline (run %s): %s %s %s"
BOT_ROW = "bot"
CANDLE_ROW = "candle"
UNMATCHED_ROW = "unmatched"
SEAT_ROW = "seat"

ORDER_FORMAT = "order: the copy's order in this candle was a {side} of {units:.8g}"
SETTING_FORMAT = (
    "setting: {name} reads {seated} on the seated bot and {recorded} in the "
    "History data's gate row at this fill"
)
VOTE_FORMAT = (
    "indicator vote: the copy's {gate} gate held the {side} ({blocker}); its vote "
    "read {copy_vote}, and Live's row at this fill read {live_vote}"
)
GATE_FORMAT = "gate: the copy's {gate} gate held the {side} ({blocker})"
UNLABELLED_FORMAT = "gate: the copy held the {side} ({blocker})"
ARMED_FORMAT = "the copy's {side} side was armed and it sent no order ({refusal})"
NOT_ARMED_FORMAT = "the copy's {side} side was not armed (tick exit: {exit})"
NO_ROW_TEXT = "the copy wrote no gate row by this candle's close"
NO_REFUSAL_TEXT = "no refusal line"
NO_LIVE_ROW_TEXT = "not in the History data's gate logs"

BOT_LINE_FORMAT = (
    "Validation baseline (run {run_id}): {bot_id} ({symbol}): {total} recorded "
    "trade candle(s): {agrees} agree, {differs} differ, {opening} open the run, "
    "{unreached} not reached; the copy sent orders the History data holds no "
    "fill for in {unmatched} other candle(s)."
)
NOT_RUN_LINE_FORMAT = (
    "Validation baseline (run {run_id}): {bot_id} ({symbol}): {total} recorded "
    "trade candle(s), not run: {reason}."
)
FIRST_LINE_FORMAT = (
    "Validation baseline (run {run_id}): {bot_id} first differs at the candle of "
    "{at} UTC: Live {verb} {units:.8g} at {price:.8g}; {difference}."
)
LIST_LINE_FORMAT = (
    "Validation baseline (run {run_id}): each candle's row is in the Simulator's "
    "own log."
)
STOPPED_FORMAT = (
    "Validation baseline (run {run_id}): Stop ended the copy's run, so each candle "
    "after it reads not reached."
)
SEAT_LINE_FORMAT = (
    "Validation seat (run {run_id}): {bot_id} ({symbol}): {values}; each "
    "stretch is in the Simulator's own log."
)
SEAT_VALUE_FORMAT = (
    "{label} recorded over {recorded} stretch(es) and not recorded over {missing}"
)
SEAT_GAP_FORMAT = (
    "Validation seat (run {run_id}): {bot_id} first has no record of {label} "
    "from {start} UTC to {end} UTC, where {holds} holds."
)
HELD_FORMAT = "the {source} of {at} UTC"
#: What a stretch with no earlier record holds: the seated record's value, or the copy's own.
SEATED_HOLDS = "the seated record's value"
OWN_HOLDS = "the copy's own value"

#: The key of a ``CANDLE_ROW`` and an ``UNMATCHED_ROW`` that holds ``CodeMark.row``.
CODE_FIELD = "live_code"
CODE_LINE_FORMAT = (
    "Validation baseline (run {run_id}): {bot_id}: at {total} difference(s) from "
    "Live, Live ran other gate or indicator code at {other}, the copy's code at "
    "{same}, and code not known at {unknown}."
)


def iso_stamp(ts_ms: Any) -> str:
    """``ts_ms`` as a UTC ``YYYY-MM-DDTHH:MM:SSZ`` stamp, empty at or below zero."""
    try:
        stamp = int(ts_ms)
    except (TypeError, ValueError):
        return ""
    if stamp <= 0:
        return ""
    moment = datetime.fromtimestamp(stamp / 1000.0, tz=timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def candle_interval_ms(candle_ts: Sequence[int]) -> int:
    """The most common positive gap between consecutive ``candle_ts`` values."""
    gaps: Counter = Counter()
    for index in range(1, len(candle_ts)):
        step = int(candle_ts[index]) - int(candle_ts[index - 1])
        if step > 0:
            gaps[step] += 1
    if not gaps:
        return FALLBACK_INTERVAL_MS
    return int(gaps.most_common(1)[0][0])


def snap_index(
    candle_ts: Sequence[int], trade_ts_ms: int, interval_ms: int
) -> tuple[int, str]:
    """The index of the candle whose period holds ``trade_ts_ms``, or ``-1`` with
    ``NO_TABLET``, ``BEFORE_FIRST_CANDLE``, ``AFTER_LAST_CANDLE`` or ``INSIDE_GAP``."""
    if not candle_ts:
        return -1, NO_TABLET
    if trade_ts_ms < int(candle_ts[0]):
        return -1, BEFORE_FIRST_CANDLE
    slot = bisect.bisect_right(candle_ts, trade_ts_ms) - 1
    if slot < 0:
        return -1, BEFORE_FIRST_CANDLE
    if trade_ts_ms < int(candle_ts[slot]) + interval_ms:
        return slot, SNAPPED
    if slot == len(candle_ts) - 1:
        return -1, AFTER_LAST_CANDLE
    return -1, INSIDE_GAP


def tablet_for(entries: Sequence[Any], asset: str, exchange_id: str):
    """The tablet entry for ``asset`` on ``exchange_id``, or None."""
    for entry in entries:
        if entry.asset == asset and entry.exchange_id == exchange_id:
            return entry
    return None


@dataclass(frozen=True)
class RecordedTrade:
    """One order the History data books to a bot: its first piece's time, side, units, price and fee."""

    order_id: str
    ts_ms: int
    side: str
    units: float
    price: float
    fee_usd: float

    @property
    def candle_ms(self) -> int:
        """The start of the ``CANDLE_MS`` candle whose period holds ``ts_ms``."""
        return self.ts_ms - self.ts_ms % CANDLE_MS


def order_price(pieces: Sequence[dict], units: float) -> float:
    """The units-weighted average price of ``pieces``, ``units`` of them in all; the first piece's price where ``units`` is not above zero."""
    if units <= 0.0:
        return float(pieces[0]["price"])
    return sum(float(one["amount"]) * float(one["price"]) for one in pieces) / units


def order_trade(order_id: str, pieces: Sequence[dict]) -> RecordedTrade:
    """The ``RecordedTrade`` of one order's piece lines: their summed units and fees, ``order_price``, and the first piece's time."""
    units = sum(float(one["amount"]) for one in pieces)
    first = min(pieces, key=lambda one: float(one["timestamp"]))
    return RecordedTrade(
        order_id=order_id,
        ts_ms=int(round(float(first["timestamp"]) * MS_PER_S)),
        side=str(first["side"]),
        units=units,
        price=order_price(pieces, units),
        fee_usd=sum(float(one["fee_usd"]) for one in pieces),
    )


def record_market(record: Any) -> tuple[str, str, str]:
    """The bot id, exchange and symbol a seated ``record`` names, empty where absent."""
    held = record if isinstance(record, dict) else {}
    config = held.get("config")
    settings = config if isinstance(config, dict) else {}
    return (
        str(held.get("bot_id") or ""),
        str(settings.get("exchange_id") or ""),
        str(settings.get("symbol") or ""),
    )


def bot_trades(history: Any, records: Sequence[Any]) -> dict[str, list[RecordedTrade]]:
    """Each order the History data books to each bot of ``records``, by bot id, oldest first."""
    files = {(one.exchange_id, one.symbol): one.file for one in history.entries()}
    found: dict[str, list[RecordedTrade]] = {}
    for record in records:
        bot_id, exchange_id, symbol = record_market(record)
        name = files.get((exchange_id, symbol))
        found[bot_id] = []
        if not bot_id or name is None:
            continue
        try:
            raw = (Path(history.root()) / name).read_bytes()
        except OSError as exc:
            logger.warning("History data: %s could not be read (%s)", name, exc)
            continue
        market, _kept, _damaged = read_lines(raw, exchange_id, symbol)
        orders: dict[str, list[dict]] = {}
        for at, piece in enumerate(market.pieces):
            if piece["bot_id"] == bot_id:
                orders.setdefault(piece["order_id"] or f"piece-{at}", []).append(piece)
        trades = [order_trade(key, pieces) for key, pieces in orders.items()]
        found[bot_id] = sorted(trades, key=lambda one: (one.ts_ms, one.order_id))
    return found


@dataclass(frozen=True)
class TradePlan:
    """One bot's recorded trades against its tablet: those before its first candle,
    those in the candle of its first fill there, and those the copy answers."""

    before: tuple[RecordedTrade, ...] = ()
    opening: tuple[RecordedTrade, ...] = ()
    answered: tuple[RecordedTrade, ...] = ()

    @property
    def open_ms(self) -> int:
        """The close of the opening fill's candle, when the copy's bot starts; zero with no opening."""
        return self.opening[0].candle_ms + CANDLE_MS if self.opening else 0

    @property
    def close_ms(self) -> int:
        """The close of the last answered fill's candle; zero with none."""
        return self.answered[-1].candle_ms + CANDLE_MS if self.answered else 0

    @property
    def open_price(self) -> float:
        """The price of the last opening fill, where the copy's holding opens; zero with no opening."""
        return self.opening[-1].price if self.opening else 0.0


def trade_plan(trades: Sequence[RecordedTrade], first_candle_ms: int) -> TradePlan:
    """``trades`` split at the tablet's ``first_candle_ms`` and at the candle of the first fill from it."""
    before = tuple(one for one in trades if one.candle_ms < first_candle_ms)
    inside = [one for one in trades if one.candle_ms >= first_candle_ms]
    if not inside:
        return TradePlan(before=before)
    opening_ms = inside[0].candle_ms
    return TradePlan(
        before=before,
        opening=tuple(one for one in inside if one.candle_ms == opening_ms),
        answered=tuple(one for one in inside if one.candle_ms > opening_ms),
    )


class CopyRows:
    """Each gate row and refusal line the copy's bots emit on the copy's bus, by bot id, stamped with the run's clock."""

    def __init__(self) -> None:
        self.gates: dict[str, list[tuple[int, dict]]] = {}
        self.refusals: dict[str, list[tuple[int, str]]] = {}

    def take(self, event: Any) -> None:
        """Keep ``event``: a ``GATE_TOPIC`` row, or a ``LOG_TOPIC`` line holding a ``REFUSAL_WORDS`` word."""
        data = dict(getattr(event, "data", None) or {})
        bot_id = str(data.get("bot_id") or "")
        at_ms = int(round(float(event.timestamp) * MS_PER_S))
        if event.topic == GATE_TOPIC:
            self.gates.setdefault(bot_id, []).append((at_ms, data))
            return
        message = str(data.get("message") or "")
        if any(word in message for word in REFUSAL_WORDS):
            self.refusals.setdefault(bot_id, []).append((at_ms, message))

    def row_in_force(self, bot_id: str, before_ms: int) -> Optional[dict]:
        """The newest gate row of ``bot_id`` stamped before ``before_ms``, or None."""
        held = [data for at_ms, data in self.gates.get(bot_id, []) if at_ms < before_ms]
        return held[-1] if held else None

    def refusal_in(self, bot_id: str, since_ms: int, until_ms: int) -> str:
        """The newest refusal line of ``bot_id`` stamped from ``since_ms`` to before ``until_ms``, empty with none."""
        held = [
            text
            for at_ms, text in self.refusals.get(bot_id, [])
            if since_ms <= at_ms < until_ms
        ]
        return held[-1] if held else ""


def live_fire_rows(
    trade_dir: Path, bot_ids: set[str]
) -> dict[str, list[tuple[int, dict]]]:
    """Each gate row written at a fill for each of ``bot_ids`` in the History data's gate logs under ``trade_dir``, by bot id, oldest first."""
    marks = [BOT_MARK + bot_id.encode() + b'"' for bot_id in sorted(bot_ids)]
    found: dict[str, list[tuple[int, dict]]] = {}
    for path in gate_log_files(trade_dir):
        try:
            with open(path, "rb") as handle:
                for line in handle:
                    if FIRE_MARK not in line or not any(one in line for one in marks):
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    bot_id = str(row.get("bot_id") or "")
                    data = row.get("data")
                    if bot_id in bot_ids and isinstance(data, dict):
                        found.setdefault(bot_id, []).append(
                            (moment_ms(row.get("timestamp")), data)
                        )
        except OSError as exc:
            logger.warning("History data: %s could not be read (%s)", path.name, exc)
    return {
        bot_id: sorted(rows, key=lambda one: one[0]) for bot_id, rows in found.items()
    }


def live_row_at(rows: Sequence[tuple[int, dict]], ts_ms: int) -> Optional[dict]:
    """The row of ``rows`` nearest ``ts_ms`` within ``GATE_MATCH_WINDOW_MS``, or None."""
    best: Optional[dict] = None
    best_gap = GATE_MATCH_WINDOW_MS + 1
    for at_ms, data in rows:
        gap = abs(at_ms - ts_ms)
        if gap < best_gap:
            best, best_gap = data, gap
    return best


def block_value(row: dict, block: str, name: str) -> Any:
    """The ``name`` of ``block`` in ``row``, None where either is absent."""
    held = row.get(block)
    return held.get(name) if isinstance(held, dict) else None


def setting_difference(config: dict, row: Optional[dict]) -> str:
    """``SETTING_FORMAT`` for the first ``ROW_FLAGS`` or ``ROW_FIGURES`` setting ``row`` and ``config`` hold differently, empty with none."""
    if not row:
        return ""
    for name, block, field_name in ROW_FLAGS:
        recorded = block_value(row, block, field_name)
        seated = config.get(name)
        if type(recorded) is bool and type(seated) is bool and recorded != seated:
            return SETTING_FORMAT.format(name=name, seated=seated, recorded=recorded)
    for name, block, field_name, _zero_refused in ROW_FIGURES:
        recorded = block_value(row, block, field_name)
        seated = config.get(name)
        if type(recorded) not in (int, float) or type(seated) not in (int, float):
            continue
        scale = max(1.0, abs(float(recorded)))
        if abs(float(recorded) - float(seated)) > FIGURE_TOLERANCE * scale:
            return SETTING_FORMAT.format(name=name, seated=seated, recorded=recorded)
    return ""


def side_word(side: str) -> str:
    """``sale`` for ``SELL``, ``buy`` otherwise."""
    return "sale" if side == SELL else "buy"


def vote_of(row: Optional[dict]) -> str:
    """The ``eff_direction`` a gate row's scrum fixture holds, ``NO_LIVE_ROW_TEXT`` with no row."""
    if not row:
        return NO_LIVE_ROW_TEXT
    return str(block_value(row, "scrum_fixture", "eff_direction") or "none recorded")


def first_blocker(row: dict, side: str) -> tuple[str, str]:
    """The gate label and text of the first blocker ``row`` names on ``side``'s bank, in the chain's order; empty with none."""
    bank = SCRUM_BANK if side == SELL else FOLD_BANK
    blockers = [
        str(one)
        for one in row.get("scrum_blockers" if side == SELL else "fold_blockers") or []
    ]
    lights = gate_light_row(
        bool(row.get("scrum_armed")),
        bool(row.get("fold_armed")),
        list(row.get("scrum_blockers") or []),
        list(row.get("fold_blockers") or []),
    )
    for light in lights:
        if light["bank"] != bank or light["state"] != BLOCKED_STATE:
            continue
        for text in blockers:
            if gate_for_blocker(text) == light["label"]:
                return str(light["label"]), text
    if blockers:
        return gate_for_blocker(blockers[0]), blockers[0]
    return "", ""


def missing_order_difference(
    trade: RecordedTrade,
    config: dict,
    live_row: Optional[dict],
    copy_row: Optional[dict],
    refusal: str,
) -> str:
    """Why the copy sent no order in ``trade``'s candle: a setting ``live_row`` holds
    differently, else the copy's first blocker on ``trade``'s side, with its vote where
    that blocker is ``VOTE_LABEL``, else its armed side's ``refusal``."""
    setting = setting_difference(config, live_row)
    if setting:
        return setting
    if copy_row is None:
        return NO_ROW_TEXT
    side = side_word(trade.side)
    gate, blocker = first_blocker(copy_row, trade.side)
    if gate == VOTE_LABEL:
        return VOTE_FORMAT.format(
            gate=gate,
            side=side,
            blocker=blocker,
            copy_vote=vote_of(copy_row),
            live_vote=vote_of(live_row),
        )
    if blocker and gate:
        return GATE_FORMAT.format(gate=gate, side=side, blocker=blocker)
    if blocker:
        return UNLABELLED_FORMAT.format(side=side, blocker=blocker)
    if bool(copy_row.get("scrum_armed" if trade.side == SELL else "fold_armed")):
        return ARMED_FORMAT.format(side=side, refusal=refusal or NO_REFUSAL_TEXT)
    return NOT_ARMED_FORMAT.format(side=side, exit=copy_row.get("tick_exit") or "none")


def held_text(stretch: Any) -> str:
    """What one stretch with no record holds, by ``HELD_BY_SOURCE``, ``HELD_FORMAT``, ``HELD_BY_KIND``, ``COPY_VALUES``, else ``SEATED_HOLDS``."""
    if stretch.held_source in HELD_BY_SOURCE:
        return HELD_BY_SOURCE[stretch.held_source]
    if stretch.held_source:
        return HELD_FORMAT.format(
            source=stretch.held_source, at=iso_stamp(stretch.held_ms)
        )
    if stretch.kind in HELD_BY_KIND:
        return HELD_BY_KIND[stretch.kind]
    return OWN_HOLDS if stretch.kind in COPY_VALUES else SEATED_HOLDS


@dataclass(frozen=True)
class CandleAnswer:
    """One recorded trade of a bot and what the copy answered in its candle."""

    trade: RecordedTrade
    status: str
    copy_side: str = ""
    copy_units: float = 0.0
    copy_price: Optional[float] = None
    venue_answer: str = ""
    difference: str = ""
    #: The ``live_code.CodeMark`` of the build Live ran at a ``DIFFERS`` candle, None before ``marked``.
    live_code: Any = None

    @property
    def code_text(self) -> str:
        """The text of ``live_code``, empty where it is None."""
        return "" if self.live_code is None else str(self.live_code.text)

    def row(self) -> dict:
        """The answer as its ``CANDLE_ROW`` holds it."""
        return {
            "candle_at": iso_stamp(self.trade.candle_ms),
            "trade_at": iso_stamp(self.trade.ts_ms),
            "order_id": self.trade.order_id,
            "side": self.trade.side,
            "units": self.trade.units,
            "price": self.trade.price,
            "fee_usd": self.trade.fee_usd,
            "status": self.status,
            "copy_side": self.copy_side,
            "copy_units": self.copy_units,
            "copy_price": self.copy_price,
            "venue_answer": self.venue_answer,
            "difference": self.difference,
            CODE_FIELD: None if self.live_code is None else self.live_code.row(),
        }


@dataclass(frozen=True)
class BotBaseline:
    """One bot's baseline: each recorded trade's ``CandleAnswer``, the copy's orders no
    recorded fill matched, and why the bot did not run, empty where it ran."""

    bot_id: str
    symbol: str
    candles: tuple[CandleAnswer, ...] = ()
    unmatched: tuple[dict, ...] = ()
    reason: str = ""
    #: Each ``ytd_snapshot.ValueStretch`` of the bot's seat over its span.
    stretches: tuple = ()

    def count(self, status: str) -> int:
        """How many ``candles`` read ``status``."""
        return sum(1 for one in self.candles if one.status == status)

    @property
    def first_difference(self) -> Optional[CandleAnswer]:
        """The earliest ``candles`` entry reading ``DIFFERS``, or None."""
        return next((one for one in self.candles if one.status == DIFFERS), None)

    def code_statuses(self) -> list[str]:
        """The ``CodeMark`` status of each marked ``DIFFERS`` candle and each marked ``unmatched`` candle."""
        found = [
            str(one.live_code.status)
            for one in self.candles
            if one.status == DIFFERS and one.live_code is not None
        ]
        for one in self.unmatched:
            held = one.get(CODE_FIELD)
            if isinstance(held, dict):
                found.append(str(held.get("status") or ""))
        return found

    def code_counts(self) -> dict[str, int]:
        """How many of ``code_statuses`` read each of ``live_code.CODE_STATUSES``."""
        from .live_code import CODE_STATUSES

        held = Counter(self.code_statuses())
        return {status: held[status] for status in CODE_STATUSES}

    def code_line(self, run_id: str) -> list[str]:
        """``CODE_LINE_FORMAT`` over ``code_counts`` where a difference is marked, naming ``run_id``; none otherwise."""
        from .live_code import OTHER_CODE, SAME_CODE, UNKNOWN_CODE

        total = len(self.code_statuses())
        if not total:
            return []
        counts = self.code_counts()
        return [
            CODE_LINE_FORMAT.format(
                run_id=run_id,
                bot_id=self.bot_id,
                total=total,
                other=counts[OTHER_CODE],
                same=counts[SAME_CODE],
                unknown=counts[UNKNOWN_CODE],
            )
        ]

    def lines(self, run_id: str) -> list[str]:
        """``NOT_RUN_LINE_FORMAT``, or ``BOT_LINE_FORMAT``, ``FIRST_LINE_FORMAT`` with its ``code_text``, ``code_line`` and ``seat_lines``, each naming ``run_id``."""
        named = {
            "run_id": run_id,
            "bot_id": self.bot_id,
            "symbol": self.symbol,
            "total": len(self.candles),
        }
        if self.reason:
            return [NOT_RUN_LINE_FORMAT.format(**named, reason=self.reason)]
        read = [
            BOT_LINE_FORMAT.format(
                **named,
                agrees=self.count(AGREES),
                differs=self.count(DIFFERS),
                opening=self.count(OPENING),
                unreached=self.count(NOT_REACHED),
                unmatched=len(self.unmatched),
            )
        ]
        first = self.first_difference
        if first is not None:
            read.append(
                FIRST_LINE_FORMAT.format(
                    run_id=run_id,
                    bot_id=self.bot_id,
                    at=iso_stamp(first.trade.candle_ms),
                    verb="sold" if first.trade.side == SELL else "bought",
                    units=first.trade.units,
                    price=first.trade.price,
                    difference="; ".join(
                        text for text in (first.difference, first.code_text) if text
                    ),
                )
            )
        return read + self.code_line(run_id) + self.seat_lines(run_id)

    def seat_lines(self, run_id: str) -> list[str]:
        """``SEAT_LINE_FORMAT`` over ``stretches``, and ``SEAT_GAP_FORMAT`` for the first not recorded, each naming ``run_id``."""
        if not self.stretches:
            return []
        values = []
        for kind in dict.fromkeys(one.kind for one in self.stretches):
            held = [one for one in self.stretches if one.kind == kind]
            values.append(
                SEAT_VALUE_FORMAT.format(
                    label=LABELS[kind],
                    recorded=sum(1 for one in held if one.recorded),
                    missing=sum(1 for one in held if not one.recorded),
                )
            )
        read = [
            SEAT_LINE_FORMAT.format(
                run_id=run_id,
                bot_id=self.bot_id,
                symbol=self.symbol,
                values="; ".join(values),
            )
        ]
        gaps = [one for one in self.stretches if not one.recorded]
        if gaps:
            first = min(gaps, key=lambda one: one.from_ms)
            read.append(
                SEAT_GAP_FORMAT.format(
                    run_id=run_id,
                    bot_id=self.bot_id,
                    label=LABELS[first.kind],
                    start=iso_stamp(first.from_ms),
                    end=iso_stamp(first.to_ms),
                    holds=held_text(first),
                )
            )
        return read

    def row(self) -> dict:
        """The bot's ``BOT_ROW``: its symbol, why it did not run, the count of each of ``STATUSES``, its ``unmatched`` candles and its first difference."""
        first = self.first_difference
        return {
            "symbol": self.symbol,
            "reason": self.reason,
            "counts": {status: self.count(status) for status in STATUSES},
            "unmatched_candles": len(self.unmatched),
            "first_difference": None if first is None else first.row(),
            "live_code_counts": self.code_counts(),
        }

    def seat_row(self) -> dict:
        """The bot's ``SEAT_ROW``: each value's ``stretches``, recorded with their sources, or with what holds."""
        return {
            kind: [
                {
                    "from": iso_stamp(one.from_ms),
                    "to": iso_stamp(one.to_ms),
                    "recorded": one.recorded,
                    "sources": list(one.sources),
                    "holds": "" if one.recorded else held_text(one),
                }
                for one in self.stretches
                if one.kind == kind
            ]
            for kind in dict.fromkeys(one.kind for one in self.stretches)
        }


@dataclass(frozen=True)
class ValidationRun:
    """One Validation run: its ``run_id``, each bot's ``BotBaseline``, and whether Stop
    ended the copy's run; ``report`` stays None, as ``log_list`` writes the run's rows.
    """

    bots: tuple[BotBaseline, ...] = ()
    run_id: str = ""
    stopped: bool = False
    report: Any = None
    #: The lines ``rezero_misses.run_lines`` gives for the run's bots.
    miss_lines: tuple[str, ...] = ()
    #: Each ``directed_back_test.Proposal`` that ``rezero_misses.run_proposals`` gives for the run's bots.
    proposals: tuple = ()
    #: The ``directed_back_test.RunTapes`` of ``proposals``, None where the run holds none.
    tapes: Any = None

    @property
    def lines(self) -> list[str]:
        """``STOPPED_FORMAT`` when ``stopped``, each bot's ``BotBaseline.lines``, then ``LIST_LINE_FORMAT`` where ``bots`` holds one, each naming ``run_id``, then ``miss_lines``."""
        read = [STOPPED_FORMAT.format(run_id=self.run_id)] if self.stopped else []
        for bot in self.bots:
            read.extend(bot.lines(self.run_id))
        if self.bots:
            read.append(LIST_LINE_FORMAT.format(run_id=self.run_id))
        read.extend(self.miss_lines)
        return read


@dataclass
class Seated:
    """What ``bot_baseline`` reads of one seated bot: its plan, its config, its venue's asks, and why it did not run."""

    bot_id: str
    symbol: str
    plan: TradePlan
    config: dict = field(default_factory=dict)
    asks: Sequence[Any] = ()
    reason: str = ""
    #: Each ``ytd_snapshot.RecordedValue`` seated on the copy's bot, by moment.
    points: tuple = ()
    #: Each ``ytd_snapshot.ValueStretch`` of the seat's span.
    stretches: tuple = ()

    def config_at(self, before_ms: int) -> dict:
        """``config`` with each settings and anchor of ``points`` seated before ``before_ms`` written over it."""
        held = dict(self.config)
        for point in self.points:
            if point.at_ms >= before_ms:
                break
            if point.kind == SETTINGS_VALUE:
                held.update(point.value)
            elif point.kind == TARGET_VALUE:
                held[ANCHOR_SETTING] = point.value[1]
        return held


def answer_candles(
    seated: Seated,
    rows: CopyRows,
    live: Sequence[tuple[int, dict]],
    end_ms: int,
) -> tuple[tuple[CandleAnswer, ...], tuple[dict, ...]]:
    """Each recorded trade of ``seated`` as a ``CandleAnswer``, and each ask no trade of its candle took."""
    plan = seated.plan
    answers = [
        CandleAnswer(one, NOT_RUN, venue_answer=seated.reason or BEFORE_FIRST_CANDLE)
        for one in plan.before
    ]
    if seated.reason:
        answers.extend(
            CandleAnswer(one, NOT_RUN, venue_answer=seated.reason)
            for one in (*plan.opening, *plan.answered)
        )
        return tuple(answers), ()
    answers.extend(CandleAnswer(one, OPENING) for one in plan.opening)
    asks = list(seated.asks)
    taken: set[int] = set()
    for trade in plan.answered:
        candle_end = trade.candle_ms + CANDLE_MS
        if candle_end > end_ms:
            answers.append(CandleAnswer(trade, NOT_REACHED))
            continue
        index = next(
            (
                at
                for at, ask in enumerate(asks)
                if at not in taken and trade.candle_ms <= ask.at_ms < candle_end
            ),
            None,
        )
        if index is None:
            answers.append(
                CandleAnswer(
                    trade,
                    DIFFERS,
                    difference=missing_order_difference(
                        trade,
                        seated.config_at(candle_end),
                        live_row_at(live, trade.ts_ms),
                        rows.row_in_force(seated.bot_id, candle_end),
                        rows.refusal_in(seated.bot_id, trade.candle_ms, candle_end),
                    ),
                )
            )
            continue
        taken.add(index)
        ask = asks[index]
        agrees = ask.side == trade.side
        answers.append(
            CandleAnswer(
                trade,
                AGREES if agrees else DIFFERS,
                copy_side=ask.side,
                copy_units=ask.units,
                copy_price=ask.price,
                venue_answer=ask.answer,
                difference=(
                    ""
                    if agrees
                    else ORDER_FORMAT.format(side=side_word(ask.side), units=ask.units)
                ),
            )
        )
    return tuple(answers), unmatched_candles(
        [ask for at, ask in enumerate(asks) if at not in taken]
    )


def unmatched_candles(asks: Sequence[Any]) -> tuple[dict, ...]:
    """One entry for each candle holding ``asks``: its first ask's time, side, units, price and the venue's answer, and how many asks the candle holds."""
    found: dict[int, dict] = {}
    for ask in asks:
        candle_ms = ask.at_ms - ask.at_ms % CANDLE_MS
        held = found.get(candle_ms)
        if held is not None:
            held["orders"] += 1
            continue
        found[candle_ms] = {
            "candle_at": iso_stamp(candle_ms),
            "at": iso_stamp(ask.at_ms),
            "side": ask.side,
            "units": ask.units,
            "price": ask.price,
            "venue_answer": ask.answer,
            "orders": 1,
        }
    return tuple(found[key] for key in sorted(found))


def bot_baseline(
    seated: Seated,
    rows: CopyRows,
    live: Sequence[tuple[int, dict]],
    end_ms: int,
) -> BotBaseline:
    """The ``BotBaseline`` of ``seated``: its candles to ``end_ms`` answered from its
    asks and ``rows``, beside Live's gate rows ``live`` at its fills."""
    candles, unmatched = answer_candles(seated, rows, live, end_ms)
    return BotBaseline(
        seated.bot_id,
        seated.symbol,
        candles,
        unmatched,
        seated.reason,
        seated.stretches,
    )


def marked(baseline: BotBaseline, mark: CodeMarker) -> BotBaseline:
    """``baseline`` with ``mark`` of its bot at each ``DIFFERS`` candle's fill and at each unmatched candle's order."""
    from dataclasses import replace

    candles = tuple(
        (
            replace(one, live_code=mark(baseline.bot_id, one.trade.ts_ms))
            if one.status == DIFFERS
            else one
        )
        for one in baseline.candles
    )
    unmatched = tuple(
        {**one, CODE_FIELD: mark(baseline.bot_id, moment_ms(one.get("at"))).row()}
        for one in baseline.unmatched
    )
    return replace(baseline, candles=candles, unmatched=unmatched)


def log_list(run: ValidationRun) -> None:
    """Write ``run.lines``, then each bot's ``BOT_ROW``, ``SEAT_ROW``, ``CANDLE_ROW`` and ``UNMATCHED_ROW`` rows through ``logger``."""
    for text in run.lines:
        logger.info("%s", text)
    for bot in run.bots:
        rows = [(BOT_ROW, bot.row())]
        if bot.stretches:
            rows.append((SEAT_ROW, bot.seat_row()))
        rows.extend((CANDLE_ROW, one.row()) for one in bot.candles)
        rows.extend((UNMATCHED_ROW, one) for one in bot.unmatched)
        for kind, row in rows:
            logger.info(
                ROW_LOG_FORMAT,
                run.run_id,
                bot.bot_id,
                kind,
                json.dumps(row, default=str),
            )
