<!--
FILE OWNER: ALL CODERS (maintained by Coder 3)
PURPOSE: Project entry point and shared setup guide.
IMPLEMENTATION CHECKLIST:
- Keep the project description and six-station baseline consistent with the approved assignment/design.
- Update setup/run commands when dependencies or CLI behavior change.
- Add a short status section identifying implemented features, known TODOs, and tests actually run.
- Do not describe the skeleton as a completed simulator until end-to-end runs and validation pass.
-->

# OrderRelay — System Performance Evaluation

Python implementation skeleton for the CO3009 System Performance Evaluation project.

OrderRelay models message flow through six stations in a food-ordering system. The simulation uses **discrete-event simulation (DES)**: virtual time advances by processing the next event, not by sleeping in real time.

## Queueing stations

| Station | Component | Model | Baseline |
|---|---|---|---|
| S1 | API Gateway | M/M/c | c=4, μ=2/s |
| S2 | Menu Cache | M/M/∞ | μ=3/s |
| S3 | Order Writer | M/M/1 | c=1, μ=5/s |
| S4 | Payment Authorization | M/M/n/n | n=3, μ=1/s |
| S5 | Shipper Assignment | M/M/c/K | c=5, K=8, μ=0.5/s |
| S6 | Notifier | M/M/1/K | c=1, K=3, μ=2.8/s |

Initial workload baseline: λ=3 requests/second.

**Capacity convention:** for S5 and S6, K is the total number of jobs in the station (in service + waiting). Thus S5 has 5 service slots + 3 waiting places, and S6 has 1 service slot + 2 waiting places.

## Quick start

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -e ".[dev]"
pytest
python -m orderrelay
```

The initial skeleton contains interfaces and TODOs. It is not yet a completed simulator.

## Project rules

- Simulation time is virtual time in seconds.
- Do **not** use `asyncio.sleep()` to represent service time.
- Service completion is represented by a future event at `current_time + sampled_service_time`.
- Random generators must be seeded and passed/configured explicitly for reproducible runs.
- Queue discipline is FIFO unless a station-specific rule says otherwise.
- Keep station-specific business rules out of the generic DES engine.
- Keep metric calculation separate from event handling where practical.

## Main package layout

- `simulation/`: events, event queue, dispatcher, logical-process base classes, simulation runner.
- `models/`: reusable queueing-model admission and service behavior.
- `system/`: OrderRelay topology and station-specific behavior.
- `metrics/`: utilization, drop rate, response time, and accounting checks.
- `experiments/`: baseline, study-factor sweeps, replications, and confidence intervals.
- `tests/`: unit, integration, analytical comparison, and accounting tests.

## Design questions to confirm during implementation

1. S1 and S3 are described as having infinite waiting capacity in the baseline table, although another design passage is inconsistent about whether S1 has a waiting queue.
2. S4 payment retries/backoff and S5 shipper rejections must be modeled as distinct business events, not confused with ordinary queue admission.
3. The design's "8 LPs" corresponds naturally to SourceLP + six station LPs + SinkLP.
4. Decide and document whether a rejected payment attempt counts as a dropped order immediately or only after all four attempts fail.
5. Define the response-time start/end points precisely. The proposed system scope focuses on message processing, not cooking/delivery.
6. Clarify whether a notification drop is counted as a dropped **message** or a dropped **order**. Do not mix the two denominators.

These are implementation clarification points, not a request to redesign the project.
