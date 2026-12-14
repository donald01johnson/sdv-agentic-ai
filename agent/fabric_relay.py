"""
SDV Agentic AI
Phase 3 - Step 3.5

NeMo Relay observability configuration for the NeMo Fabric SDV agent.

Relay is observability-only. It does not authorize or execute
vehicle commands and does not change the established vehicle
trust boundary.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from nemo_fabric import (
    RelayConfig,
    TelemetryConfig,
    TelemetryProviderConfig,
)


RELAY_ENV_VAR = "FABRIC_RELAY_CONFIG_PATH"

DEFAULT_RELAY_ROOT = Path("artifacts/relay")

RELAY_WRAPPER_FILENAME = "fabric-relay.json"

LIGHTNING_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"


def build_relay_wrapper(
    relay_root: Path,
) -> dict[str, Any]:
    """
    Build the Fabric-owned JSON wrapper consumed through
    FABRIC_RELAY_CONFIG_PATH.
    """
    relay_root = relay_root.resolve()

    return {
        "relay": {
            "config": {
                "version": 4,
                "atof": {
                    "enabled": True,
                    "sinks": [
                        {
                            "type": "file",
                            "output_directory": str(
                                relay_root / "atof"
                            ),
                            "filename": "events.atof.jsonl",
                            "mode": "append",
                        }
                    ],
                },
                "atif": {
                    "enabled": True,
                    "agent_name": "sdv-fabric-agent",
                    "agent_version": "phase-3.5",
                    "model_name": LIGHTNING_MODEL,
                    "output_directory": str(
                        relay_root / "atif"
                    ),
                    "filename_template": (
                        "trajectory-{session_id}.atif.json"
                    ),
                },
                "enable_full_payloads": False,
            }
        }
    }


def prepare_relay_observability(
    relay_root: Path = DEFAULT_RELAY_ROOT,
) -> tuple[TelemetryConfig, RelayConfig, Path]:
    """
    Prepare local Relay ATOF/ATIF observability.

    Returns the Fabric telemetry config, Relay config, and generated
    Fabric Relay wrapper path.
    """
    relay_root = relay_root.resolve()
    relay_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    wrapper_path = relay_root / RELAY_WRAPPER_FILENAME

    wrapper = build_relay_wrapper(relay_root)

    wrapper_path.write_text(
        json.dumps(
            wrapper,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    os.environ[RELAY_ENV_VAR] = str(wrapper_path)

    telemetry = TelemetryConfig(
        providers={
            "relay": TelemetryProviderConfig(),
        }
    )

    relay = RelayConfig(
        project="sdv-agentic-ai",
        output_dir=relay_root,
    )

    return telemetry, relay, wrapper_path
