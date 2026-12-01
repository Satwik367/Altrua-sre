# Network Failure Runbook

## Symptoms
- Packet loss between services
- Connection timeouts
- DNS resolution failures
- Services unable to communicate
- Intermittent connectivity
- High network latency

## Root Cause Analysis
1. Check network interface status on affected hosts
2. Verify DNS resolution
3. Check for network device failures (switches, routers)
4. Look for network congestion or bandwidth saturation
5. Check firewall rules for recent changes
6. Verify VPN/tunnel status if applicable

## Recommended Action
- **Action**: INVESTIGATE
- **Playbook**: `investigate.yml`
- **Target**: The affected network segment

## Safety Checks
- Do not make network changes without full understanding
- Network issues can cascade; be cautious
- Verify changes with network team before applying

## Parameters
- `affected_hosts`: List of affected servers
- `network_segment`: The affected network segment

## Escalation
- ESCALATE to network engineering team
- If affecting multiple services, declare an incident
- If packet loss is severe (>10%), escalate immediately
