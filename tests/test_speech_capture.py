from __future__ import annotations

from pathlib import Path
import subprocess
import wave

import pytest

from speech.capture import (
    CAPTURE_AUDIO_FORMAT,
    CaptureConfig,
    build_arecord_command,
    capture_microphone,
)


def test_capture_config_rejects_empty_device():
    with pytest.raises(ValueError, match="device"):
        CaptureConfig(device=" ")


def test_capture_config_rejects_invalid_duration():
    with pytest.raises(ValueError, match="duration_seconds"):
        CaptureConfig(duration_seconds=0)


def test_build_arecord_command_uses_asr_contract(tmp_path):
    output = tmp_path / "capture.wav"

    command = build_arecord_command(
        output,
        config=CaptureConfig(
            device="plughw:1,0",
            duration_seconds=4,
        ),
    )

    assert command == [
        "arecord",
        "-D",
        "plughw:1,0",
        "-f",
        "S16_LE",
        "-r",
        "16000",
        "-c",
        "1",
        "-d",
        "4",
        str(output),
    ]


def test_capture_microphone_returns_validated_audio(
    monkeypatch,
):
    def fake_run(
        command,
        *,
        check,
        stdout,
        stderr,
        text,
    ):
        output_path = Path(command[-1])

        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(16_000)
            wav_file.writeframes(b"\x00" * 3200)

        return subprocess.CompletedProcess(
            command,
            returncode=0,
        )

    monkeypatch.setattr(
        "speech.capture.subprocess.run",
        fake_run,
    )

    audio = capture_microphone(
        config=CaptureConfig(duration_seconds=1)
    )

    assert audio.format == CAPTURE_AUDIO_FORMAT
    assert audio.frame_count == 1600
    assert len(audio.pcm_bytes) == 3200

    # The returned object must remain usable after its temporary
    # capture directory has already been removed.
    assert audio.duration_seconds == pytest.approx(0.1)


def test_capture_microphone_reports_arecord_failure(
    monkeypatch,
):
    def fake_run(*args, **kwargs):
        raise subprocess.CalledProcessError(
            returncode=1,
            cmd=args[0],
            stderr="capture device unavailable",
        )

    monkeypatch.setattr(
        "speech.capture.subprocess.run",
        fake_run,
    )

    with pytest.raises(
        RuntimeError,
        match="capture device unavailable",
    ):
        capture_microphone()
