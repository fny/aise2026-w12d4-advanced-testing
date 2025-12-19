"""Order management API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from ..database import get_db, Order, OrderItem, ItemStatus
from ..models import (
    OrderCreate,
    OrderResponse,
    OrderUpdate,
    OrderItemStatusUpdate,
)

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(order_data: OrderCreate, db: Session = Depends(get_db)):
    """
    Create a new order with items.

    Each item will start with 'received' status.
    """
    # Create order
    new_order = Order()
    db.add(new_order)
    db.flush()  # Get the order ID

    # Create items
    for item_data in order_data.items:
        item = OrderItem(
            order_id=new_order.id,
            item_name=item_data.item_name,
            status=ItemStatus.RECEIVED
        )
        db.add(item)

    db.commit()
    db.refresh(new_order)
    return new_order


@router.get("", response_model=List[OrderResponse])
def list_orders(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    List all orders with their items.

    Supports pagination via skip/limit parameters.
    """
    orders = db.query(Order).offset(skip).limit(limit).all()
    return orders


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db)):
    """Get a specific order by ID."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found"
        )
    return order


@router.put("/{order_id}", response_model=OrderResponse)
def update_order(order_id: int, order_data: OrderUpdate, db: Session = Depends(get_db)):
    """
    Update an order by adding new items.

    Existing items are preserved. New items start with 'received' status.
    """
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found"
        )

    # Add new items
    for item_data in order_data.items:
        item = OrderItem(
            order_id=order.id,
            item_name=item_data.item_name,
            status=ItemStatus.RECEIVED
        )
        db.add(item)

    # Update order's updated_at timestamp
    order.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(order)
    return order


@router.patch("/{order_id}/items/{item_id}", response_model=OrderResponse)
def update_item_status(
    order_id: int,
    item_id: int,
    status_update: OrderItemStatusUpdate,
    db: Session = Depends(get_db)
):
    """
    Update the status of a specific item in an order.

    Status progression: received -> cooking -> ready -> served
    """
    # Verify order exists
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found"
        )

    # Get item and verify it belongs to the order
    item = db.query(OrderItem).filter(
        OrderItem.id == item_id,
        OrderItem.order_id == order_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item {item_id} not found in order {order_id}"
        )

    # Update status
    item.status = status_update.status
    item.updated_at = datetime.utcnow()

    # Update order's updated_at timestamp
    order.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(order)
    return order


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order(order_id: int, db: Session = Depends(get_db)):
    """
    Delete an order and all its items.

    Uses CASCADE delete - all items are automatically removed.
    """
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found"
        )

    db.delete(order)
    db.commit()
