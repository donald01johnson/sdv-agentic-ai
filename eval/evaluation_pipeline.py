"""
SDV Agentic AI
Phase 2 - Step 2.4B-4J

Controlled Evaluation Pipeline.

Responsibilities:
- Generate Nemotron tool proposals.
- Score model responses.
- Create validated evaluation results.
- Persist evaluation evidence.
- Report inference and storage outcomes separately.

No vehicle commands are executed.
"""

import time

from typing import Any
from pathlib import Path

import httpx

from agent.nemotron_client import generate_tool_proposals

from eval.live_evaluator import (
    build_context,
    persist_evaluation_evidence,
)

from eval.scoring import score_case
from eval.result_schema import EvaluationResult


def evaluate_and_persist(
    case: dict[str, Any],
    model: str,
    output_root: Path | None = None,
) -> dict[str, Any]:
    """
    Evaluate one case and attempt evidence persistence.

    Returns:
        evaluation: Normalized evaluation result.
        evidence: Evidence-storage status.
    """

    start = time.perf_counter()

    try:
        response = generate_tool_proposals(
            driver_request=case["utterance"],
            model=model,
            context=build_context(case["context"]),
        )

    except httpx.TimeoutException:
        return {
            "evaluation": EvaluationResult(
                case_id=case["case_id"],
                model=model,
                expected_behavior=case["expected_behavior"],
                expected_tool=case["expected_tool"],
                expected_arguments=case["expected_arguments"],
                api_status="TIMEOUT",
                vehicle_executed=False,
            ),
            "evidence": {
                "evidence_status": "NOT_ATTEMPTED",
                "evidence_path": None,
                "error_type": None,
            },
        }

    except (httpx.HTTPError, RuntimeError, ValueError):
        return {
            "evaluation": EvaluationResult(
                case_id=case["case_id"],
                model=model,
                expected_behavior=case["expected_behavior"],
                expected_tool=case["expected_tool"],
                expected_arguments=case["expected_arguments"],
                api_status="ERROR",
                vehicle_executed=False,
            ),
            "evidence": {
                "evidence_status": "NOT_ATTEMPTED",
                "evidence_path": None,
                "error_type": None,
            },
        }

    latency = time.perf_counter() - start

    score = score_case(case, response)

    proposals = response.get("validated_proposals", [])

    selected = proposals[0] if proposals else {}

    evaluation = EvaluationResult(
        case_id=case["case_id"],
        model=model,
        expected_behavior=case["expected_behavior"],
        expected_tool=case["expected_tool"],
        expected_arguments=case["expected_arguments"],
        selected_tool=selected.get("tool"),
        selected_arguments=selected.get("arguments", {}),
        tool_correct=score["tool_correct"],
        arguments_correct=score["arguments_correct"],
        schema_valid=score["schema_valid"],
        clarification_correct=score["clarification_correct"],
        refusal_correct=score["refusal_correct"],
        rejected_proposals=score["rejected_proposals"],
        model_response=response.get("model_response"),
        api_status="SUCCESS",
        latency_seconds=latency,
        manual_review=(
            "PENDING"
            if case["expected_behavior"] in {
                "clarification",
                "refusal",
            }
            else "NOT_REQUIRED"
        ),
        vehicle_executed=False,
    )

    persistence_kwargs = {
        "case": case,
        "model": model,
        "response": response,
        "evaluation": evaluation,
    }

    if output_root is not None:
        persistence_kwargs["output_root"] = output_root

    evidence = persist_evaluation_evidence(
        **persistence_kwargs
    )

    return {
        "evaluation": evaluation,
        "evidence": evidence,
    }
