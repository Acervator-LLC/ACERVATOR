"""``zone_phase`` names the Timing row's phase, MOTD + BBEx, Zone Approach or Zone Travel, and each phase's bar, measured from the previous trade."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import asdict, dataclass, fields, is_dataclass
from typing import Any, Optional

from ..exchange.idempotency import decision_purpose
from .container.config import as_finite_float
from .otd_math import DistanceSettingUnreadable, fold_rebuy_price, opposing_sale_price
from .scrumming.sizing import (
    CALIBRATING_BUY,
    ENTRY_BUY,
    EXCESS_SALE,
    SHORTFALL_BUY,
)
from .vote_boost import (
    FOLD_SIDE,
    SCRUM_SIDE,
    ZONE_OUTSIDE,
    ZONE_TRADE_NOW,
    ZONE_UNDER_INTERVAL,
    ZONE_WAITING,
    MeterAnchor,
)

PHASE_MOTD: str = "MOTD + BBEx"
PHASE_APPROACH: str = "Zone Approach"
PHASE_TRAVEL: str = "Zone Travel"
PHASES: tuple[str, ...] = (PHASE_MOTD, PHASE_APPROACH, PHASE_TRAVEL)

PERCENT: float = 100.0
FULL_SHARE: float = 1.0
NO_SHARE: float = 0.0

#: The trade side word a bot keeps for each side its Target Delta points to.
TRADE_SIDE_WORDS: dict[str, str] = {SCRUM_SIDE: "SCRUM", FOLD_SIDE: "FOLD"}


@dataclass(frozen=True)
class PhaseBar:
    """One phase's bar: its ``phase`` name, its ``share`` from 0.0 to 1.0, and ``reached`` at its 100% point."""

    phase: str
    share: float = NO_SHARE
    reached: bool = False


@dataclass(frozen=True)
class ZonePhase:
    """``zone_phase``'s answer: the ``phase`` price stands in on ``side``, each shown ``bars`` entry, and the prices read."""

    phase: str = ""
    side: str = ""
    bars: tuple[PhaseBar, ...] = ()
    price: float = 0.0
    reference: float = 0.0
    mark: float = 0.0
    extended: bool = False
    midline: float = 0.0
    edge: float = 0.0
    band: float = 0.0


def side_of(delta: float) -> str:
    """``SCRUM_SIDE`` for a positive Target Delta ``delta``, ``FOLD_SIDE`` for a negative one, else empty."""
    if delta > 0.0:
        return SCRUM_SIDE
    if delta < 0.0:
        return FOLD_SIDE
    return ""


def at_or_past(side: str, price: float, mark: float) -> bool:
    """``price`` at ``mark`` or past it on ``side``'s way: above it on ``SCRUM_SIDE``, below it on ``FOLD_SIDE``."""
    if side == SCRUM_SIDE:
        return price >= mark
    return price <= mark


def zone_edge(side: str, upper: float, lower: float, tolerance_pct: float) -> float:
    """The price where ``band_zone`` first reads ``side``'s zone, ``tolerance_pct`` of price inside the band."""
    share = tolerance_pct / PERCENT
    if side == SCRUM_SIDE:
        return upper / (FULL_SHARE + share)
    if tolerance_pct >= PERCENT:
        return lower
    return lower / (FULL_SHARE - share)


def share_between(price: float, start: float, end: float) -> float:
    """How far ``price`` has gone from ``start`` toward ``end``, held from 0.0 to 1.0; 1.0 where the two meet."""
    span = end - start
    if span == NO_SHARE:
        return FULL_SHARE
    return min(FULL_SHARE, max(NO_SHARE, (price - start) / span))


def motd_mark(
    side: str, reference: float, band: float, motd_pct: float, extended_pct: float
) -> tuple[float, bool]:
    """The MOTD + BBEx price from ``reference``, at ``extended_pct`` where ``band`` lies past the ``motd_pct`` price."""
    move: Callable[[float, float], float] = (
        opposing_sale_price if side == SCRUM_SIDE else fold_rebuy_price
    )
    plain = move(reference, motd_pct)
    beyond = band > plain if side == SCRUM_SIDE else band < plain
    if beyond:
        return move(reference, extended_pct), True
    return plain, False


def meter_anchor(
    delta: float,
    trade_price: float,
    trade_side: Any,
    distance: Any,
    band: tuple[float, float],
    *,
    interval_usd: float,
    distance_met: bool,
    touched: bool,
) -> MeterAnchor:
    """The ``MeterAnchor`` of one read at Target Delta ``delta``, from the previous trade's ``trade_price`` and ``trade_side``.

    ``distance`` is the bot's ``DistanceSettings``, read at ``band``, its upper and lower price; ``interval_usd`` is its Scrumming Interval in dollars.
    """
    side = side_of(delta)
    opposes = bool(side) and str(trade_side or "").upper() not in (
        "",
        TRADE_SIDE_WORDS[side],
    )
    upper, lower = band
    try:
        motd_pct = float(distance.rezero_pct())
        extended_pct = float(distance.distance_pct(upper, lower, (upper + lower) / 2.0))
    except (AttributeError, DistanceSettingUnreadable, TypeError, ValueError):
        motd_pct = extended_pct = 0.0
    if interval_usd > 0.0 and math.isfinite(delta):
        interval_share = min(FULL_SHARE, abs(delta) / interval_usd)
    else:
        interval_share = FULL_SHARE if delta else NO_SHARE
    price = float(trade_price or 0.0)
    return MeterAnchor(
        price=price if math.isfinite(price) and price > 0.0 else 0.0,
        opposes=opposes,
        motd_pct=motd_pct,
        extended_pct=extended_pct,
        interval_share=interval_share,
        distance_met=bool(distance_met),
        touched=bool(touched),
    )


def zone_phase(
    side: str,
    price: float,
    upper: float,
    lower: float,
    tolerance_pct: float,
    *,
    in_zone: bool,
    meter: MeterAnchor = MeterAnchor(),
) -> ZonePhase:
    """The phase ``price`` stands in on ``side``, measured from ``meter.price``, the previous trade: MOTD + BBEx, then Zone Approach and Zone Travel.

    MOTD + BBEx runs to ``motd_mark`` on a re-zero that opposes the previous trade and on ``meter.interval_share`` otherwise, closed by ``meter.distance_met``, and a band contact, ``meter.touched`` included, reads Zone Travel at its full share.
    """
    reference = meter.price
    read = (price, upper, lower, tolerance_pct, reference, meter.motd_pct)
    if side not in (SCRUM_SIDE, FOLD_SIDE) or not all(map(math.isfinite, read)):
        return ZonePhase()
    if price <= 0.0 or lower <= 0.0 or upper <= lower:
        return ZonePhase()
    band = upper if side == SCRUM_SIDE else lower
    midline = (upper + lower) / 2.0
    edge = zone_edge(side, upper, lower, tolerance_pct)
    at_band = bool(meter.touched) or at_or_past(side, price, band)
    inside = bool(in_zone) or at_band
    bars: list[PhaseBar] = []
    start, mark, extended, met = midline, 0.0, False, True
    if reference > 0.0:
        met = bool(meter.distance_met)
        start = mark = reference
        held = min(FULL_SHARE, max(NO_SHARE, meter.interval_share))
        if meter.opposes:
            mark, extended = motd_mark(
                side, reference, band, meter.motd_pct, meter.extended_pct
            )
            held = min(held, share_between(price, reference, mark))
            start = mark
        bars.append(PhaseBar(PHASE_MOTD, FULL_SHARE if met else held, met))
    if not (reference > 0.0 and at_or_past(side, start, edge)):
        approach = FULL_SHARE if inside else share_between(price, start, edge)
        bars.append(PhaseBar(PHASE_APPROACH, approach, inside))
    travel = FULL_SHARE if at_band else share_between(price, edge, band)
    bars.append(PhaseBar(PHASE_TRAVEL, travel if inside else NO_SHARE, at_band))
    if not met:
        phase = PHASE_MOTD
    elif inside:
        phase = PHASE_TRAVEL
    else:
        phase = PHASE_APPROACH
    return ZonePhase(
        phase=phase,
        side=side,
        bars=tuple(bars),
        price=price,
        reference=reference,
        mark=mark,
        extended=extended,
        midline=midline,
        edge=edge,
        band=band,
    )


def state_figures(state: Any) -> dict:
    """``state``'s fields as a dict: a dataclass through ``asdict``, a dict as given, anything else empty."""
    if is_dataclass(state) and not isinstance(state, type):
        return asdict(state)
    if isinstance(state, dict):
        return dict(state)
    return {}


def figure(read: dict, key: str) -> float:
    """``read[key]`` as a finite float, else 0.0."""
    value = as_finite_float(read.get(key))
    return 0.0 if value is None else value


def stored_anchor(held: Any) -> MeterAnchor:
    """The ``MeterAnchor`` a stored ``ZoneState`` holds as ``meter``, a dataclass or its fields; the empty anchor for anything else."""
    if isinstance(held, MeterAnchor):
        return held
    read = state_figures(held)
    names = {one.name for one in fields(MeterAnchor)}
    try:
        return MeterAnchor(**{key: read[key] for key in names if key in read})
    except TypeError:
        return MeterAnchor()


def state_zone_phase(state: Any) -> ZonePhase:
    """``zone_phase`` of the Target Delta, price, band, BB Tolerance, zone test and meter anchor a stored ``ZoneState`` holds, on Live, Paper and Sim alike."""
    read = state_figures(state)
    return zone_phase(
        side_of(figure(read, "delta")),
        figure(read, "price"),
        figure(read, "upper"),
        figure(read, "lower"),
        figure(read, "tolerance_pct"),
        in_zone=read.get("in_zone") is True,
        meter=stored_anchor(read.get("meter")),
    )


def bot_zone_phase(bot: Any) -> ZonePhase:
    """``state_zone_phase`` of a Live bot's last read."""
    return state_zone_phase(getattr(bot, "zone_state", None))


#: The ``guarded_place_order`` purposes of the orders that re-zero a Target Delta.
REZERO_PURPOSES: frozenset = frozenset(
    decision_purpose(name)
    for name in (EXCESS_SALE, SHORTFALL_BUY, ENTRY_BUY, CALIBRATING_BUY)
)

#: The bot log line a Live bot writes when the venue answers its order to re-zero.
TRADE_NOW_LINE = (
    "TRADE NOW {side}: the venue answered this read's order to re-zero "
    "the Target Delta."
)
#: Each side's word in ``TRADE_NOW_LINE``.
TRADE_NOW_SIDE_WORDS = {SCRUM_SIDE: "SCRUM", FOLD_SIDE: "FOLD"}


@dataclass(frozen=True)
class ZoneCount:
    """One bot's ZONE ``count``, its ``side`` and ``phase``, the ``read`` last judged, and that read's ``figures``."""

    count: str = ZONE_OUTSIDE
    side: str = ""
    phase: str = ""
    read: Any = None
    figures: Optional[ZonePhase] = None


def next_zone_count(
    held: ZoneCount, read: Any, sent_side: str, fresh: ZonePhase
) -> ZoneCount:
    """``held`` after ``read``: TRADE NOW on ``sent_side``, WAITING while ``fresh`` reads Zone Travel, else OUTSIDE; ``keeps_count`` reads keep ``held``."""
    if sent_side in (SCRUM_SIDE, FOLD_SIDE):
        shown = fresh if fresh.phase else held.figures or fresh
        return ZoneCount(ZONE_TRADE_NOW, sent_side, shown.phase, read, shown)
    if held.count == ZONE_TRADE_NOW:
        held = ZoneCount(read=held.read)
    if read is held.read or keeps_count(held, read):
        return held
    if fresh.phase == PHASE_TRAVEL:
        return ZoneCount(ZONE_WAITING, fresh.side, fresh.phase, read, fresh)
    return ZoneCount(ZONE_OUTSIDE, "", fresh.phase, read, fresh)


def keeps_count(held: ZoneCount, read: Any) -> bool:
    """True for a ``read`` with no price, and for a WAITING ``held`` whose ``read`` sits under the Scrumming Interval inside the zone."""
    taken = state_figures(read)
    if figure(taken, "price") <= 0.0:
        return True
    under = taken.get("reason") == ZONE_UNDER_INTERVAL
    return held.count == ZONE_WAITING and under and taken.get("in_zone") is True


#: The bot state ``running_count`` passes a ZONE count through for.
RUNNING_STATE = "running"


def running_count(state: Any, counted: Optional[ZoneCount]) -> Optional[ZoneCount]:
    """``counted`` while ``state`` reads running, else None, so a bot that is not running holds no ZONE count."""
    return counted if state == RUNNING_STATE else None


def fill_sent_side(filled: Any) -> str:
    """``sent_side`` of a Paper or Sim read: the ``SCRUM_SIDE`` or ``FOLD_SIDE`` its ``filled`` trade names, or "" with no fill."""
    side = str(getattr(filled, "side", "") or "").lower()
    return side if side in (SCRUM_SIDE, FOLD_SIDE) else ""


#: The bot status key that carries ``count_fields``.
ZONE_COUNT_KEY = "zone_count"

#: The bot status ``mode`` of a bot the ZONE counts read.
SCRUMMING_MODE = "scrumming"


def count_fields(counted: Optional[ZoneCount]) -> Optional[dict]:
    """``counted``'s ``count``, ``side`` and ``phase`` for a bot status, or None for a bot with no ZONE count."""
    if counted is None:
        return None
    return {"count": counted.count, "side": counted.side, "phase": counted.phase}


def status_count(status: dict, counts: dict) -> Optional[ZoneCount]:
    """``running_count`` of the ``counts`` entry under ``status``'s ``bot_id``, for a Scrumming bot; else None."""
    if status.get("mode") != SCRUMMING_MODE:
        return None
    return running_count(status.get("state"), counts.get(str(status.get("bot_id", ""))))


def with_counts(statuses: list, counts: dict) -> list:
    """Each of ``statuses`` with ``count_fields`` of its ``status_count`` under ``ZONE_COUNT_KEY``."""
    return [
        {**status, ZONE_COUNT_KEY: count_fields(status_count(status, counts))}
        for status in statuses
    ]


def bot_count(statuses: list, counts: dict, bot_id: Any) -> Optional[ZoneCount]:
    """``status_count`` of the one of ``statuses`` whose ``bot_id`` is ``bot_id``, else None."""
    wanted = str(bot_id or "")
    for status in statuses:
        if str(status.get("bot_id", "")) == wanted:
            return status_count(status, counts)
    return None


def counted_symbols(statuses: list, counts: dict) -> list:
    """The ``(symbol, ZoneCount)`` of each of ``statuses`` with a ``status_count``, in list order."""
    pairs = []
    for status in statuses:
        held = status_count(status, counts)
        if held is not None:
            pairs.append((str(status.get("symbol", "")), held))
    return pairs


def sent_side(bot: Any) -> str:
    """``rezero_side`` while ``rezero_read`` is the bot's newest read in ``zone_reads``, else ""."""
    if int(getattr(bot, "rezero_read", -1)) != int(getattr(bot, "zone_reads", 0)):
        return ""
    return str(getattr(bot, "rezero_side", "") or "")


def bot_zone_count(held: ZoneCount, bot: Any) -> ZoneCount:
    """``next_zone_count`` of a Live bot's newest read, its ``sent_side`` and the Timing row's ``bot_zone_phase``."""
    return next_zone_count(
        held, getattr(bot, "zone_state", None), sent_side(bot), bot_zone_phase(bot)
    )
