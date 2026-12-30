"""Stone Tablets — persistent historical OHLCV, append-only, checksummed.

Public API — the only names external callers should import:

    from src.trading.stone_tablets import (
        get_registry, StoneTabletsRegistry,
        SUPPORTED_TIMEFRAMES, NATIVE_TIMEFRAME,
    )
"""

from __future__ import annotations

from .registry import (
    NATIVE_TIMEFRAME,
    SUPPORTED_TIMEFRAMES,
    AvailabilityInfo,
    StoneTabletsRegistry,
    WindowStatus,
    get_registry,
    reset_registry_for_tests,
)

__all__ = [
    "AvailabilityInfo",
    "NATIVE_TIMEFRAME",
    "SUPPORTED_TIMEFRAMES",
    "StoneTabletsRegistry",
    "WindowStatus",
    "get_registry",
    "reset_registry_for_tests",
]
