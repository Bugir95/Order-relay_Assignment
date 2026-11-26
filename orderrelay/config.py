"""Typed configuration for the generic engine and current OrderRelay scenario.

Owner: Coder 3.
TODO:
- Add validation for positive rates, capacities and server counts.
- Keep application parameters here; do not bury constants in station classes.
- Add workload scenarios (baseline, rush-hour, sensitivity levels).
- Confirm ambiguous values with the design team before final experiments.
"""

from dataclasses import dataclass, field

@dataclass(frozen=True)
class StationConfig:
    name: str
    model: str
    service_rate: float
    servers: int = 1
    capacity: int | None = None
    max_retries: int = 0

@dataclass(frozen=True)
class SimulationConfig:
    arrival_rate: float = 3.0
    end_time: float = 10_000.0
    seed: int = 1
    warmup_time: float = 100.0
    replications: int = 10
    stations: dict[str, StationConfig] = field(default_factory=lambda: {
        "S1": StationConfig("API Gateway", "mmc", 2.0, servers=4),
        "S2": StationConfig("Menu Cache", "mminf", 3.0),
        "S3": StationConfig("Order Writer", "mm1", 5.0),
        "S4": StationConfig("Payment Authorization", "mmnn", 1.0, servers=3, capacity=3, max_retries=3),
        "S5": StationConfig("Shipper Assignment", "mmck", 0.5, servers=5, capacity=8, max_retries=3),
        "S6": StationConfig("Notifier", "mm1k", 2.8, servers=1, capacity=3),
    })
