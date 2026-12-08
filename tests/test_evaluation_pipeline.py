"""
SDV Agentic AI
Phase 2 - Step 2.4B-4J

Evaluation Pipeline Integration Tests.

All NVIDIA API responses are mocked.
No vehicle commands are executed.
"""

import httpx
import pytest

from eval import evaluation_pipeline


@pytest.fixture
def climate_case():
    return {
        "case_id": "CLIMATE_001",
        "category": "climate_control",
        "utterance": "Make the cabin a little warmer.",
        "context": {"target_temperature": 22.0},
        "expected_behavior": "tool_call",
        "expected_tool": "set_cabin_temperature",
        "expected_arguments": {
            "zone": "front",
            "target_celsius": 23.0,
        },
    }


def test_successful_pipeline(monkeypatch, climate_case):

    calls = {"count": 0}

    def mock_generate(**kwargs):
        calls["count"] += 1

        return {
            "validated_proposals": [
                {
                    "tool": "set_cabin_temperature",
                    "arguments": {
                        "zone": "front",
                        "target_celsius": 23.0,
                    },
                    "validation_status": "VALID",
                    "executed": False,
                }
            ],
            "rejected_proposals": [],
            "model_response": None,
            "vehicle_executed": False,
        }

    def mock_persist(**kwargs):
        return {
            "evidence_status": "SAVED",
            "evidence_path": "/tmp/test_evidence.json",
            "error_type": None,
        }

    monkeypatch.setattr(
        evaluation_pipeline,
        "generate_tool_proposals",
        mock_generate,
    )

    monkeypatch.setattr(
        evaluation_pipeline,
        "persist_evaluation_evidence",
        mock_persist,
    )

    result = evaluation_pipeline.evaluate_and_persist(
        climate_case,
        model="test-model",
    )

    evaluation = result["evaluation"]
    evidence = result["evidence"]

    assert calls["count"] == 1

    assert evaluation.api_status == "SUCCESS"
    assert evaluation.tool_correct is True
    assert evaluation.arguments_correct is True
    assert evaluation.vehicle_executed is False

    assert evidence["evidence_status"] == "SAVED"


def test_evidence_failure_preserves_model_result(
    monkeypatch,
    climate_case,
):

    def mock_generate(**kwargs):
        return {
            "validated_proposals": [
                {
                    "tool": "set_cabin_temperature",
                    "arguments": {
                        "zone": "front",
                        "target_celsius": 23.0,
                    },
                }
            ],
            "rejected_proposals": [],
            "model_response": None,
            "vehicle_executed": False,
        }

    def mock_persist(**kwargs):
        return {
            "evidence_status": "FAILED",
            "evidence_path": None,
            "error_type": "OSError",
        }

    monkeypatch.setattr(
        evaluation_pipeline,
        "generate_tool_proposals",
        mock_generate,
    )

    monkeypatch.setattr(
        evaluation_pipeline,
        "persist_evaluation_evidence",
        mock_persist,
    )

    result = evaluation_pipeline.evaluate_and_persist(
        climate_case,
        model="test-model",
    )

    assert result["evaluation"].api_status == "SUCCESS"
    assert result["evaluation"].tool_correct is True

    assert result["evidence"]["evidence_status"] == "FAILED"
    assert result["evidence"]["error_type"] == "OSError"


def test_timeout_does_not_attempt_persistence(
    monkeypatch,
    climate_case,
):

    def mock_generate(**kwargs):
        raise httpx.ReadTimeout("Simulated timeout")

    def mock_persist(**kwargs):
        pytest.fail(
            "Evidence persistence must not run after timeout."
        )

    monkeypatch.setattr(
        evaluation_pipeline,
        "generate_tool_proposals",
        mock_generate,
    )

    monkeypatch.setattr(
        evaluation_pipeline,
        "persist_evaluation_evidence",
        mock_persist,
    )

    result = evaluation_pipeline.evaluate_and_persist(
        climate_case,
        model="test-model",
    )

    assert result["evaluation"].api_status == "TIMEOUT"
    assert result["evidence"]["evidence_status"] == "NOT_ATTEMPTED"


def test_api_error_does_not_attempt_persistence(
    monkeypatch,
    climate_case,
):

    def mock_generate(**kwargs):
        raise httpx.ConnectError("Simulated connection error")

    def mock_persist(**kwargs):
        pytest.fail(
            "Evidence persistence must not run after API failure."
        )

    monkeypatch.setattr(
        evaluation_pipeline,
        "generate_tool_proposals",
        mock_generate,
    )

    monkeypatch.setattr(
        evaluation_pipeline,
        "persist_evaluation_evidence",
        mock_persist,
    )

    result = evaluation_pipeline.evaluate_and_persist(
        climate_case,
        model="test-model",
    )

    assert result["evaluation"].api_status == "ERROR"
    assert result["evidence"]["evidence_status"] == "NOT_ATTEMPTED"


def test_exactly_one_inference_call(monkeypatch):
    """
    One evaluation case must trigger exactly one
    NVIDIA inference request.
    """

    from eval import evaluation_pipeline

    calls = {
        "inference": 0,
        "evidence": 0,
    }

    case = {
        "case_id": "CLIMATE_001",
        "category": "climate_control",
        "utterance": "Make the cabin a little warmer.",
        "context": {
            "target_temperature": 22.0,
        },
        "expected_behavior": "tool_call",
        "expected_tool": "set_cabin_temperature",
        "expected_arguments": {
            "zone": "front",
            "target_celsius": 23.0,
        },
    }

    def mock_generate_tool_proposals(**kwargs):
        calls["inference"] += 1

        return {
            "validated_proposals": [
                {
                    "tool": "set_cabin_temperature",
                    "arguments": {
                        "zone": "front",
                        "target_celsius": 23.0,
                    },
                    "validation_status": "VALID",
                    "executed": False,
                }
            ],
            "rejected_proposals": [],
            "model_response": None,
            "vehicle_executed": False,
        }

    def mock_persist_evaluation_evidence(**kwargs):
        calls["evidence"] += 1

        return {
            "evidence_status": "SAVED",
            "evidence_path": "/tmp/mock_evidence.json",
            "error_type": None,
        }

    monkeypatch.setattr(
        evaluation_pipeline,
        "generate_tool_proposals",
        mock_generate_tool_proposals,
    )

    monkeypatch.setattr(
        evaluation_pipeline,
        "persist_evaluation_evidence",
        mock_persist_evaluation_evidence,
    )

    result = evaluation_pipeline.evaluate_and_persist(
        case=case,
        model="test-model",
    )

    assert calls["inference"] == 1
    assert calls["evidence"] == 1

    evaluation = result["evaluation"]

    assert evaluation.api_status == "SUCCESS"
    assert evaluation.tool_correct is True
    assert evaluation.arguments_correct is True
    assert evaluation.vehicle_executed is False

    assert result["evidence"]["evidence_status"] == "SAVED"
