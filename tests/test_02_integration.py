"""
Integration tests - Testing database interactions.

These tests focus on:
- Database CRUD operations
- SQLAlchemy model relationships
- Transaction handling
- Data persistence

Run these tests:
  Local:  pytest tests/test_02_integration.py -v
  Docker: docker run --rm restaurant-order-api:latest pytest tests/test_02_integration.py -v
"""

import pytest
from sqlalchemy.orm import Session

from api.database import Order, OrderItem, ItemStatus


class TestOrderDatabaseOperations:
    """Test order database CRUD operations."""

    def test_create_order_in_database(self, db_session: Session):
        """Test creating an order persists to database."""
        order = Order()
        db_session.add(order)
        db_session.commit()
        db_session.refresh(order)

        assert order.id is not None
        assert order.created_at is not None
        assert order.updated_at is not None

    def test_create_order_with_items(self, db_session: Session):
        """Test creating order with items persists relationships."""
        # Create order
        order = Order()
        db_session.add(order)
        db_session.flush()

        # Add items
        item1 = OrderItem(
            order_id=order.id,
            item_name="Burger",
            status=ItemStatus.RECEIVED
        )
        item2 = OrderItem(
            order_id=order.id,
            item_name="Fries",
            status=ItemStatus.RECEIVED
        )
        db_session.add_all([item1, item2])
        db_session.commit()

        # Verify
        db_session.refresh(order)
        assert len(order.items) == 2
        assert order.items[0].item_name in ["Burger", "Fries"]

    def test_query_order_with_items(self, db_session: Session):
        """Test querying order loads items via relationship."""
        # Create order with items
        order = Order()
        db_session.add(order)
        db_session.flush()

        item = OrderItem(
            order_id=order.id,
            item_name="Pizza",
            status=ItemStatus.RECEIVED
        )
        db_session.add(item)
        db_session.commit()

        # Query order
        queried = db_session.query(Order).filter(Order.id == order.id).first()
        assert queried is not None
        assert len(queried.items) == 1
        assert queried.items[0].item_name == "Pizza"


class TestOrderItemDatabaseOperations:
    """Test order item database operations."""

    def test_update_item_status(self, db_session: Session, sample_order):
        """Test updating item status persists to database."""
        item = sample_order.items[0]

        # Update status
        item.status = ItemStatus.COOKING
        db_session.commit()
        db_session.refresh(item)

        assert item.status == ItemStatus.COOKING

    def test_item_belongs_to_order(self, db_session: Session, sample_order):
        """Test that items correctly reference their order."""
        item = sample_order.items[0]
        assert item.order_id == sample_order.id
        assert item.order.id == sample_order.id


class TestCascadeDelete:
    """Test cascade deletion behavior."""

    def test_deleting_order_deletes_items(self, db_session: Session, sample_order):
        """Test that deleting order cascades to items."""
        order_id = sample_order.id
        item_ids = [item.id for item in sample_order.items]

        # Delete order
        db_session.delete(sample_order)
        db_session.commit()

        # Verify order is deleted
        assert db_session.query(Order).filter(Order.id == order_id).first() is None

        # Verify items are deleted
        for item_id in item_ids:
            assert db_session.query(OrderItem).filter(
                OrderItem.id == item_id
            ).first() is None


class TestTransactionHandling:
    """Test transaction and rollback behavior."""

    def test_rollback_on_error(self, db_session: Session):
        """Test that failed transactions are rolled back."""
        # Clean up any existing data first
        db_session.query(OrderItem).delete()
        db_session.query(Order).delete()
        db_session.commit()

        order = Order()
        db_session.add(order)
        db_session.flush()

        try:
            # Cause an error by forcing a constraint violation
            # Create an item with an invalid enum value by bypassing validation
            from sqlalchemy import text
            db_session.execute(text("INSERT INTO order_items (order_id, item_name, status) VALUES (99999, 'Test', 'invalid')"))
            db_session.commit()
        except Exception:
            db_session.rollback()

        # Verify order was not committed
        assert db_session.query(Order).count() == 0
