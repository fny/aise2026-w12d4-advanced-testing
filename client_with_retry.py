"""
Resilient HTTP client with exponential backoff retry logic.

Demonstrates how clients can handle transient failures.

Run this demo:
  Local:
    uvicorn api.main:app --reload  # Terminal 1
    python client_with_retry.py  # Terminal 2

  Docker:
    docker-compose up -d api  # Start server
    docker run --rm --network w12d4-advanced-testing_default restaurant-order-api:latest python client_with_retry.py
"""

import time
import requests
from typing import Optional, Dict, Any


class ResilientClient:
    """HTTP client with retry logic for resilience."""

    def __init__(self, base_url: str = "http://localhost:8000", max_retries: int = 3):
        self.base_url = base_url
        self.max_retries = max_retries

    def _retry_with_backoff(self, method: str, url: str, **kwargs) -> requests.Response:
        """
        Make HTTP request with exponential backoff retry.

        Retries on:
        - 503 Service Unavailable (chaos errors)
        - Connection errors
        - Timeouts
        """
        for attempt in range(self.max_retries + 1):
            try:
                response = requests.request(method, url, **kwargs)

                # Retry on 503 (chaos/temporary failure)
                if response.status_code == 503:
                    if attempt < self.max_retries:
                        wait_time = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
                        print(f"Got 503, retrying in {wait_time}s... (attempt {attempt + 1}/{self.max_retries})")
                        time.sleep(wait_time)
                        continue

                # Success or non-retryable error
                return response

            except (requests.ConnectionError, requests.Timeout) as e:
                if attempt < self.max_retries:
                    wait_time = 2 ** attempt
                    print(f"Connection error, retrying in {wait_time}s... (attempt {attempt + 1}/{self.max_retries})")
                    time.sleep(wait_time)
                else:
                    raise

        # If we get here, all retries failed
        return response

    def create_order(self, items: list) -> Optional[Dict[str, Any]]:
        """Create an order with retry logic."""
        url = f"{self.base_url}/orders"
        response = self._retry_with_backoff(
            "POST",
            url,
            json={"items": items},
            timeout=5
        )

        if response.status_code == 201:
            return response.json()
        else:
            print(f"Failed to create order: {response.status_code}")
            return None

    def get_order(self, order_id: int) -> Optional[Dict[str, Any]]:
        """Get an order with retry logic."""
        url = f"{self.base_url}/orders/{order_id}"
        response = self._retry_with_backoff("GET", url, timeout=5)

        if response.status_code == 200:
            return response.json()
        elif response.status_code == 404:
            print(f"Order {order_id} not found")
            return None
        else:
            print(f"Failed to get order: {response.status_code}")
            return None

    def update_item_status(self, order_id: int, item_id: int, status: str) -> bool:
        """Update item status with retry logic."""
        url = f"{self.base_url}/orders/{order_id}/items/{item_id}"
        response = self._retry_with_backoff(
            "PATCH",
            url,
            json={"status": status},
            timeout=5
        )

        return response.status_code == 200

    def list_orders(self, skip: int = 0, limit: int = 100) -> list:
        """List orders with retry logic."""
        url = f"{self.base_url}/orders"
        response = self._retry_with_backoff(
            "GET",
            url,
            params={"skip": skip, "limit": limit},
            timeout=5
        )

        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed to list orders: {response.status_code}")
            return []


def demo_resilience():
    """Demonstrate resilient client behavior."""
    print("=== Resilient Client Demo ===\n")

    client = ResilientClient(max_retries=3)

    # Enable chaos
    print("1. Enabling moderate chaos (15% errors)...")
    requests.post("http://localhost:8000/chaos/scenario/moderate_errors")
    time.sleep(0.5)

    # Create order with retries
    print("\n2. Creating order (with automatic retries)...")
    order = client.create_order([
        {"item_name": "Burger"},
        {"item_name": "Fries"}
    ])

    if order:
        print(f"✓ Order created successfully: ID {order['id']}")

        # Update item status
        print("\n3. Updating item status...")
        item_id = order['items'][0]['id']
        success = client.update_item_status(order['id'], item_id, "cooking")

        if success:
            print(f"✓ Item {item_id} status updated to 'cooking'")

        # Get order
        print("\n4. Retrieving order...")
        retrieved = client.get_order(order['id'])
        if retrieved:
            print(f"✓ Order retrieved: {len(retrieved['items'])} items")

    # Reset chaos
    print("\n5. Resetting chaos...")
    requests.post("http://localhost:8000/chaos/reset")
    print("✓ Chaos disabled\n")


if __name__ == "__main__":
    demo_resilience()
