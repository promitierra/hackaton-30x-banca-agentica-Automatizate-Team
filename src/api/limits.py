"""Límites por usuario y bloqueo de envíos concurrentes duplicados."""

from __future__ import annotations

import hashlib
import json
import math
import os
import threading
import time
from collections import defaultdict, deque
from contextlib import contextmanager
from typing import Any, Iterator

_WINDOW_SECONDS = 60


class DuplicateSubmissionError(RuntimeError):
    """Ya hay una request idéntica en vuelo para este usuario."""


class RateLimiter:
    """Ventana deslizante en memoria: suficiente para una instancia, no para un cluster."""

    def __init__(
        self,
        speech_per_minute: int = 10,
        live_session_per_minute: int = 20,
        *,
        clock: Any = time.monotonic,
    ) -> None:
        self._limits = {
            "speech": max(0, speech_per_minute),
            "live_session": max(0, live_session_per_minute),
        }
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._clock = clock

    @classmethod
    def from_env(cls) -> RateLimiter:
        def positive(name: str, default: str) -> int:
            try:
                return max(0, int(os.getenv(name, default)))
            except ValueError:
                return int(default)

        return cls(
            speech_per_minute=positive("SOL_RATE_SPEECH_PER_MINUTE", "10"),
            live_session_per_minute=positive("SOL_RATE_SESSIONS_PER_MINUTE", "20"),
        )

    def check(self, user: str, operation: str) -> str | None:
        """Devuelve segundos de espera cuando excede el límite; si no, registra el uso."""
        limit = self._limits[operation]
        now = float(self._clock())
        with self._lock:
            hits = self._hits[(user, operation)]
            while hits and hits[0] <= now - _WINDOW_SECONDS:
                hits.popleft()
            if len(hits) >= limit:
                return str(max(1, math.ceil(_WINDOW_SECONDS - (now - hits[0]))))
            hits.append(now)
            return None


class InFlightGuard:
    """Impide el doble clic mientras la operación idéntica sigue en curso."""

    def __init__(self) -> None:
        self._active: set[str] = set()
        self._lock = threading.Lock()

    @contextmanager
    def guard(self, key: str) -> Iterator[None]:
        with self._lock:
            if key in self._active:
                raise DuplicateSubmissionError("An identical request is already in flight.")
            self._active.add(key)
        try:
            yield
        finally:
            with self._lock:
                self._active.discard(key)


def payload_key(user: str, payload: dict[str, Any]) -> str:
    """Hash estable del payload; nunca incluye la clave de la API ni se registra."""
    encoded = json.dumps(
        {"user": user, **payload}, sort_keys=True, ensure_ascii=False, default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
