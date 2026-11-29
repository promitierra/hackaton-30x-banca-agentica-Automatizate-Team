"""Pruebas del cliente Sol con SDK real y transporte HTTP simulado."""

import json

import httpx
import pytest
from buildsol import Sol

from src.sol.client import (
    SolClient,
    SolConfigurationError,
    SolServiceError,
    SolSettings,
)
from src.sol.validation import (
    SolValidationError,
    split_speech_text,
    validate_speech_request,
    validate_voice_controls,
)


def _client(handler, **settings):
    http = httpx.Client(transport=httpx.MockTransport(handler))

    def factory():
        return Sol(api_key="test-key", http_client=http, max_retries=0)

    return SolClient(SolSettings(api_key="test-key", **settings), sdk_factory=factory)


def test_synthesize_returns_binary_audio_and_preserves_headers():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200,
            content=b"\xff\xfb\x90\x64audio-bytes",
            headers={
                "content-type": "audio/mpeg",
                "x-request-id": "req-123",
                "x-characters": "5",
                "x-sample-rate": "24000",
                "x-voice-id": "voice-from-catalog",
                "x-model-version": "v1",
            },
        )

    result = _client(handler).synthesize("Hola.", voice_id="voice-from-catalog")

    assert result.content == b"\xff\xfb\x90\x64audio-bytes"
    assert result.content_type == "audio/mpeg"
    assert result.request_id == "req-123"
    assert result.characters == "5"
    assert result.sample_rate == "24000"
    assert result.voice_id == "voice-from-catalog"
    assert json.loads(calls[0].content) == {
        "text": "Hola.",
        "speed": 1.0,
        "output_format": "mp3",
        "voice_id": "voice-from-catalog",
    }
    assert calls[0].headers["authorization"] == "Bearer test-key"


def test_synthesize_maps_api_error_without_retrying():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            401,
            json={"error": {"code": "unauthorized", "message": "bad key"}},
            headers={"x-request-id": "req-err", "retry-after": "9"},
        )

    with pytest.raises(SolServiceError) as raised:
        _client(handler).synthesize("Hola.")

    assert raised.value.status_code == 401
    assert raised.value.code == "unauthorized"
    assert raised.value.request_id == "req-err"
    assert len(calls) == 1


def test_synthesize_surfaces_retry_after_on_rate_limit():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            json={"error": {"code": "rate_limited", "message": "slow down"}},
            headers={"retry-after": "12"},
        )

    with pytest.raises(SolServiceError) as raised:
        _client(handler).synthesize("Hola.")

    assert raised.value.status_code == 429
    assert raised.value.retry_after == "12"


def test_create_live_session_returns_single_use_token():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200,
            json={
                "id": "session-1",
                "model": "sol-transcribe-v1",
                "token": "one-time-token",
                "url": "wss://api.buildsol.ai/v1/audio/transcriptions/live",
                "expires_in": 60,
                "max_seconds": 300,
                "audio_format": {"codec": "pcm16le", "sample_rate": 16000},
            },
        )

    session = _client(handler).create_live_session(language="es")

    assert session.token == "one-time-token"
    assert session.expires_in == 60
    assert session.max_seconds == 300
    assert "one-time-token" not in repr(session)
    assert calls[0].url.path == "/v1/audio/transcription-sessions"
    assert json.loads(calls[0].content) == {"model": "sol-transcribe-v1", "language": "es"}


def test_save_speech_writes_streamed_audio(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=b"incremental-audio",
            headers={"content-type": "audio/mpeg", "x-request-id": "req-save"},
        )

    target = tmp_path / "audio" / "explicacion.mp3"
    result = _client(handler).save_speech("Hola.", target)

    assert target.read_bytes() == b"incremental-audio"
    assert result.request_id == "req-save"


def test_save_speech_discards_partial_audio_on_interrupted_stream(tmp_path):
    def stream():
        yield b"partial"
        raise httpx.ReadError("connection cut")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=stream(), headers={"content-type": "audio/mpeg"})

    target = tmp_path / "partial.mp3"
    with pytest.raises(SolServiceError):
        _client(handler).save_speech("Hola.", target)

    assert not target.exists()


def test_missing_key_fails_closed():
    with pytest.raises(SolConfigurationError):
        SolClient(SolSettings(api_key="")).synthesize("Hola.")


def test_validation_rejects_empty_oversized_and_bad_controls():
    with pytest.raises(SolValidationError):
        validate_speech_request("   ")

    with pytest.raises(SolValidationError) as raised:
        validate_speech_request("a" * 3001)
    assert "split_speech_text" in str(raised.value)

    with pytest.raises(SolValidationError):
        validate_speech_request("Hola.", speed=2.1)

    with pytest.raises(SolValidationError):
        validate_speech_request("Hola.", output_format="ogg")


def test_synthesize_forwards_structured_voice_controls():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(
            200,
            content=b"audio",
            headers={"content-type": "audio/mpeg", "x-voice-id": "v_aaasbr3650tioh"},
        )

    client = _client(
        handler,
        voice_id="v_aaasbr3650tioh",
        tts_country="CO",
        tts_gender="female",
        tts_age="young",
    )
    result = client.synthesize(
        text="Hola.", style="sighs", style_position="end"
    )

    assert result.voice_id == "v_aaasbr3650tioh"
    assert calls[0] == {
        "text": "Hola.",
        "speed": 1.0,
        "output_format": "mp3",
        "voice_id": "v_aaasbr3650tioh",
        "country": "CO",
        "gender": "female",
        "age": "young",
        "style": "sighs",
        "style_position": "end",
    }


def test_voice_controls_validation_rejects_invalid_values():
    with pytest.raises(SolValidationError):
        validate_voice_controls(gender="other")
    with pytest.raises(SolValidationError):
        validate_voice_controls(age="teen")
    with pytest.raises(SolValidationError):
        validate_voice_controls(country="COL")
    with pytest.raises(SolValidationError):
        validate_voice_controls(style_position="end")
    validate_voice_controls(style="sighs", style_position="middle")


def test_split_speech_text_keeps_every_character():
    text = ("Primera frase. Segunda frase. Tercera frase. " * 200)
    chunks = split_speech_text(text, limit=200)
    assert "".join(chunks) == text
    assert all(len(chunk) <= 200 for chunk in chunks)
    assert len(chunks) > 1
