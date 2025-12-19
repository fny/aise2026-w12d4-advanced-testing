"""
Kitchen process implementation.

Each kitchen runs as a separate process with multiple worker threads.
"""

import threading
import time
import random
import queue
import logging
from typing import Dict
from datetime import datetime

from .models import Task, TaskResult, TaskKind, OrderTrackingInfo, CompletedOrder, Order
from .config import KitchenConfig, SystemConfig, ChaosConfig


class Kitchen:
    """
    A kitchen process that manages order preparation.

    Contains:
    - Server threads: accept orders and split into tasks
    - Cook threads: execute tasks in parallel
    - Assembler thread: collect completed items and emit orders
    """

    def __init__(
        self,
        kitchen_id: int,
        ingress_queue: queue.Queue,
        egress_queue: queue.Queue,
        kitchen_config: KitchenConfig,
        system_config: SystemConfig,
        chaos_config: ChaosConfig
    ):
        self.kitchen_id = kitchen_id
        self.ingress_queue = ingress_queue  # Orders coming in
        self.egress_queue = egress_queue    # Completed orders going out

        self.kitchen_config = kitchen_config
        self.system_config = system_config
        self.chaos_config = chaos_config

        # Internal queues
        self.task_queue = queue.Queue()
        self.ready_queue = queue.Queue()

        # Shared state (protected by lock)
        self.order_tracker: Dict[str, OrderTrackingInfo] = {}
        self.tracker_lock = threading.Lock()

        # Capacity constraints (semaphores)
        self.grill_stations = threading.Semaphore(kitchen_config.num_grill_stations)
        self.plating_stations = threading.Semaphore(kitchen_config.num_plating_stations)

        # Worker threads
        self.servers = []
        self.cooks = []
        self.assembler = None

        # Control
        self.running = True
        self.logger = logging.getLogger(f"Kitchen-{kitchen_id}")

        # Statistics
        self.stats = {
            "orders_received": 0,
            "orders_completed": 0,
            "tasks_executed": 0,
            "tasks_failed": 0,
        }
        self.stats_lock = threading.Lock()

    def start(self):
        """Start all worker threads."""
        self.logger.info(f"Starting kitchen {self.kitchen_id}")

        # Start server threads
        for i in range(self.kitchen_config.num_servers):
            server = threading.Thread(
                target=self._server_worker,
                args=(i,),
                name=f"K{self.kitchen_id}-Server-{i}",
                daemon=True
            )
            server.start()
            self.servers.append(server)

        # Start cook threads
        for i in range(self.kitchen_config.num_cooks):
            cook = threading.Thread(
                target=self._cook_worker,
                args=(i,),
                name=f"K{self.kitchen_id}-Cook-{i}",
                daemon=True
            )
            cook.start()
            self.cooks.append(cook)

        # Start assembler thread
        self.assembler = threading.Thread(
            target=self._assembler_worker,
            name=f"K{self.kitchen_id}-Assembler",
            daemon=True
        )
        self.assembler.start()

        self.logger.info(
            f"Kitchen {self.kitchen_id} started: "
            f"{len(self.servers)} servers, {len(self.cooks)} cooks"
        )

    def stop(self):
        """Stop all worker threads."""
        self.logger.info(f"Stopping kitchen {self.kitchen_id}")
        self.running = False

    def _server_worker(self, server_id: int):
        """
        Server thread: accepts orders and splits into tasks.
        """
        logger = logging.getLogger(f"K{self.kitchen_id}-Server-{server_id}")

        while self.running:
            try:
                # Get order from ingress queue (timeout to allow shutdown)
                order: Order = self.ingress_queue.get(timeout=0.5)

                with self.stats_lock:
                    self.stats["orders_received"] += 1

                logger.info(f"Received {order}")

                # Split order into tasks
                tasks = self._split_order_into_tasks(order)

                # Initialize order tracking
                with self.tracker_lock:
                    self.order_tracker[order.order_id] = OrderTrackingInfo(
                        order_id=order.order_id,
                        total_items=len(tasks),
                        remaining_items=len(tasks),
                        created_at=order.created_at
                    )

                # Enqueue all tasks
                for task in tasks:
                    self.task_queue.put(task)

                logger.debug(f"Split {order.order_id[:8]} into {len(tasks)} tasks")

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Server error: {e}", exc_info=True)

    def _split_order_into_tasks(self, order: Order) -> list[Task]:
        """Convert an order into individual cooking tasks."""
        tasks = []

        for idx, item in enumerate(order.items):
            item_name = item.get("name", f"Item-{idx}")
            item_key = f"{order.order_id}-{idx}"

            # Determine task kind based on item name
            if "steak" in item_name.lower() or "burger" in item_name.lower():
                kind = TaskKind.GRILL
            elif "dessert" in item_name.lower() or "ice cream" in item_name.lower():
                kind = TaskKind.DESSERT
            else:
                kind = TaskKind.APP

            task = Task(
                order_id=order.order_id,
                item_key=item_key,
                kind=kind,
                payload={"name": item_name, **item}
            )
            tasks.append(task)

        return tasks

    def _cook_worker(self, cook_id: int):
        """
        Cook thread: executes tasks with capacity constraints.
        """
        logger = logging.getLogger(f"K{self.kitchen_id}-Cook-{cook_id}")
        cook_name = f"Cook-{cook_id}"

        while self.running:
            try:
                # Get task from queue
                task: Task = self.task_queue.get(timeout=0.5)

                logger.debug(f"Executing {task}")

                # Execute task (with chaos)
                result = self._execute_task(task, cook_name)

                with self.stats_lock:
                    self.stats["tasks_executed"] += 1
                    if not result.success:
                        self.stats["tasks_failed"] += 1

                # Put result in ready queue
                self.ready_queue.put(result)

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Cook error: {e}", exc_info=True)

    def _execute_task(self, task: Task, cook_id: str) -> TaskResult:
        """
        Execute a single task with capacity constraints and chaos.
        """
        success = True
        error = None

        try:
            # Inject task failure (chaos)
            if self.chaos_config.enabled and random.random() < self.chaos_config.p_task_failure:
                raise Exception("Chaos: Task failed")

            # Calculate base cooking time
            if task.kind == TaskKind.GRILL:
                base_time = random.uniform(
                    self.system_config.grill_time_min,
                    self.system_config.grill_time_max
                )
                # Acquire grill station
                with self.grill_stations:
                    self._cook_with_chaos(base_time)

            elif task.kind == TaskKind.APP:
                base_time = random.uniform(
                    self.system_config.app_time_min,
                    self.system_config.app_time_max
                )
                self._cook_with_chaos(base_time)

            elif task.kind == TaskKind.DESSERT:
                base_time = random.uniform(
                    self.system_config.dessert_time_min,
                    self.system_config.dessert_time_max
                )
                self._cook_with_chaos(base_time)

            # Plating (all tasks)
            with self.plating_stations:
                time.sleep(self.system_config.plating_time)

        except Exception as e:
            success = False
            error = str(e)

        return TaskResult(
            order_id=task.order_id,
            item_key=task.item_key,
            kind=task.kind,
            item_name=task.payload.get("name", "Unknown"),
            success=success,
            error=error,
            cook_id=cook_id
        )

    def _cook_with_chaos(self, base_time: float):
        """Execute cooking with potential chaos-induced delays."""
        cook_time = base_time

        # Inject slow task (chaos)
        if self.chaos_config.enabled and random.random() < self.chaos_config.p_slow_task:
            cook_time *= self.chaos_config.slow_multiplier

        time.sleep(cook_time)

    def _assembler_worker(self):
        """
        Assembler thread: collects completed items and emits finished orders.
        """
        logger = logging.getLogger(f"K{self.kitchen_id}-Assembler")

        while self.running:
            try:
                # Get completed item from ready queue
                result: TaskResult = self.ready_queue.get(timeout=0.5)

                with self.tracker_lock:
                    if result.order_id not in self.order_tracker:
                        logger.warning(f"Received item for unknown order {result.order_id[:8]}")
                        continue

                    tracker = self.order_tracker[result.order_id]
                    tracker.add_item(result)

                    # Check if order is complete
                    if tracker.is_complete():
                        # Remove from tracker
                        del self.order_tracker[result.order_id]

                        # Create completed order
                        completed = CompletedOrder(
                            order_id=tracker.order_id,
                            kitchen_id=self.kitchen_id,
                            items=tracker.collected_items,
                            created_at=tracker.created_at,
                            completed_at=datetime.now()
                        )

                        # Emit to egress queue
                        self.egress_queue.put(completed)

                        with self.stats_lock:
                            self.stats["orders_completed"] += 1

                        logger.info(
                            f"Completed order {completed.order_id[:8]} "
                            f"({len(completed.items)} items, "
                            f"{completed.duration:.1f}s, "
                            f"{completed.success_rate*100:.0f}% success)"
                        )

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Assembler error: {e}", exc_info=True)

    def get_stats(self) -> dict:
        """Get current kitchen statistics."""
        with self.stats_lock:
            return {
                **self.stats,
                "pending_orders": len(self.order_tracker),
                "task_queue_size": self.task_queue.qsize(),
                "ready_queue_size": self.ready_queue.qsize()
            }
