---
description: Run the Belo Agent test suite and core smoke test, and report observed results
argument-hint: "[optional: path or test name]"
---

Run the Belo Agent checks. Focus: $ARGUMENTS

## Steps

1. `pytest tests/ -v` — capture the full summary line.
2. The core smoke test, exactly as written in `skills/belo-repo-harness/SKILL.md`:
   it must print `OK`.
3. If a focus path or test name was given, run that subset first and quote its output.

## Report

For every command, return the exact command and the observed result:

```
pytest tests/ -v                  → 12 passed in 0.84s
core smoke test                   → OK
```

Rules:

- A skipped test is reported as skipped, never as passed.
- A command you could not run is reported as `blocked` with the reason.
- Do not claim a check you did not execute.
- Do not modify tests to make them pass.
