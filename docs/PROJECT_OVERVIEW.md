# OrderRelay — Python DES Framework

> Starter repository for the CO3009 System Performance Evaluation assignment.
> This is an implementation skeleton, not a finished simulator.

## Purpose

Build a discrete-event simulation (DES) framework that evaluates a message-processing system.
The current working application model is OrderRelay: messages pass through six stations.
The framework is deliberately separated from the application so the queueing engine can be
verified independently and the application workflow can be changed without rewriting DES.

## Assignment alignment

The current assignment specification requires:
- M/M/1
- M/M/1/K
- M/M/∞
- M/M/n/n (Erlang loss)
- M/M/c
- M/M/c/K
- A timestamp-ordered event queue and logical processes
- Sequential/distributed dispatching concepts and asynchronous coordination
- Correct separation of virtual simulation time from wall-clock time
- Verification, validation, experiments, sensitivity analysis and reporting

The skeleton reserves modules for all of these. Some functions are intentionally TODO.

## Current working application model

The newly supplied design notes describe these stations:

| Station | Role | Queue model |
|---|---|---|
| S1 | API Gateway worker pool | M/M/c |
| S2 | Menu Cache, no waiting | M/M/∞ |
| S3 | Order Writer, one writer | M/M/1 |
| S4 | Payment Authorization, no waiting room | M/M/n/n |
| S5 | Shipper Assignment, bounded capacity | M/M/c/K |
| S6 | Notifier, one sender and bounded outbox | M/M/1/K |

Baseline values currently listed in the notes: arrival rate 3 requests/s; S1 μ=2/s,c=4;
S2 μ=3/s; S3 μ=5/s,c=1; S4 μ=1/s,n=3; S5 μ=0.5/s,c=5,K=8;
S6 μ=2.8/s,c=1,K=3.

These are configuration defaults from the working design, not requirements imposed by the
assignment PDF. Confirm ambiguous behavior with the design team before treating it as final.

## Important modeling rules

1. Simulation time is a numeric virtual clock. Never use `asyncio.sleep()` to represent service time.
2. A service completion at time `t + s` is another scheduled DES event.
3. Event ordering must be deterministic for equal timestamps (use a sequence number).
4. K means **total system capacity** (in service + waiting) in this codebase. Check this convention
   against the team's final design before reporting results.
5. Retries must be represented as explicit scheduled events/backoff, not hidden loops.
6. Distinguish order loss from notification-message loss. Do not combine their denominators.
7. Keep the generic queue models independent of OrderRelay business logic.

## Setup

Python 3.11+ recommended.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
python -m orderrelay
```

The starter tests validate basic interfaces only. A passing starter test suite does not mean
the simulator is complete or validated.

## Repository map

- `simulation/`: DES kernel, event queue, logical processes, dispatchers and async runner.
- `models/`: six reusable queue model definitions and admission rules.
- `system/`: OrderRelay stations and message-flow wiring.
- `metrics/`: metric definitions and collectors.
- `experiments/`: replications, warm-up handling and confidence intervals.
- `verification/`: analytical checks and invariants.
- `docs/`: coder division, interface contract and unresolved design questions.
- `tests/`: unit, integration and verification tests.

## Current limitations / TODOs

- Implement the event dispatcher and async coordination fully.
- Implement queue state transitions and all six model behaviors.
- Confirm exact message sequence, sender/receiver responsibilities and outcomes.
- Confirm S1/S3 waiting semantics, S4 retry/backoff rules, S5 reject/reoffer semantics,
  and whether K includes jobs in service.
- Define precisely how server utilization is aggregated for multiple servers and M/M/∞.
- Define separate drop-rate denominators for orders and notifications.
- Implement steady-state experiments, paired replications, confidence intervals and charts.
- Validate each queue model against analytical results before running the full network.
