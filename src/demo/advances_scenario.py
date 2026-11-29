"""Escenario UC-01b (guion del PRD §7). Determinista: sin LLM ni credenciales; corre sobre MockBeloClient."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from src.agent.tools import AgentTools
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine

TRIP, PERSON = "V-01", "p-001"
GASTOS = [
    {"expense_id": "g1", "category": "hospedaje", "amount_cop": "700000", "merchant": "Hotel Andino", "receipt_id": "F-101"},
    {"expense_id": "g2", "category": "transporte", "amount_cop": "300000", "merchant": "Taxis Bogotá", "receipt_id": "F-102"},
    {"expense_id": "g3", "category": "alimentacion", "amount_cop": "200000", "merchant": "Restaurante Sol", "receipt_id": "F-103"},
]
VENTA = "3000000"


def _ask(prompt: str) -> bool:
    return input(f"{prompt} [y/N] › ").strip().lower() in ("y", "yes", "s", "si", "sí")


def _show(title: str, result: dict) -> None:
    print(f"\n── {title}")
    exp = result.get("explanation")
    if exp:
        print(f"   Qué: {exp['what']}\n   Por qué: {exp['why']}")
        if exp["amount_cop"]:
            print(f"   Monto: {int(exp['amount_cop']):,} COP".replace(",", "."))
        if exp["tx_id"]:
            print(f"   tx_id: {exp['tx_id']}")


def run_advances_demo(rules_path: Path, approve: Callable[[str], bool] = _ask) -> None:
    belo = MockBeloClient()
    tools = AgentTools(belo, RuleEngine(rules_path))

    def call(name: str, **kw) -> dict:
        return json.loads(tools.execute(name, kw))

    print(f"Viaje {TRIP}: enviar el anticipo a {PERSON}")
    pending = call("girar_anticipo", person_id=PERSON, trip_id=TRIP)
    if "status" not in pending:
        print(f"[error] {pending.get('error')} Actualiza config/rules.yaml desde config/rules.example.yaml.")
        return
    _show("1. Regla del rol y solicitud de aprobación", pending)
    issued = tools.confirm_pending_approval(approve("¿Apruebas el anticipo?"))
    _show("2. Resultado del anticipo", issued)
    if issued["status"] != "issued":
        return
    advance_id = issued["advance"]["advance_id"]

    reg = call("registrar_gastos", advance_id=advance_id, expenses=GASTOS)
    print(f"\n── 3. Gastos registrados: deducible {reg['deductible_total']} COP, no deducible {reg['non_deductible_total']} COP")

    liq = call("liquidar_anticipo", advance_id=advance_id, sale_value_cop=VENTA)
    _show("4. Liquidación «con utilidad»", liq)
    if liq["status"] == "pending_approval":
        liq = tools.confirm_pending_approval(approve("¿Apruebas la liquidación?"))
        _show("5. Resultado de la liquidación", liq)

    _show("6. Segundo envío del mismo viaje", call("girar_anticipo", person_id=PERSON, trip_id=TRIP))
    print(f"\nCuenta empresa: {belo.accounts['local'].balance:,.0f} COLt · persona: {belo.accounts['persona:' + PERSON].balance:,.0f} COLt")
