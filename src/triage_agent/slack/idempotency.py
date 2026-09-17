"""Idempotency guard against Slack's Events API retry-on-slow-ack behavior.

Slack redelivers an event (same `event_id`) if the endpoint doesn't ack within
~3s, or on transient failures. Without this, a slow LLM/RAG call would cause
the same incident to be triaged and posted twice.

`InMemoryIdempotencyStore` is enough for a single, long-running process (local Socket Mode
dev). `DynamoDbIdempotencyStore` backs the same interface with DynamoDB for anything that
runs as separate, short-lived processes -- e.g. Lambda, where in-memory state isn't shared
across invocations. Picked via `Settings.store_backend`, see `slack/stores.py`.
"""

from __future__ import annotations

import time

import boto3


class InMemoryIdempotencyStore:
    def __init__(self, ttl_seconds: float = 3600) -> None:
        self._ttl_seconds = ttl_seconds
        self._seen: dict[str, float] = {}

    def _evict_expired(self) -> None:
        now = time.monotonic()
        expired = [k for k, seen_at in self._seen.items() if now - seen_at > self._ttl_seconds]
        for k in expired:
            del self._seen[k]

    def already_processed(self, event_id: str) -> bool:
        self._evict_expired()
        return event_id in self._seen

    def mark_processed(self, event_id: str) -> None:
        self._seen[event_id] = time.monotonic()


class DynamoDbIdempotencyStore:
    """Table needs a string partition key `event_id` and TTL enabled on the `expires_at`
    attribute -- DynamoDB's own background sweep handles expiry, no manual eviction needed."""

    def __init__(self, table_name: str, ttl_seconds: float = 3600) -> None:
        self._table = boto3.resource("dynamodb").Table(table_name)
        self._ttl_seconds = ttl_seconds

    def already_processed(self, event_id: str) -> bool:
        response = self._table.get_item(Key={"event_id": event_id})
        return "Item" in response

    def mark_processed(self, event_id: str) -> None:
        self._table.put_item(Item={"event_id": event_id, "expires_at": int(time.time() + self._ttl_seconds)})
