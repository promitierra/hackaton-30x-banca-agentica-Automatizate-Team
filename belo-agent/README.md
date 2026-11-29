# Belo Agent

A Pi package with **two layers** for the Belo Agent project.

| Layer | Answers | Lives in |
|---|---|---|
| **Harness** | How to explore, change, and verify this repository without breaking its rules | `skills/`, `agents/` |
| **Product** | The financial agent itself: Orchestrator, Explorer, Shadow, Judge over Belo MCP | `product/` |

The harness never replaces the product, and the product never bypasses the harness. A change to a money path is a change under the harness *and* a behaviour of the product.

## Install

```bash
# From this repository
pi install ./belo-agent

# From npm, when published
pi install npm:belo-agent
```

Restart Pi after installing so the manifest is read.

## Agents

Pi does not read agent definitions from a package manifest. This package ships them and
materialises them into a directory Pi already discovers:

```bash
npx belo-agent sync            # <cwd>/.pi/agents  (project scope)
npx belo-agent sync --global   # $PI_CODING_AGENT_DIR/agents, else ~/.pi/agent/agents
npx belo-agent sync --dry-run  # print the plan, write nothing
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
npm test          # 33 behavioural assertions on the guard (node --test)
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

## Philosophy

Belo Agent follows the Gentle AI shape rather than reinventing it:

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
