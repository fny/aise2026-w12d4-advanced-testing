"""Main FastAPI application for restaurant order management."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from pydantic import BaseModel

from .routes import orders
from .database import database
from .faults import chaos_middleware, ChaosConfig, ChaosScenarios

app = FastAPI(
    title="Restaurant Order Management API",
    description="Manage restaurant orders with item-level status tracking",
    version="1.0.0",
)

# Chaos middleware (MUST be added before CORS)
app.add_middleware(BaseHTTPMiddleware, dispatch=chaos_middleware)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(orders.router)


@app.get("/")
def root():
    """Root endpoint - health check."""
    return {
        "service": "Restaurant Order Management API",
        "status": "healthy",
        "version": "1.0.0",
        "chaos_enabled": ChaosConfig.enabled
    }


@app.get("/health")
def health_check():
    """Detailed health check."""
    try:
        # Test database connection
        session = next(database.get_session())
        session.execute("SELECT 1")
        session.close()
        return {
            "status": "healthy",
            "database": "connected",
            "chaos": {
                "enabled": ChaosConfig.enabled,
                "p_error": ChaosConfig.p_error,
                "p_slow": ChaosConfig.p_slow,
                "slow_ms": ChaosConfig.slow_ms
            }
        }
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}


# Chaos control models
class ChaosConfigUpdate(BaseModel):
    """Schema for updating chaos configuration."""
    enabled: bool
    p_error: float = 0.0
    p_slow: float = 0.0
    slow_ms_min: int = 200
    slow_ms_max: int = 800


@app.get("/chaos")
def get_chaos_config():
    """Get current chaos configuration."""
    return {
        "enabled": ChaosConfig.enabled,
        "p_error": ChaosConfig.p_error,
        "p_slow": ChaosConfig.p_slow,
        "slow_ms": ChaosConfig.slow_ms
    }


@app.post("/chaos/config")
def set_chaos_config(config: ChaosConfigUpdate):
    """
    Configure chaos middleware.

    Example: Enable 15% errors and 30% latency
    ```json
    {
        "enabled": true,
        "p_error": 0.15,
        "p_slow": 0.30,
        "slow_ms_min": 200,
        "slow_ms_max": 800
    }
    ```
    """
    if config.enabled:
        ChaosConfig.enable(
            p_error=config.p_error,
            p_slow=config.p_slow,
            slow_ms=(config.slow_ms_min, config.slow_ms_max)
        )
    else:
        ChaosConfig.disable()

    return get_chaos_config()


@app.post("/chaos/scenario/{scenario}")
def set_chaos_scenario(scenario: str):
    """
    Apply a predefined chaos scenario.

    Available scenarios:
    - baseline: No chaos
    - moderate_errors: 15% error rate
    - moderate_latency: 30% requests slow (200-800ms)
    - mixed_chaos: 10% errors + 20% latency
    - extreme_errors: 50% error rate
    - extreme_latency: 50% requests very slow (500-2000ms)
    - disaster: 30% errors + 40% high latency
    """
    scenarios = {
        "baseline": ChaosScenarios.baseline,
        "moderate_errors": ChaosScenarios.moderate_errors,
        "moderate_latency": ChaosScenarios.moderate_latency,
        "mixed_chaos": ChaosScenarios.mixed_chaos,
        "extreme_errors": ChaosScenarios.extreme_errors,
        "extreme_latency": ChaosScenarios.extreme_latency,
        "disaster": ChaosScenarios.disaster,
    }

    if scenario not in scenarios:
        return {"error": f"Unknown scenario: {scenario}", "available": list(scenarios.keys())}, 400

    scenarios[scenario]()
    return {
        "scenario": scenario,
        "config": get_chaos_config()
    }


@app.post("/chaos/reset")
def reset_chaos():
    """Reset chaos to disabled state."""
    ChaosConfig.reset()
    return get_chaos_config()
