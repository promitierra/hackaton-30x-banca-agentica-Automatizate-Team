#!/usr/bin/env python3
"""
depurar_dialogo.py — Etapa 2: depuración de ecos y ruido

Reduce tokens del diálogo preservando el sentido completo.

Técnicas:
  1. Aliases cortos de nombres (NAME_MAP)
  2. Unión de líneas fragmentadas del mismo hablante
  3. Eliminación de frases eco (mismo audio captado por distintos micrófonos)
  4. Eliminación de ruido oral sin contenido semántico

Uso:
  python3 depurar_dialogo.py <carpeta>
  python3 depurar_dialogo.py <carpeta> --name-map='{"Nombre": "Alias"}'
  python3 depurar_dialogo.py <carpeta> --input=mi_dialogo.txt

Salida: <carpeta>/full_dialogue_depurado.txt + JSON de estadísticas en stdout
"""

import re
import sys
import json
from difflib import SequenceMatcher
from pathlib import Path

# ── Configuración ───────────────────────────────────────────────────────────────

INPUT_PATTERN = "full_dialogue*.txt"  # glob dentro de la carpeta
OUTPUT_FILENAME = "full_dialogue_depurado.txt"

# ⚠️ Personalizar por proyecto:
NAME_MAP: dict[str, str] = {
    # "Nombre Completo": "Alias",
    # Ejemplo:
    # "Karol Tatiana Arboleda Solano": "Karol T",
    # "Fernando Moreno Montoya":       "Fernando",
}

SPEAKER_RE = re.compile(r"^([A-ZÁÉÍÓÚÑÜ][^:]{3,80}):\s*(.*)")
ECHO_THRESHOLD = 0.72
WORD_OVERLAP_THRESHOLD = 0.65
WINDOW = 3  # bloques a mirar atrás para detectar eco
# ⚠️ Descarta también interjecciones genuinas cortas ("Aldo.", "¿Me escuchan?")
MIN_ECHO_CHARS = 12
SHORT_TAIL_SIMILARITY = 0.70

NOISE_PATTERNS = [
    r"^[Yy]\.?$",
    r"^[Aa]\.?$",
    r"^[Ss]í\.?$",
    r"^[Nn]o\.?$",
    r"^Yeah\.?$",
    r"^And\.?$",
    r"^Writing\.?$",
    r"^Look\.?$",
    r"^Okey\.?$",
    r"^Ok\.?$",
    r"^Mm+\.?$",
    r"^Hmm+\.?$",
    r"^Uh+\.?$",
    r"^Eh+\.?$",
    r"^Ah+\.?$",
    r"^Thank you\.?$",
    r"^That\'s difficult\.?$",
    r"^Did you not\??$",
    r"^But\.{0,3}$",
    r"^\*\*\*+$",
    r"^\.+$",
]
NOISE_RE = re.compile("|".join(f"(?:{p})" for p in NOISE_PATTERNS), re.IGNORECASE)


# ── Utilidades ──────────────────────────────────────────────────────────────────


def normalize_name(raw: str) -> str:
    return NAME_MAP.get(raw.strip(), raw.strip())


def tokenize(text: str) -> set[str]:
    return set(w.lower() for w in re.findall(r"\b\w{4,}\b", text))


def word_overlap(a: str, b: str) -> float:
    ta, tb = tokenize(a), tokenize(b)
    return len(ta & tb) / len(ta) if ta else 0.0


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio() if a and b else 0.0


def is_echo(cur: str, prev: str) -> bool:
    """True si 'cur' es esencialmente repetición de 'prev'."""
    cur, prev = cur.strip(), prev.strip()
    if len(cur) < MIN_ECHO_CHARS:
        return True
    if similarity(cur, prev) >= ECHO_THRESHOLD:
        return True
    if len(cur) <= len(prev) and cur.lower() in prev.lower():
        return True
    if (
        len(cur) <= len(prev) * 2.5
        and word_overlap(cur, prev) >= WORD_OVERLAP_THRESHOLD
    ):
        return True
    if len(cur) < 80 and len(prev) > len(cur):
        if similarity(cur, prev[-len(cur) * 2 :]) >= SHORT_TAIL_SIMILARITY:
            return True
        if similarity(cur, prev[: len(cur) * 2]) >= SHORT_TAIL_SIMILARITY:
            return True
    return False


def is_noise(line: str) -> bool:
    return bool(NOISE_RE.fullmatch(line.strip()))


# ── Parser ───────────────────────────────────────────────────────────────────────


def parse_blocks(lines: list[str]) -> list[dict]:
    blocks: list[dict] = []
    speaker = None
    parts: list[str] = []

    def flush():
        nonlocal speaker, parts
        if speaker:
            text = " ".join(p for p in parts if p and not is_noise(p)).strip()
            text = re.sub(r"  +", " ", text)
            if text:
                blocks.append({"type": "speech", "speaker": speaker, "text": text})
        speaker = None
        parts = []

    for raw in lines:
        line = raw.rstrip("\n")
        if line.strip().startswith("--- PARTE"):
            flush()
            blocks.append({"type": "parte", "text": line.strip()})
            continue
        if not line.strip():
            parts.append("")
            continue
        m = SPEAKER_RE.match(line)
        if m:
            flush()
            speaker = normalize_name(m.group(1))
            parts = [m.group(2).strip()] if m.group(2).strip() else []
        else:
            if speaker:
                parts.append(line.strip())
            elif line.strip():
                blocks.append({"type": "raw", "text": line.strip()})
    flush()
    return blocks


def remove_echoes(blocks: list[dict]) -> list[dict]:
    result: list[dict] = []
    last_speech_indices: list[int] = []

    for block in blocks:
        if block["type"] != "speech":
            result.append(block)
            last_speech_indices = []
            continue

        # Fusionar con mismo hablante consecutivo
        if (
            last_speech_indices
            and result[last_speech_indices[-1]]["speaker"] == block["speaker"]
        ):
            result[last_speech_indices[-1]]["text"] += " " + block["text"]
            continue

        # Detectar eco en ventana
        if any(
            is_echo(block["text"], result[i]["text"])
            for i in last_speech_indices[-WINDOW:]
        ):
            continue

        result.append(block)
        last_speech_indices.append(len(result) - 1)

    return result


def render(blocks: list[dict]) -> str:
    lines: list[str] = []
    prev_type = None
    for block in blocks:
        t = block["type"]
        if t == "parte":
            if prev_type:
                lines.append("")
            lines.append(block["text"])
            lines.append("")
        elif t == "speech":
            text = re.sub(r"\b(Y\.|A\.)\s*", "", block["text"]).strip()
            if text:
                lines.append(f"{block['speaker']}: {text}")
        elif t == "raw":
            lines.append(block["text"])
        prev_type = t
    return "\n".join(lines) + "\n"


# ── Main ─────────────────────────────────────────────────────────────────────────


def main(argv: list[str] = sys.argv[1:]) -> dict:
    global NAME_MAP

    # Directorio de trabajo
    folder = Path(argv[0]) if argv and not argv[0].startswith("--") else Path(".")
    folder = folder.resolve()

    # NAME_MAP desde argumento
    custom_input = None
    for arg in argv:
        if arg.startswith("--name-map="):
            NAME_MAP.update(json.loads(arg.split("=", 1)[1]))
        if arg.startswith("--input="):
            custom_input = arg.split("=", 1)[1]

    # Localizar archivo de entrada
    if custom_input:
        in_path = folder / custom_input
    else:
        candidates = sorted(folder.glob(INPUT_PATTERN))
        # Preferir el más reciente que no sea el depurado
        candidates = [p for p in candidates if "depurado" not in p.name]
        if not candidates:
            print(json.dumps({"error": f"No se encontró {INPUT_PATTERN} en {folder}"}))
            sys.exit(1)
        in_path = candidates[0]

    out_path = folder / OUTPUT_FILENAME

    with open(in_path, encoding="utf-8") as f:
        lines = f.readlines()

    orig_chars = sum(len(l) for l in lines)
    blocks = parse_blocks(lines)
    speech_before = sum(1 for b in blocks if b["type"] == "speech")

    blocks = remove_echoes(blocks)
    speech_after = sum(1 for b in blocks if b["type"] == "speech")

    output = render(blocks)
    out_chars = len(output)
    reduction = (1 - out_chars / orig_chars) * 100 if orig_chars else 0

    out_path.write_text(output, encoding="utf-8")

    result = {
        "input_file": str(in_path),
        "output_file": str(out_path),
        "original_chars": orig_chars,
        "depurado_chars": out_chars,
        "reduction_pct": round(reduction, 1),
        "speech_blocks_before": speech_before,
        "speech_blocks_after": speech_after,
        "echoes_removed": speech_before - speech_after,
        "echo_block_reduction_pct": round(
            (1 - speech_after / speech_before) * 100, 1
        )
        if speech_before
        else 0.0,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    main()
