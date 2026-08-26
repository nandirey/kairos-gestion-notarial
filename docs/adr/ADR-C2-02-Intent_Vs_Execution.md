# ADR-C2-02: Intent ≠ Execution

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** System Behavior

## Contexto
Un motor de decisión evalúa condiciones y genera una salida: `DecisionResult(outcome="ESCALATE")`. Si atamos esa salida inmediatamente al controlador de red, perdemos control del ciclo de vida del mensaje.

## Decisión
**Un DecisionResult nunca constituye una ejecución.**
Debe transformarse explícitamente a un `ActionIntent` primero. La Decisión "ESCALAR" se desdobla en múltiples intenciones: `ActionIntent("CREATE_TASK")`, `ActionIntent("NOTIFY_MANAGER")`. Solo estas intenciones se someten al motor de ejecución.

## Consecuencias
- Una única decisión puede orquestar múltiples efectos paralelos controlados.
- Si falla la creación de la tarea, la notificación al manager puede seguir su propio ciclo de reintentos de forma independiente.
