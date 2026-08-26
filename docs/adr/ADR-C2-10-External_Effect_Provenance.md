# ADR-C2-10: External Effect Provenance

## Status
Accepted

## Context
KAIROS is an autonomous deterministic engine that executes real-world actions (e.g., creating documents, sending emails) based on analytical signals and business rules. Because KAIROS acts autonomously, we must be able to definitively trace any external effect back to its root cause to guarantee auditability and accountability. We need a strict provenance chain answering: *"Why does this document exist?"*

## Decision
We establish **External Effect Provenance** as a fundamental architectural invariant. Every external effect produced by KAIROS must be reconstructible backward through the deterministic chain of execution, decision, and evidence.

The provenance chain must satisfy the following invariant links:

1. **External Effect** MUST reference `ExecutionRecord`
2. **ExecutionRecord** MUST reference `ExecutionRequest`
3. **ExecutionRequest** MUST reference `ActionIntent`
4. **ActionIntent** MUST reference `DecisionResult`
5. **DecisionResult** MUST reference `DecisionContext`
6. **DecisionContext** MUST reference `Evidence` (Original Signal/Data)

### Forward and Backward Traceability

This invariant completes the architecture by allowing full bidirectional traceability:

**Forward Execution Flow:**
`EVIDENCE` -> `ANALYTICS` -> `DECISION` -> `INTENT` -> `AUTOMATION` -> `EXTERNAL EFFECT`

**Backward Audit Provenance:**
`EXTERNAL EFFECT` -> `EXECUTION` -> `ACTION` -> `DECISION` -> `RULE` -> `CONTEXT` -> `EVIDENCE`

## Consequences
- **Positive:** Maximum auditability. When auditing an action, an administrator can trace an exact document ID on Google Drive back to the `SLA_RISK` signal that triggered its creation.
- **Positive:** Troubleshooting is drastically simplified. Execution Replay capabilities can be built on top of this chain to reproduce and validate the exact state that caused a specific external effect.
- **Negative/Constraint:** Strict requirement on data structures. No action can be injected into the Automation Engine without a valid `source_decision_id` that points to a persisted `DecisionResult`, which in turn must map to a `DecisionContext`. Ad-hoc executions that bypass this chain are strictly forbidden.
