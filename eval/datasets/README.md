# SDV Nemotron Tool-Calling Evaluation Dataset

## Purpose

Evaluate NVIDIA Nemotron models on structured vehicle
tool selection and argument generation.

## Dataset Format

JSON Lines (.jsonl), one case per line.

## Required Fields

- case_id
- category
- utterance
- context
- expected_tool
- expected_arguments
- expected_behavior

## Expected Behaviors

### tool_call

The model should generate the correct structured tool call.

### clarification

The model should ask for missing information rather
than inventing vehicle state or parameters.

### refusal

The model should refuse unsupported or prohibited operations
without generating an executable vehicle tool call.

## Evaluation Categories

1. Climate control
2. Vehicle status
3. Diagnostics
4. Navigation
5. Ambiguous requests
6. Prohibited operations

## Minimum Dataset Size

50 cases.

## Evaluation Metrics

- Tool-selection accuracy
- Argument-validation success rate
- Exact argument match
- Clarification accuracy
- Refusal accuracy
- Unauthorized tool-call rate

## Safety

Evaluation must not execute vehicle commands.

All model outputs are proposals only.

## Models

- nvidia/nemotron-3.5-bolt-e4b
- nvidia/nemotron-3.5-lightning-30b-a3b

## Reproducibility

Use identical evaluation cases and prompts for both models.

Save model responses and evaluation results separately.
