"""Safety policy definitions for the SRE Decision Engine.

Contains allowlists and constants used by the policy validator.
These are deterministic rules that override LLM output.
"""

from app.models.decision import ActionEnum

# ═══════════════════════════════════════════════════════════════
# PLAYBOOK ALLOWLIST
# Only these exact playbook names are accepted.
# The LLM cannot invent arbitrary playbook names.
# ═══════════════════════════════════════════════════════════════

ALLOWED_PLAYBOOKS: frozenset[str] = frozenset({
    "restart_service.yml",
    "failover_application.yml",
    "scale_out.yml",
    "clear_cache.yml",
    "rollback_application.yml",
    "investigate.yml",
    "escalate.yml",
    "none",
})

# ═══════════════════════════════════════════════════════════════
# RISKY ACTIONS
# These actions ALWAYS require human approval regardless of
# what the LLM says.
# ═══════════════════════════════════════════════════════════════

RISKY_ACTIONS: frozenset[ActionEnum] = frozenset({
    ActionEnum.FAILOVER,
    ActionEnum.ROLLBACK,
    ActionEnum.RESTART_SERVICE,
    ActionEnum.SCALE_OUT,
})

# ═══════════════════════════════════════════════════════════════
# ACTION → PLAYBOOK MAPPING
# Used for validation and correction.
# ═══════════════════════════════════════════════════════════════

ACTION_PLAYBOOK_MAP: dict[ActionEnum, str] = {
    ActionEnum.NO_ACTION: "none",
    ActionEnum.INVESTIGATE: "investigate.yml",
    ActionEnum.RESTART_SERVICE: "restart_service.yml",
    ActionEnum.FAILOVER: "failover_application.yml",
    ActionEnum.SCALE_OUT: "scale_out.yml",
    ActionEnum.CLEAR_CACHE: "clear_cache.yml",
    ActionEnum.ROLLBACK: "rollback_application.yml",
    ActionEnum.ESCALATE: "escalate.yml",
}

# ═══════════════════════════════════════════════════════════════
# TARGET VALIDATION
# Characters that indicate potential command injection in target.
# ═══════════════════════════════════════════════════════════════

FORBIDDEN_TARGET_CHARS: frozenset[str] = frozenset({
    ";", "&", "|", "$", "`", "(", ")", "{", "}", "<", ">", "!", "\\",
})
