"""Mock Belo client for demo mode — simulates the Belo MCP/API without real credentials."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal


@dataclass
class Account:
    id: str
    label: str
    currency: str
    balance: Decimal
    earn_yield: bool = False


@dataclass
class Transaction:
    id: str
    from_account: str
    to_account: str
    amount: Decimal
    currency: str
    description: str
    timestamp: str
    status: str = "completed"


@dataclass
class MockBeloClient:
    """In-memory Belo simulation for hackathon demo."""

    accounts: dict[str, Account] = field(default_factory=dict)
    transactions: list[Transaction] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.accounts = {
            "operating": Account("operating", "Operating Account", "USDC", Decimal("1_200.00")),
            "savings": Account("savings", "Savings (Yield)", "USDC", Decimal("3_400.00"), earn_yield=True),
            "taxes": Account("taxes", "Tax Reserve", "USDC", Decimal("800.00")),
        }

    # --- Read operations ---

    def get_balance(self, account_id: str) -> dict:
        acc = self.accounts.get(account_id)
        if not acc:
            return {"error": f"Account '{account_id}' not found"}
        return {
            "account_id": acc.id,
            "label": acc.label,
            "balance": str(acc.balance),
            "currency": acc.currency,
            "earn_yield": acc.earn_yield,
        }

    def list_accounts(self) -> list[dict]:
        return [self.get_balance(aid) for aid in self.accounts]

    def get_transactions(self, account_id: str, limit: int = 10) -> list[dict]:
        txs = [t for t in self.transactions if account_id in (t.from_account, t.to_account)]
        return [vars(t) for t in txs[-limit:]]

    # --- Write operations (require approval above threshold) ---

    def transfer(self, from_account: str, to_account: str, amount: Decimal, description: str) -> dict:
        src = self.accounts.get(from_account)
        dst = self.accounts.get(to_account)
        if not src:
            return {"error": f"Source account '{from_account}' not found"}
        if not dst:
            return {"error": f"Destination account '{to_account}' not found"}
        if src.balance < amount:
            return {"error": f"Insufficient funds: {src.balance} {src.currency} available"}

        src.balance -= amount
        dst.balance += amount

        tx = Transaction(
            id=str(uuid.uuid4())[:8],
            from_account=from_account,
            to_account=to_account,
            amount=amount,
            currency=src.currency,
            description=description,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        self.transactions.append(tx)
        return {"transaction_id": tx.id, "status": "completed", "amount": str(amount), "currency": tx.currency}

    def pay_external(self, from_account: str, merchant: str, amount: Decimal, currency: str) -> dict:
        src = self.accounts.get(from_account)
        if not src:
            return {"error": f"Account '{from_account}' not found"}
        if src.balance < amount:
            return {"error": f"Insufficient funds: {src.balance} {src.currency} available"}

        src.balance -= amount
        tx = Transaction(
            id=str(uuid.uuid4())[:8],
            from_account=from_account,
            to_account=f"external:{merchant}",
            amount=amount,
            currency=currency,
            description=f"Payment to {merchant}",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        self.transactions.append(tx)
        return {"transaction_id": tx.id, "status": "completed", "merchant": merchant, "amount": str(amount)}

    def receive_income(self, account_id: str, amount: Decimal, currency: str, source: str) -> dict:
        acc = self.accounts.get(account_id)
        if not acc:
            return {"error": f"Account '{account_id}' not found"}
        acc.balance += amount
        tx = Transaction(
            id=str(uuid.uuid4())[:8],
            from_account=f"external:{source}",
            to_account=account_id,
            amount=amount,
            currency=currency,
            description=f"Income from {source}",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        self.transactions.append(tx)
        return {"transaction_id": tx.id, "status": "completed", "amount": str(amount), "source": source}
