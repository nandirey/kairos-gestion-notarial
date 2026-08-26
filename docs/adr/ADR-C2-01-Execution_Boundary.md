# ADR-C2-01: Execution Boundary

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** Structural Boundary

## Contexto
Es vital restringir qué partes del código pueden hacer llamadas I/O mutativas al mundo externo (ej. APIs HTTP, envío de correos). Si el módulo Analytics o Copilot pudiera invocar a Twilio o Gmail, la auditoría del sistema colapsaría.

## Decisión
El **Automation Engine es el único componente autorizado a producir efectos externos.**
- Analytics: Sólo lectura y proyección de estado.
- Copilot / LLM: Sólo generación de texto bajo supervisión de guardas.
- Decision: Sólo evaluación de reglas puras, retorna estructuras de datos.
- Automation: Recibe los datos y orquesta las llamadas salientes.

## Consecuencias
- Un solo lugar que revisar cuando se trata de seguridad de red saliente, control de tasa (rate limiting) o manejo de credenciales de API (OAuth).
