"""Owner: Coder 1. Basic EventQueue / dispatcher ordering tests (extend as needed)."""

import pytest

from orderrelay.simulation.dispatcher import SequentialDispatcher
from orderrelay.simulation.event_queue import EventQueue
from orderrelay.simulation.events import Event, EventType
from orderrelay.simulation.logical_process import LogicalProcess


def test_events_pop_in_time_order():
    q = EventQueue()
    q.push(Event(2.0, 0, "a", "X"))
    q.push(Event(1.0, 1, "a", "X"))
    assert q.pop().time == 1.0
    assert q.pop().time == 2.0
    assert q.is_empty()


def test_equal_times_pop_in_sequence_order():
    q = EventQueue()
    q.push(Event(1.0, 5, "a", "second"))
    q.push(Event(1.0, 3, "a", "first"))
    assert [q.pop().event_type for _ in range(2)] == ["first", "second"]


def test_empty_queue_errors():
    q = EventQueue()
    with pytest.raises(IndexError):
        q.pop()
    with pytest.raises(IndexError):
        q.peek()


def test_event_rejects_bad_time():
    with pytest.raises(ValueError):
        Event(-1.0, 0, "a", "X")
    with pytest.raises(ValueError):
        Event(float("inf"), 0, "a", "X")


class Recorder(LogicalProcess):
    def __init__(self, lp_id):
        super().__init__(lp_id)
        self.seen = []

    def initialize(self):
        self.send(self.lp_id, EventType.TIMER, {"n": 1}, delay=1.0)
        self.send(self.lp_id, EventType.TIMER, {"n": 2}, delay=1.0)  # same time: FIFO
        self.send(self.lp_id, EventType.TIMER, {"n": 3}, delay=99.0)  # after end_time

    def handle_event(self, event):
        self.seen.append((self.now, event.payload["n"]))


def test_dispatcher_orders_ties_and_respects_end_time():
    lp = Recorder("r")
    d = SequentialDispatcher(EventQueue(), end_time=10.0)
    result = d.run([lp])
    assert lp.seen == [(1.0, 1), (1.0, 2)]
    assert result == {"events_processed": 2, "final_time": 10.0}
    assert len(d.event_queue) == 1          # the t=99 event was never processed


def test_dispatcher_rejects_events_in_the_past():
    d = SequentialDispatcher(EventQueue(), end_time=10.0)
    d.now = 5.0
    with pytest.raises(ValueError):
        d.schedule_event(Event(1.0, 0, "r", "X"))
