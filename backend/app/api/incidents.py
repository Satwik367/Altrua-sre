import datetime
import json
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api import deps
from app.config import get_settings
from app.db.session import get_db
from app.models.cloud import AuditLog, Server
from app.models.incident import Incident
from app.models.user import User
from app.schemas.incident import IncidentResponse
from app.services import remediation
from app.services.analysis import analyze_incident_record
from app.services.incident_factory import CHAOS_FAULTS, audit, chaos_context, create_incident

router = APIRouter()


@router.get("/", response_model=List[IncidentResponse])
def get_incidents(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    """List incidents, newest first."""
    return db.query(Incident).order_by(Incident.timestamp.desc()).all()


@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    """Numbers measured by the system itself: counts, analysis time and time to resolve."""
    incidents = db.query(Incident).all()
    analysed = [i for i in incidents if i.analysis_ms is not None]
    resolved = [i for i in incidents if i.status == "resolved" and i.resolved_at and i.timestamp]
    by_source: dict[str, int] = {}
    for i in analysed:
        by_source[i.analysis_source or "none"] = by_source.get(i.analysis_source or "none", 0) + 1

    def avg(values):
        return round(sum(values) / len(values), 2) if values else None

    return {
        "total": len(incidents),
        "open": len([i for i in incidents if i.status == "open"]),
        "resolved": len([i for i in incidents if i.status == "resolved"]),
        "analysed": len(analysed),
        "by_analysis_source": by_source,
        "avg_runbook_search_ms": avg([i.rag_ms for i in analysed if i.rag_ms is not None]),
        "avg_analysis_ms": avg([i.analysis_ms for i in analysed]),
        "avg_llm_analysis_ms": avg([i.analysis_ms for i in analysed if i.analysis_source == "llm"]),
        "avg_seconds_to_resolve": avg([(i.resolved_at - i.timestamp).total_seconds() for i in resolved]),
    }


@router.get("/audit")
def get_audit_log(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    """Last 50 audited actions (who did what, on which server, when)."""
    rows = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(50).all()
    emails = {u.id: u.email for u in db.query(User).all()}
    return [
        {"id": r.id, "user": emails.get(r.user_id, "system"), "action": r.action, "target_server": r.target_server, "timestamp": r.timestamp}
        for r in rows
    ]


@router.post("/{incident_id}/analyze", response_model=IncidentResponse)
def reanalyze_incident(
    incident_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_operator),
):
    """Run the AI analysis again (for example after starting Ollama)."""
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.status == "resolved":
        raise HTTPException(status_code=400, detail="Already resolved")
    if not incident.alert_context:
        raise HTTPException(status_code=400, detail="This incident has no stored alert data to analyse")
    incident.analysis_status = "pending"
    audit(db, current_user.id, "REANALYZE", incident.server.instance_id if incident.server else "")
    db.commit()
    db.refresh(incident)
    background_tasks.add_task(analyze_incident_record, incident.id)
    return incident


@router.post("/{incident_id}/execute")
def execute_playbook(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_operator),
):
    """Approve the recommended fix. Only admins and operators may do this."""
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    if incident.status == "resolved":
        raise HTTPException(status_code=400, detail="Already resolved")

    if incident.analysis_status == "pending":
        raise HTTPException(status_code=409, detail="AI analysis is still running for this incident")

    settings = get_settings()
    result = remediation.execute_incident(db, incident, settings)
    target = incident.server.instance_id if incident.server else ""

    incident.execution_mode = result.mode
    incident.execution_log = json.dumps(result.log)
    if result.success:
        incident.status = "resolved"
        incident.resolved_by = current_user.email
        incident.resolved_at = datetime.datetime.utcnow()
    audit(db, current_user.id, f"EXECUTE {incident.action or 'PLAYBOOK'} [{result.mode}] {'OK' if result.success else 'FAILED'}", target)
    db.commit()

    response = {
        "message": result.message,
        "status": incident.status,
        "mode": result.mode,
        "success": result.success,
        "log": result.log,
    }
    if result.new_instance_ip:
        response["new_instance_ip"] = result.new_instance_ip
    return response


@router.post("/chaos", response_model=IncidentResponse)
def inject_chaos_fault(
    background_tasks: BackgroundTasks,
    fault_type: str = "cpu",
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_operator),
):
    """Chaos Injector: create a test alert for one server and send it through the AI pipeline."""
    if fault_type not in CHAOS_FAULTS:
        raise HTTPException(status_code=400, detail=f"Unknown fault type. Use one of: {', '.join(CHAOS_FAULTS)}")

    servers = db.query(Server).filter(Server.status != "TERMINATED").all() or db.query(Server).all()
    if not servers:
        raise HTTPException(status_code=400, detail="No servers available to inject fault. Add credentials first.")

    import random
    target_server = random.choice(servers)
    settings = get_settings()

    context, title, description = chaos_context(fault_type, target_server, current_user.email)

    # Optional real load on the server (off unless CHAOS_REAL=true and EXECUTION_MODE=ansible)
    if settings.chaos_real and settings.execution_mode == "ansible" and fault_type != "node_crash":
        lines = remediation.run_real_chaos(fault_type, target_server.public_ip, settings)
        context.recent_events.append("Real load was applied to the server: " + " | ".join(lines[:2]))
        description += " Real load was applied to the server for 120 seconds."

    incident = create_incident(db, server=target_server, context=context, title=title, description=description, origin="chaos")
    audit(db, current_user.id, f"CHAOS {fault_type}", target_server.instance_id)
    db.commit()
    db.refresh(incident)

    background_tasks.add_task(analyze_incident_record, incident.id)
    return incident
