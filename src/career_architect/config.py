from __future__ import annotations

import logging
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AppConfig:
    """Global configuration settings for Career Architect OSS."""
    use_ollama: bool
    ollama_model: str
    ollama_url: str
    log_level: int

    @classmethod
    def load(cls) -> AppConfig:
        """Load configuration from environment variables."""
        raw_log_level = os.environ.get("CAREER_ARCHITECT_LOG_LEVEL", "INFO").upper()
        log_level = getattr(logging, raw_log_level, logging.INFO)

        return cls(
            use_ollama=os.environ.get("CAREER_ARCHITECT_USE_OLLAMA", "0").lower() in ("1", "true", "yes"),
            ollama_model=os.environ.get("CAREER_ARCHITECT_OLLAMA_MODEL", "llama3.1"),
            ollama_url=os.environ.get("CAREER_ARCHITECT_OLLAMA_URL", "http://localhost:11434/api/generate"),
            log_level=log_level,
        )

# Global singleton configuration
config = AppConfig.load()
