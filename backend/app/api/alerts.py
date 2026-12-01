"""Receives alerts from Prometheus Alertmanager and turns them into incidents."""

from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db
from app.models.alert import AlertIncident
from app.models.cloud import Server
from app.models.incident import Incident
from app.services.analysis import analyze_incident_record
from app.services.incident_factory import audit, create_incident

router = APIRouter()


def _find_server(db: Session, instance_label: str) -> Optional[Server]:
    """Match the alert's instance label (ip:port or name) to a known server."""
    host = (instance_label or "").split(":")[0]
    if not host:
        return None
    return (
        db.query(Server).filter(Server.public_ip == host).first()
        or db.query(Server).filter(Server.instance_id == host).first()
    )


@router.post("/webhook")
async def alertmanager_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    x_webhook_token: Optional[str] = Header(default=None),
):
    """Alertmanager webhook receiver.

    Each firing alert becomes one incident and is sent through the AI pipeline.
    An alert that already has an open incident (same fingerprint) is not duplicated.
    """
    settings = get_settings()
    if settings.webhook_token and x_webhook_token != settings.webhook_token:
        raise HTTPException(status_code=401, detail="Invalid webhook token")

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Body must be JSON")
    alerts = payload.get("alerts") if isinstance(payload, dict) else None
    if not isinstance(alerts, list):
        raise HTTPException(status_code=400, detail="Expected an Alertmanager payload with an 'alerts' list")

    created, duplicates, ignored = [], 0, 0
    for alert in alerts:
        if not isinstance(alert, dict) or alert.get("status", "firing") != "firing":
            ignored += 1
            continue
        labels = alert.get("labels") or {}
        annotations = alert.get("annotations") or {}
        name = str(labels.get("alertname") or "UnknownAlert")
        instance_label = str(labels.get("instance") or "")
        fingerprint = str(alert.get("fingerprint") or f"{name}|{instance_label}")

        if db.query(Incident).filter(Incident.fingerprint == fingerprint, Incident.status == "open").first():
            duplicates += 1
            continue

        server = _find_server(db, instance_label)
        severity = str(labels.get("severity") or "warning")
        summary = str(annotations.get("summary") or f"{name} is firing")
        description = str(annotations.get("description") or summary)
        context = AlertIncident(
            alert_name=name,
            severity=severity,
            service=str(labels.get("job") or labels.get("service") or "unknown"),
            instance=server.instance_id if server else (instance_label or "unknown"),
            metrics={k: v for k, v in labels.items() if k not in ("alertname", "severity", "instance", "job")},
            logs=[summary] + ([description] if description != summary else []),
            recent_events=[f"Alert started at {alert.get('startsAt', 'unknown time')}", "Received from Prometheus Alertmanager"],
        )
        incident = create_incident(
            db,
            server=server,
            context=context,
            title=f"{name}: {summary}"[:200],
            description=f"Alert received from Prometheus Alertmanager. {description}",
            origin="alert",
            fingerprint=fingerprint,
        )
        audit(db, None, f"ALERT {name}", server.instance_id if server else instance_label)
        db.commit()
        created.append(incident.id)
        background_tasks.add_task(analyze_incident_record, incident.id)

    return {"created": len(created), "duplicates_skipped": duplicates, "ignored": ignored, "incident_ids": created}
