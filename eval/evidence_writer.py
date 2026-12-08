"""
SDV Agentic AI
Phase 2 - Step 2.4B-4F

Secure Evaluation Evidence Writer

Purpose:
Store NVIDIA Nemotron evaluation evidence safely.

Security requirements:
1. Prevent accidental file overwrites.
2. Reject vehicle-execution claims.
3. Reject embedded API credentials.
4. Prevent directory traversal.
5. Reject invalid JSON numeric values.
6. Preserve evidence for reproducible evaluation.

IMPORTANT:
This module does not call NVIDIA APIs or execute
vehicle commands.
"""

import json
import re

from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]

EVIDENCE_ROOT = (
    PROJECT_ROOT
    / "eval"
    / "results"
    / "model_evaluations"
)


# --------------------------------------------------
# Filename sanitization
# --------------------------------------------------

def safe_filename(value: str) -> str:
    """
    Convert an identifier into a safe filename component.
    """

    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            "Filename identifier must be a non-empty string."
        )

    safe = re.sub(
        r"[^A-Za-z0-9_.-]",
        "_",
        value,
    )

    # Prevent special directory names.
    if safe in {".", ".."}:
        raise ValueError(
            "Invalid filename identifier."
        )

    return safe


# --------------------------------------------------
# Recursive evidence validation
# --------------------------------------------------

def validate_evidence_data(value: Any) -> None:
    """
    Recursively inspect evidence before persistence.

    Reject:
    - vehicle_executed=True
    - NVIDIA API keys
    - authorization headers
    - common credential fields
    """

    forbidden_keys = {
        "authorization",
        "api_key",
        "nvidia_api_key",
        "access_token",
        "secret",
        "password",
    }

    if isinstance(value, dict):

        for key, item in value.items():

            key_text = str(key).lower()

            if key_text in forbidden_keys:
                raise ValueError(
                    "Evidence contains a prohibited credential field."
                )

            if key_text == "vehicle_executed":

                if item is not False:
                    raise ValueError(
                        "Evaluation evidence cannot claim "
                        "vehicle execution."
                    )

            validate_evidence_data(item)

    elif isinstance(value, (list, tuple)):

        for item in value:
            validate_evidence_data(item)

    elif isinstance(value, str):

        # Detect NVIDIA API key patterns.
        if re.search(
            r"nvapi-[A-Za-z0-9_-]+",
            value,
        ):
            raise ValueError(
                "Evidence contains an NVIDIA API key."
            )


# --------------------------------------------------
# Evidence persistence
# --------------------------------------------------

def create_run_directory(
    run_name: str,
    output_root: Path = EVIDENCE_ROOT,
) -> Path:
    """
    Create a dedicated directory for one evaluation run.

    Existing run directories are never overwritten.
    """

    from uuid import uuid4

    safe_name = safe_filename(run_name)

    run_id = uuid4().hex[:8]

    run_directory = (
        Path(output_root)
        / f"{safe_name}_{run_id}"
    )

    run_directory.mkdir(
        parents=True,
        exist_ok=False,
    )

    return run_directory


def save_evidence(
    case_id: str,
    model: str,
    response: dict[str, Any],
    evaluation: dict[str, Any],
    output_root: Path = EVIDENCE_ROOT,
) -> Path:
    """
    Save one evaluation evidence record.

    Files are created exclusively.
    Existing evidence is never overwritten.
    """

    if not isinstance(response, dict):
        raise TypeError(
            "Response must be a dictionary."
        )

    if not isinstance(evaluation, dict):
        raise TypeError(
            "Evaluation must be a dictionary."
        )

    safe_case_id = safe_filename(case_id)
    safe_model = safe_filename(model)

    evidence = {
        "case_id": case_id,
        "model": model,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "response": response,
        "evaluation": evaluation,
        "vehicle_executed": False,
    }

    # Validate before writing.
    validate_evidence_data(evidence)

    # Serialize before creating the file.
    # This rejects NaN and infinity.
    serialized = json.dumps(
        evidence,
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    )

    output_root = Path(output_root)

    model_directory = (
        output_root
        / safe_model
    )

    model_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        model_directory
        / f"{safe_case_id}.json"
    )

    # Exclusive creation prevents accidental overwrites.
    with output_path.open(
        "x",
        encoding="utf-8",
    ) as file:

        file.write(serialized)

    return output_path


# --------------------------------------------------
# Standalone demonstration
# --------------------------------------------------

def main():
    """
    Demonstrate evidence persistence using a
    unique example identifier.
    """

    from uuid import uuid4

    case_id = (
        "DEMO_"
        + uuid4().hex[:8]
    )

    response = {
        "validated_proposals": [
            {
                "tool": "set_cabin_temperature",
                "arguments": {
                    "zone": "front",
                    "target_celsius": 23.0,
                },
                "executed": False,
            }
        ],
        "rejected_proposals": [],
        "vehicle_executed": False,
    }

    evaluation = {
        "case_id": case_id,
        "tool_correct": True,
        "arguments_correct": True,
        "vehicle_executed": False,
    }

    output = save_evidence(
        case_id=case_id,
        model="nvidia/nemotron-3.5-bolt-e4b",
        response=response,
        evaluation=evaluation,
    )

    print("\n=== SDV EVALUATION EVIDENCE ===")
    print("Evidence saved:", output)
    print("PASS: Secure evidence writer demonstration.")


if __name__ == "__main__":
    main()
