# Checklist de documentación por archivo

> **Estándar primero.** Cada archivo sigue el estándar de `references/estandares-industria.md`.
> Un linaje observado se respeta por compatibilidad; si difiere del estándar, es **legado** y
> se recomienda migrar.

Cada archivo tiene una responsabilidad distinta. El error más común es duplicar contenido
entre ellos y dejar dos verdades que se contradicen.

## CHANGELOG.md

**Responsabilidad:** qué cambió, cuándo y en qué versión. Es historia, no plan.

- Formato Keep a Changelog + SemVer.
- Entradas por versión, con fecha `YYYY-MM-DD`.
- Secciones: `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`.
- Lo más reciente arriba.
- Cada entrada cita el commit o el PR cuando exista.
- **No** contiene tareas futuras ni estado del roadmap.

## ROADMAP.md

**Responsabilidad:** qué se construye, en qué orden, con qué criterio de aceptación y qué
falta. Es plan, no historia.

- Encabezado con fecha, estado y **versión del roadmap** (`v0.x.y`).
- Hitos y requerimientos (`### Requirement:`, `**ID:**`, `**Cierra:**`, escenarios
  `GIVEN/WHEN/THEN`) o versiones/sprints, según el patrón del repo. `P0–P3` solo si el repo
  ya lo usa y se declara como convención local.
- `Specs/Tasks/Log` vive en `odd/tasks/*.md`, no en este archivo.
- Tabla de versionado y etiquetas.
- Riesgos y decisiones abiertas.
- Referencias cruzadas a otros roadmaps o repos.
- Las tareas cerradas se marcan con evidencia; las no verificadas, `pendiente`/`parcial`.
- **No** contiene el detalle de cada cambio ya hecho (eso es el CHANGELOG).

## AGENTS.md

**Responsabilidad:** cómo debe trabajar un agente en este repo. Es la guía operativa.

- Descripción del proyecto y stack.
- Estructura del repo.
- Comandos de setup, test, lint y build.
- Convenciones (idioma, commits, ramas, estilo).
- Reglas de seguridad y aprobación humana.
- Referencias a documentación más profunda.
- **No** contiene el plan de versiones ni el historial de cambios.

## CONTRIBUTING.md

**Responsabilidad:** cómo contribuye una persona. Es proceso humano.

- Flujo de ramas y commits.
- Cómo abrir un PR y qué revisa.
- Convenciones de código y de documentación.
- Cómo correr los tests.
- Política de revisión y merge.
- **No** repite el stack ni los comandos completos de `AGENTS.md`; los referencia.

## README.md

**Responsabilidad:** qué es el proyecto y cómo empezar. Es la puerta de entrada.

- Una línea de qué es.
- Quickstart mínimo.
- Enlaces a `AGENTS.md`, `CONTRIBUTING.md` y `ROADMAP.md`.
- **No** duplica el roadmap ni el changelog.

## Coherencia entre archivos

- Un dato vive en un solo lugar; los demás lo referencian.
- La versión del roadmap aparece en el encabezado del `ROADMAP.md` y en el `CHANGELOG.md`
  como entrada; en ningún otro lugar con otro valor.
- Si `AGENTS.md` y `CONTRIBUTING.md` se contradicen, gana el proceso humano de
  `CONTRIBUTING.md` para contribuir y `AGENTS.md` para operar.
- Antes de etiquetar: leer los cuatro archivos y reconciliar contradicciones.

## Señales de deuda documental

- Un archivo con más de 500 líneas que nadie lee.
- Tareas cerradas sin evidencia.
- Tres versiones distintas del mismo dato.
- Un `AGENTS.md` que describe comandos que ya no existen.
- Un `CONTRIBUTING.md` que no coincide con el flujo real de ramas.
- Un `CHANGELOG.md` que dejó de actualizarse hace más de una fase.

## Variantes por linaje

| Archivo | Variantes | Cómo detectar |
|---|---|---|
| `AGENTS.md` | A (frontmatter + emojis), B (reglas duras) | frontmatter `type/title/version/status` → A; sin frontmatter → B |
| `CHANGELOG.md` | Keep a Changelog español, Keep a Changelog inglés, por fecha | `### Agregado` → es; `### Added` → en; `## YYYY-MM-DD —` → fecha |
| `CONTRIBUTING.md` | canónico (equipo), mínimo (servicio) | secciones de merge/SemVer → canónico; 7 pasos con validador → mínimo |
| `ROADMAP.md` | requerimientos normativos, por versiones/sprints | `### Requirement:`/`GIVEN` → normativo; `v0.1.0 → …` → versiones |

Regla: **detectar y respetar**. La skill no migra un linaje por estilo; solo cuando el
dueño lo pide explícitamente.
