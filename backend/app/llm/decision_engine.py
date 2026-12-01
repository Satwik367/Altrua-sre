"""Decision engine orchestrator.

Coordinates the full analysis pipeline:
  Incident → RAG → LLM → Validation → Response
"""

import logging
import time
import uuid

from app.config import Settings, get_settings
from app.llm.client import OllamaClient
from app.models.decision import ActionEnum, AnalysisResponse
from app.models.alert import AlertIncident as Incident
from app.rag.retriever import RunbookRetriever
from app.safety.validator import validate_decision

logger = logging.getLogger(__name__)


class DecisionEngine:
    """Orchestrates the full SRE incident analysis pipeline."""

    def __init__(
        self,
        settings: Settings | None = None,
        llm_client: OllamaClient | None = None,
        retriever: RunbookRetriever | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.llm_client = llm_client or OllamaClient(self.settings)
        self.retriever = retriever or RunbookRetriever(self.settings.runbooks_dir)

    async def analyze(self, incident: Incident) -> AnalysisResponse:
        """Run the full analysis pipeline for an incident.

        Steps:
        1. Generate a unique request ID
        2. Retrieve relevant runbook context via RAG
        3. Send to LLM for analysis
        4. Validate the decision against safety policies
        5. Override if validation rejects the decision
        6. Return the complete response
        """
        request_id = str(uuid.uuid4())[:8]
        start_time = time.monotonic()

        logger.info(
            "Starting incident analysis",
            extra={
                "component": "decision_engine",
                "request_id": request_id,
                "alert_name": incident.alert_name,
                "service": incident.service,
                "instance": incident.instance,
                "severity": incident.severity,
            },
        )

        # Step 1: RAG retrieval
        query = f"{incident.alert_name} {incident.service} {' '.join(incident.logs[:10])}"
        context = self.retriever.get_relevant_context(query, top_k=2)
        incident.runbook_context = context

        logger.info(
            f"RAG retrieved {len(context)} runbook chunks",
            extra={
                "component": "decision_engine",
                "request_id": request_id,
                "runbook_count": len(context),
            },
        )

        # Step 2: LLM analysis
        decision = await self.llm_client.analyze_incident(incident)

        logger.info(
            "LLM analysis complete",
            extra={
                "component": "decision_engine",
                "request_id": request_id,
                "action": decision.action.value,
                "confidence": decision.confidence,
            },
        )

        # Step 3: Policy validation
        validation = validate_decision(
            decision, min_confidence=self.settings.low_confidence_threshold
        )

        # Step 4: Override on rejection
        if not validation.approved:
            logger.warning(
                "Policy rejected decision — forcing ESCALATE",
                extra={
                    "component": "decision_engine",
                    "request_id": request_id,
                    "original_action": decision.action.value,
                    "rejection_reasons": validation.reasons,
                },
            )
            decision.action = ActionEnum.ESCALATE
            decision.playbook = "escalate.yml"
            decision.approval_required = True

        duration_ms = (time.monotonic() - start_time) * 1000

        logger.info(
            "Incident analysis complete",
            extra={
                "component": "decision_engine",
                "request_id": request_id,
                "final_action": decision.action.value,
                "approved": validation.approved,
                "duration_ms": round(duration_ms, 1),
            },
        )

        return AnalysisResponse(
            decision=decision,
            validation=validation,
            request_id=request_id,
        )
