import json
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, field_validator
from app.schemas.cloud import ServerResponse


class IncidentResponse(BaseModel):
    id: str
    server_id: str
    title: str
    description: Optional[str] = None
    status: str
    playbook_content: Optional[str] = None
    timestamp: datetime

    # Phase 2 Review 1: Closed-loop decision & execution metadata
    action: Optional[str] = None
    target: Optional[str] = None
    playbook: Optional[str] = None
    confidence: Optional[float] = None
    diagnosis: Optional[str] = None
    evidence: List[str] = []
    safety_notes: List[str] = []
    approval_required: Optional[bool] = True
    validation_reasons: List[str] = []
    execution_status: Optional[str] = None
    execution_output: Optional[str] = None
    resolved_at: Optional[datetime] = None

    server: Optional[ServerResponse] = None

    @field_validator("evidence", "safety_notes", "validation_reasons", mode="before")
    @classmethod
    def _parse_json_list(cls, v):
        if v is None:
            return []
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                return parsed if isinstance(parsed, list) else []
            except Exception:
                return [v] if v.strip() else []
        return []

    class Config:
        from_attributes = True
