# ADR-C2-05: Observable Side Effects

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** Audit and Traceability

## Contexto
Si las ejecuciones ocurren sin registro detallado, la investigación de incidentes operativos es imposible ("¿Se envió este correo o falló SendGrid?"). Guardar solo un "estado actual" oculta la historia transaccional, perdiendo la trazabilidad de los reintentos.

## Decisión
Todo intento de ejecución de un efecto lateral (side-effect) externo debe dejar un registro auditable e inmutable mediante un `ExecutionAttempt`.
El sistema guarda de manera atómica:
- Cuántas veces intentó realizar la operación.
- El código de error exacto de cada intento.
- Las referencias directas proveídas por el external provider (e.g., `MessageID`, `FileID`).

## Consecuencias
- Se crea la fase final de la cadena Hash: `execution_hash` -> `result_hash`.
- Permite "Execution Replay" e inspección profunda del ciclo de vida de los mensajes.
