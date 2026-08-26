# ADR-C2-04: At-Least-Once Delivery

## Status: Accepted
**Component:** KAIROS Automation Engine (C2)
**Type:** Transactional Guarantee

## Contexto
Prometer que un mensaje se entregará "Exactly Once" en un sistema distribuido requiere coordinadores de transacciones pesados (2PC) y bloqueos distribuidos masivos que afectan severamente la disponibilidad y la escalabilidad.

## Decisión
La arquitectura asume **At-least-once delivery**. La garantía que ofrecemos al negocio se define por la ecuación:
`At-least-once delivery` + `Idempotent execution` = `Effectively-once business effect`.

## Consecuencias
- En caso de duda o caída (timeout, crash, network partition), KAIROS re-encolará y reintentará la ejecución.
- Dependemos totalmente de ADR-C2-03 (Idempotencia) para que este reintento agresivo sea seguro.
