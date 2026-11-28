import json
from pathlib import Path

from src.agent.tools import AgentTools
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine


def test_receive_income_happy_path() -> None:
    tools = AgentTools(MockBeloClient(), RuleEngine(Path("config/rules.example.yaml")))
    result = json.loads(tools.execute("receive_income", {"amount": 1000.0, "source": "Test"}))
    assert result["splits"][0]["status"] == "confirmed", result


def test_swap_over_threshold_executes_after_approval() -> None:
    tools = AgentTools(MockBeloClient(), RuleEngine(Path("config/rules.example.yaml")))
    swap = {"from_account": "operating", "from_currency": "USDC", "to_currency": "COLt", "amount": 500.0}
    pending = json.loads(tools.execute("swap_currency", swap))
    assert pending["status"] == "pending_approval", pending
    result = tools.confirm_pending_approval(True)
    assert result["status"] == "approved_and_executed", result
    assert "COLt" in result["received"], result
