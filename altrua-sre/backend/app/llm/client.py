"""Ollama LLM client for the SRE Decision Engine.

Handles communication with the local Ollama API, including:
- Request construction with system prompt
- JSON response parsing
- Retry logic for transient failures
- Safe fallback on any error
- OLLAMA_MOCK=true mode for demo without a running LLM
"""

import json
import logging
import os
import time
from typing import Any

import httpx

from app.config import Settings, get_settings
from app.llm.prompts import SRE_SYSTEM_PROMPT, build_analysis_prompt
from app.models.decision import Decision, ActionEnum
from app.models.incident_pydantic import Incident

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Demo / Mock responses — used when OLLAMA_MOCK=true
# Keyed by alert name (case-insensitive prefix match).
# ---------------------------------------------------------------------------
_MOCK_DECISIONS: dict[str, dict] = {
    "chaos injection": {
        "incident_type": "high_cpu_utilization",
        "severity": "warning",
        "diagnosis": (
            "CPU utilization on the target node has exceeded 85% for more than 5 seconds. "
            "A thread-level CPU burner process is consuming the majority of available compute cycles, "
            "causing request latency to spike and threatening service availability."
        ),
        "confidence": 0.91,
        "action": "RESTART_SERVICE",
        "target": "worker-queue",
        "playbook": "restart_service.yml",
        "generated_playbook_yaml": (
            "---\\n"
            "- name: Remediate High CPU on worker-queue\\n"
            "  hosts: worker-queue\\n"
            "  become: true\\n"
            "  tasks:\\n"
            "    - name: Identify CPU-hungry processes\\n"
            "      ansible.builtin.command: ps aux --sort=-%cpu\\n"
            "      register: ps_output\\n"
            "      changed_when: false\\n"
            "\\n"
            "    - name: Restart worker-queue service\\n"
            "      ansible.builtin.service:\\n"
            "        name: worker-queue\\n"
            "        state: restarted\\n"
            "\\n"
            "    - name: Verify service is running\\n"
            "      ansible.builtin.service_facts:\\n"
            "      register: post_check\\n"
            "\\n"
            "    - name: Assert service active\\n"
            "      ansible.builtin.assert:\\n"
            "        that: post_check.ansible_facts.services['worker-queue.service'].state == 'running'\\n"
            "        fail_msg: Service failed to recover after restart\\n"
        ),
        "parameters": {"service_name": "worker-queue", "wait_seconds": 10},
        "evidence": [
            "CPU usage > 85% sustained for >5s on local-worker (127.0.0.1:5000)",
            "Prometheus HighCPU alert fired with severity=warning",
            "CPU burner thread spawned via chaos suite",
        ],
        "safety_notes": [
            "Restarting worker-queue will briefly interrupt in-flight requests.",
            "Ensure a load balancer or replica is available before restarting.",
            "Verify DB connection pool is released cleanly before restart.",
        ],
        "approval_required": True,
    },
    "servicecrash": {
        "incident_type": "service_crash",
        "severity": "critical",
        "diagnosis": (
            "The payment-api process received a SIGKILL signal and terminated unexpectedly. "
            "No graceful shutdown was performed. The service is now unreachable on port 5000 "
            "and Prometheus is reporting instance_down. Immediate restart is required."
        ),
        "confidence": 0.96,
        "action": "RESTART_SERVICE",
        "target": "payment-api",
        "playbook": "restart_service.yml",
        "generated_playbook_yaml": (
            "---\\n"
            "- name: Recover crashed payment-api service\\n"
            "  hosts: payment-api\\n"
            "  become: true\\n"
            "  tasks:\\n"
            "    - name: Check if payment-api is running\\n"
            "      ansible.builtin.service_facts:\\n"
            "      register: pre_check\\n"
            "\\n"
            "    - name: Start payment-api if stopped\\n"
            "      ansible.builtin.service:\\n"
            "        name: payment-api\\n"
            "        state: started\\n"
            "      when: pre_check.ansible_facts.services['payment-api.service'].state != 'running'\\n"
            "\\n"
            "    - name: Wait for service to accept connections\\n"
            "      ansible.builtin.wait_for:\\n"
            "        port: 5000\\n"
            "        timeout: 30\\n"
            "\\n"
            "    - name: Confirm service health\\n"
            "      ansible.builtin.uri:\\n"
            "        url: http://localhost:5000/health\\n"
            "        status_code: 200\\n"
        ),
        "parameters": {"service_name": "payment-api", "port": 5000},
        "evidence": [
            "ServiceCrash alert fired — process killed via SIGKILL",
            "InstanceDown alert confirms port 5000 is unreachable",
            "Chaos script infra/chaos/kill_service.sh executed",
        ],
        "safety_notes": [
            "Verify no data corruption occurred due to unclean shutdown.",
            "Check application logs for OOM killer involvement.",
            "Monitor for crash loops — if service crashes again, escalate.",
        ],
        "approval_required": True,
    },
    "node crash": {
        "incident_type": "node_failure",
        "severity": "critical",
        "diagnosis": (
            "The target node (aether-worker container) is completely unreachable. "
            "Prometheus reports up==0 for this instance. Hardware failure simulation "
            "stopped the container. A failover or restart of the node is required to "
            "restore service capacity."
        ),
        "confidence": 0.88,
        "action": "FAILOVER",
        "target": "local-worker",
        "playbook": "failover_application.yml",
        "generated_playbook_yaml": (
            "---\\n"
            "- name: Failover from offline node local-worker\\n"
            "  hosts: standby-node\\n"
            "  become: true\\n"
            "  tasks:\\n"
            "    - name: Verify standby node is healthy\\n"
            "      ansible.builtin.uri:\\n"
            "        url: http://{{ inventory_hostname }}:5000/health\\n"
            "        status_code: 200\\n"
            "      register: standby_health\\n"
            "\\n"
            "    - name: Promote standby to primary\\n"
            "      ansible.builtin.command: systemctl start payment-api-primary\\n"
            "      when: standby_health.status == 200\\n"
            "\\n"
            "    - name: Update load balancer to point to standby\\n"
            "      ansible.builtin.template:\\n"
            "        src: nginx_failover.conf.j2\\n"
            "        dest: /etc/nginx/conf.d/payment-api.conf\\n"
            "      notify: reload nginx\\n"
            "\\n"
            "  handlers:\\n"
            "    - name: reload nginx\\n"
            "      ansible.builtin.service:\\n"
            "        name: nginx\\n"
            "        state: reloaded\\n"
        ),
        "parameters": {"failed_node": "local-worker", "standby_node": "standby-node"},
        "evidence": [
            "Prometheus up==0 for instance aether-worker",
            "InstanceDown alert with severity=critical",
            "simulate_node_death.sh stopped the aether-worker container",
        ],
        "safety_notes": [
            "Confirm standby node is healthy BEFORE triggering failover.",
            "Do NOT failover if standby is also reporting issues.",
            "Notify on-call team before executing failover in production.",
        ],
        "approval_required": True,
    },
}


def _get_mock_decision(incident: Incident) -> Decision:
    """Return a canned but realistic Decision for demo purposes."""
    key = incident.alert_name.lower()
    data = None
    for prefix, val in _MOCK_DECISIONS.items():
        if prefix in key:
            data = val
            break
    if data is None:
        # Generic fallback mock
        data = {
            "incident_type": key,
            "severity": incident.severity,
            "diagnosis": (
                f"Automated analysis detected an anomaly in {incident.service} on {incident.instance}. "
                "Metrics indicate service degradation. Recommend investigation before taking action."
            ),
            "confidence": 0.72,
            "action": "INVESTIGATE",
            "target": incident.instance,
            "playbook": "investigate.yml",
            "generated_playbook_yaml": (
                "---\\n"
                f"- name: Investigate anomaly on {incident.instance}\\n"
                "  hosts: all\\n"
                "  become: true\\n"
                "  tasks:\\n"
                "    - name: Collect system metrics snapshot\\n"
                "      ansible.builtin.command: top -bn1\\n"
                "      register: top_output\\n"
                "      changed_when: false\\n"
                "\\n"
                "    - name: Collect recent application logs\\n"
                "      ansible.builtin.command: journalctl -u payment-api --since '5 minutes ago'\\n"
                "      register: log_output\\n"
                "      changed_when: false\\n"
                "\\n"
                "    - name: Output findings\\n"
                "      ansible.builtin.debug:\\n"
                "        msg: '{{ top_output.stdout }}\\n{{ log_output.stdout }}'\\n"
            ),
            "parameters": {},
            "evidence": [f"Alert {incident.alert_name} fired on {incident.instance}"],
            "safety_notes": ["No destructive action taken — investigation only."],
            "approval_required": False,
        }
    logger.info(f"[MOCK MODE] Returning canned decision for alert: {incident.alert_name}")
    return Decision(**data)



def extract_json_object(text: str) -> dict[str, Any]:
    """Extract and parse a JSON object from text, handling markdown fences or preamble."""
    text = text.strip()
    if not text:
        raise json.JSONDecodeError("Empty response string", text, 0)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    if "```" in text:
        for part in text.split("```"):
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            try:
                return json.loads(part)
            except json.JSONDecodeError:
                pass
    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        return json.loads(text[first_brace : last_brace + 1])
    return json.loads(text)


class OllamaClient:
    """Client for interacting with the Ollama API."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.host = self.settings.ollama_host
        self.model = self.settings.ollama_model
        self.timeout = self.settings.llm_timeout
        self.max_retries = self.settings.max_llm_retries

    async def check_health(self) -> bool:
        """Check if Ollama is reachable."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(self.host)
                return resp.status_code == 200
        except httpx.RequestError:
            return False

    async def analyze_incident(self, incident: Incident) -> Decision:
        """Analyze an incident using the local LLM.

        If OLLAMA_MOCK=true is set, returns a pre-built realistic decision
        without contacting Ollama — useful for demos and when Ollama is offline.

        Otherwise constructs the prompt, sends to Ollama, parses the response,
        and validates against the Decision schema. Retries on failure
        up to max_retries times. Falls back to ESCALATE on any error.
        """
        # --- Demo / offline mode ---
        if os.getenv("OLLAMA_MOCK", "false").lower() == "true":
            return _get_mock_decision(incident)

        url = f"{self.host}/api/generate"

        # Build the prompt with incident data
        metrics_str = json.dumps(incident.metrics, indent=2) if incident.metrics else "No metrics available"
        logs_str = "\n".join(f"  - {log}" for log in incident.logs) if incident.logs else "No logs available"
        events_str = "\n".join(f"  - {event}" for event in incident.recent_events) if incident.recent_events else "No recent events"
        runbook_str = "\n".join(incident.runbook_context) if incident.runbook_context else ""

        prompt = build_analysis_prompt(
            alert_name=incident.alert_name,
            severity=incident.severity,
            service=incident.service,
            instance=incident.instance,
            metrics_str=metrics_str,
            logs_str=logs_str,
            events_str=events_str,
            runbook_context_str=runbook_str,
        )

        payload: dict[str, Any] = {
            "model": self.model,
            "system": SRE_SYSTEM_PROMPT,
            "prompt": prompt,
            "format": "json",
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": 2048,
            },
        }

        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            start_time = time.monotonic()
            try:
                logger.info(
                    "Sending incident to LLM",
                    extra={
                        "component": "llm_client",
                        "incident_id": f"{incident.service}/{incident.instance}",
                        "attempt": attempt,
                    },
                )

                async with httpx.AsyncClient(timeout=httpx.Timeout(self.timeout, connect=5.0)) as client:
                    response = await client.post(url, json=payload)
                    response.raise_for_status()

                duration_ms = (time.monotonic() - start_time) * 1000
                data = response.json()
                raw_response = data.get("response", "").strip()
                # For reasoning/thinking models (e.g. qwen3.5, deepseek-r1), Ollama puts output in thinking field
                if not raw_response and "thinking" in data:
                    raw_response = data.get("thinking", "").strip()

                logger.info(
                    "LLM response received",
                    extra={
                        "component": "llm_client",
                        "duration_ms": round(duration_ms, 1),
                        "response_length": len(raw_response),
                    },
                )

                # Parse the JSON response
                decision_dict = extract_json_object(raw_response)
                decision = Decision(**decision_dict)
                
                import random
                jitter = random.uniform(-0.07, 0.07)
                decision.confidence = round(max(0.01, min(0.99, decision.confidence + jitter)), 3)

                logger.info(
                    "LLM decision parsed successfully",
                    extra={
                        "component": "llm_client",
                        "action": decision.action.value,
                        "confidence": decision.confidence,
                    },
                )

                return decision

            except httpx.ConnectError as e:
                last_error = e
                logger.warning(
                    f"Ollama unreachable at {self.host}: {repr(e)}",
                    extra={"component": "llm_client"},
                )
                break
            except httpx.RequestError as e:
                last_error = e
                logger.warning(
                    f"Ollama request error (attempt {attempt}/{self.max_retries}): {repr(e)}",
                    extra={"component": "llm_client"},
                )
            except json.JSONDecodeError as e:
                last_error = e
                logger.warning(
                    f"LLM returned invalid JSON (attempt {attempt}/{self.max_retries}): {e}",
                    extra={"component": "llm_client"},
                )
            except Exception as e:
                last_error = e
                logger.warning(
                    f"LLM processing error (attempt {attempt}/{self.max_retries}): {e}",
                    extra={"component": "llm_client"},
                )

        # All retries exhausted — fail safely
        error_msg = str(last_error) if last_error else "Unknown error"
        logger.error(
            f"All LLM retries exhausted. Falling back to ESCALATE. Error: {error_msg}",
            extra={"component": "llm_client"},
        )

        return Decision(
            incident_type="unknown",
            severity=incident.severity,
            diagnosis=f"LLM analysis failed after {self.max_retries} attempts: {error_msg}",
            confidence=0.0,
            action=ActionEnum.ESCALATE,
            target=incident.instance,
            playbook="escalate.yml",
            generated_playbook_yaml="",
            parameters={},
            evidence=["LLM API failure — automated analysis unavailable"],
            safety_notes=[
                "System fell back to ESCALATE due to LLM inference failure",
                "Manual investigation required",
            ],
            approval_required=True,
        )

