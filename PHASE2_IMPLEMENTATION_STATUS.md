# Phase 2 coding implementation status

## Included

- Retained the lecturer-provided `bkitevsim` package.
- Reused `Event`, `BkSysCoLogicalProcess`, `BkSysCoEventLoop`, `PriorityQueue`/`LadderQueue`, and `SequentialEventDispatcher`.
- Added six analytical queue model implementations.
- Added the 8-LP OrderRelay application (Source + S1-S6 + Sink).
- Added stochastic Poisson arrivals and exponential service times with independent deterministic random streams per LP.
- Added FIFO waiting, finite system capacity, S4 payment retries, S5 shipper rejection/reoffers, order cancellation, and S6 notification loss.
- Added an asyncio coroutine dispatcher path and a sequential reference path using the same LP logic.
- Added raw experiment scenario definitions and paired-seed replication execution.
- Added JSON output for a single run and raw experiment records.

## Explicitly left to the team

- Verification and validation against analytical results and independent checks.
- Choosing and justifying warm-up removal / steady-state cut-off.
- Running the final experiment matrix and deciding the actual run lengths.
- Collecting, cleaning, statistically analyzing, and interpreting final measurements.
- Confidence intervals and paired-observation conclusions.
- Charts, visualizations, report text, and conclusions about asyncio.

## Assumptions requiring confirmation

- K is total system capacity (in-service + waiting).
- S1 and S3 have unbounded waiting queues, following the baseline table; one prose note conflicts for S1.
- The S4 payment loss retry policy is 3 retries after the initial attempt.
- S5 shipper rejection happens after an offer/service attempt and re-enters S5 after backoff.
- S5 capacity-full arrivals are cancelled without shipper reoffers; reoffers apply to explicit shipper rejection.
- S6 K includes the message currently being sent.
- S3 completion is the HTTP ACK / response-time endpoint.
- `shipper_reject_probability` defaults to 0.0 because the design gives no numeric value.

## Smoke checks performed during implementation

Python compilation, short single-run execution through both dispatchers, one small raw-scenario-runner execution, and basic API calls for all six analytical models were exercised. These are implementation smoke checks only; they are not the team's verification/validation evidence, performance measurements, or reported experimental findings.
