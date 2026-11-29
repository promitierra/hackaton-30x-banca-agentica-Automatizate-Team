# Belo Agent — Architecture

> Two layers: the `belo-agent/` package (harness + product contracts, guard) and the Python
> `src/` core + reference demo. Verified 2026-11-29 against `main` at `f689535`.
> The four-role Agent Farm ships as Markdown contracts in `belo-agent/product/agents/`.

## Core Principle: "Un prompt no es un sistema"

The model interprets the request and explains the result. Every money movement goes through
tools backed by a rule engine and a deterministic core; the model never calls Belo directly
and cannot approve its own operations. The `belo-agent` guard enforces the approval threshold
and secret redaction at the tool boundary, so the rule does not depend on the model
remembering it.

## Agent layer (`belo-agent/`)

`belo-agent/` is the agent itself, packaged as a Pi package with two layers:

| Layer | Assets |
|---|---|
| Harness | `skills/belo-repo-harness`, `skills/belo-financial-safety`, `agents/belo-money-verifier`, `extensions/belo-guard.ts` |
| Product | `product/agents/` (Orchestrator, Explorer, Shadow, Judge), `product/skills/` (MCP contract, rules engine, Agent Farm), `prompts/` |

The agent definitions, skills and prompts are plain Markdown, so Pi, Claude, Codex, OpenCode
and other harnesses can load them. The `pi` manifest and `extensions/belo-guard.ts` are the
Pi-specific runtime; harnesses without Pi must enforce the same R1/R2 rules themselves.
`bin/belo-agent.mjs sync` materialises the agents into `.pi/agents` without overwriting
files it does not own.

## Reference implementation (`src/`)

```
┌──────────────────────────────────────────────────────┐
│  CLI demo            src/demo/cli.py                 │
│  input() loop · 4 scripted scenarios · y/N approval  │
└─────────────────────┬────────────────────────────────┘
                      │ chat() / confirm_approval()
┌─────────────────────▼────────────────────────────────┐
│  Single agent        src/agent/agent.py              │
│  AutoPilotAgent: one Claude tool-use loop            │
│  (claude-sonnet-4-6, SYSTEM_PROMPT, in-memory chat)  │
└─────────────────────┬────────────────────────────────┘
                      │ AgentTools.execute(name, input)
┌─────────────────────▼────────────────────────────────┐
│  Tools               src/agent/tools.py              │
│  7 tools · holds the single pending approval         │
└──────┬───────────────────────────────┬───────────────┘
       │                               │
┌──────▼──────────────┐   ┌────────────▼───────────────┐
│ Rules               │   │ Deterministic core          │
│ src/rules/engine.py │   │ src/core/state_machine.py   │
│ RuleEngine reads    │   │ TransactionManager          │
│ config/rules.yaml   │   │ src/core/idempotency.py     │
└─────────────────────┘   └────────────┬───────────────┘
                                       │
┌──────────────────────────────────────▼───────────────┐
│  Belo                src/belo/mock.py                │
│  MockBeloClient: in-memory accounts and movements    │
│  src/belo/models.py: Pydantic models of real MCP     │
│  responses (PR #9)                                   │
└──────────────────────────────────────────────────────┘
```

## Components

### CLI (`src/demo/cli.py`)
Copies `config/rules.example.yaml` to `config/rules.yaml` if missing, requires `ANTHROPIC_API_KEY`, and runs a prompt loop. When the agent returns `__APPROVAL_REQUESTED__`, the CLI asks `y/N` and calls `agent.confirm_approval()`.

### Reference demo agent (`src/agent/agent.py`)
One `AutoPilotAgent` with a single `messages.create` loop. It executes every tool call the model makes and returns early when the model calls `request_human_approval`, so the CLI can ask the person. Conversation state lives in memory for the life of the process.

### Tools (`src/agent/tools.py`)

| Tool | What it does | Rules | Core |
|---|---|---|---|
| `get_account_balances` | Lists mock accounts | — | — |
| `get_transactions` | Movements of one account | — | — |
| `get_fx_quote` | Quote from the mock FX table | — | — |
| `swap_currency` | Swap in the mock | `evaluate_transfer` | Not tracked by `TransactionManager` |
| `receive_income` | Credits income, splits it by `allocation` | `compute_income_split` | `execute_atomic` |
| `pay_merchant` | Pays a merchant from an account | `evaluate_payment` | State machine + idempotency cache |
| `request_human_approval` | Signals the CLI to ask the person | — | — |

**Approval flow.** When a rule returns `NEEDS_APPROVAL`, the tool stores the operation in `_pending_approval` and returns `pending_approval`. The model then calls `request_human_approval`; the CLI asks; `confirm_pending_approval(approved)` executes or cancels. That method is not exposed as a tool, so the model cannot approve. Only one operation can be pending at a time.

### Rules (`src/rules/engine.py`)
`RuleEngine` loads `config/rules.yaml` with `yaml.safe_load` (no schema validation) and returns `AUTO_APPROVE` or `NEEDS_APPROVAL`; `BLOCKED` is defined but never returned.
- Transfers and swaps: approval when the amount exceeds `approval_threshold_usd`.
- Payments: a merchant in `auto_pay` is approved up to its `max_amount_usd`; any other merchant is approved up to the threshold.
- `budgets` is read but not enforced. `config/policies.example.yaml` is not loaded by any code.

### Deterministic core (`src/core/`)
- **State machine:** `created → pending → confirmed`, or `pending → unknown | failed`, and `failed → rolled_back`. Invalid transitions raise `InvalidTransitionError`. Each transaction keeps its transition history.
- **`TransactionManager`:** in-memory store of transactions; `execute_atomic(steps)` runs steps in order and stops at the first failure.
- **Idempotency:** `SHA256(user_id:operation_type:amount:currency:minute)`, cached in process.

### Belo (`src/belo/`)
`MockBeloClient` simulates four accounts (`operating`, `savings`, `taxes` in USDC; `local` in COLt), an FX table, transfers, swaps, external payments and income. `models.py` holds the response formats observed from the real MCP. No code in `src/` calls the real MCP, which is only configured for agent sessions in `.mcp.json`.

## Known limits

See [`audit-findings.md`](audit-findings.md) for the full list.

- **Rollback is state-only.** It marks transactions `rolled_back`; it does not reverse balances in the mock, and steps already `confirmed` are marked `rolled_back` too, but their effect on mock balances is not undone.
- **Idempotency is narrow.** The key has no beneficiary or merchant and expires each minute. `execute_atomic` builds a new cache on every call, so it does not deduplicate across calls.
- **Unknown merchants under the threshold are auto-approved.**
- **Explanations depend on the prompt.** Nothing in code guarantees the plain-language summary.
- **Amounts are `float`** in the tool schemas and in `Transaction`; the rule engine and the mock use `Decimal`.
- **Nothing persists.** Accounts, transactions, approvals and the idempotency cache live in memory.
- **No retry or backoff.** The `unknown` state exists but nothing sets it.
- **No audit log** beyond each transaction's in-memory history.

## Tech stack

| Layer | Technology |
|-------|-----------|
| Reference demo agent | Python 3.12 + Anthropic SDK (`claude-sonnet-4-6`) |
| Financial core | Pure Python (dataclasses, in memory) |
| Rules | YAML read with PyYAML |
| Belo | In-memory mock; Pydantic v2 models of MCP responses |
| Sol | Server-side `buildsol` client + authenticated FastAPI bridge |
| Demo UI | CLI with `input()` |
| Packaging | `src/Dockerfile`, `docker-compose.yml` |

### Sol bridge (`src/api/`, `src/sol/`)

`POST /api/sol/speech` returns binary audio and `POST /api/sol/live-sessions` returns a
single-use WebSocket session. Both require the backend token and apply per-user limits;
the Sol API key never leaves the server. See [`sol-integration.md`](sol-integration.md).

## File structure

```
src/
├── agent/
│   ├── agent.py            # AutoPilotAgent: Claude tool-use loop
│   └── tools.py            # Tool definitions + AgentTools
├── api/
│   ├── limits.py           # Per-user rate limit + in-flight guard
│   └── main.py             # Authenticated Sol bridge (FastAPI)
├── core/
│   ├── state_machine.py    # Transaction states + TransactionManager
│   └── idempotency.py      # Key + in-process cache
├── belo/
│   ├── mock.py             # MockBeloClient
│   └── models.py           # Real MCP response formats
├── rules/
│   └── engine.py           # RuleEngine
├── sol/
│   ├── client.py           # buildsol SDK wrapper (TTS + live sessions)
│   └── validation.py       # Text and voice-control validation
└── demo/
    └── cli.py              # Entry point
config/
├── rules.example.yaml      # Loaded (copied to rules.yaml)
└── policies.example.yaml   # Not loaded by any code (issue #24)
tests/
├── test_financial_bugs.py
├── test_smoke.py
├── test_sol_api.py
└── test_sol_client.py
```

## Still target (not built in `src/`)

The Agent Farm contracts live in `belo-agent/product/agents/`:

| Role | Responsibility | Access |
|---|---|---|
| Orchestrator | Parses the goal, sets a token budget, delegates | No writes |
| Explorer | Gathers balances, FX and history as structured JSON | Read-only |
| Shadow | Audits for anomalies and contradictions | Read-only |
| Judge | Applies rules: `AUTO_APPROVE`, `NEEDS_APPROVAL` or `BLOCKED` | Escalates to the human |

What is still absent from `src/` is the runtime that binds those contracts to the Python
core and to a real Belo account: a real Belo client (preview → confirm, `awaiting_approval`),
retry with exponential backoff, a FastMCP server and a web UI. The Python reference demo
covers a single-agent approximation of the Judge; the Agent Farm runs through the
`belo-agent` package, not through `src/`.

## Pitch Structure (2 minutes)

Per Ángela Ocando's framework:
- **Hook / Problem** (20s): "Un freelancer LATAM pierde 1 hora por quincena manejando su plata a mano"
- **Value prop** (20s): "Belo Agent la maneja por él — con sus reglas, su aprobación y lenguaje simple"
- **Live Demo** (50s): ingreso → split → pago suscripción → cobro raro → aprobación humana
- **Tech / Impact** (15s): Belo Agent harness-agnóstico + core determinístico + Belo MCP + 12M freelancers LATAM
- **Team & Closing** (15s): Automatizate — 5 builders
