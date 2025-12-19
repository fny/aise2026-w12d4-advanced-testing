"""
gRPC server for order management.

Provides gRPC interface alongside REST API for performance comparison.

Run this server:
  Local:
    ./generate_protos.sh  # Generate protobuf files first
    python grpc_server.py

  Docker:
    docker run --rm -p 50051:50051 restaurant-order-api:latest sh -c "./generate_protos.sh && python grpc_server.py"
"""

import sys
import grpc
from concurrent import futures
from datetime import datetime

# Add generated directory to path
sys.path.insert(0, './generated')

import order_service_pb2
import order_service_pb2_grpc

from api.database import Database, Order, OrderItem, ItemStatus as DBItemStatus


class OrderServicer(order_service_pb2_grpc.OrderServiceServicer):
    """Implementation of OrderService gRPC service."""

    def __init__(self):
        # Create separate database instance for gRPC
        self.db = Database("sqlite:///./orders_grpc.db")
        self.db.create_tables()

    def _status_to_proto(self, db_status: DBItemStatus) -> int:
        """Convert database status to proto enum."""
        mapping = {
            DBItemStatus.RECEIVED: order_service_pb2.RECEIVED,
            DBItemStatus.COOKING: order_service_pb2.COOKING,
            DBItemStatus.READY: order_service_pb2.READY,
            DBItemStatus.SERVED: order_service_pb2.SERVED,
        }
        return mapping.get(db_status, order_service_pb2.RECEIVED)

    def _status_from_proto(self, proto_status: int) -> DBItemStatus:
        """Convert proto enum to database status."""
        mapping = {
            order_service_pb2.RECEIVED: DBItemStatus.RECEIVED,
            order_service_pb2.COOKING: DBItemStatus.COOKING,
            order_service_pb2.READY: DBItemStatus.READY,
            order_service_pb2.SERVED: DBItemStatus.SERVED,
        }
        return mapping.get(proto_status, DBItemStatus.RECEIVED)

    def _order_to_proto(self, order: Order) -> order_service_pb2.Order:
        """Convert database Order to proto Order."""
        items = []
        for item in order.items:
            proto_item = order_service_pb2.OrderItem(
                id=item.id,
                item_name=item.item_name,
                status=self._status_to_proto(item.status),
                created_at=item.created_at.isoformat(),
                updated_at=item.updated_at.isoformat()
            )
            items.append(proto_item)

        return order_service_pb2.Order(
            id=order.id,
            items=items,
            created_at=order.created_at.isoformat(),
            updated_at=order.updated_at.isoformat()
        )

    def CreateOrder(self, request, context):
        """Create a new order."""
        session = next(self.db.get_session())
        try:
            # Create order
            new_order = Order()
            session.add(new_order)
            session.flush()

            # Create items
            for item_name in request.item_names:
                item = OrderItem(
                    order_id=new_order.id,
                    item_name=item_name,
                    status=DBItemStatus.RECEIVED
                )
                session.add(item)

            session.commit()
            session.refresh(new_order)

            return order_service_pb2.OrderResponse(
                order=self._order_to_proto(new_order)
            )

        except Exception as e:
            session.rollback()
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            return order_service_pb2.OrderResponse()
        finally:
            session.close()

    def GetOrder(self, request, context):
        """Get an order by ID."""
        session = next(self.db.get_session())
        try:
            order = session.query(Order).filter(Order.id == request.order_id).first()

            if not order:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Order {request.order_id} not found")
                return order_service_pb2.OrderResponse()

            return order_service_pb2.OrderResponse(
                order=self._order_to_proto(order)
            )

        finally:
            session.close()

    def ListOrders(self, request, context):
        """List all orders with pagination."""
        session = next(self.db.get_session())
        try:
            skip = request.skip if request.skip > 0 else 0
            limit = request.limit if request.limit > 0 else 100

            orders = session.query(Order).offset(skip).limit(limit).all()

            proto_orders = [self._order_to_proto(order) for order in orders]

            return order_service_pb2.ListOrdersResponse(orders=proto_orders)

        finally:
            session.close()

    def UpdateItemStatus(self, request, context):
        """Update item status."""
        session = next(self.db.get_session())
        try:
            # Verify order exists
            order = session.query(Order).filter(Order.id == request.order_id).first()
            if not order:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Order {request.order_id} not found")
                return order_service_pb2.OrderResponse()

            # Get item and verify it belongs to the order
            item = session.query(OrderItem).filter(
                OrderItem.id == request.item_id,
                OrderItem.order_id == request.order_id
            ).first()

            if not item:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(
                    f"Item {request.item_id} not found in order {request.order_id}"
                )
                return order_service_pb2.OrderResponse()

            # Update status
            item.status = self._status_from_proto(request.status)
            item.updated_at = datetime.utcnow()
            order.updated_at = datetime.utcnow()

            session.commit()
            session.refresh(order)

            return order_service_pb2.OrderResponse(
                order=self._order_to_proto(order)
            )

        except Exception as e:
            session.rollback()
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            return order_service_pb2.OrderResponse()
        finally:
            session.close()

    def DeleteOrder(self, request, context):
        """Delete an order."""
        session = next(self.db.get_session())
        try:
            order = session.query(Order).filter(Order.id == request.order_id).first()

            if not order:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Order {request.order_id} not found")
                return order_service_pb2.Empty()

            session.delete(order)
            session.commit()

            return order_service_pb2.Empty()

        except Exception as e:
            session.rollback()
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            return order_service_pb2.Empty()
        finally:
            session.close()


def serve(port=50051):
    """Start gRPC server."""
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    order_service_pb2_grpc.add_OrderServiceServicer_to_server(
        OrderServicer(), server
    )
    server.add_insecure_port(f'[::]:{port}')
    server.start()
    print(f"gRPC server started on port {port}")
    server.wait_for_termination()


if __name__ == '__main__':
    serve()
