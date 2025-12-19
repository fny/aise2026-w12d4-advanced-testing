Chaos Engineering with Fault Injection Middleware

## Overview
The repository already includes a chaos engineering implementation:
- **Fault middleware**: `api/faults.py` (ChaosConfig, chaos_middleware, ChaosScenarios)
- **Chaos endpoints**: Wired up in `api/main.py`
- **Resilient client**: `client_with_retry.py` (exponential backoff with requests library)

## Task: Measure Impact of Chaos and Retries

### Step 1: Baseline Performance
1. Ensure chaos is disabled (or set to baseline scenario)
2. Run load tests using `load_test_rest.py` or your preferred testing tool
3. Record baseline metrics:
   - p50, p95, p99 latency
   - Error rate (%)
   - Success rate (%)

### Step 2: Enable Chaos - Moderate Errors
1. Enable chaos using the `/chaos/scenario/moderate_errors` endpoint:
   ```bash
   curl -X POST http://localhost:8000/chaos/scenario/moderate_errors
   ```
   This sets `p_error=0.15` (15% error rate), `p_slow=0.0`

2. Re-run the same load tests
3. Record metrics with chaos enabled (no retries on client side yet)

### Step 3: Add Client Retry Logic
1. Modify your test client to use exponential backoff retry logic (similar to `client_with_retry.py`)
2. The retry logic should:
   - Retry on 503 errors (chaos injected failures)
   - Use exponential backoff (1s, 2s, 4s)
   - Max retries: 3
3. Re-run load tests with retry-enabled client

### Step 4: Enable Chaos - Mixed Scenario
1. Enable mixed chaos using `/chaos/scenario/mixed_chaos`:
   ```bash
   curl -X POST http://localhost:8000/chaos/scenario/mixed_chaos
   ```
   This sets `p_error=0.10` (10%), `p_slow=0.20` (20% slow requests)

2. Run tests with both retries enabled
3. Record metrics

### Step 5: Compare Results
Compare all scenarios across these dimensions:
- **p95 latency**: How much does chaos increase tail latency? How do retries affect it?
- **p99 latency**: Same analysis for extreme tail
- **Error percentage**:
  - Without retries: Should match chaos config (~15% or ~10%)
  - With retries: Should be much lower
- **Success rate**: Inverse of error rate
- **Average latency**: Overall impact on typical requests

### Step 6: Discussion Questions
Analyze and document:
1. **Retry storms**: What happens if many clients retry simultaneously during an outage?
2. **Circuit breakers**: When should we stop retrying and fail fast instead?
3. **Backoff strategies**:
   - Is exponential backoff optimal?
   - Should we add jitter (randomization)?
4. **Retry budget**: How many retries can the system handle before cascading failures?
5. **Timeout tuning**: How do request timeouts interact with retry logic?

### Available Chaos Scenarios
The following predefined scenarios are available via `/chaos/scenario/{scenario}`:
- `baseline`: No chaos (for baseline comparison)
- `moderate_errors`: 15% error rate
- `moderate_latency`: 30% slow requests (200-800ms)
- `mixed_chaos`: 10% errors + 20% latency
- `extreme_errors`: 50% error rate
- `extreme_latency`: 50% very slow (500-2000ms)
- `disaster`: 30% errors + 40% high latency (1000-3000ms)

### Bonus: Custom Chaos Configuration
Use the `/chaos/config` endpoint to create custom scenarios:
```bash
curl -X POST http://localhost:8000/chaos/config \
  -H "Content-Type: application/json" \
  -d '{
    "enabled": true,
    "p_error": 0.15,
    "p_slow": 0.30,
    "slow_ms_min": 200,
    "slow_ms_max": 800
  }'
```
