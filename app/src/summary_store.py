"""Small JSON store for optional channel summaries."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))


class SummaryStore:
    def __init__(self, summaries_dir: Path):
        self.summaries_dir = summaries_dir
        self.summaries_dir.mkdir(parents=True, exist_ok=True)

    def load(self, channel_id: int) -> dict:
        path = self._path(channel_id)
        if not path.exists():
            return {"summary": "", "message_count": 0, "updated_at": ""}
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {"summary": "", "message_count": 0, "updated_at": ""}

    def save(self, channel_id: int, *, summary: str, message_count: int) -> None:
        payload = {
            "summary": summary,
            "message_count": message_count,
            "updated_at": datetime.now(JST).isoformat(),
        }
        self._path(channel_id).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _path(self, channel_id: int) -> Path:
        return self.summaries_dir / f"channel_{channel_id}.json"
