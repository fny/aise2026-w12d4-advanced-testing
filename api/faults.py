"""
Chaos engineering middleware for fault injection.

Allows injecting random errors and latency to test resilience.
"""

import random
import asyncio
from fastapi import Request
from starlette.responses import JSONResponse


class ChaosConfig:
    """
    Configuration for chaos middleware.

    Attributes:
        enabled: Whether chaos is enabled
        p_error: Probability of error injection (0.0-1.0)
        p_slow: Probability of latency injection (0.0-1.0)
        slow_ms: Tuple of (min_ms, max_ms) for latency injection
    """
    enabled = False
    p_error = 0.0
    p_slow = 0.0
    slow_ms = (200, 800)

    @classmethod
    def enable(cls, p_error: float = 0.0, p_slow: float = 0.0, slow_ms: tuple = (200, 800)):
        """Enable chaos with specified probabilities."""
        cls.enabled = True
        cls.p_error = p_error
        cls.p_slow = p_slow
        cls.slow_ms = slow_ms

    @classmethod
    def disable(cls):
        """Disable all chaos."""
        cls.enabled = False

    @classmethod
    def reset(cls):
        """Reset to default configuration."""
        cls.enabled = False
        cls.p_error = 0.0
        cls.p_slow = 0.0
        cls.slow_ms = (200, 800)


async def chaos_middleware(request: Request, call_next):
    """
    Middleware that randomly injects faults.

    - With probability p_error: returns 503 error
    - With probability p_slow: adds latency delay
    """
    if ChaosConfig.enabled:
        r = random.random()

        # Inject error
        if r < ChaosConfig.p_error:
            return JSONResponse(
                {"error": "chaos_injected", "detail": "Simulated service failure"},
                status_code=503
            )

        # Inject latency
        if r < ChaosConfig.p_error + ChaosConfig.p_slow:
            delay_ms = random.uniform(*ChaosConfig.slow_ms)
            await asyncio.sleep(delay_ms / 1000)

    return await call_next(request)


# Predefined chaos scenarios
class ChaosScenarios:
    """Common chaos engineering scenarios."""

    @staticmethod
    def baseline():
        """No chaos - baseline performance."""
        ChaosConfig.disable()

    @staticmethod
    def moderate_errors():
        """15% error rate, no latency."""
        ChaosConfig.enable(p_error=0.15, p_slow=0.0)

    @staticmethod
    def moderate_latency():
        """30% requests slow (200-800ms)."""
        ChaosConfig.enable(p_error=0.0, p_slow=0.30, slow_ms=(200, 800))

    @staticmethod
    def mixed_chaos():
        """10% errors + 20% latency."""
        ChaosConfig.enable(p_error=0.10, p_slow=0.20, slow_ms=(300, 1000))

    @staticmethod
    def extreme_errors():
        """50% error rate."""
        ChaosConfig.enable(p_error=0.50, p_slow=0.0)

    @staticmethod
    def extreme_latency():
        """50% requests very slow (500-2000ms)."""
        ChaosConfig.enable(p_error=0.0, p_slow=0.50, slow_ms=(500, 2000))

    @staticmethod
    def disaster():
        """30% errors + 40% high latency."""
        ChaosConfig.enable(p_error=0.30, p_slow=0.40, slow_ms=(1000, 3000))
