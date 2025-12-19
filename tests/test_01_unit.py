"""
Unit tests - Testing pure business logic in isolation.

These tests focus on:
- Status validation logic
- Item name validation
- Order creation business rules
- No database or API calls

Run these tests:
  Local:  pytest tests/test_01_unit.py -v
  Docker: docker run --rm restaurant-order-api:latest pytest tests/test_01_unit.py -v
"""

import pytest
from pydantic import ValidationError

from api.models import (
    OrderItemCreate,
    OrderCreate,
    ItemStatus,
    OrderItemStatusUpdate,
    OrderUpdate
)


class TestOrderItemValidation:
    """Test order item validation logic."""

    def test_valid_item_name(self):
        """Valid item names should be accepted."""
        item = OrderItemCreate(item_name="Burger")
        assert item.item_name == "Burger"

    def test_item_name_strips_whitespace(self):
        """Item names should be trimmed."""
        item = OrderItemCreate(item_name="  Pizza  ")
        assert item.item_name == "Pizza"

    def test_empty_item_name_raises_error(self):
        """Empty item names should raise validation error."""
        with pytest.raises(ValidationError) as exc_info:
            OrderItemCreate(item_name="")
        assert "item_name" in str(exc_info.value)

    def test_whitespace_only_item_name_raises_error(self):
        """Whitespace-only item names should raise validation error."""
        with pytest.raises(ValidationError) as exc_info:
            OrderItemCreate(item_name="   ")
        assert "empty or whitespace" in str(exc_info.value).lower()

    def test_item_name_max_length(self):
        """Item names longer than 200 chars should raise error."""
        with pytest.raises(ValidationError) as exc_info:
            OrderItemCreate(item_name="x" * 201)
        assert "200" in str(exc_info.value)


class TestOrderValidation:
    """Test order validation logic."""

    def test_order_with_valid_items(self):
        """Order with valid items should be created."""
        order = OrderCreate(items=[
            OrderItemCreate(item_name="Burger"),
            OrderItemCreate(item_name="Fries")
        ])
        assert len(order.items) == 2

    def test_order_with_no_items_raises_error(self):
        """Order with empty items list should raise error."""
        with pytest.raises(ValidationError) as exc_info:
            OrderCreate(items=[])
        assert "at least 1 item" in str(exc_info.value).lower()

    def test_order_update_validation(self):
        """Order update with valid items should be created."""
        update = OrderUpdate(items=[
            OrderItemCreate(item_name="Coffee")
        ])
        assert len(update.items) == 1


class TestStatusEnumValidation:
    """Test status enum validation."""

    def test_all_valid_statuses(self):
        """All valid statuses should be accepted."""
        valid_statuses = ["received", "cooking", "ready", "served"]
        for status_str in valid_statuses:
            status = ItemStatus(status_str)
            assert status.value == status_str

    def test_invalid_status_raises_error(self):
        """Invalid status should raise ValueError."""
        with pytest.raises(ValueError):
            ItemStatus("invalid_status")

    def test_status_update_model(self):
        """Status update model should accept valid enum values."""
        update = OrderItemStatusUpdate(status=ItemStatus.COOKING)
        assert update.status == ItemStatus.COOKING


class TestBusinessLogicHelpers:
    """Test helper functions for business logic."""

    def test_status_progression_order(self):
        """Test that status progression follows expected order."""
        statuses = [
            ItemStatus.RECEIVED,
            ItemStatus.COOKING,
            ItemStatus.READY,
            ItemStatus.SERVED
        ]

        # Verify order
        assert list(ItemStatus) == statuses
