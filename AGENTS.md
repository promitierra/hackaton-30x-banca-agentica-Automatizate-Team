# AGENTS.md

<!-- Spec: https://agents.md/ — Markdown puro, sin frontmatter ni campos requeridos. -->

## Project overview

**AutoPilot Financiero** es un agente de IA construido sobre Claude + Belo MCP que automatiza
los flujos financieros de freelancers latinoamericanos: recibir ingresos, dividir fondos por
reglas del usuario, pagar suscripciones y escalar al humano cuando aparece algo inusual.

La arquitectura es un **Agent Farm** de cuatro roles (Orchestrator, Explorer, Shadow, Judge)
sobre un core financiero 100 % determinístico (máquina de estados, idempotencia, rollback
atómico). Ver `docs/architecture.md` para el diagrama completo.

## Build and test commands

```bash
# 1. Instalar
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Configurar
cp .env.example .env          # Completar ANTHROPIC_API_KEY
# (opcional) BELO_API_KEY para el MCP real; sin él usa el mock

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
- Modelo LLM: `claude-sonnet-4-6` (hardcodeado en `src/agent/agent.py`, llamada a `messages.create`). Cambiarlo ahí si se actualiza.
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

- **ANTHROPIC_API_KEY** y **BELO_API_KEY** llegan por variable de entorno; nunca aparecen
  en código, logs ni en este archivo.
- Toda operación > `approval_threshold_usd` (default $100) DEBE pasar por
  `request_human_approval` antes de ejecutarse. Esto es un requerimiento de negocio, no
  una sugerencia.
- El core en `src/core/` es determinístico: toda operación financiera pasa por
  `TransactionManager` con estado explícito y rollback automático en caso de fallo.
- Idempotency keys (SHA-256 por minuto) previenen doble ejecución dentro de la misma
  ventana de 60 s.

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
- [docs/architecture.md](docs/architecture.md) — Agent Farm + core determinístico.
- [docs/pitch.md](docs/pitch.md) — pitch de 2 minutos para el Demo Day.
- [ROADMAP.md](ROADMAP.md) — hitos y requerimientos del hackathon.
- [CHANGELOG.md](CHANGELOG.md) — historial de cambios.
- [CONTRIBUTING.md](CONTRIBUTING.md) — flujo de contribución.

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **hackaton-30x-banca-agentica-Automatizate-Team** (437 symbols, 537 relationships, 7 execution flows). Use the GitNexus MCP tools to understand code, assess impact, and navigate safely.

> Index stale? Run `node .gitnexus/run.cjs analyze` from the project root — it auto-selects an available runner. No `.gitnexus/run.cjs` yet? `npx gitnexus analyze` (npm 11 crash → `npm i -g gitnexus`; #1939).

## Always Do

- **MUST run impact analysis before editing any symbol.** Before modifying a function, class, or method, run `impact({target: "symbolName", direction: "upstream"})` and report the blast radius (direct callers, affected processes, risk level) to the user.
- **MUST run `detect_changes()` before committing** to verify your changes only affect expected symbols and execution flows. For regression review, compare against the default branch: `detect_changes({scope: "compare", base_ref: "main"})`.
- **MUST warn the user** if impact analysis returns HIGH or CRITICAL risk before proceeding with edits.
- When exploring unfamiliar code, use `query({search_query: "concept"})` to find execution flows instead of grepping. It returns process-grouped results ranked by relevance.
- When you need full context on a specific symbol — callers, callees, which execution flows it participates in — use `context({name: "symbolName"})`.
- For security review, `explain({target: "fileOrSymbol"})` lists taint findings (source→sink flows; needs `analyze --pdg`).

## Never Do

- NEVER edit a function, class, or method without first running `impact` on it.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis.
- NEVER rename symbols with find-and-replace — use `rename` which understands the call graph.
- NEVER commit changes without running `detect_changes()` to check affected scope.

## Resources

| Resource | Use for |
|----------|---------|
| `gitnexus://repo/hackaton-30x-banca-agentica-Automatizate-Team/context` | Codebase overview, check index freshness |
| `gitnexus://repo/hackaton-30x-banca-agentica-Automatizate-Team/clusters` | All functional areas |
| `gitnexus://repo/hackaton-30x-banca-agentica-Automatizate-Team/processes` | All execution flows |
| `gitnexus://repo/hackaton-30x-banca-agentica-Automatizate-Team/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
|------|---------------------|
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
