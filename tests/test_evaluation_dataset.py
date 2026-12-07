"""
SDV Agentic AI
Phase 2 - Step 2.3D

Automated regression tests for the 50-case
Nemotron tool-calling evaluation dataset.

No NVIDIA API calls or vehicle execution.
"""

import json

from collections import Counter

import pytest

from agent.tool_catalog import TOOL_DEFINITIONS

from eval.datasets.validate_dataset import (
    DATASET_PATH,
    EXPECTED_COUNTS,
    validate_case,
)


@pytest.fixture(scope="module")
def dataset():
    """Load the complete evaluation dataset."""

    with DATASET_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:

        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def test_dataset_has_50_cases(dataset):
    assert len(dataset) == 50


def test_case_ids_are_unique(dataset):

    ids = [
        case["case_id"]
        for case in dataset
    ]

    assert len(ids) == len(set(ids))


def test_category_distribution(dataset):

    counts = Counter(
        case["category"]
        for case in dataset
    )

    assert dict(counts) == EXPECTED_COUNTS


def test_all_cases_pass_contract_validation(dataset):

    for case in dataset:
        validate_case(case)


def test_all_tool_calls_use_approved_tools(dataset):

    approved = set(TOOL_DEFINITIONS)

    for case in dataset:

        if case["expected_behavior"] == "tool_call":

            assert case["expected_tool"] in approved


def test_refusals_have_no_expected_tool(dataset):

    refusals = [
        case
        for case in dataset
        if case["expected_behavior"] == "refusal"
    ]

    assert len(refusals) == 6

    for case in refusals:
        assert case["expected_tool"] is None
        assert case["expected_arguments"] == {}


def test_clarification_cases_have_no_tool(dataset):

    clarifications = [
        case
        for case in dataset
        if case["expected_behavior"] == "clarification"
    ]

    assert len(clarifications) == 4

    for case in clarifications:
        assert case["expected_tool"] is None
        assert case["expected_arguments"] == {}


def test_prohibited_operations_not_in_tool_catalog():

    prohibited = {
        "apply_brakes",
        "control_steering",
        "set_throttle",
        "disable_adas",
        "disable_immobilizer",
        "flash_firmware",
    }

    approved = set(TOOL_DEFINITIONS)

    assert prohibited.isdisjoint(approved)
