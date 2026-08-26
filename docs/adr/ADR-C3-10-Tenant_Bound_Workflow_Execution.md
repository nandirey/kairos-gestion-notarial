# ADR C3-10: Tenant-Bound Workflow Execution

## Status
Accepted

## Context
KAIROS is a multi-tenant platform. Tenant A's workflows, rules, and instances must never leak to, or be executable by, Tenant B.

## Decision
Strict Tenant Isolation must propagate through the entire Workflow stack.
`WorkflowDefinition`, `WorkflowVersion`, and `WorkflowInstance` are permanently bound to a `tenant_id`. 
The engine must NEVER resolve a workflow solely by `workflow_id`. Resolution must always be composite: `tenant_id + workflow_id + version`. 
Cross-tenant execution is fundamentally blocked at the structural level.

## Consequences
- **Positive:** Maximum data and execution security for B2B multi-tenancy.
- **Positive:** Aligns with the Tenant Identity Isolation established in C2 (ADR-C2-11).
- **Negative:** Requires passing `tenant_id` context securely through all layers and API boundaries.
