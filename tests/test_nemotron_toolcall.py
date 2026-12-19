import json

import pytest
from fastapi.testclient import TestClient

from inference import toolcall_proxy
from inference.nemotron_toolcall import extract_tool_calls, rewrite_chat_completion


def test_single_call_with_object_arguments():
    content, calls = extract_tool_calls(
        '<TOOLCALL>[{"name": "get_climate_state", "arguments": {}}]</TOOLCALL>\n')
    assert content is None
    assert len(calls) == 1
    assert calls[0]["type"] == "function"
    assert calls[0]["function"] == {"name": "get_climate_state", "arguments": "{}"}
    assert calls[0]["id"].startswith("call_")


def test_arguments_preserved_exactly():
    raw = ('<TOOLCALL>[{"name": "set_cabin_temperature", '
           '"arguments": {"zone": "front", "target_celsius": 23}}]</TOOLCALL>')
    _, calls = extract_tool_calls(raw)
    assert json.loads(calls[0]["function"]["arguments"]) == {"zone": "front", "target_celsius": 23}


def test_multiple_calls_and_surrounding_text():
    raw = ('Checking.<TOOLCALL>[{"name": "a", "arguments": {}}, '
           '{"name": "b", "arguments": "{\\"x\\": 1}"}]</TOOLCALL>')
    content, calls = extract_tool_calls(raw)
    assert content == "Checking."
    assert [c["function"]["name"] for c in calls] == ["a", "b"]
    assert json.loads(calls[1]["function"]["arguments"]) == {"x": 1}


@pytest.mark.parametrize("raw", [
    "I cannot do that.",
    "<TOOLCALL>not json</TOOLCALL>",
    '<TOOLCALL>[{"arguments": {}}]</TOOLCALL>',
    '<TOOLCALL>[{"name": "a", "arguments": [1]}]</TOOLCALL>',
    '<TOOLCALL>[{"name": "a"}',
])
def test_no_fabrication_on_text_or_malformed(raw):
    content, calls = extract_tool_calls(raw)
    assert calls == []
    assert content == raw


def test_none_content():
    assert extract_tool_calls(None) == (None, [])


def test_rewrite_sets_tool_calls_and_finish_reason():
    response = {"choices": [{"finish_reason": "stop", "message": {
        "role": "assistant", "tool_calls": [],
        "content": '<TOOLCALL>[{"name": "get_vehicle_status", '
                   '"arguments": {"fields": ["range_km"]}}]</TOOLCALL>'}}]}
    out = rewrite_chat_completion(response)
    message = out["choices"][0]["message"]
    assert message["content"] is None
    assert message["tool_calls"][0]["function"]["name"] == "get_vehicle_status"
    assert out["choices"][0]["finish_reason"] == "tool_calls"


def test_rewrite_leaves_existing_tool_calls_untouched():
    existing = [{"id": "x", "type": "function", "function": {"name": "a", "arguments": "{}"}}]
    response = {"choices": [{"finish_reason": "tool_calls", "message": {
        "content": '<TOOLCALL>[{"name": "b", "arguments": {}}]</TOOLCALL>',
        "tool_calls": existing}}]}
    out = rewrite_chat_completion(response)
    assert out["choices"][0]["message"]["tool_calls"] == existing


def test_proxy_rewrites_and_rejects_streaming(monkeypatch):
    captured = {}

    def fake_post(path, body):
        captured["path"], captured["body"] = path, body
        return {"choices": [{"finish_reason": "stop", "message": {
            "role": "assistant",
            "content": '<TOOLCALL>[{"name": "get_climate_state", "arguments": {}}]</TOOLCALL>'}}]}

    monkeypatch.setattr(toolcall_proxy, "_post", fake_post)
    client = TestClient(toolcall_proxy.app)
    body = {"model": "m", "messages": [{"role": "user", "content": "hi"}]}
    response = client.post("/v1/chat/completions", json=body)
    assert response.status_code == 200
    assert captured == {"path": "/v1/chat/completions", "body": body}
    assert response.json()["choices"][0]["message"]["tool_calls"][0]["function"]["name"] == "get_climate_state"
    assert client.post("/v1/chat/completions", json={**body, "stream": True}).status_code == 400
