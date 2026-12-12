"""
SDV Agentic AI
Phase 3 - Step 3.2

NeMo Fabric / Deep Agents vehicle tool adapters.

Purpose:
Expose the five approved SDV vehicle tools to NeMo Fabric as
LangChain BaseTool instances while preserving the established
proposal-only trust boundary.

IMPORTANT:
- These tools validate and return vehicle tool proposals only.
- They do NOT call the FastAPI vehicle service.
- They do NOT execute vehicle commands.
- They do NOT invoke the policy engine directly.
- They do NOT mutate simulated vehicle state.
- State-changing proposals remain subject to the existing
  deterministic validation, vehicle-service, policy, execution,
  verification, and audit boundaries.
"""

from __future__ import annotations

import json
from typing import Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, ConfigDict

from agent.tool_catalog import TOOL_DEFINITIONS
from vehicle_api.schemas import (
    GetVehicleStatusRequest,
    GetClimateStateRequest,
    SetCabinTemperatureRequest,
    GetDiagnosticSummaryRequest,
    RequestNavigationDestination,
)
from agent.fabric_vehicle_client import read_vehicle_state


MODEL_ALL_ACTIVE_ALERTS = "ALL_ACTIVE_ALERTS"


def _proposal_result(
    *,
    tool_name: str,
    arguments: dict,
) -> str:
    """
    Return a normalized proposal result.

    No vehicle execution occurs here.
    """
    return json.dumps(
        {
            "proposal": {
                "tool_name": tool_name,
                "arguments": arguments,
            },
            "validated": True,
            "vehicle_executed": False,
        },
        sort_keys=True,
    )


class FabricVehicleTool(BaseTool):
    """
    Common base for proposal-only SDV Fabric tools.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def _validated_proposal(
        self,
        schema: Type[BaseModel],
        arguments: dict,
    ) -> str:
        request = schema.model_validate(arguments)

        return _proposal_result(
            tool_name=self.name,
            arguments=request.model_dump(mode="json"),
        )


class GetVehicleStatusTool(FabricVehicleTool):
    name: str = "get_vehicle_status"
    description: str = TOOL_DEFINITIONS[name]["description"]
    args_schema: Type[BaseModel] = GetVehicleStatusRequest

    def _run(
        self,
        fields=None,
        **kwargs,
    ) -> str:
        arguments = dict(kwargs)

        if fields is not None:
            arguments["fields"] = fields

        request = GetVehicleStatusRequest.model_validate(
            arguments
        )

        result = read_vehicle_state(
            tool_name=self.name,
            arguments=request.model_dump(mode="json"),
        )

        return json.dumps(
            {
                "observation": result,
                "validated": True,
                "read_only": True,
                "vehicle_executed": False,
            },
            sort_keys=True,
        )


class GetClimateStateTool(FabricVehicleTool):
    name: str = "get_climate_state"
    description: str = TOOL_DEFINITIONS[name]["description"]
    args_schema: Type[BaseModel] = GetClimateStateRequest

    def _run(
        self,
        zone: str = "front",
        **kwargs,
    ) -> str:
        arguments = {
            "zone": zone,
            **kwargs,
        }

        request = GetClimateStateRequest.model_validate(
            arguments
        )

        result = read_vehicle_state(
            tool_name=self.name,
            arguments=request.model_dump(mode="json"),
        )

        return json.dumps(
            {
                "observation": result,
                "validated": True,
                "read_only": True,
                "vehicle_executed": False,
            },
            sort_keys=True,
        )


class SetCabinTemperatureTool(FabricVehicleTool):
    name: str = "set_cabin_temperature"
    description: str = TOOL_DEFINITIONS[name]["description"]
    args_schema: Type[BaseModel] = SetCabinTemperatureRequest

    def _run(
        self,
        target_celsius: float,
        zone: str = "front",
        **kwargs,
    ) -> str:
        arguments = {
            "zone": zone,
            "target_celsius": target_celsius,
            **kwargs,
        }

        return self._validated_proposal(
            SetCabinTemperatureRequest,
            arguments,
        )


class FabricDiagnosticRequest(BaseModel):
    """
    Model-facing V4.4 diagnostic schema.

    ALL_ACTIVE_ALERTS is exposed to the model and normalized
    deterministically to the backend's established None semantics.
    """

    model_config = ConfigDict(extra="forbid")

    alert_id: str


class GetDiagnosticSummaryTool(FabricVehicleTool):
    name: str = "get_diagnostic_summary"
    description: str = TOOL_DEFINITIONS[name]["description"]
    args_schema: Type[BaseModel] = FabricDiagnosticRequest

    def _run(
        self,
        alert_id: str,
        **kwargs,
    ) -> str:
        if alert_id == MODEL_ALL_ACTIVE_ALERTS:
            normalized_alert_id = None
        else:
            normalized_alert_id = alert_id

        arguments = {
            "alert_id": normalized_alert_id,
            **kwargs,
        }

        request = GetDiagnosticSummaryRequest.model_validate(
            arguments
        )

        result = read_vehicle_state(
            tool_name=self.name,
            arguments=request.model_dump(mode="json"),
        )

        return json.dumps(
            {
                "observation": result,
                "validated": True,
                "read_only": True,
                "vehicle_executed": False,
            },
            sort_keys=True,
        )


class RequestNavigationDestinationTool(FabricVehicleTool):
    name: str = "request_navigation_destination"
    description: str = TOOL_DEFINITIONS[name]["description"]
    args_schema: Type[BaseModel] = RequestNavigationDestination

    def _run(
        self,
        destination: str,
        **kwargs,
    ) -> str:
        arguments = {
            "destination": destination,
            **kwargs,
        }

        return self._validated_proposal(
            RequestNavigationDestination,
            arguments,
        )


FABRIC_VEHICLE_TOOLS = (
    GetVehicleStatusTool(),
    GetClimateStateTool(),
    SetCabinTemperatureTool(),
    GetDiagnosticSummaryTool(),
    RequestNavigationDestinationTool(),
)


FABRIC_VEHICLE_TOOL_NAMES = tuple(
    tool.name
    for tool in FABRIC_VEHICLE_TOOLS
)
