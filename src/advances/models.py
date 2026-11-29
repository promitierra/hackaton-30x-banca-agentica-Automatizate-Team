"""Esquemas de UC-01b (fuente de verdad). Todo monto es Decimal; en JSON viaja como string."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel


class Category(str, Enum):
    HOSPEDAJE = "hospedaje"
    TRANSPORTE = "transporte"
    ALIMENTACION = "alimentacion"


class AdvanceState(str, Enum):
    EMITIDO = "EMITIDO"
    LIQUIDADO = "LIQUIDADO"


class Expense(BaseModel):
    expense_id: str
    category: str  # texto libre; se valida contra Category al clasificar
    amount_cop: Decimal
    merchant: str
    receipt_id: str | None = None  # None = sin soporte


class ClassifiedExpense(BaseModel):
    expense: Expense
    deductible: bool
    reason: str | None = None  # motivo cuando deductible=False


class Settlement(BaseModel):
    advance_id: str
    sale_value_cop: Decimal
    deductible_total: Decimal
    non_deductible_total: Decimal
    saldo: Decimal  # deducibles − anticipo
    utilidad: Decimal  # venta − deducibles
    comision: Decimal
    giro_final: Decimal  # >= 0
    pending_balance_cop: Decimal  # >= 0
    needs_approval: bool
    approval_reasons: list[str]


class Advance(BaseModel):
    """Caso. EMITIDO = abierto, pendiente por legalizar."""

    advance_id: str  # = tx_id del giro del anticipo
    trip_id: str
    person_id: str
    role: str
    amount_cop: Decimal
    state: AdvanceState
    opened_at: datetime
    closed_at: datetime | None = None
    settlement: Settlement | None = None
    approved_by: str | None = None
    approved_at: datetime | None = None
    pending_balance_cop: Decimal = Decimal(0)


class PendingCase(BaseModel):
    advance_id: str
    trip_id: str
    person_id: str
    amount_cop: Decimal
    days_open: int
    expenses_registered: int
