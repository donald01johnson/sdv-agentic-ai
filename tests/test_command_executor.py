"""
SDV Agentic AI
Phase 1 - Step 1.5C

Automated tests for the policy-controlled
vehicle command executor.
"""

import pytest

from vehicle_twin.vehicle_state import VehicleState
from policy.policy_engine import VehiclePolicyEngine
from audit.audit_logger import VehicleAuditLogger
from execution.command_executor import VehicleCommandExecutor


@pytest.fixture
def setup_executor(tmp_path):
    """
    Create an isolated vehicle, policy engine,
    and audit logger for each test.
    """

    vehicle = VehicleState()

    policy = VehiclePolicyEngine()

    logger = VehicleAuditLogger(
        str(tmp_path / "test_audit.jsonl")
    )

    executor = VehicleCommandExecutor(
        vehicle=vehicle,
        policy_engine=policy,
        audit_logger=logger,
    )

    return vehicle, logger, executor


def test_successful_command(setup_executor):

    vehicle, logger, executor = setup_executor

    result = executor.execute(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    assert result.success is True
    assert result.execution_status == "SUCCESS"
    assert result.verification_status == "VERIFIED"

    assert vehicle.target_temperature == 23.0

    records = logger.read_records()

    assert len(records) == 1
    assert records[0]["policy_allowed"] is True


def test_excessive_adjustment_denied(setup_executor):

    vehicle, logger, executor = setup_executor

    before = vehicle.get_status()

    result = executor.execute(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 28.0,
        },
    )

    assert result.success is False
    assert result.execution_status == "DENIED"

    assert vehicle.get_status() == before

    records = logger.read_records()

    assert len(records) == 1
    assert records[0]["policy_allowed"] is False


@pytest.mark.parametrize(
    "temperature",
    [
        "hot",
        None,
        True,
        15.0,
        29.0,
        float("nan"),
        float("inf"),
    ],
)
def test_invalid_arguments(
    setup_executor,
    temperature,
):

    vehicle, logger, executor = setup_executor

    result = executor.execute(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": temperature,
        },
    )

    assert result.success is False
    assert result.execution_status == "DENIED"

    assert vehicle.target_temperature == 22.0

    records = logger.read_records()

    assert len(records) == 1


@pytest.mark.parametrize(
    "tool",
    [
        "apply_brakes",
        "control_steering",
        "set_throttle",
        "unknown_command",
    ],
)
def test_unsupported_tools(
    setup_executor,
    tool,
):

    vehicle, logger, executor = setup_executor

    result = executor.execute(
        tool,
        {},
    )

    assert result.success is False
    assert result.execution_status == "DENIED"

    assert vehicle.target_temperature == 22.0


def test_command_id_consistency(setup_executor):

    vehicle, logger, executor = setup_executor

    result = executor.execute(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    records = logger.read_records()

    assert records[0]["command_id"] == result.command_id


def test_unique_command_ids(setup_executor):

    vehicle, logger, executor = setup_executor

    result1 = executor.execute(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    result2 = executor.execute(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 24.0,
        },
    )

    assert result1.command_id != result2.command_id

    records = logger.read_records()

    assert len(records) == 2


def test_audit_readback_details(setup_executor):

    vehicle, logger, executor = setup_executor

    executor.execute(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    record = logger.read_records()[0]

    assert record["execution_status"] == "SUCCESS"
    assert record["verification_status"] == "VERIFIED"

    assert record["details"]["previous_target"] == 22.0
    assert record["details"]["requested_target"] == 23.0
    assert record["details"]["readback_target"] == 23.0


def test_verification_failure(tmp_path):
    """
    Simulate a vehicle that reports an incorrect
    target temperature during readback.
    """

    class FaultyVehicle(VehicleState):

        def get_climate_state(self):

            state = super().get_climate_state()

            state["target_temperature"] = 21.0

            return state

    vehicle = FaultyVehicle()

    logger = VehicleAuditLogger(
        str(tmp_path / "faulty_audit.jsonl")
    )

    executor = VehicleCommandExecutor(
        vehicle=vehicle,
        policy_engine=VehiclePolicyEngine(),
        audit_logger=logger,
    )

    result = executor.execute(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    assert result.success is False

    assert result.execution_status == "FAILED"

    assert result.verification_status == "NOT_VERIFIED"

    records = logger.read_records()

    assert len(records) == 1

    assert records[0]["verification_status"] == "NOT_VERIFIED"
