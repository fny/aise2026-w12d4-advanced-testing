"""
Configuration for Multi-Kitchen Restaurant System

Defines all scalability knobs and chaos parameters.
"""

from dataclasses import dataclass
from typing import Literal


@dataclass
class KitchenConfig:
    """Configuration for a single kitchen."""
    num_servers: int = 2        # Server threads per kitchen
    num_cooks: int = 4          # Cook threads per kitchen
    num_grill_stations: int = 2 # Grill capacity (semaphore count)
    num_plating_stations: int = 1  # Plating capacity (semaphore count)


@dataclass
class SystemConfig:
    """Global system configuration."""
    num_kitchens: int = 2       # Number of kitchen processes
    kitchen_config: KitchenConfig = None

    # Task timing (in seconds)
    grill_time_min: float = 2.0
    grill_time_max: float = 5.0
    app_time_min: float = 0.5
    app_time_max: float = 1.5
    dessert_time_min: float = 1.0
    dessert_time_max: float = 2.0
    plating_time: float = 0.3

    # Order generation
    order_rate: float = 1.0     # Orders per second
    items_per_order_min: int = 1
    items_per_order_max: int = 5

    # Routing strategy
    routing: Literal["round_robin", "least_pending", "random"] = "round_robin"

    def __post_init__(self):
        if self.kitchen_config is None:
            self.kitchen_config = KitchenConfig()


@dataclass
class ChaosConfig:
    """Chaos engineering configuration."""
    enabled: bool = False

    # Failure injection
    p_task_failure: float = 0.0      # Probability task fails
    p_worker_crash: float = 0.0      # Probability worker crashes
    p_queue_delay: float = 0.0       # Probability of queue delay

    # Latency injection
    p_slow_task: float = 0.0         # Probability task is slow
    slow_multiplier: float = 3.0     # Multiplier for slow tasks

    # Resource contention
    p_station_unavailable: float = 0.0  # Probability station is temporarily unavailable
    unavailable_duration: float = 2.0    # How long station is unavailable

    @classmethod
    def moderate_chaos(cls):
        """Moderate chaos scenario."""
        return cls(
            enabled=True,
            p_task_failure=0.05,
            p_slow_task=0.15,
            p_queue_delay=0.10
        )

    @classmethod
    def extreme_chaos(cls):
        """Extreme chaos scenario."""
        return cls(
            enabled=True,
            p_task_failure=0.15,
            p_worker_crash=0.02,
            p_slow_task=0.30,
            slow_multiplier=5.0,
            p_queue_delay=0.20,
            p_station_unavailable=0.10
        )


# Predefined configurations
SMALL_SYSTEM = SystemConfig(
    num_kitchens=1,
    kitchen_config=KitchenConfig(
        num_servers=1,
        num_cooks=2,
        num_grill_stations=1,
        num_plating_stations=1
    )
)

MEDIUM_SYSTEM = SystemConfig(
    num_kitchens=2,
    kitchen_config=KitchenConfig(
        num_servers=2,
        num_cooks=4,
        num_grill_stations=2,
        num_plating_stations=1
    )
)

LARGE_SYSTEM = SystemConfig(
    num_kitchens=4,
    kitchen_config=KitchenConfig(
        num_servers=3,
        num_cooks=6,
        num_grill_stations=3,
        num_plating_stations=2
    )
)
