# Multi-Kitchen Concurrent Restaurant System

A comprehensive demonstration of concurrent programming using Python's multiprocessing and threading capabilities, with integrated chaos engineering.

## Overview

This system simulates a restaurant operation with **multiple kitchens** (processes) containing **multiple workers** (threads), all coordinated through message passing and proper synchronization primitives.

### Key Features

- **Multi-process architecture** - True parallelism across CPU cores
- **Multi-threaded workers** - Efficient concurrent execution within each kitchen
- **Proper synchronization** - Queues, locks, and semaphores prevent race conditions
- **Capacity modeling** - Semaphores represent real resource constraints (grills, plating stations)
- **Chaos engineering** - Configurable fault injection for resilience testing
- **Scalability** - Adjust system size via configuration, no code changes needed

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     COORDINATOR PROCESS                      │
│  ┌────────────┐        ┌──────────────┐       ┌──────────┐ │
│  │   Router   │───────▶│ Kitchen      │──────▶│ Delivery │ │
│  │  (Thread)  │        │ Selection    │       │ (Thread) │ │
│  └────────────┘        └──────────────┘       └──────────┘ │
└───────┬────────────────────────┬────────────────────┬───────┘
        │                        │                    │
    Incoming                 Routing              Completed
     Orders                  Queues                 Orders
        │                        │                    │
        ▼                        ▼                    ▼
┌───────────────────┐  ┌───────────────────┐  ┌───────────────────┐
│  KITCHEN 0        │  │  KITCHEN 1        │  │  KITCHEN N        │
│  (Process)        │  │  (Process)        │  │  (Process)        │
│                   │  │                   │  │                   │
│  ┌─────────────┐  │  │  ┌─────────────┐  │  │  ┌─────────────┐  │
│  │ Servers (T) │  │  │  │ Servers (T) │  │  │  │ Servers (T) │  │
│  └──────┬──────┘  │  │  └──────┬──────┘  │  │  └──────┬──────┘  │
│         │         │  │         │         │  │         │         │
│    Task Queue     │  │    Task Queue     │  │    Task Queue     │
│         │         │  │         │         │  │         │         │
│  ┌──────┴──────┐  │  │  ┌──────┴──────┐  │  │  ┌──────┴──────┐  │
│  │  Cooks (T)  │  │  │  │  Cooks (T)  │  │  │  │  Cooks (T)  │  │
│  │             │  │  │  │             │  │  │  │             │  │
│  │ ┌─────────┐ │  │  │  │ ┌─────────┐ │  │  │  │ ┌─────────┐ │  │
│  │ │ Grill   │ │  │  │  │ │ Grill   │ │  │  │  │ │ Grill   │ │  │
│  │ │Semaphore│ │  │  │  │ │Semaphore│ │  │  │  │ │Semaphore│ │  │
│  │ └─────────┘ │  │  │  │ └─────────┘ │  │  │  │ └─────────┘ │  │
│  │ ┌─────────┐ │  │  │  │ ┌─────────┐ │  │  │  │ ┌─────────┐ │  │
│  │ │ Plating │ │  │  │  │ │ Plating │ │  │  │  │ │ Plating │ │  │
│  │ │Semaphore│ │  │  │  │ │Semaphore│ │  │  │  │ │Semaphore│ │  │
│  │ └─────────┘ │  │  │  │ └─────────┘ │  │  │  │ └─────────┘ │  │
│  └──────┬──────┘  │  │  └──────┬──────┘  │  │  └──────┬──────┘  │
│         │         │  │         │         │  │         │         │
│    Ready Queue    │  │    Ready Queue    │  │    Ready Queue    │
│         │         │  │         │         │  │         │         │
│  ┌──────┴──────┐  │  │  ┌──────┴──────┐  │  │  ┌──────┴──────┐  │
│  │ Assembler(T)│  │  │  │ Assembler(T)│  │  │  │ Assembler(T)│  │
│  └─────────────┘  │  │  └─────────────┘  │  │  └─────────────┘  │
└───────────────────┘  └───────────────────┘  └───────────────────┘

(T) = Thread
```

## Components

### Processes

1. **Coordinator Process** (1)
   - Routes incoming orders to kitchens
   - Receives completed orders from kitchens
   - Tracks global metrics
   - Routing strategies: round-robin, least-pending, random

2. **Kitchen Processes** (K configurable)
   - Independent process per kitchen
   - No shared memory with other kitchens
   - Contains multiple worker threads
   - Enforces capacity constraints via semaphores

### Threads (per Kitchen)

1. **Server Threads** (S configurable)
   - Accept orders from kitchen's ingress queue
   - Split orders into individual tasks
   - Initialize order tracking
   - Enqueue tasks for cooks

2. **Cook Threads** (C configurable)
   - Execute tasks in parallel
   - Acquire grill/plating station semaphores
   - Handle task failures gracefully
   - Push completed items to ready queue

3. **Assembler Thread** (1)
   - Collect completed items
   - Track order completion (exactly-once guarantee)
   - Emit completed orders to coordinator

### Synchronization Primitives

- **Queues**: Thread-safe (Queue) and process-safe (multiprocessing.Queue)
- **Locks**: Protect shared order tracker
- **Semaphores**: Model capacity constraints (grills, plating stations)

### Task Types

- **GRILL**: Requires grill station (steaks, burgers)
- **APP**: No grill needed (salads, appetizers)
- **DESSERT**: No grill needed (ice cream, cake)

## Configuration

### System Scalability Knobs

```python
from chaos.config import SystemConfig, KitchenConfig

config = SystemConfig(
    num_kitchens=2,              # Number of kitchen processes
    kitchen_config=KitchenConfig(
        num_servers=2,            # Server threads per kitchen
        num_cooks=4,              # Cook threads per kitchen
        num_grill_stations=2,     # Grill capacity
        num_plating_stations=1    # Plating capacity
    ),
    routing="round_robin"         # Routing strategy
)
```

### Chaos Engineering

```python
from chaos.config import ChaosConfig

chaos = ChaosConfig(
    enabled=True,
    p_task_failure=0.05,          # 5% of tasks fail
    p_slow_task=0.15,             # 15% of tasks are slow
    slow_multiplier=3.0,          # Slow tasks take 3x longer
    p_queue_delay=0.10            # 10% queue delays
)
```

## Running Demos

### Baseline Performance

```bash
cd chaos
python demo_baseline.py
```

Shows the system operating normally without chaos.

**Expected**:
- High success rate (100%)
- Consistent timing
- All orders delivered

### Moderate Chaos

```bash
python demo_moderate_chaos.py
```

Introduces moderate failure rates.

**Expected**:
- Some task failures (~5%)
- Longer average duration
- Most orders still succeed (>90%)

### Scaling Comparison

```bash
python demo_scaling.py
```

Compares small, medium, and large configurations.

**Shows**:
- How throughput increases with more resources
- How latency decreases with more workers
- Capacity planning implications

## Usage in Code

```python
from chaos.system import RestaurantSystem
from chaos.config import MEDIUM_SYSTEM, ChaosConfig

# Create system
system = RestaurantSystem(
    system_config=MEDIUM_SYSTEM,
    chaos_config=ChaosConfig.moderate_chaos()
)

# Start all processes and threads
system.start()

# Generate orders
system.generate_orders(duration=30, rate=2.0)

# Wait for completion
import time
time.sleep(10)

# Get statistics
system.print_stats()

# Stop system
system.stop()
```

## Concurrency Guarantees

### Correctness Properties

1. **No race conditions** - All shared state protected by locks
2. **Exactly-once completion** - Orders completed atomically
3. **No deadlocks** - Single-direction semaphore acquisition
4. **Process isolation** - Kitchen failures don't affect others
5. **Capacity enforcement** - Semaphores prevent overload

### Safety

- ✅ Thread-safe queues for intra-process communication
- ✅ Process-safe queues for inter-process communication
- ✅ Locks protect shared order tracker
- ✅ Semaphores enforce capacity constraints
- ✅ No shared mutable memory across processes

## Performance Characteristics

### Small System (1 kitchen, 2 cooks)
- Throughput: ~10-15 orders/min
- Avg latency: 5-8 seconds
- Best for: Testing, debugging

### Medium System (2 kitchens, 4 cooks each)
- Throughput: ~30-40 orders/min
- Avg latency: 3-5 seconds
- Best for: Demo, moderate load

### Large System (4 kitchens, 6 cooks each)
- Throughput: ~60-80 orders/min
- Avg latency: 2-3 seconds
- Best for: High load, scalability testing

## Chaos Scenarios

### Moderate Chaos
- Task failure: 5%
- Slow tasks: 15% (3x slower)
- Queue delays: 10%
- **Impact**: 10-20% increase in latency, 90%+ success rate

### Extreme Chaos
- Task failure: 15%
- Worker crashes: 2%
- Slow tasks: 30% (5x slower)
- Station unavailable: 10%
- **Impact**: 50-100% increase in latency, 70-80% success rate

## Educational Value

This system demonstrates:

1. **Process vs Thread** - When to use each
2. **Message Passing** - IPC via queues
3. **Synchronization** - Locks, semaphores, queues
4. **Resource Modeling** - Semaphores as capacity constraints
5. **Fault Tolerance** - Chaos engineering
6. **Scalability** - Configuration-based scaling
7. **Real-world Architecture** - Producer-consumer, worker pools

## Extending the System

### Add Priority Orders

```python
# In models.py
class Order:
    priority: int = 0  # Higher = more important

# In coordinator.py, modify routing to consider priority
```

### Add Metrics Collection

```python
# Use prometheus_client
from prometheus_client import Counter, Histogram

orders_processed = Counter('orders_processed', 'Total orders')
order_duration = Histogram('order_duration', 'Order completion time')
```

### Implement Circuit Breaker

```python
# Prevent cascading failures when a kitchen is overloaded
class CircuitBreaker:
    def __init__(self, threshold=10, timeout=30):
        # Track failures and open circuit if threshold exceeded
        pass
```

## Troubleshooting

### Orders not completing
- Check if all kitchen processes are running
- Verify queues aren't full
- Look for exceptions in worker threads

### High latency
- Increase number of cooks
- Increase grill/plating station capacity
- Reduce chaos levels

### Process crashes
- Check for resource exhaustion (too many processes/threads)
- Reduce chaos worker crash probability
- Add error handling in worker code

## References

- [multiprocessing documentation](https://docs.python.org/3/library/multiprocessing.html)
- [threading documentation](https://docs.python.org/3/library/threading.html)
- [queue documentation](https://docs.python.org/3/library/queue.html)

## License

Educational project for demonstrating concurrent programming and chaos engineering.
