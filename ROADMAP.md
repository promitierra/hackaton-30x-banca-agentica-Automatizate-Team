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
| `docs/architecture.md` | arquitectura de dos capas, límites conocidos y diseño objetivo |
| `belo-agent/README.md` | paquete de agente (harness + producto) y roles del Agent Farm |
| `docs/pitch.md` | pitch de 2 minutos para el Demo Day |

> Las tareas tácticas viven en `odd/tasks/` si se crean. Este roadmap no es el tracker.

## Definición de v1.0.0 — Demo Day ready

La versión `v1.0.0` está cerrada cuando:

1. La demo de 50 segundos corre sin errores en un entorno limpio con `python -m src.demo.cli`.
2. Los 4 escenarios del pitch (ingreso, pago auto, pago con aprobación, resumen) producen
   output en lenguaje natural claro.
3. El core determinístico (state machine + idempotencia) cubre `receive_income` y
   `pay_merchant`; integrar `swap_currency` sigue pendiente (issue #22).
4. El repositorio tiene `AGENTS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `ROADMAP.md` y
   `docs/architecture.md` al día.
5. Los 5 integrantes están en `CODEOWNERS`.
6. La UI del frontend (H3) está accesible para el jurado en URL pública (https://belo.stellel.com/) e integrada en main.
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
| H2 · Core determinístico + docs | `v0.2.0` | ⚠️ parcial (ver `docs/architecture.md#known-limits`, issue #22) | H1 |
| H3 · Frontend / UI pitch | `v0.3.0` | 🔄 en curso (desplegado en belo.stellel.com; ramas pendientes de merge) | H1 |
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
**Estado:** ⚠️ parcial — rollback de estado e idempotencia acotada (ver
`docs/architecture.md#known-limits` y issue #22)

El core DEBE (MUST) ser determinístico: toda operación financiera DEBE pasar por una
máquina de estados explícita con transiciones válidas, clave de idempotencia y rollback
de estado en caso de fallo. El rollback actual **no revierte saldos del mock**.

#### Scenario: Rollback en split atómico

- **GIVEN** un ingreso siendo dividido en 3 pasos (operativo, ahorro, impuestos)
- **WHEN** el tercer paso falla
- **THEN** los pasos ya confirmados quedan en estado `rolled_back`
- **AND** los saldos del mock **no** se revierten (limitación conocida, issue #22)

#### Scenario: Idempotencia en re-envío de pago

- **GIVEN** el mismo `pay_merchant` enviado dos veces en menos de 60 segundos
- **WHEN** el agente procesa el segundo mensaje
- **THEN** retorna el resultado cacheado sin volver a ejecutar la operación

> Los splits de `receive_income` usan `execute_atomic`, que crea un caché por llamada:
> no se deduplican entre llamadas (issue #22).

---

### Requirement: Frontend / UI para el pitch

**ID:** H3
**Cierra:** `v0.3.0`
**Estado:** 🔄 en curso — responsables: Abdiel Jahziel (`@jipimuga-arch`) + Juan Guillermo Ferrer (`@Stellel-One`); ver issue #1

**Dónde vive el trabajo actual:**
- Demo desplegada: https://belo.stellel.com/
- Código Frontend MVP (rama): `origin/feat/frontend-mvp` (`frontend/`)
- Sistema de diseño Belo (rama): `origin/feat/belo-design-system` (`frontend/design/`)
- Wireframes UI/UX en Figma: https://www.figma.com/design/Iwv9MoU3rkcXV2CDPelPfl/HKT?node-id=6-54&t=p1l4IyBIRipWa0tO-1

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
**Cierra:** paralelo a H3 y H4 — hasta martes 1 de diciembre de 2026
**Responsable:** Abdil Jacob Hernandez (`@northerjacobs`) — Product / Marketing
**WhatsApp del reto:** https://chat.whatsapp.com/BKx7TJUDTP4COlMh6KjCax

Este reto NO se elige: el proyecto compite en Banca agéntica y, además, si se publican
avances en redes y se mandan al grupo de WhatsApp, compite aquí también. Sin formulario.

#### Cómo participar

1. Unirse al grupo de WhatsApp del reto (link arriba).
2. Publicar en **LinkedIn, X, Instagram o TikTok** (cuenta personal o del equipo).
3. Etiquetar a **30X** y **@makers_fellowship** y usar **#Hackathon30X**.
4. Mandar el link de cada publicación al grupo — **lo que no llegue al grupo no cuenta**.
5. Publicar desde que arranca el hackathon hasta el martes 1 de diciembre.

#### Qué publicar (en este orden)

| # | Contenido | Material disponible |
|---|---|---|
| 1 | El problema y por qué nos importa | `docs/pitch.md` §Problema |
| 2 | Avances del sábado: arquitectura, lo que no funcionó y cómo lo resolvimos | `docs/architecture.md` + demo CLI |
| 3 | Lo que aprendimos con GCP / Lovable / Belo MCP | `docs/belo-api.md`, `docs/twin-stablecoins.md` |
| 4 | Demo final o video corto del agente en acción | Grabar `python -m src.demo.cli` |

#### Criterios de evaluación del reto

- **Constancia** a lo largo del fin de semana (varias publicaciones, no solo una).
- **Contenido que ayude a otros** a entender lo que se construye.
- **Creatividad en el formato** (video, carrusel, hilo).
- **Conversación generada** en la comunidad.

#### Scenario: Publicación de arranque (hoy)

- **GIVEN** que el repo ya tiene arquitectura documentada, casos de uso y demo funcional
- **WHEN** Abdil publica una primera foto/captura con el problema y el equipo
- **THEN** el link se envía al grupo de WhatsApp del reto hoy mismo
- **AND** el equipo queda activo en el reto desde el primer día

#### Scenario: Publicación del Demo Day

- **GIVEN** que H3 (frontend) y H4 (demo completa) están listos
- **WHEN** Abdil graba un video corto del agente procesando un ingreso y escalando aprobación
- **THEN** lo publica en redes con #Hackathon30X y @makers_fellowship
- **AND** lo manda al grupo antes del cierre del 1 de diciembre

> Material disponible ya documentado: `docs/architecture.md`, `docs/use-cases.md`,
> `docs/pitch.md`, `docs/belo-api.md`. Demo funcional: `python -m src.demo.cli`.

---

### Requirement: Demo Day ready — flujo completo

**ID:** H4
**Cierra:** `v1.0.0`
**Estado:** ⏳ pendiente — Demo Day Nov 29, 2026

La demo DEBE (MUST) correr en 50 segundos sin errores, cubriendo los 4 escenarios del
pitch, con el equipo completo en CODEOWNERS y la documentación al día.

## Avisos del canal oficial

> **2026-11-27 — Sandra (organización):** Belo confirmó 86 personas habilitadas en el MCP.
> Quedan 84 sin habilitar; les enviarán un correo con instrucciones. **El plazo del reto
> Banca agéntica se amplía** — esperaban que la mayoría tuviera acceso al MCP el 2026-11-28.
>
> **Acción para el equipo:** los integrantes sin belotag registrado
> (Abdiel, Abdil, Juan) deben revisar su correo o registrar el belotag en HackRadar.
>
> **Actualización 2026-11-29:** el acceso/adaptador al MCP real sigue pendiente; la demo
> corre con `MockBeloClient` (issue #25).

## Bloqueos conocidos

| Bloqueo | Verificado | Acción |
|---|---|---|
| `.env.example` bloqueado por permisos de herramienta | 2026-11-27 | Crear manualmente: ver valores en README |
| Belotags pendientes: Abdiel, Abdil, Juan | 2026-11-27 | ⚠️ Al 2026-11-29 siguen pendientes según issue #4; registrar en HackRadar |
| Acceso/adaptador MCP real pendiente | 2026-11-27 | Al 2026-11-29 sigue sin confirmarse; la demo usa mock (issue #25) |
| Frontend H3 pendiente de merge a main | 2026-11-29 | Demo activa en [belo.stellel.com](https://belo.stellel.com/), código en `feat/frontend-mvp` y `feat/belo-design-system`, wireframes en [Figma](https://www.figma.com/design/Iwv9MoU3rkcXV2CDPelPfl/HKT?node-id=6-54&t=p1l4IyBIRipWa0tO-1) (issue #1) |
| Créditos GCP sin redimir | 2026-11-27 | Luis: redimir en HackRadar antes del despliegue H3 |
| Reto "Construye en Público" sin publicar | 2026-11-27 | Al 2026-11-29 sin publicar; deadline 2026-12-01 (issue #2) |

## Trazabilidad con GitHub

- Milestones: no creados (hackathon corto, el roadmap es suficiente).
- El CHANGELOG registra el cierre de cada hito.
- Etiqueta `roadmap-vX.Y.Z` al cerrar cada hito.
