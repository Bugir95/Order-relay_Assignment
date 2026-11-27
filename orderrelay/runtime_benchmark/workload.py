"""Shared deterministic workload traces for all runtime implementations."""
from __future__ import annotations
import argparse
import csv
import random
from pathlib import Path

STATIONS = (
    ("S1", 2.0, 4, None),
    ("S2", 3.0, None, None),
    ("S3", 5.0, 1, None),
    ("S4", 1.0, 3, 3),
    ("S5", 0.5, 5, 8),
    ("S6", 2.8, 1, 3),
)
FIELDS = ["request_id", "arrival_time"] + [f"{name}_service" for name, *_ in STATIONS]
PAYMENT_MAX_RETRIES = 3
RETRY_BACKOFF = 0.1

def generate_trace(path: str | Path, arrival_rate: float, duration: float, seed: int) -> int:
    """Generate Poisson arrivals and per-station exponential service demands."""
    if arrival_rate <= 0 or duration <= 0:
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
    for row in rows:
        row["request_id"] = int(row["request_id"])
        row["arrival_time"] = float(row["arrival_time"])
        for name, *_ in STATIONS:
            row[f"{name}_service"] = float(row[f"{name}_service"])
    return rows

def main():
    p = argparse.ArgumentParser(description="Generate a shared OrderRelay runtime trace")
    p.add_argument("--output", default="workload_trace.csv")
    p.add_argument("--arrival-rate", type=float, default=3.0)
    p.add_argument("--duration", type=float, default=1000.0)
    p.add_argument("--seed", type=int, default=1000)
    a = p.parse_args()
    n = generate_trace(a.output, a.arrival_rate, a.duration, a.seed)
    print(f"Generated {n} requests in {a.output}")
if __name__ == "__main__":
    main()
