# ADR-C2-08: Capability Registry

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** Dependency Inversion / Routing

## Contexto
Si el motor de reglas emite un ActionIntent del tipo `CREATE_GOOGLE_DOC`, las decisiones de negocio quedan permanentemente ligadas a la marca de un proveedor de software. Esto destruye la portabilidad de las políticas (si la notaría migra a Microsoft 365, hay que reescribir todas las reglas).

## Decisión
Se introducen dos capas de registro para el enrutamiento de intenciones:
1. **Capability Registry**: Mapea un `ActionIntent` de negocio (e.g. `CREATE_DOCUMENT`) hacia una Capability genérica del sistema (e.g. `document.create`).
2. **Provider Registry**: Mapea la Capability (`document.create`) al adaptador de infraestructura concreto habilitado en la configuración actual del tenant (e.g. `GoogleDocsProvider`).

## Consecuencias
- Las políticas de decisión (C1) son completamente independientes de la tecnología.
- Facilitación extrema para incorporar plugins (WhatsApp, Twilio, SendGrid) sin alterar ni una sola línea de código en el núcleo del motor.
