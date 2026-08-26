# ADR C3-02: Deterministic Workflow Execution

## Status
Accepted

## Context
For legal and auditing purposes, the execution of a business process must be reproducible and transparent. We must be able to prove why a workflow took a specific path.

## Decision
The workflow execution must be entirely deterministic. Given the same `WorkflowVersion` definition, the same initial state, and the same sequence of external events, the `WorkflowEngine` must produce the exact same transition graph and final state.

## Consequences
- **Positive:** Guarantees auditability and reproducibility.
- **Positive:** Enables deterministic Replay functionality.
- **Negative:** Requires strict side-effect isolation. All side-effects must be pushed down to the Automation Engine (C2) and all rule evaluations to the Decision Engine (C1). The Workflow Engine itself must remain pure regarding state transitions.
