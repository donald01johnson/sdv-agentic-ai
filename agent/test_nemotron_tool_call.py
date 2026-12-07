"""
SDV Agentic AI
Phase 2 - Step 2.1B

NVIDIA Nemotron Native Tool Calling Test

This script tests tool-call generation only.
It does NOT execute vehicle commands.
"""

import json
import os

import httpx


API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"

MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"


def main():

    api_key = os.environ.get("NVIDIA_API_KEY")

    if not api_key:
        raise RuntimeError(
            "NVIDIA_API_KEY is not configured."
        )

    tools = [
        {
            "type": "function",
            "function": {
                "name": "set_cabin_temperature",
                "description": (
                    "Propose a new cabin temperature setpoint. "
                    "This function does not execute the command."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "zone": {
                            "type": "string",
                            "enum": ["front"],
                        },
                        "target_celsius": {
                            "type": "number",
                            "minimum": 16,
                            "maximum": 28,
                        },
                    },
                    "required": [
                        "zone",
                        "target_celsius",
                    ],
                    "additionalProperties": False,
                },
            },
        }
    ]

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an SDV cabin assistant. "
                    "Generate tool calls only when appropriate. "
                    "Never claim that a vehicle command has executed. "
                    "The current cabin temperature setpoint is 22 C. "
                    "For 'a little warmer', propose an increase of 1 C."
                ),
            },
            {
                "role": "user",
                "content": (
                    "I'm feeling cold. "
                    "Please make the cabin a little warmer."
                ),
            },
        ],
        "tools": tools,
        "tool_choice": "auto",
        "temperature": 0.2,
        "max_tokens": 512,
        "stream": False,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    print("\n=== NVIDIA NEMOTRON TOOL CALL TEST ===")
    print("Model:", MODEL)

    with httpx.Client(timeout=120.0) as client:
        response = client.post(
            API_URL,
            headers=headers,
            json=payload,
        )

    print("HTTP status:", response.status_code)

    if response.status_code != 200:
        print(response.text[:2000])
        raise RuntimeError("NVIDIA API request failed.")

    data = response.json()

    message = data["choices"][0]["message"]

    tool_calls = message.get("tool_calls") or []

    print("\nTool calls returned:", len(tool_calls))

    for call in tool_calls:

        function = call["function"]

        print("\nFunction:", function["name"])

        arguments = json.loads(
            function["arguments"]
        )

        print(
            "Arguments:",
            json.dumps(arguments, indent=2),
        )

    if not tool_calls:
        print("\nModel response:", message.get("content"))

    # Save evidence without storing the API key.
    output_path = "eval/results/phase2_lightning_tool_call.json"

    with open(
        output_path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(data, file, indent=2)

    print("\nEvidence saved:", output_path)


if __name__ == "__main__":
    main()
