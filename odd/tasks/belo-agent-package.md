# Belo Agent — paquete Pi de dos capas

> Objetivo: empaquetar el agente del proyecto como paquete Pi `belo-agent`, con capa harness (cómo se construye este repo) y capa producto (el Agent Farm sobre Belo MCP).
> Rama: `feat/belo-agent-package`. Entrega: `ask-on-risk`. Test runner: `pytest tests/ -v`.

## Specs

**S1 — Nombre.** El agente y el paquete se llaman **Belo Agent** (`belo-agent`). El nombre "AutoPilot" no aparece en artefactos nuevos.

**S2 — Dos capas en un paquete.** El paquete declara explícitamente dos capas:
- Capa **harness**: cómo explorar, implementar y verificar este repositorio sin romper sus reglas.
- Capa **producto**: el agente financiero (Orchestrator, Explorer, Shadow, Judge) sobre Belo MCP.
Cada capa aporta sus propias skills y agentes; ninguna reemplaza a la otra.

**S3 — Empaquetado Pi.** `package.json` con manifest `pi` (`skills`, `prompts`, `extensions`) para que `pi install` cargue los recursos. Estructura equivalente a `gentle-pi`, sin forkear `gentle-ai`.

**S4 — Filosofía gentle.**
- El core determinístico vive fuera del LLM: umbral de aprobación, idempotencia y rollback no dependen de que el modelo "se acuerde".
- Los agentes empaquetados son roles acotados con `tools:` explícitas y superficie de escritura declarada.
- Las skills se pasan por path y son la fuente de verdad; no se resumen en el handoff.
- Nunca se forkea `gentle-ai`: se declara como peer/requisito y se sincroniza.

**S5 — Reglas de negocio no negociables.**
- Toda operación > `approval_threshold_usd` (default 100) pasa por aprobación humana antes de ejecutarse.
- Ningún secreto (`ANTHROPIC_API_KEY`, `BELO_API_KEY`) en código, logs, ejemplos ni en el paquete.
- Toda operación financiera pasa por `TransactionManager`; la idempotencia es SHA-256 por minuto.
- Los umbrales viven en `config/rules.yaml`; jamás hardcodeados.

**S6 — Verificación.** Evidencia mínima: `pytest tests/ -v` en verde y el smoke test del core. Un cambio en un path de dinero exige verifier independiente.

**S7 — Convivencia.** La capa producto no rompe el repo Python: `src/`, `config/` y `python -m src.demo.cli` siguen funcionando igual.

**S8 — Rebrand del repo.** El paquete y el agente son Belo Agent. El rebrand de la documentación del repo (README, ROADMAP, AGENTS, CHANGELOG) es una tarea aparte. Renombrar el repositorio remoto queda fuera de alcance hasta decisión explícita.

## Tasks

| ID | Specs | Ruta | Estado | Evidencia |
|---|---|---|---|---|
| T1 | S1, S3 | inline | ✅ | `belo-agent/package.json` + README; manifest parseado |
| T2 | S2, S4 | inline | ✅ | `skills/belo-repo-harness`, `skills/belo-financial-safety` |
| T3 | S2, S5 | inline | ✅ | `product/skills/belo-mcp-contract`, `belo-rules-engine`, `belo-agent-farm` |
| T4 | S2, S4 | inline | ✅ | `agents/belo-money-verifier`, 4 roles en `product/agents/`, `bin/belo-agent.mjs` sync con manifest |
| T5 | S3 | inline | ✅ | `prompts/belo-demo`, `belo-smoke`, `belo-audit`; manifest declara `prompts` |
| T6 | S4, S5 | inline | ⏳ | extensión `belo-guard` (requiere verificar API de Pi) |
| T7 | S6 | inline | ⏳ | `scripts/verify-package.mjs` |
| T8 | S1 | inline | ⏳ | rebrand de docs del repo |

## Log

**L1 (2026-11-28, verbatim):** "ayudame a analizar https://github.com/Gentleman-Programming/gentle-ai y https://github.com/Gentleman-Programming/gentle-shell para crear nuestro agente para este proyecto con la misma filosofia de gentle-shell empaquedado como https://pi.dev/packages/gentle-pi?name=gentle usemos ODD"

**L2 (2026-11-28, verbatim):** "quiero que sean las dos capas pero que ya no se llame AutoPilot, sino "Belo Agent"."

**L3 — Análisis de las fuentes (2026-11-28).**
- `gentle-pi` ES `gentle-shell`: mismo repo, el paquete npm se llama `gentle-pi` (`package.json` v5.1.0).
- `gentle-ai` es el binario Go que `gentle-pi` instala en `postinstall` y sincroniza con `gentle-ai sync`.
- La filosofía son cinco capas verificables: core determinístico fuera del LLM; contratos de prompt; agentes empaquetados con `tools:`; skills por path; manifest `pi`.
- Pi descubre agentes en `~/.pi/agent/{agents,subagents}`, `~/.agents`, `<cwd>/.agents`, `<cwd>/.pi/{agents,subagents}`. El manifest `pi` no declara agentes: por eso `gentle-shell` los instala como managed assets (`lib/agent-assets.ts`).

**L4 — Hueco detectado.** El repo no tiene manifest `pi`, tiene un solo skill (operativo del reto) y cero agentes empaquetados. Las reglas críticas (umbral $100, idempotencia, rollback, secretos) viven solo en prosa de `AGENTS.md`: nada las verifica.

**L5 — Restricción de calendario.** Demo Day 2026-11-29 (mañana). La secuencia prioriza markdown sin runtime (T1–T3, T5) y deja la extensión (T6) para el final, porque requiere verificar la API de extensiones de Pi.

**L6 — Rama.** El worktree estaba en `HEAD` detached; se creó `feat/belo-agent-package` antes del primer commit para no perder work units.

**L7 — Decisión de diseño: no forkear el harness.** La capa harness no reenvía `explore/worker/verify` de gentle-ai. Aporta solo `belo-money-verifier`, el rol que gentle-ai no tiene y que conoce el risk map del dinero. Los otros tres son de la capa producto (Agent Farm).

**L8 — Bug encontrado y corregido en `bin/belo-agent.mjs`.** La primera versión comparaba el hash del manifest contra el hash del source, así que un archivo editado por el usuario se reportaba como `unchanged`. Ahora compara contra el contenido real del destino: `skip-modified` + exit 1, y `--force` lo restaura. Verificado: modified → skip, force → overwrite, prune de un archivo editado no lo borra.

**L9 — Evidencia T4–T5.** `manifest OK -> skills:2 prompts:1`, `bin: true`, dry run lista 5 agentes. Commits `0d5ea98` y `5692f40`.

**L10 — Pendiente.** T6 (extensión `belo-guard`) requiere verificar la API de extensiones de Pi antes de escribir código; T7 (script de verificación del paquete); T8 (rebrand de docs del repo). El renombrado del repositorio remoto sigue fuera de alcance.
