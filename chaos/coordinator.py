"""
Coordinator process implementation.

Handles global order routing and delivery.
"""

import threading
import time
import queue
import logging
import random
from typing import List, Dict
from datetime import datetime

from .models import Order, CompletedOrder
from .config import SystemConfig


class Coordinator:
    """
    Global coordinator that routes orders to kitchens and handles completions.
    """

    def __init__(
        self,
        incoming_orders: queue.Queue,
        completed_orders: queue.Queue,
        kitchen_ingress_queues: List[queue.Queue],
        system_config: SystemConfig
    ):
        self.incoming_orders = incoming_orders
        self.completed_orders = completed_orders
        self.kitchen_ingress_queues = kitchen_ingress_queues
        self.system_config = system_config

        # State
        self.running = True
        self.logger = logging.getLogger("Coordinator")

        # Routing state
        self.next_kitchen = 0  # For round-robin
        self.kitchen_load: Dict[int, int] = {i: 0 for i in range(len(kitchen_ingress_queues))}
        self.load_lock = threading.Lock()

        # Statistics
        self.stats = {
            "orders_routed": 0,
            "orders_delivered": 0,
            "total_duration": 0.0,
            "total_success_rate": 0.0
        }
        self.stats_lock = threading.Lock()

        # Worker threads
        self.router_thread = None
        self.delivery_thread = None

    def start(self):
        """Start coordinator threads."""
        self.logger.info("Starting coordinator")

        # Router thread
        self.router_thread = threading.Thread(
            target=self._router_worker,
            name="Coordinator-Router",
            daemon=True
        )
        self.router_thread.start()

        # Delivery thread
        self.delivery_thread = threading.Thread(
            target=self._delivery_worker,
            name="Coordinator-Delivery",
            daemon=True
        )
        self.delivery_thread.start()

        self.logger.info(
            f"Coordinator started with {len(self.kitchen_ingress_queues)} kitchens"
        )

    def stop(self):
        """Stop coordinator threads."""
        self.logger.info("Stopping coordinator")
        self.running = False

    def _router_worker(self):
        """Routes incoming orders to kitchens."""
        while self.running:
            try:
                # Get order from global incoming queue
                order: Order = self.incoming_orders.get(timeout=0.5)

                # Select kitchen
                kitchen_id = self._select_kitchen()

                # Route order
                order.kitchen_id = kitchen_id
                self.kitchen_ingress_queues[kitchen_id].put(order)

                # Update load
                with self.load_lock:
                    self.kitchen_load[kitchen_id] += 1

                with self.stats_lock:
                    self.stats["orders_routed"] += 1

                self.logger.info(f"Routed {order} to Kitchen-{kitchen_id}")

            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Router error: {e}", exc_info=True)

    def _select_kitchen(self) -> int:
        """Select which kitchen to route the order to."""
        if self.system_config.routing == "round_robin":
            kitchen_id = self.next_kitchen
            self.next_kitchen = (self.next_kitchen + 1) % len(self.kitchen_ingress_queues)
            return kitchen_id

        elif self.system_config.routing == "least_pending":
            with self.load_lock:
                # Find kitchen with least pending orders
                return min(self.kitchen_load.items(), key=lambda x: x[1])[0]

        elif self.system_config.routing == "random":
            return random.randint(0, len(self.kitchen_ingress_queues) - 1)

        else:
            return 0  # Default to first kitchen

    def _delivery_worker(self):
        """Handles completed orders from kitchens."""
        while self.running:
            try:
                # Get completed order
                completed: CompletedOrder = self.completed_orders.get(timeout=0.5)

                # Update load
                with self.load_lock:
                    self.kitchen_load[completed.kitchen_id] -= 1

                # Update statistics
                with self.stats_lock:
                    self.stats["orders_delivered"] += 1
                    self.stats["total_duration"] += completed.duration
                    self.stats["total_success_rate"] += completed.success_rate

                self.logger.info(
                    f"Delivered order {completed.order_id[:8]} from Kitchen-{completed.kitchen_id} "
                    f"({completed.duration:.1f}s, {completed.success_rate*100:.0f}% success)"
                )

                # In a real system, would notify customer here

            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Delivery error: {e}", exc_info=True)

    def get_stats(self) -> dict:
        """Get coordinator statistics."""
        with self.stats_lock:
            delivered = self.stats["orders_delivered"]
            return {
                **self.stats,
                "avg_duration": self.stats["total_duration"] / delivered if delivered > 0 else 0,
                "avg_success_rate": self.stats["total_success_rate"] / delivered if delivered > 0 else 0,
                "kitchen_load": dict(self.kitchen_load)
            }
