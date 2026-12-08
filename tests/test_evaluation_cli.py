"""
SDV Agentic AI
Phase 2 - Step 2.4B-4M

Evaluation CLI Safety Tests

No NVIDIA API calls.
No vehicle execution.
"""

import sys

import pytest

from eval import run_evaluation


def test_dry_run_does_not_call_pipeline(monkeypatch):
    """Dry-run mode must never invoke live evaluation."""

    def forbidden_pipeline(**kwargs):
        raise AssertionError(
            "Live evaluation was called during dry run."
        )

    monkeypatch.setattr(
        run_evaluation,
        "evaluate_and_persist",
        forbidden_pipeline,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run_evaluation",
            "--model",
            "bolt",
            "--pilot",
            "--dry-run",
        ],
    )

    run_evaluation.main()


def test_live_runner_uses_six_pilot_cases(monkeypatch):
    """Live mode must select exactly six pilot cases."""

    calls = []

    def mock_pipeline(case, model, output_root=None):
        calls.append(case["case_id"])

        from eval.result_schema import EvaluationResult

        return {
            "evaluation": EvaluationResult(
                case_id=case["case_id"],
                model=model,
                expected_behavior=case["expected_behavior"],
                api_status="SUCCESS",
                vehicle_executed=False,
            ),
            "evidence": {
                "evidence_status": "SAVED",
                "evidence_path": "/tmp/mock.json",
                "error_type": None,
            },
        }

    monkeypatch.setattr(
        run_evaluation,
        "evaluate_and_persist",
        mock_pipeline,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run_evaluation",
            "--model",
            "bolt",
            "--pilot",
            "--live",
        ],
    )

    run_evaluation.main()

    assert calls == list(
        run_evaluation.PILOT_CASE_IDS
    )


@pytest.mark.parametrize(
    "arguments",
    [
        ["--model", "bolt", "--pilot", "--dry-run", "--live"],
        ["--model", "unsupported", "--pilot", "--dry-run"],
        ["--model", "bolt", "--pilot", "--limit", "5", "--dry-run"],
    ],
)
def test_invalid_cli_arguments(monkeypatch, arguments):
    """Invalid CLI combinations must be rejected."""

    monkeypatch.setattr(
        sys,
        "argv",
        ["run_evaluation"] + arguments,
    )

    with pytest.raises(SystemExit):
        run_evaluation.main()
