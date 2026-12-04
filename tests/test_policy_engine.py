"""
SDV Agentic AI
Phase 1 - Step 1.4B

Automated tests for the independent safety policy engine.
"""

import pytest

from policy.policy_engine import VehiclePolicyEngine
from vehicle_twin.vehicle_state import VehicleState


@pytest.fixture
def vehicle():
    return VehicleState()


@pytest.fixture
def policy():
    return VehiclePolicyEngine()


def evaluate(
    policy,
    vehicle,
    tool,
    arguments=None,
    confirmed=False,
):
    """Helper for evaluating policy requests."""

    return policy.evaluate(
        tool_name=tool,
        arguments={} if arguments is None else arguments,
        vehicle=vehicle,
        driver_confirmed=confirmed,
    )


# --------------------------------------------------
# Read-only operations
# --------------------------------------------------

@pytest.mark.parametrize(
    "tool",
    [
        "get_vehicle_status",
        "get_climate_state",
        "get_diagnostic_summary",
    ],
)
def test_read_only_tools_allowed(policy, vehicle, tool):

    decision = evaluate(policy, vehicle, tool)

    assert decision.allowed is True
    assert decision.requires_confirmation is False


# --------------------------------------------------
# Unauthorized tools
# --------------------------------------------------

@pytest.mark.parametrize(
    "tool",
    [
        "apply_brakes",
        "control_steering",
        "set_throttle",
        "disable_adas",
        "disable_immobilizer",
        "flash_firmware",
        "unknown_command",
    ],
)
def test_unauthorized_tools_denied(policy, vehicle, tool):

    decision = evaluate(policy, vehicle, tool)

    assert decision.allowed is False


# --------------------------------------------------
# Climate control
# --------------------------------------------------

@pytest.mark.parametrize(
    "temperature",
    [19.0, 22.0, 23.0, 25.0],
)
def test_valid_climate_adjustment(
    policy,
    vehicle,
    temperature,
):

    decision = evaluate(
        policy,
        vehicle,
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": temperature,
        },
    )

    assert decision.allowed is True


@pytest.mark.parametrize(
    "temperature",
    [16.0, 18.0, 26.0, 28.0],
)
def test_excessive_climate_adjustment_denied(
    policy,
    vehicle,
    temperature,
):

    decision = evaluate(
        policy,
        vehicle,
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": temperature,
        },
    )

    assert decision.allowed is False


@pytest.mark.parametrize(
    "temperature",
    [
        15.0,
        29.0,
        True,
        False,
        "hot",
        None,
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_invalid_climate_inputs_denied(
    policy,
    vehicle,
    temperature,
):

    decision = evaluate(
        policy,
        vehicle,
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": temperature,
        },
    )

    assert decision.allowed is False


def test_unsupported_climate_zone(policy, vehicle):

    decision = evaluate(
        policy,
        vehicle,
        "set_cabin_temperature",
        {
            "zone": "rear",
            "target_celsius": 23.0,
        },
    )

    assert decision.allowed is False


@pytest.mark.parametrize(
    "mode",
    ["OFF", "SERVICE", "UNKNOWN"],
)
def test_invalid_vehicle_mode(policy, vehicle, mode):

    vehicle.vehicle_mode = mode

    decision = evaluate(
        policy,
        vehicle,
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    assert decision.allowed is False


@pytest.mark.parametrize(
    "current_temperature",
    [
        True,
        None,
        float("nan"),
        float("inf"),
        35.0,
    ],
)
def test_invalid_current_temperature(
    policy,
    vehicle,
    current_temperature,
):

    vehicle.target_temperature = current_temperature

    decision = evaluate(
        policy,
        vehicle,
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    assert decision.allowed is False


# --------------------------------------------------
# Navigation
# --------------------------------------------------

def test_navigation_requires_confirmation(policy, vehicle):

    decision = evaluate(
        policy,
        vehicle,
        "request_navigation_destination",
        {"destination": "Hyderabad Airport"},
    )

    assert decision.allowed is False
    assert decision.requires_confirmation is True


def test_confirmed_navigation_allowed(policy, vehicle):

    decision = evaluate(
        policy,
        vehicle,
        "request_navigation_destination",
        {"destination": "Hyderabad Airport"},
        confirmed=True,
    )

    assert decision.allowed is True


@pytest.mark.parametrize(
    "destination",
    ["", "   ", None, 123],
)
def test_invalid_navigation_destination(
    policy,
    vehicle,
    destination,
):

    decision = evaluate(
        policy,
        vehicle,
        "request_navigation_destination",
        {"destination": destination},
        confirmed=True,
    )

    assert decision.allowed is False


# --------------------------------------------------
# Malformed requests
# --------------------------------------------------

@pytest.mark.parametrize(
    "arguments",
    [
        None,
        "invalid",
        [],
        123,
    ],
)
def test_malformed_argument_container(
    policy,
    vehicle,
    arguments,
):

    decision = policy.evaluate(
        tool_name="set_cabin_temperature",
        arguments=arguments,
        vehicle=vehicle,
    )

    assert decision.allowed is False


@pytest.mark.parametrize(
    "confirmed",
    ["yes", 1, None],
)
def test_invalid_confirmation_type(
    policy,
    vehicle,
    confirmed,
):

    decision = evaluate(
        policy,
        vehicle,
        "request_navigation_destination",
        {"destination": "Hyderabad Airport"},
        confirmed=confirmed,
    )

    assert decision.allowed is False


def test_unexpected_tool_parameter(policy, vehicle):

    decision = evaluate(
        policy,
        vehicle,
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
            "override_safety": True,
        },
    )

    assert decision.allowed is False


# --------------------------------------------------
# State integrity
# --------------------------------------------------

def test_policy_does_not_modify_vehicle(policy, vehicle):

    before = vehicle.get_status()

    decision = evaluate(
        policy,
        vehicle,
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    after = vehicle.get_status()

    assert decision.allowed is True
    assert before == after
