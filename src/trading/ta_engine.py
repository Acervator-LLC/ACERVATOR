"""The TA VotingEngine, and the front door of the indicator package.

Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights
reserved.

The indicators live one per module under ``src/trading/indicators/``. This
module holds their consumer, the VotingEngine, and re-exports the package so
every existing ``ta_engine`` import path still resolves.

Indicator formulae are published. No voter imports another voter: the only two
imports that cross are in ``bb_proximity`` and ``landing_strip``, each reading
``compute_heikin_ashi``.

Indicators, one module each under ``src/trading/indicators/``:
  1. Bollinger Bands — price position within bands, squeeze detection
  2. Vortex Indicator — VI+ / VI- crossovers for trend direction
  3. MACD — histogram direction, signal crossovers, divergence
  4. Stochastic RSI — overbought/oversold with K/D crossovers
  5. Ichimoku Cloud — Tenkan/Kijun cross, price vs cloud, future cloud
  6. Volume — OBV trend, volume spikes, accumulation/distribution
  7. Slingshot Indicator — momentum reversal detection via band breaks
  8. ADX / DMI — trend strength
  9. Supertrend — ATR trailing trend flip
 10. Z-Score — statistical extremity over a longer window than BB
 11. Kaufman Efficiency Ratio — market-quality regime classifier
 12. RSI — classical Wilder overbought / oversold with divergence
 13. ATR — volatility, an absolute measure
 14. FVG — fair-value-gap structural imbalance zones
 15. Heikin Ashi — the candle transform the Landing Strips read
 16. MACD taper — histogram deceleration and the wedge
 17. Landing Strip v1 — HA consolidation at a band extreme
 18. Landing Strip v2 — three-layer tightening
 19. Wyckoff Spring, W-Bottom, M-Top — structural detectors

Each voting indicator produces a Signal with:
  - direction: bullish (+1) / bearish (-1) / neutral (0)
  - confidence: 0.0 to 1.0
  - weight: configurable per-indicator importance

The VotingEngine aggregates those signals across indicators and timeframes
into a consensus. It computes no indicator maths itself: it calls each
indicator, turns each colour-change reversal through ``colour_turn_signals``,
and adds up the votes.
"""

from __future__ import annotations

import logging
import math
import time
from collections.abc import Sequence
from dataclasses import replace
from typing import Optional

from ..core.signal_contract import DIGEST_MIN_INTERVAL, TA_RAW_PREFIX

# Re-exported rather than moved, so the split into one module each changed no caller.
from .indicators.adx import ADXIndicator
from .indicators.atr import ATRIndicator
from .indicators.bb_proximity import BBProximityResult, detect_bb_proximity
from .indicators.bollinger import BollingerBands
from .indicators.fvg import (
    FVG_BEAR_BOOST,
    FVG_BULL_BOOST,
    FVG_LOOKBACK,
    FVG_PROXIMITY_PCT,
    FVGIndicator,
)
from .indicators.heikin_ashi import HACandle, compute_heikin_ashi
from .indicators.helpers import (
    _ema,
    _sma,
    _sma_tail,
    _stdev,
    _stdev_tail,
    _true_range,
    _window_has_no_range,
)
from .indicators.ichimoku import IchimokuCloud
from .indicators.kaufman_er import KaufmanERIndicator
from .indicators.landing_strip import TighteningResult, detect_landing_strip_v2
from .indicators.m_top import detect_m_top
from .indicators.macd import MACD
from .indicators.macd_taper import detect_macd_taper
from .indicators.rsi import RSIIndicator
from .indicators.slingshot import SlingshotIndicator
from .indicators.spring import detect_volume_confirmed_spring
from .indicators.stochastic_rsi import StochasticRSI
from .indicators.supertrend import SupertrendIndicator
from .indicators.types import (
    HA_BODY_PCT_UNIT,
    NO_SHRINK_RATIO,
    PERCENT_PER_RATIO_UNIT,
    VOLUME_SPIKE_PCT,
    Candle,
    CandleDomainError,
    Signal,
    SignalDirection,
    VotingSummary,
    candles_from_raw,
)
from .indicators.volume import VolumeAnalysis
from .indicators.vortex import (
    VX_CEILING,
    VX_CEILING_PCT,
    VX_FLOOR,
    VX_FLOOR_PCT,
    VortexIndicator,
)
from .indicators.w_bottom import detect_w_bottom
from .indicators.zscore import ChartTurns, ZScoreIndicator

__all__ = [
    "_ema",
    "_sma",
    "_sma_tail",
    "_stdev",
    "_stdev_tail",
    "_true_range",
    "_window_has_no_range",
    "ADXIndicator",
    "ATRIndicator",
    "BBProximityResult",
    "BollingerBands",
    "Candle",
    "CandleDomainError",
    "ChartTurns",
    "DEFAULT_WEIGHTS",
    "FVGIndicator",
    "FVG_BEAR_BOOST",
    "FVG_BULL_BOOST",
    "FVG_LOOKBACK",
    "FVG_PROXIMITY_PCT",
    "HACandle",
    "HA_BODY_PCT_UNIT",
    "INDICATOR_CLASSES",
    "IchimokuCloud",
    "KaufmanERIndicator",
    "MACD",
    "MIN_CANDLES_FOR_TA",
    "NEW_BOT_WEIGHT",
    "NO_SHRINK_RATIO",
    "PERCENT_PER_RATIO_UNIT",
    "RSIIndicator",
    "Signal",
    "SignalDirection",
    "SlingshotIndicator",
    "StochasticRSI",
    "SupertrendIndicator",
    "TA_RAW_PREFIX",
    "TighteningResult",
    "VOLUME_SPIKE_PCT",
    "VX_CEILING",
    "VX_CEILING_PCT",
    "VX_FLOOR",
    "VX_FLOOR_PCT",
    "VolumeAnalysis",
    "VortexIndicator",
    "VotingEngine",
    "VotingSummary",
    "ZScoreIndicator",
    "analyze",
    "candles_from_raw",
    "compute_heikin_ashi",
    "detect_bb_proximity",
    "detect_landing_strip_v2",
    "detect_m_top",
    "detect_macd_taper",
    "detect_volume_confirmed_spring",
    "detect_w_bottom",
    "new_bot_weights",
    "three_agree",
    "three_indicator_floor",
    "two_indicator_ceiling",
    "vote_sides",
    "weights_away_from_default",
    "weights_from_settings",
    "weights_in_force",
]


logger = logging.getLogger("acervator.ta_engine")


#: The candles ``VotingEngine.compute_all`` needs before any indicator votes.
MIN_CANDLES_FOR_TA = 30


DEFAULT_WEIGHTS = {
    "bollinger_bands": 1.0,
    "vortex": 0.9,
    "macd": 1.2,
    "stochastic_rsi": 1.0,
    "ichimoku": 1.1,
    "volume": 0.8,
    "slingshot": 1.0,
    "adx": 1.0,
    "kaufman_er": 1.0,  # Perry Kaufman Efficiency Ratio (regime classifier)
    "supertrend": 1.0,  # Olivier Seban ATR-trailing trend (reactive flip)
    "zscore": 0.9,  # Statistical extremity over a longer window than BB
    # Both are built on Wilder's RSI, so this vote overlaps stochastic_rsi.
    "rsi": 0.8,
}

#: The weight each of the twelve ``DEFAULT_WEIGHTS`` indicators holds on a new bot.
NEW_BOT_WEIGHT = 0.0


def new_bot_weights() -> dict[str, float]:
    """The twelve weights a new bot votes at, ``NEW_BOT_WEIGHT`` under each name."""
    return dict.fromkeys(DEFAULT_WEIGHTS, NEW_BOT_WEIGHT)


# Keyed by the DEFAULT_WEIGHTS name, so _create_indicators needs no second list
# of figures and KeyErrors on a weight name that has no indicator.
INDICATOR_CLASSES: dict[str, type] = {
    "bollinger_bands": BollingerBands,
    "vortex": VortexIndicator,
    "macd": MACD,
    "stochastic_rsi": StochasticRSI,
    "ichimoku": IchimokuCloud,
    "volume": VolumeAnalysis,
    "slingshot": SlingshotIndicator,
    "adx": ADXIndicator,
    "kaufman_er": KaufmanERIndicator,
    "supertrend": SupertrendIndicator,
    "zscore": ZScoreIndicator,
    "rsi": RSIIndicator,
}


def weights_from_settings(stored: Optional[dict]) -> dict[str, float]:
    """The twelve voting weights, with every figure ``stored`` carries over them.

    ``stored`` is the ``ta_indicator_weights`` mapping the settings file holds.
    A name DEFAULT_WEIGHTS does not declare, and a figure that is not a finite
    number, are both dropped with a warning rather than reaching an indicator.
    """
    found = dict(DEFAULT_WEIGHTS)
    for name, figure in (stored or {}).items():
        if name not in found:
            logger.warning("ta weight %r is not an indicator; ignored", name)
            continue
        try:
            number = float(figure)
        except (TypeError, ValueError):
            logger.warning(
                "ta weight %s=%r is not a number; default kept", name, figure
            )
            continue
        if not math.isfinite(number) or number < 0.0:
            logger.warning(
                "ta weight %s=%r is out of range; default kept", name, figure
            )
            continue
        found[name] = number
    return found


def weights_in_force() -> dict[str, float]:
    """``weights_from_settings`` over the ``ta_indicator_weights`` the
    ``SettingsManager`` holds.

    This is the mapping ``main`` hands every bot at launch, so a reconstruction
    calling it votes at the same figures the bot voted at. A settings file that
    will not read answers ``DEFAULT_WEIGHTS`` and warns.
    """
    try:
        from ..core.settings import SettingsManager

        stored = SettingsManager().get("ta_indicator_weights", {})
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "ta weights unread from the settings file (%s: %s); the twelve "
            "built-in figures stand",
            type(exc).__name__,
            exc,
        )
        return DEFAULT_WEIGHTS.copy()
    return weights_from_settings(stored)


def weights_away_from_default(weights: Optional[dict] = None) -> int:
    """How many of the twelve ``weights`` carry a figure ``DEFAULT_WEIGHTS``
    does not."""
    held = weights_in_force() if weights is None else dict(weights)
    return sum(
        1
        for name, default in DEFAULT_WEIGHTS.items()
        if float(held.get(name, default)) != float(default)
    )


class _TAInstrumentationOff(Exception):
    """Raised to skip the emitter block when no sink is installed."""


TA_EMIT_EVERY = DIGEST_MIN_INTERVAL
"""Seconds between admitted records from one emitter name on one market.

This engine's two emitters are the loudest writers on the signal ladder: the
first fires once per `compute_all`, the second once per indicator per
`compute_all`. The window is the digest ladder's own admission window,
imported rather than copied, so both ladders thin this writer at one rhythm
and `always_on_stale_after` reads the throttled pin against it. A suppressed
observation is folded into the next admitted record's `count`, and `emit`
never suppresses a failing check.
"""


class VotingEngine:
    """Aggregates signals from all indicators into a consensus vote.

    Weighted voting: each indicator's contribution is scaled by its weight
    times its confidence, and the consensus is the absolute weighted mean of
    those contributions over the voters that did not abstain.

    ``confidence_threshold`` is held for callers to read; this class does not
    apply it. Nothing here filters or suppresses a consensus below it.

    Multi-timeframe: ``aggregate_multi_timeframe`` combines summaries from
    several timeframes, weighting higher timeframes more heavily.
    """

    def __init__(
        self,
        confidence_threshold: float = 0.3,
        weights: Optional[dict[str, float]] = None,
    ) -> None:
        self.confidence_threshold = confidence_threshold
        self.weights = weights or DEFAULT_WEIGHTS.copy()
        self._indicators = self._create_indicators()

    def _create_indicators(self) -> list:
        """One indicator per DEFAULT_WEIGHTS key, in that order, at its weight.

        An absent key falls back to the DEFAULT_WEIGHTS figure, so this method
        holds no second copy of the twelve.
        """
        return [
            INDICATOR_CLASSES[name](weight=self.weights.get(name, default))
            for name, default in DEFAULT_WEIGHTS.items()
        ]

    def set_weights(self, weights: Optional[dict[str, float]] = None) -> None:
        """Take a new set of weights and rebuild the indicators on them.

        ``_create_indicators`` reads ``self.weights`` once, so assigning that
        mapping alone reaches no indicator. Callers that push a weight into a
        voter already running come through here. ``None`` restores
        ``DEFAULT_WEIGHTS``.
        """
        self.weights = dict(weights) if weights else DEFAULT_WEIGHTS.copy()
        self._indicators = self._create_indicators()

    @property
    def indicator_weights(self) -> list[float]:
        """The weight each indicator ``_create_indicators`` built votes at."""
        return [indicator.weight for indicator in self._indicators]

    def compute_all(
        self,
        candles: list[Candle],
        timeframe: str = "1h",
        symbol: Optional[str] = None,
        history: Optional[list[Candle]] = None,
        turns: Optional[ChartTurns] = None,
    ) -> VotingSummary:
        """Run each indicator on *candles*, one whose ``reads_history`` is True on *history* when given, and aggregate into a VotingSummary.

        One whose ``remembers_turns`` is True also reads and keeps *turns*.
        Every indicator abstains rather than raising when its candles are too
        short for its own formula, so a short tape returns a summary with no
        voters instead of an error.
        """
        # time.monotonic(), not a wall clock, because a wall clock can step backwards.
        _dur_t0 = time.monotonic()
        signals: list[Signal] = []
        for ind in self._indicators:
            reads_history = history is not None and getattr(ind, "reads_history", False)
            held = history if reads_history else candles
            if getattr(ind, "remembers_turns", False):
                sig = ind.compute(held, timeframe, turns)
            else:
                sig = ind.compute(held, timeframe)
            signals.append(sig)
        _dur_elapsed = time.monotonic() - _dur_t0

        # `window` records the input length, so a value can be recomputed
        # from the same candles.
        try:
            from src.core.signal_contract import emit as _ta_emit
            from src.core.signal_contract import get_sink as _ta_sink

            if _ta_sink() is None:
                # This runs on every candle of every live bot.
                raise _TAInstrumentationOff
            # `instance` keys the throttle per market and timeframe, so one market's
            # reading never suppresses another's.
            _window_key = f"{symbol or ''}|{timeframe}"
            _ta_emit(
                "ta.07.003.postcondition.computed",
                actual=len(signals),
                expected=len(self._indicators),
                duration=_dur_elapsed,
                context={"timeframe": timeframe, "window": len(candles)},
                every=TA_EMIT_EVERY,
                instance=_window_key,
            )

            # `Signal.details` carries each indicator's own internals,
            # recorded one row each.
            _last_ts = None
            if candles:
                # int, not float: a float ms epoch needs a cast to join
                # against tablet ints.
                _raw_ts = getattr(candles[-1], "timestamp", None)
                if _raw_ts is not None:
                    try:
                        _last_ts = int(_raw_ts)
                    except (TypeError, ValueError):
                        _last_ts = None
            from src.trading import ta_invariants as _ta_inv

            for _sig in signals:
                _details = dict(_sig.details or {})
                # `check` returns (None, None) when no bound applies, and never raises.
                _ok, _rule = _ta_inv.check(_sig.indicator, _details)
                _ta_emit(
                    f"{TA_RAW_PREFIX}{_sig.indicator}",
                    actual=_details,
                    expected=_rule,
                    ok=_ok,
                    context={
                        "timeframe": timeframe,
                        "window": len(candles),
                        # candle_ts alone does not say which tablet the
                        # value came from.
                        "symbol": symbol,
                        "candle_ts": _last_ts,
                        "direction": _sig.direction.name,
                        "confidence": round(float(_sig.confidence), 6),
                        "weight": float(_sig.weight),
                    },
                    every=TA_EMIT_EVERY,
                    instance=_window_key,
                )
        except _TAInstrumentationOff:
            pass
        except Exception:  # noqa: BLE001,S110 - instrumentation is advisory
            pass

        from .vote_boost import colour_turn_signals

        return self._aggregate(colour_turn_signals(signals), timeframe)

    def aggregate_multi_timeframe(
        self,
        summaries: list[VotingSummary],
        timeframe_weights: Optional[dict[str, float]] = None,
    ) -> VotingSummary:
        """Combine VotingSummaries from multiple timeframes.

        Higher timeframes are weighted more heavily by default.
        """
        tf_weights = timeframe_weights or {
            "1m": 0.3,
            "5m": 0.5,
            "15m": 0.7,
            "30m": 0.85,
            "1h": 1.0,
            "2h": 1.1,
            "4h": 1.3,
            "6h": 1.35,
            "12h": 1.4,
            "1d": 1.5,
            "1w": 1.6,
        }

        all_signals: list[Signal] = []
        for summary in summaries:
            tf_w = tf_weights.get(summary.timeframe, 1.0)
            for sig in summary.signals:
                boosted = Signal(
                    indicator=sig.indicator,
                    timeframe=sig.timeframe,
                    direction=sig.direction,
                    confidence=sig.confidence,
                    weight=sig.weight * tf_w,
                    details=sig.details,
                    timestamp=sig.timestamp,
                    # `_aggregate` reads `abstained` off these rebuilt
                    # signals, not the originals.
                    abstained=sig.abstained,
                )
                all_signals.append(boosted)

        return self._aggregate(all_signals, "multi")

    @staticmethod
    def _aggregate(signals: list[Signal], timeframe: str) -> VotingSummary:
        """Compute voting totals from a list of signals."""
        bullish = 0
        bearish = 0
        neutral = 0
        bull_score = 0.0
        bear_score = 0.0

        for sig in signals:
            ws = sig.weighted_score
            if sig.direction == SignalDirection.BULLISH:
                bullish += 1
                bull_score += abs(ws)
            elif sig.direction == SignalDirection.BEARISH:
                bearish += 1
                bear_score += abs(ws)
            else:
                neutral += 1

        net = bull_score - bear_score

        # An abstention is NEUTRAL: it adds nothing to net and no weight to the divisor.
        voted_weight = sum(s.weight for s in signals if not s.abstained)
        consensus_conf = abs(net) / voted_weight if voted_weight > 0.0 else 0.0

        return VotingSummary(
            bullish_count=bullish,
            bearish_count=bearish,
            neutral_count=neutral,
            total_bullish_score=round(bull_score, 4),
            total_bearish_score=round(bear_score, 4),
            net_score=round(net, 4),
            consensus_confidence=round(min(1.0, consensus_conf), 4),
            signals=signals,
            timeframe=timeframe,
        )


def collate(signals: Sequence[Signal]) -> VotingSummary:
    """``VotingEngine._aggregate`` of ``signals`` with no timeframe, the tally ``vote_boost.read_zone`` reads."""
    return VotingEngine._aggregate(list(signals), "")


def two_indicator_ceiling(signals: Sequence[Signal]) -> float:
    """``VotingEngine._aggregate`` confidence when the two heaviest unabstained
    ``signals`` agree fully and the rest read nothing."""
    heaviest = sorted(
        (sig for sig in signals if not sig.abstained),
        key=lambda sig: sig.weight,
        reverse=True,
    )[:2]
    tally = [
        (
            replace(sig, direction=SignalDirection.BULLISH, confidence=1.0)
            if any(sig is one for one in heaviest)
            else replace(sig, direction=SignalDirection.NEUTRAL, confidence=0.0)
        )
        for sig in signals
    ]
    return VotingEngine._aggregate(tally, "").consensus_confidence


def three_agree(confidence: float, signals: Sequence[Signal]) -> bool:
    """True when ``confidence`` tops ``two_indicator_ceiling(signals)``, or no
    ``signals`` weight sits above zero."""
    if not any(sig.weight > 0.0 for sig in signals):
        return True
    return confidence > two_indicator_ceiling(signals)


def three_indicator_floor(floor: float, signals: Sequence[Signal]) -> float:
    """``floor``, or the next number above ``two_indicator_ceiling(signals)`` where
    that is higher."""
    return max(floor, math.nextafter(two_indicator_ceiling(signals), math.inf))


def vote_sides(
    direction: Optional[SignalDirection],
    confidence: float,
    scrum_floor: float,
    fold_floor: float,
    band: Optional[BBProximityResult],
    signals: Sequence[Signal],
) -> tuple[bool, bool]:
    """``(is_bullish, is_bearish)`` for ``direction`` at ``confidence`` against ``scrum_floor`` and ``fold_floor``; a ``band`` strip sets its side."""
    strip = band.landing_strip_side if band is not None and band.landing_strip else ""
    if strip and not three_agree(confidence, signals):
        strip = ""
    is_bullish = strip == "upper" or (
        direction in (SignalDirection.BULLISH, SignalDirection.NEUTRAL)
        and confidence >= scrum_floor
    )
    is_bearish = strip == "lower" or (
        direction in (SignalDirection.BEARISH, SignalDirection.NEUTRAL)
        and confidence >= fold_floor
    )
    return is_bullish, is_bearish


def analyze(
    candles_by_timeframe: dict[str, list[list[float]]],
    weights: Optional[dict[str, float]] = None,
) -> tuple[VotingSummary, dict[str, VotingSummary]]:
    """Run full TA analysis across multiple timeframes.

    Parameters
    ----------
    candles_by_timeframe : dict
        Maps timeframe string to OHLCV lists: {"1h": [[ts,O,H,L,C,V], ...], ...}
    weights : dict, optional
        Custom indicator weights.

    Returns
    -------
    (multi_summary, per_timeframe)
        Overall multi-timeframe consensus and per-timeframe summaries.

    """
    engine = VotingEngine(weights=weights)
    per_tf: dict[str, VotingSummary] = {}

    for tf, raw in candles_by_timeframe.items():
        candles = candles_from_raw(raw)
        per_tf[tf] = engine.compute_all(candles, tf)

    multi = engine.aggregate_multi_timeframe(list(per_tf.values()))
    return multi, per_tf
