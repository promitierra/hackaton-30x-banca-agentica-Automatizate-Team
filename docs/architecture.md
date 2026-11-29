# AutoPilot Financiero — Architecture

> Describes what is in `src/` on `main` at `c941c4d` (verified 2026-11-28 by reading the code).
> The four-role Agent Farm from Gandhi Olavi Rojas' architecture document is the **target design** and is not built; see [Target design](#target-design-not-built).

## Core Principle: "Un prompt no es un sistema"

The model interprets the request and explains the result. Every money movement goes through tools backed by a rule engine and a deterministic core; the model never calls Belo directly and cannot approve its own operations.

## Current architecture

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

### Agent (`src/agent/agent.py`)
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

- **Rollback is state-only.** It marks transactions `rolled_back`; it does not reverse balances in the mock, and steps already `confirmed` are left as they are.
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
| Agent | Python 3.12 + Anthropic SDK (`claude-sonnet-4-6`) |
| Financial core | Pure Python (dataclasses, in memory) |
| Rules | YAML read with PyYAML |
| Belo | In-memory mock; Pydantic v2 models of MCP responses |
| Demo UI | CLI with `input()` |
| Packaging | `src/Dockerfile`, `docker-compose.yml` |

## File structure

```
src/
├── agent/
│   ├── agent.py            # AutoPilotAgent: Claude tool-use loop
│   └── tools.py            # Tool definitions + AgentTools
├── core/
│   ├── state_machine.py    # Transaction states + TransactionManager
│   └── idempotency.py      # Key + in-process cache
├── belo/
│   ├── mock.py             # MockBeloClient
│   └── models.py           # Real MCP response formats
├── rules/
│   └── engine.py           # RuleEngine
└── demo/
    └── cli.py              # Entry point
config/
├── rules.example.yaml      # Loaded (copied to rules.yaml)
└── policies.example.yaml   # Not loaded by any code
tests/
└── test_smoke.py
```

## Target design (not built)

The original design splits the single agent into an **Agent Farm** over the same core:

| Role | Responsibility | Access |
|---|---|---|
| Orchestrator | Parses the goal, sets a token budget, delegates | No writes |
| Explorer | Gathers balances, FX and history as structured JSON | Read-only |
| Shadow | Audits for anomalies and contradictions | Read-only |
| Judge | Applies rules: `AUTO_APPROVE`, `NEEDS_APPROVAL` or `BLOCKED` | Escalates to the human |

Also planned and absent from `src/`: a real Belo client (preview → confirm, `awaiting_approval`), retry with exponential backoff, a FastMCP server and a web UI. Today the single agent plus `RuleEngine` covers the Judge's job, and nothing covers the Shadow's.

## Pitch Structure (2 minutes)

Per Ángela Ocando's framework:
- **Hook / Problem** (20s): "Un freelancer LATAM pierde 1 hora por quincena manejando su plata a mano"
- **Value prop** (20s): "AutoPilot la maneja por él — con sus reglas, su aprobación y lenguaje simple"
- **Live Demo** (50s): ingreso → split → pago suscripción → cobro raro → aprobación humana
- **Tech / Impact** (15s): Agent Farm + Belo MCP + 12M freelancers LATAM
- **Team & Closing** (15s): Automatizate — 5 builders
