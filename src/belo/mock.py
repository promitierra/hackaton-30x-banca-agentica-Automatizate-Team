"""Mock Belo client — simulates Belo MCP/API + Twin stablecoins without real credentials.

Supported currencies mirror the real Belo + Twin integration:
  USDC, USDT               — global stablecoins
  ARGt, BRAt, COLt, MEXt  — Twin local stablecoins (pegged 1:1 to local currency)
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from src.belo.models import Balance, CopDestination, DepositAddress, TransferNetwork

# Approximate FX rates to USDC (for demo — real Belo uses live oracle prices)
FX_RATES: dict[str, Decimal] = {
    "USDC": Decimal("1.0"),
    "USDT": Decimal("1.0"),
    "ARGt": Decimal("0.00096"),    # ~1 ARS = 0.00096 USDC  (≈ 1 040 ARS/USDC)
    "BRAt": Decimal("0.175"),      # ~1 BRL = 0.175 USDC
    "COLt": Decimal("0.00023"),    # ~1 COP = 0.00023 USDC  (≈ 4 350 COP/USDC)
    "MEXt": Decimal("0.049"),      # ~1 MXN = 0.049 USDC
    "PERt": Decimal("0.267"),      # ~1 PEN = 0.267 USDC
    "CHLt": Decimal("0.00105"),    # ~1 CLP = 0.00105 USDC
}

CURRENCY_SYMBOLS: dict[str, str] = {
    "USDC": "USDC", "USDT": "USDT",
    "ARGt": "ARS", "BRAt": "BRL", "COLt": "COP",
    "MEXt": "MXN", "PERt": "PEN", "CHLt": "CLP",
}


@dataclass
class Account:
    id: str
    label: str
    currency: str
    balance: Decimal
    earn_yield: bool = False
    apy: Decimal = Decimal("0")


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
    """In-memory Belo + Twin simulation for the hackathon demo."""

    accounts: dict[str, Account] = field(default_factory=dict)
    transactions: list[Transaction] = field(default_factory=list)
    company_account: str = "local"  # origen de los giros COP (anticipos)

    def __post_init__(self) -> None:
        self.accounts = {
            "operating": Account("operating", "Operating Account", "USDC", Decimal("1_200.00")),
            "savings": Account("savings", "Savings (Yield)", "USDC", Decimal("3_400.00"), earn_yield=True, apy=Decimal("5.5")),
            "taxes": Account("taxes", "Tax Reserve", "USDC", Decimal("800.00")),
            # Local currency account — ARGt/COLt depending on user country
            "local": Account("local", "Local Currency (COLt)", "COLt", Decimal("2_600_000"), earn_yield=False),
        }

    # --- FX helpers ---

    def get_fx_rate(self, from_currency: str, to_currency: str) -> Decimal:
        """Returns how many `to_currency` units equal 1 `from_currency` unit."""
        from_usd = FX_RATES.get(from_currency, Decimal("1"))
        to_usd = FX_RATES.get(to_currency, Decimal("1"))
        return (from_usd / to_usd).quantize(Decimal("0.000001"))

    def convert_amount(self, amount: Decimal, from_currency: str, to_currency: str) -> Decimal:
        rate = self.get_fx_rate(from_currency, to_currency)
        return (amount * rate).quantize(Decimal("0.01"))

    # --- Read operations ---

    def get_balance(self, account_id: str) -> dict:
        acc = self.accounts.get(account_id)
        if not acc:
            return {"error": f"Account '{account_id}' not found"}
        usdc_equiv = self.convert_amount(acc.balance, acc.currency, "USDC")
        result = {
            "account_id": acc.id,
            "label": acc.label,
            "balance": str(acc.balance),
            "currency": acc.currency,
            "usdc_equivalent": str(usdc_equiv),
            "earn_yield": acc.earn_yield,
        }
        if acc.earn_yield:
            result["apy_percent"] = str(acc.apy)
        return result

    def list_accounts(self) -> list[dict]:
        return [self.get_balance(aid) for aid in self.accounts]

    def get_transactions(self, account_id: str, limit: int = 10) -> list[dict]:
        txs = [t for t in self.transactions if account_id in (t.from_account, t.to_account)]
        return [vars(t) for t in txs[-limit:]]

    def get_fx_quote(self, from_currency: str, to_currency: str, amount: float) -> dict:
        """Get a live FX quote (40-second lock in real Belo)."""
        amt = Decimal(str(amount))
        converted = self.convert_amount(amt, from_currency, to_currency)
        rate = self.get_fx_rate(from_currency, to_currency)
        return {
            "from_currency": from_currency,
            "to_currency": to_currency,
            "from_amount": str(amt),
            "to_amount": str(converted),
            "rate": str(rate),
            "rate_valid_seconds": 40,
            "note": "DEMO: rate is approximate. Real Belo locks for 40 seconds.",
        }

    # --- Respuestas con el formato real del Belo MCP ---

    def get_balances(self) -> dict:
        """Equivalente a belo_get_balances: saldo por moneda, agregando las cuentas del mock."""
        totals: dict[str, Decimal] = {}
        for acc in self.accounts.values():
            totals[acc.currency] = totals.get(acc.currency, Decimal("0")) + acc.balance
        decimals = {"USDC": 6, "USDT": 6, "ARGt": 2, "BRAt": 2, "MEXt": 2, "PERt": 2, "COLt": 0, "CHLt": 0}
        kinds = {"USDC": "stablecoin", "USDT": "stablecoin"}
        rows = []
        for code, total in totals.items():
            d = decimals.get(code, 2)
            zero = f"{Decimal(0):.{d}f}"
            rows.append(Balance.from_belo({
                "currencyCode": code,
                "name": code,
                "type": kinds.get(code, "fiat_token"),
                "decimals": d,
                "available": f"{total:.{d}f}",
                "earned": {"total": zero, "today": zero, "month": zero},
                "yield": {"rate": "0.00%"},
            }).model_dump(mode="json", by_alias=False))
        return {"data": rows}

    def get_transfer_networks(self, currency: str) -> dict:
        """Equivalente a belo_get_transfer_networks (valores observados para USDT)."""
        nets = [("BELOTAG", "", "0"), ("POLYGON", "1", "1"), ("AVALANCHE", "1", "1"), ("TRON", "5", "2")]
        return {"currency": currency, "networks": [
            TransferNetwork(addressType=a, minAmount=m, maxAmount="", fee=f, available=True).model_dump(mode="json")
            for a, m, f in nets
        ]}

    def get_deposit_addresses(self, currency: str | None = None) -> dict:
        """Equivalente a belo_get_deposit_addresses (dirección de ejemplo, no real)."""
        addr = DepositAddress(currencyCode="USDT", network="avalanche", value="0x" + "0" * 40)
        rows = [addr] if currency in (None, "USDT") else []
        return {"data": [r.model_dump(mode="json") for r in rows]}

    # --- Write operations ---

    def transfer(self, from_account: str, to_account: str, amount: Decimal, description: str) -> dict:
        src = self.accounts.get(from_account)
        dst = self.accounts.get(to_account)
        if not src:
            return {"error": f"Source account '{from_account}' not found"}
        if not dst:
            return {"error": f"Destination account '{to_account}' not found"}
        if src.balance < amount:
            return {"error": f"Insufficient funds: {src.balance} {src.currency} available, {amount} requested"}

        src.balance -= amount

        # Handle cross-currency transfer via FX
        if src.currency != dst.currency:
            converted = self.convert_amount(amount, src.currency, dst.currency)
            dst.balance += converted
            received_str = f"{converted} {dst.currency}"
        else:
            dst.balance += amount
            received_str = f"{amount} {dst.currency}"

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
        return {
            "transaction_id": tx.id,
            "status": "completed",
            "sent": f"{amount} {src.currency}",
            "received": received_str,
        }

    def transfer_cop(self, destino: "CopDestination", monto: Decimal) -> dict:
        """Giro en COLt (1:1 con COP) desde la cuenta de la empresa. Mock: cuenta `persona:{person_id}` creada al primer giro."""
        dest_id = f"persona:{destino.person_id}"
        if dest_id not in self.accounts:
            self.accounts[dest_id] = Account(dest_id, f"Persona {destino.person_id}", "COLt", Decimal("0"))
        return self.transfer(self.company_account, dest_id, monto, f"Giro COP a {destino.person_id}")

    def swap(self, from_account: str, from_currency: str, to_currency: str, amount: float) -> dict:
        """Swap currencies within an account (Belo FX conversion)."""
        amt = Decimal(str(amount))
        src = self.accounts.get(from_account)
        if not src:
            return {"error": f"Account '{from_account}' not found"}
        if src.balance < amt:
            return {"error": f"Insufficient funds: {src.balance} {src.currency}"}

        converted = self.convert_amount(amt, from_currency, to_currency)
        src.balance -= amt
        # Create a destination account for the new currency if needed
        dest_id = f"{from_account}_{to_currency.lower()}"
        if dest_id not in self.accounts:
            self.accounts[dest_id] = Account(dest_id, f"{to_currency} account", to_currency, Decimal("0"))
        self.accounts[dest_id].balance += converted

        tx = Transaction(
            id=str(uuid.uuid4())[:8],
            from_account=from_account,
            to_account=dest_id,
            amount=amt,
            currency=from_currency,
            description=f"Swap {from_currency} → {to_currency}",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        self.transactions.append(tx)
        return {
            "transaction_id": tx.id,
            "status": "completed",
            "swapped": f"{amt} {from_currency}",
            "received": f"{converted} {to_currency}",
            "rate": str(self.get_fx_rate(from_currency, to_currency)),
        }

    def pay_external(self, from_account: str, merchant: str, amount: Decimal, currency: str) -> dict:
        src = self.accounts.get(from_account)
        if not src:
            return {"error": f"Account '{from_account}' not found"}
        if src.balance < amount:
            return {"error": f"Insufficient funds: {src.balance} {src.currency}"}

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
        return {
            "transaction_id": tx.id,
            "status": "completed",
            "merchant": merchant,
            "amount": str(amount),
            "currency": currency,
        }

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
        return {
            "transaction_id": tx.id,
            "status": "completed",
            "amount": str(amount),
            "currency": currency,
            "source": source,
        }
