"""``FleetMenuDialog`` draws ``FleetMenuModel`` with Qt widgets for the Qt build."""

from __future__ import annotations

import logging
from typing import Any, Callable, Optional

from .main_tabs import fleet_menu_surface as surface

logger = logging.getLogger(surface.LOGGER_NAME)

try:
    from PySide6.QtWidgets import (
        QCheckBox,
        QComboBox,
        QDialog,
        QFormLayout,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QListWidget,
        QPushButton,
        QScrollArea,
        QVBoxLayout,
        QWidget,
    )

    from .tooltips import set_description

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class FleetMenuDialog(QDialog):
        """The "+Fleet" menu over ``model``; Create calls ``on_create`` and Close calls ``on_close``."""

        def __init__(
            self,
            model: Any,
            parent: Any = None,
            theme: object = None,
            on_create: Optional[Callable[[Any], None]] = None,
            on_close: Optional[Callable[[Any], None]] = None,
            on_extra: Optional[Callable[[Any, str], None]] = None,
        ) -> None:
            super().__init__(parent)
            del theme
            self.model = model
            self.on_create = on_create
            self.on_close = on_close
            self.on_extra = on_extra
            self._matrix_boxes: dict = {}
            self.setWindowTitle(surface.WINDOW_TITLE)
            self.setAccessibleName(surface.WINDOW_TITLE)
            self.setAccessibleDescription(surface.ACCESSIBLE_DESCRIPTION)
            self.setMinimumSize(*surface.MINIMUM_SIZE_PX)
            self.resize(*surface.OPENING_SIZE_PX)

            layout = QVBoxLayout(self)
            self._column = layout
            form = QFormLayout()
            self._base = QComboBox()
            self._base.setAccessibleName(surface.BASE_LABEL)
            set_description(self._base, surface.BASE_TOOLTIP)
            form.addRow(surface.BASE_LABEL, self._base)
            self._target = QLineEdit(model.target_text)
            self._target.setAccessibleName(surface.TARGET_LABEL)
            set_description(self._target, surface.TARGET_TOOLTIP)
            form.addRow(surface.TARGET_LABEL, self._target)
            self._hedging = QCheckBox()
            self._hedging.setAccessibleName(surface.HEDGING_LABEL)
            set_description(self._hedging, surface.HEDGING_TOOLTIP)
            form.addRow(surface.HEDGING_LABEL, self._hedging)
            self._preset = QComboBox()
            self._preset.setAccessibleName(surface.PRESET_LABEL)
            set_description(self._preset, surface.PRESET_TOOLTIP)
            form.addRow(surface.PRESET_LABEL, self._preset)
            layout.addLayout(form)

            self._show = QCheckBox(surface.SHOW_TARGETED_TEXT)
            set_description(self._show, surface.SHOW_TARGETED_TOOLTIP)
            layout.addWidget(self._show)

            layout.addWidget(QLabel(surface.MATRIX_LABEL))
            self._matrix_area = QScrollArea()
            self._matrix_area.setAccessibleName(surface.MATRIX_LABEL)
            self._matrix_area.setWidgetResizable(True)
            self._matrix_area.setMinimumHeight(surface.MATRIX_HEIGHT_PX)
            layout.addWidget(self._matrix_area, 1)

            self._refusal = QLabel("")
            self._refusal.setWordWrap(True)
            self._refusal.setAccessibleName("Fleet menu refusal")
            layout.addWidget(self._refusal)
            self._status = QLabel("")
            self._status.setWordWrap(True)
            self._status.setAccessibleName("Fleet menu status")
            layout.addWidget(self._status)
            from PySide6.QtCore import Qt

            self._outcomes = QListWidget()
            self._outcomes.setAccessibleName("Fleet menu outcomes")
            self._outcomes.setWordWrap(True)
            self._outcomes.setHorizontalScrollBarPolicy(
                Qt.ScrollBarPolicy.ScrollBarAlwaysOff
            )
            layout.addWidget(self._outcomes)

            buttons = QHBoxLayout()
            for extra in model.extra_buttons:
                pressed = QPushButton(str(extra.get("text") or ""))
                set_description(pressed, str(extra.get("tooltip") or ""))
                pressed.clicked.connect(
                    lambda _checked=False, key=str(extra.get("key") or ""): (
                        self._extra_clicked(key)
                    )
                )
                buttons.addWidget(pressed)
            buttons.addStretch(1)
            self._create = QPushButton(surface.CREATE_TEXT)
            set_description(self._create, surface.CREATE_TOOLTIP)
            buttons.addWidget(self._create)
            self._close = QPushButton(surface.CLOSE_TEXT)
            set_description(self._close, surface.CLOSE_TOOLTIP)
            buttons.addWidget(self._close)
            layout.addLayout(buttons)

            self.redraw()
            self._base.currentIndexChanged.connect(self._base_changed)
            self._target.textEdited.connect(self._target_edited)
            self._hedging.toggled.connect(self._hedging_toggled)
            self._preset.currentIndexChanged.connect(self._preset_changed)
            self._show.toggled.connect(self._show_toggled)
            self._create.clicked.connect(self._create_clicked)
            self._close.clicked.connect(self._close_clicked)

        def redraw(self) -> None:
            """Draw every field, the matrix and the outcomes from ``build_view_model``."""
            payload = surface.build_view_model(self.model)
            self._base.blockSignals(True)
            self._base.clear()
            self._base.addItems(payload["base_items"])
            self._base.setCurrentIndex(payload["base_index"])
            self._base.blockSignals(False)
            if self._target.text() != payload["target_text"]:
                self._target.setText(payload["target_text"])
            self._hedging.blockSignals(True)
            self._hedging.setChecked(payload["hedging"])
            self._hedging.blockSignals(False)
            self._preset.blockSignals(True)
            self._preset.clear()
            self._preset.addItems(payload["preset_names"])
            self._preset.setCurrentIndex(payload["preset_index"])
            self._preset.blockSignals(False)
            self._show.blockSignals(True)
            self._show.setChecked(payload["show_targeted"])
            self._show.blockSignals(False)
            running = payload["running"]
            for widget in (
                self._base,
                self._target,
                self._hedging,
                self._preset,
                self._show,
            ):
                widget.setEnabled(not running)
            self._draw_matrix(payload)
            self._draw_outcomes(payload)

        def _draw_matrix(self, payload: dict) -> None:
            """Lay one ``QCheckBox`` per ``payload`` matrix entry in ``MATRIX_COLUMNS`` columns."""
            grid_host = QWidget()
            grid = QGridLayout(grid_host)
            self._matrix_boxes = {}
            entries = payload["matrix"]
            for at, entry in enumerate(entries):
                box = QCheckBox(entry["label"])
                box.setChecked(entry["checked"])
                box.setEnabled(not payload["running"])
                if entry["tooltip"]:
                    set_description(box, entry["tooltip"])
                box.toggled.connect(
                    lambda ticked, symbol=entry["symbol"]: self._asset_toggled(
                        symbol, ticked
                    )
                )
                grid.addWidget(
                    box, at // payload["matrix_columns"], at % payload["matrix_columns"]
                )
                self._matrix_boxes[entry["symbol"]] = box
            if not entries:
                grid.addWidget(QLabel(payload["empty_text"]), 0, 0)
            grid.setRowStretch(grid.rowCount(), 1)
            self._matrix_area.setWidget(grid_host)

        def _draw_outcomes(self, payload: dict) -> None:
            """Write the refusal, the status line, the outcome lines and Create's state from ``payload``."""
            refusal = payload["create_refusal"]
            self._refusal.setText(refusal)
            self._refusal.setVisible(bool(refusal))
            self._status.setText(payload["status"])
            self._status.setVisible(bool(payload["status"]))
            self._outcomes.clear()
            self._outcomes.addItems(payload["outcome_lines"])
            self._outcomes.setVisible(bool(payload["outcome_lines"]))
            self._create.setEnabled(not refusal)
            self._hold_minimum()

        def _hold_minimum(self) -> None:
            """Keep the dialog no smaller than ``MINIMUM_SIZE_PX`` or ``_column``'s minimum size."""
            least = self._column.minimumSize()
            self.setMinimumSize(
                max(surface.MINIMUM_SIZE_PX[0], least.width()),
                max(surface.MINIMUM_SIZE_PX[1], least.height()),
            )

        def matrix_boxes(self) -> dict:
            """Each matrix ``QCheckBox`` keyed by its market symbol."""
            return dict(self._matrix_boxes)

        def _base_changed(self, at: int) -> None:
            self.model.set_base_index(at)
            self.redraw()

        def _target_edited(self, text: str) -> None:
            self.model.set_target_text(text)
            self._draw_outcomes(surface.build_view_model(self.model))

        def _hedging_toggled(self, ticked: bool) -> None:
            self.model.set_hedging(ticked)
            self._draw_outcomes(surface.build_view_model(self.model))

        def _preset_changed(self, at: int) -> None:
            self.model.set_preset_index(at)
            self._draw_outcomes(surface.build_view_model(self.model))

        def _show_toggled(self, ticked: bool) -> None:
            self.model.set_show_targeted(ticked)
            self.redraw()

        def _asset_toggled(self, symbol: str, ticked: bool) -> None:
            self.model.set_checked(symbol, ticked)
            self._draw_outcomes(surface.build_view_model(self.model))

        def _create_clicked(self) -> None:
            if self.model.create_refusal() or self.on_create is None:
                return
            self.on_create(self)

        def _close_clicked(self) -> None:
            self.reject()

        def _extra_clicked(self, key: str) -> None:
            """Record ``key`` through ``surface.drive`` and hand it to ``on_extra``."""
            surface.drive(self.model, {surface.EXTRA_PARAM: key})
            if self.on_extra is not None:
                self.on_extra(self, key)

        def done(self, code: int) -> None:
            """Mark ``model`` closed and run ``on_close`` once, then close with ``code``."""
            if self.model.outcome != surface.OUTCOME_CLOSED:
                self.model.close()
                if self.on_close is not None:
                    self.on_close(self)
            super().done(code)
