"""Pydantic models for API request and response validation."""

from pydantic import BaseModel, Field, field_validator
from typing import List
from datetime import datetime
from enum import Enum


class ItemStatus(str, Enum):
    """Item status enum for API."""
    RECEIVED = "received"
    COOKING = "cooking"
    READY = "ready"
    SERVED = "served"


class OrderItemCreate(BaseModel):
    """Schema for creating an order item."""
    item_name: str = Field(..., min_length=1, max_length=200, description="Name of the item")

    @field_validator('item_name')
    @classmethod
    def validate_item_name(cls, v: str) -> str:
        """Validate that item name is not empty or whitespace."""
        if not v.strip():
            raise ValueError('Item name cannot be empty or whitespace')
        return v.strip()


class OrderItemResponse(BaseModel):
    """Schema for order item in responses."""
    id: int
    item_name: str
    status: ItemStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderItemStatusUpdate(BaseModel):
    """Schema for updating item status."""
    status: ItemStatus


class OrderCreate(BaseModel):
    """Schema for creating an order."""
    items: List[OrderItemCreate] = Field(..., min_length=1, description="List of items in the order")

    @field_validator('items')
    @classmethod
    def validate_items(cls, v: List[OrderItemCreate]) -> List[OrderItemCreate]:
        """Validate that order has at least one item."""
        if not v:
            raise ValueError('Order must contain at least one item')
        return v


class OrderUpdate(BaseModel):
    """Schema for updating an order (adding items)."""
    items: List[OrderItemCreate] = Field(..., min_length=1, description="Items to add to the order")


class OrderResponse(BaseModel):
    """Schema for order in responses."""
    id: int
    items: List[OrderItemResponse]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
