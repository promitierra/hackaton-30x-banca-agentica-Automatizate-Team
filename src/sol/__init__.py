"""Integración de Sol: voz y transcripción en vivo en el servidor."""

from .client import (
    LiveSession,
    SolClient,
    SolConfigurationError,
    SolServiceError,
    SolSettings,
    SpeechResult,
    SpeechSaveResult,
)
from .validation import SolValidationError, split_speech_text, validate_speech_request

__all__ = [
    "LiveSession",
    "SolClient",
    "SolConfigurationError",
    "SolServiceError",
    "SolSettings",
    "SolValidationError",
    "SpeechResult",
    "SpeechSaveResult",
    "split_speech_text",
    "validate_speech_request",
]
