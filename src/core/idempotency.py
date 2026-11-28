from __future__ import annotations

import hashlib
import time
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .state_machine import Transaction


def make_idempotency_key(
    user_id: str,
    operation_type: str,
    amount: float,
    currency: str,
) -> str:
    """SHA-256 key scoped to the current minute — duplicates within 60s reuse the cache."""
    minute_bucket = int(time.time()) // 60
    raw = f"{user_id}:{operation_type}:{amount}:{currency}:{minute_bucket}"
    return hashlib.sha256(raw.encode()).hexdigest()


class IdempotencyCache:
    """In-process cache; replace with Redis for production."""

    def __init__(self) -> None:
        self._store: dict[str, "Transaction"] = {}

    def get(self, key: str) -> Optional["Transaction"]:
        return self._store.get(key)

    def set(self, key: str, tx: "Transaction") -> None:
        self._store[key] = tx

    def has(self, key: str) -> bool:
        return key in self._store


# Module-level singleton shared across the agent session
_global_cache = IdempotencyCache()


def get_cache() -> IdempotencyCache:
    return _global_cache
