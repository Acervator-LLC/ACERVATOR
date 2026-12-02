"""``paint_conf_cell`` draws the TA-IVP Conf cell's ``conf_bar`` and figure for the Live, Paper and Simulator delegates."""

from __future__ import annotations

try:
    from PySide6.QtCore import QRect, Qt
    from PySide6.QtGui import QColor, QFont, QFontMetrics
    from PySide6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:
    from .. import bar_gradient as gradient

    #: The item data role that holds ``conf_cell``'s ``bar``.
    CONF_BAR_ROLE = int(Qt.ItemDataRole.UserRole) + 1

    def conf_lines(rect: QRect, line_px: int) -> tuple[QRect, QRect]:
        """The bar's line and the figure's line: two ``line_px`` lines centred in ``rect``."""
        top = rect.top() + (rect.height() - 2 * line_px) // 2
        bar_line = QRect(rect.left(), top, rect.width(), line_px)
        figure_line = QRect(rect.left(), top + line_px, rect.width(), line_px)
        return bar_line, figure_line

    def paint_conf_bar(painter, line: QRect, bar: dict) -> None:
        """Fill ``line``'s width with ``bar``'s track, then its ``share`` from the left, ``height_px`` tall."""
        tall = int(bar["height_px"])
        top = line.top() + (line.height() - tall) // 2
        painter.fillRect(
            line.left(), top, line.width(), tall, QColor(str(bar["track_color"]))
        )
        filled = gradient.fill_px(bar["share"], line.width())
        painter.fillRect(line.left(), top, filled, tall, QColor(str(bar["color"])))

    def paint_conf_cell(delegate, painter, option, index) -> bool:
        """Paint ``index``'s ``CONF_BAR_ROLE`` bar on its first line and figure on its second; False without one."""
        bar = index.data(CONF_BAR_ROLE)
        if not isinstance(bar, dict):
            return False
        font = index.data(Qt.ItemDataRole.FontRole)
        metrics = QFontMetrics(font if isinstance(font, QFont) else option.font)
        bar_line, figure_line = conf_lines(option.rect, metrics.height())
        if bar.get("drawn"):
            painter.save()
            paint_conf_bar(painter, bar_line, bar)
            painter.restore()
        shown = QStyleOptionViewItem(option)
        shown.rect = figure_line
        QStyledItemDelegate.paint(delegate, painter, shown, index)
        return True
