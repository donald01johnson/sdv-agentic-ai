from __future__ import annotations

import wave

import pytest

from speech.audio import AudioFormat, load_wav


def _write_wav(
    path,
    *,
    sample_rate=16_000,
    channels=1,
    sample_width=2,
    frames=160,
):
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(sample_width)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(
            b"\x00" * frames * channels * sample_width
        )


def test_load_wav_reads_pcm_audio(tmp_path):
    path = tmp_path / "speech.wav"
    _write_wav(path, frames=1600)

    audio = load_wav(path)

    assert audio.format == AudioFormat(
        sample_rate_hz=16_000,
        channels=1,
        sample_width_bytes=2,
    )
    assert audio.frame_count == 1600
    assert audio.duration_seconds == pytest.approx(0.1)
    assert len(audio.pcm_bytes) == 3200


def test_load_wav_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_wav(tmp_path / "missing.wav")


def test_load_wav_rejects_expected_format_mismatch(tmp_path):
    path = tmp_path / "speech.wav"
    _write_wav(path, sample_rate=8_000)

    with pytest.raises(ValueError, match="WAV format mismatch"):
        load_wav(
            path,
            expected_format=AudioFormat(
                sample_rate_hz=16_000,
                channels=1,
                sample_width_bytes=2,
            ),
        )


def test_audio_format_rejects_invalid_values():
    with pytest.raises(
        ValueError,
        match="sample_rate_hz",
    ):
        AudioFormat(sample_rate_hz=0)
