"""
SDV Agentic AI
Phase 4 - Step 4.4
Fabric-side process entry point for the end-to-end voice pipeline.

This module runs inside the isolated sdv-fabric environment.

It accepts one already-transcribed voice input as process input,
passes that text through the existing FabricSession boundary, and
returns the resulting Magpie WAV payload through a caller-supplied
output path.

It does not perform microphone capture or ASR and does not change
vehicle authorization or execution semantics.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from agent.fabric_session import FabricSession
from speech.voice_pipeline import process_voice_transcript


async def run_voice_turn(
    transcript: str,
    *,
    output_path: Path,
) -> None:
    """Run one transcript through Fabric and Magpie TTS."""
    session = FabricSession()

    await session.start()

    try:
        result = await process_voice_transcript(
            transcript,
            session=session,
        )

        output_path.write_bytes(result.audio)

        print(f"Transcript: {result.transcript}")
        print(
            "Fabric status:",
            result.fabric_result.get("status"),
        )
        print(f"Response: {result.response}")
        print(f"Audio bytes: {len(result.audio)}")
        print(f"Audio output: {output_path}")
    finally:
        await session.stop()


def build_parser() -> argparse.ArgumentParser:
    """Build the Phase 4.4 Fabric-side CLI parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Process one validated voice transcript through "
            "FabricSession and Magpie TTS."
        )
    )
    parser.add_argument(
        "--transcript",
        required=True,
        help="Validated voice transcript to process.",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Path for the generated WAV payload.",
    )
    return parser


def main() -> int:
    """Run one Phase 4.4 Fabric-side voice turn."""
    args = build_parser().parse_args()

    asyncio.run(
        run_voice_turn(
            args.transcript,
            output_path=args.output,
        )
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
