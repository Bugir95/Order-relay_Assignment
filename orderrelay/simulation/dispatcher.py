"""Sequential and distributed dispatcher interfaces.

Owner: Coder 1.
IMPLEMENTED: SequentialDispatcher (one central timestamp-ordered queue).
Behaviour agreed in docs/INTERFACE_CONTRACT.md:
- Events with time <= end_time are processed (end_time itself is inclusive); later events
  stay in the queue. After run(), `now == end_time`.
- Equal timestamps are processed in the order they were scheduled (sequence number).
- Scheduling an event earlier than `now` raises ValueError.
TODO (Coder 1):
- Implement the distributed/partitioned dispatcher required by the project architecture.
- Define a causality/synchronization strategy before allowing LPs to execute concurrently.
- Do not run events out of timestamp order.
"""

import itertools
from dataclasses import replace


class SequentialDispatcher:
    def __init__(self, event_queue, end_time, trace=None):
        self.event_queue = event_queue
        self.end_time = end_time
        self.now = 0.0
        self.events_processed = 0
        self.trace = trace              # optional callable(event), called before each event
        self.logical_processes = {}
        self._sequence = itertools.count()

    def schedule_event(self, event):
        if event.time < self.now:
            raise ValueError(
                f"Event for {event.target_lp!r} at t={event.time} is before now={self.now}")
        self.event_queue.push(replace(event, sequence=next(self._sequence)))

    def run(self, logical_processes):
        for lp in logical_processes:
            if lp.lp_id in self.logical_processes:
                raise ValueError(f"Duplicate LP id {lp.lp_id!r}")
            self.logical_processes[lp.lp_id] = lp
            lp.bind_scheduler(self.schedule_event)
        for lp in logical_processes:
            lp.initialize()

        while not self.event_queue.is_empty():
            if self.event_queue.peek().time > self.end_time:
                break
            event = self.event_queue.pop()
            self.now = event.time
            lp = self.logical_processes.get(event.target_lp)
            if lp is None:
                raise KeyError(f"Event targets unknown LP {event.target_lp!r}")
            lp.local_virtual_time = event.time
            if self.trace is not None:
                self.trace(event)
            lp.handle_event(event)
            self.events_processed += 1

        self.now = self.end_time
        return {"events_processed": self.events_processed, "final_time": self.now}


class DistributedDispatcher:
    def __init__(self, end_time):
        raise NotImplementedError("Define partitioning and causality protocol before implementation.")
