# High Latency Runbook

## Symptoms
- P95/P99 latency exceeding SLA thresholds
- Increased response times reported by users
- Request queue depth increasing
- Timeout errors in logs
- Downstream service latency propagation

## Root Cause Analysis
1. Check if latency is across all endpoints or specific ones
2. Check database query performance (slow queries)
3. Check network latency between services
4. Check for resource saturation (CPU, memory, disk I/O)
5. Check external dependency response times
6. Look for lock contention or connection pool exhaustion

## Recommended Action
- **Action**: SCALE_OUT
- **Playbook**: `scale_out.yml`
- **Target**: The affected service

## Safety Checks
- Verify that scaling out will help (not a single-point bottleneck)
- Check capacity limits and quotas
- Ensure load balancer is configured to include new instances

## Parameters
- `service_name`: The service to scale
- `additional_instances`: Number of instances to add

## Escalation
- If latency is caused by database, ESCALATE to DBA team
- If latency persists after scaling, INVESTIGATE deeper
