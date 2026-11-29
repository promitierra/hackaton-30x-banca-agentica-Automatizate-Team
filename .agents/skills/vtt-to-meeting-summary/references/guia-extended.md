# Guía Extendida: VTT → Resumen de Reunión

## Tabla de compatibilidad por plataforma

| Plataforma      | Formato speaker en VTT                 | Notas                                    |
| --------------- | -------------------------------------- | ---------------------------------------- |
| Microsoft Teams | `<v Nombre Apellido>texto</v>`         | Nombre completo oficial de Teams         |
| Zoom            | `Nombre Apellido: texto` (texto plano) | Depende de la config de la cuenta        |
| Google Meet     | Sin speaker (solo timestamps)          | Requiere diarización previa              |
| Otter.ai        | `Nombre: texto`                        | Ya tiene aliases configurables en la app |
| Rev.com         | `SPEAKER_N:` o nombre asignado         | Formato propio, semi-VTT                 |

Para Meet/Rev sin speaker: el script asigna `Desconocido`. El usuario debe revisar manualmente o usar un servicio de diarización (Whisper + pyannote) antes de correr el workflow.

---

## Cómo inferir el NAME_MAP

1. Leer las primeras 50 líneas del `full_dialogue.txt`
2. Listar todos los nombres únicos que aparecen antes del primer `:`
3. Para cada nombre largo, proponer un alias corto (primer nombre o apodo)
4. Confirmar con el usuario si algún alias es ambiguo

Ejemplo real (campaña Karol T):

```python
NAME_MAP = {
    "Karol Tatiana Arboleda Solano":                       "Karol T",
    "Fernando Moreno Montoya":                            "Fernando",
    "Sandra Plata Monsalve":                              "Sandra",
    "Diego Ortiz":                                        "Diego",
    "Heberth Tobar Vega - Director Organizaci&#243;n KasaT": "Heber",
    "Heberth Tobar Vega":                                 "Heber",
    "Julián Moreno":                                      "Julián",
    "Julian Moreno":                                      "Julián",
}
```

Nota: Teams puede generar entidades HTML en los nombres (`&#243;` = `ó`). Incluir ambas variantes en NAME_MAP.

---

## Ajuste de umbrales del depurador

| Parámetro                | Valor por defecto | Cuándo ajustar                                                                                            |
| ------------------------ | ----------------- | --------------------------------------------------------------------------------------------------------- |
| `ECHO_THRESHOLD`         | 0.72              | Bajar a 0.65 si hay mucho solapamiento de audio; subir a 0.80 si los participantes repiten para confirmar |
| `WORD_OVERLAP_THRESHOLD` | 0.65              | Bajar si el equipo usa jerga técnica repetitiva pero con distinto contexto                                |
| `WINDOW`                 | 3                 | Aumentar a 5 en reuniones con muchas interrupciones y retomas                                             |

---

## Plantilla del RESUMEN-TOMA-DECISIONES

```markdown
# RESUMEN EJECUTIVO Y TOMA DE DECISIONES

**Reunión:** [Nombre del equipo / proyecto]
**Fecha:** [Fecha y hora]
**Asistentes:** [Lista de aliases]
**Contexto:** [1-2 frases sobre el momento estratégico]

---

## 1. AGENDA / PUNTOS PRESENTADOS

[Numerar los puntos que el líder/moderador presentó al inicio]

---

## 2–N. [TEMA PRINCIPAL]

### Decisión adoptada

[Una oración directa: qué se decidió]

### Argumentos clave

- [Punto A]
- [Punto B]

### Acuerdos de ejecución

- [Quién hace qué, con qué plazo]

---

## [N+1]. LÍNEAS ROJAS CONSOLIDADAS

| #   | Línea roja                       | Origen             |
| --- | -------------------------------- | ------------------ |
| 1   | [Prohibición explícita acordada] | [Quién la planteó] |

---

## [N+2]. TAREAS Y RESPONSABILIDADES

| #   | Tarea             | Responsable | Urgencia                                |
| --- | ----------------- | ----------- | --------------------------------------- |
| 1   | [Acción concreta] | [Nombre]    | URGENTE / Esta semana / Próxima reunión |

---

## [N+3]. CITAS CLAVE

> "[Frase textual memorable]"
> — [Nombre]
```

---

## Señales de extracción

### Decisiones

Palabras que señalan decisión adoptada:

- "acordamos", "queda que", "vamos a hacer", "la conclusión es"
- "entonces", "definitivamente", "eso queda así"
- "no se puede", "eso no se hace más" (→ línea roja)

### Tareas

Palabras que señalan tarea asignada:

- "tú te encargas de", "necesito que", "antes del [fecha]"
- "para el próximo [evento]", "pendiente de", "¿quién lo hace?"
- imperativo directo + nombre: "Sandra, envía el"

### Líneas rojas

Solo prohibiciones _explícitas_:

- "eso jamás", "nunca más", "es innegociable"
- "no se publica sin [aprobación de X]"
- "no volvamos a"

### Citas

- Metáforas que encapsulan una posición: "no somos el carro amarillo"
- Frases con el formato "nosotros somos X, no Y"
- Declaraciones de principio sobre la estrategia o identidad

---

## Múltiples VTT de la misma reunión

Teams y Zoom a veces dividen en varios `.vtt` por:

- Corte de sesión (reconnect)
- Sala de espera / breakout room
- Límite de tiempo del archivo

`vtt_to_dialogue.py` los une automáticamente con marcadores `--- PARTE N ---`.
En el RESUMEN, usa esos marcadores para organizar las secciones temáticas si los temas son distintos entre partes.

---

## Organización por reunión (`organizar_reunion.py`)

Cada reunión procesada vive en su propia subcarpeta `<AAAA-MM-DD> - <Tema Principal>` dentro de la carpeta raíz. El script de etapa 0:

1. Crea la carpeta (validando `--fecha=AAAA-MM-DD`; sin él usa hoy).
2. Mueve hacia ella los `.vtt` sueltos de la raíz.
3. Genera ahí `full_dialogue.txt` y `full_dialogue_depurado.txt` (acepta `--name-map`).
4. Si la carpeta ya existe, agrega sufijo `-2`, `-3`… **ninguna reunión pisa archivos de otra**.
5. Emite un único JSON con `reunion_dir`, `vtts_moved`, estadísticas de conversión/depuración y la ruta esperada del RESUMEN.

El RESUMEN-TOMA-DECISIONES-YYYYMMDD.md se escribe dentro de esa misma carpeta: cada reunión queda autocontenida.

**Privacidad**: excluir de Git `*.vtt`, `full_dialogue.txt` y `full_dialogue_depurado.txt` (contienen PII dicha en la reunión); el RESUMEN sí se commitea.

---

## Troubleshooting

**Reducción < 10%**
→ Revisar que `NAME_MAP` esté correcto (nombres largos generan ecos que no se detectan sin alias).
→ Verificar que el archivo de entrada no sea ya el depurado.

**Reducción > 35%**
→ Muestrear las primeras 100 líneas de `full_dialogue_depurado.txt`.
→ Verificar que no se eliminaron turnos genuinos (dos personas con frases similares pero en contexto diferente).
→ Si hay pérdida, subir `ECHO_THRESHOLD` a 0.80.

**Speaker "Desconocido" permanente**
→ El VTT no incluye speaker (formato Google Meet).
→ Usar `pyannote-audio` + `whisper` para diarización antes del workflow.

**Nombres con HTML entities (`&#243;`)**
→ Incluir la versión con entity Y la versión limpia en `NAME_MAP`.
