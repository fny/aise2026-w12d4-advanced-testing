"""
Pact contract tests - Consumer-driven contract testing.

These tests focus on:
- Defining consumer expectations for the provider (API)
- Generating pact files that can be verified by the provider
- Testing API interactions from the consumer perspective
- Ensuring API changes don't break consumers

Pact workflow:
1. Consumer writes tests defining expected interactions
2. Pact generates a contract file (JSON)
3. Provider verifies they can fulfill the contract

Run these tests:
  Local:  pytest tests/test_05_contract_pact.py -v
  Docker: docker run --rm restaurant-order-api:latest pytest tests/test_05_contract_pact.py -v
"""

import pytest
import atexit
from pact import Consumer, Provider, Like, EachLike, Term
from api.database import ItemStatus


# Setup Pact between Consumer and Provider
pact = Consumer('OrderManagementConsumer').has_pact_with(
    Provider('OrderManagementProvider'),
    pact_dir='./pacts',
    publish_to_broker=False
)

# Start and stop pact mock server
pact.start_service()
atexit.register(pact.stop_service)


class TestOrderCreationContract:
    """Test order creation consumer contract."""

    def test_create_order_contract(self):
        """
        Define consumer expectation for creating an order.

        Consumer expects:
        - POST /orders with items array
        - Returns 201 with order containing id, items, timestamps
        - Each item has id, item_name, status, timestamps
        """
        expected_response = {
            "id": Like(1),
            "items": EachLike({
                "id": Like(1),
                "item_name": Like("Burger"),
                "status": Term(r"received|cooking|ready|served", "received"),
                "created_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                ),
                "updated_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                )
            }, minimum=1),
            "created_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            ),
            "updated_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            )
        }

        (pact
         .given('No orders exist')
         .upon_receiving('a request to create an order')
         .with_request('POST', '/orders')
         .with_body({
             "items": [
                 {"item_name": "Burger"},
                 {"item_name": "Fries"}
             ]
         })
         .will_respond_with(201, body=expected_response))

        with pact:
            import requests
            result = requests.post(
                f"{pact.uri}/orders",
                json={"items": [{"item_name": "Burger"}, {"item_name": "Fries"}]},
                headers={"Content-Type": "application/json"}
            )

            assert result.status_code == 201
            data = result.json()
            assert "id" in data
            assert len(data["items"]) >= 1
            assert data["items"][0]["status"] in ["received", "cooking", "ready", "served"]


class TestOrderRetrievalContract:
    """Test order retrieval consumer contract."""

    def test_get_order_contract(self):
        """
        Define consumer expectation for getting an order.

        Consumer expects:
        - GET /orders/{id}
        - Returns 200 with complete order data
        """
        expected_response = {
            "id": Like(1),
            "items": EachLike({
                "id": Like(1),
                "item_name": Like("Burger"),
                "status": Term(r"received|cooking|ready|served", "received"),
                "created_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                ),
                "updated_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                )
            }, minimum=1),
            "created_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            ),
            "updated_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            )
        }

        (pact
         .given('Order 1 exists with items')
         .upon_receiving('a request to get order 1')
         .with_request('GET', '/orders/1')
         .will_respond_with(200, body=expected_response))

        with pact:
            import requests
            result = requests.get(f"{pact.uri}/orders/1")

            assert result.status_code == 200
            data = result.json()
            assert "id" in data
            assert "items" in data
            assert len(data["items"]) >= 1

    def test_get_nonexistent_order_contract(self):
        """
        Define consumer expectation for getting a non-existent order.

        Consumer expects:
        - GET /orders/{id} for non-existent order
        - Returns 404 with error detail
        """
        expected_response = {
            "detail": Like("Order 99999 not found")
        }

        (pact
         .given('Order 99999 does not exist')
         .upon_receiving('a request to get non-existent order')
         .with_request('GET', '/orders/99999')
         .will_respond_with(404, body=expected_response))

        with pact:
            import requests
            result = requests.get(f"{pact.uri}/orders/99999")

            assert result.status_code == 404
            data = result.json()
            assert "detail" in data


class TestOrderListContract:
    """Test order listing consumer contract."""

    def test_list_orders_contract(self):
        """
        Define consumer expectation for listing orders.

        Consumer expects:
        - GET /orders
        - Returns 200 with array of orders
        """
        expected_response = EachLike({
            "id": Like(1),
            "items": EachLike({
                "id": Like(1),
                "item_name": Like("Burger"),
                "status": Term(r"received|cooking|ready|served", "received"),
                "created_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                ),
                "updated_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                )
            }, minimum=1),
            "created_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            ),
            "updated_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            )
        }, minimum=0)

        (pact
         .given('Multiple orders exist')
         .upon_receiving('a request to list orders')
         .with_request('GET', '/orders')
         .with_query({'skip': '0', 'limit': '100'})
         .will_respond_with(200, body=expected_response))

        with pact:
            import requests
            result = requests.get(f"{pact.uri}/orders", params={"skip": 0, "limit": 100})

            assert result.status_code == 200
            data = result.json()
            assert isinstance(data, list)


class TestItemStatusUpdateContract:
    """Test item status update consumer contract."""

    def test_update_item_status_contract(self):
        """
        Define consumer expectation for updating item status.

        Consumer expects:
        - PATCH /orders/{order_id}/items/{item_id}
        - Returns 200 with updated order
        """
        expected_response = {
            "id": Like(1),
            "items": EachLike({
                "id": Like(1),
                "item_name": Like("Burger"),
                "status": Term(r"received|cooking|ready|served", "cooking"),
                "created_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                ),
                "updated_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                )
            }, minimum=1),
            "created_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            ),
            "updated_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            )
        }

        (pact
         .given('Order 1 exists with item 1')
         .upon_receiving('a request to update item 1 status to cooking')
         .with_request('PATCH', '/orders/1/items/1')
         .with_body({"status": "cooking"})
         .will_respond_with(200, body=expected_response))

        with pact:
            import requests
            result = requests.patch(
                f"{pact.uri}/orders/1/items/1",
                json={"status": "cooking"},
                headers={"Content-Type": "application/json"}
            )

            assert result.status_code == 200
            data = result.json()
            assert "id" in data
            assert "items" in data


class TestOrderUpdateContract:
    """Test order update (adding items) consumer contract."""

    def test_add_items_to_order_contract(self):
        """
        Define consumer expectation for adding items to an order.

        Consumer expects:
        - PUT /orders/{id}
        - Returns 200 with updated order containing new items
        """
        expected_response = {
            "id": Like(1),
            "items": EachLike({
                "id": Like(1),
                "item_name": Like("Burger"),
                "status": Term(r"received|cooking|ready|served", "received"),
                "created_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                ),
                "updated_at": Term(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                    "2024-01-01T12:00:00.000000"
                )
            }, minimum=1),
            "created_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            ),
            "updated_at": Term(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{6}",
                "2024-01-01T12:00:00.000000"
            )
        }

        (pact
         .given('Order 1 exists')
         .upon_receiving('a request to add items to order 1')
         .with_request('PUT', '/orders/1')
         .with_body({
             "items": [
                 {"item_name": "Dessert"}
             ]
         })
         .will_respond_with(200, body=expected_response))

        with pact:
            import requests
            result = requests.put(
                f"{pact.uri}/orders/1",
                json={"items": [{"item_name": "Dessert"}]},
                headers={"Content-Type": "application/json"}
            )

            assert result.status_code == 200
            data = result.json()
            assert "id" in data
            assert "items" in data


class TestOrderDeletionContract:
    """Test order deletion consumer contract."""

    def test_delete_order_contract(self):
        """
        Define consumer expectation for deleting an order.

        Consumer expects:
        - DELETE /orders/{id}
        - Returns 204 with no content
        """
        (pact
         .given('Order 1 exists')
         .upon_receiving('a request to delete order 1')
         .with_request('DELETE', '/orders/1')
         .will_respond_with(204))

        with pact:
            import requests
            result = requests.delete(f"{pact.uri}/orders/1")

            assert result.status_code == 204
            assert result.text == ""
