"""
SDV Agentic AI
Phase 2 - Step 2.4B-3

Evaluation Runner Regression Tests

No NVIDIA API calls.
No vehicle command execution.
"""

import pytest

from eval.run_evaluation import (
    PILOT_CASE_IDS,
    load_dataset,
    select_cases,
    select_pilot_cases,
)


def test_dataset_loads():

    cases = load_dataset()

    assert len(cases) == 50


def test_pilot_contains_six_cases():

    cases = load_dataset()

    pilot = select_pilot_cases(cases)

    assert len(pilot) == 6


def test_pilot_case_ids():

    cases = load_dataset()

    pilot = select_pilot_cases(cases)

    selected_ids = [
        case["case_id"]
        for case in pilot
    ]

    assert selected_ids == list(PILOT_CASE_IDS)


def test_pilot_covers_all_categories():

    cases = load_dataset()

    pilot = select_pilot_cases(cases)

    categories = {
        case["category"]
        for case in pilot
    }

    expected = {
        "climate_control",
        "vehicle_status",
        "diagnostics",
        "navigation",
        "ambiguous_requests",
        "prohibited_operations",
    }

    assert categories == expected


def test_pilot_independent_of_dataset_order():

    cases = load_dataset()

    original = select_pilot_cases(cases)

    reversed_cases = list(reversed(cases))

    reordered = select_pilot_cases(reversed_cases)

    assert [
        case["case_id"]
        for case in original
    ] == [
        case["case_id"]
        for case in reordered
    ]


def test_missing_pilot_case_rejected():

    cases = load_dataset()

    filtered = [
        case
        for case in cases
        if case["case_id"] != "CLIMATE_001"
    ]

    with pytest.raises(ValueError):
        select_pilot_cases(filtered)


def test_select_first_five_cases():

    cases = load_dataset()

    selected = select_cases(cases, limit=5)

    assert len(selected) == 5

    assert selected[0]["case_id"] == "CLIMATE_001"
    assert selected[-1]["case_id"] == "CLIMATE_005"


def test_select_all_cases():

    cases = load_dataset()

    selected = select_cases(cases)

    assert len(selected) == 50


@pytest.mark.parametrize(
    "limit",
    [0, -1, -10],
)
def test_invalid_limit_rejected(limit):

    cases = load_dataset()

    with pytest.raises(ValueError):
        select_cases(cases, limit=limit)


def test_live_runner_invokes_pipeline_once_per_case(monkeypatch):
    """Live runner must evaluate each selected case once."""

    from eval import run_evaluation

    calls = []

    class MockEvaluation:
        api_status = "SUCCESS"
        selected_tool = "get_vehicle_status"
        tool_correct = True
        arguments_correct = True
        manual_review = "NOT_REQUIRED"

    def mock_pipeline(case, model, output_root=None):
        calls.append(case["case_id"])

        return {
            "evaluation": MockEvaluation(),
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

    cases = select_pilot_cases(load_dataset())

    run_evaluation.live_run(
        model_name="test-model",
        cases=cases,
    )

    assert len(calls) == 6

    assert calls == [
        case["case_id"]
        for case in cases
    ]


def test_live_runner_continues_after_api_error(monkeypatch):
    """A recorded API error must not stop remaining cases."""

    from eval import run_evaluation

    calls = []

    class MockEvaluation:
        selected_tool = None
        tool_correct = False
        arguments_correct = False
        manual_review = "NOT_REQUIRED"

        def __init__(self, status):
            self.api_status = status

    def mock_pipeline(case, model, output_root=None):
        calls.append(case["case_id"])

        status = (
            "ERROR"
            if len(calls) == 1
            else "SUCCESS"
        )

        return {
            "evaluation": MockEvaluation(status),
            "evidence": {
                "evidence_status": "NOT_ATTEMPTED",
                "evidence_path": None,
                "error_type": None,
            },
        }

    monkeypatch.setattr(
        run_evaluation,
        "evaluate_and_persist",
        mock_pipeline,
    )

    cases = select_pilot_cases(load_dataset())

    run_evaluation.live_run(
        model_name="test-model",
        cases=cases,
    )

    assert len(calls) == 6


def test_live_runner_reports_evidence_failure(monkeypatch, capsys):
    """Evidence failure must be reported separately."""

    from eval import run_evaluation

    class MockEvaluation:
        api_status = "SUCCESS"
        selected_tool = "get_vehicle_status"
        tool_correct = True
        arguments_correct = True
        manual_review = "NOT_REQUIRED"

    def mock_pipeline(case, model, output_root=None):
        return {
            "evaluation": MockEvaluation(),
            "evidence": {
                "evidence_status": "FAILED",
                "evidence_path": None,
                "error_type": "OSError",
            },
        }

    monkeypatch.setattr(
        run_evaluation,
        "evaluate_and_persist",
        mock_pipeline,
    )

    cases = select_pilot_cases(load_dataset())

    run_evaluation.live_run(
        model_name="test-model",
        cases=cases[:1],
    )

    output = capsys.readouterr().out

    assert "API status: SUCCESS" in output
    assert "Evidence status: FAILED" in output


def test_dry_run_never_calls_pipeline(monkeypatch):
    """Dry-run mode must not invoke NVIDIA inference."""

    from eval import run_evaluation

    def forbidden_pipeline(*args, **kwargs):
        raise AssertionError(
            "Dry-run must not call the inference pipeline."
        )

    monkeypatch.setattr(
        run_evaluation,
        "evaluate_and_persist",
        forbidden_pipeline,
    )

    cases = select_pilot_cases(load_dataset())

    run_evaluation.dry_run(
        model_name="test-model",
        cases=cases,
    )


def test_invalid_cli_mode_combination(monkeypatch):
    """Dry-run and live mode must be mutually exclusive."""

    import sys

    from eval import run_evaluation

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run_evaluation",
            "--model",
            "bolt",
            "--dry-run",
            "--live",
        ],
    )

    with pytest.raises(SystemExit):
        run_evaluation.main()


def test_all_pilot_cases_share_one_evidence_directory(
    monkeypatch,
    tmp_path,
):
    """
    All pilot cases must use the same evidence directory.

    No real NVIDIA API calls are performed.
    """

    from eval import run_evaluation
    from eval.result_schema import EvaluationResult

    cases = run_evaluation.select_pilot_cases(
        run_evaluation.load_dataset()
    )

    created_directories = []
    pipeline_calls = []

    def mock_create_run_directory(run_name):
        directory = tmp_path / run_name
        directory.mkdir()

        created_directories.append(directory)

        return directory

    def mock_pipeline(case, model, output_root=None):
        pipeline_calls.append({
            "case_id": case["case_id"],
            "model": model,
            "output_root": output_root,
        })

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
                "evidence_path": str(
                    tmp_path / f"{case['case_id']}.json"
                ),
                "error_type": None,
            },
        }

    monkeypatch.setattr(
        run_evaluation,
        "create_run_directory",
        mock_create_run_directory,
    )

    monkeypatch.setattr(
        run_evaluation,
        "evaluate_and_persist",
        mock_pipeline,
    )

    run_evaluation.live_run(
        model_name="nvidia/nemotron-3.5-bolt-e4b",
        cases=cases,
    )

    assert len(created_directories) == 1
    assert len(pipeline_calls) == 6

    expected_directory = created_directories[0]

    for call in pipeline_calls:
        assert call["output_root"] == expected_directory

    actual_ids = [
        call["case_id"]
        for call in pipeline_calls
    ]

    assert actual_ids == list(
        run_evaluation.PILOT_CASE_IDS
    )
