"""Generic queue-station Logical Process wrapper.

Owner: Coder 2 (queue behavior) + Coder 3 (application integration).
AGREED (see docs/INTERFACE_CONTRACT.md) and IMPLEMENTED:
- ARRIVAL event: payload["job"] is a Job. The LP calls queue_model.admit(); if service starts
  it samples Exp(mu) from its own rng and schedules SERVICE_COMPLETE to itself at now + s.
- SERVICE_COMPLETE event: starts the next waiting job (if any), THEN calls
  router.on_completed(...). Rejected arrivals call router.on_rejected(...).
- Method names follow the assignment's reference "Server" design: arrival(), begin_service(),
  end_service() (the "Processing event" notifications/logs = router calls + observations).
- One StationObservation per job outcome is appended to `self.observations`
  (raw data for metrics; times are virtual seconds).
TODO:
- Coder 2: test the LP against analytical results (see verification/).
- Coder 3: supply routers for S1-S6 (retries/reoffers are done in a Router, not here).
"""

from dataclasses import dataclass

from orderrelay.simulation.events import EventType
from orderrelay.simulation.logical_process import LogicalProcess
from .router import ForwardRouter


@dataclass
class StationObservation:
    job: object
    arrival_time: float
    outcome: str = "pending"            # "completed" or "rejected"
    service_start_time: float | None = None
    completion_time: float | None = None
    reason: str | None = None           # rejection reason


class QueueLP(LogicalProcess):
    def __init__(self, lp_id, queue_model, rng, router=None, next_lp=None):
        super().__init__(lp_id)
        self.queue_model = queue_model
        self.rng = rng
        self.router = router if router is not None else ForwardRouter(next_lp)
        self.observations = []
        self._open = {}                 # Job -> StationObservation (jobs still in the station)

    def initialize(self):
        pass

    def handle_event(self, event):
        job = event.payload["job"]
        if event.event_type == EventType.ARRIVAL:
            self.arrival(job)
        elif event.event_type == EventType.SERVICE_COMPLETE:
            self.end_service(job)
        else:
            raise ValueError(f"{self.lp_id}: unexpected event type {event.event_type!r}")

    def arrival(self, job):
        now = self.now
        obs = StationObservation(job, arrival_time=now)
        result = self.queue_model.admit(job, now)
        if not result.accepted:
            obs.outcome, obs.reason = "rejected", result.reason
            self.observations.append(obs)
            self.router.on_rejected(self, job, now, result.reason)
            return
        self._open[job] = obs
        if result.service_starts:
            self.begin_service(job)

    def begin_service(self, job):
        self._open[job].service_start_time = self.now
        duration = self.queue_model.sample_service_time(self.rng)
        self.send(self.lp_id, EventType.SERVICE_COMPLETE, {"job": job}, delay=duration)

    def end_service(self, job):
        now = self.now
        obs = self._open.pop(job)
        obs.outcome, obs.completion_time = "completed", now
        self.observations.append(obs)
        next_job = self.queue_model.service_completed(now)
        if next_job is not None:
            self.begin_service(next_job)
        self.router.on_completed(self, job, now)
