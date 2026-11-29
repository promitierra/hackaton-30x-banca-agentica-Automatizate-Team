"""Lógica de UC-01b: giro del anticipo, gastos, liquidación y aprobación. Todo monto lo calcula el código."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Callable

from pydantic import ValidationError

from src.advances.calc import classify, settle
from src.advances.config import AdvancesConfig
from src.advances.models import Advance, AdvanceState, Expense, PendingCase, Settlement
from src.advances.store import AdvanceStore
from src.belo.mock import MockBeloClient
from src.belo.models import CopDestination
from src.core import TransactionManager, TxState


def explanation(what: str, why: str, amount_cop: Decimal | None = None, tx_id: str | None = None) -> dict:
    """RF-09: los campos los arma el código; el modelo solo redacta."""
    return {"what": what, "why": why, "amount_cop": None if amount_cop is None else str(amount_cop), "tx_id": tx_id}


class AdvanceService:
    def __init__(
        self,
        cfg: AdvancesConfig,
        belo: MockBeloClient,
        store: AdvanceStore | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.cfg = cfg
        self.store = store or AdvanceStore()
        self._belo = belo
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._tx = TransactionManager()
        self.pending: dict[str, dict] = {}  # clave de negocio -> operación en espera de aprobación

    @staticmethod
    def _error(msg: str) -> dict:
        return {"status": "error", "error": msg, "explanation": explanation("Operación bloqueada", msg)}

    # --- giro del anticipo ---

    def girar(self, person_id: str, trip_id: str) -> dict:
        person = self.cfg.person(person_id)
        if person is None:
            return {"status": "rejected", "error": "persona no autorizada",
                    "explanation": explanation("Anticipo bloqueado", f"{person_id} no está en la lista de autorizados")}
        amount = self.cfg.roles[person.role].anticipo_cop
        key = f"giro_anticipo:{trip_id}"

        case = self.store.by_trip(trip_id)
        if case is not None:
            if case.person_id != person_id or case.amount_cop != amount:
                raise ValueError("idempotency_conflict")
            return {"status": "duplicate", "advance": case.model_dump(mode="json"),
                    "explanation": explanation("Segundo envío bloqueado", f"el viaje {trip_id} ya tiene un caso ({case.state.value}); no se movió dinero", amount, case.advance_id)}

        if key not in self.pending:
            self.pending[key] = {"kind": "giro", "person_id": person_id, "trip_id": trip_id, "role": person.role, "amount": amount}
        op = self.pending[key]
        if op["person_id"] != person_id or op["amount"] != amount:
            raise ValueError("idempotency_conflict")
        return {"status": "pending_approval", "key": key, "person_id": person_id, "role": person.role,
                "amount_cop": str(amount), "reason": "anticipo de rol",
                "explanation": explanation("Anticipo en espera de aprobación", f"regla del rol '{person.role}': anticipo de {amount} COP; todo anticipo requiere aprobación", amount)}

    # --- gastos ---

    def registrar_gastos(self, advance_id: str, raw_expenses: list[dict]) -> dict:
        adv = self.store.get(advance_id)
        if adv is None or adv.state != AdvanceState.EMITIDO:
            return self._error("el anticipo no existe o no está EMITIDO")
        if f"liquidacion:{advance_id}" in self.pending:
            return self._error("hay una liquidación pendiente de aprobación; resuélvela antes de registrar más gastos")
        valid: list[Expense] = []
        invalid: list[dict] = []
        for raw in raw_expenses:
            try:
                valid.append(Expense.model_validate(raw))
            except ValidationError as exc:
                invalid.append({"expense": raw, "error": exc.errors()[0]["msg"]})
        ignored = self.store.add_expenses(advance_id, valid)
        classified = classify(self.store.expenses(advance_id), self.cfg.topes_categoria_cop)
        return {
            "status": "registered",
            "expenses": [c.model_dump(mode="json") for c in classified],
            "invalid": invalid,
            "ignored_duplicates": ignored,
            "deductible_total": str(sum((c.expense.amount_cop for c in classified if c.deductible), Decimal(0))),
            "non_deductible_total": str(sum((c.expense.amount_cop for c in classified if not c.deductible), Decimal(0))),
        }

    # --- liquidación ---

    def liquidar(self, advance_id: str, sale_value_cop: str) -> dict:
        adv = self.store.get(advance_id)
        if adv is None:
            return self._error("el anticipo no existe")
        try:
            sale = Decimal(sale_value_cop)
        except InvalidOperation:
            return self._error("sale_value_cop no es un número")
        if not sale.is_finite() or sale < 0:
            return self._error("sale_value_cop debe ser un número >= 0")
        expenses = self.store.expenses(advance_id)
        role_cfg = self.cfg.roles[adv.role]
        st = settle(adv, classify(expenses, self.cfg.topes_categoria_cop), sale, role_cfg, self.cfg.tolerancia_pct, self.cfg.umbral_giro_cop)

        key = f"liquidacion:{advance_id}"
        original = self.store.replay(key, st.giro_final)
        if original is not None:
            return {**original, "status": "duplicate",
                    "explanation": explanation("Segunda liquidación bloqueada", "el anticipo ya está LIQUIDADO; no se movió dinero", st.giro_final, original.get("tx_id"))}
        if adv.state != AdvanceState.EMITIDO:
            return self._error("el anticipo no está EMITIDO")
        if not expenses:
            return self._error("no hay gastos registrados")

        if st.needs_approval:
            queued = self.pending.get(key)
            if queued is not None and queued["settlement"] != st:
                return self._error("ya hay una liquidación distinta pendiente de aprobación; resuélvela primero")
            self.pending[key] = {"kind": "liquidacion", "advance_id": advance_id, "settlement": st}
            return {"status": "pending_approval", "key": key, "settlement": st.model_dump(mode="json"),
                    "explanation": explanation("Liquidación en espera de aprobación", "; ".join(st.approval_reasons), st.giro_final)}
        return self._close(adv, st, approver=None)

    def _close(self, adv: Advance, st: Settlement, approver: str | None) -> dict:
        key = f"liquidacion:{adv.advance_id}"
        tx_id = None
        if st.giro_final > 0:
            tx, error = self._transfer(key, "liquidacion", st.giro_final, adv.person_id)
            if error:
                return {"status": "rolled_back", "error": error, "tx_id": tx.tx_id,
                        "explanation": explanation("Giro final fallido", f"{error}; el caso sigue EMITIDO", st.giro_final, tx.tx_id)}
            tx_id = tx.tx_id
        now = self._clock()
        adv.state, adv.closed_at, adv.settlement = AdvanceState.LIQUIDADO, now, st
        adv.pending_balance_cop = st.pending_balance_cop
        if approver:
            adv.approved_by, adv.approved_at = approver, now
        why = f"comisión {self.cfg.roles[adv.role].comision_pct} % sobre max(utilidad, base mínima) + saldo {st.saldo}"
        response = {"status": "settled", "settlement": st.model_dump(mode="json"), "tx_id": tx_id,
                    "explanation": explanation("Liquidación cerrada", why, st.giro_final, tx_id)}
        self.store.remember(key, st.giro_final, response)
        self.store.log("liquidacion", now, advance_id=adv.advance_id, tx_id=tx_id, rule=why, approver=approver, giro=st.giro_final)
        return response

    # --- aprobación (la invoca la app, nunca el modelo) ---

    def resolve(self, key: str, approved: bool, approver: str) -> dict:
        op = self.pending.pop(key, None)
        if op is None:
            return {"error": "No hay operación de anticipos pendiente."}
        if op["kind"] == "giro":
            return self._resolve_giro(key, op, approved, approver)
        adv = self.store.get(op["advance_id"])
        if not approved:
            self.store.log("liquidacion_rechazada", self._clock(), advance_id=adv.advance_id, approver=approver)
            return {"status": "rejected", "explanation": explanation("Liquidación rechazada", "el aprobador la rechazó; el caso sigue EMITIDO, sin movimiento", op["settlement"].giro_final)}
        return self._close(adv, op["settlement"], approver)

    def _resolve_giro(self, key: str, op: dict, approved: bool, approver: str) -> dict:
        amount = op["amount"]
        if not approved:
            self.store.log("giro_rechazado", self._clock(), trip_id=op["trip_id"], approver=approver)
            return {"status": "rejected", "explanation": explanation("Anticipo rechazado", "el aprobador lo rechazó; no se creó el caso ni se movió dinero", amount)}
        tx, error = self._transfer(key, "giro_anticipo", amount, op["person_id"])
        if error:
            return {"status": "rolled_back", "error": error, "tx_id": tx.tx_id,
                    "explanation": explanation("Anticipo fallido", f"{error}; no se creó el caso", amount, tx.tx_id)}
        now = self._clock()
        adv = Advance(advance_id=tx.tx_id, trip_id=op["trip_id"], person_id=op["person_id"], role=op["role"],
                      amount_cop=amount, state=AdvanceState.EMITIDO, opened_at=now, approved_by=approver, approved_at=now)
        self.store.add_case(adv)
        rule = f"regla del rol '{op['role']}': anticipo de {amount} COP"
        response = {"status": "issued", "advance": adv.model_dump(mode="json"), "tx_id": tx.tx_id,
                    "explanation": explanation("Anticipo enviado; caso EMITIDO abierto", rule, amount, tx.tx_id)}
        self.store.log("giro_anticipo", now, advance_id=adv.advance_id, tx_id=tx.tx_id, rule=rule, approver=approver)
        return response

    def _transfer(self, key: str, operation: str, amount: Decimal, person_id: str):
        tx = self._tx.create(operation, float(amount), "COLt", key)
        try:
            self._tx.transition(tx.tx_id, TxState.PENDING)
            dest = CopDestination(person_id=person_id, belotag=self.cfg.person(person_id).belotag)
            result = self._belo.transfer_cop(dest, amount)
            if "error" in result:
                raise RuntimeError(result["error"])
            self._tx.transition(tx.tx_id, TxState.CONFIRMED)
            return tx, None
        except Exception as exc:
            self._tx.rollback(tx.tx_id, reason=str(exc))
            return tx, str(exc)

    # --- consulta ---

    def pendientes(self, person_id: str | None = None) -> list[dict]:
        now = self._clock()
        return [
            PendingCase(advance_id=c.advance_id, trip_id=c.trip_id, person_id=c.person_id, amount_cop=c.amount_cop,
                        days_open=(now - c.opened_at).days,
                        expenses_registered=len(self.store.expenses(c.advance_id))).model_dump(mode="json")
            for c in self.store.open_cases(person_id)
        ]
