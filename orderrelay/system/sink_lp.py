"""
FILE OWNER: CODER 3
PURPOSE: Terminal LP that records successful end-to-end completions.
IMPLEMENTATION CHECKLIST:
- Record completed order/message IDs and arrival timestamps at the sink.
- Calculate end-to-end response time using the agreed start/end definition.
- Distinguish completed orders from notification messages and avoid double-counting retries.
- Expose structured observations to the metrics collector; do not print from event handlers.
- Test duplicate IDs, completion accounting, and response-time calculation.
"""

from orderrelay.simulation.logical_process import LogicalProcess
from orderrelay.simulation.events import Event


class SinkLP(LogicalProcess):
    def __init__(self) -> None:
        super().__init__("SINK")
        self.received = 0
        self.completed_order_ids: list[int] = []

    def initialize(self) -> None:
        pass

    def handle_event(self, event: Event) -> None:
        self.received += 1
        order_id = event.payload.get("order_id")
        if order_id is not None:
            self.completed_order_ids.append(order_id)
