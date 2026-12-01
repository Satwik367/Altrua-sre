"""Builds incidents (and the evidence given to the AI engine) from chaos tests and alerts."""

import datetime
import json
import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.models.alert import AlertIncident
from app.models.cloud import AuditLog, Server
from app.models.incident import Incident

# What each Chaos Injector button produces. The evidence is synthetic test data
# and is labelled as such in the incident.
CHAOS_FAULTS = {
    "cpu": {
        "alert_name": "HighCPU",
        "severity": "warning",
        "title": "HighCPU: CPU usage above 95% (chaos test)",
        "metrics": {"cpu_usage_percent": 97, "load_average_1m": 8.4, "duration_minutes": 10},
        "logs": ["worker process is consuming 96% CPU", "request queue length is growing", "response latency increased"],
    },
    "mem": {
        "alert_name": "HighMemory",
        "severity": "warning",
        "title": "HighMemory: memory usage above 95% (chaos test)",
        "metrics": {"memory_usage_percent": 96, "swap_usage_percent": 71},
        "logs": ["memory usage rising steadily", "OOM killer invoked for process worker", "service restarted by systemd"],
    },
    "net": {
        "alert_name": "HighLatency",
        "severity": "warning",
        "title": "HighLatency: p99 latency above 2 s (chaos test)",
        "metrics": {"p99_latency_ms": 2100, "added_network_delay_ms": 500, "error_rate_percent": 1.2},
        "logs": ["upstream request timed out after 2000 ms", "slow responses reported by clients"],
    },
    "node_crash": {
        "alert_name": "InstanceDown",
        "severity": "critical",
        "title": "CRITICAL: Total Node Crash (Heartbeat Lost)",
        "metrics": {"up": 0, "seconds_since_last_scrape": 90},
        "logs": ["health check timed out", "connection refused on port 9100", "instance unreachable"],
    },
}


def audit(db: Session, user_id: Optional[str], action: str, target: str = "") -> None:
    db.add(AuditLog(id=str(uuid.uuid4()), user_id=user_id, action=action, target_server=target))


def create_incident(
    db: Session,
    *,
    server: Optional[Server],
    context: AlertIncident,
    title: str,
    description: str,
    origin: str,
    fingerprint: Optional[str] = None,
) -> Incident:
    incident = Incident(
        id=str(uuid.uuid4()),
        server_id=server.id if server else None,
        title=title,
        description=description,
        status="open",
        playbook_content="",
        timestamp=datetime.datetime.utcnow(),
        origin=origin,
        alert_name=context.alert_name,
        severity=context.severity,
        fingerprint=fingerprint,
        alert_context=json.dumps(context.model_dump()),
        analysis_status="pending",
    )
    db.add(incident)
    return incident


def chaos_context(fault_type: str, server: Server, requested_by: str) -> tuple[AlertIncident, str, str]:
    fault = CHAOS_FAULTS[fault_type]
    context = AlertIncident(
        alert_name=fault["alert_name"],
        severity=fault["severity"],
        service="worker-queue",
        instance=server.instance_id,
        metrics=fault["metrics"],
        logs=fault["logs"],
        recent_events=[f"Chaos Injector test started by {requested_by}", f"Target server {server.instance_id} ({server.public_ip})"],
    )
    description = (
        f"Synthetic {fault['alert_name']} alert created by the Chaos Injector for {server.instance_id}. "
        "The evidence is test data, used to exercise the diagnosis and remediation flow."
    )
    return context, fault["title"], description
