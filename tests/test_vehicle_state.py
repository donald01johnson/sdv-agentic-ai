"""
Automated unit tests for the SDV Vehicle Digital Twin.

Phase 1 - Step 1.1C
"""

import pytest

from vehicle_twin.vehicle_state import VehicleState


def test_default_vehicle_state():
    """Verify initial simulated vehicle values."""

    vehicle = VehicleState()
    status = vehicle.get_status()

    assert status["cabin_temperature"] == 24.0
    assert status["target_temperature"] == 22.0
    assert status["hvac_enabled"] is True

    assert status["battery_soc"] == 75.0
    assert status["estimated_range_km"] == 280.0

    assert status["vehicle_speed_kmh"] == 0.0
    assert status["vehicle_mode"] == "PARKED"

    assert status["active_alerts"] == []
    assert status["current_destination"] is None
    assert status["requested_destination"] is None


def test_climate_state():
    """Verify climate information retrieval."""

    vehicle = VehicleState()

    climate = vehicle.get_climate_state()

    assert climate == {
        "cabin_temperature": 24.0,
        "target_temperature": 22.0,
        "hvac_enabled": True,
    }


def test_valid_temperature_update():
    """Verify successful target temperature adjustment."""

    vehicle = VehicleState()

    result = vehicle.set_cabin_temperature(23.0)

    assert result["success"] is True
    assert result["previous_target"] == 22.0
    assert result["new_target"] == 23.0

    assert vehicle.target_temperature == 23.0

    # Target setpoint changes, actual cabin temperature does not.
    assert vehicle.cabin_temperature == 24.0


@pytest.mark.parametrize(
    "temperature",
    [16.0, 20.0, 28.0],
)
def test_valid_temperature_boundaries(temperature):
    """Verify valid temperature limits."""

    vehicle = VehicleState()

    vehicle.set_cabin_temperature(temperature)

    assert vehicle.target_temperature == temperature


@pytest.mark.parametrize(
    "temperature",
    [15.0, 28.1, -10.0, 100.0],
)
def test_invalid_temperature_range(temperature):
    """Verify rejection of out-of-range temperatures."""

    vehicle = VehicleState()

    with pytest.raises(ValueError):
        vehicle.set_cabin_temperature(temperature)

    assert vehicle.target_temperature == 22.0


@pytest.mark.parametrize(
    "temperature",
    ["hot", None, [], {}],
)
def test_invalid_temperature_type(temperature):
    """Verify rejection of non-numeric values."""

    vehicle = VehicleState()

    with pytest.raises(TypeError):
        vehicle.set_cabin_temperature(temperature)

    assert vehicle.target_temperature == 22.0


def test_diagnostic_alerts():
    """Verify diagnostic alert retrieval."""

    vehicle = VehicleState(
        active_alerts=[
            "LOW_TIRE_PRESSURE",
            "BATTERY_SERVICE_REQUIRED",
        ]
    )

    result = vehicle.get_diagnostic_alerts()

    assert result["alert_count"] == 2

    assert "LOW_TIRE_PRESSURE" in result["alerts"]
    assert "BATTERY_SERVICE_REQUIRED" in result["alerts"]


def test_navigation_request():
    """Verify destination storage without route activation."""

    vehicle = VehicleState()

    result = vehicle.request_navigation(
        "Hyderabad Airport"
    )

    assert result["success"] is True
    assert result["requested_destination"] == "Hyderabad Airport"
    assert result["navigation_active"] is False

    assert vehicle.requested_destination == "Hyderabad Airport"
    assert vehicle.current_destination is None


@pytest.mark.parametrize(
    "destination",
    ["", "   "],
)
def test_empty_navigation_destination(destination):
    """Verify rejection of empty destinations."""

    vehicle = VehicleState()

    with pytest.raises(ValueError):
        vehicle.request_navigation(destination)

    assert vehicle.requested_destination is None


@pytest.mark.parametrize(
    "destination",
    [None, 123, [], {}],
)
def test_invalid_navigation_type(destination):
    """Verify rejection of non-string destinations."""

    vehicle = VehicleState()

    with pytest.raises(TypeError):
        vehicle.request_navigation(destination)

    assert vehicle.requested_destination is None


def test_vehicle_instance_independence():
    """Verify separate vehicles do not share mutable state."""

    vehicle_a = VehicleState()
    vehicle_b = VehicleState()

    vehicle_a.set_cabin_temperature(25.0)
    vehicle_a.active_alerts.append("TEST_ALERT")

    assert vehicle_a.target_temperature == 25.0
    assert vehicle_b.target_temperature == 22.0

    assert vehicle_a.active_alerts == ["TEST_ALERT"]
    assert vehicle_b.active_alerts == []


def test_status_returns_alert_copy():
    """Verify returned status does not expose the internal alert list."""

    vehicle = VehicleState()

    status = vehicle.get_status()
    status["active_alerts"].append("INJECTED_ALERT")

    assert vehicle.active_alerts == []

@pytest.mark.parametrize(
    "temperature",
    [True, False],
)
def test_boolean_temperature_rejected(temperature):
    """Boolean values must not be accepted as temperatures."""

    vehicle = VehicleState()

    with pytest.raises(TypeError):
        vehicle.set_cabin_temperature(temperature)

    assert vehicle.target_temperature == 22.0

@pytest.mark.parametrize(
    "temperature",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_nonfinite_temperature_rejected(temperature):
    """NaN and infinity must never enter vehicle state."""

    vehicle = VehicleState()

    with pytest.raises(ValueError):
        vehicle.set_cabin_temperature(temperature)

    assert vehicle.target_temperature == 22.0
