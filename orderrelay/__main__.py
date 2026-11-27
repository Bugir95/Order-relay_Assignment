import argparse
import asyncio
import json
from orderrelay.system.application import run_orderrelay, run_orderrelay_sequential
from orderrelay.system.config import OrderRelayConfig


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an OrderRelay discrete-event simulation")
    parser.add_argument("--arrival-rate", type=float, default=3.0)
    parser.add_argument("--end-time", type=float, default=1000.0)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--shipper-reject-probability", type=float, default=0.0)
    parser.add_argument("--dispatcher", choices=("async", "sequential"), default="async")
    parser.add_argument("--output", type=str, default="")
    args = parser.parse_args()
    config = OrderRelayConfig(arrival_rate=args.arrival_rate, end_time=args.end_time,
                              seed=args.seed,
                              shipper_reject_probability=args.shipper_reject_probability)
    if args.dispatcher == "async":
        result = asyncio.run(run_orderrelay(config))
    else:
        result = run_orderrelay_sequential(config)
    rendered = json.dumps(result, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as stream:
            stream.write(rendered + "\n")
    print(rendered)

if __name__ == "__main__":
    main()
