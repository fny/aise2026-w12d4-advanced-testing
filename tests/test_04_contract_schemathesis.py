"""
Schemathesis contract tests - Property-based API schema testing.

These tests focus on:
- Automatically generating test cases from OpenAPI schema
- Property-based testing with fuzzing
- Finding edge cases and schema violations
- Validating all endpoints against their specifications

Schemathesis workflow:
1. Load OpenAPI schema from running server
2. Automatically generate test cases for all endpoints
3. Fuzz inputs to find edge cases
4. Validate responses match schema definitions

Note: Server must be running for these tests.

Run these tests:
  Local:
    uvicorn api.main:app --reload  # Terminal 1
    pytest tests/test_04_contract_schemathesis.py -v  # Terminal 2

  Docker:
    docker-compose up -d api  # Start server
    docker run --rm --network w12d4-advanced-testing_default restaurant-order-api:latest pytest tests/test_04_contract_schemathesis.py -v
"""

import pytest
import schemathesis
from hypothesis import settings, Phase
from fastapi.testclient import TestClient


# Load schema from the FastAPI application
# Option 1: From running server (recommended for real scenarios)
# schema = schemathesis.from_uri("http://localhost:8000/openapi.json")

# Option 2: From the app directly (for testing without running server)
from api.main import app
schema = schemathesis.from_asgi("/openapi.json", app)


@schema.parametrize()
@settings(
    max_examples=50,
    deadline=None,
    phases=[Phase.explicit, Phase.generate]
)
def test_api_schema_conformance(case):
    """
    Automatically test all API endpoints against OpenAPI schema.

    Schemathesis will:
    - Generate test cases for all endpoints
    - Test with various input combinations
    - Validate responses match schema
    - Find edge cases and violations
    """
    response = case.call_asgi()
    case.validate_response(response)


@schema.parametrize(endpoint="/orders")
@settings(
    max_examples=30,
    deadline=None
)
def test_orders_endpoint_schema(case):
    """
    Focused testing on /orders endpoint.

    Tests both GET (list) and POST (create) operations.
    """
    response = case.call_asgi()
    case.validate_response(response)

    # Additional assertions for orders endpoint
    if case.method == "GET" and response.status_code == 200:
        data = response.get_json()
        assert isinstance(data, list), "GET /orders should return a list"


@schema.parametrize(endpoint="/orders/{order_id}")
@settings(
    max_examples=20,
    deadline=None
)
def test_order_detail_endpoint_schema(case):
    """
    Focused testing on /orders/{order_id} endpoint.

    Tests GET, PUT, and DELETE operations.
    """
    response = case.call_asgi()

    # For this endpoint, we expect either success or 404
    # Schemathesis will generate various order_id values
    assert response.status_code in [200, 204, 404, 422]

    if response.status_code in [200, 404]:
        case.validate_response(response)


@schema.parametrize(endpoint="/orders/{order_id}/items/{item_id}")
@settings(
    max_examples=20,
    deadline=None
)
def test_item_status_update_schema(case):
    """
    Focused testing on item status update endpoint.

    Tests PATCH operation with various status values.
    """
    response = case.call_asgi()

    # Expect success, not found, or validation error
    assert response.status_code in [200, 404, 422]

    if response.status_code in [200, 404, 422]:
        case.validate_response(response)


class TestSchemaProperties:
    """Test specific schema properties and business rules."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_order_creation_requires_items(self, client):
        """
        Schema property: Orders must have at least one item.

        This tests the min_length validation on items array.
        """
        # Empty items array should fail
        response = client.post("/orders", json={"items": []})
        assert response.status_code == 422

        # Valid items array should succeed
        response = client.post("/orders", json={
            "items": [{"item_name": "Test"}]
        })
        assert response.status_code == 201

    def test_item_name_constraints(self, client):
        """
        Schema property: Item names have specific constraints.

        - Must not be empty
        - Must not be whitespace only
        - Maximum 200 characters
        """
        # Empty string
        response = client.post("/orders", json={
            "items": [{"item_name": ""}]
        })
        assert response.status_code == 422

        # Whitespace only
        response = client.post("/orders", json={
            "items": [{"item_name": "   "}]
        })
        assert response.status_code == 422

        # Too long (>200 chars)
        response = client.post("/orders", json={
            "items": [{"item_name": "x" * 201}]
        })
        assert response.status_code == 422

        # Valid name
        response = client.post("/orders", json={
            "items": [{"item_name": "Valid Item"}]
        })
        assert response.status_code == 201

    def test_status_enum_validation(self, client):
        """
        Schema property: Status must be valid enum value.

        Valid values: received, cooking, ready, served
        """
        # Create order first
        order = client.post("/orders", json={
            "items": [{"item_name": "Test"}]
        }).json()

        # Invalid status
        response = client.patch(
            f"/orders/{order['id']}/items/{order['items'][0]['id']}",
            json={"status": "invalid"}
        )
        assert response.status_code == 422

        # Valid statuses
        for status in ["received", "cooking", "ready", "served"]:
            response = client.patch(
                f"/orders/{order['id']}/items/{order['items'][0]['id']}",
                json={"status": status}
            )
            assert response.status_code == 200

    def test_response_includes_required_fields(self, client):
        """
        Schema property: Responses include all required fields.

        OrderResponse must have: id, items, created_at, updated_at
        OrderItemResponse must have: id, item_name, status, created_at, updated_at
        """
        # Create order
        response = client.post("/orders", json={
            "items": [{"item_name": "Test Item"}]
        })
        assert response.status_code == 201

        data = response.json()

        # Check order fields
        assert "id" in data
        assert "items" in data
        assert "created_at" in data
        assert "updated_at" in data

        # Check item fields
        assert len(data["items"]) > 0
        item = data["items"][0]
        assert "id" in item
        assert "item_name" in item
        assert "status" in item
        assert "created_at" in item
        assert "updated_at" in item

    def test_response_field_types(self, client):
        """
        Schema property: Response fields have correct types.
        """
        # Create order
        response = client.post("/orders", json={
            "items": [{"item_name": "Test"}]
        })
        data = response.json()

        # Check types
        assert isinstance(data["id"], int)
        assert isinstance(data["items"], list)
        assert isinstance(data["created_at"], str)
        assert isinstance(data["updated_at"], str)

        item = data["items"][0]
        assert isinstance(item["id"], int)
        assert isinstance(item["item_name"], str)
        assert isinstance(item["status"], str)
        assert isinstance(item["created_at"], str)
        assert isinstance(item["updated_at"], str)


class TestEdgeCasesWithSchemathesis:
    """Test edge cases that Schemathesis might discover."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_very_long_item_names(self, client):
        """Test behavior with maximum length item names."""
        # Exactly 200 characters (should work)
        response = client.post("/orders", json={
            "items": [{"item_name": "x" * 200}]
        })
        assert response.status_code == 201

    def test_special_characters_in_item_names(self, client):
        """Test item names with special characters."""
        special_names = [
            "Burger & Fries",
            "Coffee ☕",
            "Price: $10.99",
            "Item #1",
            "50% Off Special",
            "Meal (Large)"
        ]

        for name in special_names:
            response = client.post("/orders", json={
                "items": [{"item_name": name}]
            })
            assert response.status_code == 201

    def test_many_items_in_order(self, client):
        """Test orders with many items."""
        # Create order with 50 items
        items = [{"item_name": f"Item {i}"} for i in range(50)]
        response = client.post("/orders", json={"items": items})
        assert response.status_code == 201

        data = response.json()
        assert len(data["items"]) == 50

    def test_pagination_edge_cases(self, client):
        """Test pagination with edge case values."""
        # Create some orders
        for i in range(5):
            client.post("/orders", json={"items": [{"item_name": f"Order {i}"}]})

        # Test various pagination parameters
        test_cases = [
            (0, 1),      # First item
            (0, 100),    # Default
            (2, 2),      # Skip some
            (0, 0),      # Limit 0
            (100, 10),   # Skip beyond available
        ]

        for skip, limit in test_cases:
            response = client.get(f"/orders?skip={skip}&limit={limit}")
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)

    def test_concurrent_status_updates(self, client):
        """
        Test updating same item status multiple times.

        This simulates rapid status changes in a real kitchen.
        """
        # Create order
        order = client.post("/orders", json={
            "items": [{"item_name": "Steak"}]
        }).json()

        item_id = order["items"][0]["id"]
        order_id = order["id"]

        # Rapidly update status through lifecycle
        statuses = ["received", "cooking", "ready", "served"]
        for status in statuses:
            response = client.patch(
                f"/orders/{order_id}/items/{item_id}",
                json={"status": status}
            )
            assert response.status_code == 200

    def test_delete_and_recreate_order(self, client):
        """Test deleting and recreating orders with same data."""
        order_data = {"items": [{"item_name": "Test"}]}

        # Create, delete, create again
        order1 = client.post("/orders", json=order_data).json()
        client.delete(f"/orders/{order1['id']}")

        order2 = client.post("/orders", json=order_data).json()
        assert order2["id"] != order1["id"]  # Should get new ID
