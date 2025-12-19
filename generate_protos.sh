#!/bin/bash
# Generate Python gRPC stubs from proto files

echo "Generating Python gRPC stubs..."

python -m grpc_tools.protoc \
    -I./proto \
    --python_out=./generated \
    --grpc_python_out=./generated \
    ./proto/order_service.proto

echo "✓ Generated files in ./generated/"
echo "  - order_service_pb2.py"
echo "  - order_service_pb2_grpc.py"
