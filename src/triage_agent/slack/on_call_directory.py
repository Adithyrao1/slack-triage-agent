"""Maps a triage category to whoever should be tagged in Slack when that category escalates.

`JsonFileOnCallDirectory` reads a JSON file (`category -> Slack ID`). A Slack ID starting with "S" is treated as a user-group ID (tagged
as `@group-handle`); anything else is treated as an individual user ID (tagged as `@person`).
"""

from __future__ import annotations

import json
from pathlib import Path


def _mention(slack_id: str) -> str:
    return f"<!subteam^{slack_id}>" if slack_id.startswith("S") else f"<@{slack_id}>"


class JsonFileOnCallDirectory:
    def __init__(self, path: str) -> None:
        self._entries: dict[str, str] = json.loads(Path(path).read_text(encoding="utf-8"))

    def mention_for(self, category: str) -> str | None:
        slack_id = self._entries.get(category)
        return _mention(slack_id) if slack_id else None

