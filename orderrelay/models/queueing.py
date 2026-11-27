"""Queueing primitives and analytical formulas for the OrderRelay project.

K is interpreted as total system capacity (in service + waiting), matching
standard Kendall M/M/c/K notation. This convention must be confirmed by the team.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import factorial
from typing import Optional


@dataclass(frozen=True)
class QueueSpec:
    model: str
    arrival_rate: float
    service_rate: float
    servers: int = 1
    capacity: Optional[int] = None

    def __post_init__(self):
        if self.arrival_rate < 0 or self.service_rate <= 0:
            raise ValueError("arrival_rate must be >= 0 and service_rate must be > 0")
        if self.servers < 1:
            raise ValueError("servers must be >= 1")
        if self.capacity is not None and self.capacity < self.servers:
            raise ValueError("capacity must be >= number of servers")
        if self.model not in {"M/M/1", "M/M/1/K", "M/M/inf", "M/M/n/n", "M/M/c", "M/M/c/K"}:
            raise ValueError(f"Unsupported queue model: {self.model}")
        if self.model in {"M/M/1/K", "M/M/c/K", "M/M/n/n"} and self.capacity is None:
            raise ValueError(f"{self.model} requires a finite capacity")
        if self.model in {"M/M/1", "M/M/1/K"} and self.servers != 1:
            raise ValueError(f"{self.model} has exactly one server")
        if self.model == "M/M/n/n" and self.capacity != self.servers:
            raise ValueError("M/M/n/n requires capacity and server count to be equal")


@dataclass
class QueueMetrics:
    utilization: float | None
    blocking_probability: float
    mean_number_system: float
    mean_number_queue: float
    mean_time_system: float
    mean_time_queue: float


def _normalize(weights: list[float]) -> list[float]:
    total = sum(weights)
    return [w / total for w in weights] if total else [1.0] + [0.0] * (len(weights) - 1)


def steady_state(spec: QueueSpec) -> QueueMetrics:
    """Return steady-state M/M/* metrics; raises for unstable infinite queues."""
    lam, mu, c, K = spec.arrival_rate, spec.service_rate, spec.servers, spec.capacity
    if spec.model == "M/M/inf":
        offered = lam / mu
        return QueueMetrics(None, 0.0, offered, 0.0, 1.0 / mu, 0.0)

    if spec.model in {"M/M/1", "M/M/c"}:
        rho = lam / (c * mu)
        if rho >= 1:
            raise ValueError("Infinite-capacity queue is unstable when arrival_rate >= servers * service_rate")
        if c == 1:
            p0 = 1.0 - rho
            L = rho / (1.0 - rho)
            Lq = rho * rho / (1.0 - rho)
        else:
            a = lam / mu
            terms = [a**n / factorial(n) for n in range(c)]
            tail = (a**c / factorial(c)) / (1.0 - rho)
            p0 = 1.0 / (sum(terms) + tail)
            pw = tail * p0
            Lq = pw * rho / (1.0 - rho)
            L = Lq + a
        W = L / lam if lam else 1.0 / mu
        Wq = Lq / lam if lam else 0.0
        return QueueMetrics(rho, 0.0, L, Lq, W, Wq)

    if spec.model == "M/M/inf":
        raise AssertionError("handled above")

    if spec.model == "M/M/n/n":
        n = K
        a = lam / mu
        weights = [a**i / factorial(i) for i in range(n + 1)]
        probs = _normalize(weights)
        block = probs[n]
        carried = lam * (1.0 - block)
        L = sum(i * p for i, p in enumerate(probs))
        return QueueMetrics(L / n if n else 0.0, block, L, 0.0,
                            L / carried if carried else 1.0 / mu, 0.0)

    # Finite-capacity M/M/1/K or M/M/c/K birth-death chain.
    a = lam / mu
    weights = []
    for state in range(K + 1):
        if spec.model == "M/M/1/K":
            weights.append(a**state)
        else:
            if state <= c:
                weights.append(a**state / factorial(state))
            else:
                weights.append((a**state) / (factorial(c) * c**(state - c)))
    probs = _normalize(weights)
    block = probs[K]
    L = sum(i * p for i, p in enumerate(probs))
    Lq = sum(max(0, i - c) * p for i, p in enumerate(probs))
    busy = sum(min(i, c) * p for i, p in enumerate(probs))
    carried = lam * (1.0 - block)
    W = L / carried if carried else 1.0 / mu
    Wq = Lq / carried if carried else 0.0
    return QueueMetrics(busy / c, block, L, Lq, W, Wq)


class QueueModel:
    """Named queue-model facade used by configuration and reports."""
    model_name = ""

    def __init__(self, arrival_rate: float, service_rate: float, servers: int = 1,
                 capacity: Optional[int] = None):
        self.spec = QueueSpec(self.model_name, arrival_rate, service_rate, servers, capacity)

    def analytical_metrics(self) -> QueueMetrics:
        return steady_state(self.spec)


class MM1(QueueModel): model_name = "M/M/1"
class MM1K(QueueModel): model_name = "M/M/1/K"
class MMInf(QueueModel): model_name = "M/M/inf"
class MMnn(QueueModel): model_name = "M/M/n/n"
class MMc(QueueModel): model_name = "M/M/c"
class MMcK(QueueModel): model_name = "M/M/c/K"

MODEL_TYPES = {c.model_name: c for c in (MM1, MM1K, MMInf, MMnn, MMc, MMcK)}
