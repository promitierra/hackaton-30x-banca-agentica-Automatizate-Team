# Belo Agent · Hackathon 30X × Belo

> Formerly AutoPilot Financiero; the product agent is now the `belo-agent` package.

> **Belo Agent** is a harness-agnostic agent package (Pi, Claude, Codex, OpenCode) with a
> deterministic Python core. It pays, saves, and invests for you — with clear rules, human
> approval, and a plain-language explanation of every move.

**Team:** Automatizate-Team · Hackathon 30X × Makers · Nov 27–29, 2026

---

## The Problem

Freelancers and entrepreneurs in Latin America manage money across multiple currencies, accounts, and recurring obligations. Every pay-day becomes a manual chore: split the income, set aside taxes, pay subscriptions, convert currencies, and check if anything looks off. It is repetitive, error-prone, and stressful.

## The Solution

**Belo Agent** is a harness-agnostic agent package (Pi, Claude, Codex, OpenCode) with a deterministic Python core, built for Belo's MCP (mock in the demo). The person defines the rules once; the agent executes, explains, and asks for approval when something important needs to happen.

```
Income arrives  →  Agent splits funds by rules  →  Agent requests approval for each move
                                                  →  Agent executes approved operations via Belo mock (real MCP is target)
                                                  →  Agent sends a plain-language summary
```

## Core Principles (required by the challenge)

| Principle | How we implement it |
|-----------|---------------------|
| **Clear rules** | User defines allocation percentages, spending limits, and approval thresholds in a YAML config |
| **Human control** | Every operation above the configured threshold requires explicit approval before execution |
| **Transparency** | After each action, the agent outputs a plain-language explanation: what it did, why, and with how much money |

## Demo Scenario

A freelancer receives a payment of 2 000 USDC. The agent:

1. Splits it: 50% operating account, 30% savings (earning yield), 20% tax reserve
2. Detects a subscription renewal for $49 → within budget, executes automatically
3. Detects an unexpected charge of $340 → above threshold, requests approval
4. Sends a summary: "You received $2 000. I saved $600, reserved $400 for taxes, and paid your Figma subscription. I'm waiting for your OK on a $340 charge from an unknown merchant."

## Architecture

Belo Agent has two layers:

- **`belo-agent/`** — the agent package: harness skills (repo map, money verifier, guard) and
  product contracts (Agent Farm, Belo MCP, rules engine, prompts). The Markdown contracts are
  portable across harnesses; `extensions/belo-guard.ts` is the Pi-specific enforcement.
- **`src/`** — the deterministic Python core and reference demo. The diagram below describes
  this layer.

```
┌─────────────────────────────────────────────────┐
│                   User Interface                │
│        (CLI demo; web UI is target)             │
└───────────────────┬─────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────┐
│          Reference demo agent (Claude)          │
│  ┌─────────────┐  ┌───────────┐  ┌──────────┐  │
│  │ Rule Engine │  │ Approvals │  │ Narrator │  │
│  └──────┬──────┘  └─────┬─────┘  └────┬─────┘  │
└─────────┼───────────────┼──────────────┼────────┘
          │               │              │
┌─────────▼───────────────▼──────────────▼────────┐
│         Belo mock (real MCP is target)          │
│   accounts · transfers · yields · stablecoins   │
└─────────────────────────────────────────────────┘
```

## Belo Agent package

`belo-agent/` ships the agent itself: four product roles (Orchestrator, Explorer, Shadow,
Judge), harness skills, prompts, a money verifier and the `belo-guard` extension. Agent
definitions are plain Markdown and can be loaded by Pi, Claude, Codex, OpenCode or any
harness that reads them; the `pi` manifest and guard are the Pi runtime.

```bash
pi install ./belo-agent
node belo-agent/bin/belo-agent.mjs sync   # materialise agents into <cwd>/.pi/agents
```

See [belo-agent/README.md](belo-agent/README.md).

## Tech Stack

- **Agent package:** `belo-agent` — Pi package with portable Markdown agents/skills/prompts
  (usable from Pi, Claude, Codex, OpenCode) and a TypeScript guard at the tool boundary.
- **Reference runtime:** Python 3.12 + Anthropic SDK (`claude-sonnet-4-6`) for the CLI demo.
- **Financial layer:** `MockBeloClient` (real Belo MCP adapter is target design)
- **Data models:** Pydantic v2
- **CLI demo:** interactive Python loop (no Typer)
- **Config:** YAML rules file
- **Voice bridge:** Sol SDK (`buildsol`) behind an authenticated FastAPI proxy

## Sol voice bridge

`src/api/main.py` exposes Sol text-to-speech and live-transcription sessions to a web or
mobile client without sending `SOL_API_KEY` to the browser. It requires a backend token
and applies per-user rate limits. CLI demos can opt in with `SOL_DEMO_SPEAK=1`.
Setup, contract and test status: [docs/sol-integration.md](docs/sol-integration.md).

## Quick Start

```bash
# 1. Clone
git clone https://github.com/promitierra/hackaton-30x-banca-agentica-Automatizate-Team
cd hackaton-30x-banca-agentica-Automatizate-Team

# 2. Install
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3. Configure
cp .env.example .env
# Add ANTHROPIC_API_KEY. For voice, add SOL_API_KEY and SOL_BACKEND_TOKEN.
# BELO_API_KEY is not used yet: the demo runs on MockBeloClient.

# 4. Run the demo
python -m src.demo.cli
```

### With Docker Compose

```bash
# Start (build and run in background)
docker compose up --build -d

# Stop containers and remove network
docker compose down

# Delete everything (containers, networks, volumes, and images)
docker compose down -v --rmi all --remove-orphans
```

> Also compatible with `podman-compose`.

## Project Structure

```
├── belo-agent/         # Agent package: harness + product contracts, guard, prompts
├── src/
│   ├── agent/          # Reference demo logic (Claude + tools)
│   ├── api/            # Authenticated Sol bridge (FastAPI)
│   ├── belo/           # Belo mock + Pydantic models of MCP responses
│   ├── core/           # State machine + in-process idempotency
│   ├── rules/          # Rule engine (allocation, limits, approvals)
│   ├── sol/            # Sol client (TTS + live transcription)
│   └── demo/           # CLI demo entry point
├── docs/
│   ├── pitch.md        # One-page pitch for evaluators
│   ├── architecture.md # Architecture, known limits and target design
│   └── sol-integration.md # Sol setup, contract and backend bridge
├── tests/
├── config/
│   └── rules.example.yaml  # Example user rules file
├── .env.example
└── requirements.txt
```

## Evaluation Alignment

| Criterion (weight) | Our answer |
|--------------------|-----------|
| **Impact (30%)** | Targets LATAM freelancers — millions of people managing multi-currency income manually every month |
| **Innovation (20%)** | Harness-agnostic Belo Agent package (Pi/Claude/Codex/OpenCode) with a money guard; the rule engine makes the agent auditable, not just autonomous |
| **Technical viability (20%)** | Two layers working: `belo-agent` contracts + guard, and the Python demo against `MockBeloClient`; the real Belo MCP adapter is target design |
| **Implementation viability (20%)** | Belo already has the products (accounts, yields, stablecoins); this is a thin agent layer on top |
| **Presentation (10%)** | Demo video + this README + pitch deck |

## Team — Automatizate

| Nombre | Rol | Belotag |
|--------|-----|---------|
| Abdiel Jahziel Muñoz García | UI/UX & Frontend | ⏳ |
| Abdil Jacob Hernandez García | Product / Marketing | ⏳ |
| Gandhi Olavi Rojas | Arquitecto de sistemas | ⏳ |
| Juan Guillermo Ferrer Gasca | Frontend | ⏳ |
| Luis Fernando Moreno Montoya | Tech Lead / Agentes IA | ✅ `mmlufer` |

> Integrantes con ⏳: registrar belotag en HackRadar para activar acceso al MCP de Belo.

## How to contribute (by role)

**Tech Lead (Luis) — agente IA**
```bash
# Run the agent demo
python -m src.demo.cli
```

**Arquitecto (Gandhi) — definir casos de uso**
- Ver `docs/pitch.md` para el problema y la solución
- Proponer nuevos escenarios de demo en `config/rules.example.yaml`

**Frontend (Abdiel + Juan Guillermo) — interfaz visual**
- La lógica del agente está en `src/agent/`
- El mock de Belo en `src/belo/mock.py` expone los datos para conectar una UI
- Próximo paso: web UI con FastAPI + React o un prototipo Figma para el pitch

**Producto / Marketing (Abdil) — pitch**
- Ver `docs/pitch.md` — estructura base del pitch
- Ver `docs/team.md` — composición del equipo
- Próximo paso: pitch deck visual para el Demo Day (Nov 30)

---

*Built with Belo Agent (harness-agnostic) + Belo mock + Twin Stablecoins · Hackathon 30X × Makers · Nov 27–29, 2026*
