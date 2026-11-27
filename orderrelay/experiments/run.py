"""CLI to produce raw replication records; intentionally does not analyze or plot them."""
from __future__ import annotations
import argparse
import asyncio
import gzip
import json
from orderrelay.experiments.scenarios import baseline_scenarios, screening_scenarios, fine_tuning_scenarios
from orderrelay.experiments.replications import (run_paired_scenarios,
    run_paired_scenarios_sequential)

def _scenario_setup(args):
    designs = {"baseline": baseline_scenarios,
               "screening": screening_scenarios,
               "fine": fine_tuning_scenarios}
    scenarios = designs[args.design](args.arrival_rate, args.shipper_reject_probability)
    seeds = [args.seed + i for i in range(args.replications)]
    return scenarios, seeds


def _write_result(args, seeds, records) -> None:
    payload = {
        "design": args.design,
        "replications_per_scenario": args.replications,
        "seeds": seeds,
        "end_time": args.end_time,
        "arrival_rate": args.arrival_rate,
        "shipper_reject_probability": args.shipper_reject_probability,
        "dispatcher": args.dispatcher,
        "records": records,
    }
    opener = gzip.open if args.output.endswith(".gz") else open
    with opener(args.output, "wt", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)
    print(f"Wrote {len(records)} raw run records to {args.output}")


async def _main_async(args) -> None:
    scenarios, seeds = _scenario_setup(args)
    records = await run_paired_scenarios(scenarios, seeds, args.end_time, "async")
    _write_result(args, seeds, records)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run OrderRelay paired raw replications")
    parser.add_argument("--design", choices=("baseline", "screening", "fine"), default="baseline")
    parser.add_argument("--replications", type=int, default=10)
    parser.add_argument("--seed", type=int, default=1000)
    parser.add_argument("--arrival-rate", type=float, default=3.0)
    parser.add_argument("--shipper-reject-probability", type=float, default=0.0)
    parser.add_argument("--end-time", type=float, default=1000.0)
    parser.add_argument("--dispatcher", choices=("async", "sequential"), default="async")
    parser.add_argument("--output", default="raw_experiment_records.json")
    args = parser.parse_args()
    if args.replications < 1:
        parser.error("--replications must be >= 1")
    if not 0 <= args.shipper_reject_probability <= 1:
        parser.error("--shipper-reject-probability must be between 0 and 1")
    if args.dispatcher == "sequential":
        scenarios, seeds = _scenario_setup(args)
        records = run_paired_scenarios_sequential(scenarios, seeds, args.end_time)
        _write_result(args, seeds, records)
    else:
        asyncio.run(_main_async(args))

if __name__ == "__main__":
    main()
