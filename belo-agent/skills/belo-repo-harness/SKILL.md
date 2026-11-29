---
name: belo-repo-harness
description: "Operational contract for working inside the Belo Agent repository: repo map, commands, conventions, and the risk map that decides when an independent verifier is mandatory. Load before changing code, tests, rules, or docs in this project."
---

# Belo Agent — repository harness

Use this skill for any work inside the Belo Agent repository. It tells you where things
live, how to prove a change, and which paths are dangerous.

## What this project is

A financial agent for Latin American freelancers. It receives income, splits it by
user-defined rules, pays subscriptions, converts currency, and escalates to a human
when something exceeds the approval threshold.

Two things run side by side:

- **A deterministic financial core** (`src/core/`) that owns transaction state,
  idempotency, and the current state-only rollback.
- **An Agent Farm** (`belo-agent/product/agents/`, described in `docs/architecture.md`)
  with four roles: Orchestrator, Explorer, Shadow, Judge. The LLM plans and explains; it
  never decides alone whether money moves. The Markdown contracts are portable across
  harnesses; the Pi guard enforces R1/R2 at the tool boundary.

## Repository map

| Path | Responsibility |
|---|---|
| `src/agent/agent.py` | Claude client and tool loop (model `claude-sonnet-4-6`) |
| `src/agent/tools.py` | Tool definitions and dispatch; the money write surface |
| `src/belo/mock.py` | Deterministic Belo mock; the only client today (`BELO_API_KEY` is not read yet, issue #25) |
| `src/belo/models.py` | Pydantic v2 models for Belo entities |
| `src/core/state_machine.py` | `TxState`, `Transaction`, `TransactionManager.execute_atomic` |
| `src/core/idempotency.py` | `make_idempotency_key`, `IdempotencyCache`, `get_cache` |
| `src/rules/engine.py` | `RuleEngine`, `Decision`, `RuleDecision` |
| `src/demo/cli.py` | The 50-second demo entry point |
| `config/rules.example.yaml` | The rules schema; copy to `config/rules.yaml` |
| `tests/test_smoke.py` | The happy path for `receive_income` |
| `docs/architecture.md` | Two-layer architecture, Agent Farm contracts and known limits |
| `docs/belo-api.md` | Belo MCP/API formats |
| `docs/red-lines-reto.md` | Challenge constraints that must not be violated |

## Commands

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env            # ANTHROPIC_API_KEY required; BELO_API_KEY not used yet
python -m src.demo.cli          # the demo
pytest tests/ -v                # the suite
```

Core smoke test, no API key needed:

```bash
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

## Conventions

- Python 3.12 with type hints on every public function.
- Pydantic v2 for public input/output models. No dataclasses at the boundary.
- Identifiers in English; comments and docstrings in Spanish.
- PEP 8. No comments that explain *what* the code does; only *why* when it is not obvious.
- Thresholds, allocations, and budgets live in `config/rules.yaml`. Never hardcode them.
- Conventional Commits: `feat(agent): …`, `fix(core): …`, `docs(roadmap): …`.

## Risk map

These paths are **high risk**. A mistake here moves money incorrectly, silently, or twice.

| Path | Why it is dangerous |
|---|---|
| `src/core/state_machine.py` | Wrong transition or missing rollback leaves money in an unknown state |
| `src/core/idempotency.py` | A broken key re-executes a payment within the same minute |
| `src/agent/tools.py` | Bypasses the rule engine or the threshold |
| `src/rules/engine.py` | A wrong comparison changes what gets auto-approved |

Rules for these paths:

1. An independent verifier is mandatory after the change. Not optional.
2. The verifier receives the whole feature document, not a summary of the task.
3. The verifier re-runs the checks itself and inspects the diff without the writer's context.
4. A failing money-path check is never waived because "the demo is tomorrow".

## Verification before claiming done

1. `pytest tests/ -v` — all green.
2. The core smoke test above — prints `OK`.
3. For anything touching the four demo scenarios, run `python -m src.demo.cli` and read the
   output: income split, auto-payment, approval request, summary.
4. Report the exact command and the observed result. Never claim a check you did not run.

## Anti-patterns that must be rejected

- Adding a `try/except` that swallows a transaction failure.
- Writing a Belo operation without going through `TransactionManager`.
- Reading a threshold from anywhere except the rules file.
- Putting an API key, token, or account number into code, tests, fixtures, logs, or docs.
- Editing the demo output to make a scenario "look" correct.
- Marking a task complete because the file exists rather than because a check passed.

## Documentation duties

- A user-visible change updates `CHANGELOG.md`.
- A change to a milestone updates `ROADMAP.md`.
- A new tool gets at least one case in `tests/`.
- A change to conventions updates `AGENTS.md`.
