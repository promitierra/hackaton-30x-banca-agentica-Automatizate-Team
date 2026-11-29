from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class TxState(str, Enum):
    CREATED = "created"
    PENDING = "pending"
    CONFIRMED = "confirmed"
    UNKNOWN = "unknown"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


VALID_TRANSITIONS: dict[TxState, set[TxState]] = {
    TxState.CREATED: {TxState.PENDING, TxState.FAILED},
    TxState.PENDING: {TxState.CONFIRMED, TxState.UNKNOWN, TxState.FAILED},
    TxState.UNKNOWN: {TxState.CONFIRMED, TxState.FAILED},
    TxState.FAILED: {TxState.ROLLED_BACK},
    TxState.CONFIRMED: {TxState.ROLLED_BACK},
    TxState.ROLLED_BACK: set(),
}


@dataclass
class Transaction:
    tx_id: str
    operation_type: str
    amount: float
    currency: str
    state: TxState = TxState.CREATED
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    idempotency_key: str = ""
    metadata: dict = field(default_factory=dict)
    history: list[dict] = field(default_factory=list)

    def transition(self, new_state: TxState, reason: str = "") -> None:
        allowed = VALID_TRANSITIONS.get(self.state, set())
        if new_state not in allowed:
            raise InvalidTransitionError(
                f"Cannot transition from {self.state} to {new_state}"
            )
        self.history.append(
            {
                "from": self.state,
                "to": new_state,
                "at": datetime.now(timezone.utc).isoformat(),
                "reason": reason,
            }
        )
        self.state = new_state
        self.updated_at = datetime.now(timezone.utc)

    @property
    def is_terminal(self) -> bool:
        return self.state in {TxState.CONFIRMED, TxState.ROLLED_BACK}

    @property
    def needs_rollback(self) -> bool:
        return self.state == TxState.FAILED


class InvalidTransitionError(Exception):
    pass


class TransactionManager:
    def __init__(self) -> None:
        self._store: dict[str, Transaction] = {}

    def create(
        self,
        operation_type: str,
        amount: float,
        currency: str,
        idempotency_key: str,
        metadata: Optional[dict] = None,
    ) -> Transaction:
        tx = Transaction(
            tx_id=str(uuid.uuid4()),
            operation_type=operation_type,
            amount=amount,
            currency=currency,
            idempotency_key=idempotency_key,
            metadata=metadata or {},
        )
        self._store[tx.tx_id] = tx
        return tx

    def get(self, tx_id: str) -> Optional[Transaction]:
        return self._store.get(tx_id)

    def transition(self, tx_id: str, new_state: TxState, reason: str = "") -> Transaction:
        tx = self._store[tx_id]
        tx.transition(new_state, reason)
        return tx

    def rollback(self, tx_id: str, reason: str = "rollback requested") -> Transaction:
        tx = self._store[tx_id]
        if tx.state == TxState.CONFIRMED:
            tx.transition(TxState.ROLLED_BACK, reason)
            return tx
        if tx.state != TxState.FAILED:
            tx.transition(TxState.FAILED, "pre-rollback failure")
        tx.transition(TxState.ROLLED_BACK, reason)
        return tx

    def execute_atomic(self, steps: list[dict]) -> list[Transaction]:
        """
        Run a list of operation dicts atomically.
        Each step: {operation_type, amount, currency, idempotency_key, fn}
        On any failure, roll back all prior confirmed steps.
        """
        from .idempotency import IdempotencyCache

        cache = IdempotencyCache()
        created: list[Transaction] = []
        try:
            for step in steps:
                ikey = step["idempotency_key"]
                cached = cache.get(ikey)
                if cached:
                    created.append(cached)
                    continue

                tx = self.create(
                    operation_type=step["operation_type"],
                    amount=step["amount"],
                    currency=step["currency"],
                    idempotency_key=ikey,
                    metadata=step.get("metadata"),
                )
                self.transition(tx.tx_id, TxState.PENDING)
                created.append(tx)
                step["fn"](tx)
                self.transition(tx.tx_id, TxState.CONFIRMED)
                cache.set(ikey, tx)
        except Exception as exc:
            for tx in reversed(created):
                if tx.state != TxState.ROLLED_BACK:
                    try:
                        self.rollback(tx.tx_id, reason=str(exc))
                    except Exception:
                        pass
            raise
        return created
