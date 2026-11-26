"""
FILE OWNER: CODER 1
PURPOSE: Unit tests for deterministic priority-queue behavior.
IMPLEMENTATION CHECKLIST:
- Add tests for equal-time insertion order, empty queue, length/truthiness, and invalid events.
- Keep tests independent of wall-clock time and random sampling.
"""

from orderrelay.simulation.event_queue import EventQueue
from orderrelay.simulation.events import Event


def test_events_pop_in_timestamp_order():
    queue = EventQueue()
    queue.push(Event(2.0, target_lp="x"))
    queue.push(Event(1.0, target_lp="x"))
    assert queue.pop().time == 1.0
    assert queue.pop().time == 2.0
