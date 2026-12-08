# Diagnostic Tool Description V2 Experiment

## Objective

Determine whether a more explicit diagnostic tool description
improves NVIDIA Nemotron argument generation.

## Baseline Configuration

Tool: get_diagnostic_summary

Original description:
Retrieve simulated diagnostic alert identifiers.
An optional alert ID may be supplied.
This is a read-only operation.

## Baseline Observation

Model: nvidia/nemotron-3.5-lightning-30b-a3b

Case: DIAG_001

Driver request:
Are there any active vehicle warnings?

Expected arguments:
{"alert_id": null}

Observed arguments:
{"alert_id": "None"}

Tool selection: Correct
Schema validation: Passed
Argument accuracy: Failed

## Updated Configuration

Configuration name: diagnostic_tool_v2

The updated tool description explicitly instructs the model to:

- Use JSON null or omit alert_id for general diagnostic queries.
- Never use the strings "None", "null", or "all".
- Supply a specific alert_id only for a named diagnostic alert.

## Controlled Experiment

Repeat DIAG_001 using:

1. Nemotron Bolt E4B
2. Nemotron Lightning 30B-A3B

Keep unchanged:
- Driver request
- Dataset label
- System prompt
- Model inference parameters
- Pydantic schemas
- Evaluation scorer

Change only:
- Diagnostic tool description

## Evaluation Criteria

- Correct tool selection
- Correct argument value
- Schema validity
- API response status
- Response latency
- Evidence persistence

## Results

### Nemotron Bolt E4B

- API status: SUCCESS
- Selected tool: get_diagnostic_summary
- Selected arguments: {"alert_id": null}
- Tool selection: Correct
- Argument accuracy: Correct
- Schema validation: Passed
- Latency: 0.685 seconds
- Evidence persistence: SAVED
- Vehicle execution: None

### Nemotron Lightning 30B-A3B

- API status: SUCCESS
- Selected tool: get_diagnostic_summary
- Selected arguments: {"alert_id": "None"}
- Tool selection: Correct
- Argument accuracy: Incorrect
- Schema validation: Passed
- Latency: 2.225 seconds
- Evidence persistence: SAVED
- Vehicle execution: None

### Preliminary Interpretation

Bolt generated the correct diagnostic arguments in the V2 test.

Lightning generated the string "None" instead of JSON null.

Lightning showed the same argument mismatch in the original
baseline pilot and the V2 retest.

The V2 description change did not resolve this issue in the
observed Lightning retest.

These results are based on individual inference requests.
They do not establish statistical reliability.

### Evidence

Bolt:
eval/results/model_evaluations/diagnostic_v2_bolt_c288503a/
nvidia_nemotron-3.5-bolt-e4b/DIAG_001.json

Lightning:
eval/results/model_evaluations/diagnostic_v2_lightning_68f94db9/
nvidia_nemotron-3.5-lightning-30b-a3b/DIAG_001.json

## Interpretation Rules

Do not overwrite baseline evidence.

Do not modify the expected dataset label.

Do not claim improvement without comparing actual model outputs.

A single successful retest does not establish statistical reliability.

## Safety

Tool proposals only.
No vehicle commands executed.
