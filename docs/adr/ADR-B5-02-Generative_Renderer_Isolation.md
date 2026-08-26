# ADR-B5-02: Generative Renderer Isolation

## Status: Accepted
**Component:** KAIROS Intelligence Layer (B5.1)
**Type:** Architectural / Security / Isolation
**Dependencies:** ADR-B5-01 (Trusted Intelligence Boundary)

## Contexto
KAIROS procesa datos y emite aserciones estrictamente desde componentes determinísticos y auditables. En la iteración B5.1 se introduce el concepto de un "Generative Renderer" (ej. un LLM) para interpretar la evidencia generada por B5.0 y comunicarla en lenguaje humano. Dado el carácter estocástico de los LLMs, introducen riesgos de alucinación, modificación accidental de datos, pérdida de contexto e inyección de prompts.

## Decisión
Se establece arquitectónicamente que el **LLM es un componente no confiable (untrusted component)**. Su disponibilidad, comportamiento, interpretación y salida no forman parte de la fuente de verdad de KAIROS.

Para garantizar la integridad, se aplicarán las siguientes reglas de aislamiento:
1. **Entrada Única**: El LLM recibirá exclusivamente un `TrustedContext` validado y firmado.
2. **Cero Acceso a Datos**: El proceso del LLM no tiene capacidades físicas ni lógicas para acceder a bases de datos (PostgreSQL, Redis), ejecutar herramientas, ni instanciar consultas de dominio. (Data Exfiltration Boundary).
3. **Respuesta Estructurada**: El LLM no puede emitir texto crudo. Debe retornar un esquema estricto (`GeneratedResponse`) que separa un resumen, observaciones, y claims explícitamente enlazados a referencias de evidencia (`evidence_refs`).
4. **Validación Exhaustiva (ResponseGuard)**: 
   - Todo número mencionado debe poder canonicalizarse y rastrearse hasta el Trusted Context (`Numeric Integrity` & `Currency Integrity`).
   - Toda aserción (`Claim`) debe estar justificada explícitamente (`SUPPORTED` o `DERIVED`). Los claims sin soporte (`UNSUPPORTED`) resultan en un RECHAZO total de la respuesta (no se editan silenciosamente).
   - El hash del `TrustedContext` original debe permanecer inmutable.
5. **Aislamiento de Fallo**: Cualquier rechazo del ResponseGuard o caída del proveedor LLM desencadenará un `Deterministic Fallback`, protegiendo la disponibilidad de KAIROS. Un fallo generativo NO es un error de sistema.

## Consecuencias
- Al requerir que los LLMs entreguen referencias cruzadas (`evidence_refs`), se incrementa levemente la complejidad del prompt, pero se gana trazabilidad total.
- La barrera asegura que ninguna política de seguridad descanse en "system prompts", sino en validaciones estructurales duras en código backend (ResponseGuard).
- KAIROS mantiene su funcionalidad intacta si el LLM falla, ya que toda aserción de negocio proviene de la *Trusted Zone*.
