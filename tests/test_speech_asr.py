from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from speech.asr import (
    ASR_AUDIO_FORMAT,
    AsrConfig,
    pcm_chunks,
    transcribe_wav_audio,
)
from speech.audio import AudioFormat, WavAudio


def _audio(
    pcm_bytes: bytes = b"\x00" * 3200,
    *,
    audio_format: AudioFormat = ASR_AUDIO_FORMAT,
) -> WavAudio:
    bytes_per_frame = (
        audio_format.channels * audio_format.sample_width_bytes
    )

    return WavAudio(
        path=Path("test.wav"),
        format=audio_format,
        frame_count=len(pcm_bytes) // bytes_per_frame,
        pcm_bytes=pcm_bytes,
    )


def test_pcm_chunks_uses_100ms_chunks():
    pcm = b"\x00" * 6400

    chunks = list(pcm_chunks(pcm))

    assert [len(chunk) for chunk in chunks] == [3200, 3200]


def test_pcm_chunks_preserves_final_partial_chunk():
    pcm = b"\x00" * 3300

    chunks = list(pcm_chunks(pcm))

    assert [len(chunk) for chunk in chunks] == [3200, 100]
    assert b"".join(chunks) == pcm


def test_asr_config_rejects_invalid_chunk_duration():
    with pytest.raises(ValueError, match="chunk_duration_ms"):
        AsrConfig(chunk_duration_ms=0)


def test_transcribe_rejects_wrong_audio_format():
    audio = _audio(
        audio_format=AudioFormat(
            sample_rate_hz=8_000,
            channels=1,
            sample_width_bytes=2,
        )
    )

    with pytest.raises(ValueError, match="ASR audio format mismatch"):
        transcribe_wav_audio(
            audio,
            api_key="test-key",
        )


def test_transcribe_requires_api_key(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)

    with pytest.raises(ValueError, match="NVIDIA_API_KEY"):
        transcribe_wav_audio(_audio())


def test_transcribe_returns_only_final_hypotheses(monkeypatch):
    responses = [
        SimpleNamespace(
            results=[
                SimpleNamespace(
                    is_final=False,
                    alternatives=[
                        SimpleNamespace(transcript="The vehicle")
                    ],
                )
            ]
        ),
        SimpleNamespace(
            results=[
                SimpleNamespace(
                    is_final=True,
                    alternatives=[
                        SimpleNamespace(
                            transcript=(
                                "The vehicle diagnostic system "
                                "is operating normally"
                            )
                        )
                    ],
                )
            ]
        ),
    ]

    class FakeASRService:
        def __init__(self, auth):
            self.auth = auth

        def streaming_response_generator(
            self,
            audio_chunks,
            streaming_config,
        ):
            list(audio_chunks)
            return iter(responses)

    monkeypatch.setattr(
        "speech.asr._build_auth",
        lambda **kwargs: object(),
    )
    monkeypatch.setattr(
        "speech.asr._build_streaming_config",
        lambda **kwargs: object(),
    )
    fake_riva_client = SimpleNamespace(
        ASRService=FakeASRService,
    )

    monkeypatch.setattr(
        "speech.asr._riva_client",
        lambda: fake_riva_client,
    )

    transcript = transcribe_wav_audio(
        _audio(),
        api_key="test-key",
    )

    assert transcript == (
        "The vehicle diagnostic system is operating normally"
    )
