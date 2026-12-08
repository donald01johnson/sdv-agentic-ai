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

