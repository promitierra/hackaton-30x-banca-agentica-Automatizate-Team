# UC-01b · Anticipos con liquidación — Especificaciones

**Status**: DRAFT — 2026-11-29 (PR #19). Código de T-01..T-06 en `feature/uc-01b-advances`, sin revisión del equipo; Belo real sin probar. Cambios respecto a la versión del 2026-11-28 en §1, §2, §3 y §6. Implementa los requisitos de [`uc-01b-requisitos.md`](../prd/uc-01b-requisitos.md) (incluye RF-02b/02c: enviar el anticipo abre el caso); D-01 a D-08 están decididas. Sincronizado el 2026-11-28 con D-07 (el anticipo siempre pide aprobación) y con el guion de demo del PRD §7. Entrega: 2026-11-29 5:00 PM.

Orden de lectura: esquemas → configuración → cálculo → estado e idempotencia → tools → aprobación → pruebas → tareas.

## 1. Esquemas (fuente de verdad)

Pydantic v2 en `src/advances/models.py`. Todo monto es `Decimal`; en JSON viaja como string.

```python
class Category(str, Enum):
    HOSPEDAJE = "hospedaje"; TRANSPORTE = "transporte"; ALIMENTACION = "alimentacion"

class AdvanceState(str, Enum):
    EMITIDO = "EMITIDO"; LIQUIDADO = "LIQUIDADO"

class Expense(BaseModel):
    expense_id: str
    category: str                 # texto libre; se valida contra Category al clasificar
    amount_cop: Decimal           # > 0
    merchant: str
    receipt_id: str | None        # None = sin soporte

class ClassifiedExpense(BaseModel):
    expense: Expense
    deductible: bool
    reason: str | None            # motivo cuando deductible=False

class Advance(BaseModel):
    """Caso. EMITIDO = abierto, pendiente por legalizar."""
    advance_id: str               # = tx_id del giro del anticipo
    trip_id: str
    person_id: str
    role: str
    amount_cop: Decimal
    state: AdvanceState
    opened_at: datetime
    closed_at: datetime | None = None
    settlement: "Settlement | None" = None
    approved_by: str | None = None
    approved_at: datetime | None = None
    pending_balance_cop: Decimal = Decimal(0)

class PendingCase(BaseModel):
    advance_id: str; trip_id: str; person_id: str
    amount_cop: Decimal
    days_open: int
    expenses_registered: int

class Settlement(BaseModel):
    advance_id: str
    sale_value_cop: Decimal
    deductible_total: Decimal
    non_deductible_total: Decimal
    saldo: Decimal                # deducibles − anticipo
    utilidad: Decimal             # venta − deducibles
    comision: Decimal
    giro_final: Decimal           # >= 0
    pending_balance_cop: Decimal  # >= 0
    needs_approval: bool
    approval_reasons: list[str]
```

En `src/belo/models.py`: `CopDestination(person_id, belotag)` es el destino de `transfer_cop` (el mock usa `person_id`; Belo real, `belotag`).

## 2. Configuración

Sección nueva en `config/rules.example.yaml` (y en `rules.yaml`). Nada de esto va en código.

```yaml
anticipos:
  tolerancia_pct: 5               # D-01 decidida
  umbral_giro_cop: 430000         # ≈ 100 USD; un giro final mayor siempre pide aprobación (RNF-08, en COP)
  cuenta_empresa: "local"         # cuenta de origen del anticipo (mock); en real, la cuenta conectada al MCP
  autorizados:                    # RF-02
    - person_id: "p-001"
      role: "vendedor"            # vendedor | usuario | conductor, según lo que cada integrante interprete
      belotag: "golavi5"          # destino del giro con Belo real
  roles:
    vendedor:
      anticipo_cop: 1000000
      comision_pct: 10
      base_minima_cop: 100000
  topes_categoria_cop:            # D-02: valores de ejemplo confirmados; se cambian solo aquí, sin tocar código
    hospedaje: 700000           # D-02 decía 600000; con 600/300/200k el vector de 1.200.000 era inalcanzable
    transporte: 300000
    alimentacion: 200000
```

Validación al cargar (esquema Pydantic): `umbral_giro_cop` obligatorio, `comision_pct` en 0–100, un tope por cada `Category`, montos ≥ 0, cada rol de `autorizados` existe en `roles`, cada persona tiene `belotag` y no hay belotags repetidos. Falla al arrancar, no en la primera liquidación.

## 3. Cálculo

Función pura `settle(advance, classified, sale_value, role_cfg, tolerancia_pct) -> Settlement` en `src/advances/calc.py`. Sin acceso a red ni a Belo.

```
deductible_total = Σ monto de gastos con deductible=True
saldo            = deductible_total − anticipo
utilidad         = venta − deductible_total
comision         = comision_pct/100 × max(utilidad, base_minima)
neto             = saldo + comision
giro_final       = max(0, neto)
pending_balance  = max(0, −neto)       # RF-08, solo se registra
```

- Redondeo: `ROUND_HALF_UP` al entero (COLt tiene 0 decimales). Confirmado el 2026-11-28.
- Clasificación (`classify`): no deducible si la categoría no está en `Category`, si `receipt_id` es `None`, si `amount_cop ≤ 0` o si la suma deducible de su categoría supera el tope; el motivo queda en `reason`. Con tope excedido, el gasto que cruza el tope se divide en dos entradas: la parte bajo el tope es deducible y el exceso no (mismo `expense_id`, montos parciales). Los montos ≤ 0 no suman a `non_deductible_total`.
- Aprobación: `needs_approval = True` si `saldo > 0` y `saldo / anticipo × 100 > tolerancia_pct`, si hay algún no deducible, si `pending_balance > 0` (D-07), o si `giro_final > umbral_giro_cop`. Con `anticipo = 0` y `saldo > 0` el exceso siempre supera la tolerancia. Cada causa se agrega a `approval_reasons`.
- Verificar los 3 casos de §7 sobre esta función; son el contrato.

## 4. Estado e idempotencia

Registro en `src/advances/store.py` (en memoria, dict por `advance_id`; sin persistencia en la demo).

| Transición | Condición | Clave de idempotencia |
|---|---|---|
| (nada) → `EMITIDO` | persona autorizada, monto = anticipo del rol y **aprobación humana** (D-07); el giro se ejecuta y **abre el caso** | `giro_anticipo:{trip_id}` |
| `EMITIDO` → `LIQUIDADO` | giro ejecutado o `giro_final = 0` | `liquidacion:{advance_id}` |

Reglas:
- Un viaje tiene un solo caso abierto (RF-02c): un segundo `girar_anticipo` con el mismo `trip_id` devuelve el caso original, sin movimiento.
- Si el giro del anticipo falla o la aprobación se rechaza, no se crea el caso (RF-02b); el rollback lo hace `TransactionManager`.
- Un `girar_anticipo` repetido mientras la aprobación está pendiente devuelve la misma solicitud pendiente, sin crear otra.
- Misma clave y mismo monto → devuelve la respuesta original, sin nuevo movimiento.
- Misma clave con otro monto → `ValueError("idempotency_conflict")`, sin movimiento.
- Liquidar un anticipo `LIQUIDADO` o inexistente → error, aunque la clave sea nueva.
- Las claves no incluyen tiempo; viven mientras viva el proceso.

No se modifica `src/core/idempotency.py` (su clave por minuto sirve para el flujo freelancer). Las tools de anticipo usan su propio almacén de claves de negocio; el giro sí pasa por `TransactionManager` para conservar estado y rollback. **(decidido, D-06)**

## 4b. Cuentas de origen y destino

Para las pruebas, cada integrante del equipo abre su cuenta en Belo e interpreta un rol (vendedor, usuario o conductor). El giro tiene dos modos con la misma interfaz:

| | Mock (demo sin credenciales) | Belo real |
|---|---|---|
| Origen | `cuenta_empresa` (cuenta `local`, COLt) | La cuenta conectada al MCP, con saldo en COLt |
| Destino | Cuenta por persona creada en el mock al primer giro, con id `persona:{person_id}` | `belotag` de la persona, vía transferencia `BELOTAG` en COLt (fee 0, sin mínimo) |
| Aprobación del giro | La del flujo propio (§6) | La del dueño de la cuenta de origen en la app de belo (`awaiting_approval`) |
| Giro final | Mismo destino que el anticipo | Mismo belotag |

- La clase de acceso a Belo (`MockBeloClient` hoy) debe exponer un único método `transfer_cop(destino, monto)` que cubra ambos modos; las tools no conocen la diferencia.
- Con Belo real, el giro es *preview → confirm* y se muestran destino, monto, comisión y vencimiento antes de confirmar.
- Se envían COLt, que tiene 0 decimales: el monto en COP es el monto en COLt (1:1).
- **Por verificar:** la cuenta conectada hoy no tiene saldo. Hay que fondearla en COLt (por ejemplo con un swap desde USDT) y confirmar con `preview_swap` que el par existe; no se probó.
- **Por resolver:** hoy solo `golavi5` y `mmlufer` tienen belotag. Los otros tres integrantes deben registrarse para participar en pruebas reales.

## 5. Tools del agente

Se agregan a `TOOL_DEFINITIONS` y a `AgentTools`. Montos como `string`, no `number`. Ninguna tool acepta montos calculados (`saldo`, `comision`, `giro_final`): los entrega el código.

| Tool | Entrada | Salida | Errores |
|---|---|---|---|
| `girar_anticipo` | `person_id`, `trip_id` | `status: pending_approval` con persona, rol, monto y regla aplicada; tras aprobar, `Advance` (`EMITIDO`) con `tx_id` del giro | no autorizado, rol sin config, rechazo o fallo del giro (sin caso) |
| `listar_pendientes` | `person_id?` | `list[PendingCase]` | — |
| `registrar_gastos` | `advance_id`, `expenses: list[Expense]` | `list[ClassifiedExpense]` + totales | anticipo no `EMITIDO`, gasto inválido (se marca, no falla) |
| `liquidar_anticipo` | `advance_id`, `sale_value_cop` | `Settlement` + `status` (`pending_approval` o `settled`); al cerrar, el caso pasa a `LIQUIDADO` | anticipo no `EMITIDO`, sin gastos registrados |

`girar_anticipo` no recibe el monto: sale de la config del rol (RF-02). Nunca ejecuta directo: valida reglas y deja el giro en espera de aprobación (D-07, §6). Con Belo real el giro es un preview → confirm (D-05).
`listar_pendientes` (RF-11) devuelve los casos `EMITIDO` con `days_open` calculado por código. `liquidar_anticipo` calcula y, según `needs_approval`:
- `False` → ejecuta el giro y pasa a `LIQUIDADO`.
- `True` → devuelve `status: pending_approval` y deja la liquidación en espera (§6).

Prerrequisito: un gasto registrado dos veces con el mismo `expense_id` se ignora la segunda vez.

## 6. Aprobación

Se reutiliza `request_human_approval` / `confirm_pending_approval` de `AgentTools`.

0. `girar_anticipo` **siempre** deja el giro pendiente y devuelve `pending_approval` con el motivo «anticipo de rol» (D-07). Aprobado → ejecuta el giro y abre el caso. Rechazado → sin caso ni movimiento.
1. `liquidar_anticipo` guarda el `Settlement` pendiente y devuelve `pending_approval` con `approval_reasons`.
2. La app (CLI de la demo) llama `confirm_pending_approval(approved, approver)` (el `approver` queda en `approved_by`/`approved_at`); el modelo no puede hacerlo (RNF-05).
3. Aprobado → ejecuta el giro, `LIQUIDADO`, registra aprobador y momento. Rechazado → sigue `EMITIDO`, sin movimiento.
Solo hay una operación pendiente de aprobación a la vez (swap, pago o anticipo): otra se rechaza hasta resolver la primera. Con una liquidación pendiente no se registran gastos ni se acepta otra liquidación distinta.
4. El criterio de aprobación de la liquidación es `tolerancia_pct`, la presencia de no deducibles, el saldo pendiente y `umbral_giro_cop`, no `approval_threshold_usd` (RNF-08). El resto de las tools conserva el umbral en USD.

Con Belo real manda la aprobación nativa de belo (el dueño de la cuenta de origen aprueba en la app) y no se pide una segunda (D-04). En la demo con mock se usa el flujo propio de arriba.

## 7. Vectores de prueba (contrato de `settle`)

Rol `vendedor`: anticipo 1.000.000, comisión 10 %, base mínima 100.000, tolerancia 5 %.

| Caso | Deducibles | Venta | Saldo | Utilidad | Comisión | Giro | Pendiente | Aprobación |
|---|---|---|---|---|---|---|---|---|
| Con utilidad | 1.200.000 | 3.000.000 | +200.000 | 1.800.000 | 180.000 | **380.000** | 0 | Sí (exceso 20 %) |
| Sin utilidad | 1.200.000 | 1.100.000 | +200.000 | −100.000 | 10.000 | **210.000** | 0 | Sí (exceso 20 %) |
| Sobra anticipo | 800.000 | 3.000.000 | −200.000 | 2.200.000 | 220.000 | **20.000** | 0 | No |
| Compensación mayor | 100.000 | 150.000 | −900.000 | 50.000 | 10.000 | **0** | 890.000 | Sí (saldo pendiente, D-07) |
| Con no deducible | 1.000.000 (+ 50.000 no ded.) | 3.000.000 | 0 | 2.000.000 | 200.000 | **200.000** | 0 | Sí (no deducible) |

Los 3 primeros son los de la evaluación; los 2 últimos son los límites que esa evaluación dejó sin cubrir.

## 8. Pruebas

En `tests/test_advances.py`, además de los de `tests/test_smoke.py`:
1. Vectores de §7 contra `settle` (parametrizado).
1b. Apertura del caso: `girar_anticipo` devuelve `pending_approval` y no mueve fondos hasta aprobar; rechazado no crea caso; giro aprobado y exitoso crea `Advance` `EMITIDO`; giro fallido no crea caso; persona no autorizada rechazada; segundo `girar_anticipo` del mismo viaje devuelve el caso original; `listar_pendientes` solo muestra casos `EMITIDO` y deja de mostrar el caso al liquidarse.
2. `classify`: sin soporte, categoría inválida, monto ≤ 0, tope excedido.
3. Idempotencia: reintento con mismo monto, mismo con otro monto, reintento tras más de 60 s (monkeypatch del reloj), 2ª liquidación.
4. Flujo de aprobación: aprobado, rechazado, el modelo no puede aprobar.
5. Integración: `liquidar_anticipo` vía `AgentTools.execute` sobre `MockBeloClient`, comprobando el saldo de la cuenta `local`.
6. Config: valor ausente o fuera de rango falla al cargar.

## 9. Demo

`python -m src.demo.cli` agrega un escenario que sigue el guion del PRD §7: pide aprobación y **envía el anticipo** (abre el caso), registra gastos, liquida el caso «con utilidad» con aprobación (giro 380.000), explica cada movimiento y muestra que un segundo envío del mismo viaje no mueve dinero. Los casos «sin utilidad» y «sobra anticipo» se muestran en vivo solo si hay tiempo; siempre quedan cubiertos por tests. Criterio: corre de principio a fin sin pasos manuales ocultos (RNF-07). Punto de control de la evaluación: si a mitad del plazo las 3 tools no reproducen esos casos, UC-01b pasa a slide de «siguientes pasos».

## 10. Tareas

| ID | Tarea | Depende de | Prueba |
|---|---|---|---|
| T-01 | `models.py` + carga y validación de la sección `anticipos` | — | §8.6 |
| T-02 | `classify` y `settle` (funciones puras) | T-01 | §8.1, §8.2 |
| T-03 | `store.py` con casos, estado y claves de negocio | T-01 | §8.1b, §8.3 |
| T-04 | Tools `girar_anticipo`, `registrar_gastos`, `liquidar_anticipo`, `listar_pendientes` | T-02, T-03 | §8.1b, §8.5 |
| T-05 | Aprobación del anticipo y de liquidaciones | T-04 | §8.1b, §8.4 |
| T-06 | Escenario en `src/demo/cli.py` y explicación de cada movimiento generada por código, incluidos rechazos y bloqueos (RF-09) | T-04, T-05 | §9 |

T-02 y T-03 son independientes y se pueden repartir. Las decisiones D-01 a D-08 están cerradas; no hay tareas de producto pendientes.

Responsables, horas e hitos: ver [`delegacion.md`](../delegacion.md).

## 11. Fuera de la especificación

Persistencia, cliente real de Belo (hoy no existe en `src/`), giro en vivo por belotag, cobro de saldos pendientes y reglas tributarias reales.
