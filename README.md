# BkSys - BkiTevSim Simulation Framework

**BkiTevSim - System Performance Evaluation Simulation for Course CO3007**

---

## Overview

BkiTevSim is a simulation framework designed for system performance evaluation and simulation. Built for HCMC University of Technology (VNU-HCM) Course CO3007, this framework provides both synchronous and coroutine-based simulation capabilities with multiple dispatcher options.

### Build Targets

The following commands require GNU Make:

```bash
# Run all sample applications
make samples

# Run coroutine network simulation
make scenario-coroutine

# Run distributed sequential dispatcher app
make app-distributed

# Run simple synchronous app (no asyncio)
make app-synchronous

# Run the OrderRelay DES application
make orderrelay

# Display available targets
make help
```

### Individual Example Commands

```bash
# Network simulation (coroutine-based)
python3 -m scenarios.coroutine_network_sim

# Distributed sequential dispatcher (coroutine)
python3 -m apps.distributed_sequential_app

# Synchronous sequential dispatcher (sync)
python3 -m apps.synchronous_sequential_app
```

## Usage Examples

### Creating a Synchronous LP

```python
from bkitevsim.core import Event, BkSysLogicalProcess, BkSysLogicalProcessState

class MyLP(BkSysLogicalProcess):
    def initialize(self):
        event = Event(timestamp=0.0, sender_id=self.lp_id,
                      receiver_id=self.lp_id, event_type="COMPUTE", payload={"step": 0})
        self.send_event(event)

    def handle_event(self, event):
        self.local_virt_time = event.timestamp
        # Process event...
```

### Creating a Coroutine LP

```python
from bkitevsim.core import Event, BkSysCoLogicalProcess, BkSysLogicalProcessState

class MyCoLP(BkSysCoLogicalProcess):
    async def coroutine_run(self):
        event = Event(timestamp=0.0, sender_id=self.lp_id,
                      receiver_id=self.lp_id, event_type="START", payload={})
        self.send_event(event)

        while self._event_loop and self._event_loop.current_time < self._event_loop.end_time:
            event = await self.wait_for("COMPUTE")
            # Process event...
            await self.advance_time(0.1)
```

## License

This project is licensed under the terms specified in [LICENSE](LICENSE) - educational use only for course CO3007 at HCMC University of Technology.

---

**Copyright (C) 2026 pdnguyen of HCMC University of Technology VNU-HCM**

*BkiTevSim - System Performance Evaluation Simulation for Course CO3007*

---

# OrderRelay Implementation on BkSys/BkiTevSim

## Overview

This project extension retains the lecturer-provided `bkitevsim` framework and adds an OrderRelay application.

The application has eight Logical Processes (LPs): Source, S1-S6, and Sink.

## Environment

- Python 3.11+
- Standard library only for the OrderRelay DES; no external runtime dependency is required.

Run commands from the repository root.

## Running the OrderRelay Application

Run a single simulation:

```bash
python -m orderrelay --arrival-rate 3 --end-time 1000 --seed 2026 --output run.json
```

The simulation writes its output to the specified JSON file.

### Dispatcher Comparison

The same LP implementation can be run with either dispatcher:

```bash
python -m orderrelay --dispatcher async --seed 123 --end-time 1000
python -m orderrelay --dispatcher sequential --seed 123 --end-time 1000
```

The async path subclasses and reuses `BkSysCoEventLoop`, uses its `PriorityQueue`/`LadderQueue`, and dispatches equal-virtual-time event batches through asyncio coroutines.

The sequential path uses the supplied `SequentialEventDispatcher`.

Both use the same OrderRelay LP logic and station-specific random streams.

The async implementation is cooperative and single-threaded. It demonstrates asyncio task scheduling, not CPU parallelism. A wall-time comparison needs repeated controlled runs and careful interpretation; one-off timings are not evidence of a performance advantage.

## Implemented Coding Scope

The OrderRelay implementation includes:

- Six named Kendall queue models and steady-state analytical formulas.
- A timestamp-ordered DES engine using the provided BkSys `Event` and `BkSysLogicalProcess` abstractions.
- Asynchronous event-handler coordination with `asyncio.gather` for events sharing a virtual timestamp.
- Virtual time advances from event timestamps; service time is represented by scheduled completion events, never wall-clock sleeps.
- OrderRelay pipeline S1-S6, including finite capacity, FIFO waiting, payment retry, shipper rejection/retry, cancellation, notification loss, and HTTP ACK at S3.
- Raw counters and time-integrated utilization/queue-length metrics.
- Scenario definitions and raw replication runners with reproducible seeds.

## Design Assumptions That Require Team Confirmation

1. `K` means total system capacity (busy + waiting), standard M/M/c/K notation.
2. S1 and S3 have unbounded waiting queues, as indicated by the baseline table; this conflicts with another note saying S1 has no queue.
3. S4 retries a rejected admission up to three retries after the initial attempt.
4. S5 shipper rejection occurs after a service/offer attempt; retry re-enters the S5 admission process.
5. The customer HTTP response is measured at the S3 ACK. A separate notification-delivery latency is recorded for messages successfully processed by S6; it is not labelled as full food-delivery time.
6. The draft says S6 drop is a dropped notification, not a cancelled order.
7. The S5 rejection probability is an explicit configuration parameter and defaults to zero because the design does not provide a value.

## Deliberately Not Included

The implementation does not run the team's verification/validation plan, choose warm-up cutoffs, calculate confidence intervals, analyze experiment outcomes, create charts, or write conclusions.

Those are team-owned deliverables. The scenario and replication helpers only make raw runs reproducible.

## Result Integrity

JSON output is produced only by executing the simulator. No expected results or synthetic observations are embedded as experimental findings.

Analytical formulas are separate from simulated measurements and must be labelled as analytical if used in the report.

## Raw Experiment Runner

Generate raw paired replication records using the experiment runner:

```bash
python -m orderrelay.experiments.run --design screening --dispatcher async --replications 10
python -m orderrelay.experiments.run --design fine --dispatcher async --replications 10
```

Use `--dispatcher sequential` for the reference path.

The runner writes raw JSON records with scenario names and seeds. It does not calculate confidence intervals, discard warm-up, aggregate findings, or generate figures.

## Verification and Validation

The project provides automated verification tests and analytical queue validation. Run these commands from the repository root.

### 1. Verification

Verification runs the complete automated test suite, including checks for deterministic behaviour, event ordering, station capacity, accounting, workload handling, and runtime benchmark workload/runners.

**Windows (PowerShell):**

```powershell
py -m unittest discover -s tests -v
```

**Linux/macOS:**

```bash
python3 -m unittest discover -s tests -v
```

### 2. Analytical Queue Validation

Validation compares simulated queue behaviour against analytical queueing results using the isolated queue validation test.

**Windows (PowerShell):**

```powershell
py -m unittest tests.test_orderrelay.QueueChecks.test_isolated_queues_approach_analytical_values -v
```

**Linux/macOS:**

```bash
python3 -m unittest tests.test_orderrelay.QueueChecks.test_isolated_queues_approach_analytical_values -v
```

### 3. Using the Makefile (Optional)

GNU Make can be used as a shortcut for verification and validation:

```bash
make verify
make validate
```

On Windows:

```bash
make PYTHON=py verify
make PYTHON=py validate
```

GNU Make is optional. Users can run all OrderRelay verification and validation commands directly through Python without installing Make.

### 4. Cleaning Generated Cache Files

If GNU Make is available:

```bash
make clean
```

This removes Python cache files and the pytest cache. It does not remove source code or test files.

---

# Three-Mechanism Runtime Concurrency Comparison

## Overview

The project also includes a separate wall-clock runtime benchmark comparing three implementations of a request-processing workload:

1. **Python asyncio** - asynchronous request tasks using Python's asyncio event loop.
2. **Python free-threaded** - a threaded implementation using a free-threaded CPython build with the Global Interpreter Lock (GIL) disabled.
3. **Java 21 virtual threads** - a Java implementation using one virtual thread per request.

This benchmark is separate from the OrderRelay discrete-event simulation (DES). It measures wall-clock execution time while replaying a common generated workload trace. Its timings must not be confused with DES virtual time, and the benchmark does not establish that one mechanism is universally faster.

## Requirements

- Python for the benchmark runner and asyncio implementation.
- A Python 3.13+ free-threaded build with the GIL disabled for the free-threaded implementation.
- JDK 21 or later, including both `java` and `javac`, for the Java virtual-thread implementation.

The benchmark runner accepts explicit executable paths if the required interpreters or JDK tools are not on `PATH`.

## Workload and Measurement

For each replication, the runner generates one deterministic CSV trace containing request arrival times and service demands for all six stations. The same trace and station-configuration sidecar are supplied to all three mechanisms in that replication.

The workload supports three arrival-rate levels based on the configured OrderRelay baseline: baseline, 1.5x peak, and 2x peak. Results are written to a CSV file. The default configuration uses 10 replications per load level, giving 30 traces and 90 mechanism-run records when all three mechanisms complete successfully.

The benchmark records measures including completed and dropped requests, throughput, mean/median/p95 response time, CPU time, wall time, and memory-related values. These are runtime benchmark measurements, not DES performance metrics.

## Running the Three-Mechanism Benchmark

Run from the repository root. First ensure that the default Python interpreter is a suitable Python 3.13+ free-threaded build and that Java 21+ is available on `PATH`.

A small smoke run can be used to check the setup:

```bash
python -m orderrelay.runtime_benchmark.run --duration 10 --replications 1 --load-levels baseline --output runtime_benchmark_smoke.csv
```

Run the default benchmark matrix:

```bash
python -m orderrelay.runtime_benchmark.run --output runtime_benchmark_results.csv
```

If separate executable paths are needed, specify them explicitly:

```bash
python -m orderrelay.runtime_benchmark.run \
  --python-async python \
  --python-free python3.13t \
  --java java \
  --javac javac \
  --output runtime_benchmark_results.csv
```

Replace the executable names above with the actual paths or commands installed on the machine. The free-threaded interpreter must be a build with the GIL disabled; selecting an ordinary Python interpreter does not make it free-threaded. The runner checks this requirement and reports a failed/skipped mechanism if it is not met.

The runner compiles the Java source into `build/java/` automatically. This directory contains generated build output and can be deleted after the benchmark; it is recreated on the next run.

### Important Interpretation Notes

- The three implementations receive the same generated input trace within each replication; their wall-clock execution times are measured separately.
- The benchmark uses scaled real-time waits to replay arrival and service intervals. `--time-scale` controls the wall-clock duration represented by one trace-time second.
- The free-threaded implementation requires a genuine free-threaded Python build with the GIL disabled.
- The Java implementation requires Java 21 or later because it uses virtual threads.
- A failed or skipped mechanism is not a valid three-way comparison. Check that all three mechanisms have `completed` status in the output CSV before analyzing a replication.
- Results depend on hardware, operating system, runtime versions, worker settings, and other machine load. Report the environment and experimental settings alongside any comparison.

---

## Project Structure

```text
Order-relay_Assignment/
├── apps/                         # BkiTevSim example applications
├── bkitevsim/                    # Lecturer-provided simulation framework
├── java/src/                     # Java 21 virtual-thread benchmark source
├── orderrelay/
│   ├── experiments/              # Scenarios, replications, raw experiment runner
│   ├── metrics/                  # Simulation metrics collection
│   ├── models/                   # Queueing models and analytical formulas
│   ├── runtime_benchmark/        # Three-mechanism runtime benchmark
│   ├── simulation/               # DES engine and event inbox
│   └── system/                   # OrderRelay LPs, configuration, application
├── scenarios/                    # BkiTevSim coroutine example
├── tests/                        # OrderRelay and runtime benchmark tests
├── LICENSE
├── Makefile
├── README.md
└── pyproject.toml
```