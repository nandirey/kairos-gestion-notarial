# ADR C3-06: Node Execution Idempotency

## Status
Accepted

## Context
Due to network instability, server crashes, or duplicate event deliveries, a single transition event might be processed multiple times by the `WorkflowEngine`. We must ensure that processing the same event does not produce duplicate business logic effects (e.g., creating two Google Drive folders or sending two emails).

## Decision
All `WorkflowNode` executions must be idempotent. 
- **Pure Nodes** (VALIDATE, DECISION): Re-evaluating them yields the same result and is harmless.
- **Effectful Nodes** (ACTION): Must lean on the idempotency guarantees of the Automation Engine (C2.1), leveraging the cryptographically tied `kairos_idempotency_key` based on the `NodeExecutionHash`.

## Consequences
- **Positive:** Safely handles duplicate event deliveries and crash recovery.
- **Positive:** Prevents duplicate resource creation.
- **Negative:** Requires rigorous cryptographic hashing to reliably regenerate identical idempotency keys on re-tries.
