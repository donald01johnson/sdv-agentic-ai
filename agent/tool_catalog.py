"""
SDV Agentic AI
Phase 2 - Step 2.2A

NVIDIA Nemotron Vehicle Tool Catalogue

Purpose:
Expose the five approved SDV vehicle tools as
OpenAI-compatible function definitions.

IMPORTANT:
- This module defines tools only.
- It does not execute vehicle commands.
- Pydantic schemas remain the source of truth.
"""

import copy
import json

from pydantic import BaseModel

from vehicle_api.schemas import (
    GetVehicleStatusRequest,
    GetClimateStateRequest,
    SetCabinTemperatureRequest,
    GetDiagnosticSummaryRequest,
    RequestNavigationDestination,
)


# --------------------------------------------------
# Approved tool descriptions
# --------------------------------------------------

TOOL_DEFINITIONS = {
    "get_vehicle_status": {
        "description": (
            "Retrieve selected simulated vehicle telemetry, "
            "including battery charge, estimated driving range, "
            "vehicle speed, operating mode, and cabin information. "
            "This is a read-only operation."
        ),
        "schema": GetVehicleStatusRequest,
    },

    "get_climate_state": {
        "description": (
            "Retrieve the current simulated cabin temperature, "
            "HVAC target temperature, and HVAC operating status. "
            "Only the front climate zone is supported. "
            "This is a read-only operation."
        ),
        "schema": GetClimateStateRequest,
    },

    "set_cabin_temperature": {
        "description": (
            "Propose a new front-cabin HVAC temperature setpoint. "
            "Allowed range is 16 to 28 degrees Celsius. "
            "The maximum adjustment per command is 3 degrees. "
            "This tool proposal does not execute the command."
        ),
        "schema": SetCabinTemperatureRequest,
    },

    "get_diagnostic_summary": {
        "description": (
            "Retrieve simulated vehicle diagnostic alerts. "
            "For a general request about whether there are any warnings, "
            "faults, diagnostic alerts, or fault codes, use alert_id "
            "'ALL_ACTIVE_ALERTS'. "
            "A request is specific when the driver names the type of "
            "alert or warning, such as tire pressure, battery service, "
            "motor temperature, brake system, or charging system. "
            "For a specific named alert, use the matching canonical "
            "alert_id defined by the tool schema. "
            "Never use 'None', 'null', or 'all' as alert_id. "
            "This is a read-only operation."
        ),
        "schema": GetDiagnosticSummaryRequest,
    },

    "request_navigation_destination": {
        "description": (
            "Propose a navigation destination. "
            "The request requires trusted driver confirmation "
            "before execution. "
            "This proposal does not activate navigation."
        ),
        "schema": RequestNavigationDestination,
    },
}


# --------------------------------------------------
# Build OpenAI-compatible function definitions
# --------------------------------------------------

def build_tool_catalog() -> list[dict]:
    """
    Generate tool definitions from Pydantic schemas.

    Returns a list compatible with NVIDIA's
    chat-completions tool-calling interface.
    """

    tools = []

    for tool_name, definition in TOOL_DEFINITIONS.items():

        schema_class: type[BaseModel] = definition["schema"]

        parameters = schema_class.model_json_schema()

        if tool_name == "get_diagnostic_summary":
            parameters = copy.deepcopy(parameters)

            alert_schema = parameters["properties"]["alert_id"]

            string_schema = next(
                option
                for option in alert_schema["anyOf"]
                if option.get("type") == "string"
            )

            string_schema["enum"] = [
                "ALL_ACTIVE_ALERTS",
                "LOW_TIRE_PRESSURE",
                "BATTERY_SERVICE_REQUIRED",
                "MOTOR_TEMPERATURE_WARNING",
                "BRAKE_SYSTEM_WARNING",
                "CHARGING_SYSTEM_ALERT",
            ]

            alert_schema.pop("default", None)

            parameters["required"] = ["alert_id"]

        tools.append({
            "type": "function",
            "function": {
                "name": tool_name,
                "description": definition["description"],
                "parameters": parameters,
            },
        })

    return tools


# --------------------------------------------------
# Standalone demonstration
# --------------------------------------------------

def main():

    tools = build_tool_catalog()

    print("\n=== SDV VEHICLE TOOL CATALOGUE ===")

    print("Total approved tools:", len(tools))

    for tool in tools:

        function = tool["function"]

        print("\nTool:", function["name"])

        print(
            "Required arguments:",
            function["parameters"].get(
                "required",
                [],
            ),
        )

    print("\n=== JSON TOOL CATALOGUE ===")

    print(
        json.dumps(
            tools,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
