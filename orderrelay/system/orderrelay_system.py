"""
FILE OWNER: CODER 3 (integration owner); Coder 2 reviews queue model wiring
PURPOSE: Factory that constructs and connects SourceLP, S1–S6, and SinkLP (8 LPs total).
IMPLEMENTATION CHECKLIST:
- Build the actual chain SOURCE -> S1 -> S2 -> S3 -> S4 -> S5 -> S6 -> SINK.
- Read all server counts, capacities, and service rates from SimulationConfig; remove hard-coded model values.
- Use explicit independent random streams per LP/station derived deterministically from the replication seed.
- Add station-specific adapters/policies for payment retry/backoff and shipper rejection/re-offer, keeping generic QueueLP reusable.
- Ensure notification behavior and drop accounting are defined separately from order-level loss.
- Test that every LP is registered exactly once and each next-hop target exists.
"""

from random import Random
from orderrelay.config import SimulationConfig
from orderrelay.simulation.dispatcher import Dispatcher
from orderrelay.simulation.runner import Simulation
from orderrelay.system.source_lp import SourceLP
from orderrelay.system.queue_lp import QueueLP
from orderrelay.system.sink_lp import SinkLP
from orderrelay.models.mmc import MMc
from orderrelay.models.mminf import MMInf
from orderrelay.models.mm1 import MM1
from orderrelay.models.mmnn import MMnn
from orderrelay.models.mmck import MMcK
from orderrelay.models.mm1k import MM1K


def build_orderrelay(config: SimulationConfig) -> Simulation:
    """Build Source + six station LPs + Sink (8 LPs total)."""
    dispatcher = Dispatcher(config.end_time)
    rng = Random(config.seed)

    models = {
        "S1": MMc(servers=4),
        "S2": MMInf(),
        "S3": MM1(),
        "S4": MMnn(servers=3),
        "S5": MMcK(servers=5, capacity=8),
        "S6": MM1K(capacity=3),
    }

    source = SourceLP(config.arrival_rate, rng)
    sink = SinkLP()
    dispatcher.register(source)

    # TODO: wire the station-specific next-hop flow and use config.stations
    # rather than the illustrative values above. Do not merge S4/S5 retry
    # policies into the generic QueueLP admission behavior.
    for station_id in ("S1", "S2", "S3", "S4", "S5", "S6"):
        dispatcher.register(QueueLP(
            lp_id=station_id,
            service_rate=config.stations[station_id].service_rate,
            model=models[station_id],
            rng=rng,
            next_lp="SINK" if station_id == "S6" else "SINK",
        ))
    dispatcher.register(sink)
    return Simulation(dispatcher)
