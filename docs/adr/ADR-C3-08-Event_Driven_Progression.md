# ADR C3-08: Event Driven Progression

## Status
Accepted

## Context
Some workflow steps involve waiting for external entities (e.g., waiting for a client to upload a document, or an authority to approve a certificate). Blocking a thread with `time.sleep()` or busy-waiting is resource-intensive and fragile.

## Decision
Progression between workflow steps is purely Event-Driven. 
When a node completes, an internal event triggers the next node. 
When a node requires external input (type `WAIT`), the engine persists the state as `WAITING` and suspends the execution thread entirely. An external Event Bus will subsequently wake up (resume) the instance when the expected event arrives.

## Consequences
- **Positive:** Maximizes resource efficiency (0 active threads for waiting workflows).
- **Positive:** Naturally handles workflows that span weeks or months.
- **Negative:** Requires building a robust Event Bus and routing mechanism to map external events to specific `WorkflowInstance` IDs.
