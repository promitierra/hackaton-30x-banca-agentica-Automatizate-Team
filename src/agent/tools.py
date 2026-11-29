"""Claude tool definitions that wrap the Belo client and rule engine."""

from __future__ import annotations

import json
from decimal import Decimal

from src.belo.mock import MockBeloClient
from src.core import TransactionManager, TxState, get_cache, make_idempotency_key
from src.rules.engine import Decision, RuleEngine

TOOL_DEFINITIONS = [
    {
        "name": "get_account_balances",
        "description": "Returns current balances for all Belo accounts, including USDC equivalent for multi-currency accounts.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "get_transactions",
        "description": "Returns recent transactions for a specific account.",
        "input_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "string", "description": "Account ID: operating, savings, taxes, or local"},
                "limit": {"type": "integer", "description": "Number of transactions to return (default 10)"},
            },
            "required": ["account_id"],
        },
    },
    {
        "name": "get_fx_quote",
        "description": "Gets a live FX quote between two currencies (USDC, USDT, ARGt, COLt, BRAt, MEXt, etc.). Use before any swap to show the user the rate.",
        "input_schema": {
            "type": "object",
            "properties": {
                "from_currency": {"type": "string", "description": "Source currency (e.g. USDC, ARGt, COLt)"},
                "to_currency": {"type": "string", "description": "Target currency"},
                "amount": {"type": "number", "description": "Amount to convert"},
            },
            "required": ["from_currency", "to_currency", "amount"],
        },
    },
    {
        "name": "swap_currency",
        "description": "Converts one currency to another via Belo FX (e.g. USDC → COLt for local expenses). Always get a quote first. Requires approval if above threshold.",
        "input_schema": {
            "type": "object",
            "properties": {
                "from_account": {"type": "string", "description": "Source account ID"},
                "from_currency": {"type": "string", "description": "Currency to sell (e.g. USDC)"},
                "to_currency": {"type": "string", "description": "Currency to buy (e.g. COLt, ARGt)"},
                "amount": {"type": "number", "description": "Amount of from_currency to convert"},
            },
            "required": ["from_account", "from_currency", "to_currency", "amount"],
        },
    },
    {
        "name": "receive_income",
        "description": "Records incoming income and splits it across accounts according to the user's allocation rules.",
        "input_schema": {
            "type": "object",
            "properties": {
                "amount": {"type": "number", "description": "Amount received in USDC"},
                "source": {"type": "string", "description": "Who sent the payment (client name, platform, etc.)"},
            },
            "required": ["amount", "source"],
        },
    },
    {
        "name": "pay_merchant",
        "description": "Pays a merchant or service. Checks rules first — may require user approval.",
        "input_schema": {
            "type": "object",
            "properties": {
                "merchant": {"type": "string", "description": "Merchant or service name"},
                "amount": {"type": "number", "description": "Amount in USDC"},
                "from_account": {"type": "string", "description": "Account to pay from (default: operating)"},
            },
            "required": ["merchant", "amount"],
        },
    },
    {
        "name": "request_human_approval",
        "description": "Asks the user to approve an operation before executing it. Use for any operation flagged as NEEDS_APPROVAL.",
        "input_schema": {
            "type": "object",
            "properties": {
                "operation_summary": {"type": "string", "description": "Plain-language description of what the agent wants to do"},
                "amount": {"type": "number", "description": "Amount involved in the operation"},
                "reason": {"type": "string", "description": "Why approval is needed"},
            },
            "required": ["operation_summary", "amount", "reason"],
        },
    },
]


USER_ID = "demo-user"


class AgentTools:
    def __init__(self, belo: MockBeloClient, rules: RuleEngine) -> None:
        self._belo = belo
        self._rules = rules
        self._pending_approval: dict | None = None
        self._tx_manager = TransactionManager()
        self._idempotency_cache = get_cache()

    def execute(self, tool_name: str, tool_input: dict) -> str:
        handler = getattr(self, f"_tool_{tool_name}", None)
        if handler is None:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
        return json.dumps(handler(**tool_input), ensure_ascii=False, indent=2)

    def _tool_get_account_balances(self) -> list:
        return self._belo.list_accounts()

    def _tool_get_transactions(self, account_id: str, limit: int = 10) -> list:
        return self._belo.get_transactions(account_id, limit)

    def _tool_get_fx_quote(self, from_currency: str, to_currency: str, amount: float) -> dict:
        return self._belo.get_fx_quote(from_currency, to_currency, amount)

    def _tool_swap_currency(self, from_account: str, from_currency: str, to_currency: str, amount: float) -> dict:
        amt = Decimal(str(amount))
        decision = self._rules.evaluate_transfer(amt, f"Swap {from_currency} → {to_currency}")
        if decision.decision == Decision.NEEDS_APPROVAL:
            self._pending_approval = {"type": "swap", "from_account": from_account, "from_currency": from_currency, "to_currency": to_currency, "amount": amount}
            return {"status": "pending_approval", "reason": decision.reason, "action_required": "Call request_human_approval before proceeding."}
        return self._belo.swap(from_account, from_currency, to_currency, amount)

    def _tool_receive_income(self, amount: float, source: str) -> dict:
        total = Decimal(str(amount))
        splits = self._rules.compute_income_split(total)
        results = []

        def _run_split(split: dict):
            def _fn(tx):
                result = self._belo.transfer(
                    "operating", split["account"], split["amount"],
                    f"Income split from {source}"
                )
                if isinstance(result, dict) and "error" in result:
                    raise RuntimeError(result["error"])
            return _fn

        deposit_result = self._belo.receive_income("operating", total, "USDC", source)
        if isinstance(deposit_result, dict) and "error" in deposit_result:
            return {"error": deposit_result["error"], "status": "failed"}

        steps = [
            {
                "operation_type": f"income_split_{split['account']}",
                "amount": float(split["amount"]),
                "currency": "USDC",
                "idempotency_key": make_idempotency_key(
                    USER_ID, f"income_split_{split['account']}", float(split["amount"]), "USDC"
                ),
                "fn": _run_split(split),
            }
            for split in splits
        ]

        try:
            txs = self._tx_manager.execute_atomic(steps)
            for split, tx in zip(splits, txs):
                results.append({
                    "account": split["account"],
                    "label": split["label"],
                    "amount": str(split["amount"]),
                    "percentage": split["percentage"],
                    "status": tx.state,
                    "tx_id": tx.tx_id,
                })
        except Exception as exc:
            return {"error": str(exc), "status": "rolled_back"}

        return {
            "total_received": str(total),
            "source": source,
            "splits": results,
            "message": f"Income of {total} USDC from {source} split according to your rules.",
        }

    def _tool_pay_merchant(self, merchant: str, amount: float, from_account: str = "operating") -> dict:
        amt = Decimal(str(amount))
        decision = self._rules.evaluate_payment(merchant, amt)
        if decision.decision == Decision.NEEDS_APPROVAL:
            self._pending_approval = {"merchant": merchant, "amount": amount, "from_account": from_account}
            return {
                "status": "pending_approval",
                "reason": decision.reason,
                "action_required": "Call request_human_approval before proceeding.",
            }

        ikey = make_idempotency_key(USER_ID, "pay_merchant", amount, "USDC")
        cached = self._idempotency_cache.get(ikey)
        if cached:
            return {"status": "duplicate", "tx_id": cached.tx_id, "note": "Duplicate request — returning cached result."}

        tx = self._tx_manager.create("pay_merchant", amount, "USDC", ikey)
        try:
            self._tx_manager.transition(tx.tx_id, TxState.PENDING)
            result = self._belo.pay_external(from_account, merchant, amt, "USDC")
            if isinstance(result, dict) and "error" in result:
                self._tx_manager.rollback(tx.tx_id, reason=result["error"])
                return {"error": result["error"], "status": "rolled_back", "tx_id": tx.tx_id}
            self._tx_manager.transition(tx.tx_id, TxState.CONFIRMED)
            self._idempotency_cache.set(ikey, tx)
            result["tx_id"] = tx.tx_id
            return result
        except Exception as exc:
            self._tx_manager.rollback(tx.tx_id, reason=str(exc))
            return {"error": str(exc), "status": "rolled_back", "tx_id": tx.tx_id}

    def _tool_request_human_approval(self, operation_summary: str, amount: float, reason: str) -> dict:
        # In a real implementation this would send a push notification / WhatsApp message.
        # In demo mode it prompts on the CLI — the demo.cli module handles the response.
        return {
            "status": "approval_requested",
            "operation_summary": operation_summary,
            "amount": amount,
            "reason": reason,
            "note": "DEMO MODE: the CLI will prompt the user for Y/N approval.",
        }

    def confirm_pending_approval(self, approved: bool) -> dict:
        if not self._pending_approval:
            return {"error": "No pending operation to confirm."}
        op = self._pending_approval
        self._pending_approval = None
        if not approved:
            return {"status": "rejected", "message": "Operation cancelled by user."}

        if op.get("type") == "swap":
            result = self._belo.swap(op["from_account"], op["from_currency"], op["to_currency"], op["amount"])
            if "error" not in result:
                result["status"] = "approved_and_executed"
            return result

        ikey = make_idempotency_key(USER_ID, "pay_merchant_approved", op["amount"], "USDC")
        tx = self._tx_manager.create("pay_merchant_approved", op["amount"], "USDC", ikey)
        try:
            self._tx_manager.transition(tx.tx_id, TxState.PENDING)
            result = self._belo.pay_external(
                op["from_account"], op["merchant"], Decimal(str(op["amount"])), "USDC"
            )
            if isinstance(result, dict) and "error" in result:
                self._tx_manager.rollback(tx.tx_id, reason=result["error"])
                return {"error": result["error"], "status": "rolled_back", "tx_id": tx.tx_id}
            self._tx_manager.transition(tx.tx_id, TxState.CONFIRMED)
            self._idempotency_cache.set(ikey, tx)
            result["status"] = "approved_and_executed"
            result["tx_id"] = tx.tx_id
            return result
        except Exception as exc:
            self._tx_manager.rollback(tx.tx_id, reason=str(exc))
            return {"error": str(exc), "status": "rolled_back", "tx_id": tx.tx_id}
