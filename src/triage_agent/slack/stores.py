"""Picks the idempotency / thread-context store implementation from config: in-memory for
local Socket Mode dev, DynamoDB for anything running as separate processes (e.g. Lambda). See
`Settings.store_backend`.
"""

from __future__ import annotations

from functools import lru_cache

from triage_agent.config import get_settings
from triage_agent.slack.idempotency import DynamoDbIdempotencyStore, InMemoryIdempotencyStore
from triage_agent.slack.on_call_directory import DynamoDbOnCallDirectory, JsonFileOnCallDirectory
from triage_agent.slack.thread_context_store import DynamoDbThreadContextStore, InMemoryThreadContextStore


@lru_cache
def get_idempotency_store():
    settings = get_settings()
    if settings.store_backend == "dynamodb":
        return DynamoDbIdempotencyStore(settings.dynamodb_idempotency_table)
    return InMemoryIdempotencyStore()


@lru_cache
def get_thread_context_store():
    settings = get_settings()
    if settings.store_backend == "dynamodb":
        return DynamoDbThreadContextStore(settings.dynamodb_thread_context_table)
    return InMemoryThreadContextStore()


@lru_cache
def get_on_call_directory():
    settings = get_settings()
    if settings.store_backend == "dynamodb":
        return DynamoDbOnCallDirectory(settings.dynamodb_on_call_table)
    return JsonFileOnCallDirectory(settings.on_call_directory_path)
