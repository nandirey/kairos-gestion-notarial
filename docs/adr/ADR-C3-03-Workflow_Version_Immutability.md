# ADR C3-03: Workflow Version Immutability

## Status
Accepted

## Context
When a business process evolves (e.g., a new legal requirement alters the "Certificación" process), ongoing expedientes might be halfway through the old process. If we modify the workflow definition in-place, ongoing instances will crash or behave inconsistently.

## Decision
A `WorkflowVersion`, once marked as `PUBLISHED`, is permanently immutable. Any structural change requires the creation of a new version (e.g., v1.1 or v2.0).
A `WorkflowInstance` is permanently bound to the `WorkflowVersion` it was initiated with. It will never be automatically migrated to a newer version mid-flight.

## Consequences
- **Positive:** Ongoing processes remain safe and legally consistent with the rules at the time they were started.
- **Positive:** Simplifies the state machine design (no complex migration logic required during runtime).
- **Negative:** In long-running processes, older versions of a workflow might need to be supported for months or years until all active instances conclude.
