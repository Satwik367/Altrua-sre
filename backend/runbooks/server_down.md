# Server Down Runbook

## Symptoms
- Prometheus `up` metric is 0
- Instance is unreachable via ping/health check
- Connection timeout errors in logs
- No metrics being reported

## Root Cause Analysis
1. Check if the server is powered on
2. Check network connectivity from monitoring host
3. Check if the host OS is responsive (OOB/IPMI if available)
4. Check for recent deployments or configuration changes
5. Check for hardware failure indicators

## Recommended Action
- **Action**: FAILOVER
- **Playbook**: `failover_application.yml`
- **Target**: The standby/replica server

## Safety Checks
- Verify the standby server is healthy before failover
- Confirm the standby server has recent data replication
- Ensure DNS/load balancer can be updated
- Check that no other failover is in progress

## Parameters
- `source_server`: The failed server
- `target_server`: The healthy standby server

## Escalation
- If both primary and standby are down, ESCALATE to on-call SRE lead
- If failover fails, ESCALATE immediately
