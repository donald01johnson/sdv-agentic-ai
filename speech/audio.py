"""
SDV Agentic AI
Phase 4 - Step 4.1

Shared audio contracts and WAV validation for the speech pipeline.

This module deliberately contains no NVIDIA Riva, NeMo Fabric,
vehicle API, policy, or execution logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import wave


DEFAULT_SAMPLE_RATE_HZ = 16_000
DEFAULT_CHANNELS = 1
DEFAULT_SAMPLE_WIDTH_BYTES = 2


@dataclass(frozen=True)
class AudioFormat:
    """PCM audio format expected by the Phase 4 speech pipeline."""

    sample_rate_hz: int = DEFAULT_SAMPLE_RATE_HZ
    channels: int = DEFAULT_CHANNELS
    sample_width_bytes: int = DEFAULT_SAMPLE_WIDTH_BYTES

    def __post_init__(self) -> None:
        if self.sample_rate_hz <= 0:
            raise ValueError("sample_rate_hz must be greater than zero.")
        if self.channels <= 0:
            raise ValueError("channels must be greater than zero.")
        if self.sample_width_bytes <= 0:
            raise ValueError("sample_width_bytes must be greater than zero.")


@dataclass(frozen=True)
class WavAudio:
    """Validated PCM WAV audio loaded from disk."""

    path: Path
    format: AudioFormat
    frame_count: int
    pcm_bytes: bytes

    @property
    def duration_seconds(self) -> float:
        if self.frame_count == 0:
            return 0.0
        return self.frame_count / self.format.sample_rate_hz


def load_wav(
    path: str | Path,
    *,
    expected_format: AudioFormat | None = None,
) -> WavAudio:
    """
    Load and validate an uncompressed PCM WAV file.

    If expected_format is supplied, the WAV must match it exactly.
    """

    wav_path = Path(path)

    if not wav_path.is_file():
        raise FileNotFoundError(f"WAV file not found: {wav_path}")

    try:
        with wave.open(str(wav_path), "rb") as wav_file:
            if wav_file.getcomptype() != "NONE":
                raise ValueError(
                    "WAV file must contain uncompressed PCM audio."
                )

            audio_format = AudioFormat(
                sample_rate_hz=wav_file.getframerate(),
                channels=wav_file.getnchannels(),
                sample_width_bytes=wav_file.getsampwidth(),
            )
            frame_count = wav_file.getnframes()
            pcm_bytes = wav_file.readframes(frame_count)
    except wave.Error as exc:
        raise ValueError(
            f"Invalid WAV file: {wav_path}"
        ) from exc

    if expected_format is not None and audio_format != expected_format:
        raise ValueError(
            "WAV format mismatch: "
            f"expected {expected_format}, got {audio_format}."
        )

    return WavAudio(
        path=wav_path,
        format=audio_format,
        frame_count=frame_count,
        pcm_bytes=pcm_bytes,
    )
