# Evaluación preliminar de ideas — 2026-11-28

Aplica el embudo de [`docs/ideacion.md`](../docs/ideacion.md) a las tres ideas existentes.

> **Preliminar:** evaluador único (asistente de IA), basado en lectura de `docs/` y `src/`. No se ejecutó el agente contra Claude ni Belo. El equipo debe revisar y reasignar puntajes antes de decidir. Hallazgos de apoyo en [`docs/audit-findings.md`](../docs/audit-findings.md).

## Resultado

| Idea | Gates G1–G5 | Gates V1–V4 | Puntaje | Decisión sugerida |
|---|---|---|---|---|
| UC-02 · Agente tesorero para Agent Farms | Pasa | V3 por confirmar | **3.8** | **Demo secundaria o visión** — pasa a demo solo si V3 se confirma |
| Freelancer · split + suscripciones + aprobación | Pasa | Pasa | **3.6** | **Ajustar** y reevaluar (es la demo base hoy) |
| UC-01 · Anticipos y legalización de gastos | Pasa | Falla V1, V2, V3, V4 | **3.1** | **No demo**; ajustar solo como visión |

## Puntajes por criterio

| Criterio (peso) | Freelancer | UC-01 | UC-02 |
|---|---|---|---|
| Impacto (30 %) | 4 | 3 | 4 |
| Innovación (20 %) | 3 | 4 | 5 |
| Viabilidad técnica (20 %) | 4 | 2 | 3 |
| Viabilidad de implementación (20 %) | 3 | 3 | 3 |
| Presentación (10 %) | 4 | 4 | 4 |
| **Total ponderado** | **3.6** | **3.1** | **3.8** |

---

## 1. Freelancer — split de ingresos, suscripciones y aprobación

**Gates:** G1–G5 pasan. G1: `config/rules.yaml` con límites. G2: umbral `approval_threshold_usd`. G3: solo por instrucción del `SYSTEM_PROMPT` (no está garantizado por código). G4: mock. G5: sin datos reales.
**V1–V4:** pasan. Ya existe el flujo y `receive_income` tiene prueba automática.

| Criterio | Pts | Justificación |
|---|---|---|
| Impacto | 4 | Coincide con la idea «agente para freelancers» del reto. Cubre los tres pilares. |
| Innovación | 3 | Es una de las ideas sugeridas por el reto; el diferencial está en el core determinístico (idempotencia, rollback), no en el caso de uso. |
| Técnica | 4 | Construida y con prueba; pero con bugs abiertos (B2 comercios desconocidos < umbral se auto-aprueban, B3 `budgets` sin aplicar, B4 idempotencia por monto). |
| Implementación | 3 | No hay cliente real de Belo; el mock ejecuta pagos mientras el MCP solo los prepara (`prepare_payment`). |
| Presentación | 4 | Pitch claro, pero promete «cierre del día», que no existe. |

**Para subir de 3.6:** alinear el pitch con lo construido (+ presentación), corregir B2, y definir cómo mapea `pay_merchant` a `prepare_payment`. Aun así, el techo está cerca de 3.7: la innovación depende del caso de uso, no de la implementación.

## 2. UC-01 — anticipos y legalización de gastos

**Gates:** G1–G5 pasan en diseño (límites por rol, lista de autorizados, tolerancia, aprobación ante discrepancia).
**V1–V4 fallan:**
- V1: el flujo completo necesita análisis de soportes (OCR/visión) y canal de chat.
- V2: requiere tools nuevas (transferencia a empleado, análisis de soportes, límites por rol), más de las 1–3 del criterio.
- V3: no cabe en el plazo.
- V4: depende de OCR y WhatsApp.

| Criterio | Pts | Justificación |
|---|---|---|
| Impacto | 3 | Problema real de PYMEs, pero más cerca de gestión de gastos corporativos que de «personas que manejan su plata entre monedas». |
| Innovación | 4 | Aprobación humana solo ante discrepancia real, no por cada transacción. |
| Técnica | 2 | Nada del flujo propio está construido; solo se reutiliza el core y existe `transfer()` en el mock. |
| Implementación | 3 | Belo ya hace transferencias locales; el análisis de soportes depende de un tercero. |
| Presentación | 4 | Diagrama de flujo claro. |

**Decisión:** no es candidata a demo. Como mucho, una mención en «siguientes pasos».

## 3. UC-02 — agente tesorero para Agent Farms

**Gates:** G1–G5 pasan (presupuesto mensual y diario, whitelist, monto máximo por recarga, historial verificable).
**V1:** pasa — se puede simular el balance de tokens, evaluar reglas, pagar con `pay_external` del mock y registrar.
**V2:** pasa con reservas — reutiliza core y mock; faltan ~3 tools (monitor simulado de tokens, pago a proveedor, estado de gasto) y reglas nuevas (diario, mensual, whitelist).
**V3:** **por confirmar** — depende del tiempo restante antes del Demo Day, que este informe no conoce.
**V4:** pasa — todo simulado localmente.

| Criterio | Pts | Justificación |
|---|---|---|
| Impacto | 4 | Es la idea del reto «un agente que paga servicios dentro de un presupuesto y pide aprobación cuando se pasa». |
| Innovación | 5 | El agente gestiona su propio ciclo económico; narrativa fuerte («el agente que nunca duerme»). |
| Técnica | 3 | Factible sobre el core, pero hoy no existe nada específico. El Shadow Agent no está construido; la alerta de anomalía (N recargas en M horas) puede resolverse con una regla determinística. |
| Implementación | 3 | Belo emite tarjetas Mastercard prepago (`belo-api.md`), vía posible para pagar créditos de API. La afirmación «Anthropic acepta pagos por API» de `use-cases.md` no está verificada. |
| Presentación | 4 | Historia memorable, pero exige explicar qué es un Agent Farm. |

**Riesgo principal:** presentar un pago a un proveedor de API como real cuando solo es simulado; hay que decirlo explícitamente en la demo.

---

## Observaciones sobre el método

- **Hueco en la tabla de decisión:** `docs/ideacion.md` no indica qué hacer con una idea que falla V3/V4 y además puntúa < 3.8 (caso UC-01). Aquí se resolvió como «no demo»; conviene aclararlo en el embudo.
- **Umbral 3.8:** UC-02 lo alcanza justo; un punto de diferencia en cualquier criterio de 20 % lo cambia (±0.2). Los puntajes son sensibles al evaluador.
- **Sesgo conocido:** los puntajes de Técnica favorecen lo ya construido (Freelancer) frente a lo diseñado (UC-01, UC-02).
