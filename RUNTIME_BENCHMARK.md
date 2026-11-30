# OrderRelay runtime concurrency benchmark

This benchmark is deliberately separate from the professor-provided discrete-event simulation (DES).

## What is being compared

1. **Python asyncio** — one event-loop thread; request coroutines suspend while waiting for arrivals, station permits, and modeled service latency.
2. **Python free-threaded** — Python 3.13+ free-threaded build with the GIL verified as disabled; `ThreadPoolExecutor` uses kernel threads.
3. **Java 21 Project Loom** — one virtual thread per request using `Executors.newVirtualThreadPerTaskExecutor()`.

The three runners read the **same generated CSV trace** for each load level and replication. The trace contains Poisson arrival timestamps and six exponential service demands per request. A companion `.stations.csv` sidecar carries the station rates, server counts, capacities, and retry settings; Java reads this sidecar rather than maintaining a second station-configuration table. A seed is shared by the three mechanisms for each paired replication.

## Workload assumptions

The default experiment uses a 1,000-second workload trace and 10 replications at the design baseline arrival rate (3.0 requests/second) and two peak loads (1.5× and 2× baseline: 4.5 and 6.0 requests/second). These are workload scenarios, not measured production traffic. The baseline station service rates, server counts, capacities, payment retry limit, and retry backoff are read from `OrderRelayConfig`; the benchmark does not maintain a separate hand-written copy of those design values.

Station settings match the current `orderrelay/system/config.py` baseline:

| Station | Service rate | Servers | Total capacity |
|---|---:|---:|---:|
| S1 | 2.0/s | 4 | Unlimited |
| S2 | 3.0/s | Infinite | Unlimited |
| S3 | 5.0/s | 1 | Unlimited |
| S4 | 1.0/s | 3 | 3 |
| S5 | 0.5/s | 5 | 8 |
| S6 | 2.8/s | 1 | 3 |

The runtime trace models the same six-stage pipeline, FIFO server permits, total-system capacity, the configured S4 admission retry limit and backoff, S4/S5 cancellation routing to S6, and S6 notification loss. The current configured shipper rejection probability is zero. Capacity `K` includes service plus waiting positions. The generated arrival and service inputs are identical across mechanisms; actual admission/drop outcomes can still differ slightly because wall-clock scheduling and timer resolution affect when concurrent arrivals contend for finite capacity.

## Interpreting the time scale

The benchmark converts trace arrival offsets, service demands, and retry backoff into real wall-clock waits using `--time-scale` (default `0.001`: one trace second becomes one millisecond). This is an intentional **I/O-wait workload model**: station service time represents waiting for an external service, not CPU computation. `asyncio.sleep`, `time.sleep`, and Java's timed wait are used consistently to model that latency; they are not claimed to be actual network or database I/O.

Consequently, this benchmark compares concurrency orchestration for an I/O-bound workload. It does **not** establish which runtime is fastest for CPU-bound computation, nor does it turn DES virtual time into runtime performance. Change the time scale only consistently across mechanisms and report it with results.

## Local review corrections

The experiment launches each Python mechanism in a fresh process. Use
`--python-async` and `--python-free` to choose interpreters explicitly.
The asyncio process starts with the GIL enabled and mechanism 2 with the
GIL disabled. A failed required mechanism produces a nonzero exit status
after saving the available CSV records.

The kernel-thread producer paces arrivals before submitting work to the
pool. Response latency starts at the scheduled arrival deadline and includes
pool queueing and scheduler lateness. Report the worker count with the
results. Python validates the shared station sidecar against the supported
baseline so a changed sidecar cannot silently diverge from Java.

Java source and trace are copied to the build folder for execution using
relative filenames, supporting Windows paths containing Vietnamese text.
Override `--java` and `--javac` with executable paths when needed.

The original OrderRelay DES remains separate: its application adapters in
`orderrelay/simulation/` use the supplied `bkitevsim/` event scheduler and
virtual-time event queue. The three runtime comparison runners do not use that
queue; they use real-time waits to compare asyncio, free-threaded Python, and
Java virtual-thread concurrency. They are not additional virtual-time DES
implementations. The supplied `bkitevsim/` framework is left unchanged.

## Windows prerequisites

### Python asyncio

Python 3.11+ is sufficient for the existing project and asyncio runner.

```powershell
py -3.13 -m orderrelay.runtime_benchmark.run --duration 10 --replications 1 --load-levels baseline
```

### Python free-threaded (Mechanism 2)

Install the official **Python 3.13+ free-threaded Windows build** (the `t` build). Open a terminal using that interpreter (commonly `py -3.13t`). The runner refuses to label a normal GIL-enabled interpreter as free-threaded. It checks both `sysconfig.get_config_var("Py_GIL_DISABLED")` and `sys._is_gil_enabled()`.

```powershell
py -3.13t -c "import sys,sysconfig; print(sys.version); print('Py_GIL_DISABLED =', sysconfig.get_config_var('Py_GIL_DISABLED')); print('GIL enabled =', sys._is_gil_enabled())"
py -3.13t -m orderrelay.runtime_benchmark.run --duration 10 --replications 1 --load-levels baseline
```

Expected verification is `Py_GIL_DISABLED = 1` and `GIL enabled = False`. If your Python distribution uses a different launcher alias, invoke that interpreter executable directly. The free-threaded mechanism is reported as skipped if the current interpreter does not pass both checks.

### Java 21 (Mechanism 3)

JDK 21 or newer is required. From the repository root:

```powershell
py -3.13 -m orderrelay.runtime_benchmark.workload --output workload_trace.csv --arrival-rate 3 --duration 1000 --seed 1000
javac -d build\java java\src\main\java\orderrelay\benchmark\VirtualThreadBenchmark.java
java -cp build\java orderrelay.benchmark.VirtualThreadBenchmark workload_trace.csv 0.001
```

The experiment runner compiles this source automatically unless `--skip-java` is supplied.

## Run the experiment matrix

Run all three load levels and 10 replications (90 mechanism-runs when all three runtimes are available):

```powershell
py -3.13 -m orderrelay.runtime_benchmark.run --duration 1000 --replications 10 --seed 1000 --time-scale 0.001 --output runtime_benchmark_results.csv
```

Run a quick smoke experiment:

```powershell
py -3.13 -m orderrelay.runtime_benchmark.run --duration 10 --replications 1 --load-levels baseline --time-scale 0.001 --output smoke_results.csv
```

Run only one mechanism directly:

```powershell
py -3.13 -c "import asyncio; from orderrelay.runtime_benchmark.python_runners import run_asyncio; print(asyncio.run(run_asyncio('workload_trace.csv')))"
py -3.13t -c "from orderrelay.runtime_benchmark.python_runners import run_free_threaded; print(run_free_threaded('workload_trace.csv'))"
```

Create a reusable workload trace independently:

```powershell
py -3.13 -m orderrelay.runtime_benchmark.workload --output workload_trace.csv --arrival-rate 3 --duration 1000 --seed 1000
```

## Tests

Run the project's available automated tests from the repository root:

```powershell
py -3.13 -m unittest discover -s tests -v
```

The included tests check deterministic trace generation and the asyncio runner's
request accounting. They do not replace a full free-threaded Windows run or the
full 90-run experiment.

## Metrics and limitations

The CSV includes submitted, completed and dropped requests; throughput; mean, median and P95 response time; process CPU time; CPU utilization relative to one core; wall-clock run time; and the time scale. Python also reports peak traced Python allocations, while Java reports heap used at the end of the run. **These memory fields are not directly comparable** and should not be plotted as one equivalent metric. CPU utilization is a process-level average relative to one core; values above 100% can occur with parallel execution.

The runtime CSV contains actual measurements only for mechanisms that were executed. A skipped/failed row includes its reason and must not be interpreted as a zero-performance result. The free-threaded runner requires a real GIL-disabled interpreter; ordinary CPython is not an acceptable substitute.

This benchmark does not replace the original DES, its analytical queueing models, or the team's verification/validation work. It does not automatically produce confidence intervals, warm-up removal, statistical significance tests, or experimental conclusions.

## Review command with explicit runtimes

```powershell
python -m orderrelay.runtime_benchmark.run --duration 10 --replications 1 --time-scale 0.01 --python-async <python3.13t.exe> --python-free <python3.13t.exe> --java <java.exe> --javac <javac.exe> --output build/local_review_smoke.csv
```

Use the same free-threaded Python executable for both Python mechanisms
to keep the interpreter build fixed while toggling its GIL mode.
The checked-in examples were produced before these local corrections.
Use the new output file to review the current code.


**Existing CSV files are historical.** The checked-in `runtime_benchmark_results.csv`
and `examples/runtime_benchmark_smoke_results.csv` were produced before the
load-level correction and use the older 1.5/3.0/4.5 requests-per-second
scenarios. Do not treat them as results for the current baseline/1.5×/2×
experiment. Generate a new output CSV from the updated runner before analyzing
measurements.
