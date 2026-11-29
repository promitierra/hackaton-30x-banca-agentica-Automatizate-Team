"""Modelos de las respuestas reales del Belo MCP (formato observado el 2026-11-28).

Los montos son strings decimales; se validan como Decimal pero se serializan como str.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, field_validator


class Earned(BaseModel):
    total: Decimal
    today: Decimal
    month: Decimal


class Yield(BaseModel):
    rate: str  # porcentaje como string, p. ej. "3.32%"
    extraYield: str | None = None
    totalYield: str | None = None


class Balance(BaseModel):
    currencyCode: str
    name: str
    type: Literal["crypto", "stablecoin", "fiat_token"]
    decimals: int
    available: Decimal
    earned: Earned
    yield_: Yield | None = None

    model_config = {"populate_by_name": True}

    @classmethod
    def from_belo(cls, raw: dict) -> "Balance":
        data = dict(raw)
        data["yield_"] = data.pop("yield", None)
        return cls(**data)


class TransferNetwork(BaseModel):
    addressType: str
    minAmount: Decimal | None = None
    maxAmount: Decimal | None = None
    fee: Decimal
    available: bool

    @field_validator("minAmount", "maxAmount", mode="before")
    @classmethod
    def _empty_is_none(cls, v: object) -> object:
        # Belo devuelve "" cuando no hay límite
        return None if v == "" else v


class DepositAddress(BaseModel):
    currencyCode: str
    network: str  # minúsculas aquí ("avalanche"); addressType usa mayúsculas
    value: str

    @property
    def address_type(self) -> str:
        return self.network.upper()


class CopDestination(BaseModel):
    """Destino de un giro COP: el mock usa person_id; Belo real, el belotag."""

    person_id: str
    belotag: str
