"""Shared deterministic workload traces for all runtime implementations."""
from __future__ import annotations
import argparse
import csv
import random
import math
from pathlib import Path

from orderrelay.system.config import OrderRelayConfig

# Use the assignment's OrderRelay configuration as the single source of truth.
_BASE_CONFIG = OrderRelayConfig()
STATIONS = tuple(
    (name, station.service_rate,
     None if station.model == "M/M/inf" else station.servers,
     station.capacity)
    for name, station in _BASE_CONFIG.stations.items()
)
FIELDS = ["request_id", "arrival_time"] + [f"{name}_service" for name, *_ in STATIONS]
PAYMENT_MAX_RETRIES = _BASE_CONFIG.payment_max_retries
RETRY_BACKOFF = _BASE_CONFIG.retry_backoff

# Workload levels follow the design's baseline and 1.5x–2x peak range.
BASELINE_ARRIVAL_RATE = _BASE_CONFIG.arrival_rate
LOAD_LEVELS = (
    ("baseline", BASELINE_ARRIVAL_RATE),
    ("peak_1_5x", BASELINE_ARRIVAL_RATE * 1.5),
    ("peak_2x", BASELINE_ARRIVAL_RATE * 2.0),
)

def generate_trace(path: str | Path, arrival_rate: float, duration: float, seed: int) -> int:
    """Generate Poisson arrivals and per-station exponential service demands."""
    if not math.isfinite(arrival_rate) or not math.isfinite(duration) or arrival_rate <= 0 or duration <= 0:
        raise ValueError("arrival_rate and duration must be positive")
    rng = random.Random(seed)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        t = rng.expovariate(arrival_rate)
        while t <= duration:
            row = {"request_id": count + 1, "arrival_time": f"{t:.12f}"}
            for name, rate, _, _ in STATIONS:
                row[f"{name}_service"] = f"{rng.expovariate(rate):.12f}"
            writer.writerow(row)
            count += 1
            t += rng.expovariate(arrival_rate)
    # Sidecar keeps station settings in one shared source for Python and Java.
    sidecar = Path(str(path) + ".stations.csv")
    with sidecar.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["station", "service_rate", "servers", "capacity",
                         "payment_max_retries", "retry_backoff"])
        for name, rate, servers, capacity in STATIONS:
            writer.writerow([name, rate, "" if servers is None else servers,
                             "" if capacity is None else capacity,
                             PAYMENT_MAX_RETRIES, RETRY_BACKOFF])
    return count

def load_trace(path: str | Path) -> list[dict]:
    with Path(path).open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    previous_time = -1.0
    seen_ids = set()
    for row in rows:
        row["request_id"] = int(row["request_id"])
        row["arrival_time"] = float(row["arrival_time"])
        for name, *_ in STATIONS:
            row[f"{name}_service"] = float(row[f"{name}_service"])
        values = [row["arrival_time"]] + [row[f"{name}_service"] for name, *_ in STATIONS]
        if any(not math.isfinite(value) or value < 0 for value in values):
            raise ValueError("trace times must be finite and nonnegative")
        if row["request_id"] < 1 or row["request_id"] in seen_ids:
            raise ValueError("request IDs must be positive and unique")
        if row["arrival_time"] < previous_time:
            raise ValueError("arrival timestamps must be ordered")
        seen_ids.add(row["request_id"])
        previous_time = row["arrival_time"]
    # Reject a changed sidecar instead of silently measuring different systems.
    with Path(str(path) + ".stations.csv").open(newline="", encoding="utf-8") as stream:
        stations = list(csv.DictReader(stream))
    expected = [
        {"station": name, "service_rate": str(rate),
         "servers": "" if servers is None else str(servers),
         "capacity": "" if capacity is None else str(capacity),
         "payment_max_retries": str(PAYMENT_MAX_RETRIES),
         "retry_backoff": str(RETRY_BACKOFF)}
        for name, rate, servers, capacity in STATIONS
    ]
    if stations != expected:
        raise ValueError("station sidecar differs from the supported baseline")
    return rows

def main():
    p = argparse.ArgumentParser(description="Generate a shared OrderRelay real-time workload trace")
    p.add_argument("--output", default="workload_trace.csv")
    p.add_argument("--arrival-rate", type=float, default=BASELINE_ARRIVAL_RATE)
    p.add_argument("--duration", type=float, default=1000.0)
    p.add_argument("--seed", type=int, default=1000)
    a = p.parse_args()
    n = generate_trace(a.output, a.arrival_rate, a.duration, a.seed)
    print(f"Generated {n} requests in {a.output}")
if __name__ == "__main__":
    main()
