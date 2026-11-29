---
name: hackaton-30x
description: "Guía operativa del reto 'Banca agéntica' (Belo × Hackathon 30X) en HackRadar. Enseña dónde buscar, qué buscar y qué hacer en https://hackradar.30x.com para no incumplir líneas rojas del reto. Se activa para cualquier trabajo relacionado con el reto, el entregable, el Demo Day o el reto extra 'Construye en Público'."
license: MIT
metadata:
  author: "mmlufer / Automatizate-Team"
  version: "1.0"
  source_url: "https://hackradar.30x.com/recursos/banca-agentica"
  source_accessed: "2026-11-27"
---

# Skill hackaton-30x — Reto "Banca agéntica" (Belo × Hackathon 30X)

## Activation Contract

Carga esta skill cuando el trabajo toque cualquiera de estos temas:

- El reto "Banca agéntica" en HackRadar (https://hackradar.30x.com/recursos/banca-agentica).
- Líneas rojas del reto: qué entra, qué no entra, entregables, evaluación.
- Registro de belotag en HackRadar / Equipos.
- Reto extra "Construye en Público" (publicaciones en redes, grupo de WhatsApp).
- Demo Day (29/11/2026): demo de 50 segundos, pitch, repositorio público.
- El repo local `docs/red-lines-reto.md` y su alineación con `README.md`, `ROADMAP.md`, `AGENTS.md`.

No es para código financiero puro ni para arquitectura de agentes; es para **navegar el reto y sus reglas**.

---

## 1. HackRadar — dónde buscar y qué buscar

### Sitemap del sitio

Consulta `.agents/skills/hackaton-30x/references/sitemap-hackradar.md` para el mapa completo de URLs del sitio, incluyendo retos activos, documentos de trabajo, beneficios de patrocinadores y fechas clave.

### URLs y secciones clave (verificadas por webscraping)

| Sección | URL | Qué buscar |
|---|---|---|
| Panel / Inicio | `https://hackradar.30x.com/` | Dashboard, estado de cuenta, equipo (4/5 integrantes), proyecto (paso 4 de 5), cuenta atrás para entrega. |
| Agenda | `https://hackradar.30x.com/agenda` | Charlas, talleres, horarios, hubs presenciales (Caracas, Bogotá, Lima), transmisiones, cronograma. |
| Recursos | `https://hackradar.30x.com/recursos` | Los 4 retos activos, documentos de trabajo, beneficios de patrocinadores (GCP, Lovable, Sol AI Plus). |
| Reto Banca agéntica | `https://hackradar.30x.com/recursos/banca-agentica` | Contexto, ideas, requisitos, entregable, belotag, evaluación, Construye en Público, documentos de trabajo. |
| Equipos | `https://hackradar.30x.com/teams` | Registro de belotag, membresía del equipo (404 si no autenticado). |
| Mi proyecto | `https://hackradar.30x.com/team/project` | Envío de proyecto, registro del proyecto del equipo, paso 4 de 5. |
| Mi perfil | `https://hackradar.30x.com/attendee/profile` | Perfil del participante, habilidades. |

### Documentos de trabajo del reto "Banca agéntica" (enlaces directos)

| Documento | URL | Tipo |
|---|---|---|
| Documentación del MCP de Belo: cómo conectarlo | `https://app.notion.com/p/belo/belo-para-agentes-c-mo-conectar-el-MCP-hackathon-27-11-424b23cb6b46819cb3b9edbc2057bb49?source=copy_link` | Notion |
| Documentación de stablecoins | `https://twinfinance.notion.site/hackathon-belo-twin-stablecoins` | Notion |
| Sesión de preparación sobre Belo (video) | `https://www.youtube.com/live/uy65j49e3No?si=BnCYD-hzLSfkGrPO` | YouTube |
| Descarga Belo | `https://belo.go.link/jeEN1` | App / descarga |

### Secciones del reto "Banca agéntica" y qué extraer de cada una

| ID | Sección | Qué buscar | Acción del equipo |
|---|---|---|---|
| 01 | Contexto | Problema que resuelve Belo (MCP, API, cuentas, pagos, tarjetas, rendimientos, dólares digitales para agentes). | Alinear el pitch con este problema real. |
| 02 | A quién le sirve | Personas y negocios de LATAM con plata en varias monedas y países. | Definir el usuario objetivo del demo. |
| 03 | Ideas para arranque | Agente de ahorro, agente para freelancers, agente de suscripciones, agente de compras con presupuesto. | Usar como inspiración, no copiar sin adaptar. |
| 04 | Todo proyecto debe resolver | **Reglas claras**, **Control humano**, **Transparencia**. | Líneas rojas obligatorias; incumplir = no cumple el mínimo. |
| 05 | Qué entra y qué no | Entra: MCP/API de Belo o datos simulados. No entra: sin límites/aprobación, datos reales de usuarios. | Líneas rojas de descalificación directa. |
| 06 | Entregable | Pitch, demo y repositorio público. Demo = al menos una operación punta a punta con reglas y explicación. | Checklist antes del Demo Day. |
| 07 | Tu belotag | Registrar belotag en Equipos si tienes cuenta en Belo. | Acción inmediata para los 4 integrantes sin belotag. |
| 08 | Cómo se evalúa | 5 criterios: Impacto (30%), Innovación (20%), Viabilidad técnica (20%), Viabilidad de implementación (20%), Presentación (10%). Top 10 pasa a la final. | Mapear líneas rojas a criterios. |
| 09 | Construye en Público | Publicar en redes desde el inicio del hackathon hasta el 1 de diciembre, etiquetar 30X y @makers_fellowship, usar #Hackathon30X, mandar link al grupo de WhatsApp. | Reto extra con puntos de visibilidad. |

---

## 2. Líneas rojas del reto (referencia cruzada con docs/red-lines-reto.md)

### Descalificación directa (el reto dice "No entra")

| # | Línea roja | Fuente HackRadar | Qué implica |
|---|---|---|---|
| 1 | Agente que opere sin límites ni aprobación humana | Sección 05 | Toda operación importante requiere `request_human_approval` antes de ejecutarse. |
| 2 | Solución que dependa de datos reales de usuarios | Sección 05 | Demo solo con mock de Belo o datos simulados. Cero datos reales en código, logs, screenshots, video. |
| 3 | No usar MCP/API de Belo ni datos simulados de Belo | Sección 05 | El agente debe conectar al mock de Belo (demo) o al MCP real (si hay belotag habilitado). |

### Requisitos obligatorios ("Todo proyecto debe resolver")

| # | Línea roja | Fuente HackRadar | Qué implica |
|---|---|---|---|
| 4 | El usuario define reglas, límites y presupuesto | Sección 04 | Todo umbral de aprobación, porcentaje y presupuesto viene de `config/rules.yaml`, nunca hardcodeado. |
| 5 | Aprobación humana previa en operaciones importantes | Sección 04 | Umbral por defecto $100. Por encima, pausa y espera OK. |
| 6 | Explicación en lenguaje simple de cada movimiento | Sección 04 | Cada acción del agente devuelve resumen: qué hizo, por qué, con cuánto dinero. |

### Entregables (si faltan, no presentamos)

| # | Línea roja | Fuente HackRadar | Qué implica |
|---|---|---|---|
| 7 | Sin demo punta a punta | Sección 06 | Demo del 29/11 debe mostrar una operación completa (ingreso → split → pago con/sin aprobación → resumen). |
| 8 | Sin repositorio público | Sección 06 | Repo público y al día (README, ROADMAP, CHANGELOG, docs). |
| 9 | Sin pitch | Sección 06 | Pitch listo para el Demo Day (`docs/pitch.md`). |

> Consulta siempre `docs/red-lines-reto.md` en el repo antes de cada commit, demo o presentación. Ese documento es la copia local de estas líneas rojas con referencias cruzadas a `README.md`, `ROADMAP.md`, `AGENTS.md`, `docs/architecture.md` y `docs/pitch.md`.

---

## 3. Qué hacer — checklist operativo por fecha

### Hoy (27/11/2026) — acciones inmediatas

1. **Belotag:** Los 4 integrantes sin belotag (Abdiel, Abdil, Gandhi, Juan) deben revisar su correo de Belo o registrar su belotag en HackRadar > Equipos hoy para quedar habilitados al MCP mañana 28/11.
2. **Construye en Público:** Abdil publica la primera foto/captura con el problema y el equipo en LinkedIn, X, Instagram o TikTok. Etiquetar a 30X y @makers_fellowship, usar #Hackathon30X, y mandar el link al grupo de WhatsApp del reto.
3. **Líneas rojas:** Revisar `docs/red-lines-reto.md` con el equipo y acordar que nadie cruza las líneas 1-6.

### Mañana (28/11/2026)

1. Verificar acceso al MCP real de Belo. Si no llega, la demo sigue con el mock y no se retrasa.
2. Abdiel + Juan Guillermo: redimir Lovable en HackRadar y arrancar el frontend H3.
3. Luis: redimir créditos GCP (USD 300) en HackRadar para el despliegue en Cloud Run.

### Antes del Demo Day (29/11/2026)

1. Demo de 50 segundos ensayada desde `git clone` limpio, cubriendo los 4 escenarios del pitch (ingreso, split automático, pago dentro de límite, cobro inusual con aprobación, resumen).
2. Frontend H3 desplegado en GCP con URL accesible para el jurado sin instalar nada.
3. Al menos una publicación de "Construye en Público" enviada al grupo de WhatsApp.
4. `docs/pitch.md` actualizado y alineado con `README.md` y `docs/architecture.md`.
5. Tests en verde (`pytest tests/ -v`) y smoke test del core pasando.

### Hasta el 1 de diciembre de 2026 (Construye en Público)

1. Publicar varias veces en redes (no solo una): problema, avances del sábado, aprendizajes con GCP/Lovable/Belo MCP, demo final.
2. Mandar cada link al grupo de WhatsApp del reto (lo que no llega al grupo no cuenta).

---

## 4. Referencias cruzadas en el repositorio

| Archivo | Qué aporta a esta skill |
|---|---|
| `docs/red-lines-reto.md` | Copia local de las líneas rojas con checklist y prioridades. |
| `README.md` | Core Principles, Demo Scenario, Evaluation Alignment, roles del equipo, belotags pendientes. |
| `ROADMAP.md` | Hitos H1-H4, definición de v1.0.0, bloqueos conocidos, etiquetado `roadmap-vX.Y.Z`. |
| `AGENTS.md` | Security considerations (secretos, approval_threshold_usd, TransactionManager, idempotencia), build/test commands. |
| `docs/architecture.md` | Agent Farm y core determinístico. |
| `docs/pitch.md` | Pitch de 2 minutos para el Demo Day. |
| `config/rules.example.yaml` | Reglas del usuario (no hardcodear umbrales). |
| `.agents/skills/hackaton-30x/references/sitemap-hackradar.md` | Mapa completo de URLs de HackRadar: retos, documentos de trabajo, beneficios, fechas clave. |

---

## 6. Cómo usar esta skill en un agente delegado

Cuando delegues trabajo relacionado con el reto, incluye en el prompt del subagente:

```
## Skills to load before work
- .agents/skills/hackaton-30x/SKILL.md
```

Y agrega:

```
Lee la skill hackaton-30x antes de trabajar. Respeta las líneas rojas del reto "Banca agéntica" (secciones 04 y 05 de HackRadar). No uses datos reales de usuarios. Toda operación importante requiere aprobación humana previa. La demo debe mostrar una operación punta a punta con reglas y explicación. Consulta el sitemap en references/sitemap-hackradar.md para encontrar URLs de HackRadar.
```

## 7. Output contract

Después de usar esta skill, reportar:

- Qué sección de HackRadar se consultó y qué se extrajo.
- Qué líneas rojas aplican al cambio o decisión que se está tomando.
- Qué acción del checklist operativo quedó pendiente (belotag, publicación, demo, despliegue).
- Si se cruzó o está a punto de cruzarse alguna línea roja: detenerse y reportar la decisión necesaria al humano.
- Qué script de `scripts/` o test de `testing/` se ejecutó y cuál fue el resultado.

---

*Equipo Automatizate — Hackathon 30X × Makers · Nov 27–29, 2026*  
*Fuente: https://hackradar.30x.com/recursos/banca-agentica (accedido 2026-11-27)*