"""Routing hooks: how a station hands a job on, or deals with a rejection.

Owner: Coder 3 (application layer).
AGREED: QueueLP is generic. When a job COMPLETES or is REJECTED, QueueLP calls the router;
the router (application code) decides what happens next -- forward, retry with backoff,
cancel, notify -- by calling `station.send(...)`. This is how S4 retries, S5 reoffers and
"reject" paths are built WITHOUT putting business rules inside QueueLP or the queue models.
"""

from orderrelay.simulation.events import EventType


class Router:
    def on_completed(self, station, job, now):
        raise NotImplementedError

    def on_rejected(self, station, job, now, reason):
        """Default: the job is simply lost (the station already records the rejection)."""
        pass


class ForwardRouter(Router):
    """Default router: send completed jobs to `next_lp` as an ARRIVAL; do nothing if None."""

    def __init__(self, next_lp=None):
        self.next_lp = next_lp

    def on_completed(self, station, job, now):
        if self.next_lp is not None:
            station.send(self.next_lp, EventType.ARRIVAL, {"job": job})
