"""Owner: Coder 1. All dispatchers must give identical results; async lifecycle behaviour."""

import asyncio

import pytest

from orderrelay.models.factory import create_queue_model
from orderrelay.simulation.dispatcher import AsyncDispatcher, SequentialDispatcher
from orderrelay.simulation.event_queue import EventQueue
from orderrelay.simulation.events import EventType
from orderrelay.simulation.logical_process import LogicalProcess
from orderrelay.simulation.runner import Simulation, SimulationOptions
from toy_network import run_toy


def fingerprint(dispatcher_type):
    model = create_queue_model("mmck", 1.0, servers=2, capacity=4)
    source, station, sink, stats = run_toy(model, 3.0, 300.0, seed=5, dispatcher_type=dispatcher_type)
    return (
        stats["events_processed"], source.count, len(sink.jobs), model.rejected,
        [(o.arrival_time, o.service_start_time, o.completion_time, o.outcome)
         for o in station.observations],
    )


def test_distributed_and_async_match_sequential_exactly():
    reference = fingerprint("sequential")
    assert reference[0] > 100
    assert fingerprint("distributed") == reference
    assert fingerprint("async") == reference


def test_stats_separate_virtual_and_wall_clock_time():
    *_, stats = run_toy(create_queue_model("mm1", 2.0), 1.0, 100.0)
    assert stats["final_time"] == 100.0
    assert stats["wall_clock_seconds"] >= 0
    assert stats["dispatcher_type"] == "sequential"
    assert "events_per_wall_second" in stats


def test_event_carries_source_lp():
    seen = []

    class Pinger(LogicalProcess):
        def initialize(self):
            self.send("other", EventType.MESSAGE_DELIVERY, {})

        def handle_event(self, event):
            pass

    class Other(Pinger):
        def initialize(self):
            pass

        def handle_event(self, event):
            seen.append(event.source_lp)

    SequentialDispatcher(EventQueue(), 1.0).run([Pinger("p"), Other("other")])
    assert seen == ["p"]


class Boom(LogicalProcess):
    def initialize(self):
        self.send(self.lp_id, EventType.TIMER, delay=1.0)

    def handle_event(self, event):
        raise RuntimeError("boom")


def test_async_handler_error_is_reraised_unwrapped():
    with pytest.raises(RuntimeError, match="boom"):
        AsyncDispatcher(EventQueue(), 10.0).run([Boom("b")])


class Slow(Boom):
    async def handle_event(self, event):
        await asyncio.sleep(5)


def test_async_timeout_and_async_handlers():
    with pytest.raises(TimeoutError):
        AsyncDispatcher(EventQueue(), 10.0, handler_timeout=0.05).run([Slow("s")])
    with pytest.raises(TypeError):                       # sync dispatcher refuses async handlers
        SequentialDispatcher(EventQueue(), 10.0).run([Slow("s")])


def test_simulation_rejects_bad_options_and_duplicate_lps():
    with pytest.raises(ValueError):
        Simulation(SimulationOptions(dispatcher_type="quantum"))
    sim = Simulation()
    sim.add_logical_process(Boom("x"))
    with pytest.raises(ValueError):
        sim.add_logical_process(Boom("x"))
