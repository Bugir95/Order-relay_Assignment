"""
FILE OWNER: CODER 1
PURPOSE: Priority queue that returns the earliest DES event first.
IMPLEMENTATION CHECKLIST:
- Implement push/pop/peek/length/empty behavior and clear errors on popping an empty queue.
- Guarantee ordering by (event.time, event.sequence).
- Add tests for timestamp ordering, equal timestamps, many events, and empty queue behavior.
"""

import heapq
from .events import Event


class EventQueue:
    """Min-priority queue ordered by (virtual timestamp, insertion sequence)."""

    def __init__(self) -> None:
        self._heap: list[Event] = []

    def push(self, event: Event) -> None:
        heapq.heappush(self._heap, event)

    def pop(self) -> Event:
        return heapq.heappop(self._heap)

    def __bool__(self) -> bool:
        return bool(self._heap)

    def __len__(self) -> int:
        return len(self._heap)
