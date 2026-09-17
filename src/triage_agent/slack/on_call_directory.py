"""Maps a triage category to whoever should be tagged in Slack when that category escalates.

`JsonFileOnCallDirectory` reads a local JSON file (`category -> Slack ID`) for local dev.
`DynamoDbOnCallDirectory` backs the same lookup with DynamoDB in production, so who's on call
for a category can be updated (e.g. via the AWS console or CLI) without a code redeploy --
same memory/DynamoDB split as `idempotency.py` and `thread_context_store.py`, picked via
`Settings.store_backend`. A Slack ID starting with "S" is treated as a user-group ID (tagged
as `@group-handle`); anything else is treated as an individual user ID (tagged as `@person`).
"""

from __future__ import annotations

import json
from pathlib import Path

import boto3


def _mention(slack_id: str) -> str:
    return f"<!subteam^{slack_id}>" if slack_id.startswith("S") else f"<@{slack_id}>"


class JsonFileOnCallDirectory:
    def __init__(self, path: str) -> None:
        self._entries: dict[str, str] = json.loads(Path(path).read_text(encoding="utf-8"))

    def mention_for(self, category: str) -> str | None:
        slack_id = self._entries.get(category)
        return _mention(slack_id) if slack_id else None


class DynamoDbOnCallDirectory:
    """Table needs a string partition key `category`, with a `slack_id` attribute per item."""

    def __init__(self, table_name: str) -> None:
        self._table = boto3.resource("dynamodb").Table(table_name)

    def mention_for(self, category: str) -> str | None:
        response = self._table.get_item(Key={"category": category})
        item = response.get("Item")
        return _mention(item["slack_id"]) if item else None
