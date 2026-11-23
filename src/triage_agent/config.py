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

    # --- Vector store (FAISS, persisted to disk locally / S3 in AWS) ---
    vector_store_dir: str = Field(default="data/vector_store")

    # --- Triage thresholds ---
    high_severity_levels: tuple[str, ...] = Field(default=("high", "critical"))
    retrieval_top_k: int = Field(default=4)

    # --- Slack ---
    slack_bot_token: str = Field(default="")
    slack_signing_secret: str = Field(default="")
    slack_app_token: str | None = Field(default=None)

    # --- Thread state (idempotency + clarify/severity-intake accumulation) ---
    # "memory" is a single-process in-memory dict, fine for local Socket Mode dev where one
    # long-running process holds everything. Lambda spins up separate, short-lived execution
    # environments, so production must use "dynamodb" instead -- in-memory state there would
    # silently drop duplicate-detection and forget any pending clarifying question.
    store_backend: str = Field(default="memory")
    dynamodb_idempotency_table: str = Field(default="triage-agent-idempotency")
    dynamodb_thread_context_table: str = Field(default="triage-agent-thread-context")

    # --- On-call directory (category -> Slack ID to tag on escalation) ---
    on_call_directory_path: str = Field(default="data/on_call_directory.json")
    dynamodb_on_call_table: str = Field(default="triage-agent-on-call")

    # --- Eval / tracking ---
    mlflow_tracking_uri: str = Field(default="sqlite:///mlflow.db")  # MLflow 3 deprecated the file store
    mlflow_experiment_name: str = Field(default="incident-triage")
    golden_set_path: str = Field(default="data/golden_set/golden_set.jsonl")


@lru_cache
def get_settings() -> Settings:
    return Settings()
