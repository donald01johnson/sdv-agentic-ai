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
