"""
SDV Agentic AI
Phase 1 - Step 1.3A

FastAPI Vehicle Service

Development-only API for the simulated vehicle.

IMPORTANT:
- No real vehicle hardware is connected.
- The independent policy engine is not implemented yet.
- Bind to localhost only.
- State-changing endpoints must not be exposed externally.
"""

from fastapi import FastAPI, HTTPException

from vehicle_twin.vehicle_state import VehicleState

from vehicle_api.schemas import (
    GetVehicleStatusRequest,
    GetClimateStateRequest,
    SetCabinTemperatureRequest,
    GetDiagnosticSummaryRequest,
    RequestNavigationDestination,
)


app = FastAPI(
    title="SDV Agentic AI Vehicle Service",
    description=(
        "Development API for the simulated SDV. "
        "Policy-controlled execution will be added in Phase 1.4."
    ),
    version="0.1.0",
)

# In-memory simulated vehicle.
# State resets when the server restarts.
vehicle = VehicleState()


@app.get("/health")
def health():
    """Check whether the API is running."""
    return {
        "status": "ok",
        "service": "sdv-vehicle-api",
        "simulation": True,
    }


@app.post("/vehicle/status")
def get_vehicle_status(request: GetVehicleStatusRequest):
    """Return only the requested vehicle telemetry fields."""

    state = vehicle.get_status()

    return {
        field.value: state[field.value]
        for field in request.fields
    }


@app.post("/vehicle/climate")
def get_climate_state(request: GetClimateStateRequest):
    """Return climate information for the supported front zone."""

    return vehicle.get_climate_state()


@app.post("/vehicle/climate/temperature")
def set_cabin_temperature(request: SetCabinTemperatureRequest):
    """Update the simulated HVAC target setpoint."""

    try:
        return vehicle.set_cabin_temperature(
            request.target_celsius
        )
    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error


@app.post("/vehicle/diagnostics")
def get_diagnostic_summary(request: GetDiagnosticSummaryRequest):
    """Return simulated diagnostic alerts."""

    result = vehicle.get_diagnostic_alerts()

    if request.alert_id is None:
        return result

    matching_alerts = [
        alert
        for alert in result["alerts"]
        if alert == request.alert_id
    ]

    return {
        "alert_count": len(matching_alerts),
        "alerts": matching_alerts,
    }


@app.post("/vehicle/navigation/request")
def request_navigation_destination(
    request: RequestNavigationDestination
):
    """Store a navigation request without activating a route."""

    try:
        return vehicle.request_navigation(
            request.destination
        )
    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error
