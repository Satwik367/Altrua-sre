"""Keeps Prometheus' target list in step with the discovered fleet.

Prometheus reads targets.json through file_sd_configs, so writing this file
is enough for new servers to be scraped; no restart is needed.
"""

import json
import os
import re
import tempfile

from sqlalchemy.orm import Session

from app.config import BACKEND_DIR
from app.models.cloud import Server

TARGETS_FILE = os.getenv("PROMETHEUS_TARGETS_FILE", str(BACKEND_DIR.parent / "targets.json"))
NODE_EXPORTER_PORT = os.getenv("NODE_EXPORTER_PORT", "9100")
_IP = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def write_prometheus_targets(db: Session) -> int:
    """Write every running Google Cloud server as a scrape target. Returns the number written."""
    targets = []
    for server in db.query(Server).all():
        is_real = server.credential is not None and server.credential.provider == "gcp"
        if is_real and str(server.status).upper() == "RUNNING" and _IP.match(server.public_ip or ""):
            targets.append({"targets": [f"{server.public_ip}:{NODE_EXPORTER_PORT}"], "labels": {"instance_name": server.instance_id}})
    try:
        directory = os.path.dirname(TARGETS_FILE)
        fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(targets, handle, indent=2)
        os.replace(tmp_path, TARGETS_FILE)  # atomic: Prometheus never reads a half-written file
    except OSError:
        return 0
    return len(targets)
