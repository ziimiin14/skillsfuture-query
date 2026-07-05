"""Application configuration.

Settings are loaded from environment variables (and the local `.env` file).
Secrets are stored as ``SecretStr`` so they are never rendered by logging,
``repr()``, or FastAPI's ``/docs`` schema.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Repository root (…/heyhi). Used to resolve default file paths.
ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_PATH = ROOT_DIR / "data" / "skillsfuture_dataset.json"


class Settings(BaseSettings):
    """Runtime configuration, populated from the environment / `.env`."""

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Neo4j ---
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: SecretStr = SecretStr("neo4j")
    neo4j_database: str = "neo4j"

    # --- Dataset ---
    dataset_path: Path = DEFAULT_DATASET_PATH

    # --- LLM / Gemini (Part C, google-genai Developer API) ---
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-2.5-flash"
    gemini_project: str = ""  # optional; only used for Vertex-routed genai


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (single load per process)."""
    return Settings()
