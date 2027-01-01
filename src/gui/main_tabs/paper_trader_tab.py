"""``PaperTraderTabMixin`` builds the Paper tab into the main window.

``_build_paper_trader_tab`` inserts the tab at ``PAPER_BUILD_INDEX``, and
``variant_surface`` decides whether it is the Qt clone or the React one. The
tab is handed no live bot manager and no event bus: its one data path is
``PaperExchange``, which reads each bot's venue and answers no send.
``set_connector_source`` hands it ``_exchange_connectors``, and
``set_authorized_source`` hands it ``_authorized_venues``, exchange ids alone.
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from .main_window_surface import PAPER_BUILD_INDEX
from ..paper.paper_trading_tab_surface import HEADING

logger = logging.getLogger("acervator.gui")


class PaperTraderTabMixin:
    """Supplies ``_build_paper_trader_tab`` to the main window."""

    # MainWindow supplies these at runtime; the annotations create no attribute.
    _main_tabs: Any
    _schedule_async: Callable[..., Any]

    def _build_paper_trader_tab(self) -> None:
        """Insert the Paper tab at ``PAPER_BUILD_INDEX``."""
        try:
            from ..variant_surface import PAPER_TRADER, surface_class

            self._paper_trader_tab = surface_class(PAPER_TRADER)()
            self._paper_trader_tab.set_connector_source(
                lambda: getattr(self, "_exchange_connectors", {}),
                self._schedule_async,
            )
            self._paper_trader_tab.set_authorized_source(self._authorized_venues)
            self._main_tabs.insertTab(
                PAPER_BUILD_INDEX, self._paper_trader_tab, HEADING
            )
        except Exception as exc:  # noqa: BLE001 - a missing tab is not a crash
            logger.warning("Paper tab unavailable: %s", exc)
            self._paper_trader_tab = None

    def _authorized_venues(self, sector: str) -> list:
        """``authorized_venues`` of the window's ``_settings`` on ``sector``: the exchange ids alone."""
        from ...exchange.api_access import authorized_venues

        return authorized_venues(getattr(self, "_settings", None), sector)
