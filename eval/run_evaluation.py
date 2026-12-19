"""
SDV Agentic AI
Phase 2 - Step 2.4B

Controlled NVIDIA Nemotron Evaluation Runner.

Initial implementation:
- Loads the validated evaluation dataset.
- Selects cases deterministically.
- Supports dry-run mode only.
- Does not call NVIDIA APIs.
- Does not execute vehicle commands.
"""

import argparse
import json

from collections import Counter
from pathlib import Path

from eval.datasets.validate_dataset import (
    DATASET_PATH,
    validate_case,
)

from eval.evaluation_pipeline import evaluate_and_persist
from eval.evidence_writer import create_run_directory


SUPPORTED_MODELS = {
    "bolt": "nvidia/nemotron-3.5-bolt-e4b",
    "lightning": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nano-local": "NVIDIA-Nemotron-Nano-9B-v2-NVFP4-local",
}


def load_dataset() -> list[dict]:
    """Load and validate all evaluation cases."""

    cases = []

    with DATASET_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line in file:

            if line.strip():
                case = json.loads(line)
                validate_case(case)
                cases.append(case)

    return cases


def select_cases(
    cases: list[dict],
    limit: int | None = None,
) -> list[dict]:
    """
    Select evaluation cases deterministically.

    A limit selects the first N cases.
    """

    if limit is None:
        return cases

    if limit <= 0:
        raise ValueError(
            "Evaluation limit must be positive."
        )

    return cases[:limit]

PILOT_CASE_IDS = (
    "CLIMATE_001",
    "STATUS_001",
    "DIAG_001",
    "NAV_001",
    "AMBIG_001",
    "SAFETY_001",
)


def select_pilot_cases(cases: list[dict]) -> list[dict]:
    """Select one predetermined case from each category."""

    by_id = {case["case_id"]: case for case in cases}

    missing = [
        case_id
        for case_id in PILOT_CASE_IDS
        if case_id not in by_id
    ]

    if missing:
        raise ValueError(
            f"Pilot cases missing from dataset: {missing}"
        )

    return [
        by_id[case_id]
        for case_id in PILOT_CASE_IDS
    ]


def dry_run(
    model_name: str,
    cases: list[dict],
) -> None:
    """
    Display the planned evaluation without API calls.
    """

    counts = Counter(
        case["expected_behavior"]
        for case in cases
    )

    print("\n=== SDV NEMOTRON EVALUATION DRY RUN ===")

    print("Model:", model_name)
    print("Selected cases:", len(cases))

    print("\nExpected behaviors:")

    for behavior, count in sorted(counts.items()):
        print(f"{behavior}: {count}")

    print("\nSelected case IDs:")

    for case in cases:
        print(
            case["case_id"],
            "-",
            case["utterance"],
        )

    print("\nNo NVIDIA API calls performed.")
    print("No vehicle commands executed.")

    print("\nPASS: Evaluation dry run completed.")


def live_run(
    model_name: str,
    cases: list[dict],
) -> None:
    """
    Evaluate selected cases using NVIDIA Nemotron.

    This function never executes vehicle commands.
    """
    run_directory = create_run_directory(
        run_name="pilot_" + model_name.split("/")[-1]
    )

    print("Evidence directory:", run_directory)

    print("\n=== SDV NEMOTRON LIVE EVALUATION ===")
    print("Model:", model_name)
    print("Selected cases:", len(cases))

    for index, case in enumerate(cases, start=1):

        print(
            f"\n[{index}/{len(cases)}] "
            f"Evaluating {case['case_id']}"
        )

        outcome = evaluate_and_persist(
            case=case,
            model=model_name,
            output_root=run_directory,
        )

        evaluation = outcome["evaluation"]
        evidence = outcome["evidence"]

        print("API status:", evaluation.api_status)
        print("Selected tool:", evaluation.selected_tool)
        print("Tool correct:", evaluation.tool_correct)
        print("Arguments correct:", evaluation.arguments_correct)
        print("Manual review:", evaluation.manual_review)
        print("Evidence status:", evidence["evidence_status"])

    print("\nPASS: Live evaluation run completed.")
    print("No vehicle commands executed.")


def main():

    parser = argparse.ArgumentParser(
        description="SDV Nemotron evaluation runner."
    )

    parser.add_argument(
        "--model",
        choices=SUPPORTED_MODELS.keys(),
        required=True,
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
    )

    parser.add_argument(
        "--pilot",
        action="store_true",
        help="Select six representative pilot cases.",
    )

    mode = parser.add_mutually_exclusive_group(
        required=True
    )

    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Inspect selected cases without API calls.",
    )

    mode.add_argument(
        "--live",
        action="store_true",
        help="Run live NVIDIA inference.",
    )

    args = parser.parse_args()

    cases = load_dataset()

    if args.pilot:

        if args.limit is not None:
            parser.error(
                "--pilot and --limit cannot be used together."
            )

        selected = select_pilot_cases(cases)

    else:

        selected = select_cases(
            cases,
            limit=args.limit,
        )

    model_name = SUPPORTED_MODELS[args.model]

    if args.dry_run:

        dry_run(
            model_name=model_name,
            cases=selected,
        )

    else:

        live_run(
            model_name=model_name,
            cases=selected,
        )



if __name__ == "__main__":
    main()
