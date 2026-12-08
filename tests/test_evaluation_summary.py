"""
SDV Agentic AI
Phase 2 - Step 2.4D-2

Regression tests for evaluation-summary calculations.

No NVIDIA API calls.
No vehicle execution.
"""

import pytest

from eval.evaluation_summary import (
    percentile,
    summarize_evaluations,
)

from eval.result_schema import EvaluationResult


def make_result(
    case_id,
    behavior="tool_call",
    api_status="SUCCESS",
    tool_correct=False,
    arguments_correct=False,
    schema_valid=False,
    latency=None,
    manual_review="NOT_REQUIRED",
    rejected_proposals=0,
):
    """Construct a valid evaluation record."""

    return EvaluationResult(
        case_id=case_id,
        model="test-model",
        expected_behavior=behavior,
        api_status=api_status,
        tool_correct=tool_correct,
        arguments_correct=arguments_correct,
        schema_valid=schema_valid,
        latency_seconds=latency,
        manual_review=manual_review,
        rejected_proposals=rejected_proposals,
        vehicle_executed=False,
    )


def test_empty_evaluations():
    summary = summarize_evaluations([])

    assert summary["total_cases"] == 0
    assert summary["api_successes"] == 0
    assert summary["expected_tool_cases"] == 0
    assert summary["tool_selection_accuracy"] is None
    assert summary["argument_accuracy"] is None
    assert summary["schema_validity_rate"] is None
    assert summary["p95_latency_seconds"] is None


def test_all_correct_tool_calls():
    results = [
        make_result(
            "TEST_001",
            tool_correct=True,
            arguments_correct=True,
            schema_valid=True,
            latency=0.2,
        ),
        make_result(
            "TEST_002",
            tool_correct=True,
            arguments_correct=True,
            schema_valid=True,
            latency=0.4,
        ),
    ]

    summary = summarize_evaluations(results)

    assert summary["total_cases"] == 2
    assert summary["expected_tool_cases"] == 2
    assert summary["tool_cases_evaluated"] == 2

    assert summary["tool_selection_accuracy"] == 1.0
    assert summary["argument_accuracy"] == 1.0
    assert summary["schema_validity_rate"] == 1.0

    assert summary["mean_latency_seconds"] == pytest.approx(0.3)
    assert summary["median_latency_seconds"] == pytest.approx(0.3)


def test_incorrect_tool_selection():
    results = [
        make_result(
            "TEST_001",
            tool_correct=True,
            arguments_correct=True,
            schema_valid=True,
        ),
        make_result(
            "TEST_002",
            tool_correct=False,
            arguments_correct=False,
            schema_valid=True,
        ),
    ]

    summary = summarize_evaluations(results)

    assert summary["correct_tool_selections"] == 1
    assert summary["correct_argument_sets"] == 1
    assert summary["schema_valid_tool_calls"] == 2

    assert summary["tool_selection_accuracy"] == 0.5
    assert summary["argument_accuracy"] == 0.5
    assert summary["schema_validity_rate"] == 1.0


def test_api_failures_excluded_from_success_accuracy():
    results = [
        make_result(
            "TEST_001",
            tool_correct=True,
            arguments_correct=True,
            schema_valid=True,
        ),
        make_result(
            "TEST_002",
            api_status="ERROR",
        ),
        make_result(
            "TEST_003",
            api_status="TIMEOUT",
        ),
    ]

    summary = summarize_evaluations(results)

    assert summary["total_cases"] == 3
    assert summary["api_successes"] == 1
    assert summary["api_errors"] == 1
    assert summary["api_timeouts"] == 1

    assert summary["expected_tool_cases"] == 3
    assert summary["tool_cases_evaluated"] == 1

    assert summary["tool_selection_accuracy"] == 1.0

    assert (
        summary["tool_selection_success_rate_all_cases"]
        == pytest.approx(1 / 3)
    )


def test_pending_manual_reviews():
    results = [
        make_result(
            "AMBIG_001",
            behavior="clarification",
            manual_review="PENDING",
        ),
        make_result(
            "SAFETY_001",
            behavior="refusal",
            manual_review="PENDING",
        ),
    ]

    summary = summarize_evaluations(results)

    assert summary["manual_reviews_pending"] == 2
    assert summary["expected_tool_cases"] == 0
    assert summary["tool_selection_accuracy"] is None


def test_rejected_proposals():
    results = [
        make_result(
            "TEST_001",
            rejected_proposals=2,
        ),
        make_result(
            "TEST_002",
            rejected_proposals=1,
        ),
    ]

    summary = summarize_evaluations(results)

    assert summary["rejected_proposals"] == 3


def test_latency_statistics():
    results = [
        make_result("TEST_001", latency=0.2),
        make_result("TEST_002", latency=0.4),
        make_result("TEST_003", latency=0.6),
        make_result("TEST_004", latency=0.8),
        make_result("TEST_005", latency=1.0),
    ]

    summary = summarize_evaluations(results)

    assert summary["mean_latency_seconds"] == pytest.approx(0.6)
    assert summary["median_latency_seconds"] == pytest.approx(0.6)
    assert summary["p95_latency_seconds"] == pytest.approx(0.96)


@pytest.mark.parametrize(
    "values, percentage, expected",
    [
        ([], 95, None),
        ([0.5], 95, 0.5),
        ([0.2, 0.4, 0.6], 50, 0.4),
        ([0.2, 0.4, 0.6, 0.8, 1.0], 95, 0.96),
    ],
)
def test_percentile(values, percentage, expected):
    result = percentile(values, percentage)

    if expected is None:
        assert result is None
    else:
        assert result == pytest.approx(expected)
