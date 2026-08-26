# ADR-C1-04: Restricted Decision DSL

## Status: Accepted
**Component:** KAIROS Decision Engine (C1)
**Type:** Security / Implementation Constraint
**Dependencies:** ADR-C1-01

## Contexto
Permitir que las reglas de negocio sean escritas como código arbitrario (e.g., scripts de Python, `eval()`) expone al sistema a vulnerabilidades de inyección, bucles infinitos, e imposibilita analizar el comportamiento de las reglas estáticamente (e.g., desde un UI o Policy Studio).

## Decisión
Las condiciones de decisión se expresan mediante un **DSL (Domain Specific Language) determinístico y cerrado**, basado en JSON (e.g. tipo Abstract Syntax Tree). 
- No se permite ejecución arbitraria de código.
- Solo se admiten operadores formales estrictos (`==`, `>`, `<`, `AND`, `OR`, `IN`).

## Consecuencias
- Un UI visual (Policy Studio) puede renderizar y editar las reglas fácilmente al estar en formato JSON determinístico.
- Cero riesgo de ejecución de código remoto o inyección maliciosa (C07).
- El motor de evaluación se vuelve extremadamente predecible y performante.
