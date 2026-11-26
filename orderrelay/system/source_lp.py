"""
FILE OWNER: CODER 3
PURPOSE: Poisson order/message source that schedules exponential inter-arrival events.
IMPLEMENTATION CHECKLIST:
- Sample inter-arrival intervals using the configured arrival rate in requests/second.
- Generate unique order IDs and preserve the original created_at timestamp through all stations.
- Schedule the next arrival only while within the configured simulation horizon (or let dispatcher cutoff handle it consistently).
- Use a reproducible random stream dedicated to arrivals, not a shared stream whose consumption changes when service logic changes.
- Test arrival generation, IDs, seed reproducibility, and zero/invalid rates.
"""

from random import Random
from orderrelay.simulation.logical_process import LogicalProcess
from orderrelay.simulation.events import Event


class SourceLP(LogicalProcess):
    def __init__(self, arrival_rate: float, rng: Random, first_target: str = "S1") -> None:
        super().__init__("SOURCE")
        self.arrival_rate = arrival_rate
        self.rng = rng
        self.first_target = first_target
        self.generated = 0

    def initialize(self) -> None:
        self._schedule_next()

    def _schedule_next(self) -> None:
        # Exponential inter-arrival time corresponds to a Poisson arrival process.
        from math import log
        u = self.rng.random()
        interval = -log(1.0 - u) / self.arrival_rate
        self.send(Event(self.local_virtual_time + interval, event_type="ARRIVAL",
                        target_lp=self.first_target,
                        payload={"order_id": self.generated + 1, "created_at": self.local_virtual_time}))
        self.generated += 1

    def handle_event(self, event: Event) -> None:
        self.local_virtual_time = event.time
        self._schedule_next()
