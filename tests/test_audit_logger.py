"""
SDV Agentic AI
Phase 1 - Step 1.5D

Audit Logger Regression Tests

Purpose:
Verify that audit records remain valid JSON,
including when rejected commands contain
non-finite numeric values.
"""

import json

import pytest

from audit.audit_logger import VehicleAuditLogger


@pytest.fixture
def logger(tmp_path):
    """Create an isolated audit logger."""

    return VehicleAuditLogger(
        str(tmp_path / "audit.jsonl")
    )


def test_audit_record_creation(logger):
    """Verify basic audit record creation."""

    record = logger.create_record(
        tool_name="set_cabin_temperature",
        arguments={
            "zone": "front",
            "target_celsius": 23.0,
        },
        policy_allowed=True,
        policy_reason="Climate adjustment permitted.",
        execution_status="SUCCESS",
        verification_status="VERIFIED",
    )

    assert record.command_id
    assert record.timestamp
    assert record.tool_name == "set_cabin_temperature"


def test_audit_record_write_and_read(logger):
    """Verify records can be persisted and retrieved."""

    record = logger.create_record(
        tool_name="set_cabin_temperature",
        arguments={"target_celsius": 23.0},
        policy_allowed=True,
        policy_reason="Allowed",
        execution_status="SUCCESS",
        verification_status="VERIFIED",
    )

    logger.write_record(record)

    records = logger.read_records()

    assert len(records) == 1
    assert records[0]["command_id"] == record.command_id


@pytest.mark.parametrize(
    "value, expected",
    [
        (float("nan"), "NaN"),
        (float("inf"), "Infinity"),
        (float("-inf"), "-Infinity"),
    ],
)
def test_nonfinite_values_are_json_safe(
    logger,
    value,
    expected,
):
    """Non-finite values must be serialized safely."""

    record = logger.create_record(
        tool_name="set_cabin_temperature",
        arguments={
            "target_celsius": value,
        },
        policy_allowed=False,
        policy_reason="Schema validation failed.",
        execution_status="DENIED",
        verification_status="NOT_APPLICABLE",
    )

    logger.write_record(record)

    records = logger.read_records()

    assert len(records) == 1

    assert (
        records[0]["arguments"]["target_celsius"]
        == expected
    )


def test_nested_nonfinite_values(logger):
    """Verify recursive sanitization."""

    record = logger.create_record(
        tool_name="test_tool",
        arguments={
            "nested": {
                "values": [
                    float("nan"),
                    float("inf"),
                    float("-inf"),
                ]
            }
        },
        policy_allowed=False,
        policy_reason="Invalid input.",
        execution_status="DENIED",
        verification_status="NOT_APPLICABLE",
    )

    logger.write_record(record)

    records = logger.read_records()

    values = records[0]["arguments"]["nested"]["values"]

    assert values == [
        "NaN",
        "Infinity",
        "-Infinity",
    ]


def test_multiple_audit_records(logger):
    """Verify append-only JSONL behavior."""

    for temperature in [22.0, 23.0, 24.0]:

        record = logger.create_record(
            tool_name="set_cabin_temperature",
            arguments={
                "target_celsius": temperature,
            },
            policy_allowed=True,
            policy_reason="Allowed",
            execution_status="SUCCESS",
            verification_status="VERIFIED",
        )

        logger.write_record(record)

    records = logger.read_records()

    assert len(records) == 3

    command_ids = {
        record["command_id"]
        for record in records
    }

    assert len(command_ids) == 3


def test_jsonl_file_contains_valid_json(logger):
    """Verify every audit line is valid JSON."""

    record = logger.create_record(
        tool_name="set_cabin_temperature",
        arguments={
            "target_celsius": float("nan"),
        },
        policy_allowed=False,
        policy_reason="Invalid input.",
        execution_status="DENIED",
        verification_status="NOT_APPLICABLE",
    )

    logger.write_record(record)

    with logger.log_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line in file:

            parsed = json.loads(line)

            assert isinstance(parsed, dict)
            assert "command_id" in parsed
