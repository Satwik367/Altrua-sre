"""Incident data model for the SRE Decision Engine."""

from pydantic import BaseModel, Field
from typing import Any


class Incident(BaseModel):
    """Strongly typed model representing an infrastructure incident.

    All fields except the required identifiers have sensible defaults,
    allowing minimal incidents for testing while enforcing schema integrity.
    """

    alert_name: str = Field(..., description="Name of the alert that fired")
    severity: str = Field(
        ...,
        description="Severity level: info, warning, critical",
    )
    service: str = Field(..., description="Name of the affected service")
    instance: str = Field(..., description="Hostname or identifier of the affected instance")
    metrics: dict[str, Any] = Field(
        default_factory=dict,
        description="Prometheus-style metrics as key-value pairs",
    )
    logs: list[str] = Field(
        default_factory=list,
        description="Recent application/server log lines",
    )
    recent_events: list[str] = Field(
        default_factory=list,
        description="Recent events relevant to the incident",
    )
    runbook_context: list[str] = Field(
        default_factory=list,
        description="Retrieved runbook context from RAG system",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "alert_name": "InstanceDown",
                    "severity": "critical",
                    "service": "payment-api",
                    "instance": "server-01",
                    "metrics": {"up": 0, "cpu_usage": 91},
                    "logs": ["connection timeout", "health check failed"],
                    "recent_events": ["server-01 became unreachable 45 seconds ago"],
                    "runbook_context": [],
                }
            ]
        }
    }
