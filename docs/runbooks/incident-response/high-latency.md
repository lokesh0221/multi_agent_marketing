# High Latency Incident Response

## Overview
This runbook covers the response procedure when JSON-RPC endpoints exceed the 50ms latency threshold.

## Prerequisites
- Access to monitoring dashboards (Grafana, Prometheus)
- Access to application logs
- Access to Redis CLI
- Performance testing tools

## Triggers
- P95 latency > 50ms for JSON-RPC endpoints
- P99 latency > 100ms for JSON-RPC endpoints
- Multiple failed health checks
- User reports of slow response times

## Steps

### Step 1: Initial Assessment
1. **Check current latency metrics**
   ```bash
   curl https://api.purplemerit.com/v1/metrics | jq '.latency'
   ```

2. **Verify the scope of the issue**
   - Check if it affects all endpoints or specific ones
   - Determine if it's a global or regional issue
   - Check if it correlates with traffic patterns

3. **Check system resources**
   ```bash
   # Check CPU and memory usage
   top -p $(pgrep -f "node.*purple-merit")
   
   # Check Redis memory usage
   redis-cli info memory
   ```

### Step 2: Database Investigation
1. **Check Redis performance**
   ```bash
   # Check Redis latency
   redis-cli --latency
   
   # Check TTL entries
   redis-cli info keyspace
   
   # Check for memory pressure
   redis-cli info memory | grep -E "(used_memory|maxmemory)"
   ```

2. **Check for TTL-related issues**
   ```bash
   # Count TTL entries
   redis-cli dbsize
   
   # Check for expired keys
   redis-cli info stats | grep expired_keys
   ```

### Step 3: Application Investigation
1. **Check application logs**
   ```bash
   # Check for errors or warnings
   tail -f /var/log/purple-merit/app.log | grep -E "(ERROR|WARN|slow)"
   
   # Check for memory leaks
   tail -f /var/log/purple-merit/app.log | grep -E "(memory|gc)"
   ```

2. **Check triage model performance**
   ```bash
   # Test model inference time
   curl -X POST https://api.purplemerit.com/v1/triage \
     -H "Content-Type: application/json" \
     -d '{"data": {}, "model_version": "latest"}' \
     -w "@curl-format.txt"
   ```

### Step 4: Immediate Mitigation
1. **Scale up resources if needed**
   ```bash
   # Scale up application instances
   kubectl scale deployment purple-merit-api --replicas=5
   
   # Scale up Redis if needed
   kubectl scale deployment purple-merit-redis --replicas=3
   ```

2. **Clear cache if corrupted**
   ```bash
   # Clear Redis cache (use with caution)
   redis-cli flushdb
   ```

3. **Restart problematic services**
   ```bash
   # Restart application pods
   kubectl rollout restart deployment purple-merit-api
   ```

### Step 5: Root Cause Analysis
1. **Check recent deployments**
   - Review recent code changes
   - Check for configuration changes
   - Review dependency updates

2. **Analyze traffic patterns**
   - Check for traffic spikes
   - Look for DDoS indicators
   - Review user behavior changes

3. **Check external dependencies**
   - Verify third-party service health
   - Check network connectivity
   - Review CDN performance

## Verification
1. **Monitor latency recovery**
   ```bash
   # Check if latency is back to normal
   curl https://api.purplemerit.com/v1/metrics | jq '.latency.p95'
   ```

2. **Run performance tests**
   ```bash
   # Run load tests
   npm run test:performance
   ```

3. **Verify all endpoints**
   - Test all JSON-RPC endpoints
   - Verify triage model performance
   - Check engagement tracking

## Escalation
**Escalate if:**
- Latency > 100ms for more than 15 minutes
- Multiple services affected
- User impact is significant
- Root cause is unclear after 30 minutes

**Escalation path:**
1. Senior Engineer
2. System Owner
3. CTO

## Post-Incident
1. **Document the incident**
   - Root cause analysis
   - Timeline of events
   - Actions taken
   - Lessons learned

2. **Implement preventive measures**
   - Add additional monitoring
   - Improve alerting thresholds
   - Update runbooks

3. **Follow-up actions**
   - Performance optimization
   - Capacity planning
   - Architecture review

## Prevention
- Monitor latency trends proactively
- Set up alerting for latency thresholds
- Regular performance testing
- Capacity planning based on traffic patterns
- TTL optimization for Redis
