"""Validación local y segmentación de texto para la API de Sol."""

from __future__ import annotations

import re

MAX_SPEECH_CHARS = 3000
MAX_INSTRUCTION_CHARS = 500
OUTPUT_FORMATS = ("mp3", "wav", "pcm")
GENDERS = ("female", "male")
AGES = ("young", "middle_aged", "old")
STYLE_POSITIONS = ("start", "middle", "end")

_BOUNDARY = re.compile(r"(?<=[.!?…])\s+")
_COUNTRY_CODE = re.compile(r"[A-Za-z]{2}")


class SolValidationError(ValueError):
    """El payload no cumple el contrato público de Sol."""


def validate_speech_request(
    text: str,
    *,
    speed: float = 1.0,
    output_format: str = "mp3",
    instruction: str | None = None,
    voice_id: str | None = None,
) -> str:
    """Valida los campos antes de gastar créditos de voz; no modifica el texto."""
    if not isinstance(text, str) or not text.strip():
        raise SolValidationError("text must be a nonblank string.")
    if len(text) > MAX_SPEECH_CHARS:
        raise SolValidationError(
            f"text has {len(text)} characters; Sol accepts at most {MAX_SPEECH_CHARS}. "
            "Split it with split_speech_text()."
        )
    if not isinstance(speed, (int, float)) or isinstance(speed, bool) or not 0.5 <= speed <= 2.0:
        raise SolValidationError("speed must be between 0.5 and 2.0.")
    if output_format not in OUTPUT_FORMATS:
        raise SolValidationError(f"output_format must be one of {OUTPUT_FORMATS}.")
    if instruction is not None and len(instruction) > MAX_INSTRUCTION_CHARS:
        raise SolValidationError(
            f"instruction has {len(instruction)} characters; the limit is {MAX_INSTRUCTION_CHARS}."
        )
    if voice_id is not None and (not isinstance(voice_id, str) or not voice_id.strip()):
        raise SolValidationError("voice_id must be a catalog ID or omitted.")
    return text


def validate_voice_controls(
    *,
    country: str | None = None,
    gender: str | None = None,
    age: str | None = None,
    style: str | None = None,
    style_position: str | None = None,
) -> None:
    """Valida la forma; la disponibilidad real se consulta en GET /v1/tts/controls."""
    if country is not None and not _COUNTRY_CODE.fullmatch(country):
        raise SolValidationError("country must be a two-letter code, e.g. CO.")
    if gender is not None and gender not in GENDERS:
        raise SolValidationError(f"gender must be one of {GENDERS}.")
    if age is not None and age not in AGES:
        raise SolValidationError(f"age must be one of {AGES}.")
    if style is not None and (not isinstance(style, str) or not style.strip()):
        raise SolValidationError("style must be a nonblank string from the controls catalog.")
    if style_position is not None and style_position not in STYLE_POSITIONS:
        raise SolValidationError(f"style_position must be one of {STYLE_POSITIONS}.")
    if style_position is not None and style is None:
        raise SolValidationError("style_position requires a structured style.")


def split_speech_text(text: str, limit: int = MAX_SPEECH_CHARS) -> list[str]:
    """Divide en frases sin perder ni un carácter; el llamador hace una request por parte."""
    if not isinstance(text, str) or not text.strip():
        raise SolValidationError("text must be a nonblank string.")
    if not isinstance(limit, int) or limit < 1:
        raise SolValidationError("limit must be a positive integer.")
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        remaining = len(text) - start
        if remaining <= limit:
            chunks.append(text[start:])
            break

        window = text[start : start + limit + 1]
        cut = 0
        for match in _BOUNDARY.finditer(window):
            if match.end() <= limit:
                cut = match.end()
        if cut <= 0:
            # Sin frontera de frase: se corta por espacio para no truncar en silencio.
            whitespace = max(window.rfind(" "), window.rfind("\n"), window.rfind("\t"))
            cut = whitespace + 1 if whitespace > 0 else limit
        chunks.append(text[start : start + cut])
        start += cut

    assert "".join(chunks) == text
    return chunks
