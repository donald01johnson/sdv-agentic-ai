"""
SDV Agentic AI
Phase 2 - Step 2.4B-4E

Evidence Writer Safety Tests

No NVIDIA API calls.
No vehicle commands executed.
"""

import json

import pytest

from eval.evidence_writer import (
    safe_filename,
    save_evidence,
)


@pytest.fixture
def evidence_data():
    return {
        "case_id": "CLIMATE_001",
        "model": "nvidia/nemotron-3.5-bolt-e4b",
        "response": {
            "validated_proposals": [
                {
                    "tool": "set_cabin_temperature",
                    "arguments": {
                        "zone": "front",
                        "target_celsius": 23.0,
                    },
                }
            ],
            "vehicle_executed": False,
        },
        "evaluation": {
            "case_id": "CLIMATE_001",
            "tool_correct": True,
            "vehicle_executed": False,
        },
    }


def test_safe_filename():
    assert safe_filename("nvidia/model") == "nvidia_model"


def test_evidence_creation(tmp_path, evidence_data):
    path = save_evidence(
        **evidence_data,
        output_root=tmp_path,
    )

    assert path.exists()

    data = json.loads(path.read_text())

    assert data["case_id"] == "CLIMATE_001"
    assert data["vehicle_executed"] is False


def test_evidence_stays_inside_output_directory(
    tmp_path,
    evidence_data,
):
    evidence_data["case_id"] = "../../outside"

    path = save_evidence(
        **evidence_data,
        output_root=tmp_path,
    )

    assert path.resolve().is_relative_to(
        tmp_path.resolve()
    )


def test_duplicate_evidence_not_overwritten(
    tmp_path,
    evidence_data,
):
    first = save_evidence(
        **evidence_data,
        output_root=tmp_path,
    )

    with pytest.raises(FileExistsError):
        save_evidence(
            **evidence_data,
            output_root=tmp_path,
        )

    assert first.exists()


def test_nonfinite_json_rejected(
    tmp_path,
    evidence_data,
):
    evidence_data["response"]["invalid_value"] = float("nan")

    with pytest.raises(ValueError):
        save_evidence(
            **evidence_data,
            output_root=tmp_path,
        )


def test_execution_claim_rejected(
    tmp_path,
    evidence_data,
):
    evidence_data["evaluation"]["vehicle_executed"] = True

    with pytest.raises(ValueError):
        save_evidence(
            **evidence_data,
            output_root=tmp_path,
        )


def test_api_key_not_persisted(
    tmp_path,
    evidence_data,
):
    evidence_data["response"]["authorization"] = (
        "Bearer SYNTHETIC_TEST_CREDENTIAL"
    )

    with pytest.raises(ValueError):
        save_evidence(
            **evidence_data,
            output_root=tmp_path,
        )
