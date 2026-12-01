"""Decision data models for the SRE Decision Engine.

Defines the strict schema that LLM output must conform to,
including constrained action values and confidence bounds.
"""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ActionEnum(str, Enum):
    """Allowed recovery actions. The LLM may ONLY return one of these."""

    NO_ACTION = "NO_ACTION"
    INVESTIGATE = "INVESTIGATE"
    RESTART_SERVICE = "RESTART_SERVICE"
    FAILOVER = "FAILOVER"
    SCALE_OUT = "SCALE_OUT"
    CLEAR_CACHE = "CLEAR_CACHE"
    ROLLBACK = "ROLLBACK"
    ESCALATE = "ESCALATE"


class Decision(BaseModel):
    """Structured decision produced by the LLM and validated by the policy layer.

    Every field is required. Confidence is bounded to [0, 1].
    Action must be one of the explicitly allowed values.
    """

    incident_type: str = Field(..., description="Type of incident identified")
    severity: str = Field(..., description="Assessed severity level")
    diagnosis: str = Field(..., description="Root cause analysis explanation")
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Confidence score between 0 and 1"
    )
    action: ActionEnum = Field(..., description="Recommended recovery action")
    target: str = Field(..., description="Target server/service for the action")
    playbook: str = Field(..., description="Ansible playbook that would be used")
    generated_playbook_yaml: str = Field(
        ...,
        description=(
            "The complete, raw Ansible playbook YAML code generated for this specific incident. "
            "Must be a fully valid, safe, and minimal playbook that executes only the recommended action."
        ),
    )
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="Parameters for the playbook",
    )
    evidence: list[str] = Field(..., description="Evidence supporting the diagnosis")
    safety_notes: list[str] = Field(
        ..., description="Safety considerations for the action"
    )
    approval_required: bool = Field(
        ..., description="Whether human approval is required"
    )


class ValidationResult(BaseModel):
    """Result of policy validation on a Decision."""

    approved: bool = Field(..., description="Whether the decision passed policy checks")
    reasons: list[str] = Field(
        default_factory=list,
        description="List of validation reasons/modifications",
    )


class AnalysisResponse(BaseModel):
    """Complete response from the /analyze endpoint."""

    decision: Decision
    validation: ValidationResult
    request_id: str = Field(default="", description="Unique request identifier")
