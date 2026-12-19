"""Loopback-only OpenAI-compatible proxy in front of the local trtllm-serve endpoint.

Only rewrites Nemotron <TOOLCALL> text into tool_calls (format change only).
Run: uvicorn inference.toolcall_proxy:app --host 127.0.0.1 --port 8356
Upstream: SDV_LOCAL_LLM_UPSTREAM (default http://127.0.0.1:8355).
"""
from __future__ import annotations

import os
from typing import Any

import httpx
from fastapi import Body, FastAPI, HTTPException

from inference.nemotron_toolcall import rewrite_chat_completion

UPSTREAM_ENV = "SDV_LOCAL_LLM_UPSTREAM"
DEFAULT_UPSTREAM = "http://127.0.0.1:8355"
TIMEOUT_S = 120.0

app = FastAPI(title="sdv-local-llm-toolcall-proxy")


def _upstream() -> str:
    return os.environ.get(UPSTREAM_ENV, DEFAULT_UPSTREAM).rstrip("/")


def _post(path: str, body: dict[str, Any]) -> dict[str, Any]:
    with httpx.Client(timeout=TIMEOUT_S) as client:
        response = client.post(f"{_upstream()}{path}", json=body)
        response.raise_for_status()
        return response.json()


@app.get("/health")
def health() -> dict[str, str]:
    try:
        with httpx.Client(timeout=10.0) as client:
            ok = client.get(f"{_upstream()}/health").status_code == 200
    except httpx.HTTPError:
        ok = False
    if not ok:
        raise HTTPException(status_code=503, detail="upstream unavailable")
    return {"status": "ok"}


@app.get("/v1/models")
def models() -> dict[str, Any]:
    with httpx.Client(timeout=30.0) as client:
        response = client.get(f"{_upstream()}/v1/models")
        response.raise_for_status()
        return response.json()


@app.post("/v1/chat/completions")
def chat_completions(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    if body.get("stream"):
        raise HTTPException(status_code=400, detail="streaming is not supported by the SDV tool-call proxy")
    try:
        response = _post("/v1/chat/completions", body)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text[:500])
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"upstream error: {type(exc).__name__}")
    return rewrite_chat_completion(response)
