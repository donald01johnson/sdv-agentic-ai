"""
SDV Agentic AI
Phase 1 - Step 1.5L

Command Executor Failure-Handling Tests.

These tests deliberately simulate vehicle failures.
"""

import pytest

from audit.audit_logger import VehicleAuditLogger
from execution.command_executor import VehicleCommandExecutor
from policy.policy_engine import VehiclePolicyEngine
from policy.rate_limiter import ClimateRateLimiter
from vehicle_twin.vehicle_state import VehicleState


class ExecutionFailureVehicle(VehicleState):
    """Simulate an unexpected HVAC execution failure."""

    def set_cabin_temperature(self, target_temperature):
        raise RuntimeError("Simulated HVAC controller failure")


class ReadbackFailureVehicle(VehicleState):
    """Simulate a vehicle telemetry readback failure."""

    def get_climate_state(self):
        raise RuntimeError("Simulated telemetry readback failure")


@pytest.mark.parametrize(
    "vehicle_class",
    [
        ExecutionFailureVehicle,
        ReadbackFailureVehicle,
    ],
)
def test_unexpected_vehicle_failure_is_recorded(
    tmp_path,
    vehicle_class,
):
    """
    Unexpected vehicle failures must produce
    a failed command result and audit record.
    """

    vehicle = vehicle_class()

    logger = VehicleAuditLogger(
        str(tmp_path / "failure_audit.jsonl")
    )

    executor = VehicleCommandExecutor(
        vehicle=vehicle,
        policy_engine=VehiclePolicyEngine(),
        audit_logger=logger,
        rate_limiter=ClimateRateLimiter(),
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
    assert records[0]["execution_status"] == "FAILED"
    assert records[0]["verification_status"] == "NOT_VERIFIED"
