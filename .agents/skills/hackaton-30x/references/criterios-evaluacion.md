# Criterios de evaluación — Reto "Banca agéntica"

> Extraído de la sección 08 "Cómo se evalúa" de https://hackradar.30x.com/recursos/banca-agentica.

## Escala y mecanismo

- Los retos 1, 2 y 3 se califican con los mismos 5 criterios, en una escala de 1 a 5.
- El top 10 de cada reto pasa a la final.

## Matriz criterio → línea roja → evidencia

| Criterio | Peso | Pregunta de evaluación | Línea roja asociada | Evidencia que demuestra cumplimiento |
|---|---|---|---|---|
| Impacto en el reto | 30% | ¿Resuelve el problema real que planteó el sponsor? | Líneas 1–6 (reglas, aprobación, transparencia) | `README.md` §The Problem, `docs/pitch.md`, demo con caso real de freelancer LATAM. |
| Innovación | 20% | ¿Va más allá de lo obvio y usa la IA con intención? | Línea 3 (MCP/API de Belo) | Uso de Belo MCP, mock de Belo, Agent Farm (Orchestrator, Explorer, Shadow, Judge). |
| Viabilidad técnica | 20% | ¿Funciona de punta a punta? | Líneas 7–8 (demo, repo público) | `python -m src.demo.cli` verde, smoke test del core, repo público al día. |
| Viabilidad de implementación | 20% | ¿El sponsor podría llevarlo a producto o probarlo pronto? | Líneas 4–5 (reglas, aprobación) | `config/rules.yaml`, `request_human_approval`, core determinístico con rollback. |
| Presentación | 10% | ¿Se entiende el problema, la solución y para quién es? | Línea 9 (pitch) | `docs/pitch.md`, video demo, presentación del equipo. |

## Cómo usar este documento

Antes de cada revisión interna o presentación al jurado:

1. Revisar cada criterio y asignar una nota estimada (1–5).
2. Identificar qué línea roja podría afectar ese criterio.
3. Verificar que la evidencia exista en el repo (archivo, demo, test).
4. Si falta evidencia o se cruza una línea roja, detenerse y corregir antes del Demo Day.

## Checklist rápido por criterio

- [ ] Impacto: ¿El problema es real para freelancers LATAM? ¿Está documentado en `README.md` y `docs/pitch.md`?
- [ ] Innovación: ¿Usa MCP/API de Belo (o mock que lo imite)? ¿Hay algo más allá de un chatbot simple?
- [ ] Viabilidad técnica: ¿La demo corre en 50 segundos sin errores desde `git clone` limpio?
- [ ] Viabilidad de implementación: ¿El usuario define reglas en YAML? ¿Hay aprobación humana > $100?
- [ ] Presentación: ¿Hay pitch listo? ¿El video de demo explica qué hace, por qué y con cuánta plata?