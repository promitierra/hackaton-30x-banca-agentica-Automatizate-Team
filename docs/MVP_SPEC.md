# MVP Spec — Copiloto Bancario Agnóstico ("Explica antes de pagar")

> **Estado:** Acordado para cierre de Hackathon 30X — Reto *Banca agéntica* (Belo × 30X)  
> **Fecha límite de entrega:** Mañana **5:00 PM**  
> **Referencias:** [`docs/prd/mvp-copiloto-bancario.md`](prd/mvp-copiloto-bancario.md) · [`docs/red-lines-reto.md`](red-lines-reto.md) · [`docs/architecture.md`](architecture.md) · [`docs/belo-api.md`](belo-api.md) · [`config/policies.example.yaml`](../config/policies.example.yaml)

El equipo ya cuenta con los insumos clave para competir por el reto: **MCP de Belo probado con respuestas reales** (ver PR #9 `src/belo/models.py` y `src/belo/mock.py`), `belotags` activos, mockups base y plazo ampliado hasta mañana a las **5:00 PM**. Para evitar fragmentar esfuerzos entre enfoques paralelos, este documento fija un único alcance de MVP que unifica la arquitectura **agnóstica y determinística** con el diferencial de **transparencia previa al pago**.

---

## 1. Síntesis de posturas y restricciones del reto

El punto de partida obligado son las reglas oficiales de **Hackatón 30X (Reto Banca Agéntica)** (ver [`docs/red-lines-reto.md`](red-lines-reto.md)) y las capacidades reales validadas del MCP de Belo:

- **Requisitos obligatorios:** Usar el MCP de Belo (o su mock homologado) para operar transacciones reales (pagar, ahorrar o invertir) bajo tres pilares no negociables:
  1. **Reglas claras** (límites, políticas y presupuesto declarativos).
  2. **Control humano** (aprobación explícita antes de ejecutar operaciones relevantes).
  3. **Transparencia y trazabilidad** (explicación en lenguaje simple + auditoría).
- **Líneas rojas:** Quedan fuera agentes que operen sin límites ni aprobación humana, el uso de datos reales de usuarios en código/logs/demo, y funcionalidades que el MCP de Belo no soporta hoy (como pago directo de servicios públicos o débito de suscripciones por tarjeta tradicional).
- **Convergencia del equipo:**
  - **Arquitectura (Gandhi):** Agente de producto `belo-agent` (paquete Pi con contratos Markdown portables a Claude, Codex, OpenCode y Pi) sobre un diseño agnóstico. Hoy corre sobre `MockBeloClient`; el adaptador al MCP real es el siguiente paso (issue #25). Core determinístico, reglas en YAML, auditoría e **idempotencia** acotada (ver límites en `architecture.md`).
  - **Diferencial de producto (Luis Fernando):** Resolver dolores reales documentados de usuarios fintech (bloqueos sin explicación, comisiones ocultas, tasas opacas) bajo la premisa *"No vendemos un agente que paga, vendemos un agente que explica antes de pagar"*, incorporando **voz vía Sol** para accesibilidad e inclusión.
  - **Casos de uso (equipo de producto/agentes — Julián, Martín y Juan):** Reglas definidas por el usuario para transferencias controladas, ahorro/compra condicional por precio del dólar y alertas preventivas antes de mover dinero.

---

## 2. Propuesta de MVP: Copiloto Bancario Agnóstico ("Explica antes de pagar")

Un **agente financiero agnóstico con arnés determinístico** que se conecta al MCP de Belo para ejecutar transferencias y compras/ahorro de dólar digital, pero que **antes de tocar un centavo** audita la operación, traduce riesgos, comisiones y tasas en lenguaje claro (texto o voz) y exige aprobación humana según políticas configurables en YAML.

### Arquitectura mínima viable (4 capas)

```text
[1. Interfaz Conversacional + Panel de Aprobación + Voz (Sol)]
                          │
                          ▼
[2. Orquestador Agéntico (LLM) — "Explica antes de pagar"]
                          │  (nunca mueve fondos directamente)
                          ▼
[3. Arnés y Core Determinístico — policies.yaml + State Machine + Idempotencia + Auditoría]
                          │
                          ▼
[4. Adaptador Bancario Agnóstico — Interfaz genérica → MCP de Belo / Mock]
```

1. **Interfaz Conversacional + Panel de Aprobación (Frontend):**
   - Chat de texto + botón de voz (**Sol** para demo de inclusión en español latino/quechua).
   - Tarjeta visual determinística *"Explica antes de pagar"* donde el usuario ve el desglose exacto (monto, destinatario, comisión/red, tasa, regla aplicada) y pulsa **Aprobar / Rechazar**.
   - Vista del log de auditoría en vivo.
2. **Orquestador Agéntico (LLM):**
   - Interpreta la intención del usuario en lenguaje natural (p. ej. *"Envíale 10 USD a @belotag"* o *"Cómprame 20 dólares si baja de X"*).
   - Consulta saldos, redes/comisiones y reglas, y explica en lenguaje humano costos, riesgos o motivos de bloqueo.
   - **Restricción crítica:** nunca ejecuta movimientos de dinero directamente sin pasar por el core determinístico.
3. **Arnés y Core Determinístico (Reglas en YAML):**
   - Motor de código puro (sin alucinaciones de IA), apoyado en `src/core/state_machine.py`, `src/core/idempotency.py` y `config/policies.example.yaml`:
     - **Políticas y límites (`policies.yaml`):** monto máximo autónomo, umbral que exige aprobación humana, tope diario y lista blanca de destinatarios (`belotag`). *Diseño objetivo: `config/policies.example.yaml` todavía no lo carga ningún código (issue #24).*
     - **Idempotencia:** llave SHA-256 por minuto en `pay_merchant`; `execute_atomic` aún usa un caché por llamada, así que los splits de ingreso no se deduplican entre llamadas (issue #22).
     - **Chequeo preventivo ("Anti-dolores"):** verifica saldo disponible vs. pendiente, consulta comisiones/mínimos por red antes de confirmar y bloquea operaciones fuera de política con explicación clara.
     - **Log de Auditoría:** registro inmutable de *qué se pidió, qué regla aplicó, quién aprobó y el ID de respuesta del MCP*.
4. **Adaptador Bancario Agnóstico (Capa MCP):**
   - Interfaz genérica (`consultar_saldo`, `consultar_redes_y_comisiones`, `cotizar`, `transferir`) cuya implementación actual apunta al **MCP de Belo** (con fallback a `src/belo/mock.py` cuando no hay credenciales).
   - Mapeo explícito con las herramientas reales del MCP de Belo ya validadas en PR #9 (`src/belo/models.py`):

| Operación agnóstica | Herramienta MCP Belo (real / doc) | Uso en el MVP |
| --- | --- | --- |
| `consultar_saldo` | `belo_get_balances` | Verificar saldo disponible, rendimientos (`yield`) y evitar sobregiros antes de proponer un pago. |
| `consultar_redes_y_comisiones` | `belo_get_transfer_networks` | Mostrar comisiones (`fee`), mínimos/máximos y red óptima (p. ej. `BELOTAG` con fee `0` vs. redes crypto) en la tarjeta *"Explica antes de pagar"*. |
| `consultar_direccion_deposito` | `belo_get_deposit_addresses` | Consultar direcciones de fondeo por moneda/red si el usuario necesita recibir fondos. |
| `cotizar` | `belo_preview_swap` (cotización con `expiresAt`) | Evaluar regla condicional de compra/ahorro de dólar digital y mostrar tasa antes de aprobar. |
| `convertir` | `belo_preview_swap` → `belo_confirm_swap` | Ejecutar la conversión solo tras aprobación humana de esa cotización exacta. |
| `transferir` | `belo_preview_transfer` → `belo_confirm_transfer` (HITL nativo: `awaiting_approval` hasta que la persona aprueba en la app de Belo) | Cotizar y ejecutar transferencia controlada entre `belotags` del equipo (`addressType: BELOTAG`) tras aprobación humana. |
| `consultar_historial` | `belo_list_transactions` / `belo_get_transaction` | Trazabilidad, reconciliación con el log de auditoría y sondeo del estado final (`pending` → `success`/`failed`). |

> Catálogo completo, parámetros y reglas del servidor en [`belo-mcp-tools.md`](belo-mcp-tools.md). Los montos viajan como string decimal. La idempotencia del core (SHA-256) es una capa previa y distinta de la del servidor Belo, que deriva su propia llave del `transactionId`.

> Cambiar de banco en el futuro solo requiere implementar otro adaptador MCP detrás de esta interfaz, sin tocar ni el orquestador ni el core determinístico.

---

## 3. Alcance cerrado para mañana a las 5:00 PM

Para entregar una demo real, estable y sin romperse a última hora, este es el corte obligatorio:

| Categoría | ENTRA en el MVP (Prioridad 1) | QUEDA FUERA (Roadmap / Pitch) |
| --- | --- | --- |
| **Operaciones Belo** | Consulta de saldo/estado, consulta de redes/comisiones y transferencia real entre `belotags` del equipo vía MCP (con fallback al mock). | Pago de servicios públicos, gestión directa de tarjetas o cancelación real de suscripciones SaaS. |
| **Automatización** | 1 regla condicional simple (alerta/ejecución de ahorro o compra al cumplirse umbral de precio + aprobación previa). | Trading complejo multi-cripto o protocolo UTCP completo en producción. |
| **Control y Seguridad** | Archivo `policies.yaml` editable (ver `config/policies.example.yaml`), idempotencia, confirmación humana obligatoria sobre umbral y log de auditoría visible. | OCR de facturas/recibos, integración con WhatsApp y biometría nativa. |
| **Experiencia / Voz** | Tarjeta *"Explica antes de pagar"* (desglose claro + botón Aprobar/Rechazar) y entrada/salida por voz con **Sol** en 1 flujo clave. | Soporte masivo de 20 guiones predictivos o visión computacional sobre pantalla. |

---

## 4. Guion recomendado para el Demo Day (3 minutos)

El valor del arnés se demuestra mejor probando **el éxito, el límite y la protección** en vivo:

1. **Caso 1 — Transacción controlada con explicación previa (Camino feliz):**
   - El usuario habla por voz (vía **Sol**) pidiendo enviar un monto pequeño a un `belotag` del equipo.
   - El agente consulta saldo y comisiones en el MCP de Belo (`belo_get_balances` + `belo_get_transfer_networks`), muestra la tarjeta *"Explica antes de pagar"* con desglose claro (monto, destinatario, fee `$0` por `BELOTAG`, regla aplicada) y ejecuta la transferencia real tras la aprobación.
2. **Caso 2 — El Arnés detiene el riesgo (Límite + Human-in-the-loop + Idempotencia):**
   - El usuario pide transferir un monto que supera el límite definido en `policies.yaml` (o intenta enviar dos veces el mismo `pay_merchant` dentro de la ventana de idempotencia).
   - El core determinístico frena la ejecución, activa la protección de **idempotencia** de `pay_merchant` o exige escalamiento/aprobación manual explícita, explicando en lenguaje claro *por qué* no movió el dinero. El loader de `policies.yaml` y la idempotencia de los splits siguen pendientes (issues #24 y #22).
3. **Caso 3 — Trazabilidad y visión agnóstica:**
   - Se muestra el registro de auditoría generado (solicitud, regla evaluada, aprobación y `tx_id`/respuesta del MCP).
   - Se cierra destacando que el mismo core determinístico puede conectarse a cualquier banco tradicional que exponga un MCP en el futuro.

---

## 5. Reparto sugerido de tareas hasta las 5:00 PM

| Frente | Responsable sugerido | Entregable concreto |
| --- | --- | --- |
| **Core Determinístico + MCP Belo** | Gandhi (`@golavi5`) | Mantener `main` integrado, exponer el adaptador agnóstico sobre el MCP de Belo, integrar `policies.yaml`, idempotencia y log de auditoría. |
| **Orquestación Agente + Regla de Precio** | Julián / Martín *(por confirmar; no figuran en `team.md` ni CODEOWNERS, issue #26)* | Conectar el LLM al core determinístico con el prompt de *"explica antes de pagar"* y el flujo de regla condicional/alertas definida por el usuario. |
| **UI + Integración de Voz (Sol)** | Juan (`@Juan-Guillermo-Ferrer1`) / Abdiel (`@jipimuga-arch`) / Frontend | Montar el mockup de Figma en web con chat, tarjeta de aprobación humana, vista de auditoría y botón de voz conectado al backend de Sol (`src/api/main.py`, ver [`sol-integration.md`](sol-integration.md)); la clave nunca va al navegador. |
| **Pitch, Demo y "Construye en Público"** | Luis Fernando (`@mmlufer`) / Abdil (`@northerjacobs`) / PMO | Preparar el storytelling con los dolores reales investigados, grabar respaldo del demo y cubrir las publicaciones del reto extra (*Construye en Público* en el grupo de WhatsApp). |

---

## 6. Checklist previo a la entrega (5:00 PM)

- [ ] `config/policies.yaml` configurado localmente a partir de [`config/policies.example.yaml`](../config/policies.example.yaml) (sin subir datos reales ni secretos al repo).
- [ ] Adaptador agnóstico probado contra MCP real de Belo y contra `MockBeloClient` (issue #25).
- [ ] Flujo de voz (Sol) + tarjeta *"Explica antes de pagar"* + botón Aprobar/Rechazar validado punta a punta.
- [ ] Caso de bloqueo por límite e idempotencia verificado con mensaje explicativo y entrada en el log de auditoría.
- [ ] Video respaldo de 3 minutos grabado y publicación de *Construye en Público* enviada al grupo de WhatsApp del reto.
- [ ] `pytest tests/ -v` y smoke test en verde en `main`.
