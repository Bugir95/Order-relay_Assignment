"""Timestamped events exchanged between logical processes.

Owner: Coder 1.
AGREED (see docs/INTERFACE_CONTRACT.md): the Event fields below (time, source, destination,
payload, as the assignment's Event definition requires), the EventType names,
and the rule that LPs leave `sequence` at 0 -- the dispatcher assigns the real value.
TODO (Coder 1):
- Add source LP / trace metadata only if the distributed dispatcher really needs it.
- Keep payload data separate from scheduler metadata.
"""

import math
from dataclasses import dataclass, field
from typing import Any


class EventType:
    """Shared event-type names. Add new names here, not as ad-hoc strings elsewhere."""
    ARRIVAL = "ARRIVAL"                    # a job/message arrives at an LP
    SERVICE_COMPLETE = "SERVICE_COMPLETE"  # a station finished serving a job (sent to itself)
    RETRY = "RETRY"                        # a scheduled retry/backoff expiry
    MESSAGE_DELIVERY = "MESSAGE_DELIVERY"  # application message between LPs
    TIMER = "TIMER"                        # generic self-wakeup (e.g. source's next arrival)


@dataclass(order=True, frozen=True)
class Event:
    time: float
    sequence: int
    target_lp: str = field(compare=False)
    event_type: str = field(compare=False)
    payload: dict[str, Any] = field(default_factory=dict, compare=False)
    source_lp: str | None = field(default=None, compare=False)   # sender (set by LogicalProcess.send)

    def __post_init__(self):
        if not math.isfinite(self.time) or self.time < 0:
            raise ValueError(f"Event time must be finite and >= 0, got {self.time!r}")
