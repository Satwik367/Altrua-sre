from sqlalchemy import Column, String, ForeignKey, DateTime, Text, Float, Boolean
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import uuid
import datetime


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    server_id = Column(String, ForeignKey("servers.id"), nullable=True)
    title = Column(String, nullable=False)
    description = Column(Text)
    status = Column(String, default="open")  # open, resolved
    playbook_content = Column(Text)  # The playbook shown to the operator (YAML)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

    # --- Where the incident came from ---
    origin = Column(String)        # "chaos" (Chaos Injector) or "alert" (Alertmanager webhook)
    alert_name = Column(String)    # e.g. HighCPU, InstanceDown
    severity = Column(String)
    fingerprint = Column(String, index=True)  # used to drop duplicate alerts
    alert_context = Column(Text)   # JSON: the evidence given to the AI engine

    # --- AI analysis ---
    analysis_status = Column(String)   # pending, done, failed
    analysis_source = Column(String)   # llm, mock, runbook, none
    analysis_model = Column(String)
    rag_ms = Column(Float)             # runbook search time
    analysis_ms = Column(Float)        # total analysis time (search + LLM + checks)
    runbook_sources = Column(Text)     # JSON list
    diagnosis = Column(Text)
    confidence = Column(Float)
    action = Column(String)
    playbook_name = Column(String)
    evidence = Column(Text)            # JSON list
    safety_notes = Column(Text)        # JSON list
    approval_required = Column(Boolean)
    validation_approved = Column(Boolean)
    validation_reasons = Column(Text)  # JSON list

    # --- Remediation ---
    execution_mode = Column(String)    # gcp, ansible, simulated, acknowledged
    execution_log = Column(Text)       # JSON list of lines
    resolved_by = Column(String)
    resolved_at = Column(DateTime)

    server = relationship("Server")
