"""Carries out an approved remediation.

Three real paths and one honest non-path:

  gcp          - a failed node is replaced by creating a new VM through the
                 Google Cloud Compute Engine API (real change in the cloud).
  ansible      - the approved playbook is run with ansible-playbook over SSH
                 (only when EXECUTION_MODE=ansible).
  simulated    - nothing is run on the server; the incident is closed and the
                 log says so (default, EXECUTION_MODE=simulate).
  acknowledged - the recommended action needs a human (ESCALATE, INVESTIGATE,
                 NO_ACTION); the operator closes the incident after review.
"""

import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy.orm import Session

from app.config import Settings
from app.models.cloud import CloudCredential, Server
from app.models.incident import Incident

MANUAL_ACTIONS = {"ESCALATE", "INVESTIGATE", "NO_ACTION"}


@dataclass
class ExecutionResult:
    mode: str
    success: bool
    message: str
    log: list[str] = field(default_factory=list)
    new_instance_ip: Optional[str] = None


def is_node_failure(incident: Incident) -> bool:
    title = incident.title or ""
    return (
        (incident.alert_name or "") in ("InstanceDown", "NodeDown", "ServerDown")
        or "Node Crash" in title
        or "Heartbeat Lost" in title
    )


def _find_gcp_credential(db: Session, incident: Incident) -> Optional[CloudCredential]:
    """Prefer the Google Cloud account that owns the failed server."""
    if incident.server and incident.server.credential and incident.server.credential.provider == "gcp":
        return incident.server.credential
    return db.query(CloudCredential).filter(CloudCredential.provider == "gcp").first()


def replace_node_on_gcp(db: Session, incident: Incident, cred: CloudCredential, settings: Settings) -> ExecutionResult:
    """Create a replacement VM on Google Cloud and add it to the fleet."""
    from google.cloud import compute_v1
    from google.oauth2 import service_account

    log: list[str] = []
    project_id = cred.access_key
    zone = settings.gcp_zone
    instance_name = f"altrua-recovery-{random.randint(100, 999)}"
    try:
        credentials = service_account.Credentials.from_service_account_info(json.loads(cred.secret_key))
        log.append(f"Authenticated with Google Cloud project {project_id} [OK]")
        instance_client = compute_v1.InstancesClient(credentials=credentials)

        instance = compute_v1.Instance()
        instance.name = instance_name
        instance.machine_type = f"zones/{zone}/machineTypes/{settings.gcp_machine_type}"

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

        log.append(f"Creating {settings.gcp_machine_type} instance '{instance_name}' in {zone} (Ubuntu 24.04)")
        operation = instance_client.insert(project=project_id, zone=zone, instance_resource=instance)

        op_client = compute_v1.ZoneOperationsClient(credentials=credentials)
        deadline = time.time() + 180
        while operation.status != compute_v1.Operation.Status.DONE:
            if time.time() > deadline:
                raise TimeoutError("Google Cloud did not finish the operation within 180 seconds")
            time.sleep(2)
            operation = op_client.get(project=project_id, zone=zone, operation=operation.name)
        if operation.error and operation.error.errors:
            raise RuntimeError(operation.error.errors[0].message)
        log.append("compute.instances.insert finished [CHANGED]")

        new_instance = instance_client.get(project=project_id, zone=zone, instance=instance_name)
        new_ip = "Pending"
        if new_instance.network_interfaces and new_instance.network_interfaces[0].access_configs:
            new_ip = new_instance.network_interfaces[0].access_configs[0].nat_i_p or "Pending"

        db.add(Server(id=str(uuid.uuid4()), credential_id=cred.id, instance_id=instance_name, public_ip=new_ip, status="RUNNING"))
        log.append(f"New instance {instance_name} is RUNNING with IP {new_ip} [OK]")

        # Optional clean-up of the failed machine. Off by default because it deletes a real VM.
        failed = incident.server
        if settings.delete_failed_instance and failed is not None and failed.credential_id == cred.id:
            try:
                request = compute_v1.AggregatedListInstancesRequest(project=project_id, filter=f'name = "{failed.instance_id}"')
                failed_zone = None
                for zone_key, scoped in instance_client.aggregated_list(request=request):
                    if scoped.instances:
                        failed_zone = zone_key.split("/")[-1]
                if failed_zone:
                    instance_client.delete(project=project_id, zone=failed_zone, instance=failed.instance_id)
                    failed.status = "TERMINATED"
                    log.append(f"Failed instance {failed.instance_id} deleted from {failed_zone} [CHANGED]")
                else:
                    log.append(f"Failed instance {failed.instance_id} was not found in Google Cloud; nothing to delete")
            except Exception as exc:
                log.append(f"Could not delete the failed instance: {exc}")
        else:
            log.append("Failed instance was left in place (DELETE_FAILED_INSTANCE is off)")

        return ExecutionResult(
            mode="gcp",
            success=True,
            message=f"REAL GCP VM CREATED! Instance: {instance_name} | IP: {new_ip} | Zone: {zone}",
            log=log,
            new_instance_ip=new_ip,
        )
    except Exception as exc:
        log.append(f"Google Cloud call failed: {exc}")
        return ExecutionResult(mode="gcp", success=False, message=f"GCP VM creation failed: {exc}", log=log)


def _inventory_line(alias: str, host: str, settings: Settings) -> str:
    if host in ("localhost", "127.0.0.1"):
        return f"{alias} ansible_host={host} ansible_connection=local\n"
    line = f"{alias} ansible_host={host} ansible_user={settings.ansible_user}"
    if settings.ansible_private_key:
        line += f" ansible_ssh_private_key_file={settings.ansible_private_key}"
    line += " ansible_ssh_common_args='-o StrictHostKeyChecking=no -o ConnectTimeout=10'\n"
    return line


def run_playbook(playbook_yaml: str, host: str, settings: Settings) -> ExecutionResult:
    """Run a playbook against one host with ansible-playbook."""
    binary = shutil.which("ansible-playbook")
    if not binary:
        return ExecutionResult(
            mode="ansible",
            success=False,
            message="EXECUTION_MODE=ansible but ansible-playbook is not installed on this machine.",
            log=["ansible-playbook was not found in PATH. Install it with: pip install ansible-core (Linux, macOS or WSL)."],
        )
    if not host or host in ("No Public IP", "Pending"):
        return ExecutionResult(mode="ansible", success=False, message="The target server has no reachable IP address.", log=[])

    alias = "altrua_target"
    # Whatever host name the playbook names, it is only ever run against the incident's own server.
    text = re.sub(r"(?m)^(\s*-?\s*hosts:\s*).*$", rf"\g<1>{alias}", playbook_yaml)
    workdir = tempfile.mkdtemp(prefix="altrua-run-")
    try:
        playbook_path = os.path.join(workdir, "playbook.yml")
        inventory_path = os.path.join(workdir, "inventory.ini")
        with open(playbook_path, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        with open(inventory_path, "w", encoding="utf-8") as handle:
            handle.write(_inventory_line(alias, host, settings))
        completed = subprocess.run(
            [binary, "-i", inventory_path, playbook_path, "-e", f"target_host={alias}"],
            capture_output=True,
            text=True,
            timeout=settings.ansible_timeout,
            env={**os.environ, "ANSIBLE_HOST_KEY_CHECKING": "False", "ANSIBLE_NOCOLOR": "1"},
        )
        lines = [l for l in (completed.stdout + "\n" + completed.stderr).splitlines() if l.strip()]
        ok = completed.returncode == 0
        return ExecutionResult(
            mode="ansible",
            success=ok,
            message="Playbook executed with Ansible over SSH." if ok else f"Ansible finished with errors (exit code {completed.returncode}).",
            log=lines[-40:],
        )
    except subprocess.TimeoutExpired:
        return ExecutionResult(mode="ansible", success=False, message="Ansible timed out.", log=[f"No result within {settings.ansible_timeout} seconds."])
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def execute_incident(db: Session, incident: Incident, settings: Settings) -> ExecutionResult:
    """Decide how an approved incident is carried out and do it."""
    action = (incident.action or "").upper()
    target_ip = incident.server.public_ip if incident.server else ""

    # Recommended action needs a human: nothing automated is run.
    if action in MANUAL_ACTIONS:
        return ExecutionResult(
            mode="acknowledged",
            success=True,
            message=f"No automated action was run (recommended action: {action}). Incident closed after manual review.",
            log=[f"Recommended action is {action}: this needs a human engineer.", "No change was made on any server."],
        )

    # Failed node: replace it with a new VM on Google Cloud.
    if is_node_failure(incident):
        cred = _find_gcp_credential(db, incident)
        if cred:
            return replace_node_on_gcp(db, incident, cred, settings)
        return ExecutionResult(
            mode="simulated",
            success=True,
            message="No GCP credentials found. Playbook executed in simulation mode.",
            log=["No Google Cloud account is connected, so no replacement VM was created.", "Incident closed in simulation mode."],
        )

    # Everything else is a playbook on the affected server.
    if settings.execution_mode == "ansible":
        return run_playbook(incident.playbook_content or "", target_ip, settings)

    return ExecutionResult(
        mode="simulated",
        success=True,
        message="Simulation mode: the playbook was approved but NOT run on the server.",
        log=[
            f"EXECUTION_MODE=simulate: playbook '{incident.playbook_name or 'playbook'}' was not sent to {target_ip or 'the server'}.",
            "Set EXECUTION_MODE=ansible in backend/.env to run approved playbooks over SSH.",
            "Incident closed in simulation mode.",
        ],
    )


def run_real_chaos(fault_type: str, host: str, settings: Settings) -> list[str]:
    """Optionally put real load on the target (CHAOS_REAL=true and EXECUTION_MODE=ansible)."""
    commands = {
        "cpu": "nohup stress-ng --cpu 0 --timeout 120s >/dev/null 2>&1 &",
        "mem": "nohup stress-ng --vm 1 --vm-bytes 80% --timeout 120s >/dev/null 2>&1 &",
        "net": "tc qdisc add dev eth0 root netem delay 500ms && (sleep 120 && tc qdisc del dev eth0 root) >/dev/null 2>&1 &",
    }
    command = commands.get(fault_type)
    if not command:
        return ["Real fault injection is not available for this fault type."]
    playbook = (
        "---\n- name: Chaos injection\n  hosts: altrua_target\n  become: true\n  gather_facts: false\n  tasks:\n"
        f"    - name: Inject fault for 120 seconds\n      ansible.builtin.shell: \"{command}\"\n"
    )
    result = run_playbook(playbook, host, settings)
    return [result.message] + result.log[-6:]
