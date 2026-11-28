import json
from pathlib import Path

import src.core.idempotency as idem
from src.agent.tools import AgentTools
from src.belo.mock import MockBeloClient
from src.core.idempotency import IdempotencyCache, make_idempotency_key
from src.rules.engine import RuleEngine


def _key(monkeypatch, now: float, **kwargs) -> str:
    monkeypatch.setattr(idem.time, "time", lambda: now)
    return make_idempotency_key("u", "pay", 100.0, "COP", **kwargs)


def test_beneficiary_changes_key(monkeypatch) -> None:
    assert _key(monkeypatch, 1000, beneficiary="ana") != _key(monkeypatch, 1000, beneficiary="luis")
    assert _key(monkeypatch, 1000, beneficiary="ana") == _key(monkeypatch, 1000, beneficiary="ana")


def test_window_key_changes_after_a_minute(monkeypatch) -> None:
    assert _key(monkeypatch, 1000) != _key(monkeypatch, 1061)


def test_reference_key_ignores_time_and_amount(monkeypatch) -> None:
    monkeypatch.setattr(idem.time, "time", lambda: 1000)
    first = make_idempotency_key("u", "liquidacion", 100.0, "COP", reference="anticipo-1")
    monkeypatch.setattr(idem.time, "time", lambda: 999_999)
    later = make_idempotency_key("u", "liquidacion", 250.0, "COP", reference="anticipo-1")
    other = make_idempotency_key("u", "liquidacion", 100.0, "COP", reference="anticipo-2")
    assert first == later
    assert first != other


def test_same_amount_to_different_merchants_is_not_duplicate(monkeypatch) -> None:
    monkeypatch.setattr(idem.time, "time", lambda: 1000)
    monkeypatch.setattr("src.agent.tools.get_cache", lambda: IdempotencyCache())
    tools = AgentTools(MockBeloClient(), RuleEngine(Path("config/rules.example.yaml")))
    first = json.loads(tools.execute("pay_merchant", {"merchant": "Figma", "amount": 5.0}))
    second = json.loads(tools.execute("pay_merchant", {"merchant": "GitHub", "amount": 5.0}))
    repeat = json.loads(tools.execute("pay_merchant", {"merchant": "figma", "amount": 5.0}))
    assert first.get("status") != "duplicate", first
    assert second.get("status") != "duplicate", second
    assert repeat["status"] == "duplicate", repeat
