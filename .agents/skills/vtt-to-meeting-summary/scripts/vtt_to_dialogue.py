#!/usr/bin/env python3
"""
vtt_to_dialogue.py — Etapa 1: VTT → full_dialogue.txt

Convierte archivos .vtt (Teams, Zoom, Google Meet) al formato:
  Hablante: texto del turno de habla

Uso:
  python3 vtt_to_dialogue.py <carpeta_con_vtts>
  python3 vtt_to_dialogue.py  # usa el directorio actual

Salida: <carpeta>/full_dialogue.txt
"""

import re
import sys
import json
from pathlib import Path

# ── Constantes ─────────────────────────────────────────────────────────────────

OUTPUT_FILENAME = "full_dialogue.txt"

# Personalizar por proyecto — puede sobreescribirse con argumento --name-map=<json>
NAME_MAP: dict[str, str] = {
    # "Nombre Completo Como Aparece En VTT": "AliasCorto",
}

# Regex timestamp VTT
TIMESTAMP_RE = re.compile(
    r"\d{2}:\d{2}:\d{2}[.,]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[.,]\d{3}"
)

# Formato W3C WebVTT: <v Speaker>texto</v>
SPEAKER_V_RE = re.compile(r"<v\s+([^>]+)>(.*?)</v>", re.DOTALL)

# Limpiar tags HTML/VTT
TAG_RE = re.compile(r"<[^>]+>")


# ── Funciones ──────────────────────────────────────────────────────────────────


def clean_name(name: str) -> str:
    name = name.strip()
    return NAME_MAP.get(name, name)


def clean_text(text: str) -> str:
    text = TAG_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_vtt(path: Path) -> list[dict]:
    """
    Parsea un .vtt y devuelve lista de {'speaker': str, 'text': str}.

    Soporta:
      - <v Speaker>texto</v>     (W3C / Teams)
      - "Speaker: texto"          (Zoom legacy)
      - Sin speaker               (asigna 'Desconocido')
    """
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    blocks: list[dict] = []
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        if line.startswith("WEBVTT") or not line:
            i += 1
            continue

        if re.fullmatch(r"\d+", line):
            i += 1
            continue

        if TIMESTAMP_RE.match(line):
            i += 1
            cue_lines: list[str] = []
            while i < len(lines) and lines[i].strip():
                cue_lines.append(lines[i])
                i += 1

            raw_text = " ".join(cue_lines)

            # Intentar <v Speaker>texto</v>
            m = SPEAKER_V_RE.search(raw_text)
            if m:
                speaker = clean_name(m.group(1))
                text = clean_text(m.group(2))
                if text:
                    blocks.append({"speaker": speaker, "text": text})
                continue

            # Intentar "Speaker: texto"
            clean = clean_text(raw_text)
            colon_pos = clean.find(":")
            if 0 < colon_pos < 60:
                possible_speaker = clean[:colon_pos].strip()
                if re.match(r"^[A-ZÁÉÍÓÚÑÜ\w\s\-\.]{2,55}$", possible_speaker):
                    text = clean[colon_pos + 1 :].strip()
                    if text:
                        blocks.append(
                            {
                                "speaker": clean_name(possible_speaker),
                                "text": text,
                            }
                        )
                    continue

            # Sin speaker
            if clean:
                blocks.append({"speaker": "Desconocido", "text": clean})
        else:
            i += 1

    return blocks


def merge_consecutive(blocks: list[dict]) -> list[dict]:
    """Fusiona turnos consecutivos del mismo hablante."""
    merged: list[dict] = []
    for b in blocks:
        if merged and merged[-1]["speaker"] == b["speaker"]:
            merged[-1]["text"] += " " + b["text"]
        else:
            merged.append({"speaker": b["speaker"], "text": b["text"]})
    return merged


def render_blocks(blocks: list[dict]) -> str:
    return "\n".join(f"{b['speaker']}: {b['text']}" for b in blocks) + "\n"


def main(argv: list[str] = sys.argv[1:]) -> dict:
    # Directorio de trabajo
    folder = Path(argv[0]) if argv and not argv[0].startswith("--") else Path(".")
    folder = folder.resolve()

    # NAME_MAP desde argumento opcional --name-map='{"Nombre": "Alias"}'
    global NAME_MAP
    for arg in argv:
        if arg.startswith("--name-map="):
            NAME_MAP.update(json.loads(arg.split("=", 1)[1]))

    vtt_files = sorted(folder.glob("*.vtt"))
    if not vtt_files:
        print(json.dumps({"error": f"No se encontraron .vtt en {folder}"}))
        sys.exit(1)

    all_parts: list[str] = []
    total_blocks = 0

    for idx, vtt_path in enumerate(vtt_files, 1):
        blocks = merge_consecutive(parse_vtt(vtt_path))
        total_blocks += len(blocks)
        if len(vtt_files) > 1:
            all_parts.append(f"\n--- PARTE {idx}: {vtt_path.stem} ---\n")
        all_parts.append(render_blocks(blocks))

    final_text = "\n".join(all_parts)
    out_path = folder / OUTPUT_FILENAME
    out_path.write_text(final_text, encoding="utf-8")

    result = {
        "vtt_files": len(vtt_files),
        "speech_blocks": total_blocks,
        "output_chars": len(final_text),
        "output_lines": final_text.count("\n"),
        "output_file": str(out_path),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    main()
