# Open Design Questions — Resolve Before Final Results

Note: none of these block coding any more. The engine, queue models and `QueueLP` are generic;
business answers (retries, rejections, message flow) go into Routers written by Coder 3, so
an answer changes one router, not the shared interfaces. Still resolve them before final results.

These are deliberately surfaced instead of silently inventing behavior.

1. **Complete message table:** The newly supplied notes have only the first sender/receiver row completed.
   Confirm every message, sender, receiver, message name, wait location, failure result and response.
2. **S1 waiting:** S1 is described as M/M/c and the baseline table says infinite waiters, while an older
   section says the gateway has no queue. Confirm which statement is current.
3. **S3 waiting:** M/M/1 normally implies an unbounded waiting line; confirm whether Order Writer queues.
4. **S4 retry:** When all payment connections are busy, confirm backoff distribution, retry timing,
   and whether retries re-enter S4 as fresh arrivals. Maximum is stated as 3 retries / 4 total tries.
5. **S5 reject:** Clarify whether a shipper rejection returns the same order to the waiting queue,
   consumes one of the four offers, and whether the order holds a server while waiting for a response.
6. **K convention:** Confirm whether K is total system capacity or waiting-buffer capacity. The current
   code contract assumes total capacity (implemented in `QueueModel.admit`; one place to change).
7. **S6 semantics:** Confirm whether the K messages include the message currently being sent.
   Count notification drops separately from order drops.
8. **HTTP ACK timing:** The notes say S3 acceptance returns ACK, while other messages continue through
   payment/shipper/notifier. Define end-to-end response time's start and end point.
9. **Utilization:** Define per-server versus pool utilization and how to report M/M/∞.
10. **Metrics scope:** Report per-station and system-level values; define drop-rate denominators.
11. **Workload:** Confirm whether λ=3 requests/s is the baseline for all runs and how lunch-rush workloads
    are represented. Distinguish orders/s from messages/s.
12. **Study factors:** Confirm the selected factors/levels. The notes list n4, c5/K5, w5/K5 and K6,
    but the experiment section also contains inconsistent references (e.g. c6).
13. **Simulation horizon:** Confirm run length and whether 100 s warm-up or Welch's method is used.
14. **Async architecture:** Confirm the required distributed dispatcher behavior and synchronization
    approach. A sequential DES should be verified before adding parallel execution.
