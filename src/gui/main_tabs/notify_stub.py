"""Relay for a legacy notify call: renders it into the Trading Gate Activity."""

from __future__ import annotations

import logging

logger = logging.getLogger("acervator.gui")


class _NotifyStub:
    def __init__(self, status_log):
        self._log = status_log

    def notify(self, *args, **kwargs):
        # Accepts either legacy argument order and coerces to one string.
        try:
            parts = [str(a) for a in args if a is not None]
            parts += [f"{k}={v}" for k, v in kwargs.items() if v is not None]
            msg = " | ".join(parts) if parts else ""
            if msg and self._log is not None:
                _doc = self._log.document()
                _rev = _doc.revision()
                write = getattr(self._log, "notice", self._log.append)
                write(f"[notification] {msg}")
                import contextlib

                with contextlib.suppress(Exception):
                    from src.core.signal_contract import emit as _tr_emit

                    _tr_emit(
                        "trading.12.006.postcondition.notification_relayed",
                        actual=_doc.revision() != _rev,
                        expected=True,
                        context={
                            "parts": len(parts),
                            "chars": len(msg),
                            "blocks": _doc.blockCount(),
                            "revision": _doc.revision(),
                        },
                    )
        except Exception as relay_exc:
            logger.warning(
                "notification not relayed to the Trading Gate Activity (%s: %s); the "
                "operator is told nothing about it",
                type(relay_exc).__name__,
                relay_exc,
            )
