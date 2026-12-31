"""``SimProposalChoiceDialog``, the chooser both Sim hosts open for Push to Back Test."""

from __future__ import annotations

from typing import Any, Optional

from ...simulator.directed_back_test import PUSH_TEXT, changes_text
from ...simulator.validation import iso_stamp
from .sim_trading_tab_surface import EXCHANGE_CHOICE_MIN_WIDTH_PX

ACCESSIBLE_NAME = "sim-proposal-choice"
CHANGES_ACCESSIBLE_NAME = "sim-proposal-changes"
PROMPT_TEXT = "Pick one proposal of the finished Validation run."
ROW_LABEL = "Proposal:"
OPTION_FORMAT = "{bot_id} ({symbol}): {trade} at {at} UTC"


def option_text(proposal: Any) -> str:
    """``OPTION_FORMAT`` of one ``Proposal``: its bot, its missed trade and its candle."""
    return OPTION_FORMAT.format(
        bot_id=proposal.bot_id,
        symbol=proposal.symbol,
        trade=proposal.trade,
        at=iso_stamp(proposal.candle_ms),
    )


try:
    from PySide6.QtWidgets import (
        QComboBox,
        QDialog,
        QDialogButtonBox,
        QFormLayout,
        QLabel,
        QVBoxLayout,
    )

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class SimProposalChoiceDialog(QDialog):
        """One ``Proposal`` of ``proposals`` picked from a combo, with its changes shown, Ok or Cancel."""

        def __init__(self, proposals: Any, parent: Optional[Any] = None) -> None:
            super().__init__(parent)
            self.setWindowTitle(PUSH_TEXT)
            self.setAccessibleName(ACCESSIBLE_NAME)
            self.setMinimumWidth(EXCHANGE_CHOICE_MIN_WIDTH_PX)
            self._proposals = list(proposals)
            column = QVBoxLayout(self)
            column.addWidget(QLabel(PROMPT_TEXT))
            row = QFormLayout()
            self._proposal = QComboBox()
            self._proposal.setAccessibleName(ROW_LABEL)
            for at, one in enumerate(self._proposals):
                self._proposal.addItem(option_text(one), at)
            row.addRow(ROW_LABEL, self._proposal)
            column.addLayout(row)
            self._changes = QLabel()
            self._changes.setAccessibleName(CHANGES_ACCESSIBLE_NAME)
            self._changes.setWordWrap(True)
            column.addWidget(self._changes)
            self._proposal.currentIndexChanged.connect(self._show_changes)
            self._show_changes(self._proposal.currentIndex())
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.accepted.connect(self.accept)
            buttons.rejected.connect(self.reject)
            column.addWidget(buttons)

        def _show_changes(self, index: int) -> None:
            """Show ``changes_text`` of the ``Proposal`` at ``index`` on the changes label."""
            held = 0 <= index < len(self._proposals)
            self._changes.setText(
                changes_text(self._proposals[index].changes) if held else ""
            )

        def chosen(self) -> Any:
            """The ``Proposal`` picked, or None while the dialog is not accepted."""
            index = self._proposal.currentIndex()
            if self.result() != QDialog.Accepted or not 0 <= index < len(
                self._proposals
            ):
                return None
            return self._proposals[index]
