---
description: Audit a Belo Agent money path against the financial safety rules
argument-hint: "<path or symbol, e.g. src/agent/tools.py or evaluate_payment>"
---

Audit: $ARGUMENTS

## Steps

1. Load `skills/belo-financial-safety/SKILL.md` and `skills/belo-repo-harness/SKILL.md`.
   They are the standard you apply, not a summary of it.
2. Read the target in full. If it is a symbol, find every caller before judging.
3. Answer each question with evidence (file and line), not an opinion:

| Question | Evidence you must cite |
|---|---|
| Can a write above the threshold reach execution without approval? | The exact branch and its condition |
| Is every Belo write routed through `TransactionManager`? | The call site |
| Is the idempotency key still derived from user, operation, amount, and the minute? | The key construction |
| Does a mid-sequence failure still roll back completed steps? | The failure branch |
| Can a `float` reach a comparison? | The conversion site |
| Can a secret reach a log, a fixture, or a doc? | The exact line, or "none found" |

4. Run `pytest tests/ -v` and the core smoke test. Quote the observed results.
5. Classify the target: `safe`, `needs_fix`, or `blocked`.

## Report

Return a table of findings ordered by severity, each with file, line, and the concrete risk.
Then the classification and the checks you ran.

Do not fix anything in this prompt. An audit that silently edits the code is not an audit.
