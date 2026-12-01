from sqlalchemy import Column, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import uuid
import datetime

class CloudCredential(Base):
    __tablename__ = "cloud_credentials"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String, ForeignKey("users.id"))
    provider = Column(String) # "aws", "gcp", "azure"
    access_key = Column(String, nullable=False)
    secret_key = Column(String, nullable=False) # Encrypted in production

    servers = relationship("Server", back_populates="credential")

class Server(Base):
    __tablename__ = "servers"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    credential_id = Column(String, ForeignKey("cloud_credentials.id"))
    instance_id = Column(String, index=True)
    public_ip = Column(String)
    status = Column(String)

    credential = relationship("CloudCredential", back_populates="servers")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String, ForeignKey("users.id"))
    action = Column(String, nullable=False)
    target_server = Column(String)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
