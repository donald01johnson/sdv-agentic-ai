"""
SDV Agentic AI
Phase 2 - Step 2.2C

Reusable NVIDIA Nemotron Tool-Calling Client.

This module generates and validates tool proposals.
It NEVER executes vehicle commands.
"""

import json
import os

from pathlib import Path
from typing import Any

import httpx
from pydantic import ValidationError

from agent.tool_catalog import (
    TOOL_DEFINITIONS,
    build_tool_catalog,
)


API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"

DEFAULT_MODEL = "nvidia/nemotron-3.5-bolt-e4b"

# Phase 5 (D5): local OpenAI-compatible endpoint (trtllm-serve behind the
# loopback tool-call proxy). Local requests never carry NVIDIA_API_KEY.
LOCAL_MODELS = frozenset({"NVIDIA-Nemotron-Nano-9B-v2-NVFP4-local"})
LOCAL_LLM_URL_ENV = "SDV_LOCAL_LLM_URL"
DEFAULT_LOCAL_LLM_URL = "http://127.0.0.1:8356/v1/chat/completions"
LOCAL_THINKING_DIRECTIVE = "/no_think"
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def local_llm_url() -> str:
    """Return the local endpoint URL; reject any non-loopback host."""
    url = os.environ.get(LOCAL_LLM_URL_ENV, DEFAULT_LOCAL_LLM_URL)
    host = httpx.URL(url).host
    if host not in _LOOPBACK_HOSTS:
        raise ValueError(
            f"{LOCAL_LLM_URL_ENV} must be a loopback URL, got host {host!r}"
        )
    return url

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SYSTEM_PROMPT_PATH = (
    PROJECT_ROOT
    / "agent"
    / "prompts"
    / "sdv_system_prompt.txt"
)


def load_system_prompt() -> str:
    """Load the version-controlled SDV system prompt."""

    return SYSTEM_PROMPT_PATH.read_text(
        encoding="utf-8"
    )


def validate_tool_call(
    tool_call: dict[str, Any],
) -> dict[str, Any]:
    """
    Validate a model-generated tool call.

    Unknown tools and invalid arguments are rejected.
    No vehicle execution occurs.
    """

    function = tool_call.get("function", {})

    tool_name = function.get("name")

    if tool_name not in TOOL_DEFINITIONS:
        raise ValueError(
            f"Unauthorized tool proposed: {tool_name}"
        )

    raw_arguments = function.get("arguments", "{}")

    if isinstance(raw_arguments, str):
        arguments = json.loads(raw_arguments)
    elif isinstance(raw_arguments, dict):
        arguments = raw_arguments
    else:
        raise ValueError(
            "Tool arguments must be JSON or a dictionary."
        )

    schema_class = TOOL_DEFINITIONS[tool_name]["schema"]

    if (
        tool_name == "get_diagnostic_summary"
        and arguments.get("alert_id") == "ALL_ACTIVE_ALERTS"
    ):
        arguments = dict(arguments)
        arguments["alert_id"] = None

    validated = schema_class.model_validate(
        arguments
    )

    return {
        "tool": tool_name,
        "arguments": validated.model_dump(mode="json"),
        "validation_status": "VALID",
        "executed": False,
    }


def generate_tool_proposals(
    driver_request: str,
    model: str = DEFAULT_MODEL,
    context: str = "",
) -> dict[str, Any]:
    """
    Send a driver request to NVIDIA Nemotron.

    Returns validated tool proposals or model text.

    This function does not invoke the vehicle API.
    """

    local = model in LOCAL_MODELS
    api_key = None if local else os.environ.get("NVIDIA_API_KEY")

    if not local and not api_key:
        raise RuntimeError(
            "NVIDIA_API_KEY is not configured."
        )

    if not driver_request.strip():
        raise ValueError(
            "Driver request cannot be empty."
        )

    system_prompt = load_system_prompt()

    if context:
        system_prompt += (
            "\n\nCURRENT SIMULATED VEHICLE CONTEXT:\n"
            + context
        )

    if local:
        system_prompt = LOCAL_THINKING_DIRECTIVE + "\n" + system_prompt

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": driver_request,
            },
        ],
        "tools": build_tool_catalog(),
        "tool_choice": "auto",
        "temperature": 0.2,
        "max_tokens": 512,
        "stream": False,
    }

    headers = {
        "Content-Type": "application/json",
    }

    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    with httpx.Client(timeout=120.0) as client:
        response = client.post(
            local_llm_url() if local else API_URL,
            headers=headers,
            json=payload,
        )

    response.raise_for_status()

    data = response.json()

    message = data["choices"][0]["message"]

    tool_calls = message.get("tool_calls") or []

    proposals = []

    rejected_proposals = []

    for tool_call in tool_calls:

        try:
            proposal = validate_tool_call(
                tool_call
            )

            proposals.append(proposal)

        except (
            ValueError,
            KeyError,
            TypeError,
            ValidationError,
            json.JSONDecodeError,
        ) as error:

            rejected_proposals.append({
                "error_type": type(error).__name__,
                "reason": str(error),
            })

    return {
        "model": model,
        "driver_request": driver_request,
        "validated_proposals": proposals,
        "rejected_proposals": rejected_proposals,
        "model_response": message.get("content"),
        "raw_response": data,
        "vehicle_executed": False,
    }


def main():
    """Demonstrate the reusable Nemotron client."""

    driver_request = (
        "I'm feeling cold. "
        "Please make the cabin a little warmer."
    )

    context = (
        "Current front cabin target temperature: 22 C. "
        "Current cabin temperature: 24 C."
    )

    print("\n=== NVIDIA NEMOTRON SDV CLIENT ===")

    result = generate_tool_proposals(
        driver_request=driver_request,
        context=context,
    )

    print(
        json.dumps(
            result,
            indent=2,
        )
    )

    output_path = (
        PROJECT_ROOT
        / "eval"
        / "results"
        / "phase2_reusable_client_result.json"
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )

    print("\nEvidence saved:", output_path)


if __name__ == "__main__":
    main()
