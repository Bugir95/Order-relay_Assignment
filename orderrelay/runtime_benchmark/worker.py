"""Isolate GIL configuration and measurements in a fresh Python process."""
import argparse
import asyncio
import json
from .python_runners import gil_status, run_asyncio, run_free_threaded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mechanism", choices=("asyncio", "free"))
    parser.add_argument("trace")
    parser.add_argument("scale", type=float)
    parser.add_argument("workers", type=int)
    args = parser.parse_args()
    if args.mechanism == "asyncio":
        if not gil_status():
            parser.error("asyncio control requires the GIL enabled")
        result = asyncio.run(run_asyncio(args.trace, args.scale))
    else:
        result = run_free_threaded(args.trace, args.scale, args.workers)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
