"""``SimPricePathsChoiceDialog``, the chooser both Sim hosts open for Start Run and Save Back Test Configuration under Back Test."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from ...simulator import back_test_configurations, price_paths, sim_options
from .sim_trading_tab_surface import EXCHANGE_CHOICE_MIN_WIDTH_PX

logger = logging.getLogger("acervator.gui.simulator.sim_price_paths_choice")

ACCESSIBLE_NAME = "sim-price-paths-choice"
COST_ACCESSIBLE_NAME = "sim-price-paths-cost"
CONFIGURATION_ACCESSIBLE_NAME = "sim-back-test-configuration"
NAME_ACCESSIBLE_NAME = "sim-back-test-configuration-name"
REPLACES_ACCESSIBLE_NAME = "sim-back-test-configuration-replaces"
WINDOW_TITLE = "Back Test Price Paths"
PROMPT_TEXT = (
    "Each price path plays the Stone Tablets forward and then backward. The "
    "noise makes each candle's move larger or smaller, in memory only."
)
SAVE_PROMPT_TEXT = (
    "OK saves the bots on show, their Smart Wires, the Back Test's TA Weights "
    "and the price paths below under the name, in the Simulator's own folder."
)
CONFIGURATION_LABEL = "Configuration:"
SHOWN_TEXT = "The bots on show"
SECOND_ACCESSIBLE_NAME = "sim-back-test-second-configuration"
SECOND_LABEL = "Side by side with:"
NO_SECOND_TEXT = "None"
#: The fewest entries of the Configuration list that leave one for the second list.
LEAST_ENTRIES_FOR_TWO = 2
#: The second list's item data for ``NO_SECOND_TEXT``, which names no entry of the Configuration list.
NO_ENTRY = -1
NAME_LABEL = "Name:"
REPLACES_TEXT = "A Back Test Configuration of this name is saved, and OK replaces it."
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


@dataclass(frozen=True)
class RunPick:
    """OK's answer on the Start Run chooser: the boxes' ``setting``, the saved ``configuration`` or None, and the ``second`` to set beside it."""

    setting: Any
    configuration: Any = None
    #: True where the second list names a configuration to run side by side with the first.
    side_by_side: bool = False
    #: The second list's saved configuration; None for the bots on show, and where ``side_by_side`` is False.
    second: Any = None


def cost_text(paths: int, candles: int) -> str:
    """``COST_FORMAT`` of ``paths`` paths over ``candles`` candles, each read ``PLAYS_PER_PATH`` times."""
    total = int(paths) * int(candles) * PLAYS_PER_PATH
    return COST_FORMAT.format(paths=int(paths), candles=int(candles), total=total)


def keep_setting(setting: Any) -> None:
    """``store_back_test_paths`` of ``setting``; ``UNSTORED_FORMAT`` is logged where the options file refuses it."""
    try:
        sim_options.store_back_test_paths(setting)
    except OSError as exc:
        logger.warning(UNSTORED_FORMAT, exc)


try:
    from PySide6.QtWidgets import (
        QComboBox,
        QDialog,
        QDialogButtonBox,
        QDoubleSpinBox,
        QFormLayout,
        QLabel,
        QLineEdit,
        QSpinBox,
        QVBoxLayout,
    )

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class SimPricePathsChoiceDialog(QDialog):
        """A ``PathSetting`` from three boxes, with ``saved`` setups to pick or a name box, and ``cost_text`` shown."""

        def __init__(
            self,
            setting: Any,
            candles: Optional[int],
            parent: Optional[Any] = None,
            saved: Sequence[Any] = (),
            candles_of: Optional[Callable[[Any], int]] = None,
            name: Optional[str] = None,
            taken: Sequence[str] = (),
        ) -> None:
            super().__init__(parent)
            self.setWindowTitle(
                WINDOW_TITLE if name is None else back_test_configurations.SAVE_TEXT
            )
            self.setAccessibleName(ACCESSIBLE_NAME)
            self.setMinimumWidth(EXCHANGE_CHOICE_MIN_WIDTH_PX)
            self._setting = setting
            self._candles = None if candles is None else int(candles)
            self._shown_candles = self._candles or 0
            self._saved = tuple(saved)
            self._first_saved = 0 if self._candles is None else 1
            self._candles_of = candles_of
            self._taken = frozenset(taken)
            self._first_index = 0
            self._second: Optional[QComboBox] = None
            column = QVBoxLayout(self)
            prompt = QLabel(PROMPT_TEXT if name is None else SAVE_PROMPT_TEXT)
            prompt.setWordWrap(True)
            column.addWidget(prompt)
            rows = QFormLayout()
            self._configuration = self._configuration_box()
            if self._configuration is not None:
                rows.addRow(CONFIGURATION_LABEL, self._configuration)
                self._second = self._second_box(name)
            if self._second is not None:
                rows.addRow(SECOND_LABEL, self._second)
                self._second.currentIndexChanged.connect(self._second_changed)
            self._name = None
            if name is not None:
                self._name = QLineEdit(str(name))
                self._name.setAccessibleName(NAME_ACCESSIBLE_NAME)
                rows.addRow(NAME_LABEL, self._name)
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
            self._replaces = QLabel(REPLACES_TEXT)
            self._replaces.setAccessibleName(REPLACES_ACCESSIBLE_NAME)
            self._replaces.setWordWrap(True)
            self._replaces.setVisible(False)
            column.addWidget(self._replaces)
            self._cost = QLabel()
            self._cost.setAccessibleName(COST_ACCESSIBLE_NAME)
            self._cost.setWordWrap(True)
            column.addWidget(self._cost)
            self._paths.valueChanged.connect(self._show_cost)
            self._low.valueChanged.connect(self._lift_high)
            self._high.valueChanged.connect(self._drop_low)
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.accepted.connect(self.accept)
            buttons.rejected.connect(self.reject)
            column.addWidget(buttons)
            self._ok = buttons.button(QDialogButtonBox.Ok)
            if self._configuration is not None:
                self._configuration.currentIndexChanged.connect(self._pick)
                self._pick(self._configuration.currentIndex())
            else:
                self._show_cost(self._paths.value())
            if self._name is not None:
                self._name.textChanged.connect(self._name_changed)
                self._name_changed(self._name.text())

        def _configuration_box(self) -> Optional[QComboBox]:
            """The Configuration list of ``SHOWN_TEXT`` and each saved setup's ``choice_text``; None with none saved."""
            if not self._saved:
                return None
            box = QComboBox()
            box.setAccessibleName(CONFIGURATION_ACCESSIBLE_NAME)
            if self._candles is not None:
                box.addItem(SHOWN_TEXT)
            for one in self._saved:
                box.addItem(back_test_configurations.choice_text(one))
            return box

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

        def _picked_at(self, index: int) -> Any:
            """The saved setup at list ``index``, None for ``SHOWN_TEXT`` or an index past the list."""
            at = int(index) - self._first_saved
            return self._saved[at] if 0 <= at < len(self._saved) else None

        def _pick(self, index: int) -> None:
            """Show the saved setup at ``index`` in locked boxes, or ``_setting`` in free boxes for the bots on show."""
            setup = self._picked_at(index)
            held = self._setting if setup is None else setup.paths
            for box in (self._paths, self._low, self._high):
                box.setEnabled(setup is None)
            self._paths.setValue(int(held.count))
            self._high.setValue(float(held.high_pct))
            self._low.setValue(float(held.low_pct))
            self._first_index = int(index)
            self._fill_second(self._first_index)
            self._count_candles()
            self._show_cost(self._paths.value())

        def _second_box(self, name: Optional[str]) -> Optional[QComboBox]:
            """The second list, which ``_fill_second`` fills; None on the Save chooser and under ``LEAST_ENTRIES_FOR_TWO`` entries."""
            entries = len(self._saved) + self._first_saved
            if name is not None or entries < LEAST_ENTRIES_FOR_TWO:
                return None
            box = QComboBox()
            box.setAccessibleName(SECOND_ACCESSIBLE_NAME)
            return box

        def _fill_second(self, first: int) -> None:
            """List ``NO_SECOND_TEXT``, then each Configuration entry other than ``first``, in the second list."""
            if self._second is None or self._configuration is None:
                return
            self._second.blockSignals(True)
            self._second.clear()
            self._second.addItem(NO_SECOND_TEXT, NO_ENTRY)
            for index in range(self._configuration.count()):
                if index != first:
                    self._second.addItem(self._configuration.itemText(index), index)
            self._second.blockSignals(False)

        def _second_entry(self) -> int:
            """The Configuration list index the second list names; ``NO_ENTRY`` for ``NO_SECOND_TEXT`` or no second list."""
            if self._second is None:
                return NO_ENTRY
            held = self._second.currentData()
            return NO_ENTRY if held is None else int(held)

        def _candles_at(self, index: int) -> int:
            """The candles the Configuration entry at ``index`` reads: ``_candles_of`` a saved setup, else ``_candles``."""
            setup = self._picked_at(index)
            if setup is not None and self._candles_of is not None:
                return int(self._candles_of(setup))
            return self._candles or 0

        def _count_candles(self) -> None:
            """Set ``_shown_candles`` to ``_candles_at`` the first pick, plus the second pick's where ``_second_entry`` names one."""
            total = self._candles_at(self._first_index)
            second = self._second_entry()
            if second != NO_ENTRY:
                total += self._candles_at(second)
            self._shown_candles = total

        def _second_changed(self, _index: int) -> None:
            """Show ``cost_text`` again after the second list's pick changes ``_count_candles``."""
            self._count_candles()
            self._show_cost(self._paths.value())

        def picked_second(self) -> tuple[bool, Any]:
            """Whether the second list names a configuration, and its saved setup, None for the bots on show."""
            entry = self._second_entry()
            if entry == NO_ENTRY:
                return False, None
            return True, self._picked_at(entry)

        def _show_cost(self, paths: int) -> None:
            """Show ``cost_text`` of ``paths`` over ``_shown_candles`` on the cost label."""
            self._cost.setText(cost_text(paths, self._shown_candles))

        def _lift_high(self, low: float) -> None:
            """Raise the high box to ``low`` where it reads under it."""
            if self._high.value() < low:
                self._high.setValue(low)

        def _drop_low(self, high: float) -> None:
            """Lower the low box to ``high`` where it reads over it."""
            if self._low.value() > high:
                self._low.setValue(high)

        def _name_changed(self, text: str) -> None:
            """Turn OK off while ``text`` is blank, and show ``REPLACES_TEXT`` while ``_taken`` holds it."""
            held = str(text).strip()
            self._ok.setEnabled(bool(held))
            self._replaces.setVisible(held in self._taken)

        def chosen(self) -> Any:
            """The ``PathSetting`` of the three boxes, or None while the dialog is not accepted."""
            if self.result() != QDialog.Accepted:
                return None
            return price_paths.path_setting(
                int(self._paths.value()),
                float(self._low.value()),
                float(self._high.value()),
            )

        def picked(self) -> Any:
            """The saved setup the Configuration list shows, None for the bots on show."""
            if self._configuration is None:
                return None
            return self._picked_at(self._configuration.currentIndex())

        def name(self) -> str:
            """The name box's text, stripped; empty with no name box."""
            return "" if self._name is None else self._name.text().strip()

    def ask_price_paths(
        parent: Any,
        candles: Optional[int],
        saved: Sequence[Any] = (),
        candles_of: Optional[Callable[[Any], int]] = None,
    ) -> Optional[RunPick]:
        """Open the chooser on ``sim_options.back_test_paths`` and ``saved``; on Ok ``keep_setting`` and answer its ``RunPick``, else None."""
        dialog = SimPricePathsChoiceDialog(
            sim_options.back_test_paths(),
            candles,
            parent,
            saved=saved,
            candles_of=candles_of,
        )
        if dialog.exec() != QDialog.Accepted:
            return None
        setting = dialog.chosen()
        keep_setting(setting)
        side_by_side, second = dialog.picked_second()
        return RunPick(setting, dialog.picked(), side_by_side, second)

    def ask_save(
        parent: Any, candles: int, taken: Sequence[str]
    ) -> Optional[tuple[str, Any]]:
        """Open the chooser with a name box on ``free_name`` of ``taken``; on Ok ``keep_setting`` and answer the name and setting."""
        dialog = SimPricePathsChoiceDialog(
            sim_options.back_test_paths(),
            candles,
            parent,
            name=back_test_configurations.free_name(taken),
            taken=taken,
        )
        if dialog.exec() != QDialog.Accepted:
            return None
        setting = dialog.chosen()
        keep_setting(setting)
        return dialog.name(), setting
