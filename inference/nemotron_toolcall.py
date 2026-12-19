"""Format-only adapter for Nemotron Nano v2 <TOOLCALL> output.

Converts '<TOOLCALL>[{"name": ..., "arguments": {...}}]</TOOLCALL>' in message content
into OpenAI-style tool_calls. It never invents, renames, filters or validates tools;
that remains the job of the existing tool schemas and policy boundary. Malformed
blocks are left untouched in content (fail closed: no tool call is produced).
"""
from __future__ import annotations

import json
import re
import uuid
from typing import Any

_BLOCK = re.compile(r"<TOOLCALL>(.*?)</TOOLCALL>", re.DOTALL)


def extract_tool_calls(content: str | None) -> tuple[str | None, list[dict[str, Any]]]:
    """Return (remaining_content, tool_calls). On any malformed block: (content, [])."""
    if not content or "<TOOLCALL>" not in content:
        return content, []
    matches = list(_BLOCK.finditer(content))
    if not matches:
        return content, []
    calls: list[dict[str, Any]] = []
    for match in matches:
        try:
            payload = json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            return content, []
        if isinstance(payload, dict):
            payload = [payload]
        if not isinstance(payload, list):
            return content, []
        for item in payload:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"]:
                return content, []
            args = item.get("arguments", {})
            if isinstance(args, str):
                try:
                    args = json.loads(args) if args.strip() else {}
                except json.JSONDecodeError:
                    return content, []
            if not isinstance(args, dict):
                return content, []
            calls.append({
                "id": f"call_{uuid.uuid4().hex[:24]}",
                "type": "function",
                "function": {"name": item["name"], "arguments": json.dumps(args)},
            })
    remaining = _BLOCK.sub("", content).strip()
    return (remaining or None), calls


def rewrite_chat_completion(response: dict[str, Any]) -> dict[str, Any]:
    """Rewrite each choice's <TOOLCALL> content into tool_calls; existing tool_calls win."""
    for choice in response.get("choices", []):
        message = choice.get("message") or {}
        if message.get("tool_calls"):
            continue
        content, calls = extract_tool_calls(message.get("content"))
        if calls:
            message["content"] = content
            message["tool_calls"] = calls
            if choice.get("finish_reason") == "stop":
                choice["finish_reason"] = "tool_calls"
    return response
