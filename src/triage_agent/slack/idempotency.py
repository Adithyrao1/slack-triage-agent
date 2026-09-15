"""Idempotency guard against Slack's Events API retry-on-slow-ack behavior.

Slack redelivers an event (same `event_id`) if the endpoint doesn't ack within
~3s, or on transient failures. Without this, a slow LLM/RAG call would cause
the same incident to be triaged and posted twice.

In-memory + TTL is enough for a single-process demo deployment. If this ever
runs with >1 worker/replica, swap this for a Redis SETNX-with-TTL store behind
the same interface -- that's the only file that would need to change.
"""

from __future__ import annotations

import time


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
