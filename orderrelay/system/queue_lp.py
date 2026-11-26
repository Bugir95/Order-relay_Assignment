"""
FILE OWNER: CODER 2 (generic queue mechanics); Coder 3 adds station policy through composition/subclasses
PURPOSE: Generic station LP that applies a QueueModel, schedules service completions, and forwards completed jobs.
IMPLEMENTATION CHECKLIST:
- Handle ARRIVAL and SERVICE_COMPLETE events; reject unknown event types explicitly.
- Maintain FIFO waiting jobs and busy-server state consistent with the selected QueueModel.
- On service start, sample Exp(mu) and schedule SERVICE_COMPLETE at current virtual time + sampled duration; never use asyncio.sleep().
- On completion, release one server, update busy-time integrals, forward the completed payload to next_lp, then start the next FIFO job if present.
- Preserve order_id, created_at, station arrival/start/completion timestamps, attempt counts, and message metadata.
- Handle finite-capacity drops and record structured station-level counters without printing inside event handlers.
- Account busy time correctly when the simulation ends before a service completion.
- Keep payment retries, shipper re-offers, and notification drop semantics outside generic queue admission.
"""

from collections import deque
from random import Random
from orderrelay.simulation.logical_process import LogicalProcess
from orderrelay.simulation.events import Event
from orderrelay.models.queue_model import QueueModel


class QueueLP(LogicalProcess):
    """Generic queue station. Extend/compose for station-specific business rules."""

    def __init__(self, lp_id: str, service_rate: float, model: QueueModel,
                 rng: Random, next_lp: str, is_sink: bool = False) -> None:
        super().__init__(lp_id)
        self.service_rate = service_rate
        self.model = model
        self.rng = rng
        self.next_lp = next_lp
        self.waiting = deque()
        self.busy_servers = 0
        self.is_sink = is_sink
        self.completed = 0
        self.dropped = 0
        self.busy_time = 0.0
        self.last_busy_update = 0.0
        self.response_times: list[float] = []

    def initialize(self) -> None:
        pass

    def handle_event(self, event: Event) -> None:
        # TODO: implement ARRIVAL and SERVICE_COMPLETE.
        # Track arrival timestamp per job; schedule completion at t + Exp(service_rate).
        # When service completes, forward the job to next_lp.
        raise NotImplementedError

    def _sample_service_time(self) -> float:
        from math import log
        u = self.rng.random()
        return -log(1.0 - u) / self.service_rate
