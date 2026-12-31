"""``SimulatorTabMixin`` builds the main window's Sim tab.

``_build_simulator_tab`` inserts the tab at ``SIMULATOR_BUILD_INDEX``, and
``variant_surface`` decides whether it is the Qt clone or the React one. The
tab holds no bot manager or event bus; it reads Stone Tablets through
``TabletSource``, venue candles through the ``_exchange_connectors``
``set_connector_source`` hands it, and sends nothing. A caught build seats
``BuildFailureNote`` in the same slot, naming the tab and what the build raised.
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from .. import design_system as ds
from .main_window_surface import SIMULATOR_BUILD_INDEX
from .simulator_tab_surface import HEADING

logger = logging.getLogger("acervator.gui")

UNAVAILABLE_LOG = "Sim tab unavailable: %s"
NOTE_REFUSED_LOG = "Sim tab build note unavailable: %s"

#: The topics ``BotContainer.pause`` and ``BotContainer.resume`` send on Live's bus.
LIVE_STATE_TOPICS = ("bot.paused", "bot.resumed")
#: The Activity log level Live's own Pause press writes its line at.
LIVE_PAUSE_LEVEL = "warning"

NOTE_NAME = "sim-tab-build-failure"
NOTE_HEADING_NAME = "sim-tab-build-failure-heading"
NOTE_REASON_NAME = "sim-tab-build-failure-reason"
NOTE_REST_NAME = "sim-tab-build-failure-rest"

NOTE_HEADING = f"The {HEADING} tab did not build."
NOTE_REASON = "What the build reported: {text}"
NOTE_NO_REASON = "The build reported no text."
NOTE_REST = "Every other tab is working."

NOTE_HEADING_SIZE_PX = ds.TYPE_H3
NOTE_MARGINS_PX = (ds.SPACE_L, ds.SPACE_L, ds.SPACE_L, ds.SPACE_L)
NOTE_SPACING_PX = ds.SPACE_S

NOTE_PANEL_STYLE = f"QWidget {{ background: {ds.SURFACE_0}; }}"
NOTE_HEADING_STYLE = (
    f"QLabel {{ color: {ds.WARNING}; font-size: {NOTE_HEADING_SIZE_PX}px; "
    "font-weight: bold; }"
)
NOTE_BODY_STYLE = (
    f"QLabel {{ color: {ds.TEXT_EMPTY_STATE}; font-size: {ds.TYPE_BODY}px; }}"
)


def failure_text(exc: BaseException) -> str:
    """The sentence ``BuildFailureNote`` draws for ``exc``.

    Answers ``NOTE_NO_REASON`` for an exception carrying no text of its own.
    """
    text = str(exc).strip()
    return NOTE_REASON.format(text=text) if text else NOTE_NO_REASON


def _note_label(text: str, name: str, style: str) -> QLabel:
    """One wrapped ``QLabel`` of ``BuildFailureNote``, named ``name``."""
    label = QLabel(text)
    label.setObjectName(name)
    label.setAccessibleName(name)
    label.setStyleSheet(style)
    label.setWordWrap(True)
    return label


class BuildFailureNote(QWidget):
    """The page seated at ``SIMULATOR_BUILD_INDEX`` when the Sim tab will not build.

    It draws ``NOTE_HEADING``, the sentence ``failure_text`` answers, and
    ``NOTE_REST``.
    """

    def __init__(self, text: str, parent: Any = None) -> None:
        """Draws ``NOTE_HEADING``, ``text`` and ``NOTE_REST`` on ``NOTE_PANEL_STYLE``."""
        super().__init__(parent)
        self.setObjectName(NOTE_NAME)
        self.setAccessibleName(NOTE_NAME)
        self.setStyleSheet(NOTE_PANEL_STYLE)
        box = QVBoxLayout(self)
        box.setContentsMargins(*NOTE_MARGINS_PX)
        box.setSpacing(NOTE_SPACING_PX)
        box.addWidget(_note_label(NOTE_HEADING, NOTE_HEADING_NAME, NOTE_HEADING_STYLE))
        box.addWidget(_note_label(text, NOTE_REASON_NAME, NOTE_BODY_STYLE))
        box.addWidget(_note_label(NOTE_REST, NOTE_REST_NAME, NOTE_BODY_STYLE))
        box.addStretch(1)


class SimulatorTabMixin:
    """Supplies ``_build_simulator_tab``, and the Live calls ``_attach_live_pause`` hands ``live_pause.HOLD``, to the main window."""

    # MainWindow supplies these at runtime; the annotations create no attribute.
    _main_tabs: Any
    _schedule_async: Callable[..., Any]
    _bus: Any

    def _attach_live_pause(self) -> None:
        """Hand ``live_pause.HOLD`` Live's calls, and let it drop a bot ``LIVE_STATE_TOPICS`` names."""
        from ...simulator.live_pause import HOLD, LiveFleet

        HOLD.attach(
            LiveFleet(
                bot_ids=self._live_bot_ids,
                pause=self._pause_live_bot,
                resume=self._resume_live_bot,
                schedule=self._schedule_async,
                tell=self._tell_live_pause,
            )
        )
        for topic in LIVE_STATE_TOPICS:
            self._bus.subscribe(topic, self._release_live_bot)

    def _live_bot(self, bot_id: str) -> Any:
        """``BotManager.get_bot`` of ``bot_id``, None without a bot manager."""
        manager = getattr(self, "_bot_manager", None)
        return None if manager is None else manager.get_bot(bot_id)

    def _live_bot_ids(self) -> list[str]:
        """Every bot id ``_bot_manager`` holds, empty without a bot manager."""
        manager = getattr(self, "_bot_manager", None)
        return [str(bot_id) for bot_id in getattr(manager, "_bots", {})]

    async def _pause_live_bot(self, bot_id: str) -> bool:
        """``BotContainer.pause`` on a bot Pause All takes; answers whether it paused."""
        from ...trading.container.config import LIVE_FLEET_STATES, fleet_takes
        from .exchange_tab_surface import PAUSE_COMMAND

        bot = self._live_bot(bot_id)
        if bot is None or not fleet_takes(LIVE_FLEET_STATES, PAUSE_COMMAND, bot.state):
            return False
        await bot.pause()
        return True

    async def _resume_live_bot(self, bot_id: str) -> bool:
        """``BotContainer.resume`` on a bot still ``BotState.PAUSED``; answers whether it resumed."""
        from ...trading.container.config import BotState

        bot = self._live_bot(bot_id)
        if bot is None or bot.state != BotState.PAUSED:
            return False
        await bot.resume()
        return True

    def _tell_live_pause(self, line: str) -> None:
        """Write ``line`` to Live's Activity log at ``LIVE_PAUSE_LEVEL``."""
        status_log = getattr(self, "_status_log", None)
        if status_log is not None:
            status_log.log(line, LIVE_PAUSE_LEVEL)

    def _release_live_bot(self, event: Any) -> None:
        """``HOLD.release`` of the bot a ``LIVE_STATE_TOPICS`` event names."""
        from ...simulator.live_pause import HOLD

        HOLD.release(str(event.data.get("bot_id", "")))

    def _build_simulator_tab(self) -> None:
        """``_attach_live_pause``, then insert the Sim tab at ``SIMULATOR_BUILD_INDEX``."""
        self._attach_live_pause()
        try:
            from ..variant_surface import SIMULATOR, surface_class

            self._simulator_tab = surface_class(SIMULATOR)()
            self._simulator_tab.set_connector_source(
                lambda: getattr(self, "_exchange_connectors", {}),
                self._schedule_async,
            )
            self._main_tabs.insertTab(
                SIMULATOR_BUILD_INDEX, self._simulator_tab, HEADING
            )
        except Exception as exc:  # noqa: BLE001 - a missing tab is not a crash
            logger.warning(UNAVAILABLE_LOG, exc)
            self._simulator_tab = None
            self._seat_simulator_build_note(failure_text(exc))

    def _seat_simulator_build_note(self, text: str) -> None:
        """Insert ``BuildFailureNote`` carrying ``text`` at ``SIMULATOR_BUILD_INDEX``.

        A tab book that refuses this insert leaves ``NOTE_REFUSED_LOG`` and no
        page, keeping a caught build clear of the window.
        """
        try:
            self._main_tabs.insertTab(
                SIMULATOR_BUILD_INDEX, BuildFailureNote(text), HEADING
            )
        except Exception as note_exc:
            logger.warning(NOTE_REFUSED_LOG, note_exc)
