"""retry.py — the one retry loop the exchange paths share.

Three call sites used to carry their own loop: the ``ccxt_connector``
decorator, the ``sync_connect`` market-load loop, and the Stone Tablet
fetcher. They disagree on attempt count, delay schedule, which
exceptions are transient, and whether exhaustion raises or is reported.
Those four are parameters here, never defaults, so a site states its
policy at the call and cannot inherit another site's.

``is_retryable``, ``delay_for`` and ``attempts`` are required keywords
for that reason. Nothing in this module may be applied to an order
submission — see TD-014 in ``src/exchange/ccxt_connector.py``.
"""

from __future__ import annotations

import asyncio
from src.simulator.clone.bubble import clock_time as time
from collections.abc import Awaitable, Callable
from typing import Optional, TypeVar

T = TypeVar("T")

FailureHook = Callable[[BaseException, int, bool, float], None]
"""Called on every failed attempt as ``(exc, attempt, will_retry, delay)``.
``attempt`` counts from 0. ``delay`` is 0.0 when ``will_retry`` is False."""


def retry_any(exc: BaseException) -> bool:
    """Retryable predicate that accepts every exception."""
    del exc
    return True


def exponential_delay(base_delay: float) -> Callable[[int], float]:
    """Schedule ``base_delay * 2 ** attempt``, attempt counted from 0."""

    def schedule(attempt: int) -> float:
        return base_delay * (2**attempt)

    return schedule


def linear_delay(step: float) -> Callable[[int], float]:
    """Schedule ``step * (attempt + 1)``, attempt counted from 0."""

    def schedule(attempt: int) -> float:
        return step * (attempt + 1)

    return schedule


def _delay_after_failure(
    exc: BaseException,
    attempt: int,
    attempts: int,
    is_retryable: Callable[[BaseException], bool],
    delay_for: Callable[[int], float],
    on_failure: Optional[FailureHook],
) -> Optional[float]:
    """Return the delay before the next attempt, or None to re-raise.

    The final attempt never yields a delay, so no caller waits for a
    retry it will not make.
    """
    retryable = is_retryable(exc)
    will_retry = retryable and attempt < attempts - 1
    delay = delay_for(attempt) if will_retry else 0.0
    if on_failure is not None:
        on_failure(exc, attempt, will_retry, delay)
    return delay if will_retry else None


def _check_attempts(attempts: int) -> None:
    """Reject an attempt budget that would call the operation zero times."""
    if attempts < 1:
        raise ValueError(f"attempts must be >= 1, got {attempts}")


async def retry_async(
    op: Callable[[], Awaitable[T]],
    *,
    attempts: int,
    delay_for: Callable[[int], float],
    is_retryable: Callable[[BaseException], bool],
    on_failure: Optional[FailureHook] = None,
) -> T:
    """Await ``op()`` up to ``attempts`` times, re-raising the last error.

    ``op`` is called fresh per attempt. A non-retryable exception raises
    immediately. Waits with ``asyncio.sleep``.
    """
    _check_attempts(attempts)
    attempt = 0
    while True:
        try:
            return await op()
        except Exception as exc:
            delay = _delay_after_failure(
                exc, attempt, attempts, is_retryable, delay_for, on_failure
            )
            if delay is None:
                raise
            await asyncio.sleep(delay)
            attempt += 1


def retry_sync(
    op: Callable[[], T],
    *,
    attempts: int,
    delay_for: Callable[[int], float],
    is_retryable: Callable[[BaseException], bool],
    on_failure: Optional[FailureHook] = None,
) -> T:
    """Call ``op()`` up to ``attempts`` times, re-raising the last error.

    Blocking counterpart of :func:`retry_async`; waits with ``time.sleep``.
    """
    _check_attempts(attempts)
    attempt = 0
    while True:
        try:
            return op()
        except Exception as exc:
            delay = _delay_after_failure(
                exc, attempt, attempts, is_retryable, delay_for, on_failure
            )
            if delay is None:
                raise
            time.sleep(delay)
            attempt += 1
