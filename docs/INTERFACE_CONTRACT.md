# Shared Interface Contract

This is the integration boundary between the three coders. **Everything in this file is
already implemented in code** (see "Where it lives") and covered by `tests/test_engine_basics.py`.
Changing anything here needs a short team discussion, because all three people depend on it.

## Where it lives

| Piece | File |
|---|---|
| Event, EventType | `orderrelay/simulation/events.py` |
| Job | `orderrelay/simulation/job.py` |
| EventQueue | `orderrelay/simulation/event_queue.py` |
| LogicalProcess | `orderrelay/simulation/logical_process.py` |
| SequentialDispatcher | `orderrelay/simulation/dispatcher.py` |
| Random streams | `orderrelay/rng.py` |
| QueueModel (+ six models, factory) | `orderrelay/models/` |
| Router, QueueLP | `orderrelay/system/router.py`, `orderrelay/system/queue_lp.py` |

## Event

Fields: `time` (virtual seconds, finite and >= 0), `sequence`, `target_lp` (LP id string),
`event_type`, `payload` (dict).

- **LPs never set `sequence`.** They leave it at 0; the dispatcher assigns a global counter
  at scheduling time. Equal timestamps are therefore processed in scheduling order.
- Event types are the constants in `EventType`: `ARRIVAL`, `SERVICE_COMPLETE`, `RETRY`,
  `MESSAGE_DELIVERY`, `TIMER`. Add new names there, not as loose strings.
- A job travels as `event.payload["job"]`.

## Job

`Job(job_id, created_at, order_id=None, message_type="request", attempt=0, source_station=None, meta={})`

- `job_id` is unique per job/message. `order_id` links jobs to a business order.
- **Retries re-use the same Job object** with `attempt` incremented.
- Jobs compare and hash by identity, so stations can use them as dict keys.
- Anything application-specific that generic code does not need goes in `meta`.

## Logical Process

Every LP has `lp_id`, `local_virtual_time`, `now`, `initialize()`, `handle_event(event)`.

- **Emit events with `self.send(target_lp, event_type, payload=None, delay=0.0)`.**
  The event is scheduled at `now + delay`; `delay` must be >= 0 (no events in the past).
  Sending to yourself is just `self.send(self.lp_id, ...)`.
- The dispatcher sets `local_virtual_time = event.time` immediately before `handle_event`,
  so `self.now` is the time of the event being handled.
- `initialize()` runs once, at time 0, before the first event; use it to schedule first events.

## Dispatcher (sequential)

`SequentialDispatcher(EventQueue(), end_time, trace=None).run([lps...])`

- All LPs are registered and initialized, then events run in (time, sequence) order.
- Events with `time <= end_time` are processed (end time is inclusive). Later events are
  left in the queue. After `run()`, `now == end_time`.
- Scheduling an event earlier than `now` raises `ValueError`; an event for an unknown LP
  raises `KeyError`.
- `run()` returns `{"events_processed": ..., "final_time": ...}`.
- `trace` is an optional callable `trace(event)` called before each event is handled.
- Not agreed yet (Coder 1): the distributed dispatcher and the async runner.

## Time and random numbers

- All timestamps and durations are virtual seconds.
- Service duration is sampled from Exp(mu), then completion is scheduled at `now + duration`.
- **Never `asyncio.sleep(service_duration)`.**
- **Nobody calls the global `random` functions.** Every random draw comes from a named
  stream: `streams = RandomStreams(seed)`, then `streams.stream("station:S1:service")`.
  Naming convention: `source:arrivals`, `station:<id>:service`, `retry:<id>`.
  This keeps unrelated draws from shifting paired-experiment results.
- Replication `i` of an experiment uses `RandomStreams(replication_seed(base_seed, i))`.
  Use the same replication seeds across scenarios you want to compare (paired runs).

## Queue model (generic, no OrderRelay knowledge)

All six models share the `QueueModel` base. Build them with
`create_queue_model(kind, service_rate, servers=1, capacity=None)` where `kind` is one of
`mm1`, `mm1k`, `mmc`, `mmck`, `mminf`, `mmnn` (the names used in `config.py`).

- **K (`capacity`) means TOTAL system capacity (in service + waiting).** `None` = unbounded.
  `servers` is `math.inf` for M/M/∞; M/M/n/n has `capacity == servers`.
  If the team later decides K means waiting-room only, change it in `QueueModel.admit` only.
- `admit(job, now) -> AdmissionResult(accepted, service_starts, reason)`.
  Rejection reason is `"capacity_full"`.
- `service_completed(now) -> Job | None`: returns the next waiting job, which **starts
  service now** (strict FIFO), or `None` if nobody was waiting. The model does not know which
  job finished; QueueLP tracks that.
- The model never samples times or schedules events. QueueLP calls
  `model.sample_service_time(rng)` and schedules the completion.
- Counters: `arrivals`, `accepted`, `rejected`, `completed`. Time-weighted integrals
  `busy_time` and `system_time`; call `model.finalize(end_time)` before reading them.
  (Utilization of a pool = `busy_time / (servers * measured_time)`; the M/M/∞ convention
  is still an open question, see `OPEN_DESIGN_QUESTIONS.md` item 9.)

## Station LP and routing

`QueueLP(lp_id, queue_model, rng, router=None, next_lp=None)` is generic and contains **no
business rules**.

- `ARRIVAL` event: admits the job; if service starts, schedules `SERVICE_COMPLETE` to itself.
- `SERVICE_COMPLETE` event: starts the next waiting job (if any), **then** calls
  `router.on_completed(station, job, now)`.
- A rejected arrival calls `router.on_rejected(station, job, now, reason)`.
- **A `Router` is where application behavior lives**: forwarding, S4 payment retry/backoff,
  S5 reoffer, cancellation, notifications. A router acts by calling `station.send(...)`.
  `ForwardRouter(next_lp)` is the simple default (completed jobs go to `next_lp`; rejections
  are just lost). If no router is given, `next_lp` builds a `ForwardRouter`.
- Raw data: `station.observations` is a list of `StationObservation(job, arrival_time,
  outcome, service_start_time, completion_time, reason)`, one per job outcome
  (`"completed"` or `"rejected"`). The metrics collector (Coder 3) reads these; do not
  store only averages.

## Rules that keep the three parts independent

1. Only Coder 1 changes `simulation/`; only Coder 2 changes `models/`; application code
   (`system/` except `queue_lp.py`, `metrics/`, `experiments/`, `config.py`) is Coder 3.
2. Business logic goes in routers / application LPs, never in `QueueModel` or `QueueLP`.
3. Do not create a second scheduler, clock, event type list or RNG helper.
