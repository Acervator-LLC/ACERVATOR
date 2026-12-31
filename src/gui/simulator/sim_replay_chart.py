"""``ReplayChart`` and ``chart_image``: the Replay layer's chart, painted by the Simulator's copy of the Charts tab's painter."""

from __future__ import annotations

import base64
from bisect import bisect_right
from typing import Any, Optional

from PySide6.QtCore import QBuffer, QIODevice, QRectF
from PySide6.QtGui import QImageWriter, QPainter
from PySide6.QtWidgets import QWidget

from ...simulator.clone.gui import native_chart as copy_chart

#: The widget's and its scroll area's names, and the PNG ``chart_image`` paints: its width, least height and pixel ratio.
REPLAY_CHART_NAME = "sim-replay-chart"
REPLAY_SCROLL_NAME = "sim-replay-scroll"
IMAGE_WIDTH_PX = 600
IMAGE_HEIGHT_PX = 320
IMAGE_PIXEL_RATIO = 2.0
PNG_DATA_URI_PREFIX = "data:image/png;base64,"


def paint_run_marks(chart: Any, p: QPainter, marks: list) -> int:
    """Paint each of ``marks`` one mark below its price, on its candle of ``chart``'s last paint; answer the count."""
    geometry = dict(getattr(chart, "_geometry", None) or {})
    candles = list(getattr(chart, "_candles", None) or [])
    if not geometry or not candles or not marks:
        return 0
    start = int(geometry["visible_start"])
    count = int(geometry["visible_count"])
    left = float(geometry["left"])
    column = float(geometry["column_px"])
    top = float(geometry["price_top"])
    height = float(geometry["price_h"])
    low = float(geometry["low"])
    span = float(geometry["span"]) or 1.0
    mark_h = height * copy_chart.MARK_HEIGHT_FRACTION
    bounds = QRectF(left, top, float(geometry["right"]) - left, height)
    times = [one.time for one in candles]
    painted = 0
    for mark in marks:
        at = bisect_right(times, int(mark["time"])) - 1
        if not start <= at < start + count:
            continue
        is_buy = mark["side"] == "buy"
        copy_chart.paint_mark(
            p,
            left + (at - start) * column + column / 2,
            top + height * (1.0 - (float(mark["price"]) - low) / span) + mark_h,
            copy_chart.FOLD_SIDE if is_buy else copy_chart.SCRUM_SIDE,
            chart.MARKER_BUY if is_buy else chart.MARKER_SELL,
            mark_h,
            bounds,
        )
        painted += 1
    return painted


def apply_chart(chart: Any, payload: dict) -> None:
    """Hand ``chart`` one ``chart_payload``: its symbol, timeframe, candles, YTD marks and the refusal that names an empty chart."""
    chart.symbol = str(payload.get("symbol") or "")
    chart.set_timeframe(str(payload.get("timeframe") or ""))
    chart.set_candles(
        [copy_chart.Candle(*row) for row in payload.get("candles") or []]
    )
    chart.set_trade_history_markers(list(payload.get("ytd_marks") or []))
    if not payload.get("candles"):
        chart.set_error(str(payload.get("refusal") or ""))


class ReplayPainter(copy_chart.ChartPainter):
    """The copy's ``ChartPainter`` with ``run_marks`` painted after ``paint_to``, for ``chart_image``."""

    def __init__(self, symbol: str = "") -> None:
        super().__init__(symbol)
        self.run_marks: list = []

    def paint_to(self, p: QPainter, w: int, h: int) -> None:
        """Paint the chart, then ``paint_run_marks`` over it."""
        super().paint_to(p, w, h)
        paint_run_marks(self, p, self.run_marks)


class ReplayChart(copy_chart.CandlestickChart):
    """The copy's ``CandlestickChart`` named ``REPLAY_CHART_NAME``, with ``run_marks`` painted after each paint."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__("", parent)
        self.setObjectName(REPLAY_CHART_NAME)
        self.setAccessibleName(REPLAY_CHART_NAME)
        self.run_marks: list = []
        self.painted_run_marks = 0

    def show_chart(self, payload: dict) -> None:
        """Draw one ``chart_payload`` through ``apply_chart``, its run marks with it."""
        self.run_marks = list(payload.get("run_marks") or [])
        apply_chart(self, payload)
        self.update()

    def payload(self) -> dict:
        """The run marks held and the YTD marks held, as ``marks_reading`` reads a playback payload."""
        return {"mark_count": len(self.run_marks), "fills": len(self._markers)}

    def paint_to(self, p: QPainter, w: int, h: int) -> None:
        """Paint the chart, then ``paint_run_marks`` over it, keeping the count painted."""
        super().paint_to(p, w, h)
        self.painted_run_marks = paint_run_marks(self, p, self.run_marks)


def chart_image(payload: dict) -> dict:
    """One ``chart_payload`` painted by ``ReplayPainter`` as a PNG data URI, at least its panes' natural height."""
    painter = ReplayPainter()
    painter.run_marks = list(payload.get("run_marks") or [])
    apply_chart(painter, payload)
    height_px = max(
        IMAGE_HEIGHT_PX, int(painter._natural_height_for_panes(IMAGE_WIDTH_PX))
    )
    image = copy_chart.paint_image(
        painter, IMAGE_WIDTH_PX, height_px, IMAGE_PIXEL_RATIO
    )
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    QImageWriter(buffer, b"png").write(image)
    uri = PNG_DATA_URI_PREFIX + base64.b64encode(bytes(buffer.data().data())).decode(
        "ascii"
    )
    buffer.close()
    return {"uri": uri, "width_px": IMAGE_WIDTH_PX, "height_px": IMAGE_HEIGHT_PX}
