# HTTP 5xx Error Spike Runbook

## Symptoms
- Sudden increase in HTTP 500/502/503 errors
- Error rate exceeding normal baseline
- Users reporting errors
- Monitoring alerts for error rate thresholds

## Root Cause Analysis
1. Check application logs for error stack traces
2. Correlate with recent deployments
3. Check downstream dependency health
4. Verify database connectivity
5. Check for configuration errors
6. Look for resource exhaustion

## Recommended Action
- If correlated with recent deployment: **ROLLBACK** with `rollback_application.yml`
- If caused by service crash: **RESTART_SERVICE** with `restart_service.yml`
- If cause is unclear: **INVESTIGATE**

## Safety Checks
- Verify rollback target version is known-good
- Check if rollback requires database migration reversal
- Ensure rollback does not break API compatibility

## Parameters
- `service_name`: The affected service
- `rollback_version`: The previous known-good version

## Escalation
- If error rate exceeds 50% and cause is unknown, ESCALATE immediately
- If rollback does not resolve errors, ESCALATE to engineering lead
