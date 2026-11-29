"""Rule engine: validates operations against user-defined rules before execution."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any

import yaml


class Decision(str, Enum):
    AUTO_APPROVE = "auto_approve"
    NEEDS_APPROVAL = "needs_approval"
    BLOCKED = "blocked"


@dataclass
class RuleDecision:
    decision: Decision
    reason: str
    operation: dict[str, Any]


class RuleEngine:
    def __init__(self, rules_path: Path) -> None:
        with rules_path.open() as f:
            self._rules = yaml.safe_load(f)
        self._threshold = Decimal(str(self._rules["approval_threshold_usd"]))

    @property
    def allocation(self) -> list[dict]:
        return self._rules.get("allocation", [])

    @property
    def auto_pay_list(self) -> list[dict]:
        return self._rules.get("auto_pay", [])

    @property
    def budgets(self) -> dict[str, float]:
        return self._rules.get("budgets", {})

    @property
    def anticipos(self) -> dict | None:
        return self._rules.get("anticipos")

    def evaluate_transfer(self, amount: Decimal, description: str) -> RuleDecision:
        op = {"type": "transfer", "amount": str(amount), "description": description}
        if amount <= self._threshold:
            return RuleDecision(Decision.AUTO_APPROVE, f"Amount {amount} USDC is within the auto-approve threshold ({self._threshold} USDC)", op)
        return RuleDecision(Decision.NEEDS_APPROVAL, f"Amount {amount} USDC exceeds your approval threshold ({self._threshold} USDC)", op)

    def evaluate_payment(self, merchant: str, amount: Decimal) -> RuleDecision:
        op = {"type": "payment", "merchant": merchant, "amount": str(amount)}
        for rule in self.auto_pay_list:
            if rule["merchant"].lower() == merchant.lower():
                max_amt = Decimal(str(rule["max_amount_usd"]))
                if amount <= max_amt:
                    return RuleDecision(Decision.AUTO_APPROVE, f"{merchant} is in your auto-pay list (max {max_amt} USDC, this charge is {amount} USDC)", op)
                return RuleDecision(Decision.NEEDS_APPROVAL, f"{merchant} is in your auto-pay list but this charge ({amount} USDC) exceeds the allowed max ({max_amt} USDC)", op)
        if amount <= self._threshold:
            return RuleDecision(Decision.AUTO_APPROVE, f"Payment of {amount} USDC to {merchant} is within the auto-approve threshold", op)
        return RuleDecision(Decision.NEEDS_APPROVAL, f"Payment of {amount} USDC to unknown merchant '{merchant}' requires your approval", op)

    def compute_income_split(self, total: Decimal) -> list[dict]:
        splits = []
        for rule in self.allocation:
            pct = Decimal(str(rule["percentage"])) / 100
            splits.append({
                "account": rule["account"],
                "label": rule["label"],
                "amount": (total * pct).quantize(Decimal("0.01")),
                "percentage": rule["percentage"],
            })
        return splits
