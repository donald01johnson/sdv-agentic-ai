"""
SDV Agentic AI Project
Phase 1 - Step 1.5A

Vehicle Command Audit Logger

Purpose:
Record vehicle tool requests, policy decisions,
execution results, and verification outcomes.

Audit records are stored as JSON Lines (JSONL).

IMPORTANT:
- This module does not execute vehicle commands.
- It does not authorize requests.
- It records information supplied by the caller.
- This is a prototype audit mechanism.
"""

import json
import math
import uuid

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class AuditRecord:
    """Structured record of a vehicle tool operation."""

    command_id: str
    timestamp: str
    tool_name: str
    arguments: dict[str, Any]

    policy_allowed: bool
    policy_reason: str

    execution_status: str
    verification_status: str

    details: dict[str, Any] = field(default_factory=dict)


class VehicleAuditLogger:
    """Append structured vehicle-operation records to JSONL."""

    def __init__(
        self,
        log_path: str = "logs/vehicle_audit.jsonl",
    ):
        self.log_path = Path(log_path)

        self.log_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    @staticmethod
    def generate_command_id() -> str:
        """Generate a unique identifier for a command."""

        return str(uuid.uuid4())

    @staticmethod
    def current_timestamp() -> str:
        """Return the current UTC timestamp."""

        return datetime.now(
            timezone.utc
        ).isoformat()

    def create_record(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        policy_allowed: bool,
        policy_reason: str,
        execution_status: str,
        verification_status: str,
        details: dict[str, Any] | None = None,
    ) -> AuditRecord:
        """Construct an audit record."""

        return AuditRecord(
            command_id=self.generate_command_id(),
            timestamp=self.current_timestamp(),
            tool_name=tool_name,
            arguments=arguments.copy(),
            policy_allowed=policy_allowed,
            policy_reason=policy_reason,
            execution_status=execution_status,
            verification_status=verification_status,
            details=details or {},
        )

    @staticmethod
    def make_json_safe(value):
        """
        Convert audit data into JSON-compatible values.

        Non-finite numbers are represented as strings
        for logging purposes only.

        This function does not modify vehicle commands.
        """

        if isinstance(value, float):
            if math.isnan(value):
                return "NaN"

            if math.isinf(value):
                return (
                    "Infinity"
                    if value > 0
                    else "-Infinity"
                )

            return value

        if isinstance(value, dict):
            return {
                str(key): VehicleAuditLogger.make_json_safe(item)
                for key, item in value.items()
            }

        if isinstance(value, (list, tuple)):
            return [
                VehicleAuditLogger.make_json_safe(item)
                for item in value
            ]

        return value

    def write_record(
        self,
        record: AuditRecord,
    ) -> None:
        """
        Append one JSON-safe audit record.

        Invalid numeric values are preserved as
        descriptive strings rather than JSON numbers.
        """

        record_data = asdict(record)

        safe_record = self.make_json_safe(
            record_data
        )

        # Serialize before opening the file.
        # This prevents serialization failures from
        # leaving a partially written JSON line.
        serialized_record = json.dumps(
            safe_record,
            ensure_ascii=False,
            allow_nan=False,
        )

        with self.log_path.open(
            "a",
            encoding="utf-8",
        ) as log_file:

            log_file.write(
                serialized_record + "\n"
            )

    def read_records(self) -> list[dict]:
        """Read previously recorded audit events."""

        if not self.log_path.exists():
            return []

        records = []

        with self.log_path.open(
            "r",
            encoding="utf-8",
        ) as log_file:

            for line in log_file:

                if line.strip():
                    records.append(
                        json.loads(line)
                    )

        return records


def main():
    """Demonstrate audit logging."""

    logger = VehicleAuditLogger()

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
        details={
            "previous_target": 22.0,
            "new_target": 23.0,
        },
    )

    logger.write_record(record)

    print("\n=== SDV VEHICLE AUDIT LOGGER ===")

    print("Command ID:", record.command_id)
    print("Timestamp:", record.timestamp)
    print("Tool:", record.tool_name)
    print("Policy allowed:", record.policy_allowed)
    print("Execution:", record.execution_status)
    print("Verification:", record.verification_status)
    print("Audit file:", logger.log_path)

    print("\nTotal audit records:", len(logger.read_records()))


if __name__ == "__main__":
    main()
