# ADR-C1-03: Versioned Policy Integrity

## Status: Accepted
**Component:** KAIROS Decision Engine (C1)
**Type:** Data / Compliance
**Dependencies:** ADR-C1-01

## Contexto
Las reglas de negocio mutan constantemente. Un SLA que hoy requiere escalar a las 48 horas, hace seis meses podía requerir 72 horas. Si el registro histórico solo guarda "Decision = ESCALATE", es imposible reconstruir la lógica bajo la cual operaba KAIROS en el pasado.

## Decisión
Toda decisión debe poder reconstruirse utilizando la versión exacta de la política y reglas vigentes en el momento de la decisión.
Para lograrlo:
1. `DecisionPolicy` y `BusinessRule` deben tener `version`, `effective_from`, y `effective_to`.
2. Las reglas no se modifican, se superponen (versioning apend only / soft invalidation).
3. Todo `DecisionResult` debe incluir el hash de la política evaluada (`policy_hash`) y el hash del contexto original (`context_hash`).

## Consecuencias
- Trazabilidad legal y operativa innegociable.
- KAIROS es capaz de realizar **Time-Travel Debugging**, respondiendo exactamente con base en qué política se tomó una decisión hace 1, 6 o 12 meses.
