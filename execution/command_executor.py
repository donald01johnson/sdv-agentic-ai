"""
SDV Agentic AI Project
Phase 1 - Step 1.5B

Policy-Controlled Command Executor

Purpose:
Execute approved simulated vehicle commands,
verify resulting state, and write audit records.

IMPORTANT:
- Only simulated vehicle state is modified.
- This module does not control real vehicle hardware.
- All commands pass through Pydantic and policy checks.
"""

from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from vehicle_twin.vehicle_state import VehicleState

from vehicle_api.schemas import SetCabinTemperatureRequest

from policy.policy_engine import VehiclePolicyEngine

from audit.audit_logger import VehicleAuditLogger
from policy.rate_limiter import ClimateRateLimiter


@dataclass
class CommandResult:
    """Result of a vehicle command execution."""

    command_id: str
    success: bool
    execution_status: str
    verification_status: str
    message: str


class VehicleCommandExecutor:
    """Execute and verify policy-approved vehicle commands."""

    def __init__(
        self,
        vehicle: VehicleState,
        policy_engine: VehiclePolicyEngine,
        audit_logger: VehicleAuditLogger,
        rate_limiter: ClimateRateLimiter | None = None,
    ):
        self.vehicle = vehicle
        self.policy_engine = policy_engine
        self.audit_logger = audit_logger
        self.rate_limiter = (
            rate_limiter
            if rate_limiter is not None
            else ClimateRateLimiter(min_interval=2.0)
        )

    def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> CommandResult:
        """
        Execute a command under the shared rate-limiter lock.

        This serializes command execution for all executors
        sharing the same ClimateRateLimiter instance.
        """

        with self.rate_limiter.lock:
            return self._execute_locked(
                tool_name=tool_name,
                arguments=arguments,
            )


    def _execute_locked(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> CommandResult:

        command_id = (
            self.audit_logger.generate_command_id()
        )

        # --------------------------------------------------
        # Only climate control is supported in this phase.
        # --------------------------------------------------

        if tool_name != "set_cabin_temperature":

            return self._record_result(
                command_id=command_id,
                tool_name=tool_name,
                arguments=arguments,
                policy_allowed=False,
                policy_reason="Unsupported execution tool.",
                execution_status="DENIED",
                verification_status="NOT_APPLICABLE",
                success=False,
                message="Tool execution not supported.",
            )

        # --------------------------------------------------
        # Pydantic request validation
        # --------------------------------------------------

        try:
            request = (
                SetCabinTemperatureRequest.model_validate(
                    arguments
                )
            )

        except ValidationError:

            return self._record_result(
                command_id=command_id,
                tool_name=tool_name,
                arguments=arguments,
                policy_allowed=False,
                policy_reason="Schema validation failed.",
                execution_status="DENIED",
                verification_status="NOT_APPLICABLE",
                success=False,
                message="Invalid command arguments.",
            )

        # --------------------------------------------------
        # Independent policy evaluation
        # --------------------------------------------------

        decision = self.policy_engine.evaluate(
            tool_name=tool_name,
            arguments=request.model_dump(mode="json"),
            vehicle=self.vehicle,
        )

        if not decision.allowed:

            return self._record_result(
                command_id=command_id,
                tool_name=tool_name,
                arguments=request.model_dump(mode="json"),
                policy_allowed=False,
                policy_reason=decision.reason,
                execution_status="DENIED",
                verification_status="NOT_APPLICABLE",
                success=False,
                message="Command denied by safety policy.",
            )

        # --------------------------------------------------
        # Rate-limit approved climate commands
        # --------------------------------------------------

        allowed, retry_after = self.rate_limiter.check()

        if not allowed:
            return self._record_result(
                command_id=command_id,
                tool_name=tool_name,
                arguments=request.model_dump(mode="json"),
                policy_allowed=False,
                policy_reason="Climate command rate limit exceeded.",
                execution_status="DENIED",
                verification_status="NOT_APPLICABLE",
                success=False,
                message=(
                    f"Rate limit exceeded. "
                    f"Retry after {retry_after:.2f} seconds."
                ),
                details={
                    "retry_after_seconds": retry_after,
                },
            )

        # --------------------------------------------------
        # Capture state before execution
        # --------------------------------------------------

        previous_target = (
            self.vehicle.target_temperature
        )

        # --------------------------------------------------
        # Execute simulated command
        # --------------------------------------------------

        try:

            self.vehicle.set_cabin_temperature(
                request.target_celsius
            )

        except Exception as error:
            return self._record_result(
                command_id=command_id,
                tool_name=tool_name,
                arguments=request.model_dump(mode="json"),
                policy_allowed=True,
                policy_reason=decision.reason,
                execution_status="FAILED",
                verification_status="NOT_VERIFIED",
                success=False,
                message=(
                    "Vehicle command execution failed: "
                    f"{type(error).__name__}"
                ),
                details={
                    "failure_stage": "execution",
                    "error_type": type(error).__name__,
                },
            )

        # --------------------------------------------------
        # Verify state through readback
        # --------------------------------------------------

        try:
            climate_state = self.vehicle.get_climate_state()

            actual_target = climate_state[
                "target_temperature"
            ]

        except Exception as error:
            return self._record_result(
                command_id=command_id,
                tool_name=tool_name,
                arguments=request.model_dump(mode="json"),
                policy_allowed=True,
                policy_reason=decision.reason,
                execution_status="FAILED",
                verification_status="NOT_VERIFIED",
                success=False,
                message=(
                    "Vehicle state readback failed: "
                    f"{type(error).__name__}"
                ),
                details={
                    "failure_stage": "readback",
                    "error_type": type(error).__name__,
                },
            )


        verified = (
            actual_target == request.target_celsius
        )

        # --------------------------------------------------
        # Determine final execution outcome
        # --------------------------------------------------

        if verified:

            execution_status = "SUCCESS"
            verification_status = "VERIFIED"
            self.rate_limiter.record_success()

            message = (
                "Cabin temperature target updated "
                "and verified."
            )

        else:

            execution_status = "FAILED"
            verification_status = "NOT_VERIFIED"

            message = (
                "Command executed but state "
                "verification failed."
            )

        # --------------------------------------------------
        # Audit the result
        # --------------------------------------------------

        return self._record_result(
            command_id=command_id,
            tool_name=tool_name,
            arguments=request.model_dump(mode="json"),
            policy_allowed=True,
            policy_reason=decision.reason,
            execution_status=execution_status,
            verification_status=verification_status,
            success=verified,
            message=message,
            details={
                "previous_target": previous_target,
                "requested_target": request.target_celsius,
                "readback_target": actual_target,
            },
        )

    def _record_result(
        self,
        command_id: str,
        tool_name: str,
        arguments: dict[str, Any],
        policy_allowed: bool,
        policy_reason: str,
        execution_status: str,
        verification_status: str,
        success: bool,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> CommandResult:
        """Write an audit record and return the command result."""

        record = self.audit_logger.create_record(
            tool_name=tool_name,
            arguments=arguments,
            policy_allowed=policy_allowed,
            policy_reason=policy_reason,
            execution_status=execution_status,
            verification_status=verification_status,
            details=details or {},
        )

        # Ensure the audit record uses the same command ID.
        record.command_id = command_id

        # --------------------------------------------------
        # Persist the audit record
        # --------------------------------------------------

        try:
            self.audit_logger.write_record(record)

        except OSError as error:
            # Audit persistence failed.
            #
            # The vehicle command may already have executed.
            # Preserve the verification result instead of
            # incorrectly claiming that readback failed.

            return CommandResult(
                command_id=command_id,
                success=False,
                execution_status="AUDIT_FAILED",
                verification_status=verification_status,
                message=(
                    "Audit persistence failed. "
                    "Vehicle execution outcome: "
                    f"{execution_status}. "
                    "Error type: "
                    f"{type(error).__name__}."
                ),
            )

        # --------------------------------------------------
        # Return the normal command result
        # --------------------------------------------------

        return CommandResult(
            command_id=command_id,
            success=success,
            execution_status=execution_status,
            verification_status=verification_status,
            message=message,
        )


def main():
    """Demonstrate command execution and verification."""

    vehicle = VehicleState()

    policy = VehiclePolicyEngine()

    audit_logger = VehicleAuditLogger(
        "logs/command_execution_audit.jsonl"
    )

    executor = VehicleCommandExecutor(
        vehicle=vehicle,
        policy_engine=policy,
        audit_logger=audit_logger,
    )

    print("\n=== SDV COMMAND EXECUTION DEMO ===")

    # --------------------------------------------------
    # Scenario 1: Valid temperature adjustment
    # --------------------------------------------------

    print("\n1. Valid Temperature Adjustment")

    result = executor.execute(
        tool_name="set_cabin_temperature",
        arguments={
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    print(result)

    print(
        "Vehicle target:",
        vehicle.target_temperature,
    )

    # --------------------------------------------------
    # Scenario 2: Excessive temperature adjustment
    # --------------------------------------------------

    print("\n2. Excessive Temperature Adjustment")

    result = executor.execute(
        tool_name="set_cabin_temperature",
        arguments={
            "zone": "front",
            "target_celsius": 28.0,
        },
    )

    print(result)

    print(
        "Vehicle target:",
        vehicle.target_temperature,
    )

    # --------------------------------------------------
    # Scenario 3: Invalid temperature input
    # --------------------------------------------------

    print("\n3. Invalid Temperature Input")

    result = executor.execute(
        tool_name="set_cabin_temperature",
        arguments={
            "zone": "front",
            "target_celsius": "hot",
        },
    )

    print(result)

    # --------------------------------------------------
    # Audit summary
    # --------------------------------------------------

    print("\nTotal execution audit records:",
          len(audit_logger.read_records()))


if __name__ == "__main__":
    main()
