# Evaluación de idea — UC-01b · Anticipos con liquidación

**Fecha:** 2026-11-28
**Método:** embudo de [`docs/ideacion.md`](../docs/ideacion.md).
**Fuentes:** [`docs/use-cases.md`](../docs/use-cases.md) (UC-01b), código en `main` (`62d8c42`), `docs/belo-api.md`, `ROADMAP.md`.
**Estado:** preliminar. Un solo evaluador (asistente de IA); no se ejecutó el agente contra Claude ni Belo. El equipo debe revisar y reasignar puntajes antes de decidir.

## Resultado

| Gates G1–G5 | Gates V1–V4 | Puntaje | Decisión |
|---|---|---|---|
| Pasan | **Pasan** (V3 confirmado por el equipo, ver §3) | **3.8 / 5.0** | **Candidata a segundo escenario de la demo.** Todavía no puede ser «Demo principal»: falta el paso 4 (prueba en vivo). |

## 1. La idea

Un agente que gira un anticipo por rol, recibe los gastos de la persona, separa los deducibles de los no deducibles, **liquida en las dos direcciones** con cálculo determinístico y paga lo que corresponde. Pide aprobación humana solo cuando el exceso supera la tolerancia o hay gastos no deducibles. Reformula UC-01: sin OCR ni WhatsApp, con gastos simulados como datos estructurados.

Fórmula (variables por rol: `anticipo_cop`, `comision_pct`, `base_minima_cop`):

```
saldo      = gastos_deducibles − anticipo
utilidad   = valor_venta − gastos_deducibles
comisión   = comision_pct × max(utilidad, base_minima)
giro_final = max(0, saldo + comisión)
```

## 2. Paso 1 · Compuerta obligatoria

| Gate | Veredicto | Evidencia |
|---|---|---|
| G1 Reglas claras | Sí | Anticipo, comisión y base mínima son variables por rol en YAML; faltan tolerancia y topes. |
| G2 Control humano | Sí | Una aprobación por liquidación cuando el exceso supera la tolerancia o hay no deducibles. |
| G3 Transparencia | Sí | Resumen con anticipo, gastos, saldo, comisión, giro y `tx_id`. Hoy el resumen depende solo del `SYSTEM_PROMPT` (ver `docs/audit-findings.md`). |
| G4 Entra en el reto | Sí | `transfer()` y la cuenta COLt (2.600.000) existen en el mock. |
| G5 No sale del reto | Sí | Gastos y personal simulados; ninguna operación sin límite. |

## 3. Paso 2 · Viabilidad

| Gate | Veredicto | Qué existe / qué falta |
|---|---|---|
| V1 Punta a punta | Sí | Solo si la demo muestra la liquidación con el anticipo ya girado: gastos → regla → aprobación → giro → explicación (5 pasos). |
| V2 Reutiliza el core | Sí | Core, motor de reglas y flujo de aprobación existen. Faltan 3 tools (`girar_anticipo`, `registrar_gastos`, `liquidar_anticipo`) y la sección de reglas por rol. |
| V3 Cabe en el plazo | Sí | Confirmado por el equipo el 2026-11-28: el plazo es hasta el 29-nov a mediodía, con 5 personas, unas 24 horas corridas. Mi estimación gruesa de tools, reglas y tests es del orden de medio día de una persona, así que cabe repartida. Las 24 horas incluyen descanso; el camino crítico es secuencial (contratos, tools, integración, ensayo). |
| V4 Sin integraciones frágiles | Sí | Sin OCR ni WhatsApp. El acceso al MCP real de Belo estaba pendiente; se usa el mock. |

## 4. Paso 3 · Puntaje

| Criterio (peso) | Pts | Justificación |
|---|---|---|
| Impacto (30 %) | 4 | Negocios con equipos de campo pagan dentro de reglas y con aprobación; encaja con «paga dentro de un presupuesto y pide aprobación». Usa moneda local (COLt). |
| Innovación (20 %) | 4 | Liquidación en ambos sentidos con cálculo determinístico; aprobación solo ante discrepancia real, no por cada operación. |
| Técnica (20 %) | 3 | Factible sobre el core, pero hoy no existe código específico. |
| Implementación (20 %) | 4 | Belo ya ofrece transferencias locales y `prepare_payment` encaja con la aprobación humana. |
| Presentación (10 %) | 4 | El ejemplo numérico se entiende en 30 segundos. |
| **Total ponderado** | **3.8** | `0.30·4 + 0.20·4 + 0.20·3 + 0.20·4 + 0.10·4` |

**Sensibilidad:** el total está justo en el umbral (3.8). Un punto menos en cualquier criterio del 20 % lo baja a 3.6. Con las tools construidas y probadas, Técnica sube a 4 y el total a 4.0.

## 5. Paso 4 · Prueba de demo (no probada)

Escenarios con las variables de ejemplo (`anticipo_cop` 1.000.000, `comision_pct` 10, `base_minima_cop` 100.000):

| Escenario | Gastos / venta | Resultado esperado | Aprobación |
|---|---|---|---|
| Con utilidad | 1.200.000 / 3.000.000 | Saldo +200.000, comisión 180.000, **giro 380.000** | Sí: exceso del 20 % sobre la tolerancia |
| Sin utilidad | 1.200.000 / 1.100.000 | Base mínima, comisión 10.000, **giro 210.000** | Sí: mismo exceso |
| Sobra anticipo | 800.000 / 3.000.000 | Saldo −200.000, comisión 220.000, **giro 20.000** | No |

Estado: no existe código; el paso 4 queda sin probar y por eso la decisión no puede ser «Demo principal».

## 6. Comparación con las otras ideas (preliminar)

| Idea | Puntaje | Decisión sugerida |
|---|---|---|
| UC-01b · Anticipos con liquidación | **3.8** | Candidata a demo; falta paso 4 |
| UC-02 · Agente tesorero | 3.8 | Por confirmar (V3); la ruta de pago a proveedores de API no está verificada |
| Freelancer (demo actual) | 3.6 | Ajustar |
| Agente de pagos a personal | 3.4 | Se integra en UC-01b, que lo absorbe |
| UC-01 original | 3.1 | No demo |

UC-01b y UC-02 empatan. Se desempata por el camino del dinero: UC-01b usa transferencias locales que Belo ofrece y el mock simula; UC-02 depende de pagar a un proveedor de API, algo que `use-cases.md` afirma pero nadie verificó.

## 7. Riesgos y pendientes

1. **Idempotencia.** El PR #8 (abierto, sin mergear) agrega el beneficiario a la clave y el modo `reference`. En `main` siguen vigentes los tres problemas. Faltan: usar `reference` en las tools de anticipo, detectar «misma referencia con otro monto» y el estado del anticipo (`EMITIDO` → `LIQUIDADO`). `execute_atomic` sigue sin deduplicar entre llamadas.
2. **Umbrales en USD.** El motor de reglas usa `approval_threshold_usd`; con montos en COP hay que definir umbrales en COP o convertir con el FX del mock.
3. **Reglas por definir:** tolerancia, topes por categoría y el tratamiento del saldo pendiente cuando la compensación supera la comisión.
4. **«Deducible».** En la demo significa categoría aprobada, soporte válido y dentro de tope. No modela reglas tributarias reales ni es asesoría fiscal.
5. **Cifra sin fuente.** «10M+ PYMEs latinoamericanas con equipos de campo» (`use-cases.md`).
6. **Resumen no garantizado.** G3 depende del prompt del sistema; no hay un resumen generado por código.

## 8. Decisión y siguientes pasos

**Candidata a segundo escenario de la demo.** V3 quedó confirmado (≈24 horas, 5 personas). Para ser demo falta:
1. Mergear el PR #8 o aplicar el arreglo de idempotencia.
2. Construir las 3 tools y la sección de reglas por rol.
3. Que el guion del paso 4 corra en vivo sin pasos manuales ocultos.

**Punto de control recomendado:** si a mitad del plazo las 3 tools no reproducen los tres escenarios del §5, UC-01b pasa a slide de «siguientes pasos» y la demo se queda en el flujo freelancer. Congelar el código unas horas antes de la entrega para dejar tiempo de ensayo.

## Limitaciones de esta evaluación

- Evaluador único y puntajes sensibles: el equipo debe contrastarlos.
- Los puntajes de Técnica favorecen lo ya construido sobre lo diseñado.
- La estimación de esfuerzo de V3 es gruesa y no considera la disponibilidad real del equipo.
