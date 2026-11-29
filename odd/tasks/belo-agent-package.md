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
| T6 | S4, S5 | inline | ✅ | `extensions/belo-guard.ts`; 28 tests en verde; typecheck `strict`; cargado con jiti 2.7.0 |
| T7 | S6 | inline | ✅ | `scripts/verify-package.mjs` + `test/belo-guard.test.mjs`; falla contra un asset roto |
| T8 | S1 | inline | ⏸ | diferido post-Demo Day por decisión del usuario |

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

**L11 — API de Pi verificada antes de escribir la extensión (2026-11-28).** Leí los tipos reales en `dist/core/extensions/types.d.ts` de Pi 1.7.0:
- `ExtensionFactory = (pi: ExtensionAPI) => void | Promise<void>`; Pi carga el **default export** de cada archivo del directorio declarado en `pi.extensions`.
- `pi.on("tool_call", (event, ctx) => ToolCallEventResult)` bloquea con `{ block: true, reason }`.
- `pi.on("tool_result", (event, ctx) => ToolResultEventResult)` puede reescribir `content` y `structuredContent`; devolver `undefined` deja el resultado original intacto.
- `ctx.cwd` está disponible en ambos handlers.
No inventé ningún hook: esas dos superficies son todas las que usa el guard.

**L12 — Dos bugs encontrados por los tests, no por lectura (2026-11-28).**
1. `redactToolResult` usaba `process.env` hardcodeado: imposible de testear y con el límite de redacción implícito. Ahora acepta `env` inyectable (default `process.env`).
2. Marcaba `changed` comparando identidad de objeto, así que **todo** resultado con `structuredContent` se reemplazaba por una copia, perdiendo `details`. Ahora `redactValue` devuelve `{ value, changed }` y solo se reemplaza si un string cambió de verdad.
Ambos los encontró la ejecución, no la revisión. Es exactamente por eso que el guard tiene tests.

**L13 — Evidencia T6 (2026-11-28).**
- `npm test` → 28 tests, 7 suites, 0 fallos.
- `tsc --noEmit` con `strict` + `verbatimModuleSyntax` contra los `.d.ts` reales de Pi 1.7.0 → 0 errores.
- Carga real con **jiti 2.7.0** (el transformador que usa Pi): `loaded via jiti: function arity 1`, `registered events: tool_call, tool_result`, `250 over threshold -> BLOCKED`, `99 under threshold -> ALLOWED`.
- `npm run verify` → `5 skills, 5 agents, 3 prompts`, `belo-agent package verified`.

**L14 — El verificador se cazó a sí mismo (2026-11-28).** `scripts/verify-package.mjs` falló reportando que él mismo menciona "AutoPilot". Correcto: necesita nombrar el término para buscarlo. Se acotó el chequeo de nombre a los assets que recibe el usuario; el escaneo de secretos sigue cubriendo todo menos `test/` (cuyos fixtures contienen secretos falsos a propósito para probar la redacción). Ambas exclusiones se imprimen al correr el script, no quedan ocultas.

**L15 — Prueba negativa del verificador.** Con un `SKILL.md` de nombre incorrecto y cuerpo corto, `npm run verify` falla con 2 problemas y exit ≠ 0. Un chequeo que no puede fallar es decoración.

**L16 — Pendiente.** T8 (rebrand de docs del repo a Belo Agent) no se ejecutó: toca README, ROADMAP, AGENTS y CHANGELOG a un día del Demo Day, y el renombrado del remoto requiere aprobación explícita.

**L17 — Espejo en Engram: PENDIENTE.** Este runtime no expone las herramientas `mem_*`, así que el espejo `odd/belo-agent-package/tasks` no se escribió. La fuente de verdad es este archivo. Una sesión futura debe sincronizar el espejo desde acá, no asumir que existe.

**L18 — Verificador propio, y por qué no alcanzaba (2026-11-28).** El contrato `belo-money-verifier` se había escrito antes de que existiera el guard, así que `belo-agent/extensions/` quedaba **fuera de su alcance**: habría declarado "no aplica" y se habría ido. Se reescribió con: alcance sobre el borde del paquete (`extensions/`, `bin/`, `scripts/`), `npm test` y `npm run verify` obligatorios, prueba de que la suite puede fallar (una mutación por regla en copia scratch fuera del worktree), schema de salida fijo y estado `blocked` explícito.

**L19 — Delegación real a `gentle-ai-verify` (2026-11-28).** Proceso nuevo vía `opencode run --agent gentle-ai-verify` (read-only: `edit`/`write` denegados), con el contrato como rol, base `5f22316`. Veredicto: **pass**, 11/11 filas, 3/3 mutaciones cazadas. Pero encontró 4 cosas que mi suite no veía:

| # | Hallazgo | Estado |
|---|---|---|
| W1 | `extractAmount` tomaba la **primera** clave: `{amount: 1, amount_usd: 500}` pasaba el guard | corregido → toma el máximo |
| W2 | `depth > 8` devolvía el subárbol sin redactar | corregido → marcador `[REDACTED: nesting too deep]` |
| W3 | detección por cwd exacto: una sesión iniciada en `src/` dejaba el guard **inerte** | corregido → `resolveRepoRoot` camina hacia arriba |
| W4 | valores de env < 8 chars no se redactaban | bajado a 4; < 4 queda como límite documentado |

W1 y W3 son los importantes: los dos describían una llamada que mueve dinero mientras el guard reportaba éxito. Ninguno era detectable leyendo el código con la suite en verde — los encontró un adversario con contexto fresco.

**L21 — Cierre del feature (2026-11-28).** Comparación contra gentle-ai/gentle-shell (5 capas de filosofía) confirmó paridad en: core determinístico fuera del LLM, contratos de prompt, agentes con `tools:` explícitos, skills por path, manifest Pi. Gaps cerrados: skills registradas en `.atl/skill-registry.md`, `tsconfig.json` + `typecheck` script, `.gitignore`, `AGENTS.md`, typecheck bajo strict. Gaps dejados para post-Demo Day: logo/image en manifest, `contracts/`, `docs/` en el paquete, `postinstall`, `prepack`/`prepublishOnly`, themes. T8 (rebrand de docs) diferido por decisión explícita del usuario.

**L22 — Push a main.** `feat/belo-agent-package` mergeado a `origin/main` (fast-forward tras merge de origin/main). Commit final: `f4b9141`. Todo en verde: 33 tests, verify, pytest, typecheck, jiti load, verifier independiente (pass, 0 findings, 3/3 mutaciones).

**L23 — TDD configurado (2026-11-28).** Se agregó `skills/belo-tdd/SKILL.md` con la metodología applicable test-first adaptada a Belo Agent (RED/GREEN/TRIANGULATE/REFACTOR, ramas de fallo específicas de dinero, disciplina de mutación para guards, contrato de evidencia), más `support/strict-tdd.md` y `support/strict-tdd-verify.md` (paridad con Gentle Shell). El money-verifier ahora carga el skill TDD. El README documenta la configuración. Verificado: verify + test + typecheck en verde.

**L24 — Visión refinada (2026-11-28).** El usuario clarificó la distinción: Belo Agent (runtime) es el orquestador de operaciones financieras, experto en Belo MCP/API. belo-agent-pi (paquete) es el arnés profesional, seguro e inteligente de Belo. Se actualizó el README y package.json para reflejar esta posición. El paquete ahora se posiciona como "harness for Belo" no solo "for this repo".

**L25 — Documentación de alineación filosófica (2026-11-28).** Se agregó la sección "Philosophy alignment with Gentle AI / Gentle Shell" al README del paquete, con tabla de 5 capas, lo adoptado, lo adaptado, lo dejado fuera (con razones), y lo que Belo Agent agrega que Gentle no tiene. Commit `16e04f5`, pusheado a main. El feature queda cerrado.
