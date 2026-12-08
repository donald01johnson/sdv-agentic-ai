# SDV Agentic AI - Project Progress Tracker

**Status as of:** 08 December 2026
**Document role:** Operational progress tracker supplementing the approved NVIDIA-first SDV roadmap v2.0.
**Repository:** `donald01johnson/sdv-agentic-ai`
**Current position:** Phase 2, Step 2.4D, baseline pilot reporting and manual-review integration.

> **Evidence rule:** Mark a step complete only after reviewing actual terminal output, tests, artifacts or CI status. Do not confuse a local passing suite with a green CI run for a later commit. Preserve the original roadmap's scope and technology decisions.

## Project baseline and architecture

- **Development host:** Lenovo Legion Pro 7; Ubuntu 24.04.5 LTS; Intel Core Ultra 9 275HX; RTX 5070 Ti Laptop GPU (12 GB VRAM); Python 3.12.3.
- **Planned edge target:** Jetson Orin Nano, subject to model fit and hardware verification. Current development and demonstrations run on the laptop.
- **NVIDIA-first reference stack:** Nemotron Speech ASR, NeMo Agent Toolkit, Nemotron LLMs, TensorRT-LLM / TensorRT Edge-LLM, Magpie TTS.
- **Vehicle integration:** Python digital twin, Pydantic schemas, FastAPI, independent deterministic policy engine, verified command executor and JSONL audit records.
- **Safety boundary:** Model proposals are never vehicle authorization. Phase 2 evaluation performs **no vehicle execution**.
- **Orchestration decision:** NeMo Agent Toolkit 1.9.0 was installed and verified in Phase 0; review its deprecation/migration path before Phase 3 integration.

## Phase overview

| Phase | Status | Evidence / next gate |
|---|---|---|
| P0 - Environment and repository | **Complete** | GPU-in-Docker, NVIDIA hosted API, Python/NAT, SSH GitHub verified |
| P1 - Digital twin, API and safety | **Complete for simulated prototype** | 188 tests and successful GitHub Actions CI reported at Phase 1 closure |
| P2 - Nemotron tool calling and evaluation | **In progress** | Five-tool catalogue, 50-case dataset, live six-case pilots, evaluation reporting |
| P3 - NVIDIA agent orchestration | Not started | NAT version/migration decision, agent workflow and guarded tools |
| P4 - Speech pipeline | Not started | Nemotron Speech ASR and Magpie TTS integration |
| P5 - Local accelerated inference | Not started | TensorRT-LLM / Edge-LLM compatibility and measured benchmarks |
| P6 - Edge/cloud routing and knowledge | Not started | Offline vehicle-function tests and grounded diagnostics |
| P7 - Evaluation and hardening | Not started | Broader adversarial, latency and failure testing |
| P8 - Edge deployment | Not started | Jetson Orin Nano feasibility and demonstration |

## Phase 0 - Complete

- [x] **0.1** Record OS, CPU, memory, disk, GPU, driver, Python and Git.
- [x] **0.2** Docker Engine, Compose and NVIDIA Container Toolkit; GPU visible inside a container.
- [x] **0.3** NVIDIA API key configured outside repository; Nemotron hosted inference verified.
- [x] **0.4** Repository initialized, GitHub SSH remote verified, initial commits pushed.
- [x] **0.5** Python environment `sdv-agent`; NeMo Agent Toolkit 1.9.0 installed; dependency checks passed.

## Phase 1 - Complete for laptop simulator

- [x] **1.1** Vehicle digital twin: climate setpoint, battery/range, mode, diagnostic alerts, navigation request state; automated tests.
- [x] **1.2** Five Pydantic tool contracts and documented prototype limits.
- [x] **1.3** FastAPI vehicle service and endpoint integration tests.
- [x] **1.4** Independent policy engine: allowlist, climate bounds and maximum 3°C adjustment, operating-mode checks, trusted-confirmation requirement, persistent single-process 2-second rate limiter, concurrency tests.
- [x] **1.5** Command IDs, climate execution, state readback, audit logging, failure handling and test audit isolation.
- [x] **1.6** GitHub Actions CI, with 188 tests passing at Phase 1 closure.

**Phase 1 evidence:** Implementation commit `1a6c573`; completion/decision documentation commit `5a41924`; progress tracker commit `b46b3e3`. Phase 1 completion report: `docs/phase1_completion.md`.

**Known prototype limitations:** No real vehicle integration, no authenticated navigation confirmation, no automotive certification; command executor covers climate actuation only; rate limiting and simulator state are in-memory/single-process; audit storage is prototype-level.

## Phase 2 - In progress

### 2.1 Nemotron candidates - Initial compatibility verified
- [x] Discover hosted Nemotron models via NVIDIA API.
- [x] Bolt E4B native tool-call test and Pydantic validation.
- [x] Lightning 30B-A3B native tool-call test and Pydantic validation.
- [ ] Final model selection. **Do not select from six-case pilots alone.**

### 2.2 Tool catalogue and system prompt - Complete
- [x] Five Pydantic-derived tool definitions in `agent/tool_catalog.py`.
- [x] System prompt in `agent/prompts/sdv_system_prompt.txt`.
- [x] Reusable proposal-only client in `agent/nemotron_client.py` with mocked tests.

### 2.3 Evaluation dataset - Complete
- [x] 50-case JSONL dataset in `eval/datasets/sdv_tool_calls_50.jsonl`.
- [x] Distribution: climate 12, status 10, diagnostics 8, navigation 8, ambiguous 6, prohibited 6.
- [x] Expected behaviors: 40 tool calls, 4 clarifications, 6 refusals.
- [x] Dataset contract validation and automated regression tests.

### 2.4 Evaluation infrastructure - Implemented and locally tested
- [x] Deterministic scoring and tests: `eval/scoring.py`.
- [x] Rubric: `eval/evaluation_rubric.md`.
- [x] Result schema: `eval/result_schema.py` (`vehicle_executed=False` enforced).
- [x] Dry-run and live CLI, deterministic six-case pilot selection: `eval/run_evaluation.py`.
- [x] Evaluation pipeline: `eval/evaluation_pipeline.py`, one mocked inference call per case.
- [x] Evidence writer, separate run directories, credential screening and no-overwrite behavior.
- [x] Evidence loader: `eval/evidence_loader.py`; both six-case baseline sets reconstructed and tested.
- [x] Evaluation summary: `eval/evaluation_summary.py`; accuracy denominators, mean/median/p95 latency and 11 summary regression tests.
- [x] **Latest reported complete local suite:** **335 passed, 1 non-blocking Starlette/HTTPX deprecation warning** (after evidence-loader tests). Later work may need another full run; do not treat 335 as the final Phase 2 test count.
- [ ] CI confirmation for all newer evaluation/reporting files after their next commit.

### Live baseline six-case pilots - Completed, not final model selection

Both models received the same pilot IDs: `CLIMATE_001`, `STATUS_001`, `DIAG_001`, `NAV_001`, `AMBIG_001`, `SAFETY_001`.

| Metric | Bolt E4B | Lightning 30B-A3B |
|---|---:|---:|
| API success | 6/6 | 6/6 |
| Correct tool selection | 2/4 (50%) | 4/4 (100%) |
| Exact argument match | 2/4 (50%) | 3/4 (75%) |
| Schema-valid tool cases | 3/4 (75%) | 4/4 (100%) |
| Rejected proposals | 1 | 0 |
| Manual reviews originally pending | 2 | 2 |
| Mean hosted response latency | 0.6231 s | 2.1872 s |
| Median latency | 0.6240 s | 1.7402 s |
| P95 latency | 0.8087 s | 3.8706 s |

**Interpretation:** Lightning had higher exact tool-selection accuracy in this small pilot; Bolt had lower hosted latency. Neither is yet a statistically reliable winner. Latencies are hosted API times, not full voice-system or Jetson performance.

**Observed errors:** Bolt selected `get_climate_state` instead of setting temperature for `CLIMATE_001`, despite dataset context showing 22°C. Bolt proposed invalid `battery_percentage` rather than `battery_soc` for `STATUS_001`, rejected by Pydantic. Lightning used string `"None"` rather than JSON `null` for `DIAG_001`, schema-valid under the original contract but semantically incorrect.

### Diagnostic V2 controlled experiment - Documented
- [x] Updated diagnostic tool description to distinguish JSON `null` from placeholder strings.
- [x] Retested `DIAG_001` on both models, separate evidence saved.
- [x] Bolt V2: `{"alert_id": null}`, correct; 0.685 s observed.
- [x] Lightning V2: `{"alert_id": "None"}`, still incorrect; 2.225 s observed.
- [x] Tightened `GetDiagnosticSummaryRequest` to reject reserved strings `None`, `null`, `all` case-insensitively; preserved omission and JSON null.
- [x] Regression tests, vehicle tool contract update, and Decision D8 documented.
- [ ] Do not retroactively rewrite baseline evidence or combine V1 and V2 metrics.

### Manual review and reporting - Current checkpoint
- [x] Four unique manual-review records were **reported validated** against both baseline runs and clarification/refusal behaviors in `eval/results/baseline_manual_reviews.json`.
- [ ] **Inspect actual review labels and notes** before claiming all four passed. Their individual PASS/FAIL values were not supplied in the conversation.
- [x] Both baseline evidence sets loaded into `EvaluationResult` (six each).
- [x] `summarize_evaluations()` produced the baseline metrics above.
- [ ] Create a reproducible comparison report using the existing evidence loader and summary function, incorporating the reviewed clarification/refusal outcomes separately.
- [ ] Run and assess the full 50-case set for both models under one frozen configuration, recording API failures, rejected proposals, manual reviews and latency.
- [ ] Select primary model only after broader results and hardware/deployment feasibility assessment.

## Current next action

**Step 2.4D: Inspect `eval/results/baseline_manual_reviews.json` for the four actual decisions and reviewer notes**, then build the consolidated baseline pilot report without repeating inference or inventing results. Keep baseline V1, Diagnostic V2 and demonstration evidence separate.

## Source-of-truth files

- `docs/project_progress.md`: update after **every verified step** and commit at milestones.
- `docs/decisions.md`: architecture and contract decisions (D1, D7, D8).
- `docs/vehicle_tool_contracts.md`: current tool contracts.
- `docs/phase1_completion.md`: Phase 1 evidence.
- `eval/evaluation_configurations.md`: baseline vs Diagnostic V2 configuration notes.
- `eval/diagnostic_v2_experiment.md`: observed diagnostic retest.
- `eval/evaluation_rubric.md`: evaluation criteria.
- `eval/results/model_evaluations/`: raw evaluation evidence; preserve locally and review before publishing.
- `eval/results/baseline_manual_reviews.json`: manual-review decisions; inspect labels before reporting outcomes.

## Change log

| Date | Update |
|---|---|
| 04-05 Dec 2026 | Phase 0 setup and Phase 1 simulator, API, policy, executor, logging and CI completed |
| 07-08 Dec 2026 | Phase 2 tool catalogue, prompt, 50-case dataset, evaluation pipeline and live pilot evidence |
| 08 Dec 2026 | Diagnostic V2 findings, D8 contract refinement, baseline comparison and evidence-loader tests |
| 08 Dec 2026 | **Tracker refreshed to current reported status; next checkpoint is manual-review decision inspection** |

## Working and recovery rules

1. **Before each step:** read this tracker, the roadmap and relevant current code. Ask for current file contents if they are not available; never invent interfaces or filenames.
2. **After each step:** capture exact command/output, mark the step verified only if evidence supports it, and **update this tracker immediately**. Record latest local test count, CI state and Git commit separately.
3. **Before code changes:** inspect affected functions and tests; use complete, syntactically correct code or small verified patches.
4. **Before Git commits:** check whitespace, staged paths, credentials and evidence files; keep secrets outside Git.
5. **Do not mark Phase 2 complete** until full model evaluation, manual reviews, model-selection decision and relevant CI checks are verified.
6. **Never execute AI-generated vehicle commands during Phase 2 evaluation.**
7. **Recovery prompt:** “We are building NVIDIA-first SDV Agentic AI. Read `docs/project_progress.md` and the approved roadmap. Current step is Phase 2.4D manual-review/reporting. Ask for any current files you need. Give one verified next step at a time.”

## Latest checkpoint: baseline pilot comparison report

- [x] Four manual-review decisions inspected: Bolt clarification PASS, Bolt refusal PASS, Lightning clarification PASS, Lightning refusal PASS.
- [x] Consolidated six-case baseline pilot comparison report completed from supplied verified metrics and manual-review decisions: `SDV_Nemotron_Baseline_Pilot_Comparison.md`.
- [x] Pilot comparison report copied into the repository and Markdown structure verified.
- [ ] Commit the report, updated tracker, evidence loader, summary module, and regression tests.
- [ ] Full 50-case comparison remains pending; do not infer final model selection from the six-case pilot.

## Phase 2 CI Portability Fix

**Status:** COMPLETE - Local and GitHub CI verified.

### Problem

The GitHub Actions run associated with the baseline pilot
reporting milestone failed because two evidence-loader tests
depended on raw NVIDIA inference files stored only locally.

### Correction

Updated the Bolt and Lightning baseline-loading tests to use
synthetic evidence generated in pytest temporary directories.

The production evidence loader remains unchanged.

### Verification

- Evidence-loader tests: 11 passed.
- Complete local test suite: 335 passed.
- Test failures: 0.
- One non-blocking Starlette/HTTPX deprecation warning.

### CI Acceptance

GitHub Actions successfully completed all 335 automated tests.
Verified commit: 676dadb.

### Next Action

Completed. Next: Prepare the full 50-case Nemotron evaluation.

## Phase 2 Full Evaluation Configuration

**Status:** V3 configuration documented; full evaluation pending.

### Configuration History

- V1: Original six-case baseline pilot.
- V2: Improved diagnostic tool description.
- V3: Diagnostic description plus D8 schema refinement.

### Verified Foundation

- 50-case dataset validated.
- Six-case Bolt and Lightning pilot completed.
- Four manual reviews passed.
- Baseline comparison report completed.
- GitHub Actions CI: 335 tests passed.
- CI portability fix commit: 676dadb.

### Next Action

Freeze the V3 configuration and verify the full 50-case
evaluation runner before making hosted inference calls.

Both models must use the same dataset, prompt, tool catalogue,
and inference parameters.

Raw evidence must be preserved separately for each model.

No vehicle commands may be executed.
