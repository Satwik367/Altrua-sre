"""Input model for the AI decision engine: one alert with its evidence."""

from typing import Any

from pydantic import BaseModel, Field


class AlertIncident(BaseModel):
    alert_name: str
    severity: str = "warning"
    service: str = "unknown"
    instance: str = "unknown"
    metrics: dict[str, Any] = Field(default_factory=dict)
    logs: list[str] = Field(default_factory=list)
    recent_events: list[str] = Field(default_factory=list)
    runbook_context: list[str] = Field(default_factory=list)
