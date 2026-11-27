"""Reproducible scenario execution helpers. No statistical interpretation is performed."""
from __future__ import annotations
import asyncio
from orderrelay.experiments.scenarios import Scenario
from orderrelay.system.application import run_orderrelay, run_orderrelay_sequential

async def run_replications(scenario: Scenario, seeds: list[int], end_time: float = 1000.0,
                          dispatcher: str = "async") -> list[dict]:
    """Run deterministic replications and return raw records, without analysis."""
    records = []
    for seed in seeds:
        config = scenario.build_config(seed, end_time)
        if dispatcher == "async":
            result = await run_orderrelay(config)
        elif dispatcher == "sequential":
            result = run_orderrelay_sequential(config)
        else:
            raise ValueError("dispatcher must be 'async' or 'sequential'")
        records.append({"scenario": scenario.name, "seed": seed,
                        "dispatcher": dispatcher, "result": result})
    return records

async def run_paired_scenarios(scenarios: list[Scenario], seeds: list[int],
                               end_time: float = 1000.0, dispatcher: str = "async") -> list[dict]:
    """Use identical seed values across scenarios to support paired comparisons."""
    output = []
    for scenario in scenarios:
        output.extend(await run_replications(scenario, seeds, end_time, dispatcher))
    return output


def run_paired_scenarios_sequential(scenarios: list[Scenario], seeds: list[int],
                                    end_time: float = 1000.0) -> list[dict]:
    """Run the reference dispatcher without creating an asyncio event loop."""
    output = []
    for scenario in scenarios:
        for seed in seeds:
            result = run_orderrelay_sequential(scenario.build_config(seed, end_time))
            output.append({"scenario": scenario.name, "seed": seed,
                           "dispatcher": "sequential", "result": result})
    return output
