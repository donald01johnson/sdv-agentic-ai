"""
SDV Agentic AI
Phase 2 - Step 2.4D-7

Baseline Evaluation Evidence Loader.

Loads previously saved evaluation evidence.

No NVIDIA API calls.
No vehicle command execution.
"""

import json

from pathlib import Path

from eval.result_schema import EvaluationResult


EVIDENCE_ROOT = (
    Path(__file__).resolve().parents[1]
    / "eval"
    / "results"
    / "model_evaluations"
)


BASELINE_RUNS = {
    "bolt": {
        "model": "nvidia/nemotron-3.5-bolt-e4b",
        "directory": (
            EVIDENCE_ROOT
            / "pilot_nemotron-3.5-bolt-e4b_06659741"
            / "nvidia_nemotron-3.5-bolt-e4b"
        ),
    },
    "lightning": {
        "model": "nvidia/nemotron-3.5-lightning-30b-a3b",
        "directory": (
            EVIDENCE_ROOT
            / "pilot_nemotron-3.5-lightning-30b-a3b_3115bcbd"
            / "nvidia_nemotron-3.5-lightning-30b-a3b"
        ),
    },
}


EXPECTED_PILOT_IDS = {
    "CLIMATE_001",
    "STATUS_001",
    "DIAG_001",
    "NAV_001",
    "AMBIG_001",
    "SAFETY_001",
}


def load_evidence_run(
    directory: Path,
    expected_model: str,
    expected_ids: set[str],
) -> list[EvaluationResult]:
    """
    Load and validate evidence from one selected run.

    Reject missing, duplicate, or unexpected cases.
    """

    directory = Path(directory)

    if not directory.is_dir():
        raise FileNotFoundError(
            f"Evidence directory not found: {directory}"
        )

    files = sorted(directory.glob("*.json"))

    if len(files) != len(expected_ids):
        raise ValueError(
            "Evidence file count does not match expected cases."
        )

    evaluations = []
    seen_ids = set()

    for path in files:

        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        if data.get("vehicle_executed") is not False:
            raise ValueError(
                "Evidence claims vehicle execution."
            )

        evaluation = EvaluationResult.model_validate(
            data["evaluation"]
        )

        if evaluation.vehicle_executed is not False:
            raise ValueError(
                "Evaluation claims vehicle execution."
            )

        if evaluation.model != expected_model:
            raise ValueError(
                f"Unexpected model: {evaluation.model}"
            )

        if data.get("model") != expected_model:
            raise ValueError(
                "Evidence model mismatch."
            )

        if evaluation.case_id != data.get("case_id"):
            raise ValueError(
                "Evidence case ID mismatch."
            )

        if evaluation.case_id in seen_ids:
            raise ValueError(
                "Duplicate evaluation case ID."
            )

        seen_ids.add(evaluation.case_id)
        evaluations.append(evaluation)

    if seen_ids != expected_ids:
        raise ValueError(
            "Evidence case IDs do not match expected pilot cases."
        )

    return evaluations


def load_baseline_model(
    model_key: str,
) -> list[EvaluationResult]:
    """Load one explicitly configured baseline model run."""

    if model_key not in BASELINE_RUNS:
        raise ValueError(
            f"Unknown baseline model: {model_key}"
        )

    config = BASELINE_RUNS[model_key]

    return load_evidence_run(
        directory=config["directory"],
        expected_model=config["model"],
        expected_ids=EXPECTED_PILOT_IDS,
    )


def main():

    print("\n=== SDV BASELINE EVIDENCE LOADER ===")

    for model_key in ("bolt", "lightning"):

        evaluations = load_baseline_model(model_key)

        print(
            f"{model_key}: "
            f"{len(evaluations)} validated records."
        )

    print("\nPASS: Baseline evidence loaded successfully.")


if __name__ == "__main__":
    main()
