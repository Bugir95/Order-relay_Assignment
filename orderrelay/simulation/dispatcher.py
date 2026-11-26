"""
FILE OWNER: CODER 1
PURPOSE: Sequential DES scheduler and logical-process event delivery.
IMPLEMENTATION CHECKLIST:
- Register LPs uniquely and reject events addressed to unknown LP IDs with a useful error.
- Initialize every LP exactly once, then process events in global timestamp order.
- Enforce causality: no event may be scheduled before current virtual time.
- Implement inclusive/exclusive end-time policy explicitly and test it.
- Track event counts and final virtual time; support reset or construct a fresh dispatcher per replication.
- Define the common dispatcher contract before adding async/distributed execution.
"""

from .event_queue import EventQueue
from .events import Event
from .logical_process import LogicalProcess


class Dispatcher:
    """Sequential DES dispatcher. Virtual time advances to each event timestamp."""

    def __init__(self, end_time: float) -> None:
        self.end_time = end_time
        self.virtual_time = 0.0
        self.event_queue = EventQueue()
        self.processes: dict[str, LogicalProcess] = {}
        self.events_processed = 0

    def register(self, process: LogicalProcess) -> None:
        if process.lp_id in self.processes:
            raise ValueError(f"Duplicate LP id: {process.lp_id}")
        self.processes[process.lp_id] = process
        process.bind(self)

    def schedule(self, event: Event) -> None:
        self.event_queue.push(event)

    def run(self) -> None:
        for process in self.processes.values():
            process.initialize()

        while self.event_queue:
            event = self.event_queue.pop()
            if event.time > self.end_time:
                break
            if event.time < self.virtual_time:
                raise RuntimeError("Causality error: event scheduled in the past")
            self.virtual_time = event.time
            process = self.processes[event.target_lp]
            process.local_virtual_time = event.time
            process.handle_event(event)
            self.events_processed += 1
