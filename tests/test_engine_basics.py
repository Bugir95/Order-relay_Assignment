"""Shared smoke tests: the agreed interfaces work together (Source -> QueueLP -> Sink).

Not a replacement for each owner's own tests. The analytic checks here are loose sanity
checks; precise verification belongs to Coder 2 (orderrelay/verification/).
"""

from orderrelay.models.factory import create_queue_model
from orderrelay.rng import RandomStreams, replication_seed
from orderrelay.simulation.dispatcher import SequentialDispatcher
from orderrelay.simulation.event_queue import EventQueue
from orderrelay.simulation.events import EventType
from orderrelay.system.queue_lp import QueueLP
from orderrelay.system.router import Router
from toy_network import ToySource, run_toy


def test_source_to_sink_through_mm1_matches_theory_loosely():
    model = create_queue_model("mm1", 2.0)
    source, station, sink, stats = run_toy(model, arrival_rate=1.0, end_time=20_000.0)
    assert abs(model.busy_time / 20_000.0 - 0.5) < 0.03          # utilization = rho = 0.5
    assert abs(model.system_time / 20_000.0 - 1.0) < 0.1         # mean number = rho/(1-rho) = 1
    assert len(sink.jobs) + model.system_size() == source.count  # nothing lost


def test_erlang_loss_blocking_matches_theory_loosely():
    model = create_queue_model("mmnn", 1.0, servers=3, capacity=3)
    source, station, sink, stats = run_toy(model, arrival_rate=3.0, end_time=20_000.0)
    blocking = model.rejected / model.arrivals
    assert abs(blocking - 0.346) < 0.02                           # Erlang B(3, a=3) = 4.5/13


def test_router_receives_rejections():
    class Counting(Router):
        def __init__(self):
            self.rejected = 0
        def on_completed(self, station, job, now):
            pass
        def on_rejected(self, station, job, now, reason):
            self.rejected += 1
    router = Counting()
    streams = RandomStreams(1)
    model = create_queue_model("mmnn", 1.0, servers=1, capacity=1)
    station = QueueLP("S", model, streams.stream("s"), router=router)
    source = ToySource("src", "S", 5.0, streams.stream("a"))
    SequentialDispatcher(EventQueue(), 200.0).run([source, station])
    assert router.rejected == model.rejected > 0


def test_same_seed_is_reproducible_and_streams_are_independent():
    a, b = RandomStreams(7), RandomStreams(7)
    assert [a.stream("x").random() for _ in range(3)] == [b.stream("x").random() for _ in range(3)]
    assert RandomStreams(7).stream("x").random() != RandomStreams(7).stream("y").random()
    assert replication_seed(1, 0) != replication_seed(1, 1)
    r1 = run_toy(create_queue_model("mm1", 2.0), 1.0, 500.0, seed=3)[0].count
    r2 = run_toy(create_queue_model("mm1", 2.0), 1.0, 500.0, seed=3)[0].count
    assert r1 == r2
