"""
FILE OWNER: CODER 3
PURPOSE: Collect and calculate performance metrics and accounting invariants.
IMPLEMENTATION CHECKLIST:
- Calculate per-station utilization using busy-time / (server_count × observation_window) for finite-server stations.
- For M/M/∞, report mean number busy or a clearly defined aggregate measure rather than dividing by an arbitrary server count.
- Report station-level blocked/drop rate and end-to-end order loss with explicitly stated denominators.
- Calculate mean response time from the agreed event boundaries and optionally per-station waiting/service times.
- Apply warm-up cutoff consistently to observations and time-integral metrics.
- Add conservation checks: arrivals = completed + currently present + rejected/dropped, adjusted for retries and message/order units.
- Return machine-readable results; leave formatting/plots to reporting code.
"""

class MetricsCollector:
    """Collect raw counters/timestamps; derive metrics after the run."""

    def __init__(self) -> None:
        self.total_arrivals = 0
        self.total_dropped_orders = 0
        self.total_dropped_messages = 0
        self.completed_orders = 0

    def server_utilization(self, busy_server_time: float, server_count: int,
                           observation_time: float) -> float:
        if observation_time <= 0 or server_count <= 0:
            return 0.0
        return busy_server_time / (server_count * observation_time)

    def drop_rate(self) -> float:
        if self.total_arrivals == 0:
            return 0.0
        return self.total_dropped_orders / self.total_arrivals

    def mean_response_time(self, response_times: list[float]) -> float:
        if not response_times:
            return 0.0
        return sum(response_times) / len(response_times)
