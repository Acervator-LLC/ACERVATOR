"""``VenueTreeMixin`` opens the Exchanges window from the header's counters panel and feeds it at each refresh of the header.

``_show_venue_tree`` opens the one window or brings it forward, ``_feed_venue_tree`` redraws it from the aggregate the panel drew, and ``_tick_venue_tree`` moves its TRADING TIMER cells each second.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from . import venue_tree_surface as surface
from .trading_tab_surface import exchange_display_name

logger = logging.getLogger("acervator.gui")


class VenueTreeMixin:
    """The Exchanges window's owner in ``MainWindow``: the one window, the aggregate it draws and each exchange's API reading."""

    # MainWindow supplies these; the bare annotations create no attribute.
    _exchange_tabs: Any
    _settings: Any

    def _venue_tree_window(self) -> Any:
        """The one Exchanges window, built on the first call as the class ``variant_surface.VENUE_TREE`` names."""
        held = getattr(self, "_venue_tree", None)
        if held is None:
            from ..variant_surface import VENUE_TREE, surface_class

            held = surface_class(VENUE_TREE)(self._on_venue_row_toggled)
            self._venue_tree = held
        return held

    def _seated_venues(self) -> list:
        """Each exchange tab of the active class in ``_exchange_tabs`` order, as its id, its caption and True."""
        settings = getattr(self, "_settings", None)
        listed = settings.list_exchanges() if settings is not None else []
        names = {
            str(entry.get("exchange_id", "")): exchange_display_name(entry)
            for entry in listed or []
        }
        return [
            (
                str(eid),
                names.get(str(eid)) or exchange_display_name({"exchange_id": eid}),
                True,
            )
            for eid in (getattr(self, "_exchange_tabs", None) or {})
        ]

    def _sample_api_load(self) -> dict:
        """``APILoadMonitor.sample`` of each connected exchange by id, the one reading the API pill and the Exchanges window share."""
        from ...exchange.api_load_monitor import get_load_monitor

        monitor = get_load_monitor()
        connectors = getattr(self, "_exchange_connectors", None) or {}
        return {
            str(eid): monitor.sample(eid, connector=connector)
            for eid, connector in connectors.items()
        }

    def _draw_venue_tree(self) -> None:
        """Draw the Exchanges window from the held aggregate, ``_seated_venues`` and each exchange's held API reading."""
        from ...exchange.api_load_monitor import get_load_monitor

        window = self._venue_tree_window()
        model = surface.build_view_model(
            getattr(self, "_venue_tree_stats", None),
            self._seated_venues(),
            getattr(self, "_api_samples", None),
            get_load_monitor().safety_pct,
            window.expanded(),
        )
        self._venue_tree_marks = surface.mask_marks()
        window.show_model(model)

    def _show_venue_tree(self) -> None:
        """Open the Exchanges window drawn from the aggregate the header last drew, or bring the open one forward."""
        window = self._venue_tree_window()
        if not window.isVisible():
            stats = getattr(self, "_venue_tree_stats", None)
            if not getattr(self, "_venue_tree_opened", False):
                self._venue_tree_opened = True
                window.set_open(surface.opened_at_start(stats, self._seated_venues()))
            self._draw_venue_tree()
            window.show()
            tree = surface.tree_of(stats)
            logger.info(
                "Exchanges window opened: %d exchange(s), %d bot(s)",
                len(surface.venue_list(self._seated_venues(), tree)),
                len(tree.positions),
            )
        window.raise_()
        window.activateWindow()

    def _feed_venue_tree(self, stats: Any) -> None:
        """Hold ``stats``, the aggregate the header just drew, and redraw the Exchanges window from it while it is open."""
        self._venue_tree_stats = stats
        window = getattr(self, "_venue_tree", None)
        if window is not None and window.isVisible():
            self._draw_venue_tree()

    def _tick_venue_tree(self, times: Any) -> None:
        """Move the open Exchanges window's TRADING TIMER cells to ``times``, redrawing it first where a privacy mask moved."""
        window = getattr(self, "_venue_tree", None)
        if window is None or not window.isVisible():
            return
        if surface.mask_marks() != getattr(self, "_venue_tree_marks", None):
            self._draw_venue_tree()
        window.tick(
            surface.timer_texts(
                getattr(self, "_venue_tree_stats", None), times, time.time()
            )
        )

    def _on_venue_row_toggled(self, row_id: str, opened: bool) -> None:
        """Redraw the Exchanges window after a press opened or closed the row ``row_id``."""
        logger.debug(
            "Exchanges window row %s %s", row_id, "opened" if opened else "closed"
        )
        self._draw_venue_tree()
