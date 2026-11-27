"""Summarize ten independent replications without inventing observations.

The input must be a JSON file written by ``orderrelay.experiments.run``.
Intervals use the two-sided 95% Student-t critical value for nine degrees of
freedom. A paired interval is calculated from ten seed-matched differences.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from collections import defaultdict
from math import sqrt
from statistics import mean, stdev

T95_DF9 = 2.2621571627409915


def measures(result: dict) -> dict[str, float]:
    stations = result["stations"]
    return {
        "order_cancellation_rate": result["order_cancellation_rate"],
        "mean_http_response_time_s": result["mean_http_response_time"],
        "s4_attempt_drop_rate": stations["S4"]["attempt_drop_rate"],
        "s5_attempt_drop_rate": stations["S5"]["attempt_drop_rate"],
        "s6_notification_drop_rate": stations["S6"]["attempt_drop_rate"],
        "s4_utilization": stations["S4"]["utilization"],
        "s5_utilization": stations["S5"]["utilization"],
        "s6_utilization": stations["S6"]["utilization"],
    }


def interval(values: list[float]) -> tuple[float, float, float, float]:
    if len(values) != 10:
        raise ValueError("95% CI currently requires exactly 10 independent seeds")
    centre = mean(values)
    deviation = stdev(values)
    half_width = T95_DF9 * deviation / sqrt(10)
    return centre, deviation, centre - half_width, centre + half_width


def summarize(payload: dict) -> list[dict]:
    expected_seeds = payload["seeds"]
    if len(expected_seeds) != 10 or len(set(expected_seeds)) != 10:
        raise ValueError("Expected exactly 10 distinct replication seeds")
    grouped: dict[str, dict[int, dict[str, float]]] = defaultdict(dict)
    configurations: dict[str, dict] = {}
    for record in payload["records"]:
        scenario, seed = record["scenario"], record["seed"]
        if seed not in expected_seeds or seed in grouped[scenario]:
            raise ValueError(f"Unexpected or duplicate seed in {scenario}: {seed}")
        result = record["result"]
        if record["dispatcher"] != payload["dispatcher"]:
            raise ValueError("Mixed dispatcher types")
        if result["configuration"]["seed"] != seed:
            raise ValueError("Record seed does not match simulator configuration")
        grouped[scenario][seed] = measures(result)
        configurations[scenario] = result["configuration"]
    for scenario, records in grouped.items():
        if set(records) != set(expected_seeds):
            raise ValueError(f"Missing seeds for {scenario}")

    baseline = None
    for scenario, config in configurations.items():
        stations = config["stations"]
        if (stations["S4"]["servers"], stations["S5"]["servers"],
            stations["S5"]["capacity"], stations["S6"]["capacity"]) == (3, 5, 8, 3):
            baseline = scenario
            break

    rows = []
    for scenario, records in sorted(grouped.items()):
        for metric in next(iter(records.values())):
            values = [records[seed][metric] for seed in expected_seeds]
            avg, sd, low, high = interval(values)
            row = {"scenario": scenario, "metric": metric, "n": 10,
                   "mean": avg, "sample_sd": sd, "ci95_low": low, "ci95_high": high,
                   "paired_to": "", "paired_mean_difference": "",
                   "paired_ci95_low": "", "paired_ci95_high": ""}
            if baseline is not None and scenario != baseline:
                differences = [records[seed][metric] - grouped[baseline][seed][metric]
                               for seed in expected_seeds]
                diff, _, diff_low, diff_high = interval(differences)
                row.update(paired_to=baseline, paired_mean_difference=diff,
                           paired_ci95_low=diff_low, paired_ci95_high=diff_high)
            rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize real OrderRelay replication records")
    parser.add_argument("input", help="raw JSON from orderrelay.experiments.run")
    parser.add_argument("--output", default="summary.csv")
    args = parser.parse_args()
    opener = gzip.open if args.input.endswith(".gz") else open
    with opener(args.input, "rt", encoding="utf-8") as stream:
        payload = json.load(stream)
    rows = summarize(payload)
    with open(args.output, "w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} measured summary rows to {args.output}")


if __name__ == "__main__":
    main()
