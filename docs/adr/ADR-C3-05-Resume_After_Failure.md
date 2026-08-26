# ADR C3-05: Resume After Failure

## Status
Accepted

## Context
If the server crashes precisely while evaluating a node or saving state, we need a reliable way to resume the workflow without leaving it in a zombie state or corrupting data.

## Decision
The `WorkflowEngine` will implement a crash-recovery mechanism capable of resuming a `WorkflowInstance` from its last consistent persisted state. 
This is achieved by replaying the event log (Event Sourcing pattern approach) and consulting the idempotency layers (C2) to determine if interrupted effectful nodes were completed physically before the crash.

## Consequences
- **Positive:** Guarantees business continuity despite infrastructure volatility.
- **Negative:** Complex implementation. Requires rigorous differentiation between Pure Nodes (which can be safely re-run) and Effectful Nodes (which must be verified before re-running).
