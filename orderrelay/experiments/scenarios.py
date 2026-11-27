"""Experiment scenario definitions only; execution/analysis is intentionally user-owned."""
from dataclasses import dataclass
from itertools import product
from orderrelay.system.config import OrderRelayConfig

@dataclass(frozen=True)
class Scenario:
    name: str
    arrival_rate: float
    n4: int
    c5: int
    k5: int
    k6: int
    shipper_reject_probability: float = 0.0

    def build_config(self, seed: int, end_time: float = 1000.0) -> OrderRelayConfig:
        cfg = OrderRelayConfig(arrival_rate=self.arrival_rate, seed=seed, end_time=end_time,
                               shipper_reject_probability=self.shipper_reject_probability)
        cfg.stations["S4"].servers = self.n4
        cfg.stations["S4"].capacity = self.n4
        cfg.stations["S5"].servers = self.c5
        cfg.stations["S5"].capacity = self.k5
        cfg.stations["S6"].capacity = self.k6
        return cfg


def screening_scenarios(arrival_rate: float = 3.0) -> list[Scenario]:
    """2-level screening design around the group's four named factors."""
    levels = {
        "n4": (3, 5), "c5": (5, 7), "k5": (8, 10), "k6": (3, 5),
    }
    scenarios = []
    for i, (n4, c5, k5, k6) in enumerate(product(levels["n4"], levels["c5"],
                                                  levels["k5"], levels["k6"]), 1):
        if k5 < c5 or k6 < 1:
            continue
        scenarios.append(Scenario(f"screen_{i:02d}", arrival_rate, n4, c5, k5, k6))
    return scenarios


def fine_tuning_scenarios(arrival_rate: float = 3.0) -> list[Scenario]:
    scenarios = []
    for i, (c5, k5, k6) in enumerate(product((5, 6, 7), (8, 9, 10), (3, 4, 5)), 1):
        if k5 < c5:
            continue
        scenarios.append(Scenario(f"fine_{i:02d}", arrival_rate, 5, c5, k5, k6))
    return scenarios
