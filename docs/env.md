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
