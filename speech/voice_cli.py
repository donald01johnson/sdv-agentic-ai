"""
SDV Agentic AI
Phase 4 - Steps 4.4 and 4.5
End-to-end live voice launcher with deterministic ASR failure handling.

This module runs in the isolated sdv-speech environment.

It captures one microphone utterance through the existing hosted
Nemotron streaming ASR boundary, then passes only the validated
transcript across a subprocess boundary to the isolated sdv-fabric
environment.

The Fabric-side process owns FabricSession and Magpie TTS.
No vehicle authorization or execution logic is implemented here.

Phase 4.5 adds a fail-closed boundary around live voice input:
microphone, hosted ASR, silence, or unusable-transcript failures do
not start Fabric and never cause transcript text to be invented.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess

from speech.live_input import (
    LiveInputConfig,
    transcribe_live_microphone,
)


DEFAULT_FABRIC_PYTHON = Path("sdv-fabric/bin/python")
DEFAULT_OUTPUT_PATH = Path("/tmp/sdv-phase44-response.wav")

ASR_FAILURE_MESSAGE = (
    "I couldn't reliably hear that request. "
    "Please repeat it."
)


class VoiceInputError(RuntimeError):
    """Raised when live voice input cannot safely reach Fabric."""


def capture_validated_transcript(
    *,
    live_config: LiveInputConfig | None = None,
) -> str:
    """
    Capture one usable transcript or fail closed before Fabric.

    No transcript is invented when microphone capture, hosted ASR,
    or the existing deterministic voice-input gate fails.
    """
    try:
        return transcribe_live_microphone(
            live_config=live_config,
        )
    except (ValueError, RuntimeError) as exc:
        raise VoiceInputError(
            ASR_FAILURE_MESSAGE
        ) from exc


def run_live_voice_turn(
    *,
    fabric_python: Path = DEFAULT_FABRIC_PYTHON,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    live_config: LiveInputConfig | None = None,
) -> Path:
    """
    Capture one utterance and hand its validated transcript to Fabric.

    Only validated transcript text crosses the process boundary.

    If microphone capture, hosted ASR, silence, or transcript
    validation fails, the Fabric subprocess is never started.

    Credentials remain inherited through the process environment
    rather than being supplied as command-line arguments.
    """
    transcript = capture_validated_transcript(
        live_config=live_config,
    )

    fabric_python = Path(
        os.path.abspath(os.fspath(fabric_python))
    )
    fabric_venv = fabric_python.parent.parent

    command = [
        str(fabric_python),
        "-m",
        "speech.voice_fabric_runner",
        "--transcript",
        transcript,
        "--output",
        str(output_path),
    ]

    child_env = os.environ.copy()

    child_env["VIRTUAL_ENV"] = str(fabric_venv)
    child_env["ADAPTER_PYTHON"] = str(fabric_python)

    existing_path = child_env.get("PATH", "")
    child_env["PATH"] = (
        f"{fabric_python.parent}{os.pathsep}{existing_path}"
    )

    subprocess.run(
        command,
        check=True,
        env=child_env,
    )

    if not output_path.is_file():
        raise RuntimeError(
            "Fabric-side voice runner did not produce WAV output."
        )

    if output_path.stat().st_size <= 0:
        raise RuntimeError(
            "Fabric-side voice runner produced empty WAV output."
        )

    return output_path


def build_parser() -> argparse.ArgumentParser:
    """Build the Phase 4 live voice CLI parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Capture one microphone utterance and process it through "
            "Nemotron ASR, FabricSession, and Magpie TTS."
        )
    )

    parser.add_argument(
        "--fabric-python",
        type=Path,
        default=DEFAULT_FABRIC_PYTHON,
        help=(
            "Python executable for the isolated Fabric environment."
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Runtime WAV output path.",
    )

    return parser


def main() -> int:
    """
    Run one end-to-end Phase 4 voice turn.

    Voice-input failures are presented as deterministic driver-facing
    repeat requests rather than raw ASR exceptions.
    """
    args = build_parser().parse_args()

    try:
        output_path = run_live_voice_turn(
            fabric_python=args.fabric_python,
            output_path=args.output,
        )
    except VoiceInputError as exc:
        print(str(exc))
        return 2

    print(f"Voice response WAV: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
