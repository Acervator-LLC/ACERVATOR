"""``SimPricePathsChoiceDialog``, the chooser both Sim hosts open for Start Run under Back Test."""

from __future__ import annotations

import logging
from typing import Any, Optional

from ...simulator import price_paths, sim_options
from .sim_trading_tab_surface import EXCHANGE_CHOICE_MIN_WIDTH_PX

logger = logging.getLogger("acervator.gui.simulator.sim_price_paths_choice")

ACCESSIBLE_NAME = "sim-price-paths-choice"
COST_ACCESSIBLE_NAME = "sim-price-paths-cost"
WINDOW_TITLE = "Back Test Price Paths"
PROMPT_TEXT = (
    "Each price path plays the Stone Tablets forward and then backward. The "
    "noise makes each candle's move larger or smaller, in memory only."
)
PATHS_LABEL = "Price paths:"
NOISE_LOW_LABEL = "Noise from:"
NOISE_HIGH_LABEL = "Noise to:"
NOISE_SUFFIX = " %"
NOISE_DECIMALS = 1
#: A path reads each candle once forward and once backward.
PLAYS_PER_PATH = 2
COST_FORMAT = (
    "{paths:,} path(s) over {candles:,} 5-minute candle(s), forward and then "
    "backward: {total:,} candle(s) in all."
)
CANCELLED_TEXT = (
    "Back Test: Start Run was cancelled at the price paths chooser, and nothing "
    "started."
)
UNSTORED_FORMAT = "the Back Test's price paths were not kept in the options (%s)"


def cost_text(paths: int, candles: int) -> str:
    """``COST_FORMAT`` of ``paths`` paths over ``candles`` candles, each read ``PLAYS_PER_PATH`` times."""
    total = int(paths) * int(candles) * PLAYS_PER_PATH
    return COST_FORMAT.format(paths=int(paths), candles=int(candles), total=total)


try:
    from PySide6.QtWidgets import (
        QDialog,
        QDialogButtonBox,
        QDoubleSpinBox,
        QFormLayout,
        QLabel,
        QSpinBox,
        QVBoxLayout,
    )

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class SimPricePathsChoiceDialog(QDialog):
        """A ``PathSetting`` picked from three boxes over ``candles`` candles, with ``cost_text`` shown, Ok or Cancel."""

        def __init__(
            self, setting: Any, candles: int, parent: Optional[Any] = None
        ) -> None:
            super().__init__(parent)
            self.setWindowTitle(WINDOW_TITLE)
            self.setAccessibleName(ACCESSIBLE_NAME)
            self.setMinimumWidth(EXCHANGE_CHOICE_MIN_WIDTH_PX)
            self._candles = int(candles)
            column = QVBoxLayout(self)
            prompt = QLabel(PROMPT_TEXT)
            prompt.setWordWrap(True)
            column.addWidget(prompt)
            rows = QFormLayout()
            self._paths = QSpinBox()
            self._paths.setAccessibleName(PATHS_LABEL)
            self._paths.setRange(price_paths.LEAST_PATHS, price_paths.MOST_PATHS)
            self._paths.setValue(int(setting.count))
            rows.addRow(PATHS_LABEL, self._paths)
            self._low = self._noise_box(NOISE_LOW_LABEL, float(setting.low_pct))
            rows.addRow(NOISE_LOW_LABEL, self._low)
            self._high = self._noise_box(NOISE_HIGH_LABEL, float(setting.high_pct))
            rows.addRow(NOISE_HIGH_LABEL, self._high)
            column.addLayout(rows)
            self._cost = QLabel()
            self._cost.setAccessibleName(COST_ACCESSIBLE_NAME)
            self._cost.setWordWrap(True)
            column.addWidget(self._cost)
            self._paths.valueChanged.connect(self._show_cost)
            self._low.valueChanged.connect(self._lift_high)
            self._high.valueChanged.connect(self._drop_low)
            self._show_cost(self._paths.value())
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.accepted.connect(self.accept)
            buttons.rejected.connect(self.reject)
            column.addWidget(buttons)

        @staticmethod
        def _noise_box(name: str, value: float) -> QDoubleSpinBox:
            """A percent box named ``name`` from ``LEAST_NOISE_PCT`` to ``MOST_NOISE_PCT``, set to ``value``."""
            box = QDoubleSpinBox()
            box.setAccessibleName(name)
            box.setDecimals(NOISE_DECIMALS)
            box.setRange(price_paths.LEAST_NOISE_PCT, price_paths.MOST_NOISE_PCT)
            box.setSuffix(NOISE_SUFFIX)
            box.setValue(value)
            return box

        def _show_cost(self, paths: int) -> None:
            """Show ``cost_text`` of ``paths`` on the cost label."""
            self._cost.setText(cost_text(paths, self._candles))

        def _lift_high(self, low: float) -> None:
            """Raise the high box to ``low`` where it reads under it."""
            if self._high.value() < low:
                self._high.setValue(low)

        def _drop_low(self, high: float) -> None:
            """Lower the low box to ``high`` where it reads over it."""
            if self._low.value() > high:
                self._low.setValue(high)

        def chosen(self) -> Any:
            """The ``PathSetting`` of the three boxes, or None while the dialog is not accepted."""
            if self.result() != QDialog.Accepted:
                return None
            return price_paths.path_setting(
                int(self._paths.value()),
                float(self._low.value()),
                float(self._high.value()),
            )

    def ask_price_paths(parent: Any, candles: int) -> Any:
        """Open the chooser on ``sim_options.back_test_paths``; on Ok keep the pick in the options and answer it, else None."""
        dialog = SimPricePathsChoiceDialog(
            sim_options.back_test_paths(), candles, parent
        )
        if dialog.exec() != QDialog.Accepted:
            return None
        setting = dialog.chosen()
        try:
            sim_options.store_back_test_paths(setting)
        except OSError as exc:
            logger.warning(UNSTORED_FORMAT, exc)
        return setting
