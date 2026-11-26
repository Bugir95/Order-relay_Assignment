# Three-Coder Work Division

## Status: shared foundation already built

To remove the "Coder 2 and 3 wait for Coder 1" dependency, the shared basics are already
implemented and tested (see `INTERFACE_CONTRACT.md`): Event/Job, EventQueue, LogicalProcess,
SequentialDispatcher, random streams, the generic `QueueModel` plus all six model classes and
a factory, `Router`, and `QueueLP`. A Source -> QueueLP -> Sink toy run works today.
**Everybody can start coding against these immediately.** The lists below are what is *left*;
items marked (done) exist already and only need review/extension.

### Rebalancing for a short deadline

Coder 1 and Coder 2 have less core work now, and Coder 3 has the most (S1-S6 flow, retries,
metrics, experiments). Suggested hand-offs:

- **Coder 1** (kernel is finished): own the **dispatcher comparison study** (sequential vs
  distributed vs asyncio: wall-clock time, events/s vs load; the professor wants the pros and
  cons of asyncio analysed), then the experiment runner + confidence intervals + replications.
- **Coder 2** (after analytic formulas + model tests): take `metrics/collector.py` and
  `verification/invariants.py`, since both consume `station.observations` and model counters.
- **Coder 3**: focus on config, SourceLP/SinkLP, routers (S4 retry, S5 reoffer, S6), topology
  wiring and the report. Resolve the open design questions first.


## Coder 1 — DES kernel and asynchronous coordination

**Owns:** `orderrelay/simulation/`

Responsibilities:
1. Event representation and deterministic event ordering.
2. EventQueue implementation and tests.
3. LogicalProcess base contract and scheduler binding.
4. Sequential dispatcher and virtual clock.
5. Distributed/partitioned dispatcher design and causality strategy.
6. Async orchestration with asyncio (TaskGroup, gather, Futures/as_completed as appropriate).
7. End-time termination, event counters, task errors and cancellation.
8. Trace logging and scheduler-level tests.

**Status:** items 1-7 are done: Event/EventQueue/LP, sequential + distributed (per-LP queues) + asyncio dispatchers with identical results, `Simulation` class (assignment Figure 4), wall-clock vs virtual stats. Remaining: optional LadderQueue, richer trace logging, more tests.

**Deliverable:** A generic DES engine that can run toy LPs without any OrderRelay-specific code.

## Coder 2 — Queueing models and station queue mechanics

**Owns:** `orderrelay/models/`, `orderrelay/system/queue_lp.py`, `orderrelay/verification/`

Responsibilities:
1. Implement all six required models: M/M/1, M/M/1/K, M/M/∞, M/M/n/n, M/M/c, M/M/c/K.
2. Define admission, service-start, waiting-buffer and completion transitions.
3. Implement exponential service sampling through injected random generators.
4. Preserve FIFO and capacity invariants.
5. Implement the generic QueueLP wrapper with Coder 1's LP/event interfaces.
6. Add theoretical queue formulas and compare simulation against analytical results.
7. Write unit tests for boundaries, full buffers, idle servers and completions.

**Status:** items 1-5 are implemented in basic form (shared `QueueModel`, `QueueLP`). Remaining: 6 (formulas and comparison) and 7 (per-model tests; shared tests exist in `tests/test_queue_models.py`).

**Deliverable:** Six independently tested queue models and a generic station LP.

## Coder 3 — OrderRelay application, metrics, experiments and integration

**Owns:** `config.py`, `orderrelay/system/` except `queue_lp.py`, `metrics/`, `experiments/`, `orderrelay/__main__.py`, integration tests/docs.

Responsibilities:
1. Confirm the six-station message flow and sender/receiver responsibilities with design team.
2. Configure S1–S6 using the required queue models.
3. Implement SourceLP, SinkLP and topology wiring.
4. Implement order IDs, message types, HTTP ACK semantics and terminal outcomes.
5. Implement S4 payment retries/backoff and S5 shipper rejection/reoffers as explicit events.
6. Keep S6 notification-message drops distinct from order drops.
7. Define and calculate utilization, drop rate and response time precisely.
8. Implement workloads, warm-up, replications, paired seeds, confidence intervals and reports.
9. Integrate the engine and queue models; maintain runnable scenarios.

**Deliverable:** A complete OrderRelay scenario running on the generic engine with reproducible performance reports.

## Shared integration rules

- The Event, LogicalProcess, dispatcher, Job, Router and QueueLP interfaces are already published in `INTERFACE_CONTRACT.md`.
- Do not create a second scheduler, virtual clock, event-type list or random-number helper.
- Coder 3 wires the application only through the published LP/event/Router APIs.
- Changes to shared interfaces require a short design discussion and a pull request.
- Each coder writes tests for their owned modules.
- Merge feature branches into `dev`; only tested `dev` is merged to `main`.

## Suggested branches

- `main` — stable releases
- `dev` — integration
- `feature/des-kernel` — Coder 1
- `feature/queue-models` — Coder 2
- `feature/orderrelay-app` — Coder 3
