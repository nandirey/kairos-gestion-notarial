# ADR-B5-03: External AI Data Boundary

## Status: Accepted
**Component:** KAIROS Intelligence Layer (B5.2)
**Type:** Architectural / Security / Privacy
**Dependencies:** ADR-B5-01, ADR-B5-02

## Contexto
KAIROS maneja datos sensibles (información notarial, financiera, operativa). Al integrar un LLM externo (como OpenAI, Anthropic o Azure), la plataforma envía información fuera de su perímetro de red directo. Confiar exclusivamente en las políticas de retención del proveedor de turno (e.g. "Zero Data Retention") es insuficiente para los estándares arquitectónicos de KAIROS.

## Decisión
Se implementa una barrera estricta de minimización de datos (**External AI Data Boundary**):

1. **El `TrustedContext` nunca abandona el servidor de KAIROS.**
   - Este objeto contiene la fuente de verdad total, incluyendo metadatos internos, rastreo de identidades y datos potencialmente sensibles necesarios para auditoría y ejecución interna.

2. **Proyección a `GenerativeContext`**:
   - Antes de enviar datos al LLM, el `TrustedContext` debe ser filtrado obligatoriamente por un componente dedicado (`GenerativeContextProjector`).
   - El resultado es un `GenerativeContext` que incluye **solo** la información agregada y anonimizada necesaria para que el LLM redacte la respuesta (e.g., métricas, intent, período).
   - Se excluyen por diseño: nombres de clientes, PII (Personally Identifiable Information), IDs de base de datos internos (UUIDs de expedientes, etc.).

3. **Auditoría de Hashes (Triple Hash Assurance)**:
   - Toda respuesta generativa auditará el hash del `QueryPlan`, el hash del `TrustedContext` completo, y el hash del `GenerativeContext` efectivamente enviado al LLM. 
   - Esto permite demostrar matemáticamente qué porción de la información fue expuesta al proveedor externo.

## Consecuencias
- Al garantizar que la IA opere solo con agregaciones (e.g., `profit_margin = 66.5%`) y no con datos atómicos de PII, se elimina de raíz una enorme superficie de riesgo regulatorio.
- El LLM pierde capacidad de responder preguntas sobre clientes específicos (e.g., "¿Cuánto debe Juan Pérez?"), lo cual está alineado con la filosofía de KAIROS Analytics (análisis de portafolio y eficiencia), dejando la exploración de expedientes individuales a herramientas determinísticas dedicadas de la plataforma.
