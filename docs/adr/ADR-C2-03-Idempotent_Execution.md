# ADR-C2-03: Idempotent Execution

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** Distributed Systems Guarantees

## Contexto
En un entorno distribuido, los mensajes pueden procesarse varias veces debido a reintentos, caídas de red o fallas en confirmación (ACK) de colas. Si enviar un mensaje dos veces resulta en crear dos carpetas en Google Drive, el sistema se vuelve inconsistente.

## Decisión
**Una misma ExecutionRequest con el mismo `idempotency_key` puede ser procesada múltiples veces, pero debe producir como máximo un efecto externo exitoso.**
- Cada intención derivada de una decisión debe tener un `idempotency_key` determinístico.
- El Automation Engine usará esta clave para prevenir re-ejecuciones de intenciones que ya han resultado exitosas en un intento previo.

## Consecuencias
- Podemos reintentar operaciones de red seguras en el conocimiento de que la operación de negocio es idempotente y no mutará múltiples veces.
