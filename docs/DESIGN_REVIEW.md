# Design Review: team design vs. assignment PDF vs. asyncio

Written after reading `hk261_dasyn_asspe.pdf` and the team's design notes. Part A is the
code skeleton against the professor's PDF (fixed already). Part B lists problems in the team's
design that the designer asked to be checked. Part C proposes definitions to settle them.

## A. Skeleton vs. the assignment PDF

| PDF requirement | Status |
|---|---|
| Six queue models (M/M/1, 1/K, ∞, n/n, c, c/K) | Done (`models/`, shared `QueueModel`); per-model tests and formulas still to do (Coder 2) |
| Event has time, source, destination, payload | **Fixed:** `source_lp` added, filled by `LP.send` |
| LP + state; LP local virtual time set by dispatcher | Done |
| Sequential dispatcher, central priority queue | Done |
| Distributed dispatcher, local queue per LP, selects LPs for sequential processing | **Added** (was a TODO stub); gives identical results to sequential |
| Simulation class: `register_model`, `create_LogicalProcess`, `run`, `_create_dispatcher`, stats (Fig. 4) | **Added** (`Simulation`, `SimulationOptions`) |
| Reference Server: `arrival()`, `beginService()`, `endService()`; Processing event creates notifications/logs | **Aligned:** `QueueLP.arrival/begin_service/end_service`; notifications/logs = router calls + `station.observations` |
| asyncio: gather / TaskGroup / Runner / Future, task lifecycle (cancel, timeout, failures) | **Added** `AsyncDispatcher`: Runner + TaskGroup + Futures, `handler_timeout`, error propagation, cancellation. (`gather`/`as_completed` suit the experiment runner: run replications concurrently) |
| Virtual time separated from wall-clock time; waiting and timestamps controlled by the scheduler | Done: no `sleep` for service time; stats report both under different names |
| LadderQueue | **Not done.** Heap `EventQueue` used (satisfies "least timestamp first"); swap-in point exists |
| Verification vs validation, experiments, report (Parts 2-3 of scoring) | Still to do: this is where the marks are |

First wall-clock numbers (one laptop-class sandbox, 5000 virtual seconds, ~61k events, same results):
sequential ~153k events/s, distributed ~112k events/s, asyncio ~56k events/s. Asyncio is
about 2.7x slower here because the dispatcher keeps strict timestamp order, so it can never
run two events at once and only pays task-switch overhead. That is a real finding for the
"pros and cons of asyncio" analysis, but it needs proper replications and a load sweep.

## B. Problems in the team design

1. **S4 retry contradicts itself.** The station table says refused -> back-off -> up to 3 retries.
   "Real behavior" and "Refined boundary" say all busy -> drop. The baseline theory (34.6%
   loss, 1.962/s forwarded) is Erlang-B **without** retries.
2. **The theory table only holds without feedback.** I recomputed it: S4 34.6%, S5 6.8% /
   73.1% / 2.27 s, S6 11.8% / 57.6% / 0.616 s, S1 37.5% / 0.515 s are all correct, but only
   if S4 has no retries, S5 has `P5_reject = 0`, and each station receives only the previous
   station's output. Retries and S5 reject->requeue create feedback and non-Poisson arrivals,
   so the formulas become approximations. **Validate against theory only with retries off and
   `P5_reject = 0`**, then show the effect of retries as a separate experiment.
3. **S6 input is understated.** The table feeds S6 with 1.83/s (S5 output). The described flow
   also notifies on S4 drops, shipper status and order accepted, so S6 sees more. The K6
   results (11.8%, 7.18%, 4.48%) change once the real message table is fixed.
4. **`P5_reject` is a workload parameter but never appears** in the baseline or the study factors.
5. **Lunch rush is lower than the baseline.** Baseline λ = 3/s, but "lunch rush" raises λ from 1
   to 1.5 or 2. Figure 2 says "req/min" while everything else is per second.
6. **Naming is inconsistent.** Stations are S1-S6, messages M1-M7, and the metrics text calls
   stations "M4/M5/M6". "n4" is called the shipper fleet but S4 is payment connections.
   Figure 1 says "(c6, K6) = (7, 10)" but means (c5, K5). Phase 2 lists c6, which is the
   constant 1. The `w5, K5` table starts from "(5, 8)", but w5 = K5 - c5 = 3 at baseline.
   "End-to-end delivery time" is used although cooking and delivery are out of scope.
7. **S1 queue is unclear.** S1 is M/M/c (infinite waiting line) yet the text says "M1 has no
   queue". (Already open question 2.)
8. **Metrics are not defined precisely enough** (see C). In particular "mean response time < 5 s"
   does not say what is being timed, and M/M/∞ (S2) has no utilization.

## C. asyncio-specific points and proposed definitions

- **What is blocking and what is not.** The only blocking wait is the client waiting for the HTTP
  reply. In the simulation this is a pending Future/event resolved when S3 sends the ACK, not a
  stopped simulator. Everything after the ACK (payment, shipper, notification) is asynchronous.
- **Two response times, not one.** `R_http` = request -> ACK (S1 + S2 + S3), the only time the user
  waits. `R_notify` = request -> notification delivered (through S4-S6, including retries).
  Report each per station too. Use `R_http` for the "< 5 s" goal.
- **S3 is a fork.** At S3 completion, the ACK to the customer and the payment request leave at
  the same virtual time; the two events are ordered by sequence number. The router for S3
  sends both.
- **Utilization:** pool utilization = `busy_time / (servers * measured_time)` for finite pools.
  For M/M/∞ report mean busy servers (= λ/μ), not a percentage.
- **Drop rates:** orders dropped at S4/S5 are divided by orders offered; notifications dropped
  at S6 are divided by notifications offered. Never mix the two denominators.
- **Rush hour:** define it as λ above the baseline (e.g. 3, 4, 5/s), not below.
- **Where does the shipper app sit?** Proposal for the 8 LPs (Source, S1-S6, Sink): the S5 service
  time includes the shipper's reply, and the S5 router rejects with probability `P5_reject`
  when service completes (back to the queue, up to 3 retries, then cancel + notify).
- **Add a second study for the professor's real goal** (asyncio pros/cons): factor =
  dispatcher type (sequential / distributed / async), responses = wall-clock seconds and
  events/s, workload = λ and/or number of stations, 10 replications, same seeds. Because
  results are identical across dispatchers, this isolates the cost of the mechanism.
- Optional extras the professor mentioned: run the async dispatcher under free-threaded
  (no-GIL) Python if the team has it; note a single event loop stays on one thread, so
  expect little difference unless replications are run in threads/processes.
