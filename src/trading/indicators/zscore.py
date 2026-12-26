"""Z-Score Predictive Zones of price against its own N-period mean.

``ZScoreIndicator.lines`` answers one ``ZScoreBar`` per candle;
``ZScoreIndicator.compute`` reads the last two into the Signal.
``ChartTurns`` holds the turns one chart remembers from read to read.
"""

from __future__ import annotations

import math
from typing import NamedTuple, Optional, Sequence

from .types import (
    SignalDirection,
    Signal,
)
from .helpers import (
    _window_has_no_range,
)

ZSCORE_LENGTH = 144
VWMA_LENGTH = 20
LOOKBACK_DEPTH = 25
REVERSAL_THRESHOLD = 1.5
PIVOT_BARS = 1

#: One turn: its candle's timestamp and the smoothed z it turned at.
Turn = tuple[float, float]


class ZScoreBar(NamedTuple):
    """One candle's Z-Score reading: the smoothed score, the two projected
    prices, and the window and reversal figures they came from."""

    z: float
    resistance_price: float
    support_price: float
    sma: float
    std: float
    z_raw: float
    target_z_high: float
    target_z_low: float
    peaks_held: int
    troughs_held: int
    z_volume_weighted: bool


#: One entry per candle, ``None`` before ``period`` bars and on a window
#: with no range.
_Line = list[Optional[ZScoreBar]]


def _window_zscore(closes: list, close: float) -> Optional[tuple]:
    """Mean, deviation and ``(close - mean) / deviation`` over ``closes``.

    ``None`` when ``closes`` has no range, so no caller divides by it.
    """
    if _window_has_no_range(closes):
        return None
    count = len(closes)
    mean = sum(closes) / count
    deviation = (sum((c - mean) ** 2 for c in closes) / count) ** 0.5
    return mean, deviation, (close - mean) / deviation


def _vwma(values: list, volumes: list, period: int) -> Optional[float]:
    """Mean of the last ``period`` ``values``, each weighted by its volume.

    ``None`` under ``period`` values, with no volume to weight by, or with a volume of None.
    """
    if len(values) < period:
        return None
    weighted = 0.0
    volume = 0.0
    for value, size in zip(values[-period:], volumes[-period:]):
        if size is None:
            return None
        weighted += value * size
        volume += size
    if volume <= 0.0:
        return None
    return weighted / volume


def _newest(turns: Sequence[Turn], depth: int) -> tuple[Turn, ...]:
    """The newest ``depth`` of ``turns`` by timestamp, oldest first, the first ``Turn`` at each timestamp kept."""
    if depth <= 0:
        return ()
    held: dict[float, float] = {}
    for at, z in turns:
        held.setdefault(at, z)
    return tuple(sorted(held.items()))[-depth:]


def _saved_turns(rows: object, depth: int) -> tuple[Turn, ...]:
    """``_newest`` of the ``[timestamp, z]`` lists in ``rows`` whose two values are finite numbers."""
    kept = [
        (float(row[0]), float(row[1]))
        for row in (rows if isinstance(rows, list) else ())
        if isinstance(row, list)
        and len(row) == 2
        and all(type(one) in (int, float) and math.isfinite(one) for one in row)
    ]
    return _newest(kept, depth)


class SettledTurns(NamedTuple):
    """The timestamps one read judged with every neighbour older than its ``newest`` candle, and the turns among them."""

    judged: frozenset
    peaks: tuple
    troughs: tuple
    newest: float


class ChartTurns:
    """The newest ``depth`` ``peaks`` and ``troughs`` of one chart's smoothed score, oldest first, and ``judged_to``, the newest judged candle's timestamp."""

    def __init__(
        self,
        peaks: Sequence[Turn] = (),
        troughs: Sequence[Turn] = (),
        depth: int = LOOKBACK_DEPTH,
        judged_to: Optional[float] = None,
    ) -> None:
        self.depth = depth
        self.peaks = _newest(peaks, depth)
        self.troughs = _newest(troughs, depth)
        newest = max((at for at, _z in self.peaks + self.troughs), default=-math.inf)
        self.judged_to = newest if judged_to is None else max(judged_to, newest)

    def copy(self) -> ChartTurns:
        """A ``ChartTurns`` holding these ``peaks``, ``troughs`` and ``judged_to``, for a read that keeps none."""
        return ChartTurns(self.peaks, self.troughs, self.depth, self.judged_to)

    def saved(self) -> dict:
        """``peaks`` and ``troughs`` as ``[timestamp, z]`` lists, and a finite ``judged_to``, the shape ``from_saved`` reads."""
        held: dict = {
            "peaks": [list(turn) for turn in self.peaks],
            "troughs": [list(turn) for turn in self.troughs],
        }
        if math.isfinite(self.judged_to):
            held["judged_to"] = self.judged_to
        return held

    @classmethod
    def from_saved(cls, saved: object, depth: int = LOOKBACK_DEPTH) -> ChartTurns:
        """The ``ChartTurns`` a ``saved`` dict holds, less what ``_saved_turns`` refuses and any ``judged_to`` that is not finite."""
        held = saved if isinstance(saved, dict) else {}
        stamp = held.get("judged_to")
        return cls(
            _saved_turns(held.get("peaks"), depth),
            _saved_turns(held.get("troughs"), depth),
            depth,
            (
                float(stamp)
                if type(stamp) in (int, float) and math.isfinite(stamp)
                else None
            ),
        )

    def join(self, other: ChartTurns) -> None:
        """Hold the newest ``depth`` of these turns and ``other``'s, a timestamp held here kept, and the later ``judged_to``."""
        self.peaks = _newest(self.peaks + other.peaks, self.depth)
        self.troughs = _newest(self.troughs + other.troughs, self.depth)
        self.judged_to = max(self.judged_to, other.judged_to)

    def take(self, read: SettledTurns) -> None:
        """Hold the newest ``depth`` of ``read``'s turns and ``_unjudged`` of those held; ``judged_to`` reaches ``read.judged``."""
        self.peaks = _newest(_unjudged(self.peaks, read) + read.peaks, self.depth)
        self.troughs = _newest(_unjudged(self.troughs, read) + read.troughs, self.depth)
        self.judged_to = max(self.judged_to, max(read.judged, default=-math.inf))

    def unread(
        self, first_ms: float, frame_ms: float, lead: int
    ) -> Optional[tuple[float, float]]:
        """Timestamps from ``lead`` candles before the one after ``judged_to`` to ``first_ms``, or None when ``first_ms`` is no later."""
        if not (
            math.isfinite(self.judged_to) and math.isfinite(first_ms) and frame_ms > 0
        ):
            return None
        since = self.judged_to + frame_ms * (1 - lead)
        return (since, first_ms) if since < first_ms else None


def _unjudged(turns: tuple, read: SettledTurns) -> tuple:
    """The ``turns`` at no timestamp ``read`` judged, each older than ``read.newest``."""
    return tuple(
        turn for turn in turns if turn[0] not in read.judged and turn[0] < read.newest
    )


#: Every Live read's ``ChartTurns``, by ``(venue, symbol, timeframe)``.
_LIVE_TURNS: dict[tuple[str, str, str], ChartTurns] = {}


def chart_turns(venue: str, symbol: str, timeframe: str) -> ChartTurns:
    """The ``ChartTurns`` every Live read of ``symbol`` on ``venue`` at ``timeframe`` joins."""
    key = (str(venue), str(symbol), str(timeframe))
    from ...core.sim_run import current_run

    run = current_run()
    if run is not None:
        return run.chart_turns.setdefault(key, ChartTurns())
    held = _LIVE_TURNS.get(key)
    if held is None:
        held = _LIVE_TURNS.setdefault(key, ChartTurns())
    return held


def saved_market_turns(venue: str, symbol: str) -> dict:
    """``ChartTurns.saved`` of each timeframe ``chart_turns`` holds a finite ``judged_to`` for, on ``venue`` and ``symbol``."""
    from ...core.sim_run import current_run

    run = current_run()
    if run is not None:
        return {
            timeframe: turns.saved()
            for (held_venue, held_symbol, timeframe), turns in list(
                run.chart_turns.items()
            )
            if held_venue == str(venue)
            and held_symbol == str(symbol)
            and math.isfinite(turns.judged_to)
        }
    return {
        timeframe: turns.saved()
        for (held_venue, held_symbol, timeframe), turns in list(_LIVE_TURNS.items())
        if held_venue == str(venue)
        and held_symbol == str(symbol)
        and math.isfinite(turns.judged_to)
    }


def restore_market_turns(venue: str, symbol: str, saved: object) -> None:
    """``ChartTurns.join`` each timeframe ``saved`` names into ``chart_turns`` of ``venue`` and ``symbol``."""
    for timeframe, held in saved.items() if isinstance(saved, dict) else ():
        chart_turns(venue, symbol, str(timeframe)).join(ChartTurns.from_saved(held))


class _ReversalLevels:
    """The ``peaks`` and ``troughs`` of a z ``series``, each at its candle's
    timestamp, judged as ``push`` grows it beside the ``remembered`` turns.

    A peak is above the ``bars`` readings each side and at or past
    ``threshold``; a trough is below them and at or past ``-threshold``;
    a window holding a None reading is not judged.
    """

    def __init__(
        self,
        bars: int,
        threshold: float,
        depth: int,
        remembered: Optional[ChartTurns],
    ):
        self.bars = bars
        self.threshold = threshold
        self.depth = depth
        self.remembered = remembered if remembered is not None else ChartTurns()
        self.series: list = []
        self.stamps: list = []
        self.judged: dict = {}
        self.horizon = -math.inf
        self.peaks: list = []
        self.troughs: list = []

    def push(self, value: Optional[float], stamp: float) -> None:
        """Append ``value`` at candle ``stamp``, then judge the reading ``bars`` behind it."""
        series = self.series
        series.append(value)
        self.stamps.append(stamp)
        bars = self.bars
        i = len(series) - 1 - bars
        self.horizon = self.stamps[max(i, 0)]
        if i < bars or None in series[i - bars : i + 1 + bars]:
            return
        judged = series[i]
        at = self.stamps[i]
        self.judged[at] = stamp
        neighbours = series[i - bars : i] + series[i + 1 : i + 1 + bars]
        if judged >= self.threshold and all(judged > other for other in neighbours):
            self.peaks.append((at, judged))
        elif judged <= -self.threshold and all(judged < other for other in neighbours):
            self.troughs.append((at, judged))

    def held(self, found: list, remembered: tuple) -> tuple[Turn, ...]:
        """The newest ``depth`` of ``found`` and the ``remembered`` turns to ``horizon`` that ``judged`` lacks."""
        kept = [
            turn
            for turn in remembered
            if turn[0] <= self.horizon and turn[0] not in self.judged
        ]
        return _newest(kept + found[-self.depth :], self.depth)

    def levels(self) -> tuple:
        """Mean of the ``held`` peaks and troughs, and how many each held."""
        held_peaks = [z for _at, z in self.held(self.peaks, self.remembered.peaks)]
        held_troughs = [
            z for _at, z in self.held(self.troughs, self.remembered.troughs)
        ]
        return (
            sum(held_peaks) / len(held_peaks) if held_peaks else None,
            sum(held_troughs) / len(held_troughs) if held_troughs else None,
            len(held_peaks),
            len(held_troughs),
        )

    def settled(self, newest: float) -> SettledTurns:
        """The ``SettledTurns`` of the readings judged with every neighbour older than ``newest``."""
        judged = frozenset(at for at, right in self.judged.items() if right < newest)
        return SettledTurns(
            judged,
            tuple(turn for turn in self.peaks if turn[0] in judged),
            tuple(turn for turn in self.troughs if turn[0] in judged),
            newest,
        )


class ZScoreIndicator:
    """Z-Score Predictive Zones of the close against its own ``period`` mean.

    ``lines`` smooths ``z`` with ``_vwma``, averages the last
    ``lookback_depth`` turns of the smoothed ``z`` past ``reversal_threshold``
    into ``target_z_high`` and ``target_z_low``, and projects each back to
    ``resistance_price`` and ``support_price``; ``compute`` votes on the
    close against those two prices.
    """

    reads_history = True
    remembers_turns = True

    def __init__(
        self,
        period: int = ZSCORE_LENGTH,
        weight: float = 1.0,
        smoothing_period: int = VWMA_LENGTH,
        lookback_depth: int = LOOKBACK_DEPTH,
        reversal_threshold: float = REVERSAL_THRESHOLD,
        pivot_bars: int = PIVOT_BARS,
    ):
        self.period = period
        self.weight = weight
        self.smoothing_period = smoothing_period
        self.lookback_depth = lookback_depth
        self.reversal_threshold = reversal_threshold
        self.pivot_bars = pivot_bars

    @property
    def first_judged_bar(self) -> int:
        """Position, from 0, of the first candle of a read that ``_ReversalLevels`` can judge."""
        return self.period - 1 + self.smoothing_period - 1 + self.pivot_bars

    def settled_turns(self, candles: list) -> SettledTurns:
        """The ``SettledTurns`` one read of ``candles`` finds, keeping nothing."""
        return self._read(candles, None)[1]

    def _abstain(self, timeframe: str) -> Signal:
        """The Signal ``compute`` returns with no z it can divide for."""
        return Signal(
            "zscore",
            timeframe,
            SignalDirection.NEUTRAL,
            0.0,
            self.weight,
            abstained=True,
        )

    def lines(self, candles: list, turns: Optional[ChartTurns] = None) -> _Line:
        """One ``ZScoreBar`` per candle, for a chart to draw the score and its algo point.

        Each bar's ``z_raw`` is ``_window_zscore`` over the ``period`` closes
        ending there, ``z`` is ``_vwma`` over the last ``smoothing_period``
        readings, and ``resistance_price`` and ``support_price`` project
        ``_ReversalLevels`` of ``z`` back through that bar's ``sma`` and ``std``,
        from the turns ``candles`` holds to that bar and the ``turns`` before them.
        """
        return self._read(candles, turns)[0]

    def _read(
        self, candles: list, turns: Optional[ChartTurns]
    ) -> tuple[_Line, SettledTurns]:
        """``lines`` of ``candles`` beside ``turns``, and the ``SettledTurns`` of the read."""
        closes = [c.close for c in candles]
        end = len(candles)
        out: _Line = [None] * end

        # `_window_zscore` reads the closes the venue sent, so a halted
        # window answers None instead of rounding `deviation` to ULPs.
        z_series: list = []
        z_volumes: list = []
        reversals = _ReversalLevels(
            self.pivot_bars, self.reversal_threshold, self.lookback_depth, turns
        )
        for i in range(self.period - 1, end):
            found = _window_zscore(closes[i - self.period + 1 : i + 1], closes[i])
            if found is None:
                continue
            sma, std, z_raw = found
            z_series.append(z_raw)
            z_volumes.append(
                candles[i].volume
                if getattr(candles[i], "volume_reported", True)
                else None
            )

            # With `_vwma` None, `z` is `z_raw`, `z_volume_weighted` says so,
            # and `reversals` judges no turn on that reading.
            smoothed = _vwma(z_series, z_volumes, self.smoothing_period)
            z = z_raw if smoothed is None else smoothed
            reversals.push(smoothed, candles[i].timestamp)

            peak_z, trough_z, peaks_held, troughs_held = reversals.levels()
            target_z_high = self.reversal_threshold if peak_z is None else peak_z
            target_z_low = -self.reversal_threshold if trough_z is None else trough_z
            out[i] = ZScoreBar(
                z=z,
                resistance_price=sma + target_z_high * std,
                support_price=sma + target_z_low * std,
                sma=sma,
                std=std,
                z_raw=z_raw,
                target_z_high=target_z_high,
                target_z_low=target_z_low,
                peaks_held=peaks_held,
                troughs_held=troughs_held,
                z_volume_weighted=smoothed is not None,
            )
        newest = candles[-1].timestamp if candles else -math.inf
        return out, reversals.settled(newest)

    def compute(
        self, candles: list, timeframe: str = "1h", turns: Optional[ChartTurns] = None
    ) -> Signal:
        if len(candles) < self.period + 1:
            return self._abstain(timeframe)

        bars, read = self._read(candles, turns)
        if turns is not None:
            turns.take(read)
        last = bars[-1]
        if last is None:
            return self._abstain(timeframe)

        end = len(candles)
        sma, std, z_raw = last.sma, last.std, last.z_raw
        z = last.z
        z_volume_weighted = last.z_volume_weighted

        # A previous window with no range leaves `z_prev` at `z`, which
        # holds `z_reverting` False.
        z_prev = z
        if end >= self.period + 2 and bars[-2] is not None:
            z_prev = bars[-2].z

        z_reverting = (z > 0 and z < z_prev) or (z < 0 and z > z_prev)

        peaks_held = last.peaks_held
        troughs_held = last.troughs_held
        target_z_high = last.target_z_high
        target_z_low = last.target_z_low

        resistance_price = last.resistance_price
        support_price = last.support_price

        # `z_raw` is the close's own score, so `z_raw > target_z_high` is the
        # close past `resistance_price`.
        in_resistance = z_raw > target_z_high
        in_support = z_raw < target_z_low
        past_threshold_high = z_raw > self.reversal_threshold
        past_threshold_low = z_raw < -self.reversal_threshold

        extreme_high = z > 3.0
        strong_high = z > 2.0
        mild_high = z > 1.5
        extreme_low = z < -3.0
        strong_low = z < -2.0
        mild_low = z < -1.5

        if in_resistance:
            direction = SignalDirection.BEARISH
            confidence = max(0.0, min(1.0, (z_raw - target_z_high) / 2.0 + 0.5))
        elif in_support:
            direction = SignalDirection.BULLISH
            confidence = max(0.0, min(1.0, (target_z_low - z_raw) / 2.0 + 0.5))
        elif past_threshold_high:
            direction = SignalDirection.BEARISH
            confidence = 0.25
        elif past_threshold_low:
            direction = SignalDirection.BULLISH
            confidence = 0.25
        else:
            direction = SignalDirection.NEUTRAL
            confidence = 0.0

        return Signal(
            indicator="zscore",
            timeframe=timeframe,
            direction=direction,
            confidence=confidence,
            weight=self.weight,
            details={
                "z": z,
                "z_prev": z_prev,
                "sma": sma,
                "std": std,
                "extreme_high": extreme_high,
                "strong_high": strong_high,
                "mild_high": mild_high,
                "extreme_low": extreme_low,
                "strong_low": strong_low,
                "mild_low": mild_low,
                "z_reverting": z_reverting,
                "z_raw": z_raw,
                "z_volume_weighted": z_volume_weighted,
                "target_z_high": target_z_high,
                "target_z_low": target_z_low,
                "resistance_price": resistance_price,
                "support_price": support_price,
                "peaks_held": peaks_held,
                "troughs_held": troughs_held,
                "in_resistance": in_resistance,
                "in_support": in_support,
            },
        )
