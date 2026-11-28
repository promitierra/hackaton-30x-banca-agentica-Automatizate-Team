import json
from pathlib import Path

from src.agent.tools import AgentTools
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine


def test_receive_income_happy_path() -> None:
    tools = AgentTools(MockBeloClient(), RuleEngine(Path("config/rules.example.yaml")))
    result = json.loads(tools.execute("receive_income", {"amount": 1000.0, "source": "Test"}))
    assert result["splits"][0]["status"] == "confirmed", result
