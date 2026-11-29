# Contribuir a [NOMBRE DEL PROYECTO]

<!-- Estándar: GitHub reconoce CONTRIBUTING.md y muestra el enlace en el PR.
     Commits: Conventional Commits 1.0.0 (https://www.conventionalcommits.org/).
     El flujo de ramas es una práctica del repo: declarala, no la supongas. -->

## Requisitos

- [Herramientas y versiones.]
- [Acceso a servicios o secretos, sin valores.]

## Flujo de ramas

| Rama | Rol |
|---|---|
| `main` | única fuente de verdad |
| `[integración]` | integración de features, si existe |
| `<tipo>/<descripción>` | trabajo en curso |

- Partí de la rama declarada arriba.
- Nombres: `feature/`, `fix/`, `docs/`, `chore/`.
- Merge: `--no-ff` a integración; squash a `main`, si el repo lo usa.

## Commits — Conventional Commits 1.0.0

```
<tipo>(<alcance>): <resumen>

[cuerpo opcional]

[footer opcional]
```

Tipos: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `perf`, `build`, `ci`.

- `feat` → versión `MINOR`; `fix` → `PATCH`; ruptura → `MAJOR` (SemVer).
- Un commit por cambio coherente.

## Pull requests

- Título con el mismo formato que el commit principal.
- Descripción con qué, por qué y evidencia.
- Tests y lint en verde antes de abrir.
- Actualizá `CHANGELOG.md` si el cambio es visible.
- Revisión de [CODEOWNERS](.github/CODEOWNERS) cuando exista.

## Tests

```bash
[test]
[cobertura]
```

## Documentación

- No dupliques `README.md`, `AGENTS.md` ni `ROADMAP.md`; referencialos.
- El roadmap se versiona con SemVer `v0.0.0` → `v1.0.0` y se etiqueta `roadmap-vX.Y.Z`.
