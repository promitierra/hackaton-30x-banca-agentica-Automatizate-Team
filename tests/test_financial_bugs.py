"""Tests for financial core bugs found by adversarial audit.

Each test is written to FAIL before the fix and PASS after.
"""

import json
from pathlib import Path
from decimal import Decimal

from src.agent.tools import AgentTools, USER_ID
from src.belo.mock import MockBeloClient
from src.core.idempotency import IdempotencyCache, make_idempotency_key, get_cache
from src.core.state_machine import (
    TransactionManager, TxState, Transaction, InvalidTransitionError, VALID_TRANSITIONS,
)
from src.rules.engine import RuleEngine


def test_pay_merchant_insufficient_funds_not_confirmed() -> None:
    """Bug #1: a failed payment must not be recorded as CONFIRMED."""
    from unittest.mock import patch

    client = MockBeloClient()
    tools = AgentTools(client, RuleEngine(Path("config/rules.example.yaml")))

    # Monkeypatch pay_external to return an error
    def failing_pay(from_account, merchant, amount, currency):
        return {"error": f"Insufficient funds: 0 {currency} available"}
    client.pay_external = failing_pay

    result = json.loads(tools.execute("pay_merchant", {"merchant": "Figma", "amount": 10.0}))
    assert "error" in result, result
    assert result.get("status") == "rolled_back", result


def test_run_split_checks_transfer_return() -> None:
    """Bug #2: _run_split must check transfer return value and raise on error."""
    from unittest.mock import patch

    client = MockBeloClient()
    tools = AgentTools(client, RuleEngine(Path("config/rules.example.yaml")))

    # Monkeypatch transfer to return an error
    original_transfer = client.transfer
    def failing_transfer(from_account, to_account, amount, description):
        return {"error": "Insufficient funds: 0 USDC available, 500 requested"}
    client.transfer = failing_transfer

    result = json.loads(tools.execute("receive_income", {"amount": 1000.0, "source": "Test"}))
    assert "error" in result or result.get("status") == "rolled_back", result


def test_rollback_from_confirmed() -> None:
    """Bug #3: CONFIRMED transactions must be rollbackable."""
    tm = TransactionManager()
    tx = tm.create("test", 10.0, "USDC", "key1")
    tm.transition(tx.tx_id, TxState.PENDING)
    tm.transition(tx.tx_id, TxState.CONFIRMED)
    assert tx.state == TxState.CONFIRMED
    # Should not raise
    rolled = tm.rollback(tx.tx_id, reason="test rollback")
    assert rolled.state == TxState.ROLLED_BACK, rolled.state


def test_execute_atomic_tracks_tx_before_fn() -> None:
    """Bug #4a: tx must be tracked before fn is called, even if fn raises."""
    tm = TransactionManager()

    def failing_fn(tx):
        raise RuntimeError("step failed")

    steps = [
        {
            "operation_type": "step1",
            "amount": 10.0,
            "currency": "USDC",
            "idempotency_key": "key1",
            "fn": failing_fn,
        }
    ]
    try:
        tm.execute_atomic(steps)
    except RuntimeError:
        pass
    # The tx must be tracked (in the store) even though fn raised
    assert len(tm._store) == 1, f"expected 1 tx in store, got {len(tm._store)}"
    tx = list(tm._store.values())[0]
    # The tx should be rolled back (not stuck in PENDING)
    assert tx.state == TxState.ROLLED_BACK, f"tx state: {tx.state}"


def test_execute_atomic_rolls_back_confirmed_steps() -> None:
    """Bug #4b: CONFIRMED steps must be rolled back on failure."""
    tm = TransactionManager()
    results = []

    def ok_fn(tx):
        results.append("ok")

    def fail_fn(tx):
        raise RuntimeError("step2 failed")

    steps = [
        {
            "operation_type": "step1",
            "amount": 10.0,
            "currency": "USDC",
            "idempotency_key": "key1",
            "fn": ok_fn,
        },
        {
            "operation_type": "step2",
            "amount": 20.0,
            "currency": "USDC",
            "idempotency_key": "key2",
            "fn": fail_fn,
        },
    ]
    try:
        tm.execute_atomic(steps)
    except RuntimeError:
        pass
    # step1 should be rolled back (not confirmed)
    tx1 = list(tm._store.values())[0]
    assert tx1.state == TxState.ROLLED_BACK, f"step1 state: {tx1.state}"


def test_receive_income_checks_return() -> None:
    """Bug #5: receive_income must check the return value."""
    from unittest.mock import patch

    client = MockBeloClient()
    tools = AgentTools(client, RuleEngine(Path("config/rules.example.yaml")))

    def failing_receive(account_id, amount, currency, source):
        return {"error": f"Account '{account_id}' not found"}
    client.receive_income = failing_receive

    result = json.loads(tools.execute("receive_income", {"amount": 1000.0, "source": "Test"}))
    assert "error" in result, result
