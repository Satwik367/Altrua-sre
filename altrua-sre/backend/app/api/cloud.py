from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.api import deps
from app.db.session import get_db
from app.models.cloud import CloudCredential, Server
from app.models.user import User
from app.schemas.cloud import CloudCredentialCreate, CloudCredentialResponse, ServerResponse
from app.services.cloud_discovery import discover_servers, sync_prometheus_targets
import uuid

router = APIRouter()

@router.post("/credentials", response_model=CloudCredentialResponse)
def add_cloud_credential(
    *,
    db: Session = Depends(get_db),
    cred_in: CloudCredentialCreate,
    current_user: User = Depends(deps.get_current_active_admin)
):
    db_cred = CloudCredential(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        provider=cred_in.provider,
        access_key=cred_in.access_key,
        secret_key=cred_in.secret_key
    )
    db.add(db_cred)
    db.commit()
    db.refresh(db_cred)

    # Trigger immediate auto-discovery without failing credential creation
    try:
        discover_servers(db, current_user.id)
    except Exception as disc_err:
        print(f"Auto-discovery warning after credential save: {disc_err}")
        db.rollback()

    db.refresh(db_cred)
    return db_cred

@router.get("/credentials", response_model=List[CloudCredentialResponse])
def get_cloud_credentials(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_admin)
):
    return db.query(CloudCredential).filter(CloudCredential.user_id == current_user.id).all()

@router.get("/servers", response_model=List[ServerResponse])
def get_discovered_servers(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """List all servers discovered across all credentials for this user."""
    # Ensure any pending discovery is completed
    discover_servers(db, current_user.id)
    
    creds = db.query(CloudCredential).filter(CloudCredential.user_id == current_user.id).all()
    cred_ids = [c.id for c in creds]
    
    # Reverse to show recent servers first
    servers = db.query(Server).filter(Server.credential_id.in_(cred_ids)).all()
    servers.reverse()
    return servers

@router.delete("/servers/{server_id}")
def delete_server(
    server_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_active_operator)
):
    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
        
    if (server.status or "").upper() == "RUNNING":
        raise HTTPException(status_code=400, detail="Cannot delete a running server")
        
    from app.models.incident import Incident
    incidents = db.query(Incident).filter(Incident.server_id == server_id).all()
    for inc in incidents:
        db.delete(inc)
        
    db.delete(server)
    db.commit()
    sync_prometheus_targets(db)
    return {"status": "deleted"}

from app.models.cloud import AuditLog
from pydantic import BaseModel
import datetime

class AuditLogResponse(BaseModel):
    id: str
    action: str
    target_server: str
    timestamp: datetime.datetime

    class Config:
        from_attributes = True

@router.get("/audits", response_model=List[AuditLogResponse])
def get_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    # Reverse to show recent first
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).all()
    return logs
