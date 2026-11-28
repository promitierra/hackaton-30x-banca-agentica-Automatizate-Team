# Contribuir a AutoPilot Financiero

<!-- Estándar: GitHub reconoce CONTRIBUTING.md y muestra el enlace en el PR.
     Commits: Conventional Commits 1.0.0 (https://www.conventionalcommits.org/).
     El flujo de ramas es una práctica de este repo, no un estándar de industria. -->

## Requisitos

- Python 3.12+
- `pip` (venv recomendado)
- `ANTHROPIC_API_KEY` disponible en el entorno (vía `.env`; sin valor en código)
- Acceso al repo `promitierra/hackaton-30x-banca-agentica-Automatizate-Team`
  y cuenta GitHub listada en [CODEOWNERS](.github/CODEOWNERS)

## Flujo de ramas

| Rama | Rol |
|---|---|
| `main` | fuente de verdad — demo day |
| `feature/<descripción>` | trabajo nuevo |
| `fix/<descripción>` | corrección de bug |
| `docs/<descripción>` | solo documentación |
| `chore/<descripción>` | scaffolding, config, deps |

- Partí siempre desde `main` actualizado.
- **Hackathon context:** los integrantes del equipo pueden commitear directo a `main`
  cuando el cambio es urgente y el tiempo no da para un PR. Para cambios sustanciales,
  abrir un PR y pedir revisión.

## Commits — Conventional Commits 1.0.0

```
<tipo>(<alcance>): <resumen en español o inglés, consistente con el archivo>

[cuerpo opcional: por qué, no qué]
```

Tipos: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `perf`.
Alcances sugeridos: `agent`, `core`, `belo`, `rules`, `demo`, `docs`, `ci`.

Ejemplos:
```
feat(core): add atomic transaction rollback on income split
fix(agent): return correct sentinel on approval timeout
docs(architecture): add Agent Farm diagram based on Gandhi's PDF
chore(team): add northerjacobs to CODEOWNERS
```

## Pull requests

- Título con el mismo formato del commit principal.
- Descripción: qué cambió, por qué y evidencia (output de pytest o smoke test).
- Tests y lint en verde antes de abrir.
- Actualizar `CHANGELOG.md` bajo `[No Publicado]` si el cambio es visible.
- Revisión de al menos un miembro en [CODEOWNERS](.github/CODEOWNERS).

## Tests

```bash
# Suite completa
pytest tests/ -v

# Smoke test del core (no requiere API key)
python3 -c "
from pathlib import Path
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine
from src.agent.tools import AgentTools
t = AgentTools(MockBeloClient(), RuleEngine(Path('config/rules.example.yaml')))
import json; r = json.loads(t.execute('receive_income', {'amount': 1000.0, 'source': 'CI'}))
assert r['splits'][0]['status'] == 'confirmed'
print('OK')
"
```

## Documentación

- No dupliques `README.md`, `AGENTS.md` ni `ROADMAP.md`; referencialos.
- Cambios al pitch o a la arquitectura van en `docs/pitch.md` y `docs/architecture.md`.
- El roadmap se versiona con SemVer y se etiqueta `roadmap-vX.Y.Z`.
