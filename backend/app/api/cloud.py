from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.api import deps
from app.db.session import get_db
from app.models.cloud import CloudCredential, Server
from app.models.user import User
from app.schemas.cloud import CloudCredentialCreate, CloudCredentialResponse, ServerResponse
from app.services.cloud_discovery import discover_servers
from app.services.targets import write_prometheus_targets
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
    
    # Trigger immediate auto-discovery for this new credential
    discover_servers(db, current_user.id)
    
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
    """List the whole managed fleet. Every signed-in user sees the same servers."""
    # Refresh discovery for every connected cloud account
    owner_ids = {c.user_id for c in db.query(CloudCredential).all()}
    for owner_id in owner_ids:
        discover_servers(db, owner_id)

    # Keep Prometheus' scrape targets in step with the fleet
    write_prometheus_targets(db)

    return db.query(Server).all()
