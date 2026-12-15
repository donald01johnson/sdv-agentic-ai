"""Tests for the Phase 4.4 end-to-end voice pipeline boundary."""

from __future__ import annotations

import asyncio

import pytest

import speech.voice_pipeline as voice_pipeline

from speech.tts import (
    TTSRequestError,
    TTSResponseError,
)

class FakeFabricSession:
    """Minimal FabricSession-compatible test double."""

    def __init__(
        self,
        *,
        started: bool = True,
        result: dict | None = None,
    ) -> None:
        self.started = started
        self.result = result or {
            "status": "succeeded",
            "response": "The vehicle is operating normally.",
        }
        self.inputs: list[str] = []

    async def invoke(self, user_input: str) -> dict:
        self.inputs.append(user_input)
        return self.result


def run(coro):
    """Run one async pipeline call without requiring pytest-asyncio."""
    return asyncio.run(coro)


def test_voice_pipeline_normalizes_transcript_and_synthesizes_response(
    monkeypatch,
):
    session = FakeFabricSession()
    synthesized: list[tuple[str, object]] = []

    def fake_synthesize(text, *, config=None):
        synthesized.append((text, config))
        return b"RIFF\x00\x00\x00\x00WAVEtest"

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        fake_synthesize,
    )

    result = run(
        voice_pipeline.process_voice_transcript(
            "  What   is   my vehicle status?  ",
            session=session,
        )
    )

    assert session.inputs == [
        "What is my vehicle status?",
    ]
    assert synthesized == [
        ("The vehicle is operating normally.", None),
    ]
    assert result.transcript == "What is my vehicle status?"
    assert result.response == "The vehicle is operating normally."
    assert result.audio == b"RIFF\x00\x00\x00\x00WAVEtest"
    assert result.fabric_result is session.result


def test_empty_transcript_never_reaches_fabric_or_tts(monkeypatch):
    session = FakeFabricSession()
    tts_called = False

    def fake_synthesize(text, *, config=None):
        nonlocal tts_called
        tts_called = True
        return b"unused"

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        fake_synthesize,
    )

    with pytest.raises(
        ValueError,
        match="Voice input rejected",
    ):
        run(
            voice_pipeline.process_voice_transcript(
                "   ",
                session=session,
            )
        )

    assert session.inputs == []
    assert tts_called is False


def test_pipeline_rejects_unstarted_fabric_session(monkeypatch):
    session = FakeFabricSession(started=False)
    tts_called = False

    def fake_synthesize(text, *, config=None):
        nonlocal tts_called
        tts_called = True
        return b"unused"

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        fake_synthesize,
    )

    with pytest.raises(
        RuntimeError,
        match="FabricSession must be started",
    ):
        run(
            voice_pipeline.process_voice_transcript(
                "Check vehicle status.",
                session=session,
            )
        )

    assert session.inputs == []
    assert tts_called is False


@pytest.mark.parametrize(
    "response",
    [
        None,
        "",
        "   ",
    ],
)
def test_missing_fabric_response_never_reaches_tts(
    monkeypatch,
    response,
):
    session = FakeFabricSession(
        result={
            "status": "succeeded",
            "response": response,
        }
    )
    tts_called = False

    def fake_synthesize(text, *, config=None):
        nonlocal tts_called
        tts_called = True
        return b"unused"

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        fake_synthesize,
    )

    with pytest.raises(
        RuntimeError,
        match="no usable response",
    ):
        run(
            voice_pipeline.process_voice_transcript(
                "Check vehicle status.",
                session=session,
            )
        )

    assert session.inputs == ["Check vehicle status."]
    assert tts_called is False


@pytest.mark.parametrize(
    ("status", "response"),
    [
        (
            "timeout",
            (
                "The request timed out before it could be completed. "
                "No vehicle action should be assumed to have executed."
            ),
        ),
        (
            "runtime_error",
            (
                "The vehicle assistant is temporarily unavailable. "
                "No vehicle action should be assumed to have executed."
            ),
        ),
    ],
)
def test_safe_fabric_fallback_is_preserved_for_tts(
    monkeypatch,
    status,
    response,
):
    fabric_result = {
        "status": status,
        "response": response,
        "vehicle_executed": False,
    }
    session = FakeFabricSession(result=fabric_result)
    synthesized: list[str] = []

    def fake_synthesize(text, *, config=None):
        synthesized.append(text)
        return b"RIFF\x00\x00\x00\x00WAVEsafe"

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        fake_synthesize,
    )

    result = run(
        voice_pipeline.process_voice_transcript(
            "Turn something on.",
            session=session,
        )
    )

    assert synthesized == [response]
    assert result.response == response
    assert result.fabric_result is fabric_result
    assert result.fabric_result["vehicle_executed"] is False


@pytest.mark.parametrize(
    "error_type",
    [
        TTSRequestError,
        TTSResponseError,
    ],
)
def test_tts_failure_preserves_authoritative_fabric_response(
    monkeypatch,
    error_type,
):
    fabric_result = {
        "status": "succeeded",
        "response": "Your remaining estimated range is 280 km.",
    }
    session = FakeFabricSession(result=fabric_result)

    tts_calls = []

    def failing_synthesize(text, *, config=None):
        tts_calls.append(text)
        raise error_type("Hosted TTS unavailable.")

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        failing_synthesize,
    )

    result = run(
        voice_pipeline.process_voice_transcript(
            "How much range do I have left?",
            session=session,
        )
    )

    assert session.inputs == [
        "How much range do I have left?",
    ]
    assert tts_calls == [
        "Your remaining estimated range is 280 km.",
    ]

    assert result.response == (
        "Your remaining estimated range is 280 km."
    )
    assert result.fabric_result is fabric_result
    assert result.audio is None
    assert result.audio_available is False
    assert result.tts_error == "Hosted TTS unavailable."


def test_tts_failure_does_not_retry_fabric(
    monkeypatch,
):
    fabric_result = {
        "status": "succeeded",
        "response": "Your remaining estimated range is 280 km.",
    }
    session = FakeFabricSession(result=fabric_result)

    tts_calls = []

    def failing_synthesize(text, *, config=None):
        tts_calls.append(text)
        raise TTSRequestError(
            "Hosted TTS unavailable."
        )

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        failing_synthesize,
    )

    result = run(
        voice_pipeline.process_voice_transcript(
            "What is my remaining vehicle range?",
            session=session,
        )
    )

    assert session.inputs == [
        "What is my remaining vehicle range?",
    ]
    assert tts_calls == [
        "Your remaining estimated range is 280 km.",
    ]

    assert result.response == (
        "Your remaining estimated range is 280 km."
    )
    assert result.audio is None
    assert result.audio_available is False


def test_tts_failure_preserves_vehicle_execution_metadata(
    monkeypatch,
):
    fabric_result = {
        "status": "succeeded",
        "response": (
            "The requested temperature change was proposed "
            "but was not executed."
        ),
        "vehicle_executed": False,
    }
    session = FakeFabricSession(result=fabric_result)

    def failing_synthesize(text, *, config=None):
        raise TTSResponseError(
            "Hosted TTS returned invalid audio."
        )

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        failing_synthesize,
    )

    result = run(
        voice_pipeline.process_voice_transcript(
            "Set the cabin temperature to 23 degrees.",
            session=session,
        )
    )

    assert session.inputs == [
        "Set the cabin temperature to 23 degrees.",
    ]

    assert result.response == (
        "The requested temperature change was proposed "
        "but was not executed."
    )
    assert result.fabric_result["vehicle_executed"] is False
    assert result.audio is None
    assert result.audio_available is False
