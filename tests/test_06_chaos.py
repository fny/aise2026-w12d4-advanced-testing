"""
Chaos engineering tests - Testing system resilience under failure.

These tests focus on:
- System behavior under error injection
- Latency tolerance
- Retry logic effectiveness
- Degradation patterns
- Recovery from failures

Run these tests:
  Local:  pytest tests/test_06_chaos.py -v
  Docker: docker run --rm restaurant-order-api:latest pytest tests/test_06_chaos.py -v
"""

import pytest
import time
from fastapi.testclient import TestClient
from api.main import app
from api.faults import ChaosConfig, ChaosScenarios


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_chaos():
    """Reset chaos config before each test."""
    ChaosConfig.reset()
    yield
    ChaosConfig.reset()


class TestChaosConfiguration:
    """Test chaos configuration endpoints."""

    def test_get_chaos_config_default(self, client):
        """Test default chaos configuration."""
        response = client.get("/chaos")
        assert response.status_code == 200

        data = response.json()
        assert data["enabled"] is False
        assert data["p_error"] == 0.0
        assert data["p_slow"] == 0.0

    def test_enable_chaos(self, client):
        """Test enabling chaos."""
        response = client.post("/chaos/config", json={
            "enabled": True,
            "p_error": 0.2,
            "p_slow": 0.3,
            "slow_ms_min": 100,
            "slow_ms_max": 500
        })
        assert response.status_code == 200

        data = response.json()
        assert data["enabled"] is True
        assert data["p_error"] == 0.2
        assert data["p_slow"] == 0.3
        assert data["slow_ms"] == [100, 500]

    def test_disable_chaos(self, client):
        """Test disabling chaos."""
        # Enable first
        client.post("/chaos/config", json={"enabled": True, "p_error": 0.5})

        # Then disable
        response = client.post("/chaos/config", json={"enabled": False})
        assert response.status_code == 200

        data = response.json()
        assert data["enabled"] is False

    def test_reset_chaos(self, client):
        """Test resetting chaos to defaults."""
        # Enable with custom settings
        client.post("/chaos/config", json={
            "enabled": True,
            "p_error": 0.5,
            "p_slow": 0.5
        })

        # Reset
        response = client.post("/chaos/reset")
        assert response.status_code == 200

        data = response.json()
        assert data["enabled"] is False
        assert data["p_error"] == 0.0
        assert data["p_slow"] == 0.0


class TestChaosScenariosEndpoint:
    """Test predefined chaos scenarios."""

    def test_baseline_scenario(self, client):
        """Test baseline scenario (no chaos)."""
        response = client.post("/chaos/scenario/baseline")
        assert response.status_code == 200

        data = response.json()
        assert data["scenario"] == "baseline"
        assert data["config"]["enabled"] is False

    def test_moderate_errors_scenario(self, client):
        """Test moderate errors scenario."""
        response = client.post("/chaos/scenario/moderate_errors")
        assert response.status_code == 200

        data = response.json()
        assert data["scenario"] == "moderate_errors"
        assert data["config"]["enabled"] is True
        assert data["config"]["p_error"] == 0.15

    def test_mixed_chaos_scenario(self, client):
        """Test mixed chaos scenario."""
        response = client.post("/chaos/scenario/mixed_chaos")
        assert response.status_code == 200

        data = response.json()
        assert data["scenario"] == "mixed_chaos"
        assert data["config"]["enabled"] is True
        assert data["config"]["p_error"] == 0.10
        assert data["config"]["p_slow"] == 0.20

    def test_invalid_scenario(self, client):
        """Test requesting invalid scenario."""
        response = client.post("/chaos/scenario/invalid")
        assert response.status_code == 400


class TestErrorInjection:
    """Test error injection behavior."""

    def test_baseline_no_errors(self, client):
        """Test baseline - all requests succeed."""
        ChaosScenarios.baseline()

        # Make 20 requests
        results = []
        for _ in range(20):
            response = client.post("/orders", json={
                "items": [{"item_name": "Test"}]
            })
            results.append(response.status_code)

        # All should succeed
        assert all(status == 201 for status in results)

    def test_error_injection_occurs(self, client):
        """Test that errors are injected when enabled."""
        # Enable high error rate
        ChaosConfig.enable(p_error=0.5, p_slow=0.0)

        # Make many requests
        results = []
        for _ in range(50):
            response = client.post("/orders", json={
                "items": [{"item_name": "Test"}]
            })
            results.append(response.status_code)

        # Should have mix of success (201) and errors (503)
        success_count = sum(1 for s in results if s == 201)
        error_count = sum(1 for s in results if s == 503)

        assert error_count > 0, "Expected some errors to be injected"
        assert success_count > 0, "Expected some requests to succeed"

        # With p_error=0.5, expect roughly 40-60% errors
        error_rate = error_count / len(results)
        assert 0.3 < error_rate < 0.7, f"Error rate {error_rate} outside expected range"

    def test_error_response_format(self, client):
        """Test that error responses have correct format."""
        ChaosConfig.enable(p_error=1.0)  # 100% errors

        response = client.get("/orders")

        # Should get 503 error
        if response.status_code == 503:
            data = response.json()
            assert "error" in data
            assert data["error"] == "chaos_injected"


class TestLatencyInjection:
    """Test latency injection behavior."""

    def test_baseline_fast(self, client):
        """Test baseline - requests are fast."""
        ChaosScenarios.baseline()

        start = time.time()
        for _ in range(10):
            client.get("/")
        elapsed = time.time() - start

        # Should be very fast (< 1 second for 10 requests)
        assert elapsed < 1.0

    def test_latency_injection_occurs(self, client):
        """Test that latency is injected when enabled."""
        # Enable 100% slow requests (500-1000ms)
        ChaosConfig.enable(p_error=0.0, p_slow=1.0, slow_ms=(500, 1000))

        # Make a few requests and measure time
        times = []
        for _ in range(5):
            start = time.time()
            response = client.get("/")
            elapsed = (time.time() - start) * 1000  # Convert to ms
            times.append(elapsed)
            assert response.status_code == 200

        # Average should be in the 500-1000ms range
        avg_time = sum(times) / len(times)
        assert avg_time > 400, f"Expected latency, but average was only {avg_time}ms"

    def test_mixed_latency(self, client):
        """Test mix of fast and slow requests."""
        # Enable 50% slow requests
        ChaosConfig.enable(p_error=0.0, p_slow=0.5, slow_ms=(300, 500))

        times = []
        for _ in range(20):
            start = time.time()
            client.get("/")
            elapsed = (time.time() - start) * 1000
            times.append(elapsed)

        # Should have mix of fast (<100ms) and slow (>300ms)
        fast_count = sum(1 for t in times if t < 100)
        slow_count = sum(1 for t in times if t > 200)

        assert fast_count > 0, "Expected some fast requests"
        assert slow_count > 0, "Expected some slow requests"


class TestResilienceTesting:
    """Test system resilience under chaos."""

    def test_health_check_under_chaos(self, client):
        """Test that health check still works under chaos."""
        ChaosScenarios.moderate_errors()

        # Health check should eventually succeed
        for _ in range(10):
            response = client.get("/health")
            if response.status_code == 200:
                break
        else:
            pytest.fail("Health check never succeeded")

    def test_order_creation_with_retries(self, client):
        """Test that retries can overcome chaos."""
        ChaosConfig.enable(p_error=0.5, p_slow=0.0)

        # Implement simple retry logic
        max_retries = 5
        for attempt in range(max_retries):
            response = client.post("/orders", json={
                "items": [{"item_name": "Resilient Order"}]
            })

            if response.status_code == 201:
                # Success!
                return
            elif response.status_code == 503:
                # Chaos error, retry
                continue

        pytest.fail("Failed to create order after retries")

    def test_read_operations_resilience(self, client):
        """Test that read operations can handle chaos."""
        # First create an order without chaos
        ChaosScenarios.baseline()
        order = client.post("/orders", json={
            "items": [{"item_name": "Test"}]
        }).json()

        # Enable chaos
        ChaosConfig.enable(p_error=0.3, p_slow=0.3)

        # Try to read with retries
        success = False
        for _ in range(10):
            response = client.get(f"/orders/{order['id']}")
            if response.status_code == 200:
                success = True
                break

        assert success, "Failed to read order even with retries"


class TestDegradationPatterns:
    """Test system degradation under stress."""

    def test_moderate_chaos_acceptable(self, client):
        """Test system handles moderate chaos acceptably."""
        ChaosScenarios.moderate_errors()

        # Make 30 requests
        success_count = 0
        for _ in range(30):
            response = client.post("/orders", json={
                "items": [{"item_name": "Test"}]
            })
            if response.status_code == 201:
                success_count += 1

        # With 15% error rate, expect at least 70% success
        success_rate = success_count / 30
        assert success_rate > 0.70, f"Success rate too low: {success_rate}"

    def test_extreme_chaos_partial_availability(self, client):
        """Test system maintains partial availability under extreme chaos."""
        ChaosScenarios.extreme_errors()

        # With 50% error rate, should still get some successes
        success_count = 0
        for _ in range(50):
            response = client.get("/")
            if response.status_code == 200:
                success_count += 1

        # Even with 50% errors, expect some successes
        assert success_count > 10, "System completely unavailable"


class TestChaosInHealthCheck:
    """Test chaos status in health check."""

    def test_health_shows_chaos_status(self, client):
        """Test that health endpoint shows chaos configuration."""
        # Enable chaos
        ChaosConfig.enable(p_error=0.2, p_slow=0.3)

        # Check health (may need retries due to chaos)
        for _ in range(5):
            response = client.get("/health")
            if response.status_code == 200:
                data = response.json()
                assert "chaos" in data
                assert data["chaos"]["enabled"] is True
                assert data["chaos"]["p_error"] == 0.2
                assert data["chaos"]["p_slow"] == 0.3
                break
        else:
            pytest.fail("Could not get health check")

    def test_root_shows_chaos_enabled(self, client):
        """Test that root endpoint shows chaos status."""
        ChaosConfig.enable(p_error=0.1)

        for _ in range(5):
            response = client.get("/")
            if response.status_code == 200:
                data = response.json()
                assert data["chaos_enabled"] is True
                break
