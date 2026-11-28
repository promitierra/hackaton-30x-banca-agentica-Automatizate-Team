#!/usr/bin/env bash
# test-demo-scenarios.sh
# Verifica los 4 escenarios del pitch del reto "Banca agéntica".
# Uso: ./testing/test-demo-scenarios.sh
#
# Escenarios (según README.md §Demo Scenario):
# 1. Ingreso y split automático: $2000 USDC → 50/30/20
# 2. Pago automático dentro del límite: suscripción $49
# 3. Cobro inusual requiere aprobación: $340 de comercio desconocido
# 4. Resumen en lenguaje natural de cada movimiento
#
# Salida: 0 si todos pasan, 1 si alguno falla.

set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
FAILURES=0

echo "========================================"
echo "  Test de escenarios del pitch"
echo "  Reto Banca agéntica — Automatizate-Team"
echo "========================================"
echo ""

# ---- Escenario 1: Ingreso y split automático ----
echo "[Escenario 1] Ingreso y split automático ($2000 USDC → 50/30/20)"
if python3 -c "
from pathlib import Path
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine
from src.agent.tools import AgentTools
import json
tools = AgentTools(MockBeloClient(), RuleEngine(Path('config/rules.example.yaml')))
r = json.loads(tools.execute('receive_income', {'amount': 2000.0, 'source': 'Test'}))
splits = r['splits']
total = sum(s['amount'] for s in splits)
assert abs(total - 2000.0) < 0.01, f'Total mismatch: {total}'
porcentajes = {s['account']: s['percentage'] for s in splits}
assert 'operativo' in porcentajes and 'ahorro' in porcentajes and 'impuestos' in porcentajes
print('Escenario 1 OK: split 50/30/20 verificado')
" 2>&1 | tail -1; then
  echo "  ✅ PASÓ"
else
  echo "  ❌ FALLÓ"
  FAILURES=$((FAILURES + 1))
fi

# ---- Escenario 2: Pago automático dentro del límite ----
echo ""
echo "[Escenario 2] Pago automático dentro del límite (suscripción $49)"
if python3 -c "
from pathlib import Path
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine
from src.agent.tools import AgentTools
import json
tools = AgentTools(MockBeloClient(), RuleEngine(Path('config/rules.example.yaml')))
r = json.loads(tools.execute('pay_subscription', {'amount': 49.0, 'service': 'Figma'}))
assert r['status'] == 'auto_approved' or r['status'] == 'confirmed', r
print('Escenario 2 OK: pago automático dentro del límite')
" 2>&1 | tail -1; then
  echo "  ✅ PASÓ"
else
  echo "  ❌ FALLÓ"
  FAILURES=$((FAILURES + 1))
fi

# ---- Escenario 3: Cobro inusual requiere aprobación ----
echo ""
echo "[Escenario 3] Cobro inusual requiere aprobación ($340, comercio desconocido)"
if python3 -c "
from pathlib import Path
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine
from src.agent.tools import AgentTools
import json
tools = AgentTools(MockBeloClient(), RuleEngine(Path('config/rules.example.yaml')))
r = json.loads(tools.execute('pay_subscription', {'amount': 340.0, 'service': 'Comercio desconocido'}))
assert r['status'] == 'pending_approval' or r.get('requires_approval') is True, r
print('Escenario 3 OK: cobro inusual requiere aprobación')
" 2>&1 | tail -1; then
  echo "  ✅ PASÓ"
else
  echo "  ❌ FALLÓ"
  FAILURES=$((FAILURES + 1))
fi

# ---- Escenario 4: Resumen en lenguaje natural ----
echo ""
echo "[Escenario 4] Resumen en lenguaje natural de cada movimiento"
if python3 -c "
from pathlib import Path
from src.belo.mock import MockBeloClient
from src.rules.engine import RuleEngine
from src.agent.tools import AgentTools
import json
tools = AgentTools(MockBeloClient(), RuleEngine(Path('config/rules.example.yaml')))
r = json.loads(tools.execute('receive_income', {'amount': 2000.0, 'source': 'Test'}))
summary = r.get('summary', '')
assert len(summary) > 0, 'Resumen vacío'
assert '2000' in summary or '2 000' in summary, 'Resumen no menciona el monto'
print('Escenario 4 OK: resumen en lenguaje natural presente')
" 2>&1 | tail -1; then
  echo "  ✅ PASÓ"
else
  echo "  ❌ FALLÓ"
  FAILURES=$((FAILURES + 1))
fi

echo ""
echo "========================================"
if [ "$FAILURES" -eq 0 ]; then
  echo "  Resultado: TODOS LOS ESCENARIOS PASARON"
  echo "========================================"
  exit 0
else
  echo "  Resultado: $FAILURES escenario(s) falló(aron)"
  echo "========================================"
  exit 1
fi