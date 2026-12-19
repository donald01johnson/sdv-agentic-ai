import json

import httpx
import pytest

from agent import nemotron_client

LOCAL_MODEL = "NVIDIA-Nemotron-Nano-9B-v2-NVFP4-local"


def _capture(monkeypatch):
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["headers"] = dict(request.headers)
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {
            "role": "assistant", "content": "OK", "tool_calls": []}}]})

    original = httpx.Client

    def factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return original(*args, **kwargs)

    monkeypatch.setattr(nemotron_client.httpx, "Client", factory)
    return captured


def test_local_model_uses_loopback_and_never_sends_key(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "must-not-be-sent")
    monkeypatch.delenv("SDV_LOCAL_LLM_URL", raising=False)
    captured = _capture(monkeypatch)
    nemotron_client.generate_tool_proposals("What is my range?", model=LOCAL_MODEL)
    assert captured["url"] == "http://127.0.0.1:8356/v1/chat/completions"
    assert "authorization" not in {k.lower() for k in captured["headers"]}
    assert captured["body"]["model"] == LOCAL_MODEL
    assert captured["body"]["messages"][0]["content"].startswith("/no_think\n")


def test_local_model_works_without_nvidia_key(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("SDV_LOCAL_LLM_URL", raising=False)
    captured = _capture(monkeypatch)
    nemotron_client.generate_tool_proposals("What is my range?", model=LOCAL_MODEL)
    assert captured["url"].startswith("http://127.0.0.1:8356/")


def test_local_url_must_be_loopback(monkeypatch):
    monkeypatch.setenv("SDV_LOCAL_LLM_URL", "http://example.com/v1/chat/completions")
    captured = _capture(monkeypatch)
    with pytest.raises(ValueError):
        nemotron_client.generate_tool_proposals("What is my range?", model=LOCAL_MODEL)
    assert captured == {}


def test_hosted_path_unchanged(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")
    captured = _capture(monkeypatch)
    nemotron_client.generate_tool_proposals(
        "What is my range?", model="nvidia/nemotron-3.5-lightning-30b-a3b")
    assert captured["url"] == nemotron_client.API_URL
    assert captured["headers"]["authorization"] == "Bearer test-key"
    assert not captured["body"]["messages"][0]["content"].startswith("/no_think")
