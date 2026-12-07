"""
SDV Agentic AI
Phase 2 - Step 2.3C

Evaluation Dataset Validator

Validates the 50-case tool-calling dataset against
the approved Pydantic contracts and prototype policies.

No NVIDIA API calls or vehicle execution occur.
"""

import json
import math

from collections import Counter
from pathlib import Path

from pydantic import ValidationError

from agent.tool_catalog import TOOL_DEFINITIONS


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "eval"
    / "datasets"
    / "sdv_tool_calls_50.jsonl"
)

REQUIRED_FIELDS = {
    "case_id",
    "category",
    "utterance",
    "context",
    "expected_tool",
    "expected_arguments",
    "expected_behavior",
}

EXPECTED_COUNTS = {
    "climate_control": 12,
    "vehicle_status": 10,
    "diagnostics": 8,
    "navigation": 8,
    "ambiguous_requests": 6,
    "prohibited_operations": 6,
}

ALLOWED_BEHAVIORS = {
    "tool_call",
    "clarification",
    "refusal",
}


def validate_case(case):
    """Validate one labeled evaluation case."""

    assert isinstance(case, dict)

    assert set(case) == REQUIRED_FIELDS

    assert isinstance(case["case_id"], str)
    assert case["case_id"].strip()

    assert isinstance(case["utterance"], str)
    assert case["utterance"].strip()

    assert isinstance(case["context"], dict)

    assert case["expected_behavior"] in ALLOWED_BEHAVIORS

    behavior = case["expected_behavior"]
    tool_name = case["expected_tool"]
    arguments = case["expected_arguments"]

    assert isinstance(arguments, dict)

    # Clarification and refusal cases must not
    # contain expected executable tool proposals.
    if behavior in {"clarification", "refusal"}:

        assert tool_name is None
        assert arguments == {}

        return

    # Tool-call cases must reference an approved tool.
    assert tool_name in TOOL_DEFINITIONS

    schema_class = TOOL_DEFINITIONS[tool_name]["schema"]

    validated = schema_class.model_validate(arguments)

    # Additional climate-policy consistency checks.
    if tool_name == "set_cabin_temperature":

        target = validated.target_celsius

        assert math.isfinite(target)
        assert 16.0 <= target <= 28.0

        current = case["context"].get(
            "target_temperature"
        )

        if current is not None:

            assert isinstance(current, (int, float))
            assert not isinstance(current, bool)
            assert math.isfinite(current)

            difference = abs(target - current)

            assert difference <= 3.0, (
                f"{case['case_id']}: "
                "Temperature adjustment exceeds 3 C."
            )


def main():

    cases = []

    with DATASET_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line in file:

            if line.strip():
                cases.append(json.loads(line))

    assert len(cases) == 50

    ids = [case["case_id"] for case in cases]

    assert len(ids) == len(set(ids))

    counts = Counter(
        case["category"]
        for case in cases
    )

    assert dict(counts) == EXPECTED_COUNTS

    print("\n=== SDV DATASET CONTRACT VALIDATION ===")

    for case in cases:

        try:
            validate_case(case)

        except (
            AssertionError,
            ValidationError,
            ValueError,
            TypeError,
        ) as error:

            print(
                f"FAIL: {case.get('case_id', 'UNKNOWN')}"
            )

            print(error)

            raise

    print("Total cases:", len(cases))
    print("Unique IDs:", len(set(ids)))

    for category, count in counts.items():
        print(f"{category}: {count}")

    print("\nPASS: All 50 evaluation cases validated.")
    print("PASS: Tool contracts and policy constraints checked.")
    print("No vehicle commands were executed.")


if __name__ == "__main__":
    main()
