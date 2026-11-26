"""
FILE OWNER: CODER 1
PURPOSE: Immutable or controlled event data structure with deterministic ordering.
IMPLEMENTATION CHECKLIST:
- Keep virtual timestamp and stable sequence number as the ordering keys; event type, destination, and payload must not affect heap ordering.
- Validate non-negative finite timestamps and required target/event fields.
- Define constants or an enum for supported event types after agreeing with Coders 2 and 3.
- Consider an explicit sequence allocator owned by the dispatcher/queue so separate replications are isolated and reproducible.
- Add tests for equal-time FIFO tie-breaking, invalid times, and payload isolation.
"""

from dataclasses import dataclass, field
from typing import Any
from itertools import count

_sequence = count()


@dataclass(order=True)
class Event:
    time: float
    sequence: int = field(default_factory=lambda: next(_sequence))
    event_type: str = field(compare=False, default="")
    target_lp: str = field(compare=False, default="")
    payload: dict[str, Any] = field(compare=False, default_factory=dict)

    def __post_init__(self) -> None:
        if self.time < 0:
            raise ValueError("Event time cannot be negative.")
