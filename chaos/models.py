"""
Data models for the restaurant system.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Any
from datetime import datetime
import uuid


class TaskKind(str, Enum):
    """Type of cooking task."""
    GRILL = "grill"
    APP = "app"
    DESSERT = "dessert"


class OrderStatus(str, Enum):
    """Order status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Task:
    """A single cooking task for an item."""
    order_id: str
    item_key: str           # Unique identifier for this item
    kind: TaskKind
    payload: Dict[str, Any]  # Item-specific data (name, customizations, etc.)
    created_at: datetime = field(default_factory=datetime.now)

    def __repr__(self):
        return f"Task({self.kind.value}, order={self.order_id[:8]}, item={self.item_key})"


@dataclass
class TaskResult:
    """Result of a completed task."""
    order_id: str
    item_key: str
    kind: TaskKind
    item_name: str
    success: bool
    error: str = None
    cook_id: str = None      # Which cook completed it
    completed_at: datetime = field(default_factory=datetime.now)


@dataclass
class Order:
    """Customer order."""
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str = "guest"
    items: List[Dict[str, Any]] = field(default_factory=list)
    status: OrderStatus = OrderStatus.PENDING
    kitchen_id: int = None   # Assigned kitchen
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: datetime = None

    def __repr__(self):
        return f"Order({self.order_id[:8]}, {len(self.items)} items, {self.status.value})"


@dataclass
class CompletedOrder:
    """A fully completed order with all items."""
    order_id: str
    kitchen_id: int
    items: List[TaskResult]
    created_at: datetime
    completed_at: datetime

    @property
    def duration(self) -> float:
        """Total time to complete order (seconds)."""
        return (self.completed_at - self.created_at).total_seconds()

    @property
    def success_rate(self) -> float:
        """Percentage of items successfully completed."""
        if not self.items:
            return 0.0
        successful = sum(1 for item in self.items if item.success)
        return successful / len(self.items)


@dataclass
class OrderTrackingInfo:
    """Information for tracking order completion."""
    order_id: str
    total_items: int
    remaining_items: int
    collected_items: List[TaskResult] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)

    def add_item(self, result: TaskResult):
        """Add a completed item and decrement remaining count."""
        self.collected_items.append(result)
        self.remaining_items -= 1

    def is_complete(self) -> bool:
        """Check if all items are collected."""
        return self.remaining_items == 0
