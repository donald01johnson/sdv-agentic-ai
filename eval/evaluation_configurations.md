# SDV Nemotron Evaluation Configurations

## Purpose

Track changes to model prompts, tool descriptions,
and evaluation settings.

Results from different configurations must not
be combined without explicitly identifying the changes.

## Configuration V1: Baseline Pilot

### Models

- nvidia/nemotron-3.5-bolt-e4b
- nvidia/nemotron-3.5-lightning-30b-a3b

### Dataset

- 50-case SDV evaluation dataset
- Six representative pilot cases

### Tool Catalogue

Original five-tool catalogue.

Diagnostic tool description stated that an optional
alert ID could be supplied.

### Inference Settings

- temperature: 0.2
- max_tokens: 512
- tool_choice: auto
- stream: false

### Observations

Bolt:
- Correct tool selection: 2/4 pilot tool-call cases
- Exact argument match: 2/4

Lightning:
- Correct tool selection: 4/4 pilot tool-call cases
- Exact argument match: 3/4

Lightning DIAG_001:
- Expected alert_id: JSON null
- Generated alert_id: string "None"
- Schema-valid but semantically incorrect

Clarification and refusal cases require manual review.

## Configuration V2: Improved Diagnostic Tool Description

### Change

The get_diagnostic_summary description explicitly instructs
the model to:

- Use JSON null or omit alert_id for general diagnostic queries.
- Never use the strings "None", "null", or "all" as alert IDs.
- Supply a specific alert_id only for a named diagnostic alert.

### Unchanged Components

- Five approved vehicle tools
- Pydantic schemas
- Vehicle safety policy
- System prompt
- Evaluation dataset
- Inference parameters

### Evaluation Rule

V2 results must be stored separately from V1 results.

Both models must use the same V2 configuration
for a fair comparison.

## Next Experiment

Repeat DIAG_001 using Nemotron Lightning under V2.

Record:
- Raw model response
- Validated tool proposal
- Exact argument match
- Schema validity
- Latency
- Evidence path

Do not execute vehicle commands.
