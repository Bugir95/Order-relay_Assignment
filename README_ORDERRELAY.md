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

- Six named Kendall queue models and steady-state analytical formulas for isolated queues.
- A timestamp-ordered DES engine using the provided BkSys `Event` and `BkSysLogicalProcess` abstractions.
- One asyncio task per LP. Delivery buffers the event and resolves a Future to wake
  the waiting LP. Each LP processes its matching events in delivery order.
- Virtual time advances from event timestamps; service time is represented by scheduled completion events, never wall-clock sleeps.
- OrderRelay pipeline S1-S6, including finite capacity, FIFO waiting, payment retry, shipper rejection/retry, cancellation, notification loss, and HTTP ACK at S3.
- Raw counters, end-of-run occupancy, and time-integrated utilization/queue-length metrics.
- Scenario definitions, raw replication runners, and a ten-seed statistical summary.

## Design assumptions that require team confirmation

1. `K` means total system capacity (busy + waiting), standard M/M/c/K notation.
2. S1 and S3 have unbounded waiting queues, as indicated by the baseline table; this conflicts with another note saying S1 has no queue.
3. S4 retries a rejected admission up to three retries after the initial attempt.
4. S5 shipper rejection occurs after a service/offer attempt; retry re-enters the S5 admission process.
5. The customer HTTP response is measured at the S3 ACK. A separate notification-delivery latency is recorded for messages successfully processed by S6; it is not labelled as full food-delivery time.
6. The draft says S6 drop is a dropped notification, not a cancelled order.
7. The S5 rejection probability is an explicit configuration parameter and defaults to zero because the design does not provide a value.

## Evaluation status

Run `python -m unittest discover -s tests -v` for queue, ordering, accounting,
repeatability, async/sequential parity, and isolated-queue analytical checks.
The files in `results/` include an asyncio baseline and exploratory sweeps
using the sequential reference. The summary tool calculates
sample statistics and 95% Student-t intervals for ten seeds; it does not
decide whether an assumption is realistic or a configuration is acceptable.
The warm-up cutoff, final run length, validation evidence, interpretation and
report conclusions still require the team. See `PHASE2_EVALUATION_PLAN.md`.

## Result integrity

JSON output is produced only by executing the simulator. Analytical formulas
are separate from simulated measurements. `orders_cancelled`, S4/S5 attempt
blocking, and S6 notification loss have different denominators. The simulation
does not model food delivery time.

## Dispatcher comparison

The same LP implementation can be run with either:

```bash
python -m orderrelay --dispatcher async --seed 123 --end-time 1000
python -m orderrelay --dispatcher sequential --seed 123 --end-time 1000
```

The async path subclasses `BkSysCoEventLoop` and uses its timestamp priority
queue. A sender schedules an event and continues its work. The receiver's task
resumes when delivery resolves its Future. The scheduler cancels the idle LP
tasks at the end and the adapter closes each station's time integrals at the
configured horizon. The sequential dispatcher calls the same LP handlers
directly and serves as a reference for simulation metrics. Both use the same
station-specific random streams. The async scheduler runs cooperatively on
one thread.
The sequential dispatcher is a verification reference. The
[three-mechanism experiment](MECHANISM_EVALUATION.md) compares asyncio,
free-threaded CPython kernel threads and Spring's Loom virtual threads on a
shared OrderRelay workload trace.

## Raw experiment runner

```bash
python -m orderrelay.experiments.run --design baseline --dispatcher async --replications 10 --output results/baseline_raw.json
python -m orderrelay.experiments.run --design screening --dispatcher async --replications 10 --output results/screening_raw.json
python -m orderrelay.experiments.summarize results/screening_raw.json --output results/screening_summary.csv
```

The runner uses the async dispatcher by default and writes JSON with the
configuration and seed of each run. Use
`--dispatcher sequential` to reproduce a configuration with the reference
dispatcher. The summary requires ten unique seeds. Both tools work with
regular JSON or gzip-compressed JSON. The observation window starts at
virtual time zero. See [the recorded runs](results/README.md) for the exact
commands and interpretation limits.
