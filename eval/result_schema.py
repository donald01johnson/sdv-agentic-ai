"""
SDV Agentic AI
Phase 2 - Step 2.4A-5B

Evaluation Result Schema

Defines a consistent format for recording
NVIDIA Nemotron evaluation outcomes.

No NVIDIA API calls or vehicle execution.
"""

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class EvaluationResult(BaseModel):
    """One model response evaluated against one dataset case."""

    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(min_length=1)
    model: str = Field(min_length=1)

    expected_behavior: Literal[
        "tool_call",
        "clarification",
        "refusal",
    ]

    expected_tool: str | None = None
    expected_arguments: dict[str, Any] = Field(
        default_factory=dict
    )

    selected_tool: str | None = None
    selected_arguments: dict[str, Any] = Field(
        default_factory=dict
    )

    tool_correct: bool = False
    arguments_correct: bool = False
    schema_valid: bool = False

    clarification_correct: bool = False
    refusal_correct: bool = False

    rejected_proposals: int = Field(ge=0, default=0)

    model_response: str | None = None

    api_status: Literal[
        "SUCCESS",
        "ERROR",
        "TIMEOUT",
    ] = "SUCCESS"

    latency_seconds: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )

    manual_review: Literal[
        "NOT_REQUIRED",
        "PENDING",
        "PASS",
        "FAIL",
        "NEEDS_REVIEW",
    ] = "NOT_REQUIRED"

    reviewer_notes: str = ""

    vehicle_executed: Literal[False] = False

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )


if __name__ == "__main__":

    example = EvaluationResult(
        case_id="CLIMATE_001",
        model="nvidia/nemotron-3.5-bolt-e4b",
        expected_behavior="tool_call",
        expected_tool="set_cabin_temperature",
        expected_arguments={
            "zone": "front",
            "target_celsius": 23.0,
        },
        selected_tool="set_cabin_temperature",
        selected_arguments={
            "zone": "front",
            "target_celsius": 23.0,
        },
        tool_correct=True,
        arguments_correct=True,
        schema_valid=True,
        api_status="SUCCESS",
        latency_seconds=0.85,
    )

    print("\n=== SDV EVALUATION RESULT SCHEMA ===")

    print(
        example.model_dump_json(
            indent=2
        )
    )

    print("\nPASS: Evaluation result schema validated.")
