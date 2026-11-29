# Decantación de ideas — paso a paso

Embudo para evaluar ideas contra el reto ([reto.md](reto.md)). Cada paso es una compuerta: si la idea no pasa, se descarta o se ajusta antes de seguir. Una idea que pasa los 5 pasos es candidata a demo.

**Versión interactiva:** abrir [`embudo-de-ideas.html`](embudo-de-ideas.html) en el navegador; calcula el puntaje ponderado y la decisión. Los cambios se guardan solo en ese navegador; usar «Copiar resumen» para pasar resultados al registro de abajo.

**Regla de tiempo:** máximo 10 min por idea en los pasos 1 a 3; el paso 4 se hace en equipo.

---

## Paso 0 · Formular la idea en una línea

> «Un agente que **[acción financiera]** para **[persona]**, dentro de **[límites]**, y pide aprobación cuando **[condición]**.»

Si no cabe en una línea, no está lista para evaluarse.

---

## Paso 1 · Compuerta obligatoria (reglas del reto, sección 04 y 05)

Todas deben ser **Sí**. Un solo **No** descarta o obliga a rediseñar.

| # | Pregunta | Pasa si… |
|---|---|---|
| G1 | **Reglas claras:** ¿la persona define qué puede hacer el agente, con qué límites y presupuesto? | Hay reglas configurables (YAML) y al menos un límite numérico |
| G2 | **Control humano:** ¿las operaciones importantes se aprueban antes de ejecutarse? | Existe un umbral o condición que dispara aprobación |
| G3 | **Transparencia:** ¿el agente explica qué hizo, por qué y con cuánta plata? | Cada acción termina en un resumen en lenguaje simple |
| G4 | **Entra:** ¿usa el MCP/API de Belo o datos simulados que imiten sus productos? | Se puede demostrar con el mock |
| G5 | **No sale:** ¿evita operar sin límites y evita depender de datos reales de usuarios? | Ninguna operación es ilimitada; no requiere datos reales |

---

## Paso 2 · Compuerta de viabilidad (¿se puede mostrar a tiempo?)

| # | Pregunta | Pasa si… |
|---|---|---|
| V1 | **Punta a punta:** ¿se puede ejecutar al menos una operación completa (entrada → regla → ejecución → explicación)? | Se puede describir el flujo en ≤ 5 pasos |
| V2 | **Reutiliza el core:** ¿se apoya en lo ya construido (`TransactionManager`, reglas, tools)? | Solo requiere nuevas reglas y 1–3 tools |
| V3 | **Alcance al plazo:** ¿cabe en el tiempo restante antes del Demo Day? | Estimación ≤ el tiempo disponible, con margen |
| V4 | **Sin dependencias externas frágiles:** ¿evita OCR, WhatsApp, webhooks reales u otras integraciones nuevas? | Todo corre local con el mock |

Si V3 o V4 fallan pero la idea es buena: **muévela a «visión»** (slide del pitch), no a demo.

---

## Paso 3 · Puntaje con los criterios oficiales (sección 08)

Puntúa de 1 a 5 cada criterio. Puntaje final = suma ponderada (máx. 5.0).

| Criterio | Peso | Pregunta guía | 1 | 3 | 5 |
|---|---|---|---|---|---|
| Impacto en el reto | 30 % | ¿Resuelve el problema real que planteó Belo? | Tangencial | Resuelve parcialmente | Es exactamente banca agéntica |
| Innovación | 20 % | ¿Va más allá de lo obvio y usa la IA con intención? | Un script con LLM | IA decide en parte | La IA es esencial y hay una idea nueva |
| Viabilidad técnica | 20 % | ¿Funciona de punta a punta? | Solo diapositivas | Funciona con huecos | Demo completa y estable |
| Viabilidad de implementación | 20 % | ¿Belo podría llevarlo a producto o probarlo pronto? | Requiere cambios grandes | Requiere trabajo moderado | Capa delgada sobre productos existentes |
| Presentación | 10 % | ¿Se entiende problema, solución y a quién sirve? | Confuso | Se entiende con explicación | Se entiende en 30 segundos |

**Fórmula:** `0.30·Impacto + 0.20·Innovación + 0.20·Téc + 0.20·Impl + 0.10·Presentación`

**Umbral sugerido:** ≥ 3.8 pasa; entre 3.0 y 3.7 se ajusta y se reevalúa; < 3.0 se descarta.

---

## Paso 4 · Prueba de la demo (2 minutos)

Guion mínimo que debe poder contarse sin saltos:

1. **Ingreso o disparador** (llega dinero, vence un cobro, se detecta algo).
2. **Regla aplicada** (el agente cita la regla que usó).
3. **Operación importante** → solicitud de aprobación → la persona aprueba o rechaza.
4. **Ejecución** vía core determinístico (con `tx_id`).
5. **Explicación** en lenguaje simple: qué hizo, por qué y con cuánta plata.

Pasa si el equipo puede ejecutar el guion en vivo, sin pasos manuales ocultos. Falla si algún paso requiere «imaginar» que funciona.

---

## Paso 5 · Decisión

| Resultado | Acción |
|---|---|
| Pasa G1–G5, V1–V4, puntaje ≥ 3.8 y paso 4 | **Demo principal** |
| Pasa G1–G5, falla V3 o V4, puntaje ≥ 3.8 | **Visión** (slide de «siguientes pasos») |
| Puntaje 3.0–3.7 | **Ajustar** y reevaluar una vez |
| Falla G1–G5 o puntaje < 3.0 | **Descartar** |

Registrar el resultado en la tabla de abajo con fecha y responsable.

---

## Plantilla por idea

```markdown
### Idea: <nombre>
**Una línea:** …
**Propuesta por:** …  **Fecha:** …

| Gate | G1 | G2 | G3 | G4 | G5 | V1 | V2 | V3 | V4 |
|---|---|---|---|---|---|---|---|---|---|
| Sí/No | | | | | | | | | |

| Criterio | Puntaje (1-5) | Justificación |
|---|---|---|
| Impacto (30 %) | | |
| Innovación (20 %) | | |
| Viabilidad técnica (20 %) | | |
| Viabilidad de implementación (20 %) | | |
| Presentación (10 %) | | |
| **Total ponderado** | | |

**Guion de demo (paso 4):** pasa / falla — …
**Decisión:** demo / visión / ajustar / descartar
```

---

## Registro de ideas evaluadas

| Idea | Gates | Puntaje | Decisión | Fecha |
|---|---|---|---|---|
| Freelancer: split de ingresos + suscripciones + aprobación | _pendiente_ | _pendiente_ | _pendiente_ | |
| UC-01 · Anticipos y legalización de gastos | _pendiente_ | _pendiente_ | _pendiente_ | |
| UC-02 · Agente tesorero para Agent Farms | _pendiente_ | _pendiente_ | _pendiente_ | |
| UC-01b · Anticipos con liquidación (reformulación de UC-01) | G1–G5 Sí · V3 por confirmar | 3.8 (preliminar, un solo evaluador) | Por confirmar | 2026-11-28 |
| MVP · Copiloto Bancario Agnóstico («Explica antes de pagar») | G1–G5 Sí · V1 Sí · V2 Parcial · V3 por confirmar · V4 Falla (sin recorte) | 3.9 (preliminar, un solo evaluador) | Demo si se recorta; si no, Visión ([reporte](../reports/ideacion-mvp-spec-2026-11-28.md)) | 2026-11-28 |
| Smart contract evaluador de transacciones | G4 No · V2–V4 No | 2.8 (preliminar, un solo evaluador) | Descartar; mención en visión: anclar auditoría ([reporte](../reports/ideacion-smart-contract-2026-11-28.md)) | 2026-11-28 |

> Las tres ideas existentes ([pitch.md](pitch.md), [use-cases.md](use-cases.md)) están listadas sin puntaje: el puntaje debe asignarlo el equipo, no un solo evaluador.
