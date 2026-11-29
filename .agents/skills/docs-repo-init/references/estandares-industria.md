# Estándares de industria por archivo

La skill prioriza estos estándares sobre los linajes locales. Un linaje observado se
respeta por compatibilidad, pero no se impone a un repo nuevo.

| Archivo | Estándar | Fuente | Qué exige |
|---|---|---|---|
| `AGENTS.md` | agents.md (Linux Foundation) | https://agents.md/ | Markdown puro, sin campos requeridos; secciones recomendadas; anidado gana el más cercano |
| `CHANGELOG.md` | Keep a Changelog 1.1.0 | https://keepachangelog.com/ | `Added/Changed/Deprecated/Removed/Fixed/Security`, lo más reciente arriba, fecha `YYYY-MM-DD` |
| Versiones | SemVer 2.0.0 | https://semver.org/ | `MAJOR.MINOR.PATCH`; ruptura, funcionalidad, corrección |
| Commits | Conventional Commits 1.0.0 | https://www.conventionalcommits.org/ | `tipo(alcance): resumen`; `feat`, `fix`, `docs`, etc. |
| Requerimientos | RFC 2119 | https://www.rfc-editor.org/rfc/rfc2119 | `MUST`, `SHOULD`, `MAY` (y su equivalente español) |
| Escenarios | Gherkin (Cucumber) | https://cucumber.io/docs/gherkin/ | `GIVEN / WHEN / THEN / AND` |
| ADR | Michael Nygard | https://adr.github.io/ | contexto, decisión, consecuencias |
| CODEOWNERS | GitHub | https://docs.github.com/ | revisión obligatoria por ruta |
| Markdown | CommonMark | https://commonmark.org/ | sintaxis estable y portable |

## AGENTS.md — lo que dice la spec

- **No hay campos requeridos.** Es Markdown estándar; cualquier heading sirve.
- Secciones populares: Project overview, Build and test commands, Code style guidelines,
  Testing instructions, Security considerations.
- En monorepo, se puede anidar un `AGENTS.md` por subproyecto; **el más cercano gana**.
- Es un formato abierto, steward por la Agentic AI Foundation (Linux Foundation).

**Consecuencia:** el frontmatter propietario (`type/title/version/status`) **no es parte del
estándar**. Se acepta como legado, pero no se recomienda para repos nuevos.

## CHANGELOG — lo que dice Keep a Changelog

- Un archivo por proyecto, orden cronológico inverso.
- Secciones por tipo de cambio, no por módulo.
- Cada versión con fecha `YYYY-MM-DD`.
- Enlaces a la comparación entre versiones cuando exista repositorio.
- El idioma no es parte del estándar; se respeta el del repo (español o inglés).

## ROADMAP — no hay estándar oficial

No existe un estándar de industria para `ROADMAP.md`. El formato verificable se compone de
estándares que sí existen:

- **RFC 2119** para la fuerza normativa de cada requerimiento.
- **Gherkin** para los escenarios de aceptación.
- **SemVer** para versionar el plan (`v0.0.0` → `v1.0.0`).

`P0–P3`, `Specs/Tasks/Log` y los roadmaps por fecha son convenciones locales, no estándares.

## Lo que no es estándar

- Frontmatter PMO en `AGENTS.md`.
- `CHANGELOG` por fecha sin SemVer.
- `P0–P3` como estructura de roadmap.
- `Specs/Tasks/Log` como si fuera ROADMAP (es tracker ODD).
- `Trigger:` en `AGENTS.md` (solo pertenece al frontmatter de una skill).
