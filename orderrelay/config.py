"""
FILE OWNER: CODER 3
PURPOSE: Central configuration objects and baseline/study-factor parameters.
IMPLEMENTATION CHECKLIST:
- Represent arrival rate, simulation end time, seed, warm-up cutoff, and each station’s service rate/model parameters.
- Validate positive rates, legal server counts, and finite-capacity constraints such as K >= c.
- Provide named baseline and experiment configurations; remove duplicated hard-coded values from topology construction.
- Allow n4 and (c5, K5) sensitivity scenarios to be generated without editing source code.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class StationConfig:
    name: str
    service_rate: float
    servers: int | None
    capacity: int | None = None  # Total jobs in station; None means unbounded.
    max_retries: int = 0


@dataclass(frozen=True)
class SimulationConfig:
    arrival_rate: float = 3.0
    end_time: float = 10_000.0
    seed: int = 42
    warmup_time: float = 100.0
    stations: dict[str, StationConfig] = field(default_factory=lambda: {
        "S1": StationConfig("API Gateway", 2.0, 4),
        "S2": StationConfig("Menu Cache", 3.0, None),
        "S3": StationConfig("Order Writer", 5.0, 1),
        "S4": StationConfig("Payment Authorization", 1.0, 3, capacity=3, max_retries=3),
        "S5": StationConfig("Shipper Assignment", 0.5, 5, capacity=8, max_retries=3),
        "S6": StationConfig("Notifier", 2.8, 1, capacity=3),
    })
