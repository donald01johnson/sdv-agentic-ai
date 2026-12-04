# Python Development Environment

## Project
NVIDIA Agentic AI for Software-Defined Vehicles

## Development Machine
Lenovo Legion Pro 7

## Operating System
Ubuntu 24.04 LTS

## Python
Python 3.12.3

## Virtual Environment
sdv-agent/

## NVIDIA Agent Framework
NVIDIA NeMo Agent Toolkit 1.9.0

## Dependency Management
requirements-lock.txt contains the installed Python package versions.

## Environment Creation

```bash
python3 -m venv sdv-agent
source sdv-agent/bin/activate
python -m pip install -r requirements-lock.txt
```

## Verification

```bash
python --version
nat --help
python -m pip check
```

## Notes
- The virtual environment directory is excluded from Git.
- NVIDIA API credentials are stored outside the repository.
- NeMo Agent Toolkit is retained for the initial prototype.
- Future framework migration will follow the roadmap decision log.
