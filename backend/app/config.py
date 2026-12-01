"""Central settings for the Altrua SRE backend.

Values come from environment variables. A `.env` file placed in the
`backend` folder is also read (KEY=value per line), so nothing has to be
exported by hand on Windows.
"""

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    env_file = BACKEND_DIR / ".env"
    if not env_file.exists():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Settings(BaseModel):
    # --- Local LLM (Ollama) ---
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:4b"
    llm_timeout: float = 120.0
    max_llm_retries: int = 2
    ollama_mock: bool = False

    # --- RAG ---
    runbooks_dir: str = str(BACKEND_DIR / "runbooks")
    playbooks_dir: str = str(BACKEND_DIR / "playbooks")

    # --- Safety ---
    low_confidence_threshold: float = 0.60

    # --- Remediation ---
    # "simulate": approved playbooks are NOT run on servers (default, safe).
    # "ansible":  approved playbooks are run with ansible-playbook over SSH.
    execution_mode: str = "simulate"
    ansible_user: str = "ubuntu"
    ansible_private_key: str = ""
    ansible_timeout: int = 300
    # When true (and execution_mode=ansible) the Chaos Injector really loads the target.
    chaos_real: bool = False

    # --- Google Cloud node replacement ---
    gcp_zone: str = "us-central1-a"
    gcp_machine_type: str = "e2-micro"
    # When true, the failed GCP instance is deleted after its replacement is created.
    delete_failed_instance: bool = False

    # --- Alertmanager webhook ---
    # If set, the webhook requires the header  X-Webhook-Token: <value>
    webhook_token: str = ""


@lru_cache
def get_settings() -> Settings:
    _load_dotenv()
    return Settings(
        ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen3.5:4b"),
        llm_timeout=float(os.getenv("LLM_TIMEOUT", "120")),
        max_llm_retries=int(os.getenv("MAX_LLM_RETRIES", "2")),
        ollama_mock=_bool("OLLAMA_MOCK"),
        runbooks_dir=os.getenv("RUNBOOKS_DIR", str(BACKEND_DIR / "runbooks")),
        playbooks_dir=os.getenv("PLAYBOOKS_DIR", str(BACKEND_DIR / "playbooks")),
        low_confidence_threshold=float(os.getenv("LOW_CONFIDENCE_THRESHOLD", "0.60")),
        execution_mode=os.getenv("EXECUTION_MODE", "simulate").strip().lower(),
        ansible_user=os.getenv("ANSIBLE_USER", "ubuntu"),
        ansible_private_key=os.getenv("ANSIBLE_PRIVATE_KEY", ""),
        ansible_timeout=int(os.getenv("ANSIBLE_TIMEOUT", "300")),
        chaos_real=_bool("CHAOS_REAL"),
        gcp_zone=os.getenv("GCP_ZONE", "us-central1-a"),
        gcp_machine_type=os.getenv("GCP_MACHINE_TYPE", "e2-micro"),
        delete_failed_instance=_bool("DELETE_FAILED_INSTANCE"),
        webhook_token=os.getenv("WEBHOOK_TOKEN", ""),
    )
