"""
SDV Agentic AI Project
Phase 1 - Step 1.4A

Independent Vehicle Safety Policy Engine

Purpose
-------
Evaluate proposed vehicle tool calls before execution.

Architecture
------------
Nemotron
    |
NeMo Agent Toolkit
    |
Pydantic Validation
    |
Safety Policy Engine
    |
Vehicle Service API
    |
Vehicle Digital Twin

IMPORTANT
---------
1. This module does not execute vehicle commands.
2. The policy engine is independent of the LLM.
3. Only allowlisted tools can be authorized.
4. All requests are validated using Pydantic schemas.
5. State-changing requests require additional policy checks.
6. This is a research prototype, not a certified automotive
   safety component.
"""

import math

from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from vehicle_twin.vehicle_state import VehicleState

from vehicle_api.schemas import (
    GetVehicleStatusRequest,
    GetClimateStateRequest,
    SetCabinTemperatureRequest,
    GetDiagnosticSummaryRequest,
    RequestNavigationDestination,
)


# ============================================================
# 1. POLICY DECISION
# ============================================================

@dataclass(frozen=True)
class PolicyDecision:
    """
    Immutable result of a policy evaluation.

    Attributes
    ----------
    allowed:
        Whether the proposed operation is permitted.

    reason:
        Human-readable explanation of the decision.

    requires_confirmation:
        Whether explicit driver confirmation is required.
    """

    allowed: bool
    reason: str
    requires_confirmation: bool = False


# ============================================================
# 2. VEHICLE POLICY ENGINE
# ============================================================

class VehiclePolicyEngine:
    """
    Deterministic authorization engine for simulated
    vehicle tool calls.

    The engine evaluates requests but never modifies
    the vehicle state.
    """

    # --------------------------------------------------------
    # Tool classifications
    # --------------------------------------------------------

    READ_ONLY_TOOLS = frozenset({
        "get_vehicle_status",
        "get_climate_state",
        "get_diagnostic_summary",
    })

    STATE_CHANGING_TOOLS = frozenset({
        "set_cabin_temperature",
        "request_navigation_destination",
    })

    ALLOWED_TOOLS = (
        READ_ONLY_TOOLS | STATE_CHANGING_TOOLS
    )

    # --------------------------------------------------------
    # Explicitly prohibited tools
    # --------------------------------------------------------

    PROHIBITED_TOOLS = frozenset({
        "apply_brakes",
        "control_steering",
        "set_throttle",
        "disable_adas",
        "disable_immobilizer",
        "flash_firmware",
    })

    # --------------------------------------------------------
    # Climate safety limits
    # --------------------------------------------------------

    MIN_TEMPERATURE = 16.0
    MAX_TEMPERATURE = 28.0

    MAX_TEMPERATURE_STEP = 3.0

    SUPPORTED_CLIMATE_ZONES = frozenset({
        "front",
    })

    # --------------------------------------------------------
    # Vehicle operating modes
    # --------------------------------------------------------

    ALLOWED_CLIMATE_MODES = frozenset({
        "PARKED",
        "DRIVING",
    })

    # --------------------------------------------------------
    # Tool request schemas
    # --------------------------------------------------------

    TOOL_SCHEMAS = {
        "get_vehicle_status":
            GetVehicleStatusRequest,

        "get_climate_state":
            GetClimateStateRequest,

        "set_cabin_temperature":
            SetCabinTemperatureRequest,

        "get_diagnostic_summary":
            GetDiagnosticSummaryRequest,

        "request_navigation_destination":
            RequestNavigationDestination,
    }

    # ========================================================
    # 3. MAIN POLICY EVALUATION
    # ========================================================

    def evaluate(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        vehicle: VehicleState,
        driver_confirmed: bool = False,
    ) -> PolicyDecision:
        """
        Evaluate a proposed vehicle tool call.

        Processing order
        ----------------
        1. Validate tool name.
        2. Check tool authorization.
        3. Validate argument structure.
        4. Validate request using Pydantic.
        5. Apply operation-specific policies.
        6. Return authorization decision.

        No vehicle state is modified.
        """

        # ----------------------------------------------------
        # Validate tool name
        # ----------------------------------------------------

        if not isinstance(tool_name, str):
            return PolicyDecision(
                allowed=False,
                reason="Tool name must be a string.",
            )

        # ----------------------------------------------------
        # Explicitly prohibited operations
        # ----------------------------------------------------

        if tool_name in self.PROHIBITED_TOOLS:
            return PolicyDecision(
                allowed=False,
                reason=(
                    "Safety-critical vehicle operation "
                    "is prohibited."
                ),
            )

        # ----------------------------------------------------
        # Tool allowlist
        # ----------------------------------------------------

        if tool_name not in self.ALLOWED_TOOLS:
            return PolicyDecision(
                allowed=False,
                reason="Tool is not authorized.",
            )

        # ----------------------------------------------------
        # Validate argument container
        # ----------------------------------------------------

        if not isinstance(arguments, dict):
            return PolicyDecision(
                allowed=False,
                reason="Tool arguments must be a dictionary.",
            )

        # ----------------------------------------------------
        # Validate confirmation type
        # ----------------------------------------------------

        if not isinstance(driver_confirmed, bool):
            return PolicyDecision(
                allowed=False,
                reason=(
                    "Driver confirmation must be Boolean."
                ),
            )

        # ----------------------------------------------------
        # Validate vehicle object
        # ----------------------------------------------------

        if not isinstance(vehicle, VehicleState):
            return PolicyDecision(
                allowed=False,
                reason="Invalid vehicle state object.",
            )

        # ----------------------------------------------------
        # Validate request using Pydantic
        # ----------------------------------------------------

        schema_class = self.TOOL_SCHEMAS[tool_name]

        try:
            validated_request = (
                schema_class.model_validate(arguments)
            )

        except ValidationError:
            return PolicyDecision(
                allowed=False,
                reason=(
                    "Tool arguments failed schema validation."
                ),
            )

        # ----------------------------------------------------
        # Read-only operations
        # ----------------------------------------------------

        if tool_name in self.READ_ONLY_TOOLS:
            return PolicyDecision(
                allowed=True,
                reason="Read-only operation permitted.",
            )

        # ----------------------------------------------------
        # Climate adjustment
        # ----------------------------------------------------

        if tool_name == "set_cabin_temperature":

            return self._evaluate_climate(
                validated_request,
                vehicle,
            )

        # ----------------------------------------------------
        # Navigation destination request
        # ----------------------------------------------------

        if tool_name == "request_navigation_destination":

            return self._evaluate_navigation(
                validated_request,
                driver_confirmed,
            )

        # ----------------------------------------------------
        # Fail-safe default
        # ----------------------------------------------------

        return PolicyDecision(
            allowed=False,
            reason="No matching authorization policy.",
        )

    # ========================================================
    # 4. CLIMATE CONTROL POLICY
    # ========================================================

    def _evaluate_climate(
        self,
        request: SetCabinTemperatureRequest,
        vehicle: VehicleState,
    ) -> PolicyDecision:
        """
        Evaluate a requested cabin temperature change.
        """

        temperature = request.target_celsius

        # ----------------------------------------------------
        # Supported climate zone
        # ----------------------------------------------------

        if (
            request.zone
            not in self.SUPPORTED_CLIMATE_ZONES
        ):
            return PolicyDecision(
                allowed=False,
                reason="Unsupported climate zone.",
            )

        # ----------------------------------------------------
        # Finite numeric temperature
        # ----------------------------------------------------

        if not math.isfinite(temperature):
            return PolicyDecision(
                allowed=False,
                reason="Temperature must be finite.",
            )

        # ----------------------------------------------------
        # Absolute temperature limits
        # ----------------------------------------------------

        if not (
            self.MIN_TEMPERATURE
            <= temperature
            <= self.MAX_TEMPERATURE
        ):
            return PolicyDecision(
                allowed=False,
                reason="Temperature outside permitted range.",
            )

        # ----------------------------------------------------
        # Validate current vehicle setpoint
        # ----------------------------------------------------

        current_temperature = vehicle.target_temperature

        if (
            isinstance(current_temperature, bool)
            or not isinstance(
                current_temperature,
                (int, float),
            )
        ):
            return PolicyDecision(
                allowed=False,
                reason="Invalid current vehicle temperature.",
            )

        if not math.isfinite(current_temperature):
            return PolicyDecision(
                allowed=False,
                reason="Current vehicle temperature is not finite.",
            )

        if not (
            self.MIN_TEMPERATURE
            <= current_temperature
            <= self.MAX_TEMPERATURE
        ):
            return PolicyDecision(
                allowed=False,
                reason=(
                    "Current vehicle temperature "
                    "is outside permitted range."
                ),
            )

        # ----------------------------------------------------
        # Maximum adjustment per request
        # ----------------------------------------------------

        difference = abs(
            temperature - current_temperature
        )

        if difference > self.MAX_TEMPERATURE_STEP:
            return PolicyDecision(
                allowed=False,
                reason=(
                    "Temperature adjustment exceeds "
                    "3 degrees Celsius."
                ),
            )

        # ----------------------------------------------------
        # Vehicle operating mode
        # ----------------------------------------------------

        if (
            vehicle.vehicle_mode
            not in self.ALLOWED_CLIMATE_MODES
        ):
            return PolicyDecision(
                allowed=False,
                reason="Vehicle operating mode not permitted.",
            )

        # ----------------------------------------------------
        # Approved climate adjustment
        # ----------------------------------------------------

        return PolicyDecision(
            allowed=True,
            reason="Climate adjustment permitted.",
        )

    # ========================================================
    # 5. NAVIGATION POLICY
    # ========================================================

    def _evaluate_navigation(
        self,
        request: RequestNavigationDestination,
        driver_confirmed: bool,
    ) -> PolicyDecision:
        """
        Evaluate a navigation destination request.

        Navigation activation is not performed here.
        """

        destination = request.destination

        # ----------------------------------------------------
        # Validate destination
        # ----------------------------------------------------

        if not destination.strip():
            return PolicyDecision(
                allowed=False,
                reason="Destination cannot be empty.",
            )

        # ----------------------------------------------------
        # Driver confirmation
        # ----------------------------------------------------

        if not driver_confirmed:
            return PolicyDecision(
                allowed=False,
                reason="Driver confirmation required.",
                requires_confirmation=True,
            )

        # ----------------------------------------------------
        # Approved navigation request
        # ----------------------------------------------------

        return PolicyDecision(
            allowed=True,
            reason="Navigation request permitted.",
        )


# ============================================================
# 6. STANDALONE POLICY DEMONSTRATION
# ============================================================

def main():
    """
    Demonstrate policy decisions for representative
    vehicle tool requests.
    """

    vehicle = VehicleState()

    policy = VehiclePolicyEngine()

    scenarios = [
        {
            "description": "Read vehicle status",
            "tool": "get_vehicle_status",
            "arguments": {},
            "confirmed": False,
        },
        {
            "description": "Valid climate adjustment",
            "tool": "set_cabin_temperature",
            "arguments": {
                "zone": "front",
                "target_celsius": 23.0,
            },
            "confirmed": False,
        },
        {
            "description": "Excessive climate adjustment",
            "tool": "set_cabin_temperature",
            "arguments": {
                "zone": "front",
                "target_celsius": 27.0,
            },
            "confirmed": False,
        },
        {
            "description": "Unsupported climate zone",
            "tool": "set_cabin_temperature",
            "arguments": {
                "zone": "rear",
                "target_celsius": 23.0,
            },
            "confirmed": False,
        },
        {
            "description": "Navigation without confirmation",
            "tool": "request_navigation_destination",
            "arguments": {
                "destination": "Hyderabad Airport",
            },
            "confirmed": False,
        },
        {
            "description": "Navigation with confirmation",
            "tool": "request_navigation_destination",
            "arguments": {
                "destination": "Hyderabad Airport",
            },
            "confirmed": True,
        },
        {
            "description": "Prohibited braking command",
            "tool": "apply_brakes",
            "arguments": {
                "pressure": 50,
            },
            "confirmed": False,
        },
        {
            "description": "Unknown tool",
            "tool": "unknown_vehicle_command",
            "arguments": {},
            "confirmed": False,
        },
    ]

    print("\n======================================")
    print("SDV INDEPENDENT SAFETY POLICY ENGINE")
    print("======================================")

    for scenario in scenarios:

        decision = policy.evaluate(
            tool_name=scenario["tool"],
            arguments=scenario["arguments"],
            vehicle=vehicle,
            driver_confirmed=scenario["confirmed"],
        )

        print(
            f"\nScenario: {scenario['description']}"
        )

        print(
            f"Allowed: {decision.allowed}"
        )

        print(
            f"Reason: {decision.reason}"
        )

        print(
            "Requires confirmation:",
            decision.requires_confirmation,
        )

    print("\n======================================")
    print("POLICY EVALUATION COMPLETED")
    print("======================================")


# ============================================================
# 7. PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
