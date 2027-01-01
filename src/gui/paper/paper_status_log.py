"""The Paper Trader's Trading Gate Activity: Live's ``StatusLog`` and ``StatusLogModel`` with ``log_at``.

``log_at`` is ``log`` under a stamp the caller gives, which a paper fill's line
needs for its fill time; every other line draws as Live's does.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from ..main_tabs.status_log_surface import DEFAULT_LOG_LEVEL, StatusLogModel

logger = logging.getLogger("acervator.gui")


class PaperStatusLogModel(StatusLogModel):
    """``StatusLogModel`` with ``log_at``: ``log`` under a stamp the caller gives."""

    def log_at(
        self,
        stamp: str,
        message: str,
        level: Any = DEFAULT_LOG_LEVEL,
        kind: Optional[str] = None,
    ) -> None:
        """Paint ``message`` under ``stamp``, or hold it under a pause as ``log`` does."""
        if self.paused:
            if len(self.pause_buffer) < self.pause_buffer_cap:
                self.pause_buffer.append((stamp, message, level, kind, None))
            return
        self.render(stamp, message, level, kind)


try:
    from ..widgets.status_log import StatusLog

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class PaperStatusLog(StatusLog):
        """Live's ``StatusLog`` with ``log_at``."""

        def log_at(
            self,
            stamp: str,
            message: str,
            level: str = "info",
            kind: Optional[str] = None,
        ) -> None:
            """``log`` under ``stamp`` instead of the clock: held under a pause, else rendered."""
            self._tell("log", message, level, kind)
            if self._paused:
                if len(self._pause_buffer) < self._pause_buffer_cap:
                    self._pause_buffer.append((stamp, message, level, kind, None))
                return
            self._render(stamp, message, level, kind)
