"""
SDV Agentic AI
Phase 1 - Step 1.4E-2E

Automated Rate Limiter Tests
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from tempfile import TemporaryDirectory

import pytest

from audit.audit_logger import VehicleAuditLogger
from execution.command_executor import VehicleCommandExecutor
from policy.policy_engine import VehiclePolicyEngine
from policy.rate_limiter import ClimateRateLimiter
from vehicle_twin.vehicle_state import VehicleState


class FakeClock:
    """Controllable monotonic clock for deterministic testing."""

    def __init__(self):
        self.current = 100.0

    def __call__(self):
        return self.current

    def advance(self, seconds):
        self.current += seconds


@pytest.fixture
def setup_rate_limited_executor(tmp_path):

    clock = FakeClock()

    vehicle = VehicleState()

    limiter = ClimateRateLimiter(
        min_interval=2.0,
        clock=clock,
    )

    logger = VehicleAuditLogger(
        str(tmp_path / "rate_limit_audit.jsonl")
    )

    executor = VehicleCommandExecutor(
        vehicle=vehicle,
        policy_engine=VehiclePolicyEngine(),
        audit_logger=logger,
        rate_limiter=limiter,
    )

    return clock, vehicle, limiter, logger, executor


def climate_command(executor, temperature):

    return executor.execute(
        "set_cabin_temperature",
        {
            "zone": "front",
            "target_celsius": temperature,
        },
    )


def test_first_command_allowed(setup_rate_limited_executor):

    clock, vehicle, limiter, logger, executor = (
        setup_rate_limited_executor
    )

    result = climate_command(executor, 23.0)

    assert result.success is True
    assert result.execution_status == "SUCCESS"
    assert vehicle.target_temperature == 23.0


def test_immediate_second_command_denied(
    setup_rate_limited_executor,
):

    clock, vehicle, limiter, logger, executor = (
        setup_rate_limited_executor
    )

    first = climate_command(executor, 23.0)
    second = climate_command(executor, 24.0)

    assert first.success is True
    assert second.success is False

    assert second.execution_status == "DENIED"
    assert vehicle.target_temperature == 23.0

    assert len(logger.read_records()) == 2


def test_command_allowed_after_cooldown(
    setup_rate_limited_executor,
):

    clock, vehicle, limiter, logger, executor = (
        setup_rate_limited_executor
    )

    climate_command(executor, 23.0)

    clock.advance(2.0)

    result = climate_command(executor, 24.0)

    assert result.success is True
    assert vehicle.target_temperature == 24.0


def test_denied_command_does_not_reset_cooldown(
    setup_rate_limited_executor,
):

    clock, vehicle, limiter, logger, executor = (
        setup_rate_limited_executor
    )

    climate_command(executor, 23.0)

    clock.advance(1.0)

    denied = climate_command(executor, 24.0)

    assert denied.execution_status == "DENIED"

    clock.advance(1.0)

    allowed = climate_command(executor, 24.0)

    assert allowed.success is True


def test_shared_limiter_across_executors(
    setup_rate_limited_executor,
):

    clock, vehicle, limiter, logger, executor1 = (
        setup_rate_limited_executor
    )

    executor2 = VehicleCommandExecutor(
        vehicle=vehicle,
        policy_engine=VehiclePolicyEngine(),
        audit_logger=logger,
        rate_limiter=limiter,
    )

    first = climate_command(executor1, 23.0)
    second = climate_command(executor2, 24.0)

    assert first.success is True
    assert second.execution_status == "DENIED"
    assert vehicle.target_temperature == 23.0


def test_concurrent_commands_do_not_bypass_limit(
    setup_rate_limited_executor,
):

    clock, vehicle, limiter, logger, executor = (
        setup_rate_limited_executor
    )

    barrier = Barrier(3)

    def worker(target):

        barrier.wait()

        return climate_command(
            executor,
            target,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:

        future1 = pool.submit(worker, 23.0)
        future2 = pool.submit(worker, 24.0)

        barrier.wait()

        result1 = future1.result()
        result2 = future2.result()

    results = [result1, result2]

    successes = sum(
        result.success
        for result in results
    )

    denials = sum(
        result.execution_status == "DENIED"
        for result in results
    )

    assert successes == 1
    assert denials == 1

    assert len(logger.read_records()) == 2


def test_rate_limited_command_audited(
    setup_rate_limited_executor,
):

    clock, vehicle, limiter, logger, executor = (
        setup_rate_limited_executor
    )

    climate_command(executor, 23.0)

    denied = climate_command(executor, 24.0)

    records = logger.read_records()

    assert len(records) == 2

    assert records[0]["execution_status"] == "SUCCESS"
    assert records[1]["execution_status"] == "DENIED"

    assert (
        records[1]["policy_reason"]
        == "Climate command rate limit exceeded."
    )

    assert (
        records[1]["command_id"]
        == denied.command_id
    )


def test_rate_limiter_reset():

    clock = FakeClock()

    limiter = ClimateRateLimiter(
        min_interval=2.0,
        clock=clock,
    )

    limiter.record_success()

    allowed, _ = limiter.check()

    assert allowed is False

    limiter.reset()

    allowed, retry_after = limiter.check()

    assert allowed is True
    assert retry_after == 0.0
