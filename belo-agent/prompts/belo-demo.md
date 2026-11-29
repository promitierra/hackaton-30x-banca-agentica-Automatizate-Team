---
description: Run the Belo Agent demo end to end and report the evidence
argument-hint: "[scenario: income | auto-pay | approval | summary | all]"
---

Run the Belo Agent demo for: $ARGUMENTS

If no scenario was given, run all four.

## Steps

1. Load `skills/belo-repo-harness/SKILL.md` for the commands and the risk map.
2. Confirm the environment without printing secrets:
   - `python3 --version`
   - `.env` exists and `ANTHROPIC_API_KEY` is set (report only whether it is set)
   - `BELO_API_KEY` is not read by the code yet → the demo always runs on the mock. Say so explicitly.
3. Run `python -m src.demo.cli` and capture the full output.
4. For each requested scenario, quote the exact lines that prove it:
   - **income** — the split lines and their amounts
   - **auto-pay** — the subscription that executed without approval
   - **approval** — the operation above `approval_threshold_usd` that paused
   - **summary** — the plain-language closing message
5. If a scenario does not appear, report it as `missing`, not as a success.

## Report

Return, in the user's language:

- which scenarios ran and the exact output that proves each one
- anything that did not appear, with the command and the observed output
- whether the run used the mock or the live client

Never edit the demo output or the rules file to make a scenario appear.
