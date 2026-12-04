"""
SDV Agentic AI
Phase 1 - Step 1.2A

Vehicle Tool Request Schemas

Purpose:
Validate structured requests before they reach
the vehicle service or safety policy engine.

These schemas do not execute vehicle commands.
"""

import math

from enum import Enum
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


# --------------------------------------------------
# Base schema configuration
# --------------------------------------------------

class VehicleToolRequest(BaseModel):
    """
    Reject unexpected fields in vehicle tool requests.
    """

    model_config = ConfigDict(
        extra="forbid"
    )


# --------------------------------------------------
# Supported vehicle fields
# --------------------------------------------------

class VehicleField(str, Enum):
    BATTERY_SOC = "battery_soc"
    ESTIMATED_RANGE_KM = "estimated_range_km"
    VEHICLE_SPEED_KMH = "vehicle_speed_kmh"
    VEHICLE_MODE = "vehicle_mode"
    CABIN_TEMPERATURE = "cabin_temperature"
    TARGET_TEMPERATURE = "target_temperature"


# --------------------------------------------------
# Tool 1: Get vehicle status
# --------------------------------------------------

class GetVehicleStatusRequest(VehicleToolRequest):

    fields: list[VehicleField] = Field(
        default_factory=lambda: list(VehicleField),
        min_length=1,
        description="Vehicle telemetry fields to retrieve.",
    )


# --------------------------------------------------
# Tool 2: Get climate state
# --------------------------------------------------

class GetClimateStateRequest(VehicleToolRequest):

    zone: Literal["front"] = Field(
        default="front",
        description="Supported cabin climate zone.",
    )


# --------------------------------------------------
# Tool 3: Set cabin temperature
# --------------------------------------------------

class SetCabinTemperatureRequest(VehicleToolRequest):

    zone: Literal["front"] = Field(
        default="front"
    )

    target_celsius: float = Field(
        ge=16.0,
        le=28.0,
        allow_inf_nan=False,
        description="Requested cabin temperature in Celsius.",
    )

    @field_validator("target_celsius", mode="before")
    @classmethod
    def validate_temperature(cls, value):

        if isinstance(value, bool):
            raise ValueError(
                "Boolean values are not valid temperatures."
            )

        if not isinstance(value, (int, float)):
            raise ValueError(
                "Temperature must be numeric."
            )

        if not math.isfinite(value):
            raise ValueError(
                "Temperature must be finite."
            )

        return value


# --------------------------------------------------
# Tool 4: Get diagnostic summary
# --------------------------------------------------

class GetDiagnosticSummaryRequest(VehicleToolRequest):

    alert_id: str | None = Field(
        default=None,
        max_length=64,
        description="Optional diagnostic alert identifier.",
    )

    @field_validator("alert_id")
    @classmethod
    def validate_alert_id(cls, value):

        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError(
                    "Alert identifier cannot be empty."
                )

        return value


# --------------------------------------------------
# Tool 5: Request navigation destination
# --------------------------------------------------

class RequestNavigationDestination(VehicleToolRequest):

    destination: str = Field(
        min_length=1,
        max_length=200,
        strict=True,
        description="Requested navigation destination.",
    )

    @field_validator("destination")
    @classmethod
    def validate_destination(cls, value):

        value = value.strip()

        if not value:
            raise ValueError(
                "Destination cannot be empty."
            )

        return value


# --------------------------------------------------
# Standalone schema demonstration
# --------------------------------------------------

if __name__ == "__main__":

    print("\n=== SDV VEHICLE TOOL SCHEMAS ===")

    climate_request = SetCabinTemperatureRequest(
        zone="front",
        target_celsius=23.0,
    )

    print("\n1. Valid Climate Request")
    print(climate_request.model_dump())

    status_request = GetVehicleStatusRequest(
        fields=[
            VehicleField.BATTERY_SOC,
            VehicleField.ESTIMATED_RANGE_KM,
        ]
    )

    print("\n2. Vehicle Status Request")
    print(status_request.model_dump())

    navigation_request = RequestNavigationDestination(
        destination="Hyderabad Airport"
    )

    print("\n3. Navigation Request")
    print(navigation_request.model_dump())

    print("\n4. JSON Schema for Climate Tool")
    print(
        SetCabinTemperatureRequest.model_json_schema()
    )
