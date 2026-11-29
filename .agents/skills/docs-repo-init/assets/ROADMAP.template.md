# Roadmap — [NOMBRE DEL SERVICIO O PRODUCTO]

<!-- Formato normativo: RFC 2119 (MUST/SHOULD/MAY) + Gherkin (GIVEN/WHEN/THEN) +
     SemVer para versionar el plan. No hay estándar oficial de ROADMAP; este es el
     formato verificable. `Specs/Tasks/Log` vive en odd/tasks/*.md, no aquí. -->

**Fecha:** [YYYY-MM-DD]
**Versión del roadmap:** `v0.0.0` (ver §Convención de versionado)
**Estado:** [borrador | en curso | completo]
**Responsable:** [nombre o rol]

## Alcance y relación con otros documentos

| Documento | Qué responde |
|---|---|
| `AGENTS.md` | cómo trabajar en el repo |
| `CONTRIBUTING.md` | cómo contribuir |
| `CHANGELOG.md` | qué cambió |
| `odd/tasks/` | seguimiento de tareas de una feature |

> `Specs/Tasks/Log` vive en `odd/tasks/*.md`. Este roadmap no es el tracker.

## Definición de v1.0.0

[Criterio verbatim, con cita `archivo:línea` cuando exista. Qué tiene que estar cerrado y
verificado para declarar el roadmap completo.]

## Convención de versionado

| Versión | Significado | Etiqueta |
|---|---|---|
| `v0.0.0` | Roadmap definido, ninguna tarea cerrada | `roadmap-v0.0.0` |
| `v0.1.0` | Primer hito completo | `roadmap-v0.1.0` |
| `v0.2.0` | Segundo hito completo | `roadmap-v0.2.0` |
| `v0.3.0` | Tercer hito completo | `roadmap-v0.3.0` |
| `v1.0.0` | Roadmap completo y verificado | `roadmap-v1.0.0` |

`MINOR` cierra un hito; `PATCH` corrige documentación; `MAJOR` exige todo cerrado.

## Orden de entrega y mapa de versiones

| Hito | Versión | Depende de |
|---|---|---|
| [H1] | `v0.1.0` | — |
| [H2] | `v0.2.0` | H1 |
| [H3] | `v0.3.0` | H2 |

## Regla de etiquetado

```bash
git tag -a roadmap-v0.1.0 -m "H1 cerrado: [resumen]"
git push origin roadmap-v0.1.0
```

## Convención de requerimientos

- Una frase por línea.
- RFC 2119 bilingüe cuando el requisito sea normativo: `DEBE (MUST)`, `DEBERÍA (SHOULD)`,
  `PUEDE (MAY)`.
- Cada requerimiento tiene `ID` y `Cierra` (hito o issue).

## Trazabilidad con GitHub

- [Milestone o issue por hito.]
- [Cómo se cierra un requerimiento.]

## Bloqueos conocidos

| Bloqueo | Verificado | Acción |
|---|---|---|
| [bloqueo] | [YYYY-MM-DD] | [acción] |

## Hitos y requerimientos

### Requirement: [título del requerimiento]

**ID:** [H1.1]
**Cierra:** [hito o issue]

[Descripción normativa. `DEBE (MUST)` ...]

#### Scenario: [caso]

- **GIVEN** [contexto]
- **WHEN** [acción]
- **THEN** [resultado esperado]
- **AND** [condición adicional]
