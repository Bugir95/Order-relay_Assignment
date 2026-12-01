"""CLI to produce raw replication records; intentionally does not analyze or plot them."""
from __future__ import annotations
import argparse
import asyncio
import json
from orderrelay.experiments.scenarios import screening_scenarios, fine_tuning_scenarios
from orderrelay.experiments.replications import run_paired_scenarios
from orderrelay.experiments.analysis import analyze_records
from orderrelay.experiments.analysis import analyze_paired_records

async def _main(args) -> None:
    scenarios = screening_scenarios(args.arrival_rate) if args.design == "screening" else fine_tuning_scenarios(args.arrival_rate)
    seeds = [args.seed + i for i in range(args.replications)]
    records = await run_paired_scenarios(
        scenarios, seeds, args.end_time, args.dispatcher, args.warmup_time
    )
    payload = {
        "design": args.design,
        "replications_per_scenario": args.replications,
        "seeds": seeds,
        "end_time": args.end_time,
        "warmup_time": args.warmup_time,
        "measurement_duration": args.end_time - args.warmup_time,
        "arrival_rate": args.arrival_rate,
        "dispatcher": args.dispatcher,
        "records": records,
    }

    with open(args.output, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)

    summary = analyze_records(records)
    summary["paired_analysis"] = analyze_paired_records(records)
    with open(args.analysis_output, "w", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2)

    print(f"Wrote {len(records)} raw run records to {args.output}")
    print(f"Wrote confidence interval summary to {args.analysis_output}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run OrderRelay paired raw replications")
    parser.add_argument("--design", choices=("screening", "fine"), default="screening")
    parser.add_argument("--replications", type=int, default=10)
    parser.add_argument("--seed", type=int, default=1000)
    parser.add_argument("--arrival-rate", type=float, default=3.0)
    parser.add_argument("--end-time", type=float, default=1000.0)
    parser.add_argument("--warmup-time", type=float, default=100.0)
    parser.add_argument("--dispatcher", choices=("async", "sequential"), default="async")
    parser.add_argument("--output", default="raw_experiment_records.json")
    parser.add_argument("--analysis-output", default="experiment_summary.json")
    args = parser.parse_args()
    if args.replications < 1:
        parser.error("--replications must be >= 1")
    if not 0 <= args.warmup_time < args.end_time:
        parser.error("--warmup-time must be >= 0 and less than --end-time")
    asyncio.run(_main(args))


if __name__ == "__main__":
    main()
