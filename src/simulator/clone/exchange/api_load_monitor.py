"""Per-exchange API load telemetry, read from a connector's worker runs or the APIInteractionLog.

``sample`` derives calls-per-minute over a trailing window, the P95 of the
venue's own answer and of the wait for a connector worker, the share of the
window that worker was busy, the calls its queue refused, and the pace of the
exchange's shared reads.
``should_allow_new_phantom_set`` refuses a new phantom set whose projected CPM
would breach ``DEFAULT_CEILING_CPM``, and no call here mutates the log or
throttles the connector.
"""

from __future__ import annotations

import logging
from src.simulator.clone.bubble import clock_time as time
from dataclasses import dataclass
from typing import Optional
from src.simulator.clone.bubble import SimulatorRefusal

logger = logging.getLogger("acervator.api_load_monitor")


DEFAULT_CEILING_CPM = 600.0  # 10 rps × 60 s (matches connector 100 ms floor)
DEFAULT_SAFETY_PCT = 0.75  # refuse new phantoms above this
DEFAULT_WINDOW_SECONDS = 60.0

# One worker serves every sync call on a connector, so the calls a connector can
# serve in a window is bounded by how long the venue takes, not by the request
# floor DEFAULT_CEILING_CPM is derived from.
SERIAL_WORKERS_PER_CONNECTOR = 1

# One phantom costs about one `fetch_ohlcv` per candle on its own
# timeframe, which is fewer calls per minute above 1m.
PHANTOM_CPM_ESTIMATE_PER_TF = 1.0


def _percentile(entries: list, field: str, share: float) -> float:
    """The ``share`` percentile of ``field`` across ``entries``, 0.0 when empty."""
    values = sorted(float(e.get(field, 0) or 0) for e in entries)
    if not values:
        return 0.0
    return values[max(0, min(len(values) - 1, int(len(values) * share)))]


@dataclass
class LoadReading:
    """Snapshot of one exchange's recent API load, and the pace of its shared reads."""

    exchange: str
    window_seconds: float
    call_count: int
    calls_per_minute: float
    p95_latency_ms: float
    load_score: float  # in [0, 1] against ceiling
    ceiling_cpm: float
    p95_queued_ms: float = 0.0
    worker_busy_pct: float = 0.0
    queue_refusals: int = 0
    reads_pace_s: float = 0.0
    reads_interval_s: float = 0.0
    max_latency_ms: float = 0.0


class APILoadMonitor:
    """Read-only telemetry over the shared APIInteractionLog."""

    def __init__(
        self,
        ceiling_cpm: float = DEFAULT_CEILING_CPM,
        safety_pct: float = DEFAULT_SAFETY_PCT,
        window_seconds: float = DEFAULT_WINDOW_SECONDS,
    ):
        self._ceiling_cpm = float(ceiling_cpm)
        self._safety_pct = float(safety_pct)
        self._window_s = float(window_seconds)

    @property
    def ceiling_cpm(self) -> float:
        return self._ceiling_cpm

    @property
    def safety_pct(self) -> float:
        return self._safety_pct

    def _api_log(self):
        """Late import so headless tests can stub the log module."""
        from .api_logger import get_api_log

        return get_api_log()

    def _window_entries(self, exchange: str) -> list:
        now = time.time()
        cutoff = now - self._window_s
        try:
            all_entries = self._api_log().get_for_exchange(exchange, count=10_000)
        except Exception as _exc:  # noqa: BLE001 - probe best-effort
            logger.debug("api_log.get_for_exchange failed for %s: %s", exchange, _exc)
            return []
        return [e for e in all_entries if float(e.get("timestamp", 0) or 0) >= cutoff]

    def sample(self, exchange: str, connector=None) -> LoadReading:
        """Compute a snapshot reading for one exchange.

        With a connector that answers ``worker_runs``, the figures read every call its
        worker ran in the window, a call still running included, and
        ``worker_busy_pct`` is the share of the window those calls held it. Without
        one, the API log's entries stand in. ``load_score`` is the worse of that share
        and the calls-per-minute score, because a refused call is in neither and so
        reads as idleness in the count alone.
        """
        raise SimulatorRefusal("the Simulator reaches no venue", exchange, connector)

    def _worker_runs(self, connector) -> Optional[list]:
        """``connector.worker_runs`` over this monitor's window, None without one."""
        reader = getattr(connector, "worker_runs", None)
        return None if reader is None else list(reader(self._window_s))

    @staticmethod
    def _shared_reads(exchange: str):
        """The ``SharedReads`` of ``exchange`` in ``get_data_pool``'s pool."""
        from .data_pool import get_data_pool

        return get_data_pool().shared_reads(exchange)

    @staticmethod
    def _queue_load(connector) -> dict:
        """``connector.sync_queue_load()``, or an empty reading without one."""
        reader = getattr(connector, "sync_queue_load", None)
        if reader is None:
            return {}
        try:
            load = reader()
        except Exception as exc:  # noqa: BLE001 - telemetry best-effort
            logger.debug("sync_queue_load failed: %s", exc)
            return {}
        return load if isinstance(load, dict) else {}

    def load_score(self, exchange: str) -> float:
        """Convenience: just the [0, 1] score."""
        return self.sample(exchange).load_score

    def projected_cpm_with_new_phantoms(self, exchange: str, tf_count: int) -> float:
        """Estimate current CPM plus what a new N-phantom set adds."""
        current = self.sample(exchange).calls_per_minute
        added = max(0, int(tf_count)) * PHANTOM_CPM_ESTIMATE_PER_TF
        return current + added

    def should_allow_new_phantom_set(
        self, exchange: str, tf_count: int
    ) -> tuple[bool, str]:
        """Decide whether spawning a fresh phantom set is safe.

        Returns ``(allow, reason)``. ``allow=False`` when the projected
        post-spawn CPM exceeds ``safety_pct × ceiling_cpm``. The reason
        string is intended for operator display.
        """
        if tf_count <= 0:
            return True, "no phantoms requested"
        reading = self.sample(exchange)
        threshold = self._safety_pct * self._ceiling_cpm
        added = tf_count * PHANTOM_CPM_ESTIMATE_PER_TF
        projected = reading.calls_per_minute + added
        if projected <= threshold:
            return True, (
                f"OK — projected {projected:.0f} CPM "
                f"(threshold {threshold:.0f} = "
                f"{int(self._safety_pct * 100)} % of "
                f"{self._ceiling_cpm:.0f})"
            )
        return False, (
            f"REFUSED — projected {projected:.0f} CPM would exceed "
            f"safety threshold {threshold:.0f} "
            f"({int(self._safety_pct * 100)} % of "
            f"{self._ceiling_cpm:.0f}). Current load: "
            f"{reading.calls_per_minute:.0f} CPM "
            f"({int(reading.load_score * 100)} %). Try again after "
            f"load drops, or reduce the phantom timeframe count."
        )


# Process-wide shared monitor

_GLOBAL_MONITOR: Optional[APILoadMonitor] = None


def get_load_monitor() -> APILoadMonitor:
    global _GLOBAL_MONITOR
    if _GLOBAL_MONITOR is None:
        _GLOBAL_MONITOR = APILoadMonitor()
    return _GLOBAL_MONITOR
