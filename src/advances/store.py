"""Registro en memoria de casos, gastos y claves de negocio (sin persistencia en la demo)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from src.advances.models import Advance, AdvanceState, Expense


class AdvanceStore:
    def __init__(self) -> None:
        self._cases: dict[str, Advance] = {}
        self._by_trip: dict[str, str] = {}
        self._expenses: dict[str, dict[str, Expense]] = {}
        self._keys: dict[str, tuple[Decimal, dict]] = {}
        self.audit: list[dict] = []

    # --- claves de negocio (sin tiempo; viven mientras viva el proceso) ---

    def replay(self, key: str, amount: Decimal) -> dict | None:
        """Respuesta original si la clave ya se ejecutó con el mismo monto; ValueError si el monto difiere."""
        entry = self._keys.get(key)
        if entry is None:
            return None
        if entry[0] != amount:
            raise ValueError("idempotency_conflict")
        return entry[1]

    def remember(self, key: str, amount: Decimal, response: dict) -> None:
        self._keys[key] = (amount, response)

    # --- casos ---

    def add_case(self, case: Advance) -> None:
        self._cases[case.advance_id] = case
        self._by_trip[case.trip_id] = case.advance_id
        self._expenses[case.advance_id] = {}

    def get(self, advance_id: str) -> Advance | None:
        return self._cases.get(advance_id)

    def by_trip(self, trip_id: str) -> Advance | None:
        advance_id = self._by_trip.get(trip_id)
        return self._cases[advance_id] if advance_id else None

    def open_cases(self, person_id: str | None = None) -> list[Advance]:
        return [
            c for c in self._cases.values()
            if c.state == AdvanceState.EMITIDO and (person_id is None or c.person_id == person_id)
        ]

    # --- gastos ---

    def add_expenses(self, advance_id: str, expenses: list[Expense]) -> list[str]:
        """Un gasto con un expense_id ya registrado se ignora; devuelve esos ids."""
        book = self._expenses[advance_id]
        ignored = [e.expense_id for e in expenses if e.expense_id in book]
        for exp in expenses:
            book.setdefault(exp.expense_id, exp)
        return ignored

    def expenses(self, advance_id: str) -> list[Expense]:
        return list(self._expenses.get(advance_id, {}).values())

    # --- auditoría (RNF-04) ---

    def log(self, event: str, at: datetime, **data: object) -> None:
        self.audit.append({"event": event, "at": at.isoformat(), **{k: str(v) for k, v in data.items()}})
