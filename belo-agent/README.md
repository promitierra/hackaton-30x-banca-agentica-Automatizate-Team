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
