# Hallazgos de auditoría — docs vs. código

**Fecha:** 2026-11-28 · **Actualizado:** 2026-11-29
**Alcance:** `docs/pitch.md`, `docs/use-cases.md`, `docs/belo-api.md` contrastados con `src/`.
**Método:** lectura de código; no se ejecutó el agente contra la API de Claude ni contra Belo.
**Estado:** B1 resuelto; B2, B3 y B4 siguen abiertos (issues #22–#24).

## 1. Resumen diario y transparencia

El pitch promete un resumen después de cada acción y un "cierre del día".

- **Resumen por acción:** solo existe como instrucción en `SYSTEM_PROMPT` (`src/agent/agent.py`, regla 3). Es comportamiento del LLM, no código; nada lo garantiza.
- **Cierre del día:** no existe. No hay scheduler, cron, webhook ni job de fin de día.
- **Demo:** el escenario 4 de `src/demo/cli.py` es un pedido manual de saldos, no un cierre.

## 2. `belo-api.md` vs. herramientas del agente

| MCP de Belo (docs) | Código | Veredicto |
|---|---|---|
| `get_balance` | `get_account_balances` → `list_accounts()` | Coincide |
| `get_transactions` | `get_transactions` | Coincide |
| `convert_currency` | `swap_currency` → `swap()` | Coincide |
| `prepare_payment` (el agente prepara, el usuario ejecuta) | `pay_merchant` → `pay_external()` | **No coincide:** el mock ejecuta directo |
| no está en la lista MCP | `get_fx_quote`, `transfer`, `receive_income` | Solo existen en el mock |

- **No existe cliente real de Belo.** `BELO_API_KEY`, `BELO_MCP_URL` y `BELO_LIVE_MODE` no se leen en `src/`. `agent.py` instancia `MockBeloClient` directamente y `AgentTools` está tipado a esa clase. Las instrucciones "poner `BELO_LIVE_MODE=true`" (`belo-api.md`) y "con `BELO_API_KEY` usa el MCP real" (`AGENTS.md`, `README.md`) no tienen efecto.
- **Modelos HITL distintos:** el MCP real solo prepara el pago y lo ejecuta el usuario; nuestro agente ejecuta tras la aprobación. Válido para la demo, pero no equivale al modelo nativo de Belo.
- **`belo-mcp-setup.md`** ya no se referencia en `belo-api.md` (verificado 2026-11-29); el catálogo real vive en `belo-mcp-tools.md`.
- **Flujo de depósito por webhook:** sin código; `receive_income` lo simula.
- `.env.example` no incluye `BELO_MCP_URL` ni `BELO_LIVE_MODE`.

## 3. Bugs en el código

| # | Dónde | Problema |
|---|---|---|
| B1 | `src/agent/tools.py` — `_tool_swap_currency` / `confirm_pending_approval` | **Resuelto 2026-11-29.** `confirm_pending_approval` ya detecta `op["type"] == "swap"` y llama a `swap()` (`src/agent/tools.py:235`). |
| B2 | `src/rules/engine.py` — `evaluate_payment` | Un comercio desconocido por debajo del umbral se auto-aprueba. El pitch dice que lo desconocido pide aprobación. El escenario 3 funciona solo porque usa 340 USDC. **Abierto: issue #23.** |
| B3 | `config/rules.example.yaml` — `budgets` | Se expone como propiedad del motor pero ningún handler de tools lo aplica. **Relacionado con issue #24 (`policies.yaml`).** |
| B4 | `src/core/idempotency.py` | La clave es `usuario + operación + monto` por minuto: dos pagos legítimos iguales dentro de 60 s se tratan como duplicado. **Abierto: issue #22.** |

## 4. Brecha entre `use-cases.md` y el código

`use-cases.md` afirma que la arquitectura "soporta ambos casos sin cambio de core". Es cierto solo para el core (`TransactionManager`).

- **Agentes Shadow, Judge y Explorer:** no existen como runtime en `src/` (solo `agent.py` y `tools.py`); sus contratos sí viven en `belo-agent/product/agents/`. UC-01 (gastos fuera de categoría) y UC-02 (alerta de loops de recarga) dependen de que el harness cargue esos contratos y de un runtime que los conecte.
- **Herramientas faltantes:** UC-01 necesita transferencia a empleado, análisis de soportes (OCR/visión) y límites por rol. UC-02 necesita monitor de tokens, presupuesto mensual/diario y whitelist de proveedores. `pay_external` y `transfer` existen en el mock, no como tools del agente.
- **Reglas YAML:** solo cubren el caso freelancer (allocation, auto_pay, budgets).

## 5. Defectos menores de documentación

- `pitch.md`: "Claude claude-sonnet-4-6" — **corregido 2026-11-29**.
- `pitch.md`: la cifra de "12 millones" de independientes no tiene fuente.

## 6. Acciones propuestas

| Prioridad | Acción | Esfuerzo |
|---|---|---|
| 1 | Alinear claims: quitar "cierre del día" y el switch al MCP real, o marcarlos como siguiente paso | Bajo |
| 2 | ~~Corregir B1 (aprobación de swap)~~ — resuelto | Pocas líneas |
| 3 | Decidir regla de comercios desconocidos (siempre piden aprobación vs. solo sobre el umbral) y corregir B2 | Decisión + pocas líneas |
| 4 | ~~Crear `belo-mcp-setup.md` o quitar la referencia~~ — referencia retirada; `.env.example` pendiente de revisar | Bajo |
| 5 | Aplicar `budgets` (B3) y revisar la clave de idempotencia (B4) | Medio |

**Recomendación para el Demo Day:** mantener la demo en el flujo freelancer (3 escenarios) y presentar UC-02 como visión.
