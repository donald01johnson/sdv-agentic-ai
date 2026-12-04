"""
SDV Agentic AI Project
Phase 1 - Vehicle Digital Twin
Step 1.1B - Vehicle State Operations

Purpose:
Simulate vehicle state and basic vehicle operations.

IMPORTANT:
- All vehicle values are simulated.
- No real vehicle hardware is controlled.
- Authorization will be implemented separately.
"""

import math

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class VehicleState:
    # --------------------------------------------------
    # Climate system
    # --------------------------------------------------

    cabin_temperature: float = 24.0
    target_temperature: float = 22.0
    hvac_enabled: bool = True

    # --------------------------------------------------
    # Battery system
    # --------------------------------------------------

    battery_soc: float = 75.0
    estimated_range_km: float = 280.0

    # --------------------------------------------------
    # Vehicle operating state
    # --------------------------------------------------

    vehicle_speed_kmh: float = 0.0
    vehicle_mode: str = "PARKED"

    # --------------------------------------------------
    # Diagnostics
    # --------------------------------------------------

    active_alerts: List[str] = field(
        default_factory=list
    )

    # --------------------------------------------------
    # Navigation
    # --------------------------------------------------

    current_destination: Optional[str] = None
    requested_destination: Optional[str] = None

    # --------------------------------------------------
    # Operation 1: Read complete vehicle status
    # --------------------------------------------------

    def get_status(self) -> dict:
        """Return a snapshot of the simulated vehicle state."""

        return {
            "cabin_temperature": self.cabin_temperature,
            "target_temperature": self.target_temperature,
            "hvac_enabled": self.hvac_enabled,
            "battery_soc": self.battery_soc,
            "estimated_range_km": self.estimated_range_km,
            "vehicle_speed_kmh": self.vehicle_speed_kmh,
            "vehicle_mode": self.vehicle_mode,
            "active_alerts": self.active_alerts.copy(),
            "current_destination": self.current_destination,
            "requested_destination": self.requested_destination,
        }

    # --------------------------------------------------
    # Operation 2: Read climate state
    # --------------------------------------------------

    def get_climate_state(self) -> dict:
        """Return current climate-control information."""

        return {
            "cabin_temperature": self.cabin_temperature,
            "target_temperature": self.target_temperature,
            "hvac_enabled": self.hvac_enabled,
        }

    # --------------------------------------------------
    # Operation 3: Adjust target cabin temperature
    # --------------------------------------------------

    def set_cabin_temperature(
        self,
        target_temperature: float
    ) -> dict:
        """
        Change the HVAC target temperature.

        This changes only the target setpoint.
        Actual cabin temperature remains unchanged.
        """

        # Reject Booleans and non-numeric values.
        if isinstance(target_temperature, bool) or not isinstance(
            target_temperature, (int, float)
        ):
            raise TypeError(
                "Target temperature must be a numeric value, not Boolean."
            )

        # Reject NaN and positive/negative infinity.
        if not math.isfinite(target_temperature):
            raise ValueError(
                "Target temperature must be a finite number."
            )

        # Enforce permitted temperature range.
        if not 16.0 <= target_temperature <= 28.0:
            raise ValueError(
                "Target temperature must be between "
                "16 and 28 degrees Celsius."
            )

        previous_temperature = self.target_temperature

        self.target_temperature = float(
            target_temperature
        )

        return {
            "success": True,
            "previous_target": previous_temperature,
            "new_target": self.target_temperature,
            "message": "Climate target updated successfully.",
        }

    # --------------------------------------------------
    # Operation 4: Retrieve diagnostic alerts
    # --------------------------------------------------

    def get_diagnostic_alerts(self) -> dict:
        """Return active diagnostic alerts."""

        return {
            "alert_count": len(self.active_alerts),
            "alerts": self.active_alerts.copy(),
        }

    # --------------------------------------------------
    # Operation 5: Request navigation destination
    # --------------------------------------------------

    def request_navigation(
        self,
        destination: str
    ) -> dict:
        """
        Store a requested navigation destination.

        This does not activate navigation.
        Driver confirmation will be added later.
        """

        if not isinstance(destination, str):
            raise TypeError(
                "Destination must be a string."
            )

        destination = destination.strip()

        if not destination:
            raise ValueError(
                "Destination cannot be empty."
            )

        self.requested_destination = destination

        return {
            "success": True,
            "requested_destination": destination,
            "navigation_active": False,
            "message": "Destination request stored.",
        }


# ------------------------------------------------------
# Standalone simulation test
# ------------------------------------------------------

if __name__ == "__main__":

    vehicle = VehicleState()

    print("\n=== SDV DIGITAL TWIN ===")

    print("\n1. Initial Vehicle Status")
    print(vehicle.get_status())

    print("\n2. Initial Climate State")
    print(vehicle.get_climate_state())

    print("\n3. Change Target Temperature to 23 C")
    result = vehicle.set_cabin_temperature(23.0)
    print(result)

    print("\n4. Climate State After Update")
    print(vehicle.get_climate_state())

    print("\n5. Diagnostic Alerts")
    print(vehicle.get_diagnostic_alerts())

    print("\n6. Navigation Request")
    result = vehicle.request_navigation(
        "Hyderabad Airport"
    )
    print(result)

    print("\n7. Final Vehicle Status")
    print(vehicle.get_status())
