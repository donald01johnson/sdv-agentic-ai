"""
SDV Agentic AI
Phase 4 - Step 4.1B

Hosted Nemotron ASR streaming integration.

This module converts validated PCM audio into text through the
NVIDIA hosted Nemotron ASR service. It deliberately contains no
NeMo Fabric, vehicle API, policy, or execution logic.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Iterable

import importlib

from speech.audio import AudioFormat, WavAudio


DEFAULT_ASR_URI = "grpc.nvcf.nvidia.com:443"
DEFAULT_ASR_FUNCTION_ID = "bb0837de-8c7b-481f-9ec8-ef5663e9c1fa"
DEFAULT_LANGUAGE_CODE = "en-US"
DEFAULT_CHUNK_DURATION_MS = 100

ASR_AUDIO_FORMAT = AudioFormat(
    sample_rate_hz=16_000,
    channels=1,
    sample_width_bytes=2,
)


def _riva_client():
    """
    Load NVIDIA Riva only when hosted ASR functionality is used.

    Riva is an isolated Phase 4 speech dependency and is deliberately
    not required merely to import the speech.asr module.
    """
    try:
        return importlib.import_module("riva.client")
    except ModuleNotFoundError as exc:
        if exc.name in {"riva", "riva.client"}:
            raise RuntimeError(
                "NVIDIA Riva client is required for hosted ASR. "
                "Use the Phase 4 sdv-speech environment."
            ) from exc
        raise


@dataclass(frozen=True)
class AsrConfig:
    """Configuration for hosted Nemotron ASR."""

    uri: str = DEFAULT_ASR_URI
    function_id: str = DEFAULT_ASR_FUNCTION_ID
    language_code: str = DEFAULT_LANGUAGE_CODE
    chunk_duration_ms: int = DEFAULT_CHUNK_DURATION_MS
    interim_results: bool = True

    def __post_init__(self) -> None:
        if not self.uri:
            raise ValueError("uri must not be empty.")
        if not self.function_id:
            raise ValueError("function_id must not be empty.")
        if not self.language_code:
            raise ValueError("language_code must not be empty.")
        if self.chunk_duration_ms <= 0:
            raise ValueError("chunk_duration_ms must be greater than zero.")


def pcm_chunks(
    pcm_bytes: bytes,
    *,
    audio_format: AudioFormat = ASR_AUDIO_FORMAT,
    chunk_duration_ms: int = DEFAULT_CHUNK_DURATION_MS,
) -> Iterable[bytes]:
    """Yield raw PCM audio in deterministic time-based chunks."""

    if chunk_duration_ms <= 0:
        raise ValueError("chunk_duration_ms must be greater than zero.")

    bytes_per_frame = (
        audio_format.channels * audio_format.sample_width_bytes
    )

    frames_per_chunk = max(
        1,
        audio_format.sample_rate_hz * chunk_duration_ms // 1000,
    )

    bytes_per_chunk = frames_per_chunk * bytes_per_frame

    for offset in range(0, len(pcm_bytes), bytes_per_chunk):
        yield pcm_bytes[offset : offset + bytes_per_chunk]


def _build_auth(
    *,
    api_key: str,
    config: AsrConfig,
):
    """Construct authenticated TLS metadata for hosted NVCF ASR."""

    if not api_key:
        raise ValueError("NVIDIA_API_KEY must not be empty.")

    metadata_args = [
        ["authorization", f"Bearer {api_key}"],
        ["function-id", config.function_id],
    ]

    riva_client = _riva_client()

    return riva_client.Auth(
        uri=config.uri,
        use_ssl=True,
        metadata_args=metadata_args,
    )


def _build_streaming_config(
    *,
    config: AsrConfig,
):
    """Construct the verified Riva streaming recognition config."""

    riva_client = _riva_client()

    recognition_config = riva_client.RecognitionConfig(
        encoding=1,
        sample_rate_hertz=ASR_AUDIO_FORMAT.sample_rate_hz,
        language_code=config.language_code,
        audio_channel_count=ASR_AUDIO_FORMAT.channels,
        enable_automatic_punctuation=True,
    )

    return riva_client.StreamingRecognitionConfig(
        config=recognition_config,
        interim_results=config.interim_results,
    )


def transcribe_wav_audio(
    audio: WavAudio,
    *,
    config: AsrConfig | None = None,
    api_key: str | None = None,
) -> str:
    """
    Transcribe validated WAV audio using hosted Nemotron ASR.

    Only final recognition hypotheses contribute to the returned
    transcript. No downstream agent or vehicle action is invoked.
    """

    resolved_config = config or AsrConfig()

    if audio.format != ASR_AUDIO_FORMAT:
        raise ValueError(
            "ASR audio format mismatch: "
            f"expected {ASR_AUDIO_FORMAT}, got {audio.format}."
        )

    resolved_api_key = api_key or os.getenv("NVIDIA_API_KEY")

    if not resolved_api_key:
        raise ValueError(
            "NVIDIA_API_KEY is required for hosted ASR inference."
        )

    auth = _build_auth(
        api_key=resolved_api_key,
        config=resolved_config,
    )

    riva_client = _riva_client()
    service = riva_client.ASRService(auth)

    streaming_config = _build_streaming_config(
        config=resolved_config,
    )

    chunks = pcm_chunks(
        audio.pcm_bytes,
        audio_format=audio.format,
        chunk_duration_ms=resolved_config.chunk_duration_ms,
    )

    final_transcripts: list[str] = []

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

            transcript = result.alternatives[0].transcript.strip()

            if transcript:
                final_transcripts.append(transcript)

    return " ".join(final_transcripts).strip()
