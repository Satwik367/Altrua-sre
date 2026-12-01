# Database Failure Runbook

## Symptoms
- Database connection errors in application logs
- Query timeouts
- Connection pool exhaustion
- Replication lag increasing
- Database process not running

## Root Cause Analysis
1. Check database process status
2. Check disk space on database server
3. Check database logs for errors
4. Verify network connectivity to database
5. Check for lock contention or long-running queries
6. Verify replication status (if applicable)

## Recommended Action
- If primary database is down and replica is healthy: **FAILOVER** with `failover_application.yml`
- If connection issues only: **RESTART_SERVICE** (database service)
- If both primary and replica are unhealthy: **ESCALATE**

## Safety Checks
- Verify replica is caught up before promoting
- Check for in-flight transactions
- Ensure application connection strings will be updated
- Verify backup availability

## Parameters
- `source_server`: Failed database server
- `target_server`: Healthy replica server

## Escalation
- If both primary and all replicas are down, ESCALATE immediately
- If data corruption is suspected, ESCALATE to DBA team
- Never attempt automated failover without verified replica health
