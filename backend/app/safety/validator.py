"""Deterministic policy validator for LLM decisions.

This is the critical safety layer that validates EVERY decision
produced by the LLM before it can be returned to the caller.

The validator uses allowlists (not denylists) and deterministic
Python logic to enforce safety — never relying solely on the LLM's
own safety instructions.
"""

import logging

from app.models.decision import ActionEnum, Decision, ValidationResult
from app.safety.playbook_guard import check_playbook
from app.safety.policy import (
    ALLOWED_PLAYBOOKS,
    FORBIDDEN_TARGET_CHARS,
    RISKY_ACTIONS,
)

logger = logging.getLogger(__name__)


def validate_decision(
    decision: Decision, min_confidence: float = 0.60
) -> ValidationResult:
    """Validate a Decision against deterministic safety policies.

    This function MAY MUTATE the decision object to enforce safety:
    - Low confidence → force ESCALATE
    - Risky action without approval → force approval_required=True

    Args:
        decision: The Decision to validate (may be mutated).
        min_confidence: Minimum confidence threshold.

    Returns:
        ValidationResult indicating approval status and reasons.
    """
    reasons: list[str] = []

    # ─── 1. Playbook Allowlist Check ───────────────────────────
    if (
        decision.playbook not in ALLOWED_PLAYBOOKS
        and decision.action != ActionEnum.NO_ACTION
    ):
        reasons.append(
            f"REJECTED: Playbook '{decision.playbook}' is not in the allowlist. "
            f"Allowed: {sorted(ALLOWED_PLAYBOOKS)}"
        )
        logger.warning(
            f"Policy rejected playbook: {decision.playbook}",
            extra={"component": "validator"},
        )

    # ─── 2. Confidence Threshold Check ─────────────────────────
    if decision.confidence < min_confidence:
        original_action = decision.action.value
        decision.action = ActionEnum.ESCALATE
        decision.playbook = "escalate.yml"
        decision.approval_required = True
        reasons.append(
            f"MODIFIED: Confidence ({decision.confidence:.2f}) below threshold "
            f"({min_confidence}). Original action '{original_action}' → forced ESCALATE."
        )
        logger.info(
            f"Low confidence ({decision.confidence:.2f}) — forced ESCALATE",
            extra={"component": "validator"},
        )

    # ─── 3. Risky Action Approval Enforcement ──────────────────
    if decision.action in RISKY_ACTIONS and not decision.approval_required:
        decision.approval_required = True
        reasons.append(
            f"MODIFIED: Action '{decision.action.value}' requires human approval. "
            f"Forced approval_required=True."
        )
        logger.info(
            f"Forced approval_required for {decision.action.value}",
            extra={"component": "validator"},
        )

    # ─── 4. Target Validation ──────────────────────────────────
    if any(char in decision.target for char in FORBIDDEN_TARGET_CHARS):
        reasons.append(
            f"REJECTED: Target '{decision.target}' contains forbidden characters "
            f"indicating potential command injection."
        )
        logger.warning(
            f"Policy rejected target: {decision.target}",
            extra={"component": "validator"},
        )

    # ─── 5. Evidence Validation ────────────────────────────────
    if not decision.evidence:
        reasons.append(
            "REJECTED: Decision has no evidence. "
            "Decisions without evidence cannot be trusted."
        )
        logger.warning(
            "Decision has empty evidence list",
            extra={"component": "validator"},
        )

    # ─── 6. Target not empty for actions that need it ──────────
    if (
        decision.action not in (ActionEnum.NO_ACTION, ActionEnum.ESCALATE, ActionEnum.INVESTIGATE)
        and not decision.target.strip()
    ):
        reasons.append(
            f"REJECTED: Action '{decision.action.value}' requires a target but none provided."
        )

    # ─── 7. Generated playbook content check ───────────────────
    for problem in check_playbook(decision.generated_playbook_yaml):
        reasons.append(f"REJECTED: {problem}.")
        logger.warning(f"Policy rejected playbook content: {problem}", extra={"component": "validator"})

    # ─── Determine final approval ──────────────────────────────
    rejections = [r for r in reasons if r.startswith("REJECTED")]
    approved = len(rejections) == 0

    return ValidationResult(approved=approved, reasons=reasons)
