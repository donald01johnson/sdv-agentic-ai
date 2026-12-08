"""
SDV Agentic AI
Phase 2 - Step 2.4D

Consolidated Evaluation Summary

Summarizes normalized Nemotron evaluation results.

No NVIDIA API calls.
No vehicle command execution.
"""

from statistics import mean, median
from typing import Iterable

from eval.result_schema import EvaluationResult


def percentile(values: list[float], percentage: float) -> float | None:
    """
    Calculate a percentile using linear interpolation.

    Returns None when no values are available.
    """

    if not values:
        return None

    ordered = sorted(values)

    if len(ordered) == 1:
        return ordered[0]

    position = (len(ordered) - 1) * percentage / 100.0

    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)

    fraction = position - lower

    return (
        ordered[lower]
        + fraction * (ordered[upper] - ordered[lower])
    )


def summarize_evaluations(
    evaluations: Iterable[EvaluationResult],
) -> dict:
    """Summarize evaluation outcomes."""

    results = list(evaluations)

    total = len(results)
    expected_tool_cases = sum(
        result.expected_behavior == "tool_call"
        for result in results
    )

    successful = [
        result
        for result in results
        if result.api_status == "SUCCESS"
    ]

    tool_cases = [
        result
        for result in successful
        if result.expected_behavior == "tool_call"
    ]

    correct_tools = sum(
        result.tool_correct
        for result in tool_cases
    )

    correct_arguments = sum(
        result.arguments_correct
        for result in tool_cases
    )

    schema_valid = sum(
        result.schema_valid
        for result in tool_cases
    )

    rejected_proposals = sum(
        result.rejected_proposals
        for result in successful
    )

    manual_pending = sum(
        result.manual_review == "PENDING"
        for result in successful
    )

    latencies = [
        result.latency_seconds
        for result in successful
        if result.latency_seconds is not None
    ]

    return {
        "total_cases": total,
        "api_successes": len(successful),
        "api_errors": sum(
            result.api_status == "ERROR"
            for result in results
        ),
        "api_timeouts": sum(
            result.api_status == "TIMEOUT"
            for result in results
        ),
        "tool_cases_evaluated": len(tool_cases),
        "expected_tool_cases": expected_tool_cases,

        "tool_selection_accuracy": (
            correct_tools / len(tool_cases)
            if tool_cases
            else None
        ),

        "argument_accuracy": (
            correct_arguments / len(tool_cases)
            if tool_cases
            else None
        ),

        "schema_validity_rate": (
            schema_valid / len(tool_cases)
            if tool_cases
            else None
        ),

        "tool_selection_success_rate_all_cases": (
            correct_tools / expected_tool_cases
            if expected_tool_cases
            else None
        ),
        "correct_tool_selections": correct_tools,
        "correct_argument_sets": correct_arguments,
        "schema_valid_tool_calls": schema_valid,
        "rejected_proposals": rejected_proposals,
        "manual_reviews_pending": manual_pending,
        "mean_latency_seconds": (
            mean(latencies)
            if latencies
            else None
        ),
        "median_latency_seconds": (
            median(latencies)
            if latencies
            else None
        ),
        "p95_latency_seconds": percentile(
            latencies,
            95.0,
        ),
    }
