"""
SDV Agentic AI
Phase 1 - Step 1.4C-3

API Policy Enforcement Tests

Purpose:
Verify that the FastAPI execution boundary enforces
the independent vehicle safety policy.

These tests use a simulated vehicle only.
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
    Isolate simulator state and audit logs
    for every policy enforcement test.
    """

    main.vehicle = VehicleState()
    monkeypatch.setattr(
        main,
        "climate_rate_limiter",
        ClimateRateLimiter(min_interval=2.0),
    )

    test_audit_logger = VehicleAuditLogger(
        str(tmp_path / "policy_test_audit.jsonl")
    )

    monkeypatch.setattr(
        main,
        "audit_logger",
        test_audit_logger,
    )

    with TestClient(main.app) as test_client:
        yield test_client



# ============================================================
# 1. READ-ONLY OPERATIONS
# ============================================================

def test_status_allowed(client):

    response = client.post(
        "/vehicle/status",
        json={"fields": ["battery_soc"]},
    )

    assert response.status_code == 200
    assert response.json()["battery_soc"] == 75.0


def test_climate_read_allowed(client):

    response = client.post(
        "/vehicle/climate",
        json={"zone": "front"},
    )

    assert response.status_code == 200


def test_diagnostics_allowed(client):

    response = client.post(
        "/vehicle/diagnostics",
        json={"alert_id": None},
    )

    assert response.status_code == 200


# ============================================================
# 2. CLIMATE POLICY ENFORCEMENT
# ============================================================

def test_permitted_temperature_change(client):

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    assert response.status_code == 200
    assert main.vehicle.target_temperature == 23.0


def test_excessive_temperature_change_denied(client):

    before = main.vehicle.target_temperature

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "front",
            "target_celsius": 27.0,
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"]["error"] == "POLICY_DENIED"

    assert main.vehicle.target_temperature == before


@pytest.mark.parametrize(
    "temperature",
    [15.0, 29.0, True, "hot", None],
)
def test_invalid_temperature_rejected(client, temperature):

    before = main.vehicle.target_temperature

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "front",
            "target_celsius": temperature,
        },
    )

    assert response.status_code == 422
    assert main.vehicle.target_temperature == before


@pytest.mark.parametrize(
    "mode",
    ["OFF", "SERVICE", "UNKNOWN"],
)
def test_invalid_vehicle_mode_denied(client, mode):

    main.vehicle.vehicle_mode = mode

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    assert response.status_code == 403
    assert main.vehicle.target_temperature == 22.0


def test_unsupported_climate_zone(client):

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "rear",
            "target_celsius": 23.0,
        },
    )

    assert response.status_code == 422
    assert main.vehicle.target_temperature == 22.0


def test_unexpected_safety_override(client):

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


# ============================================================
# 3. NAVIGATION CONFIRMATION
# ============================================================

def test_navigation_denied_without_confirmation(client):

    response = client.post(
        "/vehicle/navigation/request",
        json={
            "destination": "Hyderabad Airport"
        },
    )

    assert response.status_code == 403

    detail = response.json()["detail"]

    assert detail["error"] == "POLICY_DENIED"
    assert detail["requires_confirmation"] is True

    assert main.vehicle.requested_destination is None
    assert main.vehicle.current_destination is None


def test_untrusted_confirmation_field_rejected(client):

    response = client.post(
        "/vehicle/navigation/request",
        json={
            "destination": "Hyderabad Airport",
            "driver_confirmed": True,
        },
    )

    # The Pydantic schema rejects unexpected fields.
    assert response.status_code == 422

    assert main.vehicle.requested_destination is None


# ============================================================
# 4. STATE INTEGRITY
# ============================================================

def test_denied_request_preserves_vehicle_state(client):

    before = main.vehicle.get_status()

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "front",
            "target_celsius": 28.0,
        },
    )

    after = main.vehicle.get_status()

    assert response.status_code == 403
    assert before == after


def test_allowed_request_changes_only_target(client):

    before = main.vehicle.get_status()

    response = client.post(
        "/vehicle/climate/temperature",
        json={
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    after = main.vehicle.get_status()

    assert response.status_code == 200

    assert after["target_temperature"] == 23.0

    # Actual cabin temperature remains unchanged.
    assert (
        after["cabin_temperature"]
        == before["cabin_temperature"]
    )

    # Battery state remains unchanged.
    assert after["battery_soc"] == before["battery_soc"]
