from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from app.api import deps
from app.db.session import get_db
from app.models.user import User
from app.core.security import get_password_hash
import uuid

router = APIRouter()

class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str
    role: str # 'admin', 'operator', 'viewer'

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[UserResponse])
def get_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_admin)
):
    """List all users for IAM Management"""
    return db.query(User).all()

@router.post("/", response_model=UserResponse)
def create_user(
    *,
    db: Session = Depends(get_db),
    user_in: UserCreate,
    current_user: User = Depends(deps.get_current_active_admin)
):
    """Create a new user with specific IAM role"""
    user = db.query(User).filter(User.email == user_in.email).first()
    if user:
        raise HTTPException(status_code=400, detail="Email already registered")
        
    db_user = User(
        id=str(uuid.uuid4()),
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=get_password_hash(user_in.password),
        role=user_in.role,
        is_active=True
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@router.delete("/{user_id}")
def delete_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_admin)
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
        
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    from app.models.cloud import CloudCredential, AuditLog
    creds = db.query(CloudCredential).filter(CloudCredential.user_id == user_id).all()
    for c in creds:
        db.delete(c)
    logs = db.query(AuditLog).filter(AuditLog.user_id == user_id).all()
    for l in logs:
        db.delete(l)
        
    db.delete(user)
    db.commit()
    return {"message": "User deleted"}

class UserUpdate(BaseModel):
    full_name: str
    email: str

@router.get("/me", response_model=UserResponse)
def get_profile(
    current_user: User = Depends(deps.get_current_user)
):
    """Get current user profile"""
    return current_user

@router.put("/me", response_model=UserResponse)
def update_profile(
    *,
    db: Session = Depends(get_db),
    user_in: UserUpdate,
    current_user: User = Depends(deps.get_current_user)
):
    """Update current user profile"""
    # Check if email is being changed and if it already exists
    if user_in.email != current_user.email:
        existing = db.query(User).filter(User.email == user_in.email).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email already taken")
            
    current_user.full_name = user_in.full_name
    current_user.email = user_in.email
    db.commit()
    db.refresh(current_user)
    return current_user
