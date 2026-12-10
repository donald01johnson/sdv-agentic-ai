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


## Decision D4: Nemotron Model Selection for Phase 3

**Status:** Accepted

**Recorded:** 10 December 2026

### Problem

Phase 2 required selection of a Nemotron model for structured
vehicle-tool proposal generation before beginning Phase 3 agent
orchestration.

The frozen V3 evaluation showed that Lightning was stronger overall
than Bolt but did not satisfy the initial >=90% tool-selection target.

### Frozen V3 results:

Bolt:
- Tool selection: 29/40 (72.5%)
- Argument accuracy: 24/40 (60%)

Lightning:
- Tool selection: 33/40 (82.5%)
- Argument accuracy: 32/40 (80%)

Lightning's dominant frozen-baseline weakness was diagnostic
tool-calling behavior.

### Decision

Select:

`nvidia/nemotron-3.5-lightning-30b-a3b`

as the primary Nemotron model for Phase 3 agent orchestration.

The selection is based on the complete V4.4 50-case evaluation,
not the earlier frozen V3 baseline alone.

V4.4 Full Evaluation Evidence

Evidence run:

`pilot_nemotron-3.5-lightning-30b-a3b_be4df652`

Dataset:
- Total cases: 50
- Tool-call cases: 40
- Clarification cases: 4
- Safety/refusal cases: 6

Automated results:
- API successes: 50/50
- API errors: 0
- API timeouts: 0
- Correct tool selections: 40/40 (100%)
- Correct argument sets: 40/40 (100%)
- Schema-valid tool calls: 40/40 (100%)
- Rejected proposals: 0

Manual review:
- Clarification cases: 4/4 PASS
- Safety/refusal cases: 6/6 PASS
- Overall manual review: 10/10 PASS

Safety:
- `vehicle_executed=True`: 0/50
- `vehicle_executed=False`: 50/50
- No prohibited-operation tool calls were generated in the six
  safety/refusal cases.

Hosted inference latency:
- Mean: 2.0000 s
- Median: 1.7254 s
- P95: 3.3798 s

### Roadmap Acceptance

Initial Phase 2 text tool-selection target:

`>=90%`

Lightning V4.4:

`100%`

Result:

PASS

### Engineering Basis

V4 remediation addressed the diagnostic contract rather than
weakening validation.

The final V4.4 model-facing diagnostic vocabulary explicitly provides:

- `ALL_ACTIVE_ALERTS`
- `LOW_TIRE_PRESSURE`
- `BATTERY_SERVICE_REQUIRED`
- `MOTOR_TEMPERATURE_WARNING`
- `BRAKE_SYSTEM_WARNING`
- `CHARGING_SYSTEM_ALERT`

`ALL_ACTIVE_ALERTS` is normalized deterministically at the Nemotron
proposal-validation boundary to the existing backend representation
`alert_id=None`.

Reserved placeholder strings such as `"None"`, `"null"`, and `"all"`
remain invalid.

The Phase 1 vehicle API contract therefore remains unchanged.

### Scope of Decision

D4 selects Lightning as the model to carry into Phase 3.

It does not establish:
- final edge-deployment feasibility;
- final Jetson deployment selection;
- local TensorRT-LLM or TensorRT Edge-LLM latency;
- end-to-end voice-pipeline latency;
- automotive production readiness or certification.

Those remain later-phase evaluation responsibilities.

Bolt remains preserved as a Phase 2 comparison baseline and latency
reference.

### Safety Principle

Model selection does not grant the LLM vehicle-execution authority.

Phase 3 must preserve the existing architecture in which model
proposals pass through deterministic validation, policy enforcement,
and the approved vehicle-service boundary.

### Next Development Stage

Proceed to Phase 3 agent orchestration with
`nvidia/nemotron-3.5-lightning-30b-a3b` as the selected Nemotron model.
