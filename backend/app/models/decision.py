"""Data models for the output of the AI decision engine."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ActionEnum(str, Enum):
    NO_ACTION = "NO_ACTION"
    INVESTIGATE = "INVESTIGATE"
    RESTART_SERVICE = "RESTART_SERVICE"
    FAILOVER = "FAILOVER"
    SCALE_OUT = "SCALE_OUT"
    CLEAR_CACHE = "CLEAR_CACHE"
    ROLLBACK = "ROLLBACK"
    ESCALATE = "ESCALATE"


class Decision(BaseModel):
    """One decision produced by the LLM (or by a fallback path)."""

    incident_type: str = "unknown"
    severity: str = "warning"
    diagnosis: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    action: ActionEnum = ActionEnum.ESCALATE
    target: str = ""
    playbook: str = "escalate.yml"
    generated_playbook_yaml: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)
    evidence: list[str] = Field(default_factory=list)
    safety_notes: list[str] = Field(default_factory=list)
    approval_required: bool = True


class ValidationResult(BaseModel):
    """Result of the deterministic safety check."""

    approved: bool
    reasons: list[str] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    decision: Decision
    validation: ValidationResult
    request_id: str
