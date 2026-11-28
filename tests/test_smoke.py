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


def test_belo_real_format_models() -> None:
    from src.belo.models import Balance, TransferNetwork

    bal = Balance.from_belo({
        "currencyCode": "USDT", "name": "Tether USD", "type": "stablecoin", "decimals": 6,
        "available": "0.000000", "earned": {"total": "0", "today": "0", "month": "0"},
        "yield": {"rate": "3.32%", "extraYield": "6.67%", "totalYield": "10.00%"},
    })
    assert bal.yield_ and bal.yield_.totalYield == "10.00%"
    net = TransferNetwork(addressType="BELOTAG", minAmount="", maxAmount="", fee="0", available=True)
    assert net.minAmount is None


def test_mock_real_format_reads() -> None:
    client = MockBeloClient()
    assert {b["currencyCode"] for b in client.get_balances()["data"]} >= {"USDC", "COLt"}
    assert client.get_transfer_networks("USDT")["networks"][0]["addressType"] == "BELOTAG"
    assert client.get_deposit_addresses("USDT")["data"][0]["network"] == "avalanche"
