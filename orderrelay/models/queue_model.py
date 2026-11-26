"""Common queue model contract and state.

Owner: Coder 2.
AGREED (see docs/INTERFACE_CONTRACT.md) and IMPLEMENTED in this base class:
- K (`capacity`) = TOTAL system capacity (in service + waiting). None = unbounded.
- `servers` may be math.inf (M/M/inf). Waiting line is FIFO.
- admit(job, now) -> AdmissionResult. If `service_starts` is True the job began service now.
- service_completed(now) -> the next Job that STARTS service now (FIFO), or None.
  The model does not know WHICH job finished; QueueLP tracks that.
- The model never samples time or schedules events: QueueLP calls sample_service_time(rng)
  and schedules the completion. Models know nothing about OrderRelay.
- Time-weighted counters (busy_time, system_time) support utilization / mean-N checks;
  call finalize(now) at the end of a run before reading them.
TODO (Coder 2): unit tests for every boundary (see tests/test_queue_models.py), analytical
  comparison (verification/analytic.py), and change semantics here if the team picks a
  different K convention.
"""

import math
from collections import deque
from dataclasses import dataclass


@dataclass
class AdmissionResult:
    accepted: bool
    service_starts: bool = False
    reason: str | None = None


class QueueModel:
    def __init__(self, service_rate, servers=1, capacity=None):
        if service_rate <= 0:
            raise ValueError("service_rate must be > 0")
        if servers < 1:
            raise ValueError("servers must be >= 1")
        if capacity is not None and capacity < servers:
            raise ValueError("capacity (total) must be >= servers")
        self.service_rate = service_rate
        self.servers = servers
        self.capacity = capacity
        self.busy = 0
        self.waiting = deque()
        # counters
        self.arrivals = 0
        self.accepted = 0
        self.rejected = 0
        self.completed = 0
        # time-weighted integrals
        self.busy_time = 0.0      # integral of busy servers over time
        self.system_time = 0.0    # integral of jobs in system over time
        self._last_update = 0.0

    def sample_service_time(self, rng):
        return rng.expovariate(self.service_rate)

    def admit(self, job, now):
        self._advance(now)
        self.arrivals += 1
        if self.busy < self.servers:
            self.busy += 1
            self.accepted += 1
            return AdmissionResult(True, service_starts=True)
        if self.capacity is not None and self.system_size() >= self.capacity:
            self.rejected += 1
            return AdmissionResult(False, reason="capacity_full")
        self.waiting.append(job)
        self.accepted += 1
        return AdmissionResult(True)

    def service_completed(self, now):
        if self.busy == 0:
            raise RuntimeError("service_completed called with no busy server")
        self._advance(now)
        self.completed += 1
        if self.waiting:
            return self.waiting.popleft()   # a server stays busy with the next job
        self.busy -= 1
        return None

    def finalize(self, now):
        """Flush time-weighted integrals up to `now` (call at end of run)."""
        self._advance(now)

    def system_size(self):
        return self.busy + len(self.waiting)

    def _advance(self, now):
        if now < self._last_update:
            raise ValueError("time went backwards in queue model")
        dt = now - self._last_update
        self.busy_time += self.busy * dt
        self.system_time += self.system_size() * dt
        self._last_update = now
