# Evaluación de ideación — MVP Spec «Copiloto Bancario Agnóstico» — 2026-11-28

Aplica el embudo de [`docs/ideacion.md`](../docs/ideacion.md) a [`docs/MVP_SPEC.md`](../docs/MVP_SPEC.md).

> **Preliminar:** evaluador único (asistente de IA), basado en `docs/`, `config/` y `src/` (estado de `main`, `c941c4d`). No se ejecutó nada contra Claude ni Belo. El equipo debe reasignar puntajes.

**Paso 0 · Una línea:** un agente que **explica y ejecuta transferencias/compras de dólar digital** para **usuarios de Belo**, dentro de **`policies.yaml` (límites, whitelist, tope diario)**, y pide aprobación cuando **el monto supera el umbral o rompe una política**.

## Resultado

| Gates G1–G5 | Gates V1–V4 | Puntaje | Decisión |
|---|---|---|---|
| Pasan (G5 con matiz) | V1 Sí · V2 Parcial · V3 Por confirmar · V4 Falla | **3.9** | **Demo principal solo si se recorta** (ver §Recorte). Sin recorte → **Visión** |

## Paso 1 · Compuertas obligatorias

| Gate | Res. | Evidencia |
|---|---|---|
| G1 Reglas claras | Sí | `config/policies.example.yaml`: `autonomous_max_usd`, `approval_threshold_usd`, `daily_limit_usd`, whitelist. |
| G2 Control humano | Sí | Umbral $100 + tarjeta Aprobar/Rechazar. Ambigüedad: el YAML dice «siempre sujeto a HITL» y el spec «sobre umbral»; definir cuál. |
| G3 Transparencia | Sí | Tarjeta determinística (no depende del prompt, mejor que el Freelancer) + log de auditoría. |
| G4 Entra | Sí | MCP Belo + `MockBeloClient`. |
| G5 No sale | Sí, con matiz | Todo acotado por whitelist y límites. Pero «transferencia real» entre belotags mueve dinero real: solo cuentas del equipo, sin datos de terceros, y topes bajos. |

## Paso 2 · Viabilidad

| Gate | Res. | Justificación |
|---|---|---|
| V1 Punta a punta | Sí | Pedido → consulta saldo/fees → política → aprobación → transferencia → explicación (5 pasos). |
| V2 Reutiliza core | Parcial | Reutiliza `state_machine`, `idempotency` y mock. Pero `RuleEngine` solo lee `rules.yaml`; **no existe** motor de `policies.yaml` (whitelist, tope diario, saldo mínimo), ni log de auditoría, ni interfaz de adaptador, ni frontend, ni voz. Excede «1–3 tools». |
| V3 Alcance al plazo | Por confirmar | Hasta mañana 5 PM, 4 frentes en paralelo, sin código base de UI/voz/políticas. Depende de cuántas personas están activas hoy. |
| V4 Sin deps frágiles | **Falla** | Sol (voz español/quechua), MCP real con aprobación en la app de Belo, frontend nuevo, feed de tasa para la regla condicional. |

Por la tabla de decisión: falla V4 + puntaje ≥ 3.8 → **Visión**, salvo que se recorte hasta que V4 pase.

## Paso 3 · Puntaje

| Criterio (peso) | Pts | Justificación |
|---|---|---|
| Impacto (30 %) | 5 | Cubre los tres pilares del reto de forma explícita y ataca dolores documentados (bloqueos, comisiones ocultas). |
| Innovación (20 %) | 3 | «Explicar antes de pagar» es el pilar 3 del reto hecho producto; el adaptador agnóstico es arquitectura, no IA. La IA solo interpreta y explica; el core decide. |
| Técnica (20 %) | 3 | Hay core, mock y modelos Belo reales (PR #9), pero políticas, auditoría, adaptador, UI y voz no existen. |
| Implementación (20 %) | 4 | Capa delgada sobre `preview`/`confirm` de Belo, que ya trae HITL nativo. |
| Presentación (10 %) | 4 | «Un agente que explica antes de pagar» se entiende en 30 s; la voz y el «agnóstico» diluyen el mensaje. |
| **Total** | **3.9** | `1.5 + 0.6 + 0.6 + 0.8 + 0.4`. Margen de 0.1: bajar Técnica o Implementación a 2 lo deja en 3.7 (Ajustar). |

## Paso 4 · Prueba de la demo

**Falla hoy; pasa condicionalmente.** El guion (Casos 1 y 2) cabe en los 5 pasos, pero:
- Nada de ese flujo es ejecutable en `main` todavía.
- La confirmación real de Belo queda `awaiting_approval` hasta que alguien aprueba en la app: es un paso manual que hay que ensayar y mostrar, no ocultar.
- El Caso 2 (idempotencia) hereda el bug B4 de [`audit-findings.md`](../docs/audit-findings.md) (clave por monto, ventana por minuto): hay que verificarlo antes de mostrarlo.

## Hallazgos sobre el propio spec

1. **Mapeo MCP desactualizado.** El spec usa `prepare_payment`, `convert_currency`, `get_transactions`. Las herramientas del MCP conectado hoy son `belo_preview_transfer` → `belo_confirm_transfer`, `belo_preview_swap` → `belo_confirm_swap`, `belo_list_transactions`, `belo_get_transaction`. Corregir la tabla de §2 antes de que el equipo programe contra nombres inexistentes.
2. **Idempotencia dual.** El MCP deriva su propia llave y prohíbe pasarla; la del core (SHA-256) protege antes de llamar. Documentar que son capas distintas.
3. **«Cotización bloqueable 40 s»:** verificar contra `belo_preview_swap` (expiración de la cotización) antes de prometerlo en la demo.
4. **«Mañana 5 PM» sin fecha absoluta** en el spec; fijarla.
5. **Pagos/ahorro condicional:** la regla de precio necesita un disparador (tasa) que el mock no provee; usar tasa simulada y decirlo.

## Recorte para pasar V4 (recomendado)

1. **Entra:** Caso 1 y Caso 2 con tarjeta + auditoría, chat de texto, mock por defecto, MCP real solo para un ensayo grabado.
2. **Voz (Sol):** extra opcional; si no está el viernes noche, va a «visión».
3. **Regla condicional de precio:** alerta con tasa simulada, sin ejecución.
4. **Adaptador agnóstico:** una interfaz (`Protocol`) con dos implementaciones (mock, Belo); no más.

Con ese recorte: V2 pasa (motor de políticas + auditoría + 1 interfaz), V4 pasa, V3 queda en ≈ 1 día con margen. **Decisión sugerida: demo principal, condicionada a confirmar V3 en equipo.**

## Registro (propuesto para `docs/ideacion.md`)

| Idea | Gates | Puntaje | Decisión | Fecha |
|---|---|---|---|---|
| MVP · Copiloto Bancario Agnóstico («Explica antes de pagar») | G1–G5 Sí · V1 Sí · V2 Parcial · V3 por confirmar · V4 Falla (sin recorte) | 3.9 (preliminar, un solo evaluador) | Demo si se recorta; si no, Visión | 2026-11-28 |
