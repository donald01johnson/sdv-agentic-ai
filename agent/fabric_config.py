"""
SDV Agentic AI
Phase 3 - Step 3.2

NeMo Fabric configuration for the SDV proposal-only agent boundary.

The five approved vehicle capabilities are exposed through Fabric's
Python-tool mechanism. The tool implementations return validated
proposals only and do not execute vehicle commands.
"""

from pathlib import Path

from nemo_fabric import (
    EnvironmentConfig,
    FabricConfig,
    HarnessConfig,
    InstructionConfig,
    InstructionsConfig,
    MetadataConfig,
    ModelConfig,
    ToolDefinitionConfig,
    ToolsConfig,
)


FABRIC_ADAPTER_ID = "nvidia.fabric.langchain.deepagents"

FABRIC_BASELINE_MODEL = (
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
)

NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"

SDV_SYSTEM_PROMPT_PATH = (
    Path(__file__).resolve().parent
    / "prompts"
    / "sdv_system_prompt.txt"
)


def load_sdv_system_prompt() -> str:
    """
    Load the established SDV system instructions.

    This preserves the Phase 2 safety and tool-use semantics
    rather than maintaining a second Fabric-specific prompt.
    """
    return SDV_SYSTEM_PROMPT_PATH.read_text(
        encoding="utf-8"
    ).strip()


FABRIC_VEHICLE_TOOL_REFS = {
    "get_vehicle_status":
        "agent.fabric_vehicle_tools:GetVehicleStatusTool",
    "get_climate_state":
        "agent.fabric_vehicle_tools:GetClimateStateTool",
    "set_cabin_temperature":
        "agent.fabric_vehicle_tools:SetCabinTemperatureTool",
    "get_diagnostic_summary":
        "agent.fabric_vehicle_tools:GetDiagnosticSummaryTool",
    "request_navigation_destination":
        "agent.fabric_vehicle_tools:RequestNavigationDestinationTool",
}


FABRIC_VEHICLE_TOOL_NAMES = tuple(
    FABRIC_VEHICLE_TOOL_REFS
)


def build_sdv_fabric_config(
    model: str = FABRIC_BASELINE_MODEL,
) -> FabricConfig:
    """
    Build the Phase 3 SDV NeMo Fabric configuration.

    Tool exposure is explicitly allowlisted to the five approved
    vehicle proposal tools.
    """

    tool_definitions = {
        name: ToolDefinitionConfig(
            kind="python",
            ref=ref,
        )
        for name, ref in FABRIC_VEHICLE_TOOL_REFS.items()
    }

    return FabricConfig(
        metadata=MetadataConfig(
            name="sdv-fabric-agent",
            description=(
                "SDV Agentic AI proposal-only vehicle agent"
            ),
        ),
        harness=HarnessConfig(
            adapter_id=FABRIC_ADAPTER_ID,
        ),
        models={
            "default": ModelConfig(
                provider="nvidia",
                model=model,
                api_key_env="NVIDIA_API_KEY",
                base_url=NVIDIA_BASE_URL,
            ),
        },
        instructions=InstructionsConfig(
            system=InstructionConfig(
                content=load_sdv_system_prompt(),
                mode="replace",
            ),
        ),
        environment=EnvironmentConfig(
            provider="local",
            workspace=".",
        ),
        tools=ToolsConfig(
            definitions=tool_definitions,
            enabled=list(FABRIC_VEHICLE_TOOL_NAMES),
            blocked=[],
        ),
    )
