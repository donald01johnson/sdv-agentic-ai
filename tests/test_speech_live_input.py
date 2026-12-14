from __future__ import annotations

from types import SimpleNamespace

import pytest

from speech.live_input import (
    LiveInputConfig,
    build_live_arecord_command,
    max_chunk_count,
    pcm_bytes_per_chunk,
    transcribe_live_microphone,
)


def test_live_config_rejects_empty_device():
    with pytest.raises(ValueError, match="device"):
        LiveInputConfig(device=" ")


def test_live_config_rejects_invalid_max_duration():
    with pytest.raises(
        ValueError,
        match="max_utterance_seconds",
    ):
        LiveInputConfig(max_utterance_seconds=0)


def test_live_config_rejects_invalid_chunk_duration():
    with pytest.raises(
        ValueError,
        match="chunk_duration_ms",
    ):
        LiveInputConfig(chunk_duration_ms=0)


def test_100ms_pcm_chunk_is_3200_bytes():
    assert pcm_bytes_per_chunk(
        chunk_duration_ms=100
    ) == 3200


def test_eight_second_ceiling_is_80_chunks():
    assert max_chunk_count(
        max_utterance_seconds=8,
        chunk_duration_ms=100,
    ) == 80


def test_live_arecord_command_uses_raw_asr_contract():
    assert build_live_arecord_command(
        device="plughw:1,0"
    ) == [
        "arecord",
        "-D",
        "plughw:1,0",
        "-f",
        "S16_LE",
        "-r",
        "16000",
        "-c",
        "1",
        "-t",
        "raw",
    ]


def test_live_transcription_stops_on_final_result(
    monkeypatch,
):
    class FakeStdout:
        def read(self, size):
            return b"\x00" * size

    class FakeProcess:
        def __init__(self):
            self.stdout = FakeStdout()
            self.stderr = None
            self.terminated = False
            self.returncode = None

        def poll(self):
            return self.returncode

        def terminate(self):
            self.terminated = True
            self.returncode = -15

        def wait(self, timeout=None):
            return self.returncode

        def kill(self):
            self.returncode = -9

    fake_process = FakeProcess()

    interim = SimpleNamespace(
        is_final=False,
        alternatives=[
            SimpleNamespace(transcript="Vehicle")
        ],
    )

    final = SimpleNamespace(
        is_final=True,
        alternatives=[
            SimpleNamespace(transcript="Vehicle status.")
        ],
    )

    responses = [
        SimpleNamespace(results=[interim]),
        SimpleNamespace(results=[final]),
    ]

    class FakeASRService:
        def __init__(self, auth):
            self.auth = auth

        def streaming_response_generator(
            self,
            chunks,
            streaming_config,
        ):
            # Consume one live PCM chunk so microphone capture
            # behavior is exercised deterministically.
            next(iter(chunks))
            return iter(responses)

    monkeypatch.setattr(
        "speech.live_input.subprocess.Popen",
        lambda *args, **kwargs: fake_process,
    )

    monkeypatch.setattr(
        "speech.live_input._build_auth",
        lambda **kwargs: object(),
    )

    monkeypatch.setattr(
        "speech.live_input._build_streaming_config",
        lambda **kwargs: object(),
    )

    monkeypatch.setattr(
        "speech.live_input._riva_client",
        lambda: SimpleNamespace(
            ASRService=FakeASRService,
        ),
    )

    transcript = transcribe_live_microphone(
        api_key="test-key"
    )

    assert transcript == "Vehicle status."
    assert fake_process.terminated is True


def test_live_transcription_rejects_no_final_text(
    monkeypatch,
):
    class FakeStdout:
        def read(self, size):
            return b"\x00" * size

    class FakeProcess:
        stdout = FakeStdout()
        stderr = None
        returncode = None

        def poll(self):
            return self.returncode

        def terminate(self):
            self.returncode = -15

        def wait(self, timeout=None):
            return self.returncode

        def kill(self):
            self.returncode = -9

    fake_process = FakeProcess()

    class FakeASRService:
        def __init__(self, auth):
            self.auth = auth

        def streaming_response_generator(
            self,
            chunks,
            streaming_config,
        ):
            next(iter(chunks))
            return iter([])

    monkeypatch.setattr(
        "speech.live_input.subprocess.Popen",
        lambda *args, **kwargs: fake_process,
    )

    monkeypatch.setattr(
        "speech.live_input._build_auth",
        lambda **kwargs: object(),
    )

    monkeypatch.setattr(
        "speech.live_input._build_streaming_config",
        lambda **kwargs: object(),
    )

    monkeypatch.setattr(
        "speech.live_input._riva_client",
        lambda: SimpleNamespace(
            ASRService=FakeASRService,
        ),
    )

    with pytest.raises(
        ValueError,
        match="no usable transcript",
    ):
        transcribe_live_microphone(
            api_key="test-key"
        )
