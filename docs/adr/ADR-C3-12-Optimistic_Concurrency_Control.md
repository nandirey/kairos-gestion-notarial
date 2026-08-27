# ADR C3-12: Optimistic Concurrency Control (OCC)

## Status
Accepted

## Context
With multiple KAIROS workers processing external events simultaneously (e.g., two webhooks arriving at the exact same millisecond for the same workflow), we face race conditions. If two workers process an event and attempt to append their results simultaneously, the workflow state will diverge or corrupt.

## Decision
We will use strict Optimistic Concurrency Control (OCC) in the Event Store.
Any append operation requires an `expected_version` (the sequence number the worker read). 
The database transaction must explicitly:
1. `BEGIN`
2. Read `current_version`.
3. If `current_version != expected_version`, `ROLLBACK` and raise `ConcurrencyException`.
4. Append new event with `sequence = expected_version + 1`.
5. `COMMIT`.

A secondary defense of `UNIQUE(instance_id, sequence)` is also applied in the schema.

## Consequences
- **Positive:** Completely prevents race conditions and corrupt event branches.
- **Positive:** Explicit application-level errors (`ConcurrencyException`) instead of generic constraint violations, allowing workers to cleanly retry.
- **Negative:** Increased transaction overhead.
