# Development Environment (recorded 04 Dec 2026, Step 0.1)

| Item | Value |
|---|---|
| Machine | Lenovo Legion Pro 7 |
| OS | Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic |
| CPU | Intel Core Ultra 9 275HX, 24 threads |
| RAM | 30 GiB (+8 GiB swap) |
| Disk free | 829 GB on / |
| GPU | NVIDIA GeForce RTX 5070 Ti Laptop GPU, 12227 MiB, compute capability 12.0 |
| Driver | 580.196.07 (max CUDA 13.0) |
| CUDA toolkit | Not installed on host (use NVIDIA containers) |
| Python | 3.12.3 |
| Git | 2.43.0 |
| Docker | 29.10.1 (Compose v5.8.1) |
| NVIDIA Container Toolkit | 1.20.2 (GPU in container verified) |

## Constraints
- 12 GB VRAM: local LLM must be ~4B-8B with INT4/FP4/FP8 quantization.
- Likely edge target: Jetson Orin Nano (8 GB shared) -> choose a model family with a small variant.

## Phase 5 Step 5.0 — Local inference preflight (16 Dec 2026)

### Hardware / host
| Item | Value |
|---|---|
| GPU | NVIDIA GeForce RTX 5070 Ti Laptop GPU, compute capability 12.0 (SM120, Blackwell RTX) |
| VRAM | 12,227 MiB total; 11,758 MiB free at idle |
| Driver / CUDA (driver) | 580.196.07 / CUDA 13.0 |
| Host nvcc | Not installed (containers supply CUDA toolkit) |
| System RAM | 30 GiB |
| Disk free (~) | 807 GB |
| Docker | 29.10.1 |
| NVIDIA Container Toolkit | 1.20.2; `nvidia` runtime registered; default runtime `runc` (use `--gpus all`) |

### Model fit finding
- Nemotron 3.5 Lightning (30B-A3B) does not fit 11.5 GiB free VRAM: NVIDIA Edge-LLM tutorial reports ~27.9 GB peak on DGX Spark; comparable 30B-A3B NVFP4 weights are ~18 GB. A smaller supported Nemotron must be selected under D5 (Step 5.1). Hosted Lightning remains the reference.

### NVIDIA runtime support findings (to be resolved at 5.1)
- TensorRT-LLM: official supported-hardware page lists data-centre Blackwell and DGX Spark, not GeForce RTX 50. A third-party Nov 2026 summary of TensorRT-LLM 1.4.0rc4 docs reports SM120 support for NVFP4, MXFP4, FP8 per-tensor, FP8 KV cache (not INT4 AWQ/GPTQ). Status: likely supported, unconfirmed officially; validate empirically at 5.3.
- TensorRT Edge-LLM: documented build targets are Thor, Orin and GB10. x86 RTX laptop GPU support not confirmed. Step 5.4 feasibility is an open D5 question.

### Model endpoint contract (inspected, unchanged)
- `agent/fabric_config.py`: `build_sdv_fabric_config(model: str = FABRIC_BASELINE_MODEL)`; `models={"default": ModelConfig(provider="nvidia", model=model, api_key_env="NVIDIA_API_KEY", base_url=NVIDIA_BASE_URL)}`; `NVIDIA_BASE_URL` is a module constant.
- Only caller: `agent/fabric_session.py:76` calls `build_sdv_fabric_config()` with no arguments.
- `agent/helix_evaluation.py:204` records the Lightning model ID as a literal.
- `agent/nemotron_client.py` (Phase 2 eval client): hard-coded `API_URL`; default model `nvidia/nemotron-3.5-bolt-e4b`.
- Implication for 5.5: base_url (and possibly provider/api_key_env) must become configuration-selectable; tools, policy and session contracts unchanged.
- Open: whether NeMo Fabric 0.7.1 `ModelConfig` accepts an OpenAI-compatible local provider — verify before 5.5.
