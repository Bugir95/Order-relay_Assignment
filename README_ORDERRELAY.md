# OrderRelay implementation on BkSys/BkiTevSim

This project extension retains the lecturer-provided `bkitevsim` framework and adds an OrderRelay application. The application has eight LPs: Source, S1-S6, and Sink.

## Environment

- Python 3.11+
- Standard library only; no external runtime dependency is required.

Run from the repository root:

```bash
python -m orderrelay --arrival-rate 3 --end-time 1000 --seed 2026 --output run.json
```

## Implemented coding scope

- Six named Kendall queue models and steady-state analytical formulas.
- A timestamp-ordered DES engine using the provided BkSys `Event` and `BkSysLogicalProcess` abstractions.
- Asynchronous event-handler coordination with `asyncio.gather` for events sharing a virtual timestamp.
- Virtual time advances from event timestamps; service time is represented by scheduled completion events, never wall-clock sleeps.
- OrderRelay pipeline S1-S6, including finite capacity, FIFO waiting, payment retry, shipper rejection/retry, cancellation, notification loss, and HTTP ACK at S3.
- Raw counters and time-integrated utilization/queue-length metrics.
- Scenario definitions and raw replication runners with reproducible seeds.

## Design assumptions that require team confirmation

1. `K` means total system capacity (busy + waiting), standard M/M/c/K notation.
2. S1 and S3 have unbounded waiting queues, as indicated by the baseline table; this conflicts with another note saying S1 has no queue.
3. S4 retries a rejected admission up to three retries after the initial attempt.
4. S5 shipper rejection occurs after a service/offer attempt; retry re-enters the S5 admission process.
5. The customer HTTP response is measured at the S3 ACK. A separate notification-delivery latency is recorded for messages successfully processed by S6; it is not labelled as full food-delivery time.
6. The draft says S6 drop is a dropped notification, not a cancelled order.
7. The S5 rejection probability is an explicit configuration parameter and defaults to zero because the design does not provide a value.

## Deliberately not included

The implementation does not run the team's verification/validation plan, choose warm-up cutoffs, calculate confidence intervals, analyze experiment outcomes, create charts, or write conclusions. Those are team-owned deliverables. The scenario and replication helpers only make raw runs reproducible.

## Result integrity

JSON output is produced only by executing the simulator. No expected results or synthetic observations are embedded as experimental findings. Analytical formulas are separate from simulated measurements and must be labelled as analytical if used in the report.

## Dispatcher comparison

The same LP implementation can be run with either:

```bash
python -m orderrelay --dispatcher async --seed 123 --end-time 1000
python -m orderrelay --dispatcher sequential --seed 123 --end-time 1000
```

The async path subclasses and reuses `BkSysCoEventLoop`, uses its
`PriorityQueue`/`LadderQueue`, and dispatches equal-virtual-time event batches
through asyncio coroutines. The sequential path uses the supplied
`SequentialEventDispatcher`. Both use the same OrderRelay LP logic and
station-specific random streams. The async implementation is cooperative and
single-threaded: it demonstrates asyncio task scheduling, not CPU parallelism.
A wall-time comparison needs repeated controlled runs and careful interpretation;
one-off timings are not evidence of a performance advantage.

## Raw experiment runner

```bash
python -m orderrelay.experiments.run --design screening --dispatcher async --replications 10
python -m orderrelay.experiments.run --design fine --dispatcher async --replications 10
```

Use `--dispatcher sequential` for the reference path. The runner writes raw JSON
records with scenario names and seeds. It does not calculate confidence
intervals, discard warm-up, aggregate findings, or generate figures.

## Separate runtime concurrency benchmark

The asyncio, Python free-threaded, and Java 21 virtual-thread comparison is
implemented separately from the DES in `orderrelay/runtime_benchmark/`.
See [RUNTIME_BENCHMARK.md](RUNTIME_BENCHMARK.md) for workload assumptions,
Windows setup, execution commands, trace semantics, and metric limitations.
The runtime benchmark replays the same generated CSV arrival/service trace
across mechanisms; its wall-clock timings must not be confused with DES virtual
time.
