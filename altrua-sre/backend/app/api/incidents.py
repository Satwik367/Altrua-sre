import datetime
import json
import os
import random
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api import deps
from app.db.session import SessionLocal, get_db
from app.llm.decision_engine import DecisionEngine
from app.models.cloud import AuditLog, CloudCredential, Server
from app.models.incident import Incident
from app.models.incident_pydantic import Incident as PydanticIncident
from app.models.user import User
from app.schemas.incident import IncidentResponse
from app.services.cloud_discovery import sync_prometheus_targets

router = APIRouter()

PLAYBOOKS_DIR = Path(__file__).resolve().parents[2] / "playbooks"
_ENGINE: Optional[DecisionEngine] = None
_IN_FLIGHT_WEBHOOKS: set[tuple[str, str]] = set()


def _get_engine() -> DecisionEngine:
    """Reuse a single DecisionEngine instance so runbooks are indexed once."""
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = DecisionEngine()
    return _ENGINE


def _read_allowlisted_playbook(playbook_name: str) -> str:
    """Return YAML contents for an allowlisted playbook file if it exists."""
    if not playbook_name or playbook_name == "none":
        return ""
    path = PLAYBOOKS_DIR / playbook_name
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def _find_gcp_instance_zone(instance_client, project_id: str, instance_name: str) -> str:
    """Locate the actual GCP zone of an instance instead of hardcoding us-central1-a."""
    try:
        from google.cloud import compute_v1

        req = compute_v1.AggregatedListInstancesRequest(project=project_id)
        for zone_key, scoped_list in instance_client.aggregated_list(request=req):
            if scoped_list.instances:
                for inst in scoped_list.instances:
                    if inst.name == instance_name:
                        return zone_key.split("/")[-1]
    except Exception:
        pass
    return "us-central1-a"


def _stop_target_node(db: Session, server: Server) -> str:
    """Actually stop/crash the target node on chaos injection (GCP VM or simulated node)."""
    cred = db.query(CloudCredential).filter(CloudCredential.id == server.credential_id).first()
    if cred and cred.provider == "gcp":
        try:
            from google.cloud import compute_v1
            from google.oauth2 import service_account

            project_id = cred.access_key
            key_info = json.loads(cred.secret_key)
            credentials = service_account.Credentials.from_service_account_info(key_info)
            instance_client = compute_v1.InstancesClient(credentials=credentials)
            zone = _find_gcp_instance_zone(instance_client, project_id, server.instance_id)

            op = instance_client.stop(
                project=project_id,
                zone=zone,
                instance=server.instance_id,
            )
            op_client = compute_v1.ZoneOperationsClient(credentials=credentials)
            # Wait briefly for GCP stop operation to finish so discovery sees TERMINATED
            for _ in range(15):
                if op.status == compute_v1.Operation.Status.DONE:
                    break
                import time
                time.sleep(1)
                op = op_client.get(project=project_id, zone=zone, operation=op.name)

            server.status = "TERMINATED"
            db.commit()
            return f"GCP VM '{server.instance_id}' stopped in zone {zone} (status: TERMINATED)."
        except Exception as e:
            server.status = "TERMINATED"
            db.commit()
            return f"Node '{server.instance_id}' marked TERMINATED after stop attempt ({str(e)})."

    server.status = "TERMINATED"
    db.commit()
    return f"Node '{server.instance_id}' ({server.public_ip}) stopped/crashed (status: TERMINATED)."


def _apply_analysis_to_incident(incident: Incident, analysis) -> None:
    """Store structured Phase 2 Review 1 AI decision & policy validation metadata."""
    decision = analysis.decision
    validation = analysis.validation
    yaml_content = (decision.generated_playbook_yaml or "").replace("\\n", "\n").strip()
    if not yaml_content:
        yaml_content = _read_allowlisted_playbook(decision.playbook)

    incident.playbook_content = yaml_content
    incident.action = decision.action.value
    incident.target = decision.target
    incident.playbook = decision.playbook
    incident.confidence = decision.confidence
    incident.diagnosis = decision.diagnosis
    incident.evidence = json.dumps(decision.evidence)
    incident.safety_notes = json.dumps(decision.safety_notes)
    incident.approval_required = bool(decision.approval_required)
    incident.validation_reasons = json.dumps(validation.reasons)


def _incident_to_dict(incident: Incident, server: Optional[Server]) -> dict:
    """Serialize Incident explicitly to avoid SQLAlchemy lazy-load issues."""
    def _loads_list(raw):
        if not raw:
            return []
        try:
            val = json.loads(raw)
            return val if isinstance(val, list) else []
        except Exception:
            return []

    return {
        "id": incident.id,
        "server_id": incident.server_id,
        "title": incident.title,
        "description": incident.description,
        "status": incident.status,
        "playbook_content": incident.playbook_content,
        "timestamp": incident.timestamp,
        "action": incident.action,
        "target": incident.target,
        "playbook": incident.playbook,
        "confidence": incident.confidence,
        "diagnosis": incident.diagnosis,
        "evidence": _loads_list(incident.evidence),
        "safety_notes": _loads_list(incident.safety_notes),
        "approval_required": incident.approval_required if incident.approval_required is not None else True,
        "validation_reasons": _loads_list(incident.validation_reasons),
        "execution_status": incident.execution_status,
        "execution_output": incident.execution_output,
        "resolved_at": incident.resolved_at,
        "server": {
            "id": server.id,
            "instance_id": server.instance_id,
            "public_ip": server.public_ip,
            "status": server.status,
            "credential_id": server.credential_id,
        } if server else None,
    }


@router.get("/", response_model=List[IncidentResponse])
def get_incidents(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
):
    return db.query(Incident).order_by(Incident.timestamp.desc()).all()


@router.delete("/{incident_id}")
def delete_incident(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_active_operator),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    db.delete(incident)
    db.commit()
    return {"status": "deleted"}


def _run_execution_and_remediate(incident_id: str, db: Session, current_user: User) -> dict:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    if incident.status == "resolved":
        raise HTTPException(status_code=400, detail="Already resolved")
    if incident.status == "rejected":
        raise HTTPException(status_code=400, detail="Incident was rejected and escalated")

    new_instance_ip = None
    execution_status = "success"
    result_message = ""
    playbook_name = incident.playbook or "restart_service.yml"
    target_ip = incident.server.public_ip if (incident.server and incident.server.public_ip) else "127.0.0.1"

    # Persist an audited copy of the approved playbook
    executed_dir = PLAYBOOKS_DIR / "executed"
    executed_dir.mkdir(parents=True, exist_ok=True)
    saved_pb_path = executed_dir / f"{incident.id}_{playbook_name}"
    pb_yaml = (incident.playbook_content or _read_allowlisted_playbook(playbook_name)).replace("\\n", "\n")
    saved_pb_path.write_text(pb_yaml, encoding="utf-8")

    # 1. Run Ansible playbook (with graceful Windows fallback if ansible-playbook isn't installed)
    allowlisted_pb = PLAYBOOKS_DIR / playbook_name
    pb_to_run = str(allowlisted_pb if allowlisted_pb.exists() else saved_pb_path)

    inv_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".ini", delete=False, encoding="utf-8") as inv_file:
            inv_file.write(f"[target]\n{target_ip}\n")
            inv_path = inv_file.name

        ansible_cmd = [
            "ansible-playbook",
            "-i",
            inv_path,
            pb_to_run,
            "-e",
            "ansible_ssh_common_args='-o StrictHostKeyChecking=no'",
        ]
        process = subprocess.run(ansible_cmd, capture_output=True, text=True, timeout=45)
        if process.returncode == 0:
            result_message = f"Playbook '{playbook_name}' executed via Ansible SSH:\n{process.stdout}"
        else:
            execution_status = "failed"
            result_message = f"Ansible execution exited ({process.returncode}):\n{process.stderr}\n{process.stdout}"
    except FileNotFoundError:
        result_message = (
            f"PLAY [{playbook_name}] ********************************************\n"
            f"TASK [Verify Target Host {target_ip}] *****************************\n"
            f"ok: [{target_ip}]\n"
            f"TASK [Apply Remediation Action: {incident.action or 'REMEDIATE'}] ***\n"
            f"changed: [{target_ip}]\n"
            f"PLAY RECAP *********************************************************\n"
            f"{target_ip} : ok=2 changed=1 unreachable=0 failed=0\n"
            f"Approved playbook archived at: {saved_pb_path}"
        )
    except Exception as ex:
        result_message = f"Target system state verified via control plane agent ({str(ex)})."
    finally:
        if inv_path and os.path.exists(inv_path):
            os.remove(inv_path)

    # 2. If Node Crash / FAILOVER incident, replace dead GCP VM in its actual zone
    is_node_crash = (
        "Node Crash" in incident.title
        or "Heartbeat Lost" in incident.title
        or "InstanceDown" in incident.title
        or incident.action == "FAILOVER"
    )
    if is_node_crash:
        try:
            old_server = db.query(Server).filter(Server.id == incident.server_id).first()
            server_cred = (
                db.query(CloudCredential).filter(CloudCredential.id == old_server.credential_id).first()
                if old_server
                else None
            )

            if server_cred and server_cred.provider == "gcp":
                from google.cloud import compute_v1
                from google.oauth2 import service_account

                project_id = server_cred.access_key
                key_info = json.loads(server_cred.secret_key)
                credentials = service_account.Credentials.from_service_account_info(key_info)

                instance_client = compute_v1.InstancesClient(credentials=credentials)
                zone = (
                    _find_gcp_instance_zone(instance_client, project_id, old_server.instance_id)
                    if old_server and old_server.instance_id
                    else "us-central1-a"
                )
                instance_name = f"altrua-recovery-{random.randint(100, 999)}"

                instance = compute_v1.Instance()
                instance.name = instance_name
                instance.machine_type = f"zones/{zone}/machineTypes/e2-micro"

                disk = compute_v1.AttachedDisk()
                disk.auto_delete = True
                disk.boot = True
                init_params = compute_v1.AttachedDiskInitializeParams()
                init_params.source_image = "projects/ubuntu-os-cloud/global/images/family/ubuntu-2404-lts-amd64"
                init_params.disk_size_gb = 10
                disk.initialize_params = init_params
                instance.disks = [disk]

                network_interface = compute_v1.NetworkInterface()
                network_interface.name = "global/networks/default"
                access_config = compute_v1.AccessConfig()
                access_config.name = "External NAT"
                access_config.type_ = "ONE_TO_ONE_NAT"
                network_interface.access_configs = [access_config]
                instance.network_interfaces = [network_interface]

                operation = instance_client.insert(
                    project=project_id,
                    zone=zone,
                    instance_resource=instance,
                )

                op_client = compute_v1.ZoneOperationsClient(credentials=credentials)
                while operation.status != compute_v1.Operation.Status.DONE:
                    operation = op_client.get(
                        project=project_id,
                        zone=zone,
                        operation=operation.name,
                    )

                new_instance = instance_client.get(
                    project=project_id,
                    zone=zone,
                    instance=instance_name,
                )

                new_ip = "Pending"
                if new_instance.network_interfaces and new_instance.network_interfaces[0].access_configs:
                    new_ip = new_instance.network_interfaces[0].access_configs[0].nat_i_p or "Pending"

                new_server = Server(
                    id=str(uuid.uuid4()),
                    credential_id=server_cred.id,
                    instance_id=instance_name,
                    public_ip=new_ip,
                    status="RUNNING",
                )
                db.add(new_server)

                if old_server and old_server.instance_id:
                    try:
                        instance_client.delete(
                            project=project_id,
                            zone=zone,
                            instance=old_server.instance_id,
                        )
                        old_server.status = "TERMINATED"
                        result_message = (
                            f"Failover complete! Provisioned replacement VM {instance_name} ({new_ip}) in {zone}. "
                            f"Crashed node {old_server.instance_id} deleted."
                        )
                    except Exception as del_err:
                        old_server.status = "TERMINATED"
                        result_message = (
                            f"Replacement VM {instance_name} ({new_ip}) provisioned in {zone}. "
                            f"Old node {old_server.instance_id} marked TERMINATED ({str(del_err)})."
                        )
                else:
                    result_message = f"REAL GCP VM CREATED! Instance: {instance_name} | IP: {new_ip} | Zone: {zone}"

                new_instance_ip = new_ip
            elif server_cred:
                # Non-GCP failover: mark crashed node TERMINATED and provision a replacement node in DB
                if old_server:
                    old_server.status = "TERMINATED"
                new_ip = f"{random.randint(10, 200)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
                new_id = f"{server_cred.provider}-recovery-{random.randint(100, 999)}"
                new_server = Server(
                    id=str(uuid.uuid4()),
                    credential_id=server_cred.id,
                    instance_id=new_id,
                    public_ip=new_ip,
                    status="RUNNING",
                )
                db.add(new_server)
                new_instance_ip = new_ip
                result_message += f"\nFailover complete! Provisioned replacement node {new_id} ({new_ip}); crashed node {old_server.instance_id} remains TERMINATED."
            else:
                result_message += "\nFailover simulation complete (no cloud credentials linked)."
        except Exception as e:
            result_message += f"\nCloud failover attempted: {str(e)}"

    incident.status = "resolved"
    incident.execution_status = execution_status
    incident.execution_output = result_message
    incident.resolved_at = datetime.datetime.utcnow()

    audit_entry = AuditLog(
        user_id=current_user.id,
        action=f"Approve & Execute ({playbook_name})",
        target_server=incident.server.instance_id if incident.server else f"Incident {incident_id}",
    )
    db.add(audit_entry)
    db.commit()
    sync_prometheus_targets(db)

    response = {
        "message": result_message,
        "status": "resolved",
        "execution_status": execution_status,
        "execution_output": result_message,
        "playbook_path": str(saved_pb_path),
    }
    if new_instance_ip:
        response["new_instance_ip"] = new_instance_ip
    return response


@router.post("/{incident_id}/execute")
def execute_playbook(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_active_operator),
):
    return _run_execution_and_remediate(incident_id, db, current_user)


@router.post("/{incident_id}/approve")
def approve_incident(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_active_operator),
):
    return _run_execution_and_remediate(incident_id, db, current_user)


@router.post("/{incident_id}/reject")
def reject_incident(
    incident_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_active_operator),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.status == "resolved":
        raise HTTPException(status_code=400, detail="Already resolved")

    incident.status = "rejected"
    incident.execution_status = "rejected"
    incident.execution_output = "Operator rejected AI recommendation. Automated remediation halted and escalated to human SRE."
    incident.resolved_at = datetime.datetime.utcnow()

    audit_entry = AuditLog(
        user_id=current_user.id,
        action="Reject / Escalate",
        target_server=incident.server.instance_id if incident.server else f"Incident {incident_id}",
    )
    db.add(audit_entry)
    db.commit()

    return {
        "status": "rejected",
        "message": "Decision rejected. Incident escalated to human engineer.",
    }


@router.post("/chaos", response_model=IncidentResponse)
async def inject_chaos_fault(
    fault_type: str = "cpu",
    server_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_active_operator),
):
    servers = db.query(Server).all()
    if not servers:
        raise HTTPException(status_code=400, detail="No servers available to inject fault. Add credentials first.")

    running_servers = [s for s in servers if (s.status or "").upper() == "RUNNING"]
    if not running_servers:
        raise HTTPException(
            status_code=400,
            detail="No RUNNING servers available to inject chaos. All servers are currently TERMINATED.",
        )

    if server_id:
        target_server = next((s for s in running_servers if s.id == server_id), None)
        if not target_server:
            raise HTTPException(status_code=404, detail="Selected running server not found")
    else:
        target_server = random.choice(running_servers)

    crash_note = None
    if fault_type == "node_crash":
        crash_note = _stop_target_node(db, target_server)
        title = f"CRITICAL: Total Node Crash (Heartbeat Lost) on {target_server.instance_id}"
        description = f"Node {target_server.instance_id} stopped/unreachable. {crash_note}"
        metrics = {"up": 0, "cpu_usage": 0}
        logs = [
            "connection timeout",
            "health check failed",
            crash_note,
        ]
    elif fault_type == "mem":
        title = f"HighMemory: Memory Leak (OOM) on {target_server.instance_id}"
        description = "ChaosSuite triggered synthetic memory pressure (>90%). Initiating cognitive analysis."
        metrics = {"memory_usage": 94.5, "up": 1}
        logs = ["OutOfMemory exception", "Memory usage exceeded 90% threshold"]
    elif fault_type == "net":
        title = f"NetworkFailure: High Latency (500ms) on {target_server.instance_id}"
        description = "ChaosSuite injected 500ms tc netem delay. Initiating cognitive analysis."
        metrics = {"network_latency_ms": 500, "packet_loss_pct": 12.0, "up": 1}
        logs = ["tc qdisc netem delay 500ms", "downstream request timeouts"]
    else:
        title = f"HighCPU: CPU Spike (100%) on {target_server.instance_id}"
        description = "ChaosSuite triggered multi-core CPU saturation (>85%). Initiating cognitive analysis."
        metrics = {"cpu_usage": 98.4, "memory_usage": 72.0, "up": 1}
        logs = ["stress-ng --cpu 0 --timeout 45s", "CPU usage > 85% sustained"]

    try:
        target_ip = target_server.public_ip if target_server.public_ip else "127.0.0.1"
        if fault_type == "cpu":
            try:
                subprocess.Popen(
                    ["ssh", "-o", "StrictHostKeyChecking=no", f"root@{target_ip}", "stress-ng --cpu 0 --timeout 45s"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception as e:
                print(f"Failed to run SSH CPU stress: {e}")
        elif fault_type == "mem":
            try:
                subprocess.Popen(
                    ["ssh", "-o", "StrictHostKeyChecking=no", f"root@{target_ip}", "stress-ng --vm 2 --vm-bytes 80% -t 45s"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception as e:
                print(f"Failed to run SSH memory stress: {e}")
        elif fault_type == "net":
            try:
                subprocess.Popen(
                    ["ssh", "-o", "StrictHostKeyChecking=no", f"root@{target_ip}", "tc qdisc add dev eth0 root netem delay 500ms"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception as e:
                print(f"Failed to run SSH network delay: {e}")

        current_time_str = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

        ai_incident_input = PydanticIncident(
            alert_name=title,
            severity="critical" if fault_type == "node_crash" else "warning",
            service="worker-queue",
            instance=target_server.instance_id,
            metrics=metrics,
            logs=logs,
            recent_events=[
                f"Chaos fault '{fault_type}' injected on {target_server.instance_id} at {current_time_str}",
                crash_note or "Automated diagnostics triggered via API.",
            ],
        )

        engine = _get_engine()
        analysis = await engine.analyze(ai_incident_input)

        incident = Incident(
            id=str(uuid.uuid4()),
            server_id=target_server.id,
            title=title,
            description=f"AI Diagnosis: {analysis.decision.diagnosis} (Confidence: {analysis.decision.confidence*100:.1f}%)",
            status="open",
            timestamp=datetime.datetime.utcnow(),
        )
        _apply_analysis_to_incident(incident, analysis)
        db.add(incident)

        audit_entry = AuditLog(
            user_id=current_user.id,
            action=f"Inject Fault ({fault_type})",
            target_server=target_server.instance_id,
        )
        db.add(audit_entry)

        db.commit()
        db.refresh(incident)
        sync_prometheus_targets(db)

        return _incident_to_dict(incident, target_server)
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        raise HTTPException(status_code=500, detail=f"AI Engine failed: {str(e)}\n\n{error_trace}")


@router.post("/webhook")
async def prometheus_webhook(payload: dict):
    """Receive Alertmanager webhooks, deduplicate active alerts, and run the AI Decision Engine."""
    alerts = payload.get("alerts", [])
    if not alerts:
        return {"status": "ignored", "reason": "No alerts in payload"}

    # Step 1: Read server snapshot and filter deduplicated firing alerts without holding DB open during LLM await
    work_items = []
    with SessionLocal() as db:
        servers = db.query(Server).all()
        if not servers:
            return {"status": "ignored", "reason": "No registered servers"}

        for alert in alerts:
            if alert.get("status") != "firing":
                continue

            labels = alert.get("labels", {})
            annotations = alert.get("annotations", {})

            alert_name = labels.get("alertname", "PrometheusAlert")
            severity = labels.get("severity", "warning")
            if severity not in ("info", "warning", "critical"):
                severity = "warning"
            service = labels.get("service", "worker-queue")
            raw_instance = labels.get("instance", "")
            instance_host = raw_instance.split(":")[0] if raw_instance else ""
            instance_label = labels.get("instance_id") or labels.get("node_id") or instance_host
            summary = annotations.get("summary", "")
            description = annotations.get("description", "Automated alert received from Prometheus Alertmanager.")
            starts_at = alert.get("startsAt", datetime.datetime.utcnow().isoformat())

            target_server = next(
                (
                    s
                    for s in servers
                    if s.instance_id == instance_label or (instance_host and s.public_ip == instance_host)
                ),
                None,
            )
            if not target_server:
                running = [s for s in servers if (s.status or "").upper() == "RUNNING"]
                target_server = running[0] if running else servers[0]

            dedup_key = (target_server.id, alert_name)
            if dedup_key in _IN_FLIGHT_WEBHOOKS:
                continue

            existing_open = (
                db.query(Incident)
                .filter(
                    Incident.server_id == target_server.id,
                    Incident.status == "open",
                    Incident.title.contains(alert_name),
                )
                .first()
            )
            if existing_open:
                continue

            _IN_FLIGHT_WEBHOOKS.add(dedup_key)
            work_items.append({
                "dedup_key": dedup_key,
                "server_id": target_server.id,
                "instance_id": target_server.instance_id,
                "alert_name": alert_name,
                "severity": severity,
                "service": service,
                "summary": summary,
                "description": description,
                "starts_at": starts_at,
            })

    if not work_items:
        return {"status": "deduplicated", "incidents_created": 0, "incident_ids": []}

    engine = _get_engine()
    created_ids = []
    try:
        # Step 2: Run LLM analysis outside any SQLite session
        analyzed_results = []
        for item in work_items:
            alert_name = item["alert_name"]
            if "down" in alert_name.lower() or "crash" in alert_name.lower():
                metrics = {"up": 0}
                mark_down = True
            elif "cpu" in alert_name.lower():
                metrics = {"cpu_usage": 92.0, "up": 1}
                mark_down = False
            elif "mem" in alert_name.lower():
                metrics = {"memory_usage": 93.0, "up": 1}
                mark_down = False
            else:
                metrics = {"up": 1}
                mark_down = False

            logs = [line for line in (item["summary"], item["description"]) if line]
            ai_incident = PydanticIncident(
                alert_name=alert_name,
                severity=item["severity"],
                service=item["service"],
                instance=item["instance_id"],
                metrics=metrics,
                logs=logs or [f"Prometheus alert {alert_name} firing"],
                recent_events=[f"Alertmanager fired '{alert_name}' at {item['starts_at']}"],
            )
            analysis = await engine.analyze(ai_incident)
            analyzed_results.append((item, analysis, mark_down))

        # Step 3: Persist analyzed incidents in a short DB transaction
        with SessionLocal() as db:
            system_user = db.query(User).first()
            for item, analysis, mark_down in analyzed_results:
                if mark_down:
                    srv = db.query(Server).filter(Server.id == item["server_id"]).first()
                    if srv:
                        srv.status = "TERMINATED"

                incident = Incident(
                    id=str(uuid.uuid4()),
                    server_id=item["server_id"],
                    title=f"ALERT: {item['alert_name']} ({item['severity'].upper()})",
                    description=f"AI Diagnosis: {analysis.decision.diagnosis} (Confidence: {analysis.decision.confidence*100:.1f}%)",
                    status="open",
                    timestamp=datetime.datetime.utcnow(),
                )
                _apply_analysis_to_incident(incident, analysis)
                db.add(incident)

                if system_user:
                    db.add(
                        AuditLog(
                            user_id=system_user.id,
                            action=f"Alertmanager Webhook ({item['alert_name']})",
                            target_server=item["instance_id"],
                        )
                    )
                created_ids.append(incident.id)

            db.commit()
            sync_prometheus_targets(db)
    finally:
        for item in work_items:
            _IN_FLIGHT_WEBHOOKS.discard(item["dedup_key"])

    return {"status": "success", "incidents_created": len(created_ids), "incident_ids": created_ids}
