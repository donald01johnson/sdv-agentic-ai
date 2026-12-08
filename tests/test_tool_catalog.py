"""
SDV Agentic AI
Phase 2 - Step 2.4C-5

Tool Catalogue Regression Tests

Verify that approved vehicle tools are exposed
with correct descriptions and Pydantic schemas.

No NVIDIA API calls.
No vehicle command execution.
"""

from agent.tool_catalog import build_tool_catalog


def test_exactly_five_tools():
    tools = build_tool_catalog()

    assert len(tools) == 5


def test_approved_tool_names():
    tools = build_tool_catalog()

    names = {
        tool["function"]["name"]
        for tool in tools
    }

    expected = {
        "get_vehicle_status",
        "get_climate_state",
        "set_cabin_temperature",
        "get_diagnostic_summary",
        "request_navigation_destination",
    }

    assert names == expected


def test_diagnostic_tool_description():
    tools = build_tool_catalog()

    diagnostic = next(
        tool
        for tool in tools
        if tool["function"]["name"]
        == "get_diagnostic_summary"
    )

    description = diagnostic["function"]["description"]

    assert "JSON null" in description
    assert "Do not use the strings" in description
    assert "specific alert_id" in description


def test_diagnostic_schema_optional_alert_id():
    tools = build_tool_catalog()

    diagnostic = next(
        tool
        for tool in tools
        if tool["function"]["name"]
        == "get_diagnostic_summary"
    )

    parameters = diagnostic["function"]["parameters"]

    assert "alert_id" in parameters["properties"]

    assert "alert_id" not in parameters.get(
        "required",
        [],
    )


def test_safety_critical_tools_excluded():
    tools = build_tool_catalog()

    names = {
        tool["function"]["name"]
        for tool in tools
    }

    prohibited = {
        "apply_brakes",
        "control_steering",
        "set_throttle",
        "disable_adas",
        "disable_immobilizer",
        "flash_firmware",
    }

    assert names.isdisjoint(prohibited)
