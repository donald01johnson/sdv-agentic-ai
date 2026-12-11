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


Decision D9: Replace NeMo Agent Toolkit Phase 3 Integration

**Status:** Accepted

**Recorded:** 11 December 2026

Problem

The approved SDV Agentic AI roadmap originally specified NVIDIA
NeMo Agent Toolkit (NAT) for Phase 3 agent orchestration.

Before Phase 3 implementation began, NVIDIA deprecated NeMo Agent
Toolkit and announced end of life by the end of 2026.

NVIDIA's migration guidance assigns the relevant successor
capabilities to:

- NeMo Fabric for agent harness and custom-agent execution;
- NeMo Relay for observability, middleware, governance, and
  runtime control;
- NeMo Helix for evaluation, optimization, and hardening.

The project has NAT 1.9.0 installed, but no NAT-specific Phase 3
workflow, vehicle-function integration, or orchestration code has
yet been implemented.

Decision

Do not begin new Phase 3 orchestration development using the
deprecated NeMo Agent Toolkit.

Revise Phase 3 to use NVIDIA's successor agent stack:

- NeMo Fabric as the primary agent-execution and integration layer;
- NeMo Relay for agent/tool tracing, middleware, and runtime
  observability/control;
- NeMo Helix for later evaluation, optimization, and hardening.

Architecture Preserved

Completed Phase 0, Phase 1, and Phase 2 work remains valid.

The following components are retained:

- simulated vehicle digital twin;
- Pydantic vehicle-tool contracts;
- FastAPI vehicle service;
- independent policy engine;
- audit and verification architecture;
- Nemotron proposal-validation boundary;
- selected Nemotron 3.5 Lightning 30B-A3B model;
- V4.4 diagnostic contract;
- 50-case evaluation dataset and evidence;
- Decision D4;
- repository regression and CI baseline.

Safety Boundary

The migration does not grant the model direct vehicle-control
authority.

The required execution architecture remains:

model / agent
    ->
tool proposal
    ->
deterministic validation
    ->
FastAPI vehicle-service boundary
    ->
independent policy enforcement
    ->
simulated digital twin

NeMo Fabric, NeMo Relay, and NeMo Helix must not bypass the
existing policy-enforced vehicle-service boundary.

The independent policy engine remains authoritative for vehicle
actions.

Safety-critical controls excluded during Phase 1 remain excluded.

Revised Phase 3

Step 3.1:
Verify and install NeMo Fabric and run a minimal supported Fabric
example using an NVIDIA-hosted model.

Exit evidence:
Successful Fabric example output and exact package/version recorded.

Step 3.2:
Integrate the five approved SDV vehicle tools through a
Fabric-compatible custom-agent or supported harness boundary.

Vehicle tools must continue to call the policy-enforced FastAPI
vehicle service.

Exit evidence:
Five approved tools visible and callable through the agent boundary;
prohibited vehicle controls absent.

Step 3.3:
Configure the selected Nemotron 3.5 Lightning 30B-A3B model,
SDV instructions, and vehicle tools through NeMo Fabric.

Exit evidence:
Fabric configuration committed and representative validated
tool proposal demonstrated.

Step 3.4:
Add multi-turn/session behavior, invocation deadlines, timeouts,
and fallback responses.

Exit evidence:
Multi-turn and timeout/fallback tests pass while the existing safety
boundary remains enforced.

Step 3.5:
Instrument agent, LLM, and tool execution with NeMo Relay and run
UC1 through UC5 in text mode.

Exit evidence:
Transcript and Relay trace captured for each use case with no
unauthorized vehicle execution.

Step 3.6:
Register or connect the stable agent to NeMo Helix for repeatable
evaluation and later optimization/hardening workflows.

Exit evidence:
Agent is visible and evaluable through Helix and baseline evaluation
evidence is captured.

Rationale

Migrating before Phase 3 implementation avoids creating a new
integration against technology that is already deprecated and would
otherwise require near-term replacement.

The migration preserves the completed SDV architecture while aligning
new Phase 3 work with NVIDIA's current recommended agent platform.

Roadmap Impact

Roadmap v2.0 remains the historical approved roadmap.

Roadmap v2.1 supersedes the Phase 3 NAT implementation plan while
preserving completed Phase 0-2 work and the overall project goals.

NAT 1.9.0 may remain installed temporarily for historical
reproducibility but is not the selected Phase 3 implementation
platform.

Next Development Stage

Begin revised Phase 3 Step 3.1 with NeMo Fabric.
