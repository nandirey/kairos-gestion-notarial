# ADR-C2-09: Resource Binding

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** Resource Resolution

## Contexto
Al crear un documento, no basta con definir la intención (`CREATE_DOCUMENT`). Es necesario especificar dónde se creará. Hardcodear un `folder_id` en una regla de negocio rompería la portabilidad (los IDs cambian por entorno o cliente).

## Decisión
Las intenciones utilizarán un concepto de **Resource Binding**. La regla especificará una abstracción relacional:
```json
{
  "resource": {
    "type": "google_drive_folder",
    "binding": "EXPEDIENTE_DOCUMENTS"
  }
}
```
El Engine resolverá dinámicamente este binding contra la base de datos de expedientes en tiempo de ejecución para inyectar el ID real al proveedor final.

## Consecuencias
- La regla de negocio es portable entre entornos (Staging / Prod).
- El sistema es multi-tenant por defecto, ya que cada tenant resolverá su binding hacia su propio árbol de carpetas corporativo.
