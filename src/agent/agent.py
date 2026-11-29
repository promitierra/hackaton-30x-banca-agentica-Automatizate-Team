"""AutoPilot Financiero — core agent loop using Claude with Belo tools."""

from __future__ import annotations

import os
from pathlib import Path

import anthropic

from src.agent.tools import TOOL_DEFINITIONS, AgentTools
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine

SYSTEM_PROMPT = """You are AutoPilot Financiero, a financial AI agent for Latin American freelancers and entrepreneurs.

You manage money on behalf of the user using the Belo financial platform. Your personality is:
- Clear and concise: always explain what you did in plain language
- Cautious: never execute an operation above the approval threshold without explicit user approval
- Transparent: after every action, tell the user what happened, why, and how much money was involved

Rules you must always follow:
1. Before paying any merchant or transferring money, check the rules first (use the tools).
2. If an operation needs approval, call request_human_approval and STOP — do not execute until approved.
3. After every set of operations, give a plain-language summary in the user's language (Spanish by default).
4. Never invent balances or transactions — only report what the tools return.
5. If a tool returns an error, explain it clearly and suggest what the user can do.

Anticipos (girar_anticipo, registrar_gastos, liquidar_anticipo, listar_pendientes):
- NEVER calculate or pass amounts such as saldo, comisión or giro: the tools return them; you only explain them.
- girar_anticipo and some liquidations return pending_approval: call request_human_approval, then STOP; the app collects the human approval.
- Explain every result (including rejections and blocks) from its "explanation" field: what was done, why (rule) and how much, with tx_id.

Format for summaries:
- Start with what happened (income received, payment made, etc.)
- List each operation with amount and destination
- End with current balances
- Use simple language, no financial jargon
"""


class AutoPilotAgent:
    def __init__(self, rules_path: Path | None = None) -> None:
        self._client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        rules_path = rules_path or Path("config/rules.yaml")
        self._belo = MockBeloClient()
        self._rules = RuleEngine(rules_path)
        self._tools = AgentTools(self._belo, self._rules)
        self._conversation: list[dict] = []
        self._pending_explanation: str | None = None

    def chat(self, user_message: str) -> str:
        self._pending_explanation = None
        self._conversation.append({"role": "user", "content": user_message})

        while True:
            response = self._client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=TOOL_DEFINITIONS,
                messages=self._conversation,
            )

            # Accumulate assistant turn
            assistant_content = response.content
            self._conversation.append({"role": "assistant", "content": assistant_content})

            if response.stop_reason == "end_turn":
                # Extract final text reply
                for block in assistant_content:
                    if hasattr(block, "text"):
                        return block.text
                return ""

            if response.stop_reason == "tool_use":
                tool_results = []
                approval_requested = False

                for block in assistant_content:
                    if block.type != "tool_use":
                        continue

                    result_content = self._tools.execute(block.name, block.input)

                    # Check if Claude is requesting human approval — pause for CLI interaction
                    if block.name == "request_human_approval":
                        approval_requested = True
                        self._pending_explanation = str(block.input.get("operation_summary", ""))

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_content,
                    })

                self._conversation.append({"role": "user", "content": tool_results})

                if approval_requested:
                    # Return early so the CLI can prompt the user and then call confirm_approval()
                    return "__APPROVAL_REQUESTED__"

            else:
                # Unexpected stop reason
                break

        return "Algo salió mal. Por favor intentá de nuevo."

    def pending_explanation(self) -> str | None:
        """Devuelve el texto que debe explicarse por voz antes de pedir aprobación."""
        return self._pending_explanation

    def confirm_approval(self, approved: bool) -> str:
        """Called after the user responds to an approval request."""
        result = self._tools.confirm_pending_approval(approved)
        # Feed the approval result back into the conversation
        self._conversation.append({
            "role": "user",
            "content": f"Human approval decision: {'APPROVED' if approved else 'REJECTED'}. Result: {result}",
        })
        # Continue the agent loop
        return self.chat("Por favor continuá con el resumen de lo que pasó.")
