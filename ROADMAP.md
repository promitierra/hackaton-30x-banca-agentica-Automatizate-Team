# Roadmap — AutoPilot Financiero

<!-- Formato normativo: RFC 2119 (MUST/SHOULD/MAY) + Gherkin (GIVEN/WHEN/THEN) +
     SemVer para versionar el plan. `Specs/Tasks/Log` vive en odd/tasks/*.md, no aquí. -->

**Fecha:** 2026-11-27
**Versión del roadmap:** `v0.2.0`
**Estado:** en curso
**Responsable:** Luis Fernando Moreno Montoya (`@mmlufer`) — Tech Lead

## Recursos disponibles del hackathon

| Recurso | Tipo | Crédito | Uso estratégico |
|---|---|---|---|
| **Google Cloud (GCP)** | Cloud | USD 300 | Despliegue del agente en Cloud Run para la demo con URL real |
| **Lovable** | Frontend IA | Plan Pro 1 (100 créditos) | Generación de la UI de demo para H3 — Abdiel + Juan Guillermo |
| **Sol AI Plus** | Herramienta IA | 1 mes gratis | Apoyo en pitch y contenido |
| **Reto extra: Construye en Público** | Visibilidad | Puntos extra | Publicar progreso en redes — responsable: Abdil (`@northerjacobs`) |

> Redimir los beneficios en HackRadar antes del Demo Day (Nov 29).

## Alcance y relación con otros documentos

| Documento | Qué responde |
|---|---|
| `AGENTS.md` | cómo trabajar en el repo |
| `CONTRIBUTING.md` | cómo contribuir |
| `CHANGELOG.md` | qué cambió |
| `docs/architecture.md` | diagrama del Agent Farm y core determinístico |
| `docs/pitch.md` | pitch de 2 minutos para el Demo Day |

> Las tareas tácticas viven en `odd/tasks/` si se crean. Este roadmap no es el tracker.

## Definición de v1.0.0 — Demo Day ready

La versión `v1.0.0` está cerrada cuando:

1. La demo de 50 segundos corre sin errores en un entorno limpio con `python -m src.demo.cli`.
2. Los 4 escenarios del pitch (ingreso, pago auto, pago con aprobación, resumen) producen
   output en lenguaje natural claro.
3. El core determinístico (state machine + idempotencia) está integrado en todos los tools.
4. El repositorio tiene `AGENTS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `ROADMAP.md` y
   `docs/architecture.md` al día.
5. Los 5 integrantes están en `CODEOWNERS`.
6. La UI de Lovable (H3) está desplegada en GCP con URL accesible para el jurado.
7. Al menos una publicación en redes del reto "Construye en Público" enviada al grupo.

## Convención de versionado

| Versión | Significado | Etiqueta |
|---|---|---|
| `v0.0.0` | Roadmap definido, seed inicial | `roadmap-v0.0.0` |
| `v0.1.0` | MVP: agente único + mock Belo + 4 escenarios CLI | `roadmap-v0.1.0` |
| `v0.2.0` | Core determinístico + documentación de repo | `roadmap-v0.2.0` |
| `v0.3.0` | Frontend / UI visual para el pitch | `roadmap-v0.3.0` |
| `v1.0.0` | Demo Day: flujo completo verificado, equipo completo | `roadmap-v1.0.0` |

`MINOR` cierra un hito; `PATCH` corrige documentación; `MAJOR` exige todo cerrado.

## Orden de entrega

| Hito | Versión | Estado | Depende de |
|---|---|---|---|
| H1 · Seed + MVP agente | `v0.1.0` | ✅ cerrado 2026-11-27 | — |
| H2 · Core determinístico + docs | `v0.2.0` | ✅ cerrado 2026-11-27 | H1 |
| H3 · Frontend / UI pitch | `v0.3.0` | 🔄 en curso | H1 |
| H4 · Demo Day ready | `v1.0.0` | ⏳ pendiente | H2 + H3 |

## Regla de etiquetado

```bash
git tag -a roadmap-v0.2.0 -m "H2 cerrado: core determinístico + documentación repo"
git push origin roadmap-v0.2.0
```

---

## Hitos y requerimientos

### Requirement: MVP agente único con mock Belo

**ID:** H1
**Cierra:** `v0.1.0`
**Estado:** ✅ verificado 2026-11-27

El agente DEBE (MUST) recibir un mensaje en lenguaje natural y ejecutar el flujo financiero
correspondiente usando el mock de Belo, sin requerir credenciales reales.

#### Scenario: Ingreso y split automático

- **GIVEN** un freelancer que recibe 2 000 USDC de un cliente
- **WHEN** envía el mensaje "Recibí $2000 de Acme Corp"
- **THEN** el agente divide: 50 % operativo, 30 % ahorro, 20 % impuestos
- **AND** responde con resumen en lenguaje natural de cada movimiento

#### Scenario: Pago automático dentro del límite

- **GIVEN** una suscripción de Figma por $49 en la lista `auto_pay`
- **WHEN** el agente evalúa el pago
- **THEN** lo ejecuta sin pedir aprobación
- **AND** reporta "Pagué tu suscripción de Figma ($49)"

#### Scenario: Cobro inusual requiere aprobación

- **GIVEN** un cargo de $340 de un comercio desconocido
- **WHEN** el agente evalúa el pago (supera `approval_threshold_usd: 100`)
- **THEN** pausa y solicita aprobación humana antes de ejecutar
- **AND** ejecuta o cancela según la respuesta del usuario

---

### Requirement: Core financiero determinístico

**ID:** H2
**Cierra:** `v0.2.0`
**Estado:** ✅ verificado 2026-11-27

El core DEBE (MUST) ser 100 % determinístico: toda operación financiera DEBE pasar por
una máquina de estados explícita con transiciones válidas, clave de idempotencia y
rollback automático en caso de fallo.

#### Scenario: Rollback en split atómico

- **GIVEN** un ingreso siendo dividido en 3 pasos (operativo, ahorro, impuestos)
- **WHEN** el tercer paso falla
- **THEN** los dos primeros pasos son revertidos automáticamente
- **AND** la transacción queda en estado `rolled_back`

#### Scenario: Idempotencia en re-envío

- **GIVEN** el mismo ingreso enviado dos veces en menos de 60 segundos
- **WHEN** el agente procesa el segundo mensaje
- **THEN** retorna el resultado cacheado sin volver a ejecutar la operación

---

### Requirement: Frontend / UI para el pitch

**ID:** H3
**Cierra:** `v0.3.0`
**Estado:** 🔄 en curso — Abdiel Jahziel (`@jipimuga-arch`) + Juan Guillermo Ferrer (`@Juan-Guillermo-Ferrer1`)

**Herramienta:** [Lovable](https://lovable.dev) — Plan Pro 1 disponible (redimir en HackRadar).
Generar la UI desde una descripción en texto; conectar al mock de Belo vía la API existente.

El frontend DEBERÍA (SHOULD) mostrar visualmente los movimientos del agente en tiempo real
para que el jurado pueda seguir el flujo sin leer la CLI.

#### Scenario: Demo visual en vivo

- **GIVEN** la CLI corriendo en backend (FastAPI sobre `src/agent/agent.py`)
- **WHEN** el agente procesa un ingreso
- **THEN** la UI muestra el split con porcentajes y estados en tiempo real
- **AND** el botón de aprobación está activo cuando hay un cobro pendiente

#### Scenario: Despliegue en GCP

- **GIVEN** los créditos de Google Cloud (USD 300) disponibles en HackRadar
- **WHEN** H3 esté lista localmente
- **THEN** el backend se despliega en Cloud Run y la UI apunta a esa URL
- **AND** el jurado accede desde su navegador sin instalar nada

---

### Requirement: Construye en Público (reto extra)

**ID:** H3b
**Cierra:** paralelo a H3 y H4 — hasta Nov 29, 2026
**Responsable:** Abdil Jacob Hernandez (`@northerjacobs`) — Product / Marketing

Participar en el reto extra de visibilidad: publicar el progreso en redes y enviar las
publicaciones al grupo de WhatsApp de "Construye en Público".

#### Scenario: Primera publicación

- **GIVEN** que el repositorio ya tiene arquitectura, casos de uso y demo funcional
- **WHEN** Abdil publica una foto/video del equipo trabajando con contexto del reto
- **THEN** la publicación se envía al grupo del hackathon antes del Demo Day
- **AND** el equipo acumula puntos extra en la evaluación

> Material disponible ya documentado: `docs/architecture.md`, `docs/use-cases.md`,
> `docs/pitch.md`, demo de la CLI.

---

### Requirement: Demo Day ready — flujo completo

**ID:** H4
**Cierra:** `v1.0.0`
**Estado:** ⏳ pendiente — Demo Day Nov 29, 2026

La demo DEBE (MUST) correr en 50 segundos sin errores, cubriendo los 4 escenarios del
pitch, con el equipo completo en CODEOWNERS y la documentación al día.

## Bloqueos conocidos

| Bloqueo | Verificado | Acción |
|---|---|---|
| `.env.example` bloqueado por permisos de herramienta | 2026-11-27 | Crear manualmente: ver valores en README |
| Belotags pendientes: Abdiel, Abdil, Gandhi, Juan | 2026-11-27 | Registrar en HackRadar para acceso al MCP real |
| Frontend H3 sin arrancar | 2026-11-27 | Abdiel + Juan Guillermo: redimir Lovable en HackRadar y arrancar |
| Créditos GCP sin redimir | 2026-11-27 | Luis: redimir en HackRadar antes del despliegue H3 |
| Reto "Construye en Público" sin publicar | 2026-11-27 | Abdil: primera publicación hoy con material ya disponible |

## Trazabilidad con GitHub

- Milestones: no creados (hackathon corto, el roadmap es suficiente).
- El CHANGELOG registra el cierre de cada hito.
- Etiqueta `roadmap-vX.Y.Z` al cerrar cada hito.
