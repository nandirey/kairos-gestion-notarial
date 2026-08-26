# ADR C3-09: Workflow Definition Integrity

## Status
Accepted

## Context
If a malicious actor or a database error alters the JSON structure of a `WorkflowVersion` after it has been published and executed, ongoing and past instances will point to a corrupted or falsified process definition. This destroys legal and forensic auditability.

## Decision
The integrity of the `WorkflowDefinition` must be guaranteed cryptographically. 
A `definition_hash` is computed upon publishing the version. Every `WorkflowInstance` permanently records this hash. Before executing any node, the engine verifies that the current hash of the JSON definition matches the hash recorded in the instance.
If a mismatch is detected, the engine must abort execution immediately.

## Consequences
- **Positive:** Absolute guarantee against tampering of process definitions (Forensic integrity).
- **Positive:** Prevents "The instance says it executed v1.2, but v1.2 JSON was silently modified" scenarios.
- **Negative:** Slight performance overhead computing the JSON hash on load, mitigated by caching.
