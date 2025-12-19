"""
Load testing for REST API using locust.

Run this load test:
  Local:
    uvicorn api.main:app --reload  # Terminal 1
    locust -f load_test_rest.py --host=http://localhost:8000  # Terminal 2
    # Open http://localhost:8089 to configure and start the test

  Docker:
    docker-compose --profile load-test up
    # Open http://localhost:8089 to configure and start the test
"""

from locust import HttpUser, task, between
import random


class OrderUser(HttpUser):
    """Simulates a user interacting with the REST API."""

    wait_time = between(0.5, 2.0)  # Wait 0.5-2 seconds between tasks

    def on_start(self):
        """Called when a simulated user starts."""
        self.order_ids = []

    @task(10)
    def create_order(self):
        """Create an order (most common operation)."""
        items = [
            {"item_name": random.choice(["Burger", "Pizza", "Pasta", "Salad", "Steak"])}
            for _ in range(random.randint(1, 5))
        ]

        with self.client.post(
            "/orders",
            json={"items": items},
            catch_response=True
        ) as response:
            if response.status_code == 201:
                data = response.json()
                self.order_ids.append(data["id"])
                response.success()
            else:
                response.failure(f"Got status {response.status_code}")

    @task(5)
    def list_orders(self):
        """List orders (moderate frequency)."""
        self.client.get("/orders?skip=0&limit=10")

    @task(3)
    def get_order(self):
        """Get a specific order (less frequent)."""
        if self.order_ids:
            order_id = random.choice(self.order_ids)
            self.client.get(f"/orders/{order_id}")

    @task(2)
    def update_item_status(self):
        """Update item status (occasional)."""
        if self.order_ids:
            order_id = random.choice(self.order_ids)

            # Get the order first
            response = self.client.get(f"/orders/{order_id}")
            if response.status_code == 200:
                order = response.json()
                if order["items"]:
                    item = random.choice(order["items"])
                    new_status = random.choice(["cooking", "ready", "served"])

                    self.client.patch(
                        f"/orders/{order_id}/items/{item['id']}",
                        json={"status": new_status}
                    )

    @task(1)
    def health_check(self):
        """Check health endpoint (rare)."""
        self.client.get("/health")
