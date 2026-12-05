"""
SDV Agentic AI
Phase 1 - Step 1.3B

FastAPI integration tests.

Tests run in memory using FastAPI TestClient.
No Uvicorn server is required.
"""

import pytest

from fastapi.testclient import TestClient

from vehicle_api import main
from vehicle_twin.vehicle_state import VehicleState
from audit.audit_logger import VehicleAuditLogger
from policy.rate_limiter import ClimateRateLimiter

@pytest.fixture
def client(tmp_path, monkeypatch):
    """
    Create an isolated vehicle and audit logger
    for each API integration test.

    No test records are written to runtime logs.
    """

    main.vehicle = VehicleState()
    monkeypatch.setattr(
        main,
        "climate_rate_limiter",
        ClimateRateLimiter(min_interval=2.0),
    )

    test_audit_logger = VehicleAuditLogger(
        str(tmp_path / "vehicle_api_test_audit.jsonl")
    )

    monkeypatch.setattr(
        main,
        "audit_logger",
        test_audit_logger,
    )

    with TestClient(main.app) as test_client:
        yield test_client


# --------------------------------------------------
# Health endpoint
# --------------------------------------------------

def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ok",
        "service": "sdv-vehicle-api",
        "simulation": True,
    }


# --------------------------------------------------
# Vehicle status
# --------------------------------------------------

def test_vehicle_status(client):

    response = client.post(
        "/vehicle/status",
        json={
            "fields": [
                "battery_soc",
                "estimated_range_km",
            ]
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "battery_soc": 75.0,
        "estimated_range_km": 280.0,
    }


def test_invalid_vehicle_status_field(client):

    response = client.post(
        "/vehicle/status",
        json={"fields": ["engine_power"]},
    )

    assert response.status_code == 422


# --------------------------------------------------
# Climate state
# --------------------------------------------------

def test_climate_state(client):

    response = client.post(
        "/vehicle/climate",
        json={"zone": "front"},
    )

    assert response.status_code == 200

    assert response.json() == {
        "cabin_temperature": 24.0,
        "target_temperature": 22.0,
        "hvac_enabled": True,
    }


def test_invalid_climate_zone(client):

    response = client.post(
        "/vehicle/climate",
        json={"zone": "rear"},
    )

    assert response.status_code == 422


# --------------------------------------------------
# Temperature adjustment
# --------------------------------------------------

def test_temperature_update(client):
    """
    Verify policy-controlled climate execution.

    The API must:
    1. Accept a permitted request.
    2. Return a command ID.
    3. Report successful execution.
    4. Report verified readback.
    5. Update the simulator's target temperature.
    """

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["success"] is True

    assert isinstance(result["command_id"], str)
    assert len(result["command_id"]) > 0

    assert result["execution_status"] == "SUCCESS"
    assert result["verification_status"] == "VERIFIED"

    # Verify the updated state through the API.
    readback = client.post(
        "/vehicle/climate",
        json={"zone": "front"},
    )

    assert readback.status_code == 200

    climate = readback.json()

    assert climate["target_temperature"] == 23.0

    # The simulated actual cabin temperature is unchanged.
    assert climate["cabin_temperature"] == 24.0

@pytest.mark.parametrize(
    "temperature",
    [15.0, 29.0, "hot", True, None],
)
def test_invalid_temperature(client, temperature):

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "front",
            "target_celsius": temperature,
        },
    )

    assert response.status_code == 422

    # Invalid requests must not change the vehicle state.
    assert main.vehicle.target_temperature == 22.0


def test_unexpected_temperature_field(client):

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "front",
            "target_celsius": 23.0,
            "override_safety": True,
        },
    )

    assert response.status_code == 422
    assert main.vehicle.target_temperature == 22.0


# --------------------------------------------------
# Diagnostics
# --------------------------------------------------

def test_diagnostic_summary_empty(client):

    response = client.post(
        "/vehicle/diagnostics",
        json={"alert_id": None},
    )

    assert response.status_code == 200

    assert response.json() == {
        "alert_count": 0,
        "alerts": [],
    }


def test_diagnostic_filter(client):

    main.vehicle.active_alerts = [
        "LOW_TIRE_PRESSURE",
        "BATTERY_SERVICE_REQUIRED",
    ]

    response = client.post(
        "/vehicle/diagnostics",
        json={"alert_id": "LOW_TIRE_PRESSURE"},
    )

    assert response.status_code == 200

    assert response.json() == {
        "alert_count": 1,
        "alerts": ["LOW_TIRE_PRESSURE"],
    }


# --------------------------------------------------
# Navigation
# --------------------------------------------------

def test_navigation_request(client):
    """
    Navigation requests must be denied until a trusted
    driver-confirmation mechanism is implemented.
    """

    response = client.post(
        "/vehicle/navigation/request",
        json={
            "destination": "Hyderabad Airport"
        },
    )

    assert response.status_code == 403

    result = response.json()

    assert result["detail"]["error"] == "POLICY_DENIED"
    assert result["detail"]["requires_confirmation"] is True

    # The denied request must not modify vehicle state.
    assert main.vehicle.requested_destination is None
    assert main.vehicle.current_destination is None


@pytest.mark.parametrize(
    "destination",
    ["", "   ", None, 123],
)
def test_invalid_navigation_request(client, destination):

    response = client.post(
        "/vehicle/navigation/request",
        json={
            "destination": destination
        },
    )

    assert response.status_code == 422

    assert main.vehicle.requested_destination is None
