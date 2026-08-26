# ADR-C2-07: Provider Contract Hardening

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** Integration Boundary / Error Translation

## Contexto
Los proveedores de APIs externas lanzan miles de tipos de errores diferentes (HTTP 401, 403, 429, 500, timeouts TCP, JSON parse errors). Si el `ExecutionEngine` intenta lidiar con cada una de esas excepciones nativamente, se acoplará irreversiblemente a las librerías de terceros (e.g. `google.api_core.exceptions`).

## Decisión
Los adaptadores (Providers) están obligados a atrapar cualquier error nativo y traducirlo obligatoriamente a una de estas 5 categorías inquebrantables antes de retornarlo al `ExecutionEngine`:

1. `SUCCESS`: La operación se completó y se obtuvo un `provider_operation_id`.
2. `DUPLICATE`: La idempotencia (nativa o emulada) interceptó la solicitud. A efectos de KAIROS, esto se procesa como un éxito recuperado.
3. `RETRYABLE_FAILURE`: Errores transitorios (Rate limits, bloqueos temporales, timeouts de red puros).
4. `TERMINAL_FAILURE`: Errores semánticos o de permisos (Credenciales inválidas, payload malformado, documento inexistente). Nunca se reintenta.
5. `AMBIGUOUS_OUTCOME`: Se detectó un timeout de red *después* de que la petición mutacional fuera enviada, indicando que el efecto externo podría o no existir.

## Consecuencias
- El Engine central de KAIROS permanece inmaculado de dependencias externas. Solo implementa su máquina de estados frente a estos 5 resultados.
