from sqlalchemy import Column, String, Boolean
from app.db.base_class import Base
import uuid

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, index=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="viewer") # "admin", "operator", "viewer"
    is_active = Column(Boolean, default=True)
