"""UC-01b · Anticipos con liquidación (spec §8)."""

import json
import time
from decimal import Decimal
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from src.advances.calc import classify, settle
from src.advances.config import AdvancesConfig
from src.advances.models import Advance, AdvanceState, ClassifiedExpense, Expense
from src.agent.tools import AgentTools
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine

RULES = Path("config/rules.example.yaml")
D = Decimal


def cfg() -> AdvancesConfig:
    return AdvancesConfig.model_validate(yaml.safe_load(RULES.read_text())["anticipos"])


def exp(eid="e1", cat="hospedaje", amount=100_000, receipt="r1") -> Expense:
    return Expense(expense_id=eid, category=cat, amount_cop=D(amount), merchant="M", receipt_id=receipt)


def ce(amount, deductible=True) -> ClassifiedExpense:
    return ClassifiedExpense(expense=exp(amount=amount), deductible=deductible)


def advance() -> Advance:
    from datetime import datetime, timezone
    return Advance(advance_id="a1", trip_id="V-01", person_id="p-001", role="vendedor", amount_cop=D(1_000_000),
                   state=AdvanceState.EMITIDO, opened_at=datetime.now(timezone.utc))


def tools() -> tuple[AgentTools, MockBeloClient]:
    belo = MockBeloClient()
    return AgentTools(belo, RuleEngine(RULES)), belo


def run(t: AgentTools, name: str, **kw) -> dict:
    return json.loads(t.execute(name, kw))


def issue(t: AgentTools, trip="V-01") -> dict:
    assert run(t, "girar_anticipo", person_id="p-001", trip_id=trip)["status"] == "pending_approval"
    return t.confirm_pending_approval(True)


def gastos(ded, nonded=0) -> list[dict]:
    """Gastos que suman `ded` deducible (en lotes bajo tope) y `nonded` sin soporte."""
    rows, n, cats = [], 0, ["hospedaje", "transporte", "alimentacion"]
    caps = {"hospedaje": 700_000, "transporte": 300_000, "alimentacion": 200_000}
    left = ded
    for c in cats:
        take = min(left, caps[c])
        if take:
            rows.append({"expense_id": f"e{n}", "category": c, "amount_cop": str(take), "merchant": "M", "receipt_id": f"r{n}"})
            n += 1
            left -= take
    assert left == 0
    if nonded:
        rows.append({"expense_id": "x", "category": "hospedaje", "amount_cop": str(nonded), "merchant": "M", "receipt_id": None})
    return rows


# --- §8.1 vectores de settle ---

VECTORS = [
    # deducibles, no deducibles, venta, saldo, utilidad, comisión, giro, pendiente, aprobación
    (1_200_000, 0, 3_000_000, 200_000, 1_800_000, 180_000, 380_000, 0, True),
    (1_200_000, 0, 1_100_000, 200_000, -100_000, 10_000, 210_000, 0, True),
    (800_000, 0, 3_000_000, -200_000, 2_200_000, 220_000, 20_000, 0, False),
    (100_000, 0, 150_000, -900_000, 50_000, 10_000, 0, 890_000, True),
    (1_000_000, 50_000, 3_000_000, 0, 2_000_000, 200_000, 200_000, 0, True),
]


@pytest.mark.parametrize("ded,nonded,venta,saldo,util,com,giro,pend,aprob", VECTORS)
def test_settle_vectors(ded, nonded, venta, saldo, util, com, giro, pend, aprob) -> None:
    c = cfg()
    classified = [ce(ded)] + ([ce(nonded, deductible=False)] if nonded else [])
    s = settle(advance(), classified, D(venta), c.roles["vendedor"], c.tolerancia_pct, c.umbral_giro_cop)
    assert (s.saldo, s.utilidad, s.comision, s.giro_final, s.pending_balance_cop, s.needs_approval) == (
        D(saldo), D(util), D(com), D(giro), D(pend), aprob)


def test_settle_rounds_half_up() -> None:
    c = cfg()
    role = c.roles["vendedor"].model_copy(update={"comision_pct": D("10.5")})
    s = settle(advance(), [ce(1_000_000)], D(1_000_001), role, c.tolerancia_pct, c.umbral_giro_cop)  # base mínima domina: 0.105 × 100000
    assert s.comision == D(10_500)
    s = settle(advance(), [ce(1_000_000)], D(1_000_005), role, c.tolerancia_pct, c.umbral_giro_cop)
    assert s.comision == D(10_500)  # max(5, 100000) × 10.5 %


# --- §8.2 classify ---

def test_classify_reasons() -> None:
    topes = cfg().topes_categoria_cop
    out = classify([exp("a", receipt=None), exp("b", cat="ocio"), exp("c", amount=0), exp("d", amount=-5)], topes)
    assert [c.deductible for c in out] == [False] * 4
    assert [c.reason for c in out] == ["sin soporte", "categoría no válida: 'ocio'", "monto inválido (<= 0)", "monto inválido (<= 0)"]


def test_classify_tope_splits_the_crossing_expense() -> None:
    out = classify([exp("a", amount=500_000), exp("b", amount=300_000), exp("c", amount=50_000)], cfg().topes_categoria_cop)
    assert [(c.deductible, c.expense.amount_cop) for c in out] == [
        (True, D(500_000)), (True, D(200_000)), (False, D(100_000)), (False, D(50_000))]


# --- §8.6 config ---

def test_config_rejects_bad_values() -> None:
    raw = yaml.safe_load(RULES.read_text())["anticipos"]
    for mutate in (
        lambda r: r.pop("tolerancia_pct"),
        lambda r: r.pop("umbral_giro_cop"),
        lambda r: r["roles"]["vendedor"].update(comision_pct=150),
        lambda r: r["roles"]["vendedor"].update(anticipo_cop=-1),
        lambda r: r["autorizados"][0].update(role="conductor"),
        lambda r: r["autorizados"].append(dict(r["autorizados"][0], person_id="p-002")),  # belotag repetido
        lambda r: r["topes_categoria_cop"].pop("hospedaje"),
    ):
        bad = json.loads(json.dumps(raw))
        mutate(bad)
        with pytest.raises(ValidationError):
            AdvancesConfig.model_validate(bad)


# --- §8.1b apertura del caso ---

def test_girar_requires_approval_and_moves_nothing_until_then() -> None:
    t, belo = tools()
    pending = run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    assert pending["status"] == "pending_approval" and pending["amount_cop"] == "1000000"
    assert belo.accounts["local"].balance == D(2_600_000)
    issued = t.confirm_pending_approval(True)
    assert issued["status"] == "issued" and issued["advance"]["state"] == "EMITIDO"
    assert issued["advance"]["advance_id"] == issued["tx_id"]
    assert belo.accounts["local"].balance == D(1_600_000)
    assert belo.accounts["persona:p-001"].balance == D(1_000_000)


def test_girar_rejected_creates_no_case() -> None:
    t, belo = tools()
    run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    assert t.confirm_pending_approval(False)["status"] == "rejected"
    assert run(t, "listar_pendientes") == []
    assert belo.accounts["local"].balance == D(2_600_000)


def test_girar_failed_transfer_creates_no_case() -> None:
    t, belo = tools()
    belo.accounts["local"].balance = D(10)
    run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    result = t.confirm_pending_approval(True)
    assert result["status"] == "rolled_back" and "Insufficient" in result["error"]
    assert run(t, "listar_pendientes") == []


def test_girar_unauthorized_person_rejected() -> None:
    t, belo = tools()
    result = run(t, "girar_anticipo", person_id="p-999", trip_id="V-01")
    assert result["status"] == "rejected" and "no autorizada" in result["error"]
    assert t.confirm_pending_approval(True) == {"error": "No pending operation to confirm."}


def test_second_girar_same_trip_returns_original_case() -> None:
    t, belo = tools()
    first = issue(t)
    again = run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    assert again["status"] == "duplicate" and again["advance"]["advance_id"] == first["tx_id"]
    assert belo.accounts["local"].balance == D(1_600_000)


def test_girar_repeated_while_pending_returns_same_request() -> None:
    t, _ = tools()
    a = run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    b = run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    assert a == b
    assert t.confirm_pending_approval(True)["status"] == "issued"
    assert len(run(t, "listar_pendientes")) == 1


def test_listar_pendientes_only_open_cases() -> None:
    t, _ = tools()
    adv = issue(t)["advance"]
    assert run(t, "listar_pendientes", person_id="p-001")[0]["advance_id"] == adv["advance_id"]
    assert run(t, "listar_pendientes", person_id="otro") == []
    run(t, "registrar_gastos", advance_id=adv["advance_id"], expenses=gastos(800_000))
    assert run(t, "liquidar_anticipo", advance_id=adv["advance_id"], sale_value_cop="3000000")["status"] == "settled"
    assert run(t, "listar_pendientes") == []


# --- §8.3 idempotencia ---

def test_girar_same_trip_other_amount_is_conflict() -> None:
    t, _ = tools()
    issue(t)
    t._advances.cfg.roles["vendedor"].anticipo_cop = D(5)
    result = run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    assert (result["status"], result["error"]) == ("error", "idempotency_conflict")
    with pytest.raises(ValueError, match="idempotency_conflict"):
        t._advances.girar("p-001", "V-01")


def test_expense_registered_twice_is_ignored() -> None:
    t, _ = tools()
    adv = issue(t)["advance"]["advance_id"]
    run(t, "registrar_gastos", advance_id=adv, expenses=gastos(100_000))
    out = run(t, "registrar_gastos", advance_id=adv, expenses=gastos(100_000))
    assert out["deductible_total"] == "100000"


def test_liquidar_retry_after_clock_moves_and_second_settlement(monkeypatch) -> None:
    t, belo = tools()
    adv = issue(t)["advance"]["advance_id"]
    run(t, "registrar_gastos", advance_id=adv, expenses=gastos(800_000))
    first = run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="3000000")
    balance = belo.accounts["local"].balance
    monkeypatch.setattr(time, "time", lambda: time.monotonic() + 10_000)
    again = run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="3000000")
    assert again["status"] == "duplicate" and again["tx_id"] == first["tx_id"]
    assert belo.accounts["local"].balance == balance
    with pytest.raises(ValueError, match="idempotency_conflict"):
        t._advances.liquidar(adv, "9999999")
    assert run(t, "liquidar_anticipo", advance_id="nope", sale_value_cop="1")["status"] == "error"


# --- §8.4 aprobación ---

def test_settlement_approved_flow() -> None:
    t, belo = tools()
    adv = issue(t)["advance"]["advance_id"]
    run(t, "registrar_gastos", advance_id=adv, expenses=gastos(1_200_000))
    pending = run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="3000000")
    assert pending["status"] == "pending_approval" and pending["settlement"]["giro_final"] == "380000"
    assert belo.accounts["local"].balance == D(1_600_000)
    done = t.confirm_pending_approval(True, approver="gandhi")
    assert done["status"] == "settled" and done["settlement"]["giro_final"] == "380000"
    assert belo.accounts["local"].balance == D(1_220_000)
    case = t._advances.store.get(adv)
    assert case.state == AdvanceState.LIQUIDADO and case.approved_by == "gandhi" and case.approved_at
    assert any(e["event"] == "liquidacion" and e["approver"] == "gandhi" for e in t._advances.store.audit)


def test_settlement_rejected_stays_emitido() -> None:
    t, belo = tools()
    adv = issue(t)["advance"]["advance_id"]
    run(t, "registrar_gastos", advance_id=adv, expenses=gastos(1_200_000))
    run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="3000000")
    assert t.confirm_pending_approval(False)["status"] == "rejected"
    assert t._advances.store.get(adv).state == AdvanceState.EMITIDO
    assert belo.accounts["local"].balance == D(1_600_000)


def test_model_cannot_approve() -> None:
    t, belo = tools()
    run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    out = run(t, "confirm_pending_approval", approved=True)
    assert "Unknown tool" in out["error"]
    assert belo.accounts["local"].balance == D(2_600_000)
    names = {d["name"] for d in __import__("src.agent.tools", fromlist=["x"]).TOOL_DEFINITIONS}
    assert "confirm_pending_approval" not in names


def test_liquidar_without_expenses_errors() -> None:
    t, _ = tools()
    adv = issue(t)["advance"]["advance_id"]
    assert run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="1000")["status"] == "error"


# --- §8.5 integración ---

def test_end_to_end_con_utilidad_on_mock() -> None:
    t, belo = tools()
    adv = issue(t)["advance"]["advance_id"]
    reg = run(t, "registrar_gastos", advance_id=adv, expenses=gastos(1_200_000))
    assert reg["deductible_total"] == "1200000" and reg["invalid"] == []
    run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="3000000")
    assert t.confirm_pending_approval(True)["status"] == "settled"
    assert belo.accounts["local"].balance == D(2_600_000) - D(1_000_000) - D(380_000)
    assert belo.accounts["persona:p-001"].balance == D(1_380_000)


def test_sobra_anticipo_settles_without_approval() -> None:
    t, belo = tools()
    adv = issue(t)["advance"]["advance_id"]
    run(t, "registrar_gastos", advance_id=adv, expenses=gastos(800_000))
    done = run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="3000000")
    assert done["status"] == "settled" and done["settlement"]["giro_final"] == "20000"


def test_invalid_expense_is_flagged_not_failed() -> None:
    t, _ = tools()
    adv = issue(t)["advance"]["advance_id"]
    out = run(t, "registrar_gastos", advance_id=adv, expenses=[{"expense_id": "z", "category": "hospedaje"}] + gastos(100_000))
    assert len(out["invalid"]) == 1 and out["deductible_total"] == "100000"


def test_girar_retry_after_clock_moves_is_duplicate(monkeypatch) -> None:
    t, belo = tools()
    issue(t)
    balance = belo.accounts["local"].balance
    monkeypatch.setattr(time, "time", lambda: time.monotonic() + 10_000)
    assert run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")["status"] == "duplicate"
    assert belo.accounts["local"].balance == balance


@pytest.mark.parametrize("bad", ["NaN", "-5", "abc", "Infinity"])
def test_liquidar_rejects_bad_sale_value(bad) -> None:
    t, _ = tools()
    adv = issue(t)["advance"]["advance_id"]
    run(t, "registrar_gastos", advance_id=adv, expenses=gastos(100_000))
    assert run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop=bad)["status"] == "error"


def test_only_one_pending_approval_at_a_time() -> None:
    t, belo = tools()
    swap = {"from_account": "operating", "from_currency": "USDC", "to_currency": "COLt", "amount": 500.0}
    assert run(t, "swap_currency", **swap)["status"] == "pending_approval"
    blocked = run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    assert blocked["status"] == "error" and "pendiente" in blocked["error"]
    assert t._advances.pending == {}
    t.confirm_pending_approval(False)
    run(t, "girar_anticipo", person_id="p-001", trip_id="V-01")
    assert run(t, "swap_currency", **swap)["status"] == "error"
    assert t.confirm_pending_approval(True)["status"] == "issued"


def test_pending_settlement_cannot_go_stale() -> None:
    t, belo = tools()
    adv = issue(t)["advance"]["advance_id"]
    run(t, "registrar_gastos", advance_id=adv, expenses=gastos(1_200_000))
    first = run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="3000000")
    assert run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="9000000")["status"] == "error"
    assert run(t, "registrar_gastos", advance_id=adv, expenses=gastos(100_000))["status"] == "error"
    assert run(t, "liquidar_anticipo", advance_id=adv, sale_value_cop="3000000")["settlement"] == first["settlement"]
    assert t.confirm_pending_approval(True)["settlement"]["giro_final"] == "380000"


def test_resubmitted_expense_is_reported_as_ignored() -> None:
    t, _ = tools()
    adv = issue(t)["advance"]["advance_id"]
    run(t, "registrar_gastos", advance_id=adv, expenses=gastos(100_000))
    assert run(t, "registrar_gastos", advance_id=adv, expenses=gastos(100_000))["ignored_duplicates"] == ["e0"]


def test_negative_expense_does_not_hide_non_deductible() -> None:
    c = cfg()
    neg = ClassifiedExpense(expense=exp(amount=-100_000), deductible=False)
    s = settle(advance(), [ce(1_000_000), ce(100_000, deductible=False), neg], D(3_000_000), c.roles["vendedor"], c.tolerancia_pct, c.umbral_giro_cop)
    assert s.non_deductible_total == D(100_000) and s.needs_approval


def test_zero_anticipo_with_excess_needs_approval() -> None:
    c = cfg()
    adv = advance().model_copy(update={"amount_cop": D(0)})
    s = settle(adv, [ce(500_000)], D(3_000_000), c.roles["vendedor"], c.tolerancia_pct, c.umbral_giro_cop)
    assert s.needs_approval


def test_large_giro_needs_approval_even_with_clean_expenses() -> None:
    c = cfg()
    s = settle(advance(), [ce(1_000_000)], D(20_000_000), c.roles["vendedor"], c.tolerancia_pct, c.umbral_giro_cop)
    assert s.giro_final == D(1_900_000) and s.needs_approval
    assert any("umbral" in r for r in s.approval_reasons)
