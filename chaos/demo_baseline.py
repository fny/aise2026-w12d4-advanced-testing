"""
Demo: Baseline performance without chaos.

Demonstrates the system operating normally.

Run this demo:
  Local:  python -m chaos.demo_baseline
  Docker: docker-compose --profile demo run --rm chaos-demo python -m chaos.demo_baseline
"""

from chaos.system import RestaurantSystem
from chaos.config import MEDIUM_SYSTEM, ChaosConfig
import time


def main():
    print("\n" + "=" * 80)
    print("DEMO: BASELINE PERFORMANCE (NO CHAOS)")
    print("=" * 80)
    print("\nThis demo shows the system operating under normal conditions.")
    print("All orders should complete successfully with minimal delays.\n")

    # Create system with no chaos
    system = RestaurantSystem(
        system_config=MEDIUM_SYSTEM,
        chaos_config=ChaosConfig(enabled=False)
    )

    try:
        # Start system
        system.start()
        time.sleep(2)

        # Generate orders for 20 seconds
        print("\n→ Generating orders for 20 seconds...")
        system.generate_orders(duration=20, rate=2.0)

        # Wait for completion
        print("\n→ Waiting for all orders to complete...")
        time.sleep(10)

        # Show results
        system.print_stats()

        print("\n✓ Baseline demo complete!")
        print("Expected: High success rate, consistent timing, all orders delivered\n")

    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")

    finally:
        system.stop()


if __name__ == "__main__":
    main()
