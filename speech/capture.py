"""
SDV Agentic AI
Phase 4 - Step 4.2A

Local microphone capture boundary for the Phase 4 speech pipeline.

Capture uses the system ALSA `arecord` utility and requests the
existing ASR audio contract through the ALSA plug conversion layer.

This module deliberately contains no NVIDIA Riva, NeMo Fabric,
vehicle API, policy, or execution logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess
import tempfile

from speech.audio import AudioFormat, WavAudio, load_wav


CAPTURE_AUDIO_FORMAT = AudioFormat(
    sample_rate_hz=16_000,
    channels=1,
    sample_width_bytes=2,
)

DEFAULT_CAPTURE_DEVICE = "plughw:1,0"
DEFAULT_CAPTURE_SECONDS = 4


@dataclass(frozen=True)
class CaptureConfig:
    """Configuration for explicit microphone capture."""

    device: str = DEFAULT_CAPTURE_DEVICE
    duration_seconds: int = DEFAULT_CAPTURE_SECONDS

    def __post_init__(self) -> None:
        if not self.device.strip():
            raise ValueError("device must not be empty.")

        if self.duration_seconds <= 0:
            raise ValueError(
                "duration_seconds must be greater than zero."
            )


def build_arecord_command(
    output_path: str | Path,
    *,
    config: CaptureConfig,
) -> list[str]:
    """Build the deterministic ALSA capture command."""

    return [
        "arecord",
        "-D",
        config.device,
        "-f",
        "S16_LE",
        "-r",
        str(CAPTURE_AUDIO_FORMAT.sample_rate_hz),
        "-c",
        str(CAPTURE_AUDIO_FORMAT.channels),
        "-d",
        str(config.duration_seconds),
        str(Path(output_path)),
    ]


def capture_microphone(
    *,
    config: CaptureConfig | None = None,
) -> WavAudio:
    """
    Capture microphone audio and return validated PCM WAV data.

    The temporary WAV exists only for the duration of this operation
    and is removed before this function returns.
    """

    resolved_config = config or CaptureConfig()

    with tempfile.TemporaryDirectory(
        prefix="sdv-speech-capture-"
    ) as temp_dir:
        wav_path = Path(temp_dir) / "capture.wav"

        command = build_arecord_command(
            wav_path,
            config=resolved_config,
        )

        try:
            subprocess.run(
                command,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "ALSA arecord is required for microphone capture."
            ) from exc
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or "").strip()

            message = "Microphone capture failed."

            if detail:
                message = f"{message} {detail}"

            raise RuntimeError(message) from exc

        return load_wav(
            wav_path,
            expected_format=CAPTURE_AUDIO_FORMAT,
        )
