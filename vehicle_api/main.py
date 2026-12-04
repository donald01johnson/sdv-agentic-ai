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
from policy.policy_engine import VehiclePolicyEngine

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
policy_engine = VehiclePolicyEngine()

def authorize_tool(
    tool_name: str,
    arguments: dict,
    driver_confirmed: bool = False,
):
    """
    Evaluate a vehicle tool request using the
    independent policy engine.

    Raises HTTP 403 when authorization is denied.

    IMPORTANT:
    driver_confirmed must never be populated
    directly from untrusted client input.
    """

    decision = policy_engine.evaluate(
        tool_name=tool_name,
        arguments=arguments,
        vehicle=vehicle,
        driver_confirmed=driver_confirmed,
    )

    if not decision.allowed:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "POLICY_DENIED",
                "reason": decision.reason,
                "requires_confirmation":
                    decision.requires_confirmation,
            },
        )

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

    authorize_tool(
        tool_name="get_vehicle_status",
        arguments=request.model_dump(mode="json"),
    )

    state = vehicle.get_status()

    return {
        field.value: state[field.value]
        for field in request.fields
    }


@app.post("/vehicle/climate")
def get_climate_state(request: GetClimateStateRequest):

    authorize_tool(
        tool_name="get_climate_state",
        arguments=request.model_dump(mode="json"),
    )

    return vehicle.get_climate_state()


@app.post("/vehicle/climate/temperature")
def set_cabin_temperature(request: SetCabinTemperatureRequest):

    authorize_tool(
        tool_name="set_cabin_temperature",
        arguments=request.model_dump(mode="json"),
    )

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
def get_diagnostic_summary(
    request: GetDiagnosticSummaryRequest
):

    authorize_tool(
        tool_name="get_diagnostic_summary",
        arguments=request.model_dump(mode="json"),
    )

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
    """
    Navigation requests require trusted driver confirmation.

    Until a trusted confirmation mechanism is implemented,
    the endpoint must deny execution.
    """

    authorize_tool(
        tool_name="request_navigation_destination",
        arguments=request.model_dump(mode="json"),
        driver_confirmed=False,
    )

    # This code is unreachable under the current policy,
    # but preserves the intended execution path.
    try:
        return vehicle.request_navigation(
            request.destination
        )

    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error
