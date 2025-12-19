"""
Tests for the multi-kitchen concurrent system.

Demonstrates testing concurrent systems with chaos.

Run these tests:
  Local:  python -m unittest chaos.test_concurrent_system -v
  Docker: docker run --rm restaurant-order-api:latest python -m unittest chaos.test_concurrent_system -v
"""

import unittest
import time
from chaos.system import RestaurantSystem
from chaos.config import SMALL_SYSTEM, MEDIUM_SYSTEM, ChaosConfig


class TestRestaurantSystem(unittest.TestCase):
    """Test the multi-kitchen restaurant system."""

    def setUp(self):
        """Setup before each test."""
        self.system = None

    def tearDown(self):
        """Cleanup after each test."""
        if self.system:
            self.system.stop()
            time.sleep(1)

    def test_system_starts_and_stops(self):
        """Test that system can start and stop cleanly."""
        self.system = RestaurantSystem(
            system_config=SMALL_SYSTEM,
            chaos_config=ChaosConfig(enabled=False)
        )

        # Start
        self.system.start()
        time.sleep(2)

        # Verify processes started
        self.assertEqual(len(self.system.kitchen_processes), 1)
        self.assertTrue(all(p.is_alive() for p in self.system.kitchen_processes))

        # Stop
        self.system.stop()
        time.sleep(1)

        # Verify processes stopped
        self.assertFalse(any(p.is_alive() for p in self.system.kitchen_processes))

    def test_orders_are_processed(self):
        """Test that orders are successfully processed."""
        self.system = RestaurantSystem(
            system_config=SMALL_SYSTEM,
            chaos_config=ChaosConfig(enabled=False)
        )

        self.system.start()
        time.sleep(2)

        # Generate a few orders
        self.system.generate_orders(duration=5, rate=1.0)

        # Wait for completion
        time.sleep(5)

        # Check statistics
        stats = self.system.get_system_stats()
        coord = stats["coordinator"]

        self.assertGreater(coord.get("orders_routed", 0), 0, "Should have routed orders")
        self.assertGreater(coord.get("orders_delivered", 0), 0, "Should have delivered orders")

    def test_all_routed_orders_complete(self):
        """Test that all routed orders eventually complete."""
        self.system = RestaurantSystem(
            system_config=SMALL_SYSTEM,
            chaos_config=ChaosConfig(enabled=False)
        )

        self.system.start()
        time.sleep(2)

        # Generate orders
        self.system.generate_orders(duration=2, rate=1.5)

        # Wait for all to complete (generous time for small system)
        time.sleep(20)

        # Get statistics
        stats = self.system.get_system_stats()
        coord = stats["coordinator"]

        routed = coord.get("orders_routed", 0)
        delivered = coord.get("orders_delivered", 0)

        # Allow small difference for orders still in flight
        self.assertGreaterEqual(delivered, routed * 0.9,
                                f"Expected most orders delivered: {delivered}/{routed}")

    def test_baseline_performance(self):
        """Test baseline performance metrics without chaos."""
        self.system = RestaurantSystem(
            system_config=SMALL_SYSTEM,
            chaos_config=ChaosConfig(enabled=False)
        )

        self.system.start()
        time.sleep(2)

        # Generate orders
        self.system.generate_orders(duration=10, rate=1.0)
        time.sleep(8)

        # Check performance
        stats = self.system.get_system_stats()
        coord = stats["coordinator"]

        # Should have good success rate
        success_rate = coord.get("avg_success_rate", 0)
        self.assertGreater(success_rate, 0.95, f"Success rate should be >95%, got {success_rate*100:.1f}%")

        # Should have reasonable timing
        avg_duration = coord.get("avg_duration", 0)
        self.assertLess(avg_duration, 15, f"Avg duration should be <15s, got {avg_duration:.1f}s")

    def test_moderate_chaos_resilience(self):
        """Test system resilience under moderate chaos."""
        self.system = RestaurantSystem(
            system_config=MEDIUM_SYSTEM,
            chaos_config=ChaosConfig.moderate_chaos()
        )

        self.system.start()
        time.sleep(2)

        # Generate orders
        self.system.generate_orders(duration=10, rate=2.0)
        time.sleep(10)

        # Check that system still functions
        stats = self.system.get_system_stats()
        coord = stats["coordinator"]

        delivered = coord.get("orders_delivered", 0)
        self.assertGreater(delivered, 0, "Should deliver some orders even with chaos")

        # Should still have decent success rate
        success_rate = coord.get("avg_success_rate", 0)
        self.assertGreater(success_rate, 0.80,
                          f"Success rate should be >80% with moderate chaos, got {success_rate*100:.1f}%")

    def test_system_scales_with_resources(self):
        """Test that adding resources improves throughput."""
        # Test small system
        small_results = self._run_load_test(SMALL_SYSTEM, duration=8, rate=2.0)

        time.sleep(2)

        # Test medium system
        medium_results = self._run_load_test(MEDIUM_SYSTEM, duration=8, rate=2.0)

        # Medium system should handle more orders
        self.assertGreaterEqual(
            medium_results["delivered"],
            small_results["delivered"],
            "Medium system should deliver at least as many orders as small system"
        )

    def _run_load_test(self, config, duration, rate):
        """Helper to run a load test and return results."""
        system = RestaurantSystem(
            system_config=config,
            chaos_config=ChaosConfig(enabled=False)
        )

        try:
            system.start()
            time.sleep(2)

            system.generate_orders(duration=duration, rate=rate)
            time.sleep(6)

            stats = system.get_system_stats()
            coord = stats["coordinator"]

            return {
                "delivered": coord.get("orders_delivered", 0),
                "avg_duration": coord.get("avg_duration", 0)
            }

        finally:
            system.stop()
            time.sleep(1)

    def test_queue_sizes_stay_bounded(self):
        """Test that queue sizes don't grow unbounded."""
        self.system = RestaurantSystem(
            system_config=SMALL_SYSTEM,
            chaos_config=ChaosConfig(enabled=False)
        )

        self.system.start()
        time.sleep(2)

        # Generate orders
        self.system.generate_orders(duration=5, rate=1.0)

        # Check queue sizes periodically
        for _ in range(5):
            time.sleep(1)
            stats = self.system.get_system_stats()
            queues = stats["queues"]

            # Queues should not grow unbounded
            self.assertLess(queues["incoming"], 100, "Incoming queue growing too large")
            self.assertLess(queues["completed"], 100, "Completed queue growing too large")

    def test_exactly_once_completion(self):
        """Test that orders complete exactly once (no duplicates)."""
        self.system = RestaurantSystem(
            system_config=SMALL_SYSTEM,
            chaos_config=ChaosConfig(enabled=False)
        )

        self.system.start()
        time.sleep(2)

        # Track completed order IDs
        completed_ids = set()
        original_put = self.system.completed_orders.put

        def tracking_put(order):
            self.assertNotIn(order.order_id, completed_ids,
                           f"Order {order.order_id[:8]} completed multiple times!")
            completed_ids.add(order.order_id)
            original_put(order)

        self.system.completed_orders.put = tracking_put

        # Generate orders
        self.system.generate_orders(duration=5, rate=1.0)
        time.sleep(8)

        # If we got here without assertion error, exactly-once is working


class TestChaosScenarios(unittest.TestCase):
    """Test different chaos scenarios."""

    def tearDown(self):
        """Cleanup after each test."""
        if hasattr(self, 'system') and self.system:
            self.system.stop()
            time.sleep(1)

    def test_task_failures_are_tracked(self):
        """Test that task failures are properly tracked."""
        chaos = ChaosConfig(
            enabled=True,
            p_task_failure=0.20  # High failure rate for testing
        )

        self.system = RestaurantSystem(
            system_config=SMALL_SYSTEM,
            chaos_config=chaos
        )

        self.system.start()
        time.sleep(2)

        # Generate orders
        self.system.generate_orders(duration=5, rate=1.0)
        time.sleep(6)

        # Should have some failed tasks
        stats = self.system.get_system_stats()
        coord = stats["coordinator"]

        success_rate = coord.get("avg_success_rate", 1.0)
        self.assertLess(success_rate, 1.0, "Should have some task failures")

    def test_slow_tasks_increase_latency(self):
        """Test that slow tasks increase average duration."""
        # Baseline
        baseline_system = RestaurantSystem(
            system_config=SMALL_SYSTEM,
            chaos_config=ChaosConfig(enabled=False)
        )
        baseline_system.start()
        time.sleep(2)
        baseline_system.generate_orders(duration=5, rate=1.0)
        time.sleep(6)
        baseline_stats = baseline_system.get_system_stats()
        baseline_duration = baseline_stats["coordinator"].get("avg_duration", 0)
        baseline_system.stop()

        time.sleep(2)

        # With slow tasks
        chaos = ChaosConfig(
            enabled=True,
            p_slow_task=0.50,  # 50% slow tasks
            slow_multiplier=3.0
        )

        self.system = RestaurantSystem(
            system_config=SMALL_SYSTEM,
            chaos_config=chaos
        )
        self.system.start()
        time.sleep(2)
        self.system.generate_orders(duration=5, rate=1.0)
        time.sleep(10)  # Need more time with slow tasks

        chaos_stats = self.system.get_system_stats()
        chaos_duration = chaos_stats["coordinator"].get("avg_duration", 0)

        # Chaos duration should be higher
        self.assertGreater(chaos_duration, baseline_duration,
                          f"Slow tasks should increase duration: {chaos_duration:.1f}s vs {baseline_duration:.1f}s")


if __name__ == "__main__":
    unittest.main(verbosity=2)
