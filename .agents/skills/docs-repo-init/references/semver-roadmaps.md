# SemVer para roadmaps

La versión de un roadmap no es la versión del software. Es la versión del **plan**: indica
cuánto del roadmap se cerró y con qué evidencia. Se aplica por igual a un roadmap de
infraestructura y a uno de plataforma, y cada repo lo versiona de forma independiente.

## Esquema

| Versión | Significado | Cuándo se aplica |
|---|---|---|
| `v0.0.0` | Roadmap definido, ninguna tarea cerrada | Al crear o replantear el roadmap |
| `v0.1.0` | Primer hito completo | Al cerrar el primer hito con evidencia |
| `v0.2.0` | Segundo hito completo | Al cerrar el segundo hito |
| `v0.3.0` | Tercer hito completo | Al cerrar el tercer hito |
| `v0.4.0` | Cuarto hito completo | Al cerrar el cuarto hito |
| `v1.0.0` | Roadmap completo | Todas las tareas cerradas y verificadas |

## Reglas

- **MAJOR (`v1.0.0`)** = roadmap completo. No se usa antes: mientras falte una tarea, el
  roadmap está en `v0.x.y`.
- **MINOR (`v0.x.0`)** = se cierra un hito completo. No se incrementa por cerrar una tarea
  suelta.
- **PATCH (`v0.0.x`)** = corrección o ajuste de documentación sin cerrar tareas nuevas.
- **Una tarea cerrada sin evidencia no cuenta.** Si no hay verificación, la tarea queda
  `pendiente` o `parcial` y la versión no avanza.
- **La versión vive en el encabezado del roadmap** (`**Versión del roadmap:** v0.x.y`) y en
  la tabla de hitos. El `CHANGELOG.md` registra el cambio de versión, no la reemplaza.

## Etiquetas

Convención: prefijo `roadmap-` para no confundir con la etiqueta del software o del
despliegue.

```bash
git tag -a roadmap-v0.1.0 -m "H1 cerrado: backup, clave abierta, alertas y disco"
git push origin roadmap-v0.1.0
```

- La etiqueta se crea **después** de actualizar el roadmap y el `CHANGELOG.md`.
- El mensaje de la etiqueta nombra la fase cerrada, no la lista completa de tareas.
- Si el repo ya usa etiquetas de software (`v1.2.3`), el prefijo las separa.

## Relación con el CHANGELOG

El `CHANGELOG.md` sigue Keep a Changelog + SemVer del **software**, no del roadmap. La
versión del roadmap se registra como una entrada con su propio prefijo:

```markdown
## [roadmap-v0.1.0] - 2026-12-05

### Added
- P0 cerrado: backup verificado, clave abierta revocada, alertas activas.
```

Si el repo no tiene releases de software, puede usar el roadmap como única línea de
versiones, pero debe declararlo al inicio del `CHANGELOG.md`.

## Multi-repo

- Cada repo versiona su roadmap por separado.
- La coordinación se hace por **fase**, no por número: "P0 de infraestructura cerrado"
  desbloquea "P0 de plataforma".
- Un roadmap puede citar la versión del roadmap del otro repo como dependencia, pero no
  hereda su número.

## Errores comunes

- Etiquetar `v1.0.0` cuando el roadmap sigue abierto.
- Incrementar `MINOR` por una tarea suelta en lugar de una fase.
- Duplicar la versión en el roadmap, el CHANGELOG y el README con valores distintos.
- Etiquetar sin actualizar el CHANGELOG.
- Cerrar tareas sin evidencia y avanzar la versión igual.
