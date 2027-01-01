"""``bot_misses`` names each re-zero miss of one Validation bot by candle and ``Cycle``, with its ``Change`` proposals."""

from __future__ import annotations

import bisect
import json
import logging
import math
from dataclasses import dataclass, replace
from typing import Any, Optional, Sequence

from .clone.trading.gate_vocabulary import gate_for_blocker
from .clone.trading.indicators.bb_proximity import BAND_LOWER, BAND_UPPER
from .clone.trading.indicators.types import Candle, Signal, SignalDirection
from .clone.trading.market_cycles import (
    BAND,
    cycle_ends,
    cycle_spans,
    cycle_timeframe,
    missed_spans,
    timeframe_rows,
    window_points,
)
from .clone.trading.otd_math import (
    DistanceSettings,
    distance_settings,
    fold_rebuy_price,
    opposing_sale_price,
)
from .clone.trading.scrumming.sizing import target_delta_pct
from .clone.trading.stone_tablets.registry import (
    NATIVE_TIMEFRAME,
    step_ms,
    stored_timeframe,
)
from .clone.trading.ta_engine import collate, three_agree
from .clone.venue import side_name
from .directed_back_test import SETTING_CHANGE, WEIGHT_CHANGE
from .validation import (
    BUY,
    DIFFERS,
    MS_PER_S,
    NOT_REACHED,
    SELL,
    VOTE_LABEL,
    CodeMarker,
    block_value,
    iso_stamp,
)
from .ytd_trade_source import ROW_FLAGS

logger = logging.getLogger("acervator.simulator.rezero_misses")


def code_row(mark: Optional[CodeMarker], bot_id: str, at_ms: int) -> Optional[dict]:
    """``mark`` of ``bot_id`` at ``at_ms`` as its row, None where ``mark`` is None."""
    return None if mark is None else mark(bot_id, at_ms).row()


#: The fewest weighted indicators that vote a trade's direction under any proposal.
CARRIERS_FOR_A_TRADE = 3
#: The decimals a gate row holds each indicator weight at.
WEIGHT_DECIMALS = 3
#: The steps from 0 to 1 that ``opposing_scale`` searches.
SCALE_STEPS = 10**WEIGHT_DECIMALS

#: The place of a joined row's open and its count of OHLCV fields, which ``cycle_candles`` reads.
ROW_OPENED = 0
ROW_FIELDS = 6

SCRUM = "Scrum"
FOLD = "Fold"
#: The History side, the trade and the carrying vote of a cycle point at each band.
TRADE_AT_BAND = {
    BAND_UPPER: (SELL, SCRUM, SignalDirection.BULLISH),
    BAND_LOWER: (BUY, FOLD, SignalDirection.BEARISH),
}
OPPOSITE_SIDE = {SELL: BUY, BUY: SELL}

SCRUM_FIXTURE = "scrum_fixture"
FOLD_FIXTURE = "fold_fixture"
DELTA_FIELD = "delta"
COMPOUNDING = "compounding_snapshot"
TARGET_FIELD = "target_balance"
INDICATORS = "indicators"
BLOCKERS_FIELD = {SELL: "scrum_blockers", BUY: "fold_blockers"}
#: The gate row field that reads True where the vote carried each side.
VOTE_CARRIED_FIELD = {
    SELL: (SCRUM_FIXTURE, "eff_is_bullish"),
    BUY: (FOLD_FIXTURE, "eff_is_bearish"),
}

INTERVAL_GATE = "INT"
DISTANCE_GATE = "OTD"
INTERVAL_SETTING = "scrumming_interval_pct"
#: The flag setting whose gate label holds each side.
FLAG_OF_GATE = {
    ("TRND", SELL): "scrum_hold_in_uptrend",
    ("HTF", SELL): "scrum_defer_to_htf",
    ("HTF", BUY): "fold_defer_to_htf",
}
#: Each ``ROW_FLAGS`` setting's block and field in a gate row.
FLAG_FIELDS = {name: (block, field) for name, block, field in ROW_FLAGS}

HELD_BY_DISTANCE = (
    "the Minimum Opposing Trade Distance held this trade, and no change moves a "
    "trade past it"
)
NO_VOTES = "the gate row holds no indicator vote"
VOTES_CARRY = (
    "the recorded votes carry the trade at their weights, so no weight change "
    "frees it"
)
NO_WEIGHT_CARRIES = (
    "no weight of the opposing indicators lets three indicators carry the trade"
)
UNDER_ONE_FEE = (
    "the Target Delta of {delta_pct:.4g}% is under one trading fee of {fee_pct:.4g}%"
)
NO_TARGET = "the gate row holds no Target Balance"
NO_CHANGE_FOR_GATE = "no weight or setting moves the gate(s) that held it: {gates}"
ARMED_NO_ORDER = "its side was armed and it sent no order"
FEWER_THAN_THREE = (
    "{count} weighted indicator(s) vote {direction}, and a trade needs "
    f"{CARRIERS_FOR_A_TRADE} that clear the two-indicator line"
)
NOT_HELD_FORMAT = (
    "its baseline does not hold: {differs} recorded trade candle(s) differ and "
    "{unreached} were not reached"
)
NOT_READ_TEXT = "its worker sent no reading"
NO_BAND_TEXT = "its seat holds no BB Tolerance"
UNJOINED_FORMAT = (
    "its TA Timeframe, {timeframe}, is not joined from the 5-minute tablet rows "
    "its seat holds"
)
NO_TIMEFRAME_TEXT = "none"

GATE_HELD_FORMAT = "the {gate} gate held it ({blocker})"
UNLABELLED_HELD_FORMAT = "a hold with no gate label held it ({blocker})"
CHANGE_FORMAT = "{name} from {held} to {proposed} ({record})"
PROPOSES_FORMAT = "proposes {changes}"
NO_PROPOSAL_FORMAT = "no proposal: {withheld}"
RECORD_FORMAT = "the copy's gate row of {at} UTC, {field}"

#: How each line and the report name a bot's market with its TA Timeframe.
MARKET_FORMAT = "{symbol}, {timeframe}"
BOT_LINE_FORMAT = (
    "Re-zero misses (run {run_id}): {bot_id} ({market}): {cycles} market "
    "cycle(s), {missed} with no fill; {misses} potential re-zero miss(es) at "
    "their {points} band point(s), {proposed} with a proposal."
)
UNREAD_LINE_FORMAT = (
    "Re-zero misses (run {run_id}): {bot_id} ({market}): not read: {reason}."
)
FIRST_LINE_FORMAT = (
    "Re-zero misses (run {run_id}): {bot_id} first missed a {trade} at the "
    "{timeframe} candle of {at} UTC, in the cycle from {start} to {end} UTC "
    "(Lower Extent {lower:.8g} at {lower_at} UTC, Upper Extent {upper:.8g} at "
    "{upper_at} UTC); {held}; {proposal}."
)
LIST_LINE_FORMAT = (
    "Re-zero misses (run {run_id}): each miss's row is in the Simulator's own log."
)
#: One row ``log_rows`` writes: the run's id, the bot, the row's kind and its JSON.
ROW_LOG_FORMAT = "Re-zero misses (run %s): %s %s %s"
BOT_ROW = "bot"
MISS_ROW = "miss"
#: The key of a ``MISS_ROW`` that holds the ``live_code.CodeMark`` row of its candle.
CODE_FIELD = "live_code"
#: The key of each row that holds the bot's TA Timeframe.
TIMEFRAME_FIELD = "timeframe"

#: The run's report file in the ``simulator`` folder of the Simulator's logs.
REPORT_NAME_FORMAT = "rezero_misses-{run_id}.md"
REPORT_LINE_FORMAT = "Re-zero misses (run {run_id}): the report is {path}."
UNWRITTEN_FORMAT = (
    "Re-zero misses (run {run_id}): the report was not written to {path}."
)
REPORT_TITLE_FORMAT = "# Re-zero misses of run {run_id}"
REPORT_WRITTEN_FORMAT = "Written at {at} UTC by the run's process."
REPORT_STOPPED_TEXT = (
    "Stop ended the copy's run, so each bot's misses end where its run ended."
)
REPORT_RULE_TEXT = (
    "A market cycle is three band points in a row at the bot's TA Timeframe, "
    "and its third point begins the next cycle. Its Lower Extent is the low of "
    "the candle at its lowest lower point, and its Upper Extent is the high of "
    "the candle at its highest upper point. A miss is a band point of a market "
    "cycle that holds no fill of the copy's bot. At that point the copy's gate "
    "row holds a Target Delta on the point's side, and the candle is at least "
    "the Minimum Opposing Trade Distance from the copy's last fill on the other "
    "side."
)
REPORT_BOT_HEADER = (
    "| Bot | Market | Timeframe | Cycles | With no fill | Band points | Misses | "
    "With a proposal | Not read because |"
)
REPORT_BOT_RULE = "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"
REPORT_BOT_FORMAT = (
    "| {bot_id} | {symbol} | {timeframe} | {cycles} | {missed} | {points} | "
    "{misses} | {proposed} | {reason} |"
)
REPORT_MISS_TITLE = (
    "### {bot_id} ({market}): a {trade} at the {timeframe} candle of {at} UTC"
)
REPORT_POINT_FORMAT = "{band} at {at} UTC"
NO_MISSES_TEXT = "No bot of this run has a potential re-zero miss."
NO_OPPOSING_TEXT = "none"
NO_CODE_TEXT = "not read"


@dataclass(frozen=True)
class Extent:
    """One end of a ``Cycle``: its ``price`` and the open of the candle that set it."""

    price: float
    candle_ms: int

    def row(self) -> dict:
        """The ``Extent`` as a ``MISS_ROW`` holds it."""
        return {"price": self.price, "candle_at": iso_stamp(self.candle_ms)}


@dataclass(frozen=True)
class Cycle:
    """One ``cycle_spans`` span with its ``lower`` and ``upper`` ``Extent`` and its ``points``."""

    start_ms: int
    end_ms: int
    lower: Extent
    upper: Extent
    points: tuple[tuple[int, str], ...] = ()

    def row(self) -> dict:
        """The ``Cycle`` as a ``MISS_ROW`` holds it."""
        return {
            "start": iso_stamp(self.start_ms),
            "end": iso_stamp(self.end_ms),
            "lower_extent": self.lower.row(),
            "upper_extent": self.upper.row(),
            "points": [
                {"candle_at": iso_stamp(at_ms), "band": band}
                for at_ms, band in self.points
            ],
        }


@dataclass(frozen=True)
class Change:
    """One proposed ``WEIGHT_CHANGE`` or ``SETTING_CHANGE``: its ``held`` and ``proposed`` values and the ``record`` behind them."""

    kind: str
    name: str
    held: Any
    proposed: Any
    record: str

    def row(self) -> dict:
        """The ``Change`` as a ``MISS_ROW`` holds it."""
        return {
            "kind": self.kind,
            "name": self.name,
            "held": self.held,
            "proposed": self.proposed,
            "record": self.record,
        }

    def text(self) -> str:
        """``CHANGE_FORMAT`` of this ``Change``."""
        return CHANGE_FORMAT.format(
            name=self.name, held=self.held, proposed=self.proposed, record=self.record
        )


@dataclass(frozen=True)
class Fill:
    """One fill of the copy's bot: its time, its History side, its price and its units."""

    at_ms: int
    side: str
    price: float
    units: float = 0.0


@dataclass(frozen=True)
class Miss:
    """One missed ``trade`` at candle ``candle_ms`` of ``cycle``, its ``blockers``, and its ``changes`` or why they are ``withheld``."""

    candle_ms: int
    band: str
    side: str
    trade: str
    cycle: Cycle
    price: float
    delta_usd: float
    opposing: Optional[Fill]
    distance_pct: float
    gate_row_ms: int
    blockers: tuple[str, ...]
    changes: tuple[Change, ...] = ()
    withheld: str = ""

    def held_text(self) -> str:
        """The first of ``blockers`` under its ``gate_for_blocker`` label, else ``ARMED_NO_ORDER``."""
        if not self.blockers:
            return ARMED_NO_ORDER
        gate = gate_for_blocker(self.blockers[0])
        if not gate:
            return UNLABELLED_HELD_FORMAT.format(blocker=self.blockers[0])
        return GATE_HELD_FORMAT.format(gate=gate, blocker=self.blockers[0])

    def proposal_text(self) -> str:
        """``PROPOSES_FORMAT`` of ``changes``, else ``NO_PROPOSAL_FORMAT`` of ``withheld``."""
        if not self.changes:
            return NO_PROPOSAL_FORMAT.format(withheld=self.withheld)
        return PROPOSES_FORMAT.format(
            changes="; ".join(one.text() for one in self.changes)
        )

    def row(self) -> dict:
        """The ``Miss`` as its ``MISS_ROW`` holds it."""
        opposing = self.opposing
        return {
            "candle_at": iso_stamp(self.candle_ms),
            "band": self.band,
            "side": self.side,
            "trade": self.trade,
            "cycle": self.cycle.row(),
            "price": self.price,
            "target_delta_usd": self.delta_usd,
            "last_opposing_fill": (
                None
                if opposing is None
                else {"at": iso_stamp(opposing.at_ms), "price": opposing.price}
            ),
            "minimum_opposing_trade_distance_pct": self.distance_pct,
            "gate_row_at": iso_stamp(self.gate_row_ms),
            "blockers": list(self.blockers),
            "gates": [gate_for_blocker(one) for one in self.blockers],
            "changes": [one.row() for one in self.changes],
            "withheld": self.withheld,
        }


@dataclass(frozen=True)
class BotMisses:
    """One bot's ``misses`` among its ``cycles`` at its ``timeframe``, or the ``reason`` they are not read."""

    bot_id: str
    symbol: str
    timeframe: str = ""
    cycles: int = 0
    missed: int = 0
    points: int = 0
    misses: tuple[Miss, ...] = ()
    reason: str = ""

    @property
    def proposed(self) -> int:
        """How many of ``misses`` hold a ``Change``."""
        return sum(1 for one in self.misses if one.changes)

    def market(self) -> str:
        """``MARKET_FORMAT`` of ``symbol`` and ``timeframe``, else ``symbol`` alone with no ``timeframe``."""
        if not self.timeframe:
            return self.symbol
        return MARKET_FORMAT.format(symbol=self.symbol, timeframe=self.timeframe)

    def lines(self, run_id: str) -> list[str]:
        """``UNREAD_LINE_FORMAT``, or ``BOT_LINE_FORMAT`` and ``FIRST_LINE_FORMAT`` of the first of ``misses``, each naming ``run_id``."""
        named = {"run_id": run_id, "bot_id": self.bot_id, "market": self.market()}
        if self.reason:
            return [UNREAD_LINE_FORMAT.format(**named, reason=self.reason)]
        read = [
            BOT_LINE_FORMAT.format(
                **named,
                cycles=self.cycles,
                missed=self.missed,
                misses=len(self.misses),
                points=self.points,
                proposed=self.proposed,
            )
        ]
        if self.misses:
            first = self.misses[0]
            read.append(
                FIRST_LINE_FORMAT.format(
                    run_id=run_id,
                    bot_id=self.bot_id,
                    trade=first.trade,
                    timeframe=self.timeframe,
                    at=iso_stamp(first.candle_ms),
                    start=iso_stamp(first.cycle.start_ms),
                    end=iso_stamp(first.cycle.end_ms),
                    lower=first.cycle.lower.price,
                    lower_at=iso_stamp(first.cycle.lower.candle_ms),
                    upper=first.cycle.upper.price,
                    upper_at=iso_stamp(first.cycle.upper.candle_ms),
                    held=first.held_text(),
                    proposal=first.proposal_text(),
                )
            )
        return read

    def row(self) -> dict:
        """The bot's ``BOT_ROW``: its counts, its ``timeframe`` and its ``reason``."""
        return {
            "symbol": self.symbol,
            TIMEFRAME_FIELD: self.timeframe,
            "reason": self.reason,
            "cycles": self.cycles,
            "missed_cycles": self.missed,
            "band_points": self.points,
            "misses": len(self.misses),
            "with_a_proposal": self.proposed,
        }


class GateRows:
    """One bot's gate rows of ``CopyRows.gates``, oldest first, read through ``in_force``."""

    def __init__(self, held: Sequence[tuple[int, dict]]) -> None:
        ordered = sorted(held, key=lambda one: one[0])
        self._stamps = [int(at_ms) for at_ms, _data in ordered]
        self._rows = [data for _at_ms, data in ordered]

    def in_force(self, before_ms: int) -> Optional[tuple[int, dict]]:
        """The newest row stamped before ``before_ms`` with its stamp, or None."""
        at = bisect.bisect_left(self._stamps, before_ms) - 1
        if at < 0:
            return None
        return self._stamps[at], self._rows[at]


class FillBook:
    """The copy's fills of one bot by side, oldest first, read through ``last_before``."""

    def __init__(self, fills: Sequence[Fill]) -> None:
        ordered = sorted(fills, key=lambda one: one.at_ms)
        self._held = {
            side: [one for one in ordered if one.side == side] for side in (BUY, SELL)
        }
        self._stamps = {
            side: [one.at_ms for one in held] for side, held in self._held.items()
        }

    def last_before(self, side: str, before_ms: int) -> Optional[Fill]:
        """The newest ``Fill`` on ``side`` before ``before_ms``, or None."""
        at = bisect.bisect_left(self._stamps[side], before_ms) - 1
        return self._held[side][at] if at >= 0 else None


def venue_fills(trades: Sequence[Any]) -> list[Fill]:
    """Each ``Trade`` of ``trades`` as a ``Fill``, its side through ``side_name``."""
    return [
        Fill(
            int(round(float(one.timestamp) * MS_PER_S)),
            side_name(one.side),
            float(one.price),
            float(one.amount),
        )
        for one in trades
    ]


def seat_timeframe(seat: Any) -> str:
    """The TA Timeframe ``seat.config`` holds, empty where it holds none."""
    return str(getattr(getattr(seat, "config", None), "ta_timeframe", "") or "")


def cycle_candles(
    rows: Sequence[Sequence[float]], timeframe: str, start_ms: int, end_ms: int
) -> tuple[list[Candle], int]:
    """Each ``timeframe_rows`` candle of ``rows`` from ``BAND``'s warm-up closed by ``end_ms``, and the first at ``start_ms``."""
    step = step_ms(timeframe)
    warm_ms = start_ms - (BAND.period - 1) * step
    candles = [
        Candle(*(float(one) for one in row[:ROW_FIELDS]))
        for row in timeframe_rows(list(rows), timeframe)
        if warm_ms <= int(row[ROW_OPENED]) <= end_ms - step
    ]
    first = bisect.bisect_left([one.timestamp for one in candles], start_ms)
    return candles, first


def read_cycles(
    candles: Sequence[Candle], first: int, tolerance_pct: float, timeframe: str
) -> tuple[tuple[tuple[int, str], ...], tuple[tuple[int, int], ...]]:
    """The copy's ``window_points`` of ``candles`` from ``first``, each at its candle's open, and their ``cycle_spans``."""
    points = tuple(
        (int(candles[first + index].timestamp), band)
        for index, band in window_points(candles, tolerance_pct, first)
    )
    return points, cycle_spans(points, step_ms(timeframe))


def cycle_of(
    held: Sequence[tuple[int, str]], span: Sequence[int], candle_at: dict
) -> Optional[Cycle]:
    """The ``Cycle`` of ``span`` from its points ``held``, None where ``held`` lacks a band."""
    lows = [candle_at[at_ms] for at_ms, band in held if band == BAND_LOWER]
    highs = [candle_at[at_ms] for at_ms, band in held if band == BAND_UPPER]
    if not lows or not highs:
        return None
    low = min(lows, key=lambda one: one.low)
    high = max(highs, key=lambda one: one.high)
    return Cycle(
        int(span[0]),
        int(span[1]),
        Extent(float(low.low), int(low.timestamp)),
        Extent(float(high.high), int(high.timestamp)),
        tuple(held),
    )


def figure(row: dict, block: str, name: str) -> Optional[float]:
    """The finite number ``block_value`` reads at ``name`` of ``block``, else None."""
    held = block_value(row, block, name)
    if type(held) not in (int, float) or not math.isfinite(held):
        return None
    return float(held)


def panel_signals(panel: Any) -> list[Signal]:
    """One ``Signal`` for each indicator of a gate row's ``panel`` that holds a direction, a confidence and a weight, ``abstained`` where its cell holds ``ABSTAINED_KEY``."""
    from .clone.trading.scrumming.snapshots import ABSTAINED_KEY

    signals: list[Signal] = []
    if not isinstance(panel, dict):
        return signals
    for name, held in panel.items():
        if not isinstance(held, dict):
            continue
        direction = SignalDirection.__members__.get(str(held.get("dir")))
        confidence = held.get("conf")
        weight = held.get("weight")
        if direction is None:
            continue
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            continue
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            continue
        if not (math.isfinite(confidence) and math.isfinite(weight)):
            continue
        signals.append(
            Signal(
                indicator=str(name),
                timeframe="",
                direction=direction,
                confidence=float(confidence),
                weight=float(weight),
                timestamp=0.0,
                abstained=held.get(ABSTAINED_KEY) is True,
            )
        )
    return signals


def carriers(signals: Sequence[Signal], direction: SignalDirection) -> int:
    """How many of ``signals`` vote ``direction`` at a weight above zero, an ``abstained`` one never counted."""
    return sum(
        1
        for one in signals
        if one.weight > 0.0 and not one.abstained and one.direction == direction
    )


def vote_carries(signals: Sequence[Signal], direction: SignalDirection) -> bool:
    """True where ``CARRIERS_FOR_A_TRADE`` of ``signals`` vote ``direction``, ``collate`` reads it, and ``three_agree`` holds."""
    if carriers(signals, direction) < CARRIERS_FOR_A_TRADE:
        return False
    tally = collate(signals)
    if tally.consensus_direction != direction:
        return False
    return three_agree(tally.consensus_confidence, signals)


def scaled(
    signals: Sequence[Signal], against: SignalDirection, steps: int
) -> list[Signal]:
    """``signals`` with each weight that votes ``against`` cut to ``steps`` of ``SCALE_STEPS``, floored at ``WEIGHT_DECIMALS``."""
    return [
        (
            replace(one, weight=math.floor(one.weight * steps) / SCALE_STEPS)
            if one.direction == against and one.weight > 0.0 and not one.abstained
            else one
        )
        for one in signals
    ]


def opposing_scale(
    signals: Sequence[Signal], direction: SignalDirection
) -> Optional[int]:
    """The most steps of ``SCALE_STEPS`` at which ``scaled`` opposing weights let ``vote_carries`` hold, None at none."""
    against = SignalDirection(-direction.value)
    if not vote_carries(scaled(signals, against, 0), direction):
        return None
    low, high = 0, SCALE_STEPS - 1
    while low < high:
        middle = (low + high + 1) // 2
        if vote_carries(scaled(signals, against, middle), direction):
            low = middle
        else:
            high = middle - 1
    return low


def weight_changes(
    signals: Sequence[Signal], voted: Sequence[Signal], record: str
) -> list[Change]:
    """One ``WEIGHT_CHANGE`` for each of ``signals`` whose weight ``voted`` holds differently, naming ``record``."""
    return [
        Change(
            WEIGHT_CHANGE,
            before.indicator,
            before.weight,
            after.weight,
            f"{record}.{before.indicator}.weight",
        )
        for before, after in zip(signals, voted, strict=True)
        if after.weight != before.weight
    ]


def outside_distance(
    side: str, price: float, opposing_price: float, distance_pct: float
) -> bool:
    """True where ``price`` is ``distance_pct`` past ``opposing_price``: above it for ``SELL``, below it for ``BUY``."""
    if side == SELL:
        return price >= opposing_sale_price(opposing_price, distance_pct)
    return price <= fold_rebuy_price(opposing_price, distance_pct)


def vote_changes(
    signals: Sequence[Signal], direction: SignalDirection, row_at: str
) -> tuple[list[Signal], list[Change], str]:
    """The ``scaled`` signals and ``weight_changes`` at ``opposing_scale`` for ``direction``, or why no weight is proposed."""
    if not signals:
        return [], [], NO_VOTES
    if vote_carries(signals, direction):
        return [], [], VOTES_CARRY
    steps = opposing_scale(signals, direction)
    if steps is None:
        return [], [], NO_WEIGHT_CARRIES
    voted = scaled(signals, SignalDirection(-direction.value), steps)
    record = RECORD_FORMAT.format(at=row_at, field=INDICATORS)
    return voted, weight_changes(signals, voted, record), ""


def interval_change(
    row: dict, distance: DistanceSettings, row_at: str
) -> tuple[list[Change], str]:
    """``INTERVAL_SETTING`` moved to ``target_delta_pct`` of ``row``'s Target Delta, or why it is not proposed."""
    delta_usd = figure(row, SCRUM_FIXTURE, DELTA_FIELD)
    target_usd = figure(row, COMPOUNDING, TARGET_FIELD)
    if delta_usd is None or target_usd is None or target_usd <= 0.0:
        return [], NO_TARGET
    delta_pct = target_delta_pct(delta_usd, target_usd)
    if delta_pct < distance.fee_pct:
        return [], UNDER_ONE_FEE.format(delta_pct=delta_pct, fee_pct=distance.fee_pct)
    field = f"{SCRUM_FIXTURE}.{DELTA_FIELD} over {COMPOUNDING}.{TARGET_FIELD}"
    record = RECORD_FORMAT.format(at=row_at, field=field)
    return [
        Change(
            SETTING_CHANGE, INTERVAL_SETTING, distance.interval_pct, delta_pct, record
        )
    ], ""


def flag_change(flag: str, row_at: str) -> Change:
    """``flag`` turned off, naming its ``FLAG_FIELDS`` field in the gate row of ``row_at``."""
    block, field = FLAG_FIELDS[flag]
    record = RECORD_FORMAT.format(at=row_at, field=f"{block}.{field}")
    return Change(SETTING_CHANGE, flag, True, False, record)


def propose(
    side: str,
    direction: SignalDirection,
    row: dict,
    row_ms: int,
    blockers: Sequence[str],
    distance: DistanceSettings,
) -> tuple[tuple[Change, ...], str]:
    """The ``Change`` set that moves every gate of ``blockers`` in ``row``, or why none is proposed."""
    gates = [gate_for_blocker(one) for one in blockers]
    if DISTANCE_GATE in gates:
        return (), HELD_BY_DISTANCE
    row_at = iso_stamp(row_ms)
    signals = panel_signals(row.get(INDICATORS))
    voted = list(signals)
    changes: list[Change] = []
    unmoved: list[str] = []
    for gate in dict.fromkeys(gates):
        flag = FLAG_OF_GATE.get((gate, side))
        withheld = ""
        if gate == VOTE_LABEL and block_value(row, *VOTE_CARRIED_FIELD[side]) is False:
            voted, found, withheld = vote_changes(signals, direction, row_at)
        elif gate == INTERVAL_GATE:
            found, withheld = interval_change(row, distance, row_at)
        elif flag is not None and block_value(row, *FLAG_FIELDS[flag]) is True:
            found = [flag_change(flag, row_at)]
        else:
            unmoved.append(gate)
            continue
        if withheld:
            return (), withheld
        changes.extend(found)
    if unmoved or not changes:
        named = ", ".join(one or "unlabelled" for one in unmoved)
        return (), NO_CHANGE_FOR_GATE.format(gates=named) if named else ARMED_NO_ORDER
    if not vote_carries(voted, direction):
        return (), FEWER_THAN_THREE.format(
            count=carriers(voted, direction), direction=direction.name
        )
    return tuple(changes), ""


def read_point(
    point: tuple[int, str],
    cycle: Cycle,
    candle: Candle,
    gates: GateRows,
    fills: FillBook,
    distance: DistanceSettings,
    step: int,
) -> Optional[Miss]:
    """The ``Miss`` at ``point`` where ``gates`` holds a Target Delta on its side, ``outside_distance`` of ``fills``, else None."""
    candle_ms, band = point
    side, trade, direction = TRADE_AT_BAND[band]
    held = gates.in_force(candle_ms + step)
    if held is None:
        return None
    row_ms, row = held
    delta_usd = figure(row, SCRUM_FIXTURE, DELTA_FIELD)
    if delta_usd is None or (delta_usd <= 0.0 if side == SELL else delta_usd >= 0.0):
        return None
    price = float(candle.high if side == SELL else candle.low)
    distance_pct = distance.rezero_pct()
    opposing = fills.last_before(OPPOSITE_SIDE[side], candle_ms)
    if opposing is not None and not outside_distance(
        side, price, opposing.price, distance_pct
    ):
        return None
    blockers = tuple(str(one) for one in row.get(BLOCKERS_FIELD[side]) or [])
    changes, withheld = propose(side, direction, row, row_ms, blockers, distance)
    return Miss(
        candle_ms=candle_ms,
        band=band,
        side=side,
        trade=trade,
        cycle=cycle,
        price=price,
        delta_usd=delta_usd,
        opposing=opposing,
        distance_pct=distance_pct,
        gate_row_ms=row_ms,
        blockers=blockers,
        changes=changes,
        withheld=withheld,
    )


def bot_misses(
    bot_id: str,
    symbol: str,
    seat: Any,
    fills: Sequence[Fill],
    gate_rows: Sequence[tuple[int, dict]],
    end_ms: int,
) -> BotMisses:
    """``seat``'s ``BotMisses`` to ``end_ms`` at its TA Timeframe: each ``read_point`` of each cycle ``missed_spans`` finds."""
    timeframe = seat_timeframe(seat)
    try:
        distance = distance_settings(seat.config)
        tolerance_pct = float(seat.config.bb_tolerance_pct)
    except (ValueError, TypeError, AttributeError) as exc:
        return BotMisses(bot_id, symbol, timeframe, reason=f"{NO_BAND_TEXT} ({exc})")
    joined = cycle_timeframe(seat.config)
    if stored_timeframe(joined) != NATIVE_TIMEFRAME:
        reason = UNJOINED_FORMAT.format(timeframe=timeframe or NO_TIMEFRAME_TEXT)
        return BotMisses(bot_id, symbol, timeframe, reason=reason)
    step = step_ms(joined)
    candles, first = cycle_candles(seat.rows, joined, int(seat.start_ms), int(end_ms))
    points, spans = read_cycles(candles, first, tolerance_pct, joined)
    fill_times_s = [one.at_ms / MS_PER_S for one in fills]
    unfilled = set(missed_spans(spans, fill_times_s))
    candle_at = {int(one.timestamp): one for one in candles}
    point_stamps = [at_ms for at_ms, _band in points]
    gates = GateRows(gate_rows)
    open_price = float(seat.open_price or 0.0)
    opening = [Fill(int(seat.start_ms), BUY, open_price)] if open_price > 0.0 else []
    book = FillBook([*opening, *fills])
    misses: list[Miss] = []
    read: set[int] = set()
    for (first_point, last_point), span in zip(cycle_ends(points), spans, strict=True):
        if span not in unfilled:
            continue
        held = points[
            bisect.bisect_left(point_stamps, first_point[0]) : bisect.bisect_right(
                point_stamps, last_point[0]
            )
        ]
        cycle = cycle_of(held, span, candle_at)
        if cycle is None:
            continue
        for point in held:
            if point[0] in read or point[1] not in TRADE_AT_BAND:
                continue
            read.add(point[0])
            miss = read_point(
                point, cycle, candle_at[point[0]], gates, book, distance, step
            )
            if miss is not None:
                misses.append(miss)
    return BotMisses(
        bot_id, symbol, joined, len(spans), len(unfilled), len(read), tuple(misses)
    )


def not_held_reason(baseline: Any) -> str:
    """Why ``baseline`` does not hold, empty where it holds: its reason, else ``NOT_HELD_FORMAT`` of its ``DIFFERS`` and ``NOT_REACHED`` counts."""
    if baseline.reason:
        return str(baseline.reason)
    differs = baseline.count(DIFFERS)
    unreached = baseline.count(NOT_REACHED)
    if differs or unreached:
        return NOT_HELD_FORMAT.format(differs=differs, unreached=unreached)
    return ""


def seat_misses(
    baseline: Any,
    seats: Sequence[Any],
    bots: Sequence[Any],
    gate_rows: Sequence[tuple[int, dict]],
    end_ms: int,
) -> BotMisses:
    """``bot_misses`` of the one seat a worker ran where ``baseline`` holds, else its ``not_held_reason``."""
    reason = not_held_reason(baseline)
    if not reason and not (seats and bots):
        reason = NOT_READ_TEXT
    if reason:
        timeframe = seat_timeframe(seats[0]) if seats else ""
        return BotMisses(baseline.bot_id, baseline.symbol, timeframe, reason=reason)
    seat = seats[0]
    return bot_misses(
        baseline.bot_id,
        baseline.symbol,
        seat,
        venue_fills(bots[0].exchange.fills),
        gate_rows,
        min(int(end_ms), int(seat.end_ms)),
    )


def run_misses(baselines: Sequence[Any], outcomes: dict[str, Any]) -> list[BotMisses]:
    """One ``BotMisses`` for each of ``baselines``: the one its worker sent back in ``outcomes``, else why none is read."""
    found: list[BotMisses] = []
    for baseline in baselines:
        held = getattr(outcomes.get(baseline.bot_id), "misses", None)
        if isinstance(held, BotMisses):
            found.append(held)
            continue
        reason = not_held_reason(baseline) or NOT_READ_TEXT
        found.append(BotMisses(baseline.bot_id, baseline.symbol, reason=reason))
    return found


def run_proposals(bots: Sequence[BotMisses]) -> tuple:
    """One ``Proposal`` for each ``Miss`` of ``bots`` that holds a ``Change``."""
    from .directed_back_test import Proposal

    return tuple(
        Proposal(
            bot_id=bot.bot_id,
            symbol=bot.symbol,
            trade=miss.trade,
            side=miss.side,
            candle_ms=miss.candle_ms,
            cycle_start_ms=miss.cycle.start_ms,
            cycle_end_ms=miss.cycle.end_ms,
            changes=tuple(one.row() for one in miss.changes),
        )
        for bot in bots
        for miss in bot.misses
        if miss.changes
    )


def free_misses(
    bot_id: str,
    symbol: str,
    seats: Sequence[Any],
    fills: Sequence[Fill],
    gate_rows: Sequence[tuple[int, dict]],
    end_ms: int,
    unseated: str = "",
) -> BotMisses:
    """``bot_misses`` of the one seat a worker ran with ``fills_beyond_record``, else why it is ``unseated``."""
    if not seats:
        return BotMisses(bot_id, symbol, reason=unseated or NOT_READ_TEXT)
    seat = seats[0]
    return bot_misses(
        bot_id, symbol, seat, fills, gate_rows, min(int(end_ms), int(seat.end_ms))
    )


def run_lines(run_id: str, bots: Sequence[BotMisses]) -> list[str]:
    """Each of ``bots``'s ``BotMisses.lines``, then ``LIST_LINE_FORMAT`` where one holds a ``Miss``, each naming ``run_id``."""
    read = [text for bot in bots for text in bot.lines(run_id)]
    if any(bot.misses for bot in bots):
        read.append(LIST_LINE_FORMAT.format(run_id=run_id))
    return read


def log_rows(
    run_id: str, bots: Sequence[BotMisses], mark: Optional[CodeMarker] = None
) -> None:
    """Write each bot's ``BOT_ROW`` and each ``MISS_ROW`` of ``bots``, with its timeframe and ``code_row``, to ``logger``."""
    for bot in bots:
        rows = [(BOT_ROW, bot.row())]
        rows.extend(
            (
                MISS_ROW,
                {
                    **one.row(),
                    TIMEFRAME_FIELD: bot.timeframe,
                    CODE_FIELD: code_row(mark, bot.bot_id, one.candle_ms),
                },
            )
            for one in bot.misses
        )
        for kind, row in rows:
            logger.info(
                ROW_LOG_FORMAT, run_id, bot.bot_id, kind, json.dumps(row, default=str)
            )


def report_place(run_id: str) -> str:
    """The report's place in the Simulator's logs: ``REPORT_NAME_FORMAT`` in the ``simulator`` folder."""
    from .sim_bus import SIMULATOR_DIR, safe_name

    return f"{SIMULATOR_DIR}/{REPORT_NAME_FORMAT.format(run_id=safe_name(run_id))}"


def table_cell(text: object) -> str:
    """``text`` with each ``|`` that would end a table cell turned into ``/``."""
    return str(text).replace("|", "/")


def bot_table(bots: Sequence[BotMisses]) -> list[str]:
    """The report's table: one ``REPORT_BOT_FORMAT`` row for each of ``bots``."""
    rows = [REPORT_BOT_HEADER, REPORT_BOT_RULE]
    for bot in bots:
        rows.append(
            REPORT_BOT_FORMAT.format(
                bot_id=table_cell(bot.bot_id),
                symbol=table_cell(bot.symbol),
                timeframe=table_cell(bot.timeframe),
                cycles=bot.cycles,
                missed=bot.missed,
                points=bot.points,
                misses=len(bot.misses),
                proposed=bot.proposed,
                reason=table_cell(bot.reason),
            )
        )
    return rows


def miss_section(bot: BotMisses, miss: Miss, mark: Optional[CodeMarker]) -> list[str]:
    """One miss of ``bot``: its candle, cycle, points and extents, what held it, its proposals, and ``mark``."""
    cycle = miss.cycle
    opposing = (
        NO_OPPOSING_TEXT
        if miss.opposing is None
        else f"{iso_stamp(miss.opposing.at_ms)} UTC at {miss.opposing.price:.8g}"
    )
    code = NO_CODE_TEXT if mark is None else mark(bot.bot_id, miss.candle_ms).text
    points = "; ".join(
        REPORT_POINT_FORMAT.format(band=band, at=iso_stamp(at_ms))
        for at_ms, band in cycle.points
    )
    return [
        REPORT_MISS_TITLE.format(
            bot_id=bot.bot_id,
            market=bot.market(),
            trade=miss.trade,
            timeframe=bot.timeframe,
            at=iso_stamp(miss.candle_ms),
        ),
        "",
        f"- Side and price: {miss.side} at {miss.price:.8g}",
        f"- Cycle: {iso_stamp(cycle.start_ms)} UTC to {iso_stamp(cycle.end_ms)} UTC",
        f"- Cycle points: {points}",
        f"- Lower Extent: {cycle.lower.price:.8g} at the candle of "
        f"{iso_stamp(cycle.lower.candle_ms)} UTC",
        f"- Upper Extent: {cycle.upper.price:.8g} at the candle of "
        f"{iso_stamp(cycle.upper.candle_ms)} UTC",
        f"- Held by: {miss.held_text()}",
        f"- Target Delta: {miss.delta_usd:.8g} USD",
        f"- Last fill on the other side: {opposing}",
        f"- Minimum Opposing Trade Distance: {miss.distance_pct:.4g}%",
        f"- The copy's gate row: {iso_stamp(miss.gate_row_ms)} UTC",
        f"- Proposal: {miss.proposal_text()}",
        f"- Live's code: {code}",
        "",
    ]


def report_text(
    run_id: str,
    bots: Sequence[BotMisses],
    mark: Optional[CodeMarker],
    stopped: bool,
    written_ms: int,
) -> str:
    """The run's report as Markdown: its title, when it was written, ``bot_table``, then each ``miss_section``."""
    lines = [
        REPORT_TITLE_FORMAT.format(run_id=run_id),
        "",
        REPORT_WRITTEN_FORMAT.format(at=iso_stamp(written_ms)),
        "",
    ]
    if stopped:
        lines += [REPORT_STOPPED_TEXT, ""]
    lines += [
        REPORT_RULE_TEXT,
        "",
        "## Bots",
        "",
        *bot_table(bots),
        "",
        "## Misses",
        "",
    ]
    held = [(bot, miss) for bot in bots for miss in bot.misses]
    if not held:
        lines += [NO_MISSES_TEXT, ""]
    for bot, miss in held:
        lines += miss_section(bot, miss, mark)
    return "\n".join(lines).rstrip("\n") + "\n"
