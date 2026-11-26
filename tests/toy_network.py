"""Toy Source -> QueueLP -> Sink network shared by tests (stand-ins for the real SourceLP/SinkLP)."""

from orderrelay.rng import RandomStreams
from orderrelay.simulation.events import EventType
from orderrelay.simulation.job import Job
from orderrelay.simulation.logical_process import LogicalProcess
from orderrelay.simulation.runner import Simulation, SimulationOptions
from orderrelay.system.queue_lp import QueueLP


class ToySource(LogicalProcess):
    """Poisson arrivals to `target`."""
    def __init__(self, lp_id, target, rate, rng):
        super().__init__(lp_id)
        self.target, self.rate, self.rng, self.count = target, rate, rng, 0

    def initialize(self):
        self.send(self.lp_id, EventType.TIMER, delay=self.rng.expovariate(self.rate))

    def handle_event(self, event):
        self.count += 1
        job = Job(f"j{self.count}", created_at=self.now)
        self.send(self.target, EventType.ARRIVAL, {"job": job})
        self.send(self.lp_id, EventType.TIMER, delay=self.rng.expovariate(self.rate))


class ToySink(LogicalProcess):
    def __init__(self, lp_id):
        super().__init__(lp_id)
        self.jobs = []

    def initialize(self):
        pass

    def handle_event(self, event):
        self.jobs.append(event.payload["job"])


def run_toy(model, arrival_rate, end_time, seed=1, dispatcher_type="sequential"):
    """Build the toy network through the Simulation API (Figure 4 flow) and run it."""
    streams = RandomStreams(seed)
    sim = Simulation(SimulationOptions(end_time=end_time, dispatcher_type=dispatcher_type))
    sim.register_model("source", ToySource)
    sim.register_model("queue", QueueLP)
    sim.register_model("sink", ToySink)
    source = sim.create_logical_process("source", "src", target="S", rate=arrival_rate,
                                        rng=streams.stream("source:arrivals"))
    station = sim.create_logical_process("queue", "S", queue_model=model,
                                         rng=streams.stream("station:S:service"), next_lp="sink")
    sink = sim.create_logical_process("sink", "sink")
    stats = sim.run()
    model.finalize(end_time)
    return source, station, sink, stats
