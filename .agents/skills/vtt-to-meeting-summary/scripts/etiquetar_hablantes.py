#!/usr/bin/env python3
"""
etiquetar_hablantes.py — Etiquetado de hablantes en transcripciones SIN etiquetas

Caso de uso: transcripción plana (a veces un solo párrafo, sin timestamps y sin
prefijos `Nombre:`) donde hay que segmentar en turnos y atribuir cada turno a uno
de dos hablantes.

El script hace el trabajo mecánico (segmentar y una primera pasada heurística) y
expone el resultado como un scaffold revisable. La atribución final es una
decisión de contenido: se corrige con `--override` y se re-renderiza.

Uso:
  # 1. Segmentar + primera pasada + informe de confianza
  python3 etiquetar_hablantes.py segmentar <archivo> [--scaffold salida.txt] \
      [--override "1-4:P,7:H,12-15:P"] [--max-report 80]

  # 2. Renderizar el documento final (verifica preservación del texto)
  python3 etiquetar_hablantes.py render <archivo> --labels P=Padre,H=Hijo \
      --out documento.md [--scaffold salida.txt] [--override "..."]

Salida: scaffold `NNN [P|H|?] texto` + informe por stdout; con `render`, el
Markdown con turnos agrupados y prefijados por hablante.
"""

import argparse
import re
import sys
import tempfile
from pathlib import Path

# ── Segmentación ───────────────────────────────────────────────────────────────

# Corta después de . ? ! … cuando le sigue un espacio y un inicio de oración.
# Los decimales (3.5) y horas (3:38) no matchean porque no llevan espacio+mayúscula.
SPLIT_RE = re.compile(r'(?<=[.?!…])\s+(?=[¿¡"«A-ZÁÉÍÓÚÑÜ0-9])')


def leer(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def segmentar(texto: str) -> list[str]:
    """Parte el texto en oraciones conservando el texto original intacto."""
    plano = re.sub(r"\s+", " ", texto).strip()
    partes = [p.strip() for p in SPLIT_RE.split(plano)]
    return [p for p in partes if p]


# ── Pistas de atribución (pesos) ───────────────────────────────────────────────

PISTAS = {
    "P": [
        (r"\bhijo\b", 6),
        (r"\bmi amor\b", 6),
        (r"\bpríncipe\b|\bcampeón\b|\bmi rey\b", 5),
        (r"¿\s*cierto\??|¿\s*verdad\??", 2),
        (r"\bte (gusta|gustan|parece|digo|invito|enseño|llevo|pregunto|ayudo)\b", 3),
        (r"\bquieres\b|\bquiere que\b", 3),
        (r"\busted (se|ha|tiene|sabe|es|va|quiere|dice|menciona|coge|aprieta)\b", 3),
        (
            r"\byo (trabajo|me levanto|creo|tengo|sé|aprendí|hablo|compró|compro|estoy|voy|puedo|le propongo|te)\b",
            3,
        ),
        (r"\bprogram\w*|\bsoftware\b|\bcódigo\b", 3),
        (
            r"\bbambuco\b|\bguitarra\b|\bcanción\b|\bclarinete\b|\btrompeta\b|\bpercusión\b|\bbatería\b",
            2,
        ),
        (r"\bEliana\b|\bSandra\b|\bHéctor\b|\bElbia\b|\bBiji\b", 5),
        (r"\bniveles? de comprensión\b|\bliteral\b|\binferencial\w*\b|\bcrítico\b", 4),
        (
            r"\breloj\b|\bmagnitud del tiempo\b|\blógica\b|\bfísica\b|\bmates?\b|\bmatemática\w*\b|\bvariable\b",
            3,
        ),
        (r"\bseñor de los anillos\b|\bhobbits?\b|\bdragones?\b", 2),
        (r"\bprofesor\w*\b|\bprofe\b", 1),
        (r"\bte invito\b|\bpodríamos\b|\bpropongo\b", 3),
    ],
    "H": [
        (
            r"\bmi (mamá|tía|abuela|primito|cuaderno|juego favorito|materia favorita|fruta favorita|animal preferido|mejor amigo|computador|celular|primo)\b",
            4,
        ),
        (r"\bRoblox\b", 3),
        (r"\b(tareas?|recreo|lonchera|colegio|salón|uniforme|profesora)\b", 2),
        (
            r"\bme (gusta|gustan|acuesto|levanto|despierto|saqué|tocó|traje|compré|tomo|dormí|gano)\b",
            2,
        ),
        (r"^(sí|no|mucho|bien|muy bien|también bien|también|ok|listo|ya)\b", 4),
        (r"\busted (sí|tiene|ha visto|se ha visto|le gusta|menciona)\b", 4),
        (r"\bel (de mi abuela|de mi tía|de mi mamá)\b", 4),
        (
            r"\b(Educación física|artística|ciencias naturales|inglés|matemáticas|sociales|lengua castilla)\b",
            2,
        ),
        (r"\b(primito|Emilio|Joaquín|Samuel|Miguel|José|Richard)\b", 2),
        (r"\bjalapeño\b|\bdoritos\b|\bespagueti\b|\bhelado\b|\bpaleta\b", 1),
    ],
}

REGLAS = {
    k: [(re.compile(p, re.IGNORECASE), w) for p, w in v] for k, v in PISTAS.items()
}


def puntuar(oracion: str) -> tuple[int, int]:
    p = sum(w for rx, w in REGLAS["P"] if rx.search(oracion))
    h = sum(w for rx, w in REGLAS["H"] if rx.search(oracion))
    if len(oracion) > 220:
        p += 1  # los turnos del adulto son más largos
    return p, h


def clasificar(p: int, h: int) -> tuple[str | None, str]:
    """Devuelve (etiqueta|None, confianza)."""
    if p >= 2 and h == 0:
        return "P", "alta"
    if h >= 2 and p == 0:
        return "H", "alta"
    if max(p, h) >= 3 and abs(p - h) >= 2:
        return ("P" if p > h else "H"), "media"
    return None, "baja"


# ── Overrides ──────────────────────────────────────────────────────────────────

ALIAS = {"p": "P", "padre": "P", "h": "H", "hijo": "H"}
SIN_ETIQUETA = (None, "?")
LARGO_TURNO = 90  # caracteres: por encima, se asume turno del adulto


def parsear_overrides(expresion: str | None) -> dict[int, str]:
    """Convierte "1-4:P,7:H" en {1..4: 'P', 7: 'H'}."""
    mapa: dict[int, str] = {}
    if not expresion:
        return mapa
    for trozo in expresion.split(","):
        trozo = trozo.strip()
        if not trozo:
            continue
        rango, _, etiqueta = trozo.partition(":")
        etiqueta = ALIAS.get(etiqueta.strip().lower(), etiqueta.strip().upper())
        if etiqueta not in ("P", "H"):
            raise SystemExit(f"Etiqueta inválida en override: {trozo!r} (usá P o H)")
        try:
            if "-" in rango:
                a, _, b = rango.partition("-")
                for i in range(int(a), int(b) + 1):
                    mapa[i] = etiqueta
            else:
                mapa[int(rango)] = etiqueta
        except ValueError:
            raise SystemExit(
                f"Rango inválido en override: {trozo!r} (esperado N o N-M)"
            ) from None
    return mapa


# ── Scaffold ───────────────────────────────────────────────────────────────────


def escribir_scaffold(
    path: Path, etiquetas: list[tuple[str | None, str]], oraciones: list[str]
) -> None:
    lineas = []
    for i, ((etq, _conf), txt) in enumerate(
        zip(etiquetas, oraciones, strict=True), start=1
    ):
        lineas.append(f"{i:04d} [{etq or '?'}] {txt}")
    path.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def resolver(
    oraciones: list[str], overrides: dict[int, str]
) -> list[tuple[str | None, str]]:
    """Primera pasada + herencia de vecinos + overrides."""
    crudo = [clasificar(*puntuar(o)) for o in oraciones]
    etiquetas: list[tuple[str | None, str]] = list(crudo)

    # Herencia: una oración sin etiqueta toma la del vecino más cercano con
    # etiqueta alta, solo si ambos vecinos coinciden.
    def vecino(idx: int, paso: int) -> str | None:
        j = idx + paso
        while 0 <= j < len(crudo):
            if crudo[j][1] == "alta" and crudo[j][0]:
                return crudo[j][0]
            j += paso
        return None

    for i, (etq, _conf) in enumerate(crudo):
        if etq is None:
            izq, der = vecino(i, -1), vecino(i, +1)
            if izq and der and izq == der:
                etiquetas[i] = (izq, "heredada")

    # Relleno direccional: lo que sigue sin resolver toma la etiqueta del turno
    # anterior (el diálogo de dos hablantes alterna y las intervenciones sueltas
    # del niño continúan el turno del niño).
    previo = None
    for i, (etq, _conf) in enumerate(etiquetas):
        if etq is None:
            if len(oraciones[i]) >= LARGO_TURNO:
                # En un diálogo adulto↔niño el turno largo es del adulto: una
                # oración extensa sin pistas propias no es una respuesta suelta.
                etiquetas[i] = ("P", "heredada-larga")
                previo = "P"
                continue
            if previo:
                etiquetas[i] = (previo, "heredada")
        if etq:
            previo = etq

    # Encabezado sin contexto previo: toma la etiqueta del primer turno resuelto.
    primero = next((e for e, _c in etiquetas if e), None)
    if primero:
        for i, (etq, _conf) in enumerate(etiquetas):
            if etq is None:
                etiquetas[i] = (primero, "heredada")

    for i, etq in overrides.items():
        if 1 <= i <= len(etiquetas):
            etiquetas[i - 1] = (etq, "override")

    return etiquetas


# ── Render ─────────────────────────────────────────────────────────────────────


def normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


def render(
    oraciones: list[str],
    etiquetas: list[tuple[str | None, str]],
    labels: dict[str, str],
    titulo: str,
    fuente: str,
    anexo: str = "",
) -> tuple[str, str]:
    turnos: list[tuple[str, list[str]]] = []
    for txt, (etq, _c) in zip(oraciones, etiquetas, strict=True):
        etiqueta = etq or "?"
        if turnos and turnos[-1][0] == etiqueta:
            turnos[-1][1].append(txt)
        else:
            turnos.append((etiqueta, [txt]))

    salida = [
        f"# {titulo}",
        "",
        f"Fuente: `{fuente}`",
        "",
        "Leyenda: " + " · ".join(f"**{labels[k]}:**" for k in ("P", "H")),
        "",
        "> Las etiquetas de hablante son inferidas por análisis de contenido "
        "(pistas léxicas y de rol), no provienen de la transcripción original.",
        "",
        "---",
        "",
    ]
    inicio_cuerpo = len(salida)
    for etiqueta, textos in turnos:
        nombre = labels.get(etiqueta, "Indeterminado")
        salida.append(f"**{nombre}:** " + " ".join(textos))
        salida.append("")
    cuerpo = "\n".join(salida[inicio_cuerpo:])
    if anexo.strip():
        salida.extend(["---", "", anexo.strip(), ""])
    return "\n".join(salida), cuerpo


def verificar(cuerpo_turnos: str, original: str) -> list[str]:
    """Compara los turnos (sin etiquetas) con el original normalizado."""
    sin_etiquetas = re.sub(r"\*\*(Padre|Hijo|Indeterminado):\*\*", "", cuerpo_turnos)
    a, b = normalizar(sin_etiquetas), normalizar(original)
    if a == b:
        return []
    import difflib

    return list(
        difflib.unified_diff(
            b.split(), a.split(), "original", "render", n=2, lineterm=""
        )
    )


# ── CLI ────────────────────────────────────────────────────────────────────────


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(
        description="Segmenta y etiqueta hablantes en transcripciones sin etiquetas.",
        epilog='Ejemplo: etiquetar_hablantes.py segmentar charla.md --override "1-4:P,5:H"',
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    for nombre, ayuda in (
        ("segmentar", "Segmentar, puntuar y escribir scaffold"),
        ("render", "Renderizar el Markdown final con turnos etiquetados"),
    ):
        s = sub.add_parser(nombre, help=ayuda)
        s.add_argument("archivo", help="Transcripción de entrada (texto plano)")
        s.add_argument("--scaffold", help="Ruta del scaffold (default: temporal)")
        s.add_argument("--override", help='Etiquetas fijas, ej. "1-4:P,7:H,12-15:P"')
        s.add_argument(
            "--max-report",
            type=int,
            default=80,
            help="Máximo de oraciones de baja confianza a listar (default 80; 0 = todas)",
        )
        if nombre == "render":
            s.add_argument("--out", required=True, help="Archivo Markdown de salida")
            s.add_argument(
                "--labels",
                default="P=Padre,H=Hijo",
                help="Mapeo de etiqueta a nombre visible (default P=Padre,H=Hijo)",
            )
            s.add_argument("--titulo", default="Transcripción etiquetada por hablante")
            s.add_argument(
                "--append", help="Markdown con secciones de análisis a anexar al final"
            )

    args = ap.parse_args(argv)

    original = leer(args.archivo)
    oraciones = segmentar(original)
    overrides = parsear_overrides(args.override)
    etiquetas = resolver(oraciones, overrides)

    scaffold = (
        Path(args.scaffold)
        if args.scaffold
        else Path(tempfile.gettempdir()) / (Path(args.archivo).stem + ".scaffold.txt")
    )
    escribir_scaffold(scaffold, etiquetas, oraciones)

    total = len(oraciones)
    conteo = {k: sum(1 for e, _ in etiquetas if e == k) for k in ("P", "H", None)}
    bajas = [
        (i, o)
        for i, (o, (e, _c)) in enumerate(
            zip(oraciones, etiquetas, strict=True), start=1
        )
        if e is None
    ]

    print(f"oraciones segmentadas : {total}")
    print(f"  Padre               : {conteo['P']}")
    print(f"  Hijo                : {conteo['H']}")
    print(f"  sin atribuir        : {conteo[None]}")
    print(f"scaffold              : {scaffold}")

    if bajas:
        limite = (
            len(bajas) if args.max_report == 0 else min(len(bajas), args.max_report)
        )
        print(
            f"\nBaja confianza ({len(bajas)}, mostrando {limite}) — revisar y fijar con --override:"
        )
        for i, txt in bajas[:limite]:
            print(f"  {i:04d} | {txt[:110]}")

    if args.cmd == "render":
        labels = dict(par.split("=", 1) for par in args.labels.split(","))
        anexo = leer(args.append) if args.append else ""
        md, cuerpo = render(
            oraciones, etiquetas, labels, args.titulo, Path(args.archivo).name, anexo
        )
        Path(args.out).write_text(md, encoding="utf-8")
        diff = verificar(cuerpo, original)
        if diff:
            print(f"\nPRESERVACIÓN DE TEXTO: FALLA ({len(diff)} líneas de diff)")
            print("\n".join(diff[:40]))
            return 1
        print("\nPRESERVACIÓN DE TEXTO: OK (el render reproduce el original)")
        print(f"documento             : {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
