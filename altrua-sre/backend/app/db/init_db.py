from sqlalchemy.orm import Session
from app.models.user import User
from app.core.security import get_password_hash

def init_db(db: Session):
    # Check if admin user exists
    admin = db.query(User).filter(User.email == "admin@aether.local").first()
    if not admin:
        admin_user = User(
            email="admin@aether.local",
            full_name="Enterprise Admin",
            hashed_password=get_password_hash("admin123"),
            role="admin",
            is_active=True
        )
        db.add(admin_user)
        
    # Check if operator exists
    operator = db.query(User).filter(User.email == "operator@aether.local").first()
    if not operator:
        ops_user = User(
            email="operator@aether.local",
            full_name="Ops Team",
            hashed_password=get_password_hash("ops123"),
            role="operator",
            is_active=True
        )
        db.add(ops_user)
        
    db.commit()
