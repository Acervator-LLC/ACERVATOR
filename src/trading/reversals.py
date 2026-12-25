"""The reversal detectors standing on a candle window, by name, for ``ReversalReleaseGate`` to read."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from .indicators.m_top import detect_m_top
from .indicators.spring import detect_volume_confirmed_spring
from .indicators.types import Candle
from .indicators.upthrust import detect_upthrust
from .indicators.w_bottom import detect_w_bottom

W_BOTTOM = "w_bottom"
M_TOP = "m_top"
SPRING = "spring"
UPTHRUST = "upthrust"

DETECTORS: dict[str, Callable[[Sequence[Candle]], bool]] = {
    W_BOTTOM: detect_w_bottom,
    M_TOP: detect_m_top,
    SPRING: detect_volume_confirmed_spring,
    UPTHRUST: detect_upthrust,
}


def standing_reversals(candles: Sequence[Candle]) -> frozenset[str]:
    """Each ``DETECTORS`` name whose pattern stands on ``candles``."""
    return frozenset(name for name, detect in DETECTORS.items() if detect(candles))
