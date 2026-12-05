"""
SDV Agentic AI
Phase 1 - Step 1.4E

Climate Command Rate Limiter

Purpose:
Maintain persistent cooldown state for simulated
vehicle climate commands.

This component does not execute vehicle commands.
"""

import time

from threading import RLock
from typing import Callable


class ClimateRateLimiter:
    """
    Maintain a minimum interval between successful
    climate commands.

    The same instance must be shared across
    successive requests for one vehicle.
    """

    def __init__(
        self,
        min_interval: float = 2.0,
        clock: Callable[[], float] = time.monotonic,
    ):
        if min_interval < 0:
            raise ValueError(
                "Minimum interval cannot be negative."
            )

        self.min_interval = float(min_interval)
        self.clock = clock

        self.last_successful_command_time = None

        self.lock = RLock()

    def check(self) -> tuple[bool, float]:
        """
        Check whether a command is currently permitted.

        Returns:
            allowed: Whether the cooldown has expired.
            retry_after: Remaining wait time in seconds.

        This method does not update the cooldown.
        """

        with self.lock:

            if self.last_successful_command_time is None:
                return True, 0.0

            elapsed = (
                self.clock()
                - self.last_successful_command_time
            )

            remaining = self.min_interval - elapsed

            if remaining > 0:
                return False, remaining

            return True, 0.0

    def record_success(self) -> None:
        """
        Start a new cooldown after a successful command.
        """

        with self.lock:
            self.last_successful_command_time = self.clock()

    def reset(self) -> None:
        """
        Reset the limiter.

        Intended for controlled test setup.
        """

        with self.lock:
            self.last_successful_command_time = None


if __name__ == "__main__":

    limiter = ClimateRateLimiter(
        min_interval=2.0
    )

    print("\n=== CLIMATE RATE LIMITER DEMO ===")

    allowed, retry_after = limiter.check()

    print("First command allowed:", allowed)

    assert allowed is True

    limiter.record_success()

    allowed, retry_after = limiter.check()

    print("Immediate second command allowed:", allowed)
    print("Retry after:", round(retry_after, 2), "seconds")

    assert allowed is False

    time.sleep(2.1)

    allowed, retry_after = limiter.check()

    print("Command after cooldown allowed:", allowed)

    assert allowed is True

    print("\nPASS: Climate rate limiter demonstration.")
