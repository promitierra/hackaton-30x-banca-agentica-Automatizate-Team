"""Sección `anticipos` de rules.yaml. Se valida al cargar: falla al arrancar, no en la primera liquidación."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from src.advances.models import Category


class RoleConfig(BaseModel):
    anticipo_cop: Decimal = Field(ge=0)
    comision_pct: Decimal = Field(ge=0, le=100)
    base_minima_cop: Decimal = Field(ge=0)


class AuthorizedPerson(BaseModel):
    person_id: str = Field(min_length=1)
    role: str
    belotag: str = Field(min_length=1)


class AdvancesConfig(BaseModel):
    tolerancia_pct: Decimal = Field(ge=0, le=100)
    umbral_giro_cop: Decimal = Field(ge=0)  # giro final por encima de esto siempre pide aprobación
    cuenta_empresa: str = Field(min_length=1)
    autorizados: list[AuthorizedPerson]
    roles: dict[str, RoleConfig]
    topes_categoria_cop: dict[str, Decimal]

    @model_validator(mode="after")
    def _check_consistency(self) -> "AdvancesConfig":
        for person in self.autorizados:
            if person.role not in self.roles:
                raise ValueError(f"el rol '{person.role}' de {person.person_id} no existe en 'roles'")
        for field in ("person_id", "belotag"):
            values = [getattr(p, field) for p in self.autorizados]
            if len(values) != len(set(values)):
                raise ValueError(f"'{field}' repetido en 'autorizados'")
        missing = {c.value for c in Category} - set(self.topes_categoria_cop)
        if missing:
            raise ValueError(f"falta el tope de categoría: {sorted(missing)}")
        if any(v < 0 for v in self.topes_categoria_cop.values()):
            raise ValueError("los topes por categoría deben ser >= 0")
        return self

    def person(self, person_id: str) -> AuthorizedPerson | None:
        return next((p for p in self.autorizados if p.person_id == person_id), None)
