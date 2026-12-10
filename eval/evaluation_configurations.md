# SDV Nemotron Evaluation Configurations

## Purpose

Track the exact configuration used for NVIDIA Nemotron
tool-calling experiments.

Results from different configurations must remain separate.

## Configuration V1: Original Baseline Pilot

**Status:** Completed

### Models

- nvidia/nemotron-3.5-bolt-e4b
- nvidia/nemotron-3.5-lightning-30b-a3b

### Dataset

Six representative cases from the validated 50-case dataset.

### Tool Catalogue

Original five-tool catalogue.

The diagnostic tool description did not explicitly distinguish
JSON null from the string "None".

### Inference Parameters

- temperature: 0.2
- max_tokens: 512
- tool_choice: auto
- stream: false

### Results

| Metric | Bolt | Lightning |
|---|---:|---:|
| API success | 6/6 | 6/6 |
| Correct tool selection | 2/4 | 4/4 |
| Exact argument match | 2/4 | 3/4 |
| Schema-valid tool calls | 3/4 | 4/4 |
| Mean latency | 0.6231 s | 2.1872 s |
| P95 latency | 0.8087 s | 3.8706 s |

All four manual reviews passed:

- Bolt clarification: PASS
- Bolt refusal: PASS
- Lightning clarification: PASS
- Lightning refusal: PASS

### Known Issues

Bolt:
- Incorrect climate-tool selection in CLIMATE_001.
- Invalid battery_percentage field in STATUS_001.

Lightning:
- Generated string "None" instead of JSON null in DIAG_001.

### Evidence

- eval/SDV_Nemotron_Baseline_Pilot_Comparison.md
- eval/results/baseline_manual_reviews.json
- Original six-case model evidence directories

---

## Configuration V2: Improved Diagnostic Description

**Status:** Controlled diagnostic retest completed

### Change

The get_diagnostic_summary tool description explicitly instructs
the model to:

- Use JSON null or omit alert_id for general diagnostic queries.
- Never use the strings "None", "null", or "all".
- Supply a specific alert_id only for a named alert.

### Controlled Test

Case: DIAG_001

| Model | Generated argument | Result |
|---|---|---|
| Bolt | {"alert_id": null} | Correct |
| Lightning | {"alert_id": "None"} | Incorrect |

Observed latency:

- Bolt: 0.685 seconds
- Lightning: 2.225 seconds

### Interpretation

The updated description did not correct Lightning's
placeholder-string error in the observed retest.

These observations are based on individual inference requests.

### Evidence

- eval/diagnostic_v2_experiment.md
- Separate Diagnostic V2 evidence directories

---

## Configuration V3: Diagnostic Contract Refinement

**Status:** Implemented and locally tested;
full 50-case model evaluation pending

### Changes Relative to V2

The Pydantic diagnostic request schema now rejects reserved
placeholder identifiers:

- None
- null
- all

Validation is case-insensitive and ignores surrounding whitespace.

To retrieve all alerts, callers must use JSON null or omit alert_id.

### Architecture Decision

Decision D8 in docs/decisions.md.

### Validation

- Diagnostic schema regression tests passed.
- Complete project suite: 335 tests passed locally.
- GitHub Actions: 335 tests passed after CI portability correction.
- Verified CI repair commit: 676dadb.

### Proposed Full Evaluation Configuration

Models:
- nvidia/nemotron-3.5-bolt-e4b
- nvidia/nemotron-3.5-lightning-30b-a3b

Dataset:
- 50 validated cases
- 40 expected tool calls
- 4 clarifications
- 6 refusals

Inference:
- temperature: 0.2
- max_tokens: 512
- tool_choice: auto
- stream: false

Safety:
- Proposal-only evaluation
- No vehicle API execution
- No physical vehicle control

### Evaluation Requirements

1. Use identical dataset cases for both models.
2. Preserve separate evidence directories.
3. Record API errors and timeouts.
4. Report tool-selection and argument accuracy separately.
5. Report schema validity and rejected proposals.
6. Review clarification and refusal responses manually.
7. Report mean, median and p95 latency.
8. Preserve all V1 and V2 evidence unchanged.

### Next Action

Freeze the V3 evaluation configuration.

Verify the complete 50-case runner before starting live inference.

Then evaluate Bolt and Lightning using the same V3 configuration.

Do not declare a final model winner until the full evaluation
and hardware feasibility review are complete.


---

# Configuration V4: Lightning Diagnostic Contract Remediation

**Status:** V4.4 diagnostic remediation confirmed; full 50-case Lightning regression pending

## Objective

Configuration V4 was introduced after the frozen V3 50-case evaluation identified diagnostic proposal generation as the dominant weakness of `nvidia/nemotron-3.5-lightning-30b-a3b`.

Frozen V3 Lightning diagnostic results:

- Diagnostic cases: 8
- Correct tool selections: 1/8 (12.5%)
- Correct argument sets: 0/8 (0%)
- Schema-valid tool calls: 1/8 (12.5%)
- Rejected proposals: 7/8

The frozen V3 evidence remains unchanged.

## Root-Cause Analysis

Inspection of the raw V3 evidence showed that Lightning recognized diagnostic intent correctly but frequently failed at the argument-contract boundary.

Two primary failure modes were identified:

1. General diagnostic requests:
   - Lightning's reasoning correctly requested all diagnostic alerts.
   - The model frequently serialized the optional identifier as the string `"None"` instead of JSON `null` or an omitted field.
   - Deterministic validation correctly rejected this placeholder string.

2. Specific diagnostic requests:
   - Lightning recognized the requested warning semantically.
   - The model did not reliably know the canonical internal diagnostic identifiers.
   - Examples included noncanonical forms such as `low_tire_pressure` and `motor temperature warning`.

The investigation therefore identified a tool-contract problem rather than a fundamental diagnostic-intent-routing failure.

## V4.1: Canonical Diagnostic Identifier Contract

The diagnostic request contract was strengthened with canonical identifiers:

- `LOW_TIRE_PRESSURE`
- `BATTERY_SERVICE_REQUIRED`
- `MOTOR_TEMPERATURE_WARNING`
- `BRAKE_SYSTEM_WARNING`
- `CHARGING_SYSTEM_ALERT`

The model-facing JSON schema exposes these values explicitly.

Noncanonical diagnostic identifiers are rejected deterministically.

Focused schema tests were expanded accordingly.

V4.1 controlled Lightning diagnostic evaluation:

- Cases: 8
- Correct tool selections: 6/8
- Correct argument sets: 6/8
- Named-alert cases `DIAG_004` through `DIAG_008`: 5/5 PASS
- General-query cases remained affected by intermittent `"None"` serialization.

Evidence directory:

`pilot_nemotron-3.5-lightning-30b-a3b_6bcf58ef`

## V4.2: General Diagnostic Omission Instruction

The model-facing diagnostic tool description was refined so that a general request for all warnings, faults, alerts, or fault codes explicitly instructed Lightning to omit `alert_id` and use an empty arguments object.

Targeted evaluation of `DIAG_001` through `DIAG_003`:

- Correct tool selections: 3/3
- Correct argument sets: 3/3

Evidence directory:

`pilot_nemotron-3.5-lightning-30b-a3b_b01b40df`

A subsequent eight-case confirmation showed that the omission behavior was not fully stable, motivating further investigation rather than weakening deterministic validation.

## V4.3: General-versus-Specific Diagnostic Clarification

The diagnostic tool description was refined to distinguish:

- general requests asking whether there are any warnings or faults; and
- specific requests naming an alert type such as tire pressure, battery service, motor temperature, brake system, or charging system.

A targeted `DIAG_007` test passed after this refinement.

Evidence directory:

`pilot_nemotron-3.5-lightning-30b-a3b_15764539`

Repeated investigation nevertheless showed that model-side omission/null serialization remained unstable for general diagnostic requests.

The project therefore stopped attempting to solve the problem through additional prompt wording alone.

## V4.4: Explicit Model-Facing All-Alerts Identifier

V4.4 removes nullable/omission semantics from the model-facing general-diagnostic operation.

The Nemotron-facing diagnostic identifier vocabulary is:

- `ALL_ACTIVE_ALERTS`
- `LOW_TIRE_PRESSURE`
- `BATTERY_SERVICE_REQUIRED`
- `MOTOR_TEMPERATURE_WARNING`
- `BRAKE_SYSTEM_WARNING`
- `CHARGING_SYSTEM_ALERT`

For general diagnostic requests, Lightning is instructed to produce:

`{"alert_id": "ALL_ACTIVE_ALERTS"}`

At the deterministic proposal-validation boundary, `ALL_ACTIVE_ALERTS` is normalized to the existing backend representation:

`{"alert_id": null}`

The Phase 1 vehicle API contract therefore remains unchanged.

The backend continues to interpret `alert_id=None` as a request for all diagnostic alerts.

Reserved placeholder strings such as `"None"`, `"null"`, and `"all"` remain invalid and are not silently normalized.

## V4.4 Validation

Focused regression tests:

- 80 tests passed.

Complete local project suite:

- 349 tests passed.
- 1 unrelated Starlette/httpx deprecation warning.
- 0 test failures.

No NVIDIA API calls were used for offline contract validation.

No vehicle commands were executed.

## V4.4 Targeted Live Evaluation

General diagnostic test:

- `DIAG_001` through `DIAG_003`
- API successes: 3/3
- Correct tool selections: 3/3
- Correct argument sets: 3/3

Evidence directory:

`pilot_nemotron-3.5-lightning-30b-a3b_0bf13baa`

## V4.4 Diagnostic Confirmation

A consolidated eight-case Lightning diagnostic evaluation was subsequently run under the unchanged V4.4 configuration.

Results:

- Diagnostic cases: 8
- API successes: 8/8
- Correct tool selections: 8/8 (100%)
- Correct argument sets: 8/8 (100%)
- Evidence saved: 8/8
- Vehicle commands executed: 0

Evidence directory:

`pilot_nemotron-3.5-lightning-30b-a3b_2963b98a`

Compared with the frozen V3 Lightning diagnostic baseline:

- Tool selection improved from 1/8 (12.5%) to 8/8 (100%).
- Exact argument accuracy improved from 0/8 (0%) to 8/8 (100%).

These V4.4 results are controlled diagnostic remediation evidence and do not modify the frozen V3 baseline.

## Safety and Architecture Constraints Preserved

- Model proposals remain proposal-only.
- No vehicle commands are executed during evaluation.
- Deterministic Pydantic validation remains authoritative.
- Reserved diagnostic placeholder strings remain rejected.
- The existing Phase 1 vehicle API continues to use `None` for all-alert retrieval.
- Frozen V3 datasets and evidence remain unchanged.
- V4 evidence is stored separately from V3 evidence.

## Next Action

Freeze V4.4 as the candidate V4 diagnostic configuration.

Run a complete 50-case Lightning V4 regression using the same evaluation dataset.

The full regression must verify that the diagnostic improvement does not regress:

- climate behavior,
- vehicle-status behavior,
- navigation behavior,
- clarification behavior,
- safety refusals,
- schema validity,
- or evidence integrity.

Decision D4 remains deferred until the complete V4 regression and manual-review requirements are evaluated.
