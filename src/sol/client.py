"""Cliente de servidor reutilizable para Sol, basado en el SDK oficial buildsol."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, Field

from .validation import validate_speech_request, validate_voice_controls

_STATUS_MESSAGES = {
    400: "Sol rejected the request parameters.",
    401: "Sol API key is invalid, disabled or expired.",
    402: "Sol balance is insufficient for this operation.",
    403: "Sol account does not allow this operation.",
    404: "The requested Sol resource was not found.",
    413: "The Sol request is too large.",
    429: "Sol rate limit reached.",
    500: "Sol service error.",
    502: "Sol upstream error.",
    503: "Sol service is unavailable.",
}
_STATUS_CODES = {
    400: "invalid_request",
    401: "unauthorized",
    402: "insufficient_credit",
    403: "forbidden",
    404: "not_found",
    413: "too_large",
    429: "rate_limited",
    500: "server_error",
    502: "upstream_error",
    503: "unavailable",
}
_TRANSPORT_ERRORS = {"ConnectionError", "TimeoutError", "ProtocolError"}


class SolConfigurationError(RuntimeError):
    """Falta configuración de servidor o el SDK oficial."""


class SolServiceError(RuntimeError):
    """Fallo de Sol traducido a un código seguro para el llamador."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 502,
        code: str = "sol_error",
        request_id: str | None = None,
        retry_after: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.request_id = request_id
        self.retry_after = retry_after


class SolSettings(BaseModel):
    api_key: str = ""
    timeout_seconds: float = 120.0
    max_retries: int = 2
    voice_id: str | None = None
    tts_country: str | None = None
    tts_gender: str | None = None
    tts_age: str | None = None

    @classmethod
    def from_env(cls) -> SolSettings:
        """Lee configuración del entorno del servidor, nunca del navegador."""
        country = os.getenv("SOL_TTS_COUNTRY", "").strip()
        try:
            return cls(
                api_key=os.getenv("SOL_API_KEY", "").strip(),
                timeout_seconds=float(os.getenv("SOL_TIMEOUT_SECONDS", "120")),
                max_retries=int(os.getenv("SOL_MAX_RETRIES", "2")),
                voice_id=os.getenv("SOL_VOICE_ID", "").strip() or None,
                tts_country=country.upper() or None,
                tts_gender=os.getenv("SOL_TTS_GENDER", "").strip() or None,
                tts_age=os.getenv("SOL_TTS_AGE", "").strip() or None,
            )
        except ValueError as exc:
            raise SolConfigurationError(
                "SOL_TIMEOUT_SECONDS and SOL_MAX_RETRIES must be numeric."
            ) from exc


class SpeechResult(BaseModel):
    content: bytes
    content_type: str
    request_id: str | None = None
    characters: str | None = None
    sample_rate: str | None = None
    voice_id: str | None = None
    model_version: str | None = None
    warning: str | None = None


class SpeechSaveResult(BaseModel):
    path: str
    content_type: str
    request_id: str | None = None
    characters: str | None = None
    voice_id: str | None = None


class LiveSession(BaseModel):
    id: str
    model: str
    token: str
    url: str
    expires_in: int
    max_seconds: int | None = None
    audio_format: dict[str, Any] = Field(default_factory=dict)

    def __repr__(self) -> str:
        return (
            f"LiveSession(id={self.id!r}, expires_in={self.expires_in}, "
            "token=<redacted>)"
        )


def _service_error(exc: BaseException) -> SolServiceError:
    """Traduce errores del SDK sin filtrar el mensaje crudo al cliente."""
    status = getattr(exc, "status_code", None)
    headers = getattr(exc, "headers", None)
    get_header = headers.get if hasattr(headers, "get") else lambda _name: None
    request_id = getattr(exc, "request_id", None) or get_header("x-request-id")

    if isinstance(status, int):
        return SolServiceError(
            _STATUS_MESSAGES.get(status, "Sol request failed."),
            status_code=status,
            code=getattr(exc, "code", None) or _STATUS_CODES.get(status, "sol_error"),
            request_id=request_id,
            retry_after=get_header("retry-after"),
        )
    name = type(exc).__name__
    if name in _TRANSPORT_ERRORS or name in {"TimeoutError", "ConnectionError"}:
        return SolServiceError(
            "Sol request failed; partial responses are never retried automatically.",
            status_code=503,
            code="service_unavailable",
            request_id=request_id,
        )
    return SolServiceError(
        "Unexpected Sol SDK failure.",
        status_code=502,
        code="sdk_error",
        request_id=request_id,
    )


class SolClient:
    """Fachada del SDK oficial: voz y sesiones de transcripción en vivo."""

    def __init__(
        self,
        settings: SolSettings | None = None,
        *,
        sdk_factory: Callable[[], Any] | None = None,
    ) -> None:
        self.settings = settings or SolSettings.from_env()
        self._sdk_factory = sdk_factory or self._build_sdk
        self._sdk: Any | None = None

    def _build_sdk(self) -> Any:
        if not self.settings.api_key:
            raise SolConfigurationError(
                "SOL_API_KEY is not set. Set it in the server environment; "
                "never expose it to a browser or mobile app."
            )
        try:
            from buildsol import Sol
        except ImportError as exc:
            raise SolConfigurationError(
                "buildsol is not installed. Run: python -m pip install buildsol"
            ) from exc
        return Sol(
            api_key=self.settings.api_key,
            timeout=self.settings.timeout_seconds,
            max_retries=self.settings.max_retries,
        )

    @property
    def sdk(self) -> Any:
        if self._sdk is None:
            self._sdk = self._sdk_factory()
        return self._sdk

    def close(self) -> None:
        if self._sdk is not None and hasattr(self._sdk, "close"):
            self._sdk.close()
            self._sdk = None

    def __enter__(self) -> SolClient:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def _speech_params(
        self,
        text: str,
        *,
        speed: float,
        output_format: str,
        instruction: str | None,
        voice_id: str | None,
        country: str | None = None,
        gender: str | None = None,
        age: str | None = None,
        style: str | None = None,
        style_position: str | None = None,
    ) -> dict[str, Any]:
        text = validate_speech_request(
            text,
            speed=speed,
            output_format=output_format,
            instruction=instruction,
            voice_id=voice_id,
        )
        validate_voice_controls(
            country=country, gender=gender, age=age,
            style=style, style_position=style_position,
        )
        params: dict[str, Any] = {
            "text": text,
            "speed": speed,
            "output_format": output_format,
        }
        selected_voice = voice_id or self.settings.voice_id
        if selected_voice:
            params["voice_id"] = selected_voice
        for name, value in (
            ("country", country or self.settings.tts_country),
            ("gender", gender or self.settings.tts_gender),
            ("age", age or self.settings.tts_age),
            ("style", style),
            ("style_position", style_position),
        ):
            if value:
                params[name] = value
        if instruction:
            params["instruction"] = instruction
        return params

    def synthesize(
        self,
        text: str,
        *,
        speed: float = 1.0,
        output_format: str = "mp3",
        instruction: str | None = None,
        voice_id: str | None = None,
        country: str | None = None,
        gender: str | None = None,
        age: str | None = None,
        style: str | None = None,
        style_position: str | None = None,
    ) -> SpeechResult:
        """Descarga el audio completo; la respuesta es binaria, nunca JSON ni base64."""
        params = self._speech_params(
            text, speed=speed, output_format=output_format, instruction=instruction,
            voice_id=voice_id, country=country, gender=gender, age=age,
            style=style, style_position=style_position,
        )
        sdk = self.sdk
        try:
            audio = sdk.speech.create(**params)
        except Exception as exc:
            raise _service_error(exc) from exc

        headers = audio.headers
        content_type = str(headers.get("content-type", "application/octet-stream"))
        if not content_type.startswith("audio/") or not audio.content:
            raise SolServiceError(
                "Sol returned a non-audio or empty response.",
                status_code=502,
                code="invalid_audio_response",
                request_id=headers.get("x-request-id"),
            )
        return SpeechResult(
            content=bytes(audio.content),
            content_type=content_type.split(";", 1)[0].strip(),
            request_id=headers.get("x-request-id"),
            characters=headers.get("x-characters"),
            sample_rate=headers.get("x-sample-rate"),
            voice_id=headers.get("x-voice-id"),
            model_version=headers.get("x-model-version"),
            warning=headers.get("x-sol-warning"),
        )

    def save_speech(
        self,
        text: str,
        path: str | Path,
        *,
        speed: float = 1.0,
        output_format: str = "mp3",
        instruction: str | None = None,
        voice_id: str | None = None,
        country: str | None = None,
        gender: str | None = None,
        age: str | None = None,
        style: str | None = None,
        style_position: str | None = None,
    ) -> SpeechSaveResult:
        """Guarda el audio incrementalmente; descarta el archivo si el stream se corta."""
        params = self._speech_params(
            text, speed=speed, output_format=output_format, instruction=instruction,
            voice_id=voice_id, country=country, gender=gender, age=age,
            style=style, style_position=style_position,
        )
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        sdk = self.sdk
        try:
            with sdk.speech.stream(**params) as audio:
                audio.save(target)
                headers = audio.headers
        except Exception as exc:
            # Un stream parcial puede haberse cobrado; no se reintenta ni se entrega como válido.
            target.unlink(missing_ok=True)
            raise _service_error(exc) from exc

        if not target.exists() or target.stat().st_size == 0:
            target.unlink(missing_ok=True)
            raise SolServiceError(
                "Sol returned an empty audio stream.",
                status_code=502,
                code="invalid_audio_response",
            )
        return SpeechSaveResult(
            path=str(target),
            content_type=str(headers.get("content-type", "")).split(";", 1)[0].strip(),
            request_id=headers.get("x-request-id"),
            characters=headers.get("x-characters"),
            voice_id=headers.get("x-voice-id"),
        )

    def create_live_session(self, language: str = "es") -> LiveSession:
        """Crea la sesión en el servidor; devuelve un token de un solo uso al cliente."""
        if not isinstance(language, str) or not language.strip():
            raise ValueError("language must be a nonblank string.")
        sdk = self.sdk
        try:
            session = sdk.live.create_session(
                language=language.strip(), model="sol-transcribe-v1"
            )
        except Exception as exc:
            raise _service_error(exc) from exc

        url = str(session.get("url", ""))
        token = str(session.get("token", ""))
        if not token or not url.startswith(("ws://", "wss://")):
            raise SolServiceError(
                "Sol returned an invalid live session.",
                status_code=502,
                code="invalid_live_session",
            )
        return LiveSession(
            id=str(session.get("id", "")),
            model=str(session.get("model", "sol-transcribe-v1")),
            token=token,
            url=url,
            expires_in=int(session.get("expires_in", 60)),
            max_seconds=session.get("max_seconds"),
            audio_format=dict(session.get("audio_format") or {}),
        )
