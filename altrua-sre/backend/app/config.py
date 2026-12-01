"""Configuration module for the SRE Decision Engine."""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv(override=True)


@dataclass
class Settings:
    """Application configuration loaded from environment variables."""

    # Ollama settings
    ollama_host: str = field(
        default_factory=lambda: os.getenv("OLLAMA_HOST", "http://localhost:11434")
    )
    ollama_model: str = field(
        default_factory=lambda: os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
    )

    # Application settings
    log_level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "INFO")
    )
    low_confidence_threshold: float = field(
        default_factory=lambda: float(os.getenv("LOW_CONFIDENCE_THRESHOLD", "0.60"))
    )
    max_llm_retries: int = field(
        default_factory=lambda: int(os.getenv("MAX_LLM_RETRIES", "3"))
    )

    # Paths
    runbooks_dir: str = field(
        default_factory=lambda: os.getenv("RUNBOOKS_DIR", "runbooks")
    )

    # LLM timeout in seconds
    llm_timeout: float = field(
        default_factory=lambda: float(os.getenv("LLM_TIMEOUT", "300.0"))
    )


def get_settings() -> Settings:
    """Create and return application settings."""
    return Settings()
