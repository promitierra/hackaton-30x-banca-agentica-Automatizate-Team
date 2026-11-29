# AutoPilot Financiero · Hackathon 30X × Belo

> An AI agent that pays, saves, and invests for you — with clear rules, human approval, and a plain-language explanation of every move.

**Team:** Automatizate-Team · Hackathon 30X × Makers · Nov 27–29, 2026

---

## The Problem

Freelancers and entrepreneurs in Latin America manage money across multiple currencies, accounts, and recurring obligations. Every pay-day becomes a manual chore: split the income, set aside taxes, pay subscriptions, convert currencies, and check if anything looks off. It is repetitive, error-prone, and stressful.

## The Solution

**AutoPilot Financiero** is an AI agent built on Claude + Belo's MCP that automates those financial workflows. The person defines the rules once; the agent executes, explains, and asks for approval when something important needs to happen.

```
Income arrives  →  Agent splits funds by rules  →  Agent requests approval for each move
                                                  →  Agent executes approved operations via Belo MCP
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

```
┌─────────────────────────────────────────────────┐
│                   User Interface                │
│          (CLI demo / WhatsApp webhook)          │
└───────────────────┬─────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────┐
│              AutoPilot Agent (Claude)           │
│  ┌─────────────┐  ┌───────────┐  ┌──────────┐  │
│  │ Rule Engine │  │ Approvals │  │ Narrator │  │
│  └──────┬──────┘  └─────┬─────┘  └────┬─────┘  │
└─────────┼───────────────┼──────────────┼────────┘
          │               │              │
┌─────────▼───────────────▼──────────────▼────────┐
│               Belo MCP / API Layer              │
│   accounts · transfers · yields · stablecoins   │
└─────────────────────────────────────────────────┘
```

## Tech Stack

- **Agent runtime:** Python 3.12 + Anthropic SDK (Claude claude-sonnet-4-6)
- **Financial layer:** Belo MCP (simulated in demo mode)
- **Data models:** Pydantic v2
- **CLI demo:** Typer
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
# Add your ANTHROPIC_API_KEY and optionally BELO_API_KEY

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
├── src/
│   ├── agent/          # Core agent logic (Claude + tools)
│   ├── belo/           # Belo MCP client + mock for demo
│   ├── rules/          # Rule engine (allocation, limits, approvals)
│   └── demo/           # CLI demo entry point
├── docs/
│   ├── pitch.md        # One-page pitch for evaluators
│   ├── architecture.md # Detailed architecture diagram and decisions
│   └── belo-setup.md   # How to connect Belo MCP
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
| **Innovation (20%)** | First-class HITL (human-in-the-loop) financial agent using Belo MCP; rule engine makes the agent auditable, not just autonomous |
| **Technical viability (20%)** | Full end-to-end flow working in demo mode; Belo MCP swap-in requires only env vars |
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

*Built with Belo MCP + Claude + Twin Stablecoins · Hackathon 30X × Makers · Nov 27–29, 2026*
