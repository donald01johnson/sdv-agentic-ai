"""
SDV Agentic AI
Phase 3 - Step 3.3

NeMo Fabric read-only client for the existing vehicle service.

This module belongs exclusively to the Phase 3 integration layer.

It does not:
- modify vehicle state;
- call state-changing endpoints;
- bypass the FastAPI vehicle-service boundary;
- bypass the independent policy engine.

The vehicle-service URL must be explicitly supplied through
SDV_VEHICLE_API_URL.
"""

from __future__ import annotations

import os
from typing import Any

import httpx


VEHICLE_API_URL_ENV = "SDV_VEHICLE_API_URL"

READ_ENDPOINTS = {
    "get_vehicle_status": "/vehicle/status",
    "get_climate_state": "/vehicle/climate",
    "get_diagnostic_summary": "/vehicle/diagnostics",
}


class FabricVehicleReadError(RuntimeError):
    """Raised when a Fabric read cannot obtain vehicle state."""


def _vehicle_api_base_url() -> str:
    """
    Return the explicitly configured localhost vehicle-service URL.

    No implicit port is assumed.
    """
    value = os.environ.get(VEHICLE_API_URL_ENV, "").strip()

    if not value:
        raise FabricVehicleReadError(
            f"{VEHICLE_API_URL_ENV} is not configured."
        )

    return value.rstrip("/")


def read_vehicle_state(
    *,
    tool_name: str,
    arguments: dict[str, Any],
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    """
    Perform one approved read-only operation through the existing
    FastAPI vehicle-service boundary.
    """
    try:
        endpoint = READ_ENDPOINTS[tool_name]
    except KeyError as exc:
        raise FabricVehicleReadError(
            f"{tool_name!r} is not an approved read-only vehicle tool."
        ) from exc

    url = f"{_vehicle_api_base_url()}{endpoint}"

    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            response = client.post(
                url,
                json=arguments,
            )
            response.raise_for_status()

    except httpx.HTTPError as exc:
        raise FabricVehicleReadError(
            f"Vehicle-service read failed for {tool_name}: {exc}"
        ) from exc

    payload = response.json()

    if not isinstance(payload, dict):
        raise FabricVehicleReadError(
            f"Vehicle-service response for {tool_name} "
            "was not a JSON object."
        )

    return payload
