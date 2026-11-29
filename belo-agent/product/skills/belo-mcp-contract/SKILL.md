---
name: belo-mcp-contract
description: "The Belo tool surface used by Belo Agent: local tool names, the real Belo MCP tool names, read versus write access, mock versus live behaviour, and money formats. Load before adding, renaming, or calling any Belo operation."
---

# Belo MCP contract

Two surfaces exist and they are **not** the same. Confusing them is the most common
integration bug in this project.

## Surface A — the agent's local tools (`src/agent/tools.py`)

These are the tools the Claude loop can call. Dispatch is dynamic: a tool named `X`
maps to the method `_tool_X`.

| Tool | Access | Notes |
|---|---|---|
| `get_account_balances` | read | All accounts, USDC equivalent for multi-currency |
| `get_transactions` | read | `account_id`, `limit` (default 10) |
| `get_fx_quote` | read | Always quote before a swap |
| `swap_currency` | write | Runs through the rule engine; may return `pending_approval` |
| `receive_income` | write | Splits atomically by allocation rules |
| `pay_merchant` | write | Rule engine decides auto-approve vs approval |
| `request_human_approval` | write (gate) | Pauses execution and records the pending operation |

`confirm_pending_approval(approved: bool)` is **not** a tool definition. It is a method the
agent loop calls after the human answers. Do not expose it as a tool.

## Surface B — the real Belo MCP (`https://b2b.belo.app/mcp`)

Declared in `.mcp.json`. Smaller and differently named:

| MCP tool | Description |
|---|---|
| `get_balance` | Account balances |
| `convert_currency` | Swap with a live quote |
| `prepare_payment` | Prepares a payment; requires user approval before executing |
| `get_transactions` | Movement history |

Mapping when wiring the real MCP:

- `get_account_balances` → `get_balance`
- `swap_currency` → `convert_currency` (quote first, then convert)
- `pay_merchant` → `prepare_payment` then approval then execution
- `get_transactions` → `get_transactions`
- `receive_income` → no direct MCP equivalent: it is a composition of a deposit
  observation plus local splits.

Never assume a local tool has a 1:1 MCP counterpart. Check `docs/belo-api.md` first.

## Mock versus live

- Today there is no live client: `MockBeloClient` (`src/belo/mock.py`) is the only client.
  It is deterministic and returns fixed balances and FX rates. The demo runs on it.
- The live client is target design; `BELO_API_KEY` is not read yet (issue #25). When it lands,
  the key must come from the environment only.
- A change must not make the demo depend on the live client. `python -m src.demo.cli` must
  work with no key.

## Money formats

- Base accounting currency: **USDC**.
- Twin stablecoins: `ARGt`, `COLt`, `BRAt`, `MEXt`, plus `USDT`.
- Amounts are `Decimal`, quantized to `0.01` for splits. Never compare floats.
- `float` is accepted at the tool boundary and converted immediately
  (`Decimal(str(amount))`). Never let a `float` reach a comparison.

## FX rules

1. Quote before swapping. Always.
2. Show the rate to the user before executing above the threshold.
3. A quote is not a reservation; re-quote if the operation was paused for approval.

## Adding or changing a tool

1. Add the definition to `TOOL_DEFINITIONS` with a precise description — the model reads it.
2. Add `_tool_<name>` with the same signature as `input_schema`.
3. Route every write through `TransactionManager` and the rule engine.
4. Add at least one case to `tests/`.
5. If the tool can move money above the threshold, it must be able to return
   `pending_approval` and name `request_human_approval` as the required next action.
6. Update `docs/belo-api.md` when the real MCP mapping changes.
