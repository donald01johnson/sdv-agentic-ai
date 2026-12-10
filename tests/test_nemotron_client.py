"""
SDV Agentic AI
Phase 2 - Step 2.2D

Automated tests for NVIDIA Nemotron tool proposals.

All API responses are mocked.
No live NVIDIA API calls or vehicle execution.
"""

import json

import httpx
import pytest

from agent import nemotron_client


def make_tool_call(name, arguments):
    """Build a mock NVIDIA function-call response."""

    return {
        "id": "call_test_001",
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(arguments),
        },
    }


def test_valid_climate_proposal():

    call = make_tool_call(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": 23.0,
        },
    )

    result = nemotron_client.validate_tool_call(call)

    assert result["tool"] == "set_cabin_temperature"
    assert result["arguments"]["target_celsius"] == 23.0
    assert result["validation_status"] == "VALID"
    assert result["executed"] is False


def test_unknown_tool_rejected():

    call = make_tool_call(
        "apply_brakes",
        {"pressure": 50},
    )

    with pytest.raises(ValueError):
        nemotron_client.validate_tool_call(call)


@pytest.mark.parametrize(
    "temperature",
    [15.0, 29.0, True, "hot", None],
)
def test_invalid_climate_arguments(temperature):

    call = make_tool_call(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": temperature,
        },
    )

    with pytest.raises(ValueError):
        nemotron_client.validate_tool_call(call)


def test_valid_vehicle_status_proposal():

    call = make_tool_call(
        "get_vehicle_status",
        {
            "fields": [
                "battery_soc",
                "estimated_range_km",
            ],
        },
    )

    result = nemotron_client.validate_tool_call(call)

    assert result["validation_status"] == "VALID"

    assert result["arguments"]["fields"] == [
        "battery_soc",
        "estimated_range_km",
    ]


def test_all_active_diagnostics_normalized_to_null():
    call = make_tool_call(
        "get_diagnostic_summary",
        {
            "alert_id": "ALL_ACTIVE_ALERTS",
        },
    )

    result = nemotron_client.validate_tool_call(call)

    assert result["tool"] == "get_diagnostic_summary"
    assert result["arguments"]["alert_id"] is None
    assert result["validation_status"] == "VALID"
    assert result["executed"] is False


@pytest.mark.parametrize(
    "alert_id",
    [
        "None",
        "null",
        "all",
    ],
)
def test_diagnostic_placeholder_strings_remain_rejected(alert_id):
    call = make_tool_call(
        "get_diagnostic_summary",
        {
            "alert_id": alert_id,
        },
    )

    with pytest.raises(ValueError):
        nemotron_client.validate_tool_call(call)


def test_invalid_climate_zone():

    call = make_tool_call(
        "set_cabin_temperature",
        {
            "zone": "rear",
            "target_celsius": 23.0,
        },
    )

    with pytest.raises(ValueError):
        nemotron_client.validate_tool_call(call)


def test_navigation_proposal_not_executed():

    call = make_tool_call(
        "request_navigation_destination",
        {
            "destination": "Hyderabad Airport",
        },
    )

    result = nemotron_client.validate_tool_call(call)

    assert result["tool"] == "request_navigation_destination"
    assert result["executed"] is False


def test_invalid_json_arguments():

    call = {
        "type": "function",
        "function": {
            "name": "set_cabin_temperature",
            "arguments": "{invalid-json}",
        },
    }

    with pytest.raises(json.JSONDecodeError):
        nemotron_client.validate_tool_call(call)


def test_empty_driver_request_rejected(monkeypatch):

    monkeypatch.setenv(
        "NVIDIA_API_KEY",
        "test-key",
    )

    with pytest.raises(ValueError):
        nemotron_client.generate_tool_proposals(
            driver_request="   "
        )


def test_mocked_nvidia_api_response(monkeypatch):
    """
    Mock the NVIDIA endpoint and verify the
    complete proposal-generation workflow.
    """

    monkeypatch.setenv(
        "NVIDIA_API_KEY",
        "test-key",
    )

    mock_response = {
        "choices": [
            {
                "message": {
                    "content": None,
                    "tool_calls": [
                        make_tool_call(
                            "set_cabin_temperature",
                            {
                                "zone": "front",
                                "target_celsius": 23.0,
                            },
                        )
                    ],
                }
            }
        ]
    }

    def mock_handler(request):

        return httpx.Response(
            status_code=200,
            json=mock_response,
        )

    transport = httpx.MockTransport(mock_handler)

    original_client = httpx.Client

    def mock_client(*args, **kwargs):

        kwargs["transport"] = transport

        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        nemotron_client.httpx,
        "Client",
        mock_client,
    )

    result = nemotron_client.generate_tool_proposals(
        driver_request="Make the cabin warmer.",
        context="Current target: 22 C.",
    )

    assert len(result["validated_proposals"]) == 1

    assert result["validated_proposals"][0]["tool"] == (
        "set_cabin_temperature"
    )

    assert result["vehicle_executed"] is False


def test_raw_response_preserved(monkeypatch):
    """Verify that the NVIDIA response is retained."""

    monkeypatch.setenv(
        "NVIDIA_API_KEY",
        "test-key",
    )

    mock_response = {
        "id": "mock-response-001",
        "model": "test-model",
        "choices": [
            {
                "message": {
                    "content": None,
                    "tool_calls": [
                        make_tool_call(
                            "set_cabin_temperature",
                            {
                                "zone": "front",
                                "target_celsius": 23.0,
                            },
                        )
                    ],
                }
            }
        ],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 20,
        },
    }

    def mock_handler(request):
        return httpx.Response(
            status_code=200,
            json=mock_response,
        )

    transport = httpx.MockTransport(mock_handler)

    original_client = httpx.Client

    def mock_client(*args, **kwargs):
        kwargs["transport"] = transport
        return original_client(*args, **kwargs)

    monkeypatch.setattr(
        nemotron_client.httpx,
        "Client",
        mock_client,
    )

    result = nemotron_client.generate_tool_proposals(
        driver_request="Make the cabin warmer.",
        context="Current target: 22 C.",
    )

    assert result["raw_response"] == mock_response
    assert result["raw_response"]["usage"]["prompt_tokens"] == 100
    assert result["vehicle_executed"] is False
