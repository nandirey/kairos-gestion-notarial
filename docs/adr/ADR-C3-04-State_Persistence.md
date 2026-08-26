# ADR C3-04: State Persistence

## Status
Accepted

## Context
Workflows in the notarial domain can be long-running (spanning days or weeks, waiting for external signatures or validations). Keeping the entire workflow state in memory is fragile and unscalable.

## Decision
The `WorkflowEngine` must persist the full state of the `WorkflowInstance`, including every `NodeExecution` and transition event, to a durable database (PostgreSQL).
The engine does not hold long-running threads in memory. It hydrates the state from the database upon receiving an event, computes the next transition, persists the new state, and unloads.

## Consequences
- **Positive:** Extreme resilience to server crashes and restarts.
- **Positive:** Highly scalable (stateless workers).
- **Negative:** Increased database I/O latency for every node transition.
