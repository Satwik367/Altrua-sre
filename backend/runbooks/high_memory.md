# High Memory Usage Runbook

## Symptoms
- Memory usage above 90%
- OOM killer events in system logs
- Application processes being terminated
- Swap usage increasing
- Degraded performance

## Root Cause Analysis
1. Identify processes with highest memory consumption
2. Check for memory leaks (steadily increasing RSS)
3. Review recent deployments for memory regression
4. Check application heap/GC metrics
5. Look for cache size growth without eviction

## Recommended Action
- **Action**: RESTART_SERVICE
- **Playbook**: `restart_service.yml`
- **Target**: The affected service

## Safety Checks
- Verify other instances can absorb traffic
- Check if the memory issue is transient or a leak
- Ensure graceful shutdown to avoid data loss

## Parameters
- `service_name`: The service to restart
- `instance`: The affected server

## Escalation
- If memory immediately spikes after restart, likely a memory leak - ESCALATE to development team
- If OOM kills critical system processes, ESCALATE immediately
