"""Tracks the accumulated incident text for Slack threads that are mid-flight waiting on the
severity blast-radius/duration/data-loss questions (the only clarifying question this system
asks -- category is always a best-guess, never gated behind a confidence check). Without this,
each reply in the thread would be classified alone, with everything already established (or
already asked) forgotten, which just re-triggers another clarifying question forever instead
of converging.

The next reply in a tracked thread is appended to the stored text and the combined text is
re-run through the full graph from START, rather than resuming mid-graph -- see
`graph/build.py` for why that's simpler here than checkpointing.

`InMemoryThreadContextStore` is enough for a single, long-running process (local Socket Mode
dev). `DynamoDbThreadContextStore` backs the same interface with DynamoDB for anything that
runs as separate, short-lived processes -- e.g. Lambda, where an in-memory dict wouldn't be
shared across invocations and a pending clarification would just be forgotten. Picked via
`Settings.store_backend`, see `slack/stores.py`.
"""

from __future__ import annotations

import time

import boto3


class InMemoryThreadContextStore:
    def __init__(self, ttl_seconds: float = 3600) -> None:
        self._ttl_seconds = ttl_seconds
        self._context: dict[str, tuple[str, float]] = {}

    def _evict_expired(self) -> None:
        now = time.monotonic()
        expired = [k for k, (_, seen_at) in self._context.items() if now - seen_at > self._ttl_seconds]
        for k in expired:
            del self._context[k]

    def get(self, thread_ts: str) -> str | None:
        self._evict_expired()
        entry = self._context.get(thread_ts)
        return entry[0] if entry else None

    def set(self, thread_ts: str, incident_text: str) -> None:
        self._context[thread_ts] = (incident_text, time.monotonic())

    def clear(self, thread_ts: str) -> None:
        self._context.pop(thread_ts, None)


class DynamoDbThreadContextStore:
    """Table needs a string partition key `thread_ts` and TTL enabled on the `expires_at`
    attribute -- DynamoDB's own background sweep handles expiry, no manual eviction needed."""

    def __init__(self, table_name: str, ttl_seconds: float = 3600) -> None:
        self._table = boto3.resource("dynamodb").Table(table_name)
        self._ttl_seconds = ttl_seconds

    def get(self, thread_ts: str) -> str | None:
        response = self._table.get_item(Key={"thread_ts": thread_ts})
        item = response.get("Item")
        return item["incident_text"] if item else None

    def set(self, thread_ts: str, incident_text: str) -> None:
        self._table.put_item(
            Item={
                "thread_ts": thread_ts,
                "incident_text": incident_text,
                "expires_at": int(time.time() + self._ttl_seconds),
            }
        )

    def clear(self, thread_ts: str) -> None:
        self._table.delete_item(Key={"thread_ts": thread_ts})
