"""
Demo: System scaling comparison.

Compares small, medium, and large configurations.

Run this demo:
  Local:  python -m chaos.demo_scaling
  Docker: docker-compose --profile demo run --rm chaos-demo python -m chaos.demo_scaling
"""

from chaos.system import RestaurantSystem
from chaos.config import SMALL_SYSTEM, MEDIUM_SYSTEM, LARGE_SYSTEM, ChaosConfig
import time


def run_configuration(name: str, config, duration: float = 15):
    """Run a single configuration and collect stats."""
    print(f"\n{'='*80}")
    print(f"Testing: {name}")
    print(f"{'='*80}")
    print(f"  Kitchens: {config.num_kitchens}")
    print(f"  Servers per kitchen: {config.kitchen_config.num_servers}")
    print(f"  Cooks per kitchen: {config.kitchen_config.num_cooks}")
    print(f"  Grill stations: {config.kitchen_config.num_grill_stations}\n")

    system = RestaurantSystem(
        system_config=config,
        chaos_config=ChaosConfig(enabled=False)
    )

    try:
        system.start()
        time.sleep(2)

        print(f"→ Generating orders for {duration} seconds at 3 orders/sec...")
        system.generate_orders(duration=duration, rate=3.0)

        print("→ Waiting for completion...")
        time.sleep(8)

        stats = system.get_system_stats()
        coord = stats["coordinator"]

        print(f"\n✓ Results:")
        print(f"  Orders delivered: {coord.get('orders_delivered', 0)}")
        print(f"  Avg duration: {coord.get('avg_duration', 0):.2f}s")
        print(f"  Success rate: {coord.get('avg_success_rate', 0)*100:.1f}%")

        return coord

    finally:
        system.stop()
        time.sleep(2)


def main():
    print("\n" + "=" * 80)
    print("DEMO: SYSTEM SCALING COMPARISON")
    print("=" * 80)
    print("\nComparing different system sizes under the same load.")
    print("Watch how throughput and latency improve with more resources.\n")

    results = {}

    # Test small system
    results["Small"] = run_configuration("SMALL SYSTEM", SMALL_SYSTEM, duration=15)

    # Test medium system
    results["Medium"] = run_configuration("MEDIUM SYSTEM", MEDIUM_SYSTEM, duration=15)

    # Test large system
    results["Large"] = run_configuration("LARGE SYSTEM", LARGE_SYSTEM, duration=15)

    # Print comparison
    print("\n" + "=" * 80)
    print("SCALING COMPARISON SUMMARY")
    print("=" * 80)
    print(f"{'Configuration':<15} {'Delivered':<12} {'Avg Duration':<15} {'Success Rate':<12}")
    print("-" * 80)

    for name, stats in results.items():
        delivered = stats.get('orders_delivered', 0)
        duration = stats.get('avg_duration', 0)
        success = stats.get('avg_success_rate', 0) * 100

        print(f"{name:<15} {delivered:<12} {duration:<15.2f} {success:<12.1f}%")

    print("=" * 80)
    print("\n✓ Scaling demo complete!")
    print("Observation: Larger systems handle more orders with lower average duration.\n")


if __name__ == "__main__":
    main()
