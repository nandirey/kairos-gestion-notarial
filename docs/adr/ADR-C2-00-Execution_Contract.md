# ADR-C2-00: Execution Contract

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** Architectural Flow
**Dependencies:** ADR-C1-01, ADR-C1-02

## Contexto
En sistemas distribuidos, pasar de una decisión de negocio ("Autorizar préstamo") a su ejecución física ("Transferir fondos por API") es propenso a errores transaccionales, fallos de red y efectos duplicados.

## Decisión
Se establece un contrato de ejecución de cinco fases inquebrantables. Ninguna ejecución puede saltarse un paso:

1. **`DecisionResult`**: El dictamen inmutable del motor de reglas.
2. **`ActionIntent`**: La extracción y traducción genérica de lo que la decisión quiere lograr (e.g. `CREATE_DOCUMENT`). Genera su propio `idempotency_key` de forma determinística basándose en la Decisión + Acción.
3. **`ExecutionRequest`**: La envoltura que el Automation Engine recibe para validar esquemas y enrutamiento antes de proceder.
4. **`ExecutionRecord` (y `ExecutionAttempt`)**: El historial físico de los intentos de red hacia el proveedor y los cambios en la Máquina de Estados.
5. **External Effect**: La mutación real en el proveedor de terceros.

## Consecuencias
- Desacoplamiento total entre lógica de negocio y detalles de implementación de proveedores externos.
- Creación de una cadena de hashes completa (Decision -> Intent -> Request -> Execution -> Effect), vital para resolver disputas de auditoría ("¿Por qué este correo se envió dos veces?").
