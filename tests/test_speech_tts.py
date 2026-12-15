"""Tests for the Phase 4.3 hosted Magpie TTS boundary."""

from __future__ import annotations

import httpx
import pytest

from speech.tts import (
    MAGPIE_TTS_URL,
    TTSConfig,
    TTSConfigurationError,
    TTSRequestError,
    TTSResponseError,
    synthesize_speech,
)


def _wav_payload() -> bytes:
    """Return the smallest payload needed for RIFF/WAVE validation."""

    return (
        b"RIFF"
        + (b"\x00" * 4)
        + b"WAVE"
        + b"fmt "
        + (b"\x00" * 16)
    )


def test_missing_api_key_fails_closed(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)

    with pytest.raises(
        TTSConfigurationError,
        match="NVIDIA_API_KEY",
    ):
        synthesize_speech("Vehicle systems normal.")


def test_empty_text_is_rejected_before_request(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")

    with pytest.raises(
        ValueError,
        match="text must not be empty",
    ):
        synthesize_speech("   ")


def test_non_string_text_is_rejected(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")

    with pytest.raises(
        TypeError,
        match="text must be a string",
    ):
        synthesize_speech(None)  # type: ignore[arg-type]


def test_invalid_sample_rate_is_rejected(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")

    config = TTSConfig(sample_rate_hz=0)

    with pytest.raises(
        ValueError,
        match="sample_rate_hz",
    ):
        synthesize_speech(
            "Vehicle systems normal.",
            config=config,
        )


def test_successful_synthesis_returns_wav(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-secret-key")

    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["request"] = request

        return httpx.Response(
            200,
            content=_wav_payload(),
            headers={
                "content-type": "audio/wav",
            },
        )

    transport = httpx.MockTransport(handler)

    original_client = httpx.Client

    def client_factory(*args, **kwargs):
        kwargs["transport"] = transport
        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        "speech.tts.httpx.Client",
        client_factory,
    )

    audio = synthesize_speech(
        "The vehicle diagnostic system is operating normally."
    )

    assert audio.startswith(b"RIFF")
    assert audio[8:12] == b"WAVE"

    request = captured["request"]

    assert str(request.url) == MAGPIE_TTS_URL
    assert request.method == "POST"

    assert (
        request.headers["authorization"]
        == "Bearer test-secret-key"
    )


def test_http_error_status_fails_closed(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={
                "detail": "Unauthorized",
            },
        )

    transport = httpx.MockTransport(handler)

    original_client = httpx.Client

    def client_factory(*args, **kwargs):
        kwargs["transport"] = transport
        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        "speech.tts.httpx.Client",
        client_factory,
    )

    with pytest.raises(
        TTSRequestError,
        match="HTTP 401",
    ):
        synthesize_speech("Vehicle systems normal.")


def test_empty_success_response_is_rejected(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=b"",
        )

    transport = httpx.MockTransport(handler)

    original_client = httpx.Client

    def client_factory(*args, **kwargs):
        kwargs["transport"] = transport
        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        "speech.tts.httpx.Client",
        client_factory,
    )

    with pytest.raises(
        TTSResponseError,
        match="empty response",
    ):
        synthesize_speech("Vehicle systems normal.")


def test_non_wav_success_response_is_rejected(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=b'{"detail":"unexpected response"}',
            headers={
                "content-type": "application/json",
            },
        )

    transport = httpx.MockTransport(handler)

    original_client = httpx.Client

    def client_factory(*args, **kwargs):
        kwargs["transport"] = transport
        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        "speech.tts.httpx.Client",
        client_factory,
    )

    with pytest.raises(
        TTSResponseError,
        match="not valid WAV",
    ):
        synthesize_speech("Vehicle systems normal.")


def test_network_failure_fails_closed(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(
            "simulated connection failure",
            request=request,
        )

    transport = httpx.MockTransport(handler)

    original_client = httpx.Client

    def client_factory(*args, **kwargs):
        kwargs["transport"] = transport
        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        "speech.tts.httpx.Client",
        client_factory,
    )

    with pytest.raises(
        TTSRequestError,
        match="request failed",
    ):
        synthesize_speech("Vehicle systems normal.")
