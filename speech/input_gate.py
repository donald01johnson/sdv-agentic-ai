"""
SDV Agentic AI
Phase 4 - Step 4.2C

Deterministic voice-input gate.

This boundary decides whether an ASR transcript is usable as
downstream agent input. It deliberately contains no NVIDIA Riva,
NeMo Fabric, vehicle API, policy, or execution logic.
"""

from __future__ import annotations

from dataclasses import dataclass


EMPTY_TRANSCRIPT_REASON = "empty_transcript"


@dataclass(frozen=True)
class VoiceInputDecision:
    """Deterministic result of validating an ASR transcript."""

    accepted: bool
    transcript: str | None
    reason: str | None


def normalize_transcript(transcript: str) -> str:
    """Normalize ASR whitespace without altering transcript meaning."""

    if not isinstance(transcript, str):
        raise TypeError("transcript must be a string.")

    return " ".join(transcript.split())


def evaluate_voice_input(transcript: str) -> VoiceInputDecision:
    """
    Decide whether an ASR transcript may proceed downstream.

    Empty and whitespace-only transcripts are rejected. Rejected
    input does not produce downstream transcript text.
    """

    normalized = normalize_transcript(transcript)

    if not normalized:
        return VoiceInputDecision(
            accepted=False,
            transcript=None,
            reason=EMPTY_TRANSCRIPT_REASON,
        )

    return VoiceInputDecision(
        accepted=True,
        transcript=normalized,
        reason=None,
    )


def require_voice_input(transcript: str) -> str:
    """
    Return validated downstream text or reject the voice input.

    This function provides the fail-closed boundary that a later
    Fabric integration must cross before receiving voice-derived text.
    """

    decision = evaluate_voice_input(transcript)

    if not decision.accepted:
        raise ValueError(
            "Voice input rejected: no usable transcript."
        )

    if decision.transcript is None:
        raise RuntimeError(
            "Accepted voice input is missing transcript text."
        )

    return decision.transcript
