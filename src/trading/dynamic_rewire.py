"""Dynamic ReWire: each pass ranks the live bots by realised profit over a time frame and rewires them.

``RewireSettings`` is the saved group the Quick Routing column draws, read back by
``settings_from`` and refused field by field by ``field_refusal``. ``wallet_rankings``,
``planned_pairs`` and ``plan_steps`` decide one pass, and ``DynamicRewire.run_pass``
sends each step with ``REWIRE_MAKER`` for ``SmartWireManager`` to register. ``install_rewire``
holds the one ``DynamicRewire`` that ``main.py`` builds, and ``active_rewire`` answers it.
"""

from __future__ import annotations

import calendar
import logging
import math
import time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, replace
from datetime import MAXYEAR, datetime, timezone
from typing import Any, Optional

from .otd_math import WHOLE_PCT
from .smart_wire import MAKER_KEY, REWIRE_MAKER, wire_change_refusal

logger = logging.getLogger("acervator.dynamic_rewire")

SETTINGS_KEY = "dynamic_rewire"
"""The ``AppSettings`` field that holds ``RewireSettings.to_dict``."""

ENABLED_FIELD = "enabled"
FRAME_COUNT_FIELD = "frame_count"
FRAME_UNIT_FIELD = "frame_unit"
RATE_FIELD = "rate_pct"
METHODOLOGY_FIELD = "methodology"
LAST_RUN_FIELD = "last_run_s"
OPERATOR_FIELDS = (
    ENABLED_FIELD,
    FRAME_COUNT_FIELD,
    FRAME_UNIT_FIELD,
    RATE_FIELD,
    METHODOLOGY_FIELD,
)
"""The ``RewireSettings`` fields a Quick Routing group may change through ``DynamicRewire.update``."""

HOURS = "hours"
DAYS = "days"
WEEKS = "weeks"
MONTHS = "months"
FRAME_UNITS = (HOURS, DAYS, WEEKS, MONTHS)
SECONDS_PER_UNIT = {HOURS: 3600.0, DAYS: 86400.0, WEEKS: 604800.0}
MONTHS_PER_YEAR = 12
EPOCH_YEAR = 1970

FRAME_COUNT_MIN = 1
FRAME_COUNT_MAX = 2_147_483_647
"""The largest whole number a Qt spin box holds, so both groups accept the same counts."""

HIGH_TO_LOW = "highest_to_lowest"
LOW_TO_HIGH = "lowest_to_highest"
METHODOLOGIES = (HIGH_TO_LOW, LOW_TO_HIGH)
ORDER_WORDS = {HIGH_TO_LOW: "highest to lowest", LOW_TO_HIGH: "lowest to highest"}

DEFAULT_RATE_PCT = 25.0
"""The figure the Quick Routing Rate field opens on, ``quick_routing_surface.DEFAULT_RATE_TEXT``."""

PASS_CHECK_MS = 60_000
"""How often ``main.py`` asks ``DynamicRewire.tick`` whether a pass is due."""

MIN_RANKED = 2
SHORT_ID_CHARS = 8

WIRE_CREATED_TOPIC = "wire.created"
WIRE_REMOVED_TOPIC = "wire.removed"
BOT_LOG_TOPIC = "bot.log"

MAKE = "make"
CHANGE = "change"
REMOVE = "remove"
SKIP = "skip"

SWITCH_REFUSAL_FORMAT = "The Dynamic ReWire switch is on or off, not {value!r}."
FRAME_COUNT_REFUSAL_FORMAT = (
    "The time frame is a whole number from {low} to {high}, never below 1 hour, "
    "not {value!r}."
)
FRAME_UNIT_REFUSAL_FORMAT = (
    "The time frame unit is hours, days, weeks or months, not {value!r}."
)
RATE_REFUSAL_FORMAT = (
    "The transfer rate is a percentage above 0 and at most {whole:g}, not {value!r}."
)
METHODOLOGY_REFUSAL_FORMAT = (
    "The methodology is highest to lowest or lowest to highest profit, not {value!r}."
)
LAST_RUN_REFUSAL_FORMAT = "The last run is a moment in seconds, not {value!r}."
UNKNOWN_FIELD_FORMAT = "Dynamic ReWire holds no setting named {name!r}."
CHANGES_REFUSAL_FORMAT = (
    "A Dynamic ReWire change is a set of named values, not {value!r}."
)
NOT_RUNNING_TEXT = "Dynamic ReWire is not running in this window, so nothing was saved."

OPERATOR_WIRE_WHY = "the operator made a wire on this pair."
SKIP_LINE_FORMAT = "DYNAMIC REWIRE: skipped the wire {source} -> {target}: {why}"
UNTAKEN_LINE_FORMAT = (
    "DYNAMIC REWIRE: the wire manager did not take the {act} of {source} -> {target}."
)
NO_RANKING_LINE_FORMAT = (
    "DYNAMIC REWIRE: no wallet holds two live bots with a profit reading over the "
    "last {frame}, so no wire moves."
)
SUMMARY_LINE_FORMAT = (
    "DYNAMIC REWIRE: {ranked} live bots ranked by realised profit over the last "
    "{frame}, {order}: {made} made, {changed} changed, {removed} removed, "
    "{skipped} skipped."
)


@dataclass(frozen=True)
class RewireSettings:
    """The saved Dynamic ReWire group: the switch, the time frame, the transfer rate, the methodology and the last run."""

    enabled: bool = False
    frame_count: int = FRAME_COUNT_MIN
    frame_unit: str = HOURS
    rate_pct: float = DEFAULT_RATE_PCT
    methodology: str = HIGH_TO_LOW
    last_run_s: float = 0.0

    def to_dict(self) -> dict:
        """``asdict`` of this group, the shape ``SETTINGS_KEY`` saves."""
        return asdict(self)


@dataclass(frozen=True)
class WireStep:
    """One wire a pass makes, changes, removes or skips at ``pct``, with ``why`` for a ``SKIP``."""

    act: str
    source_id: str
    target_id: str
    pct: float
    why: str = ""


@dataclass(frozen=True)
class RewirePass:
    """One pass: its moment, the frame start, each wallet's ranking, the steps, the Trading Gate Activity lines and ``stamped``."""

    at_s: float
    start_s: float
    rankings: tuple
    steps: tuple
    lines: tuple
    stamped: bool


def _is_number(value: Any) -> bool:
    """True for an int or a float that is finite, a bool excluded."""
    return type(value) in (int, float) and math.isfinite(value)


def _switch_refusal(value: Any) -> Optional[str]:
    """``SWITCH_REFUSAL_FORMAT`` for anything but a bool."""
    return None if type(value) is bool else SWITCH_REFUSAL_FORMAT.format(value=value)


def _count_refusal(value: Any) -> Optional[str]:
    """``FRAME_COUNT_REFUSAL_FORMAT`` for anything but an int from ``FRAME_COUNT_MIN`` to ``FRAME_COUNT_MAX``."""
    if type(value) is int and FRAME_COUNT_MIN <= value <= FRAME_COUNT_MAX:
        return None
    return FRAME_COUNT_REFUSAL_FORMAT.format(
        low=FRAME_COUNT_MIN, high=FRAME_COUNT_MAX, value=value
    )


def _unit_refusal(value: Any) -> Optional[str]:
    """``FRAME_UNIT_REFUSAL_FORMAT`` for anything ``FRAME_UNITS`` does not name."""
    if type(value) is str and value in FRAME_UNITS:
        return None
    return FRAME_UNIT_REFUSAL_FORMAT.format(value=value)


def _rate_refusal(value: Any) -> Optional[str]:
    """``RATE_REFUSAL_FORMAT`` for anything but a number above 0 and at most ``WHOLE_PCT``."""
    if _is_number(value) and 0.0 < value <= WHOLE_PCT:
        return None
    return RATE_REFUSAL_FORMAT.format(whole=WHOLE_PCT, value=value)


def _methodology_refusal(value: Any) -> Optional[str]:
    """``METHODOLOGY_REFUSAL_FORMAT`` for anything ``METHODOLOGIES`` does not name."""
    if type(value) is str and value in METHODOLOGIES:
        return None
    return METHODOLOGY_REFUSAL_FORMAT.format(value=value)


def _last_run_refusal(value: Any) -> Optional[str]:
    """``LAST_RUN_REFUSAL_FORMAT`` for anything but a number at or above 0."""
    if _is_number(value) and value >= 0.0:
        return None
    return LAST_RUN_REFUSAL_FORMAT.format(value=value)


FIELD_CHECKS: dict[str, Callable[[Any], Optional[str]]] = {
    ENABLED_FIELD: _switch_refusal,
    FRAME_COUNT_FIELD: _count_refusal,
    FRAME_UNIT_FIELD: _unit_refusal,
    RATE_FIELD: _rate_refusal,
    METHODOLOGY_FIELD: _methodology_refusal,
    LAST_RUN_FIELD: _last_run_refusal,
}


def field_refusal(name: str, value: Any) -> Optional[str]:
    """Why ``value`` cannot stand as the ``RewireSettings`` field ``name``, or None."""
    check = FIELD_CHECKS.get(name)
    if check is None:
        return UNKNOWN_FIELD_FORMAT.format(name=name)
    return check(value)


def changes_refusal(changes: Any) -> Optional[str]:
    """The first refusal a set of ``OPERATOR_FIELDS`` changes carries, or None."""
    if not isinstance(changes, dict):
        return CHANGES_REFUSAL_FORMAT.format(value=changes)
    for name, value in changes.items():
        if name not in OPERATOR_FIELDS:
            return UNKNOWN_FIELD_FORMAT.format(name=name)
        refusal = field_refusal(name, value)
        if refusal:
            return refusal
    return None


def settings_from(raw: Any) -> RewireSettings:
    """The ``RewireSettings`` a saved dict holds; a field ``field_refusal`` refuses keeps its default."""
    held = raw if isinstance(raw, dict) else {}
    kept = {
        name: held[name]
        for name in FIELD_CHECKS
        if name in held and field_refusal(name, held[name]) is None
    }
    for name in (RATE_FIELD, LAST_RUN_FIELD):
        if name in kept:
            kept[name] = float(kept[name])
    return replace(RewireSettings(), **kept)


def shift_months(moment_s: float, months: int) -> float:
    """``moment_s`` moved ``months`` calendar months in UTC, the day held to the month's length.

    A moment before ``EPOCH_YEAR`` answers 0.0, and one past ``MAXYEAR`` answers ``math.inf``.
    """
    at = datetime.fromtimestamp(moment_s, tz=timezone.utc)
    index = at.year * MONTHS_PER_YEAR + at.month - 1 + months
    year, month_index = divmod(index, MONTHS_PER_YEAR)
    if year < EPOCH_YEAR:
        return 0.0
    if year > MAXYEAR:
        return math.inf
    month = month_index + 1
    day = min(at.day, calendar.monthrange(year, month)[1])
    return at.replace(year=year, month=month, day=day).timestamp()


def frame_start_s(now_s: float, count: int, unit: str) -> float:
    """The moment ``count`` ``unit`` before ``now_s``, a month counted on the calendar, never before 0.0."""
    if unit == MONTHS:
        return shift_months(now_s, -count)
    return max(0.0, now_s - count * SECONDS_PER_UNIT[unit])


def frame_due_s(last_s: float, count: int, unit: str) -> float:
    """The moment ``count`` ``unit`` after ``last_s``, when the next pass falls due."""
    if unit == MONTHS:
        return shift_months(last_s, count)
    return last_s + count * SECONDS_PER_UNIT[unit]


def frame_text(count: int, unit: str) -> str:
    """``count`` and ``unit`` as words, the unit singular for one: ``1 hour``, ``2 days``."""
    word = unit[:-1] if count == 1 else unit
    return f"{count} {word}"


def short(bot_id: str) -> str:
    """The first ``SHORT_ID_CHARS`` letters of ``bot_id``, as Trading Gate Activity lines print it."""
    return str(bot_id)[:SHORT_ID_CHARS]


def wallet_rankings(
    readings: Iterable[tuple[str, str, Any]],
) -> dict[str, list[tuple[str, float]]]:
    """Each wallet's bots with a finite profit, highest first, two equal profits in bot id order."""
    wallets: dict[str, list[tuple[str, float]]] = {}
    for bot_id, wallet, profit in readings:
        if _is_number(profit):
            wallets.setdefault(str(wallet), []).append((str(bot_id), float(profit)))
    for rows in wallets.values():
        rows.sort(key=lambda row: (-row[1], row[0]))
    return wallets


def planned_pairs(
    ranked: list[tuple[str, float]], methodology: str
) -> list[tuple[str, str]]:
    """The first of ``ranked`` paired with the last, the second with the second last, each pair with a profit gap.

    ``HIGH_TO_LOW`` sends from the higher profit to the lower, and ``LOW_TO_HIGH`` the reverse.
    """
    pairs = []
    count = len(ranked)
    for at in range(count // 2):
        high_id, high = ranked[at]
        low_id, low = ranked[count - 1 - at]
        if high <= low:
            continue
        if methodology == HIGH_TO_LOW:
            pairs.append((high_id, low_id))
        else:
            pairs.append((low_id, high_id))
    return pairs


def plan_steps(
    pairs: list[tuple[str, str]],
    rate_pct: float,
    held: dict[str, dict[str, Any]],
    makers: dict[tuple[str, str], Optional[str]],
    ranked_ids: set[str],
) -> list[WireStep]:
    """A ``REMOVE`` for each ``REWIRE_MAKER`` wire between two ``ranked_ids`` no pair names, then one step per pair.

    A pair an operator wire holds, or one ``wire_change_refusal`` refuses at ``rate_pct``, is a ``SKIP`` naming why.
    """
    shares = {source: dict(targets) for source, targets in held.items()}
    wanted = set(pairs)
    steps: list[WireStep] = []
    for (source, target), maker in sorted(makers.items()):
        named = (source, target) in wanted
        ranked = source in ranked_ids and target in ranked_ids
        if maker == REWIRE_MAKER and ranked and not named:
            steps.append(WireStep(REMOVE, source, target, shares[source].pop(target)))
    for source, target in pairs:
        targets = shares.setdefault(source, {})
        if target in targets and makers.get((source, target)) != REWIRE_MAKER:
            steps.append(WireStep(SKIP, source, target, rate_pct, OPERATOR_WIRE_WHY))
            continue
        if targets.get(target) == rate_pct:
            continue
        refusal = wire_change_refusal(targets, target, rate_pct)
        if refusal:
            steps.append(WireStep(SKIP, source, target, rate_pct, refusal))
            continue
        act = CHANGE if target in targets else MAKE
        steps.append(WireStep(act, source, target, rate_pct))
        targets[target] = rate_pct
    return steps


class DynamicRewire:
    """Holds the saved ``RewireSettings`` and runs each pass over the live fleet.

    ``store`` keeps ``SETTINGS_KEY``, ``readings`` answers each running bot's wallet and profit since a moment, ``wires`` is the ``SmartWireManager`` and ``save`` writes the fleet file.
    """

    def __init__(
        self,
        store: Any,
        wires: Any,
        readings: Callable[[float], Iterable[tuple[str, str, Any]]],
        save: Callable[[], None],
        bus: Any,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._store = store
        self._wires = wires
        self._readings = readings
        self._save = save
        self._bus = bus
        self._clock = clock
        self._quiet_due_s: Optional[float] = None
        self.last_pass: Optional[RewirePass] = None

    @classmethod
    def for_fleet(
        cls,
        store: Any,
        fleet: Any,
        bus: Any,
        clock: Callable[[], float] = time.time,
    ) -> DynamicRewire:
        """A ``DynamicRewire`` over ``fleet``'s ``smart_wire_manager``, ``live_readings`` and ``save_all_state``."""
        return cls(
            store,
            fleet.smart_wire_manager,
            fleet.live_readings,
            fleet.save_all_state,
            bus,
            clock,
        )

    def settings(self) -> RewireSettings:
        """``settings_from`` of what ``store`` holds under ``SETTINGS_KEY``."""
        return settings_from(self._store.get(SETTINGS_KEY, {}))

    def update(self, changes: Any) -> Optional[str]:
        """Save ``changes`` over ``settings``, or answer ``changes_refusal``; the switch turned on runs ``run_pass``."""
        refusal = changes_refusal(changes)
        if refusal:
            return refusal
        from ..core.trading_variables import REWIRE_LINE, keep_variable

        before = self.settings()
        after = settings_from({**before.to_dict(), **changes})
        self._store.set(SETTINGS_KEY, after.to_dict())
        keep_variable(REWIRE_LINE, {SETTINGS_KEY: after.to_dict()})
        if after.enabled and not before.enabled:
            self._quiet_due_s = None
            self.run_pass()
        return None

    def tick(self) -> Optional[RewirePass]:
        """``run_pass`` while the switch is on and ``frame_due_s`` of the last run has come, else None."""
        held = self.settings()
        if not held.enabled:
            return None
        due = frame_due_s(held.last_run_s, held.frame_count, held.frame_unit)
        if self._clock() < due:
            return None
        return self.run_pass()

    def run_pass(self) -> RewirePass:
        """Rank each wallet's live bots over the time frame and send the ``plan_steps`` changes.

        A pass that finds no wallet with ``MIN_RANKED`` readings moves nothing and leaves ``last_run_s`` as it is.
        """
        held = self.settings()
        now_s = float(self._clock())
        start_s = frame_start_s(now_s, held.frame_count, held.frame_unit)
        frame = frame_text(held.frame_count, held.frame_unit)
        wallets = wallet_rankings(self._readings(start_s))
        rankings = tuple(
            (wallet, tuple(rows)) for wallet, rows in sorted(wallets.items())
        )
        full = [rows for rows in wallets.values() if len(rows) >= MIN_RANKED]
        if not full:
            return self._record(self._quiet_pass(held, now_s, start_s, frame, rankings))
        pairs = [
            pair for rows in full for pair in planned_pairs(rows, held.methodology)
        ]
        ranked_ids = {bot_id for rows in wallets.values() for bot_id, _ in rows}
        current, makers = self._held_wires(pairs)
        steps = plan_steps(pairs, held.rate_pct, current, makers, ranked_ids)
        lines = [line for line in (self._send(step) for step in steps) if line]
        if any(step.act != SKIP for step in steps):
            self._save()
        self._store.set(SETTINGS_KEY, replace(held, last_run_s=now_s).to_dict())
        lines.append(self._log(self._summary(held, frame, len(ranked_ids), steps)))
        done = RewirePass(now_s, start_s, rankings, tuple(steps), tuple(lines), True)
        return self._record(done)

    def _summary(
        self, held: RewireSettings, frame: str, ranked: int, steps: list[WireStep]
    ) -> str:
        """``SUMMARY_LINE_FORMAT`` of one pass's ranked count and its ``steps`` by act."""
        counts = {act: 0 for act in (MAKE, CHANGE, REMOVE, SKIP)}
        for step in steps:
            counts[step.act] += 1
        return SUMMARY_LINE_FORMAT.format(
            ranked=ranked,
            frame=frame,
            order=ORDER_WORDS[held.methodology],
            made=counts[MAKE],
            changed=counts[CHANGE],
            removed=counts[REMOVE],
            skipped=counts[SKIP],
        )

    def _quiet_pass(
        self,
        held: RewireSettings,
        now_s: float,
        start_s: float,
        frame: str,
        rankings: tuple,
    ) -> RewirePass:
        """The ``RewirePass`` of a pass with nothing to rank, writing ``NO_RANKING_LINE_FORMAT`` once per due moment."""
        due = frame_due_s(held.last_run_s, held.frame_count, held.frame_unit)
        lines: tuple = ()
        if self._quiet_due_s != due:
            self._quiet_due_s = due
            lines = (self._log(NO_RANKING_LINE_FORMAT.format(frame=frame)),)
        return RewirePass(now_s, start_s, rankings, (), lines, False)

    def _record(self, done: RewirePass) -> RewirePass:
        """Hold ``done`` as ``last_pass`` and answer it."""
        self.last_pass = done
        return done

    def _held_wires(
        self, pairs: list[tuple[str, str]]
    ) -> tuple[dict[str, dict[str, Any]], dict[tuple[str, str], Optional[str]]]:
        """Every source's ``get_outgoing_wires`` and each wire's ``wire_maker``, the state ``register_wire`` reads."""
        sources = {str(row["source_id"]) for row in self._wires.export_wires()}
        sources.update(source for source, _ in pairs)
        current = {source: self._wires.get_outgoing_wires(source) for source in sources}
        makers = {
            (source, target): self._wires.wire_maker(source, target)
            for source, targets in current.items()
            for target in targets
        }
        return current, makers

    def _send(self, step: WireStep) -> Optional[str]:
        """Send ``step`` on the bus with ``REWIRE_MAKER``, answering a Trading Gate Activity line for a skip or an untaken step."""
        source, target = step.source_id, step.target_id
        if step.act == SKIP:
            line = SKIP_LINE_FORMAT.format(
                source=short(source), target=short(target), why=step.why
            )
            return self._log(line, source)
        maker = {MAKER_KEY: REWIRE_MAKER}
        if step.act == REMOVE:
            self._bus.emit(
                WIRE_REMOVED_TOPIC, source_id=source, target_id=target, **maker
            )
            taken = self._wires.wire_maker(source, target) is None
        else:
            self._bus.emit(
                WIRE_CREATED_TOPIC,
                source_id=source,
                target_id=target,
                pct=step.pct,
                **maker,
            )
            held_pct = self._wires.get_outgoing_wires(source).get(target)
            maker_now = self._wires.wire_maker(source, target)
            taken = held_pct == step.pct and maker_now == REWIRE_MAKER
        if taken:
            return None
        line = UNTAKEN_LINE_FORMAT.format(
            act=step.act, source=short(source), target=short(target)
        )
        return self._log(line, source)

    def _log(self, message: str, bot_id: str = "") -> str:
        """Send ``message`` as one Trading Gate Activity line on ``BOT_LOG_TOPIC`` and answer it."""
        named = {"message": message}
        if bot_id:
            named["bot_id"] = bot_id
        self._bus.emit(BOT_LOG_TOPIC, **named)
        logger.info("%s", message)
        return message


_ACTIVE: list[DynamicRewire] = []


def install_rewire(owner: DynamicRewire) -> DynamicRewire:
    """Hold ``owner`` as the ``DynamicRewire`` that ``active_rewire`` answers, and answer it."""
    _ACTIVE[:] = [owner]
    return owner


def active_rewire() -> Optional[DynamicRewire]:
    """The ``DynamicRewire`` ``install_rewire`` holds, or None before one is installed."""
    return _ACTIVE[0] if _ACTIVE else None
