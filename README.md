# NVIDIA Agentic AI for Software-Defined Vehicles

## Project Overview

Development of a voice-driven Agentic AI assistant for
Software-Defined Vehicles (SDVs).

The system will interpret driver requests, reason using NVIDIA
Nemotron models, and interact with simulated vehicle services
through policy-controlled tools.

## Primary NVIDIA Technology Stack

1. NVIDIA Nemotron Speech - Automatic Speech Recognition
2. NVIDIA NeMo Agent Toolkit - Agent Orchestration
3. NVIDIA Nemotron - Language Model
4. NVIDIA TensorRT-LLM / TensorRT Edge-LLM - Inference
5. NVIDIA Magpie TTS - Speech Synthesis

## Development Platform

- Lenovo Legion Pro 7
- Ubuntu 24.04 LTS
- NVIDIA RTX 5070 Ti Laptop GPU
- Docker with NVIDIA Container Toolkit

## Planned Edge Platform

NVIDIA Jetson Orin Nano (subject to feasibility testing).

## Current Development Phase

Phase 0: Environment Setup

Completed:
- Step 0.1: Hardware verification
- Step 0.2: Docker and GPU integration
- Step 0.3: NVIDIA API and Nemotron inference

Next:
- Step 0.4: Project repository setup

## Safety Principle

The language model cannot directly control vehicle hardware.

All vehicle commands must pass through a deterministic
policy engine and approved vehicle service APIs.
