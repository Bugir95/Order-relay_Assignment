"""Export completed OrderRelay visits to a portable, ordered benchmark trace."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from orderrelay.system.application import run_orderrelay_sequential
from orderrelay.system.config import OrderRelayConfig

HEADER = ("order_id", "station", "wait_us", "iterations")


def build_trace(config, wait_scale, iterations):
    if not 0 <= wait_scale <= 1 or not 0 <= iterations <= 10_000_000:
        raise ValueError("wait scale must be in [0,1]; iterations in [0,10000000]")
    visits = defaultdict(list)

    def record(event):
        if event.event_type != "SERVICE_COMPLETE" or event.timestamp > config.end_time:
            return
        payload = event.payload
        order_id = payload["order"]["order_id"]
        delay = round(payload["service_time"] * wait_scale * 1_000_000)
        visits[order_id].append((order_id, event.receiver_id, delay, iterations))

    outcome = run_orderrelay_sequential(config, on_scheduled=record)
    rows = [row for order_id in sorted(visits) for row in visits[order_id]]
    by_station = Counter(station for _, station, _, _ in rows)
    if any(by_station[int(key[1:])] != stat["completed"]
           for key, stat in outcome["stations"].items()):
        raise RuntimeError("Trace visit counts differ from the simulation")
    return rows, outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=1000)
    parser.add_argument("--arrival-rate", type=float, default=3.0)
    parser.add_argument("--end-time", type=float, default=60.0)
    parser.add_argument("--shipper-reject-probability", type=float, default=0.2)
    parser.add_argument("--wait-scale", type=float, default=0.01)
    parser.add_argument("--iterations", type=int, default=100)
    args = parser.parse_args()
    config = OrderRelayConfig(seed=args.seed, arrival_rate=args.arrival_rate,
                              end_time=args.end_time,
                              shipper_reject_probability=args.shipper_reject_probability)
    rows, outcome = build_trace(config, args.wait_scale, args.iterations)
    if not rows:
        parser.error("no service visits completed within the selected horizon")
    with args.output.open("w", encoding="ascii", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(rows)
    meta = {"wait_scale": args.wait_scale, "iterations": args.iterations, "model": outcome}
    args.output.with_suffix(".model.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
