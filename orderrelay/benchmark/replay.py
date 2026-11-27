"""Replay the same service visits with asyncio or free-threaded CPython."""
import argparse
import asyncio
import csv
import hashlib
import json
import math
import sys
import sysconfig
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from orderrelay.benchmark.trace import HEADER


def read_trace(path):
    with path.open(encoding="ascii", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != list(HEADER):
            raise ValueError("unexpected trace header")
        orders = {}
        previous_id = 0
        for row in reader:
            order_id, station, wait_us, iterations = map(int, row)
            if (not 1 <= order_id <= 2_147_483_647 or order_id < previous_id
                    or not 1 <= station <= 6 or not 0 <= wait_us <= 2_147_483_647
                    or not 0 <= iterations <= 10_000_000):
                raise ValueError(f"invalid trace row: {row}")
            orders.setdefault(order_id, []).append((station, wait_us, iterations))
            previous_id = order_id
    if not orders:
        raise ValueError("trace is empty")
    return list(orders.items())


def service(state, station, iterations):
    state ^= station
    for _ in range(iterations):
        state = (1_664_525 * state + 1_013_904_223) & 0xFFFFFFFF
    return state


async def async_order(order, released):
    order_id, steps = order
    state, ack = order_id, None
    for station, wait_us, iterations in steps:
        if wait_us:
            await asyncio.sleep(wait_us / 1_000_000)
        state = service(state, station, iterations)
        if station == 3:
            ack = time.perf_counter_ns() - released
    return order_id, state, ack, time.perf_counter_ns() - released, threading.get_native_id()


def thread_order(order, released):
    order_id, steps = order
    state, ack = order_id, None
    for station, wait_us, iterations in steps:
        if wait_us:
            time.sleep(wait_us / 1_000_000)
        state = service(state, station, iterations)
        if station == 3:
            ack = time.perf_counter_ns() - released
    return order_id, state, ack, time.perf_counter_ns() - released, threading.get_native_id()


def batches(orders, size):
    for i in range(0, len(orders), size):
        yield orders[i:i + size]


def p95_ms(values):
    values = sorted(values)
    return values[math.ceil(0.95 * len(values)) - 1] / 1e6 if values else None


def metrics(results, wall_ns):
    digest = hashlib.sha256()
    for order_id, checksum, *_ in results:
        digest.update(f"{order_id}:{checksum}\n".encode("ascii"))
    return {
        "orders": len(results),
        "acks": sum(result[2] is not None for result in results),
        "checksum": digest.hexdigest(),
        "wall_ms": wall_ns / 1e6,
        "orders_per_second": len(results) * 1e9 / wall_ns,
        "ack_p95_ms": p95_ms(r[2] for r in results if r[2] is not None),
        "completion_p95_ms": p95_ms(r[3] for r in results),
        "worker_ids_observed": len({r[4] for r in results}),
    }


async def asyncio_runs(orders, size, repeats):
    runs = []
    for _ in range(repeats):
        results = []
        start = time.perf_counter_ns()
        for batch in batches(orders, size):
            released = time.perf_counter_ns()
            results.extend(await asyncio.gather(*(async_order(order, released) for order in batch)))
        runs.append(metrics(results, time.perf_counter_ns() - start))
    return runs


def threaded_runs(orders, size, repeats, workers):
    runs = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for _ in range(repeats):
            results = []
            start = time.perf_counter_ns()
            for batch in batches(orders, size):
                released = time.perf_counter_ns()
                pending = [executor.submit(thread_order, order, released) for order in batch]
                results.extend(task.result() for task in pending)
            runs.append(metrics(results, time.perf_counter_ns() - start))
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--mechanism", choices=("asyncio", "kernel"), required=True)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--warmups", type=int, default=2)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if min(args.batch, args.workers, args.repeats) < 1 or args.warmups < 0:
        parser.error("batch, workers and repeats must be positive; warmups must be nonnegative")
    gil_enabled = getattr(sys, "_is_gil_enabled", lambda: True)
    if args.mechanism == "kernel" and (
        not sysconfig.get_config_var("Py_GIL_DISABLED") or gil_enabled() or args.workers < 2
    ):
        parser.error("kernel mode requires free-threaded CPython 3.13+, GIL disabled, and 2+ workers")
    orders = read_trace(args.trace)
    total = args.warmups + args.repeats
    if args.mechanism == "asyncio":
        runs = asyncio.run(asyncio_runs(orders, args.batch, total))
    else:
        runs = threaded_runs(orders, args.batch, total, args.workers)
        if gil_enabled():
            raise RuntimeError("GIL became enabled during the benchmark")
    print(json.dumps({"mechanism": args.mechanism, "version": sys.version,
                      "gil_enabled": gil_enabled(), "batch": args.batch,
                      "workers": args.workers if args.mechanism == "kernel" else 1,
                      "warmups": args.warmups, "samples": runs[args.warmups:]}))


if __name__ == "__main__":
    main()
