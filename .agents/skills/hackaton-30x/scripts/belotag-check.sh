#!/usr/bin/env bash
# belotag-check.sh
# Recordatorio para verificar belotags en HackRadar > Equipos.
# Los 4 integrantes sin belotag deben registrarse hoy 27/11.
#
# Uso: ./scripts/belotag-check.sh

set -euo pipefail

echo "========================================"
echo "  Verificación de belotags — HackRadar"
echo "  Equipo: Automatizate-Team"
echo "========================================"
echo ""

echo "Integrantes con belotag pendiente (según ROADMAP.md §Bloqueos conocidos):"
echo "  1. Abdiel Jahziel Muñoz García (UI/UX & Frontend) — ⏳"
echo "  2. Abdil Jacob Hernandez García (Product / Marketing) — ⏳"
echo "  3. Gandhi Olavi Rojas (Arquitecto de sistemas) — ⏳"
echo "  4. Juan Guillermo Ferrer Gasca (Frontend) — ⏳"
echo ""
echo "Integrante con belotag confirmado:"
echo "  5. Luis Fernando Moreno Montoya (Tech Lead / Agentes IA) — ✅ mmlufer"
echo ""

echo "Acción requerida:"
echo "  - Los 4 integrantes pendientes deben revisar su correo de Belo"
echo "    o registrar su belotag en HackRadar > Equipos HOY (27/11)."
echo "  - Belo habilita el MCP para el lote mañana 28/11."
echo "  - Hasta entonces, la demo usa el mock de Belo (no se retrasa)."
echo ""

echo "URL: https://hackradar.30x.com/equipos"
echo "========================================"