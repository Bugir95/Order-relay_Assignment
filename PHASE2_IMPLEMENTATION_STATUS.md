# Phase 2 coding implementation status

## Included

- Retained the lecturer-provided `bkitevsim` package.
- Reused `Event`, `BkSysCoLogicalProcess`, `BkSysCoEventLoop`, `PriorityQueue`/`LadderQueue`, and `SequentialEventDispatcher`.
- Added six analytical queue model implementations.
- Added the 8-LP OrderRelay application (Source + S1-S6 + Sink).
- Added stochastic Poisson arrivals and exponential service times with independent deterministic random streams per LP.
- Added FIFO waiting, finite system capacity, S4 payment retries, S5 shipper rejection/reoffers, order cancellation, and S6 notification loss.
- Added an asyncio coroutine dispatcher path and a sequential reference path using the same LP logic.
- Preserved FIFO delivery of simultaneous events, propagated LP failures,
  and finalized station time integrals at the configured horizon on both paths.
- Added raw baseline, 16-case screening and 27-case fine-tuning designs with
  paired-seed replication execution. S5 waiting places are varied explicitly.
- Added JSON output for a single run and raw experiment records.
- Added a ten-seed summary CSV with sample SD, 95% Student-t CI and paired CI.
- Fixed a capacity accounting error when a queued job entered service and a
  timestamp-ordering error after the old LadderQueue bucket wrap point.
- Added executable checks for six isolated queues, capacity, event order,
  full-system order accounting and deterministic repeats.

## Explicitly left to the team

- Independent manual verification cases and validation of workload assumptions.
- Choosing and justifying warm-up removal / steady-state cut-off.
- Running the final experiment matrix and deciding the actual run lengths.
- Collecting, cleaning, statistically analyzing, and interpreting final measurements.
- Interpretation of intervals and paired-observation conclusions.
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

## Verification and exploratory data

`python -m unittest discover -s tests -v` covers simultaneous events,
cancellation of waiting LPs, LP errors, and parity of simulation metrics and
event counts at virtual horizons of 1 and 1100 seconds (seed 123,
`shipper_reject_probability=0.2`). The reference comparison excludes wall time.
See [the experimental records](results/README.md) for the data, run commands
and limits of interpretation.
