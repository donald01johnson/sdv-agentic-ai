# SDV Agentic AI - Project Progress Tracker

## Project Baseline

- Architecture: NVIDIA Agentic AI for Software-Defined Vehicles
- Development platform: Lenovo Legion Pro 7, RTX 5070 Ti
- Operating system: Ubuntu 24.04 LTS
- Planned edge target: NVIDIA Jetson Orin Nano
- Repository: donald01johnson/sdv-agentic-ai

## Phase 0: Development Environment

**Status:** COMPLETE

- GPU and CUDA verification
- Docker and NVIDIA Container Toolkit
- NVIDIA API access
- Nemotron hosted inference
- GitHub repository setup
- NVIDIA NeMo Agent Toolkit 1.9.0

## Phase 1: Vehicle Services and Safety

**Status:** COMPLETE

- Vehicle Digital Twin
- Pydantic Tool Schemas
- FastAPI Vehicle Service
- Independent Safety Policy
- Climate Rate Limiting
- Command Execution and Verification
- JSONL Audit Logging
- Automated Tests
- GitHub Actions CI

### Verification Baseline

- Automated tests: 188 passed
- GitHub Actions: SUCCESS
- Implementation commit: 1a6c573
- Documentation commit: 5a41924

## Phase 2: NVIDIA Nemotron Tool Calling

**Status:** NOT STARTED

### Planned Steps

- 2.1 Select NVIDIA Nemotron model
- 2.2 Define tool descriptions and system prompt
- 2.3 Build structured tool-calling evaluation dataset
- 2.4 Evaluate tool selection and argument generation

### Phase 2 Safety Rule

The AI model will generate tool proposals only.
Vehicle execution will remain disabled until tool-calling
accuracy and safety checks are completed.

## Remaining Phases

- Phase 3: NVIDIA Agent Orchestration
- Phase 4: Speech Recognition and Synthesis
- Phase 5: Local Accelerated Inference
- Phase 6: Edge/Cloud Routing
- Phase 7: Evaluation and Hardening
- Phase 8: Edge Deployment

## Current Project Position

Phase 2, Step 2.1

## Next Action

Select and evaluate an NVIDIA Nemotron model suitable for
structured vehicle tool calling.

## Project Working Rules

1. Follow the approved roadmap.
2. Complete one development step at a time.
3. Verify outputs before proceeding.
4. Preserve successful milestones in GitHub.
5. Never claim a test passed without execution evidence.
6. Keep the safety policy independent of the AI model.
7. Record architectural changes in docs/decisions.md.
