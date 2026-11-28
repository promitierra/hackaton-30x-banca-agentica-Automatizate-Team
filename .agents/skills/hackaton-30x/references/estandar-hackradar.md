# Estándar HackRadar — Reto "Banca agéntica"

> Referencia normativa extraída de https://hackradar.30x.com/recursos/banca-agentica (accedido 2026-11-27).

## Información del reto

| Campo | Valor |
|---|---|
| Nombre del reto | RETO BELO · BANCA AGÉNTICA |
| Sponsor | Belo |
| Hackathon | 30X × Makers |
| Fechas | Nov 27–29, 2026 |
| Demo Day | Nov 29, 2026 |
| Reto extra | Construye en Público (hasta martes 1 de diciembre de 2026) |
| URL oficial | https://hackradar.30x.com/recursos/banca-agentica |

## Secciones del reto (01 a 09)

| ID | Sección | Contenido clave |
|---|---|---|
| 01 | Contexto | Belo construye banca agéntica de LATAM: cuentas, pagos, tarjetas, rendimientos, dólares digitales disponibles para agentes vía MCP y API. |
| 02 | A quién le sirve | Personas y negocios de LATAM que manejan plata entre varias monedas y países. |
| 03 | Ideas para arranque | Agente de ahorro, agente para freelancers, agente de suscripciones, agente de compras con presupuesto. No son obligatorias. |
| 04 | Todo proyecto debe resolver | Reglas claras, Control humano, Transparencia. |
| 05 | Qué entra y qué no | Entra: MCP/API de Belo o datos simulados. No entra: sin límites/aprobación, datos reales de usuarios. |
| 06 | Entregable | Pitch, demo y repositorio público. Demo = al menos una operación punta a punta con reglas y explicación. |
| 07 | Tu belotag | Registrar belotag en Equipos si tienes cuenta en Belo. |
| 08 | Cómo se evalúa | 5 criterios, escala 1-5, top 10 pasa a la final. |
| 09 | Súmale el reto extra | Construye en Público: publicar en redes, etiquetar 30X y @makers_fellowship, #Hackathon30X, mandar links al grupo de WhatsApp. |

## Criterios de evaluación (Sección 08)

| Criterio | Peso | Pregunta clave |
|---|---|---|
| Impacto en el reto | 30% | ¿Resuelve el problema real que planteó el sponsor? |
| Innovación | 20% | ¿Va más allá de lo obvio y usa la IA con intención? |
| Viabilidad técnica | 20% | ¿Funciona de punta a punta? |
| Viabilidad de implementación | 20% | ¿El sponsor podría llevarlo a producto o probarlo pronto? |
| Presentación | 10% | ¿Se entiende el problema, la solución y para quién es? |

## Reglas de entrada y salida

- **Entra:** agentes que usen el MCP o la API de Belo, o datos simulados que imiten sus productos.
- **No entra:** agentes que operen sin límites ni aprobación, ni soluciones que dependan de datos reales de usuarios.
- **Entregable:** Pitch, demo y repositorio público. La demo muestra al agente ejecutando al menos una operación de punta a punta, con sus reglas y su explicación.

## Líneas rojas (resumen ejecutivo)

| # | Línea roja | Sección | Consecuencia |
|---|---|---|---|
| 1 | Agente sin límites ni aprobación humana | 05 | Descalificación directa |
| 2 | Datos reales de usuarios | 05 | Descalificación directa |
| 3 | Sin MCP/API de Belo ni datos simulados | 05 | Descalificación directa |
| 4 | Usuario no define reglas/límites/presupuesto | 04 | No cumple el mínimo del reto |
| 5 | Sin aprobación humana previa en operaciones importantes | 04 | No cumple el mínimo del reto |
| 6 | Sin explicación en lenguaje simple de cada movimiento | 04 | No cumple el mínimo del reto |
| 7 | Sin demo punta a punta | 06 | No cumple el entregable |
| 8 | Sin repositorio público | 06 | No cumple el entregable |
| 9 | Sin pitch | 06 | No cumple el entregable |

## Referencias cruzadas en el repositorio local

- `docs/red-lines-reto.md` — líneas rojas con checklist y prioridades.
- `README.md` — Core Principles, Demo Scenario, Evaluation Alignment.
- `ROADMAP.md` — hitos H1–H4, definición de v1.0.0, bloqueos conocidos.
- `AGENTS.md` — Security considerations, build/test commands.
- `docs/architecture.md` — Agent Farm y core determinístico.
- `docs/pitch.md` — pitch de 2 minutos para el Demo Day.
- `config/rules.example.yaml` — reglas del usuario (no hardcodear umbrales).