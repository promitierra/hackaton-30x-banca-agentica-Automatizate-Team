# Delegación — UC-01b · Anticipos con liquidación

**Status**: DRAFT — 2026-11-28. Propuesta por confirmar con el equipo; nadie ha aceptado todavía su frente.
Tareas T-01 a T-06 y pruebas (§8.x) definidas en [`specs/uc-01b-especificaciones.md`](specs/uc-01b-especificaciones.md) §8 y §10; requisitos en [`prd/uc-01b-requisitos.md`](prd/uc-01b-requisitos.md).

Roles tomados de [`team.md`](team.md) (5 integrantes) y de `MVP_SPEC.md` §5, que suma a Julián y Martín en orquestación del agente; sus usuarios de GitHub no figuran en el repo. Entrega: 2026-11-29 5:00 PM.

| Frente | Responsable | Apoyo / revisa | Entregable | Listo a las |
|---|---|---|---|---|
| T-01 Esquemas y config `anticipos` | Gandhi (`golavi5`) | Luis | `src/advances/models.py`, sección en `rules.example.yaml`, test §8.6 | 9:00 AM |
| T-02 `classify` y `settle` | Julián | Luis | `src/advances/calc.py`, vectores de la spec §7 en verde | 11:00 AM |
| T-03 `store.py`, estado e idempotencia | Gandhi | Luis | Casos, claves de negocio, tests §8.1b y §8.3 | 11:00 AM |
| T-04 Tools del agente | Luis (`mmlufer`) | Martín | 4 tools en `AgentTools`, test §8.5 | 1:00 PM |
| T-05 Aprobación (anticipo y liquidación) y prompt del agente | Martín | Gandhi | Flujo `pending_approval`, test §8.4, `SYSTEM_PROMPT` que explica sin calcular | 1:00 PM |
| T-06 Escenario de demo y explicaciones (RF-09) | Juan (`Juan-Guillermo-Ferrer1`) | Julián | Guion del PRD §7 en `src/demo/cli.py`, textos de cada movimiento | 2:00 PM |
| Material visual del pitch | Abdiel (`jipimuga-arch`) | Abdil | Diagrama del flujo y lámina del ejemplo numérico (380.000) | 1:00 PM |
| Pitch, video y «Construye en Público» | Abdil (`northerjacobs`) | Luis | `docs/pitch.md` alineado a UC-01b, video de respaldo, publicación | 4:00 PM |
| Integración y entrega | Gandhi | Todos | `main` en verde, README/CHANGELOG, repo público | 4:30 PM |

**Hitos**
- **9:00 AM** — T-01 mergeado: desbloquea T-02 y T-03, que van en paralelo.
- **11:00 AM — punto de control:** si `settle` no reproduce los 3 primeros casos de la spec §7, UC-01b pasa a «siguientes pasos» y la demo queda en el flujo freelancer (spec §9).
- **2:00 PM — congelar código:** solo arreglos de la demo. Ensayo completo desde `git clone` limpio y grabación del video.
- **5:00 PM** — entrega.

**Reglas:** una rama y un PR por tarea (ver `CONTRIBUTING.md`), revisado por la persona de apoyo; T-06 puede empezar contra la interfaz de la spec §5 con datos fijos mientras T-04 termina. La prueba con Belo real es opcional y no bloquea ningún frente.
