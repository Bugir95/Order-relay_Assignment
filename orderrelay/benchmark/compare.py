"""Run the three mechanisms on identical traces and check output parity."""
import argparse
import hashlib
import json
import platform
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from statistics import median

from orderrelay.benchmark.replay import read_trace


def run(command, cwd=None):
    return json.loads(subprocess.run(
        command, cwd=cwd, check=True, capture_output=True, text=True, timeout=180
    ).stdout)


def compare(trace, python, java, javac, spring_core, batch, workers, warmups, repeats):
    source = Path(__file__).resolve().parents[2] / "benchmarks" / "OrderRelayLoom.java"
    orders = read_trace(trace)
    shared = [str(trace), "--batch", str(batch), "--warmups", str(warmups),
              "--repeats", str(repeats)]
    py = [str(python), "-B", "-m", "orderrelay.benchmark.replay", *shared]
    with tempfile.TemporaryDirectory(prefix="orderrelay-loom-") as classes:
        # Pass ASCII relative filenames to javac/java for Windows code pages.
        shutil.copyfile(source, Path(classes) / "OrderRelayLoom.java")
        shutil.copyfile(spring_core, Path(classes) / "spring-core.jar")
        shutil.copyfile(trace, Path(classes) / "trace.csv")
        subprocess.run([str(javac), "-cp", "spring-core.jar", "OrderRelayLoom.java"],
                       cwd=classes, check=True, timeout=120)
        results = [
            run([py[0], "-X", "gil=1", *py[1:], "--mechanism", "asyncio"]),
            run([py[0], "-X", "gil=0", *py[1:], "--mechanism", "kernel",
                 "--workers", str(workers)]),
            run([str(java), f"-Djdk.virtualThreadScheduler.parallelism={workers}",
                 "-cp", "." + os.pathsep + "spring-core.jar", "OrderRelayLoom",
                 "trace.csv", str(batch), str(warmups), str(repeats)], cwd=classes),
        ]

    signatures = set()
    for result in results:
        samples = result["samples"]
        if len(samples) != repeats:
            raise ValueError(f"wrong number of samples for {result['mechanism']}")
        mechanism = result["mechanism"]
        if mechanism == "asyncio" and any(s["worker_ids_observed"] != 1 for s in samples):
            raise ValueError("asyncio ran on more than one thread")
        if mechanism == "kernel" and (result["gil_enabled"] or
                max(s["worker_ids_observed"] for s in samples) < 2):
            raise ValueError("kernel run did not exercise multiple workers with the GIL disabled")
        signatures.update((s["orders"], s["acks"], s["checksum"]) for s in samples)
        result["median"] = {}
        for metric in ("wall_ms", "orders_per_second", "ack_p95_ms", "completion_p95_ms"):
            values = [sample[metric] for sample in samples if sample[metric] is not None]
            result["median"][metric] = median(values) if values else None
    expected_acks = sum(any(step[0] == 3 for step in steps) for _, steps in orders)
    if len(signatures) != 1 or next(iter(signatures))[:2] != (len(orders), expected_acks):
        raise ValueError(f"mechanisms produced different or incomplete outputs: {signatures}")
    return {
        "trace": trace.name, "trace_sha256": hashlib.sha256(trace.read_bytes()).hexdigest(),
        "visits": sum(len(steps) for _, steps in orders), "host": platform.platform(),
        "batch": batch, "kernel_workers": workers, "loom_carrier_parallelism": workers,
        "spring_core_sha256": hashlib.sha256(spring_core.read_bytes()).hexdigest(),
        "warmups": warmups, "repeats": repeats, "mechanisms": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--python-free", type=Path, required=True)
    parser.add_argument("--java", type=Path, required=True)
    parser.add_argument("--javac", type=Path, required=True)
    parser.add_argument("--spring-core", type=Path, required=True)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--warmups", type=int, default=2)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.batch < 2 or args.workers < 2 or args.repeats < 1 or args.warmups < 0:
        parser.error("batch and worker counts 2+, repeats 1+, warmups 0+ required")
    try:
        report = compare(args.trace.resolve(), args.python_free.resolve(), args.java.resolve(), args.javac.resolve(),
                         args.spring_core.resolve(), args.batch, args.workers,
                         args.warmups, args.repeats)
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"benchmark subprocess failed:\n{error.stderr or error}\n")
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output} after verifying matching outputs")


if __name__ == "__main__":
    main()
