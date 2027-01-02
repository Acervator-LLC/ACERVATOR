"""One Paper Trader venue page: Live's ``ExchangeTab`` over the paper tables, Paper's adapter and its run.

``PaperExchangeTab`` draws Live's news line, data pool line, add block, bot tables
and command bar; ``_pool_summary`` and ``_venue_call_rate`` read ``pool_reader``
and ``rate_reader``, ``_report_signal`` sends nothing, and ``_add_seats`` adds
``_run_btn`` under +Bot beside +Fleet and ``_reset_btn`` left of +Exchange.
"""

from __future__ import annotations

import logging

from ..main_tabs.exchange_tab_surface import (
    ADD_BOT_KEY,
    ADD_RESET_KEY,
    PAPER_COMMAND_TOOLTIPS,
    add_button_style,
)
from .paper_trading_tab_surface import reset_seat, run_seat

logger = logging.getLogger("acervator.gui")

try:
    from PySide6.QtWidgets import QPushButton

    from ..tooltips import set_description
    from ..widgets.exchange_tab import ExchangeTab
    from .paper_bot_status_table import PaperBotStatusTable
    from .paper_extractor_bot_table import PaperExtractorBotTable

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class PaperExchangeTab(ExchangeTab):
        """Live's venue page over ``PaperBotStatusTable``, ``PaperExtractorBotTable`` and Paper's own readers."""

        scrum_table_class = PaperBotStatusTable
        extractor_table_class = PaperExtractorBotTable
        command_tooltips = PAPER_COMMAND_TOOLTIPS

        def __init__(
            self,
            exchange_id: str,
            exchange_name: str,
            pool_reader=None,
            rate_reader=None,
            on_run=None,
            on_reset=None,
            **wiring,
        ):
            self._pool_reader = pool_reader
            self._rate_reader = rate_reader
            super().__init__(exchange_id, exchange_name, **wiring)
            self._run_btn = QPushButton("", self)
            self._run_btn.setStyleSheet(add_button_style(self.asset_class))
            if on_run:
                self._run_btn.clicked.connect(lambda: on_run())
            self.show_run(False)
            seat = reset_seat()
            self._reset_btn = QPushButton(seat["text"], self)
            self._reset_btn.setStyleSheet(add_button_style(self.asset_class))
            self._reset_btn.setAccessibleName(seat["accessible_name"])
            set_description(self._reset_btn, seat["tooltip"])
            if on_reset:
                self._reset_btn.clicked.connect(lambda: on_reset())

        def show_run(self, running: bool) -> None:
            """Draw ``run_seat`` of ``running`` on ``_run_btn``."""
            seat = run_seat(running)
            self._run_btn.setText(seat["text"])
            self._run_btn.setAccessibleName(seat["accessible_name"])
            set_description(self._run_btn, seat["tooltip"])

        def _add_seats(self) -> tuple:
            """Live's three add buttons, ``_run_btn`` in ``ADD_BOT_KEY``'s column on the second row, and ``_reset_btn`` in ``ADD_RESET_KEY``'s column on the first."""
            seats = super()._add_seats()
            run = getattr(self, "_run_btn", None)
            if run is not None:
                seats += ((run, ADD_BOT_KEY, 1),)
            reset = getattr(self, "_reset_btn", None)
            if reset is not None:
                seats += ((reset, ADD_RESET_KEY, 0),)
            return seats

        def _pool_summary(self) -> dict:
            """``pool_reader``'s report, ``PaperExchange.pull_rate_summary`` on the Paper tab."""
            if self._pool_reader is None:
                raise LookupError("this paper venue page holds no pool reader")
            return self._pool_reader()

        def _venue_call_rate(self) -> float:
            """``rate_reader`` of ``exchange_id``, ``PaperExchange.calls_per_minute``; zero without one."""
            if self._rate_reader is None:
                return 0.0
            try:
                return float(self._rate_reader(self.exchange_id))
            except Exception as exc:
                logger.debug("paper venue call rate could not be read: %s", exc)
                return 0.0

        def _report_signal(self, name: str, **fields) -> None:
            """Send nothing: the Paper page writes nothing to Live's signal contract."""
            del name, fields
