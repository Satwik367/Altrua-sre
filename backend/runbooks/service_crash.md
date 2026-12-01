# Service Crash Runbook

## Symptoms
- Service process exited unexpectedly
- Health check returning errors
- HTTP 502/503 errors from load balancer
- Core dump files generated
- Application logs show fatal errors

## Root Cause Analysis
1. Check application logs for stack traces or fatal errors
2. Check for segfaults or core dumps
3. Review recent deployments or configuration changes
4. Check system resource availability (disk, memory)
5. Verify dependencies (database, cache, external APIs) are available

## Recommended Action
- **Action**: RESTART_SERVICE
- **Playbook**: `restart_service.yml`
- **Target**: The crashed service instance

## Safety Checks
- Check if the crash is recurring (crash loop)
- If crash-looping, consider ROLLBACK instead of restart
- Verify dependencies are healthy before restart

## Parameters
- `service_name`: The crashed service
- `instance`: The affected server

## Escalation
- If service crashes repeatedly after restart, ROLLBACK to previous version
- If rollback also fails, ESCALATE to engineering
