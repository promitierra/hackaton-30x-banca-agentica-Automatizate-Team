# AGENTS.md

<!-- Spec: https://agents.md/ — Markdown puro, sin frontmatter ni campos requeridos. -->

## Project overview

**Belo Agent** es un agente financiero para freelancers latinoamericanos: recibe ingresos,
divide fondos por reglas del usuario, paga suscripciones y escala al humano cuando aparece
algo inusual. Automatiza esos flujos sobre un core determinístico y Belo MCP (mock en demo).

La arquitectura actual tiene dos capas:

- **Agente — `belo-agent/`:** paquete Pi con capa *harness* (cómo trabajar en este repo sin
  romper las reglas de dinero) y capa *producto* (Agent Farm: Orchestrator, Explorer, Shadow,
  Judge). Sus agentes, skills y prompts son Markdown portable para Pi, Claude, Codex, OpenCode
  y otros harnesses; `extensions/belo-guard.ts` aplica el umbral y la redacción de secretos en
  el boundary de tools de Pi. Los `tools:` de los agentes son sintaxis de Pi y el guard solo
  corre en Pi: con otro harness hay que aplicar R1/R2 con un guard propio.
- **Core determinístico + demo — `src/`:** máquina de estados, idempotencia, `RuleEngine`,
  `MockBeloClient` y una CLI de referencia. `src/agent/agent.py` es la demo de referencia, no
  el agente de producto.

Ver `docs/architecture.md` para el mapa completo, los límites conocidos y el diseño objetivo.

## Build and test commands

```bash
# 1. Instalar
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Configurar
cp .env.example .env          # Completar ANTHROPIC_API_KEY
# BELO_API_KEY todavía no se usa: el código corre contra MockBeloClient

# 3. Correr la demo
python -m src.demo.cli

# 4. Tests (unitarios básicos)
pytest tests/ -v

# 5. Smoke test del core
python3 -c "
from pathlib import Path
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine
from src.agent.tools import AgentTools
tools = AgentTools(MockBeloClient(), RuleEngine(Path('config/rules.example.yaml')))
import json; r = json.loads(tools.execute('receive_income', {'amount': 1000.0, 'source': 'Test'}))
assert r['splits'][0]['status'] == 'confirmed', r
print('OK')
"
```

## Code style

- Python 3.12 con type hints en todas las funciones públicas.
- El modelo lo elige el harness. `src/agent/agent.py` fija `claude-sonnet-4-6` solo para la demo de referencia; el paquete `belo-agent` no depende de un modelo concreto.
- Identificadores en inglés; prosa en comentarios y docstrings en español.
- PEP 8 + `ruff` (si está instalado). Sin comments que expliquen qué hace el código;
  solo el por qué cuando no es obvio.
- Modelos de datos con **Pydantic v2**; no dataclasses para objetos de entrada/salida pública.
- Reglas en `config/rules.yaml` (copia de `rules.example.yaml`); nunca hardcodear umbrales.
- Ningún secreto en código ni en archivos versionados. Fuente de verdad: Bitwarden.

## Testing instructions

- Correr `pytest tests/ -v` antes de abrir un PR.
- El smoke test del core (§Build) valida el flujo feliz de `receive_income`.
- Para cada tool nuevo, agregar al menos un caso en `tests/` (ya existe `tests/test_smoke.py`).
- En demo mode no hace falta `BELO_API_KEY`; el mock está en `src/belo/mock.py`.

## Security considerations

- **ANTHROPIC_API_KEY** llega por variable de entorno; `BELO_API_KEY` está prevista pero
  ningún cliente real la lee todavía. Ninguna clave aparece en código, logs ni en este archivo.
- Toda operación > `approval_threshold_usd` (default $100) DEBE pasar por
  `request_human_approval` antes de ejecutarse. Esto es un requerimiento de negocio, no
  una sugerencia.
- El core en `src/core/` es determinístico: las operaciones pasan por `TransactionManager`
  con estado explícito. El rollback actual **solo cambia estados**; no revierte saldos del
  mock, y `swap_currency` todavía no pasa por el `TransactionManager`.
- `pay_merchant` usa el caché global de idempotencia (SHA-256 por minuto). `execute_atomic`
  crea un caché nuevo por llamada, así que los splits de ingreso no se deduplican entre
  llamadas. Son límites conocidos, no garantías (ver `docs/architecture.md#known-limits`).

## Git worktrees

- Varios agentes (Claude, Codex, etc.) pueden trabajar en paralelo: crear worktrees SOLO en `.worktrees/<branch>` dentro del repo (ya está en `.gitignore`), nunca como directorios hermanos.
- Antes de borrar uno: confirmar que está limpio y que su rama está mergeada o sin PR abierto; luego `git worktree remove` → `git worktree prune` → borrar la rama.

## PR instructions

- Título y commits en formato **Conventional Commits**: `feat(agent): …`, `fix(core): …`.
- El PR debe incluir: qué cambió, por qué y evidencia (output del smoke test o pytest).
- Tests y lint en verde antes de abrir.
- Revisión requerida de al menos uno de los miembros en [CODEOWNERS](.github/CODEOWNERS).
- Actualizar `CHANGELOG.md` si el cambio es visible al demo.

## References

- [README.md](README.md) — descripción del proyecto y quick start.
- [docs/architecture.md](docs/architecture.md) — arquitectura real, límites conocidos y diseño objetivo.
- [docs/pitch.md](docs/pitch.md) — pitch de 2 minutos para el Demo Day.
- [ROADMAP.md](ROADMAP.md) — hitos y requerimientos del hackathon.
- [CHANGELOG.md](CHANGELOG.md) — historial de cambios.
- [CONTRIBUTING.md](CONTRIBUTING.md) — flujo de contribución.
