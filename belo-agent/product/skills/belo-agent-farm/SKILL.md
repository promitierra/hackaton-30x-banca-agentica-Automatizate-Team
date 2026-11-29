---
name: belo-agent-farm
description: "The four Belo Agent roles and their contracts: Orchestrator, Explorer, Shadow, Judge, plus the deterministic core beneath them. Load before implementing, extending, or reasoning about the financial agent's multi-agent behaviour."
---

# Belo Agent — the Agent Farm

The product is not one LLM with a big prompt. It is four specialised roles over a
deterministic core. Each role has one job, one output shape, and an explicit write
boundary.

```
Human control (approval gate, ops > threshold)
        │
   Orchestrator ── plans, delegates, never writes
        │
   ┌────┴─────┐
Explorer    Shadow
read-only   audit, no writes
   └────┬─────┘
      Judge ── applies rules: AUTO_APPROVE | NEEDS_APPROVAL | BLOCKED
        │
Deterministic core: state machine · idempotency · state-only rollback (issue #22)
        │
     Belo MCP
```

## Orchestrator

- **Input:** raw user message + the rules file.
- **Output:** a structured execution plan with a token budget.
- **Budget:** at most 2 tool calls per step, at most 4 steps per request.
- **Write access:** none. It plans and delegates; it never moves money.
- **Failure mode to avoid:** planning a fifth step. If the request needs more, it asks the
  human to split it.

## Explorer

- **Input:** the plan from the Orchestrator.
- **Output:** factual evidence — balances, FX rates, transaction history — as structured JSON.
- **Write access:** read-only Belo tools.
- **Rule:** no prose in the payload. The Judge consumes it; prose is noise.
- **Failure mode to avoid:** inferring a balance it did not read.

## Shadow

- **Input:** Explorer output + the user's transaction history.
- **Output:** anomaly flags — unexpected merchant, amount outside the pattern, duplicate charge.
- **Write access:** none. History access, no execution.
- **Rule:** passive by default. It does not block unless the anomaly is critical.
- **Failure mode to avoid:** turning a hunch into a block. A flag without evidence is noise.

## Judge

- **Input:** Explorer evidence + Shadow flags + the rules file.
- **Output:** exactly one of `AUTO_APPROVE`, `NEEDS_APPROVAL`, `BLOCKED`.
- **Write access:** none. It decides; the core executes.
- **Rules:** allocation percentages, approval threshold, auto-pay list, budgets.
- **Rule:** `NEEDS_APPROVAL` pauses execution, notifies the human, and waits. It never
  "proceeds cautiously".
- **Failure mode to avoid:** returning prose where a decision token is expected.

## The deterministic core beneath

No role may bypass it:

- `TransactionManager.execute_atomic` owns multi-step operations.
- The state machine owns transitions and rollback.
- The idempotency cache owns duplicate suppression within the minute.

If a role needs a new state or a new transition, that is a core change and a high-risk
change. It goes through the harness skill and an independent verifier.

## Mapping to Pi agents

This package ships the farm as Pi agent definitions under `product/agents/`:

| Role | Agent file | Tools |
|---|---|---|
| Orchestrator | `belo-orchestrator.md` | read, grep, find, delegation |
| Explorer | `belo-explorer.md` | read, grep, find, Belo read tools |
| Shadow | `belo-shadow.md` | read, grep, find |
| Judge | `belo-judge.md` | read, grep, find |

The development roles (`belo-dev-explorer`, `belo-dev-worker`, `belo-dev-verifier`) live in
`agents/` and belong to the harness layer. Do not confuse them: the dev roles change the
repository, the farm roles run the product.

## Handoff rules

1. One parent owns the user conversation. Children never ask the user directly.
2. A child returns its output shape and stops. No extra recommendations.
3. The Judge's decision is data, not a suggestion. The core acts on it.
4. A role that cannot produce its output shape reports `BLOCKED` with the reason, rather
   than improvising a different shape.

## When the farm is overkill

For a single read-only question ("what is my balance?"), one Explorer call is enough.
Do not pay for four roles to answer one question. The farm exists for operations that
can move money, where the audit trail matters more than the latency.
