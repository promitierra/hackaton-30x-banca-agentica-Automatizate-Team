````skill
---
name: vtt-to-meeting-summary
description: Convierte archivos .vtt (Teams, Zoom, Google Meet) a un documento RESUMEN-TOMA-DECISIONES estructurado. Use when the user mentions archivos .vtt, transcripción de reunión, resumen de reunión, depurar diálogo, o quiere extraer decisiones/tareas/líneas-rojas de una transcripción. Organizes each meeting in its own folder named "AAAA-MM-DD - Tema Principal" and executes stages: (0) organizar_reunion.py creates the meeting folder, moves loose .vtt files and generates the dialogue there, (1) VTT → full_dialogue.txt, (2) depuración de ecos y ruido con depurar_dialogo.py, (3) generación del RESUMEN-TOMA-DECISIONES-YYYYMMDD.md con secciones de agenda, decisiones, tareas, líneas rojas y citas clave.
---

# VTT → Resumen de Reunión

Convierte transcripciones `.vtt` en documentos ejecutivos de toma de decisiones. Workflow en 3 etapas.

## Quick Start

```bash
# 1. Localizar VTTs sueltos
find . -maxdepth 2 -name "*.vtt" | sort

# 2. Organizar la reunión en su propia carpeta "<AAAA-MM-DD> - <Tema>" y generar diálogo depurado
python3 .agents/skills/vtt-to-meeting-summary/scripts/organizar_reunion.py \
    <carpeta_raiz> --tema="<Tema Principal>" [--fecha=AAAA-MM-DD] [--name-map='{…}']

# 3. Leer "<carpeta_raiz>/<AAAA-MM-DD - Tema>/full_dialogue_depurado.txt" en dos pasadas
#    y escribir el RESUMEN dentro de esa misma carpeta (paso AI)
```

## Core Workflow

### 0. Una carpeta por reunión

`organizar_reunion.py` crea `<raíz>/<AAAA-MM-DD> - <Tema Principal>/`, mueve hacia ella los `.vtt` sueltos y genera ahí `full_dialogue.txt` + `full_dialogue_depurado.txt`. Si la carpeta ya existe agrega sufijo `-2`, `-3`… — **ninguna reunión procesada pisa los archivos de otra**. Sin `--fecha` usa hoy; la correcta es la FECHA DE LA REUNIÓN.

### 1. Detectar archivos de entrada

Si ya existe una subcarpeta `AAAA-MM-DD - Tema` con `full_dialogue_depurado.txt` → **saltar al paso 3** directamente.

Si hay `.vtt` sueltos → ejecutar `organizar_reunion.py`.

```bash
ls <carpeta>/*.vtt 2>/dev/null || ls <carpeta>/*/full_dialogue_depurado.txt 2>/dev/null
```

### 2. Depurar el diálogo

```bash
python3 ~/.copilot/skills/vtt-to-meeting-summary/scripts/depurar_dialogo.py <carpeta>
# Salida: full_dialogue_depurado.txt
# Meta: reducción ≥ 15% de caracteres, 0% pérdida de contenido
```

**Antes de ejecutar:** inferir el `NAME_MAP` desde las primeras 50 líneas del diálogo y actualizar la constante en el script o pasarlo como argumento. Ver [references/guia-extended.md](references/guia-extended.md) para tabla de plataformas.

### 3. Leer el diálogo depurado (dos pasadas)

```bash
# Pasada A: primeras ~150 líneas (apertura, agenda, temas iniciales)
head -150 full_dialogue_depurado.txt

# Pasada B: resto hasta el final (temas operativos, compromisos, cierre)
tail -n +150 full_dialogue_depurado.txt
```

### 4. Generar RESUMEN-TOMA-DECISIONES-YYYYMMDD.md

Usar la plantilla de [references/plantilla-resumen.md](references/plantilla-resumen.md). **Reglas de extracción:**

| Señal en el diálogo | Sección destino |
|---------------------|-----------------|
| "acordamos", "queda que", "vamos a", "la conclusión es" | Decisión adoptada |
| "tú te encargas", "necesito que", "antes del", "pendiente" | Tabla Tareas |
| "eso jamás", "nunca más", "es innegociable", "no se publica sin" | Líneas rojas |
| Frase contundente con metáfora o posición estratégica | Citas clave |
| Números: días, presupuesto, %, plazos | Contexto de la sección |

## Important Rules

- **SKILL.md es solo coordinación** — los scripts completos están en `scripts/`
- **NAME_MAP es obligatorio**: sin aliases el diálogo es ilegible. Inferir desde el VTT antes de depurar.
- **No comprimir secciones**: más vale un RESUMEN largo y completo que uno corto e incompleto
- **Líneas rojas**: solo prohibiciones *explícitas* acordadas, nunca interpretaciones
- **Citas**: usar comillas dobles y atribuir. Máximo 7 por RESUMEN.
- **Umbral de calidad del depurador**: reducción < 10% → revisar NAME_MAP; reducción > 35% → muestrear salida para verificar que no se perdió contenido real. **Nota**: cuando los ecos son turnos cortos, la reducción en caracteres puede ser baja aunque se eliminen muchos bloques — validar con `echo_block_reduction_pct` del JSON de estadísticas.
- **PII**: las transcripciones y diálogos pueden contener datos personales (cédulas, teléfonos) mencionados oralmente. Mantener `.vtt` y `full_dialogue*.txt` fuera de Git (`.gitignore`) y commitear solo el RESUMEN.
- **Idioma**: respetar el idioma de la reunión en todo el RESUMEN

## Output Format

```json
{
  "reunion_dir": "transcripciones/2026-08-24 - Estrategia Digital",
  "vtts_moved": 2,
  "full_dialogue_chars": 81298,
  "depurado_chars": 78968,
  "reduction_pct": 2.9,
  "echo_block_reduction_pct": 37.3,
  "resumen_sections": 18,
  "resumen_tasks": 14,
  "resumen_red_lines": 9,
  "output_file": "RESUMEN-TOMA-DECISIONES-20260824.md"
}
```

## Invocación típica

```
Usuario: "Tengo los .vtt de la reunión del 18 feb en esta carpeta. Genera el resumen."

Agente:
  1. Detectar *.vtt sueltos e inferir NAME_MAP desde los hablantes reales
  2. Ejecutar organizar_reunion.py --tema="..." --fecha=<fecha de la reunión> --name-map='...'
  3. Leer full_dialogue_depurado.txt de la carpeta de la reunión en dos pasadas
  4. Escribir RESUMEN-TOMA-DECISIONES-<fecha>.md dentro de esa misma carpeta
  5. Reportar estadísticas en formato JSON
```
````
