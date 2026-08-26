# ADR-B5-01 — Trusted Intelligence Boundary (TIB)

**Status:** Aceptado
**Componente:** KAIROS Intelligence Copilot (B5)
**Tipo:** Architectural / Security / Data Integrity
**Prioridad:** Fundamental
**Dependencias:** Domain Core, Analytics Engine, Metric Engine, Forecast Engine, Decision Engine, Automation Engine

## 1. Contexto y Principio

Con la introducción de capacidades generativas en el módulo Copilot (B5), surge el riesgo arquitectónico y operativo de que el modelo de lenguaje (LLM) invente información, modifique resultados numéricos, o tome decisiones de negocio no autorizadas. En un entorno notarial y de gestión operativa, la exactitud, la inmutabilidad y la auditabilidad son críticas.

### Trusted Intelligence Principle
> "Los modelos generativos no son una fuente de verdad, autoridad ni decisión dentro de KAIROS. Solo pueden interpretar, resumir y explicar evidencia previamente calculada, validada y versionada por componentes determinísticos del sistema. Toda afirmación cuantitativa debe ser trazable a un `TrustedContext`. Ninguna salida generativa puede modificar datos, métricas, decisiones o ejecutar acciones de negocio por sí misma."

## 2. Trust Boundary Técnico

El **Trusted Intelligence Boundary (TIB)** es la frontera arquitectónica inquebrantable que separa la generación determinística de evidencia de la interpretación generativa.

```text
Antes del TIB
┌────────────────────────────────────────────┐
│           TRUSTED KAIROS CORE              │
│                                            │
│ Domain Core                                │
│ PostgreSQL                                 │
│ Event Store                                │
│ Analytics                                  │
│ Metric Engine                              │
│ Forecast Engine                            │
│ Alert Engine                               │
│ Decision Engine                            │
│ Automation Engine                          │
│                                            │
│ Deterministic / Auditable / Versioned      │
└─────────────────────┬──────────────────────┘
                      │
                TRUST BOUNDARY
                      │
┌─────────────────────▼──────────────────────┐
│              GENERATIVE LAYER              │
│                                            │
│ LLM                                        │
│                                            │
│ Non-authoritative                          │
│ Non-persistent                             │
│ Non-decision-making                        │
└────────────────────────────────────────────┘
```
El LLM debe considerarse un *untrusted computational component*. Arquitectónicamente no se le concede ninguna autoridad.

### Prohibiciones Absolutas del LLM

| Operación | LLM | KAIROS |
| :--- | :---: | :--- |
| Calcular métricas | ❌ | ✅ Metric Engine |
| Consultar BD | ❌ | ✅ Query/Metric Engine |
| Inventar datos | ❌ | ✅ Prohibido |
| Decidir acciones | ❌ | ✅ Decision Engine |
| Ejecutar acciones | ❌ | ✅ Automation Engine |
| Interpretar resultados | ✅ | — |
| Explicar tendencias | ✅ | — |
| Resumir evidencia | ✅ | — |
| Recomendación basada en evidencia | ✅* | Decision Engine* |

*\* Una recomendación generada por IA no debe convertirse automáticamente en una acción.*

## 3. Las 5 Reglas de la Cadena de Confianza

### Regla 1: Evidence Before Generation
Nunca se permitirá el flujo directo `User Question -> LLM -> Answer`. El flujo obligatorio es:
`Pregunta -> Question Parser -> Query Planner -> Metric Engine -> Evidence Engine -> Trusted Context -> LLM / Deterministic Renderer -> Copilot Response`

**Invariante:** Si no existe evidencia confiable, no existe contexto confiable; si no existe contexto confiable, no existe respuesta generativa.

### Regla 2: Numeric Authority
Los valores numéricos pertenecen exclusivamente al sistema determinístico. El LLM no puede recalcular métricas, redondear alterando el significado, inferir porcentajes o modificar fechas.
**Invariante:** Toda cifra presentada por Copilot debe ser trazable a un valor existente en `TrustedContext`. (Validado por QG-B26).

### Regla 3: No Evidence -> No Answer
La ausencia o insuficiencia de evidencia constituye un resultado válido del sistema.
Estados mínimos de evidencia: `HIGH`, `MEDIUM`, `LOW`, `INSUFFICIENT_DATA`, `INVALID`.
**Regla Estricta:** `INVALID -> NO RESPONSE`. No debe existir respuesta generativa basada en evidencia marcada como INVALID o INSUFFICIENT_DATA.

### Regla 4: Recommendation ≠ Decision
El Copilot puede explicar una situación y sugerir una alternativa, pero no tiene autoridad para ejecutar decisiones. Las decisiones operativas requieren pasar por el `Decision Engine` y el `Automation Engine`.

### Regla 5: Every Answer Must Be Reconstructable
Toda respuesta del Copilot deberá ser reconstruible. A partir de un `copilot_response_id`, se debe poder trazar incondicionalmente la cascada de resolución desde la pregunta original hasta el `trusted_context_hash` final.

## 4. TrustedContext como Objeto de Seguridad

El `TrustedContext` no es simplemente un DTO conveniente; es un **Security & Integrity Boundary Object**.
Una vez generado, este objeto es **inmutable**. El renderizador lo recibe, pero no puede modificarlo. Su hash criptográfico sirve como firma del contexto bajo el cual el LLM ha generado la respuesta.

## 5. Invariantes Arquitectónicos del TIB (TIB-INV)

- **TIB-INV-01:** LLM nunca accede directamente a datos de negocio.
- **TIB-INV-02:** Toda cifra de una respuesta debe existir en TrustedContext.
- **TIB-INV-03:** TrustedContext es inmutable después de su generación.
- **TIB-INV-04:** TrustedContext debe estar asociado a versiones concretas de las métricas.
- **TIB-INV-05:** Sin evidencia suficiente no existe respuesta factual.
- **TIB-INV-06:** El LLM no puede ejecutar herramientas de negocio.
- **TIB-INV-07:** El LLM no puede modificar Domain State.
- **TIB-INV-08:** Una recomendación generativa nunca constituye una decisión de negocio.
- **TIB-INV-09:** Toda respuesta debe ser auditable y reconstruible.
- **TIB-INV-10:** La eliminación o sustitución del LLM no puede afectar la integridad del Domain Core ni Analytics.

## 6. Failure Modes (Especificación Operacional)

| Fallo | Comportamiento |
| :--- | :--- |
| Metric Engine falla | No generar respuesta factual |
| Sin datos | INSUFFICIENT_DATA |
| Evidence inválida | No responder |
| TrustedContext hash inválido | Rechazar contexto |
| Métrica sin versión | Rechazar contexto |
| LLM caído | Fallback determinístico |
| LLM modifica números | Rechazar respuesta |
| Prompt injection | Ignorar instrucciones externas |
| Intent desconocido | Solicitar reformulación |
| Forecast no disponible | No inventar forecast |
| Decisión solicitada | Derivar a Decision Engine |

## 7. Quality Gates Derivados

| Gate | Garantía |
| :--- | :--- |
| **QG-B25** | Trusted Context determinístico |
| **QG-B26** | Numeric Integrity |
| **QG-B27** | No Evidence → No Answer |
| **QG-B28** | Metric Version Integrity |
| **QG-B29** | Trusted Context Hash Integrity (Provenance) |
| **QG-B30** | Deterministic Fallback |
| **QG-B31** | Prompt Injection Resistance |
| **QG-B32** | No Business Authority |
| **QG-B33** | Response Reconstruction (Auditabilidad total) |
| **QG-B34** | LLM Independence (Operabilidad sin LLM) |
