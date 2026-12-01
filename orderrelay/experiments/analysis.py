
from __future__ import annotations

import math
from collections import defaultdict
from statistics import mean, stdev
from typing import Any


_T_CRITICAL_95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
    16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060,
    26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}


def _flatten_metrics(value: dict[str, Any], prefix: str = "") -> dict[str, float]:
    flattened = {}

    for key, item in value.items():
        name = f"{prefix}.{key}" if prefix else key

        if isinstance(item, dict):
            flattened.update(_flatten_metrics(item, name))
        elif isinstance(item, (int, float)) and not isinstance(item, bool):
            if math.isfinite(item):
                flattened[name] = float(item)

    return flattened


def _confidence_interval(values: list[float]) -> dict[str, float | int | None]:
    count = len(values)
    average = mean(values)

    if count < 2:
        return {
            "n": count,
            "mean": average,
            "sample_sd": None,
            "ci95_lower": None,
            "ci95_upper": None,
        }

    sample_sd = stdev(values)
    degrees_of_freedom = count - 1
    critical_value = _T_CRITICAL_95.get(degrees_of_freedom, 1.96)
    margin = critical_value * sample_sd / math.sqrt(count)

    return {
        "n": count,
        "mean": average,
        "sample_sd": sample_sd,
        "ci95_lower": average - margin,
        "ci95_upper": average + margin,
    }


def analyze_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    grouped = defaultdict(list)

    for record in records:
        grouped[record["scenario"]].append(record)

    summaries = {}

    for scenario, scenario_records in sorted(grouped.items()):
        metric_values = defaultdict(list)

        for record in scenario_records:
            metrics = _flatten_metrics(record["result"])
            for metric, value in metrics.items():
                metric_values[metric].append(value)

        summaries[scenario] = {
            metric: _confidence_interval(values)
            for metric, values in sorted(metric_values.items())
        }

    return {
        "confidence_level": 0.95,
        "interval_method": "two-sided Student's t interval; normal critical-value approximation for df > 30",
        "scenario_count": len(summaries),
        "summaries": summaries,
    }

def analyze_paired_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    grouped = defaultdict(dict)

    for record in records:
        metrics = _flatten_metrics(record["result"])
        grouped[record["scenario"]][record["seed"]] = metrics

    scenarios = sorted(grouped)
    comparisons = {}

    for i, scenario_a in enumerate(scenarios):
        for scenario_b in scenarios[i + 1:]:
            shared_seeds = sorted(
                set(grouped[scenario_a]) & set(grouped[scenario_b])
            )

            metric_names = (
                set.intersection(
                    *[
                        set(grouped[scenario_a][seed])
                        & set(grouped[scenario_b][seed])
                        for seed in shared_seeds
                    ]
                )
                if shared_seeds
                else set()
            )

            metric_results = {}

            for metric in sorted(metric_names):
                differences = [
                    grouped[scenario_a][seed][metric]
                    - grouped[scenario_b][seed][metric]
                    for seed in shared_seeds
                ]

                metric_results[metric] = _confidence_interval(differences)

            comparisons[f"{scenario_a} vs {scenario_b}"] = {
                "scenario_a": scenario_a,
                "scenario_b": scenario_b,
                "difference_definition": "scenario_a minus scenario_b",
                "paired_replications": len(shared_seeds),
                "metrics": metric_results,
            }

    return {
        "comparison_method": "paired differences using matching seeds",
        "confidence_level": 0.95,
        "comparisons": comparisons,
    }