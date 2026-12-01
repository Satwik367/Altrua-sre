"""Runs an incident through the AI pipeline and stores the result.

Pipeline:  alert evidence -> runbook search (RAG) -> local LLM -> safety check

If the LLM cannot be reached, the incident is NOT given an invented AI answer.
Instead the recommended action written in the best-matching runbook is used,
and the incident is clearly marked with source "runbook".
"""

import json
import logging
import os
import re
import time
from typing import Optional

from app.config import get_settings
from app.db.session import SessionLocal
from app.llm.decision_engine import DecisionEngine
from app.models.alert import AlertIncident
from app.models.decision import ActionEnum, Decision
from app.models.incident import Incident
from app.safety.policy import ACTION_PLAYBOOK_MAP
from app.safety.validator import validate_decision

logger = logging.getLogger(__name__)

_engine: Optional[DecisionEngine] = None


def get_engine() -> DecisionEngine:
    """Create the decision engine once (it builds the runbook index)."""
    global _engine
    if _engine is None:
        _engine = DecisionEngine(get_settings())
    return _engine


def rag_query(context: AlertIncident) -> str:
    return f"{context.alert_name} {context.service} {' '.join(context.logs[:10])}"


def _sources(chunks: list[str]) -> list[str]:
    """Turn '[Source: high_cpu.md | Section: Symptoms]\\n...' into 'high_cpu.md - Symptoms'."""
    out: list[str] = []
    for chunk in chunks:
        match = re.match(r"\[Source:\s*(.+?)\s*\|\s*Section:\s*(.+?)\]", chunk)
        label = f"{match.group(1)} - {match.group(2)}" if match else chunk[:60]
        if label not in out:
            out.append(label)
    return out


def load_curated_playbook(name: str) -> str:
    """Read one of the approved playbook files from backend/playbooks."""
    if not name or name == "none":
        return ""
    path = os.path.join(get_settings().playbooks_dir, os.path.basename(name))
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return ""


def decision_from_runbook(context: AlertIncident, chunks: list[str]) -> Decision:
    """Fallback used when the LLM is offline: follow the best-matching runbook."""
    engine = get_engine()
    runbook_file = ""
    if chunks:
        match = re.match(r"\[Source:\s*(.+?)\s*\|", chunks[0])
        runbook_file = match.group(1) if match else ""

    action = ActionEnum.ESCALATE
    if runbook_file:
        path = os.path.join(engine.retriever.runbooks_dir, runbook_file)
        try:
            text = open(path, "r", encoding="utf-8").read()
            found = re.search(r"\*\*Action\*\*:\s*([A-Z_]+)", text)
            if found and found.group(1) in ActionEnum.__members__:
                action = ActionEnum[found.group(1)]
        except OSError:
            pass

    if runbook_file:
        diagnosis = (
            f"The local LLM could not be reached, so no AI diagnosis was produced. "
            f"The action below is the one recommended in the matching runbook ({runbook_file})."
        )
    else:
        diagnosis = (
            "The local LLM could not be reached and no matching runbook was found. "
            "The incident is escalated to a human engineer."
        )

    return Decision(
        incident_type=context.alert_name.lower(),
        severity=context.severity,
        diagnosis=diagnosis,
        confidence=0.0,
        action=action,
        target=context.instance,
        playbook=ACTION_PLAYBOOK_MAP[action],
        generated_playbook_yaml="",
        parameters={},
        evidence=[f"Alert {context.alert_name} on {context.instance}"]
        + ([f"Matching runbook: {runbook_file}"] if runbook_file else []),
        safety_notes=["Recommendation comes from the runbook, not from the LLM.", "Human approval is required."],
        approval_required=True,
    )


async def analyze_incident_record(incident_id: str) -> None:
    """Background task: analyse one stored incident and save the outcome."""
    settings = get_settings()
    db = SessionLocal()
    try:
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        if not incident or not incident.alert_context:
            return
        context = AlertIncident(**json.loads(incident.alert_context))
        engine = get_engine()
        started = time.perf_counter()

        # 1. Runbook search (timed separately so its speed can be reported)
        rag_started = time.perf_counter()
        chunks = engine.retriever.get_relevant_context(rag_query(context), top_k=2)
        rag_ms = (time.perf_counter() - rag_started) * 1000

        # 2 + 3. LLM analysis followed by the deterministic safety check
        result = await engine.analyze(context)
        decision, validation = result.decision, result.validation
        source = engine.llm_client.last_source or "llm"
        model = settings.ollama_model if source == "llm" else None

        if source == "fallback":
            # LLM offline: use the runbook's own recommendation instead of an AI answer
            decision = decision_from_runbook(context, chunks)
            validation = validate_decision(decision, min_confidence=0.0)
            source = "runbook" if chunks else "none"

        # The engine has already forced ESCALATE if the safety check rejected the decision.
        playbook_yaml = (decision.generated_playbook_yaml or "").replace("\\n", "\n").strip()
        if not validation.approved or decision.action == ActionEnum.ESCALATE or not playbook_yaml:
            playbook_yaml = load_curated_playbook(decision.playbook)

        # A failed node is replaced through the Google Cloud API, not by an SSH playbook,
        # so the operator is shown the playbook that describes what will really happen.
        if context.alert_name in ("InstanceDown", "NodeDown", "ServerDown") and decision.action in (ActionEnum.FAILOVER, ActionEnum.SCALE_OUT):
            decision.playbook = "failover_application.yml"
            playbook_yaml = load_curated_playbook("failover_application.yml")

        incident.analysis_status = "done"
        incident.analysis_source = source
        incident.analysis_model = model
        incident.rag_ms = round(rag_ms, 2)
        incident.analysis_ms = round((time.perf_counter() - started) * 1000, 1)
        incident.runbook_sources = json.dumps(_sources(chunks))
        incident.diagnosis = decision.diagnosis
        incident.confidence = decision.confidence if source in ("llm", "mock") else None
        incident.action = decision.action.value
        incident.playbook_name = decision.playbook
        incident.evidence = json.dumps(decision.evidence)
        incident.safety_notes = json.dumps(decision.safety_notes)
        incident.approval_required = decision.approval_required
        incident.validation_approved = validation.approved
        incident.validation_reasons = json.dumps(validation.reasons)
        incident.playbook_content = playbook_yaml
        if decision.severity:
            incident.severity = decision.severity
        db.commit()
    except Exception as exc:  # never leave an incident stuck in "pending"
        logger.exception("Incident analysis failed")
        db.rollback()
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        if incident:
            incident.analysis_status = "failed"
            incident.analysis_source = "none"
            incident.diagnosis = f"Analysis failed: {exc}"
            incident.action = ActionEnum.ESCALATE.value
            incident.playbook_name = "escalate.yml"
            incident.playbook_content = load_curated_playbook("escalate.yml")
            incident.approval_required = True
            db.commit()
    finally:
        db.close()
