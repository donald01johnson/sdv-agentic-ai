"""
SDV Agentic AI
Phase 2 - Step 2.4D-8

Automated Evidence Loader Tests.

No NVIDIA API calls.
No vehicle command execution.
"""

import json

import pytest

from eval.evidence_loader import (
    BASELINE_RUNS,
    EXPECTED_PILOT_IDS,
    load_evidence_run,
    load_baseline_model,
)


MODEL = "nvidia/nemotron-3.5-bolt-e4b"


def make_evidence(case_id, model=MODEL):
    """Create one valid synthetic evidence record."""

    return {
        "case_id": case_id,
        "model": model,
        "vehicle_executed": False,
        "evaluation": {
            "case_id": case_id,
            "model": model,
            "expected_behavior": "tool_call",
            "expected_tool": "get_vehicle_status",
            "expected_arguments": {
                "fields": ["battery_soc"],
            },
            "vehicle_executed": False,
        },
    }


def write_evidence(directory, case_id, data):
    """Write a synthetic evidence file."""

    path = directory / f"{case_id}.json"

    path.write_text(
        json.dumps(data),
        encoding="utf-8",
    )

    return path


@pytest.mark.parametrize(
    "model_key",
    ["bolt", "lightning"],
)
def test_baseline_model_loads_from_portable_fixture(
    tmp_path,
    monkeypatch,
    model_key,
):
    """
    Verify baseline loading without depending on
    locally generated NVIDIA inference evidence.

    This test works on both the development laptop
    and a clean GitHub Actions runner.
    """

    model = BASELINE_RUNS[model_key]["model"]

    run_directory = tmp_path / model_key
    run_directory.mkdir()

    # Create six synthetic evidence records.
    for case_id in sorted(EXPECTED_PILOT_IDS):
        write_evidence(
            run_directory,
            case_id,
            make_evidence(
                case_id,
                model=model,
            ),
        )

    # Redirect only this test's baseline directory.
    monkeypatch.setitem(
        BASELINE_RUNS[model_key],
        "directory",
        run_directory,
    )

    evaluations = load_baseline_model(model_key)

    assert len(evaluations) == 6

    actual_ids = {
        evaluation.case_id
        for evaluation in evaluations
    }

    assert actual_ids == EXPECTED_PILOT_IDS

    assert all(
        evaluation.model == model
        for evaluation in evaluations
    )

    assert all(
        evaluation.vehicle_executed is False
        for evaluation in evaluations
    )


def test_unknown_model_rejected():
    with pytest.raises(ValueError):
        load_baseline_model("unknown-model")


def test_missing_directory_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_evidence_run(
            tmp_path / "missing",
            MODEL,
            {"TEST_001"},
        )


def test_valid_synthetic_evidence(tmp_path):
    write_evidence(
        tmp_path,
        "TEST_001",
        make_evidence("TEST_001"),
    )

    evaluations = load_evidence_run(
        tmp_path,
        MODEL,
        {"TEST_001"},
    )

    assert len(evaluations) == 1
    assert evaluations[0].case_id == "TEST_001"


def test_missing_case_rejected(tmp_path):
    write_evidence(
        tmp_path,
        "TEST_001",
        make_evidence("TEST_001"),
    )

    with pytest.raises(ValueError):
        load_evidence_run(
            tmp_path,
            MODEL,
            {"TEST_001", "TEST_002"},
        )


def test_unexpected_case_rejected(tmp_path):
    write_evidence(
        tmp_path,
        "TEST_999",
        make_evidence("TEST_999"),
    )

    with pytest.raises(ValueError):
        load_evidence_run(
            tmp_path,
            MODEL,
            {"TEST_001"},
        )


def test_model_mismatch_rejected(tmp_path):
    write_evidence(
        tmp_path,
        "TEST_001",
        make_evidence(
            "TEST_001",
            model="wrong-model",
        ),
    )

    with pytest.raises(ValueError):
        load_evidence_run(
            tmp_path,
            MODEL,
            {"TEST_001"},
        )


def test_vehicle_execution_claim_rejected(tmp_path):
    evidence = make_evidence("TEST_001")

    evidence["vehicle_executed"] = True

    write_evidence(
        tmp_path,
        "TEST_001",
        evidence,
    )

    with pytest.raises(ValueError):
        load_evidence_run(
            tmp_path,
            MODEL,
            {"TEST_001"},
        )


def test_duplicate_case_id_rejected(tmp_path):
    evidence = make_evidence("TEST_001")

    write_evidence(
        tmp_path,
        "TEST_001",
        evidence,
    )

    (tmp_path / "DUPLICATE.json").write_text(
        json.dumps(evidence),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_evidence_run(
            tmp_path,
            MODEL,
            {"TEST_001"},
        )


def test_malformed_json_rejected(tmp_path):
    path = tmp_path / "TEST_001.json"

    path.write_text(
        "{invalid-json}",
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):
        load_evidence_run(
            tmp_path,
            MODEL,
            {"TEST_001"},
        )
