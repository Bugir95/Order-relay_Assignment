# Implementation Order

## Milestone 1 — Agree interfaces (DONE: see INTERFACE_CONTRACT.md)
- Coder 1 implements Event, EventQueue and LogicalProcess.
- Publish interface contract and a tiny Source -> Sink demonstration.
- Other coders do not create competing event abstractions.

## Milestone 2 — Verify queue models (models implemented; formulas and per-model tests remain)
- Coder 2 implements the six standalone models.
- Use deterministic tests for boundaries and transitions.
- Compare long-run results with analytical formulas.

## Milestone 3 — Build generic DES stations (QueueLP implemented; two-queue network test remains)
- Integrate QueueLP with dispatcher.
- Demonstrate a network of two generic queues without OrderRelay rules.
- Confirm event ordering and virtual-time invariants.

## Milestone 4 — Implement OrderRelay message flow
- Coder 3 confirms the message table.
- Connect S1 through S6, external apps, ACKs, retries and terminal outcomes.
- Add tests for payment refusal, shipper rejection and notifier overflow.

## Milestone 5 — Metrics and experiments
- Freeze metric definitions and study factors.
- Add warm-up, independent replications, paired seeds and 95% confidence intervals.
- Save raw data and configuration for reproducibility.

## Milestone 6 — Validation and final package
- Run component verification, integration tests and accounting invariants.
- Compare queue models against theory.
- Produce plots, findings, architecture/class diagrams and user manual.
