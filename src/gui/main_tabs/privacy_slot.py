# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""``PrivacySlotMixin`` puts the window's one Privacy Mode button under the Market Sector square.

``_build_privacy_slot`` hands ``_main_tabs`` the press and the square's span, and
``_on_privacy_slot_pressed`` flips every mask through ``flip_privacy_masks``.
``_send_header_anchors`` hands each TA-IVP host the square's edges and the strip's divider.
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from PySide6.QtCore import QPoint, QTimer
from PySide6.QtWidgets import QWidget

from ..main_tab_book import HandleEdgeFollower
from .exchange_tab_surface import (
    PIN_PRIVACY_APPLIED,
    PIN_PRIVACY_BUTTON,
    PRIVACY_SLOT_LABEL_ON,
    all_fields_masked,
    flip_privacy_masks,
)
from .header_strip_surface import COUNTER_SEGMENTS, COUNTERS_SLOT
from .indicator_panel_surface import header_anchors
from .main_window_surface import LIVE_TAB

logger = logging.getLogger("acervator.gui")

#: The pin context's name for the place a Privacy Mode press came from.
PRIVACY_SLOT_PLACE = "main tab row"

#: The window attributes holding a TA-IVP panel, or a page that hands one ``header_anchors``.
HEADER_HOSTS = (
    "_indicator_panel",
    "_trading_tab",
    "_paper_trader_tab",
    "_simulator_tab",
)

#: The ``COUNTER_SEGMENTS`` keys either side of the strip's rule the Timing row starts at.
DIVIDER_LEFT_KEY = "trades"
DIVIDER_RIGHT_KEY = "bots"

#: The accessible name each Qt counters segment carries, by its key.
SEGMENT_NAME_FORMAT = "Header column {key}"

#: Milliseconds the divider is read after a move, once the strip has laid its columns out.
DIVIDER_READ_DELAY_MS = 50

#: Reads of the React strip's rule made before it has been placed, at ``DIVIDER_READ_DELAY_MS`` apart.
DIVIDER_READ_TRIES = 40

#: The JS expression answering the centre x, in page pixels, of the React strip's placed rule at index ``{at}``.
DIVIDER_JS = (
    "(function () {{ var rule = document.querySelectorAll('[data-part=\"segment-rule\"]')[{at}];"
    " if (!rule || !rule.style.left) {{ return null; }} var box = rule.getBoundingClientRect();"
    " return box.left + box.width / 2; }})()"
)


class PrivacySlotMixin:
    """Supplies the main window's Privacy Mode button in the main tab row, under ``_class_group_widget``."""

    # MainWindow supplies these; the bare annotations create no attribute.
    _main_tabs: Any
    _class_group_widget: Any
    _stat_panels: Any
    refresh_all_privacy_widgets: Callable[..., Any]

    def _build_privacy_slot(self) -> None:
        """Wire ``_on_privacy_slot_pressed`` to the book and follow ``_class_group_widget``'s and the counters panel's moves."""
        book = self._main_tabs
        book.set_privacy_press(self._on_privacy_slot_pressed)
        self._privacy_slot_follower = HandleEdgeFollower(
            self._class_group_widget, self._place_privacy_slot
        )
        counters = (getattr(self, "_stat_panels", None) or {}).get(COUNTERS_SLOT)
        if counters is not None:
            self._divider_followers = [
                HandleEdgeFollower(one, self._send_header_anchors)
                for one in counters.findChildren(QWidget)
                if one.accessibleName()
                == SEGMENT_NAME_FORMAT.format(key=DIVIDER_RIGHT_KEY)
            ] + [HandleEdgeFollower(counters, self._send_header_anchors)]
            for view in self._divider_views(counters):
                view.loadFinished.connect(self._send_header_anchors)
        self._restyle_privacy_slot()
        self._place_privacy_slot()
        self._show_privacy_slot(book.tabText(book.currentIndex()))

    def _place_privacy_slot(self, _left_x: Any = None) -> None:
        """Hand ``_main_tabs`` the sector square's left and right edges, in window pixels, and send the header's anchors."""
        square = self._class_group_widget
        left = square.mapTo(square.window(), QPoint(0, 0)).x()
        self._main_tabs.set_privacy_slot(left, left + square.width())
        self._send_header_anchors()

    def _send_header_anchors(self, _moved: Any = None) -> None:
        """Read the strip's divider ``DIVIDER_READ_DELAY_MS`` after a move, then hand the header's anchors to every host."""
        self._divider_tries = DIVIDER_READ_TRIES
        QTimer.singleShot(DIVIDER_READ_DELAY_MS, self._read_divider)

    @staticmethod
    def _divider_views(counters: Any) -> list:
        """The web views the React counters panel draws its segments in; none in the Qt build."""
        return [
            one
            for one in counters.findChildren(QWidget)
            if callable(getattr(one, "page", None))
            and callable(getattr(one, "zoomFactor", None))
        ]

    def _read_divider(self) -> None:
        """Hand ``_hand_header_anchors`` the window x of the strip's rule between ``DIVIDER_LEFT_KEY`` and ``DIVIDER_RIGHT_KEY``."""
        counters = (getattr(self, "_stat_panels", None) or {}).get(COUNTERS_SLOT)
        if counters is None:
            return
        named = {
            one.accessibleName(): one
            for one in counters.findChildren(QWidget)
            if one.isVisible()
        }
        left = named.get(SEGMENT_NAME_FORMAT.format(key=DIVIDER_LEFT_KEY))
        right = named.get(SEGMENT_NAME_FORMAT.format(key=DIVIDER_RIGHT_KEY))
        if left is not None and right is not None:
            window = left.window()
            end = left.mapTo(window, QPoint(left.width(), 0)).x()
            start = right.mapTo(window, QPoint(0, 0)).x()
            self._hand_header_anchors((end + start) / 2)
            return
        keys = [segment["key"] for segment in COUNTER_SEGMENTS]
        for view in self._divider_views(counters):
            origin = view.mapTo(view.window(), QPoint(0, 0)).x()
            zoom = view.zoomFactor() or 1.0

            def take(centre: Any, origin: int = origin, zoom: float = zoom) -> None:
                if type(centre) in (int, float):
                    self._hand_header_anchors(origin + centre * zoom)
                elif getattr(self, "_divider_tries", 0) > 0:
                    self._divider_tries -= 1
                    QTimer.singleShot(DIVIDER_READ_DELAY_MS, self._read_divider)

            view.page().runJavaScript(
                DIVIDER_JS.format(at=keys.index(DIVIDER_LEFT_KEY)), take
            )

    def _hand_header_anchors(self, divider_x: float) -> None:
        """Hand ``header_anchors`` of ``divider_x`` and the square's window edges to each ``HEADER_HOSTS`` host."""
        square = self._class_group_widget
        left = square.mapTo(square.window(), QPoint(0, 0)).x()
        anchors = header_anchors(divider_x, left, left + square.width())
        for name in HEADER_HOSTS:
            show = getattr(getattr(self, name, None), "show_header_anchors", None)
            if callable(show):
                show(anchors)

    def _show_privacy_slot(self, tab_name: str) -> None:
        """Show the Privacy Mode button while ``tab_name`` is ``LIVE_TAB``, and hide it otherwise."""
        self._main_tabs.set_privacy_shown(tab_name == LIVE_TAB)

    def _restyle_privacy_slot(self) -> None:
        """Draw the Privacy Mode button for ``all_fields_masked``."""
        self._main_tabs.set_privacy_masked(all_fields_masked())

    def _on_privacy_slot_pressed(self) -> None:
        """Flip every mask, emit both privacy pins, and redraw through ``refresh_all_privacy_widgets``."""
        try:
            any_revealed = flip_privacy_masks()
        except Exception as flip_exc:
            logger.warning(
                "Privacy Mode press did nothing: the mask register could not be "
                "read or written (%s: %s); every field keeps the state it had",
                type(flip_exc).__name__,
                flip_exc,
            )
            return
        self._emit_privacy_applied(any_revealed)
        self.refresh_all_privacy_widgets()
        self._emit_privacy_button(any_revealed)

    def _emit_privacy_applied(self, any_revealed: bool) -> None:
        """Emit ``PIN_PRIVACY_APPLIED``: the fields now holding ``any_revealed`` against every known field."""
        try:
            from ...core.privacy_mask_registry import get_privacy_mask_registry
            from ...core.signal_contract import emit

            registry = get_privacy_mask_registry()
            field_ids = registry.known_field_ids()
            state = registry.to_dict()
            applied = sum(
                1
                for field_id in field_ids
                if bool(state.get(field_id, False)) is bool(any_revealed)
            )
            emit(
                PIN_PRIVACY_APPLIED,
                actual=applied,
                expected=len(field_ids),
                context={
                    "place": PRIVACY_SLOT_PLACE,
                    "masking": bool(any_revealed),
                    "fields_declared": len(field_ids),
                    "fields_left_behind": len(field_ids) - applied,
                },
            )
        except Exception as pin_exc:
            logger.debug(
                "the privacy_applied_to_every_field pin did not emit (%s: %s)",
                type(pin_exc).__name__,
                pin_exc,
            )

    def _emit_privacy_button(self, any_revealed: bool) -> None:
        """Emit ``PIN_PRIVACY_BUTTON``: whether the button reads ``PRIVACY_SLOT_LABEL_ON`` against the register."""
        try:
            from ...core.privacy_mask_registry import get_privacy_mask_registry
            from ...core.signal_contract import emit

            registry = get_privacy_mask_registry()
            field_ids = registry.known_field_ids()
            state = registry.to_dict()
            emit(
                PIN_PRIVACY_BUTTON,
                actual=self._main_tabs.privacy_label() == PRIVACY_SLOT_LABEL_ON,
                expected=all(
                    bool(state.get(field_id, False)) for field_id in field_ids
                ),
                context={
                    "place": PRIVACY_SLOT_PLACE,
                    "masking": bool(any_revealed),
                    "fields_declared": len(field_ids),
                },
            )
        except Exception as pin_exc:
            logger.debug(
                "the privacy_button_matches_registry pin did not emit (%s: %s)",
                type(pin_exc).__name__,
                pin_exc,
            )
