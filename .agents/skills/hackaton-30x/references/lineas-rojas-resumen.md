# Líneas rojas — Resumen ejecutivo

> Copia condensada de `docs/red-lines-reto.md` para consulta rápida antes de commits, demos y presentaciones.

## 🚫 Descalificación directa (No entra)

| # | Línea roja | Qué NO hacer |
|---|---|---|
| 1 | Operar sin límites ni aprobación humana | Nunca mover dinero sin `request_human_approval` previo en montos importantes. |
| 2 | Usar datos reales de usuarios | Cero datos reales en código, logs, screenshots, video o demo. Solo mock de Belo o datos simulados. |
| 3 | No usar MCP/API de Belo ni datos simulados | El agente debe conectar al mock de Belo o al MCP real. No inventar un banco paralelo. |

## ⚠️ Requisitos obligatorios (Todo proyecto debe resolver)

| # | Línea roja | Qué SÍ hacer |
|---|---|---|
| 4 | Usuario define reglas, límites y presupuesto | Todo en `config/rules.yaml`, nunca hardcodeado. |
| 5 | Aprobación humana previa en operaciones importantes | Umbral $100 por defecto. Por encima, pausa y espera OK. |
| 6 | Explicación en lenguaje simple de cada movimiento | Resumen en español: qué hizo, por qué, con cuánto dinero. |

## 📦 Entregables (si faltan, no presentamos)

| # | Línea roja | Qué SÍ tener |
|---|---|---|
| 7 | Demo punta a punta | Operación completa: ingreso → split → pago con/sin aprobación → resumen. |
| 8 | Repositorio público | Repo público y al día (README, ROADMAP, CHANGELOG, docs). |
| 9 | Pitch | Pitch listo para el Demo Day (`docs/pitch.md`). |

## 🎯 Prioridad inmediata (hoy 27/11)

1. Los 4 integrantes sin belotag (Abdiel, Abdil, Gandhi, Juan) registran belotag en HackRadar > Equipos.
2. Abdil publica primera foto de "Construye en Público" y manda link al grupo de WhatsApp.
3. Revisar `docs/red-lines-reto.md` con el equipo.

## 📋 Checklist antes del Demo Day (29/11)

- [ ] Demo de 50 segundos ensayada desde `git clone` limpio.
- [ ] Frontend H3 (Lovable) desplegado en GCP con URL accesible.
- [ ] Al menos una publicación de "Construye en Público" enviada al grupo de WhatsApp.
- [ ] `docs/pitch.md` actualizado y alineado.
- [ ] `pytest tests/ -v` y smoke test del core pasando.
- [ ] Ningún secreto commiteado.