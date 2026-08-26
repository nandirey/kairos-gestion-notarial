# ADR-C1-02: Decision/Execution Separation

## Status: Accepted
**Component:** KAIROS Decision Engine (C1)
**Type:** Architectural Pattern
**Dependencies:** ADR-C1-01

## Contexto
Es un anti-patrón común que los motores de reglas ejecuten efectos secundarios directamente (e.g., enviar un correo electrónico o actualizar una base de datos cuando una regla se cumple). Esto acopla la lógica de decisión con la infraestructura de ejecución, haciendo que el motor sea difícil de probar sin mocking complejo, y dificultando los simulacros ("What-If").

## Decisión
El **Decision Engine determina qué debe ocurrir, pero nunca ejecuta acciones operativas.**
Su única responsabilidad es producir un `DecisionResult` inmutable que contiene:
- El `Outcome` (e.g., ESCALATED).
- Las `Actions` (Intenciones operativas).
- La justificación (`RuleEvaluations`).

El objeto resultante es emitido hacia el **Automation Engine**, el cual es el único componente autorizado para realizar I/O, llamadas a APIs externas o manipulaciones de estado en KAIROS.

## Consecuencias
- El motor de decisiones es "puro" funcionalmente. Podemos simular millones de decisiones (Replay/Backtesting) sin enviar un solo correo accidentalmente.
- Alta cohesión y bajo acoplamiento: Analytics describe el estado, Decision dicta la intención, Automation ejecuta la acción.
