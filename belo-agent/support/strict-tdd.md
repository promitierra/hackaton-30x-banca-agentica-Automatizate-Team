# Belo Agent — applicable test-first (implementation)

Use this when implementing a behavior change in the Belo Agent repository.

1. RED — add the smallest behavior-level test before implementation. Run it and capture the
   intended observed failure. A test file merely existing is not proof of applicability or RED.
2. GREEN — implement the minimum behavior. Run the focused test and observe it passing.
3. TRIANGULATE — exercise relevant alternate or negative cases that protect the contract;
   do not require arbitrary case counts.
4. REFACTOR — improve clarity without changing behavior. Rerun focused checks.

For passive documentation, non-testable changes, an unavailable runner, or no meaningful RED,
record why test-first is inapplicable; run proportionate ordinary functional or structural
verification instead. Never fabricate RED or GREEN or skip applicable checks. Use only exact
commands authorized by the parent. A missing runner is an evidence limitation, not a reason to
request a chat or TUI toggle. Report actual commands, failures, exceptions and outcomes to the
parent; only the parent closes the ODD task.

Belo Agent specifics:
- Python: `pytest tests/ -v` and the core smoke test (see `skills/belo-repo-harness/SKILL.md`).
- Package: `cd belo-agent && npm test && npm run verify && npm run typecheck`.
- Money paths require at least one failure-branch test (threshold boundary, approval pause,
  rollback, duplicate request, redaction, fail closed).
- Guards and security code require a mutation probe: mutate one rule at a time in a scratch
  copy, confirm a test catches it, restore, re-run.
