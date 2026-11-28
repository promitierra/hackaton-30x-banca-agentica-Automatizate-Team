# UC-01b · Anticipos con liquidación — Requisitos

**Status**: DRAFT — 2026-11-28. Derivado de [la evaluación](../../reports/uc-01b-evaluacion-2026-11-28.md) y de [`use-cases.md`](../use-cases.md) (UC-01b). Sin código ni revisión del equipo. Decisiones D-01 a D-06 cerradas en §7.
**Siguiente documento:** [`uc-01b-especificaciones.md`](../specs/uc-01b-especificaciones.md).

## 1. Objetivo y alcance

Un agente que **envía el anticipo** (lo que abre el caso y lo deja pendiente por legalizar), recibe después los gastos de la persona, calcula la liquidación en código (no en el modelo) y paga o compensa la diferencia, pidiendo aprobación humana solo cuando hay discrepancia real.

**Dentro (demo):** envío del anticipo y apertura del caso, legalización (liquidación), regla por rol, aprobación, giro final, resumen, auditoría, idempotencia.
**Fuera:** OCR, WhatsApp/chat, reglas tributarias reales (asesoría fiscal), pagos a bancos COP, cobro de saldos pendientes.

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
| RF-02 | El agente envía el anticipo a una persona autorizada por viaje, con el monto de su rol, **sin recibir el monto como argumento** | M | Persona fuera de la lista o rol sin configuración → rechazo sin movimiento de fondos; el monto sale siempre de `config/rules.yaml` |
| RF-02b | Al enviar el anticipo se **abre el caso** en estado pendiente por legalizar (`EMITIDO`) con `advance_id`, `trip_id`, persona, rol, monto y `tx_id` del giro | M | Tras el envío, el caso existe y aparece como pendiente; sin envío exitoso no hay caso |
| RF-02c | Un viaje tiene como máximo un caso abierto; no se puede enviar un segundo anticipo para el mismo viaje | M | Segundo envío con el mismo `trip_id` devuelve el caso original, sin nuevo movimiento |
| RF-03 | Registrar los gastos de un caso abierto como datos estructurados (categoría, monto, comercio, soporte) | M | Gasto con categoría inválida, monto ≤ 0 o sin soporte se registra como **no deducible** con el motivo |
| RF-04 | Clasificar cada gasto en deducible o no deducible con motivo explícito | M | Deducible = categoría aprobada + soporte válido + dentro del tope de categoría |
| RF-05 | Calcular la liquidación con `Decimal` según la fórmula de [`use-cases.md`](../use-cases.md) | M | Los 3 escenarios de la evaluación (§5) dan 380.000 / 210.000 / 20.000 |
| RF-06 | Pedir **una** aprobación por liquidación si el exceso supera la tolerancia o hay no deducibles | M | Escenarios 1 y 2 piden aprobación; el 3 gira sin pedirla |
| RF-07 | Ejecutar el giro final solo tras aprobación (cuando aplique), registrar el resultado y **cerrar el caso** (`LIQUIDADO`) | M | Rechazo humano → el caso sigue pendiente por legalizar, sin movimiento de fondos |
| RF-08 | Compensar saldo negativo contra la comisión; si la compensación la supera, giro 0 y registrar saldo pendiente sin cobrarlo | M | Caso de prueba con compensación mayor que la comisión: giro 0, `saldo_pendiente` > 0 |
| RF-09 | Resumen en lenguaje simple: anticipo, gastos, no deducibles, saldo, comisión, giro, `tx_id` | M | El resumen lo arma el código con estos campos; el modelo solo lo redacta (cierra G3 de la evaluación) |
| RF-10 | Evitar doble giro y doble liquidación | M | Ver §4 (RNF-02) |
| RF-11 | Listar los casos pendientes por legalizar y consultar el historial de uno | M | Devuelve por caso: persona, monto del anticipo, días abiertos, estado, gastos, liquidación y aprobador |

## 4. Requisitos no funcionales

| ID | Requisito | Criterio de aceptación |
|---|---|---|
| RNF-01 | **Determinismo financiero:** todo monto se calcula en código con `Decimal`, nunca con `float` ni por el LLM | Test: el resultado es idéntico en cualquier ejecución; ninguna tool recibe montos calculados por el modelo |
| RNF-02 | **Idempotencia por clave de negocio, sin tiempo:** `giro_anticipo:{viaje_id}` y `liquidacion:{anticipo_id}`; misma clave y monto devuelve la transacción original, misma clave con otro monto es error | Reintento tras más de 60 s no paga dos veces; la 2ª liquidación de un anticipo `LIQUIDADO` falla |
| RNF-03 | **Estado explícito:** `EMITIDO` (caso abierto, pendiente por legalizar) → `LIQUIDADO` (caso cerrado), sin saltos | Liquidar un anticipo no emitido o ya liquidado falla |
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
- El envío del anticipo es una operación de dinero real en producción: pasa por *preview → confirm* igual que el giro final. En la demo con mock se ejecuta directo tras validar reglas.
- Toda operación real es *preview → confirm* y la persona la aprueba en la app de belo (`awaiting_approval`). Ese es el modelo de aprobación nativo; nuestro `request_human_approval` lo complementa, no lo reemplaza, y hay que decidir cuál es el definitivo.
- Los montos son strings decimales; los límites vacíos llegan como `""`. Los modelos ya existen en `src/belo/models.py` (PR #9).
- Para pruebas reales, cada integrante abre su cuenta de Belo y ejerce un rol (vendedor, usuario o conductor); la cuenta conectada al MCP actúa como cuenta de empresa y necesita saldo en COLt. Hoy solo dos integrantes tienen belotag.
- Las cuentas de vault son solo lectura: no hay ahorro real vía MCP.

## 7. Decisiones

| # | Decisión | Estado | Resolución |
|---|---|---|---|
| D-01 | Tolerancia de exceso | **Decidida** 2026-11-28 | 5 % del anticipo |
| D-02 | Topes por categoría (hospedaje, transporte, alimentación) | **Decidida** 2026-11-28 | Valores de ejemplo de la spec (600.000 / 300.000 / 200.000 COP), definidos en `config/rules.yaml` y actualizables después sin tocar código |
| D-03 | Saldo pendiente cuando la compensación supera la comisión | **Decidida** 2026-11-28 | Registrar sin cobrar |
| D-04 | Aprobación del giro | **Decidida** 2026-11-28 | Propia (`request_human_approval`) con mock; nativa de belo con Belo real, sin duplicar |
| D-05 | Envío del anticipo y giro final: mock o belotag | **Decidida** 2026-11-28 | Ambos modos con la misma interfaz (ver especificaciones §4b) |
| D-06 | PR #8 de idempotencia | **Decidida** 2026-11-28 | Rehacer con claves de negocio en `src/advances`; no se modifica `src/core`. PR #8 cerrado sin mergear el 2026-11-28 |

## 8. Trazabilidad con la evaluación

| Pendiente de la evaluación (§7) | Requisito |
|---|---|
| Idempotencia | RF-02c, RF-10, RNF-02, RNF-03 |
| Alcance de la demo (envío del anticipo) | RF-02, RF-02b, RF-11 |
| Umbrales en USD | RNF-08 |
| Reglas por definir | D-01, D-02, D-03 (cerradas) |
| «Deducible» | RF-04, RN-03 |
| Resumen no garantizado | RF-09 |
