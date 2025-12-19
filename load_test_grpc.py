"""
Load testing for gRPC API.

Performs concurrent gRPC requests and measures performance.

Run this load test:
  Local:
    ./generate_protos.sh  # Generate protobuf files first
    python grpc_server.py  # Terminal 1
    python load_test_grpc.py  # Terminal 2

  Docker:
    docker run --rm restaurant-order-api:latest sh -c "./generate_protos.sh && python grpc_server.py &"  # Terminal 1
    docker run --rm restaurant-order-api:latest python load_test_grpc.py  # Terminal 2
"""

import sys
import grpc
import asyncio
import time
import statistics
from concurrent.futures import ThreadPoolExecutor
import random

# Add generated directory to path
sys.path.insert(0, './generated')

import order_service_pb2
import order_service_pb2_grpc


class GrpcLoadTester:
    """Load tester for gRPC service."""

    def __init__(self, host='localhost', port=50051):
        self.host = host
        self.port = port
        self.channel = grpc.insecure_channel(f'{host}:{port}')
        self.stub = order_service_pb2_grpc.OrderServiceStub(self.channel)
        self.order_ids = []

    def create_order(self):
        """Create an order and measure latency."""
        items = [
            random.choice(["Burger", "Pizza", "Pasta", "Salad", "Steak"])
            for _ in range(random.randint(1, 5))
        ]

        request = order_service_pb2.CreateOrderRequest(item_names=items)

        start = time.time()
        try:
            response = self.stub.CreateOrder(request)
            latency = (time.time() - start) * 1000  # Convert to ms

            if response.order.id:
                self.order_ids.append(response.order.id)
                return {'success': True, 'latency': latency}
            else:
                return {'success': False, 'latency': latency, 'error': 'No order ID'}

        except grpc.RpcError as e:
            latency = (time.time() - start) * 1000
            return {'success': False, 'latency': latency, 'error': str(e)}

    def get_order(self, order_id):
        """Get an order and measure latency."""
        request = order_service_pb2.GetOrderRequest(order_id=order_id)

        start = time.time()
        try:
            response = self.stub.GetOrder(request)
            latency = (time.time() - start) * 1000

            if response.order.id:
                return {'success': True, 'latency': latency}
            else:
                return {'success': False, 'latency': latency, 'error': 'No order returned'}

        except grpc.RpcError as e:
            latency = (time.time() - start) * 1000
            return {'success': False, 'latency': latency, 'error': str(e)}

    def list_orders(self):
        """List orders and measure latency."""
        request = order_service_pb2.ListOrdersRequest(skip=0, limit=10)

        start = time.time()
        try:
            response = self.stub.ListOrders(request)
            latency = (time.time() - start) * 1000
            return {'success': True, 'latency': latency, 'count': len(response.orders)}

        except grpc.RpcError as e:
            latency = (time.time() - start) * 1000
            return {'success': False, 'latency': latency, 'error': str(e)}

    def update_item_status(self, order_id, item_id, status):
        """Update item status and measure latency."""
        request = order_service_pb2.UpdateItemStatusRequest(
            order_id=order_id,
            item_id=item_id,
            status=status
        )

        start = time.time()
        try:
            response = self.stub.UpdateItemStatus(request)
            latency = (time.time() - start) * 1000
            return {'success': True, 'latency': latency}

        except grpc.RpcError as e:
            latency = (time.time() - start) * 1000
            return {'success': False, 'latency': latency, 'error': str(e)}

    def run_mixed_workload(self, num_requests=100):
        """Run a mixed workload and collect statistics."""
        print(f"\n=== Running gRPC Load Test ===")
        print(f"Target: {self.host}:{self.port}")
        print(f"Requests: {num_requests}\n")

        results = {
            'create_order': [],
            'get_order': [],
            'list_orders': [],
            'update_status': []
        }

        # Create some initial orders
        print("Creating initial orders...")
        for _ in range(10):
            result = self.create_order()
            if result['success']:
                results['create_order'].append(result['latency'])

        # Run mixed workload
        print(f"Running mixed workload ({num_requests} requests)...")
        for i in range(num_requests):
            operation = random.choices(
                ['create', 'get', 'list', 'update'],
                weights=[10, 5, 3, 2]
            )[0]

            if operation == 'create':
                result = self.create_order()
                if result['success']:
                    results['create_order'].append(result['latency'])

            elif operation == 'get' and self.order_ids:
                order_id = random.choice(self.order_ids)
                result = self.get_order(order_id)
                if result['success']:
                    results['get_order'].append(result['latency'])

            elif operation == 'list':
                result = self.list_orders()
                if result['success']:
                    results['list_orders'].append(result['latency'])

            elif operation == 'update' and self.order_ids:
                order_id = random.choice(self.order_ids)
                # For simplicity, assume item_id = 1 exists
                status = random.choice([
                    order_service_pb2.COOKING,
                    order_service_pb2.READY,
                    order_service_pb2.SERVED
                ])
                result = self.update_item_status(order_id, 1, status)
                if result['success']:
                    results['update_status'].append(result['latency'])

            # Progress indicator
            if (i + 1) % 20 == 0:
                print(f"  Progress: {i + 1}/{num_requests} requests")

        # Print statistics
        print("\n=== Results ===\n")
        for operation, latencies in results.items():
            if latencies:
                print(f"{operation}:")
                print(f"  Requests: {len(latencies)}")
                print(f"  Mean: {statistics.mean(latencies):.2f}ms")
                print(f"  Median: {statistics.median(latencies):.2f}ms")
                print(f"  P95: {sorted(latencies)[int(len(latencies) * 0.95)]:.2f}ms")
                print(f"  P99: {sorted(latencies)[int(len(latencies) * 0.99)]:.2f}ms")
                print(f"  Min: {min(latencies):.2f}ms")
                print(f"  Max: {max(latencies):.2f}ms")
                print()

    def close(self):
        """Close the gRPC channel."""
        self.channel.close()


def main():
    """Run the load test."""
    tester = GrpcLoadTester()

    try:
        tester.run_mixed_workload(num_requests=100)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    finally:
        tester.close()


if __name__ == '__main__':
    main()
