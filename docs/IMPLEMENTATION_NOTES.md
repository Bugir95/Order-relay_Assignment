<!--
FILE OWNER: ALL CODERS (Coder 2 owns queue semantics; Coder 3 owns metrics/system assumptions)
PURPOSE: Implementation decisions and unresolved interpretation questions.
IMPLEMENTATION CHECKLIST:
- Keep each assumption explicit and distinguish assignment requirements from design assumptions.
- Record any conflict found between the design document and asyncio/DES requirements.
- Do not silently change model semantics; document the decision and its reason.
-->

# Implementation notes

## Queue-model semantics

- M/M/c: c exponential servers, unbounded FIFO waiting room.
- M/M/∞: every arrival begins service immediately; no queue.
- M/M/1: one exponential server, unbounded FIFO waiting room.
- M/M/n/n: n exponential servers, no waiting room; blocked arrivals are rejected.
- M/M/c/K: c servers, total system capacity K; blocked arrivals are rejected.
- M/M/1/K: one server, total system capacity K; blocked arrivals are rejected.

## DES event semantics

An arrival at virtual time `t` with sampled service duration `s` schedules a completion at `t+s`. The dispatcher processes the globally earliest event. It does not sleep for `s` seconds.

## Asyncio

The project specification asks for asynchronous coordination. Keep the event scheduler authoritative over virtual time. `asyncio` can coordinate independent LP work or external/reporting tasks, but any parallel/distributed execution must preserve causality and deterministic event ordering. First get the sequential DES correct; then add asynchronous/distributed execution behind a compatible interface.

## Metric definitions to finalize

- Utilization for a station with c servers: total server-busy time / (c × observation window). For M/M/∞, report aggregate utilization carefully or use mean number busy; do not divide by an undefined fixed server count.
- Drop rate: specify whether denominator is all orders entering the system or all attempts entering a station. Report station-level and end-to-end rates separately if needed.
- Mean response time: specify whether it means total time from S1 arrival to S6 completion, or per-station waiting + service time. These are different metrics.
- Warm-up: exclude observations before the selected warm-up cutoff consistently from both numerators and denominators.
