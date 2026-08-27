# ADR C3-13: Dual-Dimensional Forensic Integrity

## Status
Accepted

## Context
In legal/notarial contexts, KAIROS must prove that neither the business logic (workflow definition) nor the execution history (events) were tampered with after the fact. 

## Decision
We enforce a dual-dimensional cryptographic hash chain:
1. **Domain Dimension:** `definition_hash` is permanently bound to the `WorkflowInstance`, and `NodeExecutionHash` encompasses the inputs and previous node.
2. **Event Dimension (Time):** Every event generates an `event_hash` wrapping a deterministic `payload_hash` AND the `previous_event_hash`. 
Operational metadata (`created_at`, `worker_id`) are kept strictly OUTSIDE the hashes to ensure pure determinism.

## Consequences
- **Positive:** Unbreakable forensic chain. Deleting, modifying, or reordering an event in the database instantly invalidates the stream.
- **Negative:** Reconstructing a stream requires continuous cryptographic validation.
