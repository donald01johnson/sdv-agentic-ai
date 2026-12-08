"""
SDV Agentic AI
Phase 2 - Step 2.4B-4M

Live Runner Integration Tests.

All inference and evidence operations are mocked.
No NVIDIA API calls or vehicle execution.
"""

from eval import run_evaluation
from eval.result_schema import EvaluationResult


def test_pilot_runner_calls_pipeline_once_per_case(monkeypatch):

    cases = run_evaluation.load_dataset()
    pilot = run_evaluation.select_pilot_cases(cases)

    calls = []

    def mock_evaluate_and_persist(
        case,
        model,
        output_root=None,
    ):

        calls.append({
            "case_id": case["case_id"],
            "model": model,
        })

        evaluation = EvaluationResult(
            case_id=case["case_id"],
            model=model,
            expected_behavior=case["expected_behavior"],
            expected_tool=case["expected_tool"],
            expected_arguments=case["expected_arguments"],
            api_status="SUCCESS",
            vehicle_executed=False,
        )

        return {
            "evaluation": evaluation,
            "evidence": {
                "evidence_status": "SAVED",
                "evidence_path": "/tmp/mock_evidence.json",
                "error_type": None,
            },
        }

    monkeypatch.setattr(
        run_evaluation,
        "evaluate_and_persist",
        mock_evaluate_and_persist,
    )

    model = "nvidia/nemotron-3.5-bolt-e4b"

    run_evaluation.live_run(
        model_name=model,
        cases=pilot,
    )

    assert len(calls) == 6

    assert [
        call["case_id"]
        for call in calls
    ] == list(run_evaluation.PILOT_CASE_IDS)

    assert all(
        call["model"] == model
        for call in calls
    )
