<!--
FILE OWNER: ALL CODERS (team contract; Coder 3 maintains)
PURPOSE: Ownership, shared interfaces, milestones, and integration responsibilities.
IMPLEMENTATION CHECKLIST:
- Confirm exact method signatures and event payload fields together before implementation.
- Update ownership only by team agreement; avoid overlapping edits to another coder’s modules.
- Record decisions on retries, capacity, metric definitions, random streams, and async execution here.
-->

# Work division — 3 coders

## Shared engineering rules

1. Agree on the interfaces below before parallel coding.
2. Each coder works on a separate branch and opens a pull request.
3. Do not edit another coder's owned modules without discussing it first.
4. Every feature must include tests.
5. Use virtual timestamps for all simulated delays. Never use `asyncio.sleep()` for service time.
6. Use a separate `random.Random(seed)` per replication. Avoid module-global random state.
7. Keep business rules (payment retry, shipper rejection, notification drop) outside the generic DES scheduler.

## Coder 1 — DES engine and asynchronous coordination

**Owns:** `orderrelay/simulation/`

Tasks:
- Implement and test Event/EventQueue ordering, including deterministic tie-breaking.
- Complete Dispatcher lifecycle, end-time handling, causality checks, and event counting.
- Implement LogicalProcess registration/binding and event delivery.
- Define the async coordination boundary required by the course. Preserve virtual-time ordering; asynchronous tasks must not advance simulation time using wall-clock sleeps.
- If sequential and distributed dispatchers are required, define a common dispatcher interface and implement the sequential version first.
- Add tests for same-time events, empty queue, end-time cutoff, invalid target LP, and causality.

**Deliverable:** tested DES engine that can run a small toy Source → Queue → Sink simulation.

## Coder 2 — Queueing models and generic station behavior

**Owns:** `orderrelay/models/` and `orderrelay/system/queue_lp.py`

Tasks:
- Implement admission semantics for M/M/c, M/M/∞, M/M/1, M/M/n/n, M/M/c/K, and M/M/1/K.
- Implement QueueLP arrival and service-completion handling with FIFO waiting where applicable.
- Track per-job arrival/start/completion timestamps.
- Track busy-server time correctly for multiple servers and finite observation windows.
- Enforce total-capacity convention K = jobs in service + jobs waiting for S5/S6.
- Add tests for idle-server admission, FIFO waiting, full buffer rejection, infinite-server behavior, and utilization accounting.

**Deliverable:** reusable, tested queue model components independent of OrderRelay business flow.

## Coder 3 — OrderRelay workflow, metrics, experiments, and integration

**Owns:** `orderrelay/config.py`, `orderrelay/system/orderrelay_system.py`, `source_lp.py`, `sink_lp.py`, `metrics/`, `experiments/`, `tests/integration/`, and docs.

Tasks:
- Build the 8-LP topology: SourceLP + S1–S6 + SinkLP.
- Wire the actual message flow and payload/order identifiers.
- Implement payment authorization retry/backoff (maximum 4 attempts total) and shipper rejection/re-offer (maximum 4 offers total), coordinating with Coder 2's queue interface.
- Define order-level vs message-level drop accounting.
- Calculate utilization, drop rate, mean response time, and conservation/accounting indicators.
- Implement baseline and study-factor configurations (`n4`, `(c5,K5)`), replications, paired seeds, warm-up removal, and 95% confidence intervals.
- Add end-to-end tests and document assumptions.

**Deliverable:** runnable OrderRelay scenarios, experiment runner, and metrics report.

## Integration contract (agree before coding)

### Event
`Event(time, event_type, target_lp, payload)`; event ordering is by `time`, then stable sequence number.

### Common event types
- `ARRIVAL`
- `SERVICE_COMPLETE`
- `RETRY_PAYMENT`
- `SHIPPER_REOFFER`
- `NOTIFICATION`

### Job payload minimum
```python
{
    "order_id": int,
    "created_at": float,
    "attempt": int,       # only for retry/offer flows
    "message_type": str,  # for notification messages
}
```

### Logical process
- `initialize() -> None`
- `handle_event(event: Event) -> None`
- `send(event: Event) -> None`

### Queue station
- Accept an arrival event with an order/message payload.
- Decide immediate service, FIFO wait, or reject using its QueueModel.
- Schedule service completion at `now + Exp(mu)`.
- On completion, forward the job to the configured next LP.
- Return structured counters/state for metrics; do not print from the event loop.

### Configuration
All rates are in per-second units; all timestamps/durations are simulation seconds. `K` means total system capacity for finite-capacity stations.

## Integration milestones

1. **Milestone 1:** Coder 1 delivers event queue + dispatcher; Coder 2 delivers queue model admission policies; Coder 3 delivers config + topology skeleton.
2. **Milestone 2:** connect generic QueueLP to DES engine using the agreed Event/LP interface.
3. **Milestone 3:** implement S4/S5 retry and rejection rules; settle accounting definitions.
4. **Milestone 4:** integrate metrics and experiment runner; run baseline.
5. **Milestone 5:** verification against analytical M/M/1, M/M/c, M/M/n/n, and finite-capacity queue results; then full-system experiments.

## Pull request checklist

- [ ] Scope limited to owned files
- [ ] Tests added/updated
- [ ] `pytest` passes
- [ ] No real-time sleep used for simulated service
- [ ] Random seed behavior is reproducible
- [ ] Units and assumptions documented
