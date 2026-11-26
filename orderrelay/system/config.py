"""OrderRelay configuration. Values reproduce the team's current draft assumptions."""
from dataclasses import dataclass, field

@dataclass
class StationConfig:
    name: str
    model: str
    service_rate: float
    servers: int = 1
    capacity: int | None = None

@dataclass
class OrderRelayConfig:
    arrival_rate: float = 3.0
    end_time: float = 1000.0
    seed: int = 2026
    shipper_reject_probability: float = 0.0
    payment_max_retries: int = 3
    shipper_max_retries: int = 3
    retry_backoff: float = 0.1
    stations: dict[str, StationConfig] = field(default_factory=lambda: {
        "S1": StationConfig("API gateway", "M/M/c", 2.0, 4, None),
        "S2": StationConfig("Menu cache", "M/M/inf", 3.0, 1, None),
        "S3": StationConfig("Order writer", "M/M/1", 5.0, 1, None),
        "S4": StationConfig("Payment authorization", "M/M/n/n", 1.0, 3, 3),
        "S5": StationConfig("Shipper assignment", "M/M/c/K", 0.5, 5, 8),
        "S6": StationConfig("Notifier", "M/M/1/K", 2.8, 1, 3),
    })

    def validate(self) -> None:
        if self.arrival_rate <= 0 or self.end_time <= 0:
            raise ValueError("arrival_rate and end_time must be positive")
        if not 0 <= self.shipper_reject_probability <= 1:
            raise ValueError("shipper_reject_probability must be in [0, 1]")
        if self.retry_backoff < 0:
            raise ValueError("retry_backoff cannot be negative")
        for key, s in self.stations.items():
            if s.service_rate <= 0 or s.servers < 1:
                raise ValueError(f"Invalid station config for {key}")
            if s.model in {"M/M/1/K", "M/M/c/K", "M/M/n/n"} and s.capacity is None:
                raise ValueError(f"{key} requires capacity")
