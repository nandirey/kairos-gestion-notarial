# ADR-C2-06: Provider Idempotency Contract

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** Infrastructure / External APIs
**Dependencies:** ADR-C2-03

## Contexto
La idempotencia interna (Asegurarse de no procesar el mensaje dos veces en nuestra base de datos si ya está marcado como exitoso) es inútil frente al escenario de ambigüedad transaccional:
KAIROS envía "Crear Carpeta" a Google Drive -> Drive crea la carpeta y envía respuesta -> Falla la red, KAIROS nunca recibe el "OK".
Al carecer del OK, KAIROS reintenta, y Drive crea una SEGUNDA carpeta con el mismo nombre.

## Decisión
**Siempre que el proveedor lo permita, la Idempotency Key de KAIROS debe fluir hasta el mecanismo nativo de idempotencia del proveedor.**
- Para proveedores modernos (ej. Stripe, APIs REST con `Idempotency-Key` Header), enviamos el hash `action_hash`.
- Para proveedores sin soporte nativo de idempotencia (e.g. SMTP/IMAP clásicos), la capa de infraestructura (*Adapter*) está obligada a implementar rutinas de read-before-write (ej. "Buscar si ya existe un documento con este metadata_hash antes de crearlo") o asumir la duplicación controlada del efecto.

## Consecuencias
- Se mitiga masivamente la fuga de efectos externos en escenarios de timeout y desconexiones de red durante la ventana de respuesta.
