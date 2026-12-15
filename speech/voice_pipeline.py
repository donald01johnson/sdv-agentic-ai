"""
SDV Agentic AI
Phase 4 - Step 4.4
End-to-end voice pipeline outer adapter.

This module connects voice-derived transcript text to the existing
deterministic input gate, persistent NeMo Fabric session, and hosted
Magpie TTS boundary.

Speech remains outside vehicle tools and vehicle execution logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agent.fabric_session import FabricSession
from speech.input_gate import require_voice_input
from speech.tts import TTSConfig, synthesize_speech


@dataclass(frozen=True)
class VoicePipelineResult:
    """Result of one accepted voice-derived agent turn."""

    transcript: str
    response: str
    audio: bytes
    fabric_result: dict[str, Any]


async def process_voice_transcript(
    transcript: str,
    *,
    session: FabricSession,
    tts_config: TTSConfig | None = None,
) -> VoicePipelineResult:
    """
    Process one voice-derived transcript through Fabric and Magpie TTS.

    The transcript must first cross the existing deterministic voice
    input gate. The validated text is then passed unchanged to the
    existing FabricSession.

    The response returned by FabricSession is synthesized without
    interpreting tool calls or changing vehicle-execution semantics.
    """
    validated_transcript = require_voice_input(transcript)

    if not session.started:
        raise RuntimeError(
            "FabricSession must be started before processing voice input."
        )

    fabric_result = await session.invoke(validated_transcript)

    response = fabric_result.get("response")
    if not isinstance(response, str) or not response.strip():
        raise RuntimeError(
            "FabricSession returned no usable response for TTS."
        )

    audio = synthesize_speech(
        response,
        config=tts_config,
    )

    return VoicePipelineResult(
        transcript=validated_transcript,
        response=response,
        audio=audio,
        fabric_result=fabric_result,
    )


__all__ = [
    "VoicePipelineResult",
    "process_voice_transcript",
]
