---
name: belo-rules-engine
description: "The config/rules.yaml schema and the exact decision logic in src/rules/engine.py: allocation splits, approval threshold, auto-pay list, budgets, and the three decision tokens. Load before changing rules, thresholds, or any decision branch."
---

# Belo rules engine

The rule engine is the deterministic heart of the product. It answers one question:
**can this operation proceed without a human?**

## The rules file

`config/rules.yaml` is the user's file. `config/rules.example.yaml` is the schema and the
demo default. Never hardcode any of these values.

```yaml
agent:
  name: "My Belo Agent"
  currency: "USDC"
  language: "es"            # es | en

approval_threshold_usd: 100

allocation:                 # percentages MUST sum to 100
  - account: "operating"
    label: "Operating account"
    percentage: 50
  - account: "savings"
    label: "Savings (yield)"
    percentage: 30
    earn_yield: true
  - account: "taxes"
    label: "Tax reserve"
    percentage: 20

auto_pay:                   # merchants the agent may pay without approval
  - merchant: "Figma"
    max_amount_usd: 60
    frequency: monthly

budgets:
  software: 200
  services: 150
  other: 100

notify:
  on_income: true
  on_auto_payment: true
  on_approval_request: true
  on_weekly_summary: true
```

## Decision tokens

```python
class Decision(str, Enum):
    AUTO_APPROVE = "auto_approve"
    NEEDS_APPROVAL = "needs_approval"
    BLOCKED = "blocked"
```

`RuleDecision` carries `decision`, `reason`, and the normalised `operation` dict.
The `reason` is user-facing prose and is shown verbatim in the demo output.

> `budgets` is part of the schema but no handler enforces it yet (issue #24). Do not claim
> budget enforcement until the policies loader lands.

## Exact logic

### `evaluate_transfer(amount, description)`

- `amount <= approval_threshold_usd` → `AUTO_APPROVE`
- otherwise → `NEEDS_APPROVAL`

### `evaluate_payment(merchant, amount)`

1. If the merchant is in `auto_pay`:
   - `amount <= max_amount_usd` → `AUTO_APPROVE`
   - otherwise → `NEEDS_APPROVAL` (in the list, but over its own cap)
2. Otherwise, if `amount <= approval_threshold_usd` → `AUTO_APPROVE`
3. Otherwise → `NEEDS_APPROVAL` (unknown merchant above the threshold)

Note the precedence: the per-merchant cap wins over the global threshold. A $60 Figma
charge auto-approves even though a $60 unknown-merchant charge also auto-approves — but a
$120 Figma charge needs approval even if the merchant is trusted.

### `compute_income_split(total)`

For each allocation rule: `amount = total * percentage / 100`, quantized to `0.01`.
Percentages must sum to 100. If they do not, the split silently loses or creates money —
validate this, do not assume it.

## Rules of engagement

- Read the threshold from the file. Never accept it as a parameter with a default.
- Keep `evaluate_*` pure: no I/O, no logging, no side effects.
- The engine decides; it never executes. Execution belongs to `tools.py` and the core.
- A new decision branch requires a test for the exact boundary
  (`amount == threshold`, `amount == threshold + 0.01`).
- Decimal everywhere. `Decimal(str(x))` at the boundary, never `Decimal(float)`.

## Tests worth writing

| Case | Expectation |
|---|---|
| Transfer exactly at the threshold | `AUTO_APPROVE` |
| Transfer one cent above | `NEEDS_APPROVAL` |
| Auto-pay merchant within its cap | `AUTO_APPROVE` |
| Auto-pay merchant above its cap | `NEEDS_APPROVAL` |
| Unknown merchant above threshold | `NEEDS_APPROVAL` |
| Allocation summing to 100 | Split total equals the income |
| Allocation summing to 99 | Must be rejected or reported, never silently split |

## Anti-patterns

- A `try/except` around the YAML load that falls back to defaults. A broken rules file must
  fail loudly.
- Comparing `float` amounts to the threshold.
- Special-casing a merchant in code instead of in `auto_pay`.
- Changing `evaluate_payment` precedence without updating the demo expectations and the
  feature document.
