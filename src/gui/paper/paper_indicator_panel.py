"""The Paper Trader's Indicator Voting Panel: Live's ``IndicatorVotingPanel`` with Live's sends cut.

``PaperIndicatorVotingPanel`` draws every part Live's panel draws; it carries
the selection on its own ``bot_selected`` signal, writes no ``signal_contract``
reading and draws no made-up reading, so nothing it does reaches Live.
"""

from __future__ import annotations

import logging

logger = logging.getLogger("acervator.gui")

try:
    from PySide6.QtCore import Signal

    from ..indicator_panel import IndicatorVotingPanel

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


#: Why the Paper panel draws no made-up reading, as ``_may_fabricate`` answers it.
NO_FABRICATION_REASON = "the Paper panel draws only its own paper checks"


if _HAS_QT:

    class PaperIndicatorVotingPanel(IndicatorVotingPanel):
        """Live's panel; ``_announce_bot_selected`` emits ``bot_selected`` and the made-up readings never draw."""

        #: The bot the selector moved to, for the Paper tab alone.
        bot_selected = Signal(str)

        def _announce_bot_selected(self, bot_id: str) -> None:
            """Emit ``bot_selected`` with ``bot_id``; Live's event bus hears nothing."""
            self.bot_selected.emit(str(bot_id or ""))

        def emit_fit(self, where: str = "") -> None:
            """Send nothing: the Paper panel writes nothing to Live's signal contract."""
            del where

        def _may_fabricate(self) -> tuple[bool, str]:
            """Refuse every made-up reading with ``NO_FABRICATION_REASON``."""
            return False, NO_FABRICATION_REASON

        def _generate_demo_ta(self) -> None:
            """Draw nothing: the Paper tab's ``ivp_feed`` names why no vote shows."""

        def _auto_init_demo(self) -> None:
            """Select nothing: the Paper panel holds no demo bot."""
