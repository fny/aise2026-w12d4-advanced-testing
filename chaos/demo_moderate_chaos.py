"""
Demo: Moderate chaos scenario.

Demonstrates system resilience under moderate failure conditions.

Run this demo:
  Local:  python -m chaos.demo_moderate_chaos
  Docker: docker-compose --profile demo run --rm chaos-demo python -m chaos.demo_moderate_chaos
"""

from chaos.system import RestaurantSystem
from chaos.config import MEDIUM_SYSTEM, ChaosConfig
import time


def main():
    print("\n" + "=" * 80)
    print("DEMO: MODERATE CHAOS")
    print("=" * 80)
    print("\nThis demo introduces moderate levels of chaos:")
    print("  - 5% task failure rate")
    print("  - 15% slow tasks (3x normal time)")
    print("  - 10% queue delays")
    print("\nThe system should handle these gracefully with some impact on timing.\n")

    # Create system with moderate chaos
    system = RestaurantSystem(
        system_config=MEDIUM_SYSTEM,
        chaos_config=ChaosConfig.moderate_chaos()
    )

    try:
        # Start system
        system.start()
        time.sleep(2)

        # Generate orders
        print("\n→ Generating orders for 20 seconds...")
        system.generate_orders(duration=20, rate=2.0)

        # Wait for completion
        print("\n→ Waiting for all orders to complete...")
        time.sleep(15)

        # Show results
        system.print_stats()

        print("\n✓ Moderate chaos demo complete!")
        print("Expected: Some task failures, longer average duration, most orders still succeed\n")

    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")

    finally:
        system.stop()


if __name__ == "__main__":
    main()
