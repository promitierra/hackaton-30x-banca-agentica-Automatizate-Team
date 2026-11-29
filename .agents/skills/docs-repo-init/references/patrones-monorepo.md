# Patrones de documentación observados en `example-monorepo`

Auditoría read-only de los repos y submódulos (2026-11-27). Este documento es evidencia,
no doctrina.

> **Estándar vs patrón.** La skill prioriza el **estándar de industria**
> (`references/estandares-industria.md`). Lo observado aquí se respeta por compatibilidad;
> cuando difiere del estándar, se marca como **legado** y se recomienda migrar.

## 1. `AGENTS.md`: dos linajes

### Linaje A — PMO/corporativo (frontmatter + emojis) — **legado**

> No cumple la spec `agents.md`: el frontmatter `type/title/version/status` no es parte del
> estándar. Se respeta por compatibilidad; no se usa en repos nuevos.

- Frontmatter YAML con `type, title, version, status, created, updated, audience,
  directorio, tags`: `8-AMDELCA/AGENTS.md:1-11`, `motor-licitaciones/AGENTS.md:1-14`,
  `plantilla-repositorio-agentico/AGENTS.md:1-11`.
- Orden: `Project Structure → Build/Lint/Test → Code Style → Git & Commit → Agent Workflows
  → Checklist → Quick Commands → References` (`8-AMDELCA/AGENTS.md:19,29,35,46,80,127,131,139,148,159`).
- Secciones con emoji (`## 📐`, `## 🛠️`). Congelado hacia 2026-07.

### Linaje B — reglas duras (vigente en 2026)

- Sin frontmatter, prosa española, orden:
  `# Título — <Repo>` → `## Propósito|Alcance` → `## Reglas duras` (numeradas) →
  `## Flujo de trabajo` → `## Skills del proyecto` → `## Referencias`.
- Evidencia: `finca-las-2-palmas/AGENTS.md:1,6,12,35,48,78` (5 secciones, ~85 líneas);
  `example-project-c/AGENTS.md:1,3,9,19,33,40,89`;
  `portfolio-design-systems/AGENTS.md:1,6,16,46,121,132,151,169,217,276,290,300,340,355,373,399`.
- Escala por repo, no por plantilla: 5 secciones (finca) → 9 (centro-datos) → 22
  (portfolio) → 15 (raíz del monorepo).

### Raíz del monorepo

Orden fijo de 15 `##`: `Project Overview → Repository Structure → Setup & Installation →
Build & Test Commands → Development Workflows → Code Style Guidelines → [ejemplo markdown] →
Testing Instructions → Security Considerations → Common Operations → Troubleshooting →
Autonomy Levels → Housekeeping Notes → References → Notes`
(`AGENTS.md:3,31,134,395,501,832,965,1029,1148,1312,1565,1909,2017,2030,2103`).

**Regla de detección:** si hay frontmatter `type/title/version/status` → linaje A; si no,
linaje B. No migrar por estilo.

## 2. `CHANGELOG.md`: tres variantes

| Variante | Evidencia | Rasgos |
|---|---|---|
| Keep a Changelog + SemVer, español | `example-project-c/CHANGELOG.md:1-32`, `example-project-d/CHANGELOG.md:1-31` | `## [No Publicado]` / `## [1.0.0] - 2025-09-09`; `### Agregado/Cambiado/Corregido/Eliminado/Seguridad`; enlace `keepachangelog.com/es/1.0.0` |
| Keep a Changelog, encabezados inglés | `portfolio-design-systems/CHANGELOG.md:3-45` | `### Added/Changed/Fixed`; `es-ES/1.1.0`; versiones 0.0.0→0.7.8 |
| Por fecha, sin SemVer | `empleados-digitales/CHANGELOG.md:1-20`, `CHANGELOG.md` raíz `:1-34` | `## 2026-10-30 — Alta del changelog`; prosa con motivo y criterio de uso. **Legado: no cumple Keep a Changelog.** |

Patrón transversal: encabezado de 3-6 líneas que declara **convención + alcance + idioma**;
entradas con **motivo**, no solo cambio; `## Referencias` al cierre.

## 3. `CONTRIBUTING.md`: dos flujos

- **Git canónico** (`CONTRIBUTING.md:55-109`): `main` como única fuente, naming
  `<tipo>/<descr>`, Conventional Commits obligatorio, merge explícito (`--no-ff` a
  integración, squash a `main`), SemVer por tipo.
  `8-AMDELCA/CONTRIBUTING.md:105-128` añade campos YAML obligatorios, estados
  (`borrador, revisión, producción`), kebab-case y prefijos numéricos.
- **Mínimo** (`example-project-c/CONTRIBUTING.md:3-27`): 7 pasos, `origin/master`,
  evidencia y nivel de confianza, validador obligatorio, CODEOWNERS, y el límite explícito:
  "la documentación no autoriza por sí sola una intervención en el servidor".

## 4. `ROADMAP.md`: dos especies, y `odd/tasks` aparte

### A) Roadmap de madurez con requerimientos normativos

`empleados-digitales/ROADMAP.md`:

1. `## Alcance y relación con otros documentos` (tabla documento→qué responde, `:11-16`).
2. `## Definición de v1.0.0` con criterio verbatim y cita `archivo:línea` (`:21`).
3. `## Convención de versionado` (`:26`).
4. `### Orden de entrega y mapa de versiones` (tabla hito→versión→depende, `:40-51`).
5. `### Regla de etiquetado` (`:56-75`).
6. `## Convención de requerimientos` (`:77-86`).
7. `## Trazabilidad con GitHub` (`:88-94`).
8. `## Bloqueos conocidos` con fecha de verificación (`:96-104`).
9. `## Hitos y requerimientos` (`:106+`) con:
   - `### Requirement: ...`
   - `**ID:** M1.1`, `**Cierra:** ...`
   - RFC 2119 bilingüe `DEBE (MUST)`
   - `#### Scenario:` + `GIVEN / WHEN / THEN / AND` (`:109-130`)
   - Una frase por línea (`:85`).

### B) Roadmap por versiones/sprints

- `motor-licitaciones/ROADMAP.md:3,8,75,86,97,108` (`Visión → v0.1.0 → v0.2.0 → v1.0.0 →
  Métricas`).
- `example-project-c/ROADMAP.md:6,18,37,120,146` (`Visión → Estado actual
  ✅🔄📋 → Sprints → Largo plazo → KPIs`).
- `plantilla-.../docs/estrategia/ROADMAP.md:9-533` (12 secciones + apéndices).

### C) `odd/tasks/*.md` — NO es ROADMAP

`odd/tasks/mapa-monorepo.md:7,15,17-29,31-37`:

- `## Specs` (`- **S1.**`).
- `## Tasks` (tabla `ID | S# | Tarea | Route | Estado`).
- `## Log` (`**L1**` verbatim en blockquote).

**Hallazgo negativo:** el esquema `P0–P3` no existe en `odd/tasks/` (grep sin
coincidencias). Si un roadmap lo usa, es una convención local, no el patrón del monorepo.

## 5. Convenciones comunes

- **Idioma:** prosa español (voseo en `finca:14`, `centro-datos:5`); identificadores,
  slugs y a veces encabezados de changelog en inglés; `aguas/AGENTS.md:8-11` declara la
  matriz explícita (conversación es-RP / código inglés / operaciones es-419).
- **Tablas** para stack, archivos clave, documento→responsabilidad, skills y versiones.
- **Frontmatter:** solo en el linaje A. `aguas/wiki/AGENTS.md:23-34` impone un esquema plano
  validado por script (el único contrato de frontmatter verificable).
- **"Trigger:"** solo en el frontmatter de skills (`pmo-engram-cloud/SKILL.md:3`); no aparece
  en ningún `AGENTS.md`.
- **Skills:** 6 secciones (`Activation Contract → Hard Rules → Decision Gates → Execution
  Steps → Output Contract → References`) (`pmo-engram-cloud/SKILL.md:9-95`).
- **Cierre por referencias:** casi todo `AGENTS.md` termina en `## References`/`##
  Referencias` con enlaces relativos.
- **Gobierno de datos:** "Bitwarden Secrets Manager es la fuente de verdad" repetido
  (`centro-datos:24`, `finca:19-20`, `motor-licitaciones:16-19`).

## 6. Plantilla canónica por capa

- **Raíz de monorepo:** `AGENTS.md` raíz (15 secciones).
- **Repos distribuibles:** `plantilla-Nuevo-Modulo-Frappe/_scaffold/` y
  `plantilla-repositorio-agentico/` (numeración `## 1..N`, bloques `---`).
- **Estado del arte real (2026):** linaje B (finca/centro-datos/portfolio), compacto, sin
  frontmatter, reglas duras numeradas, tabla de skills, referencias al cierre.
- **No usar como patrón:** `motor-licitaciones/frontend/AGENTS.md` (5 líneas, bloque
  autogenerado por framework).

## 7. Antipatrones observados

- `[Unreleased]` entre versiones publicadas (`portfolio-design-systems/CHANGELOG.md:125`):
  error de orden, no convención.
- Duplicar el mismo dato en `AGENTS.md`, `README.md` y `ROADMAP.md` con valores distintos.
- Usar `P0–P3` como si fuera el patrón del monorepo cuando no lo es.
- Poner `Trigger:` en `AGENTS.md` en lugar del frontmatter de una skill.
- Cerrar tareas sin evidencia y avanzar la versión del roadmap igual.
