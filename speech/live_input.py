"""
SDV Agentic AI
Phase 4 - Step 4.2D

Live microphone endpointing for the Phase 4 speech pipeline.

This module coordinates incremental ALSA microphone capture with
hosted Nemotron streaming ASR. The first usable final ASR result is
treated as the end-of-utterance signal.

No NeMo Fabric, vehicle API, policy, or execution logic is present.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
import subprocess
from typing import Iterator

from speech.asr import (
    AsrConfig,
    _build_auth,
    _build_streaming_config,
    _riva_client,
)
from speech.capture import (
    CAPTURE_AUDIO_FORMAT,
    DEFAULT_CAPTURE_DEVICE,
)
from speech.input_gate import require_voice_input


DEFAULT_MAX_UTTERANCE_SECONDS = 8
DEFAULT_STREAM_CHUNK_MS = 100


@dataclass(frozen=True)
class LiveInputConfig:
    """Configuration for live microphone transcription."""

    device: str = DEFAULT_CAPTURE_DEVICE
    max_utterance_seconds: int = DEFAULT_MAX_UTTERANCE_SECONDS
    chunk_duration_ms: int = DEFAULT_STREAM_CHUNK_MS

    def __post_init__(self) -> None:
        if not self.device.strip():
            raise ValueError("device must not be empty.")

        if self.max_utterance_seconds <= 0:
            raise ValueError(
                "max_utterance_seconds must be greater than zero."
            )

        if self.chunk_duration_ms <= 0:
            raise ValueError(
                "chunk_duration_ms must be greater than zero."
            )


def pcm_bytes_per_chunk(
    *,
    chunk_duration_ms: int,
) -> int:
    """Return PCM bytes represented by one capture chunk."""

    if chunk_duration_ms <= 0:
        raise ValueError(
            "chunk_duration_ms must be greater than zero."
        )

    frames = max(
        1,
        (
            CAPTURE_AUDIO_FORMAT.sample_rate_hz
            * chunk_duration_ms
            // 1000
        ),
    )

    return (
        frames
        * CAPTURE_AUDIO_FORMAT.channels
        * CAPTURE_AUDIO_FORMAT.sample_width_bytes
    )


def max_chunk_count(
    *,
    max_utterance_seconds: int,
    chunk_duration_ms: int,
) -> int:
    """Return the deterministic live-input safety ceiling."""

    if max_utterance_seconds <= 0:
        raise ValueError(
            "max_utterance_seconds must be greater than zero."
        )

    if chunk_duration_ms <= 0:
        raise ValueError(
            "chunk_duration_ms must be greater than zero."
        )

    return max(
        1,
        max_utterance_seconds * 1000 // chunk_duration_ms,
    )


def build_live_arecord_command(
    *,
    device: str,
) -> list[str]:
    """Build the ALSA raw-PCM live capture command."""

    return [
        "arecord",
        "-D",
        device,
        "-f",
        "S16_LE",
        "-r",
        str(CAPTURE_AUDIO_FORMAT.sample_rate_hz),
        "-c",
        str(CAPTURE_AUDIO_FORMAT.channels),
        "-t",
        "raw",
    ]


def _terminate_process(process: subprocess.Popen) -> None:
    """Terminate the microphone process without leaving it running."""

    if process.poll() is None:
        process.terminate()

    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def _microphone_chunks(
    process: subprocess.Popen,
    *,
    chunk_bytes: int,
    chunk_limit: int,
) -> Iterator[bytes]:
    """Yield bounded raw PCM chunks from an ALSA capture process."""

    if process.stdout is None:
        raise RuntimeError(
            "Microphone capture stdout is unavailable."
        )

    try:
        for _ in range(chunk_limit):
            data = process.stdout.read(chunk_bytes)

            if not data:
                break

            yield data
    finally:
        _terminate_process(process)


def transcribe_live_microphone(
    *,
    live_config: LiveInputConfig | None = None,
    asr_config: AsrConfig | None = None,
    api_key: str | None = None,
) -> str:
    """
    Capture one live utterance and return its validated transcript.

    The first non-empty final ASR hypothesis is the end-of-utterance
    signal. Capture is bounded by a deterministic maximum duration.

    Empty or unusable transcription is rejected by the existing
    voice-input safety gate.
    """

    resolved_live = live_config or LiveInputConfig()

    resolved_asr = asr_config or AsrConfig(
        chunk_duration_ms=resolved_live.chunk_duration_ms,
        interim_results=True,
    )

    if (
        resolved_asr.chunk_duration_ms
        != resolved_live.chunk_duration_ms
    ):
        raise ValueError(
            "ASR and live capture chunk durations must match."
        )

    resolved_api_key = api_key or os.getenv("NVIDIA_API_KEY")

    if not resolved_api_key:
        raise ValueError(
            "NVIDIA_API_KEY is required for hosted ASR inference."
        )

    auth = _build_auth(
        api_key=resolved_api_key,
        config=resolved_asr,
    )

    riva_client = _riva_client()
    service = riva_client.ASRService(auth)

    streaming_config = _build_streaming_config(
        config=resolved_asr,
    )

    command = build_live_arecord_command(
        device=resolved_live.device,
    )

    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "ALSA arecord is required for live microphone capture."
        ) from exc

    chunk_bytes = pcm_bytes_per_chunk(
        chunk_duration_ms=resolved_live.chunk_duration_ms,
    )

    chunk_limit = max_chunk_count(
        max_utterance_seconds=(
            resolved_live.max_utterance_seconds
        ),
        chunk_duration_ms=resolved_live.chunk_duration_ms,
    )

    chunks = _microphone_chunks(
        process,
        chunk_bytes=chunk_bytes,
        chunk_limit=chunk_limit,
    )

    final_transcript = ""

    try:
        responses = service.streaming_response_generator(
            chunks,
            streaming_config,
        )

        for response in responses:
            for result in response.results:
                if not result.is_final:
                    continue

                if not result.alternatives:
                    continue

                transcript = (
                    result.alternatives[0]
                    .transcript
                    .strip()
                )

                if transcript:
                    final_transcript = transcript
                    _terminate_process(process)
                    break

            if final_transcript:
                break
    finally:
        close_chunks = getattr(chunks, "close", None)

        if close_chunks is not None:
            close_chunks()

        _terminate_process(process)

    return require_voice_input(final_transcript)
