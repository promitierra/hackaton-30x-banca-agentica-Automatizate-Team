# Belo Agent Pi

A **professional, secure, and intelligent harness for Belo** — packaged as a Pi package
with two layers.

| Layer | Answers | Lives in |
|---|---|---|
| **Harness** | How to explore, change, and verify *this* repository without breaking its financial safety rules | `skills/`, `agents/` |
| **Platform** | How to work with Belo as a platform: MCP contract, rules engine, Agent Farm, financial safety, TDD | `product/`, `skills/` |

The harness never replaces the product, and the product never bypasses the harness. A change
to a money path is a change under the harness *and* a behaviour of the product. The guard
extension enforces the safety rules at the tool boundary, so no agent can accidentally move
money above the threshold or leak a secret — even if it forgets the rules.

**Harness portability.** The agent definitions, skills and prompts are plain Markdown and can
be loaded by Pi, Claude, Codex, OpenCode or any harness that reads them. The `pi` manifest and
`extensions/belo-guard.ts` are the Pi-specific runtime; a harness without Pi must enforce the
same R1/R2 rules with its own guard.

## Install

```bash
# From this repository
pi install ./belo-agent

# From npm, when published
pi install npm:belo-agent-pi

```

Restart Pi after installing so the manifest is read.

## Agents

Pi does not read agent definitions from a package manifest. This package ships them and
materialises them into a directory Pi already discovers:

Run the bin from a clone (the package is not on npm yet, so do not use `npx belo-agent`:
that name belongs to an unrelated registry package). `BELO` is the path to this directory.

```bash
BELO=/path/to/belo-agent
node $BELO/bin/belo-agent.mjs sync            # <cwd>/.pi/agents  (project scope)
node $BELO/bin/belo-agent.mjs sync --global   # $PI_CODING_AGENT_DIR/agents, else ~/.pi/agent/agents
node $BELO/bin/belo-agent.mjs sync --dry-run  # print the plan, write nothing
```

It never overwrites a file it does not own, and records what it wrote in
`.belo-agent-manifest.json`. A file you edited is reported as `skip-modified` and left
alone; `--force` replaces it.

| Agent | Layer | Role |
|---|---|---|
| `belo-money-verifier` | harness | Independent verifier for money paths |
| `belo-orchestrator` | product | Plans and delegates; never writes |
| `belo-explorer` | product | Read-only evidence as JSON |
| `belo-shadow` | product | Anomaly flags; passive by default |
| `belo-judge` | product | Applies the rules; returns one decision token |


## The guard

`extensions/belo-guard.ts` is the only runtime code in this package. It enforces two rules
that must not depend on the model remembering them:

| Rule | Behaviour |
|---|---|
| **R1 — approval threshold** | A money-writing tool call above `approval_threshold_usd` is blocked, and the reason names `request_human_approval` as the next step. If the threshold cannot be read, the call fails closed. |
| **R2 — secret redaction** | `ANTHROPIC_API_KEY`, `BELO_API_KEY`, and key-shaped strings are replaced with `[REDACTED]` in tool output before the model sees them, in `content` and in `structuredContent`. |

It is inert outside a repository that has `config/rules.yaml` or `config/rules.example.yaml`.
It finds that repository by walking up from the working directory, so a session started in
`src/` or `belo-agent/` is still guarded — an exact-cwd check would have left the guard
silently disarmed in every subdirectory.

Two consequences worth stating plainly:

- **Fail closed, not open.** A missing or unparseable rules file blocks money writes instead
  of guessing a threshold. The error tells you to run
  `cp config/rules.example.yaml config/rules.yaml`. The same applies to a call that carries
  more than one amount key: the largest one is compared, and to output nested deeper than
  eight levels, which is replaced by a marker instead of being walked further.
- **It guards the tool boundary, not the Python core.** The core's own checks still run. The
  guard exists because an MCP tool call never passes through `TransactionManager`.

One accepted limit: an environment value shorter than four characters is not treated as a
secret, because redacting every occurrence of a one- or two-character placeholder would
mangle unrelated output. Real credentials are far longer.

## Verifying the package

```bash
npm test          # 42 behavioural assertions on the guard (node --test)
npm run verify    # manifest paths, frontmatter, secrets, retired product name
```

`npm run verify` fails on a broken asset rather than printing a friendly summary. Both are
run before any release.

## What the package ships

### Harness layer

| Asset | Purpose |
|---|---|
| `skills/belo-repo-harness` | Repo map, commands, conventions, and the risk map that decides when an independent verifier is mandatory |
| `skills/belo-financial-safety` | The non-negotiables: approval threshold, secrets, idempotency, rollback |
| `skills/belo-tdd` | Applicable test-first discipline (RED, GREEN, TRIANGULATE, REFACTOR) and mutation probes |

### Product layer

| Asset | Purpose |
|---|---|
| `product/skills/belo-mcp-contract` | The Belo MCP surface: read tools, write tools, mock vs real, formats |
| `product/skills/belo-rules-engine` | The `config/rules.yaml` schema and the exact decision logic |
| `product/skills/belo-agent-farm` | The four role contracts and their output tokens |

### Prompts

| Prompt | Purpose |
|---|---|
| `/belo:demo` | Run the demo and quote the output that proves each scenario |
| `/belo:smoke` | Run the suite and the core smoke test, reporting observed results |
| `/belo:audit` | Audit a money path against the financial safety rules without editing it |

## Philosophy alignment with Gentle AI / Gentle Shell

Belo Agent follows the same five-layer philosophy as Gentle Shell, adapted to a financial
domain. The table below records what was adopted, what was adapted, and what was left out.

| Layer | Gentle (reference) | Belo Agent | Status |
|---|---|---|---|
| 1. Deterministic core outside the LLM | Go binary owns authority, gates, receipts | Python core (`state_machine.py`, `idempotency.py`) + guard extension (R1/R2) | Adopted |
| 2. Prompt contracts (ODD) | ODD in AGENTS.md + `odd/tasks/` | ODD in AGENTS.md + `odd/tasks/` | Adopted |
| 3. Package-owned bounded agents with explicit `tools:` | 10 agents | 5 agents (1 harness + 4 product) | Adopted, scoped |
| 4. Skills passed by path via disk registry | `.atl/skill-registry.md` | 6 skills registered in the same registry | Adopted |
| 5. Pi manifest for install | `pi` block: image, extensions, themes, prompts, skills | `pi` block: skills, prompts, extensions | Adopted (no themes/image yet) |

### Adopted as-is

- **ODD workflow** — feature docs in `odd/tasks/`, task tracking, work-unit commits.
- **Managed asset sync** — `bin/belo-agent.mjs` copies agents into `.pi/agents` with a manifest
  of hashes, never overwriting files it does not own (same contract as `lib/agent-assets.ts`).
- **Skill discovery by path** — skills carry YAML frontmatter and are loaded by path, never
  summarised in a handoff.
- **Independent verification** — a read-only verifier re-runs every check and proves the test
  suite can fail (mutation probes).
- **Test-first discipline** — 42 behavioural assertions + 3 mutation kills + 4 Python tests.
  Now explicitly configured via `skills/belo-tdd/SKILL.md` and `support/strict-tdd*.md`,
  mirroring Gentle Shell's applicable test-first methodology.

### Adapted to the domain

- **Deterministic core** — instead of a Go binary, the core is Python (`TransactionManager`,
  state machine, idempotency cache). The guard extension (R1/R2) enforces the approval
  threshold and secret redaction at the Pi tool boundary, because an MCP tool call never
  passes through `TransactionManager`.
- **Agent count** — 5 instead of 10: one money verifier for the harness, four for the Agent
  Farm (Orchestrator, Explorer, Shadow, Judge). We did not fork Gentle's `explore`/`worker`/
  `verify` roles; we only added the role Gentle does not have (the money verifier that knows
  the financial risk map).
- **Sync mechanism** — simpler than Gentle's (no lock file, no migrations, no versioned
  asset manifest). Appropriate for v0.1; Gentle's full mechanism is the reference if we ever
  need it.

### Deliberately left out

| Gentle feature | Why we left it out |
|---|---|
| `postinstall` installing `gentle-ai` | We never fork the binary; gentle-ai is a documented peer dependency |
| `contracts/` directory | We delegate review integration to gentle-ai; no own contracts yet |
| `docs/` in the package | README covers the map; no separate docs needed for Demo Day |
| `themes/` | No custom theme needed |
| `assets/` (logo) | No logo yet |
| `lib/` (318 files) | We use `bin/` only; proportional to scope |
| `runtime/`, `herdr/`, `web/` | Out of scope for a financial agent package |
| `prepack` / `prepublishOnly` | Not publishing to npm yet |
| `engram-guard` binary | We rely on the parent repo's Engram protocol |

### What we added that Gentle does not have

- **A money guard** (`extensions/belo-guard.ts`) — Gentle has no financial domain; its guards
  are about destructive commands and edit surfaces. Ours blocks money writes above the
  approval threshold (failing closed) and redacts secrets from tool output.
- **A domain-specific verifier** (`agents/belo-money-verifier.md`) — Gentle's verifier is
  generic; ours knows the financial risk map (threshold, bypass, idempotency, rollback,
  decimals, secrets) and the package boundary.
- **Product-layer skills** (MCP contract, rules engine, Agent Farm) — Gentle's skills are
  about the harness itself; ours also describe the financial product.

## TDD configuration

Belo Agent configures **applicable test-first development** by default, following Gentle
Shell's discipline:

- **`skills/belo-tdd/SKILL.md`** — the full methodology: RED, GREEN, TRIANGULATE, REFACTOR,
  Belo-specific failure branches (threshold boundary, approval pause, rollback, duplicate
  request, redaction, fail closed), mutation discipline for guards, and the evidence contract.
- **`support/strict-tdd.md`** and **`support/strict-tdd-verify.md`** — the implementation and
  verification reference, mirroring Gentle Shell's support files for agent consumption.
- **`agents/belo-money-verifier.md`** — applies the TDD discipline during verification.

The discipline is *applicable* test-first, not a hard switch: for passive documentation,
non-testable changes, an unavailable runner, or no meaningful RED, the reason is recorded and
proportionate ordinary verification runs instead. RED and GREEN are never fabricated.

## Philosophy


1. **The deterministic core lives outside the LLM.** Approval thresholds, idempotency keys, and rollback are enforced by code, not by a prompt.
2. **Prompt contracts, not good intentions.** Roles have explicit `tools:` and declared write surfaces.
3. **Skills are the source of truth.** They are passed by path, never summarised in a handoff.
4. **Never fork the harness.** This package declares `gentle-ai` as a requirement and syncs with it; it does not vendor it.

## Relationship to `gentle-ai`

This package is an overlay, not a replacement:

- `gentle-ai` provides the ODD workflow, the native review lifecycle, and the memory protocol.
- `belo-agent` provides the domain: Belo MCP, the rule engine, the financial safety rules, and the Agent Farm contracts.

If `gentle-ai` is not installed, the skills still load, but the native review lifecycle and the ODD task machinery will not be available.

## Repository context

The package targets the Belo Agent repository: Python 3.12, a deterministic financial core in `src/core/`, a rule engine in `src/rules/`, Belo tool wrappers in `src/agent/tools.py`, and a demo CLI in `src/demo/cli.py`.

The Python application remains the reference implementation and the demo. This package makes any Pi agent behave correctly inside it.

## License

MIT.
