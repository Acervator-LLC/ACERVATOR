"""The Back Test run a context works in; Live's process-wide accessors answer its objects while one is set."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Iterator, Optional

_RUN: ContextVar[Optional[Any]] = ContextVar("sim_run", default=None)


def current_run() -> Optional[Any]:
    """The run ``entered`` set for this context, None on every thread Live runs."""
    return _RUN.get()


@contextmanager
def entered(run: Any) -> Iterator[Any]:
    """Set ``run`` as ``current_run`` for the block, and unset it on leaving."""
    token = _RUN.set(run)
    try:
        yield run
    finally:
        _RUN.reset(token)
