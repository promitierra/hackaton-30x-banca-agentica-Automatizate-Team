"""Demo CLI — runs the AutoPilot Financiero agent in an interactive terminal session."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _banner() -> None:
    width = min(shutil.get_terminal_size().columns, 72)
    print("=" * width)
    print("  💸  AutoPilot Financiero  ·  Hackathon 30X × Belo".center(width))
    print("  Banca agéntica con control humano y transparencia total".center(width))
    print("=" * width)
    print()


def _ensure_rules() -> Path:
    rules = Path("config/rules.yaml")
    example = Path("config/rules.example.yaml")
    if not rules.exists():
        if example.exists():
            import shutil as sh
            sh.copy(example, rules)
            print(f"[setup] Created config/rules.yaml from example. Edit it to customize your rules.\n")
        else:
            print("[error] config/rules.example.yaml not found. Run from the project root.")
            raise SystemExit(1)
    return rules


def _maybe_speak(text: str) -> None:
    """Explica por voz con Sol si SOL_DEMO_SPEAK=1; si falla, continúa solo con texto."""
    if os.getenv("SOL_DEMO_SPEAK", "0").strip().lower() not in ("1", "true", "yes", "si", "sí"):
        return
    from src.sol.client import SolClient, SolConfigurationError, SolServiceError
    from src.sol.validation import SolValidationError

    print("[voz] Generando explicación con Sol…")
    client = SolClient()
    try:
        result = client.save_speech(text, Path("audio/explicacion.mp3"))
    except (SolConfigurationError, SolServiceError, SolValidationError) as exc:
        print(f"[voz] Sol no disponible ({exc}); continúo con la explicación en texto.")
        return
    finally:
        client.close()
    request_id = result.request_id or "n/d"
    print(f"[voz] Explicación guardada en {result.path} (request_id={request_id})")


def _demo_scenarios() -> list[tuple[str, str]]:
    return [
        ("scenario_1", "Acabo de recibir un pago de 2000 USDC de mi cliente Acme Corp. Procesalo según mis reglas."),
        ("scenario_2", "Pagá la suscripción mensual de Figma por 49 USDC desde mi cuenta operativa."),
        ("scenario_3", "Detecté un cobro de 340 USDC de un comercio desconocido llamado 'TechXYZ'. Revisalo."),
        ("scenario_4", "Dame un resumen de mis saldos actuales y los últimos movimientos."),
    ]


def run_demo() -> None:
    _banner()

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("[error] ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.")
        raise SystemExit(1)

    rules_path = _ensure_rules()

    # Lazy import so missing deps give a clear error
    from src.agent.agent import AutoPilotAgent

    agent = AutoPilotAgent(rules_path=rules_path)

    print("Demo scenarios (type the number to run, or type your own message):")
    for i, (_, desc) in enumerate(_demo_scenarios(), 1):
        short = desc[:80] + "..." if len(desc) > 80 else desc
        print(f"  [{i}] {short}")
    print("  [a] UC-01b: anticipos con liquidación (guion sin LLM)")
    print("  [q] Quit")
    print()

    scenarios = _demo_scenarios()

    while True:
        try:
            user_input = input("You › ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nHasta luego 👋")
            break

        if not user_input:
            continue
        if user_input.lower() in ("q", "quit", "exit", "salir"):
            print("Hasta luego 👋")
            break
        if user_input.lower() in ("a", "anticipos"):
            from src.demo.advances_scenario import run_advances_demo

            run_advances_demo(rules_path)
            continue

        # Numeric shortcut for demo scenarios
        if user_input.isdigit():
            idx = int(user_input) - 1
            if 0 <= idx < len(scenarios):
                user_input = scenarios[idx][1]
                print(f"You › {user_input}")

        print()
        print("Agent 🤖 …thinking…")
        response = agent.chat(user_input)

        if response == "__APPROVAL_REQUESTED__":
            print()
            print("⚠️  APPROVAL REQUIRED")
            print("The agent needs your approval before proceeding.")
            explanation = agent.pending_explanation()
            if explanation:
                print(f"Operación propuesta: {explanation}")
                _maybe_speak(f"Antes de aprobar: {explanation}")
            decision = input("Do you approve this operation? [y/N] › ").strip().lower()
            approved = decision in ("y", "yes", "sí", "si", "s")
            print()
            response = agent.confirm_approval(approved)

        print(f"\nAgent 🤖 › {response}\n")
        print("-" * 60)


def main() -> None:
    import sys

    if "--anticipos" in sys.argv:  # UC-01b: guion determinista, sin ANTHROPIC_API_KEY
        from src.demo.advances_scenario import run_advances_demo

        _banner()
        run_advances_demo(_ensure_rules())
        return
    run_demo()


if __name__ == "__main__":
    main()
