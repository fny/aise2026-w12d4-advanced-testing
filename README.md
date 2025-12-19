# Threads: A VC Worthy Restaurant

A comprehensive FastAPI application demonstrating best practices for testing at multiple levels, chaos engineering, concurrent systems, and containerization.

## 🚀 Features

- **Item-level order tracking** - Each item in an order has its own status (not order-level)
- **Status workflow**: received → cooking → ready → served
- **SQLAlchemy ORM** with SQLite database
- **Comprehensive test suite** demonstrating 6 testing levels
- **Chaos engineering** - Fault injection middleware for resilience testing
- **Multi-kitchen concurrent system** - Demonstrates multiprocessing and threading
- **Dual protocols** - REST (FastAPI) and gRPC for performance comparison
- **Load testing** - Built-in load testing for REST and gRPC
- **Docker support** - Full containerization with Docker Compose
- **Production-ready** - Health checks, monitoring, and deployment configs

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [Architecture](#architecture)
- [Setup Options](#setup-options)
- [API Reference](#api-endpoints)
- [Testing Strategy](#testing-strategy)
- [Chaos Engineering](#chaos-engineering)
- [Multi-Kitchen Concurrent System](#multi-kitchen-concurrent-system)
- [Load Testing](#load-testing)
- [Docker Deployment](#docker-deployment)
- [Example Usage](#example-usage)
- [Development Guide](#development-guide)

## ⚡ Quick Start

### With Docker (Recommended)

```bash
# Start the API
docker-compose up -d api

# API is available at http://localhost:8000
# Documentation at http://localhost:8000/docs

# View logs
docker-compose logs -f api

# Stop
docker-compose down
```

### Without Docker

```bash
# Install dependencies
uv sync --all-extras

# Run API
uvicorn api.main:app --reload
```

Visit http://localhost:8000/docs for interactive API documentation.

## 🏗️ Architecture

```
.
├── api/                                    # FastAPI Application
│   ├── __init__.py
│   ├── main.py                            # FastAPI app with chaos middleware
│   ├── models.py                          # Pydantic models
│   ├── database.py                        # SQLAlchemy models & DB setup
│   ├── faults.py                          # Chaos engineering middleware
│   └── routes/
│       └── orders.py                      # Order CRUD endpoints
│
├── chaos/                                  # Multi-Kitchen Concurrent System
│   ├── __init__.py
│   ├── config.py                          # System configuration
│   ├── models.py                          # Data models
│   ├── kitchen.py                         # Kitchen process (multiprocessing)
│   ├── coordinator.py                     # Global coordinator
│   ├── system.py                          # System orchestration
│   ├── demo_baseline.py                   # Baseline demo
│   ├── demo_moderate_chaos.py             # Chaos demo
│   ├── demo_scaling.py                    # Scaling demo
│   ├── test_concurrent_system.py          # Concurrent tests
│   └── README.md                          # Chaos system docs
│
├── tests/                                  # Test Suite
│   ├── conftest.py                        # Shared fixtures
│   ├── test_01_unit.py                    # Pure business logic
│   ├── test_02_integration.py             # Database interactions
│   ├── test_03_e2e.py                     # API workflows
│   ├── test_04_contract_schemathesis.py   # Property-based tests
│   ├── test_05_contract_pact.py           # Consumer-driven contracts
│   └── test_06_chaos.py                   # Chaos engineering tests
│
├── proto/                                  # gRPC Protocol Buffers
│   └── order_service.proto
│
├── Dockerfile                              # Multi-stage build
├── docker-compose.yml                      # Service orchestration
├── docker-entrypoint.sh                    # Container initialization
├── .dockerignore                           # Build optimization
│
├── grpc_server.py                          # gRPC server implementation
├── load_test_rest.py                       # REST load testing (Locust)
├── load_test_grpc.py                       # gRPC load testing
├── client_with_retry.py                    # Resilient client demo
├── generate_protos.sh                      # Generate gRPC stubs
└── pyproject.toml                          # uv configuration
```

## 🔧 Setup Options

### Prerequisites
- Python 3.10+ (for local setup)
- Docker & Docker Compose (for containerized setup)
- uv package manager (for local setup)

### Option 1: Docker (Fastest)

**Start everything**:
```bash
docker-compose up -d
```

**Run specific services**:
```bash
# Just the API
docker-compose up -d api

# Chaos demo
docker-compose --profile demo up chaos-demo

# Load tests
docker-compose --profile load-test up load-test
```

**Access**:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

**Docker commands in files**:
All demo and test files include `# Docker:` comments showing how to run them in containers.

### Option 2: Local Development

```bash
# Install dependencies (choose one)
uv sync --extra test      # Testing only
uv sync --extra grpc      # gRPC only
uv sync --extra load      # Load testing only
uv sync --all-extras      # Everything (recommended)

# Run the API
uvicorn api.main:app --reload

# Run gRPC server (optional)
./generate_protos.sh
python grpc_server.py
```

## 📊 Database Schema

### Orders Table
- `id` (PK)
- `created_at`
- `updated_at`

### OrderItems Table
- `id` (PK)
- `order_id` (FK → orders.id, CASCADE DELETE)
- `item_name` (String, max 200 chars)
- `status` (Enum: received/cooking/ready/served)
- `created_at`
- `updated_at`

**Key Feature**: Deleting an order automatically deletes all its items (cascade).

## 🌐 API Endpoints

### Order Operations
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST   | /orders  | Create order with items (all start as "received") |
| GET    | /orders  | List all orders with pagination (skip/limit) |
| GET    | /orders/{id} | Get specific order with all items |
| PUT    | /orders/{id} | Add new items to existing order |
| PATCH  | /orders/{id}/items/{item_id} | Update individual item status |
| DELETE | /orders/{id} | Delete order (cascade to items) |

### Health & Monitoring
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET    | / | Health check with chaos status |
| GET    | /health | Detailed health check with DB connection test |

### Chaos Engineering
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET    | /chaos | Get current chaos configuration |
| POST   | /chaos/config | Set custom chaos configuration |
| POST   | /chaos/scenario/{name} | Apply predefined scenario |
| POST   | /chaos/reset | Reset chaos to disabled |

**Available Chaos Scenarios**:
- `baseline` - No chaos (0% errors, 0% latency)
- `moderate_errors` - 15% error rate
- `moderate_latency` - 30% slow requests (200-800ms)
- `mixed_chaos` - 10% errors + 20% latency
- `extreme_errors` - 50% error rate
- `extreme_latency` - 50% very slow (500-2000ms)
- `disaster` - 30% errors + 40% high latency

## 🧪 Testing Strategy

This project demonstrates **6 levels of testing**, each with specific focus:

### 1. Unit Tests (`test_01_unit.py`)
**Focus**: Pure business logic, no I/O

```bash
# Local
pytest tests/test_01_unit.py -v

# Docker
docker run --rm restaurant-order-api:latest pytest tests/test_01_unit.py -v
```

**Tests**:
- Pydantic model validation
- Status enum validation
- Item name validation (trimming, empty, max length)
- Order validation (≥1 item required)

### 2. Integration Tests (`test_02_integration.py`)
**Focus**: Database operations and ORM behavior

```bash
# Local
pytest tests/test_02_integration.py -v

# Docker
docker run --rm restaurant-order-api:latest pytest tests/test_02_integration.py -v
```

**Tests**:
- CRUD operations
- Relationships
- Cascade delete
- Transaction rollbacks

### 3. E2E Tests (`test_03_e2e.py`)
**Focus**: Complete HTTP workflows

```bash
# Local
pytest tests/test_03_e2e.py -v

# Docker
docker run --rm restaurant-order-api:latest pytest tests/test_03_e2e.py -v
```

**Tests**:
- Customer order placement
- Kitchen processing (status updates)
- Complete item lifecycle
- Order modifications
- Error handling
- Pagination

### 4. Schemathesis Contract Tests (`test_04_contract_schemathesis.py`)
**Focus**: Property-based API testing

```bash
# Local
pytest tests/test_04_contract_schemathesis.py -v

# Docker
docker run --rm restaurant-order-api:latest pytest tests/test_04_contract_schemathesis.py -v
```

**Features**:
- Automatic test generation from OpenAPI schema
- Fuzzing inputs for edge cases
- Property-based testing
- Schema validation

### 5. Pact Contract Tests (`test_05_contract_pact.py`)
**Focus**: Consumer-driven contracts

```bash
# Local
pytest tests/test_05_contract_pact.py -v

# Docker
docker run --rm restaurant-order-api:latest pytest tests/test_05_contract_pact.py -v
```

**Features**:
- Consumer expectations
- Contract generation
- Provider verification
- Generates pact files in `./pacts/`

### 6. Chaos Engineering Tests (`test_06_chaos.py`)
**Focus**: System resilience

```bash
# Local
pytest tests/test_06_chaos.py -v

# Docker
docker run --rm restaurant-order-api:latest pytest tests/test_06_chaos.py -v
```

**Tests**:
- Chaos configuration endpoints
- Error injection (503 responses)
- Latency injection
- Retry logic resilience

### Run All Tests

```bash
# Local - all tests with coverage
pytest tests/ -v --cov=api --cov-report=term-missing

# Docker - all tests
docker run --rm restaurant-order-api:latest pytest tests/ -v

# Generate HTML coverage
pytest tests/ --cov=api --cov-report=html
open htmlcov/index.html
```

## 🌪️ Chaos Engineering

### Using the API

```bash
# Enable moderate errors (15%)
curl -X POST http://localhost:8000/chaos/scenario/moderate_errors

# Check current config
curl http://localhost:8000/chaos

# Custom configuration
curl -X POST http://localhost:8000/chaos/config \
  -H "Content-Type: application/json" \
  -d '{
    "enabled": true,
    "p_error": 0.20,
    "p_slow": 0.30,
    "slow_ms_min": 300,
    "slow_ms_max": 1000
  }'

# Reset to baseline
curl -X POST http://localhost:8000/chaos/scenario/baseline
```

### Resilient Client Demo

```bash
# Local
python client_with_retry.py

# Docker
docker run --rm restaurant-order-api:latest python client_with_retry.py
```

Demonstrates:
- Exponential backoff
- Retry logic for 503 errors
- Graceful degradation

## 🏢 Multi-Kitchen Concurrent System

A comprehensive demonstration of concurrent programming using Python's multiprocessing and threading.

### Architecture

- **Multi-process**: Multiple kitchen processes (true parallelism)
- **Multi-threaded**: Server, cook, and assembler threads per kitchen
- **Synchronization**: Queues, locks, semaphores
- **Capacity modeling**: Semaphores represent resource constraints

### Run Demos

#### Baseline Performance

```bash
# Local
python -m chaos.demo_baseline

# Docker
docker-compose --profile demo run --rm chaos-demo python -m chaos.demo_baseline
```

**Expected**: 100% success rate, consistent timing

#### Moderate Chaos

```bash
# Local
python -m chaos.demo_moderate_chaos

# Docker
docker-compose --profile demo run --rm chaos-demo python -m chaos.demo_moderate_chaos
```

**Expected**: ~95% success rate, longer duration

#### Scaling Comparison

```bash
# Local
python -m chaos.demo_scaling

# Docker
docker-compose --profile demo run --rm chaos-demo python -m chaos.demo_scaling
```

**Shows**: How throughput increases with more resources

### Run Tests

```bash
# Local
python -m unittest chaos.test_concurrent_system -v

# Docker
docker run --rm restaurant-order-api:latest python -m unittest chaos.test_concurrent_system -v
```

**Tests**: 10 tests covering start/stop, order processing, exactly-once semantics, chaos resilience, scaling

For detailed documentation, see [chaos/README.md](chaos/README.md).

## 📈 Load Testing

### REST API (Locust)

```bash
# Local - interactive
locust -f load_test_rest.py --host=http://localhost:8000
# Open http://localhost:8089

# Local - headless
locust -f load_test_rest.py --host=http://localhost:8000 --headless -u 10 -r 2 --run-time 60s

# Docker
docker-compose --profile load-test up load-test
```

**Features**:
- Realistic user behavior simulation
- Mixed workload (10x create, 5x list, 3x get, 2x update)
- Real-time stats and graphs

### gRPC

```bash
# Local - start server first
python grpc_server.py
# Then in another terminal:
python load_test_grpc.py

# Docker
docker run --rm restaurant-order-api:latest python grpc_server.py &
docker run --rm restaurant-order-api:latest python load_test_grpc.py
```

**Features**:
- Concurrent gRPC requests
- Latency metrics (mean, median, p95, p99)
- Performance comparison baseline

**Typical Results**:
- REST: ~50ms p50, ~150ms p95
- gRPC: ~45ms p50, ~90ms p95 (lower overhead)

## 🐳 Docker Deployment

### Quick Commands

```bash
# Start API
docker-compose up -d api

# View logs
docker-compose logs -f api

# Stop
docker-compose down

# Rebuild
docker-compose build --no-cache

# Remove volumes (fresh start)
docker-compose down -v
```

### Service Profiles

#### API (Default)
```bash
docker-compose up -d api
```
- Port: 8000
- Volume: `./data:/app/data` (database persistence)
- Health checks: Automatic every 30s

#### Chaos Demo
```bash
docker-compose --profile demo up chaos-demo
```
Runs chaos demonstration and exits.

#### Load Test
```bash
# Start API first
docker-compose up -d api
docker-compose --profile load-test up load-test
```
Runs Locust load test against API.

### Environment Variables

Configure in `docker-compose.yml`:

```yaml
environment:
  - DATABASE_URL=sqlite:///./data/orders.db
  - PORT=8000
  - CHAOS_ENABLED=false
  - CHAOS_ERROR_RATE=0.0
  - CHAOS_LATENCY_RATE=0.0
```

### Production Deployment

```bash
# Build for production
docker build -t restaurant-order-api:latest .

# Run with resource limits
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  --memory="512m" \
  --cpus="1.0" \
  --restart=unless-stopped \
  restaurant-order-api:latest
```

For complete Docker guide, see [DOCKER.md](DOCKER.md).

### Running Tests in Docker

```bash
# All tests
docker run --rm restaurant-order-api:latest pytest tests/ -v

# Specific test file
docker run --rm restaurant-order-api:latest pytest tests/test_01_unit.py -v

# With coverage
docker run --rm restaurant-order-api:latest pytest tests/ --cov=api

# Chaos system tests
docker run --rm restaurant-order-api:latest python -m unittest chaos.test_concurrent_system

# Interactive shell
docker run --rm -it restaurant-order-api:latest bash
```

## 💡 Example Usage

### Create an Order

```bash
curl -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"item_name": "Burger"},
      {"item_name": "Fries"},
      {"item_name": "Coke"}
    ]
  }'
```

**Response**:
```json
{
  "id": 1,
  "items": [
    {
      "id": 1,
      "item_name": "Burger",
      "status": "received",
      "created_at": "2025-01-01T12:00:00",
      "updated_at": "2025-01-01T12:00:00"
    },
    {
      "id": 2,
      "item_name": "Fries",
      "status": "received",
      "created_at": "2025-01-01T12:00:00",
      "updated_at": "2025-01-01T12:00:00"
    },
    {
      "id": 3,
      "item_name": "Coke",
      "status": "received",
      "created_at": "2025-01-01T12:00:00",
      "updated_at": "2025-01-01T12:00:00"
    }
  ],
  "created_at": "2025-01-01T12:00:00",
  "updated_at": "2025-01-01T12:00:00"
}
```

### Update Item Status (Kitchen workflow)

```bash
# Start cooking
curl -X PATCH http://localhost:8000/orders/1/items/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "cooking"}'

# Mark ready
curl -X PATCH http://localhost:8000/orders/1/items/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "ready"}'

# Mark served
curl -X PATCH http://localhost:8000/orders/1/items/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "served"}'
```

### Get Order

```bash
curl http://localhost:8000/orders/1
```

### List Orders (with pagination)

```bash
# First 10 orders
curl http://localhost:8000/orders

# Skip 10, get next 20
curl "http://localhost:8000/orders?skip=10&limit=20"
```

### Add Items to Existing Order

```bash
curl -X PUT http://localhost:8000/orders/1 \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"item_name": "Dessert"},
      {"item_name": "Coffee"}
    ]
  }'
```

### Delete Order

```bash
curl -X DELETE http://localhost:8000/orders/1
```
All items are automatically deleted (cascade).

## 🛠️ Development Guide

### Project Structure

**API Layer**:
- `api/database.py` - SQLAlchemy models with cascade delete
- `api/models.py` - Pydantic schemas with validation
- `api/routes/orders.py` - All 6 CRUD endpoints
- `api/main.py` - FastAPI app with middleware
- `api/faults.py` - Chaos engineering middleware

**Test Layer**:
- `tests/conftest.py` - Shared fixtures (DB, client, sample data)
- `tests/test_01_unit.py` - Business logic validation
- `tests/test_02_integration.py` - Database operations
- `tests/test_03_e2e.py` - HTTP workflows
- `tests/test_04_contract_schemathesis.py` - Property-based tests
- `tests/test_05_contract_pact.py` - Consumer-driven contracts
- `tests/test_06_chaos.py` - Resilience testing

**Chaos Layer**:
- `chaos/system.py` - Multi-process orchestration
- `chaos/kitchen.py` - Kitchen process with threads
- `chaos/coordinator.py` - Global coordinator
- `chaos/config.py` - System configuration
- `chaos/models.py` - Data models

### Adding New Features

1. **Add database model** to `api/database.py`
2. **Add Pydantic schemas** to `api/models.py`
3. **Add routes** to `api/routes/`
4. **Add unit tests** for validation logic
5. **Add integration tests** for DB operations
6. **Add E2E tests** for complete workflows
7. **Add contract tests** for schema compliance
8. **Update Docker** if environment changes needed

### Validation Rules

- **Item names**: 1-200 characters, trimmed, no empty/whitespace-only
- **Order creation**: Must have ≥ 1 item
- **Status values**: Must be valid enum (received/cooking/ready/served)
- **Item updates**: Item must belong to specified order
- **Order updates**: Adds items only (preserves existing)

### Edge Cases Handled

1. ✅ Empty order validation (422)
2. ✅ Whitespace-only item names (422)
3. ✅ Non-existent order/item IDs (404)
4. ✅ Item doesn't belong to order (404)
5. ✅ Invalid status values (422)
6. ✅ Cascade deletion of items
7. ✅ Database connection failures (health check)
8. ✅ Chaos-induced errors (503 with retry logic)

## 📦 Dependencies

**Core**:
- FastAPI - Web framework
- Uvicorn - ASGI server
- SQLAlchemy - ORM
- Pydantic - Data validation

**Testing**:
- pytest - Test framework
- pytest-cov - Coverage reporting
- httpx - HTTP client for tests
- pact-python - Consumer-driven contracts
- schemathesis - Property-based testing
- hypothesis - Property-based framework

**gRPC & Load Testing**:
- grpcio - gRPC framework
- grpcio-tools - Protocol buffer compiler
- locust - Load testing framework

**Docker**:
- Multi-stage build with Python 3.13-slim
- Health checks built-in
- Volume support for persistence

## 📚 Documentation

- [DOCKER.md](DOCKER.md) - Complete Docker guide
- [DOCKER_SETUP_SUMMARY.md](DOCKER_SETUP_SUMMARY.md) - Docker quick reference
- [chaos/README.md](chaos/README.md) - Multi-kitchen system docs
- [chaos/SETUP_COMPLETE.md](chaos/SETUP_COMPLETE.md) - Chaos setup guide
- [BUILD_VERIFICATION_REPORT.md](BUILD_VERIFICATION_REPORT.md) - Build status
- [CHAOS_AND_LOAD_TESTING.md](CHAOS_AND_LOAD_TESTING.md) - Chaos & load testing guide

## 🎓 Educational Notes

This project demonstrates:

1. **Test Pyramid** - More unit tests, fewer E2E tests
2. **Separation of Concerns** - Database, business logic, API separated
3. **Fixture Reuse** - Shared fixtures reduce duplication
4. **Realistic Scenarios** - Tests reflect actual workflows
5. **Edge Case Handling** - Comprehensive validation
6. **Item-level Granularity** - Independent item status tracking
7. **Concurrent Programming** - Multiprocessing and threading
8. **Chaos Engineering** - Fault injection for resilience
9. **Containerization** - Production-ready Docker setup
10. **Contract Testing** - Schema compliance verification

## 📄 License

Educational project for demonstrating testing strategies, chaos engineering, and containerization.

---

**Quick Commands Summary**:

```bash
# Docker
docker-compose up -d api              # Start API
docker-compose logs -f api            # View logs
docker-compose down                   # Stop

# Testing
pytest tests/ -v                      # All tests
pytest tests/test_01_unit.py -v      # Unit tests
docker run --rm restaurant-order-api:latest pytest tests/ -v  # Tests in Docker

# Chaos Demos
python -m chaos.demo_baseline        # Local
docker-compose --profile demo up chaos-demo  # Docker

# Load Testing
locust -f load_test_rest.py --host=http://localhost:8000  # Local
docker-compose --profile load-test up load-test           # Docker
```

**API Documentation**: http://localhost:8000/docs

**Health Check**: http://localhost:8000/health
