"""
Multi-Kitchen Restaurant System

Main system that manages all processes and queues.
"""

import multiprocessing as mp
import queue
import logging
import time
import random
from typing import List
from datetime import datetime

from .models import Order
from .kitchen import Kitchen
from .coordinator import Coordinator
from .config import SystemConfig, ChaosConfig


def kitchen_process_main(
    kitchen_id: int,
    ingress_queue: mp.Queue,
    egress_queue: mp.Queue,
    system_config: SystemConfig,
    chaos_config: ChaosConfig
):
    """
    Main function for kitchen process.

    This runs in a separate process.
    """
    # Setup logging for this process
    logging.basicConfig(
        level=logging.INFO,
        format=f'[%(asctime)s] %(name)-20s %(levelname)-8s %(message)s',
        datefmt='%H:%M:%S'
    )

    logger = logging.getLogger(f"Kitchen-{kitchen_id}-Process")
    logger.info(f"Kitchen {kitchen_id} process started (PID: {mp.current_process().pid})")

    # Create kitchen instance
    kitchen = Kitchen(
        kitchen_id=kitchen_id,
        ingress_queue=ingress_queue,
        egress_queue=egress_queue,
        kitchen_config=system_config.kitchen_config,
        system_config=system_config,
        chaos_config=chaos_config
    )

    # Start kitchen workers
    kitchen.start()

    # Keep process alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Kitchen process interrupted")
        kitchen.stop()


class RestaurantSystem:
    """
    Multi-kitchen restaurant system.

    Manages:
    - Multiple kitchen processes
    - Global coordinator
    - Order generation
    - System monitoring
    """

    def __init__(
        self,
        system_config: SystemConfig,
        chaos_config: ChaosConfig = None
    ):
        self.system_config = system_config
        self.chaos_config = chaos_config or ChaosConfig()

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='[%(asctime)s] %(name)-20s %(levelname)-8s %(message)s',
            datefmt='%H:%M:%S'
        )
        self.logger = logging.getLogger("System")

        # Global queues
        # incoming_orders is only used by coordinator (thread-safe)
        self.incoming_orders = queue.Queue()
        # completed_orders is shared across processes (process-safe)
        self.completed_orders = mp.Queue()

        # Per-kitchen queues (process-safe)
        self.kitchen_ingress_queues = [
            mp.Queue() for _ in range(system_config.num_kitchens)
        ]

        # Kitchen processes
        self.kitchen_processes: List[mp.Process] = []

        # Coordinator
        self.coordinator = None

        # Order generator
        self.order_generator = None
        self.generating = False

    def start(self):
        """Start the entire system."""
        self.logger.info("=" * 80)
        self.logger.info("STARTING MULTI-KITCHEN RESTAURANT SYSTEM")
        self.logger.info("=" * 80)
        self.logger.info(f"Configuration:")
        self.logger.info(f"  Kitchens: {self.system_config.num_kitchens}")
        self.logger.info(f"  Servers per kitchen: {self.system_config.kitchen_config.num_servers}")
        self.logger.info(f"  Cooks per kitchen: {self.system_config.kitchen_config.num_cooks}")
        self.logger.info(f"  Grill stations: {self.system_config.kitchen_config.num_grill_stations}")
        self.logger.info(f"  Chaos enabled: {self.chaos_config.enabled}")
        self.logger.info("=" * 80)

        # Start kitchen processes
        for kitchen_id in range(self.system_config.num_kitchens):
            process = mp.Process(
                target=kitchen_process_main,
                args=(
                    kitchen_id,
                    self.kitchen_ingress_queues[kitchen_id],
                    self.completed_orders,
                    self.system_config,
                    self.chaos_config
                ),
                name=f"Kitchen-{kitchen_id}",
                daemon=True
            )
            process.start()
            self.kitchen_processes.append(process)
            self.logger.info(f"Started Kitchen-{kitchen_id} (PID: {process.pid})")

        # Give processes time to initialize
        time.sleep(1)

        # Start coordinator
        self.coordinator = Coordinator(
            incoming_orders=self.incoming_orders,
            completed_orders=self.completed_orders,
            kitchen_ingress_queues=self.kitchen_ingress_queues,
            system_config=self.system_config
        )
        self.coordinator.start()

        self.logger.info("System started successfully")

    def stop(self):
        """Stop the entire system."""
        self.logger.info("Stopping system...")

        # Stop order generation
        self.generating = False

        # Stop coordinator
        if self.coordinator:
            self.coordinator.stop()

        # Terminate kitchen processes
        for process in self.kitchen_processes:
            process.terminate()
            process.join(timeout=2)

        self.logger.info("System stopped")

    def generate_orders(self, duration: float, rate: float = None):
        """
        Generate orders for a specified duration.

        Args:
            duration: How long to generate orders (seconds)
            rate: Orders per second (uses config if not specified)
        """
        if rate is None:
            rate = self.system_config.order_rate

        self.generating = True
        start_time = time.time()
        order_count = 0

        self.logger.info(f"Generating orders for {duration}s at {rate} orders/sec")

        while self.generating and (time.time() - start_time) < duration:
            # Create random order
            order = self._create_random_order()

            # Put in incoming queue
            self.incoming_orders.put(order)
            order_count += 1

            # Wait for next order
            interval = 1.0 / rate
            time.sleep(interval)

        self.logger.info(f"Generated {order_count} orders")

    def _create_random_order(self) -> Order:
        """Create a random order."""
        menu_items = [
            "Burger", "Steak", "Salad", "Fries", "Pizza",
            "Pasta", "Soup", "Sandwich", "Ice Cream", "Cake"
        ]

        num_items = random.randint(
            self.system_config.items_per_order_min,
            self.system_config.items_per_order_max
        )

        items = [
            {"name": random.choice(menu_items)}
            for _ in range(num_items)
        ]

        return Order(items=items)

    def get_system_stats(self) -> dict:
        """Get statistics from entire system."""
        # Get queue sizes (may not be available on all platforms)
        try:
            incoming_size = self.incoming_orders.qsize()
        except NotImplementedError:
            incoming_size = -1  # Not available on this platform

        try:
            completed_size = self.completed_orders.qsize()
        except NotImplementedError:
            completed_size = -1  # Not available on this platform

        stats = {
            "coordinator": self.coordinator.get_stats() if self.coordinator else {},
            "queues": {
                "incoming": incoming_size,
                "completed": completed_size,
            }
        }

        # Note: Can't easily get stats from kitchen processes without IPC
        # In production, would use shared memory or separate stats collection

        return stats

    def print_stats(self):
        """Print formatted statistics."""
        stats = self.get_system_stats()

        print("\n" + "=" * 80)
        print("SYSTEM STATISTICS")
        print("=" * 80)

        coord = stats["coordinator"]
        print(f"Orders routed:    {coord.get('orders_routed', 0)}")
        print(f"Orders delivered: {coord.get('orders_delivered', 0)}")
        print(f"Avg duration:     {coord.get('avg_duration', 0):.2f}s")
        print(f"Avg success rate: {coord.get('avg_success_rate', 0)*100:.1f}%")

        print(f"\nQueue sizes:")
        incoming = stats['queues']['incoming']
        completed = stats['queues']['completed']
        print(f"  Incoming:  {incoming if incoming >= 0 else 'N/A'}")
        print(f"  Completed: {completed if completed >= 0 else 'N/A'}")

        print(f"\nKitchen load:")
        for k_id, load in coord.get('kitchen_load', {}).items():
            print(f"  Kitchen {k_id}: {load} pending")

        print("=" * 80 + "\n")


def run_demo(duration: float = 30, system_config: SystemConfig = None, chaos_config: ChaosConfig = None):
    """
    Run a demo of the system.

    Args:
        duration: How long to run (seconds)
        system_config: System configuration (uses default if None)
        chaos_config: Chaos configuration (no chaos if None)
    """
    from .config import MEDIUM_SYSTEM

    if system_config is None:
        system_config = MEDIUM_SYSTEM

    if chaos_config is None:
        chaos_config = ChaosConfig(enabled=False)

    # Create system
    system = RestaurantSystem(system_config, chaos_config)

    try:
        # Start system
        system.start()

        # Generate orders
        system.generate_orders(duration)

        # Wait for orders to complete
        print("\nWaiting for orders to complete...")
        time.sleep(5)

        # Print statistics
        system.print_stats()

    except KeyboardInterrupt:
        print("\nInterrupted by user")

    finally:
        # Stop system
        system.stop()


if __name__ == "__main__":
    run_demo(duration=20)
