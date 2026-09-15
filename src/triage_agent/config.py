"""Central, env-driven configuration.

Every provider choice (LLM, embeddings, vector store) is a config value here,
never hardcoded in the graph/rag/slack layers, so swapping models later is a
one-line .env change.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- LLM ---
    llm_provider: str = Field(default="deepseek")
    llm_model: str = Field(default="deepseek-chat")
    llm_api_key: str = Field(default="")
    llm_base_url: str = Field(default="https://api.deepseek.com")
    llm_max_retries: int = Field(default=3)
    llm_request_timeout_s: float = Field(default=30.0)

    # --- Embeddings ---
    embedding_provider: str = Field(default="sentence-transformers")
    embedding_model_name: str = Field(default="sentence-transformers/all-MiniLM-L6-v2")

    # --- Vector store (OpenSearch) ---
    opensearch_host: str = Field(default="localhost")
    opensearch_port: int = Field(default=9200)
    opensearch_use_ssl: bool = Field(default=False)
    opensearch_verify_certs: bool = Field(default=False)
    opensearch_user: str | None = Field(default=None)
    opensearch_password: str | None = Field(default=None)
    opensearch_index: str = Field(default="incident-kb")

    # --- Triage thresholds ---
    confidence_threshold: float = Field(default=0.6)
    high_severity_levels: tuple[str, ...] = Field(default=("high", "critical"))
    retrieval_top_k: int = Field(default=4)

    # --- Slack ---
    slack_bot_token: str = Field(default="")
    slack_signing_secret: str = Field(default="")
    slack_app_token: str | None = Field(default=None)

    # --- Eval / tracking ---
    mlflow_tracking_uri: str = Field(default="file:./mlruns")
    mlflow_experiment_name: str = Field(default="incident-triage")
    golden_set_path: str = Field(default="data/golden_set/golden_set.jsonl")


@lru_cache
def get_settings() -> Settings:
    return Settings()
