"""
SDV Agentic AI
Phase 1 - Step 1.2B

Automated tests for vehicle tool request schemas.
"""

import pytest

from pydantic import ValidationError

from vehicle_api.schemas import (
    GetVehicleStatusRequest,
    GetClimateStateRequest,
    SetCabinTemperatureRequest,
    GetDiagnosticSummaryRequest,
    RequestNavigationDestination,
)


# --------------------------------------------------
# Vehicle status tests
# --------------------------------------------------

def test_default_vehicle_status_fields():

    request = GetVehicleStatusRequest()

    assert len(request.fields) == 6


def test_selected_vehicle_status_fields():

    request = GetVehicleStatusRequest(
        fields=["battery_soc", "estimated_range_km"]
    )

    result = request.model_dump(mode="json")

    assert result["fields"] == [
        "battery_soc",
        "estimated_range_km",
    ]


def test_invalid_vehicle_status_field():

    with pytest.raises(ValidationError):
        GetVehicleStatusRequest(
            fields=["engine_power"]
        )


def test_empty_vehicle_status_fields():

    with pytest.raises(ValidationError):
        GetVehicleStatusRequest(fields=[])


# --------------------------------------------------
# Climate state tests
# --------------------------------------------------

def test_valid_climate_zone():

    request = GetClimateStateRequest(zone="front")

    assert request.zone == "front"


def test_invalid_climate_zone():

    with pytest.raises(ValidationError):
        GetClimateStateRequest(zone="rear")


# --------------------------------------------------
# Temperature request tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "temperature",
    [16.0, 20.0, 23.0, 28.0],
)
def test_valid_temperature(temperature):

    request = SetCabinTemperatureRequest(
        zone="front",
        target_celsius=temperature,
    )

    assert request.target_celsius == temperature


@pytest.mark.parametrize(
    "temperature",
    [15.0, 28.1, -10.0, 100.0],
)
def test_invalid_temperature_range(temperature):

    with pytest.raises(ValidationError):
        SetCabinTemperatureRequest(
            target_celsius=temperature
        )


@pytest.mark.parametrize(
    "temperature",
    [
        True,
        False,
        "23",
        None,
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_invalid_temperature_type(temperature):

    with pytest.raises(ValidationError):
        SetCabinTemperatureRequest(
            target_celsius=temperature
        )


def test_unexpected_temperature_field():

    with pytest.raises(ValidationError):
        SetCabinTemperatureRequest(
            target_celsius=23.0,
            override_safety=True,
        )


# --------------------------------------------------
# Diagnostic request tests
# --------------------------------------------------

def test_default_diagnostic_request():

    request = GetDiagnosticSummaryRequest()

    assert request.alert_id is None


def test_valid_diagnostic_alert_id():

    request = GetDiagnosticSummaryRequest(
        alert_id="LOW_TIRE_PRESSURE"
    )

    assert request.alert_id == "LOW_TIRE_PRESSURE"


def test_empty_diagnostic_alert_id():

    with pytest.raises(ValidationError):
        GetDiagnosticSummaryRequest(
            alert_id="   "
        )


# --------------------------------------------------
# Navigation request tests
# --------------------------------------------------

def test_valid_navigation_destination():

    request = RequestNavigationDestination(
        destination="Hyderabad Airport"
    )

    assert request.destination == "Hyderabad Airport"


@pytest.mark.parametrize(
    "destination",
    ["", "   ", None, 123, [], {}],
)
def test_invalid_navigation_destination(destination):

    with pytest.raises(ValidationError):
        RequestNavigationDestination(
            destination=destination
        )


def test_navigation_destination_too_long():

    with pytest.raises(ValidationError):
        RequestNavigationDestination(
            destination="A" * 201
        )


# --------------------------------------------------
# JSON schema generation
# --------------------------------------------------

def test_temperature_json_schema():

    schema = SetCabinTemperatureRequest.model_json_schema()

    assert schema["properties"]["target_celsius"]["minimum"] == 16.0
    assert schema["properties"]["target_celsius"]["maximum"] == 28.0

    assert schema["additionalProperties"] is False


@pytest.mark.parametrize(
    "alert_id",
    [
        "None",
        "none",
        "NONE",
        "null",
        "NULL",
        "all",
        "ALL",
        " None ",
        " all ",
    ],
)
def test_diagnostic_placeholder_identifiers_rejected(alert_id):
    """
    Reserved placeholder strings must not be interpreted
    as actual diagnostic alert identifiers.
    """

    with pytest.raises(ValidationError):
        GetDiagnosticSummaryRequest(
            alert_id=alert_id
        )


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"alert_id": None},
        {"alert_id": "LOW_TIRE_PRESSURE"},
        {"alert_id": "BATTERY_SERVICE_REQUIRED"},
        {"alert_id": "MOTOR_TEMPERATURE_WARNING"},
        {"alert_id": "BRAKE_SYSTEM_WARNING"},
        {"alert_id": "CHARGING_SYSTEM_ALERT"},
    ],
)
def test_valid_diagnostic_identifiers(arguments):
    """
    Omitted, null, and all canonical diagnostic identifiers
    must remain supported.
    """

    request = GetDiagnosticSummaryRequest.model_validate(
        arguments
    )

    expected = arguments.get("alert_id")

    assert request.alert_id == expected


@pytest.mark.parametrize(
    "alert_id",
    [
        "low_tire_pressure",
        "low tire pressure",
        "motor temperature warning",
        "battery service warning",
        "brake system warning",
        "charging system alert",
        "UNKNOWN_ALERT",
    ],
)
def test_noncanonical_diagnostic_identifiers_rejected(alert_id):
    """
    Diagnostic identifiers must use the canonical values
    advertised by the vehicle-tool contract.
    """

    with pytest.raises(ValidationError):
        GetDiagnosticSummaryRequest(
            alert_id=alert_id
        )
