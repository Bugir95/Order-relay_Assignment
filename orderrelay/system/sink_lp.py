"""Sink for completed/terminal messages and order outcomes.

Owner: Coder 3.
TODO:
- Receive successful terminal outcomes and record end-to-end response time.
- Record terminal cancellation/drop outcomes separately.
- Preserve the order ID and originating timestamp for accounting invariants.
- Do not count notification-message drops as dropped orders.
"""

from orderrelay.simulation.logical_process import LogicalProcess

class SinkLP(LogicalProcess):
    def initialize(self):
        pass

    def handle_event(self, event):
        raise NotImplementedError
