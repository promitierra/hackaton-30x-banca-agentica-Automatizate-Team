"""Pruebas del proxy autenticado de Sol con cliente simulado."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api import main
from src.api.limits import DuplicateSubmissionError, InFlightGuard, RateLimiter, payload_key
from src.sol.client import LiveSession, SolConfigurationError, SolServiceError, SpeechResult

AUTH = {"Authorization": "Bearer backend-secret", "X-Sol-User-Id": "user-1"}


class FakeSolClient:
    def __init__(self, *, speech=None, session=None, error=None) -> None:
        self.speech = speech or SpeechResult(content=b"audio-binario", content_type="audio/mpeg",
                                             request_id="req-1", characters="5")
        self.session = session or LiveSession(
            id="s1",
            model="sol-transcribe-v1",
            token="one-time-token",
            url="wss://api.buildsol.ai/v1/audio/transcriptions/live",
            expires_in=60,
            max_seconds=300,
            audio_format={"codec": "pcm16le", "sample_rate": 16000},
        )
        self.error = error
        self.closed = False

    def synthesize(self, **_kwargs):
        if self.error:
            raise self.error
        return self.speech

    def create_live_session(self, **_kwargs):
        if self.error:
            raise self.error
        return self.session

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("SOL_BACKEND_TOKEN", "backend-secret")
    monkeypatch.setenv("SOL_API_KEY", "must-never-leak")
    monkeypatch.setattr(main, "limiter", RateLimiter(speech_per_minute=2, live_session_per_minute=2))
    monkeypatch.setattr(main, "inflight", InFlightGuard())
    with TestClient(main.app) as client:
        yield client
    main.app.dependency_overrides.clear()


def _override(fake):
    main.app.dependency_overrides[main.get_sol_client] = lambda: fake


def test_speech_returns_binary_audio_and_metadata(api):
    fake = FakeSolClient()
    _override(fake)

    response = api.post("/api/sol/speech", headers=AUTH, json={"text": "Hola."})

    assert response.status_code == 200
    assert response.content == b"audio-binario"
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.headers["x-request-id"] == "req-1"
    assert response.headers["cache-control"] == "no-store"
    assert fake.closed is True


def test_requires_backend_token_and_valid_user(api):
    response = api.post("/api/sol/speech", json={"text": "Hola."})
    assert response.status_code == 401

    response = api.post(
        "/api/sol/speech",
        headers={"Authorization": "Bearer backend-secret", "X-Sol-User-Id": "../bad"},
        json={"text": "Hola."},
    )
    assert response.status_code == 400


def test_rate_limit_is_per_user(api):
    _override(FakeSolClient())
    for _ in range(2):
        assert api.post("/api/sol/speech", headers=AUTH, json={"text": "Hola."}).status_code == 200

    limited = api.post("/api/sol/speech", headers=AUTH, json={"text": "Hola."})
    assert limited.status_code == 429
    assert limited.headers["retry-after"].isdigit()
    assert limited.json()["error"]["code"] == "rate_limited"

    other = dict(AUTH, **{"X-Sol-User-Id": "user-2"})
    assert api.post("/api/sol/speech", headers=other, json={"text": "Hola."}).status_code == 200


def test_sol_error_is_mapped_without_leaking_key(api):
    _override(FakeSolClient(error=SolServiceError("Sol balance is insufficient", status_code=402,
                                                  code="insufficient_credit")))
    response = api.post("/api/sol/speech", headers=AUTH, json={"text": "Hola."})
    assert response.status_code == 402
    assert response.json()["error"]["code"] == "insufficient_credit"
    assert "must-never-leak" not in response.text


def test_configuration_error_fails_closed(api):
    _override(FakeSolClient(error=SolConfigurationError("SOL_API_KEY is not set.")))
    response = api.post("/api/sol/speech", headers=AUTH, json={"text": "Hola."})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "configuration_missing"


def test_speech_forwards_voice_controls(api):
    captured = {}

    class RecordingClient(FakeSolClient):
        def synthesize(self, **kwargs):
            captured.update(kwargs)
            return self.speech

    _override(RecordingClient())
    response = api.post(
        "/api/sol/speech",
        headers=AUTH,
        json={
            "text": "Hola.",
            "country": "CO",
            "gender": "female",
            "age": "young",
            "style": "sighs",
            "style_position": "end",
        },
    )
    assert response.status_code == 200
    assert captured["country"] == "CO"
    assert captured["gender"] == "female"
    assert captured["age"] == "young"
    assert captured["style"] == "sighs"
    assert captured["style_position"] == "end"


def test_speech_rejects_invalid_voice_control(api):
    # Cliente real: la validación ocurre antes de crear el SDK o gastar créditos.
    response = api.post(
        "/api/sol/speech",
        headers=AUTH,
        json={"text": "Hola.", "gender": "other"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_live_session_never_exposes_api_key(api):
    _override(FakeSolClient())
    response = api.post("/api/sol/live-sessions", headers=AUTH, json={"language": "es"})
    assert response.status_code == 200
    body = response.json()
    assert body["token"] == "one-time-token"
    assert body["url"].startswith("wss://")
    assert "must-never-leak" not in response.text
    assert response.headers["cache-control"] == "no-store"


def test_duplicate_submission_guard_is_scoped_to_payload():
    guard = InFlightGuard()
    key = payload_key("user-1", {"text": "Hola."})
    with guard.guard(key):
        with pytest.raises(DuplicateSubmissionError):
            with guard.guard(key):
                pass
    with guard.guard(key):
        pass
