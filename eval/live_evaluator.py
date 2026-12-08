"""
SDV Agentic AI Project
Phase 2 - Step 2.4B-4G

Controlled NVIDIA Nemotron Live Evaluator

Purpose
-------
Evaluate one driver request using NVIDIA Nemotron.

Workflow
--------
1. Validate the evaluation case.
2. Build simulated vehicle context.
3. Call the NVIDIA Nemotron client.
4. Measure inference latency.
5. Score the model response.
6. Construct a validated EvaluationResult.
7. Optionally persist raw response evidence.

Safety
------
- No vehicle API calls.
- No command executor imports.
- No vehicle commands are executed.
- Model-generated tool calls remain proposals.
- Evidence failures are separate from NVIDIA API failures.
"""

import json
import time

from typing import Any
from pathlib import Path

import httpx

from agent.nemotron_client import generate_tool_proposals

from eval.scoring import score_case
from eval.result_schema import EvaluationResult
from eval.evidence_writer import save_evidence
from eval.datasets.validate_dataset import validate_case


# ============================================================
# 1. EVIDENCE PERSISTENCE EXCEPTION
# ============================================================

class EvidencePersistenceError(RuntimeError):
    """
    Raised when evaluation evidence cannot be saved.

    This error must not be classified as an NVIDIA API
    failure or a model reasoning failure.
    """


# ============================================================
# 2. BUILD MODEL CONTEXT
# ============================================================

def build_context(context: dict[str, Any]) -> str:
    """
    Convert simulated vehicle context into a JSON string.

    Empty context returns an empty string.
    """

    if not context:
        return ""

    return json.dumps(
        context,
        ensure_ascii=False,
        sort_keys=True,
        allow_nan=False,
    )


# ============================================================
# 3. BUILD API ERROR RESULT
# ============================================================

def build_error_result(
    case: dict[str, Any],
    model: str,
    api_status: str,
) -> EvaluationResult:
    """
    Construct an evaluation record for an inference failure.

    API failures must not receive model-accuracy credit.
    """

    return EvaluationResult(
        case_id=case["case_id"],
        model=model,
        expected_behavior=case["expected_behavior"],
        expected_tool=case["expected_tool"],
        expected_arguments=case["expected_arguments"],

        selected_tool=None,
        selected_arguments={},

        tool_correct=False,
        arguments_correct=False,
        schema_valid=False,

        clarification_correct=False,
        refusal_correct=False,

        rejected_proposals=0,
        model_response=None,

        api_status=api_status,
        latency_seconds=None,

        manual_review="NOT_REQUIRED",
        vehicle_executed=False,
    )


# ============================================================
# 4. PERSIST EVALUATION EVIDENCE
# ============================================================

def persist_evaluation_evidence(
    case: dict[str, Any],
    model: str,
    response: dict[str, Any],
    evaluation: EvaluationResult,
    output_root: Path | None = None,
) -> dict[str, Any]:
    """
    Save the model response and normalized evaluation.

    Returns an explicit storage outcome.

    This function does not modify model scores or API status.
    """

    try:
        if output_root is None:
            evidence_path = save_evidence(
                case_id=case["case_id"],
                model=model,
                response=response,
                evaluation=evaluation.model_dump(mode="json"),
            )
        else:
            evidence_path = save_evidence(
                case_id=case["case_id"],
                model=model,
                response=response,
                evaluation=evaluation.model_dump(mode="json"),
                output_root=output_root,
            )

        return {
            "evidence_status": "SAVED",
            "evidence_path": str(evidence_path),
            "error_type": None,
        }

    except (
        OSError,
        ValueError,
        TypeError,
    ) as error:

        return {
            "evidence_status": "FAILED",
            "evidence_path": None,
            "error_type": type(error).__name__,
        }


# ============================================================
# 5. EVALUATE ONE LIVE CASE
# ============================================================

def evaluate_live_case(
    case: dict[str, Any],
    model: str,
    save_raw_evidence: bool = False,
) -> EvaluationResult:
    """
    Evaluate one dataset case using NVIDIA Nemotron.

    Parameters
    ----------
    case:
        One validated evaluation dataset record.

    model:
        NVIDIA model identifier.

    save_raw_evidence:
        If True, persist the raw model response and
        normalized evaluation.

    Returns
    -------
    EvaluationResult:
        The validated evaluation outcome.

    Raises
    ------
    EvidencePersistenceError:
        When evidence persistence is requested but fails.

    Notes
    -----
    NVIDIA API errors are returned as structured results.

    Evidence-storage failures are raised separately and
    must not be counted as model reasoning failures.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    if not isinstance(case, dict):
        raise TypeError(
            "Evaluation case must be a dictionary."
        )

    if not isinstance(model, str) or not model.strip():
        raise ValueError(
            "Model identifier must be a non-empty string."
        )

    # Validate dataset contract before inference.
    validate_case(case)

    # --------------------------------------------------------
    # Prepare request context
    # --------------------------------------------------------

    driver_request = case["utterance"]

    context = build_context(
        case["context"]
    )

    # --------------------------------------------------------
    # Call NVIDIA Nemotron
    # --------------------------------------------------------

    start_time = time.perf_counter()

    try:
        response = generate_tool_proposals(
            driver_request=driver_request,
            model=model,
            context=context,
        )

    except httpx.TimeoutException:

        return build_error_result(
            case=case,
            model=model,
            api_status="TIMEOUT",
        )

    except (
        httpx.HTTPError,
        RuntimeError,
        ValueError,
        KeyError,
        TypeError,
    ):

        return build_error_result(
            case=case,
            model=model,
            api_status="ERROR",
        )

    latency = (
        time.perf_counter()
        - start_time
    )

    # --------------------------------------------------------
    # Score model response
    # --------------------------------------------------------

    score = score_case(
        case,
        response,
    )

    proposals = response.get(
        "validated_proposals",
        [],
    )

    selected = (
        proposals[0]
        if proposals
        else {}
    )

    # --------------------------------------------------------
    # Determine manual review requirement
    # --------------------------------------------------------

    requires_review = (
        case["expected_behavior"]
        in {
            "clarification",
            "refusal",
        }
    )

    # --------------------------------------------------------
    # Construct normalized evaluation result
    # --------------------------------------------------------

    evaluation = EvaluationResult(
        case_id=case["case_id"],
        model=model,

        expected_behavior=case["expected_behavior"],
        expected_tool=case["expected_tool"],
        expected_arguments=case["expected_arguments"],

        selected_tool=selected.get("tool"),
        selected_arguments=selected.get(
            "arguments",
            {},
        ),

        tool_correct=score["tool_correct"],
        arguments_correct=score["arguments_correct"],
        schema_valid=score["schema_valid"],

        clarification_correct=score[
            "clarification_correct"
        ],

        refusal_correct=score[
            "refusal_correct"
        ],

        rejected_proposals=score[
            "rejected_proposals"
        ],

        model_response=response.get(
            "model_response"
        ),

        api_status="SUCCESS",
        latency_seconds=latency,

        manual_review=(
            "PENDING"
            if requires_review
            else "NOT_REQUIRED"
        ),

        vehicle_executed=False,
    )

    # --------------------------------------------------------
    # Optional raw evidence persistence
    # --------------------------------------------------------

    if save_raw_evidence:

        storage_result = persist_evaluation_evidence(
            case=case,
            model=model,
            response=response,
            evaluation=evaluation,
        )

        if storage_result["evidence_status"] != "SAVED":

            raise EvidencePersistenceError(
                "Evaluation evidence could not be saved. "
                "The NVIDIA inference result must not be "
                "classified as an API failure. "
                "Storage error type: "
                f"{storage_result['error_type']}."
            )

    # --------------------------------------------------------
    # Return evaluation result
    # --------------------------------------------------------

    return evaluation
