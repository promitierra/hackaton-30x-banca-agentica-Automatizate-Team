# UC-01b · Anticipos con liquidación — Requisitos

**Status**: DRAFT — 2026-11-28. Derivado de [la evaluación](../reports/uc-01b-evaluacion-2026-11-28.md) y de [`use-cases.md`](use-cases.md) (UC-01b). Sin código ni revisión del equipo. Las decisiones abiertas están en §6.
**Siguiente documento:** [`uc-01b-especificaciones.md`](uc-01b-especificaciones.md).

## 1. Objetivo y alcance

Un agente que, con el anticipo ya girado, recibe los gastos de una persona, calcula la liquidación en código (no en el modelo) y paga o compensa la diferencia, pidiendo aprobación humana solo cuando hay discrepancia real.

**Dentro (demo):** liquidación, regla por rol, aprobación, giro, resumen, auditoría, idempotencia.
**Fuera:** OCR, WhatsApp/chat, reglas tributarias reales (asesoría fiscal), pagos a bancos COP, cobro de saldos pendientes, el giro del anticipo en vivo (queda como tool, pero la demo parte del anticipo ya girado).

## 2. Actores

| Actor | Rol |
|---|---|
| Persona (vendedor) | Recibe el anticipo, presenta gastos, recibe el giro final |
| Aprobador humano | Aprueba o rechaza liquidaciones con discrepancia |
| Agente (Claude) | Orquesta las tools y explica el resultado; no calcula montos |
| Core determinístico | Calcula, aplica reglas, ejecuta transacciones con estado e idempotencia |

## 3. Requisitos funcionales

Prioridad: **M** = necesario para la demo, **S** = deseable.

| ID | Requisito | Prio | Criterio de aceptación |
|---|---|---|---|
| RF-01 | Configurar por rol `anticipo_cop`, `comision_pct`, `base_minima_cop` en `config/rules.yaml` | M | Cambiar un valor en YAML cambia el resultado sin tocar código; ningún valor está fijo en `src/` |
| RF-02 | Girar un anticipo a una persona autorizada, con monto igual al de su rol | M | Persona fuera de la lista o monto distinto al del rol → rechazo sin movimiento de fondos |
| RF-03 | Registrar los gastos de un anticipo como datos estructurados (categoría, monto, comercio, soporte) | M | Gasto con categoría inválida, monto ≤ 0 o sin soporte se registra como **no deducible** con el motivo |
| RF-04 | Clasificar cada gasto en deducible o no deducible con motivo explícito | M | Deducible = categoría aprobada + soporte válido + dentro del tope de categoría |
| RF-05 | Calcular la liquidación con `Decimal` según la fórmula de [`use-cases.md`](use-cases.md) | M | Los 3 escenarios de la evaluación (§5) dan 380.000 / 210.000 / 20.000 |
| RF-06 | Pedir **una** aprobación por liquidación si el exceso supera la tolerancia o hay no deducibles | M | Escenarios 1 y 2 piden aprobación; el 3 gira sin pedirla |
| RF-07 | Ejecutar el giro final solo tras aprobación (cuando aplique) y registrar el resultado | M | Rechazo humano → anticipo sigue `EMITIDO`, sin movimiento de fondos |
| RF-08 | Compensar saldo negativo contra la comisión; si la compensación la supera, giro 0 y registrar saldo pendiente sin cobrarlo | M | Caso de prueba con compensación mayor que la comisión: giro 0, `saldo_pendiente` > 0 |
| RF-09 | Resumen en lenguaje simple: anticipo, gastos, no deducibles, saldo, comisión, giro, `tx_id` | M | El resumen lo arma el código con estos campos; el modelo solo lo redacta (cierra G3 de la evaluación) |
| RF-10 | Evitar doble giro y doble liquidación | M | Ver §4 (RNF-02) |
| RF-11 | Consultar el estado de un anticipo y su historial | S | Devuelve estado, gastos, liquidación y aprobador |

## 4. Requisitos no funcionales

| ID | Requisito | Criterio de aceptación |
|---|---|---|
| RNF-01 | **Determinismo financiero:** todo monto se calcula en código con `Decimal`, nunca con `float` ni por el LLM | Test: el resultado es idéntico en cualquier ejecución; ninguna tool recibe montos calculados por el modelo |
| RNF-02 | **Idempotencia por clave de negocio, sin tiempo:** `giro_anticipo:{viaje_id}` y `liquidacion:{anticipo_id}`; misma clave y monto devuelve la transacción original, misma clave con otro monto es error | Reintento tras más de 60 s no paga dos veces; la 2ª liquidación de un anticipo `LIQUIDADO` falla |
| RNF-03 | **Estado explícito:** `EMITIDO` → `LIQUIDADO`, sin saltos | Liquidar un anticipo no emitido o ya liquidado falla |
| RNF-04 | **Auditoría:** cada transacción registra `tx_id`, estado, gastos, aprobador y momento | Se reconstruye cualquier liquidación a partir del registro |
| RNF-05 | **Aprobación fuera del modelo:** el modelo no puede aprobar por sí mismo | La aprobación llega por el flujo `request_human_approval`, no por argumentos de la tool |
| RNF-06 | **Sin secretos en código** ni en logs | Revisión del diff; `.env` fuera del repo |
| RNF-07 | **Demo reproducible:** corre con el mock, sin `BELO_API_KEY` | `python -m src.demo.cli` ejecuta los 3 escenarios sin pasos manuales ocultos |
| RNF-08 | **Umbrales en COP:** la aprobación no depende de `approval_threshold_usd` | El motor evalúa COP directamente o convierte con el FX del mock; el criterio está en la especificación |

## 5. Reglas de negocio

- **RN-01** Al vendedor siempre se le paga: `base_minima_cop` garantiza una comisión sin utilidad.
- **RN-02** Los gastos no deducibles no se reembolsan y no entran en `saldo`.
- **RN-03** «Deducible» es una regla de la demo, no una regla tributaria.
- **RN-04** Una aprobación por liquidación, no una por gasto.
- **RN-05** Redondeo a la precisión de la moneda: COLt tiene 0 decimales (verificado en el MCP de Belo).

## 6. Restricciones y dependencias de Belo (verificado el 2026-11-28 con el MCP real)

- La cuenta conectada está vacía; no se probó ningún preview ni confirm.
- **COLt solo se puede enviar por `BELOTAG` (belo→belo, fee 0, sin mínimo) o por redes on-chain (BASE, ARBITRUM_ONE, mínimo 3.519 COLt).** No hay pago a cuenta bancaria colombiana. «Girar en COP a una persona» en vivo implica que la persona tenga cuenta belo con belotag. Con el mock no hay restricción.
- Toda operación real es *preview → confirm* y la persona la aprueba en la app de belo (`awaiting_approval`). Ese es el modelo de aprobación nativo; nuestro `request_human_approval` lo complementa, no lo reemplaza, y hay que decidir cuál es el definitivo.
- Los montos son strings decimales; los límites vacíos llegan como `""`. Los modelos ya existen en `src/belo/models.py` (PR #9).
- Las cuentas de vault son solo lectura: no hay ahorro real vía MCP.

## 7. Decisiones abiertas (bloquean la especificación final)

| # | Decisión | Propuesta (a confirmar por el equipo) |
|---|---|---|
| D-01 | Tolerancia de exceso | 5 % del anticipo |
| D-02 | Topes por categoría (hospedaje, transporte, alimentación) | Definir valores en COP en YAML |
| D-03 | Saldo pendiente cuando la compensación supera la comisión | Registrar y no cobrar (ya en `use-cases.md`, por confirmar) |
| D-04 | Aprobación: ¿propia del agente, nativa de belo, o ambas? | Propia en la demo con mock; nativa si se usa Belo real |
| D-05 | ¿El giro en vivo usa belotag o se queda en mock? | Mock para la demo, belotag como camino real |
| D-06 | ¿Se mergea el PR #8 (idempotencia) o se rehace sobre el modelo de §4? | Rehacer con claves de negocio; el PR #8 no cubre el estado del anticipo |

## 8. Trazabilidad con la evaluación

| Pendiente de la evaluación (§7) | Requisito |
|---|---|
| Idempotencia | RF-10, RNF-02, RNF-03 |
| Umbrales en USD | RNF-08 |
| Reglas por definir | D-01, D-02, D-03 |
| «Deducible» | RF-04, RN-03 |
| Resumen no garantizado | RF-09 |
