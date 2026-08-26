# ADR C3-01: Workflow as Data

## Status
Accepted

## Context
KAIROS requires a mechanism to orchestrate complex business processes (like "Certificación de Documento"). If these processes are hardcoded in Python, adding a new process requires a software engineer to write, test, and deploy new code. This violates the platform goal of allowing domain experts (Protocol Studio) to configure workflows independently.

## Decision
Workflows in KAIROS will be defined strictly as declarative data (JSON/DSL), not as executable code. The `WorkflowEngine` acts as an interpreter of this data structure. 
We explicitly forbid the use of dynamic execution (`eval()`, `exec()`, dynamic imports, or python callbacks) within the workflow definitions.

## Consequences
- **Positive:** Workflows are portable, auditable, and easily generated via UI builders.
- **Positive:** Eliminates arbitrary code execution vulnerabilities.
- **Negative:** Expressiveness is limited to the defined DSL constructs (Nodes: VALIDATE, DECISION, ACTION, WAIT). Complex arbitrary loops or ad-hoc logic must be modeled within the Decision Engine (C1) rather than the orchestrator.
