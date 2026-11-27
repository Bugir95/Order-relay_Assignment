# Concurrency extension implementation status

## Implemented

- Preserved the supplied `bkitevsim` DES framework and existing OrderRelay DES.
- Added a separate runtime benchmark; it does not wrap or time the DES event loop.
- Added deterministic Poisson-arrival and exponential-service trace generation.
- Added a shared station-configuration sidecar consumed by Java, avoiding a second Java-side station table.
- Added Python asyncio and Python free-threaded runners.
- Added a Java 21 Project Loom runner using `Executors.newVirtualThreadPerTaskExecutor()`.
- Added paired experiment execution for low/normal/high arrival rates and configurable replications.
- Added CSV output, runtime checks for GIL-disabled Python, Windows/JDK commands, tests, and documentation.

## Verification actually performed in the development environment

Environment: Python 3.13.5 on Linux with `Py_GIL_DISABLED=0` and GIL enabled; OpenJDK 21.0.12.

| Check | Result |
|---|---|
| Python compilation (`compileall`) | Passed |
| Added unit tests | 2 passed |
| Original OrderRelay async DES, short run | Passed |
| Original OrderRelay sequential DES, short run | Passed |
| Java 21 source compilation | Passed |
| Python asyncio runtime smoke run | Passed |
| Java virtual-thread runtime smoke run | Passed |
| Shared trace and station sidecar consumed by Java | Passed |
| Python free-threaded execution | Not run: no GIL-disabled interpreter was available |
| Full 1,000-second × 10-replication × 3-load matrix | Not run |

The included `examples/runtime_benchmark_smoke_results.csv` contains actual short smoke-run measurements, not final experiment results. The Python free-threaded rows are marked skipped, not zero-performance results.

## Important limitations

1. Mechanism 2 is implemented but requires the user to run it under an actual Python 3.13+ free-threaded build. The ordinary Python interpreter available during development correctly failed the GIL-disabled check.
2. Java was compiled and executed with JDK 21 in the development environment, but not on the user's Windows installation. The documented commands target Windows PowerShell.
3. The runtime benchmark intentionally models station service as scaled I/O-style waiting. It evaluates I/O-bound concurrency orchestration, not CPU-bound throughput.
4. Python traced allocations and Java heap-used-at-end are different memory measures; do not compare them as equivalent peak-memory metrics.
5. Small smoke runs can show different finite-capacity drop outcomes across runtimes because wall-clock scheduling and timer precision affect contention. The offered arrival timestamps and per-request service demands are still identical.
6. No full experiment, confidence intervals, warm-up analysis, significance testing, validation against analytical steady-state results, or performance conclusions have been produced.
