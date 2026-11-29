---
name: belo-financial-safety
description: "Non-negotiable financial safety rules for Belo Agent: approval threshold, secrets handling, idempotency, atomic transactions, and rollback. Load before touching any path that can move money or read credentials."
---

# Belo Agent — financial safety

These rules are not suggestions. They encode the three principles the challenge requires:
clear rules, human control, and transparency.

## 1. Human approval above the threshold

`approval_threshold_usd` in `config/rules.yaml` (default `100`) is a business requirement.

- Any operation whose amount is **strictly greater** than the threshold requires explicit
  human approval **before** execution.
- Approval is requested through `request_human_approval`; execution happens only after
  `confirm_pending_approval`.
- The rule engine returns `NEEDS_APPROVAL`; the agent must not "decide" to proceed anyway.
- The threshold is read from the rules file. It is never a literal in code, never a
  default in a function signature, and never inferred from context.

Exact decision tokens (`src/rules/engine.py`):

```
AUTO_APPROVE | NEEDS_APPROVAL | BLOCKED
```

If a change makes any of these three reachable in a new way, it is a money-path change
and requires an independent verifier.

## 2. Secrets never leave the environment

- `ANTHROPIC_API_KEY` and `BELO_API_KEY` are read from the environment only.
- Never print, log, echo, or embed a key in code, tests, fixtures, docs, commit messages,
  screenshots, or error output.
- Never write a key into `.env.example`, `config/`, or the package.
- When reporting an error, quote the message, not the environment.
- A log line that includes a full request payload is a secret leak risk: redact before logging.

## 3. Idempotency

Every operation has a key derived from user, operation type, amount, and the current minute:

```
idempotency_key = SHA256(user_id + operation_type + amount + timestamp_minute)
```

- A duplicate request within the same minute returns the cached result and does not execute
  again. Today this holds for `pay_merchant` (global cache); `execute_atomic` builds a new
  cache per call, so income splits are not deduplicated across calls (issue #22).
- Never generate the key from a random value, a UUID, or a timestamp with seconds.
- Never bypass the cache "to be safe". Bypassing it is the unsafe path.

## 4. Atomicity and rollback

- Multi-step operations (receive income → split → pay) run through
  `TransactionManager.execute_atomic` as one unit.
- States: `Created → Pending → Confirmed`, with `Unknown`, `Failed`, and `RolledBack` branches.
- A failure mid-sequence marks every completed step `rolled_back`. **Current limit:** the
  rollback changes state only; it does not reverse mock balances (issue #22). Partial success
  is not acceptable as a target, but do not claim balance reversal until #22 lands.
- `is_terminal()` and `needs_rollback()` are the only valid ways to decide what to do next.
  Do not re-derive state from booleans or from the presence of a `tx_id`.

## 5. Transparency

Every action returns a plain-language explanation: what was done, why, and with how much.
`tx_id` is always included for auditability. A silent operation is a bug.

## Pre-change checklist

Before editing any money path, answer these in the feature document or the handoff:

1. Which state transitions does this touch?
2. What happens if the Belo call fails after the first split succeeds?
3. Does this change any comparison against the threshold?
4. Can this path be reached twice within the same minute, and what happens then?
5. Where does the amount come from, and is it a `Decimal`?

## Blocking conditions

Stop and escalate to the parent — do not implement — if the task would:

- Execute a write above the threshold without an approval step.
- Remove or weaken the rollback path.
- Introduce a second way to call Belo outside `TransactionManager`.
- Require a secret in a file, a test, or the package.
- Change the rules schema in a way that silently changes existing users' behaviour.

## Evidence required to claim the change is safe

- `pytest tests/ -v` green.
- The core smoke test prints `OK`.
- A specific test or manual run that exercises the failure branch you touched
  (rollback, duplicate request, threshold boundary).
- The exact command and observed output, quoted.
