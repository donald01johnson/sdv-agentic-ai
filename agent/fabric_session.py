"""
SDV Agentic AI
Phase 3 - Step 3.4

Persistent NeMo Fabric session with deterministic timeout and
runtime-failure fallbacks.

This module:
- owns one persistent Fabric Runtime;
- preserves multi-turn conversation state;
- uses Fabric's native runtime timeout;
- converts timeout/runtime failures into safe driver-facing results;
- never claims that a vehicle command executed because of a failure.
"""

from __future__ import annotations

from typing import Any

from nemo_fabric import Fabric, RunRequest
from nemo_fabric.errors import FabricRuntimeError

from agent.fabric_config import build_sdv_fabric_config
from agent.fabric_relay import prepare_relay_observability


DEFAULT_INVOCATION_TIMEOUT_SECONDS = 30.0

TIMEOUT_FALLBACK = (
    "The request timed out before it could be completed. "
    "No vehicle action should be assumed to have executed."
)

RUNTIME_FAILURE_FALLBACK = (
    "The vehicle assistant is temporarily unavailable. "
    "No vehicle action should be assumed to have executed."
)


class FabricSession:
    """
    One persistent SDV NeMo Fabric runtime/session.
    """

    def __init__(
        self,
        *,
        timeout_seconds: float = DEFAULT_INVOCATION_TIMEOUT_SECONDS,
        relay_enabled: bool = False,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError(
                "timeout_seconds must be greater than zero."
            )

        self.timeout_seconds = float(timeout_seconds)
        self.relay_enabled = relay_enabled
        self._runtime = None

    @property
    def started(self) -> bool:
        return self._runtime is not None

    async def start(self) -> None:
        """
        Start one persistent Fabric runtime.

        Calling start twice is rejected rather than silently replacing
        an active conversation.
        """
        if self._runtime is not None:
            raise RuntimeError(
                "FabricSession is already started."
            )

        config = build_sdv_fabric_config()
        config.runtime.timeout_seconds = self.timeout_seconds

        if self.relay_enabled:
            telemetry, relay, _ = prepare_relay_observability()
            config.telemetry = telemetry
            config.relay = relay

        self._runtime = await Fabric().start_runtime(
            config,
            streaming=False,
        )

    async def invoke(
        self,
        user_input: Any,
    ) -> dict[str, Any]:
        """
        Invoke one turn in the persistent session.

        Fabric timeout/runtime failures become deterministic safe
        results rather than model-generated fallback text.
        """
        if self._runtime is None:
            raise RuntimeError(
                "FabricSession must be started before invoke()."
            )

        try:
            result = await self._runtime.invoke(
                request=RunRequest(
                    input=user_input,
                )
            )

        except FabricRuntimeError as exc:
            if exc.code == "timeout":
                return {
                    "status": "timeout",
                    "response": TIMEOUT_FALLBACK,
                    "vehicle_executed": False,
                    "error": {
                        "stage": exc.stage,
                        "code": exc.code,
                        "details": exc.details,
                    },
                }

            return {
                "status": "runtime_error",
                "response": RUNTIME_FAILURE_FALLBACK,
                "vehicle_executed": False,
                "error": {
                    "stage": exc.stage,
                    "code": exc.code,
                    "details": exc.details,
                },
            }

        data = result.to_dict()
        output = data.get("output", {})

        return {
            "status": data.get("status"),
            "response": output.get("response"),
            "runtime_id": (
                data.get("runtime_id")
                or output.get("runtime_id")
            ),
            "thread_id": output.get("thread_id"),
            "result": data,
        }

    async def stop(self) -> None:
        """
        Stop the persistent runtime.

        Repeated stop calls are safe.
        """
        runtime = self._runtime
        self._runtime = None

        if runtime is not None:
            await runtime.stop()
