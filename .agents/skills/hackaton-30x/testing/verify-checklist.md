# Checklist de verificación — Reto "Banca agéntica"

> Usar antes de cada demo interna, revisión de código o presentación al jurado.

## 1. Líneas rojas (bloqueantes)

| # | Línea roja | Verificación | Estado |
|---|---|---|---|
| 1 | No operar sin límites ni aprobación humana | ¿Toda operación > $100 usa `request_human_approval`? | ☐ |
| 2 | No usar datos reales de usuarios | ¿El demo usa solo mock de Belo o datos simulados? | ☐ |
| 3 | Usar MCP/API de Belo o datos simulados | ¿El agente referencia Belo o su MCP en el código? | ☐ |
| 4 | Usuario define reglas, límites y presupuesto | ¿Los umbrales vienen de `config/rules.yaml`? | ☐ |
| 5 | Aprobación humana previa | ¿Hay pausa y espera de OK antes de ejecutar montos importantes? | ☐ |
| 6 | Explicación en lenguaje simple | ¿Cada acción del agente tiene resumen en español? | ☐ |

## 2. Entregables (bloqueantes)

| # | Entregable | Verificación | Estado |
|---|---|---|---|
| 7 | Demo punta a punta | ¿La demo muestra ingreso → split → pago con/sin aprobación → resumen? | ☐ |
| 8 | Repositorio público | ¿El repo es público y tiene README, ROADMAP, CHANGELOG, docs? | ☐ |
| 9 | Pitch | ¿Existe `docs/pitch.md` actualizado? | ☐ |

## 3. Demo Day — 29/11/2026

| # | Ítem | Verificación | Estado |
|---|---|---|---|
| 10 | Demo de 50 segundos | ¿Corre sin errores desde `git clone` limpio? | ☐ |
| 11 | 4 escenarios del pitch | ¿Ingreso, split automático, pago dentro de límite, cobro inusual con aprobación? | ☐ |
| 12 | Frontend H3 | ¿Desplegado en GCP con URL accesible para el jurado? | ☐ |
| 13 | Equipo completo | ¿Los 5 integrantes en CODEOWNERS? | ☐ |
| 14 | Documentación al día | ¿AGENTS.md, CHANGELOG.md, CONTRIBUTING.md, ROADMAP.md, docs/architecture.md? | ☐ |

## 4. Construye en Público (hasta 1/12/2026)

| # | Ítem | Verificación | Estado |
|---|---|---|---|
| 15 | Primera publicación | ¿Abdil publicó foto/captura con problema y equipo? | ☐ |
| 16 | Link al grupo | ¿Se mandó el link al grupo de WhatsApp del reto? | ☐ |
| 17 | Hashtags y menciones | ¿Usó #Hackathon30X, @30X, @makers_fellowship? | ☐ |
| 18 | Variedad | ¿Hay publicaciones en LinkedIn, X, Instagram o TikTok? | ☐ |

## 5. Técnico (AGENTS.md)

| # | Ítem | Verificación | Estado |
|---|---|---|---|
| 19 | Secrets | ¿Ningún `ANTHROPIC_API_KEY` o `BELO_API_KEY` commiteado? | ☐ |
| 20 | Tests | ¿`pytest tests/ -v` en verde? | ☐ |
| 21 | Smoke test | ¿Core determinístico pasa el smoke test de `receive_income`? | ☐ |
| 22 | Commits | ¿Conventional Commits (`feat(agent):`, `fix(core):`)? | ☐ |
| 23 | CHANGELOG | ¿Actualizado si el cambio es visible al demo? | ☐ |

## Cómo usar

1. Ejecutar `./scripts/check-red-lines.sh` antes de cada commit importante.
2. Marcar cada ítem con ☐ o ✅ en este documento.
3. Cualquier ☐ en líneas 1–9 es bloqueante para el Demo Day.
4. Reportar al equipo cualquier ítem sin marcar antes del 29/11.