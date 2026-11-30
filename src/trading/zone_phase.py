"""``zone_phase`` names the Timing row's phase, MOTD + BBEx, Zone Approach or Zone Travel, and each phase's bar."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, is_dataclass
from typing import Any, Optional

from .container.config import as_finite_float
from .otd_math import DistanceSettingUnreadable, fold_rebuy_price, opposing_sale_price
from .scrumming.sizing import units_at_scrum
from .stack_math import is_shadow, rung_floor_ref, rung_is_pending
from .vote_boost import FOLD_SIDE, SCRUM_SIDE

PHASE_MOTD: str = "MOTD + BBEx"
PHASE_APPROACH: str = "Zone Approach"
PHASE_TRAVEL: str = "Zone Travel"
PHASES: tuple[str, ...] = (PHASE_MOTD, PHASE_APPROACH, PHASE_TRAVEL)

PERCENT: float = 100.0
FULL_SHARE: float = 1.0
NO_SHARE: float = 0.0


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


def zone_phase(
    side: str,
    price: float,
    upper: float,
    lower: float,
    tolerance_pct: float,
    *,
    in_zone: bool,
    touched: Optional[bool] = None,
    reference: float = 0.0,
    motd_pct: float = 0.0,
    extended_pct: float = 0.0,
) -> ZonePhase:
    """The phase ``price`` stands in on ``side``: MOTD + BBEx from a standing tranche's ``reference``, then Zone Approach and Zone Travel."""
    read = (price, upper, lower, tolerance_pct, reference, motd_pct, extended_pct)
    if side not in (SCRUM_SIDE, FOLD_SIDE) or not all(map(math.isfinite, read)):
        return ZonePhase()
    if price <= 0.0 or lower <= 0.0 or upper <= lower:
        return ZonePhase()
    band = upper if side == SCRUM_SIDE else lower
    midline = (upper + lower) / 2.0
    edge = zone_edge(side, upper, lower, tolerance_pct)
    at_band = at_or_past(side, price, band) if touched is None else bool(touched)
    inside = bool(in_zone) or at_band
    bars: list[PhaseBar] = []
    mark, extended, met = 0.0, False, True
    if reference > 0.0:
        mark, extended = motd_mark(side, reference, band, motd_pct, extended_pct)
        met = at_or_past(side, price, mark)
        bars.append(PhaseBar(PHASE_MOTD, share_between(price, reference, mark), met))
    if not (reference > 0.0 and at_or_past(side, mark, edge)):
        approach = FULL_SHARE if inside else share_between(price, midline, edge)
        bars.append(PhaseBar(PHASE_APPROACH, approach, inside))
    travel = share_between(price, edge, band) if inside else NO_SHARE
    bars.append(PhaseBar(PHASE_TRAVEL, travel, at_band))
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


def state_zone_phase(
    state: Any,
    *,
    touched: Optional[bool] = None,
    reference: float = 0.0,
    motd_pct: float = 0.0,
    extended_pct: float = 0.0,
) -> ZonePhase:
    """``zone_phase`` of the Target Delta, price, band, BB Tolerance and zone test a stored ``ZoneState`` holds."""
    read = state_figures(state)
    return zone_phase(
        side_of(figure(read, "delta")),
        figure(read, "price"),
        figure(read, "upper"),
        figure(read, "lower"),
        figure(read, "tolerance_pct"),
        in_zone=read.get("in_zone") is True,
        touched=touched,
        reference=reference,
        motd_pct=motd_pct,
        extended_pct=extended_pct,
    )


def standing_reference(
    side: str,
    fold_tranches: Sequence[Any],
    stack_tranches: Sequence[Any],
    band: float,
    motd_pct: float,
    extended_pct: float,
) -> float:
    """The standing tranche price whose MOTD + BBEx price comes first on ``side``'s way to ``band``; 0.0 with none."""
    if side == FOLD_SIDE:
        prices = [
            figure(one, "ref")
            for one in fold_tranches
            if isinstance(one, dict)
            and not is_shadow(one)
            and units_at_scrum(one) > 0.0
        ]
    elif side == SCRUM_SIDE:
        prices = [
            rung_floor_ref(one)
            for one in stack_tranches
            if isinstance(one, dict) and rung_is_pending(one) and not is_shadow(one)
        ]
    else:
        return 0.0
    marks = [
        (motd_mark(side, price, band, motd_pct, extended_pct)[0], price)
        for price in prices
        if price > 0.0
    ]
    if not marks:
        return 0.0
    first = max(marks) if side == FOLD_SIDE else min(marks)
    return first[1]


def bot_zone_phase(bot: Any) -> ZonePhase:
    """``state_zone_phase`` of a Live bot's last read, with its band touch, its standing tranches and its distance settings."""
    state = getattr(bot, "zone_state", None)
    read = state_figures(state)
    side = side_of(figure(read, "delta"))
    touch = getattr(bot, "_band_touch_now", None)
    touched = (
        None if touch is None else bool(side) and getattr(touch, "side", "") == side
    )
    upper, lower = figure(read, "upper"), figure(read, "lower")
    try:
        distance = bot.opposing_distance_settings()
        motd_pct = distance.distance_pct()
        extended_pct = distance.distance_pct(upper, lower, (upper + lower) / 2.0)
    except (AttributeError, DistanceSettingUnreadable, ValueError):
        return state_zone_phase(state, touched=touched)
    reference = standing_reference(
        side,
        getattr(bot, "_fold_tranches", None) or [],
        getattr(bot, "_stack_tranches", None) or [],
        upper if side == SCRUM_SIDE else lower,
        motd_pct,
        extended_pct,
    )
    return state_zone_phase(
        state,
        touched=touched,
        reference=reference,
        motd_pct=motd_pct,
        extended_pct=extended_pct,
    )
