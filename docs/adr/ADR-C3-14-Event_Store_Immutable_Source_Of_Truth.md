# ADR C3-14: Event Store as Immutable Source of Truth

## Status
Accepted

## Context
Traditional CRUD systems correct errors by running `UPDATE` or `DELETE` statements on the database. In an Event Sourced workflow engine, this approach breaks the cryptographic chain of custody and destroys forensic auditability.

## Decision
The PostgreSQL Event Store is an append-only, immutable ledger.
We strictly forbid the use of `UPDATE` or `DELETE` on the `workflow_events` table. 
If a business correction is needed, it must be modeled as a new compensating event appended to the stream.
"The history is not corrected; it is continued."

## Consequences
- **Positive:** Ultimate data integrity and trust for legal processes.
- **Positive:** The system's past is mathematically proven and immutable.
- **Negative:** Data storage grows monotonically. Mistakes cannot be "erased", only compensated.
