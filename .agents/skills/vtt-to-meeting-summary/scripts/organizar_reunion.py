#!/usr/bin/env python3
"""
organizar_reunion.py — Etapa 0: una carpeta por reunión.

Crea la subcarpeta "<AAAA-MM-DD> - <Tema Principal>" dentro de la carpeta raíz,
mueve hacia ella los .vtt sueltos y genera ahí mismo full_dialogue.txt y
full_dialogue_depurado.txt. Si la subcarpeta ya existe agrega sufijo -2, -3…
así ninguna reunión procesada pisa los archivos de otra.

Uso:
  python3 organizar_reunion.py <carpeta_raiz> --tema="Estrategia Digital" \\
      [--fecha=2026-08-24] [--name-map='{...}']

Sin --fecha usa la fecha de hoy; la correcta es la FECHA DE LA REUNIÓN.
Salida: un único JSON en stdout con las rutas generadas.
"""

import io
import json
import re
import shutil
import sys
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vtt_to_dialogue import main as vtt_main
from depurar_dialogo import main as depurar_main

DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
UNSAFE_CHARS = '/:*?"<>|\\'


def slugify(tema: str) -> str:
    s = re.sub(r"\s+", " ", tema).strip()
    for ch in UNSAFE_CHARS:
        s = s.replace(ch, "-")
    s = re.sub(r"-{2,}", "-", s).strip(" -.")
    return s[:80]


def next_available(root: Path, base: str) -> Path:
    candidate = root / base
    n = 2
    while candidate.exists():
        candidate = root / f"{base}-{n}"
        n += 1
    return candidate


def fail(message: str) -> None:
    print(json.dumps({"error": message}, ensure_ascii=False))
    sys.exit(1)


def main(argv: list[str] = sys.argv[1:]) -> dict:
    folder = None
    tema = None
    fecha_iso = None
    extra_args: list[str] = []

    for arg in argv:
        if arg.startswith("--tema="):
            tema = arg.split("=", 1)[1]
        elif arg.startswith("--fecha="):
            fecha_iso = arg.split("=", 1)[1]
        elif arg.startswith("-") and folder is None:
            continue
        elif not arg.startswith("--"):
            folder = Path(arg)
        else:
            extra_args.append(arg)

    if folder is None:
        folder = Path(".")
    root = folder.expanduser().resolve()
    if not root.is_dir():
        fail(f"No existe la carpeta raíz: {root}")

    if not tema or not slugify(tema):
        fail('Falta --tema="<Tema Principal>"')

    if fecha_iso and not DATE_RE.fullmatch(fecha_iso):
        fail(f"--fecha debe ser AAAA-MM-DD, recibí: {fecha_iso}")
    fecha = fecha_iso or date.today().isoformat()

    vtts = sorted(root.glob("*.vtt"))
    if not vtts:
        fail(f"No hay .vtt sueltos en {root} para organizar")

    reunion_dir = next_available(root, f"{fecha} - {slugify(tema)}")
    reunion_dir.mkdir(parents=True)

    moved = []
    for vtt in vtts:
        destino = reunion_dir / vtt.name
        shutil.move(str(vtt), str(destino))
        moved.append(destino.name)

    quiet = io.StringIO()
    with redirect_stdout(quiet):
        conversion = vtt_main([str(reunion_dir), *extra_args])
        depuracion = depurar_main([str(reunion_dir), *extra_args])

    result = {
        "reunion_dir": str(reunion_dir),
        "fecha": fecha,
        "tema": tema,
        "vtts_moved": moved,
        "conversion": conversion,
        "depuracion": depuracion,
        "resumen_esperado": str(
            reunion_dir / f'RESUMEN-TOMA-DECISIONES-{fecha.replace("-", "")}.md'
        ),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    main()
