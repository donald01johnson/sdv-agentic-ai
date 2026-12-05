"""
SDV Agentic AI
Phase 1 - Step 1.5N

Audit Storage Failure Tests

Purpose:
Determine how the command executor behaves when
the audit storage system becomes unavailable.

All vehicle operations are simulated.
"""

from audit.audit_logger import VehicleAuditLogger
from execution.command_executor import VehicleCommandExecutor
from policy.policy_engine import VehiclePolicyEngine
from policy.rate_limiter import ClimateRateLimiter
from vehicle_twin.vehicle_state import VehicleState


class FailingAuditLogger(VehicleAuditLogger):
    """Simulate an audit storage failure."""

    def write_record(self, record):
        raise OSError("Simulated audit storage unavailable")


def test_audit_failure_is_handled(tmp_path):
    """
    An audit write failure must not escape as an
    unhandled exception.

    The command must not be reported as fully
    successful when audit persistence fails.
    """

    vehicle = VehicleState()

    logger = FailingAuditLogger(
        str(tmp_path / "unavailable_audit.jsonl")
    )

    executor = VehicleCommandExecutor(
        vehicle=vehicle,
        policy_engine=VehiclePolicyEngine(),
        audit_logger=logger,
        rate_limiter=ClimateRateLimiter(
            min_interval=2.0
        ),
    )

    result = executor.execute(
        tool_name="set_cabin_temperature",
        arguments={
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    assert result.success is False

    assert result.execution_status == "AUDIT_FAILED"

    assert result.verification_status == "VERIFIED"

    assert result.command_id
    assert "Audit persistence failed" in result.message

    # The command may already have executed before
    # audit persistence failed.
    assert vehicle.target_temperature == 23.0
