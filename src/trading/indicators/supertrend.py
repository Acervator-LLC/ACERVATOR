"""Supertrend -- ATR trailing stop (Oliver Seban).

``SupertrendIndicator.lines`` builds Wilder's ATR from ``_true_range`` and
answers the sticky line and its side for every candle; ``compute`` reads
the last two entries into a ``Signal`` whose direction follows the band
the close last crossed.
"""

from __future__ import annotations

from decimal import Decimal

from .exact_quotes import exact_context, quoted, quoted_bars
from .types import (
    SignalDirection,
    Signal,
)
from .helpers import (
    _true_range,
)

#: One entry per candle, ``None`` before ``period`` bars.
_Line = list[float | None]
_Side = list[bool | None]

#: An exact value held as ``(numerator, denominator)``, the denominator above zero.
_Ratio = tuple[Decimal, Decimal]


def _below(left: _Ratio, right: _Ratio) -> bool:
    """True where ``left`` is under ``right``, by cross products in the caller's ``exact_context``."""
    return left[0] * right[1] < right[0] * left[1]


def _value(ratio: _Ratio) -> float:
    """``ratio`` as the nearest float."""
    top, top_under = ratio[0].as_integer_ratio()
    bottom, bottom_under = ratio[1].as_integer_ratio()
    return (top * bottom_under) / (top_under * bottom)


class SupertrendIndicator:
    """ATR trailing stop over one candle list, emitting a ``Signal``.

    THE PUBLISHED DEFINITION, Seban's Supertrend as StockCharts and
    TradingView reproduce it::

        basic upper = (high + low) / 2 + multiplier * ATR(period)
        basic lower = (high + low) / 2 - multiplier * ATR(period)
        final upper = basic upper if basic upper < prev final upper
                      or prev close > prev final upper, else prev final upper
        final lower = basic lower if basic lower > prev final lower
                      or prev close < prev final lower, else prev final lower

    The state is sticky: a bullish bar stays bullish while ``close`` holds
    at or above the final lower band, and a bearish bar turns bullish only
    when ``close`` exceeds the final upper band.
    """

    def __init__(self, period: int = 10, multiplier: float = 3.0, weight: float = 1.0):
        self.period = period
        self.multiplier = multiplier
        self.weight = weight

    def lines(self, candles: list) -> tuple[_Line, _Side, _Line]:
        """The Supertrend line, its side and the ATR under it, one entry per candle.

        The line is the final lower band on a bullish bar and the final
        upper band on a bearish bar, as the class docstring defines them;
        the side is True for bullish. Every entry is ``None`` before
        ``period`` bars, where no ATR has closed.
        """
        n = len(candles)
        line: _Line = [None] * n
        side: _Side = [None] * n
        atr_series: _Line = [None] * n
        if n < self.period + 1:
            return line, side, atr_series

        bars = quoted_bars(candles)
        reach = quoted(self.multiplier)
        with exact_context():
            # Wilder's ATR averages every True Range, bar 0 included.
            tr_list = _true_range(bars)
            # ``atr_total / scale`` is the ATR at candle ``i``, held exact.
            atr_total = sum(tr_list[: self.period], Decimal(0))
            scale = Decimal(self.period)
            upper: _Ratio = (Decimal(0), Decimal(1))
            lower: _Ratio = (Decimal(0), Decimal(1))
            bull = True
            for i in range(self.period, n):
                atr_total = atr_total * (self.period - 1) + tr_list[i] * scale
                scale *= self.period
                middle = (bars[i].high + bars[i].low) * scale
                spread = 2 * reach * atr_total
                basic_upper = (middle + spread, 2 * scale)
                basic_lower = (middle - spread, 2 * scale)
                prev_close = (bars[i - 1].close, Decimal(1))
                if _below(basic_upper, upper) or _below(upper, prev_close):
                    upper = basic_upper
                if _below(lower, basic_lower) or _below(prev_close, lower):
                    lower = basic_lower
                close = (bars[i].close, Decimal(1))
                bull = not _below(close, lower) if bull else _below(upper, close)
                line[i] = _value(lower if bull else upper)
                side[i] = bull
                atr_series[i] = _value((atr_total, scale))
        return line, side, atr_series

    def compute(self, candles: list, timeframe: str = "1h") -> Signal:
        n = len(candles)
        if n < self.period + 2:
            return Signal(
                "supertrend",
                timeframe,
                SignalDirection.NEUTRAL,
                0.0,
                self.weight,
                abstained=True,
            )

        line, side, atr_series = self.lines(candles)
        curr_atr = atr_series[-1]
        curr_bull = bool(side[-1])
        prev_bull = side[-2] if side[-2] is not None else curr_bull
        flip_bull = curr_bull and not prev_bull
        flip_bear = not curr_bull and prev_bull

        price = candles[-1].close
        st_line = line[-1]

        # The final lower band reaches zero once the ATR passes the midpoint over ``multiplier``.
        if st_line is None or st_line <= 0.0:
            return Signal(
                "supertrend",
                timeframe,
                SignalDirection.NEUTRAL,
                0.0,
                self.weight,
                abstained=True,
            )

        dist_pct = abs(price - st_line) / st_line

        near_line = dist_pct < 0.005

        confidence = 0.0
        if flip_bull or flip_bear:
            confidence = 0.85
        elif curr_bull:
            confidence = max(0.0, min(0.6, dist_pct * 5 + 0.2))
        else:
            confidence = max(0.0, min(0.6, dist_pct * 5 + 0.2))

        direction = SignalDirection.BULLISH if curr_bull else SignalDirection.BEARISH

        return Signal(
            indicator="supertrend",
            timeframe=timeframe,
            direction=direction,
            confidence=confidence,
            weight=self.weight,
            details={
                "bullish": curr_bull,
                "flip_bull": flip_bull,
                "flip_bear": flip_bear,
                "st_line": st_line,
                "dist_pct": dist_pct * 100,
                "near_line": near_line,
                "curr_atr": curr_atr,
            },
        )
