# AutoPilot Financiero — Architecture

> Based on Gandhi Olavi Rojas' architecture document and the Hackathon 30X preparation sessions.

## Core Principle: "Un prompt no es un sistema"

We do NOT have a single LLM agent. We have an **Agent Farm** with four specialized roles and a deterministic financial core underneath.

## Multi-Agent Architecture

```
┌──────────────────────────────────────────────────────┐
│                  HUMAN CONTROL                       │
│         (Approval gate — required for ops > $100)    │
└─────────────────────┬────────────────────────────────┘
                      │
┌─────────────────────▼────────────────────────────────┐
│              ORCHESTRATOR AGENT                      │
│   Parses user goal · Sets token budget · Delegates   │
└──────────┬──────────────────────────┬────────────────┘
           │                          │
┌──────────▼──────────┐  ┌────────────▼───────────────┐
│   EXPLORER AGENT    │  │      SHADOW AGENT           │
│ Queries Belo MCP    │  │ Audits for contradictions   │
│ Balances · FX rates │  │ Flags anomalies silently    │
│ Transaction history │  │ No write access             │
└──────────┬──────────┘  └────────────┬───────────────┘
           │                          │
           └──────────────┬───────────┘
                          │
┌─────────────────────────▼────────────────────────────┐
│                  JUDGE AGENT                         │
│  Applies user rules · Approves or escalates to human │
└──────────────────────────────────────────────────────┘
                          │
┌─────────────────────────▼────────────────────────────┐
│           DETERMINISTIC FINANCIAL CORE               │
│  State machine · Idempotency · Atomic TX · Rollback  │
└──────────────────────────────────────────────────────┘
                          │
┌─────────────────────────▼────────────────────────────┐
│                BELO MCP / API                        │
│  Accounts · FX · Payments · Twin stablecoins         │
└──────────────────────────────────────────────────────┘
```

## Four Agent Contracts

### 1. Orchestrator
- Input: raw user message + user rules (YAML)
- Output: structured execution plan with token budget
- Budget: max 2 tool calls per step, max 4 steps per request
- Never writes to Belo — only plans and delegates

### 2. Explorer
- Input: execution plan from Orchestrator
- Output: factual evidence (balances, FX rates, transaction history)
- Read-only access to Belo MCP
- Returns structured JSON — no prose

### 3. Shadow
- Input: Explorer output + user transaction history
- Output: anomaly flags (unexpected merchants, amounts out of pattern, duplicate charges)
- Runs passively — does not block execution unless critical anomaly found
- Has access to history but no write access

### 4. Judge
- Input: Explorer evidence + Shadow flags + user rules
- Output: `AUTO_APPROVE` | `NEEDS_APPROVAL` | `BLOCKED`
- Applies rule engine (allocation %, approval threshold, auto-pay list)
- If `NEEDS_APPROVAL` → pause execution, notify human, await response

## Deterministic Financial Core

> "While LLMs are probabilistic, financial systems must have a 100% deterministic core." — Brian García

### Transaction State Machine

```
Created → Pending → Confirmed
                 ↘ Unknown
                 ↘ Failed → Rolled Back
```

### Idempotency
Every operation has a unique `idempotency_key = SHA256(user_id + operation_type + amount + timestamp_minute)`.
Duplicate requests within the same minute return the cached result without re-executing.

### Atomic Transactions
Multi-step operations (e.g., receive income → split → pay subscription) run as a single atomic unit.
On failure at any step, all prior steps are rolled back.

### Retry with Exponential Backoff
Network failures: retry at 2s → 4s → 8s, then mark as `Unknown` and notify human.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Agents | Python 3.12 + Anthropic SDK (`claude-sonnet-4-6`) |
| MCP server | FastMCP (Python) |
| Financial core | Pure Python (state machine, idempotency) |
| Rules | YAML config parsed by Pydantic |
| Demo UI | CLI (Typer) → expandable to web (FastAPI) |
| Stablecoins | Belo + Twin (ARGt, COLt, BRAt, USDC) |

## File Structure (aligned with SOLID + Hexagonal)

```
src/
├── agents/
│   ├── orchestrator.py     # Parses goal, sets budget, delegates
│   ├── explorer.py         # Read-only Belo queries
│   ├── shadow.py           # Anomaly auditing
│   └── judge.py            # Rule enforcement + human escalation
├── core/
│   ├── state_machine.py    # Transaction states + transitions
│   └── idempotency.py      # Dedup keys + cache
├── belo/
│   ├── client.py           # Real Belo API client (future)
│   └── mock.py             # Demo mock
├── rules/
│   └── engine.py           # Rule evaluation
└── demo/
    └── cli.py              # Entry point
```

## Pitch Structure (2 minutes)

Per Ángela Ocando's framework:
- **Hook / Problem** (20s): "Un freelancer LATAM pierde 1 hora por quincena manejando su plata a mano"
- **Value prop** (20s): "AutoPilot la maneja por él — con sus reglas, su aprobación y lenguaje simple"
- **Live Demo** (50s): ingreso → split → pago suscripción → cobro raro → aprobación humana
- **Tech / Impact** (15s): Agent Farm + Belo MCP + 12M freelancers LATAM
- **Team & Closing** (15s): Automatizate — 5 builders
