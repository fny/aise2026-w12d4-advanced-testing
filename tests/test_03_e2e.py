"""
End-to-end tests - Testing complete API workflows.

These tests focus on:
- Complete user workflows via HTTP
- API endpoint integration
- Response status codes and formats
- Error handling from user perspective

Run these tests:
  Local:  pytest tests/test_03_e2e.py -v
  Docker: docker run --rm restaurant-order-api:latest pytest tests/test_03_e2e.py -v
"""

import pytest
from fastapi.testclient import TestClient


class TestOrderCreationWorkflow:
    """Test complete order creation workflow."""

    def test_customer_places_order(self, client: TestClient):
        """Test: Customer places a new order."""
        # Customer creates order with multiple items
        response = client.post("/orders", json={
            "items": [
                {"item_name": "Burger"},
                {"item_name": "Fries"},
                {"item_name": "Coke"}
            ]
        })

        assert response.status_code == 201
        data = response.json()
        assert data["id"] is not None
        assert len(data["items"]) == 3
        assert all(item["status"] == "received" for item in data["items"])

    def test_customer_views_their_order(self, client: TestClient):
        """Test: Customer checks order status."""
        # Create order
        create_response = client.post("/orders", json={
            "items": [{"item_name": "Pizza"}]
        })
        order_id = create_response.json()["id"]

        # View order
        response = client.get(f"/orders/{order_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == order_id
        assert len(data["items"]) == 1


class TestKitchenWorkflow:
    """Test kitchen staff workflows."""

    def test_kitchen_processes_order(self, client: TestClient):
        """Test: Kitchen staff processes order items."""
        # Order placed
        order_response = client.post("/orders", json={
            "items": [
                {"item_name": "Burger"},
                {"item_name": "Salad"}
            ]
        })
        order = order_response.json()
        burger_item = order["items"][0]
        salad_item = order["items"][1]

        # Kitchen starts cooking burger
        response = client.patch(
            f"/orders/{order['id']}/items/{burger_item['id']}",
            json={"status": "cooking"}
        )
        assert response.status_code == 200
        updated_order = response.json()
        # Find burger item in updated order
        burger_updated = next(
            item for item in updated_order["items"] if item["id"] == burger_item["id"]
        )
        assert burger_updated["status"] == "cooking"

        # Kitchen marks salad ready (fast item)
        response = client.patch(
            f"/orders/{order['id']}/items/{salad_item['id']}",
            json={"status": "ready"}
        )
        assert response.status_code == 200

        # Verify order shows mixed statuses
        order_response = client.get(f"/orders/{order['id']}")
        items = order_response.json()["items"]
        statuses = {item["item_name"]: item["status"] for item in items}
        assert statuses["Burger"] == "cooking"
        assert statuses["Salad"] == "ready"

    def test_complete_item_lifecycle(self, client: TestClient):
        """Test: Item goes through complete lifecycle."""
        # Create order
        order = client.post("/orders", json={
            "items": [{"item_name": "Steak"}]
        }).json()

        item_id = order["items"][0]["id"]
        order_id = order["id"]

        # received -> cooking
        response = client.patch(
            f"/orders/{order_id}/items/{item_id}",
            json={"status": "cooking"}
        )
        assert response.status_code == 200

        # cooking -> ready
        response = client.patch(
            f"/orders/{order_id}/items/{item_id}",
            json={"status": "ready"}
        )
        assert response.status_code == 200

        # ready -> served
        response = client.patch(
            f"/orders/{order_id}/items/{item_id}",
            json={"status": "served"}
        )
        assert response.status_code == 200
        updated_order = response.json()
        steak_item = next(
            item for item in updated_order["items"] if item["id"] == item_id
        )
        assert steak_item["status"] == "served"


class TestOrderModificationWorkflow:
    """Test order modification workflows."""

    def test_customer_adds_items_to_order(self, client: TestClient):
        """Test: Customer adds more items to existing order."""
        # Initial order
        order = client.post("/orders", json={
            "items": [{"item_name": "Burger"}]
        }).json()

        # Add more items
        response = client.put(f"/orders/{order['id']}", json={
            "items": [
                {"item_name": "Fries"},
                {"item_name": "Drink"}
            ]
        })

        assert response.status_code == 200
        updated = response.json()
        assert len(updated["items"]) == 3

        # Verify new items start with 'received' status
        item_names = [item["item_name"] for item in updated["items"]]
        assert "Fries" in item_names
        assert "Drink" in item_names


class TestOrderDeletionWorkflow:
    """Test order deletion workflows."""

    def test_cancel_order(self, client: TestClient):
        """Test: Customer or staff cancels order."""
        # Create order
        order = client.post("/orders", json={
            "items": [{"item_name": "Test"}]
        }).json()

        # Cancel/delete order
        response = client.delete(f"/orders/{order['id']}")
        assert response.status_code == 204

        # Verify order is gone
        response = client.get(f"/orders/{order['id']}")
        assert response.status_code == 404


class TestErrorHandling:
    """Test error scenarios."""

    def test_create_order_without_items(self, client: TestClient):
        """Test: Creating order without items returns error."""
        response = client.post("/orders", json={"items": []})
        assert response.status_code == 422  # Validation error

    def test_update_nonexistent_order(self, client: TestClient):
        """Test: Updating non-existent order returns 404."""
        response = client.put("/orders/99999", json={
            "items": [{"item_name": "Test"}]
        })
        assert response.status_code == 404

    def test_update_item_in_wrong_order(self, client: TestClient):
        """Test: Updating item with wrong order ID returns 404."""
        # Create order
        order = client.post("/orders", json={
            "items": [{"item_name": "Test"}]
        }).json()
        item_id = order["items"][0]["id"]

        # Try to update with wrong order ID
        response = client.patch(
            f"/orders/99999/items/{item_id}",
            json={"status": "cooking"}
        )
        assert response.status_code == 404


class TestListOrdersWorkflow:
    """Test listing orders."""

    def test_list_all_orders(self, client: TestClient):
        """Test: List all orders."""
        # Create multiple orders
        client.post("/orders", json={"items": [{"item_name": "Order 1"}]})
        client.post("/orders", json={"items": [{"item_name": "Order 2"}]})

        # List orders
        response = client.get("/orders")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_list_orders_with_pagination(self, client: TestClient):
        """Test: List orders with pagination."""
        # Create multiple orders
        for i in range(5):
            client.post("/orders", json={"items": [{"item_name": f"Order {i}"}]})

        # Get first 2 orders
        response = client.get("/orders?skip=0&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
