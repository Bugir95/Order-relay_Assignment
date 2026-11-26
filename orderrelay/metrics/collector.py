"""Collect station-level and end-to-end performance metrics.

Owner: Coder 3.
TODO:
- Server utilization: busy server-time / (server count * measured interval) for finite pools;
  define a separate convention for M/M/∞.
- Drop rate: define separate denominators for orders refused at S4/S5 and notification
  messages dropped at S6.
- Mean response time: define whether reported per-station and end-to-end, and whether
  measured from request arrival to HTTP ACK or through the six-station message flow.
- Exclude warm-up observations from steady-state summaries.
- Keep raw observations for confidence intervals; do not only store averages.
"""

class MetricsCollector:
    def __init__(self):
        self.station_observations = {}
        self.order_outcomes = []
        self.notification_outcomes = []

    def record(self, event):
        raise NotImplementedError

    def summarize(self):
        raise NotImplementedError
