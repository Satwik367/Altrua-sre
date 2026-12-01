from sqlalchemy import Column, String, ForeignKey, DateTime, Text, Float, Boolean
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import uuid
import datetime


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    server_id = Column(String, ForeignKey("servers.id"))
    title = Column(String, nullable=False)
    description = Column(Text)
    status = Column(String, default="open")  # open, auto_approved, resolved, rejected
    playbook_content = Column(Text)  # The AI-generated YAML
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

    # Phase 2 Review 1: Closed-loop AI Decision & Execution fields
    action = Column(String, nullable=True)
    target = Column(String, nullable=True)
    playbook = Column(String, nullable=True)
    confidence = Column(Float, nullable=True)
    diagnosis = Column(Text, nullable=True)
    evidence = Column(Text, nullable=True)  # JSON list[str]
    safety_notes = Column(Text, nullable=True)  # JSON list[str]
    approval_required = Column(Boolean, default=True, nullable=True)
    validation_reasons = Column(Text, nullable=True)  # JSON list[str]
    execution_status = Column(String, nullable=True)
    execution_output = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)

    server = relationship("Server")
