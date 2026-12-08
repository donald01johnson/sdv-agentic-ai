# SDV Agentic AI - Architecture Decision Log

## Decision D1: NVIDIA Technology Baseline

**Status:** Accepted

The project follows the NVIDIA-based SDV Agentic AI architecture
defined in Roadmap v2.0.

Primary technologies:
- NVIDIA Nemotron Speech
- NVIDIA NeMo Agent Toolkit
- NVIDIA Nemotron models
- NVIDIA TensorRT-LLM / TensorRT Edge-LLM
- NVIDIA Magpie TTS

## Decision D7: Vehicle Tool Constraints

**Status:** Accepted for the simulated prototype

**Recorded:** 05 December 2026

### Climate Control

- Supported zone: front
- Minimum target temperature: 16 degrees Celsius
- Maximum target temperature: 28 degrees Celsius
- Maximum adjustment per command: 3 degrees Celsius
- Minimum interval between successful commands: 2 seconds
- Permitted operating modes: PARKED and DRIVING

### Navigation

- Navigation destination requests require trusted driver confirmation.
- Until confirmation is implemented, API navigation requests are denied.
- Untrusted client confirmation fields are rejected.

### Safety

- Steering, braking, throttle, ADAS override, immobilizer control,
  and firmware flashing are excluded from the agent tool registry.
- All state-changing commands require independent policy approval.
- Successful execution must be verified through state readback.

### Implementation Limitations

- All vehicle state is simulated.
- Rate limiting is in-memory and single-process.
- Climate commands are the only state-changing operations currently
  supported by the command executor.
- No physical vehicle integration or automotive certification.

## Phase 1 Verification Baseline

- Automated tests: 188 passed
- GitHub Actions CI: Successful
- Verified implementation commit: 1a6c573
- Phase 1 completion documentation: Pending final commit

## Next Development Stage

Phase 2: NVIDIA Nemotron model selection and structured tool calling.

Initially, the AI will propose vehicle commands without executing them.

## Decision D8: Diagnostic Identifier Validation

**Status:** Accepted for simulated prototype

**Recorded:** 08 December 2026

### Problem

During Phase 2 Nemotron evaluation, Lightning generated
the string "None" instead of JSON null for a general
diagnostic query.

The original Pydantic schema accepted this string,
although it did not represent the intended request.

### Decision

The diagnostic request schema rejects the following
reserved placeholder strings:

- None
- null
- all

Validation is case-insensitive and ignores surrounding
whitespace.

To request all active alerts, the caller must use
JSON null or omit the optional alert_id field.

### Implementation

- vehicle_api/schemas.py
- agent/tool_catalog.py
- docs/vehicle_tool_contracts.md
- tests/test_vehicle_schemas.py
- tests/test_tool_catalog.py

### Evaluation Impact

Original model results remain unchanged.

The updated validation contract applies to subsequent
model evaluations.

### Safety Principle

Invalid model-generated arguments must be rejected
by deterministic validation rather than silently corrected.
