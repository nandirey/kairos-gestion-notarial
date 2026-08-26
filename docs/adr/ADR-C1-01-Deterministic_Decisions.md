# ADR-C1-01: Deterministic Decisions

## Status: Accepted
**Component:** KAIROS Decision Engine (C1)
**Type:** Architectural / Fundamental
**Dependencies:** ADR-B5-01 (Trusted Intelligence Boundary)

## Contexto
En la fase B5 establecimos que los LLMs pueden extraer e interpretar conocimiento, pero carecen del rigor necesario para la toma de decisiones operativas. Si KAIROS usara modelos probabilísticos para aprobar tarifas, descartar riesgos o derivar expedientes, el sistema sería inauditable, impredecible y no pasaría controles de cumplimiento (compliance).

## Decisión
Se prohíbe formalmente que cualquier modelo de IA probabilístico (e.g., LLM) tome decisiones operativas. Toda decisión que emita KAIROS debe originarse exclusivamente en el **Decision Engine**, evaluando un conjunto explícito y determinístico de **Business Rules** contra un **DecisionContext** estricto.

## Consecuencias
- Cero "alucinaciones" en las decisiones operativas.
- Una misma entrada (Context) + las mismas reglas (Policy) producirán siempre exactamente el mismo resultado (Outcome).
- Auditabilidad del 100%: KAIROS siempre podrá explicar por qué se tomó una decisión citando la regla exacta que se cumplió.
