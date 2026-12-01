# High CPU Usage Runbook

## Symptoms
- CPU usage sustained above 85% for more than 5 minutes
- Increased response latency
- Possible request queuing
- Worker processes consuming excessive CPU

## Root Cause Analysis
1. Identify the process consuming the most CPU (`top`, `htop`)
2. Check for recent deployments that may have introduced a regression
3. Check for unusual traffic spikes
4. Look for infinite loops or deadlocks in application logs
5. Check for runaway background jobs or cron tasks

## Recommended Action
- **Action**: RESTART_SERVICE
- **Playbook**: `restart_service.yml`
- **Target**: The affected service on the instance

## Safety Checks
- Verify other instances can handle the load during restart
- Check if a rolling restart is possible
- Ensure no critical transactions are in flight

## Parameters
- `service_name`: The service to restart
- `instance`: The affected server

## Escalation
- If CPU usage does not decrease after restart, ESCALATE
- If multiple instances show high CPU simultaneously, INVESTIGATE root cause
