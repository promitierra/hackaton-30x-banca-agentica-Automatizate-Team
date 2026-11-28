# Casos de uso — AutoPilot Financiero

> Ideas propuestas por **Gandhi Olavi Rojas** (Arquitecto de sistemas, Equipo Automatizate)
> durante el Hackathon 30X × Belo · Nov 27–29, 2026.

---

## UC-01 · Agente de anticipos y legalización de gastos para equipos móviles

### Problema

Una empresa con un equipo de ventas itinerante enfrenta dos fricciones financieras
recurrentes:

1. **Anticipos de viaje**: el vendedor necesita fondos antes de salir. Hoy el proceso
   es manual, lento y depende de que el aprobador esté disponible.
2. **Legalización de cuenta**: al regresar, el vendedor envía soportes de gasto (fotos
   de recibos, facturas) y alguien los revisa manualmente antes de cerrar el anticipo.

Resultado: demoras, errores de digitación, anticipos que quedan sin legalizar y gastos
no autorizados que se "cuelan" en la rendición.

### Solución con AutoPilot

Un agente con acceso a Belo MCP que opera dentro de límites estrictos definidos por la
empresa:

```
Vendedor solicita anticipo
        │
        ▼
Agente verifica: ¿está en la lista autorizada? ¿monto ≤ límite del rol?
        │ sí                        │ no
        ▼                           ▼
  Gira anticipo vía Belo      Escala al aprobador humano
  (stablecoin local)          (notificación + link de aprobación)
        │
        ▼
Vendedor realiza el viaje
        │
        ▼
Vendedor envía soportes por WhatsApp / chat
(fotos de recibos, facturas PDF)
        │
        ▼
Agente analiza soportes (MCP visión / OCR):
  ¿El total cuadra con el anticipo?
  ¿Los comercios son válidos?
  ¿Hay gastos fuera de categoría?
        │ todo OK                   │ hay discrepancia
        ▼                           ▼
  Legaliza automáticamente    Solicita aclaración al vendedor
  y cierra el anticipo        o escala al aprobador
        │
        ▼
Genera reporte: anticipo, gastos reales, diferencia, soportes adjuntos
```

### Controles críticos (no negociables)

| Control | Descripción |
|---|---|
| **Límite por rol** | Cada rol tiene un techo de anticipo (ej. vendedor junior: $200, senior: $500) |
| **Lista de autorizados** | Solo los empleados en la config pueden recibir fondos |
| **Categorías de gasto** | Solo se aceptan gastos en categorías aprobadas (hospedaje, transporte, alimentación) |
| **Tolerancia de diferencia** | Diferencias > X % (ej. 5 %) requieren aprobación humana antes de cerrar |
| **Idempotencia** | No puede girar el mismo anticipo dos veces para el mismo viaje |
| **Auditoría completa** | Cada transacción tiene `tx_id`, estado, soporte y aprobador registrados |

### Integración Belo

- Giro de anticipo: `transfer()` a la cuenta local del vendedor (COLt, ARGt, etc.)
- Análisis de soportes: MCP de visión o integración con Mindee/AWS Textract
- Cierre de anticipo: registro en el core determinístico como `CONFIRMED` con evidencia

### Valor para el jurado

- **Impacto**: 10M+ PYMEs latinoamericanas con equipos de campo
- **Innovación**: HITL solo cuando hay discrepancia real, no para cada transacción
- **Viabilidad**: Belo ya tiene transferencias locales; el agente es una capa delgada

---

## UC-01b · Anticipos con liquidación (reformulación de UC-01)

> Propuesta del 2026-11-28, **borrador preliminar**. Quita el OCR y el canal de chat de UC-01:
> los gastos entran como datos estructurados (simulados) y el agente cierra el ciclo
> liquidando en las dos direcciones. Los valores marcados «por definir» van en `config/rules.yaml`.

### Cómo funciona

1. Anticipo definido por rol (ej. 1.000.000 COP), girado con `transfer()` en COLt.
2. La persona presenta sus gastos. El agente separa **deducibles** (categoría aprobada, soporte
   válido, dentro de topes) de **no deducibles** (no se reembolsan).
3. El código, no el modelo, calcula la liquidación con `Decimal`.
4. Si el exceso sobre el anticipo supera la tolerancia, o hay gastos no deducibles, se pide
   **una** aprobación por liquidación. Si no, gira directo.
5. Resumen en lenguaje simple: anticipo, gastos, saldo, comisión, giro y `tx_id`.

### Fórmula

```
saldo      = gastos_deducibles − anticipo
utilidad   = valor_venta − gastos_deducibles
comisión   = comision_pct × max(utilidad, base_minima)
giro_final = max(0, saldo + comisión)
```

- Al vendedor siempre se le paga: `base_minima` garantiza una comisión aunque no haya utilidad.
- Si gastó menos que el anticipo, el saldo es negativo y se **compensa contra la comisión**.
- Si la compensación supera la comisión, el giro queda en 0 y la diferencia se registra como
  saldo pendiente sin cobrarla (propuesta, por confirmar).

Ejemplos en COP con `anticipo_cop` 1.000.000, `comision_pct` 10 y `base_minima_cop` 100.000:

| | Con utilidad | Sin utilidad | Sobra anticipo |
|---|---|---|---|
| Gastos deducibles | 1.200.000 | 1.200.000 | 800.000 |
| Valor de la venta | 3.000.000 | 1.100.000 | 3.000.000 |
| Saldo | +200.000 | +200.000 | −200.000 |
| Utilidad | 1.800.000 | −100.000 | 2.200.000 |
| Base de la comisión | 1.800.000 | 100.000 (mínima) | 2.200.000 |
| Comisión | 180.000 | 10.000 | 220.000 |
| **Giro final** | **380.000** | **210.000** | **20.000** |

### Variables configurables

El anticipo, la comisión y la base mínima son variables por rol, nunca valores fijos en código:

```yaml
anticipos:
  vendedor:
    anticipo_cop: 1000000
    comision_pct: 10
    base_minima_cop: 100000
```

### Por definir

- Tolerancia (ej. 5 %), topes por categoría y umbrales de aprobación en COP (hoy están en USD).
- Confirmar el tratamiento del saldo pendiente cuando la compensación supera la comisión.

### Idempotencia

- **Clave de negocio, sin tiempo:** `giro_anticipo:{viaje_id}` y `liquidacion:{anticipo_id}`.
  Misma clave y mismo monto devuelve la transacción original; misma clave con otro monto es un
  error explícito.
- **Estado del anticipo** (`EMITIDO` → `LIQUIDADO`) como segunda defensa: no se liquida dos veces
  aunque cambie la clave.
- **Estado de los tres problemas** (`src/core/idempotency.py`, `src/core/state_machine.py`):
  1. ~~La clave no incluía beneficiario~~: resuelto, `beneficiary` entra en la clave de ventana de
     un minuto (aplicado a `pay_merchant`).
  2. Pasado el minuto la clave cambia y un reintento paga otra vez: `make_idempotency_key(...,
     reference=...)` ya genera la clave permanente; falta que las tools de anticipo la usen.
  3. `execute_atomic` crea un cache nuevo en cada llamada, así que no deduplica entre llamadas:
     pendiente. Arreglarlo exige antes deduplicar `receive_income` completo, porque hoy acredita
     el ingreso antes de los splits.

### Alcance de la demo

Solo la liquidación, con el anticipo ya girado. Requiere 3 tools (`girar_anticipo`,
`registrar_gastos`, `liquidar_anticipo`), reglas por rol y el arreglo de idempotencia de arriba.
Evaluación preliminar en [ideacion.md](ideacion.md).

---

## UC-02 · Agente tesorero para granjas de agentes de IA

### Problema

En desarrollo de software con **Agent Farms** (orquestador + múltiples agentes
especializados), los tokens de API son el "combustible". Pueden agotarse a las 2 AM,
deteniendo un desarrollo delegado sin que haya un humano disponible para recargar.

Hoy la única solución es que el humano esté despierto o que la tarea falle y se
pierda el contexto acumulado.

### Solución con AutoPilot

Un **Agente Tesorero** (o el Orquestador con permisos de tesorería) que puede ejecutar
recargas de tokens de forma autónoma, dentro de un presupuesto y una política definidos:

```
Monitor detecta: balance de tokens < umbral crítico
        │
        ▼
Agente Tesorero evalúa:
  ¿La recarga cae dentro del presupuesto mensual restante?
  ¿El gasto acumulado de hoy no supera el límite diario?
  ¿El proveedor (Anthropic / OpenAI / etc.) está en la whitelist?
        │ todo dentro de límites    │ supera algún límite
        ▼                           ▼
  Ejecuta recarga vía Belo      Pausa el farm y notifica
  (USDC → pago API)             al humano con resumen de gasto
        │
        ▼
Registra en historial financiero verificable:
  timestamp, proveedor, monto, balance anterior y nuevo,
  tarea que estaba corriendo, agente que solicitó la recarga
        │
        ▼
Farm reanuda sin intervención humana
```

### Controles críticos (no negociables)

| Control | Descripción |
|---|---|
| **Presupuesto mensual** | El farm no puede gastar más de $X/mes en tokens, configurable |
| **Límite diario** | Techo de gasto por día para detectar loops o uso anómalo |
| **Whitelist de proveedores** | Solo se puede pagar a proveedores pre-aprobados (Anthropic, Groq, etc.) |
| **Monto máximo por recarga** | Cada recarga individual no supera $Y sin aprobación humana |
| **Historial verificable** | Toda recarga tiene `tx_id`, contexto de tarea, agente solicitante y timestamp |
| **Alerta de anomalía** | Si se hacen > N recargas en < M horas, el Shadow Agent lo marca y notifica |

### Arquitectura dentro del Agent Farm

```
┌──────────────────────────────────────────┐
│           ORCHESTRATOR AGENT             │
│  Detecta tokens bajos → delega al        │
│  Treasury Agent con contexto de tarea    │
└──────────────────┬───────────────────────┘
                   │
┌──────────────────▼───────────────────────┐
│           TREASURY AGENT                 │
│  Evalúa presupuesto, límites y           │
│  whitelist → ejecuta o escala            │
└──────────────────┬───────────────────────┘
                   │
┌──────────────────▼───────────────────────┐
│      DETERMINISTIC FINANCIAL CORE        │
│  State machine · Idempotencia · Audit    │
└──────────────────┬───────────────────────┘
                   │
┌──────────────────▼───────────────────────┐
│           BELO MCP / API                 │
│  Pago USDC → proveedor de API            │
└──────────────────────────────────────────┘
```

### Por qué esto es innovador

Este caso de uso convierte la **meta-problema del hackathon en un producto**: la granja
de agentes que construimos para AutoPilot Financiero PUEDE autopagarse para seguir
corriendo. Es el agente que se financia a sí mismo, con controles y auditoría total.

Cita del pitch: *"El agente que nunca duerme — y que tampoco se queda sin fondos."*

### Valor para el jurado

- **Impacto**: Todo equipo de desarrollo que usa Agent Farms (el mercado está creciendo
  exponencialmente en 2026)
- **Innovación**: Cierre del loop: el agente gestiona su propio ciclo de vida económico
- **Viabilidad**: Belo ya procesa pagos USDC; Anthropic acepta pagos por API

---

## Notas de implementación para el Demo Day

Ambos casos comparten el mismo núcleo de AutoPilot Financiero:

| Componente | UC-01 Anticipos | UC-02 Tesorero |
|---|---|---|
| Core determinístico | ✅ mismo `TransactionManager` | ✅ mismo `TransactionManager` |
| Reglas YAML | Límites por rol/empleado | Presupuesto mensual/diario/por recarga |
| HITL | Cuando soporte no cuadra | Cuando supera presupuesto |
| Shadow Agent | Detección de gastos fuera de categoría | Detección de loops de recarga |
| Belo MCP | `transfer()` a cuenta local | `pay_external()` a proveedor API |

La arquitectura del Agent Farm ya construida soporta ambos sin cambio de core.
Solo cambia la **configuración de reglas** y los **tools específicos del dominio**.
