"""Hosted NVIDIA Magpie text-to-speech integration.

Phase 4.3 provides a small, explicit boundary around the hosted Magpie
TTS service.  Authentication is read from NVIDIA_API_KEY at runtime.
No credential is stored in this module.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Final

import httpx


MAGPIE_BASE_URL: Final[str] = (
    "https://877104f7-e885-42b9-8de8-f6e4c6303969."
    "invocation.api.nvcf.nvidia.com"
)

MAGPIE_TTS_URL: Final[str] = f"{MAGPIE_BASE_URL}/v1/audio/synthesize"

DEFAULT_LANGUAGE: Final[str] = "en-US"
DEFAULT_VOICE: Final[str] = "Magpie-Multilingual.EN-US.Aria"
DEFAULT_SAMPLE_RATE_HZ: Final[int] = 22050
DEFAULT_ENCODING: Final[str] = "LINEAR_PCM"
DEFAULT_TIMEOUT_SECONDS: Final[float] = 30.0


class TTSError(RuntimeError):
    """Base exception raised by the hosted TTS boundary."""


class TTSConfigurationError(TTSError):
    """Raised when required local TTS configuration is unavailable."""


class TTSRequestError(TTSError):
    """Raised when the hosted TTS request fails."""


class TTSResponseError(TTSError):
    """Raised when the hosted service returns an invalid audio response."""


@dataclass(frozen=True)
class TTSConfig:
    """Configuration for one hosted Magpie synthesis request."""

    language: str = DEFAULT_LANGUAGE
    voice: str = DEFAULT_VOICE
    sample_rate_hz: int = DEFAULT_SAMPLE_RATE_HZ
    encoding: str = DEFAULT_ENCODING
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS


def _get_api_key() -> str:
    """Return the NVIDIA API key without exposing its value."""

    api_key = os.getenv("NVIDIA_API_KEY")

    if not api_key or not api_key.strip():
        raise TTSConfigurationError(
            "NVIDIA_API_KEY is not available."
        )

    return api_key.strip()


def _validate_text(text: str) -> str:
    """Validate and normalize text before sending it to hosted TTS."""

    if not isinstance(text, str):
        raise TypeError("text must be a string.")

    normalized = text.strip()

    if not normalized:
        raise ValueError("text must not be empty.")

    return normalized


def _validate_config(config: TTSConfig) -> None:
    """Fail closed on invalid local TTS configuration."""

    if not config.language.strip():
        raise ValueError("language must not be empty.")

    if not config.voice.strip():
        raise ValueError("voice must not be empty.")

    if config.sample_rate_hz <= 0:
        raise ValueError("sample_rate_hz must be greater than zero.")

    if not config.encoding.strip():
        raise ValueError("encoding must not be empty.")

    if config.timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be greater than zero.")


def _is_wave_audio(payload: bytes) -> bool:
    """Return True when payload has the basic RIFF/WAVE signature."""

    return (
        len(payload) >= 12
        and payload[0:4] == b"RIFF"
        and payload[8:12] == b"WAVE"
    )


def synthesize_speech(
    text: str,
    *,
    config: TTSConfig | None = None,
) -> bytes:
    """Synthesize text with hosted NVIDIA Magpie.

    The successful return value is the WAV payload exactly as returned by
    the hosted service.  This function deliberately does not write audio
    into the repository.

    Args:
        text:
            Text to synthesize.
        config:
            Optional request configuration.

    Returns:
        WAV audio bytes.

    Raises:
        TypeError:
            If text is not a string.
        ValueError:
            If text or configuration is invalid.
        TTSConfigurationError:
            If NVIDIA_API_KEY is unavailable.
        TTSRequestError:
            If the network request or hosted service fails.
        TTSResponseError:
            If the returned payload is empty or is not WAV audio.
    """

    normalized_text = _validate_text(text)
    request_config = config or TTSConfig()
    _validate_config(request_config)

    api_key = _get_api_key()

    headers = {
        "Authorization": f"Bearer {api_key}",
    }

    data = {
        "text": normalized_text,
        "language": request_config.language,
        "voice": request_config.voice,
        "sample_rate": str(request_config.sample_rate_hz),
        "encoding": request_config.encoding,
    }

    try:
        with httpx.Client(
            timeout=request_config.timeout_seconds,
        ) as client:
            response = client.post(
                MAGPIE_TTS_URL,
                headers=headers,
                files={
                    name: (None, value)
                    for name, value in data.items()
                },
            )
    except httpx.HTTPError as exc:
        raise TTSRequestError(
            "Hosted Magpie TTS request failed."
        ) from exc

    if response.status_code != 200:
        raise TTSRequestError(
            "Hosted Magpie TTS returned "
            f"HTTP {response.status_code}."
        )

    audio = response.content

    if not audio:
        raise TTSResponseError(
            "Hosted Magpie TTS returned an empty response."
        )

    if not _is_wave_audio(audio):
        raise TTSResponseError(
            "Hosted Magpie TTS response is not valid WAV audio."
        )

    return audio


__all__ = [
    "MAGPIE_BASE_URL",
    "MAGPIE_TTS_URL",
    "TTSConfig",
    "TTSError",
    "TTSConfigurationError",
    "TTSRequestError",
    "TTSResponseError",
    "synthesize_speech",
]
