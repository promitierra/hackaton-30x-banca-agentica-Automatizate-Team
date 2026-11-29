# Líneas rojas — Reto "Banca agéntica" (Belo × Hackathon 30X)

> **Propósito:** irradiar al equipo lo que NO podemos hacer si queremos ganar el reto. Este documento se consulta antes de cada commit, cada demo y cada presentación. Si se cruza alguna línea roja de "Descalificación directa", el proyecto no es admisible.

## Origen y referencias cruzadas

- **Fuente oficial:** https://hackradar.30x.com/recursos/banca-agentica — secciones 04 (Todo proyecto debe resolver), 05 (Qué entra y qué no), 06 (Entregable), 08 (Cómo se evalúa), 09 (Construye en Público).
- **README.md:** §Core Principles, §Demo Scenario, §Evaluation Alignment, #How to contribute (por rol).
- **ROADMAP.md:** #Definición de v1.0.0 (criterios de cierre), #Bloqueos conocidos (belotags, .env, frontend H3, GCP, Construye en Público).
- **AGENTS.md:** #Security considerations (secretos, approval_threshold_usd, TransactionManager, idempotencia), #Build and test commands.
- **docs/architecture.md:** arquitectura de dos capas (`belo-agent` + core determinístico).
- **docs/pitch.md:** pitch de 2 minutos para el Demo Day.

---

## 1. Líneas rojas — Descalificación directa (el reto dice "No entra")

| # | Línea roja | Fuente HackRadar | Qué implica para el equipo |
|---|---|---|---|
| 1 | **Agente que opere sin límites ni aprobación humana** | Sección 05: *"No entra: agentes que operen sin límites ni aprobación"* | Toda operación importante requiere `request_human_approval` antes de ejecutarse. Nunca mover dinero solo. |
| 2 | **Solución que dependa de datos reales de usuarios** | Sección 05: *"... ni soluciones que dependan de datos reales de usuarios"* | Demo solo con mock de Belo o datos simulados. Cero datos reales de clientes en código, logs, screenshots o video. |
| 3 | **No usar MCP/API de Belo ni datos simulados de Belo** | Sección 05: *"Entra: agentes que usen el MCP o la API de Belo, o datos simulados que imiten sus productos"* | El agente debe conectar al mock de Belo (demo) o al MCP real (si hay belotag habilitado). No inventar un banco paralelo. |

> **Regla de oro:** si se cruza cualquiera de estas tres, el proyecto queda fuera del reto "Banca agéntica".

---

## 2. Líneas rojas — Requisitos obligatorios ("Todo proyecto debe resolver")

| # | Línea roja | Fuente HackRadar | Qué implica para el equipo |
|---|---|---|---|
| 4 | **El usuario define reglas, límites y presupuesto** | Sección 04: *"Reglas claras: la persona define qué puede hacer el agente, con qué límites y con qué presupuesto"* | Todo umbral de aprobación, porcentaje de split y presupuesto debe venir de `config/rules.yaml` (o similar), nunca hardcodeado en el agente. |
| 5 | **Aprobación humana previa en operaciones importantes** | Sección 04: *"Control humano: las operaciones importantes las aprueba la persona antes de ejecutarse"* | Umbral por defecto $100 (ver `AGENTS.md` §Security considerations). Por encima, pausa y espera OK. |
| 6 | **Explicación en lenguaje simple de cada movimiento** | Sección 04: *"Transparencia: el agente explica en lenguaje simple qué hizo, por qué y con cuánta plata"* | Cada acción del agente debe devolver un resumen en español: qué hizo, por qué, con cuánto dinero. |

---

## 3. Líneas rojas — Entregables (si faltan, no presentamos)

| # | Línea roja | Fuente HackRadar | Qué implica para el equipo |
|---|---|---|---|
| 7 | **Sin demo punta a punta** | Sección 06: *"La demo muestra al agente ejecutando al menos una operación de punta a punta, con sus reglas y su explicación"* | La demo del 29/11 debe mostrar una operación completa (ingreso → split → pago con/sin aprobación → resumen), no solo diapositivas. |
| 8 | **Sin repositorio público** | Sección 06: *"Pitch, demo y repositorio público"* | El repo debe estar público y al día (README, ROADMAP, CHANGELOG, docs). |
| 9 | **Sin pitch** | Sección 06: idem | Pitch listo para el Demo Day (ver `docs/pitch.md`). |

---

## 4. Mapeo a criterios de evaluación (Sección 08)

| Criterio | Peso | Línea roja asociada | Riesgo si se incumple |
|---|---|---|---|
| Impacto en el reto | 30% | Líneas 1-6 | No resuelve el problema real que planteó Belo. |
| Innovación | 20% | Línea 3 | No usa MCP/API de Belo ni simula sus productos con intención. |
| Viabilidad técnica | 20% | Líneas 7-8 | La demo no funciona de punta a punta o el repo no está público. |
| Viabilidad de implementación | 20% | Líneas 4-5 | Belo no podría llevarlo a producto pronto (sin reglas ni aprobación). |
| Presentación | 10% | Línea 9 | El jurado no entiende el problema, la solución ni para quién es. |

---

## 5. Checklist del equipo — antes del Demo Day (29/11)

- [ ] Los 4 integrantes sin belotag (Abdiel, Abdil, Gandhi, Juan) registraron su belotag en HackRadar **hoy 27/11** (bloqueo conocido en `ROADMAP.md`).
- [ ] `.env` creado manualmente (`.env.example` bloqueado por permisos), sin secretos commiteados.
- [ ] Demo de 50 segundos ensayada desde `git clone` limpio, cubriendo los 4 escenarios del pitch.
- [ ] Frontend H3 (Lovable) desplegado en GCP con URL accesible para el jurado (créditos GCP redimidos).
- [ ] Al menos una publicación de "Construye en Público" enviada al grupo de WhatsApp del reto.
- [ ] `docs/pitch.md` actualizado y alineado con `README.md` y `docs/architecture.md`.
- [ ] Ningún secreto en código ni en archivos versionados (`AGENTS.md` §Security considerations).
- [ ] Tests en verde (`pytest tests/ -v`) y smoke test del core pasando.

---

## 6. Prioridad inmediata (hoy 27/11)

1. **Hoy:** registro de belotag de los 4 integrantes pendientes en HackRadar (acción inmediata del aviso oficial de Sandra).
2. **Hoy:** primera publicación de "Construye en Público" con material disponible (`docs/pitch.md`, `docs/architecture.md`).
3. **Mañana 28/11:** verificar acceso al MCP real de Belo; si no llega, la demo sigue en mock sin retrasarse.
4. **Antes del Demo Day:** demo de 50 segundos verde y ensayada.

---

## 7. Cómo usar este documento

- **Antes de escribir código:** verificar que la nueva funcionalidad no cruce las líneas 1-6.
- **Antes de hacer commit:** verificar que no haya secretos ni datos reales (líneas 2, 6 de AGENTS.md).
- **Antes de ensayar la demo:** verificar que cumpla la línea 7 (operación punta a punta con reglas y explicación).
- **En cada reunión del equipo:** revisar el checklist de la sección 5 y las prioridades de la sección 6.

---

*Equipo Automatizate — Hackathon 30X × Makers · Nov 27–29, 2026*  
*Última actualización: 2026-11-27 · Fuente: HackRadar "Reto Belo · Banca agéntica"*