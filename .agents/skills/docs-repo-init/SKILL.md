---
name: docs-repo-init
description: "Trigger: crear, pulir, auditar o versionar la documentación de un repositorio — AGENTS.md, CHANGELOG.md, CONTRIBUTING.md, ROADMAP.md — alineada a estándares de industria (agents.md, Keep a Changelog, SemVer, Conventional Commits, RFC 2119, Gherkin) y a etiquetas roadmap-vX.Y.Z. Usar al inicializar un repo, cerrar un hito o preparar un release."
license: Apache-2.0
metadata:
  author: "mmlufer"
  version: "3.0"
---

## Activation Contract

Carga esta skill cuando el trabajo sea **documentación de repositorio**, no código: crear
o pulir `AGENTS.md`, `CHANGELOG.md`, `CONTRIBUTING.md` o `ROADMAP.md`; auditar coherencia
documental; versionar un roadmap con SemVer; o aplicar una etiqueta de roadmap.

No es para documentación de producto, specs de negocio, contratos legales, código ni CI.

## Hard Rules — estándares oficiales

- **`AGENTS.md` → spec `agents.md`** (Linux Foundation): Markdown puro, **sin frontmatter
  propietario**, cualquier heading. Secciones recomendadas: Project overview, Build/test
  commands, Code style, Testing, Security, PR instructions. En monorepo, `AGENTS.md` anidado
  y gana el más cercano.
- **`CHANGELOG.md` → Keep a Changelog 1.1.0 + SemVer 2.0.0**: `Added/Changed/Deprecated/
  Removed/Fixed/Security`, lo más reciente arriba, fecha `YYYY-MM-DD`.
- **`CONTRIBUTING.md` → GitHub + Conventional Commits 1.0.0**: ramas explícitas, commits
  `tipo(alcance): resumen`, PR con tests y evidencia. El flujo de ramas es práctica, no
  estándar: decláralo.
- **`ROADMAP.md` → RFC 2119 + Gherkin**: requerimientos con `DEBE (MUST)`, `DEBERÍA
  (SHOULD)`, `PUEDE (MAY)` y escenarios `GIVEN/WHEN/THEN`. No hay estándar oficial de
  ROADMAP; este es el formato normativo verificable. SemVer `v0.0.0` → `v1.0.0`.
- **`odd/tasks/*.md` → convención ODD** (`Specs/Tasks/Log`): es tracker, no estándar de
  industria ni ROADMAP.
- **ADR → Michael Nygard** (`adr.github.io`); **CODEOWNERS → GitHub**; **Markdown →
  CommonMark**.
- **Etiqueta:** `roadmap-vX.Y.Z`; no reemplaza la del software.
- **Linaje legado:** frontmatter PMO, CHANGELOG por fecha o `P0–P3` se respetan solo por
  compatibilidad; se recomienda migrar al estándar. No se imponen a un repo nuevo.
- **Cero secretos.** Bitwarden/Dokploy como fuente de verdad; nombres, no valores.

## Decision Gates

| Situación | Acción |
|---|---|
| Repo nuevo | Aplicar el estándar, no el legado |
| `AGENTS.md` con frontmatter `type/title/version/status` | Legado PMO: respetar, recomendar migrar a `agents.md` |
| `CHANGELOG` con `### Agregado`/`### Added` | Keep a Changelog: respetar idioma, mantener formato |
| `CHANGELOG` por fecha | Legado: respetar, recomendar Keep a Changelog |
| `ROADMAP` con `P0–P3` | Convención local: respetar, pero migrar a `Requirement`/RFC 2119/Gherkin |
| Cierre de hito | `odd/tasks` si existe; si no, `ROADMAP` con `Requirement` |
| Falta evidencia | `pendiente`/`parcial`; no cerrar |

## Execution Steps (ODD)

1. **Authorize.** ¿Escritura o auditoría? Auditoría = read-only.
2. **Explore.** Leé `AGENTS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `ROADMAP.md` y
   `odd/tasks/`. Detectá estándar vs legado.
3. **Resolve/Classify.** Elegí la plantilla estándar por capa (raíz, submódulo, servicio,
   plantilla distribuible). No inventes convenciones.
4. **Track (si es grande).** `odd/tasks/<feature>.md` con `Specs/Tasks/Log`; el ROADMAP no
   es el tracker.
5. **Implement.** Editá con `assets/*.template.md`; una sola fuente por dato; CHANGELOG con
   motivo, no solo cambio.
6. **Close.** Reconciliá, verificá versión y CHANGELOG, etiquetá `roadmap-vX.Y.Z`, reportá.

## Output Contract

Reportá: estándar o legado detectado, archivos tocados, versión anterior y nueva, hito
cerrado, etiqueta aplicada, evidencia y pendientes. Si no etiquetaste, decí por qué.

## References

- `references/estandares-industria.md` — fuentes y alcance de cada estándar.
- `references/patrones-monorepo.md` — patrón observado vs estándar; legado.
- `references/semver-roadmaps.md` — versionado y etiquetas.
- `references/checklist-documentacion.md` — responsabilidad de cada archivo.
- `assets/AGENTS.template.md`, `assets/CHANGELOG.template.md`,
  `assets/CONTRIBUTING.template.md`, `assets/ROADMAP.template.md` — plantillas estándar.
- `assets/AGENTS-legacy-frontmatter.template.md` — legado, solo para repos que ya usan
  frontmatter PMO.
