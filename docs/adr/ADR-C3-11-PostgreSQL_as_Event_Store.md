# ADR C3-11: PostgreSQL as Event Store

## Status
Accepted

## Context
As KAIROS moves towards distributed and robust execution, the workflow engine needs a persistent source of truth. A traditional approach uses mutable state tables (`UPDATE workflow_instance SET status = 'COMPLETED'`). However, this destroys the historical context needed for auditing and accurate replay, which we certified in C3 Foundation.

## Decision
We will use Event Sourcing over PostgreSQL. The sole source of truth for a WorkflowInstance is its immutable stream of events. To reconstruct the state of an instance, the engine will read its event stream from PostgreSQL and replay it through the deterministic state machine.

## Consequences
- **Positive:** Perfect auditability. We know exactly what happened, when, and why.
- **Positive:** Enables robust, replay-based crash recovery.
- **Negative:** Reconstructing state requires reading and applying N events instead of 1 row, requiring potential snapshotting (projections) in the future for performance.
