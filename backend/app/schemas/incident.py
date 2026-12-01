import json
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, field_validator

from app.schemas.cloud import ServerResponse


class IncidentResponse(BaseModel):
    id: str
    server_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    status: str
    playbook_content: Optional[str] = None
    timestamp: datetime

    origin: Optional[str] = None
    alert_name: Optional[str] = None
    severity: Optional[str] = None

    analysis_status: Optional[str] = None
    analysis_source: Optional[str] = None
    analysis_model: Optional[str] = None
    rag_ms: Optional[float] = None
    analysis_ms: Optional[float] = None
    runbook_sources: List[str] = []
    diagnosis: Optional[str] = None
    confidence: Optional[float] = None
    action: Optional[str] = None
    playbook_name: Optional[str] = None
    evidence: List[str] = []
    safety_notes: List[str] = []
    approval_required: Optional[bool] = None
    validation_approved: Optional[bool] = None
    validation_reasons: List[str] = []

    execution_mode: Optional[str] = None
    execution_log: List[str] = []
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None

    server: Optional[ServerResponse] = None

    @field_validator("runbook_sources", "evidence", "safety_notes", "validation_reasons", "execution_log", mode="before")
    @classmethod
    def _json_list(cls, value):
        if value is None or value == "":
            return []
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, list) else [str(parsed)]
            except ValueError:
                return [value]
        return value

    class Config:
        from_attributes = True
