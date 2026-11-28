#!/usr/bin/env bash
# check-red-lines.sh
# Verifica que el repo no cruce líneas rojas del reto "Banca agéntica".
# Uso: ./scripts/check-red-lines.sh
#
# Requiere: git, grep, python3
# Salida: 0 si todo OK, 1 si hay violación de línea roja.

set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
ERRORS=0

echo "========================================"
echo "  Verificación de líneas rojas — Reto"
echo "  Banca agéntica (Belo × Hackathon 30X)"
echo "========================================"
echo ""

# ---- Línea 2: No datos reales de usuarios en código ----
echo "[Línea 2] Buscando posibles datos reales de usuarios (API keys, emails, nombres reales)..."
if grep -riE "sk-ant-|sk-live-|sk_test_|BELO_API_KEY\s*=" "$REPO_ROOT" --include="*.py" --include="*.yaml" --include="*.yml" --include="*.md" --include="*.env" 2>/dev/null | grep -v ".env.example" | grep -v ".git/" ; then
  echo "  ❌ VIOLACIÓN: Se encontró posible secreto o clave real en código."
  ERRORS=$((ERRORS + 1))
else
  echo "  ✅ No se encontraron secretos hardcodeados."
fi

# ---- Línea 3: Uso de MCP/Belo o datos simulados ----
echo ""
echo "[Línea 3] Verificando uso de MCP/API de Belo o datos simulados..."
if grep -riE "belo|mcp" "$REPO_ROOT/src/" --include="*.py" 2>/dev/null | head -1 > /dev/null; then
  echo "  ✅ El código fuente referencia Belo o MCP."
else
  echo "  ⚠️  ADVERTENCIA: No se encontró referencia a Belo/MCP en src/. Revisar uso de mock."
fi

# ---- Línea 5: Aprobación humana para operaciones importantes ----
echo ""
echo "[Línea 5] Verificando request_human_approval..."
if grep -riE "request_human_approval|approval_threshold" "$REPO_ROOT/src/" --include="*.py" 2>/dev/null | head -1 > /dev/null; then
  echo "  ✅ Se encontró mecanismo de aprobación humana."
else
  echo "  ❌ VIOLACIÓN: No se encontró request_human_approval ni approval_threshold en src/."
  ERRORS=$((ERRORS + 1))
fi

# ---- Línea 4: Reglas en YAML, no hardcodeadas ----
echo ""
echo "[Línea 4] Verificando que umbrales no estén hardcodeados..."
if grep -riE "approval_threshold_usd\s*[:=]\s*100" "$REPO_ROOT/src/" --include="*.py" 2>/dev/null | head -1 > /dev/null; then
  echo "  ⚠️  ADVERTENCIA: approval_threshold_usd hardcodeado en src/. Debería venir de config/rules.yaml."
else
  echo "  ✅ No se encontró umbral hardcodeado en src/."
fi

# ---- Línea 7: Demo punta a punta ----
echo ""
echo "[Línea 7] Verificando demo CLI..."
if [ -f "$REPO_ROOT/src/demo/cli.py" ] || [ -f "$REPO_ROOT/src/demo/cli/__init__.py" ]; then
  echo "  ✅ Demo CLI existe en src/demo/."
else
  echo "  ❌ VIOLACIÓN: No se encontró demo CLI en src/demo/."
  ERRORS=$((ERRORS + 1))
fi

# ---- Línea 8: Repositorio público (verificar .gitignore no ignora todo) ----
echo ""
echo "[Línea 8] Verificando que el repo no esté vacío de documentación pública..."
for f in README.md ROADMAP.md AGENTS.md CONTRIBUTING.md; do
  if [ -f "$REPO_ROOT/$f" ]; then
    echo "  ✅ $f presente."
  else
    echo "  ⚠️  ADVERTENCIA: $f no encontrado en la raíz."
  fi
done

# ---- Línea 9: Pitch ----
echo ""
echo "[Línea 9] Verificando pitch..."
if [ -f "$REPO_ROOT/docs/pitch.md" ]; then
  echo "  ✅ docs/pitch.md presente."
else
  echo "  ❌ VIOLACIÓN: No se encontró docs/pitch.md."
  ERRORS=$((ERRORS + 1))
fi

echo ""
echo "========================================"
if [ "$ERRORS" -eq 0 ]; then
  echo "  Resultado: OK — sin violaciones de líneas rojas."
  echo "========================================"
  exit 0
else
  echo "  Resultado: $ERRORS violación(es) encontrada(s). Revisar antes de continuar."
  echo "========================================"
  exit 1
fi