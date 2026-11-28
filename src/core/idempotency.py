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
    *,
    beneficiary: str = "",
    reference: str | None = None,
) -> str:
    """Clave SHA-256 de idempotencia.

    Con `reference` (id de negocio: viaje, anticipo) la clave es permanente: no depende
    del monto ni del tiempo. Sin `reference` se acota al minuto actual e incluye al
    beneficiario, para que pagos iguales a destinos distintos no choquen.
    """
    if reference is not None:
        raw = f"ref:{user_id}:{operation_type}:{reference}"
    else:
        minute_bucket = int(time.time()) // 60
        raw = f"win:{user_id}:{operation_type}:{beneficiary}:{amount}:{currency}:{minute_bucket}"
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
