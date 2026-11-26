"""Priority queue ordered by (virtual timestamp, insertion sequence).

Owner: Coder 1.
IMPLEMENTED: push/pop/peek, ordering by Event (time, sequence).
The queue does NOT assign sequence numbers or know the current time; the dispatcher does
both (it rejects events scheduled in the past before pushing).
TODO (Coder 1): extend tests/test_event_queue.py if the distributed dispatcher needs more.
"""

import heapq

class EventQueue:
    def __init__(self):
        self._heap = []

    def push(self, event):
        heapq.heappush(self._heap, event)

    def pop(self):
        if not self._heap:
            raise IndexError("pop from empty EventQueue")
        return heapq.heappop(self._heap)

    def peek(self):
        if not self._heap:
            raise IndexError("peek at empty EventQueue")
        return self._heap[0]

    def __len__(self):
        return len(self._heap)

    def is_empty(self):
        return not self._heap
