# UC-01b · Anticipos con liquidación — Requisitos

**Status**: DRAFT — 2026-11-28. Idea elegida por el equipo para implementar (2026-11-28). Segunda iteración del PRD, alineada con [`reto.md`](../reto.md) y [`red-lines-reto.md`](../red-lines-reto.md); sin revisión del equipo y código en PR #19 (`src/advances`). D-01 a D-08 cerradas (§8). Entrega: 2026-11-29 5:00 PM.
**Siguiente documento:** [`uc-01b-especificaciones.md`](../specs/uc-01b-especificaciones.md) (sincronizado con esta iteración).

## 1. Objetivo y encaje con el reto

> Un agente que **gira anticipos y liquida gastos de viaje** para **negocios con equipos de campo**, dentro de **montos por rol, topes por categoría y lista de personas autorizadas**, y pide aprobación cuando **sale un anticipo o la liquidación tiene una discrepancia**.

Es la idea del reto «un agente que paga dentro de un presupuesto y pide aprobación cuando se pasa» (§03), aplicada a un negocio que delega una tarea repetitiva sin perder el control (§02). Mueve moneda local (COLt) por belotag.

**Dentro (demo):** envío del anticipo, registro de gastos, liquidación, aprobación, giro final, explicación de cada movimiento, auditoría, idempotencia.
**Fuera:** OCR, WhatsApp/chat, reglas tributarias reales, pagos a bancos COP, cobro de saldos pendientes, persistencia, voz y frontend nuevo.

## 2. Actores

| Actor | Rol |
|---|---|
| Dueño del negocio | Define las reglas en YAML y aprueba o rechaza (es «la persona» del reto) |
| Persona de campo (vendedor) | Recibe el anticipo, presenta gastos, recibe el giro final |
| Agente (Claude) | Orquesta las tools y redacta la explicación; no calcula montos ni aprueba |
| Core determinístico | Calcula, aplica reglas y ejecuta transacciones con estado e idempotencia |

## 3. Requisitos funcionales

**M** = necesario para la demo, **S** = deseable (se corta primero).

| ID | Requisito | Prio | Criterio de aceptación |
|---|---|---|---|
| RF-01 | Reglas por rol en `config/rules.yaml`: `anticipo_cop`, `comision_pct`, `base_minima_cop`, topes por categoría, tolerancia y personas autorizadas | M | Cambiar un valor en YAML cambia el resultado sin tocar código; ningún valor fijo en `src/` |
| RF-02 | Enviar el anticipo a una persona autorizada, con el monto de su rol, **sin recibir el monto como argumento**, y **siempre con aprobación previa** (D-07) | M | Persona fuera de la lista o rol sin configuración → rechazo sin movimiento y con explicación |
| RF-02b | El envío exitoso abre el caso (`EMITIDO`) con `advance_id`, `trip_id`, persona, rol, monto y `tx_id` | M | Sin envío exitoso no hay caso |
| RF-02c | Un viaje tiene como máximo un caso abierto | M | Segundo envío con el mismo `trip_id` devuelve el caso original, sin movimiento |
| RF-03 | Registrar gastos como datos estructurados (categoría, monto, comercio, soporte) | M | Un gasto inválido no hace fallar el registro: queda marcado |
| RF-04 | Clasificar cada gasto en deducible o no deducible con motivo | M | Deducible = categoría aprobada + soporte + dentro del tope |
| RF-05 | Calcular la liquidación con `Decimal` según la fórmula de [`use-cases.md`](../use-cases.md) | M | Los 3 escenarios dan 380.000 / 210.000 / 20.000 |
| RF-06 | Pedir **una** aprobación por liquidación si el exceso supera la tolerancia, hay no deducibles o queda saldo pendiente (D-07) | M | Escenarios 1 y 2 piden aprobación; el 3 gira sin pedirla |
| RF-07 | Ejecutar el giro final solo tras aprobación (cuando aplique) y cerrar el caso (`LIQUIDADO`) | M | Rechazo → el caso sigue `EMITIDO`, sin movimiento |
| RF-08 | Si la compensación supera la comisión: giro 0 y saldo pendiente registrado, sin cobrarlo | S (propuesta: era M) | Caso de prueba con `saldo_pendiente` > 0 |
| RF-09 | **Explicación de cada movimiento** (anticipo, liquidación, rechazo o bloqueo): qué hizo, por qué (regla aplicada) y con cuánta plata, con `tx_id` | M | Los campos los arma el código; el modelo solo redacta. Un bloqueo también se explica |
| RF-10 | Evitar doble giro y doble liquidación | M | Ver RNF-02 |
| RF-11 | Listar casos pendientes por legalizar | M | Persona, monto, días abiertos y estado. El historial detallado por caso es S |

## 4. Requisitos no funcionales

| ID | Requisito | Criterio de aceptación |
|---|---|---|
| RNF-01 | **Determinismo:** todo monto se calcula en código con `Decimal` | Ninguna tool recibe montos calculados por el modelo |
| RNF-02 | **Idempotencia por clave de negocio, sin tiempo:** `giro_anticipo:{trip_id}` y `liquidacion:{advance_id}` | Reintento tras más de 60 s no paga dos veces; misma clave con otro monto es error |
| RNF-03 | **Estado explícito:** `EMITIDO` → `LIQUIDADO`, sin saltos | Liquidar un anticipo no emitido o ya liquidado falla |
| RNF-04 | **Auditoría:** cada movimiento registra `tx_id`, regla aplicada, aprobador y momento | Se reconstruye cualquier caso desde el registro |
| RNF-05 | **Aprobación fuera del modelo** | Llega por el flujo de aprobación de la app, no por argumentos de una tool |
| RNF-06 | **Sin secretos ni datos reales** en código, logs, capturas o video | Personas, gastos y belotags de la demo son simulados o del equipo |
| RNF-07 | **Demo reproducible con el mock**, sin `BELO_API_KEY` | `python -m src.demo.cli` corre el guion de §7 sin pasos manuales ocultos |
| RNF-08 | **Umbrales en COP** para este flujo | La aprobación no depende de `approval_threshold_usd` |

## 5. Reglas de negocio

- **RN-01** Al vendedor siempre se le paga: `base_minima_cop` garantiza una comisión sin utilidad.
- **RN-02** Los gastos no deducibles no se reembolsan y no entran en `saldo`.
- **RN-03** «Deducible» es una regla de la demo, no una regla tributaria ni asesoría fiscal.
- **RN-04** Una aprobación por liquidación, no una por gasto.
- **RN-05** Redondeo al entero: COLt tiene 0 decimales.

## 6. Restricciones de Belo (verificado el 2026-11-28 con el MCP real, sin ejecutar preview ni confirm)

- COLt solo sale por `BELOTAG` (belo→belo, fee 0, sin mínimo) o redes on-chain (mínimo 3.519 COLt). No hay pago a banco colombiano: la persona necesita cuenta belo.
- Toda operación real es *preview → confirm* y el dueño de la cuenta la aprueba en la app de belo (`awaiting_approval`). Con Belo real esa es la aprobación (D-04); con el mock se usa la propia.
- Montos como strings decimales. Los modelos ya existen en `src/belo/models.py` (PR #9); el mock no implementa preview/confirm.
- La cuenta conectada no tiene saldo en COLt y solo dos integrantes tienen belotag: **la demo se hace con el mock**; una prueba real es opcional y no bloquea.

## 7. Guion de demo (paso 4 del embudo)

| # | Paso | Qué se ve | Pilar del reto |
|---|---|---|---|
| 1 | Disparador: «envía el anticipo del viaje V-01 a la vendedora» | El agente cita la regla del rol (1.000.000 COP) y pide aprobación | Reglas, control |
| 2 | Aprobación y envío | `tx_id`, caso `EMITIDO`, explicación | Control, transparencia |
| 3 | Gastos y liquidación «con utilidad» | Exceso del 20 % sobre la tolerancia del 5 % → pide aprobación | Reglas, control |
| 4 | Aprobación y giro final | 380.000 COP, `tx_id`, caso `LIQUIDADO` | Punta a punta |
| 5 | Explicación y bloqueo | Resumen en lenguaje simple; segundo envío del mismo viaje no mueve dinero y se explica | Transparencia |

**Línea de corte** si falta tiempo, en este orden: RF-08, escenarios «sin utilidad» y «sobra anticipo» en vivo (quedan en tests), historial detallado. No se cortan los pasos 1 a 5.

## 8. Decisiones

D-01 a D-06 cerradas el 2026-11-28: tolerancia 5 % (D-01); topes 700.000 / 300.000 / 200.000 COP en YAML (D-02; hospedaje subió de 600.000 el 2026-11-29 para que el caso de 1.200.000 deducibles sea alcanzable); saldo pendiente se registra sin cobrar (D-03); aprobación propia con mock y nativa de belo con Belo real, sin duplicar (D-04); mock y belotag con la misma interfaz (D-05); idempotencia por claves de negocio en `src/advances`, sin tocar `src/core` (D-06).

| # | Decisión | Estado | Resolución |
|---|---|---|---|
| D-07 | ¿El envío del anticipo pide aprobación? | **Decidida** 2026-11-28 | **Sí, siempre.** Es el movimiento más grande del flujo (1.000.000 COP ≈ 230 USD con el FX del mock, sobre el umbral de 100 USD de `AGENTS.md`); sin aprobación roza las líneas rojas 1 y 5. Mismo criterio para un cierre con saldo pendiente > 0 |
| D-08 | Hora de entrega | **Decidida** 2026-11-28 | 2026-11-29 a las 5:00 PM; congelar código unas horas antes para ensayar |

## 9. Trazabilidad con el reto

| Exigencia del reto | Requisitos |
|---|---|
| §04.1 Reglas claras (línea roja 4) | RF-01, RF-02, RF-04, RNF-08 |
| §04.2 Control humano (líneas 1 y 5) | RF-02 (D-07), RF-06, RF-07, RNF-05 |
| §04.3 Transparencia (línea 6) | RF-09, RNF-04 |
| §05 Entra / no entra (líneas 2 y 3) | RNF-06, RNF-07, §6 |
| §06 Operación de punta a punta (línea 7) | §7, RF-02 a RF-07 |
| §08 Viabilidad técnica | RNF-01 a RNF-03, RF-10 |
| §08 Viabilidad de implementación | §6: capa sobre transferencias `BELOTAG` y la aprobación nativa de belo |
