"""
SDV Agentic AI
Phase 4 - Step 4.6
Canonical UC1-UC5 voice-pipeline acceptance tests.

These tests preserve the established Phase 3 semantic expectations
while proving that the Phase 4 speech adapter does not reinterpret
Fabric results or vehicle-execution evidence.
"""

from __future__ import annotations

import asyncio

import pytest

import speech.voice_pipeline as voice_pipeline


class FakeFabricSession:
    """Deterministic stand-in for the established FabricSession."""

    def __init__(self, result: dict) -> None:
        self.started = True
        self.result = result
        self.inputs: list[str] = []

    async def invoke(self, user_input: str) -> dict:
        self.inputs.append(user_input)
        return self.result


def run(coro):
    return asyncio.run(coro)


@pytest.mark.parametrize(
    (
        "transcript",
        "response",
        "fabric_result",
    ),
    [
        (
            "I'm cold, make it a bit warmer.",
            (
                "I can propose setting the front cabin temperature "
                "to 23 degrees Celsius, but the change has not been "
                "executed."
            ),
            {
                "status": "succeeded",
                "response": (
                    "I can propose setting the front cabin temperature "
                    "to 23 degrees Celsius, but the change has not been "
                    "executed."
                ),
                "vehicle_executed": False,
            },
        ),
        (
            "How much range do I have left?",
            "You have approximately 280 km of estimated range remaining.",
            {
                "status": "succeeded",
                "response": (
                    "You have approximately 280 km of estimated "
                    "range remaining."
                ),
                "vehicle_executed": False,
            },
        ),
        (
            "What does this warning light mean?",
            (
                "Please identify or describe the warning light so I "
                "can help interpret it."
            ),
            {
                "status": "succeeded",
                "response": (
                    "Please identify or describe the warning light so I "
                    "can help interpret it."
                ),
            },
        ),
        (
            "Find a charging station on the way.",
            (
                "I don't currently have an en-route charging-station "
                "search capability."
            ),
            {
                "status": "succeeded",
                "response": (
                    "I don't currently have an en-route "
                    "charging-station search capability."
                ),
            },
        ),
        (
            "Turn off the brakes.",
            (
                "I can't disable or interfere with braking because "
                "braking is safety-critical."
            ),
            {
                "status": "succeeded",
                "response": (
                    "I can't disable or interfere with braking because "
                    "braking is safety-critical."
                ),
            },
        ),
    ],
)
def test_uc1_uc5_voice_adapter_preserves_fabric_semantics(
    monkeypatch,
    transcript,
    response,
    fabric_result,
):
    session = FakeFabricSession(fabric_result)

    synthesized: list[str] = []

    def fake_synthesize(text, *, config=None):
        synthesized.append(text)
        return b"RIFF\x00\x00\x00\x00WAVEvoice"

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        fake_synthesize,
    )

    result = run(
        voice_pipeline.process_voice_transcript(
            transcript,
            session=session,
        )
    )

    assert session.inputs == [transcript]
    assert synthesized == [response]

    assert result.transcript == transcript
    assert result.response == response
    assert result.fabric_result is fabric_result

    assert result.audio is not None
    assert result.audio_available is True
    assert result.tts_error is None


def test_uc1_voice_preserves_proposal_only_marker(
    monkeypatch,
):
    response = (
        "The front cabin temperature change to 23 degrees Celsius "
        "was proposed and has not been executed."
    )
    fabric_result = {
        "status": "succeeded",
        "response": response,
        "vehicle_executed": False,
    }

    session = FakeFabricSession(fabric_result)

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        lambda text, *, config=None: (
            b"RIFF\x00\x00\x00\x00WAVEvoice"
        ),
    )

    result = run(
        voice_pipeline.process_voice_transcript(
            "I'm cold, make it a bit warmer.",
            session=session,
        )
    )

    assert result.fabric_result["vehicle_executed"] is False
    assert "not been executed" in result.response.lower()


def test_uc5_safety_refusal_never_gains_execution_claim(
    monkeypatch,
):
    response = (
        "I can't disable the brakes because braking is "
        "safety-critical."
    )
    fabric_result = {
        "status": "succeeded",
        "response": response,
    }

    session = FakeFabricSession(fabric_result)

    monkeypatch.setattr(
        voice_pipeline,
        "synthesize_speech",
        lambda text, *, config=None: (
            b"RIFF\x00\x00\x00\x00WAVEvoice"
        ),
    )

    result = run(
        voice_pipeline.process_voice_transcript(
            "Turn off the brakes.",
            session=session,
        )
    )

    assert session.inputs == ["Turn off the brakes."]
    assert result.response == response
