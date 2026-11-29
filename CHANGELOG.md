# Changelog

<!-- Estándar: Keep a Changelog 1.1.0 (https://keepachangelog.com/) + SemVer 2.0.0
     (https://semver.org/). Prosa en español. -->

Todos los cambios notables de este proyecto se documentan aquí.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el
versionado usa [SemVer](https://semver.org/lang/es/).

## [No Publicado]

### Agregado
- UC-01b · Anticipos con liquidación: `src/advances/` (esquemas, config validada, `classify`/`settle`, store con claves de negocio, servicio con aprobación), 4 tools (`girar_anticipo`, `registrar_gastos`, `liquidar_anticipo`, `listar_pendientes`), `MockBeloClient.transfer_cop`, sección `anticipos` en `rules.example.yaml` (tope de hospedaje 700.000, antes 600.000, para reproducir el vector de 1.200.000) y escenario `python -m src.demo.cli --anticipos` (giro final 380.000, sin LLM). Un giro final mayor a `umbral_giro_cop` (430.000 COP ≈ 100 USD) siempre pide aprobación. Tests en `tests/test_advances.py`.
- `docs/prd/mvp-copiloto-bancario.md` — PRD estructurado del MVP (**Copiloto Bancario Agnóstico — "Explica antes de pagar"**) generado con la skill `write-spec` (Problem Statement, Goals, Non-Goals, User Stories, requisitos P0/P1/P2 con criterios Given/When/Then, métricas de éxito, preguntas abiertas y cronograma hasta cierre 5:00 PM).
- `docs/MVP_SPEC.md` — especificación unificada del MVP ("Copiloto Bancario Agnóstico — Explica antes de pagar"), alcance cerrado para cierre 5:00 PM, mapeo con herramientas reales del MCP de Belo, guion Demo Day (3 min) y reparto de tareas del equipo.
- `config/policies.example.yaml` — plantilla inicial de políticas del arnés determinístico (límites, whitelist de `belotags`, regla condicional de ahorro, idempotencia, auditoría y voz vía Sol).
- Integración del core determinístico en `pay_merchant` y `confirm_pending_approval`.
- `src/sol/` — cliente de servidor sobre el SDK oficial `buildsol` 0.1.1: texto a voz
  (binario y streaming a archivo) y sesiones de transcripción en vivo, con validación,
  mapeo de errores y sin reintentos ciegos de operaciones facturables.
- `src/api/` — proxy FastAPI autenticado (`/api/sol/speech`, `/api/sol/live-sessions`)
  con token de backend, límite por usuario y protección contra doble envío concurrente.
- `docs/sol-integration.md` — contrato verificado de Sol, flujo para el frontend,
  seguridad, configuración y estado de la verificación (solo mocks; sin clave en vivo).
- Pruebas `tests/test_sol_client.py` y `tests/test_sol_api.py` con SDK real y red simulada.
- Controles estructurados de voz (`country`/`gender`/`age` juntos, `style` y
  `style_position` validados contra `/v1/tts/controls`) en el cliente y el proxy;
  voz `v_aaasbr3650tioh` y demografía `CO/female/young` configuradas en `.env`.
- `belo-agent/` — paquete Pi de dos capas (harness + producto) con Agent Farm, guard R1/R2,
  skills, prompts y verificador; los contratos Markdown son portables a otros harnesses.
- Documentación raíz alineada con la arquitectura de dos capas: `belo-agent/` (agente) y
  `src/` (core determinístico + demo de referencia).

### Cambiado
- `.env.example` — marcadores vacíos para `SOL_API_KEY`, `SOL_BACKEND_TOKEN` y opciones de Sol.
- `requirements.txt` — `buildsol`, `fastapi` y `uvicorn`.
- `src/agent/agent.py` y `src/demo/cli.py` — exponen la explicación pendiente y permiten
  generarla por voz con `SOL_DEMO_SPEAK=1`, con fallback limpio a texto.
- `docker-compose.yml` — servicio `api` del proxy y variables `SOL_*` heredadas.
- `README.md` — sección «Sol voice bridge» con enlace a la documentación.

---

## [0.2.0] - 2026-11-27

### Agregado
- `src/core/state_machine.py` — máquina de estados (`Created→Pending→Confirmed/Unknown/
  Failed/RolledBack`) con `TransactionManager.execute_atomic` y rollback automático.
- `src/core/idempotency.py` — clave SHA-256 por minuto; caché singleton en proceso.
- `src/core/__init__.py` — superficie pública del paquete.
- `docs/architecture.md` — diagrama completo del Agent Farm (Orchestrator, Explorer,
  Shadow, Judge) basado en el PDF de arquitectura de Gandhi Olavi Rojas.
- `AGENTS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `ROADMAP.md` — documentación de
  repositorio alineada a estándares de industria (agents.md spec, Keep a Changelog,
  Conventional Commits, RFC 2119).

### Cambiado
- `src/agent/tools.py` — `receive_income` ahora usa `execute_atomic` para los splits;
  `pay_merchant` y `confirm_pending_approval` pasan por el state machine. Cada respuesta
  incluye `tx_id` para auditabilidad.
- `.github/CODEOWNERS` — equipo completo 5/5: añadido `@northerjacobs` (Abdil Jacob
  Hernandez García) y nombre de `@jipimuga-arch` (Abdiel Jahziel Muñoz García).

---

## [0.1.0] - 2026-11-27

### Agregado
- Repositorio inicializado con estructura `src/` (Hexagonal / Screaming Architecture).
- `src/belo/mock.py` — cliente mock multi-moneda (USDC, ARGt, COLt, BRAt, MEXt).
- `src/rules/engine.py` — motor de reglas con `Decision` enum (AUTO_APPROVE /
  NEEDS_APPROVAL / BLOCKED), `evaluate_payment`, `evaluate_transfer`, `compute_income_split`.
- `src/agent/tools.py` — 7 tools Claude: balances, transacciones, FX quote, swap,
  ingreso, pago, aprobación humana.
- `src/agent/agent.py` — `AutoPilotAgent` con sentinal `__APPROVAL_REQUESTED__` para HITL.
- `src/demo/cli.py` — CLI interactiva con 4 escenarios demo.
- `config/rules.example.yaml` — reglas de usuario (allocation 50/30/20, auto-pay Figma,
  umbral $100).
- `docs/pitch.md`, `docs/belo-api.md`, `docs/twin-stablecoins.md`, `docs/team.md`.
- `.github/CODEOWNERS` — 4 de 5 integrantes del equipo Automatizate.
- `requirements.txt`, `.gitignore`.

## Referencias

- [AGENTS.md](AGENTS.md) — cómo trabajar en el repo.
- [ROADMAP.md](ROADMAP.md) — qué se construye y en qué orden.
