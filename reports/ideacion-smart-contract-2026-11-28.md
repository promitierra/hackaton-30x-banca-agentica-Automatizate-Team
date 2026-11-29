# Evaluación de ideación — Smart contract para evaluar transacciones — 2026-11-28

Aplica el embudo de [`docs/ideacion.md`](../docs/ideacion.md).

> **Preliminar:** evaluador único (asistente de IA). Se interpretó la idea como «las políticas (límites, whitelist, umbral de aprobación) viven y se evalúan en un smart contract en vez de en el core Python». Si el equipo la imagina distinta (p. ej. solo anclar el log de auditoría on-chain), avisar y se reevalúa.

**Paso 0 · Una línea:** un agente que **paga/transfiere** para **usuarios de Belo**, dentro de **límites codificados en un smart contract**, y pide aprobación cuando **el contrato rechaza o marca la operación**.

## Resultado

| Gates G1–G5 | Gates V1–V4 | Puntaje | Decisión |
|---|---|---|---|
| G4 Falla · G3 Parcial | V1 Parcial · V2 Falla · V3 Falla · V4 Falla | **2.8** | **Descartar** como demo. Opcional: una línea en «visión» |

## Paso 1 · Compuertas

| Gate | Res. | Justificación |
|---|---|---|
| G1 Reglas claras | Sí | Límites numéricos como parámetros del contrato. Pierde la edición por YAML salvo que se redeploye. |
| G2 Control humano | Sí | El contrato puede exigir una firma de aprobación. |
| G3 Transparencia | Parcial | El contrato devuelve allow/deny, no una explicación en lenguaje simple; esa capa sigue en Python/LLM. |
| G4 Entra | **No** | El MCP de Belo es custodial: `belo_preview_transfer`/`belo_confirm_transfer` mueven saldo interno por belotag (fee 0) y no invocan contratos. Solo las redes on-chain (BASE, ARBITRUM_ONE; mín. 3.519 COLt, con fee) llegan a una dirección, y enviar a una dirección no ejecuta la lógica del contrato como compuerta. El mock no imita eso. |
| G5 No sale | Sí, con matiz | Solo con testnet o contratos sin fondos reales. En mainnet mueve dinero real con código inmutable. |

## Paso 2 · Viabilidad

| Gate | Res. | Justificación |
|---|---|---|
| V1 | Parcial | Se puede hacer `evaluate(tx)` en 5 pasos, pero el contrato sería solo **consultivo**: Belo ejecuta igual aunque el contrato diga «no». No hay enforcement real. |
| V2 | Falla | Requiere Solidity, toolchain (Foundry/Hardhat), deploy, cliente web3 y una cuenta con gas; nada de eso existe en el repo. |
| V3 | Falla | Con entrega mañana 5 PM y el MVP_SPEC ya con 4 frentes abiertos, no hay margen. |
| V4 | Falla | RPC/testnet, faucet, explorador y deploy son dependencias externas nuevas. |

## Paso 3 · Puntaje

| Criterio (peso) | Pts | Justificación |
|---|---|---|
| Impacto (30 %) | 3 | Apunta a «reglas claras y confianza», pero el reto es banca agéntica sobre Belo, no DeFi; los pilares ya los cubre el core determinístico. |
| Innovación (20 %) | 4 | Llamativa, pero sin ventaja demostrable: un `if amount > limit` no gana nada por estar on-chain si no controla los fondos. |
| Técnica (20 %) | 2 | Nada construido; el enforcement no es alcanzable con Belo. |
| Implementación (20 %) | 2 | Belo no podría adoptarlo: su rail es custodial y requeriría rediseñar el flujo de fondos. |
| Presentación (10 %) | 3 | «Contrato inteligente» llama la atención, pero hay que explicar por qué hace falta. |
| **Total** | **2.8** | `0.9 + 0.8 + 0.4 + 0.4 + 0.3`. Aun con Innovación 5 y Presentación 4 llega a 3.1: no cruza el umbral por sí sola. |

## Paso 4 · Prueba de la demo

**Falla.** El paso 4 del guion («ejecución vía core determinístico con `tx_id`») exige que la decisión del contrato frene la ejecución. Como Belo no consulta el contrato, habría que *fingir* el bloqueo, que es justo el «imaginar que funciona» que el embudo rechaza.

## Decisión

**Descartar** (puntaje < 3.0 y falla G4).

**Lo rescatable** (no es demo, cabe en una línea de «siguientes pasos»): anclar el hash del log de auditoría en una testnet para trazabilidad inmutable. Sirve al pilar 3 y no toca el flujo de fondos. Sin código nuevo hoy; solo mención en el pitch.

## Registro (propuesto para `docs/ideacion.md`)

| Idea | Gates | Puntaje | Decisión | Fecha |
|---|---|---|---|---|
| Smart contract evaluador de transacciones | G4 No · V2–V4 No | 2.8 (preliminar, un solo evaluador) | Descartar (mención en visión: anclar auditoría) | 2026-11-28 |
