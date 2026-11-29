"""Funciones puras de clasificación y liquidación. Sin red ni acceso a Belo."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from src.advances.config import RoleConfig
from src.advances.models import Advance, Category, ClassifiedExpense, Expense, Settlement

_ZERO = Decimal(0)


def _cop(value: Decimal) -> Decimal:
    """COLt tiene 0 decimales: redondeo ROUND_HALF_UP al entero."""
    return value.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def classify(expenses: list[Expense], topes: dict[str, Decimal]) -> list[ClassifiedExpense]:
    """Clasifica en orden de registro. El exceso del gasto que cruza el tope se separa como no deducible."""
    used: dict[str, Decimal] = {}
    out: list[ClassifiedExpense] = []
    for exp in expenses:
        category = exp.category.strip().lower()
        if category not in {c.value for c in Category}:
            out.append(ClassifiedExpense(expense=exp, deductible=False, reason=f"categoría no válida: '{exp.category}'"))
        elif exp.receipt_id is None:
            out.append(ClassifiedExpense(expense=exp, deductible=False, reason="sin soporte"))
        elif exp.amount_cop <= 0:
            out.append(ClassifiedExpense(expense=exp, deductible=False, reason="monto inválido (<= 0)"))
        else:
            room = max(_ZERO, topes[category] - used.get(category, _ZERO))
            ok = min(exp.amount_cop, room)
            used[category] = used.get(category, _ZERO) + ok
            if ok:
                out.append(ClassifiedExpense(expense=exp.model_copy(update={"amount_cop": ok}), deductible=True))
            if exp.amount_cop > ok:
                reason = f"excede el tope de {category} ({topes[category]} COP)"
                out.append(ClassifiedExpense(
                    expense=exp.model_copy(update={"amount_cop": exp.amount_cop - ok}),
                    deductible=False,
                    reason=reason,
                ))
    return out


def settle(
    advance: Advance,
    classified: list[ClassifiedExpense],
    sale_value: Decimal,
    role_cfg: RoleConfig,
    tolerancia_pct: Decimal,
    umbral_giro_cop: Decimal,
) -> Settlement:
    anticipo = advance.amount_cop
    deductible = sum((c.expense.amount_cop for c in classified if c.deductible), _ZERO)
    non_deductible = sum((c.expense.amount_cop for c in classified if not c.deductible and c.expense.amount_cop > 0), _ZERO)
    saldo = deductible - anticipo
    utilidad = sale_value - deductible
    comision = _cop(role_cfg.comision_pct / 100 * max(utilidad, role_cfg.base_minima_cop))
    neto = saldo + comision
    giro = _cop(max(_ZERO, neto))
    pending = _cop(max(_ZERO, -neto))

    reasons: list[str] = []
    if saldo > 0 and (anticipo == 0 or saldo / anticipo * 100 > tolerancia_pct):
        reasons.append(f"el exceso sobre el anticipo supera la tolerancia de {tolerancia_pct} %")
    if giro > umbral_giro_cop:
        reasons.append(f"el giro final ({giro} COP) supera el umbral de {umbral_giro_cop} COP")
    if non_deductible > 0:
        reasons.append("hay gastos no deducibles")
    if pending > 0:
        reasons.append("queda saldo pendiente")

    return Settlement(
        advance_id=advance.advance_id,
        sale_value_cop=sale_value,
        deductible_total=deductible,
        non_deductible_total=non_deductible,
        saldo=saldo,
        utilidad=utilidad,
        comision=comision,
        giro_final=giro,
        pending_balance_cop=pending,
        needs_approval=bool(reasons),
        approval_reasons=reasons,
    )
