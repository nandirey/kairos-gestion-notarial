# ADR C3-07: Engine Separation

## Status
Accepted

## Context
A workflow requires business rules to decide paths, and integration code to execute actions. If the workflow engine absorbs these responsibilities, it becomes an unmaintainable monolith.

## Decision
Strict separation of concerns must be enforced:
- **Workflow Engine (C3)**: ONLY orchestrates the sequence (which node is next).
- **Decision Engine (C1)**: ONLY evaluates business rules to compute outcomes.
- **Automation Engine (C2)**: ONLY executes side effects based on definitive intents.

The Workflow JSON explicitly delegates tasks: a node of type `DECISION` passes its payload to C1; a node of type `ACTION` passes its payload to C2.

## Consequences
- **Positive:** Highly modular architecture. Each engine scales and can be tested independently.
- **Positive:** Reusability (a decision rule can be used by multiple workflows).
- **Negative:** Increased message-passing complexity between internal components.
