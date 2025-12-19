Load Testing with Locust: gRPC and REST Comparison

Using the existing load testing files (load_test_rest.py and load_test_grpc.py):

1. Convert the gRPC load tester to use Locust framework for consistency
2. Run load tests for both REST and gRPC implementations
3. Configure tests to run with varying load levels (e.g., 10, 50, 100 concurrent users)
4. Analyze and compare the performance behavior at different percentiles:
   - P50 (median)
   - P90
   - P95
   - P99
   - Mean response time
   - Max response time
5. Document findings on how each protocol behaves under different load conditions
6. Compare the percentile distributions between REST and gRPC
7. Identify if there are any performance degradation patterns at higher percentiles
