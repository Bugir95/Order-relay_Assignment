"""Base class for simulation Logical Processes (LPs).

Owner: Coder 1.
AGREED (see docs/INTERFACE_CONTRACT.md):
- The dispatcher sets `local_virtual_time` to the event's time right before calling
  `handle_event`, so `self.now` is always "the time of the event being handled".
- LPs create events with `self.send(...)`; they never assign sequence numbers.
- `send(..., delay=d)` schedules at `now + d`; d must be >= 0 (no events in the past).
TODO (Coder 1): causality checks for the distributed dispatcher.
"""

from .events import Event


class LogicalProcess:
    def __init__(self, lp_id):
        self.lp_id = lp_id
        self.local_virtual_time = 0.0
        self._schedule = None

    @property
    def now(self):
        return self.local_virtual_time

    def bind_scheduler(self, schedule_callback):
        self._schedule = schedule_callback

    def send_event(self, event):
        if self._schedule is None:
            raise RuntimeError("LP is not registered with a dispatcher")
        self._schedule(event)

    def send(self, target_lp, event_type, payload=None, delay=0.0):
        """Schedule an event for `target_lp` at now + delay (the usual way to emit events)."""
        if delay < 0:
            raise ValueError(f"delay must be >= 0, got {delay!r}")
        self.send_event(Event(self.now + delay, 0, target_lp, event_type, payload or {}, self.lp_id))

    def initialize(self):
        raise NotImplementedError

    def handle_event(self, event):
        raise NotImplementedError
