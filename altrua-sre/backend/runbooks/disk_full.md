# Disk Full Runbook

## Symptoms
- Disk usage above 95%
- Write errors in application logs
- Database write failures
- Log rotation failures
- Service unable to create temporary files

## Root Cause Analysis
1. Identify largest directories and files
2. Check for log files that have grown unexpectedly
3. Look for core dumps or heap dumps
4. Check for failed log rotation
5. Verify temporary file cleanup is working
6. Check for unexpected data growth

## Recommended Action
- **Action**: CLEAR_CACHE
- **Playbook**: `clear_cache.yml`
- **Target**: The affected server

## Safety Checks
- Only clear known-safe temporary/cache directories
- Do not delete application data or database files
- Verify what is consuming disk before clearing
- Ensure log files are rotated, not deleted

## Parameters
- `instance`: The affected server
- `target_directories`: Directories to clean

## Escalation
- If disk is full due to data growth, ESCALATE for capacity planning
- If critical services are impacted and cannot be immediately resolved, ESCALATE
