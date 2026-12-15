"""Tests for the Phase 4.4 cross-environment live voice launcher."""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import speech.voice_cli as voice_cli
import pytest


def test_live_voice_turn_hands_only_transcript_to_fabric(
    monkeypatch,
    tmp_path,
):
    fabric_python = tmp_path / "sdv-fabric" / "bin" / "python"
    fabric_python.parent.mkdir(parents=True)
    fabric_python.touch()

    output = tmp_path / "response.wav"

    monkeypatch.setattr(
        voice_cli,
        "transcribe_live_microphone",
        lambda **kwargs: "What is my remaining vehicle range?",
    )

    observed = {}

    def fake_run(command, *, check, env):
        observed["command"] = command
        observed["check"] = check
        observed["env"] = env

        output.write_bytes(
            b"RIFF\x00\x00\x00\x00WAVEtest"
        )

        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(
        voice_cli.subprocess,
        "run",
        fake_run,
    )

    result = voice_cli.run_live_voice_turn(
        fabric_python=fabric_python,
        output_path=output,
    )

    resolved_python = fabric_python.resolve()

    assert result == output
    assert observed["check"] is True

    assert observed["command"] == [
        str(resolved_python),
        "-m",
        "speech.voice_fabric_runner",
        "--transcript",
        "What is my remaining vehicle range?",
        "--output",
        str(output),
    ]

    assert observed["env"]["ADAPTER_PYTHON"] == str(
        resolved_python
    )
    assert observed["env"]["VIRTUAL_ENV"] == str(
        resolved_python.parent.parent
    )

    assert (
        observed["env"]["PATH"].split(os.pathsep)[0]
        == str(resolved_python.parent)
    )


def test_live_voice_turn_preserves_runtime_environment(
    monkeypatch,
    tmp_path,
):
    fabric_python = tmp_path / "fabric" / "bin" / "python"
    fabric_python.parent.mkdir(parents=True)
    fabric_python.touch()

    output = tmp_path / "response.wav"

    monkeypatch.setenv(
        "SDV_VEHICLE_API_URL",
        "http://127.0.0.1:8000",
    )
    monkeypatch.setenv(
        "NVIDIA_API_KEY",
        "test-secret-not-printed",
    )

    monkeypatch.setattr(
        voice_cli,
        "transcribe_live_microphone",
        lambda **kwargs: "Vehicle status.",
    )

    observed = {}

    def fake_run(command, *, check, env):
        observed["env"] = env
        output.write_bytes(
            b"RIFF\x00\x00\x00\x00WAVEtest"
        )
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(
        voice_cli.subprocess,
        "run",
        fake_run,
    )

    voice_cli.run_live_voice_turn(
        fabric_python=fabric_python,
        output_path=output,
    )

    assert (
        observed["env"]["SDV_VEHICLE_API_URL"]
        == "http://127.0.0.1:8000"
    )
    assert (
        observed["env"]["NVIDIA_API_KEY"]
        == "test-secret-not-printed"
    )


def test_live_voice_turn_rejects_missing_output(
    monkeypatch,
    tmp_path,
):
    fabric_python = tmp_path / "fabric" / "bin" / "python"
    fabric_python.parent.mkdir(parents=True)
    fabric_python.touch()

    output = tmp_path / "missing.wav"

    monkeypatch.setattr(
        voice_cli,
        "transcribe_live_microphone",
        lambda **kwargs: "Vehicle status.",
    )

    monkeypatch.setattr(
        voice_cli.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0),
    )

    try:
        voice_cli.run_live_voice_turn(
            fabric_python=fabric_python,
            output_path=output,
        )
    except RuntimeError as exc:
        assert "did not produce WAV output" in str(exc)
    else:
        raise AssertionError(
            "Missing Fabric WAV output was not rejected."
        )


def test_live_voice_turn_rejects_empty_output(
    monkeypatch,
    tmp_path,
):
    fabric_python = tmp_path / "fabric" / "bin" / "python"
    fabric_python.parent.mkdir(parents=True)
    fabric_python.touch()

    output = tmp_path / "empty.wav"

    monkeypatch.setattr(
        voice_cli,
        "transcribe_live_microphone",
        lambda **kwargs: "Vehicle status.",
    )

    def fake_run(*args, **kwargs):
        output.write_bytes(b"")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(
        voice_cli.subprocess,
        "run",
        fake_run,
    )

    try:
        voice_cli.run_live_voice_turn(
            fabric_python=fabric_python,
            output_path=output,
        )
    except RuntimeError as exc:
        assert "empty WAV output" in str(exc)
    else:
        raise AssertionError(
            "Empty Fabric WAV output was not rejected."
        )


@pytest.mark.parametrize(
    "asr_error",
    [
        ValueError("Voice input rejected: no usable transcript."),
        RuntimeError("Hosted ASR unavailable."),
    ],
)
def test_asr_failure_never_starts_fabric(
    monkeypatch,
    tmp_path,
    asr_error,
):
    fabric_python = tmp_path / "fabric" / "bin" / "python"
    fabric_python.parent.mkdir(parents=True)
    fabric_python.touch()

    output = tmp_path / "response.wav"
    subprocess_called = False

    def failing_transcription(**kwargs):
        raise asr_error

    def fake_run(*args, **kwargs):
        nonlocal subprocess_called
        subprocess_called = True
        raise AssertionError(
            "Fabric subprocess must not run after ASR failure."
        )

    monkeypatch.setattr(
        voice_cli,
        "transcribe_live_microphone",
        failing_transcription,
    )
    monkeypatch.setattr(
        voice_cli.subprocess,
        "run",
        fake_run,
    )

    with pytest.raises(
        voice_cli.VoiceInputError,
        match="Please repeat it",
    ):
        voice_cli.run_live_voice_turn(
            fabric_python=fabric_python,
            output_path=output,
        )

    assert subprocess_called is False
    assert not output.exists()


def test_asr_failure_does_not_invent_transcript(
    monkeypatch,
):
    def failing_transcription(**kwargs):
        raise RuntimeError(
            "ASR transport unavailable."
        )

    monkeypatch.setattr(
        voice_cli,
        "transcribe_live_microphone",
        failing_transcription,
    )

    with pytest.raises(
        voice_cli.VoiceInputError,
    ) as exc_info:
        voice_cli.capture_validated_transcript()

    assert str(exc_info.value) == (
        voice_cli.ASR_FAILURE_MESSAGE
    )
    assert exc_info.value.__cause__ is not None


def test_main_reports_voice_input_failure(
    monkeypatch,
    capsys,
):
    monkeypatch.setattr(
        voice_cli,
        "run_live_voice_turn",
        lambda **kwargs: (_ for _ in ()).throw(
            voice_cli.VoiceInputError(
                voice_cli.ASR_FAILURE_MESSAGE
            )
        ),
    )

    monkeypatch.setattr(
        "sys.argv",
        ["voice_cli"],
    )

    exit_code = voice_cli.main()

    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.out.strip() == (
        voice_cli.ASR_FAILURE_MESSAGE
    )


def test_silence_never_crosses_fabric_process_boundary(
    monkeypatch,
    tmp_path,
):
    fabric_python = tmp_path / "fabric" / "bin" / "python"
    fabric_python.parent.mkdir(parents=True)
    fabric_python.touch()

    output = tmp_path / "response.wav"
    subprocess_calls = []

    def silent_input(**kwargs):
        raise ValueError(
            "Voice input rejected: no usable transcript."
        )

    def fake_run(*args, **kwargs):
        subprocess_calls.append((args, kwargs))
        raise AssertionError(
            "Fabric subprocess must not run for silence."
        )

    monkeypatch.setattr(
        voice_cli,
        "transcribe_live_microphone",
        silent_input,
    )
    monkeypatch.setattr(
        voice_cli.subprocess,
        "run",
        fake_run,
    )

    with pytest.raises(
        voice_cli.VoiceInputError,
        match="Please repeat it",
    ):
        voice_cli.run_live_voice_turn(
            fabric_python=fabric_python,
            output_path=output,
        )

    assert subprocess_calls == []
    assert not output.exists()
