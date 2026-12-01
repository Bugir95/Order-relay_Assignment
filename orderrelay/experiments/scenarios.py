"""Experiment configurations. K5 is always c5 + the number of waiting places."""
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

    @property
    def w5(self) -> int:
        return self.k5 - self.c5

    def build_config(self, seed: int, end_time: float = 1000.0,
                 warmup_time: float = 100.0) -> OrderRelayConfig:
        cfg = OrderRelayConfig(
            arrival_rate=self.arrival_rate,
            seed=seed,
            end_time=end_time,
            warmup_time=warmup_time,
            shipper_reject_probability=self.shipper_reject_probability,
        )
        cfg.stations["S4"].servers = self.n4
        cfg.stations["S4"].capacity = self.n4
        cfg.stations["S5"].servers = self.c5
        cfg.stations["S5"].capacity = self.k5
        cfg.stations["S6"].capacity = self.k6
        cfg.validate()
        return cfg


def baseline_scenarios(arrival_rate: float = 3.0,
                       shipper_reject_probability: float = 0.0) -> list[Scenario]:
    return [Scenario("baseline", arrival_rate, 3, 5, 8, 3,
                     shipper_reject_probability)]


def screening_scenarios(arrival_rate: float = 3.0,
                        shipper_reject_probability: float = 0.0) -> list[Scenario]:
    """2-level screening design around the group's four named factors."""
    levels = {
        "n4": (3, 5), "c5": (5, 7), "w5": (3, 5), "k6": (3, 5),
    }
    scenarios = []
    for n4, c5, w5, k6 in product(levels["n4"], levels["c5"],
                                  levels["w5"], levels["k6"]):
        name = f"screen_n4{n4}_c5{c5}_w5{w5}_k6{k6}"
        scenarios.append(Scenario(name, arrival_rate, n4, c5, c5 + w5, k6,
                                  shipper_reject_probability))
    return scenarios


def fine_tuning_scenarios(arrival_rate: float = 3.0,
                          shipper_reject_probability: float = 0.0) -> list[Scenario]:
    scenarios = []
    for c5, w5, k6 in product((5, 6, 7), (3, 4, 5), (3, 4, 5)):
        name = f"fine_n4{5}_c5{c5}_w5{w5}_k6{k6}"
        scenarios.append(Scenario(name, arrival_rate, 5, c5, c5 + w5, k6,
                                  shipper_reject_probability))
    return scenarios
