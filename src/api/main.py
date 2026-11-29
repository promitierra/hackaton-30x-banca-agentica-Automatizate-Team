"""Backend autenticado que expone Sol sin filtrar la clave al navegador."""

from __future__ import annotations

import os
import re
import secrets
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from src.sol.client import (
    SolClient,
    SolConfigurationError,
    SolServiceError,
)
from src.sol.validation import SolValidationError

from .limits import DuplicateSubmissionError, InFlightGuard, RateLimiter, payload_key

_USER_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
limiter = RateLimiter.from_env()
inflight = InFlightGuard()

app = FastAPI(
    title="AutoPilot Financiero — Sol bridge",
    description="Proxy autenticado de voz y transcripción en vivo de Sol.",
    version="0.1.0",
)

_origins = [item.strip() for item in os.getenv("SOL_ALLOWED_ORIGINS", "").split(",") if item.strip()]
if _origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_origins,
        allow_methods=["POST"],
        allow_headers=["Authorization", "Content-Type", "X-Sol-User-Id"],
        allow_credentials=False,
    )


class SpeechRequest(BaseModel):
    text: str
    speed: float = 1.0
    output_format: Literal["mp3", "wav", "pcm"] = "mp3"
    voice_id: str | None = None
    instruction: str | None = None
    country: str | None = None
    gender: str | None = None
    age: str | None = None
    style: str | None = None
    style_position: str | None = None


class LiveSessionRequest(BaseModel):
    language: str = "es"


def get_sol_client() -> SolClient:
    return SolClient()


def require_user(
    authorization: str | None = Header(default=None),
    x_sol_user_id: str | None = Header(default=None),
) -> str:
    """Valida el token del backend y aísla el límite por usuario autenticado."""
    expected = os.getenv("SOL_BACKEND_TOKEN", "").strip()
    if not expected:
        raise HTTPException(
            status_code=503,
            detail={"error": {"code": "configuration_missing", "message": "SOL_BACKEND_TOKEN is not set."}},
        )
    token = authorization.removeprefix("Bearer ") if authorization else ""
    if not authorization or not authorization.startswith("Bearer ") or not secrets.compare_digest(
        token.encode("utf-8"), expected.encode("utf-8")
    ):
        raise HTTPException(
            status_code=401,
            detail={"error": {"code": "unauthorized", "message": "Invalid backend token."}},
        )
    if not x_sol_user_id or not _USER_ID.fullmatch(x_sol_user_id):
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "invalid_user", "message": "X-Sol-User-Id must be 1-64 safe characters."}},
        )
    return x_sol_user_id


def _error(
    status_code: int,
    code: str,
    message: str,
    *,
    request_id: str | None = None,
    retry_after: str | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {"error": {"code": code, "message": message}}
    if request_id:
        body["error"]["request_id"] = request_id
    headers = {"Retry-After": retry_after} if retry_after else None
    return JSONResponse(status_code=status_code, content=body, headers=headers)


def _rate_limited(retry_after: str) -> JSONResponse:
    return _error(
        429,
        "rate_limited",
        "Per-user rate limit reached. Retry after the indicated seconds.",
        retry_after=retry_after,
    )


@app.post("/api/sol/speech")
def speech(
    body: SpeechRequest,
    user: str = Depends(require_user),
    client: SolClient = Depends(get_sol_client),
) -> Response:
    """Sintetiza la explicación previa al pago; devuelve audio binario."""
    retry_after = limiter.check(user, "speech")
    if retry_after:
        return _rate_limited(retry_after)

    key = payload_key(user, body.model_dump())
    try:
        with inflight.guard(key):
            try:
                result = client.synthesize(
                    text=body.text,
                    speed=body.speed,
                    output_format=body.output_format,
                    voice_id=body.voice_id,
                    instruction=body.instruction,
                    country=body.country,
                    gender=body.gender,
                    age=body.age,
                    style=body.style,
                    style_position=body.style_position,
                )
            finally:
                client.close()
    except DuplicateSubmissionError:
        return _error(409, "duplicate_submission", "An identical speech request is already in flight.")
    except SolValidationError as exc:
        return _error(400, "invalid_request", str(exc))
    except SolConfigurationError as exc:
        return _error(503, "configuration_missing", str(exc))
    except SolServiceError as exc:
        return _error(
            exc.status_code,
            exc.code,
            exc.message,
            request_id=exc.request_id,
            retry_after=exc.retry_after,
        )

    headers = {
        "Cache-Control": "no-store",
        "X-Request-Id": result.request_id or "",
    }
    for name, value in (
        ("X-Characters", result.characters),
        ("X-Sample-Rate", result.sample_rate),
        ("X-Voice-Id", result.voice_id),
        ("X-Model-Version", result.model_version),
        ("X-Sol-Warning", result.warning),
    ):
        if value:
            headers[name] = value
    return Response(content=result.content, media_type=result.content_type, headers=headers)


@app.post("/api/sol/live-sessions")
def live_session(
    body: LiveSessionRequest,
    user: str = Depends(require_user),
    client: SolClient = Depends(get_sol_client),
) -> Response:
    """Entrega url + token de un solo uso al navegador; nunca la clave de Sol."""
    retry_after = limiter.check(user, "live_session")
    if retry_after:
        return _rate_limited(retry_after)

    key = payload_key(user, body.model_dump())
    try:
        with inflight.guard(key):
            try:
                session = client.create_live_session(language=body.language)
            finally:
                client.close()
    except DuplicateSubmissionError:
        return _error(409, "duplicate_submission", "An identical session request is already in flight.")
    except SolConfigurationError as exc:
        return _error(503, "configuration_missing", str(exc))
    except SolServiceError as exc:
        return _error(
            exc.status_code,
            exc.code,
            exc.message,
            request_id=exc.request_id,
            retry_after=exc.retry_after,
        )

    return JSONResponse(
        status_code=200,
        content={
            "url": session.url,
            "token": session.token,
            "expires_in": session.expires_in,
            "max_seconds": session.max_seconds,
            "model": session.model,
            "audio_format": session.audio_format,
        },
        headers={"Cache-Control": "no-store"},
    )
