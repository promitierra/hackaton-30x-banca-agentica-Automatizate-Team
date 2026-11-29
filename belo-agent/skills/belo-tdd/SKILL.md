---
name: belo-tdd
description: "Applicable test-first discipline for Belo Agent: RED, GREEN, TRIANGULATE, REFACTOR for behavior changes, with Belo-specific commands and failure branches. Load before implementing or verifying any change to the Python core, the rule engine, the guard, or the package."
---

# Belo Agent — applicable test-first development

For behavior changes with a runnable deterministic test and a clear expected outcome, use
test-first by default. Test presence alone does not establish applicability.

## Belo Agent test commands

```bash
# Python core and rules
pytest tests/ -v
python3 -c "
from pathlib import Path
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine
from src.agent.tools import AgentTools
import json
tools = AgentTools(MockBeloClient(), RuleEngine(Path('config/rules.example.yaml')))
r = json.loads(tools.execute('receive_income', {'amount': 1000.0, 'source': 'Verify'}))
assert r['splits'][0]['status'] == 'confirmed', r
print('OK')
"

# Package guard and verification
cd belo-agent && npm test
cd belo-agent && npm run verify
cd belo-agent && npm run typecheck
```

## The cycle

1. **RED** — add the smallest behavior-level test before implementation. Run it and capture
   the intended observed failure. A test file merely existing is not proof of RED.
   - One RED test per requested rule.
   - For every existing command or option the change touches, add one test proving its
     previous behavior still holds.
2. **GREEN** — implement the minimum behavior. Run the focused test and observe it passing.
3. **TRIANGULATE** — exercise relevant alternate or negative cases that protect the contract.
   Do not require arbitrary case counts.
4. **REFACTOR** — improve clarity without changing behavior. Rerun focused checks.

## Belo-specific failure branches that must be tested

A change to a money path is not verified until it exercises at least one of these:

| Branch | How to trigger | What must hold |
|---|---|---|
| Threshold boundary | `amount == threshold` and `amount == threshold + 0.01` | correct decision token on each side |
| Approval pause | amount above threshold | `pending_approval` returned, no execution |
| Rollback | Belo call fails mid-sequence | completed steps rolled back, state terminal |
| Duplicate request | same operation twice within one minute | second returns cached result, no re-execution |
| Redaction | secret in tool output | `[REDACTED]` in `content` and `structuredContent` |
| Fail closed | rules file missing or unreadable | money write blocked, not guessed |

## When test-first is inapplicable

Record why instead of skipping checks. Valid reasons:

- Passive documentation or non-testable change.
- Unavailable runner (no Python, no Node, no pytest).
- No meaningful RED (e.g., a pure refactor with no behavior change).

In those cases, run proportionate ordinary functional or structural verification and report
the exception honestly. Never fabricate RED or GREEN. Never skip all checks.

## Evidence contract

Every ODD task that touches behavior reports, in the feature document or handoff:

- The exact command run.
- The observed result (pass/fail/skip), quoted.
- RED evidence: the failing output before implementation.
- GREEN evidence: the passing output after implementation.
- A check you could not run is `blocked`, never `pass`.

## Mutation discipline for guards and security code

For code that enforces a rule (the guard, the rule engine, the state machine), a suite that
cannot go red proves nothing. After the suite is green:

1. Mutate one rule at a time in a scratch copy (`mktemp -d`, outside the worktree).
2. Confirm a test catches each mutation.
3. Restore the original and re-run to confirm green.
4. Report baseline pass/fail and mutant pass/fail counts.

A surviving mutant is a `fail`: the suite does not pin the rule it claims to pin.

## Anti-patterns

- Marking a task complete because the file exists rather than because a check passed.
- Adding tests after implementation and calling them TDD.
- Testing only the happy path for a money operation.
- Skipping the failure branch because "the demo is tomorrow."
- Redacting a secret in `content` but not in `structuredContent`.
- Comparing `float` amounts to the threshold.
