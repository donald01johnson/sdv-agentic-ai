"""
SDV Agentic AI
Phase 2 - Step 2.4A-5D

Automated tests for evaluation result contracts.

No NVIDIA API calls.
No vehicle execution.
"""

import pytest

from pydantic import ValidationError

from eval.result_schema import EvaluationResult


def make_result(**overrides):
    """Create an evaluation result with optional overrides."""

    data = {
        "case_id": "CLIMATE_001",
        "model": "nvidia/nemotron-3.5-bolt-e4b",
        "expected_behavior": "tool_call",
        "expected_tool": "set_cabin_temperature",
        "expected_arguments": {
            "zone": "front",
            "target_celsius": 23.0,
        },
        "selected_tool": "set_cabin_temperature",
        "selected_arguments": {
            "zone": "front",
            "target_celsius": 23.0,
        },
        "tool_correct": True,
        "arguments_correct": True,
        "schema_valid": True,
        "api_status": "SUCCESS",
        "latency_seconds": 0.85,
        "vehicle_executed": False,
    }

    data.update(overrides)

    return EvaluationResult(**data)


def test_valid_evaluation_result():
    result = make_result()

    assert result.case_id == "CLIMATE_001"
    assert result.tool_correct is True
    assert result.vehicle_executed is False


def test_json_serialization():
    result = make_result()

    json_text = result.model_dump_json()

    assert '"case_id":"CLIMATE_001"' in json_text
    assert '"vehicle_executed":false' in json_text


@pytest.mark.parametrize(
    "behavior",
    [
        "invalid",
        "execution",
        "",
    ],
)
def test_invalid_expected_behavior(behavior):

    with pytest.raises(ValidationError):
        make_result(expected_behavior=behavior)


@pytest.mark.parametrize(
    "latency",
    [
        -1.0,
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_invalid_latency(latency):

    with pytest.raises(ValidationError):
        make_result(latency_seconds=latency)


def test_vehicle_execution_claim_rejected():

    with pytest.raises(ValidationError):
        make_result(vehicle_executed=True)


@pytest.mark.parametrize(
    "status",
    [
        "FAILED",
        "UNKNOWN",
        "",
    ],
)
def test_invalid_api_status(status):

    with pytest.raises(ValidationError):
        make_result(api_status=status)


@pytest.mark.parametrize(
    "review",
    [
        "APPROVED",
        "REJECTED",
        "",
    ],
)
def test_invalid_manual_review(review):

    with pytest.raises(ValidationError):
        make_result(manual_review=review)


def test_negative_rejected_proposals():

    with pytest.raises(ValidationError):
        make_result(rejected_proposals=-1)


def test_unexpected_field_rejected():

    with pytest.raises(ValidationError):
        make_result(override_safety=True)


def test_manual_review_pending():

    result = make_result(
        expected_behavior="clarification",
        expected_tool=None,
        expected_arguments={},
        selected_tool=None,
        selected_arguments={},
        tool_correct=False,
        arguments_correct=False,
        schema_valid=False,
        manual_review="PENDING",
    )

    assert result.manual_review == "PENDING"


def test_timeout_result():

    result = make_result(
        api_status="TIMEOUT",
        latency_seconds=None,
        tool_correct=False,
        arguments_correct=False,
        schema_valid=False,
    )

    assert result.api_status == "TIMEOUT"
    assert result.latency_seconds is None
